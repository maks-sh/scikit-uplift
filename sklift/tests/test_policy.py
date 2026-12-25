import numpy as np
import pandas as pd
import pytest

from sklift.metrics import evaluate_policy, recommend_treatment


@pytest.mark.parametrize("columns", [["B", "A"], ["A", "B"]])
def test_recommendation_is_independent_of_candidate_order(columns):
    uplift = pd.DataFrame({"B": [.2, .6, .4, 0, -.1, .3],
                           "A": [.2, .3, .3, -.1, -.2, .4]})[columns]
    available = pd.DataFrame({"B": [True, True, False, True, True, False],
                              "A": [True, True, True, True, True, False]})[columns]
    # Positive tie, strict winner, second choice, zero, negative, no available action.
    expected = ["A", "B", "A", "none", "none", "none"]
    named = recommend_treatment(uplift, control="none", available=available)
    positional = recommend_treatment(uplift.to_numpy(), columns, control="none",
                                      available=available.to_numpy())
    np.testing.assert_array_equal(named, expected)
    np.testing.assert_array_equal(positional, expected)


@pytest.mark.parametrize("active, control", [("a", "a\0"), (2**53 + 1, float(2**53))])
def test_distinct_labels_survive_selection_and_evaluation(active, control):
    policy = recommend_treatment([[.2], [0]], [active], control=control)
    assert policy.tolist() == [active, control]
    with pytest.warns(UserWarning, match="control where the policies differ"):
        result = evaluate_policy([1, 0], [active, control], policy, control=control,
                                 propensity={active: .5, control: .5})
    assert (result.n_matches, result.n_control) == (2, 1)
    assert result.gain == 1


def test_dataframe_columns_match_exact_action_labels():
    n = 2**24
    effects = pd.DataFrame([[.2, .1]], columns=pd.Index([np.float32(n), 2], dtype=object))
    assert recommend_treatment(effects, [n, 2], control=0).tolist() == [n]
    with pytest.raises(ValueError, match="uplift columns"):
        recommend_treatment(effects, [n + 1, 2], control=0)
    with pytest.raises(ValueError, match="available columns"):
        recommend_treatment(effects.to_numpy(), [n + 1, 2], control=0, available=effects > 0)
    with pytest.raises(ValueError, match="outcome_predictions columns"):
        evaluate_policy([1], [2], [2], control=2, propensity={n + 1: .5, 2: .5},
                        outcome_predictions=effects, outcome_labels=[n + 1, 2])


def test_reject_misaligned_uplift_labels_and_masks():
    effects = pd.DataFrame({"A": [.4, .1], "B": [.2, .3]}, index=[5, 9])
    mask = effects > .2
    for bad in (mask.iloc[::-1], mask[["B", "A"]], mask[["A"]], mask.astype(int)):
        with pytest.raises(ValueError):
            recommend_treatment(effects, control="C", available=bad)
    with pytest.raises(ValueError):
        recommend_treatment(effects, ["B", "A"], control="C")
    for labels in (None, ["A"], ["A", "A"], ["A", "C"]):
        with pytest.raises(ValueError):
            recommend_treatment(effects.to_numpy(), labels, control="C")


@pytest.fixture
def holdout():
    return dict(y_true=[1, 1, 1, 1, 0, 1], treatment=list("ACCBBA"), policy=list("ABCABC"),
                control="C", propensity={"B": .25, "C": .5, "A": .25})


def test_ips_averages_over_every_customer(holdout):
    result = evaluate_policy(**holdout)
    # The B match has weight four but reward zero. Self-normalizing would give
    # 6 / 10 vs 4 / 4, reversing the sign of the gain in this small sample.
    assert (result.n_matches, result.n_control) == (3, 2)
    assert result.value == pytest.approx((4 + 2 + 0) / 6)
    assert result.control_value == pytest.approx((2 + 2) / 6)
    assert result.gain == pytest.approx(1 / 3)


