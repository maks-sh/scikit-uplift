.. _models:

.. meta::
    :description:
        Compare S-learner, T-learner, X-learner, R-learner and DR-learner for uplift modeling in Python.
        Learn how each method estimates treatment effects.

.. _uplift-modeling-approaches:

**************************
Uplift modeling approaches
**************************

.. title:: Uplift modeling approaches in Python

Uplift models estimate how the expected outcome changes under a treatment compared with
control. For a purchase, the difference is in probabilities. For spending, it is in units
of money.

One way to organize uplift methods is by the kind of training they require. **Model-agnostic**
approaches use existing supervised learning models. They can model outcomes, transform outcomes,
or estimate effects in several stages. **Uplift-specific** algorithms instead change the learning
objective or training procedure itself, such as the split criterion of an uplift tree.
This is a practical grouping, not a strict mathematical taxonomy.

.. figure:: ../../_static/images/user_guide/uplift_approaches.svg
    :name: uplift-approaches-map
    :align: center
    :width: 760px
    :alt: Model-agnostic approaches: outcome modeling (S and T), outcome transformation (class transformation and transformed outcome), and multi-stage effects (X, R and DR). Uplift-specific algorithms include uplift trees, forests and specialized boosting, which are not yet implemented in scikit-uplift.

.. _model-inputs:

Model inputs
============

A shop randomly assigns customers to receive a coupon or no coupon. To estimate how the coupon
affects purchases, keep one row per customer and align these three inputs to ``fit``.

* ``X`` contains features measured **before assignment**, such as visits last month.
* ``treatment`` records assignment, with 1 for a coupon and 0 for control. Pass it separately
  from ``X``, even if a customer never redeems the coupon.
* ``y`` records the outcome over the same period in both groups, here 1 for a purchase within a
  week and 0 otherwise.

.. code-block:: python

    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklift.models import TLearner

    X = np.array([[0], [0], [1], [1], [2], [2], [3], [3]])
    treatment = [0, 1, 0, 1, 0, 1, 0, 1]
    y = [0, 0, 0, 1, 1, 0, 0, 1]

    model = TLearner(LogisticRegression()).fit(X, y, treatment)
    X_test = np.array([[2]])
    uplift = model.predict(X_test)[:, 0]

For a customer with two previous visits, ``predict`` estimates the purchase probability with a
coupon minus the probability without one. With several treatments, each active treatment has one
uplift column relative to the same control. These eight rows illustrate the input format. Use a
larger experiment and a held-out sample to :doc:`evaluate the model <../metrics/index>`.

How do the five meta-learners estimate uplift?
==============================================

A **meta-learner** is a recipe for estimating treatment effects using ordinary supervised
learning models, such as logistic regression or decision trees. It is called a meta-learner
because it specifies how to train and combine base learners, rather than introducing a new
base learning algorithm. Outcome transformation methods also fit this broad definition.

Here we compare five named meta-learners, S, T, X, R and DR. Some have specific requirements:
for example, the R-learner needs an effect regressor that supports weighted fitting.

.. list-table::
   :class: uplift-model-comparison
   :header-rows: 1
   :widths: 18 42 40

   * - Learner
     - What it fits
     - How it estimates uplift
   * - :doc:`SLearner <solo_model>`
     - One outcome model with a flag for each active treatment.
     - Change the flags for the same customer and subtract the control prediction.
   * - :doc:`TLearner <two_models>`
     - One outcome model per group, independent by default.
     - Subtract the control model’s prediction from each treatment model’s prediction.
   * - :doc:`XLearner <x_learner>`
     - Outcome models fill in missing outcomes. Two regressors learn effects for each
       treatment–control pair.
     - Combine the two effect predictions using assignment probabilities within the pair.
   * - :doc:`RLearner <r_learner>`
     - Within each pair, a weighted regressor relates outcome residuals to assignment residuals
       using out-of-fold predictions.
     - The regressor predicts the effect for that pair directly.
   * - :doc:`DRLearner <dr_learner>`
     - One regressor per treatment learns from out-of-fold outcome differences corrected
       for prediction errors using assignment probabilities.
     - Each regressor predicts the effect of its treatment relative to control.

All five learners support binary outcomes and regression. The dependent variants of the
:doc:`T-learner <two_models>` require a single active treatment. X-, R- and DR-learners
also need known or estimated assignment probabilities.

.. _how-does-an-s-learner-differ-from-a-t-learner:
.. _s-learner-vs-t-learner:

S-learner vs. T-learner
-----------------------

An S-learner can share information across groups, which helps when one group is
small. A T-learner can learn different patterns in each group, but it needs enough
data in both groups to fit two models.

.. _hillstrom-spend-models:

How much does each email change spending?
============================================

In the :doc:`Hillstrom experiment </api/datasets/fetch_hillstrom>`, each customer
had a one-third chance of receiving each email or no email. To estimate the change
in dollars spent over the next two weeks, keep customers who spent nothing.
Use only features measured before assignment.

