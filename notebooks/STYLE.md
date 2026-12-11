# Notebook editing

Keep existing notebook paths, `.nblink` destinations and heading anchors.
Use one H1, a concrete question, notebook navigation and `%pip` before imports.
Preserve the language and the example's seeds, splits and model parameters.

## EDA

Identify the observation unit, assignment, outcome and time window. Check quality
and group denominators before comparing outcomes. Select baseline distributions
that affect the interpretation. Each table or chart must answer a dataset-specific
question. End with the observed result, its population/sample and limitations.

## Tutorial

Walk through preparation, holdout, fitting and evaluation using descriptive H2
headings. Explain the choices needed for this example. End with how to read the
result and when it may not transfer. Link to specific User Guide sections where
needed instead of copying their derivations.

## Saved figures and HTML

Use meaningful Markdown alt text and `metadata.filename` / `metadata.alt` for saved
figures. Preserve published figure filenames and unchanged output data. Say when
results are unexecuted or cover only a sample. The existing Sphinx alt hook must
render the descriptions in HTML, including SVG representations.

`.nblink` files define the source/page mapping; the existing language configuration
defines reciprocal pages. `docs/notebook_descriptions.json` stores only descriptions.
Run both HTML checkers after a warning-free Sphinx build.
