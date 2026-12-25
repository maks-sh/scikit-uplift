Uplift modeling datasets
========================

.. title:: Uplift modeling datasets for Python

.. meta::
   :description: Compare public uplift modeling datasets by treatment, outcome, experiment design, size, and license. Load them in Python and explore worked examples.

To check predictions against a known effect without downloading data, try
:doc:`make_uplift_classification </api/datasets/make_uplift_classification>`.
It assumes a constant control response rate and a linear effect of one feature.
See how to :doc:`compare model predictions with the true effect </tutorials/synthetic-uplift-classification>`.

Which customers are most likely to change their behavior because of an intervention?
Seven datasets support this uplift ranking task with a binary outcome. Choose from
:ref:`Hillstrom <#hillstrom>`, :ref:`Lenta BigTarget <#lenta>`,
:ref:`X5 RetailHero <#x5-retailhero>`, :ref:`MegaFon <#megafon>`,
:ref:`Criteo Uplift Prediction <#criteo-uplift>`, :ref:`Lazada <#lazada>`
and :ref:`Orange Belgium <#orange-belgium>`.

Two datasets in the catalog address related questions. :ref:`Gym <#gym>` measures
how attendance varies across incentive groups. :ref:`Criteo UVET <#criteo-uvet>`
asks which bid multiplier to use to maximize total advertising value within a budget.

* :ref:`Try a first uplift model with Hillstrom <#hillstrom>`. Compare one email campaign with
  the no-email group and use a visit or purchase as the binary outcome.
* :ref:`Study churn prevention with Orange Belgium <#orange-belgium>`. Customers were already at
  high risk of leaving. Use retention as the outcome to give a successful
  call a positive effect.
* :ref:`Evaluate targeted offers with Lazada <#lazada>`. Train on vouchers issued by the
  production policy and evaluate on the original randomized test sample.
* :ref:`Compare several incentives with Gym <#gym>`. Compare mean visits per
  participant within each experiment. The experiments share 45 reference
  participants, and teammates' attendance may be correlated.
* **Choose the Criteo experiment that matches the decision.**
  :ref:`Criteo Uplift Prediction <#criteo-uplift>` measures whether advertising
  changes visits or conversions. :ref:`Criteo UVET <#criteo-uvet>` compares five
  bid multipliers on value and spend under a budget.

To evaluate an uplift ranking with scikit-uplift's
:doc:`Qini AUC score </api/metrics/qini_auc_score>`, select one treatment arm
and one control arm, and encode both assignment and outcome as 0 or 1. Score
the model on held-out data. Random assignment in the evaluation set supports
a causal interpretation of the ranking.

.. _reported-treatment-and-response-figures:

Compare the datasets
--------------------

The linked exploratory data analysis (EDA) notebooks show the results by group.
Unless a group or split is named, rates cover the full release. Filtering the
data can change both the treatment share and the outcome rate.

Download sizes are rounded, compressed sizes from the
`versioned data releases <https://github.com/maks-sh/scikit-uplift-data#library-dataset-catalog>`__.
Rows refer to the unit used for evaluation. Follow the publisher link in the
last column for the source and reuse terms.

.. Prefix row labels with # to keep their Sphinx names distinct from the API
   labels while preserving short HTML fragments such as #hillstrom.

