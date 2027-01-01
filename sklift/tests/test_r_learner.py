from inspect import signature

import numpy as np
import pandas as pd
import pytest
from sklearn import config_context
from sklearn.base import BaseEstimator, clone
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.exceptions import NotFittedError
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.model_selection import (
    GridSearchCV, KFold, StratifiedKFold, cross_val_predict, cross_validate,
)
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor

from sklift.metrics import make_policy_scorer
from sklift.models import RLearner


@pytest.fixture
def sample():
    X = np.arange(60)[:, None]
    groups = np.repeat(["B", "C", "A"], [10, 30, 20])
    y = np.concatenate([np.arange(n) < k for n, k in [(10, 4), (30, 6), (20, 12)]])
    return X, y.astype(int), groups


def learner(**kwargs):
    return RLearner(
        DummyClassifier(strategy="prior"), DecisionTreeRegressor(random_state=0),
        control="C", random_state=12, **kwargs,
    )


class Recorder(DummyRegressor):
    def fit(self, X, y, sample_weight=None):
        self.rows_ = X[:, 0]
        self.targets_ = y
        self.weights_ = sample_weight
        return super().fit(X, y, sample_weight=sample_weight)


def test_pairwise_targets_and_sample_weights(sample):
    model = learner().set_params(effect_estimator=Recorder())
    allocation = {"B": .375, "C": .5, "A": .125}
    assert model.fit(*sample, propensity=allocation) is model
    np.testing.assert_array_equal(model.treatment_labels_, ["A", "B"])
    assert model.control_ == "C"
    assert not hasattr(model.outcome_estimator, "classes_")
    assert not hasattr(model.effect_estimator, "rows_")

    # A vs C has a pooled visit rate of 18/50 and a treatment probability of 1/5.
    # In each group, check one visitor and one non-visitor.
    a, b = model.estimators_["A"], model.estimators_["B"]
    np.testing.assert_array_equal(a.rows_, np.arange(10, 60))
    np.testing.assert_allclose(a.targets_[[0, 6, 30, 42]], [-3.2, 1.8, .8, -.45])
    np.testing.assert_allclose(a.weights_, np.repeat([1/25, 16/25], [30, 20]))

    # B vs C has rate 10/40 and probability 3/7. The same controls get new weights.
    np.testing.assert_array_equal(b.rows_, np.arange(40))
    np.testing.assert_allclose(b.targets_[[0, 4, 10, 16]], [21/16, -7/16, -7/4, 7/12])
    np.testing.assert_allclose(b.weights_, np.repeat([16/49, 9/49], [10, 30]))
    np.testing.assert_allclose(model.predict(np.array([[100]])), [[12/35, 147/860]])
    assert clone(model).random_state == 12
    with pytest.raises(NotFittedError):
        clone(model).predict(sample[0])


@pytest.mark.parametrize("known", [True, False])
@pytest.mark.parametrize("regression", [True, False])
def test_matches_direct_minimization_of_each_pairwise_r_loss(known, regression):
    rng = np.random.default_rng(27)
    X = rng.normal(size=(240, 3))
    test = rng.normal(size=(12, 3))
    groups = rng.permutation(np.repeat(["B", "C", "A"], [40, 120, 80]))
    signal = X[:, 0] + (groups == "A") * X[:, 1]
    y = signal - X[:, 2] if regression else (signal > X[:, 2]).astype(int)
    p = pd.DataFrame({"B": rng.uniform(.1, .3, len(y)), "A": .3})
    p["C"] = 1 - p["A"] - p["B"]
    model = RLearner(
        LinearRegression() if regression else LogisticRegression(),
        LinearRegression(), control="C", cv=3, random_state=42,
        propensity_estimator=None if known else LogisticRegression(),
    )
    model.fit(X, y, groups, propensity=p if known else None)
    effects = model.predict(test)

    for j, label in enumerate(["A", "B"]):
        pair = np.isin(groups, ["C", label])
        features, outcomes = X[pair], y[pair]
        w = (groups[pair] == label).astype(int)
        cv = StratifiedKFold(3, shuffle=True, random_state=42)
        folds = list(cv.split(features, w if regression else 2 * w + outcomes))

        def predict_held_out(target):
            return cross_val_predict(LogisticRegression(), features, target, cv=folds,
                                     method="predict_proba")[:, 1]

        if regression:
            m = cross_val_predict(LinearRegression(), features, outcomes, cv=folds)
        else:
            m = predict_held_out(outcomes)
        e = (p[label] / (p[label] + p["C"])).to_numpy()[pair] if known else predict_held_out(w)
        # Solve (Y - m) = (W - e) * (intercept + X @ coefficients) directly,
        # without forming weighted targets or calling the learner's regressor.
        design = (w - e)[:, None] * np.column_stack([np.ones(len(w)), features])
        beta = np.linalg.lstsq(design, outcomes - m, rcond=None)[0]
        effect = model.estimators_[label]
        fitted = np.r_[effect.intercept_, effect.coef_]
        np.testing.assert_allclose(fitted, beta, atol=1e-12)
        np.testing.assert_allclose(effects[:, j], beta[0] + test @ beta[1:], atol=1e-12)

        def loss(coefficients):
            return np.sum((outcomes - m - design @ coefficients) ** 2)

        np.testing.assert_allclose(loss(fitted), loss(beta))
        for direction in np.eye(len(beta)):
            assert loss(fitted) < loss(beta + .1 * direction)
            assert loss(fitted) < loss(beta - .1 * direction)


