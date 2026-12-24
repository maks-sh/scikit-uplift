.. _TwoModels:

**************************
Two models approaches
**************************

.. meta::
    :description:
        A T-learner fits separate models for treatment and control. See how TwoModels
        estimates uplift and how its dependent variants use one model's predictions in the
        other.

.. _in the scikit-learn documentation: https://scikit-learn.org/stable/modules/calibration.html

The two models approach can be found in almost every uplift modeling research. It is often used as a baseline model.

Two independent models
==========================

.. hint::
    In sklift this approach corresponds to the :class:`sklift.models.TwoModels` class and the **vanilla** method.

The main idea is to estimate the conditional probabilities of the treatment and control groups separately.

1. Train the first model using the treatment set.
2. Train the second model using the control set.
3. Inference: subtract the control model scores from the treatment model scores.

.. image:: ../../_static/images/TwoModels_vanila.png
    :align: center
    :alt: Two independent models vanilla

The main disadvantage of this method is that if the uplift signal is weak, it can be lost since both models focus on predicting an original response, not the uplift.

Two dependent models
========================

The dependent data representation approach is based on the classifier chain method originally developed
for multi-class classification problems. The idea is that if there are :math:`L` different labels, you can build
:math:`L` different classifiers, each of which solves the problem of binary classification and in the learning process,
each subsequent classifier uses the predictions of the previous ones as additional features.
The authors of this method proposed to use the same idea to solve the problem of uplift modeling in two stages.

.. hint::
    In sklift this approach corresponds to the :class:`.TwoModels` class and the **ddr_control** method.

At the beginning, we train the classifier based on the control data:

.. math::
    P^C = P(Y=1| X, W = 0),

Next, we estimate the :math:`P_C` predictions and use them as a feature for the second classifier.
It effectively reflects a dependency between treatment and control datasets:

.. math::
    P^T = P(Y=1| X, P_C(X), W = 1)

To get the uplift for each observation, calculate the difference:

.. math::
    uplift(x_i) = P^T (x_i, P_C(x_i)) - P^C(x_i)

Intuitively, the second classifier learns the difference between the expected probability in the treatment and the control sets which is
the uplift.

.. image:: ../../_static/images/TwoModels_ddr_control.png
    :align: center
    :alt: Two independent models dependent data representation control

Similarly, you can first train the :math:`P_T` classifier and then use its predictions as a feature for
the :math:`P_C` classifier.

.. hint::
    In sklift this approach corresponds to the :class:`.TwoModels` class and the **ddr_treatment** method.

There is an important remark about the data nature.
It is important to calibrate the model's scores into probabilities if treatment and control data have a different nature.
Model calibration techniques are well described `in the scikit-learn documentation`_.

.. Keep this heading distinct from the one in solo_model in the single-page archive.
.. |multiple-treatments-independent| replace:: Multiple treatments

|multiple-treatments-independent|
=================================

We can extend the independent two-model approach by fitting one model for each distinct
treatment label, including the control. With two treatments (A and B) and a control group (C),
we train three models and get two uplift estimates for each customer.

1. Train each model on the observations in its own group.
2. For each customer, use the same features in all three models to predict the probability of a response.
3. Subtract the prediction for C from each of the predictions for A and B.

.. image:: ../../_static/images/TwoModels_multiple_treatments.png
    :align: center
    :alt: Train separate models for A, B and control C. For each customer, subtract the same control prediction from the predictions for A and B.

The control model is trained once and used in every comparison.
A small group may have too few observations to train its own model reliably.

.. hint::
    :doc:`TLearner </api/models/TLearner>` uses ``control=0`` by default.
    For a different control label, pass it explicitly, for example ``control="No E-Mail"``.
    It fits a separate model for each group, including control.

