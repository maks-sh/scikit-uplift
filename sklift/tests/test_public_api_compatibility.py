"""Public calls and fitted states carried forward from scikit-uplift 0.8.0."""

import pickle
from inspect import signature

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from numpy.testing import assert_allclose, assert_array_equal
from sklearn.base import clone
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.exceptions import NotFittedError
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.utils.validation import check_is_fitted

from sklift import datasets, metrics, models, utils, viz


@pytest.mark.parametrize("module,names", [
    (datasets, "clear_data_dir get_data_dir make_uplift_classification fetch_criteo "
               "fetch_criteo_uvet fetch_gym fetch_hillstrom fetch_lazada fetch_lenta "
               "fetch_megafon fetch_orange fetch_x5"),
    (metrics, "average_squared_deviation evaluate_policy make_policy_scorer make_uplift_scorer "
              "max_prof_uplift multi_treatment_qini_curve perfect_qini_curve perfect_uplift_curve "
              "policy_calibration_table qini_auc_score qini_curve recommend_treatment "
              "response_rate_by_percentile treatment_balance_curve treatment_policy_at_budget "
              "uplift_at_k uplift_auc_score uplift_by_percentile uplift_curve"),
    (models, "ClassTransformation ClassTransformationReg DRLearner RLearner SLearner "
             "TLearner XLearner"),
    (utils, "check_is_binary check_matplotlib_support"),
    (viz, "UpliftCurveDisplay plot_multi_treatment_qini plot_qini_curve "
          "plot_treatment_balance_curve plot_uplift_by_percentile plot_uplift_curve "
          "plot_uplift_preds"),
    # Retire these exports with their deprecations in 1.0.
    (models, "SoloModel TwoModels"),
    (metrics, "weighted_average_uplift"),
])
def test_public_exports(module, names):
    assert set(names.split()) <= set(module.__all__)
    for name in names.split():
        assert callable(getattr(module, name))


@pytest.mark.parametrize("function,parameters", [
    (models.SLearner, "estimator"),
    (models.TLearner, "estimator"),
    (models.XLearner, "outcome_estimator effect_estimator"),
    (models.RLearner, "outcome_estimator effect_estimator"),
    (models.DRLearner, "outcome_estimator effect_estimator"),
    (models.ClassTransformation, "estimator"),
    (models.ClassTransformationReg, "estimator propensity_val propensity_estimator"),
    (metrics.uplift_curve, "y_true uplift treatment"),
    (metrics.uplift_auc_score, "y_true uplift treatment"),
    (metrics.perfect_uplift_curve, "y_true treatment"),
    (metrics.qini_curve, "y_true uplift treatment"),
    (metrics.qini_auc_score, "y_true uplift treatment negative_effect"),
    (metrics.perfect_qini_curve, "y_true treatment negative_effect"),
    (metrics.uplift_at_k, "y_true uplift treatment strategy k"),
    (metrics.uplift_by_percentile, "y_true uplift treatment strategy bins std total string_percentiles"),
    (metrics.make_uplift_scorer, "metric_name treatment"),
    (viz.plot_uplift_curve, "y_true uplift treatment random perfect ax name"),
    (viz.plot_qini_curve, "y_true uplift treatment random perfect negative_effect ax name"),
])
def test_positional_and_keyword_calls(function, parameters):
    names = parameters.split()
    sig = signature(function)
    assert list(sig.bind(*names).arguments) == names
    assert set(sig.bind(**dict.fromkeys(names)).arguments) == set(names)


@pytest.mark.parametrize("kind", ["qini", "uplift"])
def test_overall_curve_defaults(kind):
    y = [1, 0, 1, 1, 0, 0, 1, 0]
    w = [1, 1, 0, 1, 0, 0, 0, 1]
    args = y, np.arange(8), w
    curve = getattr(metrics, f"{kind}_curve")
    perfect = getattr(metrics, f"perfect_{kind}_curve")
    score = getattr(metrics, f"{kind}_auc_score")
    plot = getattr(viz, f"plot_{kind}_curve")
    negative = (True,) if kind == "qini" else ()
    actual = curve(*args, strategy="overall")
    best = perfect(y, w, *negative, strategy="overall")
    assert_allclose(curve(*args), actual)
    assert_allclose(perfect(y, w), best)
    assert_allclose(score(*args), score(*args, *negative, strategy="overall"))
    fig, ax = plt.subplots()
    try:
        display = plot(*args, True, True, *negative, ax, "Model")
        assert_allclose((display.x_actual, display.y_actual), actual)
        assert_allclose((display.x_perfect, display.y_perfect), best)
    finally:
        plt.close(fig)


def test_budget_and_percentile_defaults():
    args = [1, 0] * 3 + [0, 1] * 7, -np.arange(20), [1, 0] * 10
    assert signature(metrics.uplift_at_k).parameters["k"].default == .3
    assert metrics.uplift_at_k(*args, "overall") == 1
    pd.testing.assert_frame_equal(
        metrics.uplift_by_percentile(*args),
        metrics.uplift_by_percentile(*args, "overall", 10, False, False, True),
    )


