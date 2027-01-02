.. |Contribs| image:: https://contrib.rocks/image?repo=maks-sh/scikit-uplift
   :target: https://github.com/maks-sh/scikit-uplift/graphs/contributors
   :alt: Contributors

.. meta::
    :description: Learn uplift modeling in Python with scikit-uplift. Fit scikit-learn models, compare rankings with Qini curves, and explore the Hillstrom email experiment.

.. _scikit-uplift:

*****************************************
scikit-uplift — Uplift modeling in Python
*****************************************

Does sending a message make a customer more likely to buy? Uplift modeling
estimates that change. Use **scikit-uplift** (``sklift``) to train and evaluate
uplift models with a scikit-learn-style API.

.. code-block:: bash
    :class: pip-install

    python -m pip install scikit-uplift

:doc:`Train your first uplift model <quick_start>` ·
:doc:`Understand uplift vs. response <user_guide/introduction/comparison>` ·
:doc:`Browse the API <api/index>`

Why sklift
##########

* Follow the Hillstrom email experiment in the :doc:`User Guide <user_guide/index>`.
  The men’s email raised the visit rate by an estimated 7.66 percentage points
  on average. With a budget of 10,000 emails, :doc:`whom would you contact
  <tutorials/hillstrom-campaign>`?
* :doc:`Choose an uplift model <user_guide/models/index>`.
  One approach trains a single model with a feature that records who received
  the message. Another trains two models, one for customers who received it
  and one for those who did not. Both work with scikit-learn estimators.
* :doc:`Evaluate an uplift model with uplift@k and Qini curves <tutorials/uplift-metrics>`.
  If you can contact only 10% of your customers, use uplift@10% to estimate
  the effect among the customers your model ranks highest. A Qini curve shows
  how the ranking performs as you contact a larger share.
* :doc:`Compare uplift models on real retail data <tutorials/retailhero-uplift-models>`.
  Use the X5 RetailHero SMS experiment to compare nine model variants on the same dataset.
  Also available in :doc:`Russian <tutorials/retailhero-uplift-models-ru>`.
* :doc:`Reproduce a result with Papers in Practice <papers_in_practice>`. Get feedback on your
  experiment and author credit for your accepted notebook in the official documentation.
* :doc:`See how others use scikit-uplift <hall_of_fame>`.
  Explore research papers, courses, books and competition solutions.
  The second-place solution in the X5 RetailHero competition
  used scikit-uplift’s ``ClassTransformation`` with XGBoost.

You can also :doc:`build a scikit-learn pipeline <tutorials/scikit-learn-uplift-pipeline>`
or :doc:`compare uplift models with cross-validation <tutorials/uplift-model-cross-validation>`.

**Uplift models**

* :doc:`SLearner <user_guide/models/solo_model>` uses treatment as a feature in a single model.
* :doc:`TLearner <user_guide/models/two_models>` fits a model for each treatment and one for the control group.
* :doc:`XLearner <user_guide/models/x_learner>` estimates missing outcomes to learn treatment effects.
* :doc:`RLearner <user_guide/models/r_learner>` learns from residuals of the outcome and treatment models.
* :doc:`DRLearner <user_guide/models/dr_learner>` combines outcome predictions with treatment probabilities.
* :ref:`Class transformation <ClassTransformation>` flips binary labels for controls and trains
  a classifier under 50/50 random assignment.
* :ref:`Transformed outcome <ClassTransformationReg>` fits a regressor to outcomes scaled
  by inverse assignment probabilities and negated for controls.

**Upgrading scikit-uplift?** Check the :doc:`migration guide <migration>` for API changes, deprecated features and code examples.

**Ranking metrics**

1. :ref:`Uplift@k <uplift-at-k>`
2. :ref:`Area under the uplift curve (AUUC) <uplift-auc>`
3. :ref:`Qini coefficient <qini-auc>`
4. :ref:`Cumulative gain <cumulative-gain>`
5. :doc:`Rank-weighted average treatment effects (RATE) <user_guide/metrics/rate>`

