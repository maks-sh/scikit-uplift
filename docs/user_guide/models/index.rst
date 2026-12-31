.. _uplift-modeling-approaches:
.. _models:
.. _#index-id1:

Uplift models
*************

We now have customer features :math:`X`, treatment assignments :math:`W` and observed outcomes :math:`Y`. But how can we train a model to estimate an effect we never observe directly? For each customer, we know whether they visited the website under the option they were assigned. We can only estimate what would happen under the other option.

**Model-agnostic methods** use familiar tools such as logistic regression or decision trees. The key is how we choose the training rows, construct the target and combine predictions. **Uplift-specific algorithms** change how the model learns. For example, an uplift tree looks for splits that separate customers with different treatment effects.

.. _#uplift-approaches-map:

.. container::

   .. image:: ../../_static/images/user_guide/uplift_approaches.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: S and T model outcomes. X, R and DR use several stages. Class Transformation and Transformed Outcome change the target. Uplift trees change how splits are chosen.

.. _model-inputs:
.. _#index-id2:

Training and predicting uplift
==============================

In the Hillstrom experiment, we want to estimate how sending an email changes the chance of a visit. Each row represents one customer. Pass features measured before assignment as ``X``, the visit indicator as ``y`` and the assigned email option as ``treatment``.

For a new customer, we still have to decide which email to send. That’s why ``predict`` takes only features. Each of the five learners returns one row per customer and one column per active treatment, in the order given by ``model.treatment_labels_``. A value of 0.06 means an estimated increase of 6 percentage points in visit probability compared with no email.

.. _#how-do-the-five-meta-learners-estimate-uplift:

How do the five meta-learners estimate uplift?
==============================================

A **meta-learner** is a recipe for estimating treatment effects using ordinary supervised learning models, such as logistic regression or decision trees. It is called a meta-learner because it specifies how to train and combine base learners, rather than introducing a new base learning algorithm. Outcome transformation methods also fit this broad definition.

.. list-table::
   :header-rows: 1
   :class: intro-table

   * - Learner
     - Main idea
   * - :doc:`S-learner <solo_model>`
     - One model uses the treatment as a feature. Compare its predictions for the same customer under each option.
   * - :doc:`T-learner <two_models>`
     - Fit one model per group. Subtract the control prediction from each treatment prediction.
   * - :doc:`X-learner <x_learner>`
     - Estimate missing outcomes, learn effects separately in each group and combine the estimates.
   * - :doc:`R-learner <r_learner>`
     - Remove the predictable part of both the outcome and the assignment. Learn how the two residuals vary together.
   * - :doc:`DR-learner <dr_learner>`
     - Use assignment probabilities to correct outcome predictions for errors, then learn effects from the corrected differences.

All five learners support binary outcomes and regression. The dependent variants of the :doc:`T-learner <two_models>` require a single active treatment. X-, R- and DR-learners also need known or estimated assignment probabilities.

.. _how-does-an-s-learner-differ-from-a-t-learner:
.. _s-learner-vs-t-learner:

S-learner vs. T-learner
-----------------------

An S-learner can share information across groups, which helps when one group is small. A T-learner can learn different patterns in each group, but it needs enough data in both groups to fit two models.

.. _#how-much-does-each-email-change-spending:
.. _hillstrom-spend-models:

How much does each email change spending?
=========================================

Now bring back both emails and change the outcome to **spending per customer over two weeks**. Keep customers who spent nothing, too. The email itself can affect who buys. For this Hillstrom example, we assume equal assignment probabilities of one third for each of the three options.

We train an X-learner with linear regression on 48,000 customers. For each of the remaining 16,000 customers, we estimate how much more or less they would spend with each email than with no email.

Averaged over 16,000 held-out customers, the model predicts **$0.90** more spending per customer for the men’s email and **$0.42** more for the women’s email, each compared with no email. These are predictions. To check them, compare the :ref:`mean outcomes <continuous-outcome-metrics>` in each randomized email group with those in the control group on the held-out data.

.. hint::

   See the :doc:`XLearner </api/models/XLearner>` API reference for parameters and examples. The :doc:`Hillstrom tutorial </tutorials/multi-treatment-uplift>` shows how to compare the same two emails using website visits as the outcome.

.. _#neural-networks:

Where do neural networks fit in?
================================

