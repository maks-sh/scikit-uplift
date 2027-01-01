from fractions import Fraction
from inspect import signature

import numpy as np
import pandas as pd
import pytest
from sklearn.base import BaseEstimator, clone
from sklearn.cluster import KMeans
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.exceptions import NotFittedError
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GridSearchCV, KFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor

from sklift.metrics import make_policy_scorer
from sklift.models import DRLearner


class RecordingRegressor(DummyRegressor):
    def fit(self, X, y):
        self.targets_ = y.copy()
        return super().fit(X, y)


@pytest.mark.parametrize("offset", [0, 2**52, -2**52])
def test_small_effect_on_large_baseline(offset):
    treatment = np.tile([0, 1, 1, 1], 6)
    X = np.arange(len(treatment))[:, None]
    model = DRLearner(
        DummyRegressor(strategy="constant", constant=offset),
        RecordingRegressor(), cv=3, random_state=11,
    ).fit(X, offset + treatment, treatment, propensity={0: .25, 1: .75})

    np.testing.assert_array_equal(model.estimators_[1].targets_, treatment / .75)
    np.testing.assert_allclose(model.predict(X[:1]), [[1.]])


# Each group's prediction comes from the first feature in its training rows.
class ArmRegressor(DummyRegressor):
    def fit(self, X, y):
        self.prediction_ = X[0, 0]
        return self

    def predict(self, X):
        return np.full(len(X), self.prediction_)


@pytest.mark.parametrize("sign", [-1, 1])
@pytest.mark.parametrize("control", [0, 1])
def test_dr_targets_at_float64_limit(sign, control):
    # Older sklearn versions sum targets during validation, which can overflow.
    class TargetRecorder(DummyRegressor):
        def fit(self, X, y):
            self.targets_ = y.copy()
            return self

    maximum = np.finfo(float).max
    groups = np.tile([0, 1], 4)
    X = sign * np.where(groups, maximum / 8, -maximum / 2)[:, None]
    model = DRLearner(
        ArmRegressor(), TargetRecorder(),
        control=control, random_state=0,
    )

    def fit(outcome):
        y = np.where(groups, sign * outcome, 0.)
        return model.fit(X, y, groups, propensity={0: .5, 1: .5})

    # The exact treated contrast is sign * (2 * outcome + 3 * maximum / 8).
    boundary = float.fromhex("0x1.4p+1022")
    with pytest.raises(ValueError, match="Non-finite DR targets"):
        fit(boundary)

    fitted = fit(np.nextafter(boundary, -np.inf))
    targets = fitted.estimators_[1 - control].targets_
    expected = sign * maximum
    np.testing.assert_array_equal(targets[groups == 1], expected if control == 0 else -expected)


@pytest.mark.parametrize("control", [0, 1])
@pytest.mark.parametrize("baseline, observed, outcome, p", [
    (0., 2.**54, 1., np.nextafter(1., 0.)),  # The residual loses one unit.
    (1., 2.**54, 2.**53, .5),  # Contrast rounds away the baseline before cancellation.
    (-1.e308, 1.e308, 0., .5),  # Both the contrast and the correction overflow.
    (0., 1.e308, 0., .5),  # Only the correction overflows.
])
def test_cancelling_dr_terms(control, baseline, observed, outcome, p):
    groups = np.tile([0, 1], 4)
    X = np.where(groups, observed, baseline)[:, None]
    y = np.where(groups, outcome, 0.)
    model = DRLearner(
        ArmRegressor(), RecordingRegressor(strategy="constant", constant=0),
        control=control, random_state=0,
    ).fit(X, y, groups, propensity={0: 1 - p, 1: p})
    corrected = Fraction(observed) + (Fraction(outcome) - Fraction(observed)) / Fraction(p)
    expected = float(corrected - Fraction(baseline))
    targets = model.estimators_[1 - control].targets_
    np.testing.assert_array_equal(targets[groups == 1], expected if control == 0 else -expected)


def test_large_baseline_with_row_specific_multinomial_propensities():
    index = [13, 7, 21, 20, 4, 8]
    X = pd.DataFrame({"x": np.arange(6)}, index=index)
    groups = pd.Series(["B", "C", "A"] * 2, index=index)
    offset = 2**52
    y = pd.Series(offset + np.array([1, -1, 0, 2, 1, -1]), index=index)
    p = pd.DataFrame({"B": [.6] * 3 + [.2] * 3, "C": .3, "A": [.1] * 3 + [.5] * 3}, index=index)
    model = DRLearner(
        DummyRegressor(strategy="constant", constant=offset),
        RecordingRegressor(), control="C", random_state=11,
    ).fit(X, y, groups, propensity=p)

    # The control correction enters both columns with the opposite sign.
    expected = [[0, 1/.6], [1/.3, 1/.3], [0, 0], [0, 2/.2], [-1/.3, -1/.3], [-1/.5, 0]]
    targets = np.column_stack([model.estimators_[a].targets_ for a in model.treatment_labels_])
    np.testing.assert_array_equal(targets, expected)
    np.testing.assert_allclose(model.predict(X.iloc[:1]), np.mean(expected, axis=0, keepdims=True))


