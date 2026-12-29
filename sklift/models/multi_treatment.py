"""Uplift models for mutually exclusive treatment groups."""

import numpy as np
import pandas as pd
from sklearn import get_config
from sklearn.base import clone, is_regressor
from sklearn.compose import TransformedTargetRegressor
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline
from sklearn.utils.validation import check_consistent_length, check_is_fitted, has_fit_parameter

from ..utils._validation import (
    _check_indices, _check_labels, _numeric, _python_scalar, _same_index,
)
from ._base import _UpliftEstimator
from .models import _stringify_integer_columns


def _check_features(X):
    if not isinstance(X, (np.ndarray, pd.DataFrame)):
        raise TypeError("X must be a numpy.ndarray or pandas.DataFrame.")
    if np.ma.is_masked(X):
        raise ValueError("X cannot contain masked features.")
    if X.ndim != 2 or not all(X.shape):
        raise ValueError("X must be a non-empty two-dimensional array.")
    if isinstance(X, pd.DataFrame) and not X.columns.is_unique:
        raise ValueError("X must have unique columns.")


def _copy_features(X):
    """Give independent estimators private inputs without changing array order or pandas dtypes."""
    return X.copy(order='K') if isinstance(X, np.ndarray) else X.copy()


def _check_training_data(X, y, treatment, control, *, regression=False):
    _check_features(X)
    _check_indices(X, y, treatment)
    integer_vector = type(y) is np.ndarray and y.ndim == 1 and y.size > 0 and y.dtype.kind in 'biu'
    if regression:
        y = _numeric(y, 'y', 1)
    elif not integer_vector:
        y = _check_labels(y, 'y')
    assignments = _check_labels(treatment, 'treatment')
    check_consistent_length(X, y, assignments)
    if not regression:
        # Only integer and boolean vectors can be checked by extrema alone.
        if integer_vector:
            binary = y.min() == 0 and y.max() == 1
        else:
            binary = np.isin(y, [0, 1]).all() and np.unique(y).size == 2
        if not binary:
            raise ValueError("y must contain both 0 and 1 and no other values.")
        # A classifier may write to its training labels. Keep the caller's array private.
        y = y.astype(int)
    # Some pandas versions merge strings that differ after a null byte.
    groups = np.asarray(list(dict.fromkeys(assignments)), dtype=object)
    control = _check_labels([control], 'control')[0]
    # Comparing with a bare string scalar can strip trailing nulls in NumPy.
    is_control = groups == np.asarray(control, dtype=object)
    if not is_control.any():
        raise ValueError("The control label must be present in treatment.")
    if len(groups) < 2:
        raise ValueError("At least one treatment group besides control is required.")
    # Keep the observed label type (e.g. False when the caller supplied 0).
    # Only narrow the object array if every label survives the round trip.
    dtype = np.asarray(treatment).dtype
    typed = np.asarray(groups.tolist()) if dtype.kind == 'O' else groups.astype(dtype)
    if np.array_equal(typed.astype(object), groups):
        groups = typed
    return y, assignments, np.sort(groups[~is_control]), groups[is_control][0]


def _set_fit_attributes(model, X, control, labels):
    """Record the feature order and the two prediction column orders."""
    model.control_ = control
    model.treatment_labels_ = labels
    model.outcome_labels_ = np.empty(len(labels) + 1, dtype=labels.dtype)
    model.outcome_labels_[0], model.outcome_labels_[1:] = control, labels
    _set_feature_info(model, X)


def _set_feature_info(model, X):
    model.n_features_in_ = X.shape[1]
    model._columns = X.columns.copy() if isinstance(X, pd.DataFrame) else None
    if model._columns is not None and all(isinstance(name, str) for name in model._columns):
        model.feature_names_in_ = model._columns.to_numpy(dtype=object, copy=True)
    elif hasattr(model, 'feature_names_in_'):
        del model.feature_names_in_


def _check_prediction_data(model, X):
    check_is_fitted(model, 'n_features_in_')
    _check_features(X)
    if X.shape[1] != model.n_features_in_:
        raise ValueError(f"Expected {model.n_features_in_} features, got {X.shape[1]}.")
    if model._columns is not None and (
            not isinstance(X, pd.DataFrame) or not _same_index(X.columns, model._columns)):
        raise ValueError("X must have the same columns in the same order as during fit.")


