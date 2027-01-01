.. _#how-to-run-a-b-tests-with-uplift-models:
.. _response-vs-uplift-models-in-an-a-b-test:
.. _a-b-testing-response-and-uplift-models:
.. _ab-test-targeting-models:

How to run A/B tests with uplift models
***************************************

After :doc:`validating our uplift policy <../metrics/validation>` on historical data, we have one decision left. Should the store replace its response model for the next campaign?

An **A/B test of targeting policies** randomly assigns each eligible customer to a rule. Each rule chooses whom to email. Compare visits per eligible customer by dividing the number of visitors by the full size of each randomized group, including customers who received no email.

.. _#randomization:

What do we randomize?
=====================

In the original Hillstrom experiment, chance determined which email a customer received, if any. Now imagine a new campaign with just the men’s email (M). Chance determines **which model makes the decision**.

.. image:: ../../_static/images/user_guide/policies/policy-ab-design.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Hillstrom randomized emails. The new test randomizes which policy decides whether to send M.

.. _#response-vs-uplift-models:

Response vs. uplift models
==========================

For this **fictional follow-up**, we use a small audience and 50% coverage to make the arithmetic visible. We’ll return to the 25% limit when planning sample size.

.. carousel::
   :local:

   .. _#start-with-two-trained-models:

   1. Start with a new campaign
   ----------------------------

   Freeze both models. We have 400 customers and 200 emails. Count each customer who visits at least once within two weeks, regardless of whether they click an email link.

   .. image:: ../../_static/images/user_guide/policies/policy-ab-1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Freeze both models. We have 400 customers and 200 emails. Count each customer who visits at least once within two weeks, regardless of whether they click an email link.

   .. _#split-the-audience-before-scoring:

   2. Randomly assign customers to policies
   ----------------------------------------

   Assign 200 customers to each policy. Here each group has 100 regular and 100 occasional visitors. Random assignment need not balance these types exactly.

   .. image:: ../../_static/images/user_guide/policies/policy-ab-2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Assign 200 customers to each policy. Here each group has 100 regular and 100 occasional visitors. Random assignment need not balance these types exactly.

   .. _#score-customers-and-select-the-top-100:

   3. Rank customers within each group
   -----------------------------------

   The :doc:`response model <../introduction/comparison>` ranks by predicted visit probability after email. The uplift model ranks by the predicted increase due to email. In this example they put different people first.

   .. image:: ../../_static/images/user_guide/policies/policy-ab-3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The response model ranks by predicted visit probability after email. The uplift model ranks by the predicted increase due to email. In this example they put different people first.

   .. _#email-the-selected-customers:
   .. _#send-the-offer-to-the-selected-customers:

   4. Send the same email
   ----------------------

   Send M to the top 100 in each group. Keeping the email and coverage identical lets us isolate the effect of changing the ranking.

   .. image:: ../../_static/images/user_guide/policies/policy-ab-4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Send M to the top 100 in each group. Keeping the email and coverage identical lets us isolate the effect of changing the ranking.

   .. _#check-visit-rates-after-one-week:
   .. _#check-purchase-rates-after-one-week:
   .. _#what-if-we-count-only-recipients:

   5. Compare recipients only
   --------------------------

   Among recipients, 80 regular visitors in A and 20 occasional visitors in B visited. Did the response model win?

   .. image:: ../../_static/images/user_guide/policies/policy-ab-5.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Among recipients, 80 regular visitors in A and 20 occasional visitors in B visited. Did the response model win?

   .. _#where-did-the-regular-buyers-go:
   .. _#count-visits-without-email:

   6. Count visitors without email
   -------------------------------

   Look at the people each policy skipped. In B, 79 regular visitors came back without an email. In A, only 10 occasional visitors did.

   .. image:: ../../_static/images/user_guide/policies/policy-ab-6.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Look at the people each policy skipped. In B, 79 regular visitors came back without an email. In A, only 10 occasional visitors did.

   .. _#compare-the-full-groups:
   .. _#ab-test-full-groups:

   7. Compare the full groups
   --------------------------

   Add the visitors from both rows and divide by the original group size. B recorded nine more visitors with the same number of emails.

   .. image:: ../../_static/images/user_guide/policies/policy-ab-7.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Add the visitors from both rows and divide by the original group size. B recorded nine more visitors with the same number of emails.

