.. _#t-learner-separate-models:
.. _two-models-approaches:
.. _twomodels:

T-learner (separate models)
***************************

A **T-learner** fits a separate outcome model for each group. To estimate uplift for one customer, subtract the control model’s prediction from the treatment model’s prediction for that same customer.

The T stands for **two**. In the :ref:`Hillstrom example <#a-real-marketing-experiment-hillstrom>`, one model learns from ``Mens E-Mail`` and the other from ``No E-Mail``. The :doc:`S-learner <solo_model>` uses the assignment :math:`W` as a feature. The T-learner uses it to split the training rows.

.. _#two-independent-models:

Two independent models
======================

How much would sending the email change the probability of a visit? With **independent models**, each classifier learns from its own group and makes predictions on its own. In the diagrams, :math:`0` denotes control and :math:`1` denotes email. Each prediction is a visit probability.

.. carousel::
   :local:

   .. _#tl55-0:

   1. Read the training data
   -------------------------

   Each row describes one customer. :math:`\mathbf X` holds features recorded before assignment, :math:`\mathbf W` identifies the group and :math:`\mathbf Y` records a visit within 14 days. Here are four example rows.

   .. image:: ../../_static/images/user_guide/models/tlearner55_0.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Each row links features X to email assignment W and visit Y. Rows 1 and 3 received email. Rows 1 and 4 visited.

   .. _#tl55-1:

   2. Split the rows by assignment
   -------------------------------

   Follow the row numbers. Customers 1 and 3 were assigned to Mens E-Mail. Customers 2 and 4 were assigned to No E-Mail. Once we split the rows, we can leave out :math:`W`.

   .. image:: ../../_static/images/user_guide/models/tlearner55_1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The email group contains rows 1 and 3 with visit labels 1 and 0. Control rows 2 and 4 have labels 0 and 1.

   .. _#tl55-2:

   3. Fit two independent models
   -----------------------------

   Each classifier learns from its own group’s features and visit labels. The email group has :math:`p` rows and the control group has :math:`q`.

   .. image:: ../../_static/images/user_guide/models/tlearner55_2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Model 1 learns from p email recipients and model 0 from q controls. Each uses its own group’s features and visits.

   .. _#tl55-3:

   4. Score the same customer twice
   --------------------------------

   Pass exactly the same features to both models. For a customer whose last order was three months ago, each model estimates the probability of a visit under its own scenario.

   .. image:: ../../_static/images/user_guide/models/tlearner55_3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Both visit models receive the same features for customer i, whose last purchase was three months ago.

   .. _#tl55-4:

   5. Subtract the control prediction
   ----------------------------------

   Suppose the email model predicts 18% and the control model predicts 10%. The estimated uplift is 8 percentage points. These predictions are illustrative.

   .. image:: ../../_static/images/user_guide/models/tlearner55_4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The predicted visit rate is 18% with email and 10% without, an increase of 8 percentage points.

   .. _#tl55-5:

   6. Score the full audience
   --------------------------

   Both classifiers receive the same :math:`m` rows in the same order. Subtract the control probabilities row by row to get one uplift estimate per customer.

   .. image:: ../../_static/images/user_guide/models/tlearner55_5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Both models score the same m rows. Subtracting the control predictions row by row gives m uplift estimates.

Putting it all together
-----------------------

.. figure:: ../../_static/images/user_guide/models/TwoModels_vanila.png
   :align: center
   :width: 100%
   :class: intro-art
   :alt: The T-learner fits one model on treated customers and one on controls.

   Training uses separate rows for the email model (T) and control model (C). Both models then predict visits for the same test customers.

.. hint::

   :doc:`TLearner </api/models/TLearner>` fits independent models by default with ``method="vanilla"``. For a spending outcome, use a regressor. The difference is then measured in currency.

.. _#two-dependent-models:

Two dependent models
====================

**Dependent data representation (DDR)** is an optional variant for one treatment and one control group. If the email group is small, the control model’s prediction can help the email model. See :ref:`how the email model uses this extra feature <#tl55-10>` in step 5.

