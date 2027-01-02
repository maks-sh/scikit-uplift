from decimal import Decimal
from fractions import Fraction

import pytest
import numpy as np
import pandas as pd

from numpy.testing import assert_allclose

from ..viz import (
    plot_qini_curve,
    plot_uplift_curve,
    plot_uplift_preds,
    plot_uplift_by_percentile,
    plot_treatment_balance_curve
)
from ..metrics import (
    qini_curve,
    perfect_qini_curve,
    uplift_curve,
    perfect_uplift_curve,
    uplift_by_percentile
)
from ..viz import UpliftCurveDisplay

from sklearn.tree import DecisionTreeClassifier
from ..models import SoloModel

import matplotlib as mpl
import matplotlib.pyplot as plt


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


def make_predictions():
    X_train, y_train, treat_train = (
        np.array([[5.1, 3.5, 1.4, 0.2], [4.9, 3.0, 1.4, 0.2], [4.7, 3.2, 1.3, 0.2]]),
        np.array([0.0, 0.0, 1.0]),
        np.array([0.0, 1.0, 1.0])
    )
    X_val, y_val, treat_val = (
        np.array([[5.1, 3.4, 1.5, 0.2], [5.0, 3.5, 1.3, 0.3], [4.5, 2.3, 1.3, 0.3]]),
        np.array([0.0, 1.0, 0.0]),
        np.array([0.0, 1.0, 1.0])
    )

    model = DecisionTreeClassifier(random_state=0)

    s_model = SoloModel(model)
    s_model = s_model.fit(X_train, y_train, treat_train)
    uplift_preds = s_model.predict(X_val)

    return y_val, uplift_preds, treat_val


@pytest.mark.parametrize("random", [True, False])
@pytest.mark.parametrize("perfect", [True, False])
@pytest.mark.parametrize("negative_effect", [True, False])
def test_plot_qini_curve(random, perfect, negative_effect):
    y_true, uplift, treatment = make_predictions()

    viz = plot_qini_curve(y_true, uplift, treatment, random, perfect, negative_effect)

    x_actual, y_actual = qini_curve(y_true, uplift, treatment)

    assert_allclose(viz.x_actual, x_actual)
    assert_allclose(viz.y_actual, y_actual)

    if random:
        x_baseline, y_baseline = x_actual, x_actual * y_actual[-1] / len(y_true)
        assert_allclose(viz.x_baseline, x_baseline)
        assert_allclose(viz.y_baseline, y_baseline)

    if perfect:
        x_perfect, y_perfect = perfect_qini_curve(
            y_true, treatment, negative_effect)

        assert_allclose(viz.x_perfect, x_perfect)
        assert_allclose(viz.y_perfect, y_perfect)

    assert isinstance(viz.line_, mpl.lines.Line2D)
    assert isinstance(viz.ax_, mpl.axes.Axes)
    assert isinstance(viz.figure_, mpl.figure.Figure)


@pytest.mark.parametrize(
    "qini_auc, estimator_name, expected_label",
    [
        (0.61, None, "plot_qini_curve = 0.61"),
        (0.61, "first", "first (plot_qini_curve = 0.61)"),
        (None, "None", "None")
    ]
)
def test_qini_default_labels(qini_auc, estimator_name, expected_label):
    x_actual = np.array([0, 1, 2, 3, 5, 6])
    y_actual = np.array([0.0, 1.0, 2.0, 3.0, 2.5, 1.5])

    disp = UpliftCurveDisplay(
        x_actual=x_actual,
        y_actual=y_actual,
        estimator_name=estimator_name
    ).plot(qini_auc, title="plot_qini_curve")

    assert disp.line_.get_label() == expected_label


@pytest.mark.parametrize("random", [True, False])
@pytest.mark.parametrize("perfect", [True, False])
def test_plot_uplift_curve(random, perfect):
    y_true, uplift, treatment = make_predictions()

    viz = plot_uplift_curve(y_true, uplift, treatment, random, perfect)

    x_actual, y_actual = uplift_curve(y_true, uplift, treatment)

    assert_allclose(viz.x_actual, x_actual)
    assert_allclose(viz.y_actual, y_actual)

    if random:
        x_baseline, y_baseline = x_actual, x_actual * y_actual[-1] / len(y_true)
        assert_allclose(viz.x_baseline, x_baseline)
        assert_allclose(viz.y_baseline, y_baseline)

    if perfect:
        x_perfect, y_perfect = perfect_uplift_curve(
            y_true, treatment)

        assert_allclose(viz.x_perfect, x_perfect)
        assert_allclose(viz.y_perfect, y_perfect)

    assert isinstance(viz.line_, mpl.lines.Line2D)
    assert isinstance(viz.ax_, mpl.axes.Axes)
    assert isinstance(viz.figure_, mpl.figure.Figure)


