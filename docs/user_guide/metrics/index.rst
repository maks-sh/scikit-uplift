.. _uplift-metrics-guide:

Uplift metrics
**************

.. _index-evaluation:

Use **uplift metrics** to evaluate predictions on a :doc:`held-out randomized experiment <../introduction/data_collection>`. Fix the model before looking at test outcomes. Score every test customer using only features available before treatment, including customers assigned to control.

.. _index-ranking:

What data do we need?
=====================

Most ranking metrics take three aligned vectors. For customer *i*, record whether they visited within two weeks, the model’s predicted change in visit probability and their original email assignment. Keep the same customer order in all three vectors.

.. image:: ../../_static/images/user_guide/metrics/eval90_vectors.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: metric takes observed outcomes, predicted uplift and treatment assignments in matching customer order.

.. hint::

   In scikit-uplift, these inputs are ``y_true`` (observed outcomes), ``uplift`` (predicted effects) and ``treatment`` (assignment). :ref:`Cumulative gain <cumulative-gain-curve-propensity>` and :doc:`RATE <rate>` also require assignment probabilities.

.. _#external-predictions:

Already have uplift predictions?
================================

Keep your trained model. For each test customer, pass the predicted effect of sending the email versus sending nothing. Match each score to the same customer’s observed visit and email assignment.

.. image:: ../../_static/images/user_guide/metrics/metrics_model_inputs.svg
   :align: center
   :width: 100%
   :class: intro-art
   :alt: Predictions from scikit-uplift, CausalML or EconML supply the uplift vector. The experiment supplies y_true and treatment.

Try the :doc:`CausalML and EconML tutorial </tutorials/evaluate-causalml-econml>` to evaluate a T-learner and a causal forest on the same Hillstrom test set.

In the :doc:`Hillstrom case study </tutorials/hillstrom-campaign>`, choose
10,000 email recipients and use paired estimates to check whether an uplift
ranking brings in more visitors than a response model.

.. _index-compare:

Let’s start with :doc:`Uplift@k <uplift-at-k>`. For the :ref:`100 customers in the Introduction example <#compare>`, how much would emailing the top 20% change their visit rate?

.. _index-calibration:

To check the size of predicted effects, see :doc:`uplift calibration <uplift-calibration>`. For a quick comparison, jump to :doc:`Choosing an uplift metric <choosing-an-uplift-metric>`.

.. _index-choose:

.. toctree::
   :maxdepth: 1
   :caption: Contents

   uplift-at-k
   uplift-by-percentile
   uplift-curve
   qini-curve
   cumulative-gain-curve
   rate
   uplift-calibration
   choosing-an-uplift-metric

Python examples
===============

Use the :doc:`T-learner <../models/two_models>` from the Hillstrom example to predict how the men’s email changes visit probability. Evaluate only held-out customers (scikit-uplift 0.9.0 or later).

Check that the three test vectors line up, then estimate visit uplift for the top 20%.

.. code-block:: python

   from sklearn.model_selection import train_test_split
   from sklearn.tree import DecisionTreeClassifier
   from sklift.datasets import fetch_hillstrom
   from sklift.models import TLearner

   X, y, arm = fetch_hillstrom(target_col="visit", return_X_y_t=True)
   keep = arm.isin(["Mens E-Mail", "No E-Mail"])
   X = X.loc[keep, ["recency", "history"]]
   w = (arm[keep] == "Mens E-Mail").astype(int)
   train, test = train_test_split(X.index, test_size=0.3, random_state=42)

   tree = DecisionTreeClassifier(max_depth=4, min_samples_leaf=200, random_state=42)
   model = TLearner(tree)
   model.fit(X.loc[train], y.loc[train], w.loc[train])
   score = model.predict(X.loc[test]).reshape(-1)
   y_test, w_test = y.loc[test].to_numpy(), w.loc[test].to_numpy()

   from sklift.metrics import uplift_at_k

   print(y_test.shape, score.shape, w_test.shape)
   effect = uplift_at_k(y_test, score, w_test, strategy="overall", k=0.2)
   print(f"Top 20%: {100 * effect:.2f} pp")

**Full notebook** · :doc:`Hillstrom campaign </tutorials/hillstrom-campaign>`

.. _index-references:

References
==========

1️⃣ Radcliffe & Surry (2011). `Real-World Uplift Modelling with Significance-Based Uplift Trees <https://stochasticsolutions.com/pdf/sig-based-up-trees.pdf#page=10>`__\ , §§4.1–4.3.

2️⃣ Yadlowsky et al. (2025). `Evaluating Treatment Prioritization Rules via Rank-Weighted Average Treatment Effects <https://pmc.ncbi.nlm.nih.gov/articles/PMC12002561/>`__\ .
