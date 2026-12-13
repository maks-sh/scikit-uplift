.. _SoloModel:

*********************************
Single model approaches
*********************************

.. meta::
    :description:
        An S-learner predicts a customer's outcome with and without treatment. See how
        SoloModel estimates uplift from the difference between those predictions.

:class:`.SoloModel` implements the S-learner. It trains one model on both groups
and uses a feature to record who received treatment.

Single model with treatment as feature
========================================

The treatment flag is ``1`` for customers in the treatment group and ``0`` for those in the control group.
To estimate uplift for a customer, predict their outcome twice, first with the flag set to ``1``
and then with it set to ``0``. Subtract the prediction without treatment from the prediction with treatment.

.. image:: ../../_static/images/SoloModel.png
    :align: center
    :alt: Solo model dummy method

.. hint::
    In sklift this approach corresponds to the  :class:`.SoloModel` class and the **dummy** method.

Treatment interaction
=========================

The single model approach has various modifications. For instance, we can update the number of attributes in the training set by adding
the product of each attribute and the treatment flag:

.. image:: ../../_static/images/SoloModel_treatment_intercation.png
    :align: center
    :alt: Solo model treatment interaction method

.. hint::
    In sklift this approach corresponds to the :class:`.SoloModel` class and the **treatment_interaction** method.

Multiple treatments
===================

Train one model on all groups, with one row per observation and one flag per treatment.
Set only the flag for the treatment the customer received to ``1``.
For customers in the control group, set all flags to ``0``.

To make predictions for a customer, keep the customer's features fixed.
First set all flags to ``0``, then switch on one flag at a time.
Subtract the same control prediction from each treatment prediction.

.. image:: ../../_static/images/SoloModel_multiple_treatments.png
    :align: center
    :alt: One model uses flags (0, 0) for control, (1, 0) for A and (0, 1) for B. Both uplift estimates use the same control prediction.

.. hint::
    In sklift this approach corresponds to the :doc:`MultiTreatmentSLearner </api/models/MultiTreatmentSLearner>`
    class and the **dummy** method.

The product of a feature and a treatment flag equals the feature in that treatment group
and zero in all other groups. Adding these products allows a linear model to learn
a different coefficient for the same feature in each group.

.. hint::
    In sklift this approach corresponds to the :doc:`MultiTreatmentSLearner </api/models/MultiTreatmentSLearner>`
    class and the **treatment_interaction** method, which is used by default.

References
==========

1️⃣ Lo, Victor. (2002). The True Lift Model - A Novel Data Mining Approach to Response Modeling in Database Marketing. SIGKDD Explorations. 4. 78-86.

.. _examples-using-sklift-models-solomodel:

Examples
========

:doc:`Explain a SoloModel uplift prediction with SHAP </tutorials/uplift-model-shap-values>`.

:doc:`Estimate uplift for two emails with an S-learner on the Hillstrom dataset </tutorials/multi-treatment-uplift>`.

**Compare uplift models on X5 RetailHero**

Train an S-learner and compare it with other uplift approaches in a retail SMS campaign.

:doc:`Read in English </tutorials/retailhero-uplift-models>` ·
:doc:`Read in Russian </tutorials/retailhero-uplift-models-ru>`.