.. list-table::
   :class: uplift-dataset-comparison
   :header-rows: 1
   :widths: 26 40 34

   * - Dataset and Python resources
     - Treatment assignment and outcomes
     - Scale and data terms
   * - .. _#hillstrom:

       :ref:`Hillstrom / MineThatData <#hillstrom>`

       :doc:`Hillstrom loader </api/datasets/fetch_hillstrom>` ·
       :doc:`Email campaign analysis </tutorials/hillstrom-email-data-analysis>`

       `Visits by email group (EDA) <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_Hillstrom_dataset.ipynb>`__ ·
       `hillstrom-v1 <https://github.com/maks-sh/scikit-uplift-data/releases/tag/hillstrom-v1>`__
     - Customers were randomly assigned to a men's email, a women's email or no email,
       with about a third in each group. Over two weeks, 14.68% visited the website
       (``visit``) and 578 customers made a purchase (0.90%, ``conversion``).
       You can also compare ``spend``.
     - 64,000 customers · 443 kB.
       Hillstrom invited readers to analyze the data. The
       `original challenge <https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html>`__
       gives no explicit reuse license.
   * - .. _#lenta:

       :ref:`Lenta BigTarget <#lenta>`

       :doc:`Lenta loader </api/datasets/fetch_lenta>` ·
       :doc:`Store visit analysis </tutorials/lenta-uplift-data-analysis>`

       `Store visits by group (EDA) <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_Lenta_dataset.ipynb>`__ ·
       `lenta-v1 <https://github.com/maks-sh/scikit-uplift-data/releases/tag/lenta-v1>`__
     - The campaign group (``group="test"``) included 75.09% of customers. The public
       description does not say how customers were assigned. Across both groups,
       10.82% visited the store (``response_att``).
     - 687,029 customers · 145 MB.
       The `organizers' announcement <https://habr.com/ru/companies/microsoft/articles/506960/>`__
       describes participant access without specifying a reuse license.
   * - .. _#x5-retailhero:

       :ref:`X5 RetailHero <#x5-retailhero>`

       :doc:`RetailHero loader </api/datasets/fetch_x5>` ·
       :doc:`RetailHero purchase analysis </tutorials/x5-retailhero-data-analysis>`

       `Buyers by SMS group (EDA) <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_X5_dataset.ipynb>`__ ·
       `x5-v1 <https://github.com/maks-sh/scikit-uplift-data/releases/tag/x5-v1>`__
     - In the labeled training file (``uplift_train.csv.gz``), 49.98% of customers were
       assigned an SMS (``treatment_flg``). Across both groups, 61.99% made a purchase
       after the campaign (``target``). Use earlier receipts to build features.
     - 200,039 labeled customers · 620 MB across three files, including purchase
       history. Consult the
       `RetailHero competition materials <https://ods.ai/competitions/x5-retailhero-uplift-modeling/data>`__
       for reuse terms.
   * - .. _#megafon:

       :ref:`MegaFon Uplift Competition <#megafon>`

       :doc:`MegaFon loader </api/datasets/fetch_megafon>` ·
       :doc:`MegaFon conversion analysis </tutorials/megafon-uplift-data-analysis>`

       `Purchases by group (EDA) <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_Megafon_dataset.ipynb>`__ ·
       `megafon-v1 <https://github.com/maks-sh/scikit-uplift-data/releases/tag/megafon-v1>`__
     - In this synthetic dataset, 50.06% of customers were in the treatment group.
       The overall purchase rate (``conversion``) was 20.42%. Rank customers by how
       much a message is expected to increase their purchase probability.
     - 600,000 records · 276 MB. Consult the
       `MegaFon competition materials <https://ods.ai/tracks/df21-megafon/competitions/megafon-df21-comp/data>`__
       for reuse terms.
   * - .. _#criteo-uplift:

       :ref:`Criteo Uplift Prediction <#criteo-uplift>`

       :doc:`Criteo Uplift loader </api/datasets/fetch_criteo>` ·
       :doc:`Advertising incrementality analysis </tutorials/criteo-uplift-data-analysis>`

       `Assignment and ad delivery (EDA) <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_Criteo_dataset.ipynb>`__ ·
       `criteo-v1 <https://github.com/maks-sh/scikit-uplift-data/releases/tag/criteo-v1>`__
     - In the full release (``percent10=False``), random assignment made 85% of users
       eligible for bidding (``treatment``). The ``exposure`` field records actual ad
       delivery. The `dataset description <https://github.com/maks-sh/scikit-uplift/blob/dev/sklift/datasets/descr/criteo.rst>`__
       reports 4.6992% for ``visit`` and 0.292% for ``conversion`` across all users.
     - 13,979,592 users · 311 MB. The 10% sample is 32 MB
       (``percent10=True``).
       `Criteo AI Lab (CC BY-NC-SA 4.0) <https://ailab.criteo.com/criteo-uplift-prediction-dataset/>`__.
   * - .. _#lazada:

       :ref:`Lazada vouchers <#lazada>`

       `Lazada loader <../../api/datasets/fetch_lazada.html>`__ ·
       `Voucher targeting analysis <../../tutorials/lazada-vouchers-data-analysis.html>`__

       `Responses by split and group (EDA) <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_Lazada_dataset.ipynb>`__ ·
       `lazada-v1 <https://github.com/maks-sh/scikit-uplift-data/releases/tag/lazada-v1>`__
     - Use the randomized test split to evaluate a ranking. In this split, 52.12%
       were assigned a voucher (``is_treat``). The response rate (``label``) was
       3.52% overall, 3.70% with a voucher and 3.33% without one. In the training
       split, the targeting policy assigned vouchers to 22.17% of customers.
     - 926,669 training and 181,669 test records · 102 MB together.
       `DESCN data and two-clause BSD-style license <https://github.com/kailiang-zhong/DESCN/tree/main/data/Lazada_dataset>`__.
   * - .. _#orange-belgium:

       :ref:`Orange Belgium churn <#orange-belgium>`

       `Orange loader <../../api/datasets/fetch_orange.html>`__ ·
       `Orange Belgium churn uplift analysis <../../tutorials/orange-churn-data-analysis.html>`__

       `Churn by call assignment (EDA) <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_Orange_dataset.ipynb>`__ ·
       `orange-v1 <https://github.com/maks-sh/scikit-uplift-data/releases/tag/orange-v1>`__
     - Of the high-risk customers, 75.74% were randomly assigned to the call list
       (``t``). Two-month churn (``y``) was 3.43% overall, 3.36% in the call group
       and 3.64% in the control group. Use ``1 - dataset.target`` for retention.
     - 11,896 customers · 16.5 MB.
       `OpenML (CC BY-NC-ND, version unspecified) <https://www.openml.org/d/45580>`__.
   * - .. _#gym:

       :ref:`Gym attendance incentives <#gym>`

       `Gym loader <../../api/datasets/fetch_gym.html>`__ ·
       `Gym incentive analysis <../../tutorials/gym-incentives-data-analysis.html>`__

       `Visits by incentive group (EDA) <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_Gym_dataset.ipynb>`__ ·
       `gym-v1 <https://github.com/maks-sh/scikit-uplift-data/releases/tag/gym-v1>`__
     - Compare mean visits per participant over three weeks (``total_visits_exp``).
       In experiment 1, the means were 2.04 for green (45 participants), 2.85 for
       red (52), 2.98 for yellow (50) and 4.08 for aqua (49). Experiment 2 compared
       grey (49 participants, 3.49 visits) with the same green reference group.
     - 196 and 94 participants across the two experiments, 245 distinct · 9.7 kB.
       `Authors' data on Zenodo (CC BY 4.0) <https://doi.org/10.5281/zenodo.18866086>`__.
   * - .. _#criteo-uvet:

       :ref:`Criteo UVET <#criteo-uvet>`

       `UVET loader <../../api/datasets/fetch_criteo_uvet.html>`__ ·
       `Bid multiplier and budget analysis <../../tutorials/criteo-uvet-data-analysis.html>`__

       `Totals by bid multiplier (EDA) <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_Criteo_UVET_dataset.ipynb>`__ ·
       `criteo-uvet-v1 <https://github.com/maks-sh/scikit-uplift-data/releases/tag/criteo-uvet-v1>`__
     - Criteo randomized the bid multiplier (``policy``). In training, the
       `share of won impressions <https://huggingface.co/datasets/criteo/uvet-benchmark#treatment-levels>`__
       was 8.5% at 0.8, 9.2% at 0.9, 60.2% at 1.0, 10.7% at 1.1 and 11.3% at 1.2.
       These shares differ from assignment probabilities. Compare totals within
       the same split or part. Per-row means are not comparable across groups,
       and the scaled amounts cannot be read as currency. In test part 5, the 1.1
       group reached 101.23% of the 1.0 group's total ``value`` and 111.40% of its
       total ``spend``.
     - 86,708,561 won impressions · 5.49 GB across 19 parts.
       The worked example uses 212 MB across validation and test.
       `Criteo dataset card (CC BY-NC-SA 4.0) <https://huggingface.co/datasets/criteo/uvet-benchmark>`__.

Load a dataset in Python
------------------------

For a binary treatment example, compare Hillstrom's men's email with no email. Each arm's mean conversion is the fraction who purchased. Their
difference estimates the incremental purchase rate for this email.

.. code-block:: python

   from sklift.datasets import fetch_hillstrom

   email = fetch_hillstrom(target_col="conversion")
   rates = email.target.groupby(email.treatment).mean()
   uplift_pp = 100 * (rates["Mens E-Mail"] - rates["No E-Mail"])
   print(f"Purchase uplift: {uplift_pp:+.2f} percentage points")

In this experiment, 1.25% of customers who received the men's email purchased,
compared with 0.57% of controls, a difference of 0.68 percentage points.
To evaluate which customers to target next, follow the
:doc:`Hillstrom email campaign analysis </tutorials/hillstrom-email-data-analysis>`.
For cache options and return types, see the :doc:`dataset API </api/datasets/index>`.
