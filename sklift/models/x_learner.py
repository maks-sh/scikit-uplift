"""Pairwise X-learning for multiple treatments with one shared control."""

import numpy as np
from sklearn.base import clone

from ..utils._validation import _check_indices, _python_scalar
from ._base import _UpliftEstimator, _declares_allow_nan
from ._effect import (
    _check_effect_estimator, _encode_treatment, _ordered_propensity,
    _predict_effect, _predict_outcome, _predict_propensity,
)
from .multi_treatment import (
    _check_prediction_data, _check_training_data, _copy_features, _fit_classifier,
    _set_feature_info, _uses_regression,
)


def _fit_group_outcome(estimator, X, y, group, regression):
    if not regression and np.unique(y).size != 2:
        raise ValueError(f"Group {group!r} must contain both 0 and 1 in y.")
    # A target transformer may work in place. Keep y intact for imputation.
    return clone(estimator).fit(X, y.copy())


class XLearner(_UpliftEstimator):
    """Estimate uplift with two effect regressors per treatment against a shared control.

    For each active treatment, impute the missing outcome using the model
    trained on the opposite group. Fit separate regressors to the resulting
    differences on control and treated rows. At prediction time, weight the
    control-row regressor by the chance of treatment within the pair, and the
    treated-row regressor by the chance of control within the pair.

    Supply assignment probabilities once. Use a common allocation in ``fit``,
    row-specific probabilities in ``predict``, or a ``propensity_estimator``.

    Args:
        outcome_estimator (estimator): A classifier with ``predict_proba`` for binary
            outcomes or a regressor with ``predict`` for numeric outcomes. A regressor
            uses ``predict`` even if it also implements ``predict_proba`` or the
            observed values are all zeros and ones.
            One clone is fitted per group, including control.
        effect_estimator (regressor): Cloneable regressor for the imputed effects.
        control (number or str): Control label in ``treatment``. Defaults to ``0``.
        propensity_estimator (classifier, optional): Cloneable classifier with
            ``predict_proba`` that estimates assignment probabilities for all
            groups from the features. Leave unset for known probabilities.

    Attributes:
        treatment_labels_ (ndarray): Sorted active labels in prediction order.
        control_ (number or str): Reference label used in training.
        estimators_ (dict): Pair of effect regressors per active label, fitted
            on control rows and treated rows, respectively.
        propensity_estimator_ (classifier or None): Fitted assignment classifier.
            Class 0 represents control, followed by the active labels in order.
        propensity_ (ndarray or None): Common assignment probabilities supplied
            to ``fit``, with control first, followed by the active labels in order.
        n_features_in_ (int): Number of features seen during fit.
        feature_names_in_ (ndarray): Feature names if all training columns are strings.
    """

    def __init__(self, outcome_estimator, effect_estimator, *, control=0,
                 propensity_estimator=None):
        self.outcome_estimator = outcome_estimator
        self.effect_estimator = effect_estimator
        self.control = control
        self.propensity_estimator = propensity_estimator

    def _allows_nan(self):
        return (_declares_allow_nan(self.outcome_estimator)
                and _declares_allow_nan(self.effect_estimator)
                and (self.propensity_estimator is None
                     or _declares_allow_nan(self.propensity_estimator)))

    def fit(self, X, y, treatment, *, propensity=None):
        """Fit one outcome model per group and two regressors per contrast.

        Args:
            X (ndarray or DataFrame): Features observed before assignment.
            y (array-like): One outcome per row. A classifier needs both 0 and 1
                in each group. A regressor accepts finite numeric outcomes.
            treatment (array-like): One assignment per row, all strings or all
                numbers. Pandas inputs must have the same index in the same order.
            propensity (dict, optional): Common assignment probabilities keyed by
                group, including control. They must be positive and sum to one.
                If probabilities vary by row, pass them to ``predict`` instead.

        Returns:
            object: self.

        Raises:
            ValueError: If groups, outcomes, row alignment or probabilities are invalid.
            TypeError: If an estimator does not support its role.
        """
        regression = _uses_regression(self.outcome_estimator)
        y, treatment, labels, control = _check_training_data(
            X, y, treatment, self.control, regression=regression)
        _check_effect_estimator(self.effect_estimator)
        groups, codes = _encode_treatment(treatment, control, labels)
        known = None
        classifier = None
        if propensity is not None:
            if self.propensity_estimator is not None:
                raise ValueError("Supply only one of propensity and propensity_estimator.")
            if not isinstance(propensity, dict):
                raise ValueError(
                    "Use a propensity dict in fit or pass row probabilities to predict."
                )
            known = _ordered_propensity(propensity, 1, groups)[0]
        elif self.propensity_estimator is not None:
            classifier = _fit_classifier(self.propensity_estimator, _copy_features(X), codes)

        # Each fit and prediction needs the original features, even with in-place preprocessing.
        control_rows = codes == 0
        y_control = y[control_rows]
        baseline = _fit_group_outcome(
            self.outcome_estimator, X[control_rows], y_control, control, regression)
        estimators = {}
        for j, label in enumerate(labels, start=1):
            mask = codes == j
            y_treated = y[mask]
            active = _fit_group_outcome(
                self.outcome_estimator, X[mask], y_treated, label, regression
            )

            # Both targets point from control to treatment. Only the observed side changes.
            treated_mean = _predict_outcome(active, X[control_rows], regression)
            control_mean = _predict_outcome(baseline, X[mask], regression)
            with np.errstate(over="ignore"):
                on_control = treated_mean - y_control
                on_treated = y_treated - control_mean
            if regression and not (
                    np.isfinite(on_control).all() and np.isfinite(on_treated).all()):
                raise ValueError("Non-finite X targets. Check outcomes and predictions.")
            estimators[label] = (
                clone(self.effect_estimator).fit(X[control_rows], on_control),
                clone(self.effect_estimator).fit(X[mask], on_treated),
            )

        self.estimators_ = estimators
        self.propensity_ = known
        self.propensity_estimator_ = classifier
        self.treatment_labels_ = labels
        self.control_ = control
        _set_feature_info(self, X)
        return self

    def predict(self, X, *, propensity=None):
        """Combine the two effect estimates for each treatment and customer.

        Args:
            X (ndarray or DataFrame): Features in training order.
            propensity (dict or DataFrame, optional): Assignment probabilities
                for the prediction rows. Required only if neither a common
                allocation nor an assignment classifier was supplied during fit.
                Include all groups, with positive probabilities summing to one.
                DataFrame rows must follow X, with the same index if X is pandas.

        Returns:
            ndarray: Effects of shape (n_samples, n_active_treatments) in
            ``treatment_labels_`` order. A single active treatment gives
            (n_samples, 1). Effects are in outcome units and can fall outside [-1, 1].

        Raises:
            ValueError: If the features, probabilities or regressor outputs are
                invalid, or assignment probabilities are missing or supplied twice.
        """
        _check_prediction_data(self, X)
        if propensity is not None:
            if self.propensity_ is not None or self.propensity_estimator_ is not None:
                raise ValueError("Assignment probabilities were already specified during fit.")
            _check_indices(X, propensity)
            groups = [_python_scalar(label) for label in (self.control_, *self.treatment_labels_)]
            p = _ordered_propensity(propensity, len(X), groups)
        elif self.propensity_estimator_ is not None:
            predicted = _predict_propensity(self.propensity_estimator_, _copy_features(X))
            p = _ordered_propensity(predicted, len(X), range(len(self.treatment_labels_) + 1))
        elif self.propensity_ is not None:
            p = self.propensity_[None, :]
        else:
            raise ValueError("Supply propensity to fit or predict, or use a propensity_estimator.")

        effects = np.empty((len(X), len(self.treatment_labels_)))
        for j, label in enumerate(self.treatment_labels_):
            on_control, on_treated = self.estimators_[label]
            pair = p[:, 0] + p[:, j + 1]
            left = _predict_effect(on_control, X)
            right = _predict_effect(on_treated, X)
            with np.errstate(over="ignore"):
                effects[:, j] = (p[:, j + 1] / pair) * left + (p[:, 0] / pair) * right
            # Even a convex sum can round past float64 max. Only same-sign
            # values overflow here, so their difference is representable.
            overflow = np.isinf(effects[:, j])
            if overflow.any():
                weight = np.broadcast_to(p[:, 0] / pair, left.shape)[overflow]
                effects[overflow, j] = left[overflow] + weight * (right[overflow] - left[overflow])
        return effects
