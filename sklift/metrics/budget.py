"""Allocate a campaign budget and evaluate its multi-treatment Qini curve."""

from bisect import bisect_right
from math import fsum, isclose

import numpy as np
import pandas as pd
from sklearn.utils.validation import check_consistent_length

from ..utils._validation import _check_indices
from .policy import _check_uplift, _columns, _numeric, _policy_scores

_SLOPE_RTOL = 8 * np.finfo(float).eps


def _upgrades(effects, prices, actions):
    """Start at the best free choice and trace each row's upper concave hull."""
    # Resolve ties by label, independently of the input column order.
    order = np.argsort(actions[1:]) + 1
    start = np.zeros(len(effects), dtype=np.intp)
    if np.all(prices[:, 1:] == prices[:, [1]]):
        best = order[effects[:, order].argmax(axis=1)]
        positive = effects[np.arange(len(best)), best] > 0
        free = positive & (prices[:, 1] == 0)
        start[free] = best[free]
        rows = np.flatnonzero(positive & ~free)
        return start, rows, start[rows], best[rows]

    # At equal cost visit the largest effect first. Never divide by a
    # zero price difference, even when several actions are free.
    arms = order[np.lexsort((-effects[:, order], prices[:, order]))]
    rows, previous, following = [], [], []
    for i, candidates in enumerate(arms):
        effect, price = effects[i], prices[i]
        hull = [0]
        for arm in candidates:
            if effect[arm] <= effect[hull[-1]]:
                continue
            if price[arm] == 0:
                hull[0] = arm
                continue
            # Drop an intermediate action if mixing its neighbours does
            # at least as well for the same expected cost.
            while len(hull) > 1:
                a, b = hull[-2:]
                before = (effect[b] - effect[a]) / (price[b] - price[a])
                after = (effect[arm] - effect[b]) / (price[arm] - price[b])
                if before > after and not isclose(before, after, rel_tol=_SLOPE_RTOL):
                    break
                hull.pop()
            hull.append(arm)
        start[i] = hull[0]
        rows.extend([i] * (len(hull) - 1))
        previous.extend(hull[:-1])
        following.extend(hull[1:])
    return start, *np.asarray((rows, previous, following), dtype=np.intp)


def _allocation_path(uplift, treatment_labels, control, costs, available):
    effects, actions = _check_uplift(uplift, treatment_labels, control, available)
    n, k = effects.shape
    if costs is None:
        costs = np.ones(k)
    if np.shape(costs) == (n, k):
        _check_indices(uplift, costs, available)
        _columns(costs, actions[1:], "costs")
        prices = _numeric(costs, "costs", 2)
    elif np.shape(costs) == (k,):
        if isinstance(costs, pd.Series):
            _columns(costs.to_frame().T, actions[1:], "costs")
        prices = _numeric(costs, "costs", 1)
    else:
        raise ValueError("costs must have one value per active treatment or the shape of uplift.")
    if np.any(prices < 0):
        raise ValueError("costs must be nonnegative.")

    effects = np.column_stack((np.zeros(n), effects))
    prices = np.column_stack((np.zeros(n), np.broadcast_to(prices, (n, k))))
    with np.errstate(over='ignore'):
        start, row, old, new = _upgrades(effects, prices, actions)
        spend = prices[row, new] - prices[row, old]
        slope = (effects[row, new] - effects[row, old]) / spend
    if not np.isfinite(slope).all() or np.any(slope <= 0):
        raise ValueError("Rescale costs or uplift to represent the marginal returns.")

    # Decreasing returns within each row let us
    # sort all upgrades together.
    order = np.argsort(-slope, kind="stable")
    slope = slope[order]
    tied = np.isclose(slope[1:], slope[:-1], rtol=_SLOPE_RTOL, atol=0)
    ends = np.r_[np.flatnonzero(~tied), len(slope) - 1] if len(slope) else np.empty(0, int)
    with np.errstate(over='ignore'):
        grid = np.r_[0., np.cumsum(spend[order])[ends]]
    if not np.isfinite(grid).all() or np.any(np.diff(grid) <= 0):
        raise ValueError("Rescale costs to obtain distinct finite budget points.")
    return actions, prices, start, row[order], old[order], new[order], ends, grid


def _whole_assignment(start, row, new, prices, ends, limit):
    """Take the longest affordable prefix and charge only the final actions."""
    if len(ends) < len(row):
        # Resolve ties (including roundoff) in row order.
        group = np.repeat(np.arange(len(ends)), np.diff(np.r_[-1, ends]))
        order = np.lexsort((row, group))
        row, new = row[order], new[order]

    def selection(count):
        last = np.full(len(start), -1, dtype=np.intp)
        np.maximum.at(last, row[:count], np.arange(count))
        selected = start.copy()
        changed = last >= 0
        selected[changed] = new[last[changed]]
        return selected

    def over_limit(count):
        # Summing incremental charges can round down
        # at an upgrade boundary.
        return fsum(prices[np.arange(len(start)), selection(count)]) > limit

    count = bisect_right(range(1, len(row) + 1), False, key=over_limit)
    return selection(count)


