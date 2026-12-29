.. _introduction:

*************************
What is uplift modeling?
*************************

.. meta::
    :description:
        Use the Hillstrom email experiment and a T-learner to estimate how much sending
        an email changes the chance of a website visit.

A retailer can send 100 emails. Should it contact the customers most likely to visit its
website? Some of them may visit anyway.

A **response model** estimates the chance of a visit after an email. **Uplift modeling**
estimates how much sending the email changes that chance compared with sending nothing.
The goal is to attract as many **additional visitors** as possible with those 100 emails.

.. _what-does-a-three-point-increase-mean:

How much did the email change the visit rate?
==============================================

In the :ref:`Hillstrom experiment <#hillstrom>`, 64,000 customers were randomly assigned
to one of three groups. One received an email promoting men's merchandise, one received
an email promoting women's merchandise and one received no email. A customer counts once
if they visited the website at least once in the following two weeks (``visit = 1``). No
purchase was required.

Start with one decision. Should we send the men's merchandise email or send nothing? We
leave out the 21,387 customers assigned the other email.

* **Email** (``Mens E-Mail``). 3,894 of 21,307 customers visited (18.28%).
* **Control** (``No E-Mail``). 2,262 of 21,306 customers visited (10.62%).

The estimated uplift is **18.28% − 10.62% = 7.66 percentage points** (pp). Relative to
the control rate, that is about a 72% increase. If this effect carries over to a similar
audience, we expect about **77 additional visitors per 1,000 emails**. We cannot identify
which people visited because of the email.

Who gets the next 100 emails?
===============================

Use one fact known before the experiment. How many months had passed since the customer's
last purchase (``recency``)? Split the previous year into two halves. Each cell shows
visitors divided by customers in that group.

.. list-table::
   :header-rows: 1

   * - Months
     - 1–6
     - 7–12
   * - No email
     - | 12.53%
       | 1,529/12,204
     - | 8.05%
       | 733/9,102
   * - Email
     - | 20.68%
       | 2,511/12,142
     - | 15.09%
       | 1,383/9,165
   * - Uplift
     - +8.15 pp
     - +7.04 pp

Both rankings put recent buyers first. Their visit rate after an email is higher, and so
is their estimated uplift. For 100 emails the estimates suggest about **eight extra
visitors versus seven**. The difference could be sampling noise. See :doc:`how uncertain
it is <cate>` before choosing a group.

.. note::

   **When can the rankings disagree?** Consider a separate, made-up example. An email
   raises the visit rate from 16% to 17% in group A and from 4% to 9% in group B.
   Response favors A (17% versus 9%). Uplift favors B (+5 versus +1 pp). With equal group
   sizes the overall rate rises from 10% to 13%. That is +3 pp, a 30% relative increase,
   or 30 expected extra visitors per 1,000 emails.

Fit a T-learner
===============

Load the experiment and keep the two groups in our comparison. Each row represents one
customer. The only feature is 0 for a purchase 1–6 months ago and 1 for a purchase 7–12
months ago.

.. code-block:: python

    import numpy as np
    from sklearn.tree import DecisionTreeClassifier
    from sklift.datasets import fetch_hillstrom
    from sklift.models import TLearner

    data = fetch_hillstrom(target_col="visit")
    keep = data.treatment.isin(["Mens E-Mail", "No E-Mail"])
    X = (data.data.loc[keep, ["recency"]] > 6).astype(int).to_numpy()
    y = data.target[keep].to_numpy()
    treatment = (data.treatment[keep] == "Mens E-Mail").astype(int).to_numpy()

    model = TLearner(DecisionTreeClassifier(max_depth=1))
    model.fit(X, y, treatment)
    uplift = model.predict(np.array([[0], [1]]))[:, 0]
    print((100 * uplift).round(2))  # [8.15 7.04]

``fit`` trains one tree per arm. Each tree can split once. For the same input,
``predict`` subtracts the control probability from the email probability. Multiplying by
100 gives the two estimates in percentage points, recent buyers first.

Would the ranking work again?
==============================

These trees reproduce the full table. We have yet to test a targeting rule. For a new
experiment, reserve a test sample before training. Fix the rule and budget, rank the
held-out customers using pre-treatment features and compare email and control visit rates
among those selected. A small sample can give a noisy estimate.

The same reasoning applies to appointment reminders and offers of tutoring. Would more
people attend their appointments or complete a course because of the offer?

Explore :doc:`how uplift models work <../models/index>` and :doc:`how to evaluate a
ranking </quick_start>`. The :doc:`Hillstrom tutorial
</tutorials/multi-treatment-uplift>` brings back the second email and compares all three
actions.

.. toctree::
   :maxdepth: 2
   :caption: Contents

   ./comparison
   ./cate
   ./clients
   ./data_collection