@pytest.mark.parametrize("allocation", [.5, .8, .95, None])
def test_constant_r_loss_with_known_outcome_residuals(allocation):
    X = np.arange(80)[:, None]
    if allocation is None:
        p = np.linspace(.1, .9, len(X))
        w = np.arange(len(X)) % 2
    else:
        p = np.full(len(X), allocation)
        w = (np.arange(len(X)) < allocation * len(X)).astype(int)
    v = w - p
    u = -3 * v + np.sin(X[:, 0])
    model = RLearner(
        DummyRegressor(strategy="constant", constant=2), Recorder(), cv=2, random_state=0
    )
    probabilities = pd.DataFrame({1: p, 0: 1 - p})
    model.fit(X, 2 + u, w, propensity=probabilities)
    optimum = (v @ u) / (v @ v)
    assert optimum < 0
    np.testing.assert_allclose(model.estimators_[1].weights_, v ** 2)
    np.testing.assert_allclose(model.predict(np.array([[81], [82]])), np.full((2, 1), optimum))


def test_both_classifiers_predict_only_held_out_rows_within_the_pair(sample):
    X, y, groups = sample
    frame = pd.DataFrame(X, index=101 + 7 * X[:, 0])
    calls = []

    class Spy(BaseEstimator):
        def fit(self, X, y):
            self.seen_ = set(X.index)
            self.classes_ = np.array([1, 0])
            self.rate_ = y.mean()
            return self

        def predict_proba(self, X):
            assert self.seen_.isdisjoint(X.index)
            calls.append((self.seen_, set(X.index)))
            return np.tile([self.rate_, 1 - self.rate_], (len(X), 1))

    model = learner(propensity_estimator=Spy()).set_params(outcome_estimator=Spy())
    model.fit(frame, y, groups)
    assert not hasattr(model.propensity_estimator, "seen_")
    assert len(calls) == 8
    for label in ["A", "B"]:
        pair = set(frame.index[np.isin(groups, ["C", label])])
        folds = [(train, valid) for train, valid in calls if train | valid == pair]
        assert len(folds) == 4
        assert folds[0] == folds[1] == folds[2][::-1] == folds[3][::-1]
    known = learner().fit(frame, y, groups, propensity={"A": 1/3, "B": 1/6, "C": .5})
    np.testing.assert_allclose(model.predict(frame), known.predict(frame))


def test_indexed_row_probabilities_and_feature_order(sample):
    X, y, groups = sample
    frame = pd.DataFrame({"id": X[:, 0], "other": 0}, index=np.arange(len(y))[::-1])
    p = pd.DataFrame({"B": .25, "A": .25, "C": .5}, index=frame.index)
    p.iloc[10] = [.25, .375, .375]
    model = learner().fit(frame, y, groups, propensity=p)
    # Two control visitors with the same response prediction but different allocations.
    np.testing.assert_allclose(model.predict(frame.iloc[[10, 11]]),
                               [[-1.28, -1.875], [-1.92, -2.25]])
    assert model.feature_names_in_.tolist() == ["id", "other"]
    with pytest.raises(ValueError, match="same columns"):
        model.predict(frame[["other", "id"]])
    with pytest.raises(ValueError, match="indices"):
        model.fit(frame, y, groups, propensity=p.iloc[::-1])
    with pytest.raises(ValueError, match="indices"):
        model.fit(frame, pd.Series(y), groups, propensity=p)