For X-, R- and DR-learners, choose the outcome model through ``outcome_estimator``.
A classifier uses ``predict_proba`` for a binary outcome (0 or 1). A scikit-learn
regressor uses ``predict`` even if it also offers ``predict_proba``. Give it a
one-dimensional array of finite numbers. To estimate assignment probabilities
from data, use a classifier in either case.

.. code-block:: python

    from sklearn.linear_model import LinearRegression
    from sklearn.model_selection import train_test_split
    from sklift.datasets import fetch_hillstrom
    from sklift.models import XLearner

    data, spend, group = fetch_hillstrom(target_col="spend", return_X_y_t=True)
    X = data[["recency", "history", "mens", "womens", "newbie"]]
    train, test = train_test_split(X.index, stratify=group, random_state=42)
    allocation = {label: 1 / 3 for label in group.unique()}
    model = XLearner(LinearRegression(), LinearRegression(), control="No E-Mail")
    model.fit(X.loc[train], spend.loc[train], group.loc[train], propensity=allocation)
    effects = model.predict(X.loc[test])
    for label, amount in zip(model.treatment_labels_, effects.mean(axis=0)):
        print(label, round(float(amount), 2))

Averaged over 16,000 held-out customers, the model predicts **$0.90** more
spending per customer for the men's email and **$0.42** more for the women's
email, each compared with no email. These are predictions. To check them,
compare the :ref:`mean outcomes <continuous-outcome-metrics>` in each
randomized email group with those in the control group on the held-out data.

.. note::
    Regression uses floating-point outcomes. Above ``2**53``, consecutive
    integers can round to the same ``float64`` value. If small differences
    matter, subtract a common baseline before converting to floating point.

.. _approach-classification:

Other uplift modeling approaches
================================

.. _data-preprocessing:

**Outcome transformations**

Why does the chance of receiving an email matter? In two randomized
experiments, the weekly visit rate is 26% with an email and 20% without
one. The difference is **6 percentage points**. Each experiment
has 200 customers with identical features.

:doc:`Class transformation <revert_label>` flips the binary labels for
controls. The classifier estimates the probability *q* of a positive
label. A visit counts as positive with an email, but **no visit** counts
as positive for controls.

* **50% chance of email.** With 26 visits among 100 email recipients and
  80 non-visitors among 100 controls, *q* = (26 + 80) / 200 = 0.53.
  ``ClassTransformation`` gives 2 × 0.53 − 1 = 0.06.
* **25% chance of email.** With 13 visits among 50 email recipients and
  120 non-visitors among 150 controls, *q* = (13 + 120) / 200 = 0.665.
  The larger control group raises *q* because 80% of its labels are positive.
  Applying the 50/50 formula gives 2 × 0.665 − 1 = 0.33.
  **This overstates uplift.** The formula requires a 50% chance of email
  for every customer.

The :doc:`transformed outcome method <transformed_outcome>` divides each
visit by its group's assignment probability and gives control visits a
minus sign. Here the group shares match the assignment probabilities,
so the weights cancel the group shares. ``ClassTransformationReg``
estimates the same mean in both examples.

* **50%** — (26 / 0.50 − 20 / 0.50) / 200 = 0.06.
* **25%** — (13 / 0.25 − 30 / 0.75) / 200 = 0.06.

Use the known assignment probability. Even a 50/50 draw can produce unequal
group sizes. For a fixed 25% chance, use ``ClassTransformationReg`` with
``propensity_val=0.25``. Each customer needs a chance of either assignment.
Small probabilities give visits large weights and can increase variance.

.. _data-processing:

**Uplift-specific algorithms**

An uplift tree, for example, can split a node to separate groups with different treatment effects
rather than to improve outcome prediction alone. Uplift trees, uplift forests and specialized
boosting are not yet implemented in scikit-uplift. A model-agnostic method can still estimate an
effect directly in its final step, as the R-learner does; it need not modify the base algorithm.

References
==========

1️⃣ Devriendt, Floris, Tias Guns and Wouter Verbeke. “Learning to rank for uplift modeling.” ArXiv abs/2002.05897 (2020): n. pag.

2️⃣ Künzel et al. (2019). `Metalearners for estimating heterogeneous treatment effects using machine learning <https://arxiv.org/abs/1706.03461>`__.

3️⃣ Curth and van der Schaar (2021). `Nonparametric estimation of heterogeneous treatment effects: From theory to learning algorithms <https://proceedings.mlr.press/v130/curth21a.html>`__.

.. toctree::
   :maxdepth: 1
   :caption: Contents

   ./solo_model
   ./two_models
   ./x_learner
   ./r_learner
   ./dr_learner
   ./revert_label
   ./transformed_outcome

You can now choose a learner for your experiment and interpret its predictions. Try
:doc:`fitting a model in a scikit-learn pipeline
</tutorials/scikit-learn-uplift-pipeline>`, then use :doc:`uplift metrics
<../metrics/index>` to check how well it ranks customers.
