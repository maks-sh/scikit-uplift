Papers in Practice
******************

Can you reproduce a published result with scikit-uplift? Pick one figure, table or claim
from an uplift modeling paper. In a Jupyter notebook, run the experiment and show your
result alongside the authors’ result.

What would you compare?
=======================

Suppose you have many more control customers than treated customers. **When does an
X-learner estimate treatment effects more accurately than a T-learner?**

One place to start is `Künzel et al. (2019)
<https://pmc.ncbi.nlm.nih.gov/articles/PMC6410831/>`__. Choose one simulation from the
paper. Match the way the authors generate the data, the group sizes and the base learners.
Compare both models on the same test observations using the paper’s error measure.

In a simulation you know the true conditional effect. In the :doc:`Hillstrom tutorial
<tutorials/x-learner-hillstrom>`, you observe each customer’s outcome under just one
assignment. You can compare the value of the email policies the models recommend, but that
answers a different question.

What if the results differ?
===========================

**Negative results are welcome.** Report the size of the gap and how much your estimate
varies across runs. If you try a different base learner or change the treatment share, show
that experiment separately so readers can see what changed.

Contribute a notebook
=====================

Choose a paper from the :doc:`User Guide references <user_guide/references>` or bring your
own. Cite the exact result, data and any code you use. Record package versions, random seeds
and data splits. Restart the kernel, run all cells in order and save the outputs.

Follow the `notebook submission guide
<https://github.com/maks-sh/scikit-uplift/tree/dev/notebooks/papers_in_practice>`__ and open
a pull request against ``dev``. Write the notebook in English. A Simplified Chinese
translation is optional.
