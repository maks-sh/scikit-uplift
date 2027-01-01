.. _#four-customer-types:
.. _types-of-customers:

Four customer types
*******************

Would a customer visit the website within two weeks if we sent an email? What if we sent nothing? The two yes-or-no answers give **four customer types**. Only one answer is observable for each customer.

.. figure:: ../../_static/images/user_guide/introduction/ug_clients_types.jpg
   :align: center
   :width: 100%
   :class: intro-art intro-w420
   :alt: Clockwise from the top left, the four types are Sleeping Dogs, Lost Causes, Persuadables and Sure Things.

   The “Do Not Disturbs” in the top left are also called **Sleeping Dogs**. An email can put them off visiting.

.. _#responses:

How do customers respond to treatment?
======================================

Imagine we could see both :ref:`potential outcomes <#potential-outcomes>` for the same customer. Would they visit within two weeks without the email, :math:`Y_i(0)`, and with it, :math:`Y_i(1)`? Each answer is either 1 (visit) or 0 (no visit). Explore all four combinations below.

.. carousel::
   :local:

   .. _#type-1:

   1. Persuadables
   ---------------

   The customer visits only if we send the email. Reaching this customer brings one additional visitor.

   .. image:: ../../_static/images/user_guide/introduction/mail33_types32_pair0.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: Persuadables. Y(0) = 0, Y(1) = 1, ITE = +1.

   .. _#type-2:

   2. Sure Things
   --------------

   The customer visits either way. We would count a visit after sending the email, even though the email adds nothing.

   .. image:: ../../_static/images/user_guide/introduction/mail33_types32_pair1.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: Sure Things. Y(0) = 1, Y(1) = 1, ITE = 0.

   .. _#type-3:

   3. Lost Causes
   --------------

   The customer does not visit in either scenario. A different offer might still work.

   .. image:: ../../_static/images/user_guide/introduction/mail33_types32_pair2.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: Lost Causes. Y(0) = 0, Y(1) = 0, ITE = 0.

   .. _#type-4:

   4. Sleeping Dogs
   ----------------

   The customer would visit without the email. Sending it costs us a visit.

   .. image:: ../../_static/images/user_guide/introduction/mail33_types32_pair3.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: Sleeping Dogs. Y(0) = 1, Y(1) = 0, ITE = −1.

These types describe a specific decision. A customer might be a Persuadable for one offer and a Sleeping Dog for another. Even for the same email, their type can change if we measure purchases instead of visits or extend the observation window.

.. _#what-can-an-experiment-tell-us:

Can we identify a customer’s type?
==================================

Suppose a customer received the email and visited. We observed :math:`Y_i(1)=1`. To tell whether the email caused that visit, we would also need to know :math:`Y_i(0)`.

.. image:: ../../_static/images/user_guide/introduction/mail33_types32_fork.svg
   :align: center
   :width: 100%
   :class: intro-art intro-w680
   :alt: The visitor could be a Persuadable or a Sure Thing.

**Uplift modeling is not a four-class classification problem.** Even in a randomized experiment, each record leaves two possible types. There is no observed type label to train on.

.. list-table::
   :header-rows: 1
   :class: intro-table

   * - Assignment
     - Visit
     - Possible types
   * - Email
     - 1
     - Persuadables or Sure Things
   * - Email
     - 0
     - Lost Causes or Sleeping Dogs
   * - No email
     - 1
     - Sure Things or Sleeping Dogs
   * - No email
     - 0
     - Persuadables or Lost Causes

.. _#types-and-uplift:

How do customer types relate to uplift?
=======================================

Among customers with profile :math:`x`, each Persuadable contributes +1 to the total effect and each Sleeping Dog contributes −1. The other two types contribute zero. Averaging these contributions gives the :ref:`CATE <#a-group-of-similar-customers>`.

.. math::

   \begin{aligned}\tau(x)&=P(\text{Persuadable}\mid X=x)\\&\quad-P(\text{Sleeping Dog}\mid X=x)\end{aligned}

The difference tells us the expected net gain. Knowing it does not tell us either share separately.

.. _#same-uplift:

Same uplift, different customers
================================

Imagine two possible populations of 100 customers each. In either population, 20 would visit without email and 26 would visit with email. Here are two ways that could happen. These are hypothetical examples, not observed Hillstrom results.

.. container:: intro-wide

   .. image:: ../../_static/images/user_guide/introduction/types32_groups.svg
      :align: center
      :width: 100%
      :class: intro-art intro-w680
      :alt: A has 8 Persuadables, 2 Sleeping Dogs, 18 Sure Things and 72 Lost Causes. B has 6, 0, 20 and 74 respectively.

.. container:: intro-narrow

   .. list-table::
      :header-rows: 1
      :class: intro-table

      * - Type per 100 customers
        - Group A
        - Group B
      * - Persuadables
        - 8
        - 6
      * - Sleeping Dogs
        - 2
        - 0
      * - Sure Things
        - 18
        - 20
      * - Lost Causes
        - 72
        - 74
      * - **Extra visitors**
        - **+6**
        - **+6**

In **Group A**, 18 customers visit either way. The email brings in 8 visitors and costs us 2. In **Group B**, 20 visit either way. The email brings in 6 visitors and puts nobody off. Both groups gain six visitors per 100 emails.

Random assignment lets us estimate both visit rates. Even if we knew them exactly, we could not recover all four shares without extra assumptions. When you :doc:`collect training data <data_collection>`, record each customer’s assignment and observed outcome. Leave the other outcome unknown.

.. hint::

   In the :doc:`synthetic data tutorial </tutorials/synthetic-uplift-classification>`, compare the known response probabilities with the outcomes you observe. Can you tell which of the four types a customer belongs to from one observed outcome?

Python examples
===============

Give four fictional customers both potential outcomes. Hide one outcome according to the email assignment. Which two types could explain each observed visit or non-visit?

.. code-block:: python

   types = {
       "Persuadables": (0, 1),
       "Sure Things": (1, 1),
       "Lost Causes": (0, 0),
       "Sleeping Dogs": (1, 0),
   }

   for name, assigned in zip(types, [0, 1, 1, 0]):
       observed = types[name][assigned]
       possible = [kind for kind, outcomes in types.items()
                   if outcomes[assigned] == observed]
       print(f"W={assigned}, Y={observed}: {possible}")

**Full notebook** · :doc:`Synthetic uplift data </tutorials/synthetic-uplift-classification>`

We’d like to reach Persuadables and avoid contacting Sleeping Dogs. How can we choose whom to email without knowing each customer’s type? Next, we’ll compare :doc:`uplift, response and look-alike modeling <comparison>`.

References
==========

1️⃣ Kane, K., V. S. Y. Lo, and J. Zheng. `Mining for the Truly Responsive Customers and Prospects Using True-Lift Modeling: Comparison of New and Existing Methods <https://link.springer.com/article/10.1057/jma.2014.18>`__\ . Journal of Marketing Analytics 2 (4): 218–238. 2014.

2️⃣ Verbeke, Wouter & Baesens, Bart & Bravo, Cristián. (2018). `Profit Driven Business Analytics: A Practitioner’s Guide to Transforming Big Data into Added Value <https://onlinelibrary.wiley.com/doi/abs/10.1002/9781119443179.ch4>`__\ .

3️⃣ Holland, P. W. (1986). `Statistics and Causal Inference <https://doi.org/10.1080/01621459.1986.10478354>`__. Journal of the American Statistical Association, 81(396), 945–960. doi:10.1080/01621459.1986.10478354.
