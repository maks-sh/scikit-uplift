import pickle
import warnings

import pytest
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.base import clone
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.exceptions import NotFittedError
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from ..metrics import make_uplift_scorer
from ..models import (
    SoloModel,
    ClassTransformation,
    ClassTransformationReg,
    TwoModels
)


@pytest.mark.parametrize("method", ["dummy", "treatment_interaction"])
def test_solo_model_warns_only_on_first_fit(method):
    X = np.array([[0.], [1.], [0.], [1.]])
    y = np.array([0, 1, 1, 0])
    treatment = np.array([0, 0, 1, 1])

    with warnings.catch_warnings():
        warnings.simplefilter("error", FutureWarning)
        model = clone(SoloModel(LogisticRegression(), method))
        with pytest.warns(FutureWarning, match=r"SoloModel.*0\.8\.0.*1\.0\.0.*SLearner") as caught:
            assert model.fit(X, y, treatment) is model
        assert len(caught) == 1
        assert caught[0].filename == __file__
        uplift = model.predict(X)
        assert uplift.shape == (len(X),)
        np.testing.assert_allclose(uplift, model.trmnt_preds_ - model.ctrl_preds_)
        np.testing.assert_allclose(model.predict(X), uplift)
        model.fit(X, y, treatment)
        fresh = clone(model)
        with pytest.warns(FutureWarning, match="SoloModel"):
            fresh.fit(X, y, treatment)


@pytest.mark.parametrize("model", [
    SoloModel(LinearRegression(), method="dummy"),
    SoloModel(LinearRegression(), method="treatment_interaction"),
    TwoModels(LinearRegression(), LinearRegression(), method="ddr_control"),
    TwoModels(LinearRegression(), LinearRegression(), method="ddr_treatment"),
])
@pytest.mark.parametrize("columns", [pd.Index([10, 20]), pd.CategoricalIndex([10, 20])])
def test_integer_feature_names(model, columns):
    X = pd.DataFrame({10: [0, 1, 2, 3, 4, 5], 20: [1, 0, 1, 0, 0, 1]}, columns=columns)
    y = np.array([0.5, 3.0, 2.5, 4.0, 3.5, 6.0])
    treatment = np.array([0, 1, 0, 1, 0, 1])
    named = X.rename(columns=str)
    expected = model.fit(named, y, treatment).predict(named)

    actual = model.fit(X, y, treatment).predict(X)

    np.testing.assert_allclose(actual, expected)
    pd.testing.assert_index_equal(X.columns, columns)


@pytest.mark.parametrize("columns", [
    pd.MultiIndex.from_tuples([("group", "x"), ("group", "z")]),
    pd.Index([1, "1"]),
])
@pytest.mark.parametrize("method", ["treatment_interaction", "ddr_control"])
def test_estimator_can_select_original_column_labels(columns, method):
    X = pd.DataFrame([[0, 0], [1, 0], [0, 1]] * 2, columns=columns)
    y = np.array([0., 0., 0., 0., 1., 10.])
    treatment = np.array([0, 0, 0, 1, 1, 1])

    class LabelSelectingRegressor(LinearRegression):
        def fit(self, X, y):
            return super().fit(X.loc[:, columns].to_numpy(), y)

        def predict(self, X):
            return super().predict(X.loc[:, columns].to_numpy())

    if method == "ddr_control":
        model = TwoModels(LabelSelectingRegressor(), LabelSelectingRegressor(), method=method)
    else:
        model = SoloModel(LabelSelectingRegressor(), method=method)

    model.fit(X, y, treatment)

    np.testing.assert_allclose(model.predict(X.iloc[:, ::-1]), model.predict(X))


@pytest.mark.parametrize(
    "model",
    [
        SoloModel(LogisticRegression(), method='dummy'),
        SoloModel(LogisticRegression(), method='treatment_interaction'),
        ClassTransformation(LogisticRegression()),
        TwoModels(LogisticRegression(), LogisticRegression(), method='vanilla'),
        TwoModels(LogisticRegression(), LogisticRegression(), method='ddr_control'),
        TwoModels(LogisticRegression(), LogisticRegression(), method='ddr_treatment'),
    ]
)
def test_shape_classification(model, random_xyt_dataset_clf):
    X, y, treat = random_xyt_dataset_clf
    assert model.fit(X, y, treat).predict(X).shape[0] == y.shape[0]
    pipe = Pipeline(steps=[("scaler", StandardScaler()), ("clf", model)])
    assert pipe.fit(X, y, clf__treatment=treat).predict(X).shape[0] == y.shape[0]


@pytest.mark.parametrize(
    "model",
    [
        SoloModel(LinearRegression(), method='dummy'),
        SoloModel(LinearRegression(), method='treatment_interaction'),
        TwoModels(LinearRegression(), LinearRegression(), method='vanilla'),
        TwoModels(LinearRegression(), LinearRegression(), method='ddr_control'),
        TwoModels(LinearRegression(), LinearRegression(), method='ddr_treatment'),
    ]
)
def test_shape_regression(model, random_xy_dataset_regr):
    X, y, treat = random_xy_dataset_regr
    assert model.fit(X, y, treat).predict(X).shape[0] == y.shape[0]
    pipe = Pipeline(steps=[("scaler", StandardScaler()), ("clf", model)])
    assert pipe.fit(X, y, clf__treatment=treat).predict(X).shape[0] == y.shape[0]


@pytest.mark.parametrize(
    "model",
    [
        SoloModel(LogisticRegression(), method='dummy'),
        SoloModel(LogisticRegression(), method='treatment_interaction'),
    ]
)
def test_solomodel_fit_error(model):
    X, y, treatment = [[1., 0., 0.], [1., 0., 0.], [1., 0., 0.]], [1., 2., 3.], [0., 1., 0.]
    with pytest.raises(TypeError):
        model.fit(X, y, treatment)


