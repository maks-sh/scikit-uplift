import numpy as np
import pandas as pd
import pytest
from sklearn import config_context
from sklearn.base import BaseEstimator, clone
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.exceptions import NotFittedError
from sklearn.linear_model import LinearRegression, LogisticRegression, Ridge
from sklearn.model_selection import GridSearchCV, cross_validate
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from sklift.models import DRLearner, RLearner, SLearner, TLearner, XLearner, SoloModel, TwoModels


LEARNERS = [TLearner, SLearner]


@pytest.mark.parametrize("indexed", [False, True])
def test_s_inplace_target_transform_preserves_outcomes(indexed):
    X = np.zeros((8, 1))
    y = np.arange(1., 9.)
    treatment = np.arange(8) % 2
    if indexed:
        X = pd.DataFrame(X, index=np.arange(8)[::-1])
        y = pd.Series(y, index=X.index)
    original = y.copy()
    reg = TransformedTargetRegressor(transformer=StandardScaler(copy=False))
    pipe = make_pipeline(StandardScaler(), SLearner(reg))
    pipe.fit(X, y, slearner__treatment=treatment)

    np.testing.assert_array_equal(y, original)
    np.testing.assert_allclose(pipe.predict(X), np.ones((8, 1)))
    # A second model trained on the same outcomes must still predict in the original units.
    other = TLearner(LinearRegression()).fit(X, y, treatment)
    np.testing.assert_allclose(other.predict(X), pipe.predict(X))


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


@pytest.mark.parametrize("learner", LEARNERS)
def test_regression_rows_follow_original_feature_index(sample, learner):
    X, y, treatment = sample
    frame = pd.DataFrame(X, index=101 + 3 * np.arange(len(X)))

    class IndexedRegressor(Ridge):
        def predict(self, X):
            return pd.Series(super().predict(X), index=frame.index).iloc[::-1]

    model = learner(IndexedRegressor(), control="none").fit(frame, y, treatment)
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


@pytest.mark.parametrize("order", ["C", "F"])
def test_s_interactions_preserve_array_order(sample, order):
    class CheckLayout(Ridge):
        def fit(self, X, y):
            assert X.flags[order + "_CONTIGUOUS"]
            return super().fit(X, y)

        def predict(self, X):
            assert X.flags[order + "_CONTIGUOUS"]
            return super().predict(X)

    X, y, treatment = sample
    # A row slice of a column-major array has neither contiguity flag set.
    X = np.vstack((X, X)).copy(order=order)[:len(X)]
    model = SLearner(CheckLayout(), control="none", method="treatment_interaction")
    model.fit(X, y, treatment)
    reference = SLearner(Ridge(), control="none", method="treatment_interaction")
    reference.fit(X.copy(order="C"), y, treatment)
    np.testing.assert_allclose(model.predict(X), reference.predict(X))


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
def test_exact_row_and_feature_ids(learner):
    n = 2**24
    X = pd.DataFrame([[0], [1]], index=[n + 1, "b"], columns=[n + 1])
    treatment = pd.Series([0, 1], index=[np.float32(n), "b"])
    model = learner(LinearRegression())
    with pytest.raises(ValueError, match="indices"):
        model.fit(X, [0, 1], treatment)

    model.fit(X, [0, 1], treatment.to_numpy())
    with pytest.raises(ValueError, match="same columns"):
        model.predict(X.set_axis(pd.Index([np.float32(n)], dtype=object), axis=1))
    with pytest.raises(ValueError, match="same columns"):
        model.predict(X.to_numpy())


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


@pytest.mark.parametrize("dtype", [bool, np.int8, np.int64, np.uint64])
def test_binary_outcome_is_a_private_integer_vector(sample, dtype):
    class WritesLabels(DecisionTreeClassifier):
        def fit(self, X, y):
            self.labels_ = y.copy()
            super().fit(X, y)
            y[:] = 0
            return self

    X, y, treatment = sample
    labels = y.astype(dtype)[::-1]
    labels.flags.writeable = False
    model = SLearner(WritesLabels(random_state=0), control="none")
    model.fit(X, labels, treatment)
    assert model.estimator_.labels_.dtype == np.dtype(int)
    np.testing.assert_array_equal(model.estimator_.labels_, y[::-1])
    np.testing.assert_array_equal(labels, y[::-1])


