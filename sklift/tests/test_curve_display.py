import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from sklift.metrics import perfect_qini_curve, qini_curve
from sklift.viz import UpliftCurveDisplay, plot_qini_curve, plot_uplift_curve


@pytest.fixture
def ax():
    figure, axes = plt.subplots()
    yield axes
    plt.close(figure)


@pytest.mark.parametrize("plot", [plot_qini_curve, plot_uplift_curve])
@pytest.mark.parametrize("first_reference", ["Random", "Perfect"])
def test_add_missing_reference_on_shared_axes(ax, plot, first_reference):
    y = [1, 0, 1, 0, 1, 0]
    treatment = [1, 1, 0, 0, 1, 0]
    missing = "Perfect" if first_reference == "Random" else "Random"
    # A caller can choose a model label that matches the other reference.
    first = plot(y, [6, 5, 4, 3, 2, 1], treatment, ax=ax, label=missing,
                 random=first_reference == "Random", perfect=first_reference == "Perfect")
    reference = ax.lines[-1]
    assert reference.get_label() == first_reference

    # Ties change the sampling of the random line, but it is the same diagonal.
    second = plot(y, [1, 1, 2, 2, 3, 3], treatment, ax=ax)
    added = ax.lines[-1]
    assert added.get_label() == missing
    expected = ((second.x_perfect, second.y_perfect) if missing == "Perfect"
                else (second.x_baseline, second.y_baseline))
    np.testing.assert_allclose(added.get_data(), expected)
    assert list(ax.lines) == [first.line_, reference, second.line_, added]

    third = plot(y, [1, 2, 3, 4, 5, 6], treatment, ax=ax)
    assert list(ax.lines) == [first.line_, reference, second.line_, added, third.line_]
    assert len(ax.collections) == 2 + (first_reference == "Random")


def test_distinct_perfect_qini_curves_remain_visible(ax):
    y = [1, 0, 1, 0, 1, 0]
    treatment = [1, 1, 0, 0, 1, 0]
    uplift = [6, 5, 4, 3, 2, 1]
    first = plot_qini_curve(y, uplift, treatment, ax=ax, negative_effect=True)
    second = plot_qini_curve(y, uplift, treatment, ax=ax, negative_effect=False)

    perfect = [line for line in ax.lines if line.get_label().startswith("Perfect")]
    assert [line.get_label() for line in perfect] == [
        "Perfect (overall, negative_effect=True)", "Perfect (overall, negative_effect=False)"
    ]
    for line, display in zip(perfect, [first, second]):
        np.testing.assert_allclose(line.get_data(), (display.x_perfect, display.y_perfect))


def test_qini_strategies_on_shared_axes(ax):
    y = [1, 0, 1, 0, 1]
    treatment = [1, 1, 1, 0, 0]
    scores = np.array([5, 3, 2, 4, 1])
    args = (y, scores, treatment, True, True, True, ax, "First")
    first = plot_qini_curve(*args)
    same = plot_qini_curve(*args, strategy="overall")
    np.testing.assert_array_equal(same.line_.get_data(), first.line_.get_data())
    assert first.line_.get_label() == same.line_.get_label() == "First (AUC = 0.67)"
    with pytest.raises(TypeError):
        plot_qini_curve(*args, "by_group")

    second = plot_qini_curve(y, -scores[:, None], treatment, ax=ax, name="Second",
                             strategy="by_group", color="green", linestyle="--")
    assert isinstance(second, UpliftCurveDisplay)
    assert second.ax_ is ax and second.figure_ is ax.figure
    assert ax.get_xlabel() == "Number targeted"
    assert ax.get_ylabel() == "Number of incremental outcome"
    assert second.line_.get_color() == "green"
    assert second.line_.get_linestyle() == "--"
    assert second.line_.get_label() == "Second (AUC = -0.53)"
    np.testing.assert_allclose(second.x_actual, [0, 5 / 3, 5 / 2, 10 / 3, 5])
    np.testing.assert_allclose(second.line_.get_ydata(), [0, 0, -.5, -.5, .5], atol=1e-15)
    np.testing.assert_allclose(second.x_baseline, second.x_actual)
    np.testing.assert_allclose(second.y_baseline, second.x_actual / 10)
    assert [line.get_label() for line in ax.lines].count("Random") == 1
    perfect = [line for line in ax.lines if line.get_label().startswith("Perfect")]
    assert [line.get_label() for line in perfect] == ["Perfect (overall)", "Perfect (by_group)"]
    for line, strategy in zip(perfect, ("overall", "by_group")):
        expected = perfect_qini_curve(y, treatment, strategy=strategy)
        np.testing.assert_allclose(line.get_data(), expected)

    third = plot_qini_curve(y, scores, treatment, False, False, False, ax, strategy="by_group")
    assert third.line_.get_label() == "AUC = 1.80"
    assert third.x_baseline is third.y_baseline is None
    assert third.x_perfect is third.y_perfect is None
    assert ax.lines[-1] is third.line_


