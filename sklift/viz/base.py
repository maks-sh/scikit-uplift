from collections import Counter
from decimal import Decimal
from numbers import Real

import matplotlib.pyplot as plt
import numpy as np
from sklearn.utils.validation import check_consistent_length

from ..utils import check_is_binary
from ..utils._validation import _check_indices, _numeric
from ..metrics import (
    uplift_curve, perfect_uplift_curve, uplift_auc_score,
    qini_curve, perfect_qini_curve, qini_auc_score,
    treatment_balance_curve, uplift_by_percentile, multi_treatment_qini_curve,
    policy_calibration_table
)
from ..metrics.metrics import (
    _UndefinedCurveError, _curve_inputs, _fractional_cutoff, _group_rank_score,
    _group_uplift_curve, _perfect_group_uplift, _ranked_groups,
)


def _prediction_vector(values, name):
    shape = np.shape(values)
    if len(shape) == 2 and shape[1] == 1:
        return _numeric(values, name, ndim=2)[:, 0]
    return _numeric(values, name, ndim=1)


def plot_uplift_preds(trmnt_preds, ctrl_preds, log=False, bins=100):
    """Plot histograms of treatment, control and uplift predictions.

    The third panel shows the treatment prediction minus the control
    prediction for each observation. All panels show observation counts.
    Predictions are converted to float64 before subtraction, so integers
    with magnitude above ``2**53`` may lose precision.

    Args:
        trmnt_preds (array-like): Finite real treatment predictions of
            shape (n_samples,) or (n_samples, 1).
        ctrl_preds (array-like): Finite real control predictions of
            shape (n_samples,) or (n_samples, 1) for the same observations
            in the same order. A single column is paired row by row
            with either shape. If both inputs are pandas Series or
            DataFrames, their indices must match.
        log (bool): Apply ``log1p`` to both predictions before subtraction.
            The third panel then shows ``log1p(treatment) - log1p(control)``.
            Both inputs must be greater than -1. Default is False.
        bins (int or sequence): Positive bin count for each panel
            (default 100), or at least two strictly increasing finite
            bin edges shared by all panels. Values outside the edges
            are excluded from the counts.

    Returns:
        numpy.ndarray: Array of three Matplotlib Axes in treatment,
        control and difference order.

    Raises:
        ValueError: If predictions are invalid or misaligned, a prediction
            is at most -1 in log mode, or the bins are invalid.
    """
    _check_indices(trmnt_preds, ctrl_preds)
    trmnt_preds = _prediction_vector(trmnt_preds, 'trmnt_preds')
    ctrl_preds = _prediction_vector(ctrl_preds, 'ctrl_preds')
    check_consistent_length(trmnt_preds, ctrl_preds)

    if isinstance(bins, (int, np.integer)):
        if isinstance(bins, bool) or bins <= 0:
            raise ValueError('bins must be a positive integer or a sequence of edges.')
        bins = int(bins)
    else:
        bins = _numeric(bins, 'bins', ndim=1)
        if bins.size < 2 or np.any(bins[1:] <= bins[:-1]):
            raise ValueError('bins must contain at least two strictly increasing edges.')

    treatment_label, control_label = 'Treatment prediction', 'Control prediction'
    if log:
        if np.any(trmnt_preds <= -1) or np.any(ctrl_preds <= -1):
            raise ValueError('Both predictions must be greater than -1 when log=True.')
        trmnt_preds = np.log1p(trmnt_preds)
        ctrl_preds = np.log1p(ctrl_preds)
        treatment_label, control_label = 'log1p(treatment)', 'log1p(control)'

    with np.errstate(over='ignore'):
        difference = trmnt_preds - ctrl_preds
    if not np.isfinite(difference).all():
        raise ValueError('Prediction differences must be finite.')

    _, axes = plt.subplots(ncols=3, nrows=1, figsize=(20, 7))
    axes[0].hist(
        trmnt_preds, bins=bins, alpha=0.3, color='b', label='Treated', histtype='stepfilled')
    axes[0].set_title('Treatment predictions')
    axes[0].set_xlabel(treatment_label)

    axes[1].hist(
        ctrl_preds, bins=bins, alpha=0.5, color='y', label='Not treated', histtype='stepfilled')
    axes[1].set_title('Control predictions')
    axes[1].set_xlabel(control_label)

    axes[2].hist(
        difference, bins=bins, alpha=0.5, color='green', label='Difference' if log else 'Uplift',
        histtype='stepfilled')
    axes[2].set_title('Difference of log predictions' if log else 'Uplift predictions')
    axes[2].set_xlabel(f'{treatment_label} - {control_label}')

    for ax in axes:
        ax.set_ylabel('Count')
        ax.legend()

    return axes