def treatment_policy_at_budget(uplift, treatment_labels=None, *, control, budget, costs=None,
                               available=None, return_type='labels'):
    """Choose at most one treatment per customer under a total spending limit.

    Start with the best available free action. Rank improvements by predicted
    extra outcome per unit of additional cost. Equal effects favour lower
    cost, then the smallest label. Control wins at zero uplift.

    Args:
        uplift (2D array-like): Predicted effects relative to control, one
            column per active treatment. Higher outcomes are better.
        treatment_labels (1D array-like, optional): Active labels in column
            order. Defaults to the columns of an uplift DataFrame.
        control (str or number): Always available action with zero cost and effect.
        budget (float): Nonnegative limit for the entire campaign.
        costs (array-like, optional): Nonnegative prices per treatment or
            per customer and treatment, in uplift order. Defaults to unit
            costs. All pandas row indices and action labels must align.
        available (2D array-like, optional): Boolean mask in uplift order.
            False rules out that action for that customer.
        return_type (str): 'labels' takes whole upgrades in order, breaking
            ties by input row and stopping at the first unaffordable upgrade.
            It can leave money unused and miss the best discrete assignment.
            'probabilities' maximizes predicted uplift under an expected
            spending limit. Tied upgrades share the same fraction. A realized
            draw can exceed the limit.

    Returns:
        ndarray or pandas.DataFrame: One label per row, or action probabilities
        with control first and the active labels in their original order.

    Raises:
        ValueError: If inputs are invalid or misaligned.
    """
    if return_type not in ('labels', 'probabilities'):
        raise ValueError("return_type must be 'labels' or 'probabilities'.")
    limit = float(_numeric(budget, 'budget', 0))
    if limit < 0:
        raise ValueError("budget must be nonnegative.")
    actions, prices, start, row, old, new, ends, grid = _allocation_path(
        uplift, treatment_labels, control, costs, available
    )
    if return_type == 'labels':
        return actions[_whole_assignment(start, row, new, prices, ends, limit)]

    probabilities = np.zeros_like(prices)
    probabilities[np.arange(len(start)), start] = 1.
    # A partial switch from A to B leaves the remaining mass on A.
    fractions = (np.minimum(grid[1:], np.maximum(limit, grid[:-1])) - grid[:-1]) / np.diff(grid)
    amounts = np.repeat(fractions, np.diff(np.r_[-1, ends]))
    np.add.at(probabilities, (row, old), -amounts)
    np.add.at(probabilities, (row, new), amounts)
    index = uplift.index if isinstance(uplift, pd.DataFrame) else None
    return pd.DataFrame(probabilities, index=index, columns=actions)


def multi_treatment_qini_curve(y_true, uplift, treatment, *, control, propensity,
                               treatment_labels=None, costs=None, available=None,
                               outcome_predictions=None, outcome_labels=None):
    """Estimate mean gain over control as total campaign spend increases.

    Freeze the uplift model and costs before inspecting holdout outcomes.
    The curve evaluates the fractional plan from
    :func:`treatment_policy_at_budget`. It can fall as spending increases.

    Args:
        y_true (1D array-like): Observed numeric outcomes on the holdout.
        uplift (2D array-like): Predicted effects relative to control, one
            column per active treatment.
        treatment (1D array-like): Actions assigned by the experiment.
        control (str or number): Free reference action for every customer.
        propensity (dict or DataFrame): Assignment probabilities by label,
            including control, as in :func:`~sklift.metrics.policy.evaluate_policy`. Control and
            each action used along the path must have positive support.
        treatment_labels (1D array-like, optional): Active action labels.
            Defaults to the columns of an uplift DataFrame.
        costs (array-like, optional): Nonnegative prices per treatment or per
            customer and treatment in uplift order. Defaults to unit costs.
        available (2D array-like, optional): Boolean mask in uplift order.
        outcome_predictions (2D array-like, optional): Held-out outcome levels
            for all actions, including control. Supply for doubly robust (DR)
            estimation. Otherwise use inverse propensity scoring (IPS).
        outcome_labels (1D array-like, optional): Prediction column labels.
            Defaults to the prediction DataFrame columns.

    Returns:
        tuple of ndarrays: Total spend and mean gain per customer over
        always choosing control. The first point includes useful free actions.
        Equal marginal returns share a breakpoint. Linear interpolation
        gives the expected gain between points.

    Raises:
        ValueError: If inputs are invalid, misaligned or lack assignment support.

    References:
        Sverdrup et al., `Qini Curves for Multi-Armed Treatment Rules
        <https://arxiv.org/abs/2306.11979>`_, Algorithms 1 and 2.
    """
    _check_indices(y_true, treatment, uplift, propensity, available, outcome_predictions,
                   costs if np.ndim(costs) == 2 else None)
    check_consistent_length(y_true, uplift)
    actions, _, start, row, old, new, ends, grid = _allocation_path(
        uplift, treatment_labels, control, costs, available
    )
    _, columns, score = _policy_scores(
        y_true, treatment, propensity, outcome_predictions, outcome_labels
    )
    # The budget rule may never choose a candidate,
    # for example when it is unavailable to every customer.
    # Only the actions on the path need support.
    required = np.zeros(len(actions), dtype=bool)
    required[0] = required[start] = required[old] = required[new] = True
    codes = np.full(len(actions), -1, dtype=np.intp)
    try:
        codes[required] = [columns[action] for action in actions[required]]
    except KeyError as exc:
        raise ValueError(f"Missing propensity for action {exc}.") from exc

    rows = np.arange(len(start))
    with np.errstate(over='raise', invalid='raise'):
        try:
            initial = score(rows, codes[start]) - score(rows, codes[0])
            # An upgrade replaces the previous action,
            # including its IPS correction.
            change = score(row, codes[new]) - score(row, codes[old])
            gain = np.r_[initial.sum(), change].cumsum()
            return grid, gain[np.r_[0, ends + 1]] / len(rows)
        except FloatingPointError as exc:
            raise ValueError(
                "Non-finite gain. Check outcomes and assignment probabilities."
            ) from exc
