"""Uplift models for mutually exclusive treatment groups."""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, clone, is_regressor
from sklearn.utils.validation import check_consistent_length, check_is_fitted

from ..metrics.policy import _assignment_probabilities
from ..utils._validation import _check_indices, _check_labels, _python_scalar


def _check_features(X):
    if not isinstance(X, (np.ndarray, pd.DataFrame)):
        raise TypeError("X must be a numpy.ndarray or pandas.DataFrame.")
    if np.ma.is_masked(X):
        raise ValueError("X cannot contain masked features.")
    if X.ndim != 2 or not all(X.shape):
        raise ValueError("X must be a non-empty two-dimensional array.")
    if isinstance(X, pd.DataFrame) and not X.columns.is_unique:
        raise ValueError("X must have unique columns.")


def _check_training_data(X, y, treatment, control):
    _check_features(X)
    _check_indices(X, y, treatment)
    y = _check_labels(y, 'y')
    assignments = _check_labels(treatment, 'treatment')
    check_consistent_length(X, y, assignments)
    if not np.isin(y, [0, 1]).all() or np.unique(y).size != 2:
        raise ValueError("y must contain both 0 and 1 and no other values.")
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
    return y.astype(int), assignments, np.sort(groups[~is_control]), groups[is_control][0]


def _encode_treatment(treatment, control, labels):
    """Encode even fractional labels as classes, with control at column zero."""
    groups = [_python_scalar(label) for label in (control, *labels)]
    positions = {label: j for j, label in enumerate(groups)}
    return groups, np.array([positions[label] for label in treatment])


def _cross_fit_strata(y, codes, n_groups, cv):
    """Keep both outcomes from each group represented in every fold."""
    if not isinstance(cv, (int, np.integer)) or cv < 2:
        raise ValueError("cv must be an integer of at least 2.")
    strata = 2 * codes + y
    if np.bincount(strata, minlength=2 * n_groups).min() < cv:
        raise ValueError("Each group needs at least cv examples of both 0 and 1.")
    return strata


def _rows(X, indices):
    return X.iloc[indices] if isinstance(X, pd.DataFrame) else X[indices]


def _check_group_propensity(propensity, n, groups):
    """Require support for every contrast on every row."""
    probabilities, columns = _assignment_probabilities(propensity, n)
    if columns.keys() != set(groups):
        raise ValueError("The propensity labels must match all treatment groups, including control.")
    if (probabilities <= 0).any():
        raise ValueError("Each group needs positive propensity on every row.")
    return probabilities, columns


def _ordered_propensity(propensity, n, groups):
    # Reorder a common allocation just once, before broadcasting to all rows.
    rows = 1 if isinstance(propensity, dict) else n
    probabilities, columns = _check_group_propensity(propensity, rows, groups)
    ordered = probabilities[:, [columns[group] for group in groups]]
    return ordered if rows == n else np.broadcast_to(ordered, (n, len(groups)))


def _predict_propensity(classifier, X):
    """Label assignment probabilities in the classifier's own class order."""
    probabilities = classifier.predict_proba(X)
    _check_indices(X, probabilities)
    if np.shape(probabilities) != (len(X), len(classifier.classes_)):
        raise ValueError("Expected one propensity per row and classifier class.")
    predicted = pd.DataFrame(probabilities)
    predicted.columns = classifier.classes_
    return predicted


def _check_effect_estimator(estimator):
    if not callable(getattr(estimator, 'predict', None)) or not is_regressor(estimator):
        raise TypeError("effect_estimator must be a regressor with predict.")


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
            not isinstance(X, pd.DataFrame) or not X.columns.equals(model._columns)):
        raise ValueError("X must have the same columns in the same order as during fit.")


def _fit_classifier(estimator, X, y):
    if not callable(getattr(estimator, 'predict_proba', None)):
        raise TypeError("estimator must implement predict_proba.")
    return clone(estimator).fit(X, y)


def _fit_group_classifier(estimator, X, y, group):
    if np.unique(y).size != 2:
        raise ValueError(f"Group {group!r} must contain both 0 and 1 in y.")
    return _fit_classifier(estimator, X, y)


def _positive_probability(estimator, X):
    classes = np.asarray(estimator.classes_)
    positive = np.flatnonzero(classes == 1)
    if classes.shape != (2,) or positive.size != 1:
        raise ValueError("The fitted classifier must expose the positive class 1 in classes_.")
    probabilities = estimator.predict_proba(X)
    _check_indices(X, probabilities)
    probabilities = np.asarray(probabilities, dtype=float)
    if probabilities.shape != (len(X), 2):
        raise ValueError("predict_proba must return two columns and one row per sample.")
    return probabilities[:, positive[0]]


