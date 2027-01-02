"""Row, label and numeric checks shared by models and metrics."""

from decimal import Decimal
from fractions import Fraction

import numpy as np
import pandas as pd


def _exact_index(index):
    """Return an object index with numeric IDs unboxed, including inside tuples."""
    def normalize(value):
        if isinstance(value, tuple):
            return tuple(map(normalize, value))
        # clongdouble.item() also retains NumPy's mixed-number comparison.
        if isinstance(value, np.clongdouble) and value.imag == 0:
            value = value.real
        # Tuple equality needs the same NaN object on both sides.
        if isinstance(value, (float, np.floating, np.complexfloating)) and pd.isna(value):
            return np.nan
        # longdouble.item() can still return a NumPy scalar.
        if isinstance(value, np.longdouble) and value.is_integer():
            return int(value)
        if isinstance(value, np.generic) and value.dtype.kind in 'biufc':
            return _python_scalar(value)
        return value

    if isinstance(index, pd.MultiIndex):
        # When comparing to a flat index of tuples, prevent missing codes
        # from promoting integer levels to floats during iteration.
        index = index.set_levels([level.astype(object) if level.dtype.kind in 'iu' else level
                                  for level in index.levels])
    # An object index can still contain NumPy scalars. Keep it object after
    # conversion so pandas cannot infer a common float dtype for mixed IDs.
    return pd.Index([normalize(v) for v in index], dtype=object, tupleize_cols=False)


def _same_index(left, right):
    if left is right:
        return True
    if not left.equals(right):
        return False
    # Pandas can round large integer IDs when comparing them with floats.
    if isinstance(left, pd.MultiIndex) and isinstance(right, pd.MultiIndex):
        # equals already checked missing positions. Read nonmissing values
        # from the levels directly so a missing code cannot promote IDs to float.
        levels = zip(left.levels, right.levels, left.codes, right.codes)
        for left_level, right_level, i, j in levels:
            if left_level.dtype == right_level.dtype and left_level.dtype.kind != 'O':
                continue
            left_ids = left_level.take(i[i >= 0])
            right_ids = right_level.take(j[j >= 0])
            if not _exact_index(left_ids).equals(_exact_index(right_ids)):
                return False
        return True
    if left.dtype == right.dtype and left.dtype.kind != 'O':
        return True
    if left.inferred_type == right.inferred_type == 'string':
        return True
    return _exact_index(left).equals(_exact_index(right))


def _check_indices(*arrays):
    """Require the same row order for all indexed inputs."""
    indices = [a.index for a in arrays if isinstance(a, (pd.Series, pd.DataFrame))]
    if any(not _same_index(indices[0], index) for index in indices[1:]):
        raise ValueError("Pandas indices must match in the same order.")


def _python_scalar(label):
    """Use Python equality so NumPy does not round mixed numeric labels."""
    return label.item() if isinstance(label, np.generic) else label


def _check_labels(values, name):
    """Keep labels as objects so mixed strings and numbers are not coerced."""
    if np.ma.is_masked(values):
        raise ValueError(f"{name} cannot contain masked labels.")
    if isinstance(values, np.ndarray) and values.dtype.kind in 'mM':
        raise ValueError(f"{name} must contain only strings or numbers.")
    labels = np.asarray(values, dtype=object)
    if labels.ndim != 1 or not labels.size:
        raise ValueError(f"{name} must be a non-empty one-dimensional array.")
    if pd.isna(labels).any():
        raise ValueError(f"{name} cannot contain missing labels.")
    kind = pd.api.types.infer_dtype(labels, skipna=False)
    if kind not in ('string', 'boolean', 'integer', 'floating', 'mixed-integer-float'):
        raise ValueError(f"{name} must contain only strings or numbers.")
    if kind in ('floating', 'mixed-integer-float') and not np.isfinite(labels.astype(float)).all():
        raise ValueError(f"{name} must contain finite labels.")
    # Mixed NumPy scalars can compare equal after implicit rounding, e.g.
    # float32(1.1) and float64(1.1). Use their exact Python values for masks.
    if kind in ('integer', 'floating', 'mixed-integer-float') and (
            not isinstance(values, np.ndarray) or values.dtype.kind == 'O'):
        labels = np.array([_python_scalar(v) for v in labels], dtype=object)
    return labels


def _finite_score(value):
    # Check the original precision, even outside the float64 range.
    if isinstance(value, Decimal):
        return value.is_finite()
    if isinstance(value, np.generic):
        # np.timedelta64 is also an np.integer.
        return value.dtype.kind in 'biuf' and np.isfinite(value)
    return isinstance(value, (int, Fraction)) or (isinstance(value, float) and np.isfinite(value))


def _numeric(values, name, ndim):
    array = np.asarray(values)
    if array.ndim != ndim or not array.size:
        raise ValueError(f"{name} must be a non-empty {ndim}D array.")
    if np.ma.is_masked(values) or pd.api.types.infer_dtype(array.ravel(), skipna=False) not in (
            'integer', 'floating', 'mixed-integer-float', 'boolean'):
        raise ValueError(f"{name} must contain real numbers without missing values.")
    array = array.astype(float, copy=False)
    if not np.isfinite(array).all():
        raise ValueError(f"{name} must contain finite values.")
    return array
