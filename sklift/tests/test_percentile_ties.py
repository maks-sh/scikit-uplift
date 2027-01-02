from itertools import permutations, product

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from sklift.metrics import uplift_by_percentile
from sklift.viz import plot_uplift_by_percentile


def test_crossing_blocks_match_permutations():
    # Each arm splits into 3, 2, 2. The middle band touches two ties.
    scores = [4, 3, 2, 2, 1, 1, 0] * 2
    y = np.array([3, 0, 1, -1, 6, 4, 0, 0, 2, 1, 3, 7, 4, 2])
    t = [1]*7 + [0]*7
    args = dict(strategy='by_group', bins=3, total=True)
    expected = []
    for pairs in product(*(permutations([i, i+1]) for i in (2, 4, 9, 11))):
        a, b, c, d = pairs
        order = [0, 1, *a, *b, 6, 7, 8, *c, *d, 13]
        expected.append(uplift_by_percentile(y[order], scores, t, **args).values)
    result = uplift_by_percentile(y, scores, t, tie_method='average', **args)
    np.testing.assert_allclose(result.values, np.mean(expected, axis=0), atol=1e-14)
    assert result.n_control.tolist() == [3, 2, 2, 7]
    reverse = uplift_by_percentile(y[::-1], scores[::-1], t[::-1], tie_method='average', **args)
    pd.testing.assert_frame_equal(result, reverse)


@pytest.mark.parametrize('offset', [0, 2**60])
def test_block_spans_all_bands(offset):
    y = np.array([1, 1, 0, 0, 0, 0, 0]) + offset
    df = uplift_by_percentile(y, np.full((7, 1), np.inf), [1]*4+[0]*3, 'by_group',
                              bins=4, tie_method='average', total=True)
    np.testing.assert_allclose(df.uplift, [.5, .5, .5, np.nan, .5], equal_nan=True)
    assert df.n_control.tolist() == [1, 1, 1, 0, 3]


@pytest.mark.parametrize('bins', [1, 2, 3])
def test_distinct_scores_and_default(bins):
    args = [1, 0, 0, 1, 1, 0], [6, 5, 4, 3, 2, 1], [0, 1]*3, 'by_group', bins
    default = uplift_by_percentile(*args)
    for method in ['reverse_input', 'average']:
        pd.testing.assert_frame_equal(default, uplift_by_percentile(*args, tie_method=method))


@pytest.mark.parametrize('kw', [{'strategy': 'overall'}, {'std': True}, {'tie_method': 'random'}])
def test_unsupported_options(kw):
    options = dict(strategy='by_group', tie_method='average', bins=2)
    options.update(kw)
    with pytest.raises(ValueError, match='tie_method'):
        uplift_by_percentile([0, 1]*3, [1]*6, [0, 1]*3, **options)


@pytest.mark.parametrize('kind', ['line', 'bar'])
def test_plot_averages_without_error_bars(kind):
    axes = plot_uplift_by_percentile([1, 1, 0, 0, 1, 0, 0, 0], [3, 2, 2, 1]*2,
                                     [1]*4+[0]*4, strategy='by_group', bins=2,
                                     kind=kind, tie_method='average')
    ax = axes if kind == 'line' else axes[0]
    try:
        if kind == 'line':
            assert all(not c.has_yerr for c in ax.containers)
            np.testing.assert_allclose(ax.lines[2].get_ydata(), [.25, .25])
        else:
            assert all(c.errorbar is None for a in axes for c in a.containers)
            np.testing.assert_allclose([p.get_height() for p in ax.patches], [.25, .25])
    finally:
        plt.close(ax.figure)


def test_single_averaged_band_has_visible_markers():
    ax = plot_uplift_by_percentile([1, 0, 1, 0], [1]*4, [1, 1, 0, 0],
                                   strategy='by_group', bins=1, tie_method='average')
    try:
        assert len(ax.lines) == 3
        for line, expected in zip(ax.lines, [.5, .5, 0]):
            np.testing.assert_allclose(line.get_ydata(), [expected])
            assert line.get_marker() == 'o'
    finally:
        plt.close(ax.figure)
