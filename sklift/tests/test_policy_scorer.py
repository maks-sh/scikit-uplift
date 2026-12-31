from inspect import signature

import numpy as np
import pandas as pd
import pytest
from sklearn.base import clone
from sklearn.model_selection import GridSearchCV, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from sklift.metrics import evaluate_policy, make_policy_scorer, recommend_treatment
from sklift.models import TLearner


@pytest.fixture
def campaign():
    # One block contains each of five segments under each of three actions.
    # Only A, B, C, A, B respectively give a positive outcome in those segments.
    index = 101 + 13 * np.random.default_rng(7).permutation(45)
    X = pd.DataFrame({"segment": np.tile(np.arange(5), 9)}, index=index)
    treatment = pd.Series(np.tile(np.repeat(["C", "A", "B"], 5), 3), index=index)
    y = pd.Series(np.tile([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1], 3), index=index)
    # The validation sets contain one and two blocks, in reverse order.
    first, rest = np.arange(15)[::-1], np.arange(15, 45)[::-1]
    folds = [(rest, first), (first, rest)]
    model = TLearner(DecisionTreeClassifier(max_depth=4, random_state=42), control="C")
    pipe = Pipeline([("scale", StandardScaler()), ("model", model)])
    return X, y, treatment, folds, pipe


def _fit_params(treatment):
    key = "params" if "params" in signature(cross_validate).parameters else "fit_params"
    return {key: {"model__treatment": treatment}}


def test_cross_validate_uses_fold_ids_and_pooled_gain(campaign):
    X, y, treatment, folds, pipe = campaign
    p = pd.DataFrame(1 / 3, index=y.index, columns=["C", "B", "A"])
    p.iloc[15:] = [.5, .25, .25]
    scoring = {
        name: make_policy_scorer(name, treatment, propensity=p)
        for name in ("gain", "value")
    }
    result = cross_validate(
        pipe, X, y, scoring=scoring, cv=folds, return_estimator=True, error_score="raise",
        **_fit_params(treatment),
    )
    # Each block has four active matches and one control match with reward 1.
    np.testing.assert_allclose(result["test_value"], [(4 * 3 + 3) / 15, (4 * 4 + 2) / 15])
    np.testing.assert_allclose(result["test_gain"], [12 / 15, 16 / 15])

    choices = []
    for fitted, (train, valid) in zip(result["estimator"], folds):
        assert set(train).isdisjoint(valid)
        assert all(tree.tree_.n_node_samples[0] == len(train) // 3
                   for tree in fitted["model"].estimators_.values())
        policy = recommend_treatment(fitted.predict(X.iloc[valid]), ["A", "B"], control="C")
        choices.append(pd.Series(policy, index=y.index[valid]))
    oof = pd.concat(choices, verify_integrity=True)
    assert set(oof.index) == set(y.index)
    pooled = evaluate_policy(y, treatment, oof.reindex(y.index), control="C", propensity=p)
    sizes = [len(valid) for _, valid in folds]
    assert pooled.gain == pytest.approx(np.average(result["test_gain"], weights=sizes))
    assert pooled.gain != pytest.approx(result["test_gain"].mean())


def test_held_out_outcomes_change_the_score_but_not_the_predictions(campaign):
    X, y, treatment, folds, pipe = campaign
    train, valid = folds[0]
    score = make_policy_scorer("gain", treatment, propensity=dict.fromkeys("ABC", 1 / 3))

    def fit_and_score(outcomes):
        result = cross_validate(
            pipe, X, outcomes, scoring=score, cv=[(train, valid)],
            return_estimator=True, error_score="raise", **_fit_params(treatment)
        )
        return result["estimator"][0].predict(X.iloc[valid]), result["test_score"][0]

    flipped = y.copy()
    flipped.iloc[valid] = 1 - y.iloc[valid]
    before, gain = fit_and_score(y)
    after, changed_gain = fit_and_score(flipped)
    np.testing.assert_array_equal(before, after)
    np.testing.assert_allclose([gain, changed_gain], [.8, -.8])


def test_grid_search_refits_the_winning_learner(campaign):
    X, y, treatment, folds, pipe = campaign
    scorer = make_policy_scorer("gain", treatment, propensity=dict.fromkeys("ABC", 1 / 3))
    param = "model__estimator__max_depth"
    search = GridSearchCV(
        clone(pipe), {param: [1, 3]},
        scoring=scorer, cv=folds, error_score="raise"
    )
    search.fit(X, y, model__treatment=treatment)
    assert search.best_score_ == pytest.approx(.8)
    assert search.best_params_[param] == 3
    trees = search.best_estimator_["model"].estimators_.values()
    assert all(tree.max_depth == 3 and tree.tree_.n_node_samples[0] == 15 for tree in trees)


def test_grid_search_scores_nested_pipeline(campaign):
    X, y, treatment, folds, pipe = campaign
    nested = Pipeline([("scale", pipe["scale"]), ("inner", pipe[1:])])
    scorer = make_policy_scorer("gain", treatment, propensity=dict.fromkeys("ABC", 1 / 3))
    param = "inner__model__estimator__max_depth"
    search = GridSearchCV(nested, {param: [1, 3]}, scoring=scorer, cv=folds, error_score="raise")
    search.fit(X, y, inner__model__treatment=treatment)
    np.testing.assert_allclose(search.cv_results_["mean_test_score"], [.4, .8])
    assert search.best_params_[param] == 3


