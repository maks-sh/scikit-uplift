"""Cross-fitted doubly robust learning for multiple treatments."""

from fractions import Fraction
from functools import lru_cache
from math import ulp

import numpy as np
import pandas as pd
from sklearn.base import clone, is_regressor
from sklearn.model_selection import StratifiedKFold

from ..metrics.policy import _assignment_probabilities
from ..utils._validation import _check_indices, _numeric, _python_scalar
from ._base import _UpliftEstimator
from ._effect import _cross_fit_strata
from .multi_treatment import (
    TLearner, _check_prediction_data, _check_training_data,
    _copy_features, _fit_classifier, _set_feature_info, _uses_regression,
)


def _rows(X, indices):
    return X.iloc[indices] if isinstance(X, pd.DataFrame) else X[indices]


def _observed_propensity(propensity, assignments, groups):
    """Check support for every contrast, then select the logged probabilities."""
    probabilities, columns = _assignment_probabilities(propensity, len(assignments))
    if columns.keys() != set(groups):
        raise ValueError(
            "The propensity labels must match all treatment groups, including control."
        )
    if (probabilities <= 0).any():
        raise ValueError("Each group needs positive propensity on every row.")
    observed = [columns[label] for label in assignments]
    return probabilities[np.arange(len(assignments)), observed]


def _exact_contrast(observed, other, outcome, probability):
    """Recompute a cancellation or possible overflow from the original floats."""
    observed, other, outcome, probability = map(
        Fraction, (observed, other, outcome, probability))
    try:
        return float(observed - other + (outcome - observed) / probability)
    except OverflowError:
        return np.inf  # The final target itself is out of range.


def _dr_targets(scores, y, codes, p):
    """Form contrasts first so a large common baseline cannot absorb a correction."""
    observed = scores[np.arange(len(y)), codes]
    with np.errstate(over='ignore', invalid='ignore', under='ignore'):
        targets = scores[:, 1:] - scores[:, :1]
        correction = (y - observed) / p
        # A control correction affects all contrasts on its row.
        if targets.shape[1] == 1:
            targets[:, 0] += np.where(codes == 0, -correction, correction)
        else:
            targets -= np.where(codes == 0, correction, 0.)[:, None]
            rows = np.flatnonzero(codes)
            targets[rows, codes[rows] - 1] += correction[rows]

        # Revisit cancellations that can cost half the significand.
        limit = np.sqrt(np.finfo(float).eps) * np.abs(correction)
        # Rounding the contrast, residual, division and sum can hide overflow.
        # Allow one top-binade ULP per operation. Negating < also catches NaN.
        maximum = np.finfo(float).max
        magnitude = np.abs(targets)
        retry = ~(magnitude < maximum - 4 * ulp(maximum))
        retry |= magnitude < limit[:, None]

    if not retry.any():
        return targets
    if targets.shape[1] > 1:
        arms = np.arange(1, scores.shape[1])
        retry &= (codes[:, None] == 0) | (codes[:, None] == arms)

    # Discrete outcomes and predictions can repeat across a fold.
    exact = lru_cache()(_exact_contrast)
    for i, j in zip(*np.nonzero(retry)):
        if codes[i] == 0:
            targets[i, j] = -exact(observed[i], scores[i, j + 1], float(y[i]), p[i])
        else:
            targets[i, j] = exact(observed[i], scores[i, 0], float(y[i]), p[i])
    return targets


