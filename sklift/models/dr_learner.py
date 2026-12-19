"""Cross-fitted doubly robust learning for multiple treatments."""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, clone
from sklearn.model_selection import StratifiedKFold

from ..utils._validation import _check_indices
from .multi_treatment import (
    MultiTreatmentTLearner, _check_effect_estimator, _check_group_propensity,
    _check_prediction_data, _check_training_data, _encode_treatment,
    _fit_classifier, _predict_propensity, _set_feature_info,
)


def _rows(X, indices):
    return X.iloc[indices] if isinstance(X, pd.DataFrame) else X[indices]


def _observed_propensity(propensity, assignments, groups):
    """Check support for every contrast, then select the logged probabilities."""
    probabilities, columns = _check_group_propensity(propensity, len(assignments), groups)
    observed = [columns[label] for label in assignments]
    return probabilities[np.arange(len(assignments)), observed]


class MultiTreatmentDRLearner(BaseEstimator):
    """Learn each treatment's effect against a shared control with cross-fitting.

    Predict outcomes on held-out folds and correct the prediction for each
    customer's observed action using its assignment probability. Fit one
    regressor per active treatment to the corrected differences from control.

    Only the effect regressors are retained. For doubly robust evaluation
    of a policy, supply separate outcome predictions on an independent sample.

    Args:
        outcome_estimator (classifier): Cloneable binary classifier with
            ``predict_proba``. One clone is trained per group and fold.
        effect_estimator (regressor): Cloneable regressor for each treatment effect.
        control (number or str): Label of the control group.
        propensity_estimator (classifier, optional): Classifier with
            ``predict_proba`` to estimate assignment probabilities in each fold.
            Leave unset when supplying known probabilities to ``fit``.
        cv (int): Number of shuffled folds stratified by assignment and outcome.
        random_state (int, optional): Seed for fold assignment. Set seeds on the
            base estimators separately.

    Attributes:
        treatment_labels_ (ndarray): Sorted active labels in prediction order.
        control_ (number or str): Reference label used in training.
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

    def fit(self, X, y, treatment, *, propensity=None):
        """Build out-of-fold targets and fit the effect regressors on all rows.

        Args:
            X (ndarray or DataFrame): Features observed before assignment.
            y (array-like): Binary outcomes with at least ``cv`` examples of
                each outcome in every group.
            treatment (array-like): One observed assignment per row, all strings
                or all numbers. Pandas inputs must share the same row order and index.
            propensity (dict or DataFrame, optional): Known assignment probabilities
                by label, including control. Use a dict for common probabilities
                or a DataFrame with one row per sample. Every group must have
                positive probability on every row. Small probabilities are used
                without clipping. Supply either this argument or ``propensity_estimator``.

        Returns:
            object: self.

        Raises:
            ValueError: If groups, rows, probabilities or folds are invalid.
            TypeError: If an estimator does not support its role.
        """
        _check_indices(X, y, treatment, propensity)
        y, treatment, labels, control = _check_training_data(X, y, treatment, self.control)
        if (propensity is None) == (self.propensity_estimator is None):
            raise ValueError("Supply exactly one of propensity and propensity_estimator.")
        if not isinstance(self.cv, (int, np.integer)) or self.cv < 2:
            raise ValueError("cv must be an integer of at least 2.")
        _check_effect_estimator(self.effect_estimator)

        groups, codes = _encode_treatment(treatment, control, labels)
        strata = 2 * codes + y
        if np.bincount(strata, minlength=2 * len(groups)).min() < self.cv:
            raise ValueError("Each group needs at least cv examples of both 0 and 1.")
        if propensity is not None:
            known = _observed_propensity(propensity, treatment, groups)

        folds = StratifiedKFold(self.cv, shuffle=True, random_state=self.random_state)
        targets = np.empty((len(y), len(labels)))
        for train, valid in folds.split(X, strata):
            X_train, X_valid = _rows(X, train), _rows(X, valid)
            model = MultiTreatmentTLearner(self.outcome_estimator, control=0)
            model.fit(X_train, y[train], codes[train])
            scores = model.predict_outcomes(X_valid)
            if not np.isfinite(scores).all() or np.any((scores < 0) | (scores > 1)):
                raise ValueError("Outcome predictions must be probabilities in [0, 1].")

            if propensity is None:
                classifier = _fit_classifier(self.propensity_estimator, X_train, codes[train])
                predicted = _predict_propensity(classifier, X_valid)
                p = _observed_propensity(predicted, codes[valid], range(len(groups)))
            else:
                p = known[valid]

            # A correction to the shared control changes every contrast on that row.
            observed = np.arange(len(valid)), codes[valid]
            with np.errstate(over='ignore', invalid='ignore'):
                scores[observed] += (y[valid] - scores[observed]) / p
                targets[valid] = scores[:, 1:] - scores[:, :1]

        if not np.isfinite(targets).all():
            raise ValueError("Non-finite DR targets. Check propensity and outcome predictions.")
        self.estimators_ = {label: clone(self.effect_estimator).fit(X, targets[:, j])
                            for j, label in enumerate(labels)}
        self.treatment_labels_ = labels
        self.control_ = control
        _set_feature_info(self, X)
        return self

    def predict(self, X):
        """Predict effects for all active groups relative to control.

        Args:
            X (ndarray or DataFrame): Features in training order.

        Returns:
            ndarray: Effects of shape (n_samples, n_treatments) in
            ``treatment_labels_`` order. Regression predictions can fall
            outside the interval [-1, 1].
        """
        _check_prediction_data(self, X)
        effects = np.column_stack([
            self.estimators_[label].predict(X) for label in self.treatment_labels_
        ])
        if effects.shape != (len(X), len(self.treatment_labels_)):
            raise ValueError("Each effect regressor must predict one value per row.")
        return effects
