.. _introduction:

*************************
What is uplift modeling?
*************************

.. meta::
    :description:
        Estimate how much an email changes the chance of a purchase. Use a T-learner to
        decide who should get the next 100 emails.

A retailer can send 100 emails. Should it contact the customers most likely to buy? Some
of them may buy anyway.

A **response model** estimates the chance of a purchase after an email. **Uplift
modeling** estimates how much sending the email changes that chance compared with sending
nothing. We want to know where the same 100 emails would bring in the most extra buyers.

What does a three-point increase mean?
======================================

Imagine an experiment with 2,000 customers. The retailer randomly assigns half to receive
an email (treatment) and half to receive no email (control). Both groups see the same
prices. The outcome is whether a customer buys within a week. All numbers here are
illustrative.

Of the 1,000 customers assigned an email, 130 buy. Of the 1,000 controls, 100 buy.

* The estimated uplift is **13% − 10% = 3 percentage points** (pp).
* Relative to the control rate, the increase is **3 / 10 = 30%**.

If the effect carries over, we expect **30 extra buyers per 1,000 emails** compared with
sending none. We cannot point to 30 people who bought because of the email. We observe
each person under only one assignment.

Who gets the next 100 emails?
===============================

Split the same experiment by purchase history **before** assignment. In each row, 500
customers got an email and 500 did not.

.. list-table::
   :header-rows: 1

   * - Buyers
     - No email
     - Email
     - Uplift
   * - Regular
     - 16%
     - 17%
     - +1 pp
   * - Occasional
     - 4%
     - 9%
     - +5 pp

Ranking by response puts regular buyers first (17% versus 9%). Ranking by uplift puts
occasional buyers first. If these estimates hold, sending 100 emails to occasional buyers
adds about **five buyers** instead of **one**. The overall average hides this difference
in effects.

Fit a T-learner
===============

Recreate the four groups above, with one row per customer. The only feature is past
buying frequency (0 for regular, 1 for occasional). Each block of 500 rows uses the
purchase count from one cell of the table.

.. code-block:: python

    import numpy as np
    from sklearn.tree import DecisionTreeClassifier
    from sklift.models import TLearner

    X = np.repeat([0, 0, 1, 1], 500).reshape(-1, 1)
    treatment = np.repeat([0, 1, 0, 1], 500)
    buyers = [80, 85, 20, 45]
    y = np.concatenate([np.arange(500) < n for n in buyers]).astype(int)

    model = TLearner(DecisionTreeClassifier(max_depth=1))
    model.fit(X, y, treatment)
    uplift = model.predict(np.array([[0], [1]]))[:, 0]
    print(uplift.round(2))  # [0.01 0.05]

``fit`` trains one tree per arm. For each input row, ``predict`` subtracts the no-email
probability from the email probability. The single column holds the estimated changes for
regular and occasional buyers, in that order.

Would the ranking work again?
==============================

The trees reproduce the training table. To test the ranking, set aside customers from a
randomized experiment before training. Rank them using only pre-treatment features. Among
the top 100, compare the purchase rates of those assigned email and those assigned no
email. With equal assignment chances this estimates uplift for the selected group. A
small group can give a noisy estimate.

The same question arises in health care and education. Would a reminder increase
appointment attendance? Would an offer of tutoring increase course completion? In each
case, define what happens without the intervention and measure both groups over the same
period.

Next, :doc:`compare targeting models <comparison>` or explore :doc:`how uplift models
work <../models/index>`. The :doc:`Quick Start </quick_start>` shows how to score a
ranking. For real data, the :doc:`Hillstrom tutorial </tutorials/x-learner-hillstrom>`
studies website visits after an email.

.. toctree::
   :maxdepth: 2
   :caption: Contents

   ./comparison
   ./cate
   ./clients
   ./data_collection