@pytest.mark.parametrize("dtype, value", [
    (np.int64, np.iinfo(np.int64).min),
    (np.uint64, np.iinfo(np.uint64).max),
    (float, 0.5),
])
def test_binary_outcome_rejects_other_values_before_cast(sample, dtype, value):
    X, y, treatment = sample
    labels = y.astype(dtype)
    labels[0] = value
    model = TLearner(DecisionTreeClassifier(), control="none")
    with pytest.raises(ValueError, match="y must contain both 0 and 1"):
        model.fit(X, labels, treatment)


def test_binary_outcome_keeps_masks_and_error_order(sample):
    X, y, treatment = sample
    model = SLearner(DecisionTreeClassifier(), control="none")
    with pytest.raises(ValueError, match="masked labels"):
        model.fit(X, np.ma.array(y, mask=y == 1), treatment)
    with pytest.raises(ValueError, match="inconsistent"):
        model.fit(X, np.zeros(len(y), dtype=bool), treatment[:-1])
    with pytest.raises(ValueError, match="y must contain both 0 and 1"):
        model.fit(X, np.ones(len(y), dtype=bool), treatment)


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
        model.set_params(estimator=LinearSVC()).fit(X, y, treatment)


def test_s_learner_requires_encoded_features_and_valid_method(sample):
    X, y, treatment = sample
    model = SLearner(LogisticRegression(), control="none")
    with pytest.raises(ValueError, match="numeric"):
        model.fit(X.astype(str), y, treatment)
    with pytest.raises(ValueError, match="finite"):
        model.fit(np.full_like(X, np.nan), y, treatment)
    with pytest.raises(ValueError, match="method"):
        model.set_params(method="unknown").fit(X, y, treatment)


@pytest.mark.parametrize("method", ["dummy", "treatment_interaction"])
def test_s_regression_matches_weighted_solo(sample, method):
    X, _, treatment = sample
    X = pd.DataFrame(X[:8], columns=["x", "z"], index=np.arange(8)[::-1])
    y = 3 * X["x"] + X["z"] ** 2
    assigned = pd.Series(treatment[:8] == "B", index=X.index).astype(int)
    weights = pd.Series(np.arange(1, 9), index=X.index)
    legacy = SoloModel(Ridge(), method=method).fit(
        X, y, assigned, estimator_fit_params={"sample_weight": weights})
    model = SLearner(Ridge(), method=method).fit(X, y, assigned, sample_weight=weights)
    test = X.iloc[:3] + .1
    np.testing.assert_allclose(model.predict(test)[:, 0], legacy.predict(test))
    expected = np.column_stack((legacy.ctrl_preds_, legacy.trmnt_preds_))
    np.testing.assert_allclose(model.predict_outcomes(test), expected)
    np.testing.assert_array_equal(
        model.estimator_.feature_names_in_,
        legacy.estimator.feature_names_in_
    )


def test_s_preserves_categorical_frame_and_fit_options():
    class NamedRidge(Ridge):
        def fit(self, X, y, *, sample_weight=None, feature_names=None):
            self.names_ = feature_names
            return super().fit(X, y, sample_weight=sample_weight)

    X = pd.DataFrame({"city": pd.Categorical(["A", "B"] * 4)}, index=np.arange(8)[::-1])
    original = X.copy()
    encoder = ColumnTransformer([("city", OneHotEncoder(), ["city"])], remainder="passthrough")
    pipeline = Pipeline([("encode", encoder), ("reg", NamedRidge())])
    params = {"reg__feature_names": ["city"]}
    model = SLearner(pipeline, control="0").fit(
        X, [0] * 4 + [1] * 4, ["0"] * 4 + ["1"] * 4,
        sample_weight=np.ones(8), estimator_fit_params=params)
    assert model.estimator_["reg"].names_ == ["city"]
    assert params == {"reg__feature_names": ["city"]}
    np.testing.assert_allclose(model.predict(X), 2 / 3)
    pd.testing.assert_frame_equal(X, original)


def test_s_named_interaction_order_and_collisions(sample):
    X, y, treatment = sample
    frame = pd.DataFrame(X, columns=["x", "z"])
    model = SLearner(Ridge(), method="treatment_interaction", control="none")
    model.fit(frame, y, treatment)
    assert model.estimator_.feature_names_in_.tolist() == [
        "x", "z", "x_treatment_0_interaction", "z_treatment_0_interaction",
        "x_treatment_1_interaction", "z_treatment_1_interaction", "treatment_0", "treatment_1"]
    reference = clone(model).fit(X, y, treatment)
    np.testing.assert_allclose(model.predict(frame), reference.predict(X))
    for column in ("treatment_0", "x_treatment_1_interaction"):
        with pytest.raises(ValueError, match="overlap"):
            model.fit(frame.assign(**{column: 0}), y, treatment)
    with pytest.raises(ValueError, match="numeric"):
        model.fit(frame.astype("category"), y, treatment)


