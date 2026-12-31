.. _user_guide:

**********
User Guide
**********

.. meta::
    :description:
        Learn to design an experiment, compare uplift models in Python, evaluate
        their predictions and choose a treatment policy with scikit-uplift.

.. image:: https://habrastorage.org/webt/hf/7i/nu/hf7inuu3agtnwl1yo0g--mznzno.jpeg
   :alt: Cover of User Guide for uplift modeling and causal inference

.. rubric:: About this guide

Start with a causal question and design an experiment to answer it. Diagrams,
formulas and worked examples show how to compare S-, T-, X-, R- and DR-learners,
evaluate uplift predictions and choose a treatment policy.

.. rubric:: Why study uplift modeling?

Who is likely to buy, and who is more likely to buy because of a discount? When
the assumptions for causal inference hold, uplift estimates can help you choose
actions and allocate budgets in marketing campaigns, product experiments and
public health programs.

:doc:`Start with a randomized experiment <introduction/index>` · :doc:`Evaluate predictions you already have <metrics/index>`

.. container:: guide-roadmap

   How uplift modeling works

   * :ref:`Randomized experiment <guide-hillstrom>` Assign customers to groups at random.
   * :ref:`Training data <guide-training-data>` Record features, actions and outcomes.
   * :doc:`Uplift model <models/index>` Estimate how an email changes the chance of a visit.
   * :doc:`Offline evaluation <metrics/index>` Test the ranking on customers outside the training set.
   * :doc:`Treatment policy <policies/choosing-a-treatment>` Choose which email to send, if any.
   * :doc:`A/B test <policies/ab_test>` Compare the new policy with the current one.
   * :ref:`Deployment <guide-deployment>` Roll out the policy if the results support it.

   Keep a random holdout group for the next experiment.

.. rubric:: What you need to know

You need a basic understanding of Python, scikit-learn, supervised learning,
probability and statistics. The guide introduces causal inference as you go.

.. rubric:: How to use this guide

* :doc:`Introduction <introduction/index>` — Define the outcome and set up treatment
  and control groups.
* :doc:`Models <models/index>` — Estimate how each treatment changes a customer's
  expected outcome.
* :doc:`Metrics <metrics/index>` — Test a ranking on customers held out of training.
* :doc:`Policies <policies/index>` — Choose a treatment or no treatment for each
  customer within a budget.
* :doc:`Datasets <datasets/index>` — Find an experiment with the treatments and
  outcomes you want to study.

.. hint::

   For a hands-on route through the guide, :doc:`plan a Hillstrom campaign </tutorials/hillstrom-campaign>`. Choose 10,000 of 50,000 customers and design a test against the current targeting rule.

.. toctree::
   :maxdepth: 3
   :caption: Contents

   ./introduction/index
   Models <./models/index>
   ./metrics/index
   ./policies/index
   Datasets <./datasets/index>
   ./references

.. _references:

.. rubric:: A review of uplift modeling research

1️⃣ Gutierrez, P., & Gérardy, J. Y. (2017). `Causal Inference and Uplift Modelling: A Review of the Literature <https://proceedings.mlr.press/v67/gutierrez17a.html>`__\ . In International Conference on Predictive Applications and APIs (pp. 1-13).

Credits
--------

**Authors:**

- `Irina Elisova <https://github.com/ElisovaIra>`_
- `Maksim Shevchenko <https://github.com/maks-sh>`_

**Acknowledgements:**

- `Kirill Liksakov <https://github.com/kirrlix1994>`_ - uplift metrics research
- `Alina Zhukova <https://www.linkedin.com/in/alina-zhukova-a307b677/>`_ - artwork: User Guide cover and key pictures

Citations
----------

If this guide helps with your research, we'd love it if you cited our work.
Your citations help others discover the project and give credit to the people
who build it.

Share a link to your publication by
`opening an issue <https://github.com/maks-sh/scikit-uplift/issues/new>`__
or emailing `team@uplift-modeling.com <mailto:team@uplift-modeling.com>`__,
and we'll add it to our :doc:`Hall of Fame <../hall_of_fame>`!

.. literalinclude:: ../../CITATION.bib
   :language: bibtex
   :start-at: @misc{user-guide-for-uplift-modeling,

If you also use the scikit-uplift library, you can cite it separately. See the
:ref:`Citation section <citation>` for the library entry and a download of both
BibTeX entries.
