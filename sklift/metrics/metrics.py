import warnings
from fractions import Fraction
from functools import partial
from inspect import signature
from itertools import chain
from math import fsum

import numpy as np
import pandas as pd
from sklearn.metrics import auc
from sklearn.utils.validation import check_consistent_length
from sklearn.metrics import make_scorer

from ..utils import check_is_binary
from ..utils._validation import _check_indices, _exact_index, _finite_score, _numeric, _python_scalar
from .policy import _policy_scores
from .scoring import _check_row_ids


_WAU_DEPRECATION = (
    "weighted_average_uplift is deprecated as of 0.9.0 and will be removed in 1.0.0. "
    "It can give opposite rankings the same score. Use uplift_at_k for fixed coverage, "
    "uplift_auc_score or qini_auc_score for binary outcomes, or gain_auc_score "
    "with assignment probabilities for numeric outcomes."
)


def _binary_uplift_scores(uplift):
    """Return one uplift score per row without flattening treatment columns."""
    scores = np.asarray(uplift)
    if scores.ndim == 1:
        return scores
    if scores.ndim == 2 and scores.shape[1] == 1:
        return scores[:, 0]
    raise ValueError(
        f"Expected one uplift score per row, got shape {scores.shape}. "
        "For multiple treatments, use multi_treatment_qini_curve, or select one "
        "score column and evaluate only rows for that treatment (1) and "
        "the control (0)."
    )


def make_uplift_scorer(metric_name, treatment, **kwargs):
    """Make uplift scorer which can be used with the same API as ``sklearn.metrics.make_scorer``.

    Since 0.9.0, requesting ``'weighted_average_uplift'`` emits a
    ``FutureWarning`` when the scorer is created. Scoring each fold still
    uses the original calculation without repeating the warning.
    This option will be removed in 1.0.0. See the
    :ref:`migration guide <migrate-from-weighted-average-uplift>`.

    Args:
        metric_name (str): Use ``'uplift_at_k'`` or ``'gain_auc_score'`` for
            numeric or binary outcomes.
            The scores ``'uplift_auc_score'`` and ``'qini_auc_score'`` require binary outcomes.
        treatment (pandas.Series): Assignments for all rows. Use unique,
            nonmissing sample IDs shared with the outcome Series.
        kwargs: Metric options such as ``strategy``, ``k`` or ``bins``.
            For AUUC and Qini, set ``strategy='by_group'`` to rank
            treatment and control separately within each validation fold.
            For ``'gain_auc_score'``, supply ``propensity``. Pass row-specific
            probabilities and any independently trained outcome predictions
            as DataFrames in the same row order as treatment.

    Returns:
        scorer (callable): An uplift scorer with passed treatment variable
        (and kwargs, optionally) that returns a scalar score.

    Raises:
        TypeError: If treatment or validation outcomes lack a Series index.
        ValueError: If the metric name or sample IDs are invalid.
        RuntimeError: If the installed scikit-learn scorer cannot be wrapped
            to check row alignment while retaining shared predictions and
            metadata routing.

    Example::

        from inspect import signature

        import pandas as pd
        from sklearn.linear_model import LogisticRegression
        from sklearn.model_selection import cross_validate
        from sklift.datasets import make_uplift_classification
        from sklift.metrics import make_uplift_scorer
        from sklift.models import TLearner

        X, y, treatment = make_uplift_classification(random_state=42)
        X = pd.DataFrame(X)
        y = pd.Series(y, index=X.index)
        treatment = pd.Series(treatment, index=X.index)

        scorer = make_uplift_scorer("qini_auc_score", treatment)
        fit_key = "params" if "params" in signature(cross_validate).parameters else "fit_params"
        results = cross_validate(
            TLearner(LogisticRegression()), X, y, cv=3, scoring=scorer,
            error_score="raise", **{fit_key: {"treatment": treatment}},
        )
        print(results["test_score"])

    When X is a pandas object, its index must match the held-out y index
    in the same order. Arrays are matched by position. The scorer uses
    the held-out y index to retrieve assignments.
    The example uses the default setting with metadata routing disabled.
    The keyword for fit arguments changed from ``fit_params`` to ``params``
    in scikit-learn 1.4.
    """
    metrics_dict = {
        'gain_auc_score': gain_auc_score,
        'uplift_auc_score': uplift_auc_score,
        'qini_auc_score': qini_auc_score,
        'uplift_at_k': uplift_at_k,
        'weighted_average_uplift': weighted_average_uplift,
    }

    if metric_name not in metrics_dict.keys():
        raise ValueError(
            f"'{metric_name}' is not a valid scoring value. "
            f"List of valid metrics: {list(metrics_dict.keys())}"
        )

    _check_row_ids(treatment, 'treatment')
    if metric_name == 'weighted_average_uplift':
        warnings.warn(_WAU_DEPRECATION, FutureWarning, stacklevel=2)
    if metric_name == 'gain_auc_score':
        if 'propensity' not in kwargs:
            raise ValueError("gain_auc_score requires propensity.")
        predictions = kwargs.get('outcome_predictions')
        if predictions is not None and not isinstance(predictions, pd.DataFrame):
            raise TypeError(
                "Use an indexed DataFrame for outcome_predictions in cross-validation."
            )
        _check_indices(treatment, kwargs['propensity'], predictions)

    scorer = make_scorer(_score_uplift, metric=metrics_dict[metric_name],
                         treatment_value=treatment, **kwargs)
    # The metric sees predictions, not X.
    # Both single and multi-metric scoring use _score.
    # Keep sklearn's native scorer and prediction cache.
    try:
        dispatch = scorer._score
        bound = signature(dispatch).bind(None, None, None, None)
        if tuple(bound.arguments) != ("method_caller", "estimator", "X", "y_true"):
            raise TypeError("Unexpected scorer arguments.")
        scorer._score = partial(_score_indexed, dispatch)
    except (AttributeError, TypeError, ValueError) as exc:
        raise RuntimeError(
            "Unsupported scikit-learn scorer API. Cannot check pandas row alignment "
            "while preserving shared predictions and metadata routing."
        ) from exc
    return scorer


def _score_indexed(score, method_caller, estimator, X, y_true, *args, **kwargs):
    """Check feature IDs before predict can discard them."""
    _check_indices(X, y_true)
    return score(method_caller, estimator, X, y_true, *args, **kwargs)


def _score_uplift(y_true, uplift, *, metric, treatment_value, **kwargs):
    """Select held-out rows in a module-level callback that pickle can resolve."""
    _check_row_ids(y_true, 'y_true')
    # Boolean row IDs must not be interpreted as a mask.
    rows = treatment_value.index.get_indexer(y_true.index)
    if (rows < 0).any():
        raise ValueError("The treatment index must contain all validation IDs.")
    t = treatment_value.iloc[rows]
    _check_indices(y_true, t, uplift)
    # Scorers pickled before 0.9.0 also store the public function.
    if metric is weighted_average_uplift:
        return _weighted_average_uplift(y_true, uplift, t, **kwargs)
    if metric is gain_auc_score:
        for name in ('propensity', 'outcome_predictions'):
            if isinstance(kwargs.get(name), pd.DataFrame):
                kwargs[name] = kwargs[name].iloc[rows]
    return metric(y_true, uplift, t, **kwargs)


def uplift_curve(y_true, uplift, treatment, *, strategy='overall'):
    """Compute Uplift curve.

    Multiply the response rate difference by the selected audience
    size. With ``'by_group'`` this equals the Qini curve times the
    ratio of total to treated sample size.

    Pandas inputs must have the same index in the same order. Other inputs
    are matched by position.

    Args:
        y_true (1d array-like): Correct (true) binary target values.
        uplift (array-like): One finite real score per sample, with shape
            (n_samples,) or (n_samples, 1).
        treatment (1d array-like): Treatment labels.
        strategy (str): Use one threshold (``'overall'``, default) or
            equal coverage in separately ranked groups (``'by_group'``).
            The latter interpolates responses linearly within ties.

    Returns:
        tuple: Audience sizes (possibly fractional) and estimated
        incremental outcomes, starting at the origin.

    Raises:
        ValueError: For invalid, missing or masked scores, invalid
            strategies or missing experimental groups.

    See also:
        :func:`.uplift_auc_score`: Compute normalized
        Area Under the Uplift curve from prediction scores.

        :func:`.perfect_uplift_curve`: Compute the perfect Uplift curve.

        :func:`.plot_uplift_curve`: Plot Uplift curves from predictions.

        :func:`.qini_curve`: Compute Qini curve.

    References:
        Devriendt, F., Guns, T., & Verbeke, W. (2020).
        `Learning to rank for uplift modeling
        <https://arxiv.org/abs/2002.05897>`_. See the discussion of
        joint and separate rankings.
    """

    y_true, uplift, treatment = _curve_inputs(y_true, uplift, treatment, strategy)
    if strategy == 'by_group':
        return _group_uplift_curve(*_ranked_groups(y_true, uplift, treatment))

    order, ends = _curve_order(uplift)
    threshold_indices = np.flatnonzero(ends)
    y_true, treatment = y_true[order], treatment[order]

    y_true_ctrl, y_true_trmnt = y_true.copy(), y_true.copy()

    y_true_ctrl[treatment == 1] = 0
    y_true_trmnt[treatment == 0] = 0

    num_trmnt = np.cumsum(treatment, dtype=np.float64)[threshold_indices]
    y_trmnt = np.cumsum(y_true_trmnt, dtype=np.float64)[threshold_indices]

    num_all = threshold_indices + 1

    num_ctrl = num_all - num_trmnt
    y_ctrl = np.cumsum(y_true_ctrl, dtype=np.float64)[threshold_indices]

    curve_values = (
        np.divide(y_trmnt, num_trmnt, out=np.zeros_like(y_trmnt), where=num_trmnt != 0)
        - np.divide(y_ctrl, num_ctrl, out=np.zeros_like(y_ctrl), where=num_ctrl != 0)
    ) * num_all

    if num_all.size == 0 or curve_values[0] != 0 or num_all[0] != 0:
        # Add an extra threshold position if necessary
        # to make sure that the curve starts at (0, 0)
        num_all = np.r_[0, num_all]
        curve_values = np.r_[0, curve_values]

    return num_all, curve_values