@pytest.mark.parametrize(
    "uplift_auc, estimator_name, expected_label",
    [
        (0.75, None, "plot_uplift_curve = 0.75"),
        (0.75, "first", "first (plot_uplift_curve = 0.75)"),
        (None, "None", "None")
    ]
)
def test_uplift_default_labels(uplift_auc, estimator_name, expected_label):
    x_actual = np.array([0, 1, 2, 3, 5, 6])
    y_actual = np.array([0.0, 1.0, 2.0, 3.0, 2.5, 1.5])

    disp = UpliftCurveDisplay(
        x_actual=x_actual,
        y_actual=y_actual,
        estimator_name=estimator_name
    ).plot(uplift_auc, title="plot_uplift_curve")

    assert disp.line_.get_label() == expected_label


@pytest.mark.parametrize("plot", [plot_qini_curve, plot_uplift_curve])
def test_plot_models_on_shared_axes(plot):
    y_true = [1, 0, 0, 1]
    treatment = [1, 0, 1, 0]
    _, ax = plt.subplots()
    first = plot(y_true, [4, 3, 2, 1], treatment, ax=ax, name="First")
    references = list(ax.lines[1:])
    second = plot(y_true, [1, 2, 3, 4], treatment, ax=ax, name="Second")
    third = plot(y_true, [1, 3, 2, 4], treatment, ax=ax, name="Third", perfect=False)
    fourth = plot(
        y_true, [2, 3, 4, 1], treatment, ax=ax, name="Fourth", random=False, perfect=False
    )

    assert [line.get_label() for line in references] == ["Random", "Perfect"]
    assert list(ax.lines) == [first.line_, *references, second.line_, third.line_, fourth.line_]


@pytest.mark.parametrize("kind", ["line", "bar"])
@pytest.mark.parametrize("string_percentiles", [True, False])
@pytest.mark.parametrize("strategy, treatment, bands, expected", [
    ("overall", [1, 1, 1, 0, 1, 0, 0, 0], [0, 0], .5),
    ("by_group", [1, 1, 0, 0, 0, 1, 0, 0], [1 / 3, 0], 2 / 3 - 2 / 5),
])
@pytest.mark.filterwarnings("error::FutureWarning")
def test_percentile_plot_overall_uplift(
    kind, string_percentiles, strategy, treatment, bands, expected
):
    args = ([1] * 4 + [0] * 4, list(range(8, 0, -1)), treatment)
    table = uplift_by_percentile(*args, strategy=strategy, bins=2, total=True)
    score = table.at["total", "uplift"]
    assert score == pytest.approx(expected)

    axes = plot_uplift_by_percentile(
        *args, strategy=strategy, bins=2, kind=kind, string_percentiles=string_percentiles,
    )
    ax = axes if kind == "line" else axes[0]
    assert ax.get_title() == f"Uplift by percentile\nOverall uplift = {score:.4f}"
    values = (
        ax.lines[2].get_ydata()
        if kind == "line"
        else [bar.get_height() for bar in ax.patches]
    )
    assert_allclose(values, bands)
    assert len(ax.get_xticks()) == 2


@pytest.mark.parametrize("y, expected", [
    ([1] * 4 + [0] * 4, .5),
    ([4, 3, 6, 5, 1, 2, 4, 6], -.75),
])
@pytest.mark.parametrize("strategy", ["overall", "by_group"])
@pytest.mark.parametrize("bins", [1, 2, 3])
@pytest.mark.filterwarnings("error::FutureWarning")
def test_percentile_plot_title_is_independent_of_ranking_and_bands(y, expected, strategy, bins):
    treatment = [1, 1, 1, 0, 1, 0, 0, 0]
    scores = np.arange(8)
    for ranking in [scores, -scores, [1, 5, 3, 7, 2, 6, 4, 8]]:
        args = y, ranking, treatment
        table = uplift_by_percentile(*args, strategy=strategy, bins=bins, total=True)
        ax = plot_uplift_by_percentile(*args, strategy=strategy, bins=bins)
        assert table.at["total", "uplift"] == pytest.approx(expected)
        assert ax.get_title() == f"Uplift by percentile\nOverall uplift = {expected:.4f}"
        assert_allclose(ax.lines[2].get_ydata(), table["uplift"].iloc[:-1])


