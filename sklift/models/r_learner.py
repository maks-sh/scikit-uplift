"""Cross-fitted R-learning for each treatment against a shared control."""

import numpy as np
from sklearn.base import BaseEstimator, clone
from sklearn.model_selection import StratifiedKFold
from sklearn.utils.validation import has_fit_parameter

from ..utils._validation import _check_indices
from .multi_treatment import (
    _check_effect_estimator, _check_prediction_data, _check_training_data,
    _cross_fit_strata, _encode_treatment, _fit_classifier, _ordered_propensity,
    _predict_effect, _predict_outcome, _predict_propensity, _rows, _set_feature_info,
)


class MultiTreatmentRLearner(BaseEstimator):
    """Estimate each treatment's uplift by regressing residuals within a pair.

    For each treatment, pool its rows with the control rows. Predict the
    outcome from the features alone. Subtract this prediction from the
    outcome and the within-pair treatment probability from the treatment
    indicator. Each fitted classifier predicts only on held-out folds.

    With outcome residual u and treatment residual v, fit an effect regressor
    to u / v with sample weights v squared. For squared error this minimizes
    the R-loss, the sum of squared differences between u and v times uplift.
    Only the fitted effect regressors are needed at prediction time.

    Args:
        outcome_estimator (classifier): Cloneable binary classifier with
            ``predict_proba``. One clone is fitted per pair and fold.
        effect_estimator (regressor): Cloneable squared-error regressor with
            an explicit ``sample_weight`` parameter in ``fit``.
        control (number or str): Label of the control group in ``treatment``.
        propensity_estimator (classifier, optional): Binary classifier with
            ``predict_proba`` to estimate assignment within each pair and fold.
            Leave unset when passing known probabilities to ``fit``.
        cv (int): Number of shuffled folds stratified by assignment and outcome.
        random_state (int, optional): Seed for the folds. Set seeds on the
            base estimators separately.

    Attributes:
        treatment_labels_ (ndarray): Sorted active labels in prediction order.
        control_ (number or str): Control label used during fit.
        estimators_ (dict): Fitted effect regressors keyed by active label.
        n_features_in_ (int): Number of training features.
        feature_names_in_ (ndarray): Feature names if all training columns are strings.
    """

    def __init__(self, outcome_estimator, effect_estimator, *, control,
                 propensity_estimator=None, cv=2, random_state=None):
        self.outcome_estimator = outcome_estimator
        self.effect_estimator = effect_estimator
        self.control = control
        self.propensity_estimator = propensity_estimator
        self.cv = cv
        self.random_state = random_state

    def _fit_pair(self, X, y, treated, strata, known):
        folds = StratifiedKFold(self.cv, shuffle=True, random_state=self.random_state)
        outcome_residual = np.empty(len(y))
        p = np.empty((len(y), 2)) if known is None else known
        for train, valid in folds.split(X, strata):
            X_train, X_valid = _rows(X, train), _rows(X, valid)
            outcome = _fit_classifier(self.outcome_estimator, X_train, y[train])
            outcome_residual[valid] = y[valid] - _predict_outcome(outcome, X_valid)
            if known is None:
                assignment = _fit_classifier(self.propensity_estimator, X_train, treated[train])
                predicted = _predict_propensity(assignment, X_valid)
                p[valid] = _ordered_propensity(predicted, len(valid), [0, 1])

        # W - P(W=1 | X, pair). Use the opposite arm's probability directly
        # so a very small control probability survives rounding on treated rows.
        treatment_residual = np.where(treated, p[:, 0], -p[:, 1]) / p.sum(axis=1)
        with np.errstate(over='ignore', under='ignore', divide='ignore', invalid='ignore'):
            target = outcome_residual / treatment_residual
            weights = treatment_residual ** 2
        if not np.isfinite(target).all() or (weights == 0).any():
            raise ValueError("Non-finite R targets or zero weights. Check propensity values.")
        return clone(self.effect_estimator).fit(X, target, sample_weight=weights)

    def fit(self, X, y, treatment, *, propensity=None):
        """Cross-fit residuals and fit one weighted regressor per treatment.

        Args:
            X (ndarray or DataFrame): Features observed before assignment.
            y (array-like): Binary outcomes with at least ``cv`` examples of
                each outcome in every group.
            treatment (array-like): One assignment per row, all strings or all
                numbers. Pandas inputs must share the same index in the same order.
            propensity (dict or DataFrame, optional): Assignment probabilities
                for all groups, including control. Pass a dict for a common
                allocation or a DataFrame with one row per training sample.
                Probabilities must be positive and sum to one. Each pair is
                normalized separately, without clipping. Supply either this
                argument or ``propensity_estimator``.

        Returns:
            object: self.

        Raises:
            ValueError: If the data, folds, probabilities or residuals are invalid.
            TypeError: If an estimator does not support its role.
        """
        _check_indices(X, y, treatment, propensity)
        y, treatment, labels, control = _check_training_data(X, y, treatment, self.control)
        if (propensity is None) == (self.propensity_estimator is None):
            raise ValueError("Supply exactly one of propensity and propensity_estimator.")
        _check_effect_estimator(self.effect_estimator)
        if not has_fit_parameter(self.effect_estimator, 'sample_weight'):
            raise TypeError("effect_estimator.fit must accept sample_weight.")

        groups, codes = _encode_treatment(treatment, control, labels)
        strata = _cross_fit_strata(y, codes, len(groups), self.cv)
        known = None
        if propensity is not None:
            known = _ordered_propensity(propensity, len(y), groups)

        estimators = {}
        for j, label in enumerate(labels, start=1):
            pair = (codes == 0) | (codes == j)
            treated = (codes[pair] == j).astype(int)
            pair_p = None if known is None else known[np.ix_(pair, [0, j])]
            estimators[label] = self._fit_pair(X[pair], y[pair], treated, strata[pair], pair_p)

        self.estimators_ = estimators
        self.treatment_labels_ = labels
        self.control_ = control
        _set_feature_info(self, X)
        return self

    def predict(self, X):
        """Predict effects relative to control using only the new features.

        Args:
            X (ndarray or DataFrame): Features in training order.

        Returns:
            ndarray: Effects of shape (n_samples, n_treatments) in
            ``treatment_labels_`` order. Estimates can fall outside [-1, 1].

        Raises:
            ValueError: If the features or effect predictions are invalid.
        """
        _check_prediction_data(self, X)
        return np.column_stack([
            _predict_effect(self.estimators_[label], X) for label in self.treatment_labels_
        ])
