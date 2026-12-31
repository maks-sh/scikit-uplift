from inspect import signature

import numpy as np
import pandas as pd
import pytest
from sklearn.base import BaseEstimator, clone
from sklearn.compose import TransformedTargetRegressor
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.exceptions import NotFittedError
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.model_selection import GridSearchCV, KFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from sklift.metrics import make_policy_scorer
from sklift.models import XLearner


@pytest.fixture
def sample():
    # Segment rates for B, C, A are (.2, .6), (0, .4), (1, .2).
    X = np.tile(np.repeat([0., 1.], 5), 3)[:, None]
    groups = np.repeat(["B", "C", "A"], 10)
    y = np.concatenate([np.arange(5) < k for k in [1, 3, 0, 2, 5, 1]]).astype(int)
    return X, y, groups


def learner(**kwargs):
    return XLearner(
        DummyClassifier(strategy="prior"), DecisionTreeRegressor(random_state=12),
        control="C", **kwargs,
    )


@pytest.mark.parametrize("dtype", [int, bool])
def test_binary_default_control_and_single_row(dtype):
    X = np.zeros((8, 1))
    treatment = np.repeat(np.array([1, 0], dtype=dtype), 4)
    y = [1, 1, 1, 0, 0, 0, 0, 1]
    model = XLearner(DummyClassifier(strategy="prior"), DummyRegressor())
    assert clone(model).get_params()["control"] == 0
    model.fit(X, y, treatment, propensity={0: .75, 1: .25})
    assert model.control_ == 0
    assert model.treatment_labels_.tolist() == [1]
    assert model.treatment_labels_.dtype == treatment.dtype
    assert model.predict(X).shape == (8, 1)
    np.testing.assert_array_equal(model.predict(X[:1]), [[.5]])
    with pytest.raises(ValueError, match="control"):
        model.fit(X, y, treatment.astype(str))


def test_imputed_effects_and_pairwise_weights(sample):
    model = learner()
    allocation = {"B": .375, "C": .5, "A": .125}
    assert model.fit(*sample, propensity=allocation) is model
    np.testing.assert_array_equal(model.treatment_labels_, ["A", "B"])
    assert model.control_ == "C"
    assert not hasattr(model.outcome_estimator, "classes_")
    assert not hasattr(model.effect_estimator, "tree_")
    assert len({id(tree) for pair in model.estimators_.values() for tree in pair}) == 4

    # Outcome means (C, A, B) = (.2, .6, .4). Control targets are mu_t - y,
    # treated targets are y - mu_C. Each tree averages within the two segments.
    test = np.array([[0.], [1.]])
    a0, a1 = model.estimators_["A"]
    b0, b1 = model.estimators_["B"]
    np.testing.assert_allclose(a0.predict(test), [.6, .2])
    np.testing.assert_allclose(a1.predict(test), [.8, 0.], atol=1e-15)
    np.testing.assert_allclose(b0.predict(test), [.4, 0.], atol=1e-15)
    np.testing.assert_allclose(b1.predict(test), [0., .4], atol=1e-15)
    # A's control-row tree gets 1/5 and B's gets 3/7, regardless of group counts.
    allocation.clear()
    np.testing.assert_allclose(model.predict(test), [[.76, 1.2 / 7], [.04, 1.6 / 7]])
    assert clone(model).effect_estimator.random_state == 12
    with pytest.raises(NotFittedError):
        clone(model).predict(test)


def test_regression_imputes_both_directions_and_weights_each_pair():
    X = np.tile([[0.], [1.]], (3, 1))
    groups = np.repeat(["B", "C", "A"], 2)
    y = [-.5, 7.5, 2.5, 4.5, 10.5, -1.5]
    model = XLearner(DummyRegressor(), LinearRegression(), control="C")
    model.fit(X, y, groups, propensity={"B": .375, "C": .5, "A": .125})
    # The two imputed effects are [2, 0] and [7, -5] for A, [1, -1]
    # and [-4, 4] for B. Control rows get weights 1/5 and 3/7.
    np.testing.assert_allclose(model.predict(X[:2]), [[6, -13/7], [-4, 13/7]])


