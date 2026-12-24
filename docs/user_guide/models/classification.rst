.. _approach-classification:

**************************
Uplift modeling approaches
**************************

Uplift modeling techniques can be grouped into :guilabel:`data preprocessing` and :guilabel:`data processing` approaches.

.. meta::
    :description:
        Compare uplift modeling techniques that change the training data with methods that
        change how a model learns. See where single models, two models and uplift trees fit.

.. image:: ../../_static/images/user_guide/ug_uplift_approaches.png
    :align: center
    :alt: Classification of uplift modeling techniques: data preprocessing and data processing

How does an S-learner differ from a T-learner?
==============================================

A shop randomly chooses which customers receive a coupon. The other customers
receive no coupon. For each customer, we want to estimate the chance of a
purchase in both cases.

* An **S-learner** (:doc:`SLearner </api/models/SLearner>` or :ref:`SoloModel <SoloModel>`)
  trains one model on both groups. It uses a treatment flag to record who
  received a coupon. For the same customer, it makes one prediction with
  the flag set to 1 (coupon sent) and another with the flag set to 0 (no coupon sent).
* A **T-learner** (:doc:`TLearner </api/models/TLearner>` or :ref:`TwoModels <TwoModels>`
  with ``method="vanilla"``) trains two independent models. One learns from
  customers who received the coupon and the other
  learns from customers who did not. Both models predict the chance of a
  purchase for the same customer.

Both approaches subtract the predicted chance without a coupon from the
predicted chance with one. For example, 20% with a coupon and 15% without one
give an estimated uplift of 5 percentage points.

Data preprocessing
====================

In the :guilabel:`preprocessing` approaches, existing out-of-the-box learning methods are used, after pre- or post-processing of the data and outcomes.

A popular and generic data preprocessing approach is :ref:`the flipped label approach <ClassTransformation>`, also called class transformation approach.

Other data preprocessing approaches extend the set of predictor variables to allow for the estimation of uplift. An example is :ref:`the single model with treatment as feature <SoloModel>`.

Data processing
====================

In the :guilabel:`data processing` approaches, new learning methods and methodologies are developed that aim to optimize expected uplift more directly.

Data processing techniques include two categories: :guilabel:`indirect` and :guilabel:`direct` estimation approaches.

:guilabel:`Indirect` estimation approaches include :ref:`the two-model model approach <TwoModels>`.

:guilabel:`Direct` estimation approaches are typically adaptations from decision tree algorithms. The adoptions include modified the splitting criteria and dedicated pruning techniques.

References
==========

1️⃣ Devriendt, Floris, Tias Guns and Wouter Verbeke. “Learning to rank for uplift modeling.” ArXiv abs/2002.05897 (2020): n. pag.
