"""Cross-validation scores for mutually exclusive treatment policies."""

from functools import partial

import pandas as pd
from sklearn.pipeline import Pipeline

from ..utils._validation import _check_indices, _check_labels
from .policy import _assignment_probabilities, evaluate_policy, recommend_treatment


def _check_row_ids(series, name):
    if not isinstance(series, pd.Series):
        raise TypeError(f"{name} must be a pandas Series indexed by sample ID.")
    _check_sample_ids(series.index, name)


def _check_sample_ids(index, name):
    missing = (any((codes == -1).any() for codes in index.codes)
               if isinstance(index, pd.MultiIndex) else index.hasnans)
    if not index.is_unique or missing:
        raise ValueError(f"{name} must have a unique index without missing IDs.")


def _score_policy(estimator, X, y, *, metric_name, treatment, arms, propensity, available):
    _check_row_ids(y, 'y')
    _check_indices(X, y)
    # The validation fold may be out of order. Use positions so that
    # boolean IDs are never interpreted as a mask.
    rows = treatment.index.get_indexer(y.index)
    if (rows < 0).any():
        raise ValueError("The treatment index must contain all validation IDs.")

    learner = estimator
    while isinstance(learner, Pipeline):
        learner = learner[-1]
    if not hasattr(learner, 'treatment_labels_') or not hasattr(learner, 'control_'):
        raise TypeError("The fitted learner must expose treatment_labels_ and control_.")
    labels, control = learner.treatment_labels_, learner.control_
    actual = treatment.iloc[rows]
    if set(actual) != arms or {control, *labels} != arms:
        raise ValueError("Every training and validation fold must contain all treatment groups.")

    p = propensity.iloc[rows] if isinstance(propensity, pd.DataFrame) else propensity
    allowed = available.iloc[rows] if available is not None else None
    # Check the selected IDs even if the learner returns
    # an unindexed array.
    _check_indices(y, actual, p, allowed)
    uplift = estimator.predict(X)
    _check_indices(y, uplift)
    policy = recommend_treatment(uplift, labels, control=control, available=allowed)
    result = evaluate_policy(y, actual, policy, control=control, propensity=p)
    return result[metric_name]


def make_policy_scorer(metric_name, treatment, *, propensity, available=None):
    """Score a multi-treatment learner's decisions on each validation fold.

    Pass a pandas Series as ``y`` and keep its original sample IDs across
    splits. Use folds containing every treatment group, including control,
    in both training and validation. Pass the assignments to fit separately.

    Args:
        metric_name (str): ``'value'`` estimates the mean outcome of the
            recommended actions by inverse propensity scoring. ``'gain'``
            subtracts the estimate for always choosing the learner's control.
        treatment (pandas.Series): Assignments for all samples. Use unique
            IDs without missing values as the index.
        propensity (dict or pandas.DataFrame): Assignment probabilities for
            every action including control. Use a dict for common probabilities
            or a DataFrame with the same row index and order as treatment.
        available (pandas.DataFrame, optional): Boolean eligibility flags with
            the same row index and order as treatment and one column per
            active treatment in the learner's prediction order.

    Returns:
        callable: A higher-is-better scorer accepting a fitted learner or
        pipeline, X and y. The learner must expose ``treatment_labels_`` and
        ``control_`` and predict one uplift column per active treatment.

    Raises:
        TypeError: If the assignments or eligibility flags lack row IDs.
        ValueError: If the metric, sample IDs or treatment groups are invalid.
    """
    if metric_name not in ('gain', 'value'):
        raise ValueError("metric_name must be 'gain' or 'value'.")
    _check_row_ids(treatment, 'treatment')
    if available is not None and not isinstance(available, pd.DataFrame):
        raise TypeError("available must be a pandas DataFrame indexed by sample ID.")
    _check_indices(treatment, propensity, available)
    arms = set(_check_labels(treatment, 'treatment'))
    _, columns = _assignment_probabilities(propensity, len(treatment))
    if len(arms) < 2 or arms != columns.keys():
        raise ValueError(
            "treatment and propensity must contain the same groups, including control."
        )
    return partial(_score_policy, metric_name=metric_name, treatment=treatment, arms=arms,
                   propensity=propensity, available=available)
