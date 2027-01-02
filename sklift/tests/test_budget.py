from itertools import product

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from sklift.metrics import evaluate_policy, multi_treatment_qini_curve, treatment_policy_at_budget
from sklift.viz import plot_multi_treatment_qini


def test_upgrades_and_limits_of_whole_assignments():
    effects = np.array([[0, 4, 8], [0, 1, 0]])
    prices = np.array([0, 1, 3])
    options = dict(uplift=effects[:, 1:], treatment_labels=[1, 2], control=0, costs=prices[1:])

    # Enumerate the nine possible campaigns, including no treatment.
    campaigns = [(prices[i] + prices[j], effects[0, i] + effects[1, j])
                 for i, j in product(range(3), repeat=2)]

    def best_whole(limit):
        return max(gain for cost, gain in campaigns if cost <= limit)

    # Picking each row's best uplift/cost gives two cheap actions worth 5.
    # Upgrading the first action instead gains 4 more for 2 extra units.
    naive = 1 + (effects[:, 1:] / prices[1:]).argmax(axis=1)
    assert effects[np.arange(2), naive].sum() == 5
    chosen = treatment_policy_at_budget(**options, budget=3)
    assert chosen.tolist() == [2, 0]
    assert effects[0, chosen[0]] + effects[1, chosen[1]] == best_whole(3) == 8

    # At 2 the prefix stops early. Buying both cheap actions would do better.
    assert treatment_policy_at_budget(**options, budget=2).tolist() == [1, 0]
    assert best_whole(2) == 5
    plan = treatment_policy_at_budget(**options, budget=2, return_type="probabilities")
    np.testing.assert_allclose(plan, [[0, .5, .5], [1, 0, 0]])
    assert (effects * plan.to_numpy()).sum() == 6
    for limit, expected in [(0, [0, 0]), (.5, [0, 0]), (1, [1, 0]), (10, [2, 1])]:
        assert treatment_policy_at_budget(**options, budget=limit).tolist() == expected


def test_fractional_plan_skips_an_arm_below_the_upper_hull():
    # A costs half as much as B but adds less than half the benefit.
    options = dict(uplift=[[1, 4]], treatment_labels=["A", "B"], control="C", costs=[1, 2])
    plan = treatment_policy_at_budget(**options, budget=1, return_type="probabilities")
    np.testing.assert_allclose(plan, [[.5, 0, .5]])


@pytest.mark.parametrize("effects", [[.1, .3], [1, 3]])
def test_collinear_upgrade_needs_no_assignment_support(effects):
    # A has the same return as mixing control and B, up to roundoff.
    options = dict(uplift=[effects] * 2, treatment_labels=["A", "B"], control="C", costs=[1, 3])
    assert treatment_policy_at_budget(**options, budget=1).tolist() == ["C", "C"]
    plan = treatment_policy_at_budget(**options, budget=1, return_type="probabilities")
    np.testing.assert_allclose(plan, [[5 / 6, 0, 1 / 6]] * 2)
    curve = multi_treatment_qini_curve([0, 1], treatment=["C", "B"],
                                       propensity={"C": .5, "B": .5}, **options)
    np.testing.assert_allclose(curve, [[0, 6], [0, 1]])


def test_small_but_distinct_return_keeps_intermediate_upgrade():
    options = dict(
        uplift=[[.1 + 1e-12, .3]], treatment_labels=["A", "B"],
        control="C", costs=[1, 3]
    )
    assert treatment_policy_at_budget(**options, budget=1).tolist() == ["A"]
    plan = treatment_policy_at_budget(**options, budget=1, return_type="probabilities")
    np.testing.assert_allclose(plan, [[0, 1, 0]])


def test_tied_priorities_share_one_fraction_and_one_breakpoint():
    # Different costs but the same incremental effect per unit.
    options = dict(uplift=[[2, 0], [0, 4]], treatment_labels=["A", "B"], control="C", costs=[1, 2])
    plan = treatment_policy_at_budget(**options, budget=1, return_type="probabilities")
    np.testing.assert_allclose(plan, [[2 / 3, 1 / 3, 0], [2 / 3, 0, 1 / 3]])
    assert treatment_policy_at_budget(**options, budget=1).tolist() == ["A", "C"]
    curve = multi_treatment_qini_curve([3, 1], treatment=["A", "C"],
                                       propensity={"C": .5, "A": .25, "B": .25}, **options)
    np.testing.assert_allclose(curve, [[0, 3], [0, (12 - 2) / 2]])


def test_equal_effects_favor_lower_cost_then_smaller_label():
    uplift = pd.DataFrame({"B": [2, 2], "A": [2, 2]}, index=[6, 2])
    costs = pd.DataFrame({"B": [1, 1], "A": [2, 1]}, index=uplift.index)
    for order in (["B", "A"], ["A", "B"]):
        labels = treatment_policy_at_budget(
            uplift[order], costs=costs[order], control="C", budget=2
        )
        assert labels.tolist() == ["B", "A"]


