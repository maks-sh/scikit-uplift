"""Check treatment contrasts against finite populations with known effects."""

import numpy as np
import pandas as pd
import pytest
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import StratifiedKFold

from sklift.models import DRLearner, RLearner, XLearner


class RecordedRegression(LinearRegression):
    def fit(self, X, y, sample_weight=None):
        self.rows_ = X.index.copy()
        self.targets_ = y.copy()
        self.weights_ = sample_weight
        return super().fit(X, y, sample_weight=sample_weight)


@pytest.mark.parametrize("counts", [[10, 10], [18, 2], [10, 2, 8]])
def test_x_imputation_and_blending_on_new_rows(counts):
    labels = ["C", "B", "A"][:len(counts)]
    arm = np.repeat(labels, counts)
    x = np.tile([-1., 1.], len(arm) // 2)
    X = pd.DataFrame({"x": x}, index=100 - np.arange(len(x)))
    y = 3 * x + (arm == "B") * (2 - x) - (arm == "A") * (3 + x)
    model = XLearner(DummyRegressor(), RecordedRegression(), control="C")
    model.fit(X, y, arm)
    test = pd.DataFrame({"x": [-2., .5, 2.]}, index=[12, 2, 8])
    p = pd.DataFrame({"B": [.5, .1, .8], "A": [.2, .4, .1]}, index=test.index)
    if len(labels) == 2:
        p = p[["B"]]
    p["C"] = 1 - p.sum(axis=1)
    pred = model.predict(test, propensity=p)
    np.testing.assert_array_equal(model.treatment_labels_, sorted(labels[1:]))
    for j, label in enumerate(sorted(labels[1:])):
        left, right = model.estimators_[label]
        control, active = arm == "C", arm == label
        np.testing.assert_array_equal(left.rows_, X.index[control])
        np.testing.assert_array_equal(right.rows_, X.index[active])
        np.testing.assert_allclose(left.targets_, y[active].mean() - y[control])
        np.testing.assert_allclose(right.targets_, y[active] - y[control].mean())
        # Each arm samples -1 and +1 equally. Its mean is its intercept.
        intercept = 2 if label == "B" else -3
        tau0 = intercept - 3 * test.x
        tau1 = intercept + 2 * test.x
        e = p[label] / (p["C"] + p[label])
        np.testing.assert_allclose(pred[:, j], e * tau0 + (1 - e) * tau1, atol=1e-12)


@pytest.mark.parametrize("binary", [True, False])
@pytest.mark.parametrize("arms", [2, 3])
@pytest.mark.parametrize("right_mean", [True, False])
@pytest.mark.parametrize("right_probability", [True, False])
def test_dr_conditional_expectation(binary, arms, right_mean, right_probability):
    # Every segment has exact arm proportions. Each block of four
    # observations realizes its arm mean with no sampling error.
    counts = [48, 16, 32][:arms]
    arm = np.tile(np.repeat(np.arange(arms), counts), 2)
    segment = np.repeat([0, 1], sum(counts))
    X = pd.DataFrame({"segment": segment}, index=3 * np.arange(len(arm)) + 2)
    rates = np.array([[.25, .75, .5], [.75, .5, .25]])[:, :arms]
    if binary:
        # Stratification by (arm, outcome) makes each fold's prior exact.
        rates[1] = rates[0]
        y = (np.arange(len(arm)) % 4 < 4 * rates[segment, arm]).astype(int)
        outcome = DummyClassifier(strategy="prior" if right_mean else "uniform")
        means = rates if right_mean else np.full_like(rates, .5)
    else:
        rates = 10 * rates - 4
        y = rates[segment, arm]
        outcome = LinearRegression() if right_mean else DummyRegressor(
            strategy="constant", constant=-2)
        means = rates if right_mean else np.full_like(rates, -2)
    true_p = np.array(counts) / sum(counts)
    p = true_p if right_probability else true_p[::-1]
    model = DRLearner(outcome, RecordedRegression(), cv=2, random_state=12)
    model.fit(X, y, arm, propensity=dict(enumerate(p)))
    pred = model.predict(pd.DataFrame({"segment": [0, 1]}))

    # Only the observed action gets an inverse-probability correction.
    scores = means[segment].copy()
    scores[np.arange(len(arm)), arm] += (y - means[segment, arm]) / p[arm]
    expected = means + (rates - means) * true_p / p
    for j in range(1, arms):
        target = model.estimators_[j].targets_
        np.testing.assert_allclose(target, scores[:, j] - scores[:, 0], atol=1e-12)
        conditional = np.array([target[segment == k].mean() for k in (0, 1)])
        np.testing.assert_allclose(conditional, expected[:, j] - expected[:, 0], atol=1e-12)
        # A linear fit on a binary feature can represent both means.
        np.testing.assert_allclose(pred[:, j - 1], conditional, atol=1e-12)
        truth = rates[:, j] - rates[:, 0]
        if right_mean or right_probability:
            np.testing.assert_allclose(conditional, truth, atol=1e-12)
        else:
            assert not np.allclose(conditional, truth)


@pytest.mark.parametrize("learner", [XLearner, RLearner, DRLearner])
def test_affine_outcomes_and_relabelled_contrasts(learner):
    # Balance features within each fold so even a pooled R fit
    # recovers the exact pair mean. All R pairs use two 12-row
    # blocks, while DR splits all four blocks together.
    arm = np.repeat(np.arange(4), 12)
    x = np.tile([-1., 1.], 24)
    permutation = np.arange(len(arm))
    folds = StratifiedKFold(2, shuffle=True, random_state=15)
    strata = arm[:24] if learner is RLearner else arm
    for _, valid in folds.split(strata, strata):
        for j in range(4):
            block = min(j, 1) if learner is RLearner else j
            rows = valid[strata[valid] == block] + 12 * (j - block)
            if learner is RLearner:
                assert x[rows].sum() == 0
            else:
                x[rows] = np.tile([-1., 1.], 3)
            permutation[rows] = rows[::-1]
    X = x[:, None]
    y = 4 + 3 * x - 2 * (arm == 2) + (arm == 3) * (1 + 2 * x)
    test = np.array([[-2.], [.5], [2.]])
    effects = np.column_stack([np.zeros((3, 2)), np.full(3, -2.), 1 + 2 * test[:, 0]])
    options = {} if learner is XLearner else dict(cv=2, random_state=15)
    original = np.arange(len(x))
    for scale, shift, control, labels, order in [
        (1, 0, 0, np.arange(4), original),
        (1, 0, 0, np.arange(4), permutation),
        (1, 7, 0, np.arange(4), original),
        (.25, -5, 0, np.arange(4), permutation),
        (3, 0, 0, np.array(["C", "Z", "A", "B"]), permutation),
        (-2, 0, 0, np.arange(4), permutation),
        (1, 0, 2, np.arange(4), original),
    ]:
        model = learner(LinearRegression(), LinearRegression(), control=labels[control], **options)
        model.fit(X[order], scale * y[order] + shift, labels[arm[order]],
                  propensity=dict.fromkeys(labels, .25))
        columns = [j for j in np.argsort(labels) if j != control]
        np.testing.assert_array_equal(model.treatment_labels_, labels[columns])
        expected = scale * (effects[:, columns] - effects[:, [control]])
        np.testing.assert_allclose(model.predict(test), expected, atol=1e-12)


@pytest.mark.parametrize("learner", [RLearner, DRLearner])
@pytest.mark.parametrize("known", [True, False])
def test_regression_cross_fit_rows_and_residuals(learner, known):
    events = []

    class HeldOutMean(DummyRegressor):
        def fit(self, X, y):
            self.train_ = X.index
            return super().fit(X, y)

        def predict(self, X):
            assert self.train_.intersection(X.index).empty
            events.append(("mean", tuple(self.train_), tuple(X.index)))
            return super().predict(X)

    class HeldOutFrequency(DummyClassifier):
        def fit(self, X, y):
            self.train_ = X.index
            return super().fit(X, y)

        def predict_proba(self, X):
            assert self.train_.intersection(X.index).empty
            events.append(("frequency", tuple(self.train_), tuple(X.index)))
            return super().predict_proba(X)

    rng = np.random.default_rng(19)
    arm = rng.permutation(np.repeat([0, 1, 2], [23, 11, 15]))
    X = pd.DataFrame({"x": rng.normal(size=len(arm))}, index=rng.permutation(len(arm)) + 42)
    y = X.x.to_numpy() ** 2 + 3 * arm
    baseline = np.linspace(.1, .6, len(y))
    p = pd.DataFrame({2: .2, 0: baseline, 1: .8 - baseline}, index=X.index)
    model = learner(HeldOutMean(), RecordedRegression(), cv=3, random_state=7,
                    propensity_estimator=None if known else HeldOutFrequency(strategy="prior"))
    model.fit(X, pd.Series(y, index=X.index), pd.Series(arm, index=X.index),
              propensity=p if known else None)

    # Reconstruct the complete held-out predictions by original row ID.
    expected = []
    is_r = learner is RLearner
    for groups in ([[0, 1], [0, 2]] if is_r else [[0, 1, 2]]):
        rows = np.flatnonzero(np.isin(arm, groups))
        means = np.empty((len(arm), len(groups)))
        probabilities = p[groups].to_numpy()
        probabilities = probabilities / probabilities.sum(axis=1, keepdims=True)
        folds = StratifiedKFold(3, shuffle=True, random_state=7)
        for train, valid in folds.split(rows, arm[rows]):
            fit, test = rows[train], rows[valid]
            for k, label in enumerate(groups):
                subset = fit[arm[fit] == label]
                if not known:
                    probabilities[test, k] = len(subset) / len(fit)
                if not is_r or k == 0:
                    source = fit if is_r else subset
                    means[test, k] = y[source].mean()
                    expected.append(("mean", tuple(X.index[source]), tuple(X.index[test])))
            if not known:
                expected.append(("frequency", tuple(X.index[fit]), tuple(X.index[test])))

        for k, label in enumerate(groups[1:], 1):
            effect = model.estimators_[label]
            np.testing.assert_array_equal(effect.rows_, X.index[rows])
            if is_r:
                v = (arm[rows] == label) - probabilities[rows, k]
                np.testing.assert_allclose(effect.weights_, v ** 2)
                target = (y[rows] - means[rows, 0]) / v
            else:
                target = (means[:, k] - means[:, 0]
                          + (arm == label) * (y - means[:, k]) / probabilities[:, k]
                          - (arm == 0) * (y - means[:, 0]) / probabilities[:, 0])
            np.testing.assert_allclose(effect.targets_, target, atol=1e-12)
    assert sorted(events) == sorted(expected)
