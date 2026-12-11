import pytest

import numpy as np
import pandas as pd

from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeClassifier
from ..models import SoloModel

from sklearn.utils._testing import assert_array_almost_equal

from ..metrics import make_uplift_scorer, max_prof_uplift
from ..metrics import uplift_curve, uplift_auc_score, perfect_uplift_curve
from ..metrics import qini_curve, qini_auc_score, perfect_qini_curve
from ..metrics import (uplift_at_k, response_rate_by_percentile,
                       weighted_average_uplift, uplift_by_percentile, treatment_balance_curve, average_squared_deviation)


def make_predictions(binary):
    X_train, y_train, treat_train = (np.array([[5.1, 3.5, 1.4, 0.2], [4.9, 3.0, 1.4, 0.2], [4.7, 3.2, 1.3, 0.2]]),
                                     np.array([0.0, 0.0, 1.0]), np.array([0.0, 1.0, 1.0]))
    X_val, y_val, treat_val = (np.array([[5.1, 3.4, 1.5, 0.2], [5.0, 3.5, 1.3, 0.3], [4.5, 2.3, 1.3, 0.3]]),
                               np.array([0.0, 1.0, 0.0]), np.array([0.0, 1.0, 1.0]))

    if not binary:
        y_train, y_val = (np.array([2.0, 0.0, 1.0]), np.array([0.0, 1.0, 2.0]))

    model = DecisionTreeClassifier(random_state=0)

    s_model = SoloModel(model)
    s_model = s_model.fit(X_train, y_train, treat_train)
    uplift_preds = s_model.predict(X_val)

    return y_val, uplift_preds, treat_val


@pytest.mark.parametrize(
    "binary, test_x_actual, test_y_actual",
    [
        (True, np.array([0, 3]), np.array([0, 1.5, ])),
        (False, np.array([0, 2, 3]), np.array([0.0, 3, 4.5]))
    ]
)
def test_uplift_curve(binary, test_x_actual, test_y_actual):
    y_true, uplift, treatment = make_predictions(binary)

    if binary == False:
        with pytest.raises(Exception):
            x_actual, y_actual = uplift_curve(y_true, uplift, treatment)
    else:
        x_actual, y_actual = uplift_curve(y_true, uplift, treatment)

        assert_array_almost_equal(x_actual, test_x_actual)
        assert_array_almost_equal(y_actual, test_y_actual)
        assert x_actual.shape == y_actual.shape


@pytest.mark.parametrize("curve, expected", [
    (uplift_curve, [0, 2, 1.5, 0]),
    (qini_curve, [0, 1, 0.5, 0]),
])
def test_curve_counts_at_tied_scores(curve, expected):
    y_true = [1, 1, 0, 0]
    uplift = [0.5, 0.75, 0.25, 0.75]
    treatment = [0, 1, 1, 0]

    x, y = curve(y_true, uplift, treatment)

    np.testing.assert_array_equal(x, [0, 2, 3, 4])
    np.testing.assert_allclose(y, expected)


@pytest.mark.parametrize("curve", [uplift_curve, qini_curve])
def test_curve_float_noise_scores_are_ties(curve):
    y_true = [1, 0, 1, 0, 1, 0]
    treatment = [1, 0, 0, 1, 1, 0]
    tied = [0.3, 0.3, 0.3, 0.1, 0.1, 0.1]
    noisy = [0.1 + 0.2, 0.3, 0.3 + 5e-17, 0.1, 0.1 + 1e-17, 0.1 - 1e-17]

    x_tied, y_tied = curve(y_true, tied, treatment)
    x_noisy, y_noisy = curve(y_true, noisy, treatment)

    np.testing.assert_array_equal(x_noisy, x_tied)
    np.testing.assert_allclose(y_noisy, y_tied)


@pytest.mark.parametrize("curve", [uplift_curve, qini_curve])
def test_curve_tie_group_does_not_chain_past_tolerance(curve):
    y_true = [1, 0, 0, 0]
    treatment = [1, 1, 0, 0]
    uplift = [0.5 + 3e-12, 0.5 + 2e-12, 0.5 + 1e-12, 0.5]

    x, _ = curve(y_true, uplift, treatment)

    np.testing.assert_array_equal(x, [0, 2, 4])


