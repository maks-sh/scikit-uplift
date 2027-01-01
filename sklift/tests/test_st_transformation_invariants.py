"""Finite-sample references for outcome levels, contrasts and transformed targets."""

import numpy as np
import pytest
from numpy.testing import assert_allclose, assert_array_equal
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from sklift.models import ClassTransformation, ClassTransformationReg, SLearner, TLearner


def _wls(X, y, weights, new):
    scale = np.sqrt(weights)
    design = np.column_stack((np.ones(len(X)), X)) * scale[:, None]
    beta, _, rank, _ = np.linalg.lstsq(design, y * scale, rcond=None)
    assert rank == design.shape[1]
    return beta[0] + new @ beta[1:]


def _check_levels(model, new, labels, levels):
    assert_array_equal(model.outcome_labels_, labels)
    assert_array_equal(model.treatment_labels_, labels[1:])
    assert_allclose(model.predict_outcomes(new), levels, atol=1e-10)
    assert_allclose(model.predict(new), levels[:, 1:] - levels[:, :1], atol=1e-10)


@pytest.fixture(params=[("ZC", "C"), ("ZC", "Z"), ("ZCA", "C"), ("ZCA", "Z")])
def weighted_trial(request):
    groups, control = request.param
    rng = np.random.default_rng(37)
    treatment = np.tile(list(groups), 9)
    X = rng.normal(size=(len(treatment), 2))
    new = rng.normal(size=(5, 2))
    y = X[:, 0] ** 2 + (treatment == "Z") * X[:, 1] - 2 * (treatment == "A")
    weights = rng.uniform(0.2, 3, len(y))
    weights[::5] = 0
    labels = [control, *sorted(set(groups) - {control})]

    return X, y, treatment, weights, new, labels


def test_dummy_weighted_levels(weighted_trial):
    X, y, treatment, weights, new, labels = weighted_trial
    # One intercept per arm and a shared slope span the dummy design.
    def shared_design(rows, assignments):
        return np.column_stack([rows] + [assignments == g for g in labels[1:]])

    design = shared_design(X, treatment)
    shared = np.column_stack([
        _wls(design, y, weights, shared_design(new, np.repeat(g, len(new)))) for g in labels
    ])
    dummy = SLearner(LinearRegression(), control=labels[0])
    dummy.fit(X, y, treatment, sample_weight=weights)
    _check_levels(dummy, new, labels, shared)


def test_s_interaction_equals_vanilla_t_for_weighted_linear_models(weighted_trial):
    X, y, treatment, weights, new, labels = weighted_trial
    # Full-rank, unregularized interactions allow a separate intercept
    # and slope vector in each arm, just like independent regressions.
    separate = []
    for group in labels:
        mask = treatment == group
        separate.append(_wls(X[mask], y[mask], weights[mask], new))
    interaction = SLearner(LinearRegression(), control=labels[0], method="treatment_interaction")
    vanilla = TLearner(LinearRegression(), control=labels[0])
    for model in (interaction, vanilla):
        model.fit(X, y, treatment, sample_weight=weights)
        _check_levels(model, new, labels, np.column_stack(separate))
    assert_allclose(interaction.predict(new), vanilla.predict(new), atol=1e-10)


def test_dummy_averages_opposite_effects():
    X = np.repeat([0, 1, 2], 2)[:, None]
    treatment = np.tile([0, 1], 3)
    y = 5 + X[:, 0] + treatment * (X[:, 0] - 1)
    new = np.arange(3)[:, None]
    dummy = SLearner(LinearRegression()).fit(X, y, treatment)
    assert_allclose(dummy.predict(new), np.zeros((3, 1)), atol=1e-12)
    interaction = SLearner(LinearRegression(), method="treatment_interaction")
    for model in (interaction, TLearner(LinearRegression())):
        model.fit(X, y, treatment)
        assert_allclose(model.predict(new), [[-1], [0], [1]], atol=1e-12)


@pytest.mark.parametrize("method,first", [
    ("vanilla", 0), ("ddr_control", 0), ("ddr_treatment", 1),
])
def test_t_learner_second_stage_features(method, first):
    treatment = np.tile([0, 1], 7)
    X = np.arange(len(treatment))[:, None]
    y = np.array([5, 2, 0, 1, 3, 4, 7, 9, 6, 2, 1, 3, 2, 0])
    weights = np.array([1, 3, 2, 1, 0, 5, 2, 4, 3, 2, 5, 0, 1, 2])
    new = np.array([[1.5], [5.5], [9.5], [12.5]])
    tree = DecisionTreeRegressor(max_depth=2, random_state=0)
    model = TLearner({first: tree, 1 - first: LinearRegression()}, method=method)
    model.fit(X, y, treatment, sample_weight=weights)

    mask = treatment == first
    tree.fit(X[mask], y[mask], sample_weight=weights[mask])
    train_second, test_second = X[~mask], new
    if method != "vanilla":
        train_second = np.column_stack((train_second, tree.predict(train_second)))
        test_second = np.column_stack((new, tree.predict(new)))
    levels = np.empty((len(new), 2))
    levels[:, first] = tree.predict(new)
    levels[:, 1 - first] = _wls(train_second, y[~mask], weights[~mask], test_second)
    _check_levels(model, new, [0, 1], levels)