def perfect_uplift_curve(y_true, treatment, *, strategy='overall'):
    """Compute the perfect (optimum) Uplift curve.

    Maximizes trapezoidal area over rankings, including tied scores.
    With ``'by_group'``, rank treated responders first and control
    responders last to attain the largest gain at every coverage.

    Pandas inputs must have the same index in the same order. Other inputs
    are matched by position.

    Args:
        y_true (1d array-like): Correct (true) binary target values.
        treatment (1d array-like): Treatment labels.
        strategy (str): Use one threshold (``'overall'``, default) or
            equal coverage in separately ranked groups (``'by_group'``).
            The latter interpolates responses linearly within ties.

    Returns:
        tuple: Audience sizes (possibly fractional) and estimated
        incremental outcomes, starting at the origin.

    Raises:
        ValueError: For invalid strategies or missing experimental groups.

    See also:
        :func:`.uplift_curve`: Compute the points of the uplift curve.

        :func:`.uplift_auc_score`: Compute normalized
        Area Under the Uplift curve from prediction scores.

        :func:`.plot_uplift_curve`: Plot Uplift curves from predictions.
    """

    _check_curve_strategy(strategy)
    check_consistent_length(y_true, treatment)
    _check_indices(y_true, treatment)
    y_true, treatment = _curve_labels(y_true, treatment, strategy)
    if strategy == 'by_group':
        treated = treatment == 1
        return _perfect_group_uplift(y_true[treated], y_true[~treated])

    cr_num = int(np.sum((y_true == 1) & (treatment == 0)))  # Control Responders
    tn_num = int(np.sum((y_true == 0) & (treatment == 1)))  # Treated Non-Responders
    tr_num = int(np.sum((y_true == 1) & (treatment == 1)))
    cn_num = y_true.size - cr_num - tn_num - tr_num

    def reference_area(control_first):
        # Compare the two trapezoidal areas exactly,
        # so rounding cannot change the historical ordering
        # when the mathematical areas tie.
        nt, nc = tr_num, cn_num
        n = nt + nc
        gain = n if nt else 0
        area = Fraction(n * gain, 2)
        steps = [(0, cr_num), (tn_num, 0)]
        if not control_first:
            steps.reverse()
        for dt, dc in steps:
            nt, nc = nt + dt, nc + dc
            next_n = nt + nc
            next_gain = next_n * (
                (Fraction(tr_num, nt) if nt else 0) -
                (Fraction(nc - cn_num, nc) if nc else 0))
            area += Fraction(next_n - n, 2) * (gain + next_gain)
            n, gain = next_n, next_gain
        return area

    # Favorable categories come first.
    # One of the two orders of the remaining tied categories
    # maximizes area, including rankings with arbitrary ties.
    control_first = cr_num > tn_num
    if reference_area(not control_first) > reference_area(control_first):
        control_first = not control_first
    summand = y_true if control_first else treatment
    perfect_uplift = 2 * (y_true == treatment) + summand

    return uplift_curve(y_true, perfect_uplift, treatment)


def uplift_auc_score(y_true, uplift, treatment, *, strategy='overall'):
    """Compute the normalized area under the uplift curve (AUUC).

    Use AUUC to compare rankings across audience sizes. Subtract the
    area under the random targeting line from both the model area
    and the perfect reference area. Divide the first difference by
    the second. The User Guide explains
    :ref:`how to interpret normalized AUUC <uplift-auc>`.

    Pandas inputs must have the same index in the same order. Other inputs
    are matched by position.

    Args:
        y_true (1d array-like): Observed binary outcomes (0 or 1).
        uplift (array-like): One finite real score per sample, with shape
            (n_samples,) or (n_samples, 1).
        treatment (1d array-like): Treatment (1) and control (0) labels.
        strategy (str): Use one threshold (``'overall'``, default) or
            equal coverage in separately ranked groups (``'by_group'``).
            The latter interpolates responses linearly within ties.

    Returns:
        float: Normalized AUUC. A score of 0 matches the area for
        random targeting. A score of 1 matches the perfect reference.
        A negative score means the model has less area than random
        targeting.

    Raises:
        ValueError: For invalid, missing or masked scores, an unknown
            strategy or zero reference area with ``'by_group'``.
        ZeroDivisionError: For ``'overall'`` with scikit-learn 1.7 or later, if the perfect
            and random reference curves have the same area. The normalized
            score is undefined in this case. Earlier versions can return
            NaN or infinity with a runtime warning instead.

    See also:
        :func:`.uplift_curve`: Compute the points of the uplift curve.

        :func:`.perfect_uplift_curve`: Compute the perfect uplift curve.

        :func:`.plot_uplift_curve`: Plot the uplift curve.

        :func:`.qini_auc_score`: With ``'by_group'`` and
            ``negative_effect=True``, gives exactly the same score.

    Example::

        from sklift.metrics import uplift_auc_score

        purchased = [0, 1, 0, 1, 1, 0, 0, 1]
        scores = [0.4, 0.3, 0.2, 0.1, 0.0, -0.1, -0.2, -0.3]
        treatment = [0, 1, 1, 1, 0, 0, 1, 0]
        print(uplift_auc_score(purchased, scores, treatment))
        print(uplift_auc_score(purchased, scores, treatment, strategy="by_group"))

    The default AUUC is about 0.565. The model captures about
    56% of the area between the random and perfect uplift curves.
    For a fixed budget, use :func:`.uplift_at_k` to check the
    selected audience.
    """

    y_true, uplift, treatment = _curve_inputs(y_true, uplift, treatment, strategy)
    if strategy == 'by_group':
        # Scaling all three curves by N/T cancels in normalization.
        return _group_rank_score(*_ranked_groups(y_true, uplift, treatment), negative_effect=True)

    x_actual, y_actual = uplift_curve(y_true, uplift, treatment)
    x_perfect, y_perfect = perfect_uplift_curve(y_true, treatment)
    x_baseline, y_baseline = np.array([0, x_perfect[-1]]), np.array([0, y_perfect[-1]])

    auc_score_baseline = auc(x_baseline, y_baseline)
    auc_score_perfect = auc(x_perfect, y_perfect) - auc_score_baseline
    auc_score_actual = auc(x_actual, y_actual) - auc_score_baseline

    return auc_score_actual / auc_score_perfect


class _UndefinedCurveError(ValueError):
    """A valid sample has no reference or no area to normalize by."""


def _check_curve_strategy(strategy):
    if not isinstance(strategy, str) or strategy not in ('overall', 'by_group'):
        raise ValueError(f"strategy must be 'overall' or 'by_group', got {strategy!r}.")


def _curve_labels(y_true, treatment, strategy):
    if strategy == 'by_group':
        if np.ma.is_masked(y_true) or np.ma.is_masked(treatment):
            raise ValueError("y_true and treatment cannot contain masked values.")
        if np.ndim(y_true) != 1 or np.ndim(treatment) != 1:
            raise ValueError("y_true and treatment must be one-dimensional.")
    check_is_binary(treatment)
    check_is_binary(y_true)
    return np.asarray(y_true), np.asarray(treatment)


def _ranking_scores(uplift):
    # Array conversion can discard the mask of a one-column row.
    sequence = isinstance(uplift, (list, tuple))
    if np.ma.is_masked(uplift) or (sequence and any(map(np.ma.is_masked, uplift))):
        raise ValueError("uplift cannot contain masked scores.")
    # Keep large integer ranks distinct in mixed numeric sequences.
    if sequence:
        uplift = np.asarray(uplift, dtype=object)
    return _binary_uplift_scores(uplift)


def _curve_inputs(y_true, uplift, treatment, strategy):
    _check_curve_strategy(strategy)
    check_consistent_length(y_true, uplift, treatment)
    _check_indices(y_true, uplift, treatment)
    uplift = _ranking_scores(uplift)
    y_true, treatment = _curve_labels(y_true, treatment, strategy)
    return y_true, uplift, treatment


def _curve_order(scores):
    if scores.dtype.kind == 'O':
        if not all(map(_finite_score, scores)):
            raise ValueError("uplift must contain finite real scores.")
        scores = np.array([_priority_scalar(value) for value in scores], dtype=object)
    elif scores.dtype.kind not in 'biuf' or not np.isfinite(scores).all():
        raise ValueError("uplift must contain finite real scores.")
    return _score_order(scores)


def _score_order(scores):
    """Return decreasing priority order and the end of each tied block."""
    order = np.argsort(scores, kind='mergesort')[::-1]
    ranked = scores[order]
    return order, np.r_[ranked[1:] != ranked[:-1], True]


def _ranked_groups(y_true, uplift, treatment):
    """Yield responses in descending score order and the ends of ties."""
    for group in (1, 0):
        mask = treatment == group
        scores = uplift[mask]
        order, ends = _curve_order(scores)
        yield y_true[mask][order] == 1, ends


