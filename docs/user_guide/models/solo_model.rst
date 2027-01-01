.. _#s-learner-single-model:
.. _single-model-approaches:
.. _solomodel:

S-learner (single model)
************************

An **S-learner** trains a single model on both groups and uses the treatment assignment as an extra feature. The S stands for **single**.

For the :ref:`Hillstrom experiment <#a-real-marketing-experiment-hillstrom>`, suppose we want to predict whether a customer will visit the website within 14 days. We’ll use a decision tree as the base classifier.

Once the model is trained, we can ask it two questions about the same customer.

* How likely is the customer to visit the website if we send an email?
* How likely is the same customer to visit the website if we don't?

The difference between these two predictions gives us the **estimated uplift**.

.. _#single-model-with-treatment-as-feature:

Single model with treatment as feature
======================================

How does one model learn from both groups? We train it on :math:`n` customers with :math:`d` features each, then estimate uplift for :math:`m` new customers.

.. carousel::
   :local:

   .. _#binary-1:

   1. Read the training data
   -------------------------

   :math:`X` contains features measured before assignment. :math:`W=1` means assigned to Mens E-Mail and :math:`W=0` means assigned to No E-Mail. :math:`Y=1` records a visit within two weeks. A customer can visit without an email.

   .. image:: ../../_static/images/user_guide/models/slearner48_1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Rows 1 through n align across X, W and Y.

   .. _#binary-2:

   2. Add treatment as a feature
   -----------------------------

   Append the observed assignment to each row. The number of customers :math:`n` stays the same. Each row now has :math:`d+1` features.

   .. image:: ../../_static/images/user_guide/models/slearner47_2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Append W to X.

   .. _#binary-3:

   3. Train on both groups
   -----------------------

   The base classifier learns to predict visits. In scikit-uplift, pass the assignments separately to ``SLearner``. It adds the column before calling the classifier’s ``fit`` method.

   .. image:: ../../_static/images/user_guide/models/slearner47_3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Fit the classifier on X and W with Y as the target.

   .. _#binary-4:

   4. Predict with email
   ---------------------

   Set the flag to one for all :math:`m` new customers. The classifier returns one predicted visit probability per customer.

   .. image:: ../../_static/images/user_guide/models/slearner48_4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The m rows yield m visit probabilities with the flag set to 1

   .. _#binary-5:

   5. Predict without email
   ------------------------

   Keep the same :math:`m` rows in the same order. Set the flag to zero and predict again with the same classifier.

   .. image:: ../../_static/images/user_guide/models/slearner48_5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The m rows yield m visit probabilities with the flag set to 0

   .. _#binary-6:

   6. Estimate uplift
   ------------------

   Suppose the decision tree gives the predictions below. The second customer is most likely to visit after an email. The first has the largest predicted increase. For the third, the tree predicts a decrease of 15 percentage points.

   .. image:: ../../_static/images/user_guide/models/slearner46_6.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Estimated effects in percentage points: +20, +5, −15.

Putting it all together
-----------------------

For each customer, change only the email flag and subtract the two predictions. In this diagram, :math:`k` counts the original customer features, just like :math:`d` in the steps above.

.. figure:: ../../_static/images/user_guide/models/SoloModel.png
   :align: center
   :width: 100%
   :class: intro-art
   :alt: The S-learner changes the treatment flag and subtracts the two predictions.

   Training uses the observed assignments. At prediction time, the same model scores each row twice, with the email flag set to 1 and then to 0.

.. math::

   \text{Uplift}(x)=\hat y_{\text{treatment}}(x)-\hat y_{\text{control}}(x)

For the first customer on slide 6, the model predicts a 30% chance of visiting with email and a 10% chance without it. These are illustrative predictions for one profile. The observed Hillstrom group averages were 18.28% and 10.62%.

.. math::

   \text{Uplift}=30\%-10\%=20\text{ pp}

For classification, we subtract predicted probabilities. Here the estimated increase is **20 percentage points**. For spending, we subtract predicted amounts. With linear regression and no treatment interactions, that difference is constant across customers.

.. hint::

   By default, :doc:`SLearner </api/models/SLearner>` uses ``method="dummy"``. Pass the treatment assignments separately to ``fit``. The model adds them as a feature automatically.

.. _#single-model-with-treatment-interactions:
.. _treatment-interaction:

Can the effect vary by customer?
================================

In a linear regression for spending, the coefficient :math:`\beta_w` tells us how much predicted spending changes when the email flag :math:`w` switches from 0 to 1, holding the other features fixed.

.. math::

   \hat y(x,w)=\beta_0+\beta_1x_1+\dots+\beta_dx_d+\beta_w\cdot w

Keep the customer’s features fixed. Substitute :math:`w=1` for email and :math:`w=0` for no email. Then subtract the entire second prediction from the first.

.. image:: ../../_static/images/user_guide/models/slearner50_cancel.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Subtract the entire no-email prediction from the email prediction. Identical terms cancel, leaving β_w times 1 minus β_w times 0, or β_w.

The intercept and all customer features cancel out. Only :math:`\beta_w` remains. This model estimates the same change in spending for every customer.

.. _#one-interaction:

**How can we make uplift depend on customer features?**

For simplicity, keep just one feature :math:`x_1`, the number of visits last month. Add the product :math:`w\cdot x_1` as a new feature. Its coefficient, :math:`\beta_{w1}`, tells us how much the estimated effect of the email changes with each additional past visit.

.. image:: ../../_static/images/user_guide/models/slearner50_interaction.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: The shared terms cancel. The interaction contributes β_w1 times x₁ with email and zero without, so estimated uplift is β_w plus β_w1 times x₁.

The original :math:`x_1` term cancels. The interaction survives because :math:`1\cdot x_1=x_1` and :math:`0\cdot x_1=0`. Suppose the email adds 2 dollars in expected spending for someone with no previous visits and 1 dollar more for each past visit. The estimated uplift is **2 dollars for zero visits** and **5 dollars for three visits**.

.. hint::

   For numeric features, ``SLearner`` can add these products automatically with ``method="treatment_interaction"``.

.. figure:: ../../_static/images/user_guide/models/slearner_interaction_columns.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: The S-learner inserts X · W between X and W. The first row becomes (1, 42, 1, 42, 1) and the second becomes (0, 19, 0, 0, 0).

   Multiply each row of :math:`X` by its email flag :math:`W`. The new columns copy the original features for the email group and contain zeros for controls. The flag stays in the last column.

In logistic regression without interactions, the email shifts every customer’s log-odds of a visit by the same amount. The change in visit probability can vary in size, but its sign is the same for everyone.

Trees and neural networks can learn interactions without explicit product terms. With ``method="dummy"``, a tree that never splits on :math:`W` predicts zero uplift for every customer. With ``method="treatment_interaction"``, the tree can still split on a product such as :math:`x_1 \cdot w`.

.. _#single-model-with-multiple-treatments:
.. _multiple-treatments:

Single model with multiple treatments
=====================================

So far, we’ve kept things simple by comparing just two groups in the :ref:`Hillstrom experiment <#a-real-marketing-experiment-hillstrom>` — ``Mens E-Mail`` and ``No E-Mail``. The original experiment also included a third group, ``Womens E-Mail``. How can we use one S-learner to estimate the uplift of each email?

.. carousel::
   :local:

   .. _#how-can-one-model-compare-emails:
   .. _#s-learner-step-1:

   1. Bring back the third group
   -----------------------------

   Use all 64,000 customers. The men’s email (M) and the women’s email (W) share the No E-Mail control group.

   .. image:: ../../_static/images/user_guide/models/slearner54_multi1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Control 21,306, M 21,307, W 21,387.

   .. _#multi54-2:

   2. Encode the assignment
   ------------------------

   The two columns of the assignment matrix are the flags for M and W. A customer can receive only one email. Both flags are zero for controls.

   .. image:: ../../_static/images/user_guide/models/slearner54_multi2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Control (0,0), M (1,0), W (0,1).

   .. _#teach-one-model-about-all-three-options:
   .. _#s-learner-step-2:

   3. Train a single model
   -----------------------

   The classifier uses customer features and both flags to predict whether the customer visited within 14 days. Each row has one observed outcome.

   .. image:: ../../_static/images/user_guide/models/slearner54_multi3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Fit on X and the two email flags with target Y.

   .. _#what-changes-for-the-same-customer:
   .. _#s-learner-step-3:

   4. Predict three scenarios
   --------------------------

   Keep the customer’s features fixed and change only the flags. The probabilities in this and the next two slides are illustrative.

   .. image:: ../../_static/images/user_guide/models/slearner54_multi4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Control 10%, M 18%, W 13%.

   .. _#multi54-5:

   5. Estimate both effects
   ------------------------

   Subtract the same 10% no-email prediction from each email prediction. For this customer, the men’s email has the larger estimated uplift.

   .. image:: ../../_static/images/user_guide/models/slearner54_multi5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: M +8 pp, W +3 pp.

   .. _#how-close-is-the-tree-to-the-truth:
   .. _#s-learner-step-4:

   6. Choose the best option
   -------------------------

   To maximize visits at equal cost, choose the largest positive uplift. If neither email improves on no email, send nothing.

   .. image:: ../../_static/images/user_guide/models/slearner54_multi6.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Customers 1, 2 and 3 get M, W and no email respectively.

