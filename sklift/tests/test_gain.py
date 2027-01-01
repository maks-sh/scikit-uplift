"""Tests of cumulative gain through the public ranking and scoring APIs."""

from inspect import signature
from itertools import combinations, permutations

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LinearRegression
from sklearn.metrics import auc
from sklearn.model_selection import cross_validate

from sklift.metrics import evaluate_policy, gain_auc_score, gain_curve, make_uplift_scorer
from sklift.models import TLearner


HALF = {0: .5, 1: .5}


@pytest.mark.parametrize("y, gain, area", [
    ([1, 0, 0, 1], [0, .5, 0], .25),
    ([4, 2, 1, 3], [0, 1, 0], .5),
    ([-1.5, -2, -3, .5], [0, .25, -1.5], .5),
    ([0] * 4, [0, 0, 0], 0),
])
def test_gain_with_two_score_blocks(y, gain, area):
    # At half coverage the gain is the top pair's difference divided by two.
    t = [1, 0, 1, 0]
    s = np.array([0, 0, -1, -1])
    for scores in (s, s[:, None]):
        q, g = gain_curve(y, scores, t, propensity=HALF)
        np.testing.assert_array_equal(q, [0, .5, 1])
        np.testing.assert_array_equal(g, gain)
        assert gain_auc_score(y, scores, t, propensity=HALF) == area
    assert gain_auc_score(y, -s, t, propensity=HALF) == -area


def test_constant_outcome_and_one_arm_in_prefix():
    # The first customer is treated. IPS has a nonzero sample contribution
    # even under a constant outcome. Correct action means remove this noise.
    args = ([10] * 4, [4, 3, 2, 1], [1, 0, 1, 0])
    _, gain = gain_curve(*args, propensity=HALF)
    np.testing.assert_array_equal(gain, [0, 5, 0, 5, 0])
    assert gain_auc_score(*args, propensity=HALF) == 2.5
    kw = dict(propensity=HALF, outcome_predictions=np.full((4, 2), 10), outcome_labels=[0, 1])
    np.testing.assert_array_equal(gain_curve(*args, **kw)[1], np.zeros(5))
    assert gain_auc_score(*args, **kw) == 0


@pytest.mark.parametrize("dr", [False, True])
def test_every_threshold_matches_policy_gain_and_pairwise_area(dr):
    ids = [91, 7, 4, 62, 5, 8]
    y = pd.Series([-1.5, 1, 0, 2, -2, 6], index=ids)
    s = pd.Series([9, 7, 7, 7, 0, -1], index=ids)
    t = pd.Series([1, 0, 1, 1, 0, 1], index=ids)
    p = pd.Series([.1, .25, .5, .7, .3, .85], index=ids)
    kw = dict(propensity=pd.DataFrame({1: p, 0: 1 - p}))
    m0, m1 = (y * 0, y * 0)
    if dr:
        m0 = pd.Series([0, 3, 0, 1, 5, 2], index=ids)
        m1 = pd.Series([3, 2, -3, 0, 1, 7], index=ids)
        kw['outcome_predictions'] = pd.DataFrame({0: m0, 1: m1})

    q, g = gain_curve(y, s, t, **kw)
    np.testing.assert_allclose(q, [0, 1/6, 4/6, 5/6, 1])
    for threshold, gain in zip(s.unique(), g[1:]):
        policy = (s >= threshold).astype(int)
        if policy.sum() == 1:
            with pytest.warns(UserWarning, match="No assignments match control"):
                result = evaluate_policy(y, t, policy, control=0, **kw)
        else:
            result = evaluate_policy(y, t, policy, control=0, **kw)
        assert gain == pytest.approx(result.gain)

    # Independent pairwise form, including pairs tied on score.
    gamma = m1 - m0 + t * (y - m1) / p - (1 - t) * (y - m0) / (1 - p)
    expected = sum(np.sign(s[i] - s[j]) * (gamma[i] - gamma[j])
                   for i, j in combinations(ids, 2)) / (2 * len(y)**2)
    value = gain_auc_score(y, s, t, **kw)
    assert value == pytest.approx(expected)
    assert value == pytest.approx(auc(q, g - q * g[-1]))
    assert gain_auc_score(y, s * 0, t, **kw) == 0
    assert gain_curve(y, s * 0, t, **kw)[1][-1] == g[-1]
    if dr:
        kw['outcome_predictions'] += 100
        assert gain_auc_score(y + 100, s, t, **kw) == pytest.approx(value)
        kw['outcome_predictions'] *= 10
        assert gain_auc_score((y + 100) * 10, s, t, **kw) == pytest.approx(10 * value)


def test_gain_ties_are_invariant_to_row_order_and_cancellation():
    y = np.array([5e16, .5, 5e16, 0])
    t = np.array([1, 1, 0, 0])
    s = np.array([2, 2, 2, 1])
    for order in permutations(range(4)):
        args = tuple(a[list(order)] for a in (y, s, t))
        q, g = gain_curve(*args, propensity=HALF)
        np.testing.assert_array_equal(q, [0, .75, 1])
        np.testing.assert_array_equal(g, [0, .25, .25])
        assert gain_auc_score(*args, propensity=HALF) == 1/32


