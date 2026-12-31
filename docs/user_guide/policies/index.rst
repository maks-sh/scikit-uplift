******************
Treatment policies
******************

.. meta::
    :description:
        Choose a treatment for each customer, share a campaign budget and
        compare policies on a randomized test sample.

Would choosing an email for each customer bring more visitors to a
website than sending everyone the same email?

An uplift model estimates how much each email would change a customer's
chance of visiting. A **treatment policy** turns those estimates into a
decision. For example, send the email with the largest positive uplift,
or send nothing if neither email helps.

In the :doc:`Hillstrom tutorial </tutorials/multi-treatment-uplift>`,
we compare this rule with sending everyone email A, the better of the two
emails on the training set. We evaluate both rules on the same 19,200
customers held out of training.

.. figure:: ../../_static/images/user_guide/policy_comparison.svg
    :align: center
    :width: 680px
    :alt: The personalized rule recommends A for 10,669 customers and B for 8,531, with an estimated visit rate of 18.36%. Sending A to all 19,200 customers gives an estimated 18.52%.

    The bars show how many customers would receive A or B under each rule.
    The percentages are doubly robust estimates of the visit rate.

The personalized rule recommended B for 8,531 customers. Its estimated
visit rate was **0.16 percentage points lower**. The paired 95% interval for
the difference was −1.03 to +0.68 percentage points, so this test does
not show that personalization improves on sending everyone A.

.. toctree::
   :maxdepth: 1
   :caption: Contents

   ../metrics/policy
   ../metrics/budget
   ../metrics/validation
   ./ab_test

References
==========

1️⃣ Athey & Wager (2021). `Policy Learning with Observational Data <https://doi.org/10.3982/ECTA15732>`__.
