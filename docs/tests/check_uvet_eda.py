"""Exercise the bounded UVET aggregation without downloading real auction files.

This fixture validates calculations only; it does not reproduce the published
validation/test part-5 result. Run with pandas, matplotlib and scikit-learn.
"""
import contextlib
import io
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.utils import Bunch


def check():
    notebook = Path(__file__).resolve().parents[2] / "notebooks/EDA_Criteo_UVET_dataset.ipynb"
    cells = json.loads(notebook.read_text())["cells"]
    source = next("".join(c["source"]) for c in cells if "def arm_totals" in "".join(c["source"]))
    calls = []
    policies = np.repeat([0.8, 0.9, 1.0, 1.1, 1.2], 3)
    frame = Bunch(
        data=pd.DataFrame({f"f{i}": np.arange(15) for i in range(5)}),
        treatment=pd.Series(policies, name="policy"),
        target=pd.DataFrame({"value": policies ** 2, "spend": policies}),
    )

    def load(split, part, data_home):
        assert part == 5 and data_home == "data"
        calls.append(split)
        return frame

    namespace = {"pd": pd, "fetch_criteo_uvet": load}
    with contextlib.redirect_stdout(io.StringIO()) as log:
        exec(source, namespace)
        actual = namespace["arm_totals"]("test")
    assert calls == ["validation", "test"]
    assert actual.won_impressions.sum() == 15
    np.testing.assert_allclose(actual.impression_share_pct, 20)
    np.testing.assert_allclose(actual.value_pct, 100 * actual.index.to_numpy() ** 2)
    np.testing.assert_allclose(actual.spend_pct, 100 * actual.index.to_numpy())
    assert actual.loc[1.0, "value_pct"] == actual.loc[1.0, "spend_pct"] == 100
    choices = {budget: actual.loc[actual.spend_pct <= budget].value_pct.idxmax() for budget in [100, 115]}
    assert choices == {100: 1.0, 115: 1.1}, choices
    assert "Missing feature cells: 0" in log.getvalue()
    assert "Missing outcome cells: 0" in log.getvalue()
    print("PASS: 15-row fixture, five multipliers, sums, denominators and budget choices; no real part loaded")


if __name__ == "__main__":
    check()