def _predict_outcome(classifier, X):
    probabilities = _positive_probability(classifier, X)
    if not np.all((0 <= probabilities) & (probabilities <= 1)):
        raise ValueError("Outcome predictions must be probabilities in [0, 1].")
    return probabilities


def _predict_effect(regressor, X):
    values = regressor.predict(X)
    _check_indices(X, values)
    values = np.asarray(values, dtype=float)
    if values.shape not in ((len(X),), (len(X), 1)) or not np.isfinite(values).all():
        raise ValueError("Each effect regressor must predict one finite value per row.")
    return values.ravel()


class MultiTreatmentTLearner(BaseEstimator):
    """Estimate each treatment's uplift relative to a shared control.

    Fit one classifier per group, including the control. For each active group
    subtract the control probability of a positive outcome from that group's
    probability. Include only features observed before treatment assignment.

    Args:
        estimator (classifier): A cloneable classifier implementing ``predict_proba``.
        control (number or str): Label of the control group in ``treatment``.

    Attributes:
        treatment_labels_ (ndarray): Sorted labels of the non-control groups in
            the order of the columns returned by ``predict``.
        estimators_ (dict): Fitted classifiers keyed by group label, including control.
        outcome_labels_ (ndarray): Control followed by active labels in
            the order returned by ``predict_outcomes``.
        control_ (number or str): Control label used during fit.
        n_features_in_ (int): Number of features seen during fit.
        feature_names_in_ (ndarray): Feature names if all training columns are strings.

    Example::

        from sklearn.linear_model import LogisticRegression
        from sklift.models import MultiTreatmentTLearner

        model = MultiTreatmentTLearner(LogisticRegression(), control="No E-Mail")
        model.fit(X_train, y_train, treatment_train)
        effects = model.predict(X_test)
    """

    def __init__(self, estimator, *, control):
        self.estimator = estimator
        self.control = control

    def fit(self, X, y, treatment):
        """Fit one clone of the base classifier per observed group.

        Args:
            X (ndarray or DataFrame): Training features of shape (n_samples, n_features).
            y (array-like): Binary outcomes, with both 0 and 1 in each group.
            treatment (array-like): One assignment label per sample, either all
                strings or all numbers. Pandas inputs must share the same index.

        Returns:
            object: self.

        Raises:
            ValueError: If the inputs are misaligned, the control is missing,
                or the labels do not meet the requirements above.
            TypeError: If the estimator does not implement ``predict_proba``.
        """
        y, treatment, labels, control = _check_training_data(X, y, treatment, self.control)
        estimators = {}
        for group in (control, *labels):
            mask = treatment == np.asarray(_python_scalar(group), dtype=object)
            estimators[group] = _fit_group_classifier(self.estimator, X[mask], y[mask], group)

        self.estimators_ = estimators
        _set_fit_attributes(self, X, control, labels)
        return self

    def predict(self, X):
        """Estimate uplift for all active treatments.

        Args:
            X (ndarray or DataFrame): Features in the same order as during fit.

        Returns:
            ndarray: Effects of shape (n_samples, n_treatments), ordered by
            ``treatment_labels_``. One active group yields a single-column matrix.
        """
        levels = self.predict_outcomes(X)
        return levels[:, 1:] - levels[:, :1]

    def predict_outcomes(self, X):
        """Predict the probability of outcome 1 under each action.

        Args:
            X (ndarray or DataFrame): Features in training order.

        Returns:
            ndarray: One row per sample, with control first and one column
            per active treatment. See ``outcome_labels_`` for the exact order.
        """
        _check_prediction_data(self, X)
        return np.column_stack([
            _positive_probability(self.estimators_[group], X)
            for group in self.outcome_labels_
        ])


def _numeric_features(X):
    """Convert real, already encoded features to a dense array."""
    dtypes = X.dtypes if isinstance(X, pd.DataFrame) else [X.dtype]
    if any(dtype.kind not in 'biuf' for dtype in dtypes):
        raise ValueError("X must contain real numeric features. Encode categorical columns first.")
    values = (X.to_numpy(dtype=float, na_value=np.nan) if isinstance(X, pd.DataFrame)
              else np.asarray(X, dtype=float))
    if not np.isfinite(values).all():
        raise ValueError("X must contain finite features.")
    return values