With classifiers, ``predict_outcomes(X)`` returns the probability of class 1 for each group.
For treatments A and B and control C, the columns follow ``outcome_labels_`` (C, A, B).
The two columns of ``predict(X)`` follow ``treatment_labels_`` (A, B) and give the differences A − C and B − C.
With one treatment and a control group, use ``model.predict(X)[:, 0]`` to get
a one-dimensional array like the one returned by ``TwoModels.predict(X)``.

With one active treatment, binary uplift metrics expect 0 for control and 1 for treatment.
Store the assignments in a pandas Series with the same index as the outcomes and use
``(treatment != model.control_).astype(int)`` for these metrics. Keep the original labels
for ``fit`` and :doc:`make_policy_scorer </api/metrics/make_policy_scorer>`.

For spending, fit a regressor such as ``TLearner(Ridge(), control="C")``. Each column of
``predict`` then estimates the change in spending relative to C. To choose a different model
for each group, pass a dictionary with exactly the observed labels as keys, including control.
For example, ``TLearner({0: ctrl, 1: offer})`` fits the two independent models used by
``TwoModels(offer, ctrl, method="vanilla")``. Keep using ``TwoModels`` for DDR.

Use classifiers for all groups or regressors for all groups. With a shared estimator,
tune parameters such as ``estimator__max_depth``. With a dictionary, search over complete
dictionaries via ``estimator``. Scikit-learn does not expose individual keys as parameters.

Pass one ``sample_weight`` vector in training row order. The learner selects each group's
weights along with its rows. Use ``fit_params_by_arm`` for fixed options keyed by group.
Only the specified groups receive these options, unchanged. With metadata routing enabled,
the final estimator of each weighted pipeline must request ``sample_weight=True``.

For weighted fits, the final predictor must declare ``sample_weight`` in ``fit``.
Accepting only ``**kwargs`` is insufficient. With metadata routing off, weights pass
through ``Pipeline`` and ``TransformedTargetRegressor``, including its default
``LinearRegression``. With routing on, supply a predictor that requests weights
inside either wrapper. Routing weights through ``TransformedTargetRegressor``
requires scikit-learn 1.6 or later. In this mode the learner rejects other routers,
including ``RANSACRegressor``, even if an inner model requests weights for ``fit``.
A router can send weights to ``score`` alone.

With metadata routing enabled, call
``model.set_fit_request(treatment=True, sample_weight=True)`` before passing the learner
to cross-validation or parameter search. This lets the outer router pass both the
assignments and the weights to the learner.

For classification, convert string outcomes to 0 and 1 before fitting, for example
``y.map({"no": 0, "yes": 1})`` for a pandas Series. With metadata routing enabled,
run a weighted parameter search around the learner. A search inside an arm could send
weights only to a transformer and is rejected.

References
==========

1️⃣ Betlei, Artem & Diemert, Eustache & Amini, Massih-Reza. (2018). Uplift Prediction with Dependent Feature Representation in Imbalanced Treatment and Control Conditions: 25th International Conference, ICONIP 2018, Siem Reap, Cambodia, December 13–16, 2018, Proceedings, Part V. 10.1007/978-3-030-04221-9_5.

2️⃣ Zhao, Yan & Fang, Xiao & Simchi-Levi, David. (2017). Uplift Modeling with Multiple Treatments and General Response Types. 10.1137/1.9781611974973.66.

.. _examples-using-sklift-models-twomodels:

Examples
========

:doc:`Which customers should receive an SMS? </tutorials/retailhero-uplift-models>` · :doc:`Russian version </tutorials/retailhero-uplift-models-ru>`
    Compare how independent and dependent models rank customers by predicted uplift in the X5
    RetailHero campaign.

:doc:`How does each email affect website visits? </tutorials/multi-treatment-uplift>`
    Fit one model per group in the Hillstrom experiment and compare both emails with the same
    control group.

:doc:`What explains one customer’s uplift prediction? </tutorials/uplift-model-shap-values>`
    Use SHAP to explain the difference between the predicted probabilities of a visit with and
    without an email.
