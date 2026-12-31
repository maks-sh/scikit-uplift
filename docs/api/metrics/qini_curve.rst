*****************************************
`sklift.metrics <./>`_.qini_curve
*****************************************

.. title:: Qini curve in Python — qini_curve

.. meta::
   :description: Compute Qini curve points in Python with scikit-uplift. See how to estimate extra purchases among treated customers at a chosen audience size.

.. autofunction:: sklift.metrics.metrics.qini_curve

Who enters the top half?
========================

These eight customers are already in descending score order. Four
received an email and four were controls.

.. code-block:: python

    import numpy as np
    from sklift.metrics import qini_curve

    purchased = [1, 1, 1, 0, 0, 0, 0, 1]
    email = [1, 1, 0, 1, 0, 0, 1, 0]
    scores = [8, 7, 6, 5, 4, 3, 2, 1]

    for strategy in ("overall", "by_group"):
        x, gain = qini_curve(purchased, scores, email, strategy=strategy)
        print(strategy, np.interp(4, x, gain))

The requested audience size may fall between two points. Tied scores
can skip a size, and separate rankings can produce fractional sizes.
``np.interp`` reads the gain along the straight line between adjacent points.

* **overall** (Adjusted Qini) takes rows 1–4. Two of the three email
  recipients bought, as did the only control. The local ratio of group
  sizes is 3 to 1. The estimate is :math:`2 - 3 \times 1 = -1`,
  one fewer purchase.
* **by_group** (Separate ranking) takes rows 1 and 2 from the email
  group and rows 3 and 5 from the controls. The ratio is always the
  full-sample ratio, here 1 to 1. The estimate is :math:`2 - 1 = 1`.

Use ``"overall"`` for a single score threshold or to reproduce earlier
scikit-uplift results. Use ``"by_group"`` for equal coverage of both
groups or to reproduce a study that uses separate rankings. Check
that the study uses the same normalization when comparing coefficients.

Separate rankings can give different score thresholds in the two groups.
They describe offline evaluation on experimental data. When planning a
new campaign, customers have yet to be assigned to treatment or control.

Both strategies join points with straight lines. With ``"by_group"``,
each boundary between scores in either group defines a coverage fraction.
At each such fraction the other group's cumulative response count is
linearly interpolated. For example, halfway through a tied block, count
half its responses. The audience size can be fractional. A small control
group still gives noisy estimates even when the curve looks smooth.

For treatment and control sizes :math:`T` and :math:`C`, write
:math:`R_T^*(q)` and :math:`R_C^*(q)` for the cumulative responses
at fraction :math:`q` of each group. The coordinates for separate
rankings are

.. math::

    x = (T+C)q, \qquad Q(x) = R_T^*(q) - \frac{T}{C} R_C^*(q).

At full coverage, both strategies give the same gain :math:`D`.
The random line is :math:`B(x) = xD/(T+C)`.
If every score threshold selects the same fraction of both groups, the
model curves coincide. The :doc:`perfect curves <perfect_qini_curve>`
can still differ.

In the Lenta tutorial, :ref:`estimate extra visitors from a point on the Qini curve </tutorials/uplift-metrics.nblink#read-the-qini-curve>`.