.. _#what-does-this-a-b-test-measure:

Why do we compare all customers?
================================

A selected people who often visit anyway. B left those people out of the mailing, but their visits still count. Restricting the analysis to recipients breaks the randomized comparison.

An **intention-to-treat (ITT)** analysis keeps everyone in the group to which they were randomized. Let Y equal 1 for a visit and 0 otherwise. Divide by the full group sizes.

.. math::

   \widehat{\Delta}=\underbrace{\frac{\sum_{i\in B}Y_i}{N_B}}_{\text{Uplift}}-\underbrace{\frac{\sum_{i\in A}Y_i}{N_A}}_{\text{Response}}

.. warning::

   Customers below the cutoff are not a randomized control group. To measure the email’s effect among top-ranked customers, :doc:`randomize email versus no email <../introduction/data_collection>` within that audience.

The :doc:`RetailHero tutorial </tutorials/retailhero-uplift-models>` uses randomized messages to estimate this second effect with :doc:`uplift_at_k <../metrics/uplift-at-k>`.

.. container:: guide-details

   How can we check the random split?

   For independent 50/50 assignment, compare actual group counts with the planned ratio using a binomial test. Investigate a sample ratio mismatch (SRM) before interpreting results. Check assignment logs, duplicate IDs and missing outcomes. If the design fixes counts exactly, verify them directly.

   Check balance on pre-campaign features. A classifier that reliably predicts A or B on held-out customers warrants investigation. An ROC AUC near 0.5 alone cannot establish randomization.

.. _#significance:

Is the difference statistically significant?
============================================

At 50% coverage, the visit rate is 49.5% for B and 45% for A. The observed difference is +4.5 percentage points. A normal approximation for two independent proportions gives this 95% confidence interval.

.. image:: ../../_static/images/user_guide/policies/policy-ab-interval.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: 95% interval from −5.28 to +14.28 percentage points, including zero.

**We cannot declare a winner.** The data are compatible with both a loss and a gain from switching to B. They also do not establish that the policies are equivalent.

.. warning::

   This approximate Wald interval assumes independent customer outcomes. A shared email quota can link decisions across customers. Check the design with independent batches or simulations that rerun the ranking and cutoff.

.. container:: guide-details

   Calculate the interval

   Each group contributes one term to the variance of the difference. Take the square root of their sum to get the standard error (SE).

   .. math::

      \begin{aligned}
      v_A &= \frac{0.45(1-0.45)}{200} \\
      v_B &= \frac{0.495(1-0.495)}{200} \\
      \mathrm{SE} &= \sqrt{v_A+v_B}
      \end{aligned}

   .. math::

      0.045 \pm 1.96\,\mathrm{SE}

.. _#power:

How many customers do we need?
==============================

Plan sample size **before launch**. Return to the 25% limit from validation. Suppose both policies fill every slot. Assume the average causal effect of email among B’s selected customers is 2 percentage points higher than among A’s. This is a planning assumption, not the difference between observed recipient visit rates.

Let q be the share contacted by each policy. For each policy, average the email’s treatment effect over the customers it selects. Call these averages :math:`\bar{\tau}_A` and :math:`\bar{\tau}_B`. Both policies start from the same population without email, so that baseline cancels when we subtract their values.

.. math::

   V(\pi_B)-V(\pi_A)=q\,(\bar{\tau}_B-\bar{\tau}_A)

.. image:: ../../_static/images/user_guide/policies/policy-ab-power.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: At 25% coverage, a 2 pp difference in mean email effects translates to 0.5 pp overall.

Suppose A’s overall visit rate is 10%. To detect a rise to 10.5% with 80% power at a two-sided 5% significance level, plan for approximately **57,763 customers per group** (115,526 total). This assumes equal allocation, independent outcomes and one planned comparison.

.. image:: ../../_static/images/user_guide/policies/policy-coverage.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: At 10% → 356,335, 20% → 89,865, 25% → 57,763, 30% → 40,286, 50% → 14,751

Halving coverage from 20% to 10% roughly quadruples the sample size. This calculation holds the 2-point advantage fixed. In practice, changing the cutoff also changes who receives an email and how much they benefit.

