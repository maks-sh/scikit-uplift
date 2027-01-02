Papers in Practice
******************

.. _why-contribute:

**Which uplift modeling paper would you like to put to the test?** Pick one finding and try to
reproduce it in a Python notebook with scikit-uplift.

You’ll get feedback on your experiment. If your notebook is accepted, we’ll publish it **under
your name in the scikit-uplift documentation**. You can link to it from your portfolio, and
anyone can rerun your analysis.

.. container:: pip-flow

   From paper to published notebook

   #. **Choose a paper** Identify one result you want to check

   #. **Run the experiment** Recreate the setup in a Jupyter notebook

   #. **Compare results** Show the paper’s result alongside yours

   #. **Publish your work** Accepted notebooks carry your name

.. _practice-experiments:
.. _pick-an-experiment:

.. container:: pip-actions

   `Find an experiment
   <https://github.com/maks-sh/scikit-uplift/issues?q=is%3Aissue%20is%3Aopen%20label%3Apapers-in-practice>`__
   `Suggest a paper
   <https://github.com/maks-sh/scikit-uplift/issues/new?title=Papers%20in%20Practice%3A%20&body=Paper%20URL%3A%20%0A%0AFinding%20to%20test%3A%20%0A%0AExperiment%20plan%3A%20>`__

.. _what-would-you-compare:

How much of a paper should I reproduce?
=======================================

One comparison is enough. `Künzel et al. (2019)
<https://pmc.ncbi.nlm.nih.gov/articles/PMC6410831/>`__ studied how an :doc:`X-learner
<user_guide/models/x_learner>` uses a large control group. Here’s one question you could test.
**As the control group grows, does the X-learner estimate treatment effects more accurately than
the T-learner?**

.. _what-if-the-results-differ:

Simulate data with known treatment effects. Keep the treatment group and test set fixed. Add
more control observations to the training set and plot both models’ errors against the size of
the control group. Explain how your setup differs from the paper’s.

.. hint::

   **What if the results differ?** Report the difference and show how it varies across runs. If an
   advantage disappears when you change one assumption, that’s a useful finding for anyone
   choosing between the two models.

.. _contribute-a-notebook:

How do I get my notebook published?
===================================

**Discuss your plan.** Comment on an open experiment or suggest a paper from the :doc:`User
Guide references <user_guide/references>` or your own reading. Share the paper, the finding and
how you plan to test it.

**Make it runnable.** Write the notebook in English. Credit the paper, data and any code you
use. Record package versions, random seeds and data splits. Restart the kernel, run all cells in
order and save the outputs.

**Open a pull request** against ``dev`` following the `submission guide
<https://github.com/maks-sh/scikit-uplift/tree/dev/notebooks/papers_in_practice>`__. Reviewers
will discuss the experiment with you. Once it’s accepted, maintainers handle publication and
translation.