@pytest.mark.parametrize(
    "model",
    [
        SoloModel(LogisticRegression(), method='dummy'),
        SoloModel(LogisticRegression(), method='treatment_interaction'),
    ]
)
def test_solomodel_pred_error(model):
    X_train, y_train, treat_train = (np.array([[5.1, 3.5, 1.4, 0.2], [4.9, 3.0, 1.4, 0.2],
                                               [4.7, 3.2, 1.3, 0.2]]),
                                     np.array([0.0, 0.0, 1.0]), np.array([0.0, 1.0, 1.0]))
    model.fit(X_train, y_train, treat_train)
    with pytest.raises(TypeError):
        model.predict(1)


@pytest.mark.parametrize("method", ['method'])
def test_solomodel_method_error(method):
    with pytest.raises(ValueError):
        SoloModel(LogisticRegression(), method=method)


def test_classtransformation_fit_error():
    X, y, treatment = [[1., 0., 0.], [1., 0., 0.], [1., 0., 0.]], [1., 2., 3.], [0., 1., 0.]
    with pytest.raises(ValueError):
        ClassTransformation(LogisticRegression()).fit(X, y, treatment)


@pytest.mark.parametrize("method", ['method'])
def test_twomodels_method_error(method):
    with pytest.raises(ValueError):
        TwoModels(LinearRegression(), LinearRegression(), method=method)


def test_same_estimator_error():
    est = LinearRegression()
    with pytest.raises(ValueError):
        TwoModels(est, est)


@pytest.mark.parametrize(
    "X, y, treatment",
    [
        (pd.DataFrame(np.array([[1, 2, 3], [4, 5, 6], [7, 8, 9]]),
                      columns=['a', 'b', 'c'], index=[0, 1, 2]),
         pd.Series(np.array([1, 0, 1]), index=[0, 2, 3]),
         pd.Series(np.array([0, 0, 1]), index=[0, 1, 2])),
        (pd.DataFrame(np.array([[1, 2, 3], [4, 5, 6], [7, 8, 9]]),
                      columns=['a', 'b', 'c'], index=[0, 1, 2]),
         pd.Series(np.array([1, 0, 1]), index=[0, 1, 2]),
         pd.Series(np.array([0, 0, 1]), index=[1, 2, 3]))
    ]
)
def test_input_data(X, y, treatment):
    model = TwoModels(LinearRegression(), LinearRegression())
    with pytest.warns(UserWarning):
        model.fit(X, y, treatment)


@pytest.mark.parametrize("method", ["vanilla", "ddr_control", "ddr_treatment"])
def test_two_models_warns_only_on_first_fit(method):
    X = np.array([[0.], [1.], [0.], [1.]])
    y = np.array([0, 1, 1, 0])
    treatment = np.array([0, 0, 1, 1])
    treated, ctrl = LogisticRegression(), LogisticRegression()

    with warnings.catch_warnings():
        warnings.simplefilter("error", FutureWarning)
        model = TwoModels(treated, ctrl, method)
        with pytest.warns(FutureWarning, match=r"TwoModels.*0\.8\.0.*1\.0\.0.*TLearner") as caught:
            assert model.fit(X, y, treatment) is model
        assert len(caught) == 1
        assert caught[0].filename == __file__
        assert model.estimator_trmnt is treated and model.estimator_ctrl is ctrl
        assert hasattr(treated, "coef_") and hasattr(ctrl, "coef_")
        uplift = model.predict(X)
        assert uplift.shape == (len(X),)
        np.testing.assert_allclose(uplift, model.trmnt_preds_ - model.ctrl_preds_)
        model.fit(X, y, treatment)
        np.testing.assert_allclose(model.predict(X), uplift)
        fresh = clone(model)
        with pytest.warns(FutureWarning, match="TwoModels"):
            fresh.fit(X, y, treatment)


@pytest.mark.parametrize("propensity", ['constant', 'estimated'])
@pytest.mark.parametrize("array_type", ['list', 'tuple', 'array', 'series'])
def test_classtransformation_reg_array_like(propensity, array_type):
    X = np.array([[0., 0.], [1., 0.], [0., 1.], [1., 1.],
                  [2., 0.], [2., 1.], [3., 0.], [3., 1.]])
    y = np.array([1., 3., 2., 5., 4., 7., 6., 9.])
    treatment = np.array([0, 1, 0, 1, 1, 0, 1, 0])
    if propensity == 'constant':
        kwargs = {'propensity_val': 0.4}
        p = 0.4
    else:
        kwargs = {'propensity_estimator': LogisticRegression()}
        p = LogisticRegression().fit(X, treatment).predict_proba(X)[:, 1]
    weights = np.arange(1, len(y) + 1)
    expected = LinearRegression().fit(
        X, y * (treatment - p) / (p * (1 - p)), sample_weight=weights
    )

    if array_type == 'series':
        index = pd.Index([3, 1, 1, 5, 0, 7, 9, 2])
        X = pd.DataFrame(X, index=index)
        y_input = pd.Series(y, index=index)
        treatment_input = pd.Series(treatment, index=index)
    else:
        constructor = {'list': list, 'tuple': tuple, 'array': np.asarray}[array_type]
        y_input, treatment_input = constructor(y), constructor(treatment)
    model = ClassTransformationReg(LinearRegression(), **kwargs)
    result = model.fit(
        X, y_input, treatment_input, estimator_fit_params={"sample_weight": weights}
    ).predict(X)

    np.testing.assert_allclose(result, expected.predict(X))
    np.testing.assert_array_equal(y_input, y)
    np.testing.assert_array_equal(treatment_input, treatment)


@pytest.mark.parametrize("x_index,y_index,treatment_index,pair", [
    ([10, 20], [20, 10], None, "X and y"),
    ([10, 20], None, [10, 30], "X and treatment"),
    (None, [10, 20], [20, 10], "y and treatment"),
    (None, [10, 20], [30, 40], "y and treatment"),
    ([10, 20], [10, 20], [20, 10], "X and treatment"),
])
def test_classtransformation_reg_rejects_mismatched_indexes(
    x_index, y_index, treatment_index, pair
):
    X = np.array([[0], [1]])
    y = [10., 20.]
    treatment = [1, 0]
    if x_index is not None:
        X = pd.DataFrame(X, index=x_index)
    if y_index is not None:
        y = pd.Series(y, index=y_index)
    if treatment_index is not None:
        treatment = pd.Series(treatment, index=treatment_index)

    model = ClassTransformationReg(LinearRegression(), propensity_estimator=LogisticRegression())
    with pytest.raises(ValueError, match=pair + " must have the same pandas index"):
        model.fit(X, y, treatment)
    assert not hasattr(model.propensity_estimator, 'classes_')
    assert not hasattr(model.estimator, 'coef_')


