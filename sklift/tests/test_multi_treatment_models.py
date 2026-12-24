import numpy as np
import pandas as pd
import pytest
from sklearn.base import BaseEstimator, clone
from sklearn.exceptions import NotFittedError
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from sklift.models import SLearner, TLearner, SoloModel, TwoModels


LEARNERS = [TLearner, SLearner]


@pytest.mark.parametrize("learner", LEARNERS)
@pytest.mark.parametrize("dtype", [int, bool])
def test_default_control_and_binary_prediction(learner, dtype):
    X = np.zeros((8, 1))
    treatment = np.repeat(np.array([1, 0], dtype=dtype), 4)
    y = [1, 1, 1, 0, 0, 0, 0, 1]
    model = learner(DecisionTreeClassifier(random_state=0)).fit(X, y, treatment)
    assert clone(model).get_params()["control"] == 0
    assert model.control_ == 0
    assert model.treatment_labels_.tolist() == [1]
    assert model.outcome_labels_.tolist() == [0, 1]
    assert model.outcome_labels_.dtype == treatment.dtype
    np.testing.assert_array_equal(model.predict_outcomes(X[:1]), [[.25, .75]])
    np.testing.assert_array_equal(model.predict(X[:1]), [[.5]])


@pytest.mark.parametrize("learner", LEARNERS)
def test_default_control_requires_numeric_zero(learner):
    X = np.zeros((4, 1))
    with pytest.raises(ValueError, match="control"):
        learner(LogisticRegression()).fit(X, [0, 1, 0, 1], ["1", "1", "0", "0"])


@pytest.mark.parametrize("learner", LEARNERS)
@pytest.mark.parametrize("order", [[2, 0, 1], [1, 2, 0], [0, 1, 2]])
def test_hillstrom_control_and_column_order(learner, order):
    # Synthetic visit counts with Hillstrom's labels. Control comes second
    # alphabetically and need not appear first in the training rows.
    groups = np.array(["No E-Mail", "Mens E-Mail", "Womens E-Mail"])
    visits = np.array([2, 3, 1])
    treatment = np.repeat(groups[order], 4)
    y = (np.tile(np.arange(4), 3) < np.repeat(visits[order], 4)).astype(int)
    model = learner(DecisionTreeClassifier(random_state=0), control="No E-Mail")
    assert model.fit(np.zeros((12, 1)), y, treatment) is model
    assert model.control_ == "No E-Mail"
    np.testing.assert_array_equal(model.outcome_labels_, groups)
    np.testing.assert_array_equal(model.treatment_labels_, groups[1:])
    test = np.zeros((1, 1))
    np.testing.assert_allclose(model.predict_outcomes(test), [[.50, .75, .25]])
    np.testing.assert_allclose(model.predict(test), [[.25, -.25]])


@pytest.mark.parametrize("learner", LEARNERS)
@pytest.mark.parametrize("groups", [
    ["a\0", "a", "b"],
    ["a", "a\0", "b"],
    [0, np.float64(1.1), np.float32(1.1)],
    [np.int64(-1), np.uint64(2**63), np.uint64(2**63 + 2)],
])
def test_distinct_labels_keep_disjoint_groups(learner, groups):
    X = np.zeros((12, 1))
    y = [0, 0, 0, 1, 1, 1, 0, 1, 1, 0, 0, 1]
    model = learner(DecisionTreeClassifier(random_state=0), control=groups[0])
    model.fit(X, y, groups * 4)
    assert len(set(model.outcome_labels_)) == 3
    np.testing.assert_allclose(model.predict_outcomes(X[:1]), [[.25, .5, .75]])


@pytest.mark.parametrize("learner", LEARNERS)
@pytest.mark.parametrize("control_offset", [0, 1])
def test_integer_labels_beyond_float_precision(learner, control_offset):
    # The float belongs to the first group only, even if labels fit into int64.
    n = 2**53
    groups = np.array([n, n + 1, float(n)] * 4, dtype=object)
    X = np.zeros((12, 1))
    y = [0, 1, 1, 0, 1, 0, 0, 1, 0, 0, 0, 0]
    model = learner(DecisionTreeClassifier(random_state=0), control=n + control_offset)
    model.fit(X, y, groups)
    expected = [n, n + 1] if control_offset == 0 else [n + 1, n]
    assert model.outcome_labels_.tolist() == expected
    rates = [.125, .75] if control_offset == 0 else [.75, .125]
    np.testing.assert_allclose(model.predict_outcomes(X[:1]), [rates])
    np.testing.assert_allclose(model.predict(X[:1]), [[rates[1] - rates[0]]])