@pytest.mark.parametrize(
    "columns", [[0., 1.], ["first", 2], pd.MultiIndex.from_tuples([("a", 1), ("b", 2)])]
)
def test_s_non_string_feature_names(sample, columns):
    X, y, t = sample
    frame = pd.DataFrame(X, columns=columns)
    model = SLearner(LogisticRegression(), control="none").fit(frame, y, t)
    assert model.estimator_.feature_names_in_.tolist() == [
        *map(str, columns), "treatment_0", "treatment_1"
    ]
    assert model.predict(frame.iloc[:1]).shape == (1, 2)
    assert frame.columns.equals(pd.Index(columns))
    with pytest.raises(ValueError, match="overlap"):
        model.fit(pd.DataFrame(X, columns=[1, "1"]), y, t)


def test_s_fit_options_and_weights(sample):
    X, y, t = sample
    model = SLearner(LogisticRegression(), control="none")
    with pytest.raises(TypeError, match="dict"):
        model.fit(X, y, t, estimator_fit_params=[1])
    for name in ("sample_weight", "step__sample_weight"):
        with pytest.raises(ValueError, match="sample_weight"):
            model.fit(X, y, t, estimator_fit_params={name: np.ones(12)})
    with pytest.raises(ValueError, match="0 and 1"):
        model.fit(X, y, t, sample_weight=y)
    with pytest.raises(TypeError, match="sample_weight"):
        model.set_params(estimator=KNeighborsRegressor()).fit(X, y, t, sample_weight=np.ones(12))


@pytest.mark.parametrize("learner", LEARNERS)
def test_outcome_validation(sample, learner):
    X, y, t = sample
    model = learner(Ridge(), control="none")
    with pytest.raises(ValueError, match="indices"):
        model.fit(X, pd.Series(y), t, sample_weight=pd.Series(y)[::-1])
    for weights in (y[:-1], y[:, None], -y, y * np.nan, (t != "A").astype(int)):
        with pytest.raises(ValueError, match="sample_weight|inconsistent"):
            model.fit(X, y, t, sample_weight=weights)
    for outcome in (y.astype(str), y[:, None], y * np.nan):
        with pytest.raises(ValueError, match="y must"):
            model.fit(X, outcome, t)
    with pytest.raises(TypeError, match="predict_proba"):
        model.set_params(estimator=LinearSVC()).fit(X, y, t)


@pytest.mark.parametrize("learner", LEARNERS)
def test_logistic_regression_consumes_weights_with_routing(learner):
    pytest.importorskip("sklearn", minversion="1.4")
    X = np.zeros((16, 1))
    y = np.tile([0, 0, 1, 1], 4)
    treatment = np.tile([0, 1, 0, 1], 4)
    weights = np.tile([1, 3, 3, 1], 4)
    rows = np.repeat(np.arange(len(X)), weights)

    with config_context(enable_metadata_routing=True):
        clf = LogisticRegression().set_fit_request(sample_weight=True)
        scale = StandardScaler().set_fit_request(sample_weight=True)
        pipe = Pipeline([("scale", scale), ("inner", Pipeline([("clf", clf)]))])
        for estimator in (clf, pipe):
            model = learner(estimator).fit(X, y, treatment, sample_weight=weights)
            repeated = learner(estimator).fit(X[rows], y[rows], treatment[rows])
            np.testing.assert_allclose(
                model.predict_outcomes(X[:1]),
                repeated.predict_outcomes(X[:1])
            )

        clf.set_fit_request(sample_weight=False)
        with pytest.raises(ValueError, match="final pipeline step"):
            learner(pipe).fit(X, y, treatment, sample_weight=weights)


