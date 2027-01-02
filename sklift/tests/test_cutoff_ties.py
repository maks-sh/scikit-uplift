from itertools import permutations

import numpy as np
import pandas as pd
import pytest
from sklearn.dummy import DummyRegressor
from sklearn.model_selection import cross_validate

from sklift.metrics import make_uplift_scorer, uplift_at_k


@pytest.mark.parametrize("strategy", ["overall", "by_group"])
@pytest.mark.parametrize("k", [2, .75])
@pytest.mark.parametrize("y", [[1, 0, 0, 1, 1, 0], [-2, .5, 8, 3, 7, -1]])
def test_average_matches_uniform_permutations(strategy, k, y):
    scores = np.array([3, 2, 1, 1, 1, 1])
    groups = np.array([1, 0, 1, 0, 1, 0])
    answers = []
    for tail in permutations(range(2, 6)):
        order = [0, 1, *tail]
        args = np.array(y)[order], scores[order], groups[order], strategy, k
        answers.append(uplift_at_k(*args))
        assert answers[-1] == uplift_at_k(*args, tie_method="reverse_input")
    for order in [np.arange(6), np.arange(5, -1, -1)]:
        value = uplift_at_k(np.array(y)[order], scores[order], groups[order],
                            strategy, k, tie_method="average")
        assert value == pytest.approx(np.mean(answers))


def test_random_denominators():
    args = [1, 0, 0, 0], [3, 2, 1, 1], [1, 0, 1, 0], "overall", 3
    assert uplift_at_k(*args) == 1
    assert uplift_at_k(*args, tie_method="average") == .75


@pytest.mark.parametrize("strategy", ["overall", "by_group"])
def test_large_integer_offset(strategy):
    n = 2**60
    assert uplift_at_k([n+1, n, n, n], [n+1, n+1, n, n], [1, 0, 1, 0],
                       strategy, .75, tie_method="average") == (.75 if strategy == "overall" else 1)


def test_empty_resolution_even_with_tiny_probability():
    with pytest.raises(ValueError, match="empty"):
        uplift_at_k([1, 0]*2000, [0]*4000, [1, 0]*2000, "overall", 2000, tie_method="average")
    assert uplift_at_k([1, 0]*2000, [0]*4000, [1, 0]*2000,
                       "overall", 2001, tie_method="average") == 1


def test_zero_quota():
    args = [0, 1], [0, 0], [0, 1], "by_group", .1
    assert np.isnan(uplift_at_k(*args))
    with pytest.raises(ValueError, match="larger k"):
        uplift_at_k(*args, tie_method="average")


def test_method_contract():
    args = [1, 0], [1, 1], [1, 0], "by_group", 1
    with pytest.raises(TypeError):
        uplift_at_k(*args, "average")
    with pytest.raises(ValueError, match="tie_method"):
        uplift_at_k(*args, tie_method="random")


def test_scorer_averages_constant_predictions():
    X = pd.DataFrame({"x": range(8)}, index=np.arange(8)*3)
    y = pd.Series([1, 0, 0, 0]*2, index=X.index)
    treatment = pd.Series([1, 0]*4, index=X.index)
    scorer = make_uplift_scorer("uplift_at_k", treatment, strategy="by_group",
                                k=1, tie_method="average")
    results = cross_validate(DummyRegressor(), X, y, cv=2, scoring=scorer, error_score="raise")
    np.testing.assert_allclose(results["test_score"], .5)


def test_by_group_separate_ties_and_infinite_scores():
    args = [1, 1, 0, 1, 0, 0], [np.inf, .7, .7, .9, .8, .7], [1, 1, 1, 0, 0, 0]
    assert uplift_at_k(*args, "by_group", 2, tie_method="average") == .25


@pytest.mark.parametrize("strategy", ["overall", "by_group"])
def test_exact_score_equality_and_row_alignment(strategy):
    index = [11, 20, 17, 13]
    y = pd.Series([1, 0, 0, 1], index=index)
    w = pd.Series([1, 0, 1, 0], index=index)
    scores = pd.DataFrame({"s": [1, 1, np.nextafter(1., 0.), 0]}, index=index)
    assert uplift_at_k(y, scores, w, strategy, .5, tie_method="average") == 1
    with pytest.raises(ValueError):
        uplift_at_k(y, scores, w.iloc[::-1], strategy, .5, tie_method="average")