def _reference_points(label, x, y):
    points = np.column_stack((x, y))
    if label == "Perfect" and len(points) > 2:
        # A repeated vertex creates a zero-length segment that can
        # hide the bend on both sides of it in a direct display.
        points = points[np.r_[True, np.any(points[1:] != points[:-1], axis=1)]]
    if label in ("Perfect Qini", "Perfect") and len(points) > 2:
        # Compare only the bends. A ranking may add a point on a straight segment.
        dx, dy = np.diff(points, axis=0).T
        bends = dy[:-1] * dx[1:] != dy[1:] * dx[:-1]
        return points[np.r_[True, bends, True]]
    if label == "Random" and len(points) > 2:
        # Models with tied scores can sample the same diagonal at different x values.
        ends = points[[0, -1]]
        if ends[0, 0] < ends[1, 0] and np.all(np.diff(points[:, 0]) >= 0) and np.allclose(
            y, np.interp(x, ends[:, 0], ends[:, 1]), rtol=1e-12, atol=1e-14
        ):
            return ends
    return points


def _label_references(ax, line, setting):
    """Disambiguate distinct perfect references, including earlier calls on these axes."""
    # Several settings can produce the same curve. Keep one line for all of them.
    if not hasattr(line, "_sklift_curve_settings"):
        line._sklift_curve_settings = {}
    strategy, negative_effect = setting
    line._sklift_curve_settings.setdefault(strategy, set()).add(negative_effect)

    references = [ref for ref in ax.lines
                  if getattr(ref, "_sklift_reference", None) == line._sklift_reference
                  and hasattr(ref, "_sklift_curve_settings")]
    modes = set()
    for ref in references:
        modes.update(*ref._sklift_curve_settings.values())
    labels = []
    for ref in references:
        options = []
        for strategy, flags in ref._sklift_curve_settings.items():
            if len(modes) > 1:
                value = "/".join(map(str, sorted(flags, reverse=True)))
                options.append(f"{strategy}, negative_effect={value}")
            else:
                options.append(strategy)
        labels.append(" / ".join(options))
    counts = Counter(labels)
    for i, (ref, label) in enumerate(zip(references, labels), 1):
        # Respect labels the caller has edited on the axes.
        if ref.get_label() != getattr(ref, "_sklift_curve_label", "Perfect"):
            continue
        # Different samples can also give distinct curves for the same settings.
        suffix = f" #{i}" if counts[label] > 1 else ""
        ref._sklift_curve_label = f"Perfect ({label}{suffix})" if len(labels) > 1 else "Perfect"
        ref.set_label(ref._sklift_curve_label)


def _plot_reference(ax, x, y, label, *, setting=None):
    # Direct displays also use "Perfect" for uplift references.
    reference = "Perfect Qini" if setting is not None and setting[1] is not None else label
    for line in ax.lines:
        if getattr(line, "_sklift_reference", None) != reference:
            continue
        previous = _reference_points(reference, *line.get_data())
        current = _reference_points(reference, x, y)
        if np.array_equal(previous, current):
            break
        if (reference == "Perfect" and previous.shape == current.shape
                and np.allclose(previous, current, rtol=0,
                                atol=4 * np.spacing(float(current[-1, 0])))):
            break
        # Qini subtracts counts of order N, so even identical baselines
        # can differ by a few units of roundoff at scale N near zero.
        if (label == "Random" and previous.shape == current.shape == (2, 2)
                and np.array_equal(previous[:, 0], current[:, 0])
                and np.allclose(previous[:, 1], current[:, 1], rtol=0,
                                atol=4 * np.spacing(float(current[-1, 0])))):
            return
    else:
        line, = ax.plot(x, y, label=label)
        line._sklift_reference = reference
    if setting is not None:
        _label_references(ax, line, setting)