:doc:`Choose a metric <user_guide/metrics/choosing-an-uplift-metric>` to compare
rankings. To check the size of predicted effects, see
:doc:`uplift calibration <user_guide/metrics/uplift-calibration>`.

**Treatment policies**

* :doc:`Choose a treatment <user_guide/policies/index>` for each customer, including the option of no treatment.
* :ref:`Share a budget <multi-treatment-budget>` across customers when treatments have different costs.
* :ref:`Estimate policy value <treatment-policy>` on a randomized test sample using
  inverse propensity scoring (IPS) or doubly robust estimation (DR).

The User Guide explains :doc:`how to collect training data from treatment and control
groups <user_guide/introduction/data_collection>`.

Read the three-part introduction on Habr in Russian
(`Part 1 <https://habr.com/ru/company/ru_mts/blog/485980/>`__,
`Part 2 <https://habr.com/ru/company/ru_mts/blog/485976/>`__ and
`Part 3 <https://habr.com/ru/company/ru_mts/blog/538934/>`__).

Project info
#############

* :doc:`Compare uplift modeling datasets <user_guide/datasets/index>`
* GitHub repository: https://github.com/maks-sh/scikit-uplift
* Github examples: https://github.com/maks-sh/scikit-uplift/tree/master/notebooks
* Documentation: https://www.uplift-modeling.com/en/latest/index.html
* :doc:`Contributing guide <contributing>`
* License: `MIT <https://github.com/maks-sh/scikit-uplift/blob/master/LICENSE>`__

.. _citation:

Citation
########

If scikit-uplift or our User Guide helps with your research, we'd love it if
you cited our work. Your citations help others discover the project and give
credit to the people who build it.

Share a link to your publication by
`opening an issue <https://github.com/maks-sh/scikit-uplift/issues/new>`__
or emailing `team@uplift-modeling.com <mailto:team@uplift-modeling.com>`__,
and we'll add it to our :doc:`Hall of Fame <hall_of_fame>`!

:download:`Download both BibTeX entries <../CITATION.bib>`.

**scikit-uplift library**

Please also mention the scikit-uplift version used in your experiments in the
methods section of your work.
For classic BibTeX styles, load the ``url`` or ``hyperref`` package in your LaTeX document.

.. literalinclude:: ../CITATION.bib
   :language: bibtex
   :start-at: @misc{scikit-uplift,
   :end-before: @misc{user-guide-for-uplift-modeling,

**User Guide for uplift modeling and causal inference**

.. literalinclude:: ../CITATION.bib
   :language: bibtex
   :start-at: @misc{user-guide-for-uplift-modeling,

Community
#############

Sklift is being actively maintained and welcomes new contributors of all experience levels.

- Please see our `Contributing Guide <https://www.uplift-modeling.com/en/latest/contributing.html>`_ for more details.
- By participating in this project, you agree to abide by its `Code of Conduct <https://github.com/maks-sh/scikit-uplift/blob/master/.github/CODE_OF_CONDUCT.md>`__.

Thanks to all our contributors!

|Contribs|

If you have any questions, please contact us at team@uplift-modeling.com

.. toctree::
   :hidden:

   Overview <self>

.. toctree::
   :maxdepth: 2
   :caption: Contents

   install
   quick_start
   User Guide <user_guide/index>
   api/index
   tutorials
   papers_in_practice
   contributing
   changelog
   hall_of_fame


===============

Papers and materials
#####################

Browse the :doc:`User Guide references <user_guide/references>` to find research on uplift modeling and the chapters that use it.

Reproduce a finding in :doc:`Papers in Practice <papers_in_practice>` and compare your results with the paper.

===============

Tags
#####
**EN**: uplift modeling, uplift modelling, causal inference, causal effect, causality, individual treatment effect, true lift, net lift, incremental modeling

**RU**: аплифт моделирование, Uplift модель

**ZH**: uplift增量建模, 因果推断, 因果效应, 因果关系, 个体干预因果效应, 真实增量, 净增量, 增量建模