@pytest.mark.parametrize("learner", [
    models.SLearner, models.TLearner, models.XLearner, models.RLearner, models.DRLearner,
])
@pytest.mark.parametrize("groups", [[2, 3], [2, 3, 1]])
def test_refit_serialized_learner(learner, groups):
    # Eight rows per arm, with response rates 1/2, 3/4 and 1/4 respectively.
    w = np.repeat(groups, 8)
    y = np.concatenate([np.arange(8) < count for count in [4, 6, 2][:len(groups)]]).astype(int)
    X = np.ones((len(w), 1))
    if len(groups) == 3:
        X = pd.DataFrame(X, columns=["age"], index=np.arange(len(w)) * 7)
    if learner in (models.SLearner, models.TLearner):
        model = learner(DecisionTreeClassifier(random_state=0))
        assert model.method == ("dummy" if learner is models.SLearner else "vanilla")
    else:
        model = learner(DummyClassifier(), LinearRegression())
        assert model.propensity_estimator is None
        model.set_params(propensity_estimator=DummyClassifier())
        if learner is not models.XLearner:
            assert model.cv == 2 and model.random_state is None
            model.set_params(random_state=3)
    assert model.get_params()["control"] == 0
    model = clone(model.set_params(control=2))
    with pytest.raises(NotFittedError):
        check_is_fitted(model)
    model.fit(X, y, w)
    labels = sorted(groups[1:])
    levels = [.5, .75] if len(groups) == 2 else [.5, .25, .75]
    for fitted in (model, pickle.loads(pickle.dumps(model))):
        check_is_fitted(fitted)
        assert fitted.control_ == 2 and fitted.n_features_in_ == 1
        assert_array_equal(fitted.treatment_labels_, labels)
        if isinstance(X, pd.DataFrame):
            assert_array_equal(fitted.feature_names_in_, ["age"])
        if learner is models.SLearner:
            check_is_fitted(fitted.estimator_)
        else:
            assert set(fitted.estimators_) == set(groups if learner is models.TLearner else labels)
        if learner is models.XLearner:
            check_is_fitted(fitted.propensity_estimator_)
        for n in (1, 3):
            expected = np.tile(levels, (n, 1))
            if learner in (models.SLearner, models.TLearner):
                assert_array_equal(fitted.outcome_labels_, [2, *labels])
                assert_allclose(fitted.predict_outcomes(X[:n]), expected)
            effects = expected[:, 1:] - .5
            prediction = fitted.predict(X[:n])
            assert prediction.shape == effects.shape
            assert_allclose(prediction, effects)
        fitted.fit(X, 1 - y, w)
        assert_allclose(fitted.predict(X[:3]), np.tile(.5 - np.array(levels[1:]), (3, 1)))


@pytest.mark.parametrize("kind", ["ct", "constant", "estimated"])
@pytest.mark.parametrize("trained", [False, True])
def test_legacy_transformation_state(kind, trained):
    X = np.arange(6)[:, None]
    w = np.array([0, 0, 0, 0, 1, 1])
    y = np.array([0, 1, 0, 0, 1, 1])
    # In 0.8.0 fit trained the constructor arguments in place.
    state = {"_type_of_target": None}
    if kind == "ct":
        cls = models.ClassTransformation
        state["estimator"] = DummyClassifier()
        target = (y == w).astype(int)
        expected = 2 / 3
    else:
        cls = models.ClassTransformationReg
        y = y + .5
        p = .25 if kind == "constant" else 1 / 3
        state.update(estimator=DummyRegressor(),
                     propensity_val=p if kind == "constant" else None,
                     propensity_estimator=DummyClassifier() if kind == "estimated" else None)
        target = np.where(w, y / p, -y / (1 - p))
        expected = 4 / 3 if kind == "constant" else .75
    if trained:
        state.update(is_fitted_=True, _type_of_target="binary" if kind == "ct" else "continuous")
        state["estimator"].fit(X, target)
        if kind == "estimated":
            state["propensity_estimator"].fit(X, w)
    legacy = cls.__new__(cls)
    legacy.__dict__.update(state)
    model = pickle.loads(pickle.dumps(legacy))
    if not trained:
        with pytest.raises(NotFittedError):
            check_is_fitted(model)
        model.fit(X, y, w, {})
    for fitted in (model, pickle.loads(pickle.dumps(model))):
        check_is_fitted(fitted)
        assert_allclose(fitted.predict(X), np.full(len(X), expected))
        if kind != "ct":
            assert_allclose(fitted.predict_propensity(X), p)
            if kind == "estimated":
                check_is_fitted(fitted.propensity_estimator_)
            else:
                assert fitted.propensity_estimator_ is None
        template = fitted.estimator
        assert fitted.estimator_ is not template
        if kind == "estimated":
            assert fitted.propensity_estimator_ is not fitted.propensity_estimator
        fitted.fit(X, 1 - y if kind == "ct" else -y, w)
        assert_allclose(fitted.predict(X), -expected)
        with pytest.raises(NotFittedError):
            check_is_fitted(template)
        if kind == "estimated":
            with pytest.raises(NotFittedError):
                check_is_fitted(fitted.propensity_estimator)
