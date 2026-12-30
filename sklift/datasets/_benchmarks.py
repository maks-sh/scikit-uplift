import json
from numbers import Integral
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
from sklearn.utils import Bunch

from .datasets import _DATASET_RELEASES, _get_data


_MICHIGAN_ROWS = 344_084
_DIRECTORY = Path(__file__).parent
_CHECKSUMS = json.loads((_DIRECTORY / "release_checksums.json").read_text(encoding="utf-8"))


def _asset(tag, filename, data_home, dest_subdir, download_if_missing):
    return _get_data(data_home, f"{_DATASET_RELEASES}/{tag}/{filename}", dest_subdir, filename,
                     download_if_missing, desc=filename, sha256=_CHECKSUMS[filename])


def _result(name, data, target, treatment, return_X_y_t):
    if return_X_y_t:
        return data, target, treatment
    description = (_DIRECTORY / "descr" / f"{name}.rst").read_text(encoding="utf-8")
    return Bunch(data=data, target=target, treatment=treatment, DESCR=description,
                 feature_names=data.columns.tolist(), treatment_name=treatment.name,
                 target_name=(target.columns.tolist()
                              if isinstance(target, pd.DataFrame) else target.name))


def fetch_lazada(split="train", data_home=None, dest_subdir=None, download_if_missing=True,
                 return_X_y_t=False):
    """Load one original Lazada voucher experiment split (83 features).

    Args:
        split (str): ``'train'`` for the targeted production sample
            or ``'test'`` for the randomized sample.
        data_home (str): Cache directory. Defaults to the scikit-uplift data directory.
        dest_subdir (str): Optional cache subdirectory.
        download_if_missing (bool): Download the original ZIP on a cache miss.
        return_X_y_t (bool): Return a tuple (features, response, voucher assignment).

    Returns:
        Bunch or tuple: Features, binary response and binary treatment.
        Both splits share a single cached archive.
    """
    if split not in ("train", "test"):
        raise ValueError("split must be 'train' or 'test'")
    path = _asset("lazada-v1", "lzd_data_public.zip", data_home, dest_subdir, download_if_missing)
    with ZipFile(path) as archive, archive.open(f"lzd_data_public/full_{split}set.csv") as stream:
        data = pd.read_csv(stream, usecols=lambda name: name != "data_id")
    target = data.pop("label")
    treatment = data.pop("is_treat")
    return _result("lazada", data, target, treatment, return_X_y_t)


def fetch_michigan(data_home=None, dest_subdir=None, download_if_missing=True, return_X_y_t=False):
    """Load the Michigan 2006 household-randomized experiment.

    Each row describes one registered voter. Keep households and geographic
    blocks intact when splitting the data. Use the default Bunch to get both
    grouping keys. The full source file is cached locally.

    Args:
        data_home (str): Cache directory. Defaults to the scikit-uplift data directory.
        dest_subdir (str): Optional cache subdirectory.
        download_if_missing (bool): Download the compressed TAB
            from the Michigan v1 mirror on a cache miss.
        return_X_y_t (bool): Return only (features, turnout, assignment), without group keys.

    Returns:
        Bunch or tuple: Seven baseline features (344084, 7), binary ``voted``
        and ``treatment`` (0 for control, 1 to 4 for mailings), each of length
        344084. The Bunch also contains aligned ``hh_id`` (text) and ``cluster``
        Series for household and geographic block membership.

    Raises:
        OSError: The file is missing and downloading is disabled.
        ValueError: The checksum or the data do not match the expected release.
    """
    path = _asset(
        "michigan-v1", "michigan-42238.tab.gz", data_home, dest_subdir, download_if_missing
    )
    features = ["g2000", "g2002", "g2004", "p2000", "p2002", "p2004", "hh_size"]
    # Two household identifiers are fractional. Integer conversion would merge households.
    frame = pd.read_csv(path, sep="\t", dtype={"hh_id": str},
                        usecols=[*features, "treatment", "voted", "hh_id", "cluster"])
    if (len(frame) != _MICHIGAN_ROWS or frame.isna().any().any()
            or not frame["voted"].isin([0, 1]).all()
            or not frame["treatment"].isin(range(5)).all()):
        raise ValueError(
            "Unexpected rows, missing values or invalid labels in Michigan file 42238"
        )
    result = _result("michigan", frame[features], frame["voted"], frame["treatment"], return_X_y_t)
    if not return_X_y_t:
        result.hh_id = frame["hh_id"]
        result.cluster = frame["cluster"]
    return result