@pytest.mark.parametrize("first, second", [("overall", "by_group"), ("by_group", "overall")])
def test_qini_legend_updates_existing_references_only(ax, first, second):
    args = ([1, 0, 1, 0], [1, 0, 0, 1], [1, 1, 0, 0])
    labels = {"overall": "overall (AUC = 0.67)", "by_group": "by_group (AUC = 1.00)"}
    model = plot_qini_curve(*args, ax=ax, strategy=first, name=first, color="green", ls="--")
    assert [t.get_text() for t in ax.legend_.texts] == [labels[first], "Random", "Perfect"]
    reference = ax.lines[-1]
    reference.set_linestyle(":")
    plot_qini_curve(*args, ax=ax, strategy=second, name=second)
    expected = [labels[first], "Random", f"Perfect ({first})", labels[second],
                f"Perfect ({second})"]
    assert [t.get_text() for t in ax.legend_.texts] == expected
    assert model.line_.get_color() == "green" and model.line_.get_linestyle() == "--"
    assert ax.lines[2] is reference and reference.get_linestyle() == ":"

    # A model may have a user-supplied label identical to a reference label.
    custom = plot_qini_curve(*args, ax=ax, strategy=first, name="Model", label="Perfect")
    assert custom.line_.get_label() == "Perfect"
    assert [t.get_text() for t in ax.legend_.texts] == expected + ["Perfect"]


def test_identical_qini_references_share_one_line_across_effect_modes(ax):
    args = ([1, 0, 0, 0], [4, 3, 2, 1], [1, 1, 0, 0])
    for negative in (True, False):
        plot_qini_curve(*args, ax=ax, strategy="by_group", negative_effect=negative)
    assert [line.get_label() for line in ax.lines].count("Perfect") == 1
    assert len(ax.lines) == 4
    plot_qini_curve(*args, ax=ax)
    assert [line.get_label() for line in ax.lines if line.get_label().startswith("Perfect")] == [
        "Perfect (by_group, negative_effect=True/False)",
        "Perfect (overall, negative_effect=True)",
    ]


def test_different_samples_with_same_qini_settings_have_distinct_labels(ax):
    scores, treatment = [1, 0, 0, 1], [1, 1, 0, 0]
    for y in ([1, 0, 1, 0], [1, 0, 0, 0]):
        plot_qini_curve(y, scores, treatment, ax=ax)
    assert [t.get_text() for t in ax.legend_.texts if t.get_text().startswith("Perfect")] == [
        "Perfect (overall #1)", "Perfect (overall #2)"
    ]


def test_qini_legend_keeps_uplift_and_user_lines_unchanged(ax):
    args = ([1, 0, 1, 0], [1, 0, 0, 1], [1, 1, 0, 0])
    user_line, = ax.plot([0, 1], [0, 1], label="Perfect")
    plot_uplift_curve(*args, ax=ax)
    uplift_reference = ax.lines[-1]
    plot_qini_curve(*args, ax=ax)
    qini_reference = ax.lines[-1]
    qini_reference.set_label("My reference")
    plot_qini_curve(*args, ax=ax)
    plot_qini_curve(*args, ax=ax, strategy="by_group")
    assert user_line.get_label() == uplift_reference.get_label() == "Perfect"
    assert qini_reference.get_label() == "My reference"
    assert [t.get_text() for t in ax.legend_.texts].count("My reference") == 1


def test_qini_references_ignore_extra_points_on_straight_segments(ax):
    # Both references run from (0, 0) through (6, 0) to (8, -1).
    # The first one also has a point at (3, 0).
    scores = np.arange(8)
    first = plot_qini_curve([0] * 5 + [1] * 3, scores, [1] * 2 + [0] * 6, ax=ax)
    second = plot_qini_curve([0] * 7 + [1], scores, [1] * 4 + [0] * 4, ax=ax,
                             strategy="by_group")
    np.testing.assert_array_equal(first.x_perfect, [0, 3, 6, 8])
    np.testing.assert_array_equal(second.x_perfect, [0, 6, 8])
    assert [t.get_text() for t in ax.legend_.texts].count("Perfect") == 1
    assert len(ax.lines) == 4


