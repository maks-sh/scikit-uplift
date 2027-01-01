Treatment policies
******************

An :doc:`uplift model <../models/index>` estimates how much each action changes an outcome. :doc:`Uplift metrics <../metrics/index>` help us evaluate those predictions. Which action should we take for each customer?

In the :ref:`Hillstrom experiment <#a-real-marketing-experiment-hillstrom>`, the store randomly assigned 64,000 customers to three groups. We label the men’s email **M** (``Mens E-Mail``), the women’s email **W** (``Womens E-Mail``) and the control group **no email** (``No E-Mail``). Here W labels one email. In the training data, the assignment variable :math:`W` records which of the three actions each customer received.

Now imagine the store is planning another campaign. The goal is to get as many customers as possible to visit the website within two weeks.

**Which email should we send to each customer, if any?**

A **treatment policy** is a rule that chooses an action for each customer using information available before treatment. For example, we could use the experiment to predict which email would increase each customer’s chance of visiting the most, and send nothing if neither email helps.

.. image:: ../../_static/images/user_guide/policies/hillstrom-policy.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Hillstrom assigned emails at random. In the next campaign, a personalized policy uses predicted effects to choose M, W or no email.

**Sending the same email to everyone is also a policy.** Here’s how four rules would treat the same three customers. Only the last one uses our model’s predictions.

.. container::
   :name: id1

   .. image:: ../../_static/images/user_guide/policies/policy91_rules.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The first three rules email nobody, send M to everyone or send W to everyone. The fourth uses predictions to choose M for customer 1, W for customer 2 and no email for customer 3.

How do we choose the best action for each customer? Would personalized emails bring more visitors than sending everyone the same email? What if our budget limits how many customers we can contact?

In this chapter, we’ll build a treatment policy, compare it with other rules using experimental data and decide how to spend a limited budget. Then we’ll validate the policy on fresh data and test it in a live campaign.

.. hint::

   Follow the :doc:`multi-treatment tutorial </tutorials/multi-treatment-uplift>` to choose between the two emails and no email. Compare the resulting policy with sending the same email to everyone.

.. toctree::
   :maxdepth: 1
   :caption: Contents

   choosing-a-treatment
   ../metrics/policy
   ../metrics/budget
   ../metrics/validation
   ab_test

Python examples
===============

Train a T-learner on 70% of Hillstrom customers. Count how many of the remaining 19,200 would receive each email under the learned policy. Requires scikit-uplift 0.9.0 or later.

.. code-block:: python

   import pandas as pd
   from sklearn.linear_model import LogisticRegression
   from sklearn.model_selection import train_test_split
   from sklearn.preprocessing import StandardScaler
   from sklift.datasets import fetch_hillstrom
   from sklift.models import TLearner

   X, y, arm = fetch_hillstrom(target_col="visit", return_X_y_t=True)
   control = "No E-Mail"
   train, test = train_test_split(X.index, test_size=0.3, random_state=42)
   features = ["recency", "history", "mens", "womens", "newbie"]
   scaler = StandardScaler()
   X_train = scaler.fit_transform(X.loc[train, features])
   X_test = scaler.transform(X.loc[test, features])
   model = TLearner(LogisticRegression(max_iter=1000, tol=1e-8), control=control)
   model.fit(X_train, y.loc[train], arm.loc[train])
   scores = pd.DataFrame(model.predict(X_test), index=test,
                         columns=model.treatment_labels_)
   from sklift.metrics import recommend_treatment

   actions = recommend_treatment(scores, control=control)

   counts = pd.Series(actions).value_counts()
   print(counts.reindex(model.outcome_labels_, fill_value=0))
   print("Customers:", len(actions))

**Full notebook** · :doc:`Multiple treatments on Hillstrom </tutorials/multi-treatment-uplift>`

.. _policies-references:

References
==========

1️⃣ Athey & Wager (2021). `Policy Learning with Observational Data <https://doi.org/10.3982/ECTA15732>`__\ .