def test_in_place_target_scaling_preserves_observed_outcomes():
    X = np.tile(np.arange(6.), 3)[:, None]
    groups = np.repeat([0, 1, 2], 6)
    y = 5 + X[:, 0] + 2 * groups
    original_X, original_y = X.copy(), y.copy()
    for copy in (True, False):
        pipe = Pipeline([("scale", StandardScaler(copy=copy)), ("reg", LinearRegression())])
        outcome = TransformedTargetRegressor(regressor=pipe, transformer=StandardScaler(copy=copy))
        model = XLearner(outcome, pipe).fit(X, y, groups, propensity={0: .5, 1: .25, 2: .25})
        np.testing.assert_allclose(model.predict(X), np.tile([2., 4.], (len(X), 1)))
        np.testing.assert_array_equal(X, original_X)
        np.testing.assert_array_equal(y, original_y)


@pytest.mark.parametrize("sign", [1, -1])
def test_pairwise_average_stays_finite_at_float_limit(sample, sign):
    value = sign * np.finfo(float).max
    model = XLearner(
        DummyRegressor(),
        DummyRegressor(strategy="constant", constant=value),
        control="C"
    )
    model.fit(*sample, propensity={"C": .6, "A": .1, "B": .3})
    with np.errstate(over="raise"):
        np.testing.assert_allclose(model.predict(sample[0][:1]), value, rtol=1e-15)


def test_impute_only_across_groups_and_share_one_control_fit(sample):
    X, y, groups = sample
    frame = pd.DataFrame(X, index=np.arange(len(y))[::-1] + 100)
    fits, predictions = [], []

    class OppositeGroup(BaseEstimator):
        def fit(self, X, y):
            self.classes_ = np.array([1, 0])
            self.rate_ = y.mean()
            self.rows_ = set(X.index)
            fits.append(self.rows_)
            return self

        def predict_proba(self, X):
            assert self.rows_.isdisjoint(X.index)
            predictions.append((self.rows_, set(X.index)))
            return np.tile([self.rate_, 1 - self.rate_], (len(X), 1))

    model = learner().set_params(outcome_estimator=OppositeGroup())
    model.fit(frame, y, groups, propensity=dict.fromkeys("ABC", 1/3))
    a, b, c = [set(frame.index[groups == label]) for label in "ABC"]
    assert len(fits) == 3 and all(rows in fits for rows in [a, b, c])
    assert len(predictions) == 4
    assert all(pair in predictions for pair in [(c, a), (a, c), (b, c), (c, b)])
    np.testing.assert_allclose(model.predict(frame.iloc[[0, -1]]), [[.7, .2], [.1, .2]])


def test_row_propensity_belongs_to_prediction_rows(sample):
    X, y, groups = sample
    frame = pd.DataFrame({"segment": X[:, 0], "other": 0}, index=np.arange(len(y))[::-1])
    model = learner().fit(frame, pd.Series(y, index=frame.index), groups)
    assert model.feature_names_in_.tolist() == ["segment", "other"]
    test = pd.DataFrame({"segment": [0., 0.], "other": 0}, index=[62, 40])
    p = pd.DataFrame({"B": [.25, .5], "A": .25, "C": [.5, .25]}, index=test.index)
    np.testing.assert_allclose(model.predict(test, propensity=p),
                               [[2.2 / 3, .4 / 3], [.7, .8 / 3]])
    with pytest.raises(ValueError, match="indices"):
        model.predict(test, propensity=p.iloc[::-1])
    with pytest.raises(ValueError, match="same columns"):
        model.predict(test[["other", "segment"]], propensity=p)
    with pytest.raises(ValueError, match="indices"):
        model.fit(frame, y, pd.Series(groups))
    with pytest.raises(ValueError, match="one row"):
        learner().fit(*sample).predict(X, propensity=p)


