"""Qini strategies, independent finite-sample references and normalization."""

from fractions import Fraction
from itertools import product

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import auc, roc_auc_score

from sklift.metrics import perfect_qini_curve, qini_auc_score, qini_curve


@pytest.mark.parametrize("strategy, area", [("overall", 3), ("by_group", 2)])
def test_same_curve_different_normalization(strategy, area):
    y, treatment = [1, 0, 1, 0], [1, 1, 0, 0]
    scores = [1, 0, 0, 1]
    curve = qini_curve(y, scores, treatment, strategy=strategy)
    np.testing.assert_array_equal(curve, [[0, 2, 4], [0, 1, 0]])
    assert auc(*curve) == 2
    assert auc(*perfect_qini_curve(y, treatment, strategy=strategy)) == area
    assert qini_auc_score(y, scores, treatment, strategy=strategy) == pytest.approx(2 / area)


@pytest.mark.parametrize("scores, overall, by_group", [
    ([6, 7, 4, 0, 5, 2, 1, 3], 37 / 72, 1 / 4),
    ([1, 0, 4, 5, 7, 2, 6, 3], 25 / 72, 1 / 2),
])
def test_strategies_choose_different_winners(scores, overall, by_group):
    y = [1, 0, 0, 1, 1, 0, 0, 1]
    treatment = [1, 1, 0, 0, 1, 1, 0, 0]
    assert qini_auc_score(y, scores, treatment) == pytest.approx(overall)
    assert qini_auc_score(y, scores, treatment, strategy="by_group") == pytest.approx(by_group)


@pytest.mark.parametrize("negative_effect", [True, False])
def test_strategy_is_keyword_only_and_defaults_to_overall(negative_effect):
    y, scores, t = [1, 1, 0, 1, 0], [3, 3, 2, 0, 2], [1, 1, 1, 0, 0]
    for metric, args in [
        (qini_curve, (y, scores, t)),
        (perfect_qini_curve, (y, t, negative_effect)),
        (qini_auc_score, (y, scores, t, negative_effect)),
    ]:
        np.testing.assert_equal(metric(*args), metric(*args, strategy="overall"))
        with pytest.raises(TypeError):
            metric(*args, "by_group")
        with pytest.raises(ValueError, match="strategy"):
            metric(*args, strategy="global")


def _exact_curve(y, scores, treated):
    """Sum responders' exact selection probabilities, breaking ties uniformly."""
    def responses(labels, ranks, q):
        total = 0
        for label, score in zip(labels, ranks):
            if label:
                ahead = sum(s > score for s in ranks)
                available = len(ranks) * q - ahead
                total += min(1, max(0, available / ranks.count(score)))
        return total

    n = len(y)
    t_scores, c_scores = scores[:treated], scores[treated:]
    knots = {Fraction(0)}
    for group in (t_scores, c_scores):
        for score in group:
            knots.add(Fraction(sum(s >= score for s in group), len(group)))
    scale = Fraction(treated, n - treated)
    x = [n * q for q in sorted(knots)]
    gain = [responses(y[:treated], t_scores, q) - scale * responses(y[treated:], c_scores, q)
            for q in sorted(knots)]
    area = sum((b - a) * (u + v) / 2 for a, b, u, v in zip(x, x[1:], gain, gain[1:]))
    return x, gain, area - n * gain[-1] / 2


@pytest.mark.parametrize("n", [2, 3, 4])
def test_by_group_exhaustive_binary_scores(n):
    # Up to relabeling rows, enumerate every allocation, outcome and
    # two-level ranking. Two levels suffice to attain the optimum.
    vectors = list(product((0, 1), repeat=n))
    for treated in range(1, n):
        t = [1] * treated + [0] * (n - treated)
        for y in vectors[1:-1]:
            exact = [_exact_curve(y, scores, treated) for scores in vectors]
            best = max(area for _, _, area in exact)
            xp, gp = perfect_qini_curve(y, t, strategy="by_group")
            assert auc(xp, gp) - n * gp[-1] / 2 == pytest.approx(float(best))
            for scores, (x, gain, area) in zip(vectors, exact):
                actual = qini_curve(y, scores, t, strategy="by_group")
                np.testing.assert_allclose(actual, np.array([x, gain], dtype=float), atol=1e-14)
                if best:
                    value = qini_auc_score(y, scores, t, strategy="by_group")
                    assert value == pytest.approx(float(area / best), abs=1e-14)
                else:
                    with pytest.raises(ValueError):
                        qini_auc_score(y, scores, t, strategy="by_group")


