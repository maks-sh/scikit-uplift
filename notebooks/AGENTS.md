# Notebook tutorials

Edit the source `.ipynb` in this directory. Each published tutorial has a
[wrapper](../docs/tutorials/) whose `.nblink` points to that source. For a new tutorial,
add the wrapper to the [Sphinx catalog](../docs/tutorials.rst) and update the
[notebook index](Readme.rst). Preserve existing source paths, page slugs, section
anchors and figure URLs. Keep an alias when renaming a published heading.

## Structure and writing

Use one H1 that identifies the dataset or task. Open with the question the example
answers and what the reader will do. Put Colab and GitHub links near the
start, followed by setup before imports. For translated pairs, preserve each
language and link both ways.

Use descriptive H2 headings for the steps. Keep an example independently runnable,
with setup, data preparation, analysis or fitting, evaluation and a short conclusion.
Choose the content for the dataset and question. Add a table or chart when it answers
a specific question, and explain the observed result beside it.

When editing an existing notebook, start from its author's text. Preserve the voice,
examples, humor, illustrations and progression of ideas. Correct errors and stale numbers
in the affected passage. Keep maintenance tasks such as setup, result refreshes, SEO,
accessibility and navigation focused on those changes; reserve broad narrative rewrites
for an explicit editorial request. Apply a shared structure without imposing shared prose.

Keep explanations where the reader needs them to understand the next code cell or result.
Remove accidental repetition within a notebook, but retain useful intuition, worked examples
and derivations even when the User Guide covers the topic. Link the guide for further detail;
do not replace the notebook's explanation with a link alone.

Review the Markdown diff separately from code and outputs. For each deleted example,
illustration or explanation, identify the concrete error, obsolete content or accidental
repetition being removed. Read the changed passage with its surrounding cells to check
that the original reasoning and tone still work.

Keep existing JSON formatting. Review the diff for unrelated metadata changes,
base64 image replacements and stale execution output.

## Exploratory data analysis

Explain the observation unit, treatment assignment and outcome. Include the measurement
window when the source documents it. Check dataset size, missing values, customer keys, treatment/control denominators
and baseline feature balance before modeling. Show distributions that affect the
interpretation, then an informative group comparison or model baseline.

Adapt the analysis to the study. Retain separate arms where they have different
interventions, account for repeated participants or visits, and label value/spend
units. Estimate treatment effects only where assignment and feature timing support
the interpretation. State the denominator for percentages and the assumptions behind
intervals. Check leakage from features measured after assignment.

End with the dataset-specific findings and limits. State when a sample, part or
subset was used, including its size and how it was selected. Choose subgroup rules
and model settings on training/validation data before checking the final holdout.

## Modeling tutorials

Explain the inputs, treatment encoding, split, fit call and metric used for the
decision. Demonstrate familiar scikit-learn pipelines, scorers and parameter search
where relevant. Explain how treatment labels remain aligned with the rows.

Preserve seeds, splits and model parameters when editing presentation. If a rerun
changes a result, compare the data, preprocessing, metric strategy, dependencies and
hardware before updating the saved outputs. Update adjacent prose, tables, plots,
captions and the translated example together. A model-selection example should
refit the winner of its current comparison.

## Setup and package verification

Keep the reader's setup cell in the tracked notebook. Upgrade scikit-uplift
with `%pip install --upgrade scikit-uplift`, then install the other dependencies in a
separate `%pip install` command. Keep scikit-uplift unconstrained so pip selects the
current published release even when an older version is already installed. Mention an API's required release
in the explanation when it matters. Constrain other dependencies only when a reproduced
compatibility or reproducibility requirement justifies it.

Before release, build a wheel from the candidate SHA. Create a new virtual environment
with `python -m venv`, install ipykernel there, and select that environment's Python for
the kernel. Confirm with `python -m pip show scikit-uplift` that the package is absent
before running setup. Run the notebook outside the checkout.

- For a wheel selectable by the tracked setup command, set `PIP_CONSTRAINT` before
  starting the kernel. Point it at a file containing
  `scikit-uplift @ <absolute file URI of the candidate wheel>` and run setup unchanged.
- If pip cannot select the development wheel through that command, use a disposable
  notebook copy. Replace only the scikit-uplift requirement in setup with the wheel
  path. In Colab, upload the wheel to the test session. Keep the other dependencies
  and cells intact, and save only reader-facing results back to the tracked source.

Compute the wheel's SHA-256 with `python -m pip hash`. After setup, inspect
`distribution("scikit-uplift").read_text("direct_url.json")` from `importlib.metadata`.
Confirm `archive_info.hashes.sha256` matches the candidate digest and `sklift.__file__`
points inside the kernel's environment. Discard setup output containing machine paths.
See [wheel verification](../.github/guides/verify-wheel.md) for distribution checks.

## Data, outputs and accessibility

Use the public dataset loader and verified cache where available. Record which release,
checksum and subset were executed in the review evidence. If a large-data check uses
chunked aggregation, verify its equivalence and state which original cells were run.

Run from first cell to last in a fresh kernel. Save useful results, and keep the text's
numbers consistent with them. Record versions and hardware when they affect a result.
Distinguish a skipped install cell from an executed installation in the review summary.
Sphinx renders saved outputs with `nbsphinx_execute = "never"`.

Give static images meaningful alt text. For saved plot outputs, set `metadata.filename`
and `metadata.alt` so the existing `docs/conf.py` hook renders them in HTML. Describe the
variables, axes and groups, adding the main finding when it helps. Check actual rendered
alt attributes. Remove obsolete download-progress widgets. Retained interactive widgets
must have valid state metadata and export successfully.

## Check the built tutorial

Read the [documentation guide](../docs/AGENTS.md) and run its Sphinx and link checks
using the tested commit and canonical URL. Then run the notebook accessibility checker
with the same HTML directory and revision.

```sh
python docs/tests/check_notebook_accessibility.py "$html_dir" "$READTHEDOCS_GIT_COMMIT_HASH"
```

If a baseline HTML build is available, pass its directory as the third argument to
check preservation of published image URLs and section anchors. Open the affected page
from the catalog, inspect figures and captions, and follow internal and translation
links. Check unique title/description, one H1, language and canonical/hreflang metadata.

The `.nblink` files define source/page mappings, existing Sphinx configuration defines
language pairs, and `docs/notebook_descriptions.json` stores descriptions. Use those
sources when checking coverage.

Compare the downloadable notebook with its blob at the tested SHA, as described in
the documentation guide. Check Colab against that revision when it is available
on GitHub. For local-only commits, report those live checks as pending. List unexecuted
cells, sample-only coverage and other verification gaps in the review summary.
