# Notebook tutorials

Edit the source `.ipynb` in this directory. Each published tutorial has a
[wrapper](../docs/tutorials/) whose `.nblink` points to that source. To publish a new tutorial
with the docs, add the wrapper to the [Sphinx catalog](../docs/tutorials.rst) and update the
[notebook index](Readme.rst). Preserve existing page slugs and section anchors.

- Use the setup cell of a comparable notebook as a template. Run changed calculations with
  their inputs in a fresh kernel and save the outputs readers need. The Sphinx build renders
  saved outputs with `nbsphinx_execute = "never"`.
- Check the nearby User Guide explanation when a result or recommendation changes. For an
  existing translated pair, check the corresponding passage and the links in both directions.
- Run the [documentation checks](../docs/AGENTS.md). Open the built page from the catalog and
  inspect changed figures, captions and links. Check that the downloadable notebook matches
  the source and that Open in Colab targets the tested revision.
