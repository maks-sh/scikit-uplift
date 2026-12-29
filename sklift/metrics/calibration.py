"""Check the scale of predicted treatment effects on a randomized holdout."""

import warnings

import numpy as np
import pandas as pd
from sklearn.utils.validation import check_consistent_length

from ..utils._validation import _check_indices
from .policy import _check_uplift, _policy_scores


def _rank_groups(scores, bins):
    """Move quantile cuts to the nearest gap between distinct scores."""
    order = np.argsort(-scores, kind='stable')
    ranked = scores[order]
    gaps = np.flatnonzero(ranked[1:] != ranked[:-1]) + 1
    if len(gaps) >= bins:
        targets = np.arange(1, bins, dtype=float) * len(scores) / bins
        midpoints = (gaps[:-1] + gaps[1:]) / 2
        gaps = np.unique(gaps[np.searchsorted(midpoints, targets)])
    return np.split(order, gaps)


def policy_calibration_table(y_true, uplift, treatment, *, control, propensity,
                             treatment_labels=None, bins=10):
    """Compare predicted and estimated uplift in score bands for each action.

    Rank the entire holdout separately for each active treatment, including
    customers assigned to other arms. Compare the mean prediction with the
    inverse propensity estimate of gain over control in the same band.
    Use predictions made without the holdout outcomes.

    Args:
        y_true (1D array-like): Observed numeric outcomes on the holdout.
        uplift (2D array-like): Predicted effects relative to control, one
            column per active treatment, in the same units as the outcomes.
        treatment (1D array-like): Actions assigned in the experiment.
        control (str or number): Reference action.
        propensity (dict or DataFrame): Assignment probabilities by action,
            as in :func:`~sklift.metrics.policy.evaluate_policy`. Control and
            each action being assessed need positive probability on every row.
        treatment_labels (1D array-like, optional): Active labels in column
            order. Defaults to the columns of an uplift DataFrame.
        bins (int): Maximum bands per treatment, highest scores first. Use one
            band per distinct score if they fit. Otherwise move quantile cuts
            to the nearest gap between scores, preferring the smaller rank on
            ties. Equal predictions stay together.

    Returns:
        pandas.DataFrame: One row per treatment and bin, with the band size
        (``n_samples``), assignment counts (``n_treatment``, ``n_control``),
        ``predicted_uplift`` and ``estimated_uplift``. Both means use the
        full band size as denominator.

    Raises:
        ValueError: If inputs are invalid, misaligned or lack assignment support.

    Warns:
        UserWarning: If a band contains no matches for the action or control.
            Its estimated uplift is NaN.
    """
    if isinstance(bins, bool) or not isinstance(bins, (int, np.integer)) or bins < 1:
        raise ValueError("bins must be a positive integer.")
    _check_indices(y_true, uplift, treatment, propensity)
    check_consistent_length(y_true, uplift)
    effects, actions = _check_uplift(uplift, treatment_labels, control, available=None)
    logged, columns, score = _policy_scores(y_true, treatment, propensity, None, None)
    if not set(actions).issubset(columns):
        raise ValueError("Missing propensity for control or an active treatment.")

    rows = np.arange(len(logged))
    reference = columns[actions[0]]
    labels, records = [], []
    with np.errstate(over='raise', invalid='raise'):
        try:
            baseline = score(rows, reference)
            for action, predictions in zip(actions[1:], effects.T):
                arm = columns[action]
                gain = score(rows, arm) - baseline
                for number, idx in enumerate(_rank_groups(predictions, bins), start=1):
                    assigned = logged[idx]
                    n_treatment = np.count_nonzero(assigned == arm)
                    n_control = np.count_nonzero(assigned == reference)
                    estimate = gain[idx].mean() if n_treatment and n_control else np.nan
                    labels.append(action)
                    records.append((number, len(idx), n_treatment, n_control,
                                    predictions[idx].mean(), estimate))
        except FloatingPointError as exc:
            raise ValueError("Non-finite mean. Check outcomes, uplift and propensity.") from exc

    # Preserve mixed numeric labels without rounding
    # large integers to floats.
    names = ['bin', 'n_samples', 'n_treatment', 'n_control',
             'predicted_uplift', 'estimated_uplift']
    table = pd.DataFrame(records, columns=names)
    table.insert(0, 'treatment', pd.Series(labels, dtype=object))
    if table.estimated_uplift.isna().any():
        warnings.warn("At least one band has no treatment or control matches. "
                      "Try fewer bins if both groups are present in the holdout. "
                      "Otherwise use a holdout with observations in both groups.",
                      UserWarning, stacklevel=2)
    return table