def test_external_propensity_in_manual_cross_validation(sample):
    X, y, labels = sample
    frame = pd.DataFrame(np.tile(X, (2, 1)), index=np.arange(2 * len(y))[::-1])
    groups = pd.Series(np.tile(labels, 2), index=frame.index)
    target = pd.Series(np.tile(y, 2), index=frame.index)
    p = pd.DataFrame({"A": .25, "B": .25, "C": .5}, index=frame.index)
    p.iloc[len(y):] = [.25, .5, .25]
    for train, valid in KFold(2).split(frame):
        model = learner().fit(frame.iloc[train], target.iloc[train], groups.iloc[train])
        effects = model.predict(frame.iloc[valid], propensity=p.iloc[valid])
        expected = [2.2 / 3, .4 / 3] if valid[0] == 0 else [.7, .8 / 3]
        np.testing.assert_allclose(effects[0], expected)
        with pytest.raises(ValueError, match="Supply propensity"):
            model.predict(frame.iloc[valid])


def test_estimated_probabilities_follow_classes_and_new_features(sample):
    class AssignmentClassifier(BaseEstimator):
        def fit(self, X, y):
            self.classes_ = np.unique(y)[::-1]
            self.codes_ = y
            return self

        def predict_proba(self, X):
            # Columns correspond to B, A, C.
            return np.array([[.25, .25, .5], [.5, .25, .25]])[X[:, 0].astype(int)]

    X, y, groups = sample
    model = learner(propensity_estimator=AssignmentClassifier()).fit(X, y, groups)
    assert not hasattr(model.propensity_estimator, "classes_")
    np.testing.assert_array_equal(model.propensity_estimator_.codes_, np.repeat([2, 0, 1], 10))
    np.testing.assert_allclose(model.predict(X[[0, -1]]), [[2.2 / 3, .4 / 3], [.1, .4 / 3]])


def test_each_column_matches_an_independent_binary_x_learner():
    rng = np.random.default_rng(27)
    X, test = rng.normal(size=(140, 3)), rng.normal(size=(12, 3))
    groups = rng.permutation(np.repeat(["B", "C", "A"], [20, 80, 40]))
    y = (X[:, 0] + (groups == "A") * X[:, 1] > X[:, 2]).astype(int)
    p = {"B": 1/7, "C": 4/7, "A": 2/7}
    model = XLearner(LogisticRegression(), LinearRegression(), control="C")
    actual = model.fit(X, y, groups, propensity=p).predict(test)
    for j, label in enumerate(["A", "B"]):
        X0, y0 = X[groups == "C"], y[groups == "C"]
        X1, y1 = X[groups == label], y[groups == label]
        mu0 = LogisticRegression().fit(X0, y0)
        mu1 = LogisticRegression().fit(X1, y1)
        tau0 = LinearRegression().fit(X0, mu1.predict_proba(X0)[:, 1] - y0)
        tau1 = LinearRegression().fit(X1, y1 - mu0.predict_proba(X1)[:, 1])
        e = p[label] / (p["C"] + p[label])
        np.testing.assert_allclose(
            actual[:, j],
            e * tau0.predict(test) + (1 - e) * tau1.predict(test)
        )


@pytest.mark.parametrize("known", [True, False])
def test_segment_effects_and_binary_refit(known):
    X = np.repeat([[0.], [1.]], 30, axis=0)
    groups = np.tile(np.repeat([.5, .1, 1.5], 10), 2)
    y = np.concatenate([np.arange(10) < k for k in [5, 8, 2, 5, 2, 8]]).astype(int)
    model = XLearner(
        DecisionTreeClassifier(random_state=0), LinearRegression(), control=.5,
        propensity_estimator=None if known else DummyClassifier(strategy="prior"),
    )
    p = dict.fromkeys([.5, .1, 1.5], 1/3) if known else None
    model.fit(pd.DataFrame({"segment": X[:, 0]}), y, groups, propensity=p)
    np.testing.assert_allclose(model.predict(pd.DataFrame({"segment": [0., 1.]})),
                               [[.3, -.3], [-.3, .3]])
    model.set_params(propensity_estimator=None)
    model.fit(X[:20], y[:20], groups[:20], propensity={.5: .5, .1: .5})
    assert not hasattr(model, "feature_names_in_")
    assert model.propensity_estimator_ is None
    assert list(model.estimators_) == [.1]
    assert model.predict(X).shape == (len(y), 1)