@pytest.mark.parametrize("curve", [uplift_curve, qini_curve])
def test_curve_accepts_numeric_object_scores(curve):
    y_true = [1, 0]
    treatment = [1, 0]

    x_obj, y_obj = curve(y_true, np.array([0.5, 0.3], dtype=object), treatment)
    x_flt, y_flt = curve(y_true, np.array([0.5, 0.3]), treatment)

    np.testing.assert_array_equal(x_obj, x_flt)
    np.testing.assert_allclose(y_obj, y_flt)


def test_uplift_curve_hard():
    with pytest.raises(Exception):
        y_true, uplift, treatment = make_predictions(binary=True)
        y_true = np.zeros(y_true.shape)

        x_actual, y_actual = uplift_curve(y_true, uplift, treatment)

        assert_array_almost_equal(x_actual, np.array([0, 3]))
        assert_array_almost_equal(y_actual, np.array([0.0, 0.0]))

        y_true = np.ones(y_true.shape)

        x_actual, y_actual = uplift_curve(y_true, uplift, treatment)

        assert_array_almost_equal(x_actual, np.array([0, 3]))
        assert_array_almost_equal(y_actual, np.array([0.0, 0.0]))


@pytest.mark.parametrize(
    "binary, test_x_actual, test_y_actual",
    [
        (True, np.array([0, 1, 2, 3]), np.array([0., 1., 2., 1.5])),
        (False, np.array([0, 1, 2, 3]), np.array([0., 1., 2., 4.5]))
    ]
)
def test_perfect_uplift_curve(binary, test_x_actual, test_y_actual):
    y_true, uplift, treatment = make_predictions(binary)
    if binary == False:
        with pytest.raises(Exception):
            x_actual, y_actual = perfect_uplift_curve(y_true, treatment)
    else:
        x_actual, y_actual = perfect_uplift_curve(y_true, treatment)
        assert_array_almost_equal(x_actual, test_x_actual)
        assert_array_almost_equal(y_actual, test_y_actual)
        assert x_actual.shape == y_actual.shape


def test_perfect_uplift_curve_hard():
    with pytest.raises(Exception):
        y_true, uplift, treatment = make_predictions(binary=True)
        y_true = np.zeros(y_true.shape)

        x_actual, y_actual = perfect_uplift_curve(y_true, treatment)

        assert_array_almost_equal(x_actual, np.array([0, 1, 3]))
        assert_array_almost_equal(y_actual, np.array([0.0, 0.0, 0.0]))

        y_true = np.ones(y_true.shape)

        x_actual, y_actual = perfect_uplift_curve(y_true, treatment)

        assert_array_almost_equal(x_actual, np.array([0, 2, 3]))
        assert_array_almost_equal(y_actual, np.array([0.0, 2.0, 0.0]))


def test_uplift_auc_score():
    y_true = [0, 1]
    uplift = [0.1, 0.3]
    treatment = [1, 0]
    assert_array_almost_equal(uplift_auc_score(y_true, uplift, treatment), 0.)

    y_true = [1, 0]
    uplift = [0.1, 0.3]
    treatment = [0, 1]
    assert_array_almost_equal(uplift_auc_score(y_true, uplift, treatment), 1.)

    with pytest.raises(Exception):
        y_true = [1, 1]
        uplift = [0.1, 0.3]
        treatment = [0, 1]
        assert_array_almost_equal(uplift_auc_score(y_true, uplift, treatment), 1.)

        y_true = [1, 1]
        uplift = [0.1, 0.3]
        treatment = [1, 0]
        assert_array_almost_equal(uplift_auc_score(y_true, uplift, treatment), -1.)

        y_true = [0, 1, 2]
        uplift = [0.1, 0.3, 0.9]
        treatment = [0, 1, 0]
        assert_array_almost_equal(uplift_auc_score(y_true, uplift, treatment), -1.333333)

        y_true = [0, 1, 2]
        uplift = [0.1, 0.3, 0.9]
        treatment = [1, 0, 1]
        assert_array_almost_equal(uplift_auc_score(y_true, uplift, treatment), 1.333333)


