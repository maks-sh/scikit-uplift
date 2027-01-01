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
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from sklearn.utils.estimator_checks import parametrize_with_checks
from sklearn.utils.validation import check_is_fitted

from sklift.models import DRLearner, RLearner, SLearner, TLearner, XLearner


# These checks call fit without treatment in some or all supported sklearn
# versions. Run them anyway. A name alone never excuses a failure.
_MISSING_TREATMENT_CHECKS = {
    "check_array_api_input",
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
}


# Only S and T expose sample_weight in fit.
_WEIGHT_CHECKS = {
    "check_all_zero_sample_weights_error",
    "check_sample_weight_equivalence_on_dense_data",
    "check_sample_weights_invariance",
    "check_sample_weights_list",
    "check_sample_weights_not_an_array",
    "check_sample_weights_not_overwritten",
    "check_sample_weights_pandas_series",
    "check_sample_weights_shape",
}


def _tree():
    return DecisionTreeClassifier(max_depth=3, random_state=13)


_TWO_TEMPLATES = (XLearner, RLearner, DRLearner)


def _cross_fitted(learner):
    return learner(DecisionTreeRegressor(max_depth=3, random_state=13),
                   DecisionTreeRegressor(max_depth=3, random_state=13), random_state=13)


_LEARNERS = [
    _cross_fitted(RLearner),
    _cross_fitted(DRLearner),
    TLearner(_tree()),
    SLearner(_tree()),
    XLearner(_tree(), DecisionTreeRegressor(max_depth=3, random_state=13)),
]


@parametrize_with_checks(_LEARNERS)
def test_sklearn_contract(estimator, check):
    try:
        check(estimator)
    except (TypeError, AssertionError) as exc:
        # Some validation checks wrap the failed fit in an AssertionError.
        error = exc.__context__ if isinstance(exc, AssertionError) else exc
        name = getattr(check, "func", check).__name__
        learner = type(estimator).__name__
        missing = f"{learner}.fit() missing 1 required positional argument: 'treatment'"
        known = name in _MISSING_TREATMENT_CHECKS or (
            isinstance(estimator, (SLearner, TLearner)) and name in _WEIGHT_CHECKS
        )
        if known and type(error) is TypeError and str(error) == missing:
            pytest.xfail(f"sklearn called {learner}.fit without required treatment")
        # Before 1.6 sklearn constructs the class with no arguments instead
        # of cloning the supplied instance. Track this separate limitation.
        if isinstance(estimator, _TWO_TEMPLATES):
            no_model = (f"{learner}.__init__() missing 2 required positional arguments: "
                        "'outcome_estimator' and 'effect_estimator'")
        else:
            no_model = f"{learner}.__init__() missing 1 required positional argument: 'estimator'"
        if (name == "check_parameters_default_constructible"
                and Version(sklearn.__version__) < Version("1.6")
                and type(exc) is TypeError
                and str(exc) == no_model):
            pytest.xfail(f"Legacy sklearn tries {learner}() without required estimators")
        raise  # Also preserve the original failure under pytest --runxfail.


@pytest.fixture
def trial():
    # A randomized two-arm trial with both outcomes in each arm.
    rng = np.random.RandomState(462)
    X = rng.normal(size=(96, 3))
    treatment = rng.permutation(np.repeat([0, 1], 48))
    y = (X[:, 0] + treatment * X[:, 1] > 0).astype(int)
    return X, y, treatment


@pytest.fixture(params=_LEARNERS, ids=lambda model: type(model).__name__)
def model(request):
    return clone(request.param)


def _fit_options(model):
    # The trial assigns exactly half the participants to each arm.
    return {"propensity": {0: .5, 1: .5}} if isinstance(model, _TWO_TEMPLATES) else {}


def _cross_fitted_effect(model, X, y, treatment):
    # With equal assignment probabilities the R weights are constant and
    # the inverse probability for the observed arm in the DR correction is 2.
    folds = StratifiedKFold(model.cv, shuffle=True, random_state=model.random_state)
    target = np.empty(len(y))
    for train, valid in folds.split(X, treatment):
        def predict(rows):
            outcome = clone(model.outcome_estimator).fit(X[rows], y[rows])
            return outcome.predict(X[valid])

        sign = 2 * treatment[valid] - 1
        if isinstance(model, RLearner):
            target[valid] = 2 * sign * (y[valid] - predict(train))
        else:
            control, treated = [predict(train[treatment[train] == arm]) for arm in (0, 1)]
            observed = np.where(treatment[valid], treated, control)
            target[valid] = treated - control + 2 * sign * (y[valid] - observed)
    return clone(model.effect_estimator).fit(X, target).predict(X)