def test_hard_limit_uses_final_prices_after_rounding():
    # .05 + (.21 - .05) rounds down to the float just below .21.
    options = dict(uplift=[[1, 1.01]], treatment_labels=[1, 2], control=0, costs=[.05, .21])
    assert treatment_policy_at_budget(**options, budget=np.nextafter(.21, 0.)).tolist() == [1]
    assert treatment_policy_at_budget(**options, budget=.21).tolist() == [2]
    for limit, count in [(1000, 10000), (np.nextafter(1000., 0.), 9999)]:
        labels = treatment_policy_at_budget(
            np.ones((10000, 1)), [1], control=0, costs=[.1], budget=limit
        )
        assert labels.sum() == count


def test_free_actions_can_change_the_gain_at_zero_spend():
    uplift = pd.DataFrame({"A": [3, 1, 0, 2], "B": [5, 1, -1, 5]}, index=[3, 1, 4, 2])
    options = dict(uplift=uplift, control="C", costs=[[0, 2], [0, 0], [0, 0], [0, 2]],
                   available=[[True, True], [True, True], [True, True], [False, False]])
    assert treatment_policy_at_budget(**options, budget=0).tolist() == list("AACC")
    assert treatment_policy_at_budget(**options, budget=10).tolist() == list("BACC")
    plan = treatment_policy_at_budget(**options, budget=1, return_type="probabilities")
    assert plan.columns.tolist() == ["C", "A", "B"]
    assert plan.index.equals(uplift.index)
    np.testing.assert_allclose(plan, [[0, .5, .5], [0, 1, 0], [1, 0, 0], [1, 0, 0]])

    curve = multi_treatment_qini_curve([2, 1, 1, 1], treatment=list("ACBC"),
                                       propensity=dict.fromkeys("ABC", 1 / 3), **options)
    # At zero spend the first two rows contribute 6 and -3. Switching A to B
    # removes the first match, while the unavailable last row stays on control.
    np.testing.assert_allclose(curve, [[0, 2], [3 / 4, -3 / 4]])


@pytest.fixture
def holdout():
    return dict(y_true=[15, 9, 5], treatment=list("ACB"), control="C",
                propensity=dict.fromkeys("ABC", 1 / 3), costs=[1, 3],
                uplift=pd.DataFrame({"A": [4, 1, 0], "B": [8, 0, 0]}))


def test_curve_charges_only_the_upgrade_and_replaces_the_old_score(holdout):
    # Row 1 switches C -> A -> B, then row 2 gets A. IPS removes the
    # observed A match on the switch. The last step loses a control match.
    spend, ips = multi_treatment_qini_curve(**holdout)
    np.testing.assert_allclose(spend, [0, 1, 3, 4])
    np.testing.assert_allclose(ips, [0, 15, 0, -9])

    levels = pd.DataFrame({"B": [18, 10, 5], "C": [10, 10, 5], "A": [14, 11, 5]})
    # Corrected A score for row 1 is 14 + 3(15 - 14) = 17.
    # Corrected control score for row 2 is 10 + 3(9 - 10) = 7.
    x, dr = multi_treatment_qini_curve(**holdout, outcome_predictions=levels)
    np.testing.assert_array_equal(x, spend)
    np.testing.assert_allclose(dr, [0, 7 / 3, 8 / 3, 4])


def test_interpolated_curve_evaluates_the_fractional_plan(holdout):
    holdout["propensity"] = {"A": .25, "B": .25, "C": .5}
    spend, gain = multi_treatment_qini_curve(**holdout)
    actual = np.array(holdout["treatment"])
    weights = np.array([holdout["propensity"][arm] for arm in actual])
    for budget in (0, .5, 2, 3.5, 5):
        plan = treatment_policy_at_budget(holdout["uplift"], budget=budget, control="C",
                                          costs=holdout["costs"], return_type="probabilities")
        assert (plan >= 0).all().all()
        np.testing.assert_allclose(plan.sum(axis=1), 1)
        assert (plan["A"] + 3 * plan["B"]).sum() == pytest.approx(min(budget, 4))
        # IPS weights each logged outcome by its probability under the new plan.
        mass = plan.to_numpy()[np.arange(len(actual)), plan.columns.get_indexer(actual)]
        ips = np.mean((mass - (actual == "C")) * holdout["y_true"] / weights)
        assert np.interp(budget, spend, gain) == pytest.approx(ips)


def test_plot_matches_the_holdout_curve_on_supplied_axes(holdout):
    fig, ax = plt.subplots()
    try:
        assert plot_multi_treatment_qini(**holdout, ax=ax, label="campaign") is ax
        line, = ax.lines
        np.testing.assert_allclose(line.get_data(), multi_treatment_qini_curve(**holdout))
        assert line.get_label() == "campaign"
        assert ax.get_xlabel() and ax.get_ylabel()
    finally:
        plt.close(fig)


