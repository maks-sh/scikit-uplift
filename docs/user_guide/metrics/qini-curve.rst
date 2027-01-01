.. _#qini-curve-and-qini-coefficient:

Qini curve and Qini coefficient
*******************************

The **Qini curve** shows how many additional conversions a treatment is estimated to generate among treated customers as we expand the audience from highest to lowest predicted uplift. The **Qini coefficient** summarizes how well an uplift model ranks customers compared with random selection.

.. container::
   :name: qini-sketch

   .. image:: ../../_static/images/user_guide/ug_qini_coefficient.png
      :align: center
      :width: 100%
      :class: intro-art intro-w540
      :alt: Original Qini sketch with model area S1 in blue and perfect area S2 in red.

:ref:`Build the curve <#how-to-calculate-a-point>` · :ref:`overall vs. by_group <#qini-implementations>` · :ref:`Normalization <qini-auc>` · :ref:`ROC AUC <#roc-auc>` · :ref:`Python examples <qini-python-examples>`

.. hint::
   :name: calculate-qini-in-python

   In scikit-uplift, :doc:`qini_auc_score </api/metrics/qini_auc_score>` returns the **normalized Qini coefficient**. Use :doc:`qini_curve </api/metrics/qini_curve>` to get the points and :doc:`plot_qini_curve </api/viz/plot_qini_curve>` to draw the curve.

   For a worked Python example, see the :doc:`uplift metrics tutorial </tutorials/uplift-metrics>`.

In an email campaign, for example, the :doc:`uplift curve <uplift-curve>` estimates how many additional visitors we would get by emailing everyone in the selected audience. Qini counts the estimated gain among those who actually received the email.

Let’s see how this difference affects the way we construct the two curves.

.. _#qini-curve-vs-uplift-curve:

Qini curve vs. uplift curve
===========================

Start with ``strategy="overall"``, the default in scikit-uplift. One score threshold selects customers from both groups. Later we’ll :ref:`select the same fraction of each group <#qini-implementations>`.

Both curves use the same difference in visit rates. Among the top :math:`k` customers, let :math:`N_T` and :math:`N_C` count customers in treatment and control, and :math:`Y_T` and :math:`Y_C` count visitors in each group. The uplift curve applies the difference to all :math:`k` customers. Qini applies it to the :math:`N_T` treated customers.

We’ll use a **second fictional example** with 100 customers. In the :doc:`uplift curve example <uplift-curve>`, the top 40 included 20 email recipients and 20 controls. Now we’ll vary the treatment share along the ranking to see how the curves differ.

This time, 24 of the top 40 received the email and 16 did not. Within two weeks, 9 of 24 recipients visited (37.5%), compared with 4 of 16 controls (25%). The difference is **12.5 percentage points**.

