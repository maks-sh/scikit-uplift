import sys

import pytest

from ..utils import check_is_binary, check_matplotlib_support


@pytest.mark.parametrize("values", [[0, 1, 1], [1., 0.], [True, False]])
def test_check_is_binary_accepts_both_labels(values):
    check_is_binary(values)


@pytest.mark.parametrize("values", [[0, 0], [1, 1], [-1, 1], [0, 1, 2], []])
def test_check_is_binary_rejects_missing_or_invalid_labels(values):
    with pytest.raises(ValueError, match="Input array is not binary"):
        check_is_binary(values)


def test_missing_matplotlib_names_caller_and_install_command(monkeypatch):
    monkeypatch.setitem(sys.modules, "matplotlib", None)
    with pytest.raises(
        ImportError,
        match=r"UpliftCurveDisplay.plot requires matplotlib.*pip install matplotlib"
    ):
        check_matplotlib_support("UpliftCurveDisplay.plot")