class UpliftCurveDisplay:
    """Qini and Uplift curve visualization.

    Args:
        x_actual (1D array-like): Horizontal coordinates of the model curve.
        y_actual (1D array-like): Model values matching x_actual.
        x_baseline (1D array-like, optional): Random curve coordinates.
        y_baseline (1D array-like, optional): Random values matching x_baseline.
        x_perfect (1D array-like, optional): Perfect curve coordinates.
        y_perfect (1D array-like, optional): Perfect values matching x_perfect.
        random (bool): Plotting a random curve
        perfect (bool): Plotting a perfect curve
        estimator_name (str): Name of estimator. If None, the estimator name is not shown.
    """

    def __init__(self, x_actual, y_actual, x_baseline=None,
                 y_baseline=None, x_perfect=None, y_perfect=None,
                 random=None, perfect=None, estimator_name=None):
        self.x_actual = x_actual
        self.y_actual = y_actual
        self.x_baseline = x_baseline
        self.y_baseline = y_baseline
        self.x_perfect = x_perfect
        self.y_perfect = y_perfect
        self.random = random
        self.perfect = perfect
        self.estimator_name = estimator_name

    def plot(self, auc_score, ax=None, name=None, title=None, **kwargs):
        """Plot visualization

        Args:
            auc_score (float): Area under curve.§
            ax (matplotlib axes): Axes object to plot on.
                If `None`, a new figure and axes is created. Default is None.
            name (str): Name of ROC Curve for labeling.
                If `None`, use the name of the estimator. Default is None.
            title (str): Title plot. Default is None.

        Returns:
            Object that stores computed values
        """
        name = self.estimator_name if name is None else name

        line_kwargs = {}
        if auc_score is not None and name is not None:
            line_kwargs["label"] = f"{name} ({title} = {auc_score:0.2f})"
        elif auc_score is not None:
            line_kwargs["label"] = f"{title} = {auc_score:0.2f}"
        elif name is not None:
            line_kwargs["label"] = name

        line_kwargs.update(**kwargs)

        if ax is None:
            fig, ax = plt.subplots()

        self.line_, = ax.plot(self.x_actual, self.y_actual, **line_kwargs)

        if self.random:
            _plot_reference(ax, self.x_baseline, self.y_baseline, "Random")
            ax.fill_between(self.x_actual, self.y_actual, self.y_baseline, alpha=0.2)

        if self.perfect:
            _plot_reference(ax, self.x_perfect, self.y_perfect, "Perfect",
                            setting=getattr(self, "_curve_reference", None))

        ax.set_xlabel('Number targeted')
        ax.set_ylabel('Number of incremental outcome')

        if "label" in line_kwargs:
            ax.legend(loc=u'upper left', bbox_to_anchor=(1, 1))

        self.ax_ = ax
        self.figure_ = ax.figure

        return self