def _fit_classifier(estimator, X, y):
    if not callable(getattr(estimator, 'predict_proba', None)):
        raise TypeError("estimator must implement predict_proba.")
    return clone(estimator).fit(X, y)


def _uses_regression(estimator):
    # Older third-party regressors may only expose the pre-1.6 sklearn tag.
    if hasattr(estimator, '__sklearn_tags__'):
        regression = is_regressor(estimator)
    else:
        regression = getattr(estimator, '_estimator_type', None) == 'regressor'
    if regression and callable(getattr(estimator, 'predict', None)):
        return True
    if not regression and callable(getattr(estimator, 'predict_proba', None)):
        return False
    raise TypeError("Expected a classifier with predict_proba or a regressor with predict.")


def _check_sample_weight(sample_weight, X, y, treatment):
    if sample_weight is None:
        return None
    _check_indices(X, y, treatment, sample_weight)
    weights = _numeric(sample_weight, 'sample_weight', 1)
    check_consistent_length(X, weights)
    if (weights < 0).any():
        raise ValueError("sample_weight must be non-negative.")
    return weights


def _require_sample_weight(predictor):
    if not has_fit_parameter(predictor, 'sample_weight'):
        raise TypeError("The predictor's fit method must explicitly accept sample_weight.")


def _weight_parameter(estimator):
    """Route weights to the predictor, not just a preprocessing step."""
    predictor = estimator
    path = []
    while isinstance(predictor, (Pipeline, TransformedTargetRegressor)):
        if isinstance(predictor, Pipeline):
            name, predictor = predictor.steps[-1]
            path.append(name)
        else:
            # TransformedTargetRegressor uses LinearRegression by default.
            predictor = (
                predictor.regressor if predictor.regressor is not None else LinearRegression()
            )
    if not get_config().get('enable_metadata_routing'):
        _require_sample_weight(predictor)
        return '__'.join([*path, 'sample_weight'])

    from sklearn.utils.metadata_routing import MetadataRouter, get_routing_for_object

    try:
        request = get_routing_for_object(predictor)
    except NotImplementedError:
        request = None
    if isinstance(request, MetadataRouter):
        # LogisticRegression in sklearn 1.10 consumes weights itself and routes
        # fit events to callbacks. Other routers can send weights to score alone.
        routes = dict(request)
        own = routes.pop("$self_request", None)
        callbacks_only = all(step.callee in ("on_fit_task_begin", "on_fit_task_end")
                             for child in routes.values() for step in child.mapping)
        request = own.router if own and callbacks_only else None
    if request is None:
        raise ValueError(
            f"Cannot verify sample_weight routing through {type(predictor).__name__}. "
            "Use a direct predictor, Pipeline or TransformedTargetRegressor. "
            "Run parameter search around the learner."
        )
    if predictor is estimator:
        _require_sample_weight(predictor)
    # An alias can send sample_weight to validation instead of training.
    elif request.fit.requests.get('sample_weight') is not True:
        raise ValueError("The final pipeline step must request sample_weight with "
                         "set_fit_request(sample_weight=True).")
    return 'sample_weight'


def _has_weight_alias(estimator, options):
    """Follow training routes through predictors and preprocessing steps."""
    if not options or not get_config().get('enable_metadata_routing'):
        return False

    from sklearn.utils.metadata_routing import MetadataRouter, get_routing_for_object

    def routes_weight(router, method):
        if not isinstance(router, MetadataRouter):
            return router.fit.requests.get('sample_weight') in options
        # Pipeline.fit can invoke fit_transform on a nested pipeline or transformer.
        return any(routes_weight(child.router, step.callee)
                   for _, child in router for step in child.mapping
                   if step.caller == method and step.callee in ('fit', 'fit_transform'))

    try:
        router = get_routing_for_object(estimator)
    except NotImplementedError:
        return False
    # A direct fit call does not translate aliases. Only routers do.
    return isinstance(router, MetadataRouter) and routes_weight(router, 'fit')