def test_multi_treatment_plot_row_alignment(holdout):
    # Non-default and repeated labels still match when all row orders agree.
    ids = ["customer b", "customer b", "customer a"]
    uplift = holdout["uplift"].set_axis(ids)
    holdout.update(
        y_true=pd.Series(holdout["y_true"], index=ids),
        uplift=uplift,
        treatment=pd.Series(holdout["treatment"], index=ids),
        propensity=pd.DataFrame(holdout["propensity"], index=ids),
        costs=uplift + 1,
        available=pd.DataFrame(True, index=ids, columns=uplift.columns),
        outcome_predictions=pd.DataFrame(0., index=ids, columns=list("ABC")),
    )
    fig, (ax, positional_ax) = plt.subplots(ncols=2)
    try:
        for key in ("treatment", "propensity", "costs", "available", "outcome_predictions"):
            misaligned = {**holdout, key: holdout[key].iloc[::-1]}
            with pytest.raises(ValueError, match="indices"):
                plot_multi_treatment_qini(**misaligned, ax=ax)
            assert not ax.has_data()

        plot_multi_treatment_qini(**holdout, ax=ax)
        positional = {key: (value.to_numpy() if isinstance(value, (pd.Series, pd.DataFrame))
                            and key != "propensity" else value)
                      for key, value in holdout.items()}
        plot_multi_treatment_qini(
            **positional, treatment_labels=list(uplift), outcome_labels=list("ABC"),
            ax=positional_ax,
        )
        np.testing.assert_allclose(ax.lines[0].get_data(), positional_ax.lines[0].get_data())
    finally:
        plt.close(fig)


@pytest.mark.parametrize("changes", [
    {"budget": -1}, {"budget": np.nan}, {"budget": np.inf}, {"budget": [1]},
    {"costs": [-1, 1]}, {"costs": [1, np.nan]}, {"costs": [1, np.inf]}, {"costs": [1]},
    {"costs": pd.Series({"B": 2, "A": 1})}, {"costs": pd.DataFrame({"B": [2], "A": [1]})},
    {"return_type": "unknown"},
    {"control": "A"}, {"treatment_labels": ["B", "A"]}, {"available": [[0, 1]]},
])
def test_invalid_allocation_inputs(changes):
    options = dict(uplift=pd.DataFrame({"A": [1], "B": [2]}), budget=1, control="C")
    with pytest.raises(ValueError):
        treatment_policy_at_budget(**{**options, **changes})


@pytest.mark.parametrize(
    "key", ["costs", "available", "outcome_predictions", "propensity", "y_true"]
)
def test_curve_rejects_rows_out_of_order(holdout, key):
    holdout.update(costs=holdout["uplift"] + 1, available=holdout["uplift"] > 0,
                   outcome_predictions=pd.DataFrame(0., index=range(3), columns=list("ABC")),
                   propensity=pd.DataFrame(holdout["propensity"], index=range(3)),
                   y_true=pd.Series(holdout["y_true"]))
    holdout[key] = holdout[key].iloc[::-1]
    with pytest.raises(ValueError):
        multi_treatment_qini_curve(**holdout)


def test_curve_requires_overlap_for_intermediate_upgrades_but_not_excluded_arms():
    effects = pd.DataFrame({"A": [4, 0], "B": [8, 2]})
    # A would be used for the first customer at small budgets, but could
    # never have been assigned to them in this experiment.
    p = pd.DataFrame({"B": [.25, .5], "A": [0, .25], "C": [.75, .25]})
    logged = dict(y_true=[2, 1], treatment=["B", "C"], control="C", propensity=p)
    with pytest.raises(ValueError):
        multi_treatment_qini_curve(**logged, uplift=effects, costs=[1, 3])

    options = dict(uplift=effects, costs=[1, 3], available=[[False, True], [True, True]])
    spend, gain = multi_treatment_qini_curve(**logged, **options)
    np.testing.assert_allclose(spend, [0, 3, 6])
    np.testing.assert_allclose(gain, [0, 4, 2])
    labels = treatment_policy_at_budget(**options, control="C", budget=6)
    assert gain[-1] == pytest.approx(evaluate_policy(**logged, policy=labels).gain)


@pytest.mark.parametrize("b_cost", [0, 1])
def test_curve_does_not_require_propensity_for_excluded_action(b_cost):
    effects = pd.DataFrame({"A": [.1, .2, .1, .2], "B": [1.] * 4})
    common = dict(y_true=[0, 1, 0, 1], uplift=effects, treatment=["C", "A", "C", "A"],
                  control="C", costs=[1, b_cost])
    probabilities = {"C": .5, "A": .5}
    available = pd.DataFrame({"A": [True] * 4, "B": [False] * 4})

    spend, gain = multi_treatment_qini_curve(**common, propensity=probabilities,
                                             available=available)
    expected = multi_treatment_qini_curve(**common, propensity={**probabilities, "B": 0},
                                          available=available)
    np.testing.assert_array_equal((spend, gain), expected)
    np.testing.assert_allclose((spend, gain), [[0, 2, 4], [0, 1, 1]])

    with pytest.raises(ValueError, match="Missing propensity for action 'B'"):
        multi_treatment_qini_curve(**common, propensity=probabilities)


def test_no_positive_effects_leave_the_entire_budget_unused(holdout):
    holdout["uplift"] *= -1
    np.testing.assert_array_equal(multi_treatment_qini_curve(**holdout), [[0], [0]])
