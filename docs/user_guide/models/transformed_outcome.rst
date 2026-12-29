.. _ClassTransformationReg:

********************
Transformed Outcome
********************

.. meta::
    :description:
        Use a propensity score to transform the observed outcome, then fit a regression
        model to estimate uplift. See how ClassTransformationReg works in scikit-uplift.

Suppose a shop randomly sends an email to a quarter of its customers.
The transformed outcome method accounts for unequal assignment probabilities.
One regression model can estimate the effect on a binary outcome such as a visit
or a continuous outcome such as spending.

Training on transformed outcomes
=================================

Let :math:`Y_i` be the observed outcome and :math:`W_i` be 1 for treatment and 0 for control.
The *propensity score* :math:`p_i=P(W_i=1 \mid X_i)` is the chance of receiving treatment
given the customer's features. Divide each outcome by the probability of assignment
to its group and reverse the sign for controls.

.. math::
    Z_i = Y_i \frac{W_i-p_i}{p_i(1-p_i)}
        = \begin{cases}
            Y_i/p_i, & W_i=1, \\
            -Y_i/(1-p_i), & W_i=0.
        \end{cases}

In the email experiment, a visit counts as :math:`4` in the treatment group and
:math:`-4/3` in the control group. No visit counts as zero in either group.
Fit a regressor with squared error loss to predict :math:`Z_i` from features recorded
before assignment.

.. figure:: https://habrastorage.org/r/w1560/webt/35/d2/z_/35d2z_-3yhyqhwtw-mt-npws6xk.png
    :align: center
    :alt: With 50/50 random assignment, visits count as +2 for treatment and −2 for control.

    For comparison, this figure uses 50/50 random assignment. A visit counts as
    +2 with an email and −2 without one. No visit still counts as zero.

Use the known assignment probability when available. You can estimate a constant
probability from the fraction treated. If it varies across customers, fit a classifier
to predict treatment from pre-treatment features. Each customer must have a chance of
either assignment (:math:`0<p_i<1`). Near zero or one, large weights on rare
observations can make estimates noisy.

Predicting uplift
=================

For customers with features :math:`x`, the regressor estimates the mean transformed
outcome. In the average, each group's probability cancels its weight, leaving
the difference in mean outcomes.

.. math::
    E[Z \mid X=x] = E[Y \mid X=x,W=1] - E[Y \mid X=x,W=0].

This difference is the conditional average treatment effect (CATE) if assignment
is random given the observed features. Estimating the propensity alone cannot
account for unmeasured confounders. See :doc:`Causal Inference: Basics <../introduction/cate>`.

:doc:`ClassTransformationReg </api/models/ClassTransformationReg>` returns uplift
directly. For visits, a prediction of 0.06 means an estimated increase of
**6 percentage points** in the visit rate.

All 200 customers have the same features. Of the 50 who received an email,
13 visited (26%). Of the 150 controls, 30 visited (20%).

.. code-block:: python

    import numpy as np
    from sklearn.linear_model import LinearRegression
    from sklift.models import ClassTransformationReg

    X_train = np.zeros((200, 1))
    treatment_train = [1] * 50 + [0] * 150
    y_train = [1] * 13 + [0] * 37 + [1] * 30 + [0] * 120

    model = ClassTransformationReg(LinearRegression(), propensity_val=0.25)
    model.fit(X_train, y_train, treatment_train)
    uplift = model.predict([[0]])  # ≈ 0.06

In scikit-uplift 0.9 and later, ``model.estimator_`` holds the fitted copy of
the regressor. Here ``model.propensity_estimator_`` is ``None`` because the
experiment fixes the assignment probability at 0.25. If you pass a classifier
as ``propensity_estimator`` instead, its fitted copy is available as
``model.propensity_estimator_``.

:doc:`Explain a transformed-outcome prediction with SHAP </tutorials/uplift-model-shap-values>`.

References
==========

1️⃣  Susan Athey and Guido W Imbens. Machine learning methods for estimating heterogeneous causal effects. arXiv:1504.01132, 2015.

2️⃣  P. Richard Hahn, Jared S. Murray, and Carlos Carvalho. Bayesian regression tree models for causal inference: regularization, confounding, and heterogeneous effects. 2019.
