"""Calibration through the public metrics entry point."""
import warnings

import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal

from sklift.metrics import uplift_calibration_by_percentile


@pytest.fixture
def holdout():
    # Three five-person bands with unequal treatment/control sizes.
    # Treated/control successes: 2/3 vs 0/2, 1/2 vs 1/3, 1/3 vs 2/2.
    y = np.array([1, 0, 1, 0, 0, 1, 1, 0, 0, 0, 0, 1, 0, 1, 1])
    t = np.array([1, 0, 1, 0, 1, 1, 0, 1, 0, 0, 1, 0, 1, 0, 1])
    scores = np.array([.7, .6, .5, .4, .3, .2, .1, 0, -.1, -.2,
                       -.3, -.4, -.5, -.6, -.7])
    return y, scores, t


def test_calibration_manual_shared_bands(holdout):
    result = uplift_calibration_by_percentile(*holdout, bins=3)
    expected = pd.DataFrame({
        'n_treatment': [3, 2, 3], 'n_control': [2, 3, 2],
        'predicted_uplift': [.5, 0, -.5],
        'observed_uplift': [2 / 3, 1 / 6, -2 / 3],
    }, index=pd.RangeIndex(1, 4, name='bin'))
    assert_frame_equal(result, expected, atol=1e-15)


@pytest.mark.parametrize('container', [list, np.asarray, pd.Series])
def test_calibration_array_like_and_position_not_pandas_index(
        holdout, container):
    expected = uplift_calibration_by_percentile(*holdout, bins=3)
    values = [container(a) for a in holdout]
    if container is pd.Series:
        for i, a in enumerate(values):
            a.index = np.arange(15) + 100 * i
    result = uplift_calibration_by_percentile(*values, bins=3)
    assert_frame_equal(result, expected)


def test_calibration_unsorted_and_permutation_invariance(holdout):
    permutation = np.array([5, 1, 14, 3, 0, 2, 7, 4, 6,
                            8, 9, 10, 12, 13, 11])
    assert_frame_equal(
        uplift_calibration_by_percentile(
            *(a[permutation] for a in holdout), bins=3),
        uplift_calibration_by_percentile(*holdout, bins=3),
    )


def test_calibration_pool_mean_unequal_arms():
    result = uplift_calibration_by_percentile(
        [1, 0, 1, 0], [.9, .7, .5, -.3], [1, 1, 1, 0], bins=1,
    )
    assert result.loc[1, 'predicted_uplift'] == pytest.approx(.45)
    assert result.loc[1, 'observed_uplift'] == pytest.approx(2 / 3)
    assert result.loc[1, 'n_treatment'] == 3
    assert result.loc[1, 'n_control'] == 1


def assert_permutations_match(y, scores, treatment, bins, expected):
    # Include ordinary treatment-sorted data as well as shuffled holdouts.
    permutations = [np.argsort(treatment), np.arange(len(y))[::-1]]
    permutations += [np.random.default_rng(seed).permutation(len(y))
                     for seed in range(5)]
    for order in permutations:
        result = uplift_calibration_by_percentile(
            y[order], scores[order], treatment[order], bins=bins,
        )
        assert_frame_equal(result, expected, atol=1e-15)


@pytest.mark.parametrize('bins', [1, 2, 3, 6])
def test_calibration_constant_scores_and_treatment_sorted_rows(bins):
    y = np.array([0, 1, 0, 1, 1, 0])
    treatment = np.array([0, 0, 0, 1, 1, 1])
    scores = np.full(6, .4)
    expected = pd.DataFrame({
        'n_treatment': [3], 'n_control': [3],
        'predicted_uplift': [.4], 'observed_uplift': [1 / 3],
    }, index=pd.RangeIndex(1, 2, name='bin'))
    assert_frame_equal(
        uplift_calibration_by_percentile(y, scores, treatment, bins=bins),
        expected,
    )
    assert_permutations_match(y, scores, treatment, bins, expected)


