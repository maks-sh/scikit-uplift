Papers in Practice
******************

**Read a paper. Test one finding. Publish your notebook.**

Which uplift modeling paper made you want to try the experiment yourself? Test a finding in
Python with scikit-uplift. You’ll get feedback on your experiment. **Accepted notebooks
appear in the official documentation with your name on them.**

.. container:: pip-flow

   Choose a paper

   Run an experiment

   Compare results

   Publish your work

.. container:: pip-actions

   `Find an experiment <https://github.com/maks-sh/scikit-uplift/issues?q=is%3Aissue%20is%3Aopen%20label%3Apapers-in-practice>`__ `Suggest a paper
   <https://github.com/maks-sh/scikit-uplift/issues/new?title=Papers%20in%20Practice%3A%20&body=Paper%20URL%3A%20%0A%0AFinding%20to%20test%3A%20%0A%0AExperiment%20plan%3A%20>`__

Why contribute?
===============

.. container:: pip-benefits

   .. container:: pip-benefit

      **Learn by testing an idea**

      Change the size of the control group. Can you explain why one learner’s error changes
      more than another’s?

   .. container:: pip-benefit

      **Build a portfolio**

      Share a link that shows how you designed a fair comparison, wrote the code and
      interpreted the evidence.

   .. container:: pip-benefit

      **Get an independent review**

      Discuss your assumptions and choices with reviewers before other readers run your
      notebook.

   .. container:: pip-benefit

      **Help others choose a method**

      Show readers when a published finding holds and where it breaks down. They can rerun
      your experiment with their own assumptions.

.. _what-would-you-compare:
.. _practice-experiments:

Pick an experiment
==================

You can start with basic Python and one research question. Check the discussion on GitHub
and leave a comment with your plan so others can coordinate with you.

Have a different question? Browse the :doc:`User Guide references <user_guide/references>`
or suggest a paper you’ve read.

What if the results differ?
===========================

**Negative results are welcome.** Report the gap and how much your estimates vary across
runs. If you change the data or the model, show that comparison separately. A reader should
be able to tell which result comes from the original setup and which comes from your
extension.

Contribute a notebook
=====================

#. **Choose a paper.** Cite the paper and explain which finding you want to test. One result
   is enough. Credit any data and code you use.

#. **Run the experiment.** Write an English notebook. Record package versions, random seeds
   and data splits.

#. **Compare the results.** Put your findings next to the published ones in a chart or
   table. Explain what you learned.

#. **Submit your notebook.** Restart the kernel, run all cells in order and save the
   outputs. Open a pull request against ``dev``. Maintainers handle documentation and
   translation.

`Read the notebook submission guide
<https://github.com/maks-sh/scikit-uplift/tree/dev/notebooks/papers_in_practice>`__