def test_changing_one_email_leaves_the_other_comparison_unchanged():
    # The guide's A and C rows give a pooled rate of .30 in each training fold.
    X = np.ones((80, 1))
    groups = np.repeat(["A", "B", "C"], [20, 20, 40])
    y = np.concatenate([np.arange(n) < k for n, k in [(20, 10), (20, 2), (40, 8)]])
    model = learner().set_params(effect_estimator=LinearRegression())
    p = {"A": .25, "B": .25, "C": .5}
    model.fit(X, y, groups, propensity=p)
    np.testing.assert_allclose(model.predict(X[:1]), [[.30, -.10]])
    y[groups == "B"] = ~y[groups == "B"]
    model.fit(X, y, groups, propensity=p)
    np.testing.assert_allclose(model.predict(X[:1]), [[.30, .70]])


@pytest.mark.parametrize("known", [True, False])
def test_segment_effects_and_binary_refit(known):
    X = np.repeat([[0.], [1.]], 30, axis=0)
    groups = np.tile(np.repeat([.5, .1, 1.5], 10), 2)
    y = np.concatenate([np.arange(10) < k for k in [5, 8, 2, 5, 2, 8]]).astype(int)
    model = RLearner(
        DummyClassifier(strategy="prior"), LinearRegression(), control=.5, random_state=15,
        propensity_estimator=None if known else DummyClassifier(strategy="prior"),
    )
    p = dict.fromkeys([.5, .1, 1.5], 1/3) if known else None
    frame = pd.DataFrame({"segment": X[:, 0]})
    model.fit(frame, y, groups, propensity=p)
    np.testing.assert_allclose(model.predict(frame.iloc[[0, -1]]), [[.3, -.3], [-.3, .3]])
    model.fit(X[:20], y[:20], groups[:20], propensity={.5: .5, .1: .5} if known else None)
    assert not hasattr(model, "feature_names_in_")
    assert list(model.estimators_) == [.1]
    np.testing.assert_allclose(model.predict(X[:2]), [[.3], [.3]])


def test_small_probabilities_are_neither_clipped_nor_lost_to_rounding(sample):
    p = {"C": 1e-20, "A": .5, "B": .5}
    model = learner().set_params(effect_estimator=Recorder()).fit(*sample, propensity=p)
    # The within-pair chance of treatment rounds to one. Its complement
    # is still representable, giving a very large target on this A row.
    active = model.estimators_["A"]
    assert active.targets_[30] == pytest.approx(.64 / 2e-20)
    assert active.weights_[30] == pytest.approx(4e-40, abs=0)
    for small in [1e-200, 1e-320]:
        with pytest.raises(ValueError, match="propensity"):
            learner().fit(*sample, propensity={**p, "C": small})


@pytest.mark.parametrize("kwargs, propensity, message", [
    ({}, None, "exactly one"),
    ({"propensity_estimator": DummyClassifier()}, dict.fromkeys("ABC", 1/3), "exactly one"),
    ({"cv": 1}, dict.fromkeys("ABC", 1/3), "cv"),
    ({"cv": 2.5}, dict.fromkeys("ABC", 1/3), "cv"),
    ({"cv": 5}, dict.fromkeys("ABC", 1/3), "both 0 and 1"),
    ({}, {"A": .5, "C": .5}, "labels"),
    ({}, {"A": .2, "B": .2, "C": .5, "D": .1}, "labels"),
    ({}, {"A": 0., "B": .5, "C": .5}, "positive"),
    ({}, {"A": .2, "B": .2, "C": .5}, "sum"),
    ({}, {"A": np.nan, "B": .25, "C": .5}, "finite"),
    ({"propensity_estimator": DummyClassifier(strategy="most_frequent")}, None, "positive"),
])
def test_invalid_folds_or_probabilities(sample, kwargs, propensity, message):
    with pytest.raises(ValueError, match=message):
        learner(**kwargs).fit(*sample, propensity=propensity)