class _ReversedPrior(DummyClassifier):
    def fit(self, X, y, sample_weight=None):
        super().fit(X, y, sample_weight=sample_weight)
        self.classes_ = self.classes_[::-1]
        self.class_prior_ = self.class_prior_[::-1]
        return self


@pytest.mark.parametrize("p,expected", [
    (0.05, 0.74), (0.2, 0.56), (0.5, 0.2), (0.8, -0.16), (0.95, -0.34),
])
def test_class_transformation_assignment_balance(p, expected):
    # Exact masses for response rates 0.1 in control and 0.3 in treatment.
    X = np.ones((4, 1))
    weights = [(1 - p) * 0.9, (1 - p) * 0.1, p * 0.7, p * 0.3]
    model = ClassTransformation(_ReversedPrior(strategy="prior"))
    model.fit(X, [0, 1, 0, 1], [0, 0, 1, 1], estimator_fit_params={"sample_weight": weights})
    assert_allclose(model.predict(X[:1]), [expected])


def test_class_transformation_conditional_rates():
    # Balanced zero and negative effects, then complementary rates
    # whose contrast survives unequal assignment probabilities.
    X = np.repeat([0, 1, 2], 4)[:, None]
    weights = [3, 2, 3, 2, 1, 4, 4, 1, 8, 2, 1, 4]
    model = ClassTransformation(DecisionTreeClassifier(random_state=0))
    model.fit(X, np.tile([0, 1], 6), np.tile([0, 0, 1, 1], 3),
              estimator_fit_params={"sample_weight": weights})
    assert_allclose(model.predict(X[::4]), [0, -0.6, 0.6], atol=1e-12)


def test_class_transformation_rejects_continuous_response():
    with pytest.raises(ValueError, match="Encode y"):
        ClassTransformation(DummyClassifier()).fit(np.ones((2, 1)), [0.2, 0.8], [0, 1])


@pytest.mark.parametrize("estimated", [False, True])
@pytest.mark.parametrize("binary", [False, True])
def test_transformed_regression_weighted_projection(estimated, binary):
    X = np.repeat([0, 1, 2], 5)[:, None]
    treatment = np.concatenate([np.arange(5) < count for count in (1, 2, 4)]).astype(int)
    y = np.linspace(-3, 4, len(X))
    if binary:
        y = (y > 0).astype(int)
    weights = np.arange(len(y), dtype=float)
    weights[0] = 1
    weights[3] = 0
    if estimated:
        model = ClassTransformationReg(
            LinearRegression(), propensity_estimator=DecisionTreeClassifier(random_state=0))
        p = np.repeat([0.2, 0.4, 0.8], 5)
    else:
        model = ClassTransformationReg(LinearRegression(), propensity_val=0.3)
        p = 0.3
    model.fit(X, y, treatment, estimator_fit_params={"sample_weight": weights})
    assert_allclose(model.predict_propensity(X), p)
    target = treatment * y / p - (1 - treatment) * y / (1 - p)
    new = np.array([[0.5], [1.5]])
    assert_allclose(model.predict(new), _wls(X, target, weights, new), atol=1e-10)


@pytest.mark.parametrize("q", [0.25, 0.5])
def test_transformed_regression_conditional_expectation(q):
    p = 0.25
    X = np.repeat([0, 1, 2], 4)[:, None]
    treatment = np.tile([0, 0, 0, 1], 3)
    mu0 = np.array([2, -1, 4])
    mu1 = np.array([1, -1, 7])
    y = np.column_stack((mu0 - 1, mu0, mu0 + 1, mu1)).ravel()
    expected = p / q * mu1 - (1 - p) / (1 - q) * mu0
    for scale, shift in [(1, 0), (3, 5)]:
        model = ClassTransformationReg(DecisionTreeRegressor(random_state=0), propensity_val=q)
        model.fit(X, scale * y + shift, treatment)
        bias = shift * (p / q - (1 - p) / (1 - q))
        assert_allclose(model.predict(X[::4]), scale * expected + bias, atol=1e-12)


def test_transformed_regression_constant_offset_on_unbalanced_sample():
    X = np.ones((100, 1))
    model = ClassTransformationReg(DummyRegressor(), propensity_val=0.5)
    model.fit(X, np.full(100, 1000), np.repeat([0, 1], [49, 51]))
    assert_allclose(model.predict(X[:1]), [40])
