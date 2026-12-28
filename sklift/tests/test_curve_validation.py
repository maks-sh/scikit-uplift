"""Exercise invalid binary outcomes without fitting a model inside pytest.raises."""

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
