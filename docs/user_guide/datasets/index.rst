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

Compare the datasets
--------------------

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
     - Assignment, outcome and evaluation
     - Scale and data terms
   * - .. _#hillstrom:

       :ref:`Hillstrom / MineThatData <#hillstrom>`

       :doc:`Hillstrom loader </api/datasets/fetch_hillstrom>` ·
       :doc:`Email campaign analysis </tutorials/hillstrom-email-data-analysis>`
     - Customers were randomized to a men's email, a women's email or no email.
       Compare visits, purchases or spend over the following two weeks.
     - 64,000 customers · 443 kB.
       Hillstrom invited readers to analyze the data. The
       `original challenge <https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html>`__
       gives no explicit reuse license.
   * - .. _#lenta:

       :ref:`Lenta BigTarget <#lenta>`

       :doc:`Lenta loader </api/datasets/fetch_lenta>` ·
       :doc:`Store visit analysis </tutorials/lenta-uplift-data-analysis>`
     - Compare the campaign and control groups on a subsequent store visit
       (``response_att``). The public description identifies the two groups
       but does not specify how customers were assigned.
     - 687,029 customers · 145 MB.
       The `organizers' announcement <https://habr.com/ru/companies/microsoft/articles/506960/>`__
       describes participant access without specifying a reuse license.
   * - .. _#x5-retailhero:

       :ref:`X5 RetailHero <#x5-retailhero>`

       :doc:`RetailHero loader </api/datasets/fetch_x5>` ·
       :doc:`RetailHero purchase analysis </tutorials/x5-retailhero-data-analysis>`
     - Compare customers assigned an SMS with controls on a subsequent purchase.
       Build features from prior receipts and evaluate on held-out customers.
     - 200,039 labeled customers · 620 MB across three files, including purchase
       history. Consult the
       `RetailHero competition materials <https://ods.ai/competitions/x5-retailhero-uplift-modeling/data>`__
       for reuse terms.
   * - .. _#megafon:

       :ref:`MegaFon Uplift Competition <#megafon>`

       :doc:`MegaFon loader </api/datasets/fetch_megafon>` ·
       :doc:`MegaFon conversion analysis </tutorials/megafon-uplift-data-analysis>`
     - Synthetic treated and control groups with a binary purchase outcome.
       Rank customers by the predicted increase in purchase probability
       from receiving the communication.
     - 600,000 records · 276 MB. Consult the
       `MegaFon competition materials <https://ods.ai/tracks/df21-megafon/competitions/megafon-df21-comp/data>`__
       for reuse terms.
   * - .. _#criteo-uplift:

       :ref:`Criteo Uplift Prediction <#criteo-uplift>`

       :doc:`Criteo Uplift loader </api/datasets/fetch_criteo>` ·
       :doc:`Advertising incrementality analysis </tutorials/criteo-uplift-data-analysis>`
     - Randomized eligibility for advertising, with visits and conversions as
       outcomes. Use ``treatment`` for assignment. The separate ``exposure``
       field records whether an ad was actually shown.
     - 13,979,592 users · 311 MB. The 10% sample is 32 MB
       (``percent10=True``).
       `Criteo AI Lab (CC BY-NC-SA 4.0) <https://ailab.criteo.com/criteo-uplift-prediction-dataset/>`__.
   * - .. _#lazada:

       :ref:`Lazada vouchers <#lazada>`

       `Lazada loader <../../api/datasets/fetch_lazada.html>`__ ·
       `Voucher targeting analysis <../../tutorials/lazada-vouchers-data-analysis.html>`__
     - Binary voucher assignment and response. Use the randomized test split
       to evaluate a ranking independently of the production targeting rule.
       In that randomized test release, 52.12% of the 181,669 records were
       assigned a voucher and 47.88% were not; response (``label``) was 3.70%
       with a voucher and 3.33% without. The targeted training release has a
       different mix (22.17% voucher), so read assignment shares in the split
       being scored. Figures from the
       `Lazada EDA notebook <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_Lazada_dataset.ipynb>`__.
     - 926,669 training and 181,669 test records · 102 MB together.
       `DESCN data and two-clause BSD-style license <https://github.com/kailiang-zhong/DESCN/tree/main/data/Lazada_dataset>`__.
   * - .. _#orange-belgium:

       :ref:`Orange Belgium churn <#orange-belgium>`

       `Orange loader <../../api/datasets/fetch_orange.html>`__ ·
       `Orange Belgium churn uplift analysis <../../tutorials/orange-churn-data-analysis.html>`__
     - High-risk customers were randomized to a retention call list or control.
       The outcome is churn within two months. Use ``1 - target`` for retention.
       In the 11,896-record release, 9,010 customers (75.7%) were assigned a
       call and 2,886 (24.3%) were controls; churn was 3.36% in the call group
       and 3.64% among controls (retention 96.64% vs. 96.36%). Figures from
       the `Orange EDA notebook <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_Orange_dataset.ipynb>`__.
     - 11,896 customers · 16.5 MB.
       `OpenML (CC BY-NC-ND, version unspecified) <https://www.openml.org/d/45580>`__.
   * - .. _#gym:

       :ref:`Gym attendance incentives <#gym>`

       `Gym loader <../../api/datasets/fetch_gym.html>`__ ·
       `Gym incentive analysis <../../tutorials/gym-incentives-data-analysis.html>`__
     - Compare assigned incentives with the green reference group within each
       experiment. The outcome is the number of visits per participant.
       Mean visits per participant in the released experiments were 4.08
       (aqua, 49 participants), 2.04 (green reference, 45), 2.85 (red, 52) and
       2.98 (yellow, 50) in experiment 1, and 3.49 (grey, 49) against the same
       45 green participants in experiment 2. There is no single treatment
       share to report across these arms. Figures from the
       `Gym EDA notebook <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_Gym_dataset.ipynb>`__.
     - 196 and 94 participants across the two experiments, 245 distinct · 9.7 kB.
       `Authors' data on Zenodo (CC BY 4.0) <https://doi.org/10.5281/zenodo.18866086>`__.
   * - .. _#criteo-uvet:

       :ref:`Criteo UVET <#criteo-uvet>`

       `UVET loader <../../api/datasets/fetch_criteo_uvet.html>`__ ·
       `Bid multiplier and budget analysis <../../tutorials/criteo-uvet-data-analysis.html>`__
     - Five randomized bid multipliers with 1.0 as reference. Compare total
       value and spend by arm. The release scales the reference arm differently,
       so per-impression means cannot be compared across arms.
       No single treatment share or outcome rate is reported for this release:
       the five multipliers are the arms and the outcomes are the continuous
       ``value`` and ``spend``. Compare arms by total value and spend relative
       to the 1.0 arm within a split or part, as the
       `Criteo UVET EDA notebook <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_Criteo_UVET_dataset.ipynb>`__
       does, rather than by per-impression means.
     - 86,708,561 won impressions · 5.49 GB across 19 parts.
       The worked example uses 212 MB across validation and test.
       `Criteo dataset card (CC BY-NC-SA 4.0) <https://huggingface.co/datasets/criteo/uvet-benchmark>`__.

