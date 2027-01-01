import itertools
import pickle
import warnings
from decimal import localcontext
from inspect import signature

import joblib
import pytest

import numpy as np
import pandas as pd

from sklearn.base import BaseEstimator
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import auc
from sklearn.model_selection import GridSearchCV, cross_validate
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from ..models import SLearner, TLearner, SoloModel

from sklearn.utils._testing import assert_array_almost_equal

from ..metrics import make_uplift_scorer, max_prof_uplift
from ..metrics.metrics import _fractional_cutoff
from ..metrics import uplift_curve, uplift_auc_score, perfect_uplift_curve
from ..metrics import qini_curve, qini_auc_score, perfect_qini_curve
from ..metrics import (uplift_at_k, response_rate_by_percentile,
                       weighted_average_uplift, uplift_by_percentile,
                       treatment_balance_curve, average_squared_deviation)


_WAU_WARNING = r"weighted_average_uplift.*0\.9\.0.*1\.0\.0.*uplift_at_k"


def _legacy_wau(*args, **kwargs):
    with pytest.warns(FutureWarning, match=_WAU_WARNING):
        return weighted_average_uplift(*args, **kwargs)


def test_weighted_average_uplift_public_api():
    from sklift import metrics

    assert "weighted_average_uplift" in metrics.__all__
    assert str(signature(metrics.weighted_average_uplift)) == (
        "(y_true, uplift, treatment, strategy='overall', bins=10)"
    )
    with pytest.warns(FutureWarning, match=_WAU_WARNING) as caught:
        value = metrics.weighted_average_uplift([1, 0] * 10, np.arange(20), [1, 0] * 10)
    assert len(caught) == 1
    assert caught[0].filename == __file__
    assert value == 1


@pytest.mark.parametrize("strategy", ["overall", "by_group"])
def test_weighted_average_uplift_can_tie_opposite_rankings(strategy):
    # Each band has ten treated and ten control customers, with
    # differences of +20, +10, 0, -10 and 0 percentage points.
    treatment = [1] * 10 + [0] * 10
    y = []
    for visits in [3, 2, 1, 0, 1]:
        y.extend([1] * visits + [0] * (10 - visits) + [1] + [0] * 9)
    scores = np.arange(100, 0, -1)
    for ranking, top in [(scores, .2), (-scores, 0)]:
        assert _legacy_wau(y, ranking, treatment * 5, strategy, bins=5) == pytest.approx(.04)
        assert uplift_at_k(y, ranking, treatment * 5, strategy, k=.2) == pytest.approx(top)

    # Reversing two equal bands swaps a perfect top half and its opposite.
    y = [1, 0, 1, 0, 0, 1, 0, 1]
    scores = np.arange(8, 0, -1)
    for ranking, top in [(scores, 1), (-scores, -1)]:
        assert _legacy_wau(y, ranking, [1, 0] * 4, strategy, bins=2) == 0
        assert uplift_at_k(y, ranking, [1, 0] * 4, strategy, k=.5) == top


@pytest.mark.parametrize("value", [1, 10])
@pytest.mark.parametrize("container", ["list", "tuple", "column", "object"])
def test_mixed_priority_order(value, container):
    a = 2**53
    y = [0, value, 0, 0]
    treatment = [0, 1, 1, 0]
    scores = [0., a + 1, float(a), 1.]
    if container == "tuple":
        scores = tuple(scores)
    elif container == "column":
        scores = [[s] for s in scores]
    elif container == "object":
        scores = np.array([0., np.int64(a + 1), np.float64(a), 1.], dtype=object)

    assert uplift_at_k(y, scores, treatment, "by_group", 1) == value
    table = uplift_by_percentile(y, scores, treatment, "by_group", bins=2)
    np.testing.assert_array_equal(table.uplift, [value, 0])


def test_mixed_priority_pooled_cutoff():
    a = 2**53
    y = [0, 10, 0, 0]
    treatment = [0, 1, 1, 0]
    scores = [np.inf, -a, -a - 1, -np.inf]
    assert uplift_at_k(y, scores, treatment, "overall", 2) == 10
    with np.errstate(over="raise"):
        small = list(np.array([4, 3, 2, 1], dtype=np.float16))
        assert uplift_at_k(y, small, treatment, "overall", 2) == 10


def test_mixed_priority_extended_precision():
    # NumPy 1.x cannot directly compare this Python int and a fractional longdouble.
    a = 2**53
    priority = np.longdouble(a) + np.longdouble(.5)
    scores = [2**63 + 1, priority, a, 0.]
    args = [0, 10, 0, 0], scores, [0, 1, 1, 0]
    # On platforms where longdouble has float64 precision the scores really tie.
    expected = 10 if priority > a else 0
    assert uplift_at_k(*args, "by_group", 1) == expected
    table = uplift_by_percentile(*args, "by_group", bins=2)
    np.testing.assert_array_equal(table.uplift, [expected, 10 - expected])


def test_mixed_priority_true_tie():
    # The historical reversed stable order puts the later tied row first.
    a = 2**53
    args = [0, 10, 0, 0], [0., a, float(a), 1.], [0, 1, 1, 0]
    assert uplift_at_k(*args, "by_group", 1) == 0
    table = uplift_by_percentile(*args, "by_group", bins=2)
    np.testing.assert_array_equal(table.uplift, [0, 10])


@pytest.mark.parametrize(
    "metric, kwargs",
    [
        (uplift_curve, {}),
        (uplift_auc_score, {}),
        (qini_curve, {}),
        (qini_auc_score, {}),
        (uplift_at_k, {"strategy": "overall", "k": 4}),
        (response_rate_by_percentile, {"group": "control", "strategy": "by_group", "bins": 2}),
        (_legacy_wau, {"strategy": "by_group", "bins": 2}),
        (uplift_by_percentile, {"strategy": "by_group", "bins": 2}),
    ],
)
def test_binary_ranking_metrics_accept_one_column_only(metric, kwargs):
    y = np.array([0, 1, 1, 0, 1, 0])
    treatment = np.array([0, 1, 0, 1, 1, 0])
    scores = np.array([.1, .7, .2, .5, .6, .3])

    expected = metric(y, scores, treatment, **kwargs)
    actual = metric(y, scores[:, None], treatment, **kwargs)
    if isinstance(expected, pd.DataFrame):
        pd.testing.assert_frame_equal(actual, expected)
    else:
        np.testing.assert_array_equal(actual, expected)

    multiple_scores = np.column_stack((scores, -scores))
    for labels in (treatment, ["C", "A", "B", "A", "B", "C"]):
        with pytest.raises(
            ValueError,
            match="one uplift score per row.*multi_treatment_qini_curve"
        ):
            metric(y, multiple_scores, labels, **kwargs)


@pytest.mark.parametrize("winsize", [
    0, -1, 5, 2.0, 1.5, True, np.bool_(True), np.array(True), [2], np.array([2]),
    np.timedelta64(2, "D"),
])
def test_treatment_balance_curve_invalid_window(winsize):
    with pytest.raises(ValueError, match="winsize"):
        treatment_balance_curve([4, 3, 2, 1], [1, 1, 0, 0], winsize)


@pytest.mark.parametrize("winsize, expected", [
    (1, [1, 1, 0, 0]),
    (np.int64(2), [1, 0.5, 0]),
    (np.array(4), [0.5]),
])
def test_treatment_balance_curve_window(winsize, expected):
    x, balance = treatment_balance_curve([4, 3, 2, 1], [1, 1, 0, 0], winsize)
    np.testing.assert_allclose(x, np.linspace(1, 100, len(expected)))
    np.testing.assert_allclose(balance, expected)


def test_treatment_balance_curve_alignment():
    index = [3, 1, 4, 2]
    uplift = pd.DataFrame({"score": [2, 4, 1, 3]}, index=index)
    treatment = pd.Series([0, 1, 0, 1], index=index)
    with pytest.raises(ValueError, match="Pandas indices"):
        treatment_balance_curve(uplift, treatment.iloc[::-1], winsize=2)

    for scores in (uplift, uplift.to_numpy()):
        x, balance = treatment_balance_curve(scores, treatment, winsize=2)
        np.testing.assert_allclose(x, [1, 50.5, 100])
        np.testing.assert_allclose(balance, [1, 0.5, 0])


def test_treatment_balance_curve_accepts_one_column_only():
    treatment = [0, 1, 0, 1, 1, 0]
    scores = np.array([.1, .7, .2, .5, .6, .3])
    expected = treatment_balance_curve(scores, treatment, winsize=3)
    actual = treatment_balance_curve(scores[:, None], treatment, winsize=3)
    np.testing.assert_array_equal(actual, expected)
    with pytest.raises(ValueError, match="one uplift score per row"):
        treatment_balance_curve(np.column_stack((scores, -scores)), treatment, winsize=3)


def test_binary_auc_known_values_with_column_scores():
    y = [0, 1, 1, 0, 1, 0]
    treatment = [0, 1, 0, 1, 1, 0]
    scores = np.array([.1, .7, .2, .5, .6, .3])[:, None]

    assert qini_auc_score(y, scores, treatment) == pytest.approx(10 / 13)
    assert uplift_auc_score(y, scores, treatment) == pytest.approx(.42)


@pytest.mark.parametrize("learner", [SLearner, TLearner])
def test_binary_ranking_metrics_accept_multi_treatment_learner_predictions(learner):
    X = np.tile(np.arange(3), 8).reshape(-1, 1)
    treatment = np.tile(np.repeat([0, 1], 3), 4)
    y = np.tile([0, 0, 1, 1, 0, 1], 4)
    model = learner(DecisionTreeClassifier(random_state=0)).fit(X, y, treatment)
    scores = model.predict(X)
    assert scores.shape == (len(X), 1)

    assert uplift_auc_score(y, scores, treatment) == uplift_auc_score(y, scores[:, 0], treatment)
    assert qini_auc_score(y, scores, treatment) == qini_auc_score(y, scores[:, 0], treatment)


