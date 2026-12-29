"""Run sklearn's common checks and test fitted behavior with observed assignments."""

import pickle

import numpy as np
import pytest
import sklearn
from numpy.testing import assert_allclose, assert_array_equal
from packaging.version import Version
from scipy.sparse import csr_matrix
from sklearn.base import clone
from sklearn.exceptions import NotFittedError
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from sklearn.utils.estimator_checks import parametrize_with_checks
from sklearn.utils.validation import check_is_fitted

from sklift.models import TLearner


# These checks call fit without treatment in some or all supported sklearn
# versions. Run them anyway. A name alone never excuses a failure.
_MISSING_TREATMENT_CHECKS = {
    "check_all_zero_sample_weights_error",
    "check_complex_data",
    "check_dict_unchanged",
    "check_dont_overwrite_parameters",
    "check_dtype_object",
    "check_estimator_sparse_array",
    "check_estimator_sparse_data",
    "check_estimator_sparse_matrix",
    "check_estimator_sparse_tag",
    "check_estimators_dtypes",
    "check_estimators_empty_data_messages",
    "check_estimators_fit_returns_self",
    "check_estimators_nan_inf",
    "check_estimators_overwrite_params",
    "check_estimators_pickle",
    "check_f_contiguous_array_estimator",
    "check_fit1d",
    "check_fit2d_1feature",
    "check_fit2d_1sample",
    "check_fit2d_predict1d",
    "check_fit_check_is_fitted",
    "check_fit_idempotent",
    "check_fit_score_takes_y",
    "check_methods_sample_order_invariance",
    "check_methods_subset_invariance",
    "check_n_features_in",
    "check_n_features_in_after_fitting",
    "check_pipeline_consistency",
    "check_positive_only_tag_during_fit",
    "check_readonly_memmap_input",
    "check_requires_y_none",
    "check_sample_weight_equivalence_on_dense_data",
    "check_sample_weights_invariance",
    "check_sample_weights_list",
    "check_sample_weights_not_an_array",
    "check_sample_weights_not_overwritten",
    "check_sample_weights_pandas_series",
    "check_sample_weights_shape",
}


def _learner():
    return TLearner(DecisionTreeClassifier(max_depth=3, random_state=13))


@parametrize_with_checks([_learner()])
def test_sklearn_contract(estimator, check):
    try:
        check(estimator)
    except (TypeError, AssertionError) as exc:
        # Some validation checks wrap the failed fit in an AssertionError.
        error = exc.__context__ if isinstance(exc, AssertionError) else exc
        name = getattr(check, "func", check).__name__
        missing = "TLearner.fit() missing 1 required positional argument: 'treatment'"
        if (name in _MISSING_TREATMENT_CHECKS and type(error) is TypeError
                and str(error) == missing):
            pytest.xfail("sklearn called TLearner.fit without the required treatment assignment")
        # Before 1.6 sklearn constructs the class with no arguments instead
        # of cloning the supplied instance. Track this separate limitation.
        no_model = "TLearner.__init__() missing 1 required positional argument: 'estimator'"
        if (name == "check_parameters_default_constructible"
                and Version(sklearn.__version__) < Version("1.6")
                and type(exc) is TypeError
                and str(exc) == no_model):
            pytest.xfail("Legacy sklearn tries TLearner() without its required estimator")
        raise  # Also preserve the original failure under pytest --runxfail.


@pytest.fixture
def trial():
    # A randomized two-arm trial with both outcomes in each arm.
    rng = np.random.RandomState(462)
    X = rng.normal(size=(96, 3))
    treatment = rng.permutation(np.repeat([0, 1], 48))
    y = (X[:, 0] + treatment * X[:, 1] > 0).astype(int)
    return X, y, treatment


def test_fit_and_prediction_with_treatment(trial):
    X, y, treatment = trial
    model = _learner()
    assert clone(model).get_params()["estimator__max_depth"] == 3
    X.flags.writeable = False
    assert model.fit(X, y, treatment) is model
    check_is_fitted(model)
    with pytest.raises(NotFittedError):
        check_is_fitted(model.estimator)
    with pytest.raises(NotFittedError):
        check_is_fitted(clone(model))
    assert model.n_features_in_ == X.shape[1]

    control, treated = [
        clone(model.estimator).fit(X[treatment == arm], y[treatment == arm]).predict_proba(X)[:, 1]
        for arm in (0, 1)
    ]
    expected = (treated - control)[:, None]
    assert_allclose(model.predict(X), expected)
    assert_allclose(model.predict(X[::-1]), expected[::-1])
    assert_allclose(model.predict(X[:1]), expected[:1])
    assert_allclose(pickle.loads(pickle.dumps(model)).predict(X), expected)
    assert_allclose(model.fit(X, y, treatment).predict(X), expected)


def test_sample_weight_with_treatment(trial):
    X, y, treatment = trial
    weights = np.arange(len(X)) % 4
    original = weights.copy()
    model = _learner().fit(X, y, treatment, sample_weight=weights)
    assert_array_equal(weights, original)
    rows = np.repeat(np.arange(len(X)), weights)
    repeated = _learner().fit(X[rows], y[rows], treatment[rows])
    assert_allclose(model.predict_outcomes(X), repeated.predict_outcomes(X))


def test_pipeline_with_treatment(trial):
    X, y, treatment = trial
    pipe = make_pipeline(StandardScaler(), _learner())
    pipe.fit(X[:-8], y[:-8], tlearner__treatment=treatment[:-8])
    scaler = StandardScaler().fit(X[:-8])
    model = _learner().fit(scaler.transform(X[:-8]), y[:-8], treatment[:-8])
    assert_allclose(pipe.predict(X[-8:]), model.predict(scaler.transform(X[-8:])))


def test_input_validation_with_treatment(trial):
    X, y, treatment = trial
    model = _learner()
    with pytest.raises((TypeError, ValueError)):
        model.fit(csr_matrix(X), y, treatment)
    with pytest.raises(ValueError):
        model.fit(X, y, treatment[:-1])
    with pytest.raises(ValueError):
        model.fit(X, y, treatment, sample_weight=np.zeros(len(y)))
    with pytest.raises(ValueError):
        model.fit(X, y, treatment).predict(X[:, :-1])
