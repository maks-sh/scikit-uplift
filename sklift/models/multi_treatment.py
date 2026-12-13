"""Uplift models for mutually exclusive treatment groups."""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, clone
from sklearn.utils.validation import check_consistent_length, check_is_fitted


def _check_indices(*arrays):
    """Require the same row order for all indexed inputs."""
    indices = [a.index for a in arrays if isinstance(a, (pd.Series, pd.DataFrame))]
    if any(not index.equals(indices[0]) for index in indices[1:]):
        raise ValueError("Pandas indices must match in the same order.")


def _python_scalar(label):
    """Use Python equality so NumPy does not round mixed numeric labels."""
    return label.item() if isinstance(label, np.generic) else label


def _check_labels(values, name):
    """Keep labels as objects so mixed strings and numbers are not coerced."""
    if np.ma.is_masked(values):
        raise ValueError(f"{name} cannot contain masked labels.")
    if isinstance(values, np.ndarray) and values.dtype.kind in 'mM':
        raise ValueError(f"{name} must contain only strings or numbers.")
    labels = np.asarray(values, dtype=object)
    if labels.ndim != 1 or not labels.size:
        raise ValueError(f"{name} must be a non-empty one-dimensional array.")
    if pd.isna(labels).any():
        raise ValueError(f"{name} cannot contain missing labels.")
    kind = pd.api.types.infer_dtype(labels, skipna=False)
    if kind not in ('string', 'boolean', 'integer', 'floating', 'mixed-integer-float'):
        raise ValueError(f"{name} must contain only strings or numbers.")
    if kind in ('floating', 'mixed-integer-float') and not np.isfinite(labels.astype(float)).all():
        raise ValueError(f"{name} must contain finite labels.")
    # Mixed NumPy scalars can compare equal after implicit rounding, e.g.
    # float32(1.1) and float64(1.1). Use their exact Python values for masks.
    if kind in ('integer', 'floating', 'mixed-integer-float') and (
            not isinstance(values, np.ndarray) or values.dtype.kind == 'O'):
        labels = np.array([_python_scalar(v) for v in labels], dtype=object)
    return labels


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


def _set_fit_attributes(model, X, control, labels):
    """Record the feature order and the two prediction column orders."""
    model.control_ = control
    model.treatment_labels_ = labels
    model.outcome_labels_ = np.empty(len(labels) + 1, dtype=labels.dtype)
    model.outcome_labels_[0], model.outcome_labels_[1:] = control, labels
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


def _positive_probability(estimator, X):
    classes = np.asarray(estimator.classes_)
    positive = np.flatnonzero(classes == 1)
    if classes.shape != (2,) or positive.size != 1:
        raise ValueError("The fitted classifier must expose the positive class 1 in classes_.")
    probabilities = np.asarray(estimator.predict_proba(X), dtype=float)
    if probabilities.shape != (len(X), 2):
        raise ValueError("predict_proba must return two columns and one row per sample.")
    return probabilities[:, positive[0]]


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
            outcomes = y[mask]
            if np.unique(outcomes).size != 2:
                raise ValueError(f"Group {group!r} must contain both 0 and 1 in y.")
            estimators[group] = _fit_classifier(self.estimator, X[mask], outcomes)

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
    """Append indicators and optionally one block of interactions per active arm."""
    if method == 'dummy':
        return np.column_stack((X, indicators))

    n, p = X.shape
    k = indicators.shape[1]
    design = np.empty((n, p + k + k * p))
    design[:, :p] = X
    design[:, p:p + k] = indicators
    blocks = design[:, p + k:].reshape(n, k, p)
    np.multiply(indicators[:, :, None], X[:, None, :], out=blocks)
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
        method (str): ``'dummy'`` appends one indicator per active treatment.
            ``'treatment_interaction'`` (default) also appends the products
            of each indicator with each original feature. With p features
            and k active treatments this produces p + k + p*k columns.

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

    def __init__(self, estimator, *, control, method='treatment_interaction'):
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