def make_predictions(binary):
    X_train, y_train, treat_train = (
        np.array([[5.1, 3.5, 1.4, 0.2], [4.9, 3.0, 1.4, 0.2], [4.7, 3.2, 1.3, 0.2]]),
        np.array([0.0, 0.0, 1.0]),
        np.array([0.0, 1.0, 1.0])
    )
    X_val, y_val, treat_val = (
        np.array([[5.1, 3.4, 1.5, 0.2], [5.0, 3.5, 1.3, 0.3], [4.5, 2.3, 1.3, 0.3]]),
        np.array([0.0, 1.0, 0.0]),
        np.array([0.0, 1.0, 1.0])
    )

    if not binary:
        y_train, y_val = (np.array([2.0, 0.0, 1.0]), np.array([0.0, 1.0, 2.0]))

    model = DecisionTreeClassifier(random_state=0)

    s_model = SoloModel(model)
    s_model = s_model.fit(X_train, y_train, treat_train)
    uplift_preds = s_model.predict(X_val)

    return y_val, uplift_preds, treat_val


@pytest.mark.parametrize(
    "binary, test_x_actual, test_y_actual",
    [
        (True, np.array([0, 3]), np.array([0, 1.5, ])),
        (False, np.array([0, 2, 3]), np.array([0.0, 3, 4.5]))
    ]
)
def test_uplift_curve(binary, test_x_actual, test_y_actual):
    y_true, uplift, treatment = make_predictions(binary)

    if not binary:
        with pytest.raises(Exception):
            x_actual, y_actual = uplift_curve(y_true, uplift, treatment)
    else:
        x_actual, y_actual = uplift_curve(y_true, uplift, treatment)

        assert_array_almost_equal(x_actual, test_x_actual)
        assert_array_almost_equal(y_actual, test_y_actual)
        assert x_actual.shape == y_actual.shape


@pytest.mark.parametrize("curve, expected", [
    (uplift_curve, [0, 2, 1.5, 0]),
    (qini_curve, [0, 1, 0.5, 0]),
])
def test_curve_counts_at_tied_scores(curve, expected):
    y_true = [1, 1, 0, 0]
    uplift = [0.5, 0.75, 0.25, 0.75]
    treatment = [0, 1, 1, 0]

    x, y = curve(y_true, uplift, treatment)

    np.testing.assert_array_equal(x, [0, 2, 3, 4])
    np.testing.assert_allclose(y, expected)


def test_uplift_curve_hard():
    with pytest.raises(Exception):
        y_true, uplift, treatment = make_predictions(binary=True)
        y_true = np.zeros(y_true.shape)

        x_actual, y_actual = uplift_curve(y_true, uplift, treatment)

        assert_array_almost_equal(x_actual, np.array([0, 3]))
        assert_array_almost_equal(y_actual, np.array([0.0, 0.0]))

        y_true = np.ones(y_true.shape)

        x_actual, y_actual = uplift_curve(y_true, uplift, treatment)

        assert_array_almost_equal(x_actual, np.array([0, 3]))
        assert_array_almost_equal(y_actual, np.array([0.0, 0.0]))


@pytest.mark.parametrize(
    "binary, test_x_actual, test_y_actual",
    [
        (True, np.array([0, 1, 2, 3]), np.array([0., 1., 2., 1.5])),
        (False, np.array([0, 1, 2, 3]), np.array([0., 1., 2., 4.5]))
    ]
)
def test_perfect_uplift_curve(binary, test_x_actual, test_y_actual):
    y_true, uplift, treatment = make_predictions(binary)
    if not binary:
        with pytest.raises(Exception):
            x_actual, y_actual = perfect_uplift_curve(y_true, treatment)
    else:
        x_actual, y_actual = perfect_uplift_curve(y_true, treatment)
        assert_array_almost_equal(x_actual, test_x_actual)
        assert_array_almost_equal(y_actual, test_y_actual)
        assert x_actual.shape == y_actual.shape


def test_perfect_uplift_curve_hard():
    with pytest.raises(Exception):
        y_true, uplift, treatment = make_predictions(binary=True)
        y_true = np.zeros(y_true.shape)

        x_actual, y_actual = perfect_uplift_curve(y_true, treatment)

        assert_array_almost_equal(x_actual, np.array([0, 1, 3]))
        assert_array_almost_equal(y_actual, np.array([0.0, 0.0, 0.0]))

        y_true = np.ones(y_true.shape)

        x_actual, y_actual = perfect_uplift_curve(y_true, treatment)

        assert_array_almost_equal(x_actual, np.array([0, 2, 3]))
        assert_array_almost_equal(y_actual, np.array([0.0, 2.0, 0.0]))


def test_uplift_auc_reference_regression_93():
    y_true = [1, 0, 0, 1, 0]
    treatment = [1, 0, 0, 0, 1]

    # Previously the reference area was 101/12, giving normalized AUUC=21/19.
    x, y = perfect_uplift_curve(y_true, treatment)
    np.testing.assert_array_equal(x, [0, 1, 3, 4, 5])
    np.testing.assert_allclose(y, [0, 1, 3, 8/3, 5/6])
    assert auc(x, y) == pytest.approx(109/12)
    assert uplift_auc_score(y_true, [5, 4, 3, 2, 1], treatment) == pytest.approx(1.)


def test_perfect_uplift_curve_preserves_historical_order_on_equal_area():
    # Different vertices but exactly equal areas. A float comparison alone
    # can report the alternative area as 10.000000000000002 instead of 10.
    x, y = perfect_uplift_curve([1, 0, 0, 0, 0, 1], [1, 0, 0, 1, 1, 0])
    np.testing.assert_array_equal(x, [0, 1, 3, 5, 6])
    np.testing.assert_allclose(y, [0, 1, 3, 5/3, 0])


def test_perfect_uplift_curve_matches_exhaustive_tied_rankings():
    # Independent oracle: every path through FOUR category counts, with an
    # arbitrary number of observations in each tie group. No class-order or
    # within-arm sorting assumption from the reference construction is used.
    labels = [(1, 1), (0, 0), (0, 1), (1, 0)]
    for counts in itertools.product(range(3), repeat=4):
        tr, cn, tn, cr = counts
        if not (tr + tn and cn + cr and tr + cr and cn + tn):
            continue
        best = {(0, 0, 0, 0): 0.}
        heights = {(0, 0, 0, 0): 0.}
        for state in itertools.product(*(range(count + 1) for count in counts)):
            if not any(state):
                continue
            a, b, c, d = state
            n = sum(state)
            heights[state] = n * ((a / (a + c) if a + c else 0.) -
                                  (d / (b + d) if b + d else 0.))
            best[state] = max(
                best[prev] + (n - sum(prev)) * (heights[prev] + heights[state]) / 2
                for prev in itertools.product(*(range(count + 1) for count in state))
                if prev != state
            )
        observations = [labels[i] for i, count in enumerate(counts) for _ in range(count)]
        y_true, treatment = zip(*observations)
        assert auc(*perfect_uplift_curve(y_true, treatment)) == pytest.approx(best[counts])


@pytest.mark.parametrize('repeat', [1, 2, 10, 1000])
def test_uplift_auc_reference_row_replication(repeat):
    y_true = np.repeat([1, 0, 0, 1, 0], repeat)
    treatment = np.repeat([1, 0, 0, 0, 1], repeat)
    scores = np.repeat([5, 4, 3, 2, 1], repeat)
    assert auc(*perfect_uplift_curve(y_true, treatment)) == pytest.approx(109/12 * repeat**2)
    assert uplift_auc_score(y_true, scores, treatment) == pytest.approx(1.)


@pytest.mark.parametrize('y_true,treatment', [([1, 0], [1, 0]), ([0, 1], [0, 1])])
def test_perfect_uplift_curve_zero_normalization_area(y_true, treatment):
    # Keep the degenerate denominator unchanged; its division policy belongs
    # to uplift_auc_score and can depend on the scalar type returned by auc.
    x, y = perfect_uplift_curve(y_true, treatment)
    assert auc(x, y) - auc([0, x[-1]], [0, y[-1]]) == 0.


def test_uplift_auc_score():
    y_true = [0, 1]
    uplift = [0.1, 0.3]
    treatment = [1, 0]
    assert_array_almost_equal(uplift_auc_score(y_true, uplift, treatment), 0.)

    y_true = [1, 0]
    uplift = [0.1, 0.3]
    treatment = [0, 1]
    assert_array_almost_equal(uplift_auc_score(y_true, uplift, treatment), 1.)

    with pytest.raises(Exception):
        y_true = [1, 1]
        uplift = [0.1, 0.3]
        treatment = [0, 1]
        assert_array_almost_equal(uplift_auc_score(y_true, uplift, treatment), 1.)

        y_true = [1, 1]
        uplift = [0.1, 0.3]
        treatment = [1, 0]
        assert_array_almost_equal(uplift_auc_score(y_true, uplift, treatment), -1.)

        y_true = [0, 1, 2]
        uplift = [0.1, 0.3, 0.9]
        treatment = [0, 1, 0]
        assert_array_almost_equal(uplift_auc_score(y_true, uplift, treatment), -1.333333)

        y_true = [0, 1, 2]
        uplift = [0.1, 0.3, 0.9]
        treatment = [1, 0, 1]
        assert_array_almost_equal(uplift_auc_score(y_true, uplift, treatment), 1.333333)


@pytest.mark.parametrize(
    "binary, test_x_actual, test_y_actual",
    [
        (True, np.array([0, 3]), np.array([0, 1., ])),
        (False, np.array([0, 2, 3]), np.array([0., 3, 3.]))
    ]
)
def test_qini_curve(binary, test_x_actual, test_y_actual):
    y_true, uplift, treatment = make_predictions(binary)

    if not binary:
        with pytest.raises(Exception):
            x_actual, y_actual = qini_curve(y_true, uplift, treatment)
    else:
        x_actual, y_actual = qini_curve(y_true, uplift, treatment)
        assert_array_almost_equal(x_actual, test_x_actual)
        assert_array_almost_equal(y_actual, test_y_actual)
        assert x_actual.shape == y_actual.shape