Reported treatment and response figures
---------------------------------------

The bundled dataset descriptions report the following aggregate figures. They
describe the original releases, not necessarily a filtered training split;
use them as a quick comparison rather than as expected rates after sampling.

.. list-table::
   :header-rows: 1
   :widths: 18 27 25 30

   * - Dataset
     - Treatment assignment
     - Reported outcome rate
     - EDA notebook
   * - Criteo Uplift Prediction
     - 85% treatment
     - Visit: 4.6992%; conversion: 0.292%
     - `Criteo EDA <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_Criteo_dataset.ipynb>`__
   * - Hillstrom / MineThatData
     - Three equal arms: men's email, women's email, and no email
     - Visit: 15%; conversion: 0.9%
     - `Hillstrom EDA <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_Hillstrom_dataset.ipynb>`__
   * - Lenta BigTarget
     - 75% treatment
     - Store visit (``response_att``): 10%
     - `Lenta EDA <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_Lenta_dataset.ipynb>`__
   * - MegaFon
     - 50% treatment
     - Purchase conversion: 20%
     - `MegaFon EDA <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_Megafon_dataset.ipynb>`__
   * - X5 RetailHero
     - 50% treatment in the labeled training data
     - Purchase (``target``): 62%
     - `X5 EDA <https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/EDA_X5_dataset.ipynb>`__

The loader and full API return types are linked in the comparison above, and
each EDA notebook can be opened directly from the table.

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