@pytest.mark.parametrize("treated", [1, 20, 50, 80, 99])
def test_by_group_matches_roc_and_integrals(treated):
    rng = np.random.default_rng(349 + treated)
    n = 100
    t = rng.permutation(np.arange(n) < treated)
    for i in range(8):
        y = rng.binomial(1, np.where(t, .8, .3) if i % 2 else .65, size=n)
        scores = rng.normal(size=n) if i % 3 else rng.integers(4, size=n)
        if i == 0:
            scores[:] = 0
        rates = [y[mask].mean() for mask in (t, ~t)]
        variances = [p * (1 - p) for p in rates]
        contributions = [
            v * (2 * roc_auc_score(y[mask], scores[mask]) - 1) if v else 0
            for v, mask in zip(variances, (t, ~t))
        ]
        value = qini_auc_score(y, scores, t, strategy="by_group")
        expected = (contributions[0] - contributions[1]) / sum(variances)
        assert value == pytest.approx(expected, abs=1e-13)
        assert abs(value) <= 1 + 1e-14
        assert qini_auc_score(y, -scores, t, strategy="by_group") == pytest.approx(-value)

        x, gain = qini_curve(y, scores, t, strategy="by_group")
        assert x[0] == gain[0] == 0 and x[-1] == n and np.all(np.diff(x) > 0)
        delta = rates[0] - rates[1]
        assert gain[-1] == pytest.approx(treated * delta)
        if i == 0:
            assert len(x) == 2 and value == 0
        baseline = n * gain[-1] / 2
        for negative in (True, False):
            if not negative and not 0 < delta < 1:
                continue
            xp, gp = perfect_qini_curve(y, t, negative, strategy="by_group")
            assert xp[0] == gp[0] == 0 and xp[-1] == n and np.all(np.diff(xp) > 0)
            q = xp / n
            if negative:
                height = np.minimum(q, rates[0]) - np.maximum(0, q + rates[1] - 1)
                weight = sum(variances)
            else:
                height = np.minimum(q, delta)
                weight = delta * (1 - delta)
            np.testing.assert_allclose(gp, treated * height, atol=1e-13)
            denominator = auc(xp, gp) - baseline
            assert denominator == pytest.approx(n * treated * weight / 2)
            score = qini_auc_score(y, scores, t, negative, strategy="by_group")
            assert score == pytest.approx((auc(x, gain) - baseline) / denominator, abs=1e-12)


def test_by_group_is_invariant_to_tie_order_and_separate_monotone_transforms():
    y = np.array([1, 0, 1, 0, 1, 1, 0])
    t = np.array([0, 1, 1, 0, 1, 0, 0])
    scores = np.array([2, 3, 3, 1, 2, 1, 0])
    order = [0, 2, 1, 5, 4, 3, 6]
    transformed = np.where(t, scores - 10, scores**3)
    for metric in (qini_curve, qini_auc_score):
        expected = metric(y, scores, t, strategy="by_group")
        np.testing.assert_equal(metric(y, transformed, t, strategy="by_group"), expected)
        permuted = metric(y[order], scores[order], t[order], strategy="by_group")
        np.testing.assert_equal(permuted, expected)


@pytest.mark.parametrize("dtype", [bool, np.uint8, np.uint64, np.int64, np.float16, np.float32])
def test_by_group_shared_knot_and_perfect_ranking(dtype):
    # 1/5 and 1 - 8/10 describe the same coverage.
    y = np.repeat([1, 0, 1, 0], [1, 4, 8, 2]).astype(dtype)
    t = np.repeat([1, 0], [5, 10]).astype(dtype)
    scores = (y == t).astype(dtype)
    expected = [[0, 3, 15], [0, 1, -3]]
    np.testing.assert_allclose(perfect_qini_curve(y, t, strategy="by_group"), expected)
    np.testing.assert_allclose(qini_curve(y, scores, t, strategy="by_group"), expected)
    assert qini_auc_score(y, scores, t, strategy="by_group") == pytest.approx(1)
    assert qini_auc_score(y, 1 - scores, t, strategy="by_group") == pytest.approx(-1)


@pytest.mark.parametrize("scores", [
    [2**53 + 1, float(2**53), 0, 1],
    [np.int64(2**53 + 1), float(2**53), 0, 1],
    np.array([2**63 + 1, 2**63, 0, 1], dtype=np.uint64),
    np.array([65504, -65504, -65504, 65504], dtype=np.float16),
])
def test_by_group_preserves_score_order(scores):
    y, t = [1, 0, 1, 0], [1, 1, 0, 0]
    with np.errstate(over="raise"):
        curve = qini_curve(y, scores, t, strategy="by_group")
        np.testing.assert_array_equal(curve, [[0, 2, 4], [0, 1, 0]])
        assert qini_auc_score(y, scores, t, strategy="by_group") == 1


