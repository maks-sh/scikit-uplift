***********
Quick Start
***********

.. meta::
   :description: Train an S-learner with scikit-uplift, predict treatment effects on a validation set and compare uplift models with Qini curves.

This example requires scikit-uplift 0.8.0 or later. The optional Qini
strategy below requires 0.9.0 or later.

Follow the RetailHero tutorial in :doc:`English <tutorials/retailhero-uplift-models>`
or :doc:`Russian <tutorials/retailhero-uplift-models-ru>` for a worked example.

.. _train-and-predict-your-uplift-model:

Train an uplift model and make predictions
==========================================

Generate two independent samples from the same experiment. Each customer has a
50% chance of receiving the message (``treatment=1``). The outcome ``y`` records
whether the customer bought the product (1 for yes, 0 for no).

.. code-block:: python

    from sklearn.linear_model import LogisticRegression
    from sklift.datasets import make_uplift_classification
    from sklift.models import SLearner

    X_train, y_train, treatment_train = make_uplift_classification(
        n_samples=4000, random_state=42
    )
    X_val, y_val, treatment_val = make_uplift_classification(
        n_samples=2000, random_state=43
    )

    model = SLearner(LogisticRegression(), method="treatment_interaction")
    model.fit(X_train, y_train, treatment_train)
    uplift = model.predict(X_val)

Evaluate your uplift model
==========================

With one treatment and a control group, ``SLearner.predict`` returns an array
of shape ``(n_samples, 1)``. Its only column gives the estimated change in
purchase probability for each customer. Pass this column to the ranking metrics.

.. code-block:: python

    from sklift.metrics import uplift_at_k, qini_auc_score, uplift_auc_score

    scores = uplift[:, 0]
    uplift_30 = uplift_at_k(y_val, scores, treatment_val, strategy="overall", k=0.3)
    qini = qini_auc_score(y_val, scores, treatment_val)
    uplift_auc = uplift_auc_score(y_val, scores, treatment_val)
    print(f"Uplift in the top 30% = {100 * uplift_30:.1f} percentage points")

By default, :doc:`qini_auc_score <api/metrics/qini_auc_score>` ranks all
customers together (``strategy="overall"``). One score threshold selects
the audience. With ``strategy="by_group"``, the metric selects the same
fraction of the treatment and control groups in separate rankings.

.. code-block:: python

    qini_by_group = qini_auc_score(y_val, scores, treatment_val, strategy="by_group")
    print(f"Overall Qini = {qini:.4f}, by-group Qini = {qini_by_group:.4f}")

Use ``"by_group"`` for offline evaluation on experimental data. When you
choose whom to contact in a future campaign, customers have no treatment
or control assignment yet. Each strategy has its own perfect curve.
Keep ``strategy`` and ``negative_effect`` fixed when comparing models.

.. _vizualize-the-results:

Visualize the results
=====================

Compare the S-learner with ``ClassTransformation`` on the same validation set.
Class transformation works here because the outcome is binary and treatment
is assigned at random with probability 0.5 for every customer.

.. code-block:: python

    import matplotlib.pyplot as plt
    from sklift.models import ClassTransformation
    from sklift.viz import plot_qini_curve

    comparison = ClassTransformation(LogisticRegression())
    comparison.fit(X_train, y_train, treatment_train)
    comparison_scores = comparison.predict(X_val)

    fig, ax = plt.subplots(figsize=(8, 5))
    plot_qini_curve(y_val, scores, treatment_val, name="S-learner", ax=ax)
    plot_qini_curve(
        y_val, comparison_scores, treatment_val, name="Class transformation",
        random=False, perfect=False, ax=ax
    )
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2)
    fig.tight_layout()
    plt.show()

.. image:: _static/images/quick_start_qini.png
    :target: _static/images/quick_start_qini.svg
    :alt: Qini curves for the S-learner and class transformation (both AUCs round to 0.11), with random and perfect rankings

.. code-block:: python

    from sklift.viz import plot_uplift_curve

    fig, ax = plt.subplots(figsize=(8, 5))
    plot_uplift_curve(y_val, scores, treatment_val, name="S-learner", ax=ax)
    plot_uplift_curve(
        y_val, comparison_scores, treatment_val, name="Class transformation",
        random=False, perfect=False, ax=ax
    )
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2)
    fig.tight_layout()
    plt.show()

.. image:: _static/images/quick_start_uplift.png
    :target: _static/images/quick_start_uplift.svg
    :alt: Uplift curves for the S-learner and class transformation (both AUCs round to 0.13), with random and perfect rankings

.. code-block:: python

    from sklift.viz import plot_uplift_by_percentile

    axes = plot_uplift_by_percentile(y_val, scores, treatment_val, kind="bar")
    axes[1].legend(loc="upper right", ncol=2)
    plt.subplots_adjust(bottom=0.15)
    plt.show()

From 0.9.0, the title shows the difference in purchase rates across all
2,000 validation customers (5.62 percentage points). This value stays the
same if we reverse the ranking. For the 30% contact budget, use the
22.0 percentage point difference in the top 30% instead.

.. image:: _static/images/quick_start_uplift_by_percentile.png
    :target: _static/images/quick_start_uplift_by_percentile.svg
    :alt: Uplift and response rates by S-learner score decile, with overall uplift of 0.0562

See the API for :doc:`sklift.models <api/models/index>`, :doc:`sklift.metrics <api/metrics/index>`
and :doc:`sklift.viz <api/viz/index>`.
