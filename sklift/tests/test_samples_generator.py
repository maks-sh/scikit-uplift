"""Check the public synthetic generator without requiring empirical ATE matches."""
from fractions import Fraction

import numpy as np
import pytest
from sklearn.linear_model import LogisticRegression

from sklift.datasets import make_uplift_classification
from sklift.metrics import qini_auc_score
from sklift.models import TwoModels


def test_seed_and_return_cate():
    before = np.random.get_state()
    sample = make_uplift_classification(random_state=42, return_cate=True)
    for a, b in zip(sample[:3], make_uplift_classification(random_state=42)):
        np.testing.assert_array_equal(a, b)
    for a, b in zip(sample, make_uplift_classification(random_state=42, return_cate=True)):
        np.testing.assert_array_equal(a, b)
    for a, b in zip(before, np.random.get_state()):
        np.testing.assert_array_equal(a, b)
    assert not np.array_equal(sample[0], make_uplift_classification(random_state=43)[0])
    rng_sample = make_uplift_classification(random_state=np.random.RandomState(42))
    for a, b in zip(sample, rng_sample):
        np.testing.assert_array_equal(a, b)


@pytest.mark.parametrize('n_features', [1, 2, np.int64(5)])
@pytest.mark.parametrize('effect_range', [(-0.1, 0.3), (0., 0.4), (-0.2, -0.1), (0., 0.)])
def test_shapes_and_causal_truth(n_features, effect_range):
    X, y, t, cate = make_uplift_classification(
        100, n_features, effect_range=effect_range, random_state=7, return_cate=True)
    low, high = effect_range
    assert X.shape == (100, n_features)
    assert y.shape == t.shape == cate.shape == (100,)
    assert np.all((X >= 0) & (X < 1))
    assert set(np.unique(y)) <= {0, 1} and set(np.unique(t)) <= {0, 1}
    assert y.dtype.kind in 'iu' and t.dtype.kind in 'iu'
    np.testing.assert_allclose(cate, low + (high - low) * X[:, 0])
    assert np.all((0.3 + cate >= 0) & (0.3 + cate <= 1))


@pytest.mark.parametrize('baseline,effect', [(0., 0.), (1., 0.), (0., 1.), (1., -1.)])
def test_deterministic_response_boundaries(baseline, effect):
    _, y, t, cate = make_uplift_classification(
        baseline=baseline, effect_range=(effect, effect), random_state=7, return_cate=True)
    np.testing.assert_array_equal(cate, np.full(1000, effect))
    np.testing.assert_array_equal(y, baseline + t * effect)


def test_assignment_is_separate_from_causal_effect():
    X, _, t, cate = make_uplift_classification(random_state=42, return_cate=True)
    X2, _, t2, _ = make_uplift_classification(
        effect_range=(0., 0.), random_state=42, return_cate=True)
    np.testing.assert_array_equal(X, X2)
    np.testing.assert_array_equal(t, t2)
    X3, _, _, cate3 = make_uplift_classification(
        treatment_probability=0.2, random_state=42, return_cate=True)
    np.testing.assert_array_equal(X, X3)
    np.testing.assert_array_equal(cate, cate3)
    rng = np.random.RandomState(42)
    rng.uniform(size=X.shape)
    np.testing.assert_array_equal(t, rng.binomial(1, 0.5, len(X)))


@pytest.mark.parametrize('kwargs', [
    {'n_samples': v} for v in (0, -1, 1.5, True)
] + [{'n_features': v} for v in (0, -1, 1.5, np.bool_(True))]
  + [{'baseline': v} for v in (np.nan, np.inf, -0.1, 1.1, '0.3', True, 10**40, 10**400)]
  + [{'effect_range': v} for v in (None, (), (0.,), (0., 0.1, 0.2), (0.2, 0.1),
                                   (-0.4, 0.1), (0., 0.8), (0., np.inf), ('0', 0.1))]
  + [{'treatment_probability': v} for v in (0, 1, np.nan, -0.1, True)]
  + [{'return_cate': 1}, {'random_state': -1}])
def test_invalid_parameters(kwargs):
    with pytest.raises(ValueError):
        make_uplift_classification(**kwargs)


def test_single_row_and_public_consumers():
    assert make_uplift_classification(1, random_state=0)[0].shape == (1, 2)
    X, y, t = make_uplift_classification(4000, random_state=42)
    model = TwoModels(LogisticRegression(), LogisticRegression()).fit(X, y, t)
    X_test, y_test, t_test = make_uplift_classification(2000, random_state=43)
    prediction = model.predict(X_test)
    assert prediction.shape == (2000,)
    assert np.isfinite(qini_auc_score(y_test, prediction, t_test))


def test_decimal_endpoint_at_one():
    X, _, _, cate = make_uplift_classification(
        baseline=0.8, effect_range=(0, 0.2), random_state=42, return_cate=True)
    np.testing.assert_array_equal(cate, 0.2 * X[:, 0])
    with pytest.raises(ValueError):
        make_uplift_classification(baseline=0.8, effect_range=(0, 0.201))


def test_float16_effect_span_uses_full_precision():
    bounds = (np.float16(-0.1), np.float16(0.9))
    X, _, _, cate = make_uplift_classification(
        baseline=0.1, effect_range=bounds, random_state=42, return_cate=True)
    low, high = map(float, bounds)
    np.testing.assert_array_equal(cate, low + (high - low) * X[:, 0])
    assert np.all((0 <= 0.1 + cate) & (0.1 + cate <= 1))


def test_fractional_baseline():
    actual = make_uplift_classification(baseline=Fraction(1, 3), random_state=42)
    expected = make_uplift_classification(baseline=1 / 3, random_state=42)
    for a, b in zip(actual, expected):
        np.testing.assert_array_equal(a, b)