@pytest.mark.parametrize(
    "binary, test_x_actual, test_y_actual",
    [
        (True, np.array([0, 3]), np.array([0, 1., ])),
        (False, np.array([0, 2, 3]), np.array([0., 3, 3.]))
    ]
)
def test_qini_curve(binary, test_x_actual, test_y_actual):
    y_true, uplift, treatment = make_predictions(binary)

    if binary == False:
        with pytest.raises(Exception):    
            x_actual, y_actual = qini_curve(y_true, uplift, treatment)
    else:
        x_actual, y_actual = qini_curve(y_true, uplift, treatment)
        assert_array_almost_equal(x_actual, test_x_actual)
        assert_array_almost_equal(y_actual, test_y_actual)
        assert x_actual.shape == y_actual.shape


def test_qini_curve_hard():
    with pytest.raises(Exception):
        y_true, uplift, treatment = make_predictions(binary=True)
        y_true = np.zeros(y_true.shape)

        x_actual, y_actual = qini_curve(y_true, uplift, treatment)

        assert_array_almost_equal(x_actual, np.array([0, 3]))
        assert_array_almost_equal(y_actual, np.array([0.0, 0.0]))

        y_true = np.ones(y_true.shape)

        x_actual, y_actual = qini_curve(y_true, uplift, treatment)

        assert_array_almost_equal(x_actual, np.array([0, 3]))
        assert_array_almost_equal(y_actual, np.array([0.0, 0.0]))


@pytest.mark.parametrize(
    "binary, negative_effect, test_x_actual, test_y_actual",
    [
        (True, True, np.array([0, 1, 3]), np.array([0., 1., 1.])),
        (True, False, np.array([0., 1., 3.]), np.array([0., 1., 1.])),
    ]
)
def test_perfect_qini_curve(binary, negative_effect, test_x_actual, test_y_actual):
    y_true, uplift, treatment = make_predictions(binary)

    x_actual, y_actual = perfect_qini_curve(y_true, treatment, negative_effect=negative_effect)

    assert_array_almost_equal(x_actual, test_x_actual)
    assert_array_almost_equal(y_actual, test_y_actual)
    assert x_actual.shape == y_actual.shape


def test_perfect_qini_curve_hard():
    with pytest.raises(Exception):
        y_true, uplift, treatment = make_predictions(binary=True)
        y_true = np.zeros(y_true.shape)

        x_actual, y_actual = perfect_qini_curve(y_true, treatment, negative_effect=True)

        assert_array_almost_equal(x_actual, np.array([0, 3]))
        assert_array_almost_equal(y_actual, np.array([0.0, 0.0]))

        x_actual, y_actual = perfect_qini_curve(y_true, treatment, negative_effect=False)

        assert_array_almost_equal(x_actual, np.array([0., 0., 3.]))
        assert_array_almost_equal(y_actual, np.array([0.0, 0.0, 0.0]))

        y_true = np.ones(y_true.shape)

        x_actual, y_actual = perfect_qini_curve(y_true, treatment, negative_effect=True)

        assert_array_almost_equal(x_actual, np.array([0, 2, 3]))
        assert_array_almost_equal(y_actual, np.array([0.0, 2.0, 0.0]))

        x_actual, y_actual = perfect_qini_curve(y_true, treatment, negative_effect=False)

        assert_array_almost_equal(x_actual, np.array([0., 0., 3.]))
        assert_array_almost_equal(y_actual, np.array([0.0, 0.0, 0.0]))
 
def test_perfect_qini_curve_error():
	y_true, uplift, treatment = make_predictions(binary=True)
	with pytest.raises(TypeError):
		perfect_qini_curve(y_true, treatment, negative_effect=5)
        


