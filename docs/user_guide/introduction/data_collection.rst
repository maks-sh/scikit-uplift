.. _data-collection:

***********************************
Data collection for uplift modeling
***********************************

.. meta::
    :description:
        Collect training data for uplift modeling by randomly assigning customers to
        treatment and control groups and recording outcomes for both groups.

Would a customer have visited the website without the email? We only see one
outcome per customer. In the :ref:`Hillstrom experiment <#hillstrom>`, 64,000 customers
were randomly assigned to one of two emails or no email. The outcome was at least
one website visit in the following two weeks (``visit``).

For a binary comparison, keep ``Mens E-Mail`` and ``No E-Mail`` (21,307 + 21,306 =
42,613 rows). Random assignment lets us compare these groups. It does not tell
us how the retailer chose the original 64,000 customers.

The five steps below use a **fictional retailer** planning two email campaigns.
The sample sizes, visit rates and rules are illustrative.

.. carousel::
    :local:

    1. Draw a random sample
    =======================

    The retailer draws 2,000 customers at random from 10,000 eligible customers.
    Everyone has a 20% chance of entering the experiment. This draw decides
    **who takes part**. Nobody has been assigned an email yet.

    .. container:: campaign-flow collection-draw

        **Customers** **Random selection**

        .. container:: campaign-row collection-split

            **10,000** eligible customers

            * **Selected** 2,000 customers

              **In the experiment**

            * **Remaining** 8,000 customers

              **Outside the experiment**

    .. _decide-who-gets-the-text:

    2. Decide who gets the message
    ==============================

    Within the sample, randomly assign 1,000 customers to email and 1,000 to
    no email. Each participant has a 50% chance of being assigned the email.
    This second draw decides **who is sent an email**.

    .. container:: campaign-flow collection-sample

        **From step 1** **Random assignment**

        .. container:: campaign-row collection-split

            **Selected** 2,000 customers

            * **Treatment** 1,000 customers

              **Send email** Treatment = 1

            * **Control** 1,000 customers

              **No email** Treatment = 0

        .. container:: campaign-total

            Track visits in both groups over the same two weeks.

    Budget for 1,000 emails before training the first model. Track website visits
    even when there is no email to click. Click logs alone would miss those visits.

    3. Train the uplift model
    =========================

    Keep one row for **every participant**, even if they never opened an email or
    visited the site. Use features recorded **before assignment**, such as months
    since the last purchase. Save the assigned group and the two-week visit
    indicator (1 for a visit, 0 for none).

    .. container:: campaign-flow collection-sample

        **From step 2** **Visits within two weeks**

        .. container:: campaign-row collection-split

            **Selected** 2,000 customers

            * **Treatment** Email

              **130 visitors** 130/1,000 = 13%

            * **Control** No email

              **100 visitors** 100/1,000 = 10%

        .. container:: campaign-total collection-training

            **2,000 rows** History, group, visit

            **Uplift model** Fit on training rows only

    The estimated change in visit rate is **13% − 10% = 3 percentage points**.
    Before fitting, :doc:`split the customers <../metrics/validation>`. Fit on
    training data, choose a model on a fixed validation set and save the test
    set for a final check. Keep both groups in each split.

    .. _run-the-next-campaign:

    4. Prepare the next campaign
    ============================

    After two weeks, the retailer checks the original list. Its **cooldown** rule
    skips anyone assigned the previous email for one campaign.

    .. container:: campaign-flow collection-eligibility

        **From step 1** **Who can get the next email?**

        .. container:: campaign-row

            **10,000** customers

            * **1,000** Treatment
            * **1,000** Control
            * **8,000** Outside the experiment

            .. container:: collection-status

                **1,000 on cooldown** Skip this campaign

                **9,000 eligible** 1,000 + 8,000

    The 1,000 controls can join the 8,000 customers outside the first experiment.
    That leaves **9,000 eligible customers**. Update their features before the
    next campaign.

    5. Apply the uplift model
    =========================

    Draw 1,000 people at random from all 9,000 to explore the whole audience.
    Score the remaining 8,000 and take the top 2,000 by predicted uplift.
    **Within each sample**, randomly assign half to email and half to no email.

    .. container:: campaign-flow collection-next

        **From step 4** **Random assignment within each sample**

        .. container:: campaign-row collection-split

            **9,000 eligible** customers

            * **1,000** Chosen at random

              * **Treatment** 500 get an email
              * **Control** 500 get no email

            * **Top 2,000** of 8,000 scored

              * **Treatment** 1,000 get an email
              * **Control** 1,000 get no email

        .. container:: campaign-total

            **1,500** assigned email

            **1,500** in the control groups

            **6,000** scored but not selected

    **Why keep a random sample?** Even customers with low scores can take part.
    The random sample lets us estimate the effect for all 9,000 eligible customers.
    The top 2,000 tell us about the people the model selected.

    **Why randomize again?** Some people would visit anyway. In each sample,
    compare the two-week visit rates with and without email. The 6,000 left
    out of the experiment are not controls.

**What should we log?** Save the campaign date, eligible audience and selection rules.
Record each customer's selection probability at each stage and the probability of
email if selected. In step 5, everyone has a 1,000/9,000 chance in the first draw.
For the rest, selection depends on rank. Record how you break ties. In either
sample the chance of email is 1/2.

**Before retraining**, check who the new model will score. Simply pooling the
samples gives high scores too much weight for the full audience. Use the random
sample or account for different selection probabilities. Check that each group
you want to reach had a :doc:`chance of both assignments <cate>`.

Does the model bring in more visitors than random targeting? :doc:`Run an A/B test
<../policies/ab_test>` with the same email budget for each rule.

References
==========

1️⃣ Verbeke, Wouter & Baesens, Bart & Bravo, Cristián. (2018). Profit Driven Business Analytics: A Practitioner's Guide to Transforming Big Data into Added Value.
