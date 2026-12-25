.. _models:

.. meta::
    :description:
        Compare S-, T-, X-, R- and DR-learners, class transformation and transformed outcomes in
        scikit-uplift. Follow the links to Python examples.

******
Models
******

Uplift models estimate how the expected outcome changes under a treatment compared with
control. For a purchase, the difference is in probabilities. For spending, it is in units
of money.

.. rubric:: Model inputs
   :name: model-inputs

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

.. _how-does-an-s-learner-differ-from-a-t-learner:
.. _how-do-the-five-meta-learners-estimate-uplift:

.. rubric:: How do the five meta-learners estimate uplift?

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
     - Group models predict outcomes on held-out folds. Assignment probabilities weight the
       correction for observed errors.
     - Fit one regressor per treatment to the corrected differences from control.

S- and T-learners support binary outcomes and regression. The dependent variants of the
:doc:`T-learner <two_models>` require a single active treatment. In scikit-uplift, X-, R- and
DR-learners require binary outcomes (0/1) and known or estimated assignment probabilities.

.. _approach-classification:
.. _uplift-modeling-approaches:

.. rubric:: Uplift modeling approaches

The diagram groups methods by where they account for treatment, in the training data
or in the learning procedure.

.. image:: ../../_static/images/user_guide/ug_uplift_approaches.png
    :align: center
    :alt: Classification of uplift modeling techniques: data preprocessing and data processing

.. _data-preprocessing:

**Data preprocessing**

An :doc:`S-learner <solo_model>` adds treatment indicators to the features. Other methods
transform the outcome and train a standard classifier or regressor.

:doc:`ClassTransformation <revert_label>` changes the training target. It flips the binary
outcome for controls and fits one classifier. Converting its predicted probability to uplift
assumes a randomized 50/50 assignment to one treatment or control.

The :doc:`transformed outcome method <transformed_outcome>` uses assignment probabilities
to construct a regression target. It also works with unequal allocation probabilities.

.. _data-processing:

**Data processing**

Indirect methods combine predictions from separate models. A :doc:`T-learner <two_models>`,
for example, predicts outcomes in each group and takes the difference. Direct methods
change the learning objective. An uplift tree can split a node to separate groups with
different treatment effects.

.. rubric:: References
   :name: references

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