def _fit_outcome(estimator, X, y, sample_weight, fit_params=None):
    if fit_params is not None and not isinstance(fit_params, dict):
        raise TypeError("Estimator fit parameters must be a dict.")
    options = dict(fit_params or {})
    if any(not isinstance(key, str) for key in options):
        raise TypeError("Estimator fit parameter names must be strings.")
    if (any(key.split('__')[-1] == 'sample_weight' for key in options)
            or _has_weight_alias(estimator, options)):
        raise ValueError("Pass sample_weight directly to the learner's fit method.")
    if sample_weight is not None:
        options[_weight_parameter(estimator)] = sample_weight
    return clone(estimator).fit(X, y, **options)


def _prediction_values(predictions, name, ndim):
    # A float64 DDR column would promote a float32 design and change the second fit.
    values = _numeric(predictions, name, ndim)
    raw = np.asarray(predictions)
    return raw if raw.dtype.kind == 'f' else values


def _predict_outcome(estimator, X, *, design=None):
    if _uses_regression(estimator):
        predictions = estimator.predict(X if design is None else design)
        _check_indices(X, predictions)
        values = _prediction_values(predictions, 'predictions', 1)
        check_consistent_length(X, values)
        return values
    return _positive_probability(estimator, X, design=design)


def _positive_probability(estimator, X, *, design=None):
    """Check probability rows against X even when the S-learner augments its features."""
    classes = np.asarray(estimator.classes_)
    positive = np.flatnonzero(classes == 1)
    if classes.shape != (2,) or positive.size != 1:
        raise ValueError("The fitted classifier must expose the positive class 1 in classes_.")
    probabilities = estimator.predict_proba(X if design is None else design)
    _check_indices(X, probabilities)
    if np.shape(probabilities) != (len(X), 2):
        raise ValueError("predict_proba must return two columns and one row per sample.")
    probabilities = _prediction_values(probabilities, "Outcome predictions", 2)
    if np.any((probabilities < 0) | (probabilities > 1)):
        raise ValueError("Outcome predictions must be probabilities in [0, 1].")
    return probabilities[:, positive[0]]


def _ddr_features(X, prediction, method):
    """Append the first model's prediction to the second model's features."""
    if not isinstance(X, pd.DataFrame):
        return np.column_stack((X, prediction))
    features = _stringify_integer_columns(X).copy()
    name = method
    if isinstance(X.columns, pd.MultiIndex):
        name = (method,) + ('',) * (X.columns.nlevels - 1)
    features.insert(X.shape[1], name, prediction)
    return features


def _declares_allow_nan(estimator):
    # Only trust the template's own declaration, including for pipelines.
    try:
        if hasattr(_UpliftEstimator, '__sklearn_tags__'):
            from sklearn.utils import get_tags
            return get_tags(estimator).input_tags.allow_nan is True
        return estimator._get_tags().get('allow_nan') is True
    except (AttributeError, TypeError):
        return False