def test_qini_auc_score():
    y_true = [0, 1]
    uplift = [0.1, 0.3]
    treatment = [1, 0]
    assert_array_almost_equal(qini_auc_score(y_true, uplift, treatment), 1.)

    y_true = [1, 0]
    uplift = [0.1, 0.3]
    treatment = [0, 1]
    assert_array_almost_equal(qini_auc_score(y_true, uplift, treatment), 1.)

    with pytest.raises(Exception):
        y_true = [1, 1]
        uplift = [0.1, 0.3]
        treatment = [0, 1]
        assert_array_almost_equal(qini_auc_score(y_true, uplift, treatment), 1.)

        y_true = [1, 1]
        uplift = [0.1, 0.3]
        treatment = [1, 0]
        assert_array_almost_equal(qini_auc_score(y_true, uplift, treatment), 0.)

        y_true = [0, 1, 2]
        uplift = [0.1, 0.3, 0.9]
        treatment = [0, 1, 0]
        assert_array_almost_equal(qini_auc_score(y_true, uplift, treatment), -0.5)

        y_true = [0, 1, 2]
        uplift = [0.1, 0.3, 0.9]
        treatment = [1, 0, 1]
        assert_array_almost_equal(qini_auc_score(y_true, uplift, treatment), 0.75)

def test_qini_auc_score_error():
	y_true = [1, 0]
	uplift = [0.1, 0.3]
	treatment = [0, 1]
	with pytest.raises(TypeError):
		qini_auc_score(y_true, uplift, treatment, negative_effect=5)        


def test_uplift_at_k():
    y_true, uplift, treatment = make_predictions(binary=True)

    assert_array_almost_equal(uplift_at_k(y_true, uplift, treatment, strategy='by_group', k=1), np.array([0.]))
    #assert_array_almost_equal(uplift_at_k(y_true, uplift, treatment, strategy='overall', k=2), np.array([0.]))


def test_uplift_at_k_overall_empty_group_error():
    y_true = np.array([1, 0, 1, 0])
    uplift = np.array([0.9, 0.8, 0.2, 0.1])
    treatment = np.array([1, 1, 0, 0])

    with pytest.raises(ValueError):
        uplift_at_k(y_true, uplift, treatment, strategy='overall', k=2)


@pytest.mark.parametrize("strategy, k, expected", [
    ("overall", 4, 2 / 3),
    ("overall", 0.5, 2 / 3),
    ("by_group", 0.5, 0.5),
])
def test_uplift_at_k_ranked_sample(strategy, k, expected):
    # In descending score order the top four include three treated customers.
    uplift = [8, 1, 7, 2, 6, 3, 5, 4]
    treatment = [1, 1, 1, 0, 1, 0, 0, 0]
    y_true = [1, 1, 0, 1, 1, 1, 0, 0]
    assert uplift_at_k(y_true, uplift, treatment, strategy, k) == pytest.approx(expected)


def test_uplift_scorer_uses_validation_index_and_metric_options():
    treatment = pd.Series([0, 0, 1, 0, 1, 1], index=list("abcdef"))
    y_val = pd.Series([0, 1, 0, 1], index=list("cfad"))
    X_val = np.array([[0.1], [0.9], [0.8], [0.2]])
    # The fitted estimator returns the feature as its score. The two highest
    # scores belong to f (treated responder) and a (control non-responder).
    estimator = LinearRegression().fit([[0], [1]], [0, 1])
    scorer = make_uplift_scorer("uplift_at_k", treatment, strategy="overall", k=0.5)
    assert scorer(estimator, X_val, y_val) == pytest.approx(1)


@pytest.mark.parametrize("pos_outcome, campaign_profit", [
    (1, [3, 10, 5, -12]),
    (0, [-5, -26, -25, -12]),
])
def test_max_prof_uplift(pos_outcome, campaign_profit):
    ranked = pd.DataFrame({"offer": [1, 0, 1, 0], "outcome": [1, 0, 0, 1]})
    targeted, profit_per_customer = max_prof_uplift(
        ranked, "offer", "outcome", pos_outcome, benefit=10,
        c_incentive=2, c_contact=1, a_cost=4,
    )

    # At the final cutoff both response rates are 1/2: zero incremental
    # benefit, four units of incentive, four of contact and four of fixed cost.
    np.testing.assert_allclose(targeted, [0.25, 0.5, 0.75, 1])
    np.testing.assert_allclose(profit_per_customer, np.array(campaign_profit) / 4)


def test_max_prof_uplift_requires_binary_positive_outcome():
    ranked = pd.DataFrame({"offer": [0, 1], "outcome": [1, 0]})
    with pytest.raises(ValueError, match="pos_outcome"):
        max_prof_uplift(ranked, "offer", "outcome", pos_outcome=2, benefit=10, c_incentive=2, c_contact=1)