def test_qini_curve_hard():
    with pytest.raises(Exception):
        y_true, uplift, treatment = make_predictions(binary=True)
        y_true = np.zeros(y_true.shape)

        x_actual, y_actual = qini_curve(y_true, uplift, treatment)

        assert_array_almost_equal(x_actual, np.array([0, 3]))
        assert_array_almost_equal(y_actual, np.array([0.0, 0.0]))

        y_true = np.ones(y_true.shape)

        x_actual, y_actual = qini_curve(y_true, uplift, treatment)

        assert_array_almost_equal(x_actual, np.array([0, 3]))
        assert_array_almost_equal(y_actual, np.array([0.0, 0.0]))


@pytest.mark.parametrize(
    "binary, negative_effect, test_x_actual, test_y_actual",
    [
        (True, True, np.array([0, 1, 3]), np.array([0., 1., 1.])),
        (True, False, np.array([0., 1., 3.]), np.array([0., 1., 1.])),
    ]
)
def test_perfect_qini_curve(binary, negative_effect, test_x_actual, test_y_actual):
    y_true, uplift, treatment = make_predictions(binary)

    x_actual, y_actual = perfect_qini_curve(y_true, treatment, negative_effect=negative_effect)

    assert_array_almost_equal(x_actual, test_x_actual)
    assert_array_almost_equal(y_actual, test_y_actual)
    assert x_actual.shape == y_actual.shape


@pytest.mark.parametrize("dtype", [np.int64, np.uint8, np.uint64, bool])
def test_perfect_qini_ranks_control_responders_last(dtype):
    y = np.array([1, 0, 0, 1], dtype=dtype)
    treatment = np.array([1, 1, 0, 0], dtype=dtype)
    np.testing.assert_array_equal(perfect_qini_curve(y, treatment), [[0, 1, 3, 4], [0, 1, 1, 0]])
    assert qini_auc_score(y, [1, 0, 0, -1], treatment) == pytest.approx(1.)


@pytest.mark.parametrize("dtype", [np.uint8, np.uint64, np.int64, np.float32, bool])
def test_qini_reference_with_only_control_responders(dtype):
    # Putting the treated non-responder last keeps gain at zero until the last step.
    y = np.array([1, 1, 0], dtype=dtype)
    treatment = np.array([0, 0, 1], dtype=dtype)
    np.testing.assert_array_equal(perfect_qini_curve(y, treatment), [[0, 2, 3], [0, 0, -1]])
    assert qini_auc_score(y, [1, 1, 0], treatment) == pytest.approx(1.)
    assert qini_auc_score(y, [0, 0, 1], treatment) == pytest.approx(.5)
    assert qini_auc_score(y, [0, 0, 0], treatment) == pytest.approx(0.)


@pytest.mark.parametrize("repeat", [1, 5, 1000])
def test_qini_reference_with_all_four_groups(repeat):
    y = np.repeat([1, 0, 0, 1, 1, 1, 1], repeat)
    treatment = np.repeat([1, 1, 0, 0, 0, 0, 0], repeat)
    scores = np.repeat([3, 0, 2, 1, 1, 1, 1], repeat)
    # Historical area 3.3, attainable area 3.7, random area -2.1 before replication.
    x, gain = perfect_qini_curve(y, treatment)
    np.testing.assert_array_equal(x, np.array([0, 1, 2, 6, 7]) * repeat)
    np.testing.assert_allclose(gain, np.array([0, 1, 1, .2, -.6]) * repeat)
    assert auc(x, gain) == pytest.approx(3.7 * repeat**2)
    assert qini_auc_score(y, scores[:, None], treatment) == pytest.approx(1.)
    assert qini_auc_score(y, np.repeat([1, 0, 0, -1, -1, -1, -1], repeat),
                          treatment) == pytest.approx(27 / 29)


def test_qini_reference_preserves_historical_ties_on_equal_area():
    y = [1, 0, 0, 1, 1, 1]
    treatment = [1, 1, 0, 0, 0, 0]
    x, gain = perfect_qini_curve(y, treatment)
    np.testing.assert_array_equal(x, [0, 1, 3, 6])
    np.testing.assert_allclose(gain, [0, 1, 1, -.5])
    assert qini_auc_score(y, [3, 0, 2, 1, 1, 1], treatment) == pytest.approx(1.)


def test_perfect_qini_curve_matches_exhaustive_tied_rankings():
    # A predecessor removes any nonempty last tie block. Reuse the optimum for
    # each smaller prefix without assuming an order within either arm.
    best = {(0, 0, 0, 0): 0.}
    heights = {(0, 0, 0, 0): 0.}
    for state in itertools.product(range(5), repeat=4):
        tr, tn, cn, cr = state
        n = sum(state)
        if not n:
            continue
        heights[state] = tr - (cr * (tr + tn) / (cn + cr) if cn + cr else 0.)
        best[state] = max(
            best[prev] + (n - sum(prev)) * (heights[prev] + heights[state]) / 2
            for prev in itertools.product(*(range(count + 1) for count in state))
            if prev != state
        )
        if not (tr + tn and cn + cr and tr + cr and cn + tn):
            continue
        y = [1] * tr + [0] * (tn + cn) + [1] * cr
        treatment = [1] * (tr + tn) + [0] * (cn + cr)
        assert auc(*perfect_qini_curve(y, treatment)) == pytest.approx(best[state]), state


def test_qini_without_negative_effect_keeps_theoretical_reference():
    y = [1, 1, 0, 1, 0]
    treatment = [1, 1, 1, 0, 0]
    # This reference rises to the net gain, even when it is fractional.
    curve = perfect_qini_curve(y, treatment, negative_effect=False)
    np.testing.assert_allclose(curve, [[0, .5, 5], [0, .5, .5]])
    score = qini_auc_score(y, [3, 3, 2, 0, 2], treatment, negative_effect=False)
    assert score == pytest.approx(16 / 3)


def test_qini_without_negative_effect_rejects_negative_net_gain():
    y = [1, 1, 0, 0]
    treatment = [0, 0, 1, 1]
    with pytest.raises(
        ValueError,
        match="negative_effect=False requires non-negative observed net gain"
    ):
        perfect_qini_curve(y, treatment, negative_effect=False)
    with pytest.raises(
        ValueError,
        match="negative_effect=False requires non-negative observed net gain"
    ):
        qini_auc_score(y, [0, 0, 0, 0], treatment, negative_effect=False)
    assert qini_auc_score(y, [0, 0, 0, 0], treatment) == pytest.approx(0.)


@pytest.mark.parametrize("scores", [[0, 0, 0, 0], [1, 0, 2, 3]])
def test_qini_without_negative_effect_rejects_zero_reference_area(scores):
    y = [1, 0, 0, 1]
    treatment = [0, 0, 1, 1]
    curve = perfect_qini_curve(y, treatment, negative_effect=False)
    np.testing.assert_array_equal(curve, [[0, 0, 4], [0, 0, 0]])
    with pytest.raises(ValueError, match="nonzero theoretical reference area above random"):
        qini_auc_score(y, scores, treatment, negative_effect=False)
    assert np.isfinite(qini_auc_score(y, scores, treatment))


def test_qini_without_negative_effect_accepts_small_positive_net_gain():
    # Both arms have one response; a one-row difference in arm sizes gives
    # a strictly positive gain of 1 / 10001, not zero.
    treatment = np.repeat([0, 1], [10001, 10000])
    y = np.zeros(treatment.size, dtype=np.uint8)
    y[[0, 10001]] = 1
    _, gain = perfect_qini_curve(y, treatment, negative_effect=False)
    assert gain[-1] == pytest.approx(1 / 10001)
    assert qini_auc_score(y, np.zeros(treatment.size), treatment,
                          negative_effect=False) == pytest.approx(0., abs=1e-9)


def test_perfect_qini_curve_hard():
    with pytest.raises(Exception):
        y_true, uplift, treatment = make_predictions(binary=True)
        y_true = np.zeros(y_true.shape)

        x_actual, y_actual = perfect_qini_curve(y_true, treatment, negative_effect=True)

        assert_array_almost_equal(x_actual, np.array([0, 3]))
        assert_array_almost_equal(y_actual, np.array([0.0, 0.0]))

        x_actual, y_actual = perfect_qini_curve(y_true, treatment, negative_effect=False)

        assert_array_almost_equal(x_actual, np.array([0., 0., 3.]))
        assert_array_almost_equal(y_actual, np.array([0.0, 0.0, 0.0]))

        y_true = np.ones(y_true.shape)

        x_actual, y_actual = perfect_qini_curve(y_true, treatment, negative_effect=True)

        assert_array_almost_equal(x_actual, np.array([0, 2, 3]))
        assert_array_almost_equal(y_actual, np.array([0.0, 2.0, 0.0]))

        x_actual, y_actual = perfect_qini_curve(y_true, treatment, negative_effect=False)

        assert_array_almost_equal(x_actual, np.array([0., 0., 3.]))
        assert_array_almost_equal(y_actual, np.array([0.0, 0.0, 0.0]))


def test_perfect_qini_curve_error():
    y_true, uplift, treatment = make_predictions(binary=True)
    with pytest.raises(TypeError):
        perfect_qini_curve(y_true, treatment, negative_effect=5)


