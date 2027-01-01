"""Exercise invalid binary outcomes without fitting a model inside pytest.raises."""

from decimal import Decimal
from fractions import Fraction

import numpy as np
import pandas as pd
import pytest

from sklift.metrics import (
    perfect_qini_curve, perfect_uplift_curve, qini_auc_score, qini_curve,
    uplift_auc_score, uplift_curve,
)


@pytest.mark.parametrize("metric", [uplift_curve, qini_curve, uplift_auc_score, qini_auc_score])
@pytest.mark.parametrize("y_true", [[0, 0, 0], [1, 1, 1], [0, 1, 2]])
def test_binary_metric_rejects_invalid_outcomes(metric, y_true):
    with pytest.raises(ValueError):
        metric(y_true, [0.1, 0.3, 0.9], [0, 1, 1])


@pytest.mark.parametrize("curve, options", [
    (perfect_uplift_curve, {}),
    (perfect_qini_curve, {"negative_effect": True}),
    (perfect_qini_curve, {"negative_effect": False}),
])
@pytest.mark.parametrize("outcome", [0, 1])
def test_perfect_curve_rejects_constant_outcomes(curve, options, outcome):
    with pytest.raises(ValueError, match="not binary"):
        curve([outcome] * 3, [0, 1, 1], **options)


@pytest.mark.parametrize("metric", [uplift_curve, qini_curve, uplift_auc_score, qini_auc_score])
def test_binary_curve_row_alignment(metric):
    y = pd.Series([1, 0, 0, 1], index=[11, 4, 8, 2])
    t = pd.Series([1, 0, 1, 0], index=y.index)
    scores = pd.DataFrame({"score": [4, 3, 2, 1]}, index=y.index)
    expected = metric(y.to_numpy(), scores.to_numpy(), t.to_numpy())
    np.testing.assert_equal(metric(y, scores, t), expected)
    np.testing.assert_equal(metric(y, scores.to_numpy(), t), expected)

    with pytest.raises(ValueError, match="indices"):
        metric(y, scores.to_numpy(), t.iloc[::-1])
    with pytest.raises(ValueError, match="indices"):
        metric(y.to_numpy(), scores.iloc[::-1], t)


@pytest.mark.parametrize("metric", [perfect_uplift_curve, perfect_qini_curve])
def test_perfect_curve_row_alignment(metric):
    y = pd.Series([1, 0, 0, 1])
    t = pd.Series([1, 0, 1, 0])
    np.testing.assert_equal(metric(y, t), metric(y.to_numpy(), t.to_numpy()))
    with pytest.raises(ValueError, match="indices"):
        metric(y, t.iloc[::-1])


@pytest.mark.parametrize("metric", [qini_curve, uplift_curve, qini_auc_score, uplift_auc_score])
@pytest.mark.parametrize("strategy", ["overall", "by_group"])
@pytest.mark.parametrize("scores", [
    [np.nan, 2, 1, 0],
    (3, np.nan, 1, 0),
    np.array([[3], [2], [1], [np.nan]]),
    pd.Series([np.nan, 2, np.nan, 0]),
    np.ma.array([3, 2, 1, 0], mask=[True, False, False, False]),
    np.ma.array([[3], [2], [1], [0]], mask=[[0], [1], [0], [0]]),
    [3, Decimal("NaN"), 1, 0],
    [3, None, 1, 0],
    np.array([3, pd.NA, 1, 0], dtype=object),
    [3, np.inf, 1, 0],
    [3, 2, -np.inf, 0],
    ["3", "2", "1", "0"],
    [np.timedelta64(2, "D"), 1, 0, -1],
    np.ones((4, 2)),
])
def test_invalid_curve_scores(metric, strategy, scores):
    with pytest.raises(ValueError, match="uplift"):
        metric([1, 0, 1, 0], scores, [1, 1, 0, 0], strategy=strategy)