@pytest.mark.parametrize("routing", [False, True])
@pytest.mark.parametrize("learner", LEARNERS)
def test_nested_pipeline_weights(routing, learner):
    # Each fold has the same unweighted effect (+1) but a different weighted one.
    if routing:
        pytest.importorskip("sklearn", minversion="1.4")
    X = np.zeros((16, 1))
    y = np.tile([0, 0, 2, 4], 4)
    treatment = np.tile([0, 1, 0, 1], 4)
    weights = np.array([1, 3, 3, 1] * 2 + [3, 1, 1, 3] * 2)
    with config_context(**({"enable_metadata_routing": True} if routing else {})):
        reg = DecisionTreeRegressor(random_state=0)
        scale = StandardScaler()
        if routing:
            reg.set_fit_request(sample_weight=True)
            scale.set_fit_request(sample_weight=False)
        pipe = Pipeline([("scale", scale), ("inner", Pipeline([("reg", reg)]))])
        model = learner(pipe)
        if not routing:
            model.fit(X[:8], y[:8], treatment[:8], sample_weight=weights[:8])
            np.testing.assert_allclose(model.predict(X[:1]), [[-.5]])
            return
        model.set_fit_request(treatment=True, sample_weight=True)
        results = cross_validate(Pipeline([("model", model)]), X, y, cv=2,
                                 params={"treatment": treatment, "sample_weight": weights},
                                 scoring=lambda m, x, y: m.predict(x)[0, 0], error_score="raise")
        np.testing.assert_allclose(results["test_score"], [2.5, -.5])
        scale.set_fit_request(sample_weight=True)
        reg.set_fit_request(sample_weight=False)
        with pytest.raises(ValueError, match="final pipeline step"):
            model.fit(X, y, treatment, sample_weight=weights)


@pytest.mark.parametrize("routing", [False, True])
@pytest.mark.parametrize("learner", LEARNERS)
def test_weighted_fit_requires_an_explicit_parameter(learner, routing):
    if routing:
        pytest.importorskip("sklearn", minversion="1.4")

    class IgnoresWeights(Ridge):
        def fit(self, X, y, **kwargs):
            return super().fit(X, y)

    X = np.zeros((8, 1))
    y = [0, 0, 2, 4] * 2
    treatment = [0, 1] * 4
    weights = [1, 3, 3, 1] * 2
    with config_context(**({"enable_metadata_routing": True} if routing else {})):
        with pytest.raises(TypeError, match="sample_weight"):
            learner(IgnoresWeights()).fit(X, y, treatment, sample_weight=weights)
        if not routing:
            pipe = Pipeline([("reg", IgnoresWeights())])
            with pytest.raises(TypeError, match="sample_weight"):
                learner(TransformedTargetRegressor(regressor=pipe)).fit(
                    X, y, treatment, sample_weight=weights)
            model = learner(TransformedTargetRegressor())
            model.fit(X, y, treatment, sample_weight=weights)
            np.testing.assert_allclose(model.predict_outcomes(X[:1]), [[1.5, 1.]])
        model = learner(DecisionTreeRegressor(random_state=0))
        model.fit(X, y, treatment, sample_weight=weights)
        np.testing.assert_allclose(model.predict_outcomes(X[:1]), [[1.5, 1.]])


@pytest.mark.parametrize("learner", LEARNERS)
@pytest.mark.parametrize("fit_weight", [False, True])
def test_weighted_ransac_rejects_unverified_routing(learner, fit_weight):
    pytest.importorskip("sklearn", minversion="1.5")
    from sklearn.linear_model import RANSACRegressor

    X = np.zeros((16, 1))
    y = np.tile([0., 0., 2., 4.], 4)
    treatment = np.tile([0, 1, 0, 1], 4)
    weights = np.tile([1, 3, 3, 1], 4)
    with config_context(enable_metadata_routing=True):
        # RANSAC.fit accepts sample_weight even when only score receives it.
        tree = DecisionTreeRegressor(random_state=0).set_fit_request(sample_weight=fit_weight)
        tree.set_score_request(sample_weight=True)
        reg = RANSACRegressor(tree, min_samples=4, residual_threshold=100, random_state=0)
        with pytest.raises(ValueError, match="Cannot verify sample_weight"):
            learner(reg).fit(X, y, treatment, sample_weight=weights)


@pytest.mark.parametrize("learner", LEARNERS)
def test_validation_weight_alias_cannot_replace_training_weights(learner):
    pytest.importorskip("sklearn", minversion="1.7")
    from sklearn.ensemble import HistGradientBoostingRegressor

    with config_context(enable_metadata_routing=True):
        reg = HistGradientBoostingRegressor(early_stopping=False, max_iter=1)
        reg.set_fit_request(sample_weight=False, sample_weight_val="sample_weight")
        model = learner(Pipeline([("reg", reg)]))
        with pytest.raises(ValueError, match="sample_weight"):
            model.fit(
                np.zeros((8, 1)), [0, 0, 2, 4] * 2, [0, 1] * 4,
                sample_weight=[1, 3, 3, 1] * 2
            )


