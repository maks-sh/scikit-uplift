"""Choose among mutually exclusive treatments and evaluate a fixed rule."""

import warnings

import numpy as np
import pandas as pd
from sklearn.utils import Bunch, check_random_state
from sklearn.utils.validation import check_consistent_length

from ..utils._validation import _check_indices, _check_labels, _exact_index, _numeric


def _columns(values, labels, name):
    if labels is None:
        if not isinstance(values, pd.DataFrame):
            raise ValueError(f"Supply column labels for {name} or use a DataFrame.")
        labels = values.columns
    labels = _check_labels(labels, f"{name} labels")
    if len(set(labels)) != len(labels) or len(labels) != np.shape(values)[1]:
        raise ValueError(f"Expected one distinct label per {name} column.")
    if (isinstance(values, pd.DataFrame)
            and not _exact_index(values.columns).equals(_exact_index(labels))):
        raise ValueError(f"{name} columns must match the labels in order.")
    return labels


def _check_uplift(uplift, treatment_labels, control, available):
    _check_indices(uplift, available)
    effects = _numeric(uplift, 'uplift', 2)
    labels = _columns(uplift, treatment_labels, 'uplift')
    actions = _check_labels([control, *labels], 'control and treatment labels')
    if actions[0] in set(labels):
        raise ValueError("control must be distinct from treatment labels.")
    if available is not None:
        mask = np.asarray(available)
        if (mask.shape != effects.shape or np.ma.is_masked(available)
                or pd.api.types.infer_dtype(mask.ravel(), skipna=False) != 'boolean'):
            raise ValueError("available must be a boolean mask with the same shape as uplift.")
        _columns(available, labels, 'available')
        effects = np.where(mask.astype(bool), effects, 0.)
    return effects, actions


def recommend_treatment(uplift, treatment_labels=None, *, control, available=None):
    """Choose the available treatment with the largest positive uplift per row.

    Control is always available and wins ties at zero. For equal positive
    effects, choose the smallest label in sorted order.

    Args:
        uplift (2D array-like): Predicted effects relative to control, with one
            column per active treatment and one row per sample.
        treatment_labels (1D array-like, optional): Labels in column order, e.g.
            the learner's ``treatment_labels_``. Defaults to the DataFrame columns.
        control (str or number): Label to return when no available treatment
            has positive uplift. Exclude control from the uplift columns.
        available (2D array-like, optional): Boolean mask with the same shape
            and order as uplift. False excludes a treatment for that sample.

    Returns:
        ndarray: One action label per sample, in input row order.

    Raises:
        ValueError: If labels, effects or the availability mask are invalid.
    """
    effects, actions = _check_uplift(uplift, treatment_labels, control, available)
    # Sort before argmax so permuting the columns cannot change
    # a tied choice.
    order = np.argsort(actions[1:])
    best = order[effects[:, order].argmax(axis=1)]
    positive = effects[np.arange(len(best)), best] > 0
    return actions[np.where(positive, best + 1, 0)]


def _assignment_probabilities(propensity, n):
    if isinstance(propensity, dict):
        labels = _check_labels(list(propensity), 'propensity labels')
        is_float32 = all(isinstance(p, np.float32) for p in propensity.values())
        probabilities = _numeric(list(propensity.values()), 'propensity', 1)
        probabilities = np.broadcast_to(probabilities, (n, len(labels)))
    elif isinstance(propensity, pd.DataFrame):
        is_float32 = all(
            getattr(dtype, 'numpy_dtype', dtype) == np.float32 for dtype in propensity.dtypes
        )
        probabilities = _numeric(propensity, 'propensity', 2)
        labels = _columns(propensity, None, 'propensity')
        if len(probabilities) != n:
            raise ValueError("propensity must have one row per sample.")
    else:
        raise ValueError("Use a dict or a DataFrame of assignment probabilities by action.")
    # Float64 accumulation retains roundoff from
    # a float32 normalization. Keep the previous tolerance
    # (rtol=1e-7 plus atol=1e-8 at one) otherwise.
    tolerance = 2 * np.finfo(np.float32).eps if is_float32 else 1.1e-7
    if (np.any((probabilities < 0) | (probabilities > 1))
            or not np.allclose(probabilities.sum(axis=1), 1, atol=tolerance, rtol=0)):
        raise ValueError("Each row of propensity must be in [0, 1] and sum to one.")
    # An assignment with probability one excludes every other
    # action, even when a tiny positive probability fits inside
    # the sum tolerance.
    if np.any((probabilities == 1).any(axis=1) & ((probabilities > 0).sum(axis=1) > 1)):
        raise ValueError("An action with probability one must be the only possible action.")
    return probabilities, {label: j for j, label in enumerate(labels)}


