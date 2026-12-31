"""Shared regression contracts for learners that impute or residualize outcomes."""

import numpy as np
import pandas as pd
import pytest
from sklearn.base import clone
from sklearn.dummy import DummyClassifier, DummyRegressor

from sklift.models import DRLearner, RLearner, XLearner


class DualRegressor(DummyRegressor):
    # This would also work as a classifier, but its tag selects the mean from predict.
    classes_ = np.array([0, 1])

    def predict_proba(self, X):
        return np.tile([.7, .3], (len(X), 1))


class LegacyRegressor:
    """Third-party regressor exposing only the pre-1.6 scikit-learn tag."""

    _estimator_type = "regressor"

    def get_params(self, deep=True):
        return {}

    def fit(self, X, y):
        self.mean_ = np.mean(y)
        return self

    def predict(self, X):
        return np.full(len(X), self.mean_)


@pytest.mark.parametrize("learner", [XLearner, RLearner, DRLearner])
@pytest.mark.parametrize("outcome", [DualRegressor(), LegacyRegressor()])
@pytest.mark.parametrize("values, expected", [
    ([0, 1], 1.),
    ([-2.50, 7.75], 10.25),
    ([-2.5, -2.5], 0.),
    (np.array([60000, 0], dtype=np.uint16), -60000.),
])
def test_outcome_estimator_selects_regression(learner, outcome, values, expected):
    X = np.arange(80)[:, None]
    model = clone(learner(outcome, DummyRegressor()))
    model.fit(X, np.tile(values, 40), np.tile([0, 7], 40), propensity={0: .5, 7: .5})
    np.testing.assert_array_equal(model.predict(X[:1]), [[expected]])


@pytest.mark.parametrize("learner", [RLearner, DRLearner])
def test_regression_folds_require_cv_rows_in_each_group(learner):
    X = np.arange(7)[:, None]
    y = np.arange(7) - 2.5
    groups = np.repeat([0, 1], [4, 3])
    model = learner(DummyRegressor(), DummyRegressor(), cv=3, random_state=7)
    model.fit(X, y, groups, propensity={0: .5, 1: .5})
    with pytest.raises(ValueError, match="cv"):
        model.fit(X[:-1], y[:-1], groups[:-1], propensity={0: .5, 1: .5})


@pytest.mark.parametrize("learner", [XLearner, RLearner, DRLearner])
def test_regression_rejects_invalid_outcomes_and_classifier_requires_binary(learner):
    X = np.arange(12)[:, None]
    y = np.arange(12) - 3.5
    groups = np.tile([0, 1], 6)
    p = {0: .5, 1: .5}
    model = learner(DummyRegressor(), DummyRegressor())
    for bad in (y.astype(str), y.astype(complex), y[:, None], np.ma.masked_less(y, 0), y * np.nan):
        with pytest.raises(ValueError, match="^y "):
            model.fit(X, bad, groups, propensity=p)
    with pytest.raises(ValueError, match="both 0 and 1"):
        model.set_params(outcome_estimator=DummyClassifier()).fit(X, y, groups, propensity=p)


@pytest.mark.parametrize("learner", [XLearner, RLearner, DRLearner])
@pytest.mark.parametrize("problem, error", [
    ("index", "indices"), ("width", "1D"), ("length", "inconsistent"), ("inf", "finite"),
])
def test_regression_outcome_predictions_follow_input_rows(learner, problem, error):
    class BadRegressor(DummyRegressor):
        def predict(self, X):
            values = np.ones(len(X))
            if problem == "index":
                return pd.Series(values, index=X.index[::-1])
            if problem == "width":
                return values[:, None]
            if problem == "length":
                return values[:-1]
            return values * np.inf

    X = pd.DataFrame({"x": np.arange(12)}, index=2**53 + np.arange(12))
    model = learner(BadRegressor(), DummyRegressor())
    with pytest.raises(ValueError, match=error):
        model.fit(X, np.arange(12) - 3.5, np.tile([0, 1], 6), propensity={0: .5, 1: .5})


@pytest.mark.parametrize("learner", [XLearner, RLearner, DRLearner])
def test_finite_outcomes_can_overflow_effect_targets(learner):
    limit = np.finfo(float).max
    model = learner(DummyRegressor(strategy="constant", constant=-limit), DummyRegressor())
    with pytest.raises(ValueError, match="Non-finite"):
        model.fit(
            np.zeros((8, 1)), np.full(8, limit), np.tile([0, 1], 4),
            propensity={0: .5, 1: .5}
        )
