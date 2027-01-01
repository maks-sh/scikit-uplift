"""Fixed rankings, paired half-samples and the public RATE contract."""

from math import sqrt

import numpy as np
import pandas as pd
import pytest

from sklift import metrics
from sklift.metrics import gain_auc_score, rank_average_treatment_effect


HALF = {0: .5, 1: .5}


def rate(**changes):
    args = dict(y_true=[4, 2, 1, 3], uplift=[1, 1, 0, 0], treatment=[1, 0, 1, 0],
                propensity=HALF, n_resamples=30, random_state=7)
    return rank_average_treatment_effect(**dict(args, **changes))


def test_public_rate_zero_ate():
    assert 'rank_average_treatment_effect' in metrics.__all__
    # Gamma = (8, -4, 2, -6). Uniform selection inside each tie gives
    # TOC values 2, 2, 2/3 and 0. The cumulative gain triangle has height 1.
    assert rate().estimate == .5
    assert rate(target='autoc').estimate == pytest.approx(7 / 6)
    assert rate(reference_uplift=[0, 0, 1, 1]).estimate == 1.


@pytest.mark.parametrize('target, delta, half_delta', [
    ('qini', -1 / 4, -1 / 4), ('autoc', -7 / 12, -1 / 2)])
def test_paired_binary_rate_recomputes_ties(target, delta, half_delta):
    # Gamma = (0, -2, 0, 0). The only nonzero effect moves from the
    # top tie to the bottom tie. Seed 4 draws {0, 1} and {0, 2}.
    # In the first half only the candidate has a tie. In the second
    # half both contributions vanish, so its paired difference is zero.
    result = rate(y_true=[0, 1, 0, 0], reference_uplift=[1, 0, 1, 0],
                  target=target, random_state=4, n_resamples=2)
    assert result.estimate == pytest.approx(delta)
    assert result.standard_error == pytest.approx(abs(half_delta) / sqrt(2))


@pytest.mark.parametrize('target', ['qini', 'autoc'])
def test_rate_uses_shared_halves_and_recomputes_ranks(target):
    # Exactly one treated customer. Halves without that customer are valid.
    y = np.array([-2., 0., 3., 1., -4.])
    t = np.array([1, 0, 0, 0, 0])
    p = np.array([.012, .2, .8, .5, .4])
    a = np.array([5, 4, 3, -1, -2])
    b = np.array([1, 5, 4, 2, 3])
    m = np.arange(5.)
    gamma = 1 + np.where(t, (y - m - 1) / p, -(y - m) / (1 - p))
    args = dict(y_true=y, treatment=t, propensity=pd.DataFrame({1: p, 0: 1 - p}),
                outcome_predictions=np.column_stack([m + 1, m]), outcome_labels=[1, 0])
    result = rate(**args, uplift=a[:, None], reference_uplift=b, target=target)
    if target == 'qini':
        assert result.estimate == pytest.approx(
            gain_auc_score(uplift=a, **args) - gain_auc_score(uplift=b, **args))

    def score(s, rows):
        v = gamma[rows][np.argsort(-s[rows])]
        q = np.arange(1, len(v) + 1) / len(v)
        gap = v.cumsum() / len(v) - q * v.mean()
        return (gap if target == 'qini' else gap / q).mean()

    rng = np.random.RandomState(7)
    halves = [rng.choice(5, 2, replace=False) for _ in range(30)]
    differences = [score(a, h) - score(b, h) for h in halves]
    assert result.standard_error == pytest.approx(np.std(differences, ddof=1))
    reverse = rate(**args, uplift=b, reference_uplift=a, target=target,
                   random_state=np.random.RandomState(7), n_resamples=np.int64(30))
    assert reverse.estimate == -result.estimate
    assert reverse.standard_error == result.standard_error


@pytest.mark.parametrize('target', ['qini', 'autoc'])
@pytest.mark.parametrize('change', [
    dict(uplift=[1] * 4), dict(y_true=[0] * 4),
    dict(reference_uplift=[3, 3, -5, -5]),
])
def test_zero_spread_warns(target, change):
    with pytest.warns(RuntimeWarning, match="Zero variation"):
        result = rate(target=target, **change)
    assert result.estimate == result.standard_error == 0


@pytest.mark.parametrize('target, delta, se', [
    ('qini', 1 / 8, sqrt(2) / 4), ('autoc', 1 / 4, sqrt(2) / 2)])
def test_rate_cancels_before_rounding_points_and_replicates(target, delta, se):
    # Gamma = (1e17, 1, -1, 0). Swapping only the middle ranks leaves
    # a small nonzero difference even when both scores round to the same float.
    args = dict(y_true=[5e16, -.5, -.5, 0], uplift=[4, 3, 2, 1], target=target)
    assert rate(**args, reference_uplift=[4, 2, 3, 1]).estimate == delta
    # Seed 4 draws {0,1} and {0,2}. Their very large contrasts differ by
    # 1/2 for QINI or 1 for AUTOC. Rounding first would give zero spread.
    result = rate(**args, reference_uplift=[1, 2, 3, 4], n_resamples=2, random_state=4)
    assert result.standard_error == pytest.approx(se)


def test_paired_rate_outside_float_range():
    # Each AUTOC is representable, but the difference is 7/6 of float64 max.
    x = np.finfo(float).max / 2
    with pytest.raises(ValueError, match='floating-point range'):
        rate(y_true=[x, -x, -x, x], reference_uplift=[0, 0, 1, 1], target='autoc')


@pytest.mark.parametrize('scores', [
    [np.uint64(2**63 + 1), np.uint64(2**63), 1, 0],
    [2**53 + 1, float(2**53), 1, 0],
    [np.float32(1), 1 - 2**-30, -2, -3]])
def test_rate_preserves_distinct_ranks(scores):
    assert rate(uplift=scores) == rate(uplift=[4, 3, 2, 1])


@pytest.mark.parametrize('index', [[1, 2, 3, 4], [4, 3, 2, 2], [4, 3, 2, None]])
def test_paired_row_ids(index):
    with pytest.raises(ValueError, match="indices|unique"):
        rate(y_true=pd.Series([4, 2, 1, 3], index=[4, 3, 2, 1]),
             reference_uplift=pd.Series([1, 2, 3, 4], index=index))


@pytest.mark.parametrize('bad', [
    dict(target='other'), dict(n_resamples=1), dict(n_resamples=3.5),
    dict(n_resamples=np.timedelta64(3, 'D')), dict(n_resamples=np.timedelta64(3, 'ns')),
    dict(reference_uplift=np.zeros((4, 2))), dict(reference_uplift=[1, 3]),
    dict(reference_uplift=[0, np.inf, 0, 1]), dict(treatment=[1] * 4),
    dict(propensity={0: 1., 1: 0.}), dict(propensity={1: 1.}),
    dict(y_true=[1, 2, 3], uplift=[2, 1, 0], treatment=[1, 0, 1])])
def test_rate_invalid_inputs(bad):
    with pytest.raises(ValueError):
        rate(**bad)


@pytest.mark.parametrize("name", ["uplift", "reference_uplift"])
def test_rate_rejects_nested_mask(name):
    scores = ([3], [2], [1], np.ma.array([0], mask=True))
    with pytest.raises(ValueError, match="uplift.*masked"):
        rate(**{name: scores})
