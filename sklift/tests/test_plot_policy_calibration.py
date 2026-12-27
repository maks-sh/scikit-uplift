from xml.etree import ElementTree

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from sklift.metrics import policy_calibration_table
from sklift.viz import plot_policy_calibration


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


def test_signed_revenue_on_supplied_axes():
    _, (ax, other) = plt.subplots(ncols=2)
    result = plot_policy_calibration(
        [6.5, 4, 0, 2, -1.25, 3, .5, 1.5],
        np.repeat([3, 2, -1, -3], 2)[:, None], [1, 0, 0, 0, 1, 0, 1, 0],
        control=0, treatment_labels=[1], propensity={1: .25, 0: .75}, bins=2, ax=ax,
    )
    assert result is ax
    assert not other.has_data()
    points, = ax.collections
    # First band: (6.5 / .25 - (4 + 0 + 2) / .75) / 4 = 4.5.
    np.testing.assert_allclose(points.get_offsets(), [[2.5, 4.5], [-2, -2.25]])
    assert ax.get_xlabel() == "Mean predicted uplift"
    assert ax.get_ylabel() == "Estimated uplift (IPS)"
    line, = ax.lines
    assert line.get_label() == "Perfect calibration"
    assert line.get_linestyle() == "--"
    ax.figure.canvas.draw()
    diagonal = line.get_transform().transform(line.get_path().vertices)
    x, y = ax.transData.inverted().transform(diagonal).T
    np.testing.assert_allclose(x, y, atol=1e-12)
    assert x.min() <= -2.25 and x.max() >= 4.5
    assert ax.get_xlim()[0] <= -2.25 and ax.get_xlim()[1] >= 4.5
    np.testing.assert_allclose(ax.get_xlim(), ax.get_ylim())


def test_binary_outcomes_use_per_treatment_bands_and_row_probabilities():
    ids = [8, 5, 6, 9, 10, 7]
    y = pd.Series([1, 0, 1, 0, 1, 0], index=ids)
    treatment = pd.Series(list("ABCABC"), index=ids)
    scores = pd.DataFrame({"B": [.1] * 3 + [.3] * 3, "A": [.4] * 3 + [.1] * 3}, index=ids)
    p = pd.DataFrame({
        "C": [.5] * 6, "A": [.25] * 3 + [.1] * 3, "B": [.25] * 3 + [.4] * 3,
    }, index=ids)
    table = policy_calibration_table(y, scores, treatment, control="C", propensity=p)
    ax = plot_policy_calibration(y, scores, treatment, control="C", propensity=p)
    labels = ["Treatment B vs C", "Treatment A vs C"]
    assert [points.get_label() for points in ax.collections] == labels
    for action, points in zip(scores, ax.collections):
        rows = table.loc[table.treatment == action, ["predicted_uplift", "estimated_uplift"]]
        np.testing.assert_allclose(points.get_offsets(), rows)
    legend = {text.get_text() for text in ax.get_legend().get_texts()}
    assert legend == {*labels, "Perfect calibration"}
    with pytest.raises(ValueError, match="indices"):
        plot_policy_calibration(y, scores, treatment, control="C", propensity=p.iloc[::-1])


def test_omit_missing_bands_and_unobserved_arm_but_plot_zero():
    scores = pd.DataFrame({"A": [.2, .2, 0., 0.], "B": [.3] * 4})
    with pytest.warns(UserWarning, match="matches"):
        ax = plot_policy_calibration(
            [1, 0, 0, 0], scores, list("AAAC"), control="C",
            propensity={"A": .25, "B": .25, "C": .5},
        )
    points, = ax.collections
    assert points.get_label() == "Treatment A vs C"
    np.testing.assert_allclose(points.get_offsets(), [[0, 0]])
    assert ax.get_xlim()[0] < 0 < ax.get_xlim()[1]
    assert ax.get_ylim()[0] < 0 < ax.get_ylim()[1]


@pytest.mark.parametrize("treatment, bins", [([1, 0], 2), ([1, 1], 1), ([0, 0], 1)])
def test_no_estimable_bands_raises_before_drawing(treatment, bins):
    _, ax = plt.subplots()
    with pytest.warns(UserWarning, match="matches"), pytest.raises(ValueError, match="No .*bands"):
        plot_policy_calibration(
            [1, 0], [[.2], [.1]], treatment, control=0, treatment_labels=[1],
            propensity={0: .5, 1: .5}, bins=bins, ax=ax,
        )
    assert not ax.has_data()


def test_mixed_numeric_labels_remain_distinct():
    a, b = 2**53 + 1, float(2**53)
    ax = plot_policy_calibration(
        [1, 0, 1], [[.1, .2]] * 3, [a, b, 0], control=0, treatment_labels=[a, b],
        propensity={a: .25, b: .25, 0: .5},
    )
    first, second = ax.collections
    assert first.get_label() == f"Treatment {a} vs 0"
    assert second.get_label() == f"Treatment {b} vs 0"
    np.testing.assert_allclose(first.get_offsets(), [[.1, 2 / 3]])
    np.testing.assert_allclose(second.get_offsets(), [[.2, -2 / 3]])


def test_reusing_axes_keeps_one_diagonal():
    _, ax = plt.subplots()
    for action in ("_email", "sms"):
        plot_policy_calibration(
            [1, 0], [[.1], [.1]], [action, "C"], control="C", treatment_labels=[action],
            propensity={action: .5, "C": .5}, ax=ax,
        )
    assert len(ax.lines) == 1
    first, second = ax.collections
    assert not np.array_equal(first.get_paths()[0].vertices, second.get_paths()[0].vertices)
    labels = [text.get_text() for text in ax.get_legend().get_texts()]
    assert sorted(labels) == ["Perfect calibration", "Treatment _email vs C", "Treatment sms vs C"]


def test_saved_legend_preserves_coupon_prices_and_existing_math(tmp_path):
    _, ax = plt.subplots()
    ax.plot([0, 1], [0, 1], label=r"Treatment $\Delta$")
    plot_policy_calibration(
        [3, 1], [[2], [2]], ["Coupon $5", "Coupon $0"], control="Coupon $0",
        treatment_labels=["Coupon $5"], propensity={"Coupon $5": .5, "Coupon $0": .5}, ax=ax,
    )
    with plt.rc_context({"svg.fonttype": "none"}):
        ax.figure.savefig(tmp_path / "coupons.svg")
    svg = ElementTree.parse(tmp_path / "coupons.svg")
    text = "".join(svg.getroot().itertext())
    assert "Treatment Coupon $5 vs Coupon $0" in text
    assert "Δ" in text
