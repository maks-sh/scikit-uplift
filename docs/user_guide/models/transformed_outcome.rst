.. _ClassTransformationReg:

********************
Transformed Outcome
********************

.. meta::
    :description:
        Use a propensity score to transform the observed outcome, then fit a regression
        model to estimate uplift. See how ClassTransformationReg works in scikit-uplift.

The Transformed Outcome method gives each customer a new training target based on their
observed outcome and whether they received treatment:

.. math::
    Z_i = Y_i \frac{W_i - p_i}{p_i(1 - p_i)}

Here :math:`Y_i` is the observed outcome and :math:`W_i` is 1 for treatment and 0 for control.
The *propensity score* :math:`p_i = P(W_i=1 \mid X_i)` is the probability that a customer
with features :math:`X_i` receives treatment. It must be strictly between 0 and 1.

If everyone in a randomized experiment has the same chance of treatment, use that
probability, or estimate it from the share of customers treated. If the probability
varies with customer features, you can estimate it by training a classifier to predict
the treatment flag from those features.

.. image:: https://habrastorage.org/r/w1560/webt/35/d2/z_/35d2z_-3yhyqhwtw-mt-npws6xk.png
    :align: center
    :alt: Transformation of the target in Transformed Outcome approach

Fit a regression model to :math:`Z_i` using squared error. The model estimates the
average transformed outcome for customers with features :math:`x`. When treatment
is randomized within groups with the same features, this is the conditional average
treatment effect (CATE):

.. math::
    E[Z_i \mid X_i = x] = E[Y_i^1 - Y_i^0 \mid X_i = x] = \mathrm{CATE}(x).

For example, if the outcome is a purchase, the prediction estimates how much treatment
changes the purchase rate among customers with those features. See
:doc:`Causal Inference: Basics <../introduction/cate>` for the assumptions behind this interpretation.

.. hint::
    In sklift this approach corresponds to the :class:`.ClassTransformationReg` class.
    Each row of ``X``, ``y`` and ``treatment`` must describe the same observation.
    If two or more inputs are pandas objects, give them the same row labels in the same order.

:doc:`Explain a transformed-outcome prediction with SHAP </tutorials/uplift-model-shap-values>`.

References
==========

1️⃣  Susan Athey and Guido W Imbens. Machine learning methods for estimating heterogeneouscausal effects. stat, 1050:5, 2015.

2️⃣  P. Richard Hahn, Jared S. Murray, and Carlos Carvalho. Bayesian regression tree models for causal inference: regularization, confounding, and heterogeneous effects. 2019.