@pytest.mark.parametrize("learner", LEARNERS)
def test_weighted_predictor_behind_a_router(learner):
    pytest.importorskip("sklearn", minversion="1.6")
    X = np.zeros((16, 1))
    y = np.tile([0., 0., 2., 4.], 4)
    treatment = np.tile([0, 1, 0, 1], 4)
    weights = np.tile([1, 3, 3, 1], 4)
    with config_context(enable_metadata_routing=True):
        scale = StandardScaler().set_fit_request(sample_weight=True)
        reg = DecisionTreeRegressor(random_state=0).set_fit_request(sample_weight=True)
        pipe = Pipeline([("scale", scale), ("reg", reg)])
        model = learner(Pipeline([("target", TransformedTargetRegressor(regressor=pipe))]))
        model.fit(X, y, treatment, sample_weight=weights)
        np.testing.assert_allclose(model.predict_outcomes(X[:1]), [[1.5, 1.]])
        for leaf in (reg.set_fit_request(sample_weight=False), KNeighborsRegressor()):
            pipe.set_params(reg=leaf)
            with pytest.raises(ValueError, match="sample_weight"):
                model.fit(X, y, treatment, sample_weight=weights)
        # Even a valid template may be replaced during the search.
        pipe.set_params(reg=reg.set_fit_request(sample_weight=True))
        search = GridSearchCV(pipe, {"reg": [KNeighborsRegressor()]}, cv=2)
        with pytest.raises(ValueError, match="sample_weight"):
            learner(search).fit(X, y, treatment, sample_weight=weights)


@pytest.mark.parametrize("method", ["vanilla", "ddr_control", "ddr_treatment"])
def test_t_weighted_regression_matches_two_models(sample, method):
    X, _, _ = sample
    X = pd.DataFrame(X, index=np.random.RandomState(3).permutation(12))
    t = pd.Series(np.arange(12) % 2, index=X.index)
    y = X[0] ** 2 - 3 * X[1]
    weights = pd.Series(np.arange(1, 13), index=X.index)
    spec = {"mail": Ridge(alpha=.2), "none": LinearRegression()}
    legacy = TwoModels(clone(spec["mail"]), clone(spec["none"]), method=method)
    legacy.fit(X, y, t, estimator_ctrl_fit_params={"sample_weight": weights[t == 0]},
               estimator_trmnt_fit_params={"sample_weight": weights[t == 1]})
    model = clone(TLearner(spec, control="none", method=method)).fit(
        X, y, t.map({0: "none", 1: "mail"}), sample_weight=weights)
    test = X.iloc[:3] + .1
    np.testing.assert_allclose(model.predict(test)[:, 0], legacy.predict(test))
    np.testing.assert_allclose(model.predict_outcomes(test),
                               np.column_stack((legacy.ctrl_preds_, legacy.trmnt_preds_)))
    if method != "vanilla":
        second = "mail" if method == "ddr_control" else "none"
        assert model.estimators_[second].feature_names_in_.tolist() == ["0", "1", method]
    assert all(not hasattr(est, "coef_") for est in spec.values())


@pytest.mark.parametrize("method", ["ddr_control", "ddr_treatment"])
def test_t_ddr_classifier_matches_two_models(sample, method):
    X, y, t = sample
    X = X.astype(np.float32)
    t = (t == "A").astype(int)
    legacy = TwoModels(LogisticRegression(), LogisticRegression(), method=method).fit(X, y, t)
    model = TLearner(LogisticRegression(), control=7, method=method).fit(X, y, 7 - 10 * t)
    test = X[:3] + np.float32(.1)
    legacy.predict(test)
    levels = np.column_stack((legacy.ctrl_preds_, legacy.trmnt_preds_)).astype(float)
    np.testing.assert_array_equal(model.predict_outcomes(test), levels)
    np.testing.assert_array_equal(model.predict(test), levels[:, 1:] - levels[:, :1])
    assert model.outcome_labels_.tolist() == [7, -3]
    assert model.n_features_in_ == 2


