# Notebook tutorials

Edit the source `.ipynb` in this directory. Each published tutorial has a
[wrapper](../docs/tutorials/) whose `.nblink` points to that source. To publish a new tutorial
with the docs, add the wrapper to the [Sphinx catalog](../docs/tutorials.rst) and update the
[notebook index](Readme.rst). Preserve existing page slugs and section anchors.

## Choose the package for the example

Keep the reader's setup cell in the tracked notebook. Set the minimum `scikit-uplift` version
to the first published or planned release containing every API the example uses. Include the other
notebook dependencies. The [Gym EDA](EDA_Gym_dataset.ipynb) uses `scikit-uplift>=0.7.0` for `fetch_gym`.

Before release, build a wheel from the candidate SHA. Create a new virtual environment with
`python -m venv`, install `ipykernel` there, and select that environment's Python for the kernel.
Use its Python to run `python -m pip show scikit-uplift` and confirm the package is absent before
running the setup cell. Run the notebook from a working directory outside the checkout.
Choose the setup according to the wheel's version.

- If it satisfies the notebook's lower bound, set `PIP_CONSTRAINT` before starting the kernel.
  Point it at a file containing `scikit-uplift @ <absolute file URI of the candidate wheel>`.
  Run the tracked setup cell unchanged.
- If a development wheel is below the planned minimum, run a disposable copy of the notebook.
  In that copy's setup cell replace only the scikit-uplift requirement with the exact wheel path.
  Keep the remaining dependencies and cells intact. In Colab, upload the wheel to the test session.
  Save only reader-facing results back to the source. Keep its published install command intact
  and discard any setup output containing local paths.

Compute the wheel's SHA-256 with `python -m pip hash /path/to/candidate.whl`. After setup,
read the installed metadata with `distribution("scikit-uplift").read_text("direct_url.json")`,
using `distribution` from `importlib.metadata`. Confirm that `archive_info.hashes.sha256` matches
the candidate's digest and that `sklift.__file__` points to the kernel's environment.

## Verify the tutorial

- Run the notebook from the first cell through the last in a fresh kernel and save the outputs
  readers need. Sphinx renders saved outputs with `nbsphinx_execute = "never"`.
- Check the nearby User Guide explanation when a result or recommendation changes. For an
  existing translated pair, check the corresponding passage and the links in both directions.
- Run the [documentation checks](../docs/AGENTS.md). Open the built page from the catalog and
  inspect changed figures, captions and links. Check that the downloadable notebook matches
  the source and that Open in Colab targets the tested revision.
