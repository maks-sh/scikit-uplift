import itertools

import pytest

import numpy as np
import pandas as pd

from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import auc
from ..models import SLearner, TLearner, SoloModel

from sklearn.utils._testing import assert_array_almost_equal

from ..metrics import make_uplift_scorer, max_prof_uplift
from ..metrics import uplift_curve, uplift_auc_score, perfect_uplift_curve
from ..metrics import qini_curve, qini_auc_score, perfect_qini_curve
from ..metrics import (uplift_at_k, response_rate_by_percentile,
                       weighted_average_uplift, uplift_by_percentile, treatment_balance_curve, average_squared_deviation)


@pytest.mark.parametrize(
    "metric, kwargs",
    [
        (uplift_curve, {}),
        (uplift_auc_score, {}),
        (qini_curve, {}),
        (qini_auc_score, {}),
        (uplift_at_k, {"strategy": "overall", "k": 4}),
        (response_rate_by_percentile, {"group": "control", "strategy": "by_group", "bins": 2}),
        (weighted_average_uplift, {"strategy": "by_group", "bins": 2}),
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
        with pytest.raises(ValueError, match="one uplift score per row.*multi_treatment_qini_curve"):
            metric(y, multiple_scores, labels, **kwargs)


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
    X_train, y_train, treat_train = (np.array([[5.1, 3.5, 1.4, 0.2], [4.9, 3.0, 1.4, 0.2], [4.7, 3.2, 1.3, 0.2]]),
                                     np.array([0.0, 0.0, 1.0]), np.array([0.0, 1.0, 1.0]))
    X_val, y_val, treat_val = (np.array([[5.1, 3.4, 1.5, 0.2], [5.0, 3.5, 1.3, 0.3], [4.5, 2.3, 1.3, 0.3]]),
                               np.array([0.0, 1.0, 0.0]), np.array([0.0, 1.0, 1.0]))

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

    if binary == False:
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
    if binary == False:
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

    if binary == False:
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
    with pytest.raises(ValueError, match="negative_effect=False requires non-negative observed net gain"):
        perfect_qini_curve(y, treatment, negative_effect=False)
    with pytest.raises(ValueError, match="negative_effect=False requires non-negative observed net gain"):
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


def test_uplift_at_k():
    y_true, uplift, treatment = make_predictions(binary=True)

    assert_array_almost_equal(uplift_at_k(y_true, uplift, treatment, strategy='by_group', k=1), np.array([0.]))
    #assert_array_almost_equal(uplift_at_k(y_true, uplift, treatment, strategy='overall', k=2), np.array([0.]))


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


def test_uplift_scorer_uses_validation_index_and_metric_options():
    treatment = pd.Series([0, 0, 1, 0, 1, 1], index=list("abcdef"))
    y_val = pd.Series([0, 1, 0, 1], index=list("cfad"))
    X_val = np.array([[0.1], [0.9], [0.8], [0.2]])
    # The fitted estimator returns the feature as its score. The two highest
    # scores belong to f (treated responder) and a (control non-responder).
    estimator = LinearRegression().fit([[0], [1]], [0, 1])
    scorer = make_uplift_scorer("uplift_at_k", treatment, strategy="overall", k=0.5)
    assert scorer(estimator, X_val, y_val) == pytest.approx(1)


@pytest.mark.parametrize("pos_outcome, campaign_profit", [
    (1, [3, 10, 5, -12]),
    (0, [-5, -26, -25, -12]),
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


def test_max_prof_uplift_requires_binary_positive_outcome():
    ranked = pd.DataFrame({"offer": [0, 1], "outcome": [1, 0]})
    with pytest.raises(ValueError, match="pos_outcome"):
        max_prof_uplift(ranked, "offer", "outcome", pos_outcome=2, benefit=10, c_incentive=2, c_contact=1)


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
        y_true, np.tile(position, 2), treatment, strategy=strategy, bins=bins, std=True, total=True,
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
    pd.testing.assert_frame_equal(uplift_by_percentile(*args, std=False, total=True), table.iloc[:, :5])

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

    assert_array_almost_equal(response_rate_by_percentile(y_true, uplift, treatment, group, strategy, bins=1),
                              response_rate)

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
    	response_rate_by_percentile(y_true, uplift, treatment, group=group, strategy=strategy, bins=bins)

@pytest.mark.parametrize(
    "strategy, weighted_average",
    [
        ('overall', 0.5),
        ('by_group', 0.5)
    ]
)
def test_weighted_average_uplift(strategy, weighted_average):
    y_true, uplift, treatment = make_predictions(binary=True)

    assert_array_almost_equal(weighted_average_uplift(y_true, uplift, treatment, strategy, bins=1), weighted_average)
    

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
		weighted_average_uplift(y_true, uplift, treatment, strategy=strategy, bins=bins)


@pytest.mark.parametrize(
    "treatment, strategy, bins, message",
    [
        ([1, 1, 1, 0, 1, 0], 'overall', 2, 'Bin 1 of 2 has no control observations. Try fewer bins.'),
        ([0, 0, 0, 1, 0, 1], 'overall', 2, 'Bin 1 of 2 has no treatment observations. Try fewer bins.'),
        ([1, 1, 1, 1, 0, 0], 'by_group', 3, 'Bin 3 of 3 has no control observations. Try fewer bins.'),
        ([0, 0, 0, 0, 1, 1], 'by_group', 3, 'Bin 3 of 3 has no treatment observations. Try fewer bins.'),
    ]
)
def test_weighted_average_uplift_empty_group_in_bin_error(treatment, strategy, bins, message):
    y_true = [1, 0, 1, 0, 1, 0]
    uplift = [6, 5, 4, 3, 2, 1]

    with pytest.raises(ValueError, match=message):
        weighted_average_uplift(y_true, uplift, treatment, strategy=strategy, bins=bins)


def test_weighted_average_uplift_both_groups_in_bin():
    y_true = [1, 0, 1, 0, 1, 0]
    uplift = [6, 5, 4, 3, 2, 1]
    treatment = [1, 1, 1, 0, 1, 0]

    assert weighted_average_uplift(y_true, uplift, treatment, strategy='overall', bins=1) == pytest.approx(0.75)


@pytest.mark.parametrize(
    "strategy, bins, std, total, string_percentiles, data",
    [
        ('overall', 1, False, False, False, np.array([[2., 1., 0.5, 0., 0.5]])),
        ('overall', 1, True, True, True, np.array([[2., 1., 0.5, 0., 0.5, 0.353553, 0., 0.353553],
                                                   [2., 1., 0.5, 0., 0.5, 0.353553, 0., 0.353553]])),
        ('by_group', 1, False, False, False, np.array([[2., 1., 0.5, 0., 0.5]])),
        ('by_group', 1, True, True, True, np.array([[2., 1., 0.5, 0., 0.5, 0.353553, 0., 0.353553],
                                                    [2., 1., 0.5, 0., 0.5, 0.353553, 0., 0.353553]]))
    ]
)
def test_uplift_by_percentile(strategy, bins, std, total, string_percentiles, data):
    y_true, uplift, treatment = make_predictions(binary=True)

    assert_array_almost_equal(
        uplift_by_percentile(y_true, uplift, treatment, strategy, bins, std, total, string_percentiles), data)
        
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
		uplift_by_percentile(y_true, uplift, treatment, strategy, bins, std, total, string_percentiles)        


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
	assert (average_squared_deviation(y_true, uplift, treatment, y_true, uplift, treatment, strategy, bins=1) == 0)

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
		average_squared_deviation(y_true, uplift, treatment, y_true, uplift, treatment, strategy=strategy, bins=bins)
 	
def test_metric_name_error():
	with pytest.raises(ValueError):
		make_uplift_scorer('new_scorer', [0, 1])
		
def test_make_scorer_error():
	with pytest.raises(TypeError):
		make_uplift_scorer('qini_auc_score', [])	

def test_uplift_at_k_bygroup_treatment_message():
	y_true = np.array([1,0,1,0,1,0])
	uplift = np.array([0.9, 0.8, 0.7, 0.6, 0.5, 0.4])
	treatment = np.array([1, 1, 0, 0, 0, 0])

	with pytest.raises(ValueError, match = 'in the treatment group: 2'):
		uplift_at_k(y_true, uplift, treatment, strategy = 'by_group', k=3)


    
 

	    


			
			  