@pytest.mark.parametrize("p, message", [
    ({"C": .5, "A": .5}, "labels"),
    ({"C": .4, "A": .2, "B": .2, "D": .2}, "labels"),
    ({"C": .5, "A": 0, "B": .5}, "positive"),
    ({"C": .25, "A": .25, "B": .25}, "sum"),
    ({"C": .5, "A": np.nan, "B": .25}, "finite"),
])
def test_invalid_probabilities(sample, p, message):
    with pytest.raises(ValueError, match=message):
        learner().fit(*sample, propensity=p)
    with pytest.raises(ValueError, match=message):
        learner().fit(*sample).predict(sample[0], propensity=p)


def test_use_one_source_of_assignment_probabilities(sample):
    X, y, _ = sample
    p = dict.fromkeys("ABC", 1/3)
    with pytest.raises(ValueError, match="propensity"):
        learner().fit(*sample).predict(X)
    with pytest.raises(ValueError, match="row probabilities"):
        learner().fit(*sample, propensity=pd.DataFrame(p, index=range(len(y))))
    with pytest.raises(ValueError, match="only one"):
        learner(propensity_estimator=DummyClassifier()).fit(*sample, propensity=p)
    for model in [learner().fit(*sample, propensity=p),
                  learner(propensity_estimator=DummyClassifier()).fit(*sample)]:
        with pytest.raises(ValueError, match="already"):
            model.predict(X, propensity=p)


def test_reject_invalid_groups_and_estimators(sample):
    X, y, groups = sample
    with pytest.raises(ValueError, match="control"):
        learner().set_params(control="absent").fit(*sample)
    with pytest.raises(TypeError, match="predict_proba"):
        learner().set_params(outcome_estimator=StandardScaler()).fit(*sample)
    with pytest.raises(TypeError, match="predict_proba"):
        learner(propensity_estimator=LinearRegression()).fit(*sample)
    for estimator in [DummyClassifier(), None]:
        with pytest.raises(TypeError, match="regressor"):
            learner().set_params(effect_estimator=estimator).fit(*sample)
    y[groups == "B"] = 0
    with pytest.raises(ValueError, match="both 0 and 1"):
        learner().fit(X, y, groups)


@pytest.mark.parametrize("invalid", [np.nan, -0.1, 1j])
def test_reject_invalid_predictions(sample, invalid):
    class BadOutcome(DummyClassifier):
        def predict_proba(self, X):
            return np.full((len(X), 2), invalid)

    with pytest.raises(ValueError, match="Outcome predictions"):
        learner().set_params(outcome_estimator=BadOutcome()).fit(*sample)
    with pytest.raises(ValueError, match="positive"):
        model = learner(
            propensity_estimator=DummyClassifier(strategy="most_frequent")
        ).fit(*sample)
        model.predict(sample[0])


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


def test_policy_cross_validation_and_grid_search():
    # A, B, A raise the visit rate by .3 in three successive segments.
    # Both halves contain each segment and each assignment.
    ids = np.random.default_rng(42).permutation(360) + 100
    X = pd.DataFrame({"segment": np.tile(np.repeat([0, 1, 2], 60), 2)}, index=ids)
    groups = pd.Series(np.tile(np.repeat(["C", "A", "B"], 20), 6), index=ids)
    counts = [10, 16, 4, 9, 3, 15, 11, 17, 5]
    y = pd.Series(np.concatenate([np.arange(20) < n for n in counts * 2]).astype(int), index=ids)
    p = dict.fromkeys("ABC", 1/3)
    scorer = make_policy_scorer("gain", groups, propensity=p)
    pipe = Pipeline([("scale", StandardScaler()), ("model", learner())])
    params = {"model__treatment": groups, "model__propensity": p}
    key = "params" if "params" in signature(cross_validate).parameters else "fit_params"
    result = cross_validate(pipe, X, y, scoring=scorer, cv=KFold(2),
                            error_score="raise", **{key: params})
    np.testing.assert_allclose(result["test_score"], [.3, .3])

    depth = "model__effect_estimator__max_depth"
    search = GridSearchCV(pipe, {depth: [1, 2]}, scoring=scorer, cv=KFold(2), error_score="raise")
    search.fit(X, y, **params)
    assert search.best_params_[depth] == 2
    pairs = search.best_estimator_["model"].estimators_
    assert all(tree.tree_.max_depth == 2 for pair in pairs.values() for tree in pair)
