.. _ClassTransformation:

********************
Class Transformation
********************

.. meta::
    :description:
        See how class transformation flips binary outcomes in the control group and turns a
        classifier's output into an uplift estimate in a randomized 50/50 experiment.

.. warning::
    Encode both the outcome and the treatment flag as 0 or 1.

Class transformation trains a classifier to predict a new binary target :math:`Z_i`.

.. math::
    Z_i = Y_i \cdot W_i + (1 - Y_i) \cdot (1 - W_i),

* :math:`Z_i` - a new target for the :math:`i` customer;

* :math:`Y_i` - a previous target for the :math:`i` customer;

* :math:`W_i` - treatment flag assigned to the :math:`i` customer.

Keep the observed outcome for treated customers and flip it for controls.
The new target is 1 when a treated customer responds or a control customer does not.

.. math::
    Z_i = \begin{cases}
        1, & \mbox{if } W_i = 1 \mbox{ and } Y_i = 1 \\
        1, & \mbox{if } W_i = 0 \mbox{ and } Y_i = 0 \\
        0, & \mbox{otherwise}
       \end{cases}

Let's go deeper and estimate the conditional probability of the target variable:

.. math::
    P(Z=1|X = x) = \\
    = P(Z=1|X = x, W = 1) \cdot P(W = 1|X = x) + \\
    + P(Z=1|X = x, W = 0) \cdot P(W = 0|X = x) = \\
    = P(Y=1|X = x, W = 1) \cdot P(W = 1|X = x) + \\
    + P(Y=0|X = x, W = 0) \cdot P(W = 0|X = x).

We assume that :math:`W` is independent of :math:`X = x` by design.
Thus we have: :math:`P(W | X = x) = P(W)` and

.. math::
    P(Z=1|X = x) = \\
    = P^T(Y=1|X = x) \cdot P(W = 1) + \\
    + P^C(Y=0|X = x) \cdot P(W = 0)

Suppose each customer has an equal chance of assignment to either group,
so :math:`P(W = 1) = P(W = 0) = \frac{1}{2}`. Substituting gives

.. math::
    P(Z=1|X = x) = \\
    = P^T(Y=1|X = x) \cdot \frac{1}{2} + P^C(Y=0|X = x) \cdot \frac{1}{2} \Rightarrow \\

    2 \cdot P(Z=1|X = x) = \\
    = P^T(Y=1|X = x) + P^C(Y=0|X = x) = \\
    = P^T(Y=1|X = x) + 1 - P^C(Y=1|X = x) \Rightarrow \\
    \Rightarrow P^T(Y=1|X = x) - P^C(Y=1|X = x) = \\
     = uplift = 2 \cdot P(Z=1|X = x) - 1

.. image:: ../../_static/images/user_guide/ug_revert_label_mem.png
    :align: center
    :alt: Mem about class transformation approach for uplift modeling

To estimate uplift for customers with features :math:`x`, double the predicted probability of :math:`Z=1` and subtract one.

.. math::
    \mathrm{uplift}(x) = 2 \cdot P(Z=1 \mid X=x) - 1

This formula assumes random assignment with :math:`P(W=1 \mid X=x)=0.5`
for every customer. The observed group sizes can differ. With unequal
assignment probabilities, the score can even change the ranking.

.. hint::
    In sklift this approach corresponds to the :class:`.ClassTransformation` class.

References
==========

1️⃣ Maciej Jaskowski and Szymon Jaroszewicz. Uplift modeling for clinical trial data. ICML Workshop on Clinical Data Analysis, 2012.

.. _examples-using-sklift-models-classtransformation:

Examples
========

:doc:`Explain an individual uplift prediction with SHAP </tutorials/uplift-model-shap-values>`.

**Compare uplift models on X5 RetailHero**

Train a class transformation model and compare it with other uplift approaches
in a retail SMS campaign.

:doc:`Read in English </tutorials/retailhero-uplift-models>` ·
:doc:`Read in Russian </tutorials/retailhero-uplift-models-ru>`.

**RetailHero: 2nd-place solution**

External notebook by `Kirill Liksakov <https://github.com/kirrlix1994>`_ (English).

`View notebook <https://nbviewer.jupyter.org/github/kirrlix1994/Retail_hero/blob/master/Retail_hero_contest_2nd_place_solution.ipynb>`__ ·
`Source on GitHub <https://github.com/kirrlix1994/Retail_hero>`__.