class _Predictor:
    treatment_labels_ = ["B", "A"]
    control_ = "C"

    def predict(self, X):
        return X


@pytest.fixture
def sample():
    treatment = pd.Series(list("CACB"), index=[72, 40, 51, 6])
    y = pd.Series([1, 1, 1], index=[6, 51, 40])
    X = pd.DataFrame({"B": [.9, .3, .1], "A": [.1, .2, .8]}, index=y.index)
    return X, y, treatment, {"A": .25, "B": .25, "C": .5}


def test_availability_and_learner_order_follow_validation_ids(sample):
    X, y, treatment, p = sample
    available = pd.DataFrame(True, index=treatment.index, columns=X.columns)
    available.loc[6, "B"] = False
    score = make_policy_scorer("gain", treatment, propensity=p, available=available)
    # ID 6 switches to A. Only the A assignment at ID 40 and control at ID 51 contribute.
    assert score(_Predictor(), X, y) == pytest.approx((4 - 2) / 3)


def test_scorer_rechecks_availability_ids_for_numpy_predictions(sample):
    X, y, treatment, p = sample
    available = pd.DataFrame(True, index=treatment.index, columns=X.columns)
    available.loc[6, "B"] = False
    score = make_policy_scorer("gain", treatment, propensity=p, available=available)
    assert score(_Predictor(), X.to_numpy(), y) == pytest.approx(2 / 3)

    available.index = available.index[::-1]
    with pytest.raises(ValueError, match="indices"):
        score(_Predictor(), X.to_numpy(), y)


def test_require_every_group_in_model_validation_and_experiment(sample):
    X, y, treatment, p = sample
    score = make_policy_scorer("value", treatment, propensity=p)
    with pytest.raises(ValueError):
        score(_Predictor(), X.iloc[:2], y.iloc[:2])
    learner = _Predictor()
    learner.treatment_labels_ = ["A"]
    with pytest.raises(ValueError):
        score(learner, X[["A"]], y)
    for design in ({"A": .5, "C": .5}, dict.fromkeys("ABCD", .25)):
        with pytest.raises(ValueError):
            make_policy_scorer("value", treatment, propensity=design)


def test_reject_invalid_scorer_inputs(sample):
    X, y, treatment, p = sample
    with pytest.raises(ValueError):
        make_policy_scorer("unknown", treatment, propensity=p)
    with pytest.raises(TypeError):
        make_policy_scorer("gain", treatment.to_numpy(), propensity=p)
    with pytest.raises(TypeError):
        make_policy_scorer("gain", treatment, propensity=p, available=X.to_numpy())
    missing_level = pd.MultiIndex.from_arrays([[1, 2, None, 4], list("abcd")])
    for ids in ([1, 2, 2, 3], [1, 2, 3, np.nan], missing_level):
        with pytest.raises(ValueError):
            make_policy_scorer("gain", treatment.set_axis(ids), propensity=p)
    with pytest.raises(ValueError):
        make_policy_scorer(
            "gain", treatment, propensity=pd.DataFrame(p, index=treatment.index[::-1])
        )
    with pytest.raises(ValueError):
        make_policy_scorer("gain", treatment, propensity=p, available=X > 0)


def test_reject_invalid_validation_rows_and_predictions(sample):
    X, y, treatment, p = sample
    score = make_policy_scorer("gain", treatment, propensity=p)
    with pytest.raises(TypeError):
        score(_Predictor(), X, y.to_numpy())
    with pytest.raises(TypeError):
        score(DecisionTreeClassifier(), X, y)
    with pytest.raises(ValueError):
        score(_Predictor(), X, y.iloc[::-1])
    for invalid in (y.iloc[[0, 0, 2]], y.reset_index(drop=True)):
        with pytest.raises(ValueError):
            score(_Predictor(), X.to_numpy(), invalid)
    with pytest.raises(ValueError):
        score(_Predictor(), X[["A", "B"]], y)


def test_scorer_checks_object_ids_before_and_after_fold_selection(sample):
    X, y, treatment, p = sample
    treatment.index = [72, "a", "c", np.float32(2**24)]
    y.index = [2**24 + 1, "c", "a"]
    rounded = pd.DataFrame(p, index=[72, "a", "c", 2**24 + 1])
    with pytest.raises(ValueError, match="indices"):
        make_policy_scorer("value", treatment, propensity=rounded)
    score = make_policy_scorer("value", treatment, propensity=p)
    with pytest.raises(ValueError):
        score(_Predictor(), X.to_numpy(), y)


@pytest.mark.parametrize("multi", [False, True])
def test_rounded_validation_id_cannot_select_a_different_customer(sample, multi):
    def ids(values):
        if multi:
            return pd.MultiIndex.from_product([values, ["a"]])
        return pd.Index(values)

    X, y, treatment, p = sample
    treatment.index = ids([72, 40, 51, 2**53 + 1])
    y.index = ids([2**53 + 1, 51, 40])
    scorer = make_policy_scorer("value", treatment, propensity=p)
    assert scorer(_Predictor(), X.to_numpy(), y) == pytest.approx(8 / 3)

    y.index = ids([float(2**53), 51., 40.])
    with pytest.raises(ValueError):
        scorer(_Predictor(), X.to_numpy(), y)
    rounded = pd.DataFrame(p, index=ids([72., 40., 51., float(2**53)]))
    with pytest.raises(ValueError, match="indices"):
        make_policy_scorer("value", treatment, propensity=rounded)