class TLearner(_UpliftEstimator):
    """Estimate each treatment's uplift relative to a shared control.

    Fit one model per group, including control. Subtract the control prediction
    from each active group's prediction. Use only pre-treatment features.

    Args:
        estimator (estimator or dict): A cloneable estimator for all groups or
            a dictionary with one estimator per observed label, including control.
            Use either classifiers with ``predict_proba`` or regressors with
            ``predict`` throughout. Each group gets its own clone.
        control (number or str): Control label in ``treatment``. Defaults to ``0``.
        method (str): ``'vanilla'`` (default) fits independent models. With one
            treatment and a control, ``'ddr_control'`` fits control first and
            ``'ddr_treatment'`` fits treatment first. The second model uses the
            first model's prediction as an extra feature named after the method
            for DataFrames. See the :ref:`User Guide <TwoModels>`.

    Attributes:
        treatment_labels_ (ndarray): Sorted labels of the non-control groups in
            the order of the columns returned by ``predict``.
        estimators_ (dict): Fitted models keyed by group label, including control.
        outcome_labels_ (ndarray): Control followed by active labels in
            the order returned by ``predict_outcomes``.
        control_ (number or str): Control label used during fit.
        method_ (str): Method used during fit.
        n_features_in_ (int): Number of features seen during fit.
        feature_names_in_ (ndarray): Feature names if all training columns are strings.

    Example::

        from sklearn.linear_model import LogisticRegression
        from sklift.models import TLearner

        model = TLearner(LogisticRegression(), control="No E-Mail")
        model.fit(X_train, y_train, treatment_train)
        effects = model.predict(X_test)
    """

    def __init__(self, estimator, *, control=0, method='vanilla'):
        self.estimator = estimator
        self.control = control
        self.method = method

    def _allows_nan(self):
        if isinstance(self.estimator, dict):
            return bool(self.estimator) and all(
                _declares_allow_nan(template) for template in self.estimator.values())
        return _declares_allow_nan(self.estimator)

    if hasattr(_UpliftEstimator, '__sklearn_tags__'):
        def __sklearn_tags__(self):
            tags = super().__sklearn_tags__()
            tags.input_tags.allow_nan = self._allows_nan()
            return tags
    else:
        def _more_tags(self):
            return {**super()._more_tags(), 'allow_nan': self._allows_nan()}

    def fit(self, X, y, treatment, *, sample_weight=None, fit_params_by_arm=None):
        """Fit one outcome model for each observed group.

        Args:
            X (ndarray or DataFrame): Training features of shape (n_samples, n_features).
            y (array-like): Finite numeric outcomes for regression. Classification
                requires both 0 and 1 with positive weight in each group.
            treatment (array-like): One assignment label per sample, either all
                strings or all numbers. Pandas inputs must share the same index.
            sample_weight (array-like, optional): One finite, non-negative weight
                per training row, with positive total weight in each group.
                Each model receives only the weights for its own rows.
            fit_params_by_arm (dict, optional): Map any subset of observed labels
                to keyword arguments passed unchanged to that group's estimator.
                Supply row weights separately via ``sample_weight``.

        Returns:
            object: self.

        Raises:
            ValueError: If the method is unknown, DDR has multiple treatments,
                inputs are misaligned, group labels are invalid, or the estimators
                mix classification and regression.
            TypeError: If an estimator or fit options do not meet the contract.
        """
        if self.method not in ('vanilla', 'ddr_control', 'ddr_treatment'):
            raise ValueError("method must be 'vanilla', 'ddr_control' or 'ddr_treatment'.")
        by_arm = isinstance(self.estimator, dict)
        templates = self.estimator.values() if by_arm else [self.estimator]
        modes = {_uses_regression(estimator) for estimator in templates}
        if len(modes) != 1:
            raise ValueError("Provide either all classifiers or all regressors.")
        regression = modes.pop()
        weights = _check_sample_weight(sample_weight, X, y, treatment)
        y, treatment, labels, control = _check_training_data(
            X, y, treatment, self.control, regression=regression)
        if self.method != 'vanilla' and len(labels) != 1:
            raise ValueError(
                f"method={self.method!r} requires one treatment and one control group. "
                "Use method='vanilla' for multiple treatments."
            )
        groups = (control, *labels)
        if by_arm and set(self.estimator) != set(groups):
            raise ValueError(
                "estimator must cover exactly the observed labels, including control."
            )
        options = {} if fit_params_by_arm is None else fit_params_by_arm
        if not isinstance(options, dict) or not all(isinstance(v, dict) for v in options.values()):
            raise TypeError("fit_params_by_arm must map labels to dictionaries.")
        if set(options).difference(groups):
            raise ValueError("fit_params_by_arm contains an unknown treatment label.")

        estimators = {}
        order = groups[::-1] if self.method == 'ddr_treatment' else groups
        for group in order:
            mask = treatment == np.asarray(_python_scalar(group), dtype=object)
            outcomes = y[mask]
            group_weights = None if weights is None else weights[mask]
            observed = outcomes if weights is None else outcomes[group_weights > 0]
            if not observed.size:
                raise ValueError(f"Group {group!r} needs positive total sample_weight.")
            if not regression and np.unique(observed).size != 2:
                raise ValueError(
                    f"Group {group!r} needs both 0 and 1 with positive sample_weight."
                )
            template = self.estimator[group] if by_arm else self.estimator
            features = X[mask]
            if self.method != 'vanilla' and estimators:
                prediction = _predict_outcome(estimators[order[0]], _copy_features(features))
                features = _ddr_features(features, prediction, self.method)
            estimators[group] = _fit_outcome(
                template, features, outcomes, group_weights, options.get(group))

        self.estimators_ = {group: estimators[group] for group in groups}
        self.method_ = self.method
        _set_fit_attributes(self, X, control, labels)
        return self

    def predict(self, X):
        """Estimate uplift for all active treatments.

        Args:
            X (ndarray or DataFrame): Features in the same order as during fit.

        Returns:
            ndarray: Effects of shape (n_samples, n_active_treatments) in
            ``treatment_labels_`` order. With one active treatment the shape is
            (n_samples, 1). Use ``model.predict(X)[:, 0]`` for a 1D array.
        """
        levels = self.predict_outcomes(X)
        return levels[:, 1:] - levels[:, :1]

    def predict_outcomes(self, X):
        """Predict the probability of class 1 or the numeric outcome under each action.

        Args:
            X (ndarray or DataFrame): Features in training order.

        Returns:
            ndarray: One row per sample, with control first and one column
            per active treatment. See ``outcome_labels_`` for the exact order.
        """
        _check_prediction_data(self, X)
        groups = self.outcome_labels_
        order = groups[::-1] if self.method_ == 'ddr_treatment' else groups
        outcomes = {}
        for group in order:
            if self.method_ != 'vanilla' and outcomes:
                features = _ddr_features(X, outcomes[order[0]], self.method_)
            else:
                features = _copy_features(X)
            outcomes[group] = _predict_outcome(self.estimators_[group], features)
            del features
        levels = np.column_stack([outcomes[group] for group in groups])
        # Preserve the first prediction's dtype in the DDR feature, then widen before subtraction.
        return levels.astype(float, copy=False)