def plot_qini_curve(y_true, uplift, treatment,
                    random=True, perfect=True, negative_effect=True, ax=None, name=None, *,
                    strategy="overall", **kwargs):
    """Plot the Qini curve and compare it with random targeting.

    The horizontal axis shows how many customers were selected.
    The vertical axis estimates extra responses among the treated
    customers in that audience. The User Guide explains
    :ref:`how to interpret the Qini curve and its area <qini-auc>`.

    Both strategies use the same random targeting line. The legend shows
    the Qini coefficient relative to the selected strategy's own reference.
    On shared axes, distinct perfect curves are labeled by strategy and,
    when the settings differ, by ``negative_effect``. Identical references
    share a single line.
    With ``'by_group'``, an undefined coefficient appears as ``AUC = undefined``.
    The plot still shows the model curve and any requested references that
    exist. A negative net gain rules out the reference without negative effects.

    Pandas inputs must have the same index in the same order. Other inputs
    are matched by position.

    Args:
        y_true (1d array-like): Observed binary outcomes (0 or 1).
        uplift (array-like): One predicted score per sample, with shape
            (n_samples,) or (n_samples, 1).
        treatment (1d array-like): Treatment (1) and control (0) labels.
        random (bool): Show the random targeting line. Default is True.
        perfect (bool): Show the perfect reference curve. Default is True.
        negative_effect (bool): Allow negative effects in the reference
            used by :func:`.qini_auc_score`. Default is True.
        ax (matplotlib.axes.Axes): Axes to draw on. If None, create new axes.
        name (str): Model name for the legend. Default is None.
        strategy (str): With ``'overall'`` (default), apply one score threshold
            to all customers. With ``'by_group'``, select the same fraction
            of each group in separate rankings. Linear interpolation can
            give fractional audience sizes.

            .. versionadded:: 0.9.0

        **kwargs: Extra arguments for the model line in Matplotlib.

    Returns:
        UpliftCurveDisplay: The plotted curves, axes (``ax_``) and
        figure (``figure_``).

    Raises:
        ValueError: If the inputs or strategy are invalid, or if
            ``'overall'`` cannot normalize the curve with ``negative_effect=False``.

    Example::

        import matplotlib.pyplot as plt
        from sklift.viz import plot_qini_curve

        purchased = [0, 1, 0, 1, 1, 0, 0, 1]
        scores = [0.4, 0.3, 0.2, 0.1, 0.0, -0.1, -0.2, -0.3]
        treatment = [0, 1, 1, 1, 0, 0, 1, 0]
        display = plot_qini_curve(purchased, scores, treatment, name="Coupon")
        display.ax_.set_title("Qini curve")
        display.figure_.tight_layout()
        plt.show()

    At four customers, the curve shows an estimated gain of two
    purchases. The legend shows ``AUC = 0.51``, the normalized Qini
    coefficient for the whole ranking.
    """
    check_consistent_length(y_true, uplift, treatment)
    check_is_binary(treatment)
    check_is_binary(y_true)

    x_actual, y_actual = qini_curve(y_true, uplift, treatment, strategy=strategy)

    if random:
        x_baseline, y_baseline = x_actual, x_actual * y_actual[-1] / len(y_true)
    else:
        x_baseline, y_baseline = None, None

    x_perfect, y_perfect = None, None
    try:
        if perfect:
            x_perfect, y_perfect = perfect_qini_curve(
                y_true, treatment, negative_effect, strategy=strategy)
        auc = qini_auc_score(y_true, uplift, treatment, negative_effect, strategy=strategy)
    except _UndefinedCurveError:
        # A by-group reference can exist even when it coincides with the baseline.
        auc = None
        label = kwargs.get("label", name)
        kwargs["label"] = f"{label} (AUC = undefined)" if label else "AUC = undefined"

    viz = UpliftCurveDisplay(
        x_actual=x_actual,
        y_actual=y_actual,
        x_baseline=x_baseline,
        y_baseline=y_baseline,
        x_perfect=x_perfect,
        y_perfect=y_perfect,
        random=random,
        perfect=x_perfect is not None,
        estimator_name=name,
    )

    viz._curve_reference = (strategy, negative_effect)
    return viz.plot(auc, ax=ax, title="AUC", **kwargs)