@pytest.mark.parametrize("kind", ["line", "bar"])
def test_percentile_plot_shows_mean_outcomes_and_standard_errors(kind):
    y = [10, 12, 14, -1, 5, -2, 2, 4, 6, 8]
    scores = np.arange(10, 0, -1)[:, None]
    treatment = [1, 1, 1, 0, 0, 1, 1, 0, 0, 0]
    axes = plot_uplift_by_percentile(y, scores, treatment, bins=2, kind=kind)
    ylabel = "Uplift = treatment mean outcome - control mean outcome"
    if kind == "line":
        top = bottom = axes
        assert axes.get_ylabel() == ylabel
        assert_allclose([line.get_ydata() for line in axes.lines[:3]], [[12, 0], [2, 6], [10, -6]])
        assert_allclose(axes.lines[-1].get_ydata(), [0, 0])
    else:
        top, bottom = axes
        assert top.figure.texts[0].get_text() == ylabel
        assert bottom.get_title() == "Mean outcome by percentile"
        assert_allclose([bar.get_height() for bar in bottom.patches], [12, 0, 2, 6])
        assert_allclose([bar.get_height() for bar in top.patches], [10, -6])

    assert bottom.get_xlabel() == "Percentile"
    assert bottom.get_legend_handles_labels()[1][:2] == [
        "treatment\nmean outcome", "control\nmean outcome"
    ]
    # Treatment counts are 3 and 2. The pooled difference is 7.2 - 4.4 = 2.8.
    assert top.get_title() == "Uplift by percentile\nOverall uplift = 2.8000"
    errors = [c for c in top.collections if isinstance(c, mpl.collections.LineCollection)]
    endpoints = np.array(errors[-1].get_segments())[:, :, 1]
    se = np.sqrt([4 / 3 + 9, 4 + 4 / 3])
    assert_allclose(endpoints, np.array([[10], [-6]]) + np.column_stack((-se, se)))


@pytest.mark.parametrize("effect", [1e-9, -1e12])
def test_percentile_plot_title_keeps_small_and_large_effects_readable(effect):
    ax = plot_uplift_by_percentile([effect, 0, effect, 0], [4, 3, 2, 1], [1, 0, 1, 0], bins=1)
    assert ax.get_title().endswith(f"Overall uplift = {effect:.4e}")


def test_percentile_plot_continuous_mode_on_binary_subset():
    ax = plot_uplift_by_percentile(
        [0., 1., 0., 0.], [1] * 4, [1, 1, 0, 0], bins=1, outcome_type="continuous",
    )
    assert ax.get_ylabel() == "Uplift = treatment mean outcome - control mean outcome"
    # The treated observations have mean 0.5 and sample standard error 0.5.
    assert_allclose(ax.collections[0].get_segments()[0][:, 1], [0, 1])


def test_percentile_plot_missing_continuous_means_and_errors():
    ax = plot_uplift_by_percentile([2, 4, 4, 8], [4, 3, 2, 1], [1, 0, 0, 0], bins=2)
    assert ax.get_title().endswith("Overall uplift = -3.3333")
    assert_allclose(ax.lines[2].get_ydata(), [-2, np.nan])
    assert ax.lines[2].get_marker() == "o"
    assert_allclose(ax.lines[-1].get_ydata(), [0, 0])
    # Neither the singleton nor the empty treatment group has an error bar.
    assert all(segment.size == 0 for segment in ax.collections[0].get_segments())