.. container:: q-pair

   .. container:: q-strip q-head

      .. image:: ../../_static/images/user_guide/metrics/qn80_compare.svg
         :align: center
         :width: 100%
         :class: intro-art
         :alt: Uplift 40 × 0.125 = 5. Qini 24 × 0.125 = 3.

   .. container:: q-row

      .. math::

         U(k)={\color{#49ed81}k}\cdot\left(\frac{Y_T}{N_T}-\frac{Y_C}{N_C}\right)

      .. math::

         Q(k)={\color{#be9aff}N_T}\cdot\left(\frac{Y_T}{N_T}-\frac{Y_C}{N_C}\right)

   .. container:: q-strip q-body

      .. image:: ../../_static/images/user_guide/metrics/qn80_compare.svg
         :align: center
         :width: 100%
         :class: intro-art
         :alt: Uplift 40 × 0.125 = 5. Qini 24 × 0.125 = 3.

.. _#how-to-calculate-a-point:

How is the Qini curve constructed?
==================================

Expand the brackets in the Qini formula above. The first term simplifies to the number of visitors in the email group.

.. container:: q-identity

   :math:`\displaystyle Q(k)=N_T\cdot\left(\frac{Y_T}{N_T}-\frac{Y_C}{N_C}\right)` :math:`\displaystyle {}=Y_T-Y_C\cdot\frac{N_T}{N_C}`

Why multiply the control visitor count :math:`Y_C` by :math:`N_T/N_C`? The groups can differ in size. Dividing :math:`Y_C` by :math:`N_C` gives the control visit rate. Multiplying that rate by :math:`N_T` estimates how many people in the email group would have visited without the email. Subtract that estimate from the observed count :math:`Y_T`.

We’ll use this split to plot one point on the Qini curve for 100 customers.

.. carousel::
   :local:

   .. _#qini-step-1:

   1. Select the top 40%
   ---------------------

   Let’s consider the top 40% of customers (:math:`k = 40`). Of these, 24 received the email and 16 did not. Why can’t we simply subtract 4 visitors from 9?

   .. image:: ../../_static/images/user_guide/metrics/qn80_qini-step1.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: Of the first 40 customers, nine of 24 email recipients and four of 16 controls visited.

   .. _#qini-step-2:

   2. Calculate Qini at k = 40
   ---------------------------

   The control group has only 16 customers. At its visit rate, we would expect :math:`4 \cdot 24/16 = 6` of the 24 email recipients to visit without the email. We observed 9 visitors, so the estimated gain is 3 visitors.

   .. image:: ../../_static/images/user_guide/metrics/qn80_qini-step2.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: At the control group’s visit rate, six of the 24 recipients would be expected to visit without email. Nine visited, giving an estimated three additional visitors.

   .. _#qini-step-3:

   3. Plot the point
   -----------------

   Selecting 40 of 100 customers gives 40% coverage. The height of the point is 3 additional visitors in the email group.

   .. image:: ../../_static/images/user_guide/metrics/qn80_qini-step3.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The point at 40% coverage represents three additional visitors among the 24 email recipients.

   .. _#qini-step-4:

   4. Repeat for other audience sizes
   ----------------------------------

   Recount customers and visitors in both groups at each cutoff. Connect the points in order of increasing coverage.

   .. image:: ../../_static/images/user_guide/metrics/qn80_qini-step4.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: The Qini curve passes through three at 40% coverage and ends at two additional visitors at full coverage.

Recalculate the group sizes at each cutoff. If there are no controls, :doc:`qini_curve </api/metrics/qini_curve>` subtracts zero. Only interpret the point when **both groups are present**. Small groups can give noisy estimates.

.. _#treatment-share:

Is the Qini curve always half the uplift curve?
===============================================

Use ``overall`` here and read the rate comparison where both groups are present.

For the top :math:`k` customers, :math:`U(k)` is the height of the **uplift curve** and :math:`Q(k)` is the height of the **Qini curve**. To get :math:`Q(k)`, multiply :math:`U(k)` by the share of those customers who received the email.

.. math::

   \underbrace{Q_{\rm overall}(k)}_{\text{Qini curve}}=\underbrace{\frac{N_T(k)}{k}}_{\text{Treatment share}}\cdot\underbrace{U(k)}_{\text{Uplift curve}}

At :math:`k=40`, the uplift curve reaches 5 additional visitors. Since 24 of those 40 customers received the email, :math:`Q(40)=\frac{24}{40}\cdot 5=3`.

.. image:: ../../_static/images/user_guide/metrics/qn80_share.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: From 40% to 60% coverage, uplift rises from 5 to 6.17 additional visitors and Qini falls from 3 to 2.57.

Of the next 20 customers, only one received the email. The treatment share drops from 24/40 (60%) to 25/60 (about 42%). We estimate more additional visitors if we email everyone selected (**5 → 6.17**), but fewer among those actually emailed (**3 → 2.57**).

Qini is half the height of the uplift curve wherever half the selected customers received treatment. Even in a 50/50 experiment, the top of the ranking can have a different split.

.. container:: guide-details

   **Check the counts at each cutoff**

   .. list-table::
      :header-rows: 1
      :class: intro-table metric-table

      * - k
        - N\ :sub:`T`
        - N\ :sub:`C`
        - Y\ :sub:`T`
        - Y\ :sub:`C`
        - U(k)
        - Q(k)
      * - 20
        - 10
        - 10
        - 4
        - 2
        - 4.00
        - 2.00
      * - 40
        - 24
        - 16
        - 9
        - 4
        - 5.00
        - 3.00
      * - 60
        - 25
        - 35
        - 9
        - 9
        - 6.17
        - 2.57
      * - 80
        - 40
        - 40
        - 11
        - 9
        - 4.00
        - 2.00
      * - 100
        - 50
        - 50
        - 12
        - 10
        - 4.00
        - 2.00

.. _#qini-implementations:

Two ways to construct a Qini curve
==================================

We selected 40% of the 100 customers. Did we select 40% of each group? The email group contributed 24 of 50 customers (48%) and the control group contributed 16 of 50 (32%). **What changes if we take 20 from each?**

.. image:: ../../_static/images/user_guide/metrics/qini_coverage.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Overall selects 48% and 32%. By group selects 40% of each arm.

The yellow marks show where we cut the five score bands. The bars below show what fraction of each group we select. With ``overall``, we use one cutoff and scale the number of visitors in the control group by the ratio of selected group sizes.

.. math::

   Q_{\rm overall}(k)=Y_T(k)-Y_C(k)\cdot{\color{#08794c}\frac{N_T(k)}{N_C(k)}}

With ``by_group``, rank each group separately by the same score. At coverage q, take the top fraction q of each. The starred counts give the number of visitors selected in each group. T and C are the full group sizes.

.. math::

   Q_{\rm by\_group}(q)=Y_T^*(q)-Y_C^*(q)\cdot{\color{#8653bd}\frac{T}{C}}

Here T/C = 50/50 = 1. The selected customers can change, so the earlier identity with the uplift curve only applies to ``overall``.

.. _#qini-interpolation:

How can we have 7.57 visitors?
------------------------------

Each band of 20 customers shares one score. To reach 20 email recipients, keep the first 10 (4 visitors) and take 10 of the next 14 (5 visitors). Linear interpolation gives the average over random tie breaks.

.. math::

   Y_T^*=4+\tfrac{10}{14}\cdot5\approx7.57

Control already has 16 customers and 4 visitors after two bands. Take 4 of the next 19 controls, who include 5 visitors.

.. math::

   Y_C^*=4+\tfrac{4}{19}\cdot5\approx5.05

At 40% coverage we get **7.57 − 5.05 ≈ 2.52** additional visitors instead of 3. The horizontal axis shows coverage. In ``qini_curve`` the corresponding audience size is N × q and can be fractional.

.. image:: ../../_static/images/user_guide/metrics/qini_strategies.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Additional visitors at 40% coverage: 3.00 overall and 2.52 by group. Both end at 2.

At full coverage both strategies include everyone. The random line connects the origin to that common endpoint. It is the mean over random rankings for ``by_group``. For ``overall``, prefixes without controls can lift the finite-sample average above this line.

.. _#reading-the-curve:

How to read a Qini curve
========================

Return to ``overall`` and keep the selection rule fixed while we change the ranking.

At 40% coverage the model gives 3 additional visitors in treatment. The random baseline gives 40% of the final gain, or 0.8. Reversing the ranking puts the lowest scores first and gives 1.33. The same customers and outcomes produce very different results at the same budget.

.. _qini-curve-id1:

.. container::

   .. image:: ../../_static/images/user_guide/metrics/qn80_reverse.svg
      :align: center
      :width: 100%
      :class: intro-art
      :alt: At 40%, the model beats random by 2.2 visitors. All three curves end at 2.

A falling curve can still be above random. At full coverage every ranking includes the same 50 treated customers. Multiplying the estimated effect of 4 percentage points by 50 gives the common endpoint.

.. math::

   Q(N)=N_T\cdot\widehat{\mathrm{ATE}}=50\cdot0.04=2

.. _#area-under-qini-curve:
.. _qini-auc:
.. _#what-does-the-coefficient-mean:

Qini coefficient
================

As with :ref:`normalized AUUC <#area-under-the-uplift-curve>`, we compare two areas above the random baseline. In the :ref:`Qini curve sketch <qini-sketch>`, :math:`S_1` is the area between the model and random selection. :math:`S_2` is the entire area between the perfect curve and random selection, including :math:`S_1`.

.. math::

   \mathrm{Qini}=\frac{S_1}{S_2}=\frac{A_{\mathrm{model}}-A_{\mathrm{random}}}{A_{\mathrm{perfect}}-A_{\mathrm{random}}}

Using customer counts on the horizontal axis, the five trapezoids under the model curve sum to 211.43. The random triangle has area 100 × 2 ÷ 2 = 100. The default perfect curve has area 1,078.

.. image:: ../../_static/images/user_guide/metrics/qn80_fraction.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: 111.43 divided by 978 gives a Qini coefficient of about 0.114.

Matching the random area gives 0. Matching the perfect area gives 1. In this example reversing the order gives −0.087. If the reference and random areas coincide, the coefficient is undefined.

For ``by_group``, you can also :ref:`calculate this coefficient from two ROC AUC scores <#roc-auc>` with the default reference.

.. _#same-curve:

Can the same curve have different Qini coefficients?
====================================================

Consider four customers. At the high score, the email recipient visits and the control does not. At the low score, the opposite happens. Both strategies give the points (0, 0), (2, 1) and (4, 0). The random line is flat.

.. image:: ../../_static/images/user_guide/metrics/qini_perfect_areas.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Both model areas equal 2. Perfect areas are 3 and 2.

With ``negative_effect=True``, the best pooled ranking can put the treated visitor first and the control visitor last. Its gain stays at 1 from customer 1 to customer 3. With equal coverage, the model already ranks the treated visitor first and the control visitor last within their groups. It reaches the best possible area of 2.

**Compare models using the same strategy.** Here the score rises from 0.667 to 1 solely because the reference changes. The next comparison uses ``overall``.

.. _qini-curve-normalization:

Why do Qini and normalized AUUC differ?
=======================================

The treatment share varies across cutoffs, so the two areas above random differ by more than a constant factor of two. The uplift curve gives 223.43 / 2,678.4 ≈ **0.083 for normalized AUUC**. The Qini curve gives 111.43 / 978 ≈ **0.114 for Qini**. Each metric uses its own perfect reference.

.. _#comparing-models:

Will AUUC and Qini always select the same model?
================================================

No. Take the same 100 customers and call the ranking above **Model A**. **Model B** swaps the third and fourth groups of 20 customers. Each customer keeps the same email assignment and visit outcome. Only the top 60 changes.

.. image:: ../../_static/images/user_guide/metrics/qn80_winners.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Model A wins on normalized AUUC (0.083 vs. 0.078). Model B wins on Qini (0.134 vs. 0.114).

At 60% coverage, **A wins on uplift** (6.17 vs. 5.49). But only 25 of A’s top 60 received the email, compared with 39 of B’s. Multiplying by each ranking’s treatment share reverses the result.

.. math::

   \begin{aligned}Q_A(60)&=\tfrac{25}{60}\cdot U_A(60)\approx 2.57\\Q_B(60)&=\tfrac{39}{60}\cdot U_B(60)\approx 3.57\end{aligned}

The curves agree at every other plotted cutoff, so this one difference decides which model has the larger area. **Normalized AUUC favors A, while the Qini coefficient favors B.** The reversal already happens before normalization.

If both rankings have the same constant treatment share at every cutoff, the two metrics preserve the same ordering. Random assignment makes similar shares likely in large groups, but it does not guarantee an exact split at every cutoff.

.. container:: guide-details

   **Reproduce the scores in scikit-uplift**

   Use the counts above. In each group of 20, assign all customers the same score. In the original group order, use (5, 4, 3, 2, 1) for A and (5, 4, 2, 3, 1) for B. Keep the same outcomes and assignments for both calls to :doc:`uplift_auc_score </api/metrics/uplift_auc_score>` and :doc:`qini_auc_score </api/metrics/qini_auc_score>` with default settings.

.. _auuc-qini-equality:

Why do AUUC and Qini coincide with by_group?
================================================

We just saw the metrics choose different models. What changes if we select the same fraction of each group?

**With** ``strategy="by_group"``, **normalized AUUC and the Qini coefficient are identical** in scikit-uplift when ``negative_effect=True`` and the reference area above random is nonzero.

At positive coverage q we select qT email recipients and qC controls. Their treatment share is always T/N. Use the :ref:`same interpolation within ties <auuc-group-coverage>` for both curves.

.. image:: ../../_static/images/user_guide/metrics/group_share.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: At one, two and three fifths of the audience, one in five selected customers received email.

Let :math:`\Delta(q)` be the difference in the two selected visit rates. Both curves start at zero. For positive coverage, only the number we multiply by changes.

.. math::

   Q(q)=qT\Delta(q),\qquad U(q)=qN\Delta(q)=\frac NT Q(q).

Try five customers. The only email recipient visits. In descending score order the four controls have outcomes 0, 1, 0, 1. At 25% coverage we count a quarter of the email recipient and one control. Qini reaches 0.25 and uplift reaches 1.25.

.. image:: ../../_static/images/user_guide/metrics/group_heights.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: On the same audience axis, uplift reaches 2.5 and Qini reaches 0.5. Every height scales by five.

The raw areas are 7.8125 and 1.5625. Both normalized scores are 0.5. With 80% treated, the multiplier would be 1.25 instead of 5.

Why does the multiplier disappear? The random lines join scaled endpoints. The perfect rankings both put treated visitors first and control visitors last within their groups. So the model, random and perfect areas all scale by :math:`c=N/T` on the same horizontal axis. Write their Qini areas as :math:`A_Q, B_Q, P_Q`.

.. math::

   \mathrm{AUUC}_{\rm norm}
   =\frac{c(A_Q-B_Q)}{c(P_Q-B_Q)}
   =\frac{A_Q-B_Q}{P_Q-B_Q}=\mathrm{Qini}.

.. image:: ../../_static/images/user_guide/metrics/group_cancel.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: The same scale factor cancels above and below the fraction bar.

Returning to our 100 customers, both normalized scores now favor Model B (0.1647) over Model A (0.1016).

.. note::

   **Which metric should I use?**

   With ``strategy="by_group"`` and the default Qini normalization, reporting both scores gives you the same information whenever the scores are defined. Choose the uplift curve to estimate additional visitors across the whole selected audience or the Qini curve to estimate additional visitors among selected email recipients.

.. _#strategy-winners:

Can the two strategies pick different models?
=============================================

Model C swaps only the last two score bands of A. At 80% coverage, ``overall`` now counts 35 email recipients and 45 controls. Its gain rises from 2 to 10 − 10 × 35/45 ≈ 2.22. Within control, C moves a visitor ahead of a band with no visitors. This hurts its separate ranking.

.. list-table::
   :header-rows: 1
   :class: intro-table metric-table

   * - Qini
     - A
     - C
   * - overall
     - 0.1139
     - **0.1185**
   * - by_group
     - **0.1016**
     - 0.0783

Each row uses one fixed denominator. The winner changes because the areas above random change.

.. _#negative-effect:

What does negative_effect change?
=================================

The diagram uses ``overall``. For ``by_group`` with ``negative_effect=False``, the coefficient requires a visit rate difference strictly between 0 and 1.

The ``negative_effect`` parameter changes the **reference curve**. The model, the random baseline and the numerator stay fixed. By default the reference can fall. With ``False`` it assumes no negative effects and stays flat once it reaches the final gain.

.. image:: ../../_static/images/user_guide/metrics/qn80_reference.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Purple reference curves with identical green model curves and dashed random baselines.

The purple reference on the right has area 198. Its area above random is only 98, less than the model’s 111.43. That’s how the coefficient can **exceed 1** under this assumption. Keep the test set, reference setting and package version fixed when comparing models.

.. container:: guide-details

   **How scikit-uplift builds the reference**

   :doc:`perfect_qini_curve </api/metrics/perfect_qini_curve>` maximizes trapezoidal area by default, allowing ties. Here it places the 12 treated visitors first, ties the 78 nonvisitors, then adds the 10 control visitors. The points are (0, 0), (12, 12), (90, 12) and (100, 2). With many control visitors, placing treated nonvisitors last can give a larger area.

   With ``negative_effect=False``, the points are (0, 0), (2, 2) and (100, 2). This setting requires nonnegative observed net gain.

.. _#how-large-can-qini-be:

How large can Qini be?
======================

Can an effective campaign score close to zero?
----------------------------------------------

Yes. Suppose an email raises every customer’s visit probability by 20 percentage points. Any audience of the same size has the same expected gain, so ranking offers no expected advantage over random selection. Now keep the average effect fixed but let the effects vary across five equally sized groups.

.. image:: ../../_static/images/user_guide/metrics/qn80_effects.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Effects in percentage points for five equal groups, constant at 20 or varying from 50 to 0.

The bars show effects in percentage points. On the right, targeting the first group gives an expected 50 extra visitors per 100 emails, compared with 20 under random selection.

Can the best ordering of groups have a low score?
-------------------------------------------------

Consider two synthetic purchase experiments. Both rank three equal groups by their true effects of 12, 8 and 0 percentage points. Both yield 6, 10 and 10 additional buyers at the same cutoffs. Baseline purchase rates differ, changing how many treated buyers the perfect ranking can put first.

.. image:: ../../_static/images/user_guide/metrics/qn80_datasets.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Same area of 600 above random, different reference areas of 16,850 and 1,450.

The scores differ by more than a factor of ten even though the targeting decisions are identical. **Compare rankings on the same holdout.** At your actual budget, report the estimated gain and its uncertainty.

.. container:: guide-details

   Check the buyer counts and areas

   Each group contains 50 email recipients and 50 controls. Scores tie within groups.

   .. _qini-curve-id2:

   .. list-table:: Buyers per 50 (email, control)
      :header-rows: 1
      :class: intro-table metric-table

      * - Effect
        - A
        - B
      * - +12 points
        - (33, 27)
        - (6, 0)
      * - +8 points
        - (27, 23)
        - (4, 0)
      * - 0 points
        - (20, 20)
        - (0, 0)

   At 100, 200 and 300 customers the gains are 6, 10 and 10. The model area is 2,100 and the random area is 1,500. The perfect areas are 18,350 and 2,950. Subtract 1,500 from each area before dividing.

   For :ref:`RATE QINI <rank-average-treatment-effect>`, the best order gives about **0.01333 extra buyers per eligible customer** above random, averaged across coverage levels. Each group is split evenly, with a 50% chance of email. So double the extra buyers to estimate the effect of emailing everyone selected. Divide both axes by 300 to get coverage and gain per eligible customer. The area is 600 × 2 / 300², with no perfect reference.

.. _#roc-auc:

How is Qini related to ROC AUC?
===============================

Can we calculate Qini using two ordinary ROC AUC scores? **Yes, for by_group with negative_effect=True.** Use each customer’s binary visit indicator as the label and the same predicted uplift as the score in both groups.

.. _#roc-pairs:

Two groups, two ranking problems
--------------------------------

Pick a visitor and a nonvisitor from the same group. A win means the visitor ranks higher. ROC AUC gives one point for a win and half a point for a tie, averaged over all pairs. In this small example each group has 4 visitors and 5 nonvisitors, giving **20 pairs per group**.

.. image:: ../../_static/images/user_guide/metrics/qini_roc_pairs.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Visitors rank above nonvisitors in 16 of 20 email pairs and 7 of 20 control pairs.

In the email group, visitors near the top increase estimated gain. In the control group, visitors near the top raise the estimate of how many people would have visited anyway. We subtract that estimate. So, holding the other terms fixed, **a lower control AUC increases Qini**. We never observe both outcomes for one person.

.. _#auc-difference:

When Qini is the difference between two AUCs
--------------------------------------------

Both rows have the same visit rate, so their binary outcomes have equal variance. Whenever these variances are equal and positive, the formula simplifies.

.. math::

   Q_{\rm by\_group}=\mathrm{AUC}_T-\mathrm{AUC}_C

.. math::

   {\color{#08794c}0.80}-{\color{#8653bd}0.35}=\boxed{0.45}

.. image:: ../../_static/images/user_guide/metrics/qini_roc_examples.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: With equal outcome variances, two AUCs of 0.90 give zero Qini.

**Both AUCs can be 0.90 and Qini can still be zero.** A score that predicts visits equally well in both groups can be useful for response modeling yet show no overall ranking advantage for uplift.

.. _#weighted-auc:

What if the visit rates differ?
-------------------------------

The :ref:`same identity <auuc-qini-equality>` extends the following ROC AUC formula to normalized AUUC with ``by_group``.

Let p be the visit rate in each group. Its variance weight is v = p(1 − p). Convert each AUC to a Gini coefficient, G = 2 AUC − 1, then subtract the weighted control term.

.. math::

   Q_{\rm by\_group}=\frac{v_T G_T-v_C G_C}{v_T+v_C}

A group with only one outcome has undefined AUC. Its entire weighted term is zero. If both weights vanish, Qini is undefined. Otherwise the result lies between −1 and 1.

.. container:: guide-details

   **Proof using visitor–nonvisitor pairs**

   In one group of m customers, let F(q) count visitors in the top fraction q divided by m. Give tied scores their average rank r, starting at 1. With linear interpolation, a visitor contributes (m + ½ − r)/m² to the integrated curve. Subtracting the baseline area p/2 centers each rank.

   .. math::

      \begin{aligned}&\int_0^1[F(q)-qp]\,dq\\&=\frac{1}{m^2}\sum_{i:Y_i=1}\left(\frac{m+1}{2}-r_i\right)\end{aligned}

   Each centered rank is half the number ranked below minus half the number ranked above. Visitor–visitor comparisons cancel. Of the m²p(1 − p) mixed pairs, each win contributes ½, each loss −½ and each tie zero.

   .. math::

      \int_0^1[F(q)-qp]\,dq=v(\mathrm{AUC}-\tfrac12)

   Subtract the control integral from the treatment integral and multiply by the treatment size T. The perfect ranking puts visitors first in treatment and last in control, giving T(v_T + v_C)/2 above random. Divide by this area. Changing the horizontal scale from q to Nq multiplies both areas by N.

.. _#hillstrom-auc:

Verify the identity on Hillstrom
--------------------------------

Use the full Men’s E-Mail and No E-Mail arms of Hillstrom. Rank more recent buyers first using months since their last purchase. This fixed rule gives many ties and needs no training. Both groups contain visitors and nonvisitors. Run with scikit-uplift 0.9.0 or later.

.. code-block:: python

   import numpy as np
   from sklearn.metrics import roc_auc_score
   from sklift.datasets import fetch_hillstrom
   from sklift.metrics import qini_auc_score

   full_X, full_y, group = fetch_hillstrom(target_col="visit", return_X_y_t=True)
   keep = group.isin(["Mens E-Mail", "No E-Mail"])
   full_y = full_y[keep].to_numpy()
   t = (group[keep] == "Mens E-Mail").to_numpy()
   full_score = -full_X.loc[keep, "recency"].astype(float).to_numpy()

   def components(mask):
       p = full_y[mask].mean()
       return p * (1 - p), roc_auc_score(full_y[mask], full_score[mask])

   vt, at = components(t)
   vc, ac = components(~t)
   q = (vt * (2 * at - 1) - vc * (2 * ac - 1)) / (vt + vc)
   print(f"Treatment ROC AUC: {at:.6f}")
   print(f"Control ROC AUC: {ac:.6f}")
   scores = {}
   for strategy in ("overall", "by_group"):
       value = qini_auc_score(full_y, full_score, t.astype(int), strategy=strategy)
       scores[strategy] = value
       print(f"Qini ({strategy}): {value:.6f}")
   print(f"Qini from two ROC AUCs: {q:.6f}")
   np.testing.assert_allclose(scores["by_group"], q, atol=1e-12)

.. code-block:: text

   Treatment ROC AUC: 0.559925
   Control ROC AUC: 0.577692
   Qini (overall): 0.011849
   Qini (by_group): 0.012917
   Qini from two ROC AUCs: 0.012917

The last line reproduces the ``by_group`` Qini coefficient using the two ROC AUCs and the visit rates. It agrees even with tied scores. To calculate ``overall``, we also need to know how the two groups interleave in the ranking.

To compare trained models, :doc:`plot the two Lenta Qini curves </tutorials/compare-uplift-models-with-qini>`. Does the model you prefer at one budget also lead across the full ranking?

.. _#choosing-qini:

Which Qini strategy should I use?
=================================

Choose ``overall`` to evaluate one common score threshold or reproduce earlier scikit-uplift results. Choose ``by_group`` to compare equal fractions of the two experimental groups. This is an offline comparison. In a new campaign, score customers before assigning any treatment.

Choose the rule before comparing models. If one group is small, inspect group counts and uncertainty under both rules. Interpolation cannot supply missing evidence.

.. _#related-metrics:

Which measure fits your experiment?
===================================

Use the classic Qini coefficient for a binary outcome with a common random assignment probability. For a fixed budget, check :doc:`Uplift@k <uplift-at-k>` or :doc:`read the Lenta curve at 10% coverage </tutorials/uplift-metrics>`.

:ref:`RATE QINI <#population-qini-limit>` measures gain above random in outcome units per eligible customer, averaged across coverage levels, without a perfect denominator. For spending or varying assignment probabilities, continue to :ref:`cumulative gain <cumulative-gain>`.

.. _qini-python-examples:

Python examples
===============

How much does the Qini coefficient change when we switch from a single ranking to separate rankings for the two groups?

Keep the predictions fixed and plot both Qini strategies on the same axes. Each coefficient uses its own perfect curve.

.. container:: guide-details

   Prepare the Hillstrom data and train a T-learner (scikit-uplift 0.9.0+)

   .. literalinclude:: ../../_examples/hillstrom_ranking.py
      :language: python

.. code-block:: python

   import numpy as np
   from sklift.metrics import qini_auc_score, uplift_auc_score
   from sklift.viz import plot_qini_curve
   import matplotlib.pyplot as plt

   fig, ax = plt.subplots()
   for strategy in ["overall", "by_group"]:
       q = qini_auc_score(y_test, score, w_test, strategy=strategy)
       auuc = uplift_auc_score(y_test, score, w_test, strategy=strategy)
       print(strategy, auuc, q)
       if strategy == "by_group":
           np.testing.assert_allclose(auuc, q)
       plot_qini_curve(y_test, score, w_test, strategy=strategy, ax=ax, name=strategy)
   plt.show()

**Full notebook** · :doc:`Compare two models with Qini </tutorials/compare-uplift-models-with-qini>`

.. _qini-curve-references:

References
==========

1️⃣ Radcliffe (2007). `Using control groups to target on predicted lift <https://www.research.ed.ac.uk/en/publications/using-control-groups-to-target-on-predicted-lift-building-and-ass/>`__\ .

2️⃣ Radcliffe & Surry (2011). `Real-World Uplift Modelling with Significance-Based Uplift Trees <https://stochasticsolutions.com/pdf/sig-based-up-trees.pdf#page=10>`__\ , §§4.1–4.3.

3️⃣ Yadlowsky et al. (2025). `Evaluating Treatment Prioritization Rules via Rank-Weighted Average Treatment Effects <https://pmc.ncbi.nlm.nih.gov/articles/PMC12002561/>`__\ .

4️⃣ Rzepakowski & Jaroszewicz (2010). `Decision Trees for Uplift Modeling <https://home.ipipan.waw.pl/sj/pdf/ICDM10web.pdf#page=7>`__\ .

5️⃣ Surry & Radcliffe (2011). `Quality Measures for Uplift Models <https://stochasticsolutions.com/pdf/kdd2011late.pdf#page=6>`__\ .

6️⃣ Yi & Frost (2020). `Adjusted Qini (§3.1.3) <https://ryi.me/papers/uplift_eval.pdf#page=4>`__\ .

7️⃣ Betlei, Diemert & Amini (2020). `CLDM workshop paper on uplift ranking and AUC <https://causalrlworkshop.github.io/pdf/CLDM_13.pdf#page=4>`__\ .

8️⃣ Betlei, Diemert & Amini (2020). `Uplift Modeling with Generalization Guarantees <https://arxiv.org/pdf/2012.09897#page=13>`__\ .
