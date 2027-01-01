.. _#what-is-uplift-modeling:
.. _introduction:

What is uplift modeling?
************************

Uplift modeling is a machine learning approach to estimating the causal effect of a treatment on an outcome for different individuals or groups. It helps us decide whom to treat, rather than simply predict who is likely to respond.

In the :ref:`Hillstrom experiment <guide-hillstrom>`, sending the men’s email led to an estimated **77 extra website visitors per 1,000 emails** over two weeks. How can we tell how many would have visited anyway?

A **treatment**, also called an *intervention*, is an action we take, such as giving a patient a pill, sending a push notification or offering a discount. An **outcome** is what we measure afterward, such as whether the patient recovers or how much a customer spends. In machine learning, the outcome we want to predict is often called the *target variable*.

Why does this matter? Some patients recover without medication, and some customers make a purchase without receiving an offer. We want to understand how much our intervention actually changes the outcome. This helps us use limited resources where they can make the greatest difference.

To estimate a treatment effect in an experiment, we compare the same outcome across groups.

* A **treatment group** includes the participants assigned to receive the intervention being tested. If we test several interventions, each can have its own treatment group.
* The **control group** provides the baseline for comparison. Its members may receive no intervention, a placebo or the usual care.

.. _#treatment-assignment:

The process of deciding which group each participant belongs to is called **treatment assignment**. When chance determines which group each participant joins, we call it **random assignment**.

This is where **scikit-uplift**, a Python library for uplift modeling, comes in. It helps you estimate treatment effects and identify customers who are most likely to benefit from a treatment.

Let’s look at a real marketing experiment. The treatment is sending an email and the outcome is a visit to the retailer’s website.

.. _guide-hillstrom:

.. _#a-real-marketing-experiment-hillstrom:
.. _what-does-a-three-point-increase-mean:
.. _#how-much-did-the-email-change-the-visit-rate:

A real marketing experiment: Hillstrom
======================================

In the :ref:`Hillstrom experiment <#hillstrom>`, 64,000 customers were randomly assigned to three groups. The two treatment groups were sent emails promoting men’s merchandise (``Mens E-Mail``) or women’s merchandise (``Womens E-Mail``). The control group received no campaign email (``No E-Mail``). See `Hillstrom’s original challenge <https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html>`__\ .

We count each customer in their assigned group, even if they never opened the email. The outcome is whether they visited the website at least once in the following two weeks (``visit = 1``) or did not visit (``visit = 0``). No purchase was required.

.. container:: intro-wide

   .. image:: ../../_static/images/user_guide/introduction/ug_hillstrom_trial.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Of 64,000 customers, 2,262 of 21,306 in No E-Mail, 3,894 of 21,307 in Mens E-Mail and 3,238 of 21,387 in Womens E-Mail visited within two weeks. A check means visit = 1, no check means visit = 0.

.. container:: intro-narrow

   .. image:: ../../_static/images/user_guide/introduction/ug_hillstrom_trial_mobile.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Of 64,000 customers, 2,262 of 21,306 in No E-Mail, 3,894 of 21,307 in Mens E-Mail and 3,238 of 21,387 in Womens E-Mail visited within two weeks. A check means visit = 1, no check means visit = 0.

Random assignment lets us compare groups that are similar on average before the campaign. For more on designing experiments, see :doc:`Data collection for uplift modeling <data_collection>`.

.. _guide-training-data:

.. _#notation:

From customers to training data
===============================

For simplicity, let’s focus on two groups: ``Mens E-Mail`` and ``No E-Mail``.

.. carousel::
   :local:

   .. _#ml-data-1:

   1. Customer features
   --------------------

   We describe customer :math:`i` using :math:`d` features, also called covariates. Together, the values known before the campaign form a feature vector :math:`\mathbf{x}_i`.

   .. image:: ../../_static/images/user_guide/introduction/pen_symbol_data1.svg
      :align: center
      :width: 100%
      :class: intro-art intro-slide
      :alt: One customer, one vector — d features per customer

   .. _#ml-data-2:

   2. Two customers, two observations
   ----------------------------------

   For each customer, we record the treatment assignment :math:`w` and the observed outcome :math:`y`. Customer :math:`i` was sent an email but did not visit the website. Customer :math:`j` visited without receiving an email.

   .. image:: ../../_static/images/user_guide/introduction/assignment25.svg
      :align: center
      :width: 100%
      :class: intro-art intro-slide
      :alt: Customer i: email, no visit. Customer j: no email, visited.

   .. _#ml-data-3:

   3. From customers to a dataset
   ------------------------------

   Stack the feature vectors of :math:`n` customers to form the matrix :math:`\mathbf{X}`. Each column represents one of :math:`d` features. The vector :math:`W` records email assignments and the vector :math:`Y` records visits, in the same row order. Follow the highlighted rows across :math:`\mathbf{X}`, :math:`W` and :math:`Y` to find the same two customers.

   .. image:: ../../_static/images/user_guide/introduction/pen_symbol_data3.svg
      :align: center
      :width: 100%
      :class: intro-art intro-slide
      :alt: Highlighted rows i and j in X align with W and Y values (1, 0) and (0, 1), respectively.

.. _#how-do-we-measure-uplift:

How do we measure uplift?
=========================

Each row now tells us which group the customer was assigned to and whether they visited within two weeks. We can compare visit rates across the two groups.

* **Email** (``Mens E-Mail``). 3,894 of 21,307 customers visited (18.28%).
* **Control** (``No E-Mail``). 2,262 of 21,306 customers visited (10.62%).

