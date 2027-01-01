# User Guide illustration sources

Run from the repository root with Python 3. Both commands update the checked-in SVG files in place.

- `python tools/guide/learner_diagrams.py` renders the five model summaries in English and Simplified Chinese.
- `python tools/guide/sync_envelopes.py` applies the shared definitions in `envelopes.svg` to the guide illustrations.

The editable figures live in `docs/_static/images/user_guide/`. Chinese variants use the suffix `.zh_CN.svg`. Review the diff and build both languages after edits.

`customers.csv` preserves the example customer assignments, outcomes and model scores from the illustrated draft.