def _response_curve(responses, ends):
    counts = np.cumsum(responses, dtype=np.int64)[ends]
    return np.r_[0., np.flatnonzero(ends) + 1], np.r_[0., counts]


def _perfect_group_uplift(treated, control):
    t, c = len(treated), len(control)
    a, b = int(np.count_nonzero(treated)), int(np.count_nonzero(control))
    x, gain = _perfect_group_qini(t, c, a, b, negative_effect=True)
    return x, gain * ((t + c) / t)


def _group_uplift_curve(treated, control):
    x, gain = _group_qini_curve(treated, control)
    gain *= (len(treated[0]) + len(control[0])) / len(treated[0])
    return x, gain


def _group_qini_curve(treated, control):
    t, c = len(treated[0]), len(control[0])
    qt, rt = _response_curve(*treated)
    qc, rc = _response_curve(*control)
    # Interpolate in units of 1/(t*c) coverage and 1/c responses.
    # Equal fractions then share an integer knot, and pure response
    # blocks have slope 0 or 1 even when the two curves nearly cancel.
    endpoint = (int(rt[-1]) * c - int(rc[-1]) * t) / c
    qt *= c
    qc *= t
    q = np.union1d(qt, qc)
    gain = np.interp(q, qt, rt * c) - np.interp(q, qc, rc * t)
    gain /= c
    gain[-1] = endpoint
    return (t + c) * (q / (t * c)), gain


def _qini_delta(t, c, a, b):
    """Return the numerator of the rate difference over t * c."""
    delta = a * c - b * t
    if delta < 0:
        raise _UndefinedCurveError("negative_effect=False requires non-negative observed net gain.")
    return delta


def _perfect_group_qini(t, c, a, b, negative_effect):
    if negative_effect:
        # Treated responders first, control responders last. Either
        # group can reach its breakpoint first, including when a/t + b/c > 1.
        q = np.unique([0., a / t, (c - b) / c, 1.])
        gain = np.full_like(q, min(a, t * (c - b) / c))
        gain[0] = 0.
        gain[-1] = (a * c - b * t) / c
    else:
        delta = _qini_delta(t, c, a, b)
        q = np.unique([0., delta / (t * c), 1.])
        gain = np.where(q == 0, 0., delta / c)
    return (t + c) * q, gain


def _group_concordance(responses, ends):
    """Count concordant minus discordant responder/non-responder pairs."""
    n = len(responses)
    a = int(np.count_nonzero(responses))
    # A responder in a tied block [start, stop) contributes
    # n - start - stop. Responder/responder comparisons cancel.
    # Use Python integers if even the within-group sum could overflow.
    dtype = np.int64 if n * n <= np.iinfo(np.int64).max else object
    if ends.all():
        ranks = np.flatnonzero(responses)
        return a, a * (n - 1) - 2 * int(ranks.sum(dtype=dtype))
    stop = np.flatnonzero(ends) + 1
    start = np.r_[0, stop[:-1]]
    positives = np.add.reduceat(responses, start, dtype=dtype)
    return a, int(positives @ (n - stop - start))


def _group_rank_score(treated, control, *, negative_effect):
    t, c = len(treated[0]), len(control[0])
    a, ht = _group_concordance(*treated)
    b, hc = _group_concordance(*control)
    # Twice the area above random in each group, on unit axes, is
    # its signed pair count divided by group size squared. Cancel
    # the common scale and keep products exact until the final ratio.
    if negative_effect:
        denominator = a * (t - a) * c**2 + b * (c - b) * t**2
    else:
        delta = _qini_delta(t, c, a, b)
        denominator = delta * (t * c - delta)
    if denominator == 0:
        raise _UndefinedCurveError(
            "Qini and AUUC with strategy='by_group' require a nonzero reference area above random."
        )
    return (ht * c**2 - hc * t**2) / denominator


def qini_curve(y_true, uplift, treatment, *, strategy='overall'):
    """Compute the points of the Qini curve for a binary outcome.

    Subtract the responses expected at the selected control group's
    response rate from the responses in the selected treatment group.
    Interpret a point only when the selected audience includes both
    groups. The User Guide explains
    :ref:`how to read a Qini curve <qini-auc>`.

    Pandas inputs must have the same index in the same order. Other inputs
    are matched by position.

    Args:
        y_true (1d array-like): Observed binary outcomes (0 or 1).
        uplift (array-like): One finite real score per sample, with shape
            (n_samples,) or (n_samples, 1).
        treatment (1d array-like): Treatment (1) and control (0) labels.
        strategy (str): With ``'overall'`` (default, Adjusted Qini), apply
            one score threshold and scale control responses by the local
            treatment-to-control count ratio. Before the first control
            enters, subtract zero. With ``'by_group'`` (separate ranking),
            select equal fractions of the two groups and use their
            full-sample size ratio. Interpolate linearly between the
            ends of tied score blocks in each group.

            .. versionadded:: 0.9.0

    Returns:
        tuple of two arrays: Audience sizes and the estimated number
        of extra responses among treated customers. The curve starts
        at (0, 0). With ``'by_group'``, audience sizes can be fractional.

    Raises:
        ValueError: For invalid, missing or masked scores, invalid
            strategies or missing experimental groups.

    See also:
        :func:`.qini_auc_score`: Compute the normalized Qini coefficient.

        :func:`.perfect_qini_curve`: Compute the perfect Qini curve.

        :func:`.plot_qini_curve`: Plot the Qini curve.

        :func:`.uplift_curve`: Compute the uplift curve for the same ranking.

    Example::

        import numpy as np
        from sklift.metrics import qini_curve

        purchased = [0, 1, 0, 1, 1, 0, 0, 1]
        scores = [0.4, 0.3, 0.2, 0.1, 0.0, -0.1, -0.2, -0.3]
        treatment = [0, 1, 1, 1, 0, 0, 1, 0]
        size, gain = qini_curve(purchased, scores, treatment)
        print(np.interp(4, size, gain))

    Among the top four customers, two of the three treated customers
    bought the product. The one control customer did not. The estimated
    gain is 2 extra purchases. With only one control customer, this
    estimate is very uncertain.

    References:
        Radcliffe, N. J. (2007). Using control groups to target on
        predicted lift: Building and assessing uplift models.
        Direct Marketing Analytics Journal, 14–21.

        Rzepakowski, P., & Jaroszewicz, S. (2010).
        `Decision trees for uplift modeling
        <https://home.ipipan.waw.pl/sj/pdf/ICDM10web.pdf#page=7>`_.
        IEEE ICDM, 441–450. Section IV.A describes comparing equal
        fractions of the treatment and control groups.

        Yi, R. S., & Frost, W. T. (2020).
        `Uplift model evaluation for randomized control trials
        <https://ryi.me/papers/uplift_eval.pdf#page=4>`_.
        Section 3.1.3, equation (12) gives the adjusted Qini curve.

        Devriendt, F., Guns, T., & Verbeke, W. (2020).
        `Learning to rank for uplift modeling
        <https://arxiv.org/pdf/2002.05897#page=5>`_.
        Section 2.2, Table 2 and equations (9) and (13) describe
        separate and joint rankings, respectively.
    """

    y_true, uplift, treatment = _curve_inputs(y_true, uplift, treatment, strategy)

    if strategy == 'by_group':
        return _group_qini_curve(*_ranked_groups(y_true, uplift, treatment))

    order, ends = _curve_order(uplift)
    threshold_indices = np.flatnonzero(ends)
    y_true, treatment = y_true[order], treatment[order]

    y_true_ctrl, y_true_trmnt = y_true.copy(), y_true.copy()

    y_true_ctrl[treatment == 1] = 0
    y_true_trmnt[treatment == 0] = 0

    num_trmnt = np.cumsum(treatment, dtype=np.float64)[threshold_indices]
    y_trmnt = np.cumsum(y_true_trmnt, dtype=np.float64)[threshold_indices]

    num_all = threshold_indices + 1

    num_ctrl = num_all - num_trmnt
    y_ctrl = np.cumsum(y_true_ctrl, dtype=np.float64)[threshold_indices]

    curve_values = y_trmnt - y_ctrl * np.divide(
        num_trmnt, num_ctrl, out=np.zeros_like(num_trmnt), where=num_ctrl != 0
    )
    if num_all.size == 0 or curve_values[0] != 0 or num_all[0] != 0:
        # Add an extra threshold position if necessary
        # to make sure that the curve starts at (0, 0)
        num_all = np.r_[0, num_all]
        curve_values = np.r_[0, curve_values]

    return num_all, curve_values


