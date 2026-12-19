"""Pairwise X-learning for multiple treatments with one shared control."""

import numpy as np
from sklearn.base import BaseEstimator, clone

from ..utils._validation import _check_indices, _python_scalar
from .multi_treatment import (
    _check_effect_estimator, _check_group_propensity, _check_prediction_data,
    _check_training_data, _encode_treatment, _fit_classifier, _fit_group_classifier,
    _positive_probability, _predict_propensity, _set_feature_info,
)


def _impute(classifier, X):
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


def _ordered_propensity(propensity, n, groups):
    probabilities, columns = _check_group_propensity(propensity, n, groups)
    return probabilities[:, [columns[group] for group in groups]]


class MultiTreatmentXLearner(BaseEstimator):
    """Estimate uplift with two effect regressors per treatment against a shared control.

    For each active treatment, impute the missing outcome using the classifier
    trained on the opposite group. Fit separate regressors to the resulting
    differences on control and treated rows. At prediction time, weight the
    control-row regressor by the chance of treatment within the pair, and the
    treated-row regressor by the chance of control within the pair.

    Supply assignment probabilities once. Use a common allocation in ``fit``,
    row-specific probabilities in ``predict``, or a ``propensity_estimator``.

    Args:
        outcome_estimator (classifier): Cloneable binary classifier with
            ``predict_proba``. One clone is fitted per group, including control.
        effect_estimator (regressor): Cloneable regressor for the imputed effects.
        control (number or str): Label of the control group in ``treatment``.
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

    def __init__(self, outcome_estimator, effect_estimator, *, control, propensity_estimator=None):
        self.outcome_estimator = outcome_estimator
        self.effect_estimator = effect_estimator
        self.control = control
        self.propensity_estimator = propensity_estimator

    def fit(self, X, y, treatment, *, propensity=None):
        """Fit one outcome classifier per group and two regressors per contrast.

        Args:
            X (ndarray or DataFrame): Features observed before assignment.
            y (array-like): Binary outcomes with both 0 and 1 in each group.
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
        y, treatment, labels, control = _check_training_data(X, y, treatment, self.control)
        _check_effect_estimator(self.effect_estimator)
        groups, codes = _encode_treatment(treatment, control, labels)
        known = None
        classifier = None
        if propensity is not None:
            if self.propensity_estimator is not None:
                raise ValueError("Supply only one of propensity and propensity_estimator.")
            if not isinstance(propensity, dict):
                raise ValueError("Use a propensity dict in fit or pass row probabilities to predict.")
            known = _ordered_propensity(propensity, 1, groups)[0]
        elif self.propensity_estimator is not None:
            classifier = _fit_classifier(self.propensity_estimator, X, codes)

        mask = codes == 0
        X_control, y_control = X[mask], y[mask]
        baseline = _fit_group_classifier(self.outcome_estimator, X_control, y_control, control)
        estimators = {}
        for j, label in enumerate(labels, start=1):
            mask = codes == j
            X_treated, y_treated = X[mask], y[mask]
            active = _fit_group_classifier(self.outcome_estimator, X_treated, y_treated, label)

            # Both targets point from control to treatment. Only the observed side changes.
            on_control = _impute(active, X_control) - y_control
            on_treated = y_treated - _impute(baseline, X_treated)
            estimators[label] = (
                clone(self.effect_estimator).fit(X_control, on_control),
                clone(self.effect_estimator).fit(X_treated, on_treated),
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
            ndarray: Effects of shape (n_samples, n_treatments), ordered by
            ``treatment_labels_``. Regression estimates can fall outside [-1, 1].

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
            predicted = _predict_propensity(self.propensity_estimator_, X)
            p = _ordered_propensity(predicted, len(X), range(len(self.treatment_labels_) + 1))
        elif self.propensity_ is not None:
            p = self.propensity_[None, :]
        else:
            raise ValueError("Supply propensity to fit or predict, or use a propensity_estimator.")

        effects = np.empty((len(X), len(self.treatment_labels_)))
        for j, label in enumerate(self.treatment_labels_):
            on_control, on_treated = self.estimators_[label]
            pair = p[:, 0] + p[:, j + 1]
            effects[:, j] = (
                (p[:, j + 1] / pair) * _predict_effect(on_control, X)
                + (p[:, 0] / pair) * _predict_effect(on_treated, X)
            )
        return effects