@pytest.fixture
def sample():
    X = np.random.RandomState(27).normal(size=(12, 2))
    y = np.array([0, 0, 1, 0, 1, 0, 1, 0, 1, 1, 1, 0])
    return X, y, np.repeat(["B", "none", "A"], 4)


@pytest.mark.parametrize("learner", LEARNERS)
def test_probability_rows_follow_original_feature_index(sample, learner):
    X, y, treatment = sample
    frame = pd.DataFrame(X, index=101 + 3 * np.arange(len(X)))

    class IndexedClassifier(LogisticRegression):
        def predict_proba(self, X):
            return pd.DataFrame(super().predict_proba(X), index=frame.index).iloc[::-1]

    model = learner(IndexedClassifier(), control="none").fit(frame, y, treatment)
    with pytest.raises(ValueError, match="indices"):
        model.predict_outcomes(frame)


def test_positive_outcome_in_first_probability_column(sample):
    class ReversedClassifier(BaseEstimator):
        def fit(self, X, y):
            self.classes_ = np.array([1, 0])
            self.rate_ = y.mean()
            return self

        def predict_proba(self, X):
            return np.tile([self.rate_, 1 - self.rate_], (len(X), 1))

    X, y, treatment = sample
    model = TLearner(ReversedClassifier(), control="none").fit(X, y, treatment)
    np.testing.assert_allclose(model.predict_outcomes(X[:1]), [[.50, .75, .25]])
    model.estimators_["A"].classes_ = np.array([0, 2])
    with pytest.raises(ValueError, match="classes_"):
        model.predict(X)


def test_t_learner_matches_two_models_with_shared_control(sample):
    X, y, treatment = sample
    model = TLearner(LogisticRegression(), control="none").fit(X, y, treatment)
    assert set(model.estimators_) == {"A", "B", "none"}
    assert len({id(m) for m in model.estimators_.values()}) == 3
    test = X[:3] + .1
    for i, label in enumerate(["A", "B"]):
        keep = np.isin(treatment, ["none", label])
        pair = TwoModels(LogisticRegression(), LogisticRegression(), method="vanilla")
        pair.fit(X[keep], y[keep], (treatment[keep] == label).astype(int))
        np.testing.assert_allclose(model.predict(test)[:, i], pair.predict(test))


@pytest.mark.parametrize("method", ["dummy", "treatment_interaction"])
def test_s_learner_matches_explicit_design(sample, method):
    X, y, treatment = sample
    model = SLearner(LogisticRegression(), control="none", method=method)
    model.fit(X, y, treatment)

    def design(features, group):
        a, b = group == "A", group == "B"
        if method == "dummy":
            return np.column_stack((features, a, b))
        return np.column_stack((features, features * a[:, None], features * b[:, None], a, b))

    reference = LogisticRegression().fit(design(X, treatment), y)
    np.testing.assert_allclose(model.estimator_.coef_, reference.coef_)
    test = X[:3] + .1
    expected = np.column_stack([
        reference.predict_proba(design(test, np.repeat(label, len(test))))[:, 1]
        for label in ["none", "A", "B"]
    ])
    np.testing.assert_allclose(model.predict_outcomes(test), expected)
    np.testing.assert_allclose(model.predict(test), expected[:, 1:] - expected[:, :1])


@pytest.mark.parametrize("options", [{}, {"method": "dummy"}, {"method": "treatment_interaction"}])
def test_binary_s_learner_matches_solo_model(options):
    rng = np.random.RandomState(27)
    X, test = rng.normal(size=(80, 3)), rng.normal(size=(20, 3))
    treatment = rng.randint(2, size=len(X))
    y = (X[:, 0] + treatment * X[:, 1] > 0).astype(int)
    tree = DecisionTreeClassifier(max_features=1, max_depth=4, random_state=42)
    solo = SoloModel(clone(tree), **options).fit(X, y, treatment)
    model = SLearner(tree, control="none", **options)
    model.fit(X, y, np.where(treatment, "A", "none"))
    assert model.method_ == options.get("method", "dummy")

    np.testing.assert_array_equal(model.predict(test), solo.predict(test)[:, None])
    levels = np.column_stack((solo.ctrl_preds_, solo.trmnt_preds_))
    np.testing.assert_array_equal(model.predict_outcomes(test), levels)