def plot_uplift_curve(y_true, uplift, treatment,
                      random=True, perfect=True, ax=None, name=None, *,
                      strategy='overall', **kwargs):
    """Plot Uplift curves from predictions.

    Pandas inputs must have the same index in the same order. Other inputs
    are matched by position.

    Args:
        y_true (1d array-like): Ground truth (correct) binary labels.
        uplift (array-like): Scores of shape (n_samples,) or (n_samples, 1).
        treatment (1d array-like): Treatment labels.
        random (bool): Draw the random baseline. Default is True.
        perfect (bool): Draw the perfect curve. Default is True.
        ax (object): Matplotlib axes. By default, create new axes.
        name (str): Model name for the legend.
        strategy (str): One threshold (``'overall'``, default) or equal
            coverage within each group (``'by_group'``). An undefined
            by-group score is marked in the legend.
        **kwargs: Line properties passed to Matplotlib.

    Returns:
        UpliftCurveDisplay: Curve coordinates, line, axes and figure.

    See also:
        :func:`sklift.metrics.uplift_auc_score`
        :func:`sklift.viz.plot_qini_curve`

    Example::

        from sklift.viz import plot_uplift_curve

        display = plot_uplift_curve(
            [1, 0, 1, 0], [1, 0, 0, 1], [1, 1, 0, 0],
            strategy="by_group", name="Model"
        )
    """
    x_perfect, y_perfect = None, None
    if isinstance(strategy, str) and strategy == "by_group":
        # Sort each group only once for the curve and the legend.
        inputs = _curve_inputs(y_true, uplift, treatment, strategy)
        treated, control = _ranked_groups(*inputs)
        x_actual, y_actual = _group_uplift_curve(treated, control)
        if perfect:
            x_perfect, y_perfect = _perfect_group_uplift(treated[0], control[0])
        try:
            auc = _group_rank_score(treated, control, negative_effect=True)
        except _UndefinedCurveError:
            auc = None
            label = kwargs.get("label", name)
            kwargs["label"] = f"{label} (AUC = undefined)" if label else "AUC = undefined"
    else:
        check_consistent_length(y_true, uplift, treatment)
        check_is_binary(treatment)
        check_is_binary(y_true)
        x_actual, y_actual = uplift_curve(y_true, uplift, treatment, strategy=strategy)
        if perfect:
            x_perfect, y_perfect = perfect_uplift_curve(y_true, treatment)
        auc = uplift_auc_score(y_true, uplift, treatment)

    if random:
        x_baseline, y_baseline = x_actual, x_actual * y_actual[-1] / len(y_true)
    else:
        x_baseline, y_baseline = None, None

    viz = UpliftCurveDisplay(
        x_actual=x_actual,
        y_actual=y_actual,
        x_baseline=x_baseline,
        y_baseline=y_baseline,
        x_perfect=x_perfect,
        y_perfect=y_perfect,
        random=random,
        perfect=perfect,
        estimator_name=name,
    )

    viz._curve_reference = (strategy, None)
    return viz.plot(auc, ax=ax, title="AUC", **kwargs)