@pytest.mark.parametrize("method", ["ddr_control", "ddr_treatment"])
@pytest.mark.parametrize("dtype", [np.float16, np.float32])
def test_t_ddr_widens_large_predictions_before_subtraction(method, dtype):
    class NarrowRegressor(LinearRegression):
        def fit(self, X, y):
            assert X.dtype == dtype
            self.value_ = y[0]
            return self

        def predict(self, X):
            return np.full(len(X), self.value_, dtype=dtype)

    X = np.ones((2, 1), dtype=dtype)
    limit = float(np.finfo(dtype).max)
    model = TLearner(NarrowRegressor(), method=method).fit(X, [-limit, limit], [0, 1])
    assert model.predict_outcomes(X[:1]).dtype == np.float64
    np.testing.assert_array_equal(model.predict(X[:1]), [[2 * limit]])


class LookupRegressor(LinearRegression):
    def fit(self, X, y):
        self.values_ = dict(zip(map(tuple, X), y))
        return self

    def predict(self, X):
        return np.asarray([self.values_[tuple(row)] for row in X])


@pytest.mark.parametrize("learner", LEARNERS)
@pytest.mark.parametrize("sign", [-1, 1])
@pytest.mark.parametrize("n_arms", [2, 3])
def test_finite_outcome_predictions_can_overflow_uplift(learner, sign, n_arms):
    X = np.zeros((n_arms, 1))
    y = sign * np.array([-1e308, 1e308, 0])[:n_arms]
    model = learner(LookupRegressor()).fit(X, y, np.arange(n_arms))
    np.testing.assert_array_equal(model.predict_outcomes(X[:1]), y[None, :])
    with np.errstate(over="raise"), pytest.raises(ValueError, match="Effect predictions.*finite"):
        model.predict(X[:1])


@pytest.mark.parametrize("learner", LEARNERS)
@pytest.mark.parametrize("sign", [-1, 1])
@pytest.mark.parametrize("n_arms", [2, 3])
def test_finite_uplift_retains_float64_boundary(learner, sign, n_arms):
    X = np.zeros((n_arms, 1))
    limit = np.finfo(float).max
    y = sign * np.array([-limit / 2, limit / 2, 0])[:n_arms]
    model = learner(LookupRegressor()).fit(X, y, np.arange(n_arms))
    np.testing.assert_array_equal(model.predict_outcomes(X[:1]), y[None, :])
    expected = np.array([[sign * limit, sign * limit / 2]])[:, :n_arms - 1]
    np.testing.assert_array_equal(model.predict(X[:1]), expected)


@pytest.mark.parametrize("method, first", [("ddr_control", 0), ("ddr_treatment", 1)])
def test_t_ddr_design_and_fit_options(sample, method, first):
    class CaptureRidge(Ridge):
        def fit(self, X, y, *, capture=False):
            if capture:
                self.design_ = X.copy()
            return super().fit(X, y)

    X, y, t = sample
    columns = pd.MultiIndex.from_tuples([("customer", "x"), ("customer", "z")])
    X = pd.DataFrame(X, columns=columns)
    treatment = (t == "A").astype(int)
    second = 1 - first
    model = TLearner(CaptureRidge(), method=method).fit(
        X, y, treatment, fit_params_by_arm={second: {"capture": True}})
    expected = X[treatment == second].copy()
    expected[(method, "")] = model.estimators_[first].predict(expected)
    pd.testing.assert_frame_equal(model.estimators_[second].design_, expected)
    pd.testing.assert_index_equal(X.columns, columns)


@pytest.mark.parametrize("method", ["ddr_control", "ddr_treatment"])
def test_t_ddr_requires_binary_treatment_and_a_new_feature(sample, method):
    X, y, t = sample
    model = TLearner(LogisticRegression(), control="none", method=method)
    with pytest.raises(ValueError) as error:
        model.fit(X, y, t)
    assert str(error.value) == (f"method='{method}' requires one treatment and one control group. "
                                "Use method='vanilla' for multiple treatments.")
    X = pd.DataFrame(X, columns=["feature", method])
    with pytest.raises(ValueError, match=method):
        model.fit(X, y, np.where(t == "B", "A", t))
    with pytest.raises(ValueError, match="method"):
        model.set_params(method="unknown").fit(X, y, t)