def test_invalid_groups_and_estimators(sample):
    X, y, groups = sample
    p = dict.fromkeys("ABC", 1/3)
    with pytest.raises(ValueError, match="control"):
        learner().set_params(control="absent").fit(*sample, propensity=p)
    with pytest.raises(TypeError, match="regressor"):
        learner().set_params(effect_estimator=DummyClassifier()).fit(*sample, propensity=p)
    with pytest.raises(TypeError, match="sample_weight"):
        learner().set_params(effect_estimator=KNeighborsRegressor()).fit(*sample, propensity=p)
    with pytest.raises(TypeError, match="predict_proba"):
        learner().set_params(outcome_estimator=StandardScaler()).fit(*sample, propensity=p)
    with pytest.raises(TypeError, match="predict_proba"):
        learner(propensity_estimator=LinearRegression()).fit(*sample)
    y[groups == "A"] = 0
    with pytest.raises(ValueError, match="both 0 and 1"):
        learner().fit(X, y, groups, propensity=p)


@pytest.mark.parametrize("invalid", [np.nan, -0.1, 1j])
def test_invalid_classifier_predictions(sample, invalid):
    class BadOutcome(DummyClassifier):
        def predict_proba(self, X):
            return np.full((len(X), 2), invalid)

    class MissingColumn(DummyClassifier):
        def predict_proba(self, X):
            return super().predict_proba(X)[:, :-1]

    with pytest.raises(ValueError, match="Outcome predictions"):
        learner().set_params(outcome_estimator=BadOutcome()).fit(
            *sample, propensity=dict.fromkeys("ABC", 1/3)
        )
    with pytest.raises(ValueError, match="propensity"):
        learner(propensity_estimator=MissingColumn()).fit(*sample)


@pytest.mark.parametrize("role", ["outcome_estimator", "propensity_estimator", "effect_estimator"])
def test_indexed_predictions_must_follow_the_input_rows(sample, role):
    class ReorderedClassifier(DummyClassifier):
        def predict_proba(self, X):
            return pd.DataFrame(super().predict_proba(X), index=X.index[::-1])

    class ReorderedRegressor(DummyRegressor):
        def predict(self, X):
            return pd.Series(super().predict(X), index=X.index[::-1])

    X, y, groups = sample
    frame = pd.DataFrame(X)
    estimator = ReorderedRegressor() if role == "effect_estimator" else ReorderedClassifier()
    model = learner().set_params(**{role: estimator})
    p = None if role == "propensity_estimator" else dict.fromkeys("ABC", 1/3)
    with pytest.raises(ValueError, match="indices"):
        model.fit(frame, y, groups, propensity=p).predict(frame)


@pytest.mark.parametrize("value, columns", [(0., 2), (np.inf, 1), (1j, 1), (np.ma.masked, 1)])
def test_invalid_effect_predictions(sample, value, columns):
    class BadRegressor(DummyRegressor):
        def predict(self, X):
            if value is np.ma.masked:
                return np.ma.array(np.full(len(X), 1234.), mask=True)
            return np.full((len(X), columns), value)

    model = learner().set_params(effect_estimator=BadRegressor())
    model.fit(*sample, propensity=dict.fromkeys("ABC", 1/3))
    with pytest.raises(ValueError, match="Effect predictions|one finite value per row"):
        model.predict(sample[0])


def test_policy_cross_validation_and_grid_search():
    # A, B, A respectively raise the visit rate from .5 to .8. A depth-one
    # tree cannot separate all three segments in either half of the data.
    ids = np.random.default_rng(42).permutation(360) + 100
    X = pd.DataFrame({"segment": np.tile(np.repeat([0, 1, 2], 60), 2)}, index=ids)
    groups = pd.Series(np.tile(np.repeat(["C", "A", "B"], 20), 6), index=ids)
    counts = [10, 16, 4, 10, 4, 16, 10, 16, 4]
    y = pd.Series(np.concatenate([np.arange(20) < n for n in counts * 2]).astype(int), index=ids)
    p = pd.DataFrame(1/3, index=ids, columns=["B", "C", "A"])
    scorer = make_policy_scorer("gain", groups, propensity=p)
    pipe = Pipeline([("scale", StandardScaler()), ("model", learner())])
    params = {"model__treatment": groups, "model__propensity": p}
    key = "params" if "params" in signature(cross_validate).parameters else "fit_params"
    results = cross_validate(pipe, X, y, cv=KFold(2), scoring=scorer,
                             error_score="raise", **{key: params})
    np.testing.assert_allclose(results["test_score"], [.3, .3])

    depth = "model__effect_estimator__max_depth"
    search = GridSearchCV(pipe, {depth: [1, 2]}, scoring=scorer, cv=KFold(2), error_score="raise")
    search.fit(X, y, **params)
    assert search.best_params_[depth] == 2
    fitted = search.best_estimator_["model"]
    assert all(tree.tree_.max_depth == 2 for tree in fitted.estimators_.values())
    assert not hasattr(fitted, "predict_outcomes")
    assert not hasattr(fitted, "propensity_estimator_")