def plot_uplift_by_percentile(y_true, uplift, treatment, strategy='overall',
                              kind='line', bins=10, string_percentiles=True, *,
                              outcome_type='auto', tie_method='reverse_input'):
    """Plot group means and their difference by predicted uplift percentile.

    Error bars show one standard error from
    :func:`~sklift.metrics.metrics.uplift_by_percentile`.
    For continuous outcomes, groups with one observation have a mean but
    no error bar. If a bin lacks either group, its uplift is undefined.
    The title shows overall uplift from the table's ``total`` row, the
    treatment mean minus the control mean across the full sample.
    This difference is independent of the ranking and bin settings.

    Pandas inputs must share the same row index in the same order.
    Other inputs are matched by position.

    Args:
        y_true (1d array-like): Finite real outcomes.
        uplift (array-like): One predicted score per sample, with shape
            (n_samples,) or (n_samples, 1).
        treatment (1d array-like): Treatment (1) or control (0) labels.
        strategy (str): Rank samples together (``overall``) or separately
            within each group (``by_group``). Default is ``overall``.
        kind (str): Draw a ``line`` or ``bar`` plot. Default is ``line``.
        bins (int): Number of percentile bins. Default is 10.
        string_percentiles (bool): Label bins by ranges instead of upper
            endpoints. Default is True.
        outcome_type (str): By default, ``auto`` shows response rates when
            all outcomes are 0 or 1 and mean outcomes otherwise. Set
            ``continuous`` to use sample standard errors even on a 0/1
            subset, or ``binary`` to require 0/1 outcomes.
        tie_method (str): ``'reverse_input'`` (default) takes later rows
            first among ties. With ``strategy='by_group'``, ``'average'``
            shows means over uniform tie orderings without error bars.

    Returns:
        matplotlib.axes.Axes or numpy.ndarray: A single axis for a line plot
        or two axes for a bar plot (uplift above group means).

    Raises:
        ValueError: If inputs, bin settings or the plot kind are invalid.
    """
    kind_methods = ['line', 'bar']
    if kind not in kind_methods:
        raise ValueError(f'Function supports only types of plots in {kind_methods},'
                         f' got {kind}.')

    if not isinstance(string_percentiles, bool):
        raise ValueError(f'string_percentiles flag should be bool: True or False.'
                         f' Invalid value string_percentiles: {string_percentiles}')

    df = uplift_by_percentile(y_true, uplift, treatment, strategy=strategy,
                              std=isinstance(tie_method, str) and tie_method == 'reverse_input',
                              total=True, bins=bins, string_percentiles=False,
                              outcome_type=outcome_type, tie_method=tie_method)

    overall = df.at['total', 'uplift']
    df = df.drop(index='total')
    percentiles = df.index.values.astype(float)

    binary = 'response_rate_treatment' in df
    column = 'response_rate' if binary else 'mean_outcome'
    label = 'response rate' if binary else 'mean outcome'
    ylabel = f'Uplift = treatment {label} - control {label}'

    mean_trmnt = df[f'{column}_treatment'].values
    std_trmnt = df['std_treatment'].values if 'std_treatment' in df else None

    mean_ctrl = df[f'{column}_control'].values
    std_ctrl = df['std_control'].values if 'std_control' in df else None

    uplift_score = df['uplift'].values
    std_uplift = df['std_uplift'].values if 'std_uplift' in df else None

    if not binary and (0 < abs(overall) < 0.00005 or abs(overall) > 1e8):
        overall_label = f'{overall:.4e}'
    else:
        overall_label = f'{overall:.4f}'
    title = f'Uplift by percentile\nOverall uplift = {overall_label}'

    if kind == 'line':
        fig, axes = plt.subplots(ncols=1, nrows=1, figsize=(8, 6))
        # Missing groups can leave an isolated point with no line segment.
        marker = 'o' if len(percentiles) == 1 or not binary or np.isnan(uplift_score).any() else None
        axes.errorbar(percentiles, mean_trmnt, yerr=std_trmnt,
                      marker=marker, linewidth=2, color='forestgreen', label=f'treatment\n{label}')
        axes.errorbar(percentiles, mean_ctrl, yerr=std_ctrl,
                      marker=marker, linewidth=2, color='orange', label=f'control\n{label}')
        axes.errorbar(percentiles, uplift_score, yerr=std_uplift,
                      marker=marker, linewidth=2, color='red', label='uplift')
        axes.fill_between(percentiles, mean_trmnt, mean_ctrl, alpha=0.1, color='red')

        if np.any(uplift_score < 0):
            axes.axhline(y=0, color='black', linewidth=1)

        if string_percentiles:  # string percentiles for plotting
            percentiles_str = [f"0-{percentiles[0]:.0f}"] + [
                f"{percentiles[i]:.0f}-{percentiles[i + 1]:.0f}"
                for i in range(len(percentiles) - 1)
            ]
            axes.set_xticks(percentiles)
            axes.set_xticklabels(percentiles_str, rotation=45)
        else:
            axes.set_xticks(percentiles)

        axes.legend(loc='upper right')
        axes.set_title(title)
        axes.set_xlabel('Percentile')
        axes.set_ylabel(ylabel)

    else:  # kind == 'bar'
        delta = percentiles[0]
        fig, axes = plt.subplots(ncols=1, nrows=2, figsize=(8, 6), sharex=True, sharey=True)
        fig.text(0.04, 0.5, ylabel, va='center', ha='center', rotation='vertical')

        axes[1].bar(np.array(percentiles) - delta / 6, mean_trmnt, delta / 3,
                    yerr=std_trmnt, color='forestgreen', label=f'treatment\n{label}')
        axes[1].bar(np.array(percentiles) + delta / 6, mean_ctrl, delta / 3,
                    yerr=std_ctrl, color='orange', label=f'control\n{label}')
        axes[0].bar(np.array(percentiles), uplift_score, delta / 1.5,
                    yerr=std_uplift, color='red', label='uplift')

        axes[0].legend(loc='upper right')
        axes[0].tick_params(axis='x', bottom=False)
        axes[0].axhline(y=0, color='black', linewidth=1)
        axes[0].set_title(title)

        if string_percentiles:  # string percentiles for plotting
            percentiles_str = [f"0-{percentiles[0]:.0f}"] + [
                f"{percentiles[i]:.0f}-{percentiles[i + 1]:.0f}"
                for i in range(len(percentiles) - 1)
            ]
            axes[1].set_xticks(percentiles)
            axes[1].set_xticklabels(percentiles_str, rotation=45)

        else:
            axes[1].set_xticks(percentiles)

        axes[1].legend(loc='upper right')
        axes[1].axhline(y=0, color='black', linewidth=1)
        axes[1].set_xlabel('Percentile')
        axes[1].set_title(f'{label.capitalize()} by percentile')

    if not binary:
        # Leave room for rotated ticks and the bar plot's shared y label.
        fig.tight_layout(rect=(0.08 if kind == 'bar' else 0, 0, 1, 1))
    return axes


