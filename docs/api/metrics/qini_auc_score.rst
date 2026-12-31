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

Within a strategy the two models share the same
:doc:`perfect curve <perfect_qini_curve>`. The winner changes because
the :doc:`selected audiences <qini_curve>` change. Choose the strategy
before comparing models and use the same one in every validation fold.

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

With ``strategy="by_group"`` and ``negative_effect=True``, you can check
the coefficient using two ordinary ROC AUCs. In each group :math:`g`,
use the observed outcome as the label and the predicted uplift as the
score. Keep the same score direction in both groups. Let :math:`p_g` be
the response rate and :math:`v_g = p_g(1-p_g)`.

Write :math:`F_g(q)` for cumulative responses in the top fraction
:math:`q`, divided by the **full group size**. Linear interpolation
within a tie gives half credit to each tied pair of a responder and
a non-responder, just as in ROC AUC. The area above the group's diagonal is

.. math::

    \int_0^1 [F_g(q)-q p_g] \,dq
    = v_g \left(\mathrm{AUC}_g-\tfrac12\right).

This follows by subtracting :math:`p_g/2` from the response area in
equation (17) of Betlei et al. (2020). Subtract the control area from
the treatment area, then divide by the corresponding
:doc:`perfect area <perfect_qini_curve>`. The common scale factor
:math:`NT` (sample size times treatment group size) cancels, giving

.. math::

    Q =
    \frac{v_T(2\mathrm{AUC}_T-1) - v_C(2\mathrm{AUC}_C-1)}
         {v_T+v_C}.

When :math:`v_T=v_C>0`, this reduces to
:math:`\mathrm{AUC}_T-\mathrm{AUC}_C`. A group with a constant outcome
contributes zero even though its ROC AUC is undefined. If both groups
have constant outcomes, the coefficient is undefined.

For ``"by_group"``, the scalar calculation uses integer pair counts up
to the final division. :doc:`qini_curve <qini_curve>` returns
floating-point coordinates for separate rankings, so integrating those
points can introduce rounding error, especially when the reference
area above random is small.

In the Lenta tutorial, :ref:`compare the Qini coefficient with the gain at a 10% contact budget </tutorials/uplift-metrics.nblink#read-the-qini-curve>`.
