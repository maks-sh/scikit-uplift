import numpy as np
import pandas as pd
import pytest
from sklearn import config_context
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

from sklift.models import ClassTransformation, ClassTransformationReg


@pytest.fixture
def training_rows():
    X = pd.DataFrame({"x": [0., 1., 3., 5.]}, index=[10, 20, 30, 40])
    weights = pd.Series([1., 9., 1., 1.], index=X.index)
    return X, [0, 1, 1, 0], [0, 0, 1, 1], weights


@pytest.mark.parametrize("regression", [False, True])
@pytest.mark.parametrize("nested", [False, True])
def test_transformation_training_weights(training_rows, regression, nested):
    X, y, treatment, weights = training_rows
    outcome = DummyRegressor() if regression else DummyClassifier()
    key = "sample_weight"
    if nested:
        outcome = Pipeline([("inner", Pipeline([("model", outcome)]))])
        key = "inner__model__sample_weight"
    model = (ClassTransformationReg(outcome, propensity_val=.5) if regression
             else ClassTransformation(outcome))

    def fit(w):
        return model.fit(X, y, treatment, estimator_fit_params={key: w})

    # Moving weight 9 from row 20 to row 30 flips the effect's sign.
    expected = -4 / 3 if regression else -2 / 3
    np.testing.assert_allclose(fit(weights.to_numpy()).predict(X), expected)
    np.testing.assert_allclose(fit(weights).predict(X), expected)
    previous = model.estimator_
    with pytest.raises(ValueError, match="indices"):
        fit(weights.iloc[::-1])
    assert model.estimator_ is previous
    np.testing.assert_allclose(model.predict(X), expected)
    np.testing.assert_allclose(fit(weights.to_numpy()[::-1]).predict(X), -expected)


@pytest.mark.parametrize("regression", [False, True])
def test_transformation_weight_index_uses_indexed_target(training_rows, regression):
    X, y, treatment, weights = training_rows
    y = pd.Series(y, index=[2, 2, 1, 1])
    weights.index = y.index
    model = (ClassTransformationReg(DummyRegressor(), propensity_val=.5) if regression
             else ClassTransformation(DummyClassifier()))
    model.fit(X.to_numpy(), y, treatment, {"sample_weight": weights})
    with pytest.raises(ValueError, match="indices"):
        model.fit(X.to_numpy(), y, treatment, {"sample_weight": weights.iloc[::-1]})


def test_misaligned_weights_precede_propensity_refit(training_rows, monkeypatch):
    X, y, treatment, weights = training_rows
    model = ClassTransformationReg(DummyRegressor(), propensity_estimator=DummyClassifier())
    model.fit(X, y, treatment)
    previous = model.propensity_estimator_

    def unexpected_fit(*args, **kwargs):
        pytest.fail("Propensity estimation started with misaligned weights")

    monkeypatch.setattr(DummyClassifier, "fit", unexpected_fit)
    with pytest.raises(ValueError, match="indices"):
        model.fit(X, X["x"] / 2, treatment, {"sample_weight": weights.iloc[::-1]})
    assert model._type_of_target == "binary"
    assert model.propensity_estimator_ is previous
    np.testing.assert_allclose(model.predict(X), 0.)


@pytest.mark.parametrize("regression", [False, True])
@pytest.mark.parametrize("preprocessing", [False, True])
def test_nested_transformation_weight_alias(training_rows, regression, preprocessing):
    pytest.importorskip("sklearn", minversion="1.4")
    X, y, treatment, weights = training_rows
    with config_context(enable_metadata_routing=True):
        outcome = DummyRegressor() if regression else DummyClassifier()
        if preprocessing:
            scaler = StandardScaler().set_fit_request(sample_weight="cost")
            pipe = make_pipeline(make_pipeline(scaler), outcome)
        else:
            outcome.set_fit_request(sample_weight="cost")
            pipe = make_pipeline(make_pipeline(outcome))
        model = (ClassTransformationReg(pipe, propensity_val=.5) if regression
                 else ClassTransformation(pipe))
        model.fit(X, y, treatment, {"cost": weights})
        with pytest.raises(ValueError, match="indices"):
            model.fit(X, y, treatment, {"cost": weights.iloc[::-1]})


def test_transformation_validation_weights_have_their_own_index(training_rows):
    pytest.importorskip("sklearn", minversion="1.4")
    X, y, treatment, weights = training_rows

    class WithValidation(DummyRegressor):
        def fit(self, X, y, sample_weight=None, sample_weight_val=None, eval_set=None):
            assert sample_weight_val.index.equals(eval_set.index)
            return super().fit(X, y, sample_weight=sample_weight)

    with config_context(enable_metadata_routing=True):
        reg = WithValidation().set_fit_request(
            sample_weight="train", sample_weight_val="sample_weight", eval_set=True)
        model = ClassTransformationReg(make_pipeline(reg), propensity_val=.5)
        options = {"train": weights, "sample_weight": weights.iloc[:2], "eval_set": X.iloc[:2]}
        model.fit(X, y, treatment, options)
        np.testing.assert_allclose(model.predict(X), -4 / 3)
        options["train"] = weights.iloc[::-1]
        with pytest.raises(ValueError, match="indices"):
            model.fit(X, y, treatment, options)


def test_direct_router_receives_its_own_weights_without_aliasing(training_rows):
    pytest.importorskip("sklearn", minversion="1.4")
    from sklearn.utils.metadata_routing import MetadataRouter

    class RoutedRegressor(DummyRegressor):
        def get_metadata_routing(self):
            return MetadataRouter(owner="RoutedRegressor").add_self_request(self)

        def fit(self, X, y, sample_weight=None, sample_weight_val=None):
            return super().fit(X, y, sample_weight=sample_weight)

    X, y, treatment, weights = training_rows
    with config_context(enable_metadata_routing=True):
        reg = RoutedRegressor().set_fit_request(sample_weight="sample_weight_val")
        model = ClassTransformationReg(reg, propensity_val=.5)
        model.fit(X, y, treatment, {"sample_weight_val": weights.iloc[:2]})
        with pytest.raises(ValueError, match="indices"):
            model.fit(X, y, treatment, {"sample_weight": weights.iloc[::-1]})
