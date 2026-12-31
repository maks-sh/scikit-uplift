*****************************************
`sklift.metrics <./>`_.qini_auc_score
*****************************************

.. title:: Qini coefficient in Python — qini_auc_score

.. meta::
   :description: Calculate the Qini coefficient in Python with scikit-uplift. Learn how random targeting and the perfect Qini curve define the score.

.. autofunction:: sklift.metrics.metrics.qini_auc_score

Can the choice of strategy change the winning model?
====================================================

Evaluate both models on the same eight customers.

.. code-block:: python

    from sklift.metrics import qini_auc_score

    purchased = [1, 0, 0, 1, 1, 0, 0, 1]
    email = [1, 1, 0, 0, 1, 1, 0, 0]
    model_a = [6, 7, 4, 0, 5, 2, 1, 3]
    model_b = [1, 0, 4, 5, 7, 2, 6, 3]

    for strategy in ("overall", "by_group"):
        a = qini_auc_score(purchased, model_a, email, strategy=strategy)
        b = qini_auc_score(purchased, model_b, email, strategy=strategy)
        print(strategy, f"{a:.6f}", f"{b:.6f}")

* **overall** ranks A (0.513889) above B (0.347222). A puts three
  email recipients first. Two bought before any control enters the
  ranking. The curve counts both purchases and subtracts zero until
  the first control enters.
* **by_group** ranks B (0.500000) above A (0.250000). The control
  outcomes in score order are 0, 1, 0, 1 for both models. B puts a
  buyer first in the email group, while A puts a nonbuyer first.
  From the second email recipient onward, cumulative buyer counts
  agree at every rank.

The winner changes because the :doc:`selected audiences <qini_curve>`
change. Even identical model curves can give different coefficients
because each strategy has its own :doc:`perfect curve <perfect_qini_curve>`.
Keep both ``strategy`` and ``negative_effect`` fixed across models and
validation folds.

The straight random line joins the origin to the full-audience result.
It gives the expected ``"by_group"`` curve under a random permutation.
With ``"overall"``, the first few customers may include no controls, so
even random scores can give positive average area above the line. This
matters most when controls are scarce.

The classic coefficient divides by a perfect area above random.
:ref:`RATE QINI <rank-average-treatment-effect>` measures gain above
random in outcome units without this normalization.

How separate rankings relate to ROC AUC
========================================

With ``strategy="by_group"`` and ``negative_effect=True``, the coefficient
is a weighted difference of within-group Gini coefficients
(:math:`2\mathrm{AUC}_g-1`).
This identity does not hold in general for ``"overall"`` because two
within-group rankings do not determine the order of a pooled ranking.

Compute ROC AUC separately in treatment and control. Use the observed
binary outcomes and the original uplift scores in both groups, with
higher scores ranked first. In group :math:`g`, let :math:`p_g` be the
response rate and :math:`v_g = p_g(1-p_g)`.

Write :math:`F_g(q)` for cumulative responses in the top fraction
:math:`q`, divided by the **full group size**. Group tied scores into
blocks and interpolate linearly between block boundaries. This gives
half credit in ROC AUC to each tied responder–nonresponder pair.
For a group with both outcomes, the area above its diagonal is

.. math::

    \int_0^1 [F_g(q)-q p_g] \,dq
    = v_g \left(\mathrm{AUC}_g-\tfrac12\right).

This follows by subtracting :math:`p_g/2` from the response area in
equation (17) of the Betlei et al. preprint (2020), or equation (8)
of their KDD paper (2021). For a group with a constant outcome, use
zero for the whole weighted term. Its ROC AUC is undefined.

Subtract the control area from the treatment area and divide by the
:doc:`perfect area above random <perfect_qini_curve>`. The common scale
factor :math:`NT` (sample size times treatment group size) cancels.
For :math:`v_T+v_C>0` this gives

.. math::

    Q =
    \frac{v_T(2\mathrm{AUC}_T-1) - v_C(2\mathrm{AUC}_C-1)}
         {v_T+v_C}.

When :math:`v_T=v_C>0`, this reduces to
:math:`Q=\mathrm{AUC}_T-\mathrm{AUC}_C`. If both groups have constant
outcomes, the coefficient is undefined. A constant **score** gives
zero for ``"by_group"`` whenever the normalization is defined.

.. note::

   This is an algebraic identity. Conditioning on the class counts in
   each group fixes the weights :math:`v_g`. Otherwise the response
   rates and weights can vary across samples. In general, standard
   ROC AUC confidence intervals alone do not give a confidence
   interval for Qini.

The same identity follows from `Surry and Radcliffe (2011)
<https://stochasticsolutions.com/pdf/kdd2011late.pdf#page=3>`_.
Combine their result for Gini (Lemma 1 and equation (9)) with their
Qini normalization (Theorem 2 and equations (14) and (22)).
Equation (24) uses a different denominator for :math:`q_0`.
When both outcomes occur in each group and no responder ties with a
nonresponder within a group, the ranking-loss formula in the CLDM
paper by Betlei et al. (2020, equations (5)–(6)) is also equivalent.

For ``"by_group"``, the scalar calculation uses integer pair counts up
to the final division. :doc:`qini_curve <qini_curve>` returns
floating-point coordinates for separate rankings, so integrating those
points can introduce rounding error, especially when the reference
area above random is small.

In the Lenta tutorial, :ref:`compare the Qini coefficient with the gain at a 10% contact budget </tutorials/uplift-metrics.nblink#read-the-qini-curve>`.