def _expected_effect(model, X, y, treatment):
    if isinstance(model, (RLearner, DRLearner)):
        return _cross_fitted_effect(model, X, y, treatment)

    if isinstance(model, SLearner):
        tree = _tree().fit(np.column_stack((X, treatment)), y)
        control, treated = [
            tree.predict_proba(np.column_stack((X, np.full(len(X), arm))))[:, 1]
            for arm in (0, 1)
        ]
        return treated - control

    control, treated = [
        _tree().fit(X[treatment == arm], y[treatment == arm]).predict_proba(X)[:, 1]
        for arm in (0, 1)
    ]
    if isinstance(model, TLearner):
        return treated - control

    # Impute each missing outcome with the opposite arm's tree.
    effects = []
    for arm, target in enumerate((treated - y, y - control)):
        rows = treatment == arm
        reg = clone(model.effect_estimator).fit(X[rows], target[rows])
        effects.append(reg.predict(X))
    return (effects[0] + effects[1]) / 2


def test_fit_and_prediction_with_treatment(trial, model):
    X, y, treatment = trial
    params = _fit_options(model)
    if isinstance(model, _TWO_TEMPLATES):
        templates = [model.outcome_estimator, model.effect_estimator]
    else:
        templates = [model.estimator]
    key = "outcome_estimator" if isinstance(model, _TWO_TEMPLATES) else "estimator"
    assert clone(model).get_params()[f"{key}__max_depth"] == 3
    X.flags.writeable = False
    assert model.fit(X, y, treatment, **params) is model
    check_is_fitted(model)
    for template in templates:
        with pytest.raises(NotFittedError):
            check_is_fitted(template)
    with pytest.raises(NotFittedError):
        check_is_fitted(clone(model))
    assert model.n_features_in_ == X.shape[1]

    expected = _expected_effect(model, X, y, treatment)[:, None]
    assert_allclose(model.predict(X), expected)
    assert_allclose(model.predict(X[::-1]), expected[::-1])
    assert_allclose(model.predict(X[:1]), expected[:1])
    assert_allclose(pickle.loads(pickle.dumps(model)).predict(X), expected)
    assert_allclose(model.fit(X, y, treatment, **params).predict(X), expected)


@pytest.mark.parametrize("learner", [TLearner, SLearner])
def test_sample_weight_with_treatment(trial, learner):
    X, y, treatment = trial
    weights = np.arange(len(X)) % 4
    original = weights.copy()
    model = learner(_tree()).fit(X, y, treatment, sample_weight=weights)
    assert_array_equal(weights, original)
    rows = np.repeat(np.arange(len(X)), weights)
    repeated = learner(_tree()).fit(X[rows], y[rows], treatment[rows])
    assert_allclose(model.predict_outcomes(X), repeated.predict_outcomes(X))
    with pytest.raises(ValueError):
        learner(_tree()).fit(X, y, treatment, sample_weight=np.zeros(len(y)))


def test_pipeline_with_treatment(trial, model):
    X, y, treatment = trial
    params = _fit_options(model)
    pipe = Pipeline([("scale", StandardScaler()), ("model", clone(model))])
    options = {f"model__{key}": value for key, value in params.items()}
    pipe.fit(X[:-8], y[:-8], model__treatment=treatment[:-8], **options)
    scaler = StandardScaler().fit(X[:-8])
    model.fit(scaler.transform(X[:-8]), y[:-8], treatment[:-8], **params)
    assert_allclose(pipe.predict(X[-8:]), model.predict(scaler.transform(X[-8:])))


def test_input_validation_with_treatment(trial, model):
    X, y, treatment = trial
    params = _fit_options(model)
    with pytest.raises((TypeError, ValueError)):
        model.fit(csr_matrix(X), y, treatment, **params)
    with pytest.raises(ValueError):
        model.fit(X, y, treatment[:-1], **params)
    with pytest.raises(ValueError):
        model.fit(X, y, treatment, **params).predict(X[:, :-1])