.. carousel::
   :local:

   .. _#tl55-6:

   1. Choose which model to fit first
   ----------------------------------

   Keep the same split. We’ll start with the control group so the email model can use a prediction from the control model.

   .. image:: ../../_static/images/user_guide/models/tlearner55_6.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The control model trains first on rows 2 and 4. The email model trains next on rows 1 and 3.

   .. _#tl55-7:

   2. Fit the control model
   ------------------------

   Train on the No E-Mail rows only. The target is still a website visit within 14 days.

   .. image:: ../../_static/images/user_guide/models/tlearner55_7.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The control classifier uses d features and observed visits for the q customers who received no email.

   .. _#tl55-8:

   3. Score the email group
   ------------------------

   Apply the control model to customers assigned to Mens E-Mail. It estimates their visit probabilities without an email. The numbers here are illustrative.

   .. image:: ../../_static/images/user_guide/models/tlearner55_8.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The control model estimates a 10% chance of visiting without email for customer 1 and 6% for customer 3.

   .. _#tl55-9:

   4. Add the prediction as a feature
   ----------------------------------

   Append each probability to the matching customer’s row. The new column is a prediction. The target remains the visit we observed.

   .. image:: ../../_static/images/user_guide/models/tlearner55_9.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Rows 1 and 3 gain an extra feature, the no-email predictions 10% and 6%. Their visit labels remain 1 and 0.

   .. _#tl55-10:

   5. Fit the email model
   ----------------------

   Train on the extended email-group matrix. Each row now has the original :math:`d` features and one extra probability. Here :math:`p` counts customers in the email group.

   .. image:: ../../_static/images/user_guide/models/tlearner55_10.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Fit the email model on p rows with d customer features and one predicted no-email probability per row.

   .. _#tl55-11:

   6. Use both models in sequence
   ------------------------------

   For a new customer, predict the no-email probability first. Pass it to the email model alongside the original features, then subtract it from the email prediction.

   .. image:: ../../_static/images/user_guide/models/tlearner55_11.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The control model predicts 10%. The email model uses that prediction as an input and returns 18%, so uplift is +8 percentage points.

Putting it all together
-----------------------

.. figure:: ../../_static/images/user_guide/models/TwoModels_ddr_control.png
   :align: center
   :width: 100%
   :class: intro-art
   :alt: The treatment model uses the control model's prediction as an extra feature.

   Train the control model first. Its predictions become an extra input to the email model during both training and prediction.

You can also train the email model first. Whichever model you train first, subtract the control prediction from the email prediction.

.. hint::

   For one treatment and a control, :doc:`TLearner </api/models/TLearner>` supports ``method="ddr_control"`` (control first) and ``method="ddr_treatment"`` (treatment first).

.. _#multiple-treatments-independent:

Multiple treatments
===================

.. _#which-groups-should-we-compare:
.. _#t-learner-step-1:
.. _#which-rows-train-each-tree:
.. _#t-learner-step-2:
.. _#what-do-the-three-models-predict:
.. _#t-learner-step-3:
.. _#how-reliable-are-the-two-differences:
.. _#t-learner-step-4:

With both emails in Hillstrom, we train **three independent models** for ``Mens E-Mail`` (M), ``Womens E-Mail`` (W) and ``No E-Mail`` (C). For the same customer, compare each email with the same no-email prediction. We reuse the illustrative probabilities from the S-learner example.

.. image:: ../../_static/images/user_guide/models/tlearner55_multi.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: No email 10%, Mens 18% (+8 pp), Womens 13% (+3 pp).

.. hint::

   With ``method="vanilla"``, set ``control="No E-Mail"`` for the Hillstrom labels. :doc:`TLearner </api/models/TLearner>` returns one column per email from ``predict(X)``, in ``treatment_labels_`` order.

:download:`View the original three-model training and prediction diagram <../../_static/images/TwoModels_multiple_treatments.png>`

.. _migrating-from-twomodels:
.. _two-models-migration:

Why did we replace TwoModels with TLearner?
-------------------------------------------

