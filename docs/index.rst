.. |Contribs| image:: https://contrib.rocks/image?repo=maks-sh/scikit-uplift
   :target: https://github.com/maks-sh/scikit-uplift/graphs/contributors
   :alt: Contributors

.. meta::
    :description: Choose an uplift model in Python, evaluate it with uplift@k and Qini curves, and use scikit-uplift to explore a real retail SMS experiment.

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

* :doc:`A practical User Guide <user_guide/index>` — learn uplift modeling through
  clear explanations, diagrams, and worked examples.
* :doc:`Choose an uplift model <user_guide/models/index>`.
  One approach trains a single model with a feature that records who received
  the message. Another trains two models, one for customers who received it
  and one for those who did not. Both work with scikit-learn estimators.
* :doc:`Evaluate an uplift model with uplift@k and Qini curves <tutorials/uplift-metrics>`.
  If you can contact only 10% of your customers, use uplift@10% to estimate
  the effect among the customers your model ranks highest. A Qini curve shows
  how the ranking performs as you contact a larger share.
* **Work through a real campaign.** In the X5 RetailHero SMS experiment,
  compare five ways to choose whom to contact. Read the
  :doc:`RetailHero tutorial in English <tutorials/retailhero-uplift-models>`
  or :doc:`in Russian <tutorials/retailhero-uplift-models-ru>`.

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

Upgrading to 0.8 or later? See how to :ref:`migrate from SoloModel to SLearner
<migrate-to-slearner>` or :ref:`from TwoModels to TLearner
<migrate-to-tlearner>`.

**Ranking metrics**

1. :ref:`Uplift@k <uplift-at-k>`
2. :ref:`Area Under Uplift Curve <uplift-auc>`
3. :ref:`Area Under Qini Curve <qini-auc>`
4. :ref:`Weighted average uplift <weighted-average-uplift>`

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
   user_guide/index
   api/index
   tutorials
   contributing
   changelog
   hall_of_fame


===============

Papers and materials
#####################

1. Gutierrez, P., & Gérardy, J. Y.
	Causal Inference and Uplift Modelling: A Review of the Literature.
	In International Conference on Predictive Applications and APIs (pp. 1-13).

2. Artem Betlei, Criteo Research; Eustache Diemert, Criteo Research; Massih-Reza Amini, Univ. Grenoble Alpes
	Dependent and Shared Data Representations improve Uplift Prediction in Imbalanced Treatment Conditions
	FAIM'18 Workshop on CausalML.

3. Eustache Diemert, Artem Betlei, Christophe Renaudin, and Massih-Reza Amini. 2018.
    A Large Scale Benchmark for Uplift Modeling.
    In Proceedings of AdKDD & TargetAd (ADKDD’18). ACM, New York, NY, USA, 6 pages.

4. Athey, Susan, and Imbens, Guido. 2015.
    Machine learning methods for estimating heterogeneous causal effects.
    Preprint, arXiv:1504.01132. Google Scholar.

5. Oscar Mesalles Naranjo. 2012.
    Testing a New Metric for Uplift Models.
    Dissertation Presented for the Degree of MSc in Statistics and Operational Research.

6. Kane, K., V. S. Y. Lo, and J. Zheng. 2014.
    Mining for the Truly Responsive Customers and Prospects Using True-Lift Modeling:
    Comparison of New and Existing Methods.
    Journal of Marketing Analytics 2 (4): 218–238.

7. Maciej Jaskowski and Szymon Jaroszewicz.
    Uplift modeling for clinical trial data.
    ICML Workshop on Clinical Data Analysis, 2012.

8. Lo, Victor. 2002.
    The True Lift Model - A Novel Data Mining Approach to Response Modeling in Database Marketing.
    SIGKDD Explorations. 4. 78-86.

9. Zhao, Yan & Fang, Xiao & Simchi-Levi, David. 2017.
    Uplift Modeling with Multiple Treatments and General Response Types. 10.1137/1.9781611974973.66.

10. Nicholas J Radcliffe. 2007.
	Using control groups to target on predicted lift: Building and assessing uplift model.
	Direct Marketing Analytics Journal, (3):14–21, 2007.

11. Devriendt, F., Guns, T., & Verbeke, W. 2020.
	Learning to rank for uplift modeling. ArXiv, abs/2002.05897.

===============

Tags
#####
**EN**: uplift modeling, uplift modelling, causal inference, causal effect, causality, individual treatment effect, true lift, net lift, incremental modeling

**RU**: аплифт моделирование, Uplift модель

**ZH**: uplift增量建模, 因果推断, 因果效应, 因果关系, 个体干预因果效应, 真实增量, 净增量, 增量建模
