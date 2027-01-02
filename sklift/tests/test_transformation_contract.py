"""Public fit and prediction contracts for the two outcome transformations."""

import pickle
from decimal import Decimal
from fractions import Fraction

import numpy as np
import pandas as pd
import pytest
from numpy.testing import assert_allclose, assert_array_equal
from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.exceptions import NotFittedError
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.validation import check_is_fitted

from sklift.metrics import qini_curve, uplift_curve
from sklift.models import ClassTransformation, ClassTransformationReg


def test_class_transformation_balanced_trial():
    # Randomized 50/50 assignment, one common feature vector. The treated
    # response rate is 3/4 and the control response rate is 1/2.
    X = np.zeros((8, 1))
    treatment = [0, 1, 1, 0, 1, 0, 0, 1]
    y = [0, 1, 1, 1, 0, 1, 0, 1]
    model = ClassTransformation(DummyClassifier(strategy="prior")).fit(X, y, treatment)
    assert_allclose(model.estimator_.predict_proba(X)[:, 1], 5 / 8)
    assert_allclose(model.predict(X), .25)


@pytest.fixture(params=["binary", "known", "estimated"])
def trial(request):
    rng = np.random.RandomState(462)
    X = rng.normal(size=(96, 3))
    if request.param == "binary":
        model = ClassTransformation(LogisticRegression())
        treatment = rng.permutation(np.repeat([0, 1], 48))
        y = (X[:, 0] + treatment * X[:, 1] > 0).astype(int)
    else:
        if request.param == "known":
            model = ClassTransformationReg(LinearRegression(), propensity_val=.25)
            treatment = rng.permutation(np.repeat([0, 1], [72, 24]))
        else:
            model = ClassTransformationReg(
                LinearRegression(), propensity_estimator=LogisticRegression()
            )
            treatment = rng.binomial(1, .5 + .2 * np.tanh(X[:, 0]))
        y = X[:, 0] + treatment * (1.5 - X[:, 1]) + rng.normal(size=len(X))
    return model, X, y, treatment


def test_weighted_transformation(trial):
    model, X, y, treatment = trial
    weights = np.arange(len(y)) % 4 + 1
    original = weights.copy()
    assert model.fit(X, y, treatment, estimator_fit_params={"sample_weight": weights}) is model
    assert_array_equal(weights, original)
    assert model.estimator_ is not model.estimator
    with pytest.raises(NotFittedError):
        check_is_fitted(model.estimator)

    test = X[::-3]
    if isinstance(model, ClassTransformation):
        labels = np.where(treatment, y, 1 - y)
        reference = LogisticRegression().fit(X, labels, sample_weight=weights)
        expected = 2 * reference.predict_proba(test)[:, 1] - 1
    else:
        if model.propensity_estimator is None:
            p = .25
            assert model.predict_propensity(test) == p
        else:
            # estimator_fit_params applies only to the outcome regressor.
            propensity = LogisticRegression().fit(X, treatment)
            p = propensity.predict_proba(X)[:, 1]
            assert_allclose(model.predict_propensity(test), propensity.predict_proba(test)[:, 1])
            with pytest.raises(NotFittedError):
                check_is_fitted(model.propensity_estimator)
        target = np.where(treatment, y / p, -y / (1 - p))
        reference = LinearRegression().fit(X, target, sample_weight=weights)
        expected = reference.predict(test)
    assert model.predict(test).shape == (len(test),)
    assert_allclose(model.predict(test), expected)
    assert_allclose(pickle.loads(pickle.dumps(model)).predict(test), expected)


def test_transformation_pipeline_and_refit(trial):
    model, X, y, treatment = trial
    pipe = Pipeline([("scale", StandardScaler()), ("model", model)])
    test = X[-12:]
    X, y, treatment = X[:-12], y[:-12], treatment[:-12]
    pipe.fit(X, y, model__treatment=treatment)
    scaler = StandardScaler().fit(X)
    direct = clone(model).fit(scaler.transform(X), y, treatment)
    before = pipe.predict(test)
    assert_allclose(before, direct.predict(scaler.transform(test)))

    fresh = clone(pipe)
    with pytest.raises(NotFittedError):
        fresh.predict(test)
    changed = 1 - y if isinstance(model, ClassTransformation) else -y
    pipe.fit(X, changed, model__treatment=treatment)
    fresh.fit(X, changed, model__treatment=treatment)
    assert not np.allclose(before, pipe.predict(test))
    assert_allclose(pipe.predict(test), fresh.predict(test))