def _prepare_features(X, method):
    """Keep DataFrame columns and let the dummy estimator handle categoricals."""
    if isinstance(X, pd.DataFrame):
        # sklearn rejects mixed column name types after adding named flags.
        if not all(isinstance(name, str) for name in X.columns):
            X = X.copy(deep=False)
            X.columns = X.columns.map(str)
        if method == 'dummy':
            return X
    dtypes = X.dtypes if isinstance(X, pd.DataFrame) else [X.dtype]
    if any(dtype.kind not in 'biuf' for dtype in dtypes):
        raise ValueError("X must contain real numeric features. Encode categorical columns first.")
    values = (X.to_numpy(dtype=float, na_value=np.nan) if isinstance(X, pd.DataFrame)
              else np.asarray(X, dtype=float))
    if not np.isfinite(values).all():
        raise ValueError("X must contain finite features.")
    return X if isinstance(X, pd.DataFrame) else values


def _design_matrix(X, indicators, method):
    """Append optional interaction blocks in treatment order, then the indicators."""
    n, p = X.shape
    k = indicators.shape[1]
    if isinstance(X, pd.DataFrame):
        names = ['treatment'] if k == 1 else [f'treatment_{i}' for i in range(k)]
        flags = pd.DataFrame(indicators.astype(int), columns=names, index=X.index)
        blocks = [X]
        if method == 'treatment_interaction':
            for name in names:
                block = X.mul(flags[name], axis=0)
                block.columns = [f'{col}_{name}_interaction' for col in X.columns]
                blocks.append(block)
        return pd.concat([*blocks, flags], axis=1, verify_integrity=True)
    if method == 'dummy':
        return np.column_stack((X, indicators))

    # Changing memory order can break tied predictions through BLAS rounding.
    design = np.empty_like(X, shape=(n, p + k * p + k), order='K')
    design[:, :p] = X
    blocks = design[:, p:-k].reshape(n, k, p)
    np.multiply(indicators[:, :, None], X[:, None, :], out=blocks)
    design[:, -k:] = indicators
    return design