def perfect_qini_curve(y_true, treatment, negative_effect=True, *, strategy='overall'):
    """Compute the perfect (optimum) Qini curve.

    By default, maximize trapezoidal area over rankings of the observed
    sample, including ties. For normalization see :func:`.qini_auc_score`.

    Pandas inputs must have the same index in the same order. Other inputs
    are matched by position.

    Args:
        y_true (1d array-like): Correct (true) binary target values.
        treatment (1d array-like): Treatment labels.
        negative_effect (bool): If True, allow negative effects in the ranking.
            If False, use the theoretical reference without negative effects.
        strategy (str): With ``'overall'`` (default), optimize over one
            ranking. With ``'by_group'``, rank treated responders first
            and control responders last in separate rankings. Without
            negative effects, the latter reference levels off at the
            difference in response rates multiplied by the treatment
            group size. A finite sample may not admit that ranking.

            .. versionadded:: 0.9.0

    Returns:
        tuple of two arrays: Audience sizes and reference gains. A
        reference can exist even when its area equals the baseline area.

    Raises:
        ValueError: If ``negative_effect=False`` and the observed net gain is negative.

    See also:
        :func:`.qini_curve`: Compute the points of the Qini curve.

        :func:`.qini_auc_score`: Compute the normalized Qini coefficient.

        :func:`.plot_qini_curve`: Plot the Qini curve.

    References:
        Surry, P. D., & Radcliffe, N. J. (2011).
        `Quality measures for uplift models
        <https://stochasticsolutions.com/pdf/kdd2011late.pdf#page=6>`_.
        Section 4, Theorem 2 and equations (22) and (23) give the
        normalizations for separate rankings with and without negative
        effects, respectively, on a per-customer scale. Equation (24)
        uses the zero-downlift reference (``negative_effect=False``).
    """

    _check_curve_strategy(strategy)
    check_consistent_length(y_true, treatment)
    _check_indices(y_true, treatment)
    y_true, treatment = _curve_labels(y_true, treatment, strategy)
    n_samples = len(y_true)

    if not isinstance(negative_effect, bool):
        raise TypeError(f'Negative_effects flag should be bool, got: {type(negative_effect)}')

    treated = treatment == 1
    responded = y_true == 1
    n_treated = np.count_nonzero(treated)
    n_control = n_samples - n_treated
    tr = np.count_nonzero(treated & responded)
    cr = np.count_nonzero(~treated & responded)
    if strategy == 'by_group':
        return _perfect_group_qini(int(n_treated), int(n_control), int(tr), int(cr),
                                   negative_effect)

    if negative_effect:
        # After treated responders and control non-responders,
        # delaying all treated non-responders until
        # after control responders changes area by
        # (n_treated - tr) * cr * (cr - n_treated - tr) / (2 * n_control).
        # Keep the historical tie among non-responders on equal area.
        if tr < n_treated and cr > n_treated + tr:
            perfect_uplift = np.where(treated, 3 * y_true, 2 - y_true)
        else:
            # Control responders need a negative score
            # even for unsigned inputs.
            perfect_uplift = y_true * np.where(treated, 1, -1)
        x_perfect, y_perfect = qini_curve(y_true, perfect_uplift, treatment)
    else:
        # Use integer counts to determine the sign without cancellation.
        ratio_random = (tr * n_control - n_treated * cr) / n_control
        if ratio_random < 0:
            raise ValueError("negative_effect=False requires non-negative observed net gain.")

        x_perfect, y_perfect = (
            np.array([0, ratio_random, n_samples]),
            np.array([0, ratio_random, ratio_random])
        )

    return x_perfect, y_perfect


def qini_auc_score(y_true, uplift, treatment, negative_effect=True, *, strategy='overall'):
    """Compute the Qini coefficient from the area under the Qini curve.

    The coefficient summarizes the whole ranking. Subtract the area
    under the random targeting line from both the model area and
    the reference area. Divide the first difference by the second.
    The User Guide explains
    :ref:`how the Qini coefficient is normalized <qini-auc>`.

    Pandas inputs must have the same index in the same order. Other inputs
    are matched by position.

    Args:
        y_true (1d array-like): Observed binary outcomes (0 or 1).
        uplift (array-like): One finite real score per sample, with shape
            (n_samples,) or (n_samples, 1).
        treatment (1d array-like): Treatment (1) and control (0) labels.
        negative_effect (bool): If True, normalize by the maximum attainable
            area above random, allowing ties and negative effects. If False,
            use the theoretical reference without negative effects. In that
            mode the coefficient can exceed 1.

            .. versionadded:: 0.2.0

        strategy (str): Use one ranking with ``'overall'`` (default) or
            equal fractions from separate treatment and control rankings
            with ``'by_group'``. Both use the same random line but each
            has its own :func:`.perfect_qini_curve`. With ``'by_group'``
            and ``negative_effect=True``, scores range from -1 to 1.

            .. versionadded:: 0.9.0

    Returns:
        float: Normalized Qini coefficient. A score of 0 matches
        the random line and 1 matches the reference area. A negative
        score means the model has less area than the random line.
        The score is undefined if the random and reference areas are equal.

    Raises:
        ValueError: For invalid, missing or masked scores, or if
            ``negative_effect=False`` and the observed net gain
            is negative or the theoretical reference area above random
            is zero. With ``'by_group'`` and ``negative_effect=True``, the
            area is zero if both groups have constant outcomes.

    See also:
        :func:`.qini_curve`: Compute the points of the Qini curve.

        :func:`.perfect_qini_curve`: Compute the perfect (optimum) Qini curve.

        :func:`.plot_qini_curve`: Plot the Qini curve.

        :func:`.uplift_auc_score`: Compute normalized AUUC.

    Example::

        from sklift.metrics import qini_auc_score

        purchased = [0, 1, 0, 1, 1, 0, 0, 1]
        scores = [0.4, 0.3, 0.2, 0.1, 0.0, -0.1, -0.2, -0.3]
        treatment = [0, 1, 1, 1, 0, 0, 1, 0]
        print(qini_auc_score(purchased, scores, treatment))

    The coefficient is about 0.514. The model captures about 51% of
    the area between the random and perfect Qini curves. To estimate
    extra purchases at a specific audience size, use :func:`.qini_curve`.

    References:
        Betlei, A., Diemert, E., & Amini, M.-R. (2020).
        `Optimization of treatment assignment with generalization guarantees
        <https://causalrlworkshop.github.io/pdf/CLDM_13.pdf#page=4>`_.
        `CLDM workshop at ICLR <https://causalrlworkshop.github.io/papers.html>`_.
        Section 3.1, Proposition 1, equations (5) and (6) express the
        normalized area using ranking losses with reversed control labels.

        Betlei, A., Diemert, E., & Amini, M.-R. (2020).
        `Treatment targeting by AUUC maximization with generalization
        guarantees <https://arxiv.org/pdf/2012.09897v1#page=13>`_.
        Appendix, equations (16) and (17) relate the Gini coefficient
        and the area under a group's response curve to ROC AUC.

        Betlei, A., Diemert, E., & Amini, M.-R. (2021).
        `Uplift modeling with generalization guarantees
        <https://doi.org/10.1145/3447548.3467395>`_. KDD, 55–65.
        Definition 1 uses separate rankings. Equations (5)–(8) in the
        proof of Proposition 1 relate the unnormalized area to ROC AUC.
        See also the `author manuscript
        <https://hal.science/hal-03268412v1/file/kdd_artem.pdf#page=6>`_.
    """

    # TODO: Add Continuous Outcomes
    y_true, uplift, treatment = _curve_inputs(y_true, uplift, treatment, strategy)

    if not isinstance(negative_effect, bool):
        raise TypeError(f'Negative_effects flag should be bool, got: {type(negative_effect)}')

    if strategy == 'by_group':
        return _group_rank_score(*_ranked_groups(y_true, uplift, treatment),
                                 negative_effect=negative_effect)

    x_actual, y_actual = qini_curve(y_true, uplift, treatment)
    x_perfect, y_perfect = perfect_qini_curve(y_true, treatment, negative_effect)
    x_baseline, y_baseline = np.array([0, x_perfect[-1]]), np.array([0, y_perfect[-1]])

    auc_score_baseline = auc(x_baseline, y_baseline)
    auc_score_perfect = auc(x_perfect, y_perfect) - auc_score_baseline
    if not negative_effect and auc_score_perfect == 0:
        raise ValueError(
            "negative_effect=False requires a nonzero theoretical reference area above random."
        )
    auc_score_actual = auc(x_actual, y_actual) - auc_score_baseline

    return auc_score_actual / auc_score_perfect


def _check_metric_vector(values, name, *, allow_infinite=False):
    if values.ndim == 1 and values.dtype.kind == 'O':
        # Pandas classifies an object column of 0/1 mixed with booleans
        # as nonnumeric. Normalize booleans for validation only.
        values = np.array([int(v) if isinstance(v, (bool, np.bool_)) else v
                           for v in values], dtype=object)
    if allow_infinite and values.dtype.kind in 'fO':
        # Infinite scores have a defined rank. Exempt them from the
        # finiteness check without changing the values used for sorting.
        if pd.isna(values).any():
            raise ValueError(f"{name} cannot contain missing scores.")
        values = np.where(np.isin(values, [-np.inf, np.inf]), 0, values)
    _numeric(values, name, 1)


def _gain_order(uplift, n):
    """Return decreasing priority order and the end of each tied block."""
    scores = _ranking_scores(uplift)
    if len(scores) != n:
        raise ValueError("Expected one uplift score for each outcome.")
    _check_metric_vector(scores, 'uplift')
    if scores.dtype.kind == 'O':
        # Avoid implicit rounding when comparing Python
        # and NumPy scalars.
        scores = _exact_index(scores).to_numpy()
    return _score_order(scores)


def _gain_inputs(y_true, uplift, treatment, propensity, outcome_predictions, outcome_labels,
                 reference_uplift=None):
    """Validate before dropping row IDs and compute the IPS or DR contrast once."""
    _check_indices(y_true, uplift, treatment, propensity, outcome_predictions, reference_uplift)
    check_consistent_length(y_true, treatment)
    n = len(y_true)
    rows = np.arange(n)
    try:
        with np.errstate(over='raise', invalid='raise', divide='raise'):
            orders = [_gain_order(uplift, n)]
            if reference_uplift is not None:
                orders.append(_gain_order(reference_uplift, n))
            logged, columns, contribution = _policy_scores(
                y_true, treatment, propensity, outcome_predictions, outcome_labels)
            if set(columns) != {0, 1} or np.all(logged == logged[0]):
                raise ValueError("treatment and propensity must each contain exactly 0 and 1.")
            effect = (contribution(rows, np.full(n, columns[1]))
                      - contribution(rows, np.full(n, columns[0])))
    except (FloatingPointError, OverflowError) as exc:
        raise ValueError("Inputs or gain exceed the floating-point range. "
                         "Check propensity and rescale the data.") from exc
    return effect, orders