def test_percentile_standard_errors_without_total():
    table = uplift_by_percentile(
        [1, 0, 0, 0, 1, 1, 0, 1], np.arange(8, 0, -1), [1, 0] * 4,
        bins=2, std=True, total=False, string_percentiles=True,
    )
    assert table.index.tolist() == ["0-50", "50-100"]
    np.testing.assert_allclose(table["uplift"], [0.5, -0.5])
    np.testing.assert_allclose(table["std_treatment"], np.sqrt([1 / 8, 1 / 8]))
    np.testing.assert_allclose(table["std_control"], [0, 0])
    np.testing.assert_allclose(table["std_uplift"], np.sqrt([1 / 8, 1 / 8]))

@pytest.mark.parametrize(
    "strategy, k",
    [
        ('new_strategy', 1),
        ('by_group', -0.5),
        ('by_group', '1'),
        ('by_group', 2)
    ]
)
def test_uplift_at_k_errors(strategy, k):
	y_true, uplift, treatment = make_predictions(binary=True)
	with pytest.raises(ValueError):
		uplift_at_k(y_true, uplift, treatment, strategy, k)


@pytest.mark.parametrize(
    "strategy, group, response_rate",
    [
        ('overall', 'treatment', np.array([[0.5], [0.125], [2.]])),
        ('by_group', 'treatment', np.array([[0.5], [0.125], [2.]])),
        ('overall', 'control', np.array([[0.], [0.], [1.]])),
        ('by_group', 'control', np.array([[0.], [0.], [1.]]))
    ]
)
def test_response_rate_by_percentile(strategy, group, response_rate):
    y_true, uplift, treatment = make_predictions(binary=True)

    assert_array_almost_equal(response_rate_by_percentile(y_true, uplift, treatment, group, strategy, bins=1),
                              response_rate)

@pytest.mark.parametrize(
    "strategy, group, bins",
    [
        ('new_strategy', 'control', 1),
        ('by_group', 'ctrl', 1),
        ('by_group', 'control', 0.5),
        ('by_group', 'control', 9999)
    ]
)
def test_response_rate_by_percentile_errors(strategy, group, bins):
    y_true, uplift, treatment = make_predictions(binary=True)
    with pytest.raises(ValueError):
    	response_rate_by_percentile(y_true, uplift, treatment, group=group, strategy=strategy, bins=bins)

@pytest.mark.parametrize(
    "strategy, weighted_average",
    [
        ('overall', 0.5),
        ('by_group', 0.5)
    ]
)
def test_weighted_average_uplift(strategy, weighted_average):
    y_true, uplift, treatment = make_predictions(binary=True)

    assert_array_almost_equal(weighted_average_uplift(y_true, uplift, treatment, strategy, bins=1), weighted_average)
    

@pytest.mark.parametrize(
    "strategy, bins",
    [
        ('new_strategy', 1),
        ('by_group', 0.5),
        ('by_group', 9999)
    ]
)
def test_weighted_average_uplift_errors(strategy, bins):
	y_true, uplift, treatment = make_predictions(binary=True)
	with pytest.raises(ValueError):
		weighted_average_uplift(y_true, uplift, treatment, strategy=strategy, bins=bins)


@pytest.mark.parametrize(
    "treatment, strategy, bins, message",
    [
        ([1, 1, 1, 0, 1, 0], 'overall', 2, 'Bin 1 of 2 has no control observations. Try fewer bins.'),
        ([0, 0, 0, 1, 0, 1], 'overall', 2, 'Bin 1 of 2 has no treatment observations. Try fewer bins.'),
        ([1, 1, 1, 1, 0, 0], 'by_group', 3, 'Bin 3 of 3 has no control observations. Try fewer bins.'),
        ([0, 0, 0, 0, 1, 1], 'by_group', 3, 'Bin 3 of 3 has no treatment observations. Try fewer bins.'),
    ]
)
def test_weighted_average_uplift_empty_group_in_bin_error(treatment, strategy, bins, message):
    y_true = [1, 0, 1, 0, 1, 0]
    uplift = [6, 5, 4, 3, 2, 1]

    with pytest.raises(ValueError, match=message):
        weighted_average_uplift(y_true, uplift, treatment, strategy=strategy, bins=bins)