A neural network can serve as the base model in an S- or T-learner. Another option is to share part of the network across groups. In `TARNet <https://proceedings.mlr.press/v70/shalit17a.html>`__\ , shared layers learn a representation of the customer’s features. Two separate branches, called **heads**, predict the outcome with and without the email.

.. image:: ../../_static/images/user_guide/models/tarnet41.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Shared customer features feed two heads. Predicted visit rates are 22% with email and 10% without.

During training, each customer’s observed visit updates the shared layers and the head for their assigned group. At prediction time, we use both heads for the same customer. Suppose they predict a 22% chance of visiting with email and 10% without. The estimated uplift is **12 percentage points**. scikit-uplift does not include a built-in TARNet estimator.

.. _#other-uplift-modeling-approaches:
.. _approach-classification:

Other uplift modeling approaches
================================

.. _data-preprocessing:

**Outcome transformations**

Why does the chance of receiving an email matter? In two randomized experiments, the weekly visit rate is 26% with an email and 20% without one. The difference is **6 percentage points**. Each experiment has 200 customers with identical features.

:doc:`Class transformation <revert_label>` flips the binary labels for controls. The classifier estimates the probability *q* of a positive label. A visit counts as positive with an email, but **no visit** counts as positive for controls.

* **50% chance of email.** With 26 visits among 100 email recipients and 80 non-visitors among 100 controls, *q* = (26 + 80) / 200 = 0.53. ``ClassTransformation`` gives 2 × 0.53 − 1 = 0.06.
* **25% chance of email.** With 13 visits among 50 email recipients and 120 non-visitors among 150 controls, *q* = (13 + 120) / 200 = 0.665. The larger control group raises *q* because 80% of its labels are positive. Applying the 50/50 formula gives 2 × 0.665 − 1 = 0.33. **This overstates uplift.** The formula requires a 50% chance of email for every customer.

The :doc:`transformed outcome method <transformed_outcome>` divides each visit by its group’s assignment probability and gives control visits a minus sign. Here the group shares match the assignment probabilities, so the weights cancel the group shares. ``ClassTransformationReg`` estimates the same mean in both examples.

* **50%** — (26 / 0.50 − 20 / 0.50) / 200 = 0.06.
* **25%** — (13 / 0.25 − 30 / 0.75) / 200 = 0.06.

Use the known assignment probability. Even a 50/50 draw can produce unequal group sizes. For a fixed 25% chance, use ``ClassTransformationReg`` with ``propensity_val=0.25``. Each customer needs a chance of either assignment. Small probabilities give visits large weights and can increase variance.

.. _data-processing:

**Uplift-specific algorithms**

An uplift tree, for example, can split a node to separate groups with different treatment effects rather than to improve outcome prediction alone. Uplift trees, uplift forests and specialized boosting are not yet implemented in scikit-uplift. A model-agnostic method can still estimate an effect directly in its final step, as the R-learner does; it need not modify the base algorithm.

Python examples
===============

In the :doc:`Hillstrom campaign </tutorials/hillstrom-campaign>`, fit seven learners on the same training rows and compare their customer lists at the same budget.

You can now choose a learner for your experiment and interpret its predictions. Try :doc:`fitting a model in a scikit-learn pipeline </tutorials/scikit-learn-uplift-pipeline>`, then use :doc:`uplift metrics <../metrics/index>` to check how well it ranks customers.

References
==========

1️⃣ Devriendt et al. (2022). `Learning to Rank for Uplift Modeling <https://doi.org/10.1109/TKDE.2020.3048510>`__\ .

2️⃣ Künzel et al. (2019). `Metalearners for estimating heterogeneous treatment effects using machine learning <https://pmc.ncbi.nlm.nih.gov/articles/PMC6410831/>`__\ .

3️⃣ Curth and van der Schaar (2021). `Nonparametric estimation of heterogeneous treatment effects: From theory to learning algorithms <https://proceedings.mlr.press/v130/curth21a.html>`__\ .

4️⃣ Shalit, Johansson & Sontag (2017). `Estimating individual treatment effect: generalization bounds and algorithms <https://proceedings.mlr.press/v70/shalit17a.html>`__\ .

.. toctree::
   :maxdepth: 1
   :caption: Contents

   solo_model
   two_models
   x_learner
   r_learner
   dr_learner
   revert_label
   transformed_outcome
