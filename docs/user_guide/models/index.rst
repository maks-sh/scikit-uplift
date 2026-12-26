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
coupon minus the probability without one. These eight rows illustrate the input format. Use a
larger experiment and a held-out sample to :doc:`evaluate the model <../metrics/index>`.

How do the five meta-learners estimate uplift?
==============================================

All five learners compare one or more treatments with a shared control. Set ``control`` if its
label differs from 0. Each column of ``predict(X)`` corresponds to one active treatment in
``treatment_labels_`` order. With one treatment, ``[:, 0]`` selects the single uplift column.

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

S- and T-learners support binary outcomes and regression. The dependent variants of the
:doc:`T-learner <two_models>` require a single active treatment. In scikit-uplift, X-, R- and
DR-learners require binary outcomes (0/1) and known or estimated assignment probabilities.

.. _how-does-an-s-learner-differ-from-a-t-learner:

S-learner vs T-learner
======================

In the coupon experiment, the :doc:`S-learner <solo_model>` trains one model on both
groups. For the same customer, it predicts the chance of buying first with the
coupon flag set to 1 and then with the flag set to 0.

The :doc:`T-learner <two_models>` trains a separate model for each group. It uses
one model to predict the customer's chance of buying with a coupon and the other
to predict it without a coupon.

Both learners subtract the second probability from the first. For example, if the
predictions are 20% with a coupon and 15% without one, the estimated uplift is
5 percentage points.

An S-learner can share information across groups, which helps when one group is
small. A T-learner can learn different patterns in each group, but it needs enough
data in both groups to fit two models.

.. _approach-classification:

Other uplift modeling approaches
================================

For one treatment and a control, two more methods turn uplift estimation into a
classification or regression problem by transforming the outcome.

.. _data-preprocessing:

**Data preprocessing**

An :doc:`S-learner <solo_model>` changes the features by adding treatment indicators.
The following two methods change the target instead.

:doc:`Class transformation <revert_label>` flips the binary outcome for controls and fits
one classifier. Converting its predicted probability to uplift assumes a randomized 50/50
assignment to one treatment or control.

The :doc:`transformed outcome method <transformed_outcome>` uses assignment probabilities
to construct a regression target. It also works with unequal allocation probabilities.

.. _data-processing:

**Data processing**

Indirect methods combine predictions from separate models. A :doc:`T-learner <two_models>`,
for example, predicts outcomes in each group and takes the difference. Direct methods
change the learning objective. An uplift tree can split a node to separate groups with
different treatment effects.

References
==========

1️⃣ Devriendt, Floris, Tias Guns and Wouter Verbeke. “Learning to rank for uplift modeling.” ArXiv abs/2002.05897 (2020): n. pag.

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
