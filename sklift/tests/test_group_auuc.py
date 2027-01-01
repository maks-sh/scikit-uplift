"""Check equal coverage independently of the pair-count implementation."""

from fractions import Fraction
from itertools import product

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import auc, roc_auc_score

from sklift.metrics import (
    perfect_uplift_curve, qini_auc_score, qini_curve, uplift_auc_score, uplift_curve,
)
from sklift.viz import UpliftCurveDisplay, plot_uplift_curve


def _rate(y, scores, q):
    if not q:
        return 0
    selected = q * len(y)
    visitors = 0
    for response, score in zip(y, scores):
        ahead = sum(other > score for other in scores)
        probability = (selected - ahead) / scores.count(score)
        visitors += response * min(1, max(0, probability))
    return visitors / selected


@pytest.mark.parametrize("t", [1, 2, 3])
def test_fractional_selection(t):
    n = 4
    w = [1] * t + [0] * (n - t)
    for y in product(range(2), repeat=n):
        if len(set(y)) == 1:
            continue
        p, r = Fraction(sum(y[:t]), t), Fraction(sum(y[t:]), n - t)
        baseline = n**2 * (p - r) / 2
        denominator = n**2 * (p * (1 - p) + r * (1 - r)) / 2
        perfect = perfect_uplift_curve(y, w, strategy="by_group")
        assert auc(*perfect) == pytest.approx(float(baseline + denominator))
        best = None
        # Enumerate every weak order once per group, including ties.
        orders = [[s for s in product(range(m), repeat=m)
                   if set(s) == set(range(max(s) + 1))] for m in (t, n - t)]
        for a, b in product(*orders):
            grid = sorted({Fraction(0)} | {
                Fraction(sum(z >= score for z in group), len(group))
                for group in (a, b) for score in group
            })
            x = [n * q for q in grid]
            u = [n * q * (_rate(y[:t], a, q) - _rate(y[t:], b, q)) for q in grid]
            area = sum((j - i) * (h + k) / 2 for i, j, h, k in zip(x, x[1:], u, u[1:]))
            best = area if best is None else max(best, area)
            np.testing.assert_allclose(uplift_curve(y, a + b, w, strategy="by_group"),
                                       np.array([x, u], float), atol=1e-14)
            if denominator:
                score = uplift_auc_score(y, a + b, w, strategy="by_group")
                assert score == float((area - baseline) / denominator)
            else:
                with pytest.raises(ValueError, match="nonzero"):
                    uplift_auc_score(y, a + b, w, strategy="by_group")
        assert best == baseline + denominator


@pytest.mark.parametrize("t", [1, 20, 50, 80, 99])
def test_group_roc(t):
    rng = np.random.RandomState(t)
    w = np.arange(100) < t
    y = rng.randint(2, size=100)
    s = rng.randint(5, size=100)
    weights, terms = [], []
    for mask in (w, ~w):
        p = y[mask].mean()
        v = p * (1 - p)
        weights.append(v)
        terms.append(v * (2 * roc_auc_score(y[mask], s[mask]) - 1) if v else 0)
    score = uplift_auc_score(y, s, w, strategy="by_group")
    assert score == pytest.approx((terms[0] - terms[1]) / sum(weights))
    assert -1 <= score <= 1
    assert score == qini_auc_score(y, s, w, strategy="by_group")
    assert -score == uplift_auc_score(y, -s, w, strategy="by_group")
    for other in [s + 2**54, np.where(w, 3 * s + 7, s**2), s[:, None]]:
        assert uplift_auc_score(y, other, w, strategy="by_group") == score
    x, u = uplift_curve(y, s, w, strategy="by_group")
    z, q = qini_curve(y, s, w, strategy="by_group")
    np.testing.assert_array_equal(x, z)
    np.testing.assert_allclose(u, (100 / t) * q)


@pytest.mark.parametrize("scores, auuc, qini, grouped", [
    ([6, 7, 4, 0, 5, 2, 1, 3], 23 / 54, 37 / 72, .25),
    ([1, 0, 4, 5, 7, 2, 6, 3], 65 / 108, 25 / 72, .5),
])
def test_model_choice(scores, auuc, qini, grouped):
    args = [1, 0, 0, 1, 1, 0, 0, 1], scores, [1, 1, 0, 0, 1, 1, 0, 0]
    for metric, expected in [(uplift_auc_score, auuc), (qini_auc_score, qini)]:
        assert metric(*args) == metric(*args, strategy="overall") == pytest.approx(expected)
        assert metric(*args, strategy="by_group") == grouped