def test_t_arm_options_follow_labels(sample):
    class ArmRidge(Ridge):
        def fit(self, X, y, *, names=None, sample_weight=None):
            self.names_ = names
            return super().fit(X, y, sample_weight=sample_weight)

    X, y, t = sample
    spec = dict.fromkeys(["B", "A", "none"], ArmRidge())
    params = {"A": {"names": ["x", "z"]}}
    model = clone(TLearner(spec, control="none")).fit(
        X, y, t, fit_params_by_arm=params, sample_weight=np.arange(1, 13))
    assert list(model.estimators_) == ["none", "A", "B"]
    assert len(set(map(id, model.estimators_.values()))) == 3
    assert [m.names_ for m in model.estimators_.values()] == [None, ["x", "z"], None]
    assert params == {"A": {"names": ["x", "z"]}}
    assert model.predict(X).shape == (12, 2)


@pytest.mark.parametrize("learner", LEARNERS)
@pytest.mark.parametrize("nested", [False, True])
def test_transformer_weight_alias(learner, nested):
    pytest.importorskip("sklearn", minversion="1.4")
    X = np.arange(8.)[:, None]
    y = X[:, 0] ** 2
    t = np.arange(8) % 2
    with config_context(enable_metadata_routing=True):
        scale = StandardScaler().set_fit_request(sample_weight="w")
        reg = LinearRegression().set_fit_request(sample_weight=False)
        pipe = make_pipeline(make_pipeline(scale) if nested else scale, reg)
        model = learner(pipe)
        if learner is TLearner:
            params = {"fit_params_by_arm": {1: {"w": [1, 0, 0, 0]}}}
        else:
            params = {"estimator_fit_params": {"w": [1, 0] * 4}}
        with pytest.raises(ValueError, match="Pass sample_weight directly"):
            model.fit(X, y, t, **params)

        # Passing the weights directly must still reach both steps.
        scale.set_fit_request(sample_weight=True)
        reg.set_fit_request(sample_weight=True)
        weights = np.arange(1., 9.) ** 2
        model.fit(X, y, t, sample_weight=weights)
        fitted = model.estimators_[1] if learner is TLearner else model.estimator_
        rows = t == 1 if learner is TLearner else np.ones(len(t), dtype=bool)
        scaler = fitted[0][0] if nested else fitted[0]
        np.testing.assert_allclose(scaler.mean_[0], np.average(X[rows, 0], weights=weights[rows]))
        # The weighted feature means after scaling are zero.
        np.testing.assert_allclose(
            fitted[-1].intercept_,
            np.average(y[rows], weights=weights[rows])
        )


def test_t_arm_options_cannot_route_training_weights_by_alias():
    pytest.importorskip("sklearn", minversion="1.4")

    class ArmClassifier(LogisticRegression):
        def fit(self, X, y, *, sample_weight=None, tag=None):
            self.tag_ = tag
            return super().fit(X, y, sample_weight=sample_weight)

    X, y, t = np.zeros((8, 1)), [0, 1] * 4, [0] * 4 + [1] * 4
    with config_context(enable_metadata_routing=True):
        clf = ArmClassifier().set_fit_request(sample_weight="w", tag="label")
        pipe = Pipeline([("inner", Pipeline([("clf", clf)]))])
        model = TLearner({0: DecisionTreeClassifier(), 1: pipe})
        with pytest.raises(ValueError, match="sample_weight"):
            model.fit(X, y, t, fit_params_by_arm={1: {"w": [1, 0, 1, 0]}})
        model.fit(X, y, t, fit_params_by_arm={1: {"label": "offer"}})
        assert model.estimators_[1]["inner"]["clf"].tag_ == "offer"


@pytest.mark.parametrize("method", ["vanilla", "ddr_control", "ddr_treatment"])
def test_t_dict_grid_search(method):
    X = np.tile(np.arange(3), 4)[:, None]
    treatment = np.repeat([0, 1, 0, 1], 3)
    y = np.tile([0, 1, 0, 1, 1, 0], 2)

    def score(model, features, target):
        expected = (features == 0).astype(int)
        return -np.mean((model.predict(features) - expected) ** 2)

    specs = [{1: DecisionTreeClassifier(random_state=0),
              0: DecisionTreeClassifier(max_depth=d, random_state=0)} for d in (1, 2)]
    model = Pipeline([("scale", StandardScaler()), ("model", TLearner(specs[0], method=method))])
    search = GridSearchCV(
        model, {"model__estimator": specs}, cv=2,
        scoring=score, error_score="raise"
    )
    search.fit(X, y, model__treatment=treatment)
    assert search.best_score_ == 0
    assert search.best_params_["model__estimator"][0].max_depth == 2
    assert search.best_estimator_["model"].estimators_[0].tree_.max_depth == 2


