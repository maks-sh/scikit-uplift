# Papers in Practice

Can you reproduce a result from a paper with scikit-uplift? Pick one finding
that caught your eye and write an English Jupyter notebook that lets others
run your experiment and compare the results.

## What to include

1. **The question.** Cite the paper by title and authors, link to it, and
   identify the figure, table or claim you want to reproduce. Credit the
   original code if you use it.
2. **The experiment.** Implement the analysis independently with scikit-uplift.
   Cite the data source and show how to load or generate the data. Record
   package versions, fix random seeds and explain how you split the data
   and measured the result.
3. **The comparison.** Show your result alongside the published one in a
   chart or table. Explain what you found and what might account for any
   differences. **Negative results are welcome.**

## Submit your notebook

Save it as `notebooks/papers_in_practice/<name>.ipynb`. Restart the kernel,
run all cells in order and save the outputs. Follow the
[contribution guide](../../.github/CONTRIBUTING.md) to open a pull request
against `dev`.

A Simplified Chinese translation is optional. Maintainers will handle any
needed translation and add accepted notebooks to the documentation site.

Was part of the scikit-uplift API awkward or unclear?
[Open a separate issue](https://github.com/maks-sh/scikit-uplift/issues/new/choose)
with a short example and what you expected to happen.