@pytest.mark.parametrize("kind", ["line", "bar"])
@pytest.mark.filterwarnings("error::FutureWarning")
def test_percentile_plot_keeps_total_and_zero_line_with_missing_binary_group(kind):
    axes = plot_uplift_by_percentile([0, 1, 0, 1], [4, 3, 2, 1], [1, 0, 0, 0], bins=2, kind=kind)
    ax = axes if kind == "line" else axes[0]
    assert ax.get_title().endswith("Overall uplift = -0.6667")
    assert_allclose(ax.lines[-1].get_ydata(), [0, 0])
    if kind == "line":
        assert ax.lines[2].get_marker() == "o"
        values = ax.lines[2].get_ydata()
    else:
        values = [b.get_height() for b in ax.patches]
    assert_allclose(values, [-1, np.nan])


def test_percentile_plot_marks_zero_for_negative_uplift():
    ax = plot_uplift_by_percentile(
        [1, 0, 0, 1], [4, 3, 2, 1], [1, 0, 1, 0], bins=2,
    )
    assert [tick.get_text() for tick in ax.get_xticklabels()] == ["0-50", "50-100"]
    np.testing.assert_allclose(ax.lines[-1].get_ydata(), [0, 0])


def test_display_without_name_or_score_omits_legend():
    display = UpliftCurveDisplay([0, 1], [0, 2]).plot(auc_score=None)
    assert display.ax_.get_legend() is None
    np.testing.assert_array_equal(display.line_.get_ydata(), [0, 2])


@pytest.mark.parametrize("log", [False, True])
def test_plot_uplift_preds(log):
    trmnt_preds = np.array([1, 1, 0, 1, 1, 1])
    ctrl_preds = np.array([0, 1, 0, 1, 0, 1])

    viz = plot_uplift_preds(trmnt_preds, ctrl_preds, log=log, bins=5)

    assert isinstance(viz[0], mpl.axes.Axes)
    assert isinstance(viz[1], mpl.axes.Axes)
    assert isinstance(viz[2], mpl.axes.Axes)
    # The largest uplift is the difference between the transformed group scores.
    expected_max = np.log(2) if log else 1
    assert viz[2].dataLim.xmax == pytest.approx(expected_max)

    with pytest.raises(ValueError):
        plot_uplift_preds(trmnt_preds, ctrl_preds, log=True, bins=0)


def test_prediction_histogram_counts_and_edges():
    edges = [-4, 0, 2, 5]
    axes = plot_uplift_preds([-2, 1, 4], [1, 1, 4], bins=edges)
    assert isinstance(axes, np.ndarray)
    assert axes.shape == (3,)
    assert [ax.get_xlabel() for ax in axes] == [
        'Treatment prediction', 'Control prediction', 'Treatment prediction - Control prediction'
    ]
    # Differences are -3, 0 and 0. Check the upper steps of each histogram.
    for ax, counts in zip(axes, ([1, 1, 1], [0, 2, 1], [1, 2, 0])):
        assert ax.get_ylabel() == 'Count'
        steps = ax.patches[0].get_xy()[1:7]
        assert_allclose(steps[:, 0], np.repeat(edges, 2)[1:-1])
        assert_allclose(steps[:, 1], np.repeat(counts, 2))


@pytest.mark.parametrize('log', [False, True])
def test_unsigned_prediction_differences(log):
    axes = plot_uplift_preds(
        np.array([1, 255], dtype=np.uint8), np.array([3, 1], dtype=np.uint8),
        log=log, bins=np.int64(4)
    )
    expected = [-np.log(2), np.log(128)] if log else [-2, 254]
    assert_allclose(axes[2].dataLim.intervalx, expected)
    if log:
        assert axes[2].get_xlabel() == 'log1p(treatment) - log1p(control)'
        assert axes[2].get_title() == 'Difference of log predictions'
        assert axes[2].get_legend().get_texts()[0].get_text() == 'Difference'


@pytest.mark.parametrize('bins', [True, -1, 2.5, [], [0], [1, 0], [0, 0], [0, np.inf]])
def test_invalid_prediction_bins(bins):
    with pytest.raises(ValueError, match='bins'):
        plot_uplift_preds([1], [2], bins=bins)


@pytest.mark.parametrize('treatment, control', [
    ([], []), ([1], [1, 2]), ([[1, 2]], [2]), ([1], [[[2]]]),
    (np.ma.array([[1]], mask=True), [2]), ([np.nan], [2]), ([1], [np.inf]),
    ([1j], [1]), ([1], ['2']), ([1e308], [-1e308]),
])
def test_invalid_prediction_inputs(treatment, control):
    with pytest.raises(ValueError):
        plot_uplift_preds(treatment, control)