@pytest.mark.parametrize("rounded_input", ["y", "treatment"])
def test_classtransformation_reg_rejects_rounded_indexes(rounded_input):
    index = pd.Index([2**53 + 1, 1, 2, 3], dtype="int64")
    rounded = pd.Index([float(2**53), 1., 2., 3.], dtype="float64")
    X = pd.DataFrame({"x": [0., 1., 2., 3.]}, index=index)
    y = pd.Series([0., 1., 2., 3.], index=rounded if rounded_input == "y" else index)
    treatment = pd.Series([0, 1, 0, 1], index=rounded if rounded_input == "treatment" else index)
    model = ClassTransformationReg(LinearRegression(), propensity_estimator=LogisticRegression())
    with pytest.raises(ValueError, match=f"X and {rounded_input} must have the same pandas index"):
        model.fit(X, y, treatment)
    assert not hasattr(model.propensity_estimator, "classes_")
    assert not hasattr(model.estimator, "coef_")

    # The same large ID must remain usable when all inputs match exactly.
    y.index = treatment.index = index
    assert np.isfinite(model.fit(X, y, treatment).predict(X)).all()


def test_classtransformation_reg_pipeline_predict():
    X = np.array([[0.], [1.]])
    model = ClassTransformationReg(LinearRegression(), propensity_val=0.5)
    pipe = Pipeline([("scale", StandardScaler()), ("model", model)])
    pipe.fit(X, [10., 20.], model__treatment=[1, 0])
    np.testing.assert_allclose(pipe.predict(X), [20., -40.])


def test_classtransformation_reg_mixed_inputs_use_position():
    X = [[0], [1]]
    y = pd.Series([10., 20.], index=['b', 'a'])
    treatment = np.array([1, 0])
    model = ClassTransformationReg(LinearRegression(), propensity_val=0.5)
    np.testing.assert_allclose(model.fit(X, y, treatment).predict(X), [20., -40.])


@pytest.mark.parametrize("method", ["dummy", "treatment_interaction"])
@pytest.mark.parametrize("treatment_index", [[3, 2, 1, 0], [0, 1, 2, 9], [10, 11, 12, 13]])
def test_solomodel_rejects_mismatched_treatment_index(method, treatment_index):
    X = pd.DataFrame({"a": [0., 1., 2., 3.]})
    y = np.array([0., 1., 5., 7.])
    treatment = pd.Series([0, 0, 1, 1], index=treatment_index)

    model = SoloModel(LinearRegression(), method=method)
    with pytest.raises(ValueError, match="X and treatment must have the same pandas index"):
        model.fit(X, y, treatment)
    assert not hasattr(model.estimator, "coef_")


@pytest.mark.parametrize("method", ["dummy", "treatment_interaction"])
def test_solomodel_rejects_rounded_treatment_index(method):
    X = pd.DataFrame({"a": [0., 1., 2., 3.]}, index=[2**53 + 1, 1, 2, 3])
    treatment = pd.Series([0, 0, 1, 1], index=[float(2**53), 1., 2., 3.])
    model = SoloModel(LinearRegression(), method=method)

    with (
        pytest.warns(FutureWarning, match="SoloModel"),
        pytest.raises(ValueError, match="same pandas index")
    ):
        model.fit(X, [0., 1., 5., 7.], treatment)
    assert not hasattr(model.estimator, "coef_")


@pytest.mark.parametrize("method", ["dummy", "treatment_interaction"])
def test_solomodel_matching_treatment_index(method):
    index = pd.Index([3, 1, 1, 0, 7, 5])
    X = np.array([[0.], [1.], [2.], [3.], [4.], [5.]])
    y = np.array([0., 1., 5., 7., 3., 9.])
    treatment = np.array([0, 0, 1, 1, 0, 1])
    expected = SoloModel(LinearRegression(), method=method).fit(X, y, treatment).predict(X)

    X = pd.DataFrame(X, columns=["a"], index=index)
    model = SoloModel(LinearRegression(), method=method)
    actual = model.fit(X, y, pd.Series(treatment, index=index)).predict(X)

    np.testing.assert_allclose(actual, expected)


@pytest.mark.parametrize("model", [
    SoloModel(LogisticRegression()),
    SoloModel(LogisticRegression(), method="treatment_interaction"),
    ClassTransformation(LogisticRegression()),
], ids=["dummy", "treatment_interaction", "class_transformation"])
@pytest.mark.parametrize("x_index,y_index,treatment_index", [
    ([0, 1, 2, 3], [3, 2, 1, 0], None),
    ([0, 1, 2, 3], [3, 2, 1, 0], [0, 1, 2, 3]),
    ([0, 1, 2, 3], [10, 11, 12, 13], None),
    ([0, 1, 2, 3], None, [3, 2, 1, 0]),
    (None, [0, 1, 2, 3], [3, 2, 1, 0]),
])
def test_models_reject_mismatched_indexes(model, x_index, y_index, treatment_index):
    X = np.array([[0.], [1.], [2.], [3.]])
    y = np.array([0, 1, 1, 0])
    treatment = np.array([0, 0, 1, 1])
    model = clone(model)
    if x_index is not None:
        X = pd.DataFrame(X, columns=["a"], index=x_index)
    if y_index is not None:
        y = pd.Series(y, index=y_index)
    if treatment_index is not None:
        treatment = pd.Series(treatment, index=treatment_index)

    with pytest.raises(ValueError, match="(?i)pandas ind.* in the same order"):
        model.fit(X, y, treatment)
    assert not hasattr(model.estimator, "coef_")


@pytest.mark.parametrize("method", ["vanilla", "ddr_control", "ddr_treatment"])
def test_twomodels_rejects_mismatched_y_and_treatment(method):
    X = np.array([[0.], [1.], [2.], [3.]])
    y = pd.Series([0., 1., 5., 7.], index=[3, 2, 1, 0])
    treatment = pd.Series([0, 1, 0, 1])
    model = TwoModels(LinearRegression(), LinearRegression(), method=method)

    with pytest.raises(ValueError, match="Pandas indices must match in the same order"):
        model.fit(X, y, treatment)
    assert not hasattr(model.estimator_ctrl, "coef_")
    assert not hasattr(model.estimator_trmnt, "coef_")