def test_calibration_tied_scores_never_split_and_share_membership():
    y = np.array([1, 0, 0, 0, 1, 1])
    scores = np.array([.8, .8, .8, .2, .2, .2])
    treatment = np.array([1, 0, 1, 0, 1, 0])
    expected = pd.DataFrame({
        'n_treatment': [2, 1], 'n_control': [1, 2],
        'predicted_uplift': [.8, .2], 'observed_uplift': [.5, .5],
    }, index=pd.RangeIndex(1, 3, name='bin'))
    assert_frame_equal(
        uplift_calibration_by_percentile(y, scores, treatment, bins=3),
        expected,
    )
    assert_permutations_match(y, scores, treatment, 3, expected)


def test_calibration_large_tie_blocks_collapse_boundaries():
    # Nominal ranks 4, 8, 12 all move to the end of the first 13-row block.
    scores = np.repeat([.8, .2, -.1], [13, 4, 3])
    treatment = np.array([1] * 7 + [0] * 6 + [1, 0, 1, 0, 1, 0, 0])
    y = np.array([1] * 5 + [0] * 2 + [1] * 2 + [0] * 4
                 + [1, 1, 0, 0, 0, 1, 0])
    expected = pd.DataFrame({
        'n_treatment': [7, 2, 1], 'n_control': [6, 2, 2],
        'predicted_uplift': [.8, .2, -.1],
        'observed_uplift': [5 / 7 - 2 / 6, 0, -.5],
    }, index=pd.RangeIndex(1, 4, name='bin'))
    assert_frame_equal(
        uplift_calibration_by_percentile(y, scores, treatment, bins=5),
        expected,
    )
    assert_permutations_match(y, scores, treatment, 5, expected)


def test_calibration_no_ties_uses_ceiling_quantile_ranks():
    scores = np.arange(10, 0, -1)
    treatment = np.array([1, 0] * 5)
    y = treatment.copy()
    expected = pd.DataFrame({
        'n_treatment': [2, 1, 1, 1], 'n_control': [1, 1, 2, 1],
        'predicted_uplift': [9, 6.5, 4, 1.5],
        'observed_uplift': [1., 1., 1., 1.],
    }, index=pd.RangeIndex(1, 5, name='bin'))
    assert_frame_equal(
        uplift_calibration_by_percentile(y, scores, treatment, bins=4),
        expected,
    )
    assert_permutations_match(y, scores, treatment, 4, expected)


def test_calibration_tied_band_with_missing_arm():
    y = np.array([1, 0, 1, 0, 1, 0])
    scores = np.repeat([.8, .2], 3)
    treatment = np.array([1, 1, 1, 0, 1, 0])
    expected = pd.DataFrame({
        'n_treatment': [3, 1], 'n_control': [0, 2],
        'predicted_uplift': [.8, .2], 'observed_uplift': [np.nan, 1.],
    }, index=pd.RangeIndex(1, 3, name='bin'))
    assert_frame_equal(
        uplift_calibration_by_percentile(y, scores, treatment, bins=3),
        expected,
    )
    assert_permutations_match(y, scores, treatment, 3, expected)


def test_calibration_uneven_band_sizes_and_integer_predictions():
    result = uplift_calibration_by_percentile(
        [1, 0, 1, 1, 0, 0, 1], [7, 6, 5, 4, 3, 2, 1],
        [1, 0, 1, 0, 1, 0, 1], bins=np.int64(3),
    )
    assert (result.n_treatment + result.n_control).tolist() == [3, 2, 2]
    np.testing.assert_allclose(result.predicted_uplift, [6, 3.5, 1.5])
    np.testing.assert_allclose(result.observed_uplift, [1, -1, 1])


@pytest.mark.parametrize('treatment', [
    [1, 1, 0, 1], [0, 0, 1, 0], [0, 0, 0, 0], [1, 1, 1, 1],
])
def test_calibration_missing_arm_is_nan_without_warnings(treatment):
    with warnings.catch_warnings():
        warnings.simplefilter('error')
        result = uplift_calibration_by_percentile(
            [1, 0, 1, 0], [.4, .3, .2, .1], treatment, bins=2,
        )
    assert np.isnan(result.loc[1, 'observed_uplift'])
    assert result.loc[1, 'predicted_uplift'] == pytest.approx(.35)
    assert result.n_treatment.sum() == sum(treatment)
    assert result.n_control.sum() == 4 - sum(treatment)