@pytest.fixture
def sample():
    # Each half of each arm has the same class proportions under stratification.
    X = np.arange(60)[:, None]
    groups = np.repeat(["B", "C", "A"], [10, 30, 20])
    y = np.concatenate([np.arange(n) < k for n, k in [(10, 4), (30, 6), (20, 12)]])
    return X, y.astype(int), groups


def learner(**kwargs):
    # A fully grown tree on distinct IDs reproduces the regression targets.
    return DRLearner(
        DummyClassifier(strategy="prior"), DecisionTreeRegressor(random_state=0),
        control="C", random_state=12, **kwargs,
    )


def test_numeric_control_default_and_binary_shape(sample):
    X, y, groups = sample
    treatment = (groups == "A").astype(int)
    model = DRLearner(DummyClassifier(strategy="prior"), LinearRegression(), random_state=3)
    model.fit(X, y, treatment, propensity={0: .5, 1: .5})
    assert clone(model).get_params()["control"] == model.control_ == 0
    assert model.treatment_labels_.tolist() == [1]
    assert model.predict(X[:1]).shape == (1, 1)
    with pytest.raises(ValueError, match="control"):
        model.fit(X, y, treatment.astype(str), propensity={"0": .5, "1": .5})


@pytest.mark.parametrize("role", ["outcome", "effect", "propensity"])
@pytest.mark.parametrize("problem", ["index", "nan", "width", "length"])
def test_prediction_validation(sample, role, problem):
    X, y, groups = sample
    frame = pd.DataFrame(X, index=10 + 7 * X[:, 0])

    def invalid(values, index):
        if problem == "index":
            return pd.DataFrame(values, index=index).iloc[::-1]
        if problem == "nan":
            values[:, 0] = np.nan
            return values
        if problem == "width":
            return np.column_stack((values, values[:, 0]))
        return values[:-1]

    class InvalidClassifier(DummyClassifier):
        def predict_proba(self, X):
            return invalid(super().predict_proba(X), X.index)

    class InvalidRegressor(DummyRegressor):
        def predict(self, X):
            return invalid(np.ones((len(X), 1)), X.index)

    estimator = InvalidRegressor() if role == "effect" else InvalidClassifier(strategy="prior")
    model = learner().set_params(**{role + "_estimator": estimator})
    p = None if role == "propensity" else dict.fromkeys("ABC", 1/3)
    shape_error = {"outcome": "two columns", "effect": "one value", "propensity": "one propensity"}
    error = {"index": "indices", "nan": "finite"}.get(problem, shape_error[role])
    if role == "effect":
        model.fit(frame, y, groups, propensity=p)
        with pytest.raises(ValueError, match=error):
            model.predict(frame)
    else:
        with pytest.raises(ValueError, match=error):
            model.fit(frame, y, groups, propensity=p)


def test_observed_action_correction_and_shared_control(sample):
    X, y, groups = sample
    model = learner()
    assert model.fit(X, y, groups, propensity={"B": .25, "C": .5, "A": .25}) is model
    np.testing.assert_array_equal(model.treatment_labels_, ["A", "B"])
    assert model.control_ == "C"
    assert not hasattr(model.outcome_estimator, "classes_")
    assert not hasattr(model.effect_estimator, "tree_")
    assert model.estimators_["A"] is not model.estimators_["B"]

    # Fold means (C, A, B) = (.2, .6, .4). For y=1 with C, C becomes 1.8.
    # With A, only A changes, to 2.2. With B, only B changes, to 2.8.
    np.testing.assert_allclose(model.predict(X[[10, 40, 0]]), [[-1.2, -1.4], [2., .2], [.4, 2.6]])
    # Compute each contrast directly for all rows, including non-responders.
    correction = (groups == "C") * (y - .2) / .5
    expected = [.4 + (groups == "A") * (y - .6) / .25 - correction,
                .2 + (groups == "B") * (y - .4) / .25 - correction]
    np.testing.assert_allclose(model.predict(X), np.column_stack(expected), atol=1e-14)
    with pytest.raises(NotFittedError):
        clone(model).predict(X)


