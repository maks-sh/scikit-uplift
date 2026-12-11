# Documentation

Choose the page by the reader's question.

- **How do I call it?** Add or update the page under [api](api/) for the public symbol. Use
  the existing autodoc directive and include new pages in the corresponding index's toctree.
- **When should I use it?** Update the relevant [User Guide](user_guide/index.rst) chapter for a
  new capability or change in interpretation. Give a concrete use case, assumptions, a small
  example and an explanation of the result. Link to the API. The [metrics guide](user_guide/metrics/index.rst)
  shows how to connect a user's decision to the right metric.
- **How do I use it end to end?** Link to a worked [tutorial](tutorials.rst). For changes to a
  notebook or its rendered page, also read the [notebook guide](../notebooks/AGENTS.md).

Preserve published page paths, section anchors and download links when editing the navigation.
For release changes, describe the user-visible effect in [the changelog](changelog.md).
Keep repository instructions out of Sphinx's published pages and search index.

## Check the built site

With Pandoc on PATH, run these commands from the repository root. Use the same build revision
and canonical URL for Sphinx and the tutorial checker, as in [CI](../.github/workflows/ci-test.yml).

```sh
python -m pip install . -r docs/requirements.txt
export READTHEDOCS_GIT_COMMIT_HASH="$(git rev-parse HEAD)"
export READTHEDOCS_CANONICAL_URL="https://docs.example.org/en/test-version/"
html_dir="$(mktemp -d)"
python -m sphinx -W -b html docs "$html_dir"
python docs/tests/check_tutorial_links.py "$html_dir" "$READTHEDOCS_GIT_COMMIT_HASH"
```

Open the affected HTML and follow the links a reader would use from the guide or tutorial catalog.