def test_qini_auc_score():
    y_true = [0, 1]
    uplift = [0.1, 0.3]
    treatment = [1, 0]
    assert_array_almost_equal(qini_auc_score(y_true, uplift, treatment), 1.)

    y_true = [1, 0]
    uplift = [0.1, 0.3]
    treatment = [0, 1]
    assert_array_almost_equal(qini_auc_score(y_true, uplift, treatment), 1.)

    with pytest.raises(Exception):
        y_true = [1, 1]
        uplift = [0.1, 0.3]
        treatment = [0, 1]
        assert_array_almost_equal(qini_auc_score(y_true, uplift, treatment), 1.)

        y_true = [1, 1]
        uplift = [0.1, 0.3]
        treatment = [1, 0]
        assert_array_almost_equal(qini_auc_score(y_true, uplift, treatment), 0.)

        y_true = [0, 1, 2]
        uplift = [0.1, 0.3, 0.9]
        treatment = [0, 1, 0]
        assert_array_almost_equal(qini_auc_score(y_true, uplift, treatment), -0.5)

        y_true = [0, 1, 2]
        uplift = [0.1, 0.3, 0.9]
        treatment = [1, 0, 1]
        assert_array_almost_equal(qini_auc_score(y_true, uplift, treatment), 0.75)


def test_qini_auc_score_error():
    y_true = [1, 0]
    uplift = [0.1, 0.3]
    treatment = [0, 1]
    with pytest.raises(TypeError):
        qini_auc_score(y_true, uplift, treatment, negative_effect=5)


@pytest.mark.parametrize("strategy", ["overall", "by_group"])
def test_numeric_outcome_percentiles_and_total(strategy):
    y = [10, 6, 12, 10, -2, 4, 0, 2]
    scores = np.arange(8, 0, -1)
    treatment = [1, 0] * 4
    table = uplift_by_percentile(
        y, scores[:, None], treatment, strategy, bins=2, std=True, total=True
    )
    assert table.columns.tolist() == [
        "n_treatment", "n_control", "mean_outcome_treatment", "mean_outcome_control",
        "uplift", "std_treatment", "std_control", "std_uplift",
    ]
    np.testing.assert_array_equal(table["mean_outcome_treatment"], [11, -1, 5])
    np.testing.assert_array_equal(table["mean_outcome_control"], [8, 3, 5.5])
    np.testing.assert_array_equal(table["uplift"], [3, -4, -.5])
    # Full-group sums of squared deviations are 148 and 35, each with n=4.
    np.testing.assert_allclose(table["std_treatment"], np.sqrt([1, 1, 148 / 12]))
    np.testing.assert_allclose(table["std_control"], np.sqrt([4, 1, 35 / 12]))
    np.testing.assert_allclose(table["std_uplift"], np.sqrt([5, 2, 183 / 12]))
    np.testing.assert_allclose(response_rate_by_percentile(
        y, scores, treatment, "control", strategy, bins=2), [[8, 3], [4, 1], [2, 2]])
    assert uplift_at_k(y, scores, treatment, strategy, .5) == 3
    assert _legacy_wau(y, scores, treatment, strategy, bins=2) == -.5


def test_numeric_weighting_and_squared_deviation():
    # The two differences are 2 and -3 with three and one treated rows.
    y = np.array([4, 3, 6, 5, 1, 2, 4, 6], dtype=float)
    scores = np.arange(8, 0, -1)
    treatment = [1, 0, 1, 1, 1, 0, 0, 0]
    assert _legacy_wau(y, scores, treatment, bins=2) == .75
    assert _legacy_wau(y / 2 - 7, scores, treatment, bins=2) == .375
    asd = average_squared_deviation(y, scores, treatment, np.zeros(8), scores, treatment, bins=2)
    assert asd == pytest.approx((4 + 9) / 2)


def test_binary_object_series_can_mix_booleans_and_numbers():
    y = pd.Series([1, False, 0, True], dtype=object)
    treatment = pd.Series([True, 0, 1, False], dtype=object)
    scores = [4, 3, 2, 1]
    table = uplift_by_percentile(y, scores, treatment, bins=1, std=True, total=True)
    expected = uplift_by_percentile(y.astype(int), scores, treatment.astype(int), bins=1,
                                    std=True, total=True)
    pd.testing.assert_frame_equal(table, expected, check_exact=True)


@pytest.mark.parametrize("ones, zeros", [
    ([np.True_] * 2, [np.False_] * 2),
    ([np.True_] * 2, [0] * 2),
    ([np.int8(1)] * 128, [np.int8(0)] * 128),
])
def test_boxed_numpy_scalars_in_numeric_and_binary_samples(ones, zeros):
    y = np.array(ones + zeros, dtype=object)
    scores = np.arange(len(y))
    groups = [1] * len(ones) + [0] * len(zeros)
    # Numeric mode must handle object columns even on a 0/1 subset.
    numeric = uplift_by_percentile(y, scores, groups, bins=1, std=True, outcome_type="continuous")
    assert numeric.mean_outcome_treatment.item() == 1
    assert numeric.std_uplift.item() == 0
    binary = uplift_by_percentile(y, scores, groups, bins=1, std=True, total=True)
    expected = uplift_by_percentile(y.astype(int), scores, groups, bins=1, std=True, total=True)
    pd.testing.assert_frame_equal(binary, expected, check_exact=True)
    assert binary.iloc[0].uplift == numeric.uplift.item() == 1
    assert uplift_at_k(y, scores, groups, "by_group", k=len(ones)) == 1
    assert _legacy_wau(y, scores, groups, bins=1) == 1


@pytest.mark.parametrize("scalar", [np.bool_, np.int8, np.uint64])
def test_boxed_binary_values_retain_fractional_means(scalar):
    y = np.array([scalar(v) for v in [1, 0, 0, 1, 0, 1]], dtype=object)
    scores, treatment = np.arange(6), [1, 0] * 3
    means, variance, counts = response_rate_by_percentile(
        y, scores, treatment, "treatment", bins=1
    )
    assert counts.item() == 3
    assert means.item() == 1 / 3
    assert variance.item() == pytest.approx(2 / 27)
    assert _legacy_wau(y, scores, treatment, bins=1) == -1 / 3


@pytest.mark.parametrize("dtype, middle", [
    (np.float16, np.float16), (np.float32, np.float32),
    (np.float16, np.int8), (np.float32, np.bool_),
])
def test_boxed_floating_point_means_keep_binary_precision(dtype, middle):
    y = np.array([dtype(1), dtype(0), middle(0), middle(1), dtype(0), dtype(1)], dtype=object)
    table = uplift_by_percentile(y, np.arange(6), [1, 0] * 3, bins=1)
    assert table.uplift.dtype == np.float64
    assert table.uplift.item() == 1 / 3 - 2 / 3


def test_outcome_type_uses_full_sample_and_can_be_fixed():
    scores = [4, 3, 2, 1]
    treatment = [1, 0, 1, 0]
    args = ([1., 1., 0., 0.], scores, treatment)
    binary = uplift_by_percentile(*args, bins=1, std=True)
    fixed = uplift_by_percentile(*args, bins=1, std=True, outcome_type="binary")
    pd.testing.assert_frame_equal(binary, fixed, check_exact=True)
    assert binary["response_rate_treatment"].item() == .5
    assert binary["std_treatment"].item() == np.sqrt(1 / 8)
    numeric = uplift_by_percentile(*args, bins=1, std=True, outcome_type="continuous")
    assert numeric["mean_outcome_treatment"].item() == .5
    assert numeric["std_treatment"].item() == pytest.approx(.5)
    np.testing.assert_allclose(response_rate_by_percentile(
        *args, "control", bins=1, outcome_type="continuous"), [[.5], [.25], [2]])
    # A 0/1 band inside a continuous sample still uses sample variance.
    mixed = ([1, 0, 0, 1, 4, -1, 3, 2], np.arange(8, 0, -1), treatment * 2)
    assert uplift_by_percentile(*mixed, bins=2, std=True).iloc[0].std_control == pytest.approx(.5)
    for mode in ["binary", "unknown"]:
        with pytest.raises(ValueError):
            uplift_by_percentile(*mixed, bins=2, outcome_type=mode)


@pytest.mark.parametrize("dtype", [np.float16, np.float32])
def test_empty_band_preserves_binary_precision(dtype):
    y = np.array([1, 0, 0, 1, 0, 0, 1, 0, 0, 1], dtype=dtype)
    args = (y, np.arange(10, 0, -1), [1, 1, 1] + [0] * 7)
    table = uplift_by_percentile(*args, bins=2, std=True, total=True)
    expected = np.array([1 / 3, np.nan, 1 / 3], dtype=np.float64)
    assert table["response_rate_treatment"].dtype == np.float64
    np.testing.assert_array_equal(table["response_rate_treatment"], expected)
    np.testing.assert_array_equal(
        table["std_treatment"],
        np.sqrt(expected * ((1 - expected) / np.array([3, 1, 3])))
    )


@pytest.mark.parametrize("strategy", ["overall", "by_group"])
def test_numeric_missing_and_singleton_groups(strategy):
    y = [3, 5, 1, 0, 7, 2]
    scores = np.arange(6, 0, -1)
    treatment = [1, 0, 0, 0, 0, 0]
    table = uplift_by_percentile(y, scores, treatment, strategy, bins=2, std=True, total=True)
    assert table.iloc[0].mean_outcome_treatment == 3
    assert np.isfinite(table.iloc[0].uplift)
    assert table.iloc[1].n_treatment == 0
    assert np.isnan(table.iloc[1].mean_outcome_treatment)
    assert np.isnan(table.iloc[1].uplift)
    assert table["std_treatment"].isna().all() and table["std_uplift"].isna().all()
    with pytest.raises(ValueError, match="Bin 2"):
        _legacy_wau(y, scores, treatment, strategy, bins=2)
    assert np.isnan(
        average_squared_deviation(y, scores, treatment, y, scores, treatment, strategy, 2)
    )
    with pytest.raises(ValueError, match="top-k"):
        uplift_at_k(y, scores, treatment, strategy, k=.2)


def test_numeric_ties_follow_reverse_input_order():
    args = ([7.5, 2., 0., -3.], np.ones(4), [1, 0, 1, 0])
    assert uplift_at_k(*args, "by_group", k=1) == 3
    assert uplift_at_k(*args, "overall", k=2) == 3
    np.testing.assert_array_equal(uplift_by_percentile(*args, bins=2).uplift, [3, 5.5])