def plot_treatment_balance_curve(uplift, treatment, random=True, winsize=0.1):
    """Plot the treated fraction in windows of decreasing uplift.

    If both inputs are pandas objects, their indices must match
    in the same order. Otherwise, rows are paired by position.

    Args:
        uplift (array-like): One predicted score per sample, with shape
            (n_samples,) or (n_samples, 1).
        treatment (1D array-like): Treatment (1) or control (0).
        random (bool): Show the overall treated fraction. Default is True.
        winsize (float): Finite fraction of samples in each window.
            Must be strictly between 0 and 1 and select at least one
            sample. If exactly one integer window size gives this
            fraction at the supplied precision, use that size. Otherwise,
            round the fractional sample count down. Default is 0.1.

    Returns:
        matplotlib.axes.Axes: Axes containing the balance curve with
        ``n_samples - width + 1`` points, where width is the number
        of samples per window.

    Raises:
        ValueError: If pandas indices differ in labels or order, or
            the window fraction is invalid or selects no samples.
    """

    check_consistent_length(uplift, treatment)
    check_is_binary(treatment)

    if isinstance(winsize, np.ndarray) and winsize.ndim == 0:
        winsize = winsize[()]
    if (not isinstance(winsize, (Real, Decimal)) or isinstance(winsize, np.timedelta64)
            or (isinstance(winsize, Decimal) and not winsize.is_finite())
            or not 0 < winsize < 1):
        raise ValueError("winsize must be a finite scalar strictly between 0 and 1.")

    n = len(uplift)
    if isinstance(winsize, (float, np.floating)):
        width = _fractional_cutoff(n, winsize)
    else:
        width = int(n * winsize)
    if width == 0:
        raise ValueError('winsize must select at least one sample')

    x_tb, y_tb = treatment_balance_curve(uplift, treatment, winsize=width)

    _, ax = plt.subplots(ncols=1, nrows=1, figsize=(14, 7))

    ax.plot(x_tb, y_tb, label='Model', color='b')

    if random:
        y_tb_random = np.average(treatment) * np.ones_like(x_tb)

        ax.plot(x_tb, y_tb_random, label='Random', color='black')
        ax.fill_between(x_tb, y_tb, y_tb_random, alpha=0.2, color='b')

    ax.legend()
    ax.set_title('Treatment balance curve')
    ax.set_xlabel('Percentage targeted')
    ax.set_ylabel('Balance: treatment / (treatment + control)')

    return ax


def plot_multi_treatment_qini(y_true, uplift, treatment, *, control, propensity,
                              treatment_labels=None, costs=None, available=None,
                              outcome_predictions=None, outcome_labels=None, ax=None, **kwargs):
    """Plot estimated mean gain over control against total campaign spend.

    Pandas inputs with one row per customer must share the same row
    index in the same order. Other row inputs are matched by position.
    A pandas Series of per-treatment costs is indexed by treatment label,
    not customer.

    Args:
        y_true (1D array-like): Observed outcomes on held-out rows.
        uplift (2D array-like): Predicted effects relative to control.
        treatment (1D array-like): Actions assigned by the experiment.
        control (str or number): Zero-cost reference action.
        propensity (dict or DataFrame): Assignment probabilities by label.
        treatment_labels (1D array-like, optional): Active labels in uplift
            order. Defaults to the columns of an uplift DataFrame.
        costs (array-like, optional): Prices per treatment or per customer
            and treatment. Defaults to unit costs.
        available (2D array-like, optional): Boolean mask in uplift order.
        outcome_predictions (2D array-like, optional): Outcome predictions
            for DR estimation, including control. Defaults to IPS estimation.
        outcome_labels (1D array-like, optional): Prediction column labels.
        ax (matplotlib.axes.Axes, optional): Axes to draw on.
        **kwargs: Additional arguments passed to the line plot.

    Returns:
        matplotlib.axes.Axes: Axes showing the multi-treatment Qini curve.
    """
    spend, gain = multi_treatment_qini_curve(
        y_true, uplift, treatment, control=control, propensity=propensity,
        treatment_labels=treatment_labels, costs=costs, available=available,
        outcome_predictions=outcome_predictions, outcome_labels=outcome_labels,
    )
    if ax is None:
        _, ax = plt.subplots()
    if len(spend) == 1:
        kwargs.setdefault('marker', 'o')
    ax.plot(spend, gain, **kwargs)
    ax.set(xlabel='Total spend', ylabel='Mean gain vs. control')
    return ax