def test_dr_corrects_both_rules_and_uses_outcome_labels(holdout):
    levels = pd.DataFrame({"C": [.5] * 6, "A": [.75] * 6, "B": [.25] * 6})
    named = evaluate_policy(**holdout, outcome_predictions=levels)
    permuted = levels[["B", "C", "A"]]
    positional = evaluate_policy(**holdout, outcome_predictions=permuted.to_numpy(),
                                  outcome_labels=permuted.columns)
    for result in (named, positional):
        # Both prediction means are .5. The matched residuals have different signs.
        assert result.value == pytest.approx(.5 + (1 + 1 - 1) / 6)
        assert result.control_value == pytest.approx(.5 + (1 + 1) / 6)
        assert result.gain == pytest.approx(-1 / 6)
        assert (result.n_matches, result.n_control) == (3, 2)


def test_row_specific_propensities_allow_an_unavailable_alternative():
    p = pd.DataFrame({"C": [.5, .75, .25], "B": [0, .25, .5], "A": [.5, 0, .25]})
    result = evaluate_policy([1, 0, 1], list("ABC"), list("ABB"), control="C", propensity=p)
    assert result.value == pytest.approx(2 / 3)
    assert result.control_value == pytest.approx(4 / 3)
    assert result.gain == pytest.approx(-2 / 3)


def test_float32_propensity_roundoff():
    # The row sums to 1 minus about 1.12e-7 when accumulated in double precision.
    row = np.array([.76618403, .15484186, .0193194, .0596546], dtype=np.float32)
    frame = pd.DataFrame([row, row], columns=list("ABCD"))
    data = dict(y_true=[1, 0], treatment=["A", "B"], policy=["A", "A"], control="B")
    for p in (frame, dict(zip(frame.columns, row))):
        result = evaluate_policy(**data, propensity=p)
        assert result.value == pytest.approx(.5 / float(row[0]), rel=1e-12)

    for p in (frame.astype(float), frame.astype({"A": float}), frame * np.float32(.99999)):
        with pytest.raises(ValueError, match="sum to one"):
            evaluate_policy(**data, propensity=p)


def test_always_choosing_control_has_zero_gain(holdout):
    holdout["policy"] = ["C"] * 6
    levels = pd.DataFrame({"C": [0, .2, .7, .1, .4, .1], "A": .3, "B": .6})
    result = evaluate_policy(**holdout, outcome_predictions=levels)
    assert result.n_matches == result.n_control == 2
    assert result.value == pytest.approx((1.5 + 2 * (.8 + .3)) / 6)
    assert result.value == result.control_value
    assert result.gain == 0


@pytest.mark.parametrize("unsupported", ["logged", "chosen", "control"])
def test_zero_probability_on_a_required_action(unsupported):
    # The last row has positive probability for all three actions.
    zero = {"logged": "A", "chosen": "B", "control": "C"}[unsupported]
    p = pd.DataFrame({a: [0 if a == zero else .5, 1 / 3] for a in "ABC"})
    with pytest.raises(ValueError):
        evaluate_policy([0, 1], ["A", "C"], ["B", "C"], control="C", propensity=p)


@pytest.mark.parametrize("propensity", [
    {"A": .5, "C": .5},
    {"A": .5, "B": .25, "C": .5},
    {"A": -.25, "B": .75, "C": .5},
    {"A": .5, "B": np.nan, "C": .5},
    {"A": 1., "B": 1e-9, "C": 1e-9},
    pd.DataFrame(np.full((6, 3), 1 / 3), columns=["A", "A", "C"]),
])
def test_invalid_assignment_design(holdout, propensity):
    holdout["propensity"] = propensity
    with pytest.raises(ValueError):
        evaluate_policy(**holdout)


def test_positive_support_but_no_matching_assignment():
    # B was possible for both customers. Neither happened to receive it.
    data = dict(y_true=[1, 1], treatment=["C", "A"], policy=["B", "B"],
                control="C", propensity={"A": .25, "B": .25, "C": .5})
    with pytest.warns(UserWarning):
        ips = evaluate_policy(**data)
    with pytest.warns(UserWarning):
        dr = evaluate_policy(**data, outcome_predictions=pd.DataFrame(
            {"A": [.5, .5], "B": [.2, .6], "C": [.5, .5]}))
    assert ips.n_matches == dr.n_matches == 0
    assert ips.value == 0
    assert dr.value == pytest.approx(.4)


def test_no_control_assignment_is_not_a_zero_reward():
    with pytest.warns(UserWarning):
        result = evaluate_policy([0, 0], [1, 1], [1, 1], control=0, propensity={0: .5, 1: .5})
    assert result.value == result.control_value == 0
    assert (result.n_matches, result.n_control) == (2, 0)