@pytest.mark.parametrize('treatment_column, control_column', [
    (True, True), (True, False), (False, True)
])
@pytest.mark.parametrize('log', [False, True])
def test_prediction_columns_pair_rows(treatment_column, control_column, log):
    treatment = np.array([1, 7])
    control = np.array([3, 7])
    axes = plot_uplift_preds(
        treatment[:, None] if treatment_column else treatment,
        control[:, None] if control_column else control,
        log=log
    )
    assert len(axes[2].patches) == 1
    expected = [-np.log(2), 0] if log else [-2, 0]
    assert_allclose(axes[2].dataLim.intervalx, expected)


def test_single_row_prediction_column():
    axes = plot_uplift_preds([[1]], [3], bins=[-3, -1, 0, 4])
    assert axes[2].patches[0].get_xy()[1, 1] == 1


def test_misaligned_prediction_inputs():
    import pandas as pd

    with pytest.raises(ValueError, match='indices'):
        plot_uplift_preds(pd.DataFrame({'pred': [1, 2]}), pd.Series([2, 1], index=[1, 0]))


@pytest.mark.parametrize('treatment, control', [([-1], [1]), ([1], [-2])])
def test_prediction_log_domain(treatment, control):
    with pytest.raises(ValueError, match='greater than -1'):
        plot_uplift_preds(treatment, control, log=True)


@pytest.mark.parametrize("strategy, kind", [("overall", "line"), ("by_group", "bar")])
def test_percentile_plot_row_alignment(strategy, kind):
    ids = ["b", "a", "b", "c", "d", "a", "e", "f"]
    y = pd.Series([1, 0, 0, 1, 1, 0, 1, 0], index=ids)
    scores = pd.DataFrame({"score": np.arange(8, 0, -1)}, index=ids)
    treatment = pd.Series([1, 0] * 4, index=ids)
    options = dict(strategy=strategy, kind=kind, bins=2)
    before = plt.get_fignums()
    with pytest.raises(ValueError, match="indices"):
        plot_uplift_by_percentile(y, scores, treatment.iloc[::-1], **options)
    different_ids = scores.set_axis(range(8))
    with pytest.raises(ValueError, match="indices"):
        plot_uplift_by_percentile(y, different_ids, treatment.to_numpy(), **options)
    assert plt.get_fignums() == before

    def plotted_values(result):
        if kind == "line":
            return result.lines[2].get_ydata()
        return [bar.get_height() for bar in result[0].patches]

    expected = plot_uplift_by_percentile(
        y.to_numpy(), scores.to_numpy(), treatment.to_numpy(), **options
    )
    for predictions in (scores, scores.to_numpy()):
        actual = plot_uplift_by_percentile(y, predictions, treatment, **options)
        assert_allclose(plotted_values(actual), plotted_values(expected))


def test_plot_uplift_by_percentile():
    y_true, uplift, treatment = make_predictions()

    viz = plot_uplift_by_percentile(
        y_true, uplift, treatment, strategy='overall',
        kind='line', bins=1, string_percentiles=True
    )

    assert viz.get_title() == "Uplift by percentile\nOverall uplift = 0.5000"
    assert viz.get_xlabel() == "Percentile"
    assert viz.get_ylabel() == "Uplift = treatment response rate - control response rate"
    assert isinstance(viz, mpl.axes.Axes)
    viz = plot_uplift_by_percentile(
        y_true, uplift, treatment, strategy='by_group',
        kind='bar', bins=1, string_percentiles=False
    )

    assert viz[0].get_title() == "Uplift by percentile\nOverall uplift = 0.5000"
    assert viz[1].get_xlabel() == "Percentile"
    assert viz[1].get_title() == "Response rate by percentile"
    assert isinstance(viz[0], mpl.axes.Axes)
    assert isinstance(viz[1], mpl.axes.Axes)
    viz = plot_uplift_by_percentile(
        y_true, uplift, treatment, strategy='by_group',
        kind='bar', bins=1, string_percentiles=True
    )

    assert viz[0].get_title() == "Uplift by percentile\nOverall uplift = 0.5000"
    assert viz[1].get_xlabel() == "Percentile"
    assert viz[1].get_title() == "Response rate by percentile"
    assert isinstance(viz[0], mpl.axes.Axes)
    assert isinstance(viz[1], mpl.axes.Axes)

    viz = plot_uplift_by_percentile(
        y_true, uplift, treatment, strategy='by_group',
        kind='line', bins=1, string_percentiles=False
    )
    assert isinstance(viz, mpl.axes.Axes)


