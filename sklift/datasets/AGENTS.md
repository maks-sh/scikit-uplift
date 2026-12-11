# Dataset loaders

Use [fetch_gym](_benchmarks.py) as an example of a loader with versioned files,
a bundled description and tests that can simulate a cache hit. Record the data source, the
experiment, treatment and outcome definitions, and the source's stated terms of use in `descr/`.

- For a new release asset, use the project's versioned GitHub release URL and record its digest
  in `release_checksums.json`. Verify the downloaded bytes before parsing. Keep retired S3 URLs
  out of download paths and tests.
- Preserve the public loader options, including the cache directory, `download_if_missing=False`
  and the `return_X_y_t` tuple where supported. Check feature columns, row alignment, and the
  meaning of treatment and target for the chosen split or experiment.
- Exercise the exported loader with a tiny temporary fixture. Cover a valid cache hit, an offline
  cache miss and corrupt data when changing the download path. See the
  [benchmark tests](../tests/test_benchmark_datasets.py) and [loader tests](../tests/test_datasets.py).
- Use real downloads only under an explicit network policy. The [weekly workflow](../../.github/workflows/weekly-pypi.yml)
  permits dataset requests to `github.com` and `release-assets.githubusercontent.com`, including redirects.

Connect the [API page](../../docs/api/datasets/fetch_gym.rst) to the bundled description and
add the loader to the [API index](../../docs/api/datasets/index.rst). Update the
[User Guide comparison](../../docs/user_guide/datasets/index.rst) with the decision the dataset
supports and link its API page and rendered EDA tutorial from that entry. Check that descriptions
and checksums are readable from the installed wheel.

For the EDA, load the dataset through its public import, identify the treatment arms and outcome,
and compare group sizes and observed outcomes. Explain what the experiment lets the reader infer
and one limitation that matters for this dataset. The [Gym EDA](../../notebooks/EDA_Gym_dataset.ipynb)
shows how to do this for attendance counts.