.. container:: guide-details

   Calculate sample size in Python

   The minimum detectable effect (MDE) is 0.005. Use the pooled rate for the null variance and the planned rates for the alternative.

   .. code-block:: python

      from math import ceil, sqrt
      from statistics import NormalDist

      z = NormalDist().inv_cdf
      a, b = 0.10, 0.105
      m = (a + b) / 2
      null = z(0.975) * sqrt(2 * m * (1 - m))
      alt = z(0.80) * sqrt(a * (1 - a) + b * (1 - b))
      print(ceil(((null + alt) / (b - a)) ** 2))  # 57763

.. hint::

   In the :doc:`Hillstrom campaign </tutorials/hillstrom-campaign>`, each policy gets 25,000 customers and 5,000 emails. Change the target improvement and see how many customers the test would need.

.. _other-targeting-rules:

What else can we compare?
=========================

.. _#uplift-vs-random-targeting:
.. _#two-uplift-models:

.. list-table::
   :header-rows: 1
   :class: intro-table metric-table

   * - Policy A
     - Policy B
     - Question
   * - Response
     - Uplift
     - Does ranking by incremental effect help?
   * - Random targeting
     - Uplift
     - Does the model beat a lottery?
   * - Uplift model 1
     - Uplift model 2
     - Which ranking brings more visitors?
   * - Current policy
     - New policy
     - Should we switch?
   * - No contact
     - Uplift
     - Does the campaign bring extra visitors?

Hold coverage fixed to compare rankings. If the rules also change spending, compare net value including costs. Beating another model alone cannot tell us whether the campaign improves on doing nothing.

Python examples
===============

The :doc:`Hillstrom notebook </tutorials/hillstrom-campaign>` fixes the sample size and asks what difference we can detect. Each policy gets 25,000 eligible customers and 5,000 emails (**20% coverage**). Assume a **13% baseline visit rate** and solve for the minimum detectable effect at 80% power with a two-sided 5% test.

.. code-block:: python

   from math import sqrt
   from scipy.optimize import brentq
   from scipy.stats import norm

   n = 25_000
   emails = 5_000
   baseline = 0.13
   critical = norm.ppf(0.975)

   def power(delta):
       a, b = baseline, baseline + delta
       pooled = (a + b) / 2
       threshold = critical * sqrt(2 * pooled * (1 - pooled) / n)
       se = sqrt((a * (1 - a) + b * (1 - b)) / n)
       return norm.sf((threshold - delta) / se) + norm.cdf((-threshold - delta) / se)

   mde = brentq(lambda d: power(d) - 0.80, 0, 0.10)
   print(f"Per eligible customer: {100 * mde:.3f} pp")
   print(f"Equivalent gap per contact: {100 * mde / (emails / n):.2f} pp")

The test can detect a difference of about **0.854 percentage points per eligible customer**. At 20% coverage, that corresponds to a 4.27-point gap in average email effects among the customers each policy selects.

.. _guide-deployment:

.. _#from-experiment-to-deployment:

From experiment to deployment
=============================

We started with one customer and a simple question. Would sending an email change their decision to visit? We still cannot observe both outcomes for that customer. What we can test is whether using our estimates to decide whom to contact brings more people to the website.

After launch, record the action, its assignment probability and the outcome. For a sample of customers, keep assigning actions at random. Each customer in that sample should have a chance of receiving the men’s email, the women’s email or no email. This lets us estimate effects even for customers the current policy would skip.

.. image:: ../../_static/images/user_guide/policies/policy-ab-journey.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Randomize, align X, W and Y, estimate uplift, evaluate the ranking, choose a policy, A/B test and deploy. Keep randomizing actions for a sample of customers.

**Full notebook** · :doc:`Hillstrom campaign </tutorials/hillstrom-campaign>`

.. _ab-test-references:

References
==========

1️⃣ Kohavi, Tang & Xu (2020). `Trustworthy Online Controlled Experiments <https://doi.org/10.1017/9781108653985>`__\ .

2️⃣ Hollis & Campbell (1999). `What is meant by intention to treat analysis? Survey of published randomised controlled trials <https://doi.org/10.1136/bmj.319.7211.670>`__\ .

3️⃣ Kohavi et al. (2009). `Controlled experiments on the web: survey and practical guide <https://doi.org/10.1007/s10618-008-0114-1>`__\ .