@pytest.mark.parametrize("strategy", ["overall", "by_group"])
@pytest.mark.parametrize("k, overall, by_group", [
    (np.nextafter(.29, 0.), 0, 0),
    (.29, -1 / 15, 1 / 58 - 1 / 29),
    (np.float64(.29), -1 / 15, 1 / 58 - 1 / 29),
    (np.nextafter(.29, 1.), -1 / 15, 1 / 58 - 1 / 29),
    (.298, -1 / 15, 1 / 59 - 1 / 29),
])
def test_uplift_at_k_decimal_cutoff(strategy, k, overall, by_group):
    if strategy == "overall":
        treatment = np.arange(100) % 2
        y = np.zeros(100, dtype=int)
        y[28:30] = 1  # Control at rank 29, treatment at rank 30.
        expected = overall
    else:
        treatment = [0] * 100 + [1] * 200
        y = np.zeros(300, dtype=int)
        y[28] = y[100 + 57] = 1  # Control at rank 29, treatment at rank 58.
        expected = by_group

    with localcontext() as context:
        context.prec = 2
        result = uplift_at_k(y, -np.arange(len(y)), treatment, strategy, k)
    assert result == pytest.approx(expected)


@pytest.mark.parametrize("strategy", ["overall", "by_group"])
@pytest.mark.parametrize("n", [6, 12, 300])
def test_uplift_at_k_recovers_budget(strategy, n):
    args = ([0, 1] + [0] * (n - 2), -np.arange(n), [0, 1] * (n // 2), strategy)
    count = n // (3 if strategy == "overall" else 6)
    assert uplift_at_k(*args, k=1 / 3) == uplift_at_k(*args, k=count)


@pytest.mark.parametrize("dtype", [np.float16, np.float32, np.float64, np.longdouble])
@pytest.mark.parametrize("strategy", ["overall", "by_group"])
def test_uplift_at_k_respects_fraction_precision(dtype, strategy):
    n = 10 if strategy == "overall" else 20
    y = np.zeros(n, dtype=int)
    y[6 if strategy == "overall" else 12] = 1
    args = (y, -np.arange(n), [1, 0] * (n // 2), strategy)
    boundary = dtype("0.7")
    assert uplift_at_k(*args, k=np.nextafter(boundary, dtype(0))) == 0
    for k in (boundary, np.asarray(boundary), np.nextafter(boundary, dtype(1))):
        assert uplift_at_k(*args, k=k) == uplift_at_k(*args, k=7)


@pytest.mark.parametrize("n, k, count", [
    (100, .57, 57), (100, .58, 58), (300, 2 / 3, 200),
    (70, 1 / 7, 10), (700, 3 / 7, 300),
])
def test_cutoff_neighbors(n, k, count):
    assert _fractional_cutoff(n, np.nextafter(k, 0.)) == count - 1
    assert _fractional_cutoff(n, k) == count
    assert _fractional_cutoff(n, np.nextafter(k, 1.)) == count


def test_cutoff_ambiguous_budget_uses_stored_fraction():
    # Budgets 7000 to 7004 all encode the same float16 fraction.
    # Its exact product with 10000 is 7001.953125.
    assert _fractional_cutoff(10000, np.float16(.7)) == 7001
    assert _fractional_cutoff(50_000_000, np.float32(.7)) == 34_999_999


def test_binary_fractional_cutoff_empty_group():
    args = ([0, 1] * 10, -np.arange(20), [1, 0] * 10)
    assert np.isnan(uplift_at_k(*args, "by_group", k=.01))


@pytest.mark.parametrize("y", [
    [0., np.inf, 1., 2.], [np.nan, 0, 1, 2], [1, 0, 2, "3"], [0, 1, 2, 3j],
    np.ones((4, 1)), np.ma.array([1, 0, 2, 3], mask=[0, 0, 0, 1]),
])
def test_reject_invalid_numeric_outcomes(y):
    with pytest.raises(ValueError, match="y_true"):
        uplift_by_percentile(y, [4, 3, 2, 1], [1, 0] * 2, bins=1)


@pytest.mark.parametrize("treatment", [[0, 2, 1, 0], [0] * 4, np.ones((4, 1))])
def test_numeric_outcomes_still_require_binary_treatment(treatment):
    with pytest.raises(ValueError, match="treatment"):
        uplift_at_k([2, 3, 4, 5], [4, 3, 2, 1], treatment, "overall", 2)


def test_numeric_metrics_keep_pandas_row_identity():
    index = [2**53 + 1, 5, 7, 9]
    y = pd.Series([7., -2., 0., 3.], index=index)
    treatment = pd.Series([1, 0, 1, 0], index=index)
    scores = pd.DataFrame({"score": [4, 3, 2, 1]}, index=index)
    assert uplift_at_k(y, scores, treatment.to_numpy(), "overall", 2) == 9
    with pytest.raises(ValueError, match="indices"):
        _legacy_wau(y, scores.iloc[::-1], treatment, bins=2)
    with pytest.raises(ValueError, match="indices"):
        average_squared_deviation(y, scores, treatment, y, scores.iloc[::-1], treatment, bins=2)
    treatment.index = np.array(index, dtype=float)
    with pytest.raises(ValueError, match="indices"):
        uplift_by_percentile(y, scores.to_numpy(), treatment, bins=2)


def test_numeric_scores_in_regression_cross_validation():
    # Each fold has an effect of 5 for segment 1 and -2 for segment 0.
    index = [31, 7, 11, 45, 3, 74, 66, 8]
    X = pd.DataFrame({"segment": [1, 1, 0, 0] * 2}, index=index)
    treatment = pd.Series([1, 0, 1, 0] * 2, index=index)
    y = pd.Series([7.5, 2.5, -3., -1.] * 2, index=index)
    with pytest.warns(FutureWarning, match=_WAU_WARNING) as caught:
        weighted = make_uplift_scorer("weighted_average_uplift", treatment.iloc[::-1], bins=2)
    assert len(caught) == 1
    assert caught[0].filename == __file__
    with warnings.catch_warnings():
        warnings.simplefilter("error", FutureWarning)
        scores = {
            "top": make_uplift_scorer("uplift_at_k", treatment.iloc[::-1], strategy="overall", k=.5),
            "weighted": pickle.loads(pickle.dumps(weighted)),
        }
        key = "params" if "params" in signature(cross_validate).parameters else "fit_params"
        results = cross_validate(TLearner(LinearRegression()), X, y, cv=2, scoring=scores,
                                 error_score="raise", **{key: {"treatment": treatment}})
    np.testing.assert_allclose(results["test_top"], [5, 5])
    np.testing.assert_allclose(results["test_weighted"], [1.5, 1.5])


@pytest.mark.parametrize("y, expected", [
    ([1] * 4 + [0] * 4, 0),
    ([4, 3, 6, 5, 1, 2, 4, 6], .75),
])
def test_weighted_scorer_preserves_band_weights(y, expected):
    # Three treated customers in the first band, only one in the second.
    treatment = pd.Series([1, 0, 1, 1, 1, 0, 0, 0])
    model = LinearRegression().fit([[0], [1]], [0, 1])
    with pytest.warns(FutureWarning, match=_WAU_WARNING):
        scorer = make_uplift_scorer("weighted_average_uplift", treatment, bins=2)
    with warnings.catch_warnings():
        warnings.simplefilter("error", FutureWarning)
        assert scorer(model, np.arange(8, 0, -1)[:, None], pd.Series(y)) == expected


def test_numeric_scorer_looks_up_exact_unique_ids():
    model = LinearRegression().fit([[0], [1]], [0, 1])
    labels = pd.Series([0, 1], index=[True, False])
    with pytest.warns(FutureWarning, match=_WAU_WARNING):
        score = make_uplift_scorer("weighted_average_uplift", labels, bins=1)
    assert score(model, [[1], [0]], pd.Series([7, 2], index=[False, True])) == 5
    with pytest.raises(ValueError, match="unique"):
        score(model, [[1], [0]], pd.Series([7, 2], index=[True, True]))
    with pytest.raises(ValueError, match="validation IDs"):
        score(model, [[1], [0]], pd.Series([7, 2], index=["a", "b"]))
    with pytest.raises(ValueError, match="unique"):
        make_uplift_scorer("uplift_at_k", pd.Series([0, 1], index=[8, 8]))
    with pytest.warns(FutureWarning, match=_WAU_WARNING):
        score = make_uplift_scorer(
            "weighted_average_uplift", pd.Series([0, 1], index=[2**53 + 1, 7]), bins=1
        )
    with pytest.raises(ValueError, match="indices|validation IDs"):
        score(model, [[1], [0]], pd.Series([7, 2], index=[float(2**53), 7.]))


@pytest.mark.parametrize("y", [
    [2**63 + 1, 2**63, 2**63 + 1, 2**63, -1, -1],
    np.array([2**64 - 1, 2**64 - 2] * 3, dtype=np.uint64),
    np.array([1e16, 1e16, 1e16 + 2, 1e16, 0, 0]),
])
def test_numeric_means_preserve_small_differences(y):
    args = (y, np.arange(6, 0, -1), [1, 0] * 3)
    assert uplift_at_k(*args, "overall", 4) == 1
    assert uplift_by_percentile(*args, bins=3).iloc[1].uplift == int(y[2]) - int(y[3])


@pytest.mark.parametrize("y", [
    [2**53 + 1, 2**53, float(2**53), float(2**53)],
    np.array([np.float32(1.5), np.float32(.5), np.float32(.5), np.float32(.5)], dtype=object),
])
def test_mixed_numeric_objects_preserve_variation(y):
    table = uplift_by_percentile(y, [4, 3, 2, 1], [1, 0] * 2, bins=1, std=True)
    assert table.uplift.item() == .5
    assert table.std_treatment.item() == pytest.approx(.5)


def test_numeric_extremes_do_not_overflow_intermediate_sums():
    scores = [4, 3, 2, 1]
    t = [1, 0] * 2
    limit = np.finfo(float).max
    assert _legacy_wau(np.array([limit, 0.] * 2), scores, t, bins=1) == limit
    y = np.array([1e16, 0., 1., 0., -1e16, 0.])
    assert _legacy_wau(y, np.arange(6), [1, 0] * 3, bins=3) == 1 / 3
    half = np.array([6e4, -6e4, 6e4, -6e4], dtype=np.float16)
    assert uplift_at_k(half, scores, t, "overall", 2) == 120000
    table = uplift_by_percentile([limit, 0., -limit, 0.], scores, t, std=True, bins=1)
    assert table.std_treatment.item() == pytest.approx(limit)
    assert table.uplift.item() == 0
    assert average_squared_deviation([1.5e154, 0., 0., 0.], scores, t,
                                     [0.] * 4, scores, t, bins=2) == pytest.approx(1.125e308)
    with pytest.raises(ValueError, match="Rescale"):
        uplift_at_k([limit, -limit, 2., 3.], scores, t, "overall", 2)
    with pytest.raises(ValueError, match="Rescale"):
        response_rate_by_percentile([limit, 0., -limit, 0.], scores, t, "treatment", bins=1)
    with pytest.raises(ValueError, match="Rescale"):
        uplift_by_percentile([limit, limit, -limit, -limit], scores, t, bins=1, std=True)
    with pytest.raises(ValueError, match="Rescale"):
        average_squared_deviation([limit, 0.] * 2, scores, t, [0.] * 4, scores, t, bins=1)


@pytest.mark.parametrize("scores", [
    [np.inf, 2, 1, 0], [4, 3, 2, -np.inf], np.array([np.inf, 2, 1, -np.inf], dtype=object),
])
def test_infinite_scores_keep_their_rank(scores):
    y, treatment = [1, 0, 0, 1], [1, 0, 1, 0]
    assert uplift_at_k(y, scores, treatment, "overall", k=2) == 1
    table = uplift_by_percentile(y, scores, treatment, bins=2, std=True)
    expected = uplift_by_percentile(y, [4, 3, 2, 1], treatment, bins=2, std=True)
    pd.testing.assert_frame_equal(table, expected, check_exact=True)
    assert _legacy_wau(y, scores, treatment, bins=2) == 0


@pytest.mark.parametrize("scores", [
    [1., 3., np.nan, 2.], np.ma.array([1, 3, 4, 2], mask=[0, 1, 0, 0]),
])
def test_numeric_scores_must_be_observed(scores):
    with pytest.raises(ValueError, match="uplift"):
        uplift_at_k([7, 1, 3, -2], scores, [1, 0, 1, 0], "overall", 2)


@pytest.mark.parametrize("name", ["outcome", "offer"])
def test_max_prof_uplift_rejects_nonbinary_values(name):
    ranked = pd.DataFrame({"offer": [1, 0], "outcome": [0, 0]})
    ranked.loc[0, name] = 2
    with pytest.raises(ValueError, match=f"binary.*{name}"):
        max_prof_uplift(ranked, "offer", "outcome", 1, 10, 2, 1)


def test_uplift_at_k():
    y_true, uplift, treatment = make_predictions(binary=True)

    assert_array_almost_equal(
        uplift_at_k(y_true, uplift, treatment, strategy='by_group', k=1),
        np.array([0.])
    )
    # assert_array_almost_equal(
    #     uplift_at_k(y_true, uplift, treatment,
    #                 strategy='overall', k=2),
    #     np.array([0.])
    # )


def test_uplift_at_k_overall_empty_group_error():
    y_true = np.array([1, 0, 1, 0])
    uplift = np.array([0.9, 0.8, 0.2, 0.1])
    treatment = np.array([1, 1, 0, 0])

    with pytest.raises(ValueError):
        uplift_at_k(y_true, uplift, treatment, strategy='overall', k=2)


@pytest.mark.parametrize("strategy, k, expected", [
    ("overall", 4, 2 / 3),
    ("overall", 0.5, 2 / 3),
    ("by_group", 0.5, 0.5),
])
def test_uplift_at_k_ranked_sample(strategy, k, expected):
    # In descending score order the top four include three treated customers.
    uplift = [8, 1, 7, 2, 6, 3, 5, 4]
    treatment = [1, 1, 1, 0, 1, 0, 0, 0]
    y_true = [1, 1, 0, 1, 1, 1, 0, 0]
    assert uplift_at_k(y_true, uplift, treatment, strategy, k) == pytest.approx(expected)


@pytest.mark.parametrize("error", [TypeError, ValueError])
def test_uplift_scorer_requires_inspectable_dispatch(monkeypatch, error):
    def unavailable(dispatch):
        raise error("cannot inspect dispatch")

    monkeypatch.setattr("sklift.metrics.metrics.signature", unavailable)
    with pytest.raises(RuntimeError, match="scikit-learn"):
        make_uplift_scorer("qini_auc_score", pd.Series([0, 1]))


@pytest.mark.parametrize("dispatch", [
    None,
    lambda method_caller, estimator, *, X, y_true: None,
    lambda method_caller, estimator, y_true, X: None,
    lambda method_caller, estimator, X, y_true, required: None,
], ids=["missing", "keyword-only", "reordered", "extra-required"])
def test_uplift_scorer_rejects_unknown_dispatch(monkeypatch, dispatch):
    class Scorer:
        pass

    scorer = Scorer()
    if dispatch is not None:
        scorer._score = dispatch
    monkeypatch.setattr("sklift.metrics.metrics.make_scorer", lambda *args, **kwargs: scorer)
    with pytest.raises(RuntimeError, match="scikit-learn"):
        make_uplift_scorer("qini_auc_score", pd.Series([0, 1]))


def test_uplift_scorer_rejects_read_only_dispatch(monkeypatch):
    class Scorer:
        @property
        def _score(self):
            return lambda method_caller, estimator, X, y_true: None

    monkeypatch.setattr("sklift.metrics.metrics.make_scorer", lambda *args, **kwargs: Scorer())
    with pytest.raises(RuntimeError, match="scikit-learn"):
        make_uplift_scorer("qini_auc_score", pd.Series([0, 1]))


def test_uplift_scorer_checks_features_before_unlabelled_predictions():
    X = pd.DataFrame({"x": [4, 3, 2, 1]}, index=[31, 7, 11, 45])
    y = pd.Series([1, 0, 0, 1], index=X.index)
    treatment = pd.Series([1, 0, 1, 0], index=X.index)
    scorer = make_uplift_scorer("qini_auc_score", treatment.iloc[::-1])
    model = LinearRegression().fit(X, X.x)

    assert scorer(model, X, y) == pytest.approx(1)
    assert scorer(model, X.iloc[::-1], y.iloc[::-1]) == pytest.approx(1)
    with pytest.raises(ValueError, match="indices"):
        scorer(model, X.iloc[::-1], y)
    with pytest.raises(ValueError, match="indices"):
        scorer(model, X, y.iloc[::-1])


def test_uplift_scorer_checks_validation_rows_in_multimetric_pipeline():
    # IDs can repeat across folds while remaining unique within each validation set.
    treatment = pd.Series([1, 0, 1, 0], index=[31, 7, 11, 45])
    X = pd.DataFrame({"x": [4, 3, 2, 1] * 2}, index=list(treatment.index) * 2)
    y = pd.Series([1, 0, 0, 1] * 2, index=X.index)
    model = make_pipeline(StandardScaler(), LinearRegression())
    scoring = {
        name: make_uplift_scorer(name, treatment)
        for name in ("qini_auc_score", "uplift_auc_score")
    }
    scoring = pickle.loads(pickle.dumps(scoring))

    aligned = cross_validate(model, X, y, cv=2, scoring=scoring, error_score="raise")
    assert np.isfinite(aligned["test_qini_auc_score"]).all()
    with pytest.raises(ValueError, match="indices"):
        cross_validate(model, X.iloc[::-1], y, cv=2, scoring=scoring, error_score="raise")


def test_uplift_scorer_uses_validation_index_and_metric_options():
    treatment = pd.Series([0, 0, 1, 0, 1, 1], index=list("abcdef"))
    y_val = pd.Series([0, 1, 0, 1], index=list("cfad"))
    X_val = np.array([[0.1], [0.9], [0.8], [0.2]])
    # The fitted estimator returns the feature as its score. The two highest
    # scores belong to f (treated responder) and a (control non-responder).
    estimator = LinearRegression().fit([[0], [1]], [0, 1])
    scorer = make_uplift_scorer("uplift_at_k", treatment, strategy="overall", k=0.5)
    assert scorer(estimator, X_val, y_val) == pytest.approx(1)


@pytest.mark.parametrize("metric", ["qini_auc_score", "uplift_auc_score"])
def test_curve_strategies_use_held_out_assignments(metric):
    # Each fold has five customers per arm. The arms switch order in the
    # second fold, and the scorer receives the full assignments in a third order.
    X = pd.DataFrame({"segment": [0, 1, 2, 3, 4] * 4}, index=range(41, 81, 2))
    treatment = pd.Series([1] * 5 + [0] * 10 + [1] * 5, index=X.index)
    y = pd.Series([1, 1, 0, 0, 1, 0, 0, 1, 1, 0,
                   0, 0, 1, 1, 0, 1, 1, 0, 1, 1], index=X.index)
    ids = np.arange(len(X))
    folds = [(ids[10:], ids[:10]), (ids[:10], ids[10:])]
    assignments = treatment.sample(frac=1, random_state=42)
    scoring = {
        "overall": make_uplift_scorer("qini_auc_score", assignments),
        "by_group": make_uplift_scorer(metric, assignments, strategy="by_group"),
    }
    model = TLearner(DecisionTreeClassifier(max_depth=1, random_state=0))
    key = "params" if "params" in signature(cross_validate).parameters else "fit_params"
    result = cross_validate(model, X, y, cv=folds, scoring=scoring, return_estimator=True,
                            error_score="raise", **{key: {"treatment": treatment}})
    for i, (train, test) in enumerate(folds):
        fitted = result["estimator"][i]
        for arm, tree in fitted.estimators_.items():
            assert tree.tree_.n_node_samples[0] == (treatment.iloc[train] == arm).sum()
        scores = fitted.predict(X.iloc[test])
        for strategy in scoring:
            expected = qini_auc_score(y.iloc[test], scores, treatment.iloc[test], strategy=strategy)
            assert result[f"test_{strategy}"][i] == pytest.approx(expected)
    np.testing.assert_allclose(result["test_by_group"], [2 / 3, 3 / 5])

    if metric == "uplift_auc_score":
        grid = GridSearchCV(model, {"estimator__max_depth": [1, 2]}, cv=folds,
                            scoring=scoring["by_group"], error_score="raise")
        grid.fit(X, y, treatment=treatment)
        np.testing.assert_allclose(grid.cv_results_["split0_test_score"], [2 / 3, 1])
        np.testing.assert_allclose(grid.cv_results_["split1_test_score"], [.6, .9])
        assert grid.best_params_["estimator__max_depth"] == 2
        return

    scorer = make_uplift_scorer("qini_auc_score", assignments,
                                strategy="by_group", negative_effect=False)
    grid = GridSearchCV(model, {"estimator__max_depth": [1, 2]}, cv=folds,
                        scoring=scorer, error_score="raise").fit(X, y, treatment=treatment)
    np.testing.assert_allclose(grid.cv_results_["split0_test_score"], [2, 3])
    np.testing.assert_allclose(grid.cv_results_["split1_test_score"], [1, 1.5])
    assert grid.best_params_["estimator__max_depth"] == 2
    for tree in grid.best_estimator_.estimators_.values():
        assert tree.tree_.max_depth == 2


@pytest.mark.parametrize("pos_outcome, campaign_profit", [
    (1, [np.nan, 10, 5, -12]),
    (0, [np.nan, -26, -25, -12]),
])
def test_max_prof_uplift(pos_outcome, campaign_profit):
    ranked = pd.DataFrame({"offer": [1, 0, 1, 0], "outcome": [1, 0, 0, 1]})
    targeted, profit_per_customer = max_prof_uplift(
        ranked, "offer", "outcome", pos_outcome, benefit=10,
        c_incentive=2, c_contact=1, a_cost=4,
    )

    # At the final cutoff both response rates are 1/2: zero incremental
    # benefit, four units of incentive, four of contact and four of fixed cost.
    np.testing.assert_allclose(targeted, [0.25, 0.5, 0.75, 1])
    np.testing.assert_allclose(profit_per_customer, np.array(campaign_profit) / 4)


@pytest.mark.parametrize("offer, pos_outcome", [
    ([1, 0], 1),
    ([1, 1, 0], 0),
    ([0, 0, 1], 1),
    ([0, 1], 0),
])
def test_max_prof_uplift_undefined_until_both_groups_appear(offer, pos_outcome):
    ranked = pd.DataFrame({"offer": offer, "outcome": pos_outcome})
    coverage, profit = max_prof_uplift(
        ranked, "offer", "outcome", pos_outcome, benefit=100, c_incentive=0, c_contact=1,
    )

    # Both groups respond at the same rate, leaving only contact costs.
    n = len(offer)
    np.testing.assert_allclose(coverage, np.arange(1, n + 1) / n)
    np.testing.assert_allclose(profit, [np.nan] * (n - 1) + [-1])


@pytest.mark.parametrize("offer", [[], [0, 0], [1, 1]])
def test_max_prof_uplift_requires_both_groups(offer):
    ranked = pd.DataFrame({"offer": offer, "outcome": 1})
    with pytest.raises(ValueError, match="both treatment and control"):
        max_prof_uplift(ranked, "offer", "outcome", 1, 10, 2, 1)


def test_max_prof_uplift_requires_binary_positive_outcome():
    ranked = pd.DataFrame({"offer": [0, 1], "outcome": [1, 0]})
    with pytest.raises(ValueError, match="pos_outcome"):
        max_prof_uplift(
            ranked, "offer", "outcome", pos_outcome=2, benefit=10, c_incentive=2, c_contact=1
        )


def test_percentile_standard_errors_without_total():
    table = uplift_by_percentile(
        [1, 0, 0, 0, 1, 1, 0, 1], np.arange(8, 0, -1), [1, 0] * 4,
        bins=2, std=True, total=False, string_percentiles=True,
    )
    assert table.index.tolist() == ["0-50", "50-100"]
    np.testing.assert_allclose(table["uplift"], [0.5, -0.5])
    np.testing.assert_allclose(table["std_treatment"], np.sqrt([1 / 8, 1 / 8]))
    np.testing.assert_allclose(table["std_control"], [0, 0])
    np.testing.assert_allclose(table["std_uplift"], np.sqrt([1 / 8, 1 / 8]))


@pytest.mark.parametrize("strategy", ["overall", "by_group"])
@pytest.mark.parametrize("bins", [1, 2, 5, 10, 20])
def test_percentile_total_standard_errors_do_not_depend_on_bins(strategy, bins):
    # 10,000 treated customers respond at 12% and 10,000 control customers at 10%.
    position = np.arange(10_000)
    y_true = np.concatenate([position % 25 < 3, position % 10 < 1]).astype(int)
    treatment = np.repeat([1, 0], 10_000)
    total = uplift_by_percentile(
        y_true, np.tile(position, 2), treatment,
        strategy=strategy, bins=bins, std=True, total=True,
    ).loc["total"]

    assert total["uplift"] == pytest.approx(0.02)
    # sqrt(.12 * .88 / 10,000), sqrt(.1 * .9 / 10,000) and sqrt((.1056 + .09) / 10,000).
    assert total["std_treatment"] == pytest.approx(0.00324962, abs=1e-8)
    assert total["std_control"] == pytest.approx(0.003, abs=1e-8)
    assert total["std_uplift"] == pytest.approx(0.00442267, abs=1e-8)


@pytest.mark.parametrize("strategy", ["overall", "by_group"])
def test_percentile_total_standard_errors_with_unequal_groups(strategy):
    # Each of five bands ranks 20 treated and 5 control customers. Ten treated customers
    # respond, all in the first band, and one control customer responds in every band.
    treatment = np.tile([1, 1, 1, 1, 0], 25)
    y_true = np.zeros(125, dtype=int)
    y_true[np.flatnonzero(treatment == 1)[:10]] = 1
    y_true[np.flatnonzero(treatment == 0)[::5]] = 1
    args = (y_true, np.arange(125, 0, -1), treatment, strategy, 5)
    table = uplift_by_percentile(*args, std=True, total=True)

    # Overall, 10 of 100 treated and 5 of 25 control customers respond.
    total = table.loc["total"]
    assert (total["n_treatment"], total["n_control"]) == (100, 25)
    assert total["uplift"] == pytest.approx(-0.1)
    assert total["std_treatment"] == pytest.approx(0.03)  # sqrt(.1 * .9 / 100)
    assert total["std_control"] == pytest.approx(0.08)  # sqrt(.2 * .8 / 25)
    assert total["std_uplift"] == pytest.approx(np.sqrt(0.0073))  # sqrt(.0009 + .0064)

    bands = table.iloc[:-1]
    np.testing.assert_allclose(bands["std_treatment"], np.sqrt([0.0125, 0, 0, 0, 0]))
    np.testing.assert_allclose(bands["std_control"], np.sqrt([0.032] * 5))
    np.testing.assert_allclose(bands["std_uplift"], np.sqrt([0.0445] + [0.032] * 4))
    pd.testing.assert_frame_equal(uplift_by_percentile(*args, std=True, total=False), bands)
    pd.testing.assert_frame_equal(
        uplift_by_percentile(*args, std=False, total=True),
        table.iloc[:, :5]
    )


@pytest.mark.parametrize(
    "strategy, k",
    [
        ('new_strategy', 1),
        ('by_group', -0.5),
        ('by_group', '1'),
        ('by_group', 2)
    ]
)
def test_uplift_at_k_errors(strategy, k):
    y_true, uplift, treatment = make_predictions(binary=True)
    with pytest.raises(ValueError):
        uplift_at_k(y_true, uplift, treatment, strategy, k)


@pytest.mark.parametrize(
    "strategy, group, response_rate",
    [
        ('overall', 'treatment', np.array([[0.5], [0.125], [2.]])),
        ('by_group', 'treatment', np.array([[0.5], [0.125], [2.]])),
        ('overall', 'control', np.array([[0.], [0.], [1.]])),
        ('by_group', 'control', np.array([[0.], [0.], [1.]]))
    ]
)
def test_response_rate_by_percentile(strategy, group, response_rate):
    y_true, uplift, treatment = make_predictions(binary=True)

    assert_array_almost_equal(
        response_rate_by_percentile(y_true, uplift, treatment, group, strategy, bins=1),
        response_rate
    )


@pytest.mark.parametrize(
    "strategy, group, bins",
    [
        ('new_strategy', 'control', 1),
        ('by_group', 'ctrl', 1),
        ('by_group', 'control', 0.5),
        ('by_group', 'control', 9999)
    ]
)
def test_response_rate_by_percentile_errors(strategy, group, bins):
    y_true, uplift, treatment = make_predictions(binary=True)
    with pytest.raises(ValueError):
        response_rate_by_percentile(y_true, uplift, treatment,
                                    group=group, strategy=strategy, bins=bins)


@pytest.mark.parametrize(
    "strategy, weighted_average",
    [
        ('overall', 0.5),
        ('by_group', 0.5)
    ]
)
def test_weighted_average_uplift(strategy, weighted_average):
    y_true, uplift, treatment = make_predictions(binary=True)

    assert_array_almost_equal(
        _legacy_wau(y_true, uplift, treatment, strategy, bins=1),
        weighted_average
    )


@pytest.mark.parametrize(
    "strategy, bins",
    [
        ('new_strategy', 1),
        ('by_group', 0.5),
        ('by_group', 9999)
    ]
)
def test_weighted_average_uplift_errors(strategy, bins):
    y_true, uplift, treatment = make_predictions(binary=True)
    with pytest.raises(ValueError):
        _legacy_wau(y_true, uplift, treatment, strategy=strategy, bins=bins)


@pytest.mark.parametrize(
    "treatment, strategy, bins, message",
    [
        (
            [1, 1, 1, 0, 1, 0], 'overall', 2,
            'Bin 1 of 2 has no control observations. Try fewer bins.'
        ),
        (
            [0, 0, 0, 1, 0, 1], 'overall', 2,
            'Bin 1 of 2 has no treatment observations. Try fewer bins.'
        ),
        (
            [1, 1, 1, 1, 0, 0], 'by_group', 3,
            'Bin 3 of 3 has no control observations. Try fewer bins.'
        ),
        (
            [0, 0, 0, 0, 1, 1], 'by_group', 3,
            'Bin 3 of 3 has no treatment observations. Try fewer bins.'
        ),
    ]
)
def test_weighted_average_uplift_empty_group_in_bin_error(treatment, strategy, bins, message):
    y_true = [1, 0, 1, 0, 1, 0]
    uplift = [6, 5, 4, 3, 2, 1]

    with pytest.raises(ValueError, match=message):
        _legacy_wau(y_true, uplift, treatment, strategy=strategy, bins=bins)


def test_weighted_average_uplift_both_groups_in_bin():
    y_true = [1, 0, 1, 0, 1, 0]
    uplift = [6, 5, 4, 3, 2, 1]
    treatment = [1, 1, 1, 0, 1, 0]

    assert _legacy_wau(
        y_true, uplift, treatment, strategy='overall', bins=1
    ) == pytest.approx(0.75)


@pytest.mark.parametrize(
    "strategy, bins, std, total, string_percentiles, data",
    [
        ('overall', 1, False, False, False, np.array([[2., 1., 0.5, 0., 0.5]])),
        ('overall', 1, True, True, True, np.array([
            [2., 1., 0.5, 0., 0.5, 0.353553, 0., 0.353553],
            [2., 1., 0.5, 0., 0.5, 0.353553, 0., 0.353553]
        ])),
        ('by_group', 1, False, False, False, np.array([[2., 1., 0.5, 0., 0.5]])),
        ('by_group', 1, True, True, True, np.array([
            [2., 1., 0.5, 0., 0.5, 0.353553, 0., 0.353553],
            [2., 1., 0.5, 0., 0.5, 0.353553, 0., 0.353553]
        ]))
    ]
)
def test_uplift_by_percentile(strategy, bins, std, total, string_percentiles, data):
    y_true, uplift, treatment = make_predictions(binary=True)

    assert_array_almost_equal(
        uplift_by_percentile(
            y_true, uplift, treatment, strategy, bins, std, total, string_percentiles
        ),
        data
    )


@pytest.mark.parametrize(
    "strategy, bins, std, total, string_percentiles",
    [
        ('new_strategy', 1, True, True, True),
        ('by_group', 0.5, True, True, True),
        ('by_group', 9999, True, True, True),
        ('by_group', 1, 2, True, True),
        ('by_group', 1, True, True, 2),
        ('by_group', 1, True, 2, True)
    ]
)
def test_uplift_by_percentile_errors(strategy, bins, std, total, string_percentiles):
    y_true, uplift, treatment = make_predictions(binary=True)
    with pytest.raises(ValueError):
        uplift_by_percentile(y_true, uplift, treatment, strategy, bins, std, total,
                             string_percentiles)


def test_treatment_balance_curve():
    y_true, uplift, treatment = make_predictions(binary=True)

    idx, balance = treatment_balance_curve(uplift, treatment, winsize=2)
    assert_array_almost_equal(idx, np.array([1., 100.]))
    assert_array_almost_equal(balance, np.array([1., 0.5]))


@pytest.mark.parametrize(
    "strategy",
    [
        ('overall'),
        ('by_group')
    ]
)
def test_average_squared_deviation(strategy):
    y_true, uplift, treatment = make_predictions(binary=True)
    assert (average_squared_deviation(y_true, uplift, treatment,
                                      y_true, uplift, treatment, strategy, bins=1) == 0)


@pytest.mark.parametrize(
    "strategy, bins",
    [
        ('new_strategy', 1),
        ('by_group', 0.5),
        ('by_group', 9999)
    ]
)
def test_average_squared_deviation_errors(strategy, bins):
    y_true, uplift, treatment = make_predictions(binary=True)
    with pytest.raises(ValueError):
        average_squared_deviation(y_true, uplift, treatment, y_true, uplift, treatment,
                                  strategy=strategy, bins=bins)


def test_metric_name_error():
    with pytest.raises(ValueError):
        make_uplift_scorer('new_scorer', [0, 1])


def test_make_scorer_error():
    with pytest.raises(TypeError):
        make_uplift_scorer('qini_auc_score', [])


def test_uplift_at_k_bygroup_treatment_message():
    y_true = np.array([1, 0, 1, 0, 1, 0])
    uplift = np.array([0.9, 0.8, 0.7, 0.6, 0.5, 0.4])
    treatment = np.array([1, 1, 0, 0, 0, 0])

    with pytest.raises(ValueError, match='in the treatment group: 2'):
        uplift_at_k(y_true, uplift, treatment, strategy='by_group', k=3)


def test_uplift_grid_search_round_trip(tmp_path):
    X = pd.DataFrame({"x": [4, 3, 2, 1] * 2})
    y = pd.Series([1, 0, 0, 1] * 2)
    treatment = pd.Series([1, 0, 1, 0] * 2)
    scorer = make_uplift_scorer("uplift_at_k", treatment, strategy="by_group", k=.5)
    grid = GridSearchCV(TLearner(DecisionTreeClassifier(random_state=0)),
                        {"estimator__max_depth": [1, 2]}, cv=2,
                        scoring=pickle.loads(pickle.dumps(scorer)), error_score="raise")
    grid.fit(X, y, treatment=treatment)
    best = grid.best_estimator_
    for model in best.estimators_.values():
        assert model.max_depth == grid.best_params_["estimator__max_depth"]
    path = tmp_path / "grid.joblib"
    joblib.dump(grid, path)
    restored = joblib.load(path)
    assert restored.best_params_ == grid.best_params_
    np.testing.assert_array_equal(restored.predict(X), grid.predict(X))
    assert restored.score(X, y) == pytest.approx(grid.score(X, y))


def test_multimetric_uplift_scorers_share_one_prediction_per_fold():
    class StochasticModel(BaseEstimator):
        def fit(self, X, y):
            self.calls_ = 0
            return self

        def predict(self, X):
            self.calls_ += 1
            return np.random.RandomState(self.calls_).permutation(len(X))

    X = pd.DataFrame({"x": np.arange(24)})
    y = pd.Series([1, 0, 0, 1] * 6)
    treatment = pd.Series([1, 0, 1, 0] * 6)
    scoring = {key: make_uplift_scorer("qini_auc_score", treatment) for key in ("a", "b")}
    scoring = pickle.loads(pickle.dumps(scoring))
    result = cross_validate(StochasticModel(), X, y, cv=3, scoring=scoring,
                            error_score="raise", return_estimator=True)
    assert [model.calls_ for model in result["estimator"]] == [1, 1, 1]
    np.testing.assert_array_equal(result["test_a"], result["test_b"])


@pytest.mark.parametrize("dtype", [np.float16, np.float32])
def test_binary_rates_near_one(dtype):
    y = np.ones(10000, dtype=dtype)
    y[0] = 0
    args = (y, np.arange(10000), np.repeat([1, 0], 5000))
    rate = 4999 / 5000
    variance = rate * (1 - rate) / 5000
    table = uplift_by_percentile(*args, "by_group", bins=1, std=True)
    assert table.uplift.item() == pytest.approx(-0.0002, abs=1e-15)
    assert table.std_uplift.item() == pytest.approx(np.sqrt(variance), abs=1e-15)
    means, variances, _ = response_rate_by_percentile(*args, "treatment", "by_group", 1)
    assert means.item() == rate
    assert variances.item() == pytest.approx(variance, abs=1e-20)
    assert uplift_at_k(*args, "by_group", 5000) == pytest.approx(-0.0002, abs=1e-15)


def test_asd_subtracts_effects_before_rounding():
    offset = 2**54
    scores = [4, 3, 2, 1]
    treatment = [1, 0] * 2
    train = [offset + 1, 0] * 2
    valid = [offset, 0] * 2
    assert average_squared_deviation(
        train, scores, treatment, valid, scores, treatment, bins=2
    ) == 1


def test_weighted_uplift_averages_before_rounding():
    offset = 2**54
    y = [offset + 1, 0, -offset, 0]
    assert _legacy_wau(y, [4, 3, 2, 1], [1, 0] * 2, bins=2) == 0.5


def test_asd_mixed_outcomes_and_missing_bands():
    scores = [4, 3, 2, 1]
    treatment = [1, 0, 1, 1]
    binary = ([1, 0, 0, 0], scores, treatment)
    numeric = ([2, 0, 0, 0], scores, treatment)
    assert average_squared_deviation(*binary, *numeric, bins=1) == pytest.approx(1 / 9)
    assert np.isnan(average_squared_deviation(*binary, *numeric, bins=2))
    assert average_squared_deviation(*binary, *binary, bins=2) == 0
    disjoint = ([1, 0, 0, 0], scores, [1, 1, 0, 0])
    assert np.isnan(average_squared_deviation(*disjoint, *disjoint, bins=2))


def test_out_of_range_effects_raise_even_when_they_cancel():
    limit = np.finfo(float).max
    args = ([limit, -limit, -limit, limit], [4, 3, 2, 1], [1, 0] * 2)
    with pytest.raises(ValueError, match="Rescale"):
        average_squared_deviation(*args, *args, bins=2)
    with pytest.raises(ValueError, match="Rescale"):
        _legacy_wau(*args, bins=2)
