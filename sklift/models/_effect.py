"""Validation for imputed and residualized treatment effects."""

import numpy as np
import pandas as pd
from sklearn.base import is_regressor

from ..metrics.policy import _assignment_probabilities, _numeric
from ..utils._validation import _check_indices, _python_scalar
from .multi_treatment import _copy_features, _predict_outcome as _predict_mean


def _cross_fit_strata(y, codes, n_groups, cv, regression):
    """Keep each assignment represented, splitting by outcome only for classifiers."""
    if regression:
        if np.bincount(codes, minlength=n_groups).min() < cv:
            raise ValueError("Each group needs at least cv examples.")
        return codes
    strata = 2 * codes + y
    if np.bincount(strata, minlength=2 * n_groups).min() < cv:
        raise ValueError("Each group needs at least cv examples of both 0 and 1.")
    return strata


def _encode_treatment(treatment, control, labels):
    """Encode even fractional labels as classes, with control at column zero."""
    groups = [_python_scalar(label) for label in (control, *labels)]
    positions = {label: j for j, label in enumerate(groups)}
    return groups, np.array([positions[label] for label in treatment])


def _ordered_propensity(propensity, n, groups):
    """Require support for every contrast and put control first."""
    # Reorder a common allocation just once, before broadcasting to all rows.
    rows = 1 if isinstance(propensity, dict) else n
    probabilities, columns = _assignment_probabilities(propensity, rows)
    if columns.keys() != set(groups):
        raise ValueError(
            "The propensity labels must match all treatment groups, including control."
        )
    if (probabilities <= 0).any():
        raise ValueError("Each group needs positive propensity on every row.")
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


def _predict_outcome(estimator, X, regression):
    """Predict a numeric mean or read class 1 in the classifier's own order."""
    if regression:
        return _predict_mean(estimator, X).astype(float, copy=False)
    classes = np.asarray(estimator.classes_)
    if classes.shape != (2,) or set(classes) != {0, 1}:
        raise ValueError("The outcome classifier must expose classes 0 and 1.")
    probabilities = estimator.predict_proba(X)
    _check_indices(X, probabilities)
    probabilities = _numeric(probabilities, "Outcome predictions", 2)
    if probabilities.shape != (len(X), 2):
        raise ValueError("predict_proba must return two columns and one row per sample.")
    if np.any((probabilities < 0) | (probabilities > 1)):
        raise ValueError("Outcome predictions must be probabilities in [0, 1].")
    return probabilities[:, np.flatnonzero(classes == 1)[0]]


def _predict_effect(regressor, X):
    values = regressor.predict(_copy_features(X))
    _check_indices(X, values)
    shape = np.shape(values)
    if shape not in ((len(X),), (len(X), 1)):
        raise ValueError("Each effect regressor must predict one finite value per row.")
    return _numeric(values, "Effect predictions", len(shape)).ravel()
