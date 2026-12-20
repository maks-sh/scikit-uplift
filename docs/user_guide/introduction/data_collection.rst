.. _data-collection:

***********************************
Data collection for uplift modeling
***********************************

.. meta::
    :description:
        Collect training data for uplift modeling by randomly assigning customers to
        treatment and control groups and recording outcomes for both groups.

A customer buys coffee after receiving a message about a discount.
Would they have bought it anyway? We can observe only one outcome per
customer. To estimate the effect of the message, run a randomized
experiment and record purchases in **both the treatment and control groups**.

The following five steps show how to collect training data for uplift
modeling, run a randomized experiment, and use the trained model in your
next campaign.

.. carousel::
    :local:

    1. Draw a random sample
    =======================

    A store has 10,000 customers who qualify for a coffee discount. It
    randomly picks 2,000 for an experiment. Each customer has the same
    chance of being picked, whatever their past shopping habits.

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

    Now focus only on the **2,000 customers selected for the experiment in step 1**.
    Randomly choose 1,000 to receive a message about the discount (treatment).
    The other 1,000 receive no message (control). All 2,000 get the same discount.

    .. container:: campaign-flow collection-sample

        **From step 1** **Random assignment**

        .. container:: campaign-row collection-split

            **Selected** 2,000 customers

            * **Treatment** 1,000 customers

              **Send a message** Same discount

            * **Control** 1,000 customers

              **No message** Same discount

        .. container:: campaign-total

            Track coffee purchases in both groups over the same seven days.

    **One of the biggest disadvantages of uplift modeling** is the upfront
    cost of collecting training data. Before the store can train its first
    model, it needs to send messages to 1,000 randomly chosen customers.
    Getting stakeholders to fund this experiment can be the hardest part.

    3. Train the uplift model
    =========================

    Create one row for each of the 2,000 customers, including those who
    did not buy coffee. Record their shopping history **before the
    experiment**, their assigned group and whether they bought coffee
    that week.

    .. container:: campaign-flow collection-sample

        **From step 1** **Purchases within seven days**

        .. container:: campaign-row collection-split

            **Selected** 2,000 customers

            * **Treatment** Received a message

              **130 buyers** 130/1,000 = 13%

            * **Control** No message

              **100 buyers** 100/1,000 = 10%

        .. container:: campaign-total collection-training

            **2,000 training rows** History, group, purchase

            **Uplift model** Estimated effect of a message

    The average uplift is **13% − 10% = 3 percentage points**. Train the
    model on individual customer records to estimate how the effect
    varies with shopping history.

    .. _run-the-next-campaign:

    4. Prepare the next campaign
    ============================

    After the seven-day experiment, the store reviews its original list of
    10,000 customers. Under the store's **cooldown** rule, anyone who
    received the last message skips the next campaign.

    .. container:: campaign-flow collection-eligibility

        **From step 1** **Who can receive the next message?**

        .. container:: campaign-row

            **10,000** customers

            * **1,000** Treatment
            * **1,000** Control
            * **8,000** Outside the experiment

            .. container:: collection-status

                **1,000 on cooldown** Skip this campaign

                **9,000 eligible** 1,000 + 8,000

    The 1,000 customers in the control group had the same discount but
    received no message. They can join the 8,000 who were outside the
    experiment. That leaves **9,000 eligible customers**.

    5. Apply the uplift model
    =========================

    Draw a new random sample of 1,000 from **all 9,000 eligible customers
    in step 4**. The remaining 8,000 may include customers from the original
    control group. Score these 8,000 and select the 2,000 with the highest
    predicted uplift. In each sample, randomly choose half to get a message.

    .. container:: campaign-flow collection-next

        **From step 4** **Random assignment within each sample**

        .. container:: campaign-row collection-split

            **9,000 eligible** customers

            * **1,000** Chosen at random

              * **Treatment** 500 get a message
              * **Control** 500 get no message

            * **Top 2,000** of 8,000 scored

              * **Treatment** 1,000 get a message
              * **Control** 1,000 get no message

        .. container:: campaign-total

            **1,500** get a message

            **1,500** in the control groups

            **6,000** scored but not selected

    **Why keep a random sample?** Suppose the model gives occasional
    coffee buyers low scores. If they never get a message, how will we
    know whether it makes them more likely to buy? A random sample gives
    them a chance to take part. Use data from both samples to retrain the model.

    **Why still assign treatment at random?** Some customers would buy
    coffee anyway. Random assignment makes the two groups comparable.
    To estimate the effect of the message, subtract the control group's
    purchase rate from the treatment group's rate **in each sample**.

In every campaign, record how each customer was selected. If the offer or
audience changes, check that the model still works before using it again.

To see whether your uplift model brings in more buyers than random
targeting, :doc:`run an A/B test <../policies/ab_test>`.

References
==========

1️⃣ Verbeke, Wouter & Baesens, Bart & Bravo, Cristián. (2018). Profit Driven Business Analytics: A Practitioner's Guide to Transforming Big Data into Added Value.
