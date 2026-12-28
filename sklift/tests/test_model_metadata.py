"""Metadata that does not depend on observing individual treatment effects."""

import numpy as np
import pandas as pd
import pytest
from scipy.sparse import csr_matrix
from sklearn.base import clone, is_classifier, is_regressor
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.feature_extraction import FeatureHasher
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.utils.validation import check_is_fitted

from sklift.models import (
    ClassTransformation, ClassTransformationReg, DRLearner, RLearner, SLearner,
    TLearner, XLearner,
)


@pytest.mark.parametrize("model", [
    SLearner(DummyClassifier()),
    TLearner(DummyClassifier()),
    XLearner(DummyClassifier(), DummyRegressor()),
    RLearner(DummyClassifier(), DummyRegressor()),
    DRLearner(DummyClassifier(), DummyRegressor()),
    ClassTransformation(DummyClassifier()),
    ClassTransformationReg(DummyRegressor(), propensity_val=.5),
])
def test_uplift_requires_an_observed_outcome(model):
    assert not is_classifier(model) and not is_regressor(model)
    if hasattr(model, "__sklearn_tags__"):
        from sklearn.utils import get_tags
        assert get_tags(model).target_tags.required
    else:
        assert model._get_tags()["requires_y"]


@pytest.mark.parametrize("template", [
    ClassTransformation(DummyClassifier()),
    ClassTransformationReg(DummyRegressor(), propensity_val=.5),
])
def test_transformation_feature_metadata(template):
    X = pd.DataFrame({"a": [1, 2, 3, 4], "b": [2, 3, 5, 6]})
    y, w = [0, 1, 0, 0], [0, 1, 0, 1]
    model = clone(template).fit(X, y, w)
    check_is_fitted(model)
    assert model.n_features_in_ == 2
    np.testing.assert_array_equal(model.feature_names_in_, ["a", "b"])
    assert not hasattr(clone(model), "n_features_in_")
    with pytest.raises(ValueError):
        model.predict(X[["b", "a"]])
    with pytest.raises(ValueError):
        model.predict(X[["a"]])
    for features in (X.to_numpy(), X.to_numpy().tolist(), csr_matrix(X)):
        model.fit(features, y, w)
        if isinstance(features, list):
            assert not hasattr(model, "n_features_in_")
        else:
            assert model.n_features_in_ == 2
        assert not hasattr(model, "feature_names_in_")
        assert model.predict(features).shape == (4,)


@pytest.mark.parametrize("regression", [False, True])
def test_transformation_accepts_variable_length_token_rows(regression):
    predictor = LinearRegression() if regression else LogisticRegression()
    pipeline = make_pipeline(FeatureHasher(n_features=8, input_type="string"), predictor)
    model = (ClassTransformationReg(pipeline, propensity_val=.5) if regression
             else ClassTransformation(pipeline))
    X = [["a"], ["b", "c"], ["a", "d", "c"], ["b"]]
    y, w = [0, 1, 0, 0], [0, 1, 0, 1]
    model.fit(X, y, w)
    assert not hasattr(model, "n_features_in_")
    test = [["a", "b"], ["c"]]
    assert np.isfinite(model.predict(test)).all()
    # Even an equal-length batch of tokens need not have a fixed width.
    model.fit([["a"], ["b"], ["c"], ["d"]], y, w)
    assert np.isfinite(model.predict(test)).all()


@pytest.mark.parametrize("regression", [False, True])
def test_transformation_accepts_one_dimensional_token_batches(regression):
    def pipeline(estimator):
        return make_pipeline(FeatureHasher(n_features=8, input_type="string"), estimator)

    classifier = pipeline(LogisticRegression())
    model = (ClassTransformationReg(pipeline(LinearRegression()), propensity_estimator=classifier)
             if regression else ClassTransformation(classifier))
    X = np.array([["a"], ["b"], ["c"], ["d"]], dtype=object)
    model.fit(X, [0, 1, 0, 0], [0, 1, 0, 1])
    assert model.n_features_in_ == 1
    rows = [["a", "b"], ["c"]]
    for test in (np.array(rows, dtype=object), pd.Series(rows)):
        np.testing.assert_allclose(model.predict(test), model.predict(rows))
        if regression:
            np.testing.assert_allclose(model.predict_propensity(test), model.predict_propensity(rows))