def test_t_invalid_mappings_and_zero_class_weight(sample):
    X, y, t = sample
    for labels in (["A", "B"], ["A", "B", "none", "other"]):
        with pytest.raises(ValueError, match="observed labels"):
            TLearner(dict.fromkeys(labels, Ridge()), control="none").fit(X, y, t)
    mixed = {"none": Ridge(), "A": Ridge(), "B": LogisticRegression()}
    with pytest.raises(ValueError, match="all classifiers"):
        TLearner(mixed, control="none").fit(X, y, t)
    model = TLearner(LogisticRegression(), control="none")
    with pytest.raises(TypeError, match="fit_params_by_arm"):
        model.fit(X, y, t, fit_params_by_arm={"A": 1})
    with pytest.raises(ValueError, match="unknown"):
        model.fit(X, y, t, fit_params_by_arm={"other": {}})
    with pytest.raises(ValueError, match="sample_weight"):
        model.fit(X, y, t, fit_params_by_arm={"B": {"sample_weight": [1] * 4}})
    with pytest.raises(ValueError, match="0 and 1"):
        model.fit(X, y, t, sample_weight=np.where(t == "A", y, 1))


@pytest.mark.parametrize("method", ["vanilla", "ddr_control", "ddr_treatment"])
def test_t_inplace_scaling_preserves_other_arm_features(method):
    X = np.arange(8.)[:, None]
    treatment = np.repeat([0, 1], 4)
    y = 2 * X[:, 0] + treatment
    test = np.array([[5.], [7.]])
    pipe = make_pipeline(StandardScaler(copy=False), LinearRegression())
    model = TLearner(pipe, method=method).fit(X, y, treatment)

    np.testing.assert_allclose(model.predict_outcomes(test), [[10, 11], [14, 15]])
    np.testing.assert_array_equal(test, [[5], [7]])


def test_t_inplace_scaling_preserves_dataframe():
    X = pd.DataFrame(
        {"visits": [2., 4., 6.] * 2, "spend": [10., 30., 15.] * 2},
        index=pd.Index([91, 42, 75, 23, 86, 51], name="customer"),
    )
    original = X.copy()
    pipe = make_pipeline(StandardScaler(copy=False), LinearRegression())
    model = TLearner(pipe).fit(X, [1., 3., 2.] * 2, np.repeat([0, 1], 3))

    uplift = model.predict(X)
    pd.testing.assert_frame_equal(X, original, check_exact=True)
    np.testing.assert_allclose(uplift, np.zeros((len(X), 1)), atol=1e-12)


@pytest.mark.parametrize("learner", [DRLearner, XLearner])
def test_inplace_regression_preserves_features_for_next_contrast(learner):
    X = np.tile([10., 11., 12., 13.], 3)[:, None]
    y = (X[:, 0] > 11).astype(int)
    treatment = np.repeat([0, 1, 2], 4)

    def fit_predict(copy):
        options = {"random_state": 0} if learner is DRLearner else {}
        model = learner(LogisticRegression(), LinearRegression(copy_X=copy), **options)
        train = X.copy()
        model.fit(train, y, treatment, propensity=dict.fromkeys(range(3), 1 / 3))
        np.testing.assert_array_equal(train, X)
        return model.predict(X[:2].copy())

    np.testing.assert_allclose(fit_predict(False), fit_predict(True), atol=1e-12)


@pytest.mark.parametrize("learner", [DRLearner, XLearner, RLearner])
def test_inplace_pipelines_match_copying_pipelines(learner):
    rng = np.random.RandomState(17)
    treatment = np.repeat([2, 0, 1], 40)
    X = rng.normal(loc=treatment[:, None] + 3, size=(len(treatment), 2))
    y = (rng.rand(len(treatment)) < .3 + .1 * treatment).astype(int)

    def fit_predict(copy):
        outcome = make_pipeline(StandardScaler(copy=copy), LogisticRegression())
        effect = make_pipeline(StandardScaler(copy=copy), LinearRegression())
        options = {} if learner is XLearner else {"random_state": 0}
        model = learner(outcome, effect, propensity_estimator=LogisticRegression(), **options)
        train, test = X.copy(), X[:5].copy()
        model.fit(train, y, treatment)
        prediction = model.predict(test)
        np.testing.assert_array_equal(train, X)
        np.testing.assert_array_equal(test, X[:5])
        return prediction

    np.testing.assert_allclose(fit_predict(False), fit_predict(True), atol=1e-12)