@pytest.mark.parametrize('scores', [
    np.array([2**63 + 1, 2**63], dtype=np.uint64),
    [2**53 + 1, float(2**53)],
    [np.int64(2**53 + 1), float(2**53)],
    [np.float32(1.), 1 - 2**-30],
    [2**64 + 1, np.longdouble(2**64)],
    np.array([2, 0, 1, 0])[::2],
])
def test_gain_preserves_close_ranks_and_small_centered_area(scores):
    # Rounding the last ordinate before subtracting the chord loses this area.
    y = [2**52, -(2**52 + 1)]
    assert gain_auc_score(y, scores, [1, 0], propensity=HALF) == -.25


@pytest.mark.parametrize("bad", [
    dict(y_true=[np.inf, 2]), dict(y_true=["1", "2"]), dict(y_true=[0]),
    dict(y_true=np.ma.array([1, 2], mask=[True, False])),
    dict(uplift=[1, np.nan]), dict(uplift=[np.inf, 2]), dict(uplift=np.ones((2, 2))),
    dict(uplift=np.ma.array([[1], [2]], mask=[[False], [True]])),
    dict(treatment=[1, 1]), dict(treatment=[0, 0]), dict(treatment=[0, 2]),
    dict(treatment=[[1], [0]]), dict(propensity={0: .5, 1: .4}),
    dict(propensity={0: 0., 1: 1.}), dict(propensity={0: .4, 1: .4, 2: .2}),
    dict(propensity=pd.DataFrame({0: [0., .4], 1: [1., .6]})),
    dict(propensity=pd.DataFrame({0: [.5], 1: [.5]})),
    dict(propensity={0: 1., 1: 1e-10}), dict(propensity={0: .5, 1: np.nan}),
    dict(outcome_predictions=np.ones((2, 2))), dict(outcome_labels=[0, 1]),
    dict(outcome_predictions=np.ones((2, 2)), outcome_labels=[1, 2]),
    dict(y_true=[np.finfo(float).max, 0]), dict(uplift=[10**1000, 0]),
])
def test_invalid_gain_inputs(bad):
    kwargs = dict(y_true=[1, 0], uplift=[2, 1], treatment=[1, 0], propensity=HALF)
    kwargs.update(bad)
    for metric in (gain_curve, gain_auc_score):
        with pytest.raises(ValueError):
            metric(**kwargs)


@pytest.mark.parametrize('key', ['uplift', 'treatment', 'propensity', 'outcome_predictions'])
def test_gain_checks_row_labels_before_sorting(key):
    ids = [2**53 + 1, 7]
    args = dict(y_true=pd.Series([7, 1], index=ids), uplift=pd.Series([2, 1], index=ids),
                treatment=pd.Series([1, 0], index=ids),
                propensity=pd.DataFrame(HALF, index=ids),
                outcome_predictions=pd.DataFrame({0: 1, 1: 7}, index=ids))
    args[key].index = [float(2**53), 7.]
    with pytest.raises(ValueError, match='indices'):
        gain_curve(**args)


def test_gain_scorer_selects_aligned_rows_in_each_fold():
    ids = [37, 8, 9, 2, 44, 11, 61, 31]
    X = pd.DataFrame({'segment': [1, 1, 0, 0] * 2}, index=ids)
    t = pd.Series([1, 0, 1, 0] * 2, index=ids)
    y = pd.Series([7, 1, 0, 2, 5, 2, 1, 3], index=ids)
    p = pd.Series([.2, .6, .5, .3, .4, .8, .6, .2], index=ids)
    kw = dict(propensity=pd.DataFrame({0: 1 - p, 1: p}),
              outcome_predictions=pd.DataFrame({0: 1, 1: X.segment * 2}))
    scorer = make_uplift_scorer('gain_auc_score', t.iloc[::-1],
                                **{key: val.iloc[::-1] for key, val in kw.items()})
    key = 'params' if 'params' in signature(cross_validate).parameters else 'fit_params'
    result = cross_validate(TLearner(LinearRegression()), X, y, cv=2, scoring=scorer,
                            error_score='raise', **{key: {'treatment': t}})
    for fold, rows in enumerate((ids[:4], ids[4:])):
        expected = gain_auc_score(y.loc[rows], X.segment.loc[rows], t.loc[rows],
                                  **{k: v.loc[rows] for k, v in kw.items()})
        assert result['test_score'][fold] == pytest.approx(expected)
    with pytest.raises(ValueError, match='propensity'):
        make_uplift_scorer('gain_auc_score', t)
    with pytest.raises(ValueError, match='indices'):
        make_uplift_scorer('gain_auc_score', t.iloc[::-1], **kw)
    with pytest.raises(TypeError, match='DataFrame'):
        make_uplift_scorer('gain_auc_score', t, propensity=HALF,
                           outcome_predictions=np.ones((len(t), 2)))


@pytest.mark.parametrize("metric", [gain_curve, gain_auc_score])
def test_gain_rejects_nested_mask(metric):
    scores = [[3], np.ma.array([2], mask=True), [1], [0]]
    with pytest.raises(ValueError, match="uplift.*masked"):
        metric([1, 0, 1, 0], scores, [1, 1, 0, 0], propensity=HALF)