class DRLearner(_UpliftEstimator):
    """Learn each treatment's effect against a shared control with cross-fitting.

    Predict outcomes on held-out folds and correct the prediction for each
    customer's observed action using its assignment probability. Fit one
    regressor per active treatment to the corrected differences from control.

    Only the effect regressors are retained. For doubly robust evaluation
    of a policy, supply separate outcome predictions on an independent sample.

    Args:
        outcome_estimator (estimator): A classifier with ``predict_proba`` for binary
            outcomes or a regressor with ``predict`` for numeric outcomes. A regressor
            uses ``predict`` even if it also implements ``predict_proba`` or the
            observed values are all zeros and ones.
            One clone is trained per group and fold.
        effect_estimator (regressor): Cloneable regressor for each treatment effect.
        control (number or str): Control label in ``treatment``. Defaults to ``0``.
        propensity_estimator (classifier, optional): Classifier with
            ``predict_proba`` to estimate assignment probabilities in each fold.
            Leave unset when supplying known probabilities to ``fit``.
        cv (int): Number of shuffled folds stratified by assignment and,
            for classifiers, by outcome too.
        random_state (int, optional): Seed for fold assignment. Set seeds on the
            base estimators separately.

    Attributes:
        treatment_labels_ (ndarray): Sorted active labels in prediction order.
        control_ (number or str): Reference label used in training.
        estimators_ (dict): Fitted effect regressors keyed by active label.
        n_features_in_ (int): Number of training features.
        feature_names_in_ (ndarray): Feature names if all training columns are strings.
    """

    def __init__(self, outcome_estimator, effect_estimator, *, control=0,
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
            y (array-like): One outcome per row. A classifier needs at least
                ``cv`` examples of both 0 and 1 per group. A regressor needs
                finite numeric outcomes and at least ``cv`` rows per group.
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
        regression = _uses_regression(self.outcome_estimator)
        y, treatment, labels, control = _check_training_data(
            X, y, treatment, self.control, regression=regression)
        if (propensity is None) == (self.propensity_estimator is None):
            raise ValueError("Supply exactly one of propensity and propensity_estimator.")
        if not isinstance(self.cv, (int, np.integer)) or self.cv < 2:
            raise ValueError("cv must be an integer of at least 2.")
        if (not is_regressor(self.effect_estimator)
                or not callable(getattr(self.effect_estimator, 'predict', None))):
            raise TypeError("effect_estimator must be a regressor with predict.")

        # Encode even fractional labels as classes, with control at column zero.
        groups = [_python_scalar(label) for label in (control, *labels)]
        positions = {label: j for j, label in enumerate(groups)}
        codes = np.array([positions[label] for label in treatment])
        strata = _cross_fit_strata(y, codes, len(groups), self.cv, regression)
        if propensity is not None:
            known = _observed_propensity(propensity, treatment, groups)

        folds = StratifiedKFold(self.cv, shuffle=True, random_state=self.random_state)
        targets = np.empty((len(y), len(labels)))
        for train, valid in folds.split(X, strata):
            X_train, X_valid = _rows(X, train), _rows(X, valid)
            model = TLearner(self.outcome_estimator, control=0)
            model.fit(X_train, y[train], codes[train])
            scores = model.predict_outcomes(X_valid)

            if propensity is None:
                classifier = _fit_classifier(self.propensity_estimator, X_train, codes[train])
                probabilities = classifier.predict_proba(X_valid)
                _check_indices(X_valid, probabilities)
                if np.shape(probabilities) != (len(valid), len(classifier.classes_)):
                    raise ValueError("Expected one propensity per row and classifier class.")
                predicted = pd.DataFrame(probabilities)
                predicted.columns = classifier.classes_
                p = _observed_propensity(predicted, codes[valid], range(len(groups)))
            else:
                p = known[valid]

            targets[valid] = _dr_targets(scores, y[valid], codes[valid], p)

        if not np.isfinite(targets).all():
            raise ValueError("Non-finite DR targets. Check propensity and outcome predictions.")
        self.estimators_ = {
            label: clone(self.effect_estimator).fit(_copy_features(X), targets[:, j])
            for j, label in enumerate(labels)
        }
        self.treatment_labels_ = labels
        self.control_ = control
        _set_feature_info(self, X)
        return self

    def predict(self, X):
        """Predict effects for all active groups relative to control.

        Args:
            X (ndarray or DataFrame): Features in training order.

        Returns:
            ndarray: Effects of shape (n_samples, n_active_treatments) in
            ``treatment_labels_`` order. With one active treatment the shape is
            (n_samples, 1). Use ``model.predict(X)[:, 0]`` for a 1D array.
            Effects are in outcome units and can fall outside [-1, 1].

        Raises:
            ValueError: If an effect regressor fails to return one finite
                value per row in the same order as X.
        """
        _check_prediction_data(self, X)
        effects = []
        for label in self.treatment_labels_:
            predictions = self.estimators_[label].predict(_copy_features(X))
            _check_indices(X, predictions)
            if np.shape(predictions) not in ((len(X),), (len(X), 1)):
                raise ValueError("Each effect regressor must predict one value per row.")
            effects.append(_numeric(predictions, "Effect predictions", np.ndim(predictions)))
        return np.column_stack(effects)