@pytest.mark.parametrize("name", ["treatment", "policy", "propensity", "outcome_predictions"])
def test_pandas_rows_must_be_aligned(holdout, name):
    rows = [10, 2, 8, 5, 1, 3]
    for key in ("y_true", "treatment", "policy"):
        holdout[key] = pd.Series(holdout[key], index=rows)
    holdout["propensity"] = pd.DataFrame(holdout["propensity"], index=rows)
    holdout["outcome_predictions"] = pd.DataFrame(.5, index=rows, columns=list("ABC"))
    holdout[name] = holdout[name].iloc[::-1]
    with pytest.raises(ValueError):
        evaluate_policy(**holdout)


@pytest.mark.parametrize("kind", ["flat", "tuples", "multi"])
@pytest.mark.parametrize("n, rounded", [
    (2**24, np.float32(2**24)),
    (2**53, np.longdouble(2**53)),
    (2**53, np.clongdouble(2**53)),
    (np.uint64(2**63), np.clongdouble(2**63)),
])
def test_policy_compares_object_ids_without_rounding(kind, n, rounded):
    def ids(first, flags=(0, 1)):
        if kind == "flat":
            return pd.Index([first, "b"])
        if kind == "multi":
            return pd.MultiIndex.from_arrays([[first, "b"], flags])
        return pd.Index([(first, flags[0]), ("b", flags[1])], tupleize_cols=False)

    y = pd.Series([0, 1], index=ids(int(n) + 1))
    treatment = pd.Series([0, 1], index=ids(rounded, (False, True)))
    kwargs = dict(control=0, propensity={0: .5, 1: .5})
    with pytest.raises(ValueError, match="indices"):
        evaluate_policy(y, treatment, [1, 1], **kwargs)

    y.index = ids(n)
    assert evaluate_policy(y, treatment, [1, 1], **kwargs).gain == 1


def test_string_ids_still_require_the_same_order():
    y = pd.Series([0, 1], index=pd.Index(["a", "b"], dtype=object))
    treatment = pd.Series([0, 1], index=pd.Index(["a", "b"], dtype=object))
    kwargs = dict(control=0, propensity={0: .5, 1: .5})
    assert evaluate_policy(y, treatment, [1, 1], **kwargs).gain == 1
    with pytest.raises(ValueError, match="indices"):
        evaluate_policy(y, treatment.iloc[::-1], [1, 1], **kwargs)


@pytest.mark.parametrize("dtype", [np.float32, np.complex64, np.complex128])
def test_matching_tuple_ids_with_a_missing_value(dtype):
    ids = pd.Index([(1, dtype(np.nan)), (2, "b")], tupleize_cols=False)
    y = pd.Series([0, 1], index=ids)
    treatment = pd.Series([0, 1], index=ids.copy())
    assert evaluate_policy(y, treatment, [1, 1], control=0, propensity={0: .5, 1: .5}).gain == 1


def test_aligned_multiindex_with_missing_level_values(holdout):
    def index(first, missing=None):
        return pd.MultiIndex.from_arrays([[first, missing, 3, 4, 5, 6], list("abcdef")])

    # Construct the two indices separately so missing entries need not share an object.
    holdout["y_true"] = pd.Series(holdout["y_true"], index=index(2**53 + 1))
    holdout["treatment"] = pd.Series(holdout["treatment"], index=index(2**53 + 1))
    assert evaluate_policy(**holdout).gain == pytest.approx(1 / 3)

    flat = list(holdout["y_true"].index)
    flat[0] = (float(2**53), "a")
    for wrong in (index(2**53 + 1, 2), index(float(2**53)), pd.Index(flat, tupleize_cols=False)):
        holdout["treatment"].index = wrong
        with pytest.raises(ValueError, match="indices"):
            evaluate_policy(**holdout)

    holdout["y_true"].index = index(2**53)
    holdout["treatment"].index = holdout["y_true"].index.to_flat_index()
    assert evaluate_policy(**holdout).gain == pytest.approx(1 / 3)


def test_missing_outcomes_and_ambiguous_columns(holdout):
    levels = np.ones((6, 3))
    for labels in (None, ["A", "A", "C"], ["A", "B", "other"]):
        with pytest.raises(ValueError):
            evaluate_policy(**holdout, outcome_predictions=levels, outcome_labels=labels)
    holdout["y_true"][1] = np.nan  # Missing even though the recommendation does not match.
    with pytest.raises(ValueError):
        evaluate_policy(**holdout)