@pytest.mark.parametrize(
    "rounded_input,message", [("y", "Target indexes"), ("treatment", "Treatment indexes")]
)
def test_twomodels_warns_about_rounded_indexes(rounded_input, message):
    index = pd.Index([2**53 + 1, 1, 2, 3], dtype="int64")
    rounded = pd.Index([float(2**53), 1., 2., 3.], dtype="float64")
    X = pd.DataFrame({"a": [0., 1., 2., 3.]}, index=index)
    y = pd.Series([0., 1., 5., 7.], index=rounded if rounded_input == "y" else index)
    treatment = pd.Series([0, 0, 1, 1], index=rounded if rounded_input == "treatment" else index)
    model = TwoModels(LinearRegression(), LinearRegression())
    expected = clone(model).fit(X, y.to_numpy(), treatment.to_numpy()).predict(X)

    with pytest.warns(UserWarning, match=message):
        model.fit(X, y, treatment)
    np.testing.assert_allclose(model.predict(X), expected)


def test_twomodels_keeps_target_mask():
    class MaskedMean(DummyRegressor):
        def fit(self, X, y):
            assert isinstance(y, np.ma.MaskedArray)
            keep = ~np.ma.getmaskarray(y)
            return super().fit(X[keep], y.data[keep])

    X = np.zeros((6, 1))
    y = np.ma.array([1., 3., 100., 5., 9., 100.], mask=[0, 0, 1, 0, 0, 1])
    model = TwoModels(MaskedMean(), MaskedMean()).fit(X, y, np.array([0, 0, 0, 1, 1, 1]))
    np.testing.assert_allclose(model.predict(X), 5.)


def test_twomodels_failed_refit_keeps_predictions():
    X = np.array([[0.], [1.], [2.], [3.]])
    treatment = pd.Series([0, 0, 1, 1])
    model = TwoModels(LogisticRegression(), LogisticRegression())
    expected = model.fit(X, pd.Series([0, 1, 1, 0]), treatment).predict(X)

    with pytest.raises(ValueError, match="Pandas indices must match in the same order"):
        model.fit(X, pd.Series([0, 1, 2, 0], index=[3, 2, 1, 0]), treatment)
    np.testing.assert_allclose(model.predict(X), expected)


@pytest.mark.parametrize("method", ["vanilla", "ddr_control", "ddr_treatment"])
@pytest.mark.parametrize("list_input", ["y", "treatment", "both"])
@pytest.mark.parametrize("X", [
    np.array([[0.], [1.], [2.], [3.]]),
    pd.DataFrame({"a": [0., 1., 2., 3.]}, index=[3, 1, 0, 2]),
], ids=["array", "dataframe"])
@pytest.mark.parametrize("array_type", [list, tuple])
def test_twomodels_list_inputs(array_type, X, list_input, method):
    y, treatment = np.array([0, 1, 1, 0]), np.array([0, 0, 1, 1])
    model = TwoModels(LogisticRegression(), LogisticRegression(), method=method)
    expected = clone(model).fit(X, y, treatment).predict(X)

    if list_input in ("y", "both"):
        y = array_type(y.tolist())
    if list_input in ("treatment", "both"):
        treatment = array_type(treatment.tolist())
    np.testing.assert_allclose(model.fit(X, y, treatment).predict(X), expected)


@pytest.mark.parametrize("model", [
    SoloModel(LogisticRegression()),
    SoloModel(LogisticRegression(), method="treatment_interaction"),
    ClassTransformation(LogisticRegression()),
    TwoModels(LogisticRegression(), LogisticRegression()),
], ids=["dummy", "treatment_interaction", "class_transformation", "two_models"])
def test_models_accept_matching_indexes(model):
    index = pd.Index([3, 1, 1, 0, 7, 5, 2, 4])
    X = np.array([[0.], [1.], [2.], [3.], [4.], [5.], [6.], [7.]])
    y = np.array([0, 1, 1, 0, 0, 1, 1, 0])
    treatment = np.array([0, 0, 1, 1, 0, 1, 0, 1])
    expected = clone(model).fit(X, y, treatment).predict(X)

    y_series, treatment_series = pd.Series(y, index=index), pd.Series(treatment, index=index)
    X_df = pd.DataFrame(X, columns=["a"], index=index)
    np.testing.assert_allclose(
        clone(model).fit(X_df, y_series, treatment_series).predict(X_df),
        expected
    )
    np.testing.assert_allclose(
        clone(model).fit(X, y_series, treatment_series).predict(X),
        expected
    )
    np.testing.assert_allclose(clone(model).fit(X_df, y, treatment).predict(X_df), expected)


@pytest.mark.parametrize("options", [
    {},
    {"propensity_val": 0.4, "propensity_estimator": LogisticRegression()},
], ids=["neither", "both"])
def test_classtransformation_reg_requires_one_propensity_source(options):
    with pytest.raises(ValueError, match="propensity_val.*propensity_estimator"):
        ClassTransformationReg(LinearRegression(), **options)


@pytest.mark.parametrize("indexed", [False, True])
def test_transformed_outcome_preserves_features_across_pipelines(indexed):
    X = np.arange(10., 18.)[:, None]
    if indexed:
        X = pd.DataFrame(X, index=np.arange(8)[::-1])
    y = np.arange(1., 9.)
    treatment = np.arange(8) % 2
    original = X.copy()

    def model(copy):
        propensity = Pipeline([
            ("scale", StandardScaler(copy=copy)),
            ("clf", LogisticRegression())
        ])
        regressor = Pipeline([("scale", StandardScaler(copy=copy)), ("reg", LinearRegression())])
        return ClassTransformationReg(regressor, propensity_estimator=propensity)

    expected = model(True).fit(original, y, treatment)
    actual = model(False).fit(X, y, treatment)
    np.testing.assert_array_equal(X, original)
    fresh = original[:3].copy()
    np.testing.assert_allclose(
        actual.predict_propensity(fresh),
        expected.predict_propensity(original[:3])
    )
    np.testing.assert_array_equal(fresh, original[:3])
    np.testing.assert_allclose(actual.predict(fresh), expected.predict(original[:3]))
    np.testing.assert_array_equal(fresh, original[:3])