def test_row_probabilities_follow_ids_and_action_labels(sample):
    X, y, groups = sample
    frame = pd.DataFrame({"id": X[:, 0], "segment": X[:, 0] % 3}, index=np.arange(len(X))[::-1])
    p = pd.DataFrame({"B": .25, "A": .25, "C": .5}, index=frame.index)
    p.iloc[0] = [.375, .125, .5]
    model = learner().fit(frame, y, groups, propensity=p)
    # Both rows are successes with B. Only the first has probability .375.
    np.testing.assert_allclose(model.predict(frame.iloc[:2]), [[.4, 1.8], [.4, 2.6]])
    assert model.feature_names_in_.tolist() == ["id", "segment"]
    with pytest.raises(ValueError, match="same columns"):
        model.predict(frame[["segment", "id"]])
    with pytest.raises(ValueError, match="indices"):
        model.fit(frame, y, groups, propensity=p.iloc[::-1])

    # A needs support even on the row assigned to B.
    p.iloc[0] = [.5, 0., .5]
    with pytest.raises(ValueError, match="positive"):
        model.fit(frame, y, groups, propensity=p)


def test_cross_fit_excludes_every_held_out_id_and_aligns_reversed_classes(sample):
    X, y, groups = sample
    frame = pd.DataFrame(X, index=101 + 7 * X[:, 0])
    calls = []

    class SpyClassifier(BaseEstimator):
        def fit(self, X, y):
            self.seen_ = set(X.index)
            labels, counts = np.unique(y, return_counts=True)
            self.classes_ = labels[::-1]
            self.proba_ = counts[::-1] / len(y)
            return self

        def predict_proba(self, X):
            assert self.seen_.isdisjoint(X.index)
            calls.append((self.seen_, set(X.index)))
            return np.tile(self.proba_, (len(X), 1))

    model = learner(
        propensity_estimator=SpyClassifier()
    ).set_params(outcome_estimator=SpyClassifier())
    model.fit(frame, y, groups)
    assert not hasattr(model.propensity_estimator, "seen_")
    # Each ID needs three outcome predictions and one assignment prediction.
    for sample_id in frame.index:
        fits = [train for train, valid in calls if sample_id in valid]
        assert sorted(map(len, fits)) == [5, 10, 15, 30]
    known = learner().fit(frame, y, groups, propensity={"B": 1/6, "C": .5, "A": 1/3})
    np.testing.assert_allclose(model.predict(frame), known.predict(frame))

    first = calls.copy()
    calls.clear()
    clone(model).fit(frame, y, groups)
    assert calls == first


@pytest.mark.parametrize("known", [True, False])
def test_segment_effects_and_binary_refit(known):
    # In the two segments the rates for (control, A, B) are (.5, .8, .2)
    # and (.5, .2, .8). Each action is equally frequent in each segment.
    X = np.repeat([[0.], [1.]], 30, axis=0)
    y = np.concatenate([np.arange(10) < k for k in [5, 8, 2, 5, 2, 8]]).astype(int)
    groups = np.tile(np.repeat([.5, .1, 1.5], 10), 2)
    model = DRLearner(
        DummyClassifier(strategy="prior"), LinearRegression(), control=.5,
        propensity_estimator=None if known else DummyClassifier(strategy="prior"), random_state=15,
    )
    model.fit(X, y, groups, propensity=dict.fromkeys([.5, .1, 1.5], 1/3) if known else None)
    np.testing.assert_allclose(model.predict(X[[0, -1]]), [[.3, -.3], [-.3, .3]])
    model.fit(X[:20], y[:20], groups[:20], propensity={.5: .5, .1: .5} if known else None)
    assert model.treatment_labels_.tolist() == [.1]
    assert model.predict(X).shape == (len(y), 1)


@pytest.mark.parametrize("known", [True, False])
def test_small_positive_propensity_is_not_clipped(sample, known):
    X, y, groups = sample

    def fit(probability):
        class RareArmClassifier(BaseEstimator):
            def fit(self, X, y):
                self.classes_ = np.unique(y)
                return self

            def predict_proba(self, X):
                return np.tile([.5, probability, .5 - probability], (len(X), 1))

        if known:
            p = {"A": probability, "B": .5 - probability, "C": .5}
            return learner().fit(X, y, groups, propensity=p)
        return learner(propensity_estimator=RareArmClassifier()).fit(X, y, groups)

    assert fit(1e-6).predict(X[[40]])[0, 0] == pytest.approx(.4 + .4 / 1e-6)
    with pytest.raises(ValueError, match="propensity"):
        fit(1e-320)


def test_missing_group_or_class(sample):
    X, y, groups = sample
    p = {"B": .25, "C": .5, "A": .25}
    with pytest.raises(ValueError, match="control"):
        learner().set_params(control="absent").fit(X, y, groups, propensity=p)
    with pytest.raises(ValueError, match="propensity"):
        learner().fit(X[10:], y[10:], groups[10:], propensity=p)
    y[groups == "A"] = 1
    with pytest.raises(ValueError, match="0 and 1"):
        learner().fit(X, y, groups, propensity=p)


