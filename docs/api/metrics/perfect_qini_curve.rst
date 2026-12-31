**********************************************
`sklift.metrics <./>`_.perfect_qini_curve
**********************************************

.. autofunction:: sklift.metrics.metrics.perfect_qini_curve

Same model curve, different coefficients
=========================================

The :ref:`Qini coefficient <qini-auc>` measures how much of the area
between the random line and the perfect curve the model captures.
The perfect ranking depends on how customers enter the audience.

.. code-block:: python

    from sklearn.metrics import auc
    from sklift.metrics import perfect_qini_curve, qini_auc_score, qini_curve

    purchased = [1, 0, 1, 0]
    email = [1, 1, 0, 0]
    scores = [1, 0, 0, 1]

    for strategy in ("overall", "by_group"):
        model = qini_curve(purchased, scores, email, strategy=strategy)
        perfect = perfect_qini_curve(purchased, email, strategy=strategy)
        qini = qini_auc_score(purchased, scores, email, strategy=strategy)
        print(strategy, auc(*model), auc(*perfect), round(qini, 3))

Both model curves pass through (0, 0), (2, 1) and (4, 0). Both have
area 2 and the random line has area 0.

* **overall** can put the treated buyer first and the control buyer
  last. The perfect curve rises to 1 at customer 1 and stays there
  through customer 3. Its area is 3, so the coefficient is **2/3**.
* **by_group** adds equal fractions of both groups. The model already
  puts the treated buyer first and the control buyer last in their
  respective groups. The perfect area is 2 and the coefficient is **1**.

References for separate rankings
================================

Let :math:`T` and :math:`C` be the treatment and control group sizes,
:math:`N = T + C`, and :math:`p_T` and :math:`p_C` the response rates.
At coverage :math:`q` the audience size is :math:`Nq`. For both strategies
the random line is :math:`B(q) = qT\Delta`, where :math:`\Delta = p_T - p_C`.

With ``negative_effect=True``, put responders first in treatment and last
in control. The perfect curve and its area above the random line are

.. math::

    Q^*(q) &= T[\min(q,p_T) - \max(0,q+p_C-1)], \\
    A^* - A_B &= \frac{NT}{2}[p_T(1-p_T) + p_C(1-p_C)].

If both groups have constant outcomes, the area above random is zero.
For valid inputs the curves still exist, but the coefficient is undefined.

With ``negative_effect=False``, assume the treatment harms nobody.
For :math:`\Delta \ge 0`, the theoretical reference is

.. math::

    Q_0^*(q) &= T\min(q,\Delta), \\
    A_0^* - A_B &= \frac{NT}{2}\Delta(1-\Delta).

This coefficient exists only for :math:`0 < \Delta < 1` and can exceed
1. A ranking can reproduce the reference exactly if and only if
:math:`T\Delta` or :math:`C\Delta` is an integer. Otherwise the bend
at :math:`q=\Delta` falls between customers in both groups.
For example, one buyer in each group with :math:`T=2` and :math:`C=3`
gives :math:`\Delta=1/6`, so neither group can place a bend there.
Ranking the treated buyer first and the control buyer last gives a
coefficient of 3.4 against this reference.

When the observed rates are nearly equal, even small changes in the
data can cause large changes in this coefficient. With ``"by_group"``,
:doc:`qini_auc_score <qini_auc_score>` uses integer ranks and counts
to avoid subtracting nearly equal floating-point areas.

The ``"overall"`` reference with ``negative_effect=False`` rises by one
per customer until it reaches the net gain, giving
:math:`\min(Nq,T\Delta)`.