class FixedPropensity:
    def __init__(self, probabilities, classes=(1, 0)):
        self.probabilities = probabilities
        self.classes_ = np.asarray(classes)

    def fit(self, X, treatment):
        return self

    def predict_proba(self, X):
        return self.probabilities


@pytest.mark.parametrize("y,treatment", [
    ([-1, 1, -1, -1], [0, 1, 0, 1]),
    (pd.Series([0, 1, pd.NA, 0], dtype="Int64"), [0, 1, 0, 1]),
    ([0, 1, 0, 0], [-1, 1, -1, 1]),
    (np.array([[0], [1], [0], [0]]), [0, 1, 0, 1]),
    ([0, 1, 0, 0], np.array([[0], [1], [0], [1]])),
])
def test_class_transformation_requires_binary_vectors(y, treatment):
    with pytest.raises(ValueError):
        ClassTransformation(DummyClassifier()).fit(np.zeros((4, 1)), y, treatment)


@pytest.mark.parametrize("matches", [True, False])
def test_class_transformation_single_transformed_class(matches):
    treatment = np.array([0, 1, 0, 1])
    y = treatment if matches else 1 - treatment
    model = ClassTransformation(DummyClassifier()).fit(np.zeros((4, 1)), y, treatment)
    result = model.predict([[2], [3]])
    assert result.shape == (2,)
    np.testing.assert_array_equal(result, [1., 1.] if matches else [-1., -1.])


@pytest.mark.parametrize("dtype", ["<f2", ">f2"])
def test_class_transformation_rounded_probabilities(dtype):
    X = np.zeros((2, 1))
    probabilities = np.array([[.3, .7], [.7, .3]], dtype=dtype)
    model = ClassTransformation(FixedPropensity(probabilities, classes=[0, 1]))
    result = model.fit(X, [0, 0], [0, 1]).predict(X)
    np.testing.assert_array_equal(result, 2 * probabilities[:, 1] - 1)


@pytest.mark.parametrize("classes", [[1], [1, 0]])
def test_class_transformation_empty_batch(classes):
    X = np.zeros((2, 1))
    probabilities = np.empty((0, len(classes)), dtype=np.float32)
    model = ClassTransformation(FixedPropensity(probabilities, classes)).fit(X, [0, 0], [0, 1])
    scores = model.predict(X[:0])
    assert scores.shape == (0,)
    if len(classes) == 2:
        assert scores.dtype == np.float32
    with pytest.raises(ValueError):
        model.predict(X)


def test_class_transformation_float32_parity():
    probabilities = np.array([[.1, .9], [.7, .3]], dtype=np.float32)
    model = ClassTransformation(FixedPropensity(probabilities, classes=[0, 1]))
    X = np.zeros((2, 1))
    result = model.fit(X, [0, 0], [0, 1]).predict(X)
    np.testing.assert_array_equal(result, 2 * probabilities[:, 1] - 1)


def test_class_transformation_probability_order():
    X = pd.DataFrame({"x": [0, 1]}, index=[7, 3])
    model = ClassTransformation(FixedPropensity([[.75, .25], [0., 1.]], classes=[1, 0]))
    model.fit(X, [0, 0], [0, 1])
    np.testing.assert_allclose(model.predict(X), [.5, -1.])


@pytest.mark.parametrize("classes,probabilities", [
    ([1, 1], [[.5, .5], [.5, .5]]),
    ([2], [[1.], [1.]]),
    ([0, 1], [[.5, .5]]),
    ([0, 1], [[1.], [1.]]),
    ([0, 1], [[1., 0.], [np.nan, 1.]]),
    ([0, 1], [[1.1, -.1], [.5, .5]]),
    ([0, 1], [[.3, .3], [.5, .5]]),
    ([0, 1], pd.DataFrame([[1., 0.], [0., 1.]], index=[1, 0])),
])
def test_class_transformation_invalid_predictions(classes, probabilities):
    X = pd.DataFrame({"x": [0, 1]})
    model = ClassTransformation(FixedPropensity(probabilities, classes)).fit(X, [0, 0], [0, 1])
    with pytest.raises(ValueError):
        model.predict(X)


class TargetRecorder:
    def fit(self, X, y, sample_weight=None):
        self.target_ = y
        self.weights_ = sample_weight
        return self


@pytest.mark.parametrize("p,y,expected", [
    (1e-310, [0, 1e-310], [0, 1]),
    (1e-310, [1, 0], [-1, 0]),
    (1e-310, np.array([0, 1e-310], dtype=object), [0, 1]),
    (1e-310, [0, -1e-310], [0, -1]),
    (np.nextafter(1., 0.), [2.**-53, 0], [-1, 0]),
    (.5, np.array([255, 1], dtype=np.uint8), [-510, 2]),
    (.5, np.array([-128, 1], dtype=np.int8), [256, 2]),
])
def test_transformed_outcome_uses_assigned_probability(p, y, expected):
    model = ClassTransformationReg(TargetRecorder(), propensity_val=p)
    with np.errstate(over="raise", invalid="raise"):
        model.fit([[0], [1]], y, [0, 1])
    np.testing.assert_array_equal(model.estimator_.target_, expected)


def test_transformed_outcome_overflow_before_regression():
    model = ClassTransformationReg(TargetRecorder(), propensity_val=1e-310)
    with pytest.raises(ValueError, match="transformed outcome"):
        model.fit([[0], [1]], [0, 1], [0, 1])


