import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from sklift.viz import plot_qini_curve, plot_uplift_curve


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

    perfect = [line for line in ax.lines if line.get_label() == "Perfect"]
    assert len(perfect) == 2
    for line, display in zip(perfect, [first, second]):
        np.testing.assert_allclose(line.get_data(), (display.x_perfect, display.y_perfect))


@pytest.mark.parametrize("plot", [plot_qini_curve, plot_uplift_curve])
def test_binary_curve_plot_row_alignment(ax, plot):
    y = pd.Series([1, 0, 0, 1])
    scores = pd.DataFrame({"score": [4, 3, 2, 1]})
    t = pd.Series([1, 0, 1, 0])
    with pytest.raises(ValueError, match="indices"):
        plot(y, scores, t.iloc[::-1], ax=ax)
    with pytest.raises(ValueError, match="indices"):
        plot(y, scores.iloc[::-1], t.to_numpy(), ax=ax, perfect=False)
    assert not ax.lines
    display = plot(y, scores, t, ax=ax)
    positional = plot(y.to_numpy(), scores.to_numpy(), t.to_numpy(), ax=ax)
    np.testing.assert_array_equal(display.y_actual, positional.y_actual)