@pytest.mark.parametrize(
    "strategy, kind, bins, string_percentiles",
    [
        ("new_strategy", "bar", 1, False),
        ("by_group", "new_bar", 1, False),
        ("by_group", "bar", 0, False),
        ("by_group", "bar", 100, False),
        ("by_group", "bar", 1, 5)

    ]
)
def test_plot_uplift_by_percentile_errors(strategy, kind, bins, string_percentiles):
    y_true, uplift, treatment = make_predictions()
    with pytest.raises(ValueError):
        viz = plot_uplift_by_percentile(y_true, uplift, treatment, strategy=strategy,
                                        kind=kind, bins=bins,
                                        string_percentiles=string_percentiles)


@pytest.mark.parametrize("random", [False, True])
def test_plot_treatment_balance_curve(random):
    y_true, uplift, treatment = make_predictions()

    viz = plot_treatment_balance_curve(uplift, treatment, random=random, winsize=0.5)

    assert viz.get_title() == "Treatment balance curve"
    assert viz.get_xlabel() == "Percentage targeted"
    assert viz.get_ylabel() == "Balance: treatment / (treatment + control)"
    assert isinstance(viz, mpl.axes.Axes)
    assert [line.get_label() for line in viz.lines] == (
        ["Model", "Random"] if random else ["Model"]
    )
    if random:
        assert_allclose(viz.lines[1].get_ydata(), treatment.mean())


def test_plot_treatment_balance_curve_alignment():
    index = [3, 1, 4, 2]
    uplift = pd.DataFrame({"score": [2, 4, 1, 3]}, index=index)
    treatment = pd.Series([0, 1, 0, 1], index=index)
    with pytest.raises(ValueError, match="Pandas indices"):
        plot_treatment_balance_curve(uplift, treatment.iloc[::-1], winsize=0.5)

    for scores in (uplift, uplift.to_numpy()):
        ax = plot_treatment_balance_curve(scores, treatment, winsize=0.5)
        assert_allclose(ax.lines[0].get_xdata(), [1, 50.5, 100])
        assert_allclose(ax.lines[0].get_ydata(), [1, 0.5, 0])
        plt.close(ax.figure)


@pytest.mark.parametrize("winsize", [
    -0.1, 0, 1, 5, np.nan, np.inf, -np.inf, [0.5], np.array([0.5]), 0.5j, None,
    np.timedelta64(1, "D"), Decimal("NaN"),
])
def test_plot_treatment_balance_errors(winsize):
    with pytest.raises(ValueError, match="winsize"):
        plot_treatment_balance_curve([4, 3, 2, 1], [1, 1, 0, 0], winsize=winsize)


@pytest.mark.parametrize("n, winsize, width", [
    (100, 0.29, 29),
    (300, 1 / 3, 100),
    (100, np.nextafter(0.29, 0), 28),
    (100, np.nextafter(0.29, 1), 29),
    (300, np.float16(1 / 3), 100),
    (100, np.float32(0.29), 29),
    (100, np.nextafter(np.float16(0.09), np.float16(0)), 8),
    (100, np.nextafter(np.float32(0.09), np.float32(0)), 8),
    (100, Fraction(29, 100), 29),
    (100, np.array(0.29), 29),
    (100, Decimal("0.29"), 29),
])
def test_plot_treatment_balance_window(n, winsize, width):
    uplift = np.arange(n)
    treatment = (uplift % 7 < 2).astype(int)
    ax = plot_treatment_balance_curve(uplift, treatment, winsize=winsize)

    ranked = treatment[::-1]
    expected = [ranked[i:i + width].mean() for i in range(n - width + 1)]
    assert_allclose(ax.lines[0].get_xdata(), np.linspace(1, 100, len(expected)))
    assert_allclose(ax.lines[0].get_ydata(), expected)


def test_plot_treatment_balance_empty_window():
    with pytest.raises(ValueError, match="winsize"):
        plot_treatment_balance_curve([1, 0], [0, 1], winsize=0.1)