def test_default_control_and_nested_effect_pipeline(sample):
    X, y, groups = sample
    effect = Pipeline([("scale", StandardScaler()),
                       ("inner", Pipeline([("model", Recorder())]))])
    model = RLearner(DummyClassifier(strategy="prior"), effect, random_state=12)
    assert clone(model).get_params()["control"] == 0
    model.fit(X[:40], y[:40], (groups[:40] == "B").astype(int), propensity={0: 4/7, 1: 3/7})
    assert model.control_ == 0
    np.testing.assert_array_equal(model.treatment_labels_, [1])
    fitted = model.estimators_[1]["inner"]["model"]
    np.testing.assert_allclose(fitted.weights_, np.repeat([16/49, 9/49], [10, 30]))
    np.testing.assert_allclose(model.predict(X[40:41]), [[147/860]])
    assert not hasattr(effect["inner"]["model"], "weights_")


@pytest.fixture
def routing_enabled():
    if not hasattr(StandardScaler, "get_metadata_routing") or not hasattr(
            StandardScaler().get_metadata_routing(), "consumes"):
        pytest.skip("Pipeline metadata routing requires scikit-learn >= 1.4")
    with config_context(enable_metadata_routing=True):
        yield


def test_nested_pipeline_routes_residual_weights_to_the_regressor(sample, routing_enabled):
    inner = Pipeline([("scale", StandardScaler().set_fit_request(sample_weight=False)),
                      ("model", Recorder().set_fit_request(sample_weight=True))])
    effect = Pipeline([("inner", inner)])
    model = learner().set_params(effect_estimator=effect)
    model.fit(*sample, propensity={"A": .125, "B": .375, "C": .5})
    fitted = model.estimators_["A"]["inner"]["model"]
    np.testing.assert_allclose(fitted.weights_, np.repeat([1/25, 16/25], [30, 20]))
    np.testing.assert_allclose(model.predict(np.array([[100]])), [[12/35, 147/860]])


@pytest.mark.parametrize("request_weight", [False, "other_weight"])
def test_transformer_alone_cannot_consume_r_loss_weights(sample, routing_enabled, request_weight):
    inner = Pipeline([("scale", StandardScaler().set_fit_request(sample_weight=True)),
                      ("model", Recorder().set_fit_request(sample_weight=request_weight))])
    model = learner().set_params(effect_estimator=Pipeline([("inner", inner)]))
    with pytest.raises(TypeError, match="sample_weight"):
        model.fit(*sample, propensity={"A": .125, "B": .375, "C": .5})


@pytest.mark.parametrize("in_pipeline", [False, True])
def test_scoring_weights_cannot_replace_r_loss_weights(sample, routing_enabled, in_pipeline):
    pytest.importorskip("sklearn", minversion="1.5")
    from sklearn.linear_model import RANSACRegressor

    reg = (
        LinearRegression()
        .set_fit_request(sample_weight=False)
        .set_score_request(sample_weight=True)
    )
    effect = RANSACRegressor(estimator=reg, random_state=0)
    if in_pipeline:
        effect = Pipeline([("model", effect)])
    model = learner().set_params(effect_estimator=effect)
    with pytest.raises(TypeError, match="sample_weight"):
        model.fit(*sample, propensity=dict.fromkeys("ABC", 1/3))


def test_effect_pipeline_requires_weighted_regression(sample):
    effect = Pipeline([("scale", StandardScaler()), ("model", KNeighborsRegressor())])
    model = learner().set_params(effect_estimator=effect)
    with pytest.raises(TypeError, match="sample_weight"):
        model.fit(*sample, propensity=dict.fromkeys("ABC", 1/3))


@pytest.mark.skipif("transform_input" not in signature(Pipeline).parameters,
                    reason="Pipeline can transform metadata since scikit-learn 1.6")
def test_effect_pipeline_cannot_transform_r_loss_weights(sample, routing_enabled):
    effect = Pipeline([
        ("scale", StandardScaler().set_fit_request(sample_weight=False)),
        ("model", Recorder().set_fit_request(sample_weight=True)),
    ], transform_input=["sample_weight"])
    model = learner().set_params(effect_estimator=effect)
    with pytest.raises(TypeError, match="transform sample_weight"):
        model.fit(*sample, propensity=dict.fromkeys("ABC", 1/3))
