Treatment policies
******************

An :doc:`uplift model <../models/index>` estimates how much each action changes an outcome. :doc:`Uplift metrics <../metrics/index>` help us evaluate those predictions. Which action should we take for each customer?

In the :ref:`Hillstrom experiment <#a-real-marketing-experiment-hillstrom>`, the store randomly assigned 64,000 customers to three groups. One group received a men’s merchandise email (M), another received a women’s merchandise email (W), and the third received no email.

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
      :alt: Same customers, different policies. Only the last rule uses the predictions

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

.. _policies-references:

References
==========

1️⃣ Athey & Wager (2021). `Policy Learning with Observational Data <https://doi.org/10.3982/ECTA15732>`__\ .