def _policy_scores(y_true, treatment, propensity, outcome_predictions, outcome_labels):
    """Prepare IPS or DR contributions for any subset of row/action pairs."""
    y = _numeric(y_true, 'y_true', 1)
    actual = _check_labels(treatment, 'treatment')
    check_consistent_length(y, actual)
    p, columns = _assignment_probabilities(propensity, len(y))
    try:
        logged = np.array([columns[a] for a in actual])
    except KeyError as exc:
        raise ValueError(f"Missing propensity for action {exc}.") from exc
    if (p[np.arange(len(y)), logged] == 0).any():
        raise ValueError("An observed assignment has zero probability.")

    predictions = None
    if outcome_predictions is not None:
        predictions = _numeric(outcome_predictions, 'outcome_predictions', 2)
        labels = _columns(outcome_predictions, outcome_labels, 'outcome_predictions')
        check_consistent_length(y, predictions)
        if set(labels) != set(columns):
            raise ValueError("Prediction labels must match the actions in propensity.")
        order = {label: j for j, label in enumerate(labels)}
        predictions = predictions[:, [order[label] for label in columns]]
    elif outcome_labels is not None:
        raise ValueError("outcome_labels requires outcome_predictions.")

    def scores(rows, actions):
        probability = p[rows, actions]
        if (probability == 0).any():
            raise ValueError("Each rule needs positive probability on every row.")
        match = logged[rows] == actions
        values = np.zeros(len(rows)) if predictions is None else predictions[rows, actions]
        values[match] += (y[rows[match]] - values[match]) / probability[match]
        return values

    return logged, columns, scores


def _bootstrap_intervals(scores, baseline, n_bootstrap, confidence_level, random_state):
    """Draw the same customers for both fixed rules, one replicate at a time."""
    if not isinstance(n_bootstrap, (int, np.integer)) or n_bootstrap < 2:
        raise ValueError("n_bootstrap must be an integer of at least two.")
    level = float(_numeric(confidence_level, 'confidence_level', 0))
    if not 0 < level < 1:
        raise ValueError("confidence_level must be between 0 and 1.")
    rng = check_random_state(random_state)
    # Each score already includes the row's outcome,
    # assignment, propensity and, for DR,
    # the prediction for the corresponding action.
    difference = scores - baseline
    draws = np.empty((n_bootstrap, 3))
    for i in range(n_bootstrap):
        rows = rng.randint(len(scores), size=len(scores))
        draws[i] = scores[rows].mean(), baseline[rows].mean(), difference[rows].mean()
    tail = (1 - level) / 2
    return np.quantile(draws, [tail, 1 - tail], axis=0).T