@pytest.mark.parametrize("dtype", [np.float32, np.float64, np.longdouble])
def test_transformed_outcome_row_probabilities(dtype):
    index = [7, 3]
    X = pd.DataFrame({"x": [0, 1]}, index=index)
    gap = np.finfo(dtype).eps
    probabilities = np.array([[1 - gap, gap], [.25, .75]], dtype=dtype)
    propensity = FixedPropensity(probabilities, classes=[1, 0])
    weights = pd.Series([2, 5], index=index)
    y = pd.Series(np.array([gap, 1 + gap], dtype=dtype), index=index)
    model = ClassTransformationReg(TargetRecorder(), propensity_estimator=propensity)
    model.fit(X, y, [0, 1], estimator_fit_params={"sample_weight": weights})
    np.testing.assert_array_equal(model.estimator_.target_, np.array([-1, 4 * (1 + gap)]))
    np.testing.assert_array_equal(model.estimator_.weights_, weights)


@pytest.mark.parametrize("dtype,p", [(np.float16, .9999), (np.float32, .99999999)])
def test_transformed_outcome_preserves_constant_precision(dtype, p):
    model = ClassTransformationReg(DummyRegressor(), propensity_val=np.float64(p))
    model.fit([[0], [0]], [0, 1], np.array([0, 1], dtype=dtype))
    np.testing.assert_allclose(model.predict([[0]]), .5 / p)


@pytest.mark.skipif(
    np.finfo(np.longdouble).eps == np.finfo(float).eps,
    reason="No extended precision"
)
def test_transformed_outcome_extended_precision_constant():
    p = np.longdouble(1) - np.finfo(np.longdouble).eps
    model = ClassTransformationReg(DummyRegressor(), propensity_val=p)
    model.fit([[0], [0]], [0, 1], [0, 1])
    assert model.predict_propensity([[0]]) == p
    np.testing.assert_allclose(model.predict([[0]]), .5 / p)


def test_transformed_outcome_failed_refit_invalidates_predictions():
    X = np.zeros((2, 1))
    propensity = FixedPropensity([[.5, .5], [.5, .5]])
    model = ClassTransformationReg(DummyRegressor(), propensity_estimator=propensity)
    model.fit(X, [0, 1], [0, 1])
    propensity.probabilities = [[.5, .4], [.5, .5]]
    with pytest.raises(ValueError, match="sum to one"):
        model.fit(X, [1, 0], [1, 0])
    propensity.probabilities = [[.3, .7], [.3, .7]]
    for predict in (model.predict, model.predict_propensity):
        with pytest.raises(NotFittedError):
            predict(X)
    model.fit(X, [0, 1], [0, 1])
    np.testing.assert_allclose(model.predict_propensity(X), .3)
    np.testing.assert_allclose(model.predict(X), .5 / .3)


@pytest.mark.parametrize("dtype", [np.float16, np.float32])
def test_transformed_outcome_rounded_probabilities(dtype):
    X = np.zeros((2, 1))
    probabilities = np.array([[.3, .7], [.3, .7]], dtype=dtype)
    model = ClassTransformationReg(
        DummyRegressor(), propensity_estimator=FixedPropensity(probabilities)
    )
    model.fit(X, [0, 1], [0, 1])
    np.testing.assert_array_equal(model.predict_propensity(X), probabilities[:, 0])
    np.testing.assert_allclose(model.predict(X), .5 / float(probabilities[0, 0]))
    probabilities[0, 1] = .69
    np.testing.assert_array_equal(model.predict_propensity(X), probabilities[:, 0])
    model.propensity_estimator_.probabilities[0, 1] = .69
    with pytest.raises(ValueError, match="sum to one"):
        model.predict_propensity(X)


@pytest.mark.parametrize("column", ["y", "treatment"])
def test_transformed_outcome_rejects_broadcasting(column):
    y = np.array([0, 1])
    treatment = np.array([1, 0])
    if column == "y":
        y = y[:, None]
    else:
        treatment = treatment[:, None]
    model = ClassTransformationReg(DummyRegressor(), propensity_val=.5)
    with pytest.raises(ValueError, match="one-dimensional"):
        model.fit([[0], [1]], y, treatment)


@pytest.mark.parametrize("hidden", [2., 20.])
def test_transformed_outcome_rejects_masked_y(hidden):
    y = np.ma.array([1., 1., 1., hidden], mask=[False, False, False, True])
    model = ClassTransformationReg(DummyRegressor(), propensity_val=.5)
    with pytest.raises(ValueError, match="y .*masked"):
        model.fit(np.zeros((4, 1)), y, [0, 0, 1, 1])


@pytest.mark.parametrize("values", [[0, 0, 0, 0], [0, 0, 0, 1], [0, 0, 1, 1]])
def test_transformed_outcome_rejects_masked_treatment(values):
    treatment = np.ma.array(values, mask=[False, False, False, True])
    model = ClassTransformationReg(DummyRegressor(), propensity_val=.5)
    with pytest.raises(ValueError, match="treatment .*masked"):
        model.fit(np.zeros((4, 1)), [0, 1, 1, 1], treatment)


@pytest.mark.parametrize("vector", [np.array, pd.Series, np.ma.array])
def test_transformed_outcome_accepts_unmasked_vectors(vector):
    model = ClassTransformationReg(DummyRegressor(), propensity_val=.5)
    model.fit(np.zeros((4, 1)), vector([1., 2., 3., 4.]), vector([0, 0, 1, 1]))
    np.testing.assert_allclose(model.predict([[0]]), [2.])


def test_transformed_outcome_uses_treatment_class():
    X = np.zeros((4, 1))
    propensity = FixedPropensity(np.tile([.25, .75], (4, 1)))
    model = ClassTransformationReg(DummyRegressor(), propensity_estimator=propensity)
    model.fit(X, [1, 1, 1, 0], [1, 0, 0, 0])
    np.testing.assert_allclose(model.predict_propensity(X), .25)
    np.testing.assert_allclose(model.predict(X), 1 / 3)


@pytest.mark.parametrize("p", [-.1, 0, 1, 1.1, np.nan, np.inf, [.5, .5]])
def test_transformed_outcome_invalid_constant(p):
    model = ClassTransformationReg(DummyRegressor(), propensity_val=p)
    with pytest.raises(ValueError, match="propensity"):
        model.fit([[0], [1]], [0, 1], [0, 1])


