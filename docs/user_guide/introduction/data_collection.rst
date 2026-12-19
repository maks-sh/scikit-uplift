**********************
Data collection
**********************

.. meta::
    :description:
        Collect training data for uplift modeling by randomly assigning customers to
        treatment and control groups and recording outcomes for both groups.

A customer buys coffee after getting a text message. Would they have
bought it anyway? We can observe only one outcome per customer. To
estimate the effect of the text, run a randomized experiment and record
purchases in **both the treatment and control groups**.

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

              **In the experiment** Assign to a group

            * **Remaining** 8,000 customers

              **Outside the experiment** Skip this round

        .. container:: campaign-total

            Both groups will come from the 2,000 selected customers.

    2. Decide who gets the text
    ===========================

    Randomly split the sample into two equal groups. Send a text about
    the discount only to the treatment group. Everyone can buy coffee
    at the same price.

    .. container:: campaign-flow

        **Sample** **Random assignment**

        .. container:: campaign-row collection-split

            **2,000** customers

            * **Control** 1,000 customers

              **No text** Same discount

            * **Treatment** 1,000 customers

              **Send a text** Same discount

        .. container:: campaign-total

            Did each customer buy coffee within seven days?

    3. Train the uplift model
    =========================

    Record one row per customer. Include their shopping history **before
    the experiment**, their assigned group and whether they bought
    coffee that week. Keep the rows for customers who bought nothing.

    .. container:: campaign-flow

        **Sample** **Purchases within seven days**

        .. container:: campaign-row collection-split

            **2,000** customers

            * **Control** No text

              **100 buyers** 100/1,000 = 10%

            * **Treatment** Got a text

              **130 buyers** 130/1,000 = 13%

        .. container:: campaign-total collection-training

            **2,000 training rows** History, group, purchase

            **Uplift model** Estimated effect of a text

    The average uplift is **13% − 10% = 3 percentage points**. Train the
    model on individual customer records to estimate how the effect
    varies with shopping history.

    4. Run the next campaign
    ========================

    Start with 10,000 eligible customers again. First set aside 2,000 at
    random. Score the remaining 8,000 with the uplift model and select
    the 2,000 with the highest predicted uplift.

    .. container:: campaign-flow collection-next

        **Selection** **Random assignment within each sample**

        .. container:: campaign-row

            Random draw

            **Random sample** 2,000 customers

            * **Control** 1,000 get no text
            * **Treatment** 1,000 get a text

        .. container:: campaign-row

            Uplift model

            **Top scores** 2,000 customers

            * **Control** 1,000 get no text
            * **Treatment** 1,000 get a text

        .. container:: campaign-total

            **Random sample** Effect across eligible customers

            **Top scores** Effect on selected customers

    Randomly decide who gets a text **within each sample**. Compare the
    treatment and control purchase rates separately for each sample.

In each new campaign, collect data from both samples for retraining.
Record how each customer was selected. The random sample helps you
learn about customers the model might otherwise skip. If the offer or
audience changes, check that the model still works before using it again.

References
==========

1️⃣ Verbeke, Wouter & Baesens, Bart & Bravo, Cristián. (2018). Profit Driven Business Analytics: A Practitioner's Guide to Transforming Big Data into Added Value.