def plot_policy_calibration(y_true, uplift, treatment, *, control, propensity,
                            treatment_labels=None, bins=10, ax=None):
    """Compare mean predicted uplift with estimated uplift on a randomized holdout.

    Each point represents one score band from
    :func:`~sklift.metrics.calibration.policy_calibration_table`. The horizontal
    coordinate is the mean prediction. The vertical coordinate is the inverse
    propensity scoring (IPS) estimate for the same customers. Both use the
    outcome's units. Points above the diagonal have a larger estimate than
    prediction.

    Pandas inputs must share the same row index in the same order.
    Other row inputs are matched by position.

    Args:
        y_true (1D array-like): Numeric outcomes on the holdout.
        uplift (2D array-like): Predictions made without the holdout outcomes,
            one column per active treatment relative to control.
        treatment (1D array-like): Actions assigned in the experiment.
        control (str or number): Reference action.
        propensity (dict or DataFrame): Assignment probabilities by action,
            common to all customers or one row per customer. Control and each
            active treatment need positive probability on every row.
        treatment_labels (1D array-like, optional): Active labels in column
            order. Defaults to the columns of an uplift DataFrame.
        bins (int): Maximum number of bands per treatment. Each treatment
            ranks the full holdout separately and keeps equal scores together.
            Defaults to 10.
        ax (matplotlib.axes.Axes, optional): Axes to draw on. By default,
            create a new figure and axes.

    Returns:
        matplotlib.axes.Axes: Points for each treatment and the diagonal of
        perfect calibration.

    Raises:
        ValueError: If the table inputs are invalid or no band has both
            treatment and control matches.

    Warns:
        UserWarning: If a band has no treatment or control matches. The plot
            omits bands with undefined estimates.
    """
    table = policy_calibration_table(
        y_true, uplift, treatment, control=control, propensity=propensity,
        treatment_labels=treatment_labels, bins=bins,
    )
    bands = table.dropna(subset=['estimated_uplift'])
    if bands.empty:
        raise ValueError("No score bands have both treatment and control matches. "
                         "Check the assignment counts in policy_calibration_table.")

    if ax is None:
        _, ax = plt.subplots()

    markers = 'os^DvPX<>'
    start = sum(getattr(artist, '_sklift_calibration', False) for artist in ax.collections)
    for i, (_, group) in enumerate(bands.groupby('treatment', sort=False), start=start):
        # Pandas may round large integer labels in a mixed numeric group index.
        action = group['treatment'].iloc[0]
        points = ax.scatter(group['predicted_uplift'], group['estimated_uplift'],
                            marker=markers[i % len(markers)],
                            label=f'Treatment {action!s} vs {control!s}')
        points._sklift_calibration = True

    # Include both coordinates on both axes, even for a single point.
    ax.update_datalim(bands[['estimated_uplift', 'predicted_uplift']].to_numpy())
    if not any(
            getattr(line, '_sklift_reference', None) == 'Perfect calibration'
            for line in ax.lines):
        low = bands['predicted_uplift'].min()
        line = ax.axline((low, low), slope=1, linestyle='--', color='0.5',
                         zorder=0, label='Perfect calibration')
        line._sklift_reference = 'Perfect calibration'
    ax.set(xlabel='Mean predicted uplift', ylabel='Estimated uplift (IPS)', aspect='equal')
    # Treat prices like "$5 vs $0" literally without changing other legend entries.
    handles, labels = ax.get_legend_handles_labels()
    legend = ax.legend(handles, labels)
    for artist, text in zip(handles, legend.get_texts()):
        if getattr(artist, '_sklift_calibration', False):
            text.set_parse_math(False)
    return ax
