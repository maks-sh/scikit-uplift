"""Evaluate one fixed treatment ranking or compare two on the same rows."""

import warnings
from fractions import Fraction
from statistics import stdev

import numpy as np
import pandas as pd
from sklearn.utils import Bunch, check_random_state

from .metrics import _gain_inputs
from .scoring import _check_sample_ids


def _rank_weights(n, target, bound):
    """Return scaled rank weights and their common denominator."""
    if target == 'qini':
        # (n + 1 - 2j) / (2 n^2), starting at rank j=1.
        return np.arange(n - 1, -n, -2, dtype=object), 2 * n * n

    # AUTOC uses (H_n - H_{j-1} - 1) / n. Its first k weights
    # sum to k * (H_n - H_k) / n. Use fixed point so a common
    # large contribution cancels before converting
    # a difference to float.
    # Each reciprocal loses < 1/unit. Budget for n terms and the
    # largest absolute effect, down to the smallest float64 (2^-1074).
    unit = (n * bound) << 1078
    prefix = np.empty(n + 1, dtype=object)
    prefix[n] = suffix = 0
    for j in range(n, 0, -1):
        suffix += unit // j
        prefix[j - 1] = (j - 1) * suffix
    return np.diff(prefix), n * unit


def _rank_numerator(effects, groups, weights, keep):
    """Apply the average rank weight within each remaining tied block."""
    if keep is not None:
        effects = effects[keep]
        if groups is not None:
            groups = groups[keep]
    if groups is None:
        return weights @ effects
    starts = np.r_[0, 1 + np.flatnonzero(groups[1:] != groups[:-1])]
    sizes = np.diff(np.r_[starts, len(effects)]).astype(object)
    totals = np.add.reduceat(effects, starts)
    mass = np.add.reduceat(weights, starts)
    # QINI weights form an arithmetic progression with
    # integer block means. For AUTOC each division loses
    # less than one fixed-point unit.
    return sum((totals * mass) // sizes)


def _rate(effect, orders, target, n_resamples, rng):
    # As in gain_curve, express all float64 contributions
    # in the same units.
    n = len(effect)
    scale = max(x.as_integer_ratio()[1] for x in effect)
    values = np.empty(n, dtype=object)
    for i, x in enumerate(effect):
        a, b = x.as_integer_ratio()
        values[i] = a * (scale // b)
    bound = 1 + max(abs(a) for a in values) // scale
    rankings = []
    for order, ends in orders:
        groups = None if ends.all() else np.cumsum(ends) - ends
        rankings.append((order, values[order], groups))

    def estimate(weights, denominator, selected=None):
        total = 0
        for j, (order, effects, groups) in enumerate(rankings):
            keep = None if selected is None else selected[order]
            value = _rank_numerator(effects, groups, weights, keep)
            total += value if j == 0 else -value
        return Fraction(total, scale * denominator)

    point = estimate(*_rank_weights(n, target, bound))
    half = n // 2
    weights, denominator = _rank_weights(half, target, bound)
    selected = np.empty(n, dtype=bool)

    def draws():
        for _ in range(n_resamples):
            selected.fill(False)
            selected[rng.choice(n, half, replace=False)] = True
            yield estimate(weights, denominator, selected)

    # Even two distinct half-sample estimates may round to
    # the same float. statistics.stdev retains rational inputs until
    # the final square root.
    return float(point), stdev(draws())


def rank_average_treatment_effect(y_true, uplift, treatment, *, propensity,
                                  outcome_predictions=None, outcome_labels=None,
                                  reference_uplift=None, target='qini', n_resamples=1000,
                                  random_state=None):
    """Estimate a rank-weighted average treatment effect (RATE) and its standard error.

    Use independent, equally weighted evaluation rows from a randomized
    experiment. Fix the rankings and any outcome models before examining
    the evaluation outcomes. If given a second ranking, estimate the first
    minus the second on the same rows. Keep all rows, including negative
    scores. Average rank weights within each group of equal scores.

    Args:
        y_true (1D array-like): Finite observed outcomes, including signed
            amounts, counts or binary outcomes.
        uplift (array-like): Finite, unmasked priority scores of shape
            (n_samples,) or (n_samples, 1). Larger scores rank first.
        treatment (1D array-like): Assignments with both control (0) and
            treatment (1) present. Supply at least four independent rows.
        propensity (dict or pandas.DataFrame): Known, positive assignment
            probabilities for both actions, as in :func:`.gain_curve`.
        outcome_predictions (2D array-like, optional): Independent predictions
            of the mean outcome for each action, shape (n_samples, 2).
            Supplying them uses doubly robust estimation. The default uses
            inverse propensity scoring.
        outcome_labels (1D array-like, optional): Prediction column order.
            Required unless predictions have DataFrame columns.
        reference_uplift (array-like, optional): Second priority vector,
            with the same shape options and row order as uplift.
        target (str): The default ``'qini'`` uses the area above random
            selection in :func:`.gain_auc_score`. For ``'autoc'``, average
            the top group's mean effect minus the overall mean effect
            at every fraction k/n for k from 1 to n.
        n_resamples (int): Number of random halves, at least two. Default 1000.
        random_state (int or RandomState, optional): Seed or random number
            generator for the halves. None uses NumPy's global generator.

    Returns:
        Bunch: The signed ``estimate`` in outcome units and its estimated
        ``standard_error``. For two rankings these refer to the paired difference.

    Raises:
        ValueError: If inputs are invalid or pandas IDs are missing,
            duplicated or in different orders.

    Warns:
        RuntimeWarning: If all sampled estimates have zero spread.

    Notes:
        Each replicate draws floor(n/2) rows without replacement and recomputes
        the ranks. The sample standard deviation estimates sampling uncertainty
        conditional on the fitted models. Small samples, rare assignments and
        degenerate rankings can make it unreliable. It does not account for
        training, selection on the test set or dependence between rows.

    Example::

        from sklift.metrics import rank_average_treatment_effect

        result = rank_average_treatment_effect(
            [4, 2, 1, 3], [1, 1, 0, 0], [1, 0, 1, 0],
            propensity={0: .5, 1: .5}, reference_uplift=[0, 0, 1, 1],
            random_state=7)
        print(result.estimate)  # 1.0
    """
    if not isinstance(target, str) or target not in ('qini', 'autoc'):
        raise ValueError("target must be 'qini' or 'autoc'.")
    # NumPy time intervals also inherit from np.integer.
    if (not isinstance(n_resamples, (int, np.integer))
            or isinstance(n_resamples, np.timedelta64) or n_resamples < 2):
        raise ValueError("n_resamples must be an integer of at least two.")
    rng = check_random_state(random_state)
    for data in (y_true, uplift, treatment, propensity, outcome_predictions, reference_uplift):
        if isinstance(data, (pd.Series, pd.DataFrame)):
            _check_sample_ids(data.index, 'Each indexed input')
    effect, orders = _gain_inputs(y_true, uplift, treatment, propensity, outcome_predictions,
                                  outcome_labels, reference_uplift)
    if len(effect) < 4:
        raise ValueError("At least four rows are needed for halves with two or more rows.")
    try:
        estimate, se = _rate(effect, orders, target, int(n_resamples), rng)
    except OverflowError as exc:
        raise ValueError("RATE or its standard error exceeds the floating-point range.") from exc
    if se == 0:
        warnings.warn("Zero variation across half-samples. This does not establish certainty.",
                      RuntimeWarning, stacklevel=2)
    return Bunch(estimate=estimate, standard_error=se)
