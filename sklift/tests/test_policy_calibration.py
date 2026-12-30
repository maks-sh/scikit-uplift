import numpy as np
import pandas as pd
import pytest

from sklift.metrics import policy_calibration_table


def test_calibration_includes_customers_assigned_to_other_actions():
    # The guide's 100-person band has 6 visits among the 20 assigned A
    # and 10 among 50 controls. The other 30 customers received B.
    outcome = [1] * 6 + [0] * 14 + [1] * 30 + [1] * 10 + [0] * 40
    table = policy_calibration_table(
        outcome, pd.DataFrame({"A": [.06] * 100}), list("A" * 20 + "B" * 30 + "C" * 50),
        control="C", propensity={"A": .25, "B": .25, "C": .5},
    )
    row, = table.itertuples()
    assert (
        row.treatment, row.bin, row.n_samples, row.n_treatment, row.n_control
    ) == ("A", 1, 100, 20, 50)
    assert row.predicted_uplift == pytest.approx(.06)
    assert row.estimated_uplift == pytest.approx((6 * 4 - 10 * 2) / 100)


def test_calibration_ranks_each_arm_separately_and_uses_row_probabilities():
    ids = [8, 5, 6, 9, 10, 7]
    scores = pd.DataFrame({"A": [.4] * 3 + [.1] * 3, "B": [.1] * 3 + [.3] * 3}, index=ids)
    outcome = pd.Series([1, 0, 1, 0, 1, 0], index=ids)
    logged = pd.Series(list("ABCABC"), index=ids)
    p = pd.DataFrame({
        "C": [.5] * 6,
        "B": [.25] * 3 + [.4] * 3,
        "A": [.25] * 3 + [.1] * 3
    }, index=ids)
    table = policy_calibration_table(outcome, scores, logged, control="C", propensity=p, bins=2)
    assert table.treatment.tolist() == ["A", "A", "B", "B"]
    assert table.bin.tolist() == [1, 2, 1, 2]
    np.testing.assert_allclose(table.predicted_uplift, [.4, .1, .3, .1])
    np.testing.assert_allclose(table.estimated_uplift, [(4 - 2) / 3, 0, 2.5 / 3, -2 / 3])
    reverse = policy_calibration_table(
        outcome.iloc[::-1], scores.iloc[::-1, ::-1], logged.iloc[::-1],
        propensity=p.iloc[::-1, ::-1], control="C", bins=2,
    )
    pd.testing.assert_frame_equal(table, reverse.iloc[[2, 3, 0, 1]].reset_index(drop=True))
    with pytest.raises(ValueError, match="indices"):
        policy_calibration_table(outcome, scores, logged, control="C", propensity=p.iloc[::-1])


def test_equal_scores_stay_together_at_nearest_gap():
    # Rank five is halfway between the only two gaps (3 and 7).
    scores = np.repeat([.8, .5, .1], [3, 4, 3])
    table = policy_calibration_table(
        np.arange(10), scores[:, None], np.arange(10) % 2, treatment_labels=[1],
        control=0, propensity={0: .5, 1: .5}, bins=2,
    )
    assert table.n_samples.tolist() == [3, 7]
    assert table.predicted_uplift.iloc[0] == pytest.approx(.8)


def test_missing_matches_leave_counts_but_zero_support_is_an_error():
    scores = pd.DataFrame({"A": [.8, .8, .2, .2]})
    args = dict(y_true=[0] * 4, uplift=scores, treatment=list("AACC"), control="C")
    with pytest.warns(UserWarning, match="matches") as messages:
        table = policy_calibration_table(**args, propensity={"A": .5, "C": .5})
    assert len(messages) == 1
    assert table.n_treatment.tolist() == [2, 0]
    assert table.n_control.tolist() == [0, 2]
    assert table.estimated_uplift.isna().all()
    p = pd.DataFrame({"C": [.5, .5, .5, 1], "A": [.5, .5, .5, 0]})
    with pytest.raises(ValueError, match="positive probability"):
        policy_calibration_table(**args, propensity=p)
    with pytest.raises(ValueError, match="Missing propensity"):
        policy_calibration_table(**{**args, "uplift": scores.rename(columns={"A": "B"})},
                                 propensity={"A": .5, "C": .5})


@pytest.mark.parametrize("bins", [0, -2, True, 1.5])
def test_invalid_bins(bins):
    with pytest.raises(ValueError, match="bins"):
        policy_calibration_table([0, 1], [[.1], [.2]], [0, 1], control=0, treatment_labels=[1],
                                 propensity={0: .5, 1: .5}, bins=bins)