def test_group_plot():
    args = [1, 0, 1, 0, 1], [5, 4, 3, 2, 1], [1, 0, 0, 0, 0]
    fig, ax = plt.subplots()
    try:
        plot_uplift_curve(*args, ax=ax)
        display = plot_uplift_curve(*args, strategy="by_group", ax=ax, color="red", ls="--")
        assert display.ax_ is ax and display.line_.get_color() == "red"
        assert display.line_.get_linestyle() == "--"
        assert display.x_actual[1] == 1.25
        assert auc(display.x_actual, display.y_actual) == 7.8125
        assert [line.get_label() for line in ax.lines] == [
            "AUC = 0.58", "Random", "Perfect (overall)", "AUC = 0.50", "Perfect (by_group)"]
        ax.lines[2].set_label("Custom")
        plot_uplift_curve(*args, strategy="by_group", ax=ax)
        assert len(ax.lines) == 6 and ax.lines[2].get_label() == "Custom"
        ax.clear()
        result = plot_uplift_curve([1, 0], [1, 0], [1, 0], ax=ax, strategy="by_group")
        assert "undefined" in result.line_.get_label()
        assert len(ax.lines) == 3
    finally:
        plt.close(fig)


@pytest.mark.parametrize("metric", [uplift_curve, uplift_auc_score])
def test_group_validation(metric):
    y, w = pd.Series([1, 0, 0]), pd.Series([1, 1, 0])
    for scores in [y[::-1], [1, 0, np.nan], [1, np.inf, 0], np.ones((3, 2))]:
        with pytest.raises(ValueError):
            metric(y, scores, w, strategy="by_group")
    for group in [0, 1]:
        with pytest.raises(ValueError):
            metric(y, y, [group] * 3, strategy="by_group")
    with pytest.raises(ValueError, match="strategy"):
        metric(y, y, w, strategy="invalid")


@pytest.mark.parametrize("strategy, reference", [("overall", 4.5), ("by_group", 4)])
def test_same_uplift_curve_different_reference(strategy, reference):
    y, w = [1, 0, 1, 0], [1, 1, 0, 0]
    s = [1, 0, 0, 1]
    curve = uplift_curve(y, s, w, strategy=strategy)
    np.testing.assert_array_equal(curve, [[0, 2, 4], [0, 2, 0]])
    assert auc(*perfect_uplift_curve(y, w, strategy=strategy)) == reference
    assert uplift_auc_score(y, s, w, strategy=strategy) == pytest.approx(4 / reference)


@pytest.mark.parametrize("direct_first", [True, False])
@pytest.mark.parametrize("strategy", ["overall", "by_group"])
def test_direct_display_shares_perfect_reference(direct_first, strategy):
    y, s, w = [1, 0, 1, 0], [1, 0, 0, 1], [1, 1, 0, 0]
    x, gain = perfect_uplift_curve(y, w, strategy=strategy)
    display = UpliftCurveDisplay(*uplift_curve(y, s, w, strategy=strategy),
                                 x_perfect=x, y_perfect=gain, perfect=True)
    fig, ax = plt.subplots()
    try:
        if direct_first:
            display.plot(None, ax=ax, name="Direct")
        plot_uplift_curve(y, s, w, strategy=strategy, random=False, ax=ax)
        if not direct_first:
            display.plot(None, ax=ax, name="Direct")
        assert len(ax.lines) == 3
        assert ax.get_legend_handles_labels()[1].count("Perfect") == 1
    finally:
        plt.close(fig)


def test_repeated_perfect_vertex_keeps_the_bend():
    fig, ax = plt.subplots()
    try:
        for x, y in [([0, 1, 1, 2], [0, 1, 1, 0]),
                     ([0, 1, 2], [0, 1, 0]),
                     ([0, 2], [0, 0])]:
            display = UpliftCurveDisplay([0, 2], [0, 0], x_perfect=x, y_perfect=y, perfect=True)
            display.plot(None, ax=ax)
        references = [line for line in ax.lines if line.get_label() == "Perfect"]
        assert len(references) == 2
        np.testing.assert_array_equal(references[0].get_data(), [[0, 1, 1, 2], [0, 1, 1, 0]])
        np.testing.assert_array_equal(references[1].get_data(), [[0, 2], [0, 0]])
    finally:
        plt.close(fig)