@pytest.mark.parametrize("learner, depth", [(TLearner, 2), (SLearner, 4)])
def test_grid_search_on_known_uplift(learner, depth):
    # Both folds contain the same three customer segments under each action.
    X = np.tile(np.arange(3), 6)[:, None]
    treatment = np.tile(np.repeat(["none", "A", "B"], 3), 2)
    y = np.tile([0, 1, 0, 1, 1, 0, 1, 0, 1], 2)  # No contact, A, then B
    effects = np.array([[1, 1], [0, -1], [0, 1]])

    def score(estimator, features, target):
        return -np.mean((estimator.predict(features) - effects[features[:, 0]]) ** 2)

    options = {"method": "dummy"} if learner is SLearner else {}
    model = learner(DecisionTreeClassifier(random_state=42), control="none", **options)
    pipe = Pipeline([("scale", StandardScaler()), ("model", model)])
    param = "model__estimator__max_depth"
    search = GridSearchCV(pipe, {param: [1, depth]}, cv=2, scoring=score, error_score="raise")
    search.fit(X, y, model__treatment=treatment)
    assert search.best_score_ == 0
    assert search.best_params_[param] == depth
    fitted = search.best_estimator_.named_steps["model"]
    trees = fitted.estimators_.values() if learner is TLearner else [fitted.estimator_]
    assert max(tree.tree_.max_depth for tree in trees) == depth
    np.testing.assert_allclose(search.predict(np.arange(3)[:, None]), effects)


@pytest.mark.parametrize("learner", LEARNERS)
def test_pandas_indices_clone_and_binary_refit(sample, learner):
    X, y, treatment = sample
    frame = pd.DataFrame(X, columns=["x", "z"], index=np.arange(len(X))[::-1])
    target = pd.Series(y, index=frame.index, dtype="Int64")
    groups = pd.Series(treatment, index=frame.index, dtype="category")
    model = learner(LogisticRegression(max_iter=200), control="none").fit(frame, target, groups)
    assert model.feature_names_in_.tolist() == ["x", "z"]
    assert model.n_features_in_ == 2
    assert not hasattr(model.estimator, "classes_")
    copy = clone(model)
    assert copy.control == "none" and copy.estimator.max_iter == 200
    with pytest.raises(NotFittedError):
        copy.predict_outcomes(frame)
    with pytest.raises(ValueError, match="same columns"):
        model.predict(frame[["z", "x"]])
    with pytest.raises(ValueError, match="indices"):
        model.fit(frame, target.iloc[::-1], groups)
    with pytest.raises(ValueError, match="indices"):
        model.fit(X, target, groups.iloc[::-1])
    model.set_params(control=-1).fit(X[:8], y[:8], [-1] * 4 + [2**63 + 1] * 4)
    assert not hasattr(model, "feature_names_in_")
    assert model.outcome_labels_.tolist() == [-1, 2**63 + 1]
    assert model.predict_outcomes(X[8:]).shape == (4, 2)
    assert model.predict(X[8:]).shape == (4, 1)


@pytest.mark.parametrize("labels, message", [
    (["absent"] * 12, "control"),
    (["none"] * 12, "besides control"),
    (["none"] * 11 + [0], "strings or numbers"),
    (["none"] * 11 + [pd.NA], "missing"),
    ([1.] * 11 + [np.inf], "finite"),
    (np.ones((12, 1)), "one-dimensional"),
    (["none", "active"], "inconsistent"),
])
def test_invalid_treatment(sample, labels, message):
    X, y, _ = sample
    with pytest.raises(ValueError, match=message):
        TLearner(LogisticRegression(), control="none").fit(X, y, labels)


def test_invalid_training_data(sample):
    X, y, treatment = sample
    model = TLearner(LogisticRegression(), control="none")
    with pytest.raises(ValueError, match="0 and 1"):
        model.fit(X, y + 1, treatment)
    with pytest.raises(ValueError, match="Group"):
        model.fit(X, [1, 0] * 4 + [1] * 4, treatment)
    with pytest.raises(ValueError, match="two-dimensional"):
        model.fit(X[:, 0], y, treatment)
    with pytest.raises(TypeError, match="predict_proba"):
        model.set_params(estimator=LinearRegression()).fit(X, y, treatment)


def test_s_learner_requires_encoded_features_and_valid_method(sample):
    X, y, treatment = sample
    model = SLearner(LogisticRegression(), control="none")
    with pytest.raises(ValueError, match="numeric"):
        model.fit(X.astype(str), y, treatment)
    with pytest.raises(ValueError, match="finite"):
        model.fit(np.full_like(X, np.nan), y, treatment)
    with pytest.raises(ValueError, match="method"):
        model.set_params(method="unknown").fit(X, y, treatment)