def fetch_orange(data_home=None, dest_subdir=None, download_if_missing=True, return_X_y_t=False):
    """Load the Orange Belgium churn experiment among high-risk customers.

    Args:
        data_home (str): Cache directory. Defaults to the scikit-uplift data directory.
        dest_subdir (str): Optional cache subdirectory.
        download_if_missing (bool): Download the dataset on a cache miss.
        return_X_y_t (bool): Return a tuple (features, churn, call assignment).

    Returns:
        Bunch or tuple: The 178 anonymized features, two-month churn indicator
        and assignment to a retention call. Data terms are CC BY-NC-ND.
    """
    path = _asset(
        "orange-v1", "churn_uplift_anonymized.csv.gz", data_home, dest_subdir, download_if_missing
    )
    data = pd.read_csv(path)
    target = data.pop("y")
    treatment = data.pop("t")
    return _result("orange", data, target, treatment, return_X_y_t)


def fetch_gym(experiment=1, data_home=None, dest_subdir=None, download_if_missing=True,
              return_X_y_t=False):
    """Load one gym incentive experiment with its original treatment arms.

    Args:
        experiment (int): Select the authors' first (1) or second (2) experiment.
        data_home (str): Cache directory. Defaults to the scikit-uplift data directory.
        dest_subdir (str): Optional cache subdirectory.
        download_if_missing (bool): Download the dataset on a cache miss.
        return_X_y_t (bool): Return a tuple (baseline features, visits, assigned arm).

    Returns:
        Bunch or tuple: Age and pre-experiment attendance, total visits during the
        experiment and the original categorical group labels. License is CC BY 4.0.
    """
    if (isinstance(experiment, bool) or not isinstance(experiment, Integral)
            or experiment not in (1, 2)):
        raise ValueError("experiment must be 1 or 2")
    path = _asset(
        "gym-v1", "fitness_clean_deid.csv.gz", data_home, dest_subdir, download_if_missing
    )
    features = ["age", "previsits", "prewk1", "prewk2", "prewk3"]
    flag = f"exp{experiment}"
    data = pd.read_csv(path, usecols=[*features, flag, "group_str", "total_visits_exp"])
    data = data.loc[data[flag] == 1]
    return _result(
        "gym", data[features], data["total_visits_exp"], data["group_str"], return_X_y_t
    )


def fetch_criteo_uvet(split="train", target_col="all", part=None, data_home=None, dest_subdir=None,
                      download_if_missing=True, return_X_y_t=False):
    """Load Criteo's randomized bid-multiplier experiment, by split or by part.

    Args:
        split (str): One of ``'train'``, ``'validation'`` or ``'test'``.
        target_col (str): ``'value'``, ``'spend'`` or ``'all'`` for both outcomes.
        part (int): One-based file number within the split. The default loads the
            entire split into memory. A part contains at most five million rows.
        data_home (str): Cache directory. Defaults to the scikit-uplift data directory.
        dest_subdir (str): Optional cache subdirectory.
        download_if_missing (bool): Download only the files selected on a cache miss.
        return_X_y_t (bool): Return a tuple (features, outcomes, bid multiplier).

    Returns:
        Bunch or tuple: Five covariates, selected continuous outcomes and the
        assigned multiplier. Data terms are CC BY-NC-SA 4.0.
    """
    if split not in ("train", "validation", "test"):
        raise ValueError("split must be 'train', 'validation' or 'test'")
    if target_col not in ("all", "value", "spend"):
        raise ValueError("target_col must be 'all', 'value' or 'spend'")
    filenames = sorted(name for name in _CHECKSUMS if name.startswith(f"uvet-{split}-"))
    if part is not None:
        if (isinstance(part, bool) or not isinstance(part, Integral)
                or not 1 <= part <= len(filenames)):
            raise ValueError(f"part must be an integer from 1 to {len(filenames)} for {split}")
        filenames = [filenames[part - 1]]
    features = ["f0", "f1", "f2", "f3", "f4"]
    outcomes = ["value", "spend"] if target_col == "all" else [target_col]
    columns = [*features, *outcomes, "policy"]
    frames = [
        pd.read_csv(
            _asset("criteo-uvet-v1", filename, data_home, dest_subdir, download_if_missing),
            usecols=columns
        )
        for filename in filenames
    ]
    data = frames[0] if len(frames) == 1 else pd.concat(frames, ignore_index=True)
    del frames
    target = data[outcomes] if target_col == "all" else data[target_col]
    return _result("criteo_uvet", data[features], target, data["policy"], return_X_y_t)