@pytest.mark.parametrize("metric, expected", [
    (qini_curve, ([0, 1, 2, 3, 4], [0, 1, 1, -1, 0])),
    (uplift_curve, ([0, 1, 2, 3, 4], [0, 1, 1, -1.5, 0])),
    # Areas above zero are 1 and 1/2. Reference areas are 3 and 9/2.
    (qini_auc_score, 1 / 3),
    (uplift_auc_score, 1 / 9),
])
@pytest.mark.parametrize("scores", [
    [3, 2, 1, 0],
    [2**53 + 1, float(2**53), 1, 0],
    [[2**53 + 1], [np.float64(2**53)], [1], [0]],
    [Fraction(3, 2), Fraction(1, 2), Fraction(1, 3), Fraction(0)],
    [Fraction(2**60 + 1, 2**60), 1., Fraction(1, 3), 0],
    [Decimal("1.00000000000000001"), Decimal("1"), Decimal("0.5"), 0],
    [10**400, 2.5, 1, -10**400],
    (0, -1, float(-2**63), -2**63 - 1),
    np.array([np.uint64(2**64 - 1), 2**64 - 2, np.int64(-1), -2], dtype=object),
    pd.Series([2**53 + 1, np.float64(2**53), 1, 0], dtype=object),
    np.array([2**63 - 1, 1, 0, -2**63], dtype=np.int64),
    np.array([2**64 - 1, 2**64 - 2, 1, 0], dtype=np.uint64),
    np.array([65504, -60000, -61000, -65504], dtype=np.float16),
    np.ma.array([3, 2, 1, 0], mask=False),
])
def test_strict_overall_ranking(metric, scores, expected):
    with np.errstate(over="raise"):
        result = metric([1, 0, 1, 0], scores, [1, 1, 0, 0])
    np.testing.assert_equal(result, expected)


@pytest.mark.parametrize("scores", [
    [2**53, float(2**53), 1, 0],
    np.array([2**53 + 1, float(2**53), 1, 0]),
])
@pytest.mark.parametrize("y", [[1, 0, 1, 0], [0, 1, 1, 0]])
def test_overall_tied_block(scores, y):
    t = [1, 1, 0, 0]
    np.testing.assert_equal(qini_curve(y, scores, t), ([0, 2, 3, 4], [0, 1, -1, 0]))
    np.testing.assert_equal(uplift_curve(y, scores, t), ([0, 2, 3, 4], [0, 1, -1.5, 0]))
    assert qini_auc_score(y, scores, t) == 1 / 6
    assert uplift_auc_score(y, scores, t) == 0


@pytest.mark.parametrize("negative_effect", [True, False])
def test_overall_imbalanced_constant_scores(negative_effect):
    y, t = [1, 0, 0, 0, 0], [1, 1, 1, 0, 0]
    scores = [1] * 5
    assert qini_auc_score(y, scores, t, negative_effect) == 0
    assert uplift_auc_score(y, scores, t) == 0
    np.testing.assert_equal(perfect_qini_curve(y, t, negative_effect), ([0, 1, 5], [0, 1, 1]))
    np.testing.assert_allclose(perfect_uplift_curve(y, t), ([0, 1, 3, 5], [0, 1, 3, 5 / 3]))


@pytest.mark.parametrize("metric", [qini_curve, uplift_curve, qini_auc_score, uplift_auc_score])
@pytest.mark.parametrize("strategy", ["overall", "by_group"])
@pytest.mark.parametrize("scores", [
    [np.ma.array([3], mask=True), [2], [1], [0]],
    ([3], np.ma.array([-3], mask=True), [1], [0]),
    [np.ma.array([i], mask=i == 0) for i in range(3, -1, -1)],
    [[3], [np.ma.masked], [1], [0]],
    np.array([3, 2, np.ma.masked, 0], dtype=object),
])
def test_nested_masked_scores(metric, strategy, scores):
    with pytest.raises(ValueError, match="uplift.*scores"):
        metric([1, 0, 1, 0], scores, [1, 1, 0, 0], strategy=strategy)


@pytest.mark.parametrize("metric", [qini_curve, uplift_curve, qini_auc_score, uplift_auc_score])
@pytest.mark.parametrize("strategy", ["overall", "by_group"])
@pytest.mark.parametrize("first, ranks", [
    (2**53 + 1, [3, 2, 1, 0]),
    (2**53, [2, 2, 1, 0]),
])
def test_nested_unmasked_scores(metric, strategy, first, ranks):
    y, t = [1, 0, 1, 0], [1, 1, 0, 0]
    expected = metric(y, ranks, t, strategy=strategy)
    for scores in ([[first], [float(2**53)], [1], [0]],
                   (np.ma.array([first], mask=False), [float(2**53)], [1], [0])):
        np.testing.assert_equal(metric(y, scores, t, strategy=strategy), expected)