@pytest.mark.parametrize("options", [
    {"propensity_val": None}, {"propensity_estimator": LogisticRegression()}
])
def test_transformed_outcome_rechecks_sources_after_set_params(options):
    model = ClassTransformationReg(DummyRegressor(), propensity_val=.5).set_params(**options)
    with pytest.raises(ValueError, match="propensity_val.*propensity_estimator"):
        model.fit([[0], [1]], [0, 1], [0, 1])


@pytest.mark.parametrize("probabilities, classes", [
    ([[.5, .5], [.5, .5]], None),
    ([[.5, .5], [.5, .5]], [1, 2]),
    ([[.5, .5], [.5, .5]], [1, 1]),
    ([[.5, .5]], [0, 1]),
    ([[.5], [.5]], [0, 1]),
    ([[.5, np.nan], [.5, .5]], [0, 1]),
    ([[0., 1.], [.5, .5]], [0, 1]),
    ([[.5, .5], [1., 0.]], [0, 1]),
    ([[.4, .3], [.5, .5]], [0, 1]),
    (pd.DataFrame([[.5, .5], [.5, .5]], index=[1, 0]), [0, 1]),
])
def test_transformed_outcome_invalid_classifier_output(probabilities, classes):
    X = pd.DataFrame({"x": [0, 1]})
    propensity = FixedPropensity(np.asarray([[.5, .5], [.5, .5]]))
    model = ClassTransformationReg(DummyRegressor(), propensity_estimator=propensity)
    model.fit(X, [0, 1], [0, 1])
    for classifier in (propensity, model.propensity_estimator_):
        if classes is None:
            del classifier.classes_
        else:
            classifier.classes_ = np.asarray(classes)
        classifier.probabilities = probabilities
    with pytest.raises(ValueError):
        model.predict_propensity(X)
    with pytest.raises(ValueError):
        model.fit(X, [0, 1], [0, 1])


def test_predict_propensity_on_new_samples():
    X_train = [[-2], [-1], [1], [2]]
    treatment = [0, 0, 1, 1]
    y = [2., 4., 3., 1.]
    X_test = [[0.5], [-0.5]]

    constant = ClassTransformationReg(LinearRegression(), propensity_val=0.3)
    assert constant.fit(X_train, y, treatment).predict_propensity(X_test) == 0.3

    estimated = ClassTransformationReg(
        LinearRegression(), propensity_estimator=LogisticRegression()
    )
    expected = LogisticRegression().fit(X_train, treatment).predict_proba(X_test)[:, 1]
    np.testing.assert_allclose(
        estimated.fit(X_train, y, treatment).predict_propensity(X_test),
        expected
    )


@pytest.mark.parametrize(
    "method", ["dummy", "treatment_interaction", "vanilla", "ddr_control", "ddr_treatment"]
)
def test_weighted_treatment_and_control_predictions(method):
    X = np.zeros((4, 1))
    treatment = np.array([0, 1, 0, 1])
    y = np.array([1.5, 3., 3.5, 7.])
    weights = np.array([1, 3, 3, 1])
    if method in ("dummy", "treatment_interaction"):
        model = SoloModel(LinearRegression(), method=method)
        model.fit(X, y, treatment, estimator_fit_params={"sample_weight": weights})
    else:
        model = TwoModels(LinearRegression(), LinearRegression(), method=method)
        model.fit(X, y, treatment,
                  estimator_trmnt_fit_params={"sample_weight": weights[treatment == 1]},
                  estimator_ctrl_fit_params={"sample_weight": weights[treatment == 0]})

    # Identical features leave each group's weighted mean as its prediction.
    np.testing.assert_allclose(model.predict(X[:2]), [1., 1.])
    np.testing.assert_allclose(model.ctrl_preds_, [3., 3.])
    np.testing.assert_allclose(model.trmnt_preds_, [4., 4.])


def test_classtransformation_uses_weights_for_transformed_labels():
    model = ClassTransformation(DummyClassifier(strategy="prior"))
    X = np.zeros((4, 1))
    # The transformed labels are [1, 0, 1, 1], giving a weighted prior of 3/5.
    model.fit(X, [0, 1, 1, 1], [0, 0, 1, 1], estimator_fit_params={"sample_weight": [1, 2, 1, 1]})
    np.testing.assert_allclose(model.predict(X[:2]), [0.2, 0.2])


@pytest.mark.parametrize("method", ["ddr_control", "ddr_treatment"])
def test_ddr_rejects_sparse_features(method):
    X = np.arange(4).reshape(-1, 1)
    y = np.array([1.5, 2.5, 0.5, 3.5])
    treatment = np.array([0, 1, 0, 1])
    model = TwoModels(LinearRegression(), LinearRegression(), method=method)

    with pytest.raises(TypeError, match="numpy.ndarray or pandas.DataFrame"):
        model.fit(csr_matrix(X), y, treatment)
    model.fit(X, y, treatment)
    with pytest.raises(TypeError, match="numpy.ndarray or pandas.DataFrame"):
        model.predict(csr_matrix(X))


@pytest.mark.parametrize("role", ["classifier", "regressor", "propensity"])
def test_transformations_propagate_clone_errors(role):
    base = DummyRegressor if role == "regressor" else DummyClassifier

    class CopiesParameter(base):
        def __init__(self, options=()):
            super().__init__()
            self.options = list(options)

    X = np.arange(4).reshape(-1, 1)
    y, treatment = [0, 1, 0, 0], [0, 1, 0, 1]
    template = CopiesParameter().fit(X, y)
    if role == "classifier":
        model = ClassTransformation(template)
    elif role == "regressor":
        model = ClassTransformationReg(template, propensity_val=.5)
    else:
        model = ClassTransformationReg(DummyRegressor(), propensity_estimator=template)

    # Falling back to deepcopy here would silently carry over fitted state.
    with pytest.raises(RuntimeError, match="options"):
        model.fit(X, y, treatment)


