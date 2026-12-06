import gzip
import hashlib
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
import pytest

from sklift.datasets import fetch_criteo_uvet, fetch_gym, fetch_lazada, fetch_orange
from sklift.datasets import _benchmarks


def cache_file(cache, name, csv, monkeypatch):
    path = cache / name
    path.write_bytes(gzip.compress(csv.encode(), mtime=0))
    monkeypatch.setitem(_benchmarks._CHECKSUMS, name, hashlib.sha256(path.read_bytes()).hexdigest())
    return path


def test_lazada_uses_original_split_and_excludes_id(tmp_path, monkeypatch):
    path = tmp_path / "lzd_data_public.zip"
    with ZipFile(path, "w") as archive:
        for split, label in [("train", 0), ("test", 1)]:
            archive.writestr(f"lzd_data_public/full_{split}set.csv",
                             f"data_id,label,is_treat,f0\n{split}_0,{label},1,0.5\n")
    monkeypatch.setitem(_benchmarks._CHECKSUMS, path.name, hashlib.sha256(path.read_bytes()).hexdigest())
    for split, label in [("train", 0), ("test", 1)]:
        bunch = fetch_lazada(split, data_home=tmp_path, download_if_missing=False)
        assert bunch.feature_names == ["f0"]
        assert bunch.target.tolist() == [label]
        assert bunch.treatment.tolist() == [1]


def test_orange_verified_download_and_offline_tuple(tmp_path, monkeypatch):
    name = "churn_uplift_anonymized.csv.gz"
    contents = gzip.compress(b'PC1,FACTOR1,y,t\n0.1,A,0,1\n', mtime=0)
    monkeypatch.setitem(_benchmarks._CHECKSUMS, name, hashlib.sha256(contents).hexdigest())

    def download(url, dest_path, *args):
        assert url == f"https://github.com/maks-sh/scikit-uplift-data/releases/download/orange-v1/{name}"
        Path(dest_path).write_bytes(contents)

    from sklift.datasets import datasets
    monkeypatch.setattr(datasets, "_download", download)
    bunch = fetch_orange(data_home=tmp_path, dest_subdir="cache")
    assert bunch.feature_names == ["PC1", "FACTOR1"]
    assert (bunch.target_name, bunch.treatment_name) == ("y", "t")
    X, y, t = fetch_orange(data_home=tmp_path / "cache", download_if_missing=False, return_X_y_t=True)
    pd.testing.assert_frame_equal(X, bunch.data)
    assert (y.iloc[0], t.iloc[0]) == (0, 1)


def test_failed_checksum_does_not_cache_partial_file(tmp_path, monkeypatch):
    from sklift.datasets import datasets
    monkeypatch.setattr(datasets, "_download", lambda url, path, *args: Path(path).write_bytes(b"partial"))
    with pytest.raises(ValueError, match="SHA-256"):
        fetch_orange(data_home=tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_gym_selects_experiment_and_baseline_features(tmp_path, monkeypatch):
    cache_file(tmp_path, "fitness_clean_deid.csv.gz",
               "exp1,exp2,age,previsits,prewk1,prewk2,prewk3,group_str,total_visits_exp,winners\n"
               "1,0,21,1,2,1,0,red,3,1\n0,1,20,0,0,0,0,grey,4,0\n", monkeypatch)
    for experiment, arm, visits in [(1, "red", 3), (2, "grey", 4)]:
        result = fetch_gym(experiment, data_home=tmp_path, download_if_missing=False)
        assert result.treatment.tolist() == [arm]
        assert result.target.tolist() == [visits]
        assert result.feature_names == ["age", "previsits", "prewk1", "prewk2", "prewk3"]


def test_uvet_parts_split_and_outcome_selection(tmp_path, monkeypatch):
    monkeypatch.setattr(_benchmarks, "_CHECKSUMS", {})
    for split, values in [("train", [10, 20]), ("validation", [30]), ("test", [40])]:
        for number, value in enumerate(values, 1):
            extra = "" if split == "test" else ",is_val"
            flag = "" if split == "test" else f",{int(split == 'validation')}"
            cache_file(tmp_path, f"uvet-{split}-{number:02}.csv.gz",
                       f",f3,f0,f1,f4,f2,policy,spend,value{extra}\n"
                       f"55,3,0,1,4,2,1.2,5,{value}{flag}\n", monkeypatch)
        bunch = fetch_criteo_uvet(split, data_home=tmp_path, download_if_missing=False)
        assert bunch.feature_names == ["f0", "f1", "f2", "f3", "f4"]
        assert bunch.target_name == ["value", "spend"]
        assert bunch.target["value"].tolist() == values
        assert bunch.treatment.tolist() == [1.2] * len(values)
    X, y, t = fetch_criteo_uvet("train", "spend", part=2, data_home=tmp_path, return_X_y_t=True)
    assert (X.shape, y.name, t.name) == ((1, 5), "spend", "policy")


@pytest.mark.parametrize("fetch, kwargs", [
    (fetch_lazada, {"split": "both"}),
    (fetch_gym, {"experiment": 3}),
    (fetch_gym, {"experiment": 1.0}),
    (fetch_criteo_uvet, {"split": "both"}),
    (fetch_criteo_uvet, {"target_col": "policy"}),
    (fetch_criteo_uvet, {"split": "test", "part": 0}),
])
def test_invalid_selections_fail_before_download(tmp_path, fetch, kwargs):
    with pytest.raises(ValueError):
        fetch(data_home=tmp_path, download_if_missing=False, **kwargs)