.. image:: ../../_static/images/user_guide/introduction/ug_hillstrom_gap.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Two-week visits: 2,262 of 21,306 without email and 3,894 of 21,307 with email. The difference is 7.66 percentage points.

.. _#uplift-and-modeling:

The estimated uplift is **18.28% − 10.62% = 7.66 percentage points** (pp). Relative to the control group, this is an increase of approximately 72%. If we sent 1,000 emails to a similar audience, we would expect about **77 additional visitors**.

In business, the term *uplift* is often used to describe an increase in a metric, such as conversion rate, revenue or customer retention. In our example, because customers were randomly assigned to groups, we can interpret this difference as an estimate of the average causal effect of sending an email.

Notice that we have calculated uplift without building a single machine learning model. **So why do we need uplift modeling?**

.. _#who-gets-the-next-100-emails:
.. _#email-effect:

Does the email have the same effect on everyone?
================================================

Some customers may visit the website whether or not they receive an email. Others may visit only because of it, and some may even be discouraged by it. We explore these possibilities in :doc:`Four customer types <clients>`.

Can we see any differences in the effect of the email across groups? The Hillstrom feature ``recency`` tells us how many months had passed since each customer’s last purchase when the experiment began. Let’s use it to divide customers into two groups:

* Customers who made their last purchase 1–6 months ago.
* Customers who made their last purchase 7–12 months ago.

For each group, we can estimate uplift in exactly the same way as before.

.. image:: ../../_static/images/user_guide/introduction/ug_visit_recency.svg
   :align: center
   :width: 100%
   :class: intro-art intro-w520
   :alt: Visit rates without and with email. 1–6 months: 12.53% to 20.68% (+8.15 pp). 7–12 months: 8.05% to 15.09% (+7.04 pp).

The estimated uplift is higher among customers who purchased more recently (8.15 pp vs. 7.04 pp). However, the difference is small and could be due to chance. We cannot confidently conclude that the email works better for this group.

.. _#from-experiments-to-uplift-modeling:
.. _#uplift-modeling-vs-causal-inference:

Uplift modeling vs. causal inference
====================================

**Uplift modeling** is one application of **causal inference**, the study of how interventions affect outcomes. In the Hillstrom experiment, we estimated that sending the men’s email increased the two-week visit rate by **7.66 percentage points** on average. For which customers would the email increase the probability of a visit the most?

When the effect varies across groups, we say there are **heterogeneous treatment effects**. We looked for these differences by grouping customers by time since their last purchase. What if we also considered how much they spent, what they bought and where they shopped? Some groups might have too few customers for a reliable estimate.

In **causal machine learning (causal ML)**, we use methods such as decision trees to answer causal questions. Here, an uplift model learns from the experiment how the email’s effect varies with customer characteristics recorded before the campaign.

.. container:: intro-wide

   .. image:: ../../_static/images/user_guide/introduction/profile.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Illustrative customer who bought menswear online, last purchased three months ago and spent $245 last year. Predicted visit probability rises from 10% without email to 22% with email, an uplift of 12 percentage points.

.. container:: intro-narrow

   .. image:: ../../_static/images/user_guide/introduction/profile_mobile.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Illustrative customer who bought menswear online, last purchased three months ago and spent $245 last year. Predicted visit probability rises from 10% without email to 22% with email, an uplift of 12 percentage points.

What does a predicted uplift of **+12 percentage points** mean? For customers with similar characteristics, the model estimates that sending an email would increase the probability of visiting the website from 10% to 22%.

We can give each customer a prediction, but we can never observe what the same customer would have done both with and without the email.

.. hint::

   In the :doc:`Hillstrom data tutorial </tutorials/hillstrom-email-data-analysis>`, compare visit rates for each email with the no-email group before pooling the two email groups.

   .. _#fit-a-t-learner:

   To estimate uplift for each customer, :ref:`fit a T-learner on Hillstrom <#two_models-examples>`. It predicts visit probabilities with and without the email.

   .. _#would-the-ranking-work-again:

   Would the ranking work on new customers? :ref:`Set aside a test group <#which-rule-should-we-use>` before choosing whom to email.

Python examples
===============

Reproduce the two-week visit rates for the men’s email and the control group. Subtract the rates before rounding to estimate extra visits per 1,000 emails.

.. code-block:: python

   from sklift.datasets import fetch_hillstrom

   X, y, arm = fetch_hillstrom(target_col="visit", return_X_y_t=True)
   email, control = "Mens E-Mail", "No E-Mail"

   rates = y.groupby(arm).mean()
   gain = rates[email] - rates[control]
   print(f"With email: {rates[email]:.2%}")
   print(f"Without email: {rates[control]:.2%}")
   print(f"Uplift: {100 * gain:.2f} pp")
   print(f"Extra visitors per 1,000 emails: {1000 * gain:.0f}")

**Full notebook** · :doc:`Hillstrom data analysis </tutorials/hillstrom-email-data-analysis>`

How do the estimates for the whole audience and for a customer profile relate to the effect on one person? We’ll explore this in :doc:`ATE, CATE and ITE <cate>`.

References
==========

1️⃣ Hillstrom (2008). `MineThatData E-Mail Analytics and Data Mining Challenge <https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html>`__\ .

2️⃣ Gutierrez & Gérardy (2017). `Causal Inference and Uplift Modelling: A Review of the Literature <https://proceedings.mlr.press/v67/gutierrez17a.html>`__\ .

.. toctree::
   :maxdepth: 1
   :caption: Contents

   cate
   clients
   comparison
   data_collection
   evaluating-uplift-models