@pytest.mark.parametrize("kwargs, propensity, error", [
    ({}, None, "exactly one"),
    ({"propensity_estimator": DummyClassifier()}, dict.fromkeys("ABC", 1/3), "exactly one"),
    ({"cv": 1}, dict.fromkeys("ABC", 1/3), "cv"),
    ({"cv": 2.5}, dict.fromkeys("ABC", 1/3), "cv"),
    ({"cv": 5}, dict.fromkeys("ABC", 1/3), "cv"),
    ({}, {"A": .5, "C": .5}, "propensity"),
    ({}, {"A": 0., "B": .5, "C": .5}, "positive"),
    ({}, {"A": .2, "B": .2, "C": .5}, "sum"),
    ({}, {"A": np.nan, "B": .25, "C": .5}, "finite"),
    ({"propensity_estimator": DummyClassifier(strategy="most_frequent")}, None, "propensity"),
])
def test_bad_dr_inputs(sample, kwargs, propensity, error):
    with pytest.raises(ValueError, match=error):
        learner(**kwargs).fit(*sample, propensity=propensity)


def test_regression_corrects_the_shared_control_with_held_out_means():
    X = np.arange(6)[:, None]
    groups = np.repeat(["B", "C", "A"], 2)
    y = [-2.5, -2.5, 3., 7., 11., 11.]
    model = learner().set_params(outcome_estimator=DummyRegressor())
    model.fit(X, y, groups, propensity={"A": .25, "B": .25, "C": .5})
    # Each control row uses the other control's outcome as its prediction.
    # The corrected control means are 7 + (3 - 7)/.5 = -1 and 3 + (7 - 3)/.5 = 11.
    np.testing.assert_allclose(model.predict(X[2:4]), [[12, -1.5], [0, -13.5]])


def test_estimators_must_support_their_roles(sample):
    for estimator in (DummyClassifier(), KMeans(n_clusters=3)):
        with pytest.raises(TypeError, match="regressor"):
            model = learner().set_params(effect_estimator=estimator)
            model.fit(*sample, propensity=dict.fromkeys("ABC", 1/3))
    with pytest.raises(TypeError, match="predict_proba"):
        learner(propensity_estimator=DummyRegressor()).fit(*sample)
    with pytest.raises(TypeError, match="predict_proba"):
        learner().set_params(outcome_estimator=KMeans(n_clusters=3)).fit(
            *sample, propensity=dict.fromkeys("ABC", 1/3))


def test_outcome_probabilities_must_be_in_range(sample):
    class InvalidClassifier(DummyClassifier):
        def predict_proba(self, X):
            return np.tile([-.1, 1.1], (len(X), 1))

    model = learner().set_params(outcome_estimator=InvalidClassifier())
    with pytest.raises(ValueError, match="Outcome predictions"):
        model.fit(*sample, propensity=dict.fromkeys("ABC", 1/3))


def test_policy_scorer_and_grid_search_on_outer_folds():
    # Each half contains three segments. A, B, A respectively raise the
    # visit rate from .5 to .8. A depth-one tree cannot separate all three.
    ids = np.random.default_rng(42).permutation(360) + 100
    X = pd.DataFrame({"segment": np.tile(np.repeat([0, 1, 2], 60), 2)}, index=ids)
    groups = pd.Series(np.tile(np.repeat(["C", "A", "B"], 20), 6), index=ids)
    counts = [10, 16, 4, 10, 4, 16, 10, 16, 4]
    y = pd.Series(np.concatenate([np.arange(20) < n for n in counts * 2]).astype(int), index=ids)
    p = pd.DataFrame(1 / 3, index=ids, columns=["B", "C", "A"])
    scorer = make_policy_scorer("gain", groups, propensity=p)
    pipe = Pipeline([("scale", StandardScaler()), ("model", learner())])
    params = {"model__treatment": groups, "model__propensity": p}
    key = "params" if "params" in signature(cross_validate).parameters else "fit_params"
    results = cross_validate(clone(pipe), X, y, cv=KFold(2), scoring=scorer,
                             error_score="raise", **{key: params})
    np.testing.assert_allclose(results["test_score"], [.3, .3])

    depth = "model__effect_estimator__max_depth"
    search = GridSearchCV(pipe, {depth: [1, 2]}, scoring=scorer, cv=KFold(2), error_score="raise")
    search.fit(X, y, **params)
    assert search.best_params_[depth] == 2
    fitted = search.best_estimator_["model"]
    assert all(tree.tree_.max_depth == 2 for tree in fitted.estimators_.values())
    assert not hasattr(fitted, "predict_outcomes")
    assert not hasattr(fitted, "outcome_labels_")