def test_transformation_rejects_invalid_inputs(trial):
    model, X, y, treatment = trial
    with pytest.raises(ValueError):
        model.fit(X, y, treatment[:-1])
    with pytest.raises(ValueError):
        model.fit(X, y, np.zeros_like(treatment))
    with pytest.raises(ValueError):
        model.fit(pd.DataFrame(X), pd.Series(y).iloc[::-1], treatment)
    with pytest.raises(ValueError):
        model.fit(X, y, treatment, estimator_fit_params={"sample_weight": np.ones(len(y) - 1)})
    model.fit(X, y, treatment)
    with pytest.raises(ValueError):
        model.predict(X[:, :-1])
    if isinstance(model, ClassTransformation):
        with pytest.raises(ValueError):
            model.fit(X, y + .5, treatment)
    else:
        model.set_params(propensity_val=1., propensity_estimator=None)
        with pytest.raises(ValueError, match="propensity_val"):
            model.fit(X, y, treatment)


class _FixedRegressor(LinearRegression):
    def __init__(self, predictions):
        super().__init__()
        self.predictions = predictions

    def predict(self, X):
        return self.predictions


def _fit_regressor(predictions):
    X = pd.DataFrame({"x": [0., 0., 1., 1.]}, index=[17, 9, 45, 3])
    model = ClassTransformationReg(_FixedRegressor(predictions), propensity_val=.5)
    return model.fit(X, [0., 1., 0., 3.], [0, 1, 0, 1])


@pytest.mark.parametrize("output", [
    pd.Series([1., 3.], index=[17, 45]),
    pd.DataFrame({"effect": [1., 3.]}, index=[17, 45]),
    pd.Series([1., 3.], index=[17, 17], dtype="Float64"),
    np.array([1., 3.], dtype=np.float32),
    np.array([[1.], [3.]]),
    np.array([1., np.finfo(np.longdouble).max], dtype=np.longdouble),
    [1., 3.],
    np.array([Decimal("1e400"), Fraction(1, 3)], dtype=object),
    np.array([np.bool_(True), False], dtype=object),
])
def test_regression_preserves_prediction_format(output):
    index = output.index if isinstance(output, (pd.Series, pd.DataFrame)) else [17, 45]
    X = pd.DataFrame({"x": [0., 1.]}, index=index)
    model = _fit_regressor(output)
    result = model.predict(X)
    assert result is model.estimator_.predictions
    assert_array_equal(result, output)


@pytest.mark.parametrize("output", [
    pd.Series([3., 1.], index=[45, 17]),
    pd.DataFrame({"effect": [1., 3.]}, index=[17, 46]),
    pd.Series([1., 3.], index=[17, 17]),
])
def test_regression_rejects_misaligned_predictions(output):
    X = pd.DataFrame({"x": [0., 1.]}, index=[17, 45])
    with pytest.raises(ValueError, match="indices"):
        _fit_regressor(output).predict(X)


@pytest.mark.parametrize("output", [
    [Decimal("Inf"), 1], np.array([np.timedelta64(1, "D"), 1], dtype=object),
    1., [1.], [1., 2., 3.], np.ones((2, 2)), np.ones((2, 1, 1)),
    [1., np.nan], [1., np.inf], [1., -np.inf], ["1", "3"], [1., 3j],
    [np.ma.array([1.], mask=True), np.array([3.])],
    np.ma.array([1., 3.], mask=[False, True]), np.array([1., None], dtype=object),
])
def test_regression_rejects_invalid_predictions(output):
    X = pd.DataFrame({"x": [0., 1.]})
    with pytest.raises(ValueError, match="prediction|inconsistent|finite"):
        _fit_regressor(output).predict(X)


@pytest.mark.parametrize("value", [
    10**400,
    Decimal("1e400"),
    Fraction(3, 2),
    np.finfo(np.longdouble).max,
])
def test_regression_predictions_are_valid_curve_scores(value):
    X = pd.DataFrame({"x": [0., 0., 1., 1.]}, index=[17, 9, 45, 3])
    predictions = np.array([value, 1, 0, -1], dtype=object)
    model = _fit_regressor(predictions)
    result = model.predict(X)
    assert result is model.estimator_.predictions
    assert_array_equal(result, predictions)

    y, t = [1, 0, 1, 0], [1, 1, 0, 0]
    for metric in (qini_curve, uplift_curve):
        for strategy in ("overall", "by_group"):
            expected = metric(y, [3, 2, 1, 0], t, strategy=strategy)
            assert_array_equal(metric(y, result, t, strategy=strategy), expected)


@pytest.mark.parametrize("value", [
    np.nan, np.inf, -np.inf, np.longdouble("NaN"), Decimal("Infinity"),
    Decimal("NaN"), np.timedelta64(1, "D"), np.complex128(2), pd.NA,
])
def test_regression_and_curves_reject_nonfinite_or_nonreal_scores(value):
    X = pd.DataFrame({"x": [0., 0., 1., 1.]}, index=[17, 9, 45, 3])
    predictions = np.array([value, 1, 0, -1], dtype=object)
    model = _fit_regressor(predictions)
    with pytest.raises(ValueError, match="finite real"):
        model.predict(X)

    for metric in (qini_curve, uplift_curve):
        for strategy in ("overall", "by_group"):
            with pytest.raises(ValueError, match="finite real"):
                metric([1, 0, 1, 0], predictions, [1, 1, 0, 0], strategy=strategy)
