"""Metadata that does not depend on observing individual treatment effects."""

import numpy as np
import pandas as pd
import pytest
from scipy.sparse import csr_matrix
from sklearn.base import clone, is_classifier, is_regressor
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.feature_extraction import FeatureHasher
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.tree import DecisionTreeClassifier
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


def _allow_nan(model):
    if hasattr(model, "__sklearn_tags__"):
        from sklearn.utils import get_tags
        return get_tags(model).input_tags.allow_nan
    return model._get_tags()["allow_nan"]


@pytest.mark.parametrize("method", ["vanilla", "ddr_control", "ddr_treatment"])
def test_tlearner_nan_features(method):
    X = np.arange(24.).reshape(8, 3)
    dirty = X.copy()
    dirty[0, 0] = np.nan
    y = [0, 1, 0, 1] * 2
    treatment = [0, 0, 1, 1] * 2
    # Decision trees gained NaN support after the minimum sklearn version.
    tree = DecisionTreeClassifier(max_depth=3, random_state=13)
    assert _allow_nan(TLearner(tree, method=method)) == _allow_nan(tree)
    template = tree if _allow_nan(tree) else HistGradientBoostingClassifier(max_iter=2)
    model = TLearner(template, method=method)
    assert _allow_nan(model)
    model.fit(dirty, y, treatment)
    assert np.isfinite(model.fit(X, y, treatment).predict(dirty)).all()


@pytest.mark.parametrize("model", [
    ClassTransformation(HistGradientBoostingClassifier(max_iter=2)),
    ClassTransformationReg(HistGradientBoostingRegressor(max_iter=2), propensity_val=.5),
    ClassTransformationReg(HistGradientBoostingRegressor(max_iter=2),
                           propensity_estimator=HistGradientBoostingClassifier(max_iter=2)),
    XLearner(
        HistGradientBoostingClassifier(max_iter=2), HistGradientBoostingRegressor(max_iter=2)
    ),
    XLearner(HistGradientBoostingClassifier(max_iter=2), HistGradientBoostingRegressor(max_iter=2),
             propensity_estimator=HistGradientBoostingClassifier(max_iter=2)),
])
def test_nan_tag_requires_all_feature_estimators(model):
    X = np.arange(48.).reshape(16, 3)
    X[::3, 0] = np.nan
    y = np.tile([0, 1], 8)
    treatment = np.tile([0, 0, 1, 1], 4)
    options = {}
    if isinstance(model, XLearner) and model.propensity_estimator is None:
        options["propensity"] = {0: .5, 1: .5}

    assert _allow_nan(model)
    fitted = clone(model).fit(X, y, treatment, **options)
    assert _allow_nan(fitted)
    assert np.isfinite(fitted.predict(X)).all()

    # Replace each template independently with a NaN-intolerant equivalent.
    for name, template in model.get_params(deep=False).items():
        if isinstance(template, HistGradientBoostingClassifier):
            replacement = LogisticRegression()
        elif isinstance(template, HistGradientBoostingRegressor):
            replacement = LinearRegression()
        else:
            continue
        incompatible = clone(model).set_params(**{name: replacement})
        assert not _allow_nan(incompatible)
        with pytest.raises(ValueError, match="NaN"):
            incompatible.fit(X, y, treatment, **options)


def test_tlearner_nan_tag_follows_all_templates():
    accepts = HistGradientBoostingClassifier()
    rejects = LogisticRegression()
    pipeline = make_pipeline(SimpleImputer(), rejects)
    assert _allow_nan(TLearner(pipeline)) == _allow_nan(pipeline)
    model = TLearner(accepts)
    assert _allow_nan(model)
    model.set_params(estimator={0: accepts, 1: clone(accepts)})
    assert _allow_nan(clone(model))
    for template in (rejects, {0: accepts, 1: rejects}, {}, {0: accepts, 1: object()}):
        model.set_params(estimator=template)
        assert not _allow_nan(model)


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
            np.testing.assert_allclose(
                model.predict_propensity(test),
                model.predict_propensity(rows)
            )