@pytest.mark.parametrize('outcome', [0, 1])
def test_calibration_constant_binary_outcomes(outcome):
    result = uplift_calibration_by_percentile(
        [outcome] * 4, [.4, .3, .2, .1], [1, 0, 1, 0], bins=2,
    )
    assert result.observed_uplift.tolist() == [0, 0]


def test_calibration_singletons():
    result = uplift_calibration_by_percentile([1], [.1], [0], bins=1)
    assert result.n_control.tolist() == [1]
    assert result.observed_uplift.isna().all()


@pytest.mark.parametrize('bins', [
    0, -1, 5, 1.5, '2', True, np.bool_(False), None,
])
def test_calibration_invalid_bins(bins):
    with pytest.raises(ValueError, match='bins must be an integer'):
        uplift_calibration_by_percentile([1, 0, 1, 0], [.4, .3, .2, .1],
                                         [1, 0, 1, 0], bins=bins)


@pytest.mark.parametrize('bad', [np.nan, np.inf, -np.inf, 1 + 2j, 'bad'])
def test_calibration_invalid_predictions(bad):
    with pytest.raises(ValueError, match='finite real numbers'):
        uplift_calibration_by_percentile([1, 0], [.3, bad], [1, 0], bins=1)


@pytest.mark.parametrize('arg', [0, 1, 2])
@pytest.mark.parametrize('bad', [0, [[0], [1]], [[[0]], [[1]]]])
def test_calibration_requires_1d(arg, bad):
    values = [[0, 1], [.1, .2], [0, 1]]
    values[arg] = bad
    with pytest.raises(ValueError, match='one-dimensional'):
        uplift_calibration_by_percentile(*values, bins=1)


@pytest.mark.parametrize('arg', [0, 1, 2])
def test_calibration_requires_matching_lengths(arg):
    values = [[0, 1], [.1, .2], [0, 1]]
    values[arg] = values[arg][:1]
    with pytest.raises(ValueError, match='inconsistent numbers of samples'):
        uplift_calibration_by_percentile(*values, bins=1)


@pytest.mark.parametrize('arg', [0, 2])
@pytest.mark.parametrize('bad', [
    2, -.1, .5, np.nan, np.inf, '1', 0 + 0j, 1 + 0j, 1 + 2j,
])
def test_calibration_requires_binary_outcomes_and_treatment(arg, bad):
    values = [[0, 1], [.1, .2], [0, 1]]
    values[arg] = [0, bad]
    with pytest.raises(ValueError, match='binary values'):
        uplift_calibration_by_percentile(*values, bins=1)


def test_calibration_empty_inputs():
    with pytest.raises(ValueError, match='at least one participant'):
        uplift_calibration_by_percentile([], [], [], bins=1)


def test_calibration_default_bins():
    table = uplift_calibration_by_percentile([1, 0] * 10, np.arange(20),
                                             [1, 0] * 10)
    assert len(table) == 10
    assert table.n_treatment.tolist() == [1] * 10
    assert table.n_control.tolist() == [1] * 10


@pytest.mark.parametrize('function_name', [
    'uplift_by_percentile', 'response_rate_by_percentile',
])
def test_existing_percentile_metrics_still_reject_continuous_y(function_name):
    import sklift.metrics as metrics
    kwargs = {}
    if function_name.startswith('response'):
        kwargs['group'] = 'treatment'
    with pytest.raises(ValueError, match='not binary'):
        getattr(metrics, function_name)([.1, .3], [.1, .2], [0, 1],
                                        bins=1, **kwargs)


@pytest.mark.parametrize('dtype', [bool, np.int64, np.float32, np.float64])
def test_calibration_accepts_real_binary_dtypes(holdout, dtype):
    y, scores, treatment = holdout
    expected = uplift_calibration_by_percentile(*holdout, bins=3)
    result = uplift_calibration_by_percentile(
        y.astype(dtype), scores, treatment.astype(dtype), bins=3,
    )
    assert_frame_equal(result, expected)