def evaluate_policy(y_true, treatment, policy, *, control=None, propensity, reference_policy=None,
                    outcome_predictions=None, outcome_labels=None, n_bootstrap=None,
                    confidence_level=.95, random_state=None):
    """Estimate a fixed policy's mean outcome and gain over a reference rule.

    Use a randomized holdout. Freeze the policy and any outcome model before
    inspecting its outcomes. Inverse propensity scoring (IPS) averages over
    all rows. Supplying outcome predictions gives the doubly robust (DR)
    estimate, which uses IPS to correct the predicted mean.

    Optional percentile intervals resample independent holdout rows with
    replacement. Each draw uses the same rows for both rules.
    The intervals condition on the fitted models and rule. They exclude
    uncertainty from training, tuning or choosing a cutoff on this sample.

    Args:
        y_true (1D array-like): Observed outcomes, one per sample.
        treatment (1D array-like): Actions assigned in the experiment.
        policy (1D array-like): Action labels chosen for the same samples.
            All pandas inputs must have the same row index in the same order.
        control (str or number, optional): A constant reference action.
            Specify exactly one of ``control`` and ``reference_policy``.
        propensity (dict or DataFrame): Assignment probabilities for all actions.
            Use a label-to-probability dict for a common allocation or one
            DataFrame row per sample with actions as columns. Each row must sum
            to one. The assigned action and each rule's chosen action must have
            positive probability for that row.
        reference_policy (1D array-like, optional): Reference action labels for
            the same rows, such as the current targeting policy. All pandas
            inputs must have the same row index in the same order.
        outcome_predictions (2D array-like, optional): Predicted mean outcomes
            under every action for DR. Use the same units
            as ``y_true``, e.g. visit probabilities for a binary visit indicator.
        outcome_labels (1D array-like, optional): Prediction column labels, e.g.
            the learner's ``outcome_labels_``. Defaults to the DataFrame columns.
        n_bootstrap (int, optional): Number of bootstrap draws, at least two.
            By default only point estimates and counts are returned.
        confidence_level (float): Two-sided interval level between 0 and 1.
            Defaults to 0.95.
        random_state (int or RandomState, optional): Seed or random state
            for the bootstrap draws.

    Returns:
        sklearn.utils.Bunch: ``value`` and ``control_value`` estimate mean outcomes
        per sample. ``gain`` estimates their difference in the same units.
        ``n_matches`` and ``n_control`` count assignments matching the policy and
        control respectively, including rows with zero outcome.
        With bootstrapping, ``value_interval``, ``control_value_interval``
        and ``gain_interval`` are (lower, upper) pairs. A value interval is
        undefined (NaN) without matches for that rule. The gain interval
        needs matches for both rules where they differ. Identical rules
        always have zero gain. When ``reference_policy`` is supplied,
        ``reference_value``, ``n_reference`` and ``reference_value_interval``
        replace the corresponding control fields. ``n_disagreements`` counts
        rows on which the two rules chose different actions.

    Raises:
        ValueError: If the inputs are inconsistent or assignment probabilities
            do not support the comparison.

    Warns:
        UserWarning: If a rule has no matches, overall or among the samples
            where the two rules disagree. Without matches the IPS contribution
            is zero and DR relies entirely on predictions for that rule.
    """
    if (control is None) == (reference_policy is None):
        raise ValueError("Specify exactly one of control and reference_policy.")
    _check_indices(y_true, treatment, policy, propensity, outcome_predictions, reference_policy)
    chosen = _check_labels(policy, 'policy')
    check_consistent_length(y_true, chosen)
    if reference_policy is None:
        constant_action = _check_labels([control], 'control')[0]
        reference_name, reference_label = 'control', 'control'
    else:
        reference_labels = _check_labels(reference_policy, 'reference_policy')
        check_consistent_length(y_true, reference_labels)
        reference_name, reference_label = 'reference', 'the reference policy'
    logged, columns, score = _policy_scores(
        y_true, treatment, propensity, outcome_predictions, outcome_labels
    )
    rows = np.arange(len(logged))
    try:
        selected = np.array([columns[a] for a in chosen])
        if reference_policy is None:
            reference = columns[constant_action]
        else:
            reference = np.array([columns[a] for a in reference_labels])
    except KeyError as exc:
        raise ValueError(f"Missing propensity for action {exc}.") from exc

    changed = selected != reference

    def count_matches(action, name):
        match = logged == action
        count = int(match.sum())
        has_evidence = not changed.any() or match[changed].any()
        if not count:
            warnings.warn(f"No assignments match {name} on this holdout.",
                          UserWarning, stacklevel=3)
        elif not has_evidence:
            warnings.warn(f"No assignments match {name} where the policies differ.",
                          UserWarning, stacklevel=3)
        return count, has_evidence

    with np.errstate(over='raise', invalid='raise'):
        try:
            scores = score(rows, selected)
            baseline = score(rows, reference)
            n_matches, policy_evidence = count_matches(selected, 'the policy')
            n_reference, reference_evidence = count_matches(reference, reference_label)
            result = Bunch(value=float(scores.mean()),
                           gain=float((scores - baseline).mean()), n_matches=n_matches)
            result[f'{reference_name}_value'] = float(baseline.mean())
            result[f'n_{reference_name}'] = n_reference
            if reference_policy is not None:
                result.n_disagreements = int(changed.sum())
            if n_bootstrap is not None:
                value, reference_value, gain = _bootstrap_intervals(
                    scores, baseline, n_bootstrap, confidence_level, random_state
                )
                missing = (np.nan, np.nan)
                result.value_interval = tuple(value) if n_matches else missing
                result[f'{reference_name}_value_interval'] = (
                    tuple(reference_value) if n_reference else missing
                )
                result.gain_interval = (
                    tuple(gain) if policy_evidence and reference_evidence else missing
                )
            return result
        except FloatingPointError as exc:
            raise ValueError(
                "Non-finite score. Check outcomes and assignment probabilities."
            ) from exc
