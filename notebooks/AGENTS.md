# Notebook tutorials

Edit the source `.ipynb` in this directory. Each published tutorial has a
[wrapper](../docs/tutorials/) whose `.nblink` points to that source. To publish a new tutorial
with the docs, add the wrapper to the [Sphinx catalog](../docs/tutorials.rst) and update the
[notebook index](Readme.rst). Preserve existing page slugs and section anchors.

## Choose the package for the example

- **Before release**, give readers a setup that installs the candidate containing the new API.
  Build the wheel from the revision under test with `python -m build --wheel`. In a fresh kernel
  outside the checkout, install that exact wheel by path with `%pip` before importing `sklift`.
  In Colab, upload the wheel first. Keep any other notebook dependencies in the setup cell.
- **For a published example**, set the package's lower bound to the first release containing
  all the APIs used. The [Gym EDA](EDA_Gym_dataset.ipynb) uses `%pip install "scikit-uplift>=0.7.0"`
  because `fetch_gym` first shipped in that release.
- When checking an existing published setup against a candidate that satisfies its lower bound,
  start the kernel with `PIP_CONSTRAINT` pointing to a file containing
  `scikit-uplift @ <absolute file URI of the candidate wheel>`. This keeps the setup cell runnable
  unchanged. After setup, check the installed distribution's `direct_url.json` against the wheel's
  SHA-256 and confirm `sklift` imports from the kernel's environment.

## Verify the tutorial

- Run the notebook from the first cell through the last in a fresh kernel and save the outputs
  readers need. Sphinx renders saved outputs with `nbsphinx_execute = "never"`.
- Check the nearby User Guide explanation when a result or recommendation changes. For an
  existing translated pair, check the corresponding passage and the links in both directions.
- Run the [documentation checks](../docs/AGENTS.md). Open the built page from the catalog and
  inspect changed figures, captions and links. Check that the downloadable notebook matches
  the source and that Open in Colab targets the tested revision.
