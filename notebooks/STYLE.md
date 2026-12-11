# Notebook editing

Use the existing `.nblink` page as the published destination. Keep notebook paths,
page names and existing heading anchors stable. A language pair shares the example
and its assumptions; translate the explanation rather than copying English prose.

## EDA

Start with one H1 and the question the dataset can answer. Link to Colab, nbviewer
and the notebook on GitHub. Install its packages with `%pip` before imports.

Load only the data needed for the question and name the observation unit,
assignment, outcome and time window. Check missingness and denominators before
comparing groups. Select baseline distributions that affect the interpretation;
a table or chart must answer a dataset-specific question. Distinguish randomized
contrasts, observational comparisons and ranking evaluation. End with the observed
result, the population or sample it covers, and its limitations. Link to the dataset
and model guides for the schema, general methods and derivations.

## Tutorial

Start with one H1, the task and the result the reader will produce. Use the same
notebook navigation and current-kernel setup as EDA. Walk through preparation,
holdout, fitting and evaluation with descriptive H2 headings. Explain the choices
needed to run this example. End with how to read its result and when it may not
transfer. Link to User Guide for reusable theory instead of copying a derivation.

## Images and saved results

Describe Markdown images in their alt text. For saved figure outputs, use the
existing `metadata.filename` and `metadata.alt` convention. State axes, units and
compared groups; include a conclusion only when it is supported by the figure.
The Sphinx `set_notebook_image_alt` hook copies this description to HTML. Keep
image descriptions when updating a saved figure. Decorative images use an empty
alt deliberately; a missing description is not a decorative-image decision.

Preserve unchanged saved outputs. New diagnostics can be saved after execution on
the stated data. A sample run is evidence for that sample, not a full-data result;
leave unexecuted cells unexecuted and identify them next to the cell.

`docs/notebook_catalog.json` maps all sources to page names, languages and unique
page descriptions. Validate the generated HTML, not only the notebook metadata.