def test_matches_only_where_the_rules_agree():
    with pytest.warns(UserWarning, match="where the policies differ") as messages:
        result = evaluate_policy([1, 1], ["C", "B"], ["C", "A"], control="C",
                                 propensity={"C": .5, "A": .3, "B": .2})
    assert len(messages) == 2
    assert result.n_matches == result.n_control == 1
    assert result.gain == 0


def test_dr_uses_each_customers_predictions_and_assignment_probability():
    probabilities = pd.DataFrame({"A": [.25, .5, .75], "C": [.75, .5, .25]})
    predictions = pd.DataFrame({"C": [.5, .7, .1], "A": [.8, .3, .6]})
    result = evaluate_policy([1, 0, 0], list("ACA"), list("AAC"), control="C",
                             propensity=probabilities, outcome_predictions=predictions)
    assert result.value == pytest.approx((.8 + .2 / .25 + .3 + .1) / 3)
    assert result.control_value == pytest.approx((.5 + .7 - .7 / .5 + .1) / 3)


def test_bootstrap_pairs_the_two_rules_on_each_draw():
    # IPS contributions are [2, 0] for A and [0, 2] for control. Seed 5
    # samples (1, 0), (1, 1), (0, 0), (0, 1), the four possible pairs.
    data = dict(y_true=[1, 1], treatment=["A", "C"], policy=["A", "A"],
                control="C", propensity={"A": .5, "C": .5})
    plain = evaluate_policy(**data)
    boot = evaluate_policy(**data, n_bootstrap=4, confidence_level=.5, random_state=5)
    assert "gain_interval" not in plain
    assert all(boot[key] == value for key, value in plain.items())
    assert boot.value_interval == boot.control_value_interval == (.75, 1.25)
    # The paired gains are [0, -2, 2, 0]. Subtracting the two lower or
    # the two upper value quantiles would incorrectly give zero.
    assert boot.gain_interval == (-.5, .5)


def test_dr_bootstrap_matches_resampling_complete_holdout_rows():
    index = [51, 9, 21, 3]
    treatment = pd.Series(list("ACAC"), index=index)
    y = pd.Series([1, 0, 0, 1], index=index)
    policy = pd.Series(list("AAAC"), index=index)
    p = pd.DataFrame({"A": [.25, .5, .75, .5], "C": [.75, .5, .25, .5]}, index=index)
    levels = pd.DataFrame({"C": [.3, .2, .1, .6], "A": [.8, .7, .6, .5]}, index=index)
    args = dict(control="C", propensity=p, outcome_predictions=levels,
                n_bootstrap=100, random_state=11)
    result = evaluate_policy(y, treatment, policy, **args)
    assert result == evaluate_policy(y, treatment, policy, **args)
    # Recompute both DR scores from the original rows on each draw.
    def dr(row, action):
        prediction = levels.loc[row, action]
        if treatment[row] == action:
            prediction += (y[row] - prediction) / p.loc[row, action]
        return prediction

    samples = []
    for draw in np.random.RandomState(11).choice(index, size=(100, 4)):
        value = np.mean([dr(i, policy[i]) for i in draw])
        control = np.mean([dr(i, "C") for i in draw])
        samples.append([value, control, value - control])
    expected = np.quantile(samples, [.025, .975], axis=0).T
    np.testing.assert_allclose(
        [result.value_interval, result.control_value_interval, result.gain_interval], expected
    )


def test_bootstrap_distinguishes_constant_gain_missing_matches_and_missing_support():
    options = dict(control="C", propensity={"A": .5, "C": .5}, n_bootstrap=20, random_state=1)
    same = evaluate_policy([1, 0], list("CA"), list("CC"), **options)
    assert same.gain_interval == (0., 0.)
    assert same.value_interval == same.control_value_interval == (0., 2.)
    zeros = evaluate_policy([0, 0], list("CA"), list("AA"), **options)
    assert zeros.value_interval == zeros.gain_interval == (0., 0.)
    with pytest.warns(UserWarning, match="No assignments match"):
        missing = evaluate_policy([1, 0], list("CC"), list("AA"), **options)
    assert np.isnan(missing.value_interval).all() and np.isnan(missing.gain_interval).all()
    assert np.isfinite(missing.control_value_interval).all()
    with pytest.warns(UserWarning, match="where the policies differ"):
        partial = evaluate_policy([1, 0], list("CA"), list("CA"), **options)
    assert np.isnan(partial.gain_interval).all()
    with pytest.raises(ValueError, match="positive probability"):
        evaluate_policy([1, 0], list("CC"), list("AA"), control="C",
                        propensity={"A": 0, "C": 1}, n_bootstrap=20)