def test_weighted_average_uplift_both_groups_in_bin():
    y_true = [1, 0, 1, 0, 1, 0]
    uplift = [6, 5, 4, 3, 2, 1]
    treatment = [1, 1, 1, 0, 1, 0]

    assert weighted_average_uplift(y_true, uplift, treatment, strategy='overall', bins=1) == pytest.approx(0.75)


@pytest.mark.parametrize(
    "strategy, bins, std, total, string_percentiles, data",
    [
        ('overall', 1, False, False, False, np.array([[2., 1., 0.5, 0., 0.5]])),
        ('overall', 1, True, True, True, np.array([[2., 1., 0.5, 0., 0.5, 0.353553, 0., 0.353553],
                                                   [2., 1., 0.5, 0., 0.5, 0.353553, 0., 0.353553]])),
        ('by_group', 1, False, False, False, np.array([[2., 1., 0.5, 0., 0.5]])),
        ('by_group', 1, True, True, True, np.array([[2., 1., 0.5, 0., 0.5, 0.353553, 0., 0.353553],
                                                    [2., 1., 0.5, 0., 0.5, 0.353553, 0., 0.353553]]))
    ]
)
def test_uplift_by_percentile(strategy, bins, std, total, string_percentiles, data):
    y_true, uplift, treatment = make_predictions(binary=True)

    assert_array_almost_equal(
        uplift_by_percentile(y_true, uplift, treatment, strategy, bins, std, total, string_percentiles), data)
        
@pytest.mark.parametrize(
    "strategy, bins, std, total, string_percentiles",
    [
        ('new_strategy', 1, True, True, True),
        ('by_group', 0.5, True, True, True),
        ('by_group', 9999, True, True, True),
        ('by_group', 1, 2, True, True),
        ('by_group', 1, True, True, 2),
        ('by_group', 1, True, 2, True)
    ]
)
def test_uplift_by_percentile_errors(strategy, bins, std, total, string_percentiles):
	y_true, uplift, treatment = make_predictions(binary=True)
	with pytest.raises(ValueError):
		uplift_by_percentile(y_true, uplift, treatment, strategy, bins, std, total, string_percentiles)        


def test_treatment_balance_curve():
    y_true, uplift, treatment = make_predictions(binary=True)

    idx, balance = treatment_balance_curve(uplift, treatment, winsize=2)
    assert_array_almost_equal(idx, np.array([1., 100.]))
    assert_array_almost_equal(balance, np.array([1., 0.5]))

@pytest.mark.parametrize(
    "strategy",
    [
        ('overall'),
        ('by_group')
    ]
)    
def test_average_squared_deviation(strategy):
	y_true, uplift, treatment = make_predictions(binary=True)
	assert (average_squared_deviation(y_true, uplift, treatment, y_true, uplift, treatment, strategy, bins=1) == 0)

@pytest.mark.parametrize(
    "strategy, bins",
    [
        ('new_strategy', 1),
        ('by_group', 0.5),
        ('by_group', 9999)
    ]
)    
def test_average_squared_deviation_errors(strategy, bins):
	y_true, uplift, treatment = make_predictions(binary=True)
	with pytest.raises(ValueError):
		average_squared_deviation(y_true, uplift, treatment, y_true, uplift, treatment, strategy=strategy, bins=bins)
 	
def test_metric_name_error():
	with pytest.raises(ValueError):
		make_uplift_scorer('new_scorer', [0, 1])
		
def test_make_scorer_error():
	with pytest.raises(TypeError):
		make_uplift_scorer('qini_auc_score', [])	

def test_uplift_at_k_bygroup_treatment_message():
	y_true = np.array([1,0,1,0,1,0])
	uplift = np.array([0.9, 0.8, 0.7, 0.6, 0.5, 0.4])
	treatment = np.array([1, 1, 0, 0, 0, 0])

	with pytest.raises(ValueError, match = 'in the treatment group: 2'):
		uplift_at_k(y_true, uplift, treatment, strategy = 'by_group', k=3)


    
 

	    


			
			  