@pytest.mark.parametrize("regression", [False, True])
def test_transformations_isolate_shared_estimators(regression):
    X = np.arange(4).reshape(-1, 1)
    y = np.array([0, 1, 0, 0])
    treatment = np.array([0, 1, 0, 1])
    if regression:
        outcome = DummyRegressor()
        propensity = DummyClassifier()
        models = [
            ClassTransformationReg(outcome, propensity_estimator=propensity)
            for _ in range(2)
        ]
    else:
        outcome = DummyClassifier()
        models = [ClassTransformation(outcome) for _ in range(2)]

    first, second = models
    first.fit(X, y, treatment)
    second.fit(X, 1 - y, treatment)
    np.testing.assert_allclose(first.predict(X), .5)
    np.testing.assert_allclose(second.predict(X), -.5)
    assert first.estimator is second.estimator is outcome
    assert first.estimator_ is not second.estimator_
    assert not hasattr(outcome, "constant_" if regression else "classes_")
    if regression:
        assert not hasattr(propensity, "classes_")
        assert first.propensity_estimator_ is not second.propensity_estimator_
        second.fit(X, y, [0, 0, 0, 1])
        np.testing.assert_allclose(first.predict_propensity(X), .5)
        np.testing.assert_allclose(second.predict_propensity(X), .25)


@pytest.mark.parametrize("indexed", [False, True])
def test_class_transformation_preserves_features(indexed):
    X = np.arange(8., 12.)[:, None]
    if indexed:
        X = pd.DataFrame(X, index=[7, 4, 6, 2])
    original = X.copy()
    y, treatment = [0, 1, 0, 0], [0, 1, 0, 1]

    def model(copy):
        return ClassTransformation(Pipeline([
            ("scale", StandardScaler(copy=copy)), ("clf", LogisticRegression())
        ]))

    expected = model(True).fit(original, y, treatment).predict(original)
    actual = model(False).fit(X, y, treatment)
    np.testing.assert_array_equal(X, original)
    np.testing.assert_allclose(actual.predict(X), expected)
    np.testing.assert_array_equal(X, original)


def test_class_transformation_rejects_prefit_template_and_failed_refit():
    X = [[0], [1], [2], [3]]
    y, treatment = [0, 1, 0, 0], [0, 1, 0, 1]
    model = ClassTransformation(LogisticRegression().fit(X, y))
    with pytest.raises(NotFittedError):
        model.predict(X)
    model.fit(X, y, treatment)
    with pytest.raises(ValueError):
        model.fit(X, y, treatment, estimator_fit_params={"sample_weight": [1, 1]})
    with pytest.raises(NotFittedError):
        model.predict(X)


@pytest.mark.parametrize("model", [
    ClassTransformation(DummyClassifier()),
    ClassTransformationReg(DummyRegressor(), propensity_val=.5),
    ClassTransformationReg(DummyRegressor(), propensity_estimator=DummyClassifier()),
])
def test_transformation_init_only_stores_parameters(model):
    assert vars(model).keys() == model.get_params(deep=False).keys()


@pytest.mark.parametrize("model", [
    ClassTransformation(DecisionTreeClassifier(random_state=0)),
    ClassTransformationReg(DecisionTreeRegressor(random_state=0), propensity_val=.5),
    ClassTransformationReg(DecisionTreeRegressor(random_state=0),
                           propensity_estimator=DummyClassifier(strategy="prior")),
])
def test_transformation_grid_search_refits_selected_depth(model):
    # Both folds have both arms. Only the middle segment benefits.
    X = pd.DataFrame({"segment": np.tile([0, 1, 2], 4)})
    treatment = pd.Series(np.tile([0, 0, 0, 1, 1, 1], 2))
    y = pd.Series(np.tile([1, 0, 1, 0, 1, 0], 2))
    pipe = Pipeline([("scale", StandardScaler()), ("model", model)])
    depth = "model__estimator__max_depth"
    scorer = make_uplift_scorer("qini_auc_score", treatment)
    search = GridSearchCV(pipe, {depth: [1, 2]}, scoring=scorer, cv=2, error_score="raise")
    search.fit(X, y, model__treatment=treatment)

    assert search.best_params_[depth] == 2
    fitted = search.best_estimator_["model"].estimator_
    assert fitted.max_depth == fitted.tree_.max_depth == search.best_params_[depth]


@pytest.mark.parametrize("kind", ["ct", "constant", "estimated"])
def test_transformations_load_pre_clone_fitted_state(kind):
    X = np.arange(4).reshape(-1, 1)
    if kind == "ct":
        model = ClassTransformation(DummyClassifier())
    elif kind == "constant":
        model = ClassTransformationReg(DummyRegressor(), propensity_val=.5)
    else:
        model = ClassTransformationReg(DummyRegressor(), propensity_estimator=DummyClassifier())
    model.fit(X, [0, 1, 0, 0], [0, 1, 0, 1])
    expected = model.predict(X)
    # Earlier versions fitted the constructor arguments in place.
    model.estimator = model.__dict__.pop("estimator_")
    if kind != "ct":
        model.propensity_estimator = model.__dict__.pop("propensity_estimator_")
    restored = pickle.loads(pickle.dumps(model))
    np.testing.assert_allclose(restored.predict(X), expected)
    assert restored.estimator_ is not restored.estimator
    if kind != "ct":
        np.testing.assert_allclose(restored.predict_propensity(X), .5)
    if kind == "estimated":
        assert restored.propensity_estimator_ is not restored.propensity_estimator
    restored.fit(X, [1, 0, 1, 1], [0, 1, 0, 1])
    np.testing.assert_allclose(restored.predict(X), -expected)


def test_class_transformation_rejects_masked_class_label():
    X = [[0], [1]]
    classifier = FixedPropensity([[1.], [1.]])
    classifier.classes_ = np.ma.array([1], mask=[True])
    model = ClassTransformation(classifier).fit(X, [0, 1], [0, 1])
    with pytest.raises(ValueError, match="classes_"):
        model.predict(X)

    model.estimator_.classes_.mask[0] = False
    np.testing.assert_array_equal(model.predict(X), [1., 1.])


@pytest.mark.parametrize("legacy", [False, True])
def test_class_transformation_requires_fitted_class_labels(legacy):
    classifier = FixedPropensity([[.4, .6], [.6, .4]])
    del classifier.classes_
    X = [[0], [1]]
    model = ClassTransformation(classifier).fit(X, [0, 0], [0, 1])
    if legacy:
        model.estimator = model.__dict__.pop("estimator_")
        model = pickle.loads(pickle.dumps(model))
    with pytest.raises(ValueError, match="classes_"):
        model.predict(X)