With one treatment and one control group, we fit two models. In Hillstrom, we fit three, one for each email and one for no email. In general, K treatments plus a control group require K + 1 independent models. That’s why scikit-uplift introduced ``TLearner`` in 0.8.0.

:ref:`Migrating from TwoModels to TLearner <migrate-to-tlearner>`

.. _#when-to-use-a-t-learner:

When should you use a T-learner?
================================

Try a T-learner when each group has enough data and the same feature may matter differently across groups. For example, recent purchases may predict visits more strongly without an email. If one group is small, compare against an S-learner that can share information across groups.

**How can two small errors reverse the decision?** Suppose we know the true visit probabilities in a hypothetical example. Each model misses by just two percentage points, in opposite directions.

.. image:: ../../_static/images/user_guide/models/tlearner55_errors.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: True uplift +3 pp, estimated uplift −1 pp.

The true uplift is +3 percentage points, but the models predict −1. A rule that sends email only for positive uplift would skip this customer. Check calibration in each group and evaluate uplift on held-out randomized data.

.. _#two_models-examples:
.. _examples-using-sklift-models-twomodels:

Python examples
===============

Fit TLearner on two equally likely Hillstrom arms, men’s email and no email. The five numbers are estimated changes in visit probability in percentage points for the first five held-out customers. All seven model examples use the same split (scikit-uplift 0.9.0 or later).

.. code-block:: python

   from sklearn.model_selection import train_test_split
   from sklearn.tree import DecisionTreeClassifier
   from sklift.datasets import fetch_hillstrom
   from sklift.models import TLearner

   X, y, arm = fetch_hillstrom(target_col="visit", return_X_y_t=True)
   keep = arm.isin(["Mens E-Mail", "No E-Mail"])
   X = X.loc[keep, ["recency", "history"]]
   w = (arm[keep] == "Mens E-Mail").astype(int)
   train, test = train_test_split(X.index, test_size=0.3, random_state=42)

   classifier = DecisionTreeClassifier(
       max_depth=4, min_samples_leaf=200, random_state=42
   )
   model = TLearner(classifier)
   model.fit(X.loc[train], y.loc[train], w.loc[train])
   uplift = model.predict(X.loc[test]).reshape(-1)
   print((100 * uplift[:5]).round(2))

**Run the full notebooks**

:doc:`How do I evaluate a CausalML T-learner? </tutorials/evaluate-causalml-econml>`
   Use the predicted change in visit probability to calculate Uplift@10%, Qini and AUUC on Hillstrom.

:doc:`Which customers should receive an SMS? </tutorials/retailhero-uplift-models>` · :doc:`Russian version </tutorials/retailhero-uplift-models-ru>`
   Compare how independent and dependent models rank customers by predicted uplift in the X5 RetailHero campaign.

:doc:`How does each email affect website visits? </tutorials/multi-treatment-uplift>`
   Compare both emails with the same control group, then try both DDR methods for the women’s email versus no email.

:doc:`What explains one customer’s uplift prediction? </tutorials/uplift-model-shap-values>`
   Use SHAP to explain the difference between the predicted probabilities of a visit with and without an email.

Could we use the difference between observed outcomes and model predictions to learn treatment effects? That’s the idea behind the :doc:`X-learner <x_learner>`.

References
==========

1️⃣ Betlei, Artem & Diemert, Eustache & Amini, Massih-Reza. (2018). `Uplift Prediction with Dependent Feature Representation in Imbalanced Treatment and Control Conditions <https://doi.org/10.1007/978-3-030-04221-9_5>`__\ : 25th International Conference, ICONIP 2018, Siem Reap, Cambodia, December 13–16, 2018, Proceedings, Part V. 10.1007/978-3-030-04221-9_5.

2️⃣ Zhao, Yan & Fang, Xiao & Simchi-Levi, David. (2017). `Uplift Modeling with Multiple Treatments and General Response Types <https://doi.org/10.1137/1.9781611974973.66>`__\ . 10.1137/1.9781611974973.66.

3️⃣ Künzel et al. (2019). `Metalearners for estimating heterogeneous treatment effects using machine learning <https://pmc.ncbi.nlm.nih.gov/articles/PMC6410831/>`__\ .