def _design_matrix(X, indicators, method):
    """Append optional interaction blocks in treatment order, then the indicators."""
    if method == 'dummy':
        return np.column_stack((X, indicators))

    n, p = X.shape
    k = indicators.shape[1]
    design = np.empty((n, p + k * p + k))
    design[:, :p] = X
    blocks = design[:, p:-k].reshape(n, k, p)
    np.multiply(indicators[:, :, None], X[:, None, :], out=blocks)
    design[:, -k:] = indicators
    return design


class MultiTreatmentSLearner(BaseEstimator):
    """Estimate uplift for multiple treatments with one shared classifier.

    Represent each active treatment by a separate indicator. The control has
    all indicators set to zero. With interactions, the classifier can learn
    a different feature coefficient for each treatment even with a linear
    decision function.

    Args:
        estimator (classifier): A cloneable classifier implementing
            ``predict_proba``. It receives a dense numeric array.
        control (number or str): Label of the control group in ``treatment``.
        method (str): ``'dummy'`` (default) appends one indicator per active
            treatment. ``'treatment_interaction'`` inserts the products of
            each indicator and the original features before the indicators.
            Both the interaction blocks and the indicators follow
            ``treatment_labels_`` order. With p features and k active
            treatments, the interaction design has p + p*k + k columns.

    Attributes:
        treatment_labels_ (ndarray): Sorted active labels in prediction order.
        estimator_ (classifier): Classifier fitted on the augmented features.
        outcome_labels_ (ndarray): Control followed by active labels in
            the order returned by ``predict_outcomes``.
        control_ (number or str): Control label used during fit.
        method_ (str): Feature construction used during fit.
        n_features_in_ (int): Number of original features.
        feature_names_in_ (ndarray): Feature names if all training columns are strings.

    Example::

        from sklearn.linear_model import LogisticRegression
        from sklift.models import MultiTreatmentSLearner

        model = MultiTreatmentSLearner(LogisticRegression(), control="No E-Mail")
        model.fit(X_train, y_train, treatment_train)
        effects = model.predict(X_test)
    """

    def __init__(self, estimator, *, control, method='dummy'):
        self.estimator = estimator
        self.control = control
        self.method = method

    def fit(self, X, y, treatment):
        """Fit a single classifier using all treatment and control rows.

        Args:
            X (ndarray or DataFrame): Finite numeric features measured before
                treatment, of shape (n_samples, n_features).
            y (array-like): Binary outcomes, with both 0 and 1 in the full sample.
            treatment (array-like): Assignment labels, all strings or all
                numbers. Pandas inputs must share the same index.

        Returns:
            object: self.

        Raises:
            ValueError: If the method is unknown, the control is missing,
                or the features or labels are invalid or misaligned.
            TypeError: If the estimator does not implement ``predict_proba``.
        """
        if self.method not in ('dummy', 'treatment_interaction'):
            raise ValueError("method must be 'dummy' or 'treatment_interaction'.")
        y, treatment, labels, control = _check_training_data(X, y, treatment, self.control)
        indicators = treatment[:, None] == labels
        design = _design_matrix(_numeric_features(X), indicators, self.method)
        self.estimator_ = _fit_classifier(self.estimator, design, y)
        self.method_ = self.method
        _set_fit_attributes(self, X, control, labels)
        return self

    def predict(self, X):
        """Subtract the control probability from each active treatment probability.

        Args:
            X (ndarray or DataFrame): Numeric features in the training order.

        Returns:
            ndarray: Effects of shape (n_samples, n_treatments), ordered by
            ``treatment_labels_``. A single treatment retains its column dimension.
        """
        levels = self.predict_outcomes(X)
        return levels[:, 1:] - levels[:, :1]

    def predict_outcomes(self, X):
        """Predict the probability of outcome 1 under each action.

        Args:
            X (ndarray or DataFrame): Features in training order.

        Returns:
            ndarray: One row per sample, with control first and one column
            per active treatment. See ``outcome_labels_`` for the exact order.
        """
        _check_prediction_data(self, X)
        features = _numeric_features(X)
        indicators = np.zeros((len(X), len(self.treatment_labels_)), dtype=bool)

        def probability():
            design = _design_matrix(features, indicators, self.method_)
            return _positive_probability(self.estimator_, design)

        levels = np.empty((len(X), len(self.outcome_labels_)))
        levels[:, 0] = probability()
        for i in range(indicators.shape[1]):
            indicators[:, i] = True
            levels[:, i + 1] = probability()
            indicators[:, i] = False
        return levels
