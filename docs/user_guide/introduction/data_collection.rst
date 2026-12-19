**********************
Data collection
**********************

.. meta::
    :description:
        Collect training data for uplift modeling by randomly assigning customers to
        treatment and control groups and recording outcomes for both groups.

A customer buys coffee after receiving a message about a discount.
Would they have bought it anyway? We can observe only one outcome per
customer. To estimate the effect of the message, run a randomized
experiment and record purchases in **both the treatment and control groups**.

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

            * **Control** 1,000 customers

              **No message** Same discount

            * **Treatment** 1,000 customers

              **Send a message** Same discount

        .. container:: campaign-total

            Track coffee purchases in both groups over the same seven days.

    To collect training data for its first uplift model, the store needs to
    decide at random who gets the message. Getting stakeholders to fund
    this experiment can be the hardest part of uplift modeling.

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

            * **Control** No message

              **100 buyers** 100/1,000 = 10%

            * **Treatment** Received a message

              **130 buyers** 130/1,000 = 13%

        .. container:: campaign-total collection-training

            **2,000 training rows** History, group, purchase

            **Uplift model** Estimated effect of a message

    The average uplift is **13% − 10% = 3 percentage points**. Train the
    model on individual customer records to estimate how the effect
    varies with shopping history.

    4. Run the next campaign
    ========================

    Draw a new random sample of 2,000 from 10,000 eligible customers.
    Score the remaining 8,000 with the uplift model and select the
    2,000 with the highest predicted uplift.

    .. container:: campaign-flow collection-next

        **Selection** **Random assignment within each sample**

        .. container:: campaign-row

            Random draw

            **Random sample** 2,000 customers

            * **Control** 1,000 get no message
            * **Treatment** 1,000 get a message

        .. container:: campaign-row

            Uplift model

            **Top scores** 2,000 customers

            * **Control** 1,000 get no message
            * **Treatment** 1,000 get a message

        .. container:: campaign-total

            **Random sample** Effect across eligible customers

            **Top scores** Effect on customers selected by the model

    Randomly decide who gets a message **within each sample**. Calculate
    uplift separately for each row of the diagram by subtracting the
    control group's purchase rate from the treatment group's rate.

    Keep records from both samples for retraining. The random sample
    helps you learn about customers the model might otherwise skip.

In every campaign, record how each customer was selected. If the offer or
audience changes, check that the model still works before using it again.

References
==========

1️⃣ Verbeke, Wouter & Baesens, Bart & Bravo, Cristián. (2018). Profit Driven Business Analytics: A Practitioner's Guide to Transforming Big Data into Added Value.