Putting it all together
-----------------------

.. image:: ../../_static/images/user_guide/models/solo_multi51.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Fit once and subtract the no-email prediction from each email prediction.

.. hint::

   Pass one treatment label per customer to :doc:`SLearner </api/models/SLearner>` and set ``control="No E-Mail"`` when using the Hillstrom labels. The model creates the flags. ``predict(X)`` returns one uplift column per email in ``treatment_labels_`` order.

.. _#solo_model-when-to-use:

When should you use an S-learner?
=================================

Try an S-learner when groups share patterns or one group is small. One model can use all the rows, but regularization can shrink a weak treatment signal toward zero. If the model ignores assignment, every estimated effect is zero.

.. _solo-model-migration:
.. _migrating-from-solomodel:

In older scikit-uplift examples, you may see our original S-learner, ``SoloModel``. In 0.8.0, we introduced ``SLearner`` to match the name used in the causal inference literature. It still fits a single model, even when you compare several offers.

:ref:`Migrating from SoloModel to SLearner <migrate-to-slearner>`

.. _#solo_model-examples:
.. _examples-using-sklift-models-solomodel:

Python examples
===============

Fit SLearner on two equally likely Hillstrom arms, men’s email and no email. The five numbers are estimated changes in visit probability in percentage points for the first five held-out customers. All seven model examples use the same split (scikit-uplift 0.9.0 or later).

.. code-block:: python

   from sklearn.model_selection import train_test_split
   from sklearn.tree import DecisionTreeClassifier
   from sklift.datasets import fetch_hillstrom
   from sklift.models import SLearner

   X, y, arm = fetch_hillstrom(target_col="visit", return_X_y_t=True)
   keep = arm.isin(["Mens E-Mail", "No E-Mail"])
   X = X.loc[keep, ["recency", "history"]]
   w = (arm[keep] == "Mens E-Mail").astype(int)
   train, test = train_test_split(X.index, test_size=0.3, random_state=42)

   classifier = DecisionTreeClassifier(
       max_depth=4, min_samples_leaf=200, random_state=42
   )
   model = SLearner(classifier)
   model.fit(X.loc[train], y.loc[train], w.loc[train])
   uplift = model.predict(X.loc[test]).reshape(-1)
   print((100 * uplift[:5]).round(2))

**Run the full notebooks**

:doc:`Which customers should receive an SMS? </tutorials/retailhero-uplift-models>` · :doc:`Russian version </tutorials/retailhero-uplift-models-ru>`
   Compare how SLearner and four other models rank customers by predicted uplift in the X5 RetailHero campaign.

:doc:`How does each email affect website visits? </tutorials/multi-treatment-uplift>`
   Fit one model to all three groups in the Hillstrom experiment and compare each email with no email.

:doc:`What explains one customer’s uplift prediction? </tutorials/uplift-model-shap-values>`
   Use SHAP to see how much past spending and other features contribute to the uplift predicted by SLearner.

What if each group had its own model? That’s the idea behind the :doc:`T-learner <two_models>`.

References
==========

1️⃣ Lo, Victor. (2002). `The True Lift Model <https://doi.org/10.1145/772862.772872>`__\  - A Novel Data Mining Approach to Response Modeling in Database Marketing. SIGKDD Explorations. 4. 78-86.

2️⃣ Künzel et al. (2019). `Metalearners for estimating heterogeneous treatment effects using machine learning <https://pmc.ncbi.nlm.nih.gov/articles/PMC6410831/>`__\ .