def test_by_group_distinguishes_close_knots_and_small_positive_effect():
    # The two responder fractions differ by 1 / (m**2 - 1).
    m = 100_000
    t = np.arange(2 * m) < m + 1
    y = np.repeat([1, 0, 1, 0], [m // 2, m // 2 + 1, m // 2 - 1, m // 2])
    pt, pc = Fraction(m // 2, m + 1), Fraction(m // 2 - 1, m - 1)
    delta = pt - pc
    x, gain = qini_curve(y, y, t, strategy="by_group")
    assert len(x) == 4 and np.all(np.diff(x) > 0)
    np.testing.assert_array_equal(gain, [0, 0, 1 / (m - 1), 1 / (m - 1)])
    xp, gp = perfect_qini_curve(y, t, False, strategy="by_group")
    assert xp[1] == pytest.approx(float(len(y) * delta), rel=1e-13)
    assert gp[-1] == pytest.approx(float((m + 1) * delta), rel=1e-13)
    baseline = len(y) * gain[-1] / 2
    integrated = (auc(x, gain) - baseline) / (auc(xp, gp) - baseline)
    value = qini_auc_score(y, y, t, False, strategy="by_group")
    assert value == pytest.approx(integrated, abs=1e-14)
    for scores, sign in [(y, -1), (np.where(t, y, -y), 1)]:
        expected = (pt * (1 - pt) + sign * pc * (1 - pc)) / (delta * (1 - delta))
        value = qini_auc_score(y, scores, t, False, strategy="by_group")
        assert value == pytest.approx(float(expected), rel=1e-13)


def test_by_group_single_response():
    t = np.arange(10_000) < 100
    y = np.zeros(len(t), dtype=np.uint8)
    y[-1] = 1
    assert qini_auc_score(y, y, t, strategy="by_group") == -1
    assert qini_auc_score(y, 1 - y, t, strategy="by_group") == 1


@pytest.mark.parametrize("y, negative", [
    ([1, 0, 1, 0], False), ([1, 1, 0, 0], False), ([1, 1, 0, 0], True),
    ([0, 0, 1, 1], True),
])
def test_by_group_zero_area_still_allows_curves(y, negative):
    t = [1, 1, 0, 0]
    x, gain = qini_curve(y, y, t, strategy="by_group")
    xp, gp = perfect_qini_curve(y, t, negative, strategy="by_group")
    assert np.all(np.diff(xp) > 0)
    assert auc(xp, gp) == x[-1] * gain[-1] / 2
    with pytest.raises(ValueError):
        qini_auc_score(y, y, t, negative, strategy="by_group")


def test_by_group_negative_effect_invalidates_only_zero_downlift_reference():
    y, t = [1, 0, 1, 1], [1, 1, 0, 0]
    assert qini_curve(y, y, t, strategy="by_group")[1][-1] == -1
    assert qini_auc_score(y, y, t, strategy="by_group") == 1
    with pytest.raises(ValueError, match="negative_effect"):
        perfect_qini_curve(y, t, False, strategy="by_group")
    with pytest.raises(ValueError, match="negative_effect"):
        qini_auc_score(y, y, t, False, strategy="by_group")


@pytest.mark.parametrize("metric", [qini_curve, qini_auc_score])
def test_by_group_indexed_scores(metric):
    y = pd.Series([1, 0, 1, 0], index=[7, 2, 4, 1])
    t = pd.Series([1, 1, 0, 0], index=y.index)
    scores = pd.Series([3, 2, 0, 1], index=y.index)
    result = metric(y, scores, t, strategy="by_group")
    np.testing.assert_equal(metric(y, scores.to_frame(), t, strategy="by_group"), result)
    with pytest.raises(ValueError, match="indices"):
        metric(y, scores.iloc[::-1], t, strategy="by_group")


@pytest.mark.parametrize("scores", [
    np.ones((4, 2)), [0, 1, np.nan, 0], np.ma.array([3, 2, 0, 1], mask=[0, 0, 1, 0]),
])
def test_by_group_rejects_invalid_scores(scores):
    for metric in (qini_curve, qini_auc_score):
        with pytest.raises(ValueError):
            metric([1, 0, 1, 0], scores, [1, 1, 0, 0], strategy="by_group")


def test_by_group_requires_binary_vectors_with_both_classes():
    y, t = np.array([1, 0, 1, 0]), np.array([1, 1, 0, 0])
    for labels, treatment in [
        (y * 0, t), (y, t * 0), (y, 1 + t * 0), (y[:, None], t), (y, t[:, None]),
        (np.ma.array(y, mask=y == 1), t), (y, np.ma.array(t, mask=t == 1)),
    ]:
        for metric in (qini_curve, qini_auc_score):
            with pytest.raises(ValueError):
                metric(labels, [3, 2, 0, 1], treatment, strategy="by_group")
        with pytest.raises(ValueError):
            perfect_qini_curve(labels, treatment, strategy="by_group")