class SLearner(_UpliftEstimator):
    """Estimate uplift for one or more treatments with a shared outcome model.

    Represent each active treatment by a separate indicator. The control has
    all indicators set to zero. With interactions, the model can learn
    a different feature coefficient for each treatment even with a linear
    decision function.

    Args:
        estimator (estimator): A cloneable classifier with ``predict_proba`` or
            a regressor with ``predict``. The estimator determines the outcome
            type even when the training values happen to be binary.
        control (number or str): Control label in ``treatment``. Defaults to ``0``.
        method (str): ``'dummy'`` (default) appends one indicator per active
            treatment. ``'treatment_interaction'`` inserts the products of
            each indicator and the original features before the indicators.
            Both the interaction blocks and the indicators follow
            ``treatment_labels_`` order. With p features and k active
            treatments, the interaction design has p + p*k + k columns.

    Attributes:
        treatment_labels_ (ndarray): Sorted active labels in prediction order.
        estimator_ (estimator): Model fitted on the augmented features.
        outcome_labels_ (ndarray): Control followed by active labels in
            the order returned by ``predict_outcomes``.
        control_ (number or str): Control label used during fit.
        method_ (str): Feature construction used during fit.
        n_features_in_ (int): Number of original features.
        feature_names_in_ (ndarray): Feature names if all training columns are strings.

    Example::

        from sklearn.linear_model import LogisticRegression
        from sklift.models import SLearner

        model = SLearner(LogisticRegression(), control="No E-Mail")
        model.fit(X_train, y_train, treatment_train)
        effects = model.predict(X_test)
    """

    def __init__(self, estimator, *, control=0, method='dummy'):
        self.estimator = estimator
        self.control = control
        self.method = method

    def fit(self, X, y, treatment, *, sample_weight=None, estimator_fit_params=None):
        """Fit a single outcome model using all treatment and control rows.

        Args:
            X (ndarray or DataFrame): Pre-treatment features. Arrays and interactions
                require finite numeric features. With ``dummy``, DataFrames may
                include categorical features supported by the estimator. Column names
                are converted to strings and must remain unique after adding flags
                and interaction terms.
            y (array-like): Finite numeric outcomes for regression. Classification
                requires both 0 and 1 with positive weight in the full sample.
            treatment (array-like): Assignment labels, all strings or all
                numbers. Pandas inputs must share the same index.
            sample_weight (array-like, optional): One finite, non-negative weight
                per row, with positive total weight in each group.
            estimator_fit_params (dict, optional): Additional keyword arguments for
                the estimator's ``fit``, passed unchanged. Supply weights separately.

        Returns:
            object: self.

        Raises:
            ValueError: If the method is unknown, the control is missing,
                or the features or labels are invalid or misaligned.
            TypeError: If the estimator cannot predict probabilities or numeric outcomes.
        """
        if self.method not in ('dummy', 'treatment_interaction'):
            raise ValueError("method must be 'dummy' or 'treatment_interaction'.")
        regression = _uses_regression(self.estimator)
        weights = _check_sample_weight(sample_weight, X, y, treatment)
        y, treatment, labels, control = _check_training_data(
            X, y, treatment, self.control, regression=regression)
        if weights is not None:
            if len(set(treatment[weights > 0])) != len(labels) + 1:
                raise ValueError("Each group needs positive total sample_weight.")
            if not regression and np.unique(y[weights > 0]).size != 2:
                raise ValueError("Both 0 and 1 need positive sample_weight.")
        indicators = treatment[:, None] == labels
        design = _design_matrix(_prepare_features(X, self.method), indicators, self.method)
        # A target transformer can modify the original float64 outcomes in place.
        if regression:
            y = y.copy()
        self.estimator_ = _fit_outcome(self.estimator, design, y, weights, estimator_fit_params)
        self.method_ = self.method
        _set_fit_attributes(self, X, control, labels)
        return self

    def predict(self, X):
        """Subtract the control prediction from each active treatment prediction.

        Args:
            X (ndarray or DataFrame): Features in the training order.

        Returns:
            ndarray: Effects of shape (n_samples, n_active_treatments) in
            ``treatment_labels_`` order. With one active treatment the shape is
            (n_samples, 1). Use ``model.predict(X)[:, 0]`` for a 1D array.
        """
        levels = self.predict_outcomes(X)
        return levels[:, 1:] - levels[:, :1]

    def predict_outcomes(self, X):
        """Predict the probability of class 1 or the numeric outcome under each action.

        Args:
            X (ndarray or DataFrame): Features in training order.

        Returns:
            ndarray: One row per sample, with control first and one column
            per active treatment. See ``outcome_labels_`` for the exact order.
        """
        _check_prediction_data(self, X)
        features = _prepare_features(X, self.method_)
        indicators = np.zeros((len(X), len(self.treatment_labels_)), dtype=bool)

        def outcome():
            design = _design_matrix(features, indicators, self.method_)
            return _predict_outcome(self.estimator_, X, design=design)

        levels = np.empty((len(X), len(self.outcome_labels_)))
        levels[:, 0] = outcome()
        for i in range(indicators.shape[1]):
            indicators[:, i] = True
            levels[:, i + 1] = outcome()
            indicators[:, i] = False
        return levels