@pytest.mark.parametrize("treated, control, a, b", [
    (2, 3, 1, 1), (30, 22, 15, 11), (1001, 999, 500, 499),
])
def test_qini_strategies_share_one_diagonal_despite_roundoff(ax, treated, control, a, b):
    treatment = np.repeat([1, 0], [treated, control])
    y = np.repeat([1, 0, 1, 0], [a, treated - a, b, control - b])
    scores = np.arange(len(y))
    for strategy in ("overall", "by_group"):
        plot_qini_curve(y, scores, treatment, ax=ax, strategy=strategy)
    assert [line.get_label() for line in ax.lines].count("Random") == 1
    y[treated] = 0
    plot_qini_curve(y, scores, treatment, ax=ax, strategy="by_group")
    assert [line.get_label() for line in ax.lines].count("Random") == 2


@pytest.mark.parametrize("y, negative_effect, has_reference", [
    ([1, 1, 0, 0], True, True),
    ([1, 1, 0, 0], False, True),
    ([1, 0, 1, 0], False, True),
    ([1, 0, 1, 1], False, False),
])
def test_qini_by_group_shows_available_curves(ax, y, negative_effect, has_reference):
    treatment = [1, 1, 0, 0]
    scores = [4, 3, 2, 1]
    display = plot_qini_curve(y, scores, treatment, negative_effect=negative_effect,
                              ax=ax, name="Model", strategy="by_group")
    assert display.line_.get_label() == "Model (AUC = undefined)"
    np.testing.assert_allclose(display.line_.get_data(), qini_curve(
        y, scores, treatment, strategy="by_group"))
    assert display.perfect is has_reference
    assert ax.lines[1].get_label() == "Random"
    if has_reference:
        expected = perfect_qini_curve(y, treatment, negative_effect, strategy="by_group")
        np.testing.assert_allclose(ax.lines[2].get_data(), expected)
    else:
        assert display.x_perfect is display.y_perfect is None
        assert len(ax.lines) == 2

    hidden = plot_qini_curve(y, scores, treatment, False, False, negative_effect, ax,
                             strategy="by_group")
    assert hidden.line_.get_label() == "AUC = undefined"
    assert ax.lines[-1] is hidden.line_


def test_qini_plot_propagates_validation_errors(ax):
    args = ([1, 0, 1, 1], [4, 3, 2, 1], [1, 1, 0, 0])
    with pytest.raises(ValueError, match="strategy"):
        plot_qini_curve(*args, ax=ax, strategy="unknown")
    with pytest.raises(TypeError, match="bool"):
        plot_qini_curve(*args, ax=ax, negative_effect=1, strategy="by_group", perfect=False)
    with pytest.raises(ValueError, match="negative_effect"):
        plot_qini_curve(*args, ax=ax, negative_effect=False)
    assert not ax.lines


@pytest.mark.parametrize("plot", [plot_qini_curve, plot_uplift_curve])
@pytest.mark.parametrize("strategy", ["overall", "by_group"])
def test_binary_curve_plot_row_alignment(ax, plot, strategy):
    # Duplicate customer labels are valid if the order of rows agrees.
    ids = ["second", "first", "second", "third"]
    y = pd.Series([1, 0, 0, 1], index=ids)
    scores = pd.DataFrame({"score": [4, 3, 2, 1]}, index=ids)
    t = pd.Series([1, 0, 1, 0], index=ids)
    with pytest.raises(ValueError, match="indices"):
        plot(y, scores, t.iloc[::-1], ax=ax, strategy=strategy)
    with pytest.raises(ValueError, match="indices"):
        plot(y, scores.iloc[::-1], t.to_numpy(), ax=ax, strategy=strategy, perfect=False)
    assert not ax.lines
    display = plot(y, scores, t, ax=ax, strategy=strategy)
    positional = plot(y.to_numpy(), scores.to_numpy(), t.to_numpy(), ax=ax, strategy=strategy)
    np.testing.assert_array_equal(display.y_actual, positional.y_actual)