@pytest.mark.parametrize("changes", [
    {"n_bootstrap": 0}, {"n_bootstrap": 1}, {"n_bootstrap": 2.5},
    {"confidence_level": 0}, {"confidence_level": 1}, {"confidence_level": np.nan},
])
def test_invalid_bootstrap_parameters(holdout, changes):
    with pytest.raises(ValueError):
        evaluate_policy(**holdout, **{"n_bootstrap": 4, **changes})


def test_paired_policy_value_and_interval():
    # The two rules agree on the last two rows, which contribute equally.
    inputs = dict(y_true=[1, 0, 1, 1, 1, 0], treatment=list("ABBACC"),
                  policy=list("ABABCC"), reference_policy=list("BABACC"),
                  propensity={"A": .5, "B": .25, "C": .25})
    result = evaluate_policy(**inputs, n_bootstrap=100, random_state=7)
    reverse = evaluate_policy(**(inputs | {"policy": inputs["reference_policy"],
                                          "reference_policy": inputs["policy"]}),
                              n_bootstrap=100, random_state=7)
    assert result.value == pytest.approx(6 / 6)
    assert result.reference_value == pytest.approx(10 / 6)
    assert result.gain == pytest.approx(-4 / 6)
    assert (result.n_matches, result.n_reference, result.n_disagreements) == (4, 4, 4)
    assert result.gain_interval == pytest.approx(tuple(-x for x in reverse.gain_interval[::-1]))


def test_paired_policy_needs_holdout_evidence_where_it_differs(holdout):
    holdout.pop("control")
    # This reference matches after the first row but never on the disagreement.
    reference = list("CBCABC")
    with pytest.warns(UserWarning, match="reference policy where the policies differ"):
        result = evaluate_policy(**holdout, reference_policy=reference,
                                 n_bootstrap=20, random_state=7)
    assert result.n_reference == 2
    assert result.n_disagreements == 1
    assert np.isfinite(result.reference_value_interval).all()
    assert np.isnan(result.gain_interval).all()


def test_paired_policy_checks_probability_alignment_and_reference_choice(holdout):
    reference = pd.Series(list("ABCABC"), index=[6, 5, 4, 3, 2, 1])
    with pytest.raises(ValueError, match="exactly one"):
        evaluate_policy(**holdout, reference_policy=reference)
    holdout.pop("control")
    with pytest.raises(ValueError, match="exactly one"):
        evaluate_policy(**holdout)
    holdout["y_true"] = pd.Series(holdout["y_true"], index=[1, 2, 3, 4, 5, 6])
    with pytest.raises(ValueError, match="indices must match"):
        evaluate_policy(**holdout, reference_policy=reference)
    with pytest.raises(ValueError, match="positive probability"):
        evaluate_policy([1, 0], list("AB"), list("AB"), reference_policy=list("BB"),
                        propensity=pd.DataFrame({"A": [1, .5], "B": [0, .5]}))


def test_constant_reference_policy_matches_control_with_dr(holdout):
    predictions = pd.DataFrame({"A": [.8] * 6, "B": [.4] * 6, "C": [.6] * 6})
    options = dict(outcome_predictions=predictions, n_bootstrap=40, random_state=22)
    reference = holdout.pop("control")
    legacy = evaluate_policy(**holdout, control=reference, **options)
    paired = evaluate_policy(**holdout, reference_policy=[reference] * 6, **options)
    assert legacy.value == paired.value
    assert legacy.control_value == paired.reference_value
    assert legacy.control_value_interval == paired.reference_value_interval
    assert legacy.gain_interval == paired.gain_interval
    assert legacy.n_control == paired.n_reference
    assert {"reference_value", "n_reference", "n_disagreements"}.isdisjoint(legacy)
