Tutorials
=========

Read the tutorials and their saved results on the
`documentation website <https://www.uplift-modeling.com/en/latest/tutorials.html>`__.
Download the notebooks to run them in Jupyter. The English tutorials also
include links to open them in Colab.

Basic
-----

* **From a randomized experiment to an uplift campaign: the Hillstrom case study.**
  Start here after the User Guide. Compare seven uplift models, choose 10,000
  recipients from 50,000 customers for visits or revenue and plan the next A/B test.
  `English <hillstrom_campaign.ipynb>`__ ·
  `简体中文 <hillstrom_campaign_ZH.ipynb>`__.

* **Uplift modeling with continuous outcomes.** Estimate how much extra
  customers spend when they receive an email and compare six rankings.
  `English <continuous_outcomes.ipynb>`__ ·
  `简体中文 <continuous_outcomes_ZH.ipynb>`__.

* **Compare uplift models on X5 RetailHero.** Train and compare uplift models
  in a retail SMS campaign.
  `English <https://www.uplift-modeling.com/en/latest/tutorials/retailhero-uplift-models.html>`__ ·
  `Russian <https://www.uplift-modeling.com/en/latest/tutorials/retailhero-uplift-models-ru.html>`__.

* **Build an uplift pipeline.** Combine preprocessing and an uplift model
  with scikit-learn.
  `English <https://www.uplift-modeling.com/en/latest/tutorials/scikit-learn-uplift-pipeline.html>`__ ·
  `Russian <https://www.uplift-modeling.com/en/latest/tutorials/scikit-learn-uplift-pipeline-ru.html>`__.

* `How does an R-learner weight each customer? <r_learner_hillstrom.ipynb>`__ ·
  `简体中文 <r_learner_hillstrom_ZH.ipynb>`__.
  Route sample weights through a pipeline and compare pooled and separate email effects on Hillstrom.

* `Compare uplift models with cross-validation <https://www.uplift-modeling.com/en/latest/tutorials/uplift-model-cross-validation.html>`__.
  Use uplift scorers for model selection in scikit-learn.

* `Generate a binary uplift experiment <https://www.uplift-modeling.com/en/latest/tutorials/synthetic-uplift-classification.html>`__.
  Fit a model on synthetic data and compare its ranking with a known causal effect.

* `Compare a candidate with an existing targeting policy <compare_targeting_policies.ipynb>`__ ·
  `简体中文 <compare_targeting_policies_ZH.ipynb>`__.
  Score both rules on the same synthetic holdout and read their paired gain.

* `Combine two uplift estimates with an X-learner <x_learner_hillstrom.ipynb>`__ ·
  `简体中文 <x_learner_hillstrom_ZH.ipynb>`__.
  Check the weights for one Hillstrom customer and compare five email policies.

* `Estimate uplift for two emails with one control <multi_treatment_hillstrom.ipynb>`__ ·
  `简体中文 <multi_treatment_hillstrom_ZH.ipynb>`__.
  Compare predicted visit probabilities and uplift on Hillstrom with S- and T-learners.

Model interpretation
--------------------

* **Explain uplift predictions with SHAP.** Compare treatment and control
  contributions to individual predictions.
  `English <https://www.uplift-modeling.com/en/latest/tutorials/uplift-model-shap-values.html>`__ ·
  `Russian <https://www.uplift-modeling.com/en/latest/tutorials/uplift-model-shap-values-ru.html>`__.

Uplift metrics
--------------

* `Evaluate an uplift model: uplift@k, Qini and AUUC <https://www.uplift-modeling.com/en/latest/tutorials/uplift-metrics.html>`__.
  Evaluate campaign targeting at a fixed contact budget and across audience sizes.

* `Compare uplift models with Qini curves <https://www.uplift-modeling.com/en/latest/tutorials/compare-uplift-models-with-qini.html>`__.
  Work through the advanced metrics tutorial and compare model rankings.

* `Evaluate CausalML and EconML models with scikit-uplift <evaluate_causalml_econml.ipynb>`__ ·
  `简体中文 <evaluate_causalml_econml_ZH.ipynb>`__.
  Score treatment effects on the Hillstrom experiment and check uplift at a 10% email budget.

Exploratory data analysis
-------------------------

Explore treatment assignment, outcomes and baseline models for the bundled datasets.

* `Criteo uplift modeling with LightGBM and a Qini curve <https://www.uplift-modeling.com/en/latest/tutorials/criteo-uplift-data-analysis.html>`__.
* `Hillstrom email campaign <https://www.uplift-modeling.com/en/latest/tutorials/hillstrom-email-data-analysis.html>`__.
* `Lenta retail campaign <https://www.uplift-modeling.com/en/latest/tutorials/lenta-uplift-data-analysis.html>`__.
* `MegaFon campaign <https://www.uplift-modeling.com/en/latest/tutorials/megafon-uplift-data-analysis.html>`__.
* `X5 RetailHero data <https://www.uplift-modeling.com/en/latest/tutorials/x5-retailhero-data-analysis.html>`__.
* `Lazada voucher experiment <https://www.uplift-modeling.com/en/latest/tutorials/lazada-vouchers-data-analysis.html>`__.
* `Orange Belgium retention campaign <https://www.uplift-modeling.com/en/latest/tutorials/orange-churn-data-analysis.html>`__.
* `Gym attendance experiments <https://www.uplift-modeling.com/en/latest/tutorials/gym-incentives-data-analysis.html>`__.
* `Michigan household randomization <https://www.uplift-modeling.com/en/latest/tutorials/michigan-household-experiment.html>`__.
* `Criteo UVET bidding experiment <https://www.uplift-modeling.com/en/latest/tutorials/criteo-uvet-data-analysis.html>`__.