def _gain_curve(y_true, uplift, treatment, propensity, outcome_predictions, outcome_labels):
    effect, orders = _gain_inputs(y_true, uplift, treatment, propensity,
                                  outcome_predictions, outcome_labels)
    order, ends = orders[0]
    n = len(effect)
    # Float denominators are powers of two.
    # A common denominator lets us accumulate exact sums of the computed
    # contributions, even when a tie contains large cancelling values.
    # Round only the reported coordinates.
    scale = max(value.as_integer_ratio()[1] for value in effect)
    gain = [0.]
    total = previous = start = twice_area = 0
    for k, (value, end) in enumerate(zip(effect[order], ends), 1):
        numerator, denominator = value.as_integer_ratio()
        total += numerator * (scale // denominator)
        if end:
            gain.append(total / (n * scale))
            twice_area += (k - start) * (previous + total)
            start, previous = k, total

    # Remove the triangle under the random ranking
    # before converting both axes from counts
    # to fractions and gain per eligible customer.
    area = (twice_area - n * total) / (2 * n * n * scale)
    fraction = np.r_[0, np.flatnonzero(ends) + 1] / n
    return fraction, np.asarray(gain), area


def gain_curve(
        y_true, uplift, treatment, *, propensity, outcome_predictions=None,
        outcome_labels=None):
    """Estimate cumulative gain per eligible customer as treatment coverage increases.

    Rank a held-out sample by decreasing predicted uplift. At each distinct
    score, treat everyone at or above the threshold and compare with treating
    nobody. The curve includes negative scores and ends at the estimated
    average treatment effect. Individual contributions use float64, as in
    :func:`.evaluate_policy`. A straight line between points represents
    uniform random selection within a tied group.

    Args:
        y_true (1D array-like): Finite observed outcomes, including signed
            amounts, counts or binary outcomes.
        uplift (array-like): Finite, unmasked scores of shape
            (n_samples,) or (n_samples, 1). Larger scores rank first.
        treatment (1D array-like): Observed assignments, 0 for control and
            1 for treatment. Both groups must occur in the sample.
        propensity (dict or pandas.DataFrame): Positive assignment probabilities
            for both actions, summing to one. Use a dict keyed by 0 and 1
            for a common design, or one row per customer with columns 0 and 1.
        outcome_predictions (2D array-like, optional): Out-of-sample expected
            outcomes under each action, shape (n_samples, 2). Supply these
            for doubly robust estimation. The default uses inverse propensity
            scoring. See :func:`.evaluate_policy` for the assumptions.
        outcome_labels (1D array-like, optional): Action labels in prediction
            column order. Required unless predictions have DataFrame columns.

    Returns:
        tuple of ndarray: Fraction treated and estimated gain, starting at
        (0, 0), with one more point per distinct score. Divide cumulative
        effects by the full sample size, including customers outside the
        selected group. Gain has the units of the observed outcome.

    Raises:
        ValueError: If inputs are invalid, pandas row indices differ, or
            either action lacks support on any row.

    Example::

        from sklift.metrics import gain_curve

        fraction, gain = gain_curve([4, 2, 1, 3], [1, 1, 0, 0], [1, 0, 1, 0],
                                    propensity={0: .5, 1: .5})
        # fraction = [0, .5, 1], gain = [0, 1, 0]
    """
    fraction, gain, _ = _gain_curve(y_true, uplift, treatment, propensity,
                                    outcome_predictions, outcome_labels)
    return fraction, gain


def gain_auc_score(y_true, uplift, treatment, *, propensity, outcome_predictions=None,
                   outcome_labels=None):
    """Measure the advantage of a ranking over random selection across coverage levels.

    For the gain G(q) at fraction q from :func:`.gain_curve`, integrate
    G(q) - q G(1) from zero to one by the trapezoidal rule. Higher is better.
    The score uses outcome units per eligible customer. It can be negative
    and remains defined when the average treatment effect is zero.

    Args:
        y_true (1D array-like): Finite numeric or binary outcomes.
        uplift (array-like): Finite, unmasked held-out scores of shape
            (n_samples,) or (n_samples, 1). Equal scores share one threshold.
        treatment (1D array-like): Observed assignments with both 0 and 1.
        propensity (dict or pandas.DataFrame): Assignment probabilities
            for actions 0 and 1 as in :func:`.gain_curve`.
        outcome_predictions (2D array-like, optional): Out-of-sample means
            for each action, shape (n_samples, 2), for doubly robust scoring.
            The default uses inverse propensity scoring.
        outcome_labels (1D array-like, optional): Prediction column order.
            Defaults to the DataFrame columns.

    Returns:
        float: Signed area above the random ranking, without normalization
        by a reference model. A constant ranking scores zero.

    Raises:
        ValueError: If any input fails the checks in :func:`.gain_curve`.
    """
    return _gain_curve(
        y_true, uplift, treatment, propensity, outcome_predictions, outcome_labels
    )[2]


def _fractional_cutoff(n, k):
    """Recover a unique budget m whose fraction m/n rounds to k."""
    value = np.asarray(k)[()]
    numerator, denominator = value.as_integer_ratio()
    # 1 / units is the gap to the next float in the original format.
    # The gap below a power of two is half as large, except at the
    # smallest normal value and in the subnormal range.
    info = np.finfo(value.dtype)
    exponent = numerator.bit_length() - denominator.bit_length()
    units = 1 << (int(info.nmant) - max(exponent, int(info.minexp)))
    significand = numerator * (units // denominator)
    half_gap_below = significand == (1 << int(info.nmant)) and exponent > info.minexp

    # In quarter-gap units the two midpoints are integers. Include
    # midpoint ties only for an even significand (round to nearest even).
    center = 4 * significand
    odd = significand % 2
    lower = n * (center - (1 if half_gap_below else 2)) + odd
    upper = n * (center + 2) - odd
    first = -(-lower // (4 * units))
    last = upper // (4 * units)
    if first == last:
        return first
    # No unique budget. Floor the stored fraction without rounding n*k.
    return n * numerator // denominator


def _priority_scalar(value):
    """Keep mixed integer and floating-point scores comparable without rounding."""
    if isinstance(value, np.longdouble):
        # longdouble.item() can still return a NumPy scalar.
        # On NumPy 1.x it cannot always be compared
        # with Python integers outside int64.
        return Fraction(*value.as_integer_ratio()) if np.isfinite(value) else float(value)
    return _python_scalar(value)


def _ranked_outcomes(y_true, uplift, treatment, outcome_type='auto', *, return_scores=False):
    """Validate before dropping row IDs and keep the historical tie order."""
    check_consistent_length(y_true, uplift, treatment)
    _check_indices(y_true, uplift, treatment)
    scores = _binary_uplift_scores(uplift)
    if np.ma.is_masked(uplift):
        raise ValueError("uplift cannot contain masked scores.")
    # In a mixed list, float64 can round distinct integers
    # to the same score. Keep the ordinary numeric path
    # for arrays and small scores.
    if (isinstance(uplift, (list, tuple)) and scores.dtype.kind == 'f'
            and np.any(np.abs(scores) >= np.float64(2**53))):
        scores = _binary_uplift_scores(np.asarray(uplift, dtype=object))
    _check_metric_vector(scores, 'uplift', allow_infinite=True)
    if scores.dtype.kind == 'O':
        scores = np.array([_priority_scalar(value) for value in scores], dtype=object)
    if np.ma.is_masked(treatment):
        raise ValueError("treatment cannot contain masked labels.")
    groups = np.asarray(treatment)
    _check_metric_vector(groups, 'treatment')
    if not np.array_equal(np.unique(groups), [0, 1]):
        raise ValueError("treatment must contain both 0 and 1 and no other values.")
    # Preserve the original precision of binary responses
    # and integer counts.
    y = np.asarray(y_true)
    if isinstance(y_true, (list, tuple)) and y.dtype == np.float64 and np.any(np.abs(y) >= 2**53):
        # NumPy may promote a mix of large positive and negative
        # integers to float.
        y = np.asarray(y_true, dtype=object)
    if np.ma.is_masked(y_true):
        raise ValueError("y_true cannot contain masked outcomes.")
    _check_metric_vector(y, 'y_true')
    if outcome_type not in ('auto', 'binary', 'continuous'):
        raise ValueError("outcome_type must be 'auto', 'binary' or 'continuous'.")
    binary = outcome_type != 'continuous' and np.all((y == 0) | (y == 1))
    if outcome_type == 'binary' and not binary:
        raise ValueError("Binary y_true must contain only 0 and 1.")
    order = np.argsort(scores, kind='mergesort')[::-1]
    if return_scores:
        return y[order], groups[order], binary, scores[order]
    return y[order], groups[order], binary


def _as_fraction(value):
    return Fraction(int(value) if isinstance(value, (int, np.integer)) else float(value))


def _mean_outcome(values, binary):
    if not len(values):
        return np.nan
    if binary:
        # A narrow mean can round a nearly perfect rate to one.
        # Use a numeric accumulator for boxed booleans and integers too.
        if values.dtype.kind == 'O':
            dtype = np.longdouble if any(isinstance(v, np.longdouble) for v in values) else float
        else:
            dtype = np.result_type(values.dtype, np.float64)
        return values.mean(dtype=dtype)
    # Delay rounding until after subtracting means.
    # A large common offset can otherwise hide a small effect,
    # even with float64 accumulation.
    if values.dtype.kind in 'iu':
        return Fraction(sum(values.tolist()), len(values))
    if values.dtype.kind == 'O':
        return sum(map(_as_fraction, values)) / len(values)
    try:
        total = fsum(values)
        residual = fsum(chain(values, [-total]))
        return (Fraction(total) + Fraction(residual)) / len(values)
    except OverflowError:
        return sum(Fraction(float(v)) for v in values) / len(values)


def _difference(treated, control, binary, *, exact=False):
    if binary:
        return treated - control
    try:
        effects = treated - control
        # Check the range of each band even when aggregating exact effects.
        rounded = np.asarray(effects, dtype=float)[()]
        return effects if exact else rounded
    except OverflowError as exc:
        raise ValueError("Uplift exceeds the floating-point range. Rescale y_true.") from exc


def _cutoff_block(scores, size):
    """Return the fixed prefix and end of the partially selected block."""
    if size == len(scores) or scores[size - 1] != scores[size]:
        return size, size
    tied = scores == scores[size]
    return int(np.argmax(tied)), len(scores) - int(np.argmax(tied[::-1]))


def _mixed_mean(prefix, block, share):
    """Weight the two means before rounding a potentially small contrast."""
    if not len(prefix):
        return _mean_outcome(block, False)
    fixed = _mean_outcome(prefix, False)
    if not len(block):
        return fixed
    return fixed + share * (_mean_outcome(block, False) - fixed)


def _quota_mean(y, scores, size):
    start, end = _cutoff_block(scores, size)
    return _mixed_mean(y[:start], y[start:end], Fraction(size - start, size))


def _boundary_shares(t, c, mt, mc, slots):
    """Expected fraction of each selected arm coming from the tied block."""
    lo, hi = max(0, slots - mc), min(slots, mt)
    if t + lo == 0 or c + slots - hi == 0:
        raise ValueError("Some tie resolutions leave a group empty. Try a larger k.")
    if lo == hi:
        return Fraction(lo, t + lo), Fraction(slots - lo, c + slots - lo)

    # J ~ Hypergeom(mt + mc, mt, slots). Start at a mode and multiply
    # adjacent probability ratios outwards to avoid enormous binomials.
    mode = (slots + 1) * (mt + 1) // (mt + mc + 2)
    j = np.arange(lo, hi + 1, dtype=np.longdouble)
    left = j[:-1]
    ratios = (mt - left) * (slots - left) / ((left + 1) * (mc - slots + left + 1))
    weights = np.ones_like(j)
    mid = mode - lo
    with np.errstate(under='ignore'):
        weights[:mid] = np.cumprod(1 / ratios[:mid][::-1])[::-1]
        weights[mid + 1:] = np.cumprod(ratios[mid:])
        weights /= weights.sum()

        def share(counts, fixed):
            value = np.sum(weights * (counts / (fixed + counts)))
            return Fraction(*value.as_integer_ratio())

        return share(j, t), share(slots - j, c)


def _pooled_average(y, groups, scores, size):
    start, end = _cutoff_block(scores, size)
    above = groups[:start] == 1
    tied = groups[start:end] == 1
    t, mt = int(above.sum()), int(tied.sum())
    wt, wc = _boundary_shares(t, start - t, mt, end - start - mt, int(size) - start)
    treated = _mixed_mean(y[:start][above], y[start:end][tied], wt)
    control = _mixed_mean(y[:start][~above], y[start:end][~tied], wc)
    return _difference(treated, control, False)


def uplift_at_k(y_true, uplift, treatment, strategy, k=0.3, *, tie_method='reverse_input'):
    """Compute uplift@k for the customers with the highest predicted uplift.

    Subtract the mean control outcome from the mean treated outcome
    among the selected customers. For binary outcomes, this gives the
    difference in response rates. The User Guide explains
    :ref:`how to choose the audience for uplift@k <uplift-at-k>`.

    Args:
        y_true (1D array-like): Finite real outcomes, including binary responses.
        uplift (array-like): Predicted scores of shape (n_samples,) or
            (n_samples, 1). Higher scores come first, with ties resolved by
            ``tie_method``. Infinite scores are allowed. Missing scores are invalid.
        treatment (1D array-like): Treatment (1) and control (0) labels.
            All pandas inputs must share the same row order and index.
        strategy (str): Select the top k rows from the pooled ranking
            (``'overall'``) or from each group separately (``'by_group'``).
        k (float or int): Fraction strictly between 0 and 1, rounded down
            to a row count, or a positive count below the sample size.
            With ``'by_group'``, the fraction or count applies to each
            group separately. If exactly one row count gives the supplied
            fraction in its original floating-point type, use that count.
            Otherwise round down the product of the stored fraction and
            the ranking size. Pass an integer for an exact budget.

        tie_method (str): ``'reverse_input'`` (default) takes later rows
            first among equal scores. ``'average'`` averages uplift over
            uniform selections without replacement at the cutoff.
            With ``'by_group'``, each group has its own fixed quota.
            With ``'overall'``, the selected group sizes can vary.
            See :ref:`uplift-at-k-ties`.

    Returns:
        float: Difference in outcome units. For binary outcomes with
        ``'by_group'`` and ``'reverse_input'``, an empty fractional selection returns NaN.

    Raises:
        ValueError: If inputs are invalid or a selected group is empty,
            except for the binary case described above. With ``'average'``,
            every possible selection must contain both groups.

    .. versionchanged:: 0.1.0
        Added integer counts for ``k`` and the ``strategy`` parameter.

    Example::

        from sklift.metrics import uplift_at_k

        purchased = [0, 1, 0, 1, 1, 0, 0, 1]
        scores = [0.4, 0.3, 0.2, 0.1, 0.0, -0.1, -0.2, -0.3]
        treatment = [0, 1, 1, 1, 0, 0, 1, 0]
        for strategy in ("overall", "by_group"):
            value = uplift_at_k(
                purchased, scores, treatment, strategy=strategy, k=0.5
            )
            print(strategy, value)

    With ``"overall"``, we take the top four customers. Two of the
    three treated customers bought the product. The only customer
    in the control group did not. Uplift is about 0.667, or 66.7
    percentage points.

    With ``"by_group"``, we take the top two from each group. One
    customer in each pair bought the product, so uplift is 0.
    """
    if not isinstance(tie_method, str) or tie_method not in ('reverse_input', 'average'):
        raise ValueError("tie_method must be 'reverse_input' or 'average'.")
    average = tie_method == 'average'
    ranked = _ranked_outcomes(y_true, uplift, treatment, return_scores=average)
    y, groups, binary = ranked[:3]
    if average:
        scores = ranked[3]
    if strategy not in ('overall', 'by_group'):
        raise ValueError("strategy must be 'overall' or 'by_group'.")

    n_samples = len(y)
    k_type = np.asarray(k).dtype.kind
    if not (k_type == 'i' and 0 < k < n_samples or k_type == 'f' and 0 < k < 1):
        raise ValueError(f'k={k} should be a positive integer smaller than the number '
                         f'of samples {n_samples} or a float in the (0, 1) range.')

    if strategy == 'overall':
        size = _fractional_cutoff(n_samples, k) if k_type == 'f' else k
        if average:
            return _pooled_average(y, groups, scores, size)
        control = y[:size][groups[:size] == 0]
        treated = y[:size][groups[:size] == 1]
    else:
        control, treated = y[groups == 0], y[groups == 1]
        if k_type == 'f':
            nc = _fractional_cutoff(len(control), k)
            nt = _fractional_cutoff(len(treated), k)
            if binary and not average and (not nc or not nt):
                return np.nan
        else:
            for name, arm in [('control', control), ('treatment', treated)]:
                if k > len(arm):
                    raise ValueError(f'k={k} exceeds the number of observations '
                                     f'in the {name} group: {len(arm)}')
            nc = nt = int(k)
        if average and nc and nt:
            return _difference(
                _quota_mean(treated, scores[groups == 1], nt),
                _quota_mean(control, scores[groups == 0], nc),
                False,
            )
        control, treated = control[:nc], treated[:nt]

    if not len(control) or not len(treated):
        raise ValueError(f'With strategy={strategy} and k={k}, there are no observations '
                         'from one of the groups in the selected top-k sample. Try a larger k.')
    return _difference(_mean_outcome(treated, binary), _mean_outcome(control, binary), binary)


def _group_stats(y, treatment, strategy, bins, group, binary, total=False):
    if strategy not in ('overall', 'by_group'):
        raise ValueError("strategy must be 'overall' or 'by_group'.")
    if not isinstance(bins, int) or bins <= 0 or bins >= len(y):
        raise ValueError(
            f'bins must be a positive integer smaller than the length of y_true {len(y)}.'
        )

    mask = treatment == group
    if strategy == 'overall':
        bands = [outcomes[selected] for outcomes, selected in
                 zip(np.array_split(y, bins), np.array_split(mask, bins))]
    else:
        bands = np.array_split(y[mask], bins)
    if total:
        bands.append(y[mask])
    counts = np.array([len(band) for band in bands])
    means = np.array([_mean_outcome(band, binary) for band in bands])
    return means, counts, bands


def _binary_variance(means, counts):
    # Preserve the original order of operations for binary responses.
    return np.multiply(means, np.divide(1 - means, counts))


def _sample_se(values):
    """Standard error of a sample mean, undefined with fewer than two rows."""
    if len(values) < 2:
        return np.nan
    # Center large counts before converting them to floating point.
    if values.dtype.kind in 'iu':
        origin = int(values[0])
        values = np.fromiter((int(v) - origin for v in values), float, len(values))
    elif values.dtype.kind == 'O':
        origin = _as_fraction(values[0])
        try:
            values = np.array([float(_as_fraction(v) - origin) for v in values])
        except OverflowError:
            # Opposite signs can make the range larger than a float.
            pass
    values = np.asarray(values, dtype=float)
    # Scale by a power of two before squaring
    # very large or small deviations.
    _, exponent = np.frexp(np.max(np.abs(values)))
    scaled = np.ldexp(values, -exponent)
    se = np.std(scaled - scaled[0], ddof=1) / np.sqrt(len(values))
    return np.ldexp(se, exponent)


def response_rate_by_percentile(y_true, uplift, treatment, group, strategy='overall', bins=10,
                                *, outcome_type='auto'):
    """Compute a group's mean outcome, variance of the mean and size in each band.

    For binary outcomes the mean is a response rate and its estimated
    variance is ``p * (1 - p) / n``. For continuous outcomes the estimated
    variance is the sample variance (ddof=1) divided by the group size.

    Args:
        y_true (1D array-like): Finite real outcomes.
        uplift (array-like): Predicted scores of shape (n_samples,) or (n_samples, 1).
        treatment (1D array-like): Treatment (1) and control (0) labels.
        group (str): Either ``'treatment'`` or ``'control'``.
        strategy (str): Split the pooled ranking (``'overall'``, default)
            or each group separately (``'by_group'``).
        bins (int): Number of bands, highest scores first. Default is 10.
        outcome_type (str): ``'auto'`` uses ``'binary'`` if the full outcome
            vector contains only zeros and ones, and ``'continuous'`` otherwise.
            Set either mode explicitly to keep it fixed across samples.

    Returns:
        tuple of ndarrays: Means, variances of the means and counts, each
        of length ``bins``. Empty groups have NaN means and variances.
        A single continuous observation has NaN variance.

    Raises:
        ValueError: If inputs are invalid or pandas row indexes disagree.
    """
    if group not in ('treatment', 'control'):
        raise ValueError("group must be 'treatment' or 'control'.")
    y, groups, binary = _ranked_outcomes(y_true, uplift, treatment, outcome_type)
    means, counts, bands = _group_stats(y, groups, strategy, bins, group == 'treatment', binary)
    if binary:
        return means, _binary_variance(means, counts), counts
    with np.errstate(over='ignore'):
        variance = np.square([_sample_se(band) for band in bands])
    if np.isinf(variance).any():
        raise ValueError("Variance exceeds the floating-point range. Rescale y_true.")
    return means.astype(float), variance, counts


def weighted_average_uplift(y_true, uplift, treatment, strategy='overall', bins=10):
    """Average the differences in mean outcomes, weighted by treated counts per band.

    .. deprecated:: 0.9.0
        This function will be removed in 1.0.0. Reversing whole bands
        preserves the weighted average even when uplift at the top changes.
        See the :ref:`migration guide <migrate-from-weighted-average-uplift>`.

    Use :func:`.uplift_at_k` for fixed coverage. To compare rankings,
    use :func:`.uplift_auc_score` or :func:`.qini_auc_score` for binary
    outcomes, or :func:`.gain_auc_score` for numeric outcomes with known
    assignment probabilities. In a randomized experiment with a common
    assignment probability, the full-group mean difference estimates
    the average effect independently of the ranking.

    Args:
        y_true (1D array-like): Finite real outcomes, including binary responses.
        uplift (array-like): Predicted scores of shape (n_samples,) or (n_samples, 1).
        treatment (1D array-like): Treatment (1) and control (0) labels.
        strategy (str): Split the pooled ranking (``'overall'``, default)
            or each group separately (``'by_group'``).
        bins (int): Number of bands, highest scores first. Default is 10.

    Returns:
        float: Treatment-count-weighted uplift in outcome units.

    Raises:
        ValueError: If inputs are invalid, pandas row indexes disagree or
            any band lacks one of the groups.
    """
    warnings.warn(_WAU_DEPRECATION, FutureWarning, stacklevel=2)
    return _weighted_average_uplift(y_true, uplift, treatment, strategy, bins)


def _band_effects(y, groups, strategy, bins, binary):
    """Keep numeric effects exact for aggregation across bands or samples."""
    treated, nt, _ = _group_stats(y, groups, strategy, bins, 1, binary)
    control, nc, _ = _group_stats(y, groups, strategy, bins, 0, binary)
    return _difference(treated, control, binary, exact=True), nt, nc


def _weighted_average_uplift(y_true, uplift, treatment, strategy='overall', bins=10):
    """Compute the legacy metric without warning again in each validation fold."""
    y, groups, binary = _ranked_outcomes(y_true, uplift, treatment)
    effects, n_treated, n_control = _band_effects(y, groups, strategy, bins, binary)
    for i, (nc, nt) in enumerate(zip(n_control, n_treated), start=1):
        if not nc or not nt:
            arm = 'control' if not nc else 'treatment'
            raise ValueError(f'Bin {i} of {bins} has no {arm} observations. Try fewer bins.')

    if binary:
        return np.dot(n_treated, effects) / np.sum(n_treated)
    total = sum(int(n) * effect for n, effect in zip(n_treated, effects))
    return float(total / int(np.sum(n_treated)))


def uplift_by_percentile(y_true, uplift, treatment, strategy='overall',
                         bins=10, std=False, total=False, string_percentiles=True,
                         *, outcome_type='auto'):
    """Compare treated and control means in descending predicted uplift bands.

    See the :ref:`worked revenue example <continuous-outcome-metrics>`
    for an interpretation of the estimates and their standard errors.

    Args:
        y_true (1D array-like): Finite real outcomes, including binary responses.
        uplift (array-like): Predicted scores of shape (n_samples,) or
            (n_samples, 1). Tied scores are taken in reverse input order.
            Infinite scores are allowed. Missing scores are invalid.
        treatment (1D array-like): Treatment (1) and control (0) labels.
            All pandas inputs must share the same row order and index.
        strategy (str): Split the pooled ranking (``'overall'``, default)
            or each group separately (``'by_group'``).
        bins (int): Number of bands, highest scores first. Default is 10.
        std (bool): Include standard errors of group means and their
            difference. Default is False.
        total (bool): Append a row computed from the full groups, including
            their standard errors if requested. Default is False.
        string_percentiles (bool): Label bands with ranges (default) or
            numeric upper endpoints.
        outcome_type (str): ``'auto'`` uses ``'binary'`` for a full vector
            of zeros and ones and ``'continuous'`` otherwise. Set
            ``'continuous'`` for counts even when only 0 and 1 occur.
            Explicit ``'binary'`` requires values in {0, 1}.

    Returns:
        pandas.DataFrame: Each band has ``n_treatment``, ``n_control``,
        ``response_rate_treatment`` and ``response_rate_control`` (continuous
        mode uses ``mean_outcome_treatment`` and ``mean_outcome_control``),
        and ``uplift`` (treated minus control mean). Optional ``std_treatment``,
        ``std_control`` and ``std_uplift`` are standard errors. Group variances
        follow :func:`.response_rate_by_percentile`. Independent group
        variances add for the difference. Empty groups have NaN means
        and errors. A single continuous observation has a mean but no
        estimated standard error (NaN).

    Raises:
        ValueError: If inputs are invalid or pandas row indexes disagree.
    """
    if not all(isinstance(flag, bool) for flag in (std, total, string_percentiles)):
        raise ValueError("std, total and string_percentiles must be bool.")
    y, groups, binary = _ranked_outcomes(y_true, uplift, treatment, outcome_type)
    treated, nt, treated_bands = _group_stats(y, groups, strategy, bins, 1, binary, total)
    control, nc, control_bands = _group_stats(y, groups, strategy, bins, 0, binary, total)
    effects = _difference(treated, control, binary)
    name = 'response_rate' if binary else 'mean_outcome'
    if not binary:
        treated, control = treated.astype(float), control.astype(float)

    ends = [round(p * 100 / bins) for p in range(1, bins + 1)]
    labels = [f"{a}-{b}" for a, b in zip([0] + ends, ends)] if string_percentiles else ends
    df = pd.DataFrame({
        'n_treatment': nt[:bins],
        'n_control': nc[:bins],
        f'{name}_treatment': treated[:bins],
        f'{name}_control': control[:bins],
        'uplift': effects[:bins],
    }, index=pd.Index(labels, name='percentile'))
    if total:
        df.loc['total'] = [nt[-1].item(), nc[-1].item(), treated[-1].item(),
                           control[-1].item(), effects[-1].item()]
    if std and binary:
        vt, vc = _binary_variance(treated, nt), _binary_variance(control, nc)
        df['std_treatment'] = np.sqrt(vt)
        df['std_control'] = np.sqrt(vc)
        df['std_uplift'] = np.sqrt(vt + vc)
    elif std:
        df['std_treatment'] = [_sample_se(band) for band in treated_bands]
        df['std_control'] = [_sample_se(band) for band in control_bands]
        with np.errstate(over='ignore'):
            df['std_uplift'] = np.hypot(df['std_treatment'], df['std_control'])
        if np.isinf(df['std_uplift']).any():
            raise ValueError("Standard error exceeds the floating-point range. Rescale y_true.")
    return df.astype({'n_treatment': 'int32', 'n_control': 'int32'})


def treatment_balance_curve(uplift, treatment, winsize):
    """Compute the treated fraction in windows of decreasing uplift.

    If both inputs are pandas objects, their indices must match
    in the same order. Otherwise, rows are paired by position.

    Args:
        uplift (array-like): One predicted score per sample, with shape
            (n_samples,) or (n_samples, 1).
        treatment (1D array-like): Treatment (1) or control (0).
        winsize (int): Number of samples per sliding window, from
            1 to n_samples inclusive.

    Returns:
        tuple: Percentage coordinates and treated fractions, each a
        1D array of length ``n_samples - winsize + 1``. Coordinates
        are evenly spaced from 1 to 100, starting at 1 even for
        a single window.

    Raises:
        ValueError: If pandas indices differ in labels or order, or
            winsize is not an integer from 1 to n_samples.
    """

    check_consistent_length(uplift, treatment)
    _check_indices(uplift, treatment)
    if isinstance(winsize, np.ndarray) and winsize.ndim == 0:
        winsize = winsize[()]
    if (isinstance(winsize, (bool, np.timedelta64))
            or not isinstance(winsize, (int, np.integer))
            or not 1 <= winsize <= len(uplift)):
        raise ValueError("winsize must be an integer between 1 and n_samples inclusive.")
    winsize = int(winsize)
    uplift = _binary_uplift_scores(uplift)
    check_is_binary(treatment)
    treatment = np.array(treatment)

    desc_score_indices = np.argsort(uplift, kind="mergesort")[::-1]

    treatment = treatment[desc_score_indices]

    balance = np.convolve(treatment, np.ones(winsize), 'valid') / winsize
    idx = np.linspace(1, 100, len(balance))
    return idx, balance


def average_squared_deviation(y_true_train, uplift_train, treatment_train, y_true_val,
                              uplift_val, treatment_val, strategy='overall', bins=10):
    """Compute the average squared deviation.

    Compare training and validation uplift in corresponding score bands.
    Larger differences can reflect overfitting or sampling noise.

    Args:
        y_true_train (1D array-like): Finite real training outcomes.
        uplift_train (array-like): One predicted score per training sample,
            with shape (n_train,) or (n_train, 1).
        treatment_train (1D array-like): Training labels, treatment 1 and control 0.
        y_true_val (1D array-like): Finite real validation outcomes.
        uplift_val (array-like): One predicted score per validation sample,
            with shape (n_val,) or (n_val, 1).
        treatment_val (1D array-like): Validation labels, treatment 1 and control 0.
        strategy (str): Split the pooled ranking (``'overall'``, default)
            or each group separately (``'by_group'``).
        bins (int): Number of bands, highest scores first. Default is 10.

    Returns:
        float: Mean squared difference in squared outcome units. If a
        group is missing in a band, numeric outcomes give NaN. Two binary
        samples retain the historical average over available bands.

    Raises:
        ValueError: If inputs are invalid or pandas row indexes disagree
            within a sample.

    References:
        René Michel, Igor Schnakenburg, Tobias von Martens.
        Targeting Uplift. An Introduction to Net Scores.
    """
    train, train_groups, train_binary = _ranked_outcomes(y_true_train, uplift_train, treatment_train)
    valid, valid_groups, valid_binary = _ranked_outcomes(y_true_val, uplift_val, treatment_val)
    binary = train_binary and valid_binary
    train_effects, _, _ = _band_effects(train, train_groups, strategy, bins, binary)
    valid_effects, _, _ = _band_effects(valid, valid_groups, strategy, bins, binary)
    values = _difference(train_effects, valid_effects, binary)
    if binary:
        available = values[~np.isnan(values)]
        return np.mean(np.square(available)) if available.size else np.nan
    scale = np.max(np.abs(values))
    if not scale or np.isnan(scale):
        return scale
    # A sum of squared deviations can overflow even when its mean fits.
    with np.errstate(over='ignore', invalid='ignore'):
        result = np.mean(np.square(values / scale)) * scale * scale
    if not np.isfinite(result):
        raise ValueError("Squared deviation exceeds the floating-point range. Rescale y_true.")
    return result


def max_prof_uplift(
        df_sorted, treatment_name, churn_name, pos_outcome, benefit,
        c_incentive, c_contact, a_cost=0):
    """Estimate campaign profit at each targeting cutoff.

    For the first k customers, estimate incremental responses as k
    times the difference between treatment and control response rates.
    The calculation assumes that every treated customer with a positive
    outcome receives the incentive, including those who would have
    responded without treatment. Use the same currency for all amounts.

    Args:
        df_sorted (pandas.DataFrame): Customers ranked by decreasing
            predicted uplift, one row per customer.
        treatment_name (str): Column with treatment (1) and control (0).
        churn_name (str): Column with binary outcomes (0 or 1).
        pos_outcome (int or float): Outcome counted as a response,
            e.g., 1 for purchase or 0 for no churn.
        benefit (int or float): Benefit per incremental response.
        c_incentive (int or float): Incentive cost per treated responder.
        c_contact (int or float): Cost per targeted customer.
        a_cost (int or float): Fixed campaign cost. Defaults to 0.

    Returns:
        tuple: Two pandas Series of length n, the total customer count.
            Coverage is the fraction targeted (k / n). Profit is the
            estimated net campaign profit divided by n, in currency
            units per customer in the full sample. Profit is NaN until
            both groups appear among the first k customers.

    Raises:
        ValueError: If the sample is empty, either group is missing,
            or the treatment, outcome or pos_outcome is not binary
            (0 or 1).

    Examples:
        >>> import pandas as pd
        >>> from sklift.metrics import max_prof_uplift
        >>> ranked = pd.DataFrame({"offer": [1, 0], "purchase": [1, 1]})
        >>> coverage, profit = max_prof_uplift(
        ...     ranked, "offer", "purchase", pos_outcome=1,
        ...     benefit=100, c_incentive=0, c_contact=1,
        ... )
        >>> coverage.tolist()
        [0.5, 1.0]
        >>> profit.tolist()
        [nan, -1.0]

    References:
        Floris Devriendt, Jeroen Berrevoets, Wouter Verbeke.
        Why you should stop predicting customer churn
        and start using uplift models.
    """
    #   VARIABLES

    #       n_ct0             no. people not treated
    #       n_ct1             no. people treated

    #       n_y1_ct0          no. people not treated with +ve outcome
    #       n_y1_ct1          no. people treated with +ve outcome

    #       r_y1_ct0          mean of not treated people with +ve outcome
    #       r_y1_ct1          mean of treated people with +ve outcome

    #       cs                cumsum() of each variable

    for name in (treatment_name, churn_name):
        if not df_sorted[name].isin([0, 1]).all():
            raise ValueError(f"max_prof_uplift requires binary values (0 or 1) in {name}.")

    if df_sorted[treatment_name].nunique() != 2:
        raise ValueError("max_prof_uplift requires both treatment and control observations.")

    n_ct0 = np.where(df_sorted[treatment_name] == 0, 1, 0)
    cs_n_ct0 = pd.Series(n_ct0.cumsum())

    n_ct1 = np.where(df_sorted[treatment_name] == 1, 1, 0)
    cs_n_ct1 = pd.Series(n_ct1.cumsum())

    if pos_outcome == 0:
        n_y1_ct0 = np.where((df_sorted[treatment_name] == 0) & (df_sorted[churn_name] == 0), 1, 0)
        n_y1_ct1 = np.where((df_sorted[treatment_name] == 1) & (df_sorted[churn_name] == 0), 1, 0)

    elif pos_outcome == 1:
        n_y1_ct0 = np.where((df_sorted[treatment_name] == 0) & (df_sorted[churn_name] == 1), 1, 0)
        n_y1_ct1 = np.where((df_sorted[treatment_name] == 1) & (df_sorted[churn_name] == 1), 1, 0)
    else:
        raise ValueError("pos_outcome must be 0 or 1")

    cs_n_y1_ct0 = pd.Series(n_y1_ct0.cumsum())
    cs_n_y1_ct1 = pd.Series(n_y1_ct1.cumsum())

    cs_r_y1_ct0 = cs_n_y1_ct0 / cs_n_ct0
    cs_r_y1_ct1 = cs_n_y1_ct1 / cs_n_ct1

    cs_uplift = cs_r_y1_ct1 - cs_r_y1_ct0

    # Dataframe of all calculated variables
    df = pd.concat([
        cs_n_ct0, cs_n_ct1, cs_n_y1_ct0, cs_n_y1_ct1, cs_r_y1_ct0, cs_r_y1_ct1, cs_uplift
    ], axis=1)
    df.columns = [
        'cs_n_ct0', 'cs_n_ct1', 'cs_n_y1_ct0', 'cs_n_y1_ct1',
        'cs_r_y1_c0', 'cs_r_y1_ct1', 'cs_uplift'
    ]

    x = cs_n_ct0 + cs_n_ct1
    max = cs_n_ct0.max() + cs_n_ct1.max()

    t_profit = (
        (x * cs_uplift * benefit) - (c_incentive * x * cs_r_y1_ct1)
        - (c_contact * x) - a_cost
    )
    perc = x / max
    cumulative_profit = t_profit / max

    return perc, cumulative_profit
