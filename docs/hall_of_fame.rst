************
Hall of Fame
************

Research publications, courses, books, talks, tools, library directories and competition entries that use or cite scikit-uplift.

Competitions
============

`X5 Retail Hero: Uplift Modeling for Promotional Campaign <https://ods.ai/competitions/x5-retailhero-uplift-modeling>`_
-----------------------------------------------------------------------------------------------------------------------

X5 asked participants to rank customers by how much a promotional text message
would increase their chance of making a purchase.

`Kirill Liksakov <https://github.com/kirrlix1994>`_ took
`second place <https://ods.ai/competitions/x5-retailhero-uplift-modeling/leaderboard>`_.
His `solution notebook <https://github.com/kirrlix1994/Retail_hero/blob/master/Retail_hero_contest_2nd_place_solution.ipynb>`__
shows how he used scikit-uplift’s ``ClassTransformation`` with an XGBoost classifier to estimate that effect for each customer.

Research using or citing scikit-uplift
======================================

These papers, preprints, technical reports and theses use or cite scikit-uplift,
its documentation or its datasets. Each entry links to the publication and, where available,
to the passage or code that shows how the authors used the project.

Know of a publication that uses or cites scikit-uplift and is missing from this list?
Please `add it in a pull request <https://github.com/maks-sh/scikit-uplift/edit/dev/docs/hall_of_fame.rst>`__
or `open an issue <https://github.com/maks-sh/scikit-uplift/issues/new>`__ with a link to the publication.

.. contents:: By year
   :local:
   :depth: 1

2026
----

* `Beyond Differences: Estimating and Tuning Ratio-Based Treatment Effects <https://arxiv.org/abs/2605.26288v2>`__.
  Michael Fuchs and Dominik Kreiss (arXiv preprint, version 2).
  The authors’ `benchmark code <https://github.com/michaelfuchs90/ratiobasedcate/blob/dbb9e5915f5813a81b636acbc2fe5c87820358dd/datasets.py#L132-L192>`__
  uses ``sklift.datasets`` to load Hillstrom, Criteo, MegaFon and X5 RetailHero.

* `Budget-Constrained Causal Bandits: Bridging Uplift Modeling and Sequential Decision-Making <https://arxiv.org/abs/2604.26169v1>`__.
  Abhirami Pillai (arXiv preprint, version 1).
  The first version uses a 10% subsample of the Criteo data distributed through scikit-uplift. `Version 1, p. 7 <https://arxiv.org/pdf/2604.26169v1#page=7>`__.

* `Causal Foundation Models with Continuous Treatments <https://doi.org/10.48550/arxiv.2605.15133>`__.
  Christopher Stith et al. (arXiv preprint).
  Cites the repository for the Lenta and X5 datasets. `Reference 44 <https://arxiv.org/pdf/2605.15133#page=14>`__.

* `Cross-Head Attention Uplift Network with Inverse Propensity Score under Unobserved Confounding <https://doi.org/10.48550/arxiv.2606.27114>`__.
  Haoran Zhang et al. (arXiv preprint).
  Uses functions from scikit-uplift to calculate the evaluation metrics. `Section 5.1 <https://arxiv.org/pdf/2606.27114#page=7>`__.

* `Explainability in Uplift Modelling: Evaluating SHAP Interpretations Using Real and Synthetic Data <https://www.doria.fi/handle/10024/194788>`__.
  Abena Opon Amponsa (master’s thesis, Åbo Akademi University).
  Uses scikit-uplift and SHAP to study uplift model explanations on real and synthetic data. `Research methodology <https://www.doria.fi/bitstream/handle/10024/194788/amponsa_abena%20_opon.pdf?sequence=3>`__.

* `FADO: Learning Causal Explanations with Prior-Fitted Networks <https://arxiv.org/abs/2611.15607>`__.
  Seth Flaxman et al. (arXiv preprint).
  The authors’ `experiment code <https://github.com/MLGlobalHealth/FADO/blob/ac020c86692686bf30928301d734234932944c7b/causal_probe/hillstrom_rct.py#L33-L50>`__
  calls ``fetch_hillstrom`` to load website visits, conversions and spending as separate outcomes.

* `From Predictive Analytics to Intelligent Intervention: Integrating Causal Machine Learning, Treatment Optimization, and Decision Utility Assessment <https://doi.org/10.21203/rs.3.rs-11767181/v1>`__.
  Sai Srujan Reddy Tokala (Research Square preprint).
  Lists scikit-uplift 0.5.1 in the computational environment. `Table A6 <https://www.researchsquare.com/article/rs-11767181/latest.pdf#page=57>`__.

* `FunnelCausalNet: Funnel-aware Joint Conversion-Revenue Uplift for Multi-tier Coupon Allocation <https://doi.org/10.1145/3799682.3840815>`__.
  Yu Zhang et al. (CIKM).
  Links to the scikit-uplift repository as the source for the Lenta dataset. `Dataset reference, p. 10 <https://arxiv.org/pdf/2608.11675#page=10>`__.

* `Heterogeneous Multi-treatment Uplift Modeling for Trade-off Optimization in Short-Video Recommendation <https://doi.org/10.1145/3770854.3783933>`__.
  Chenhao Zhai et al. (KDD).
  Uses the package’s metric implementations to evaluate short-video recommendations. `Footnote 1, p. 6 <https://arxiv.org/pdf/2511.18997#page=6>`__.

* `Individual treatment effects of transcranial direct current stimulation on sustained attention <https://doi.org/10.1038/s41598-026-74820-w>`__.
  Jae-Wook Heo et al. (Scientific Reports).
  Names scikit-uplift among the libraries used to estimate individual treatment effects. `Methods, PDF p. 6 <https://www.nature.com/articles/s41598-026-74820-w_reference.pdf#page=6>`__.

* `OranSim: Simulating Consumer Response to Social Media Campaigns Before Launch <https://doi.org/10.48550/arxiv.2609.28388>`__.
  Jianxiang Ma et al. (arXiv preprint).
  Specifies ``uplift_auc_score``, ``qini_auc_score`` and ``uplift_at_k`` in its evaluation. `Appendix D.2 <https://arxiv.org/pdf/2609.28388#page=22>`__.

* `PPlug with Behavioral Vectors: Time-Aware Individual Simulation Beyond Static Personas <https://arxiv.org/abs/2612.32516v1>`__.
  Sai Dhruv and Ankit Das (arXiv preprint).
  The authors accessed the X5 RetailHero dataset through the scikit-uplift data mirror. `X5 Retail Group reference, p. 21 <https://arxiv.org/pdf/2612.32516v1#page=21>`__.

* `Privacy-Robust Incrementality Estimation in Cookieless Settings via Uplift Modeling: Reproducible Evidence from the Hillstrom E-Mail Experiment <https://doi.org/10.51903/jtie.v5i1.468>`__.
  Jingwen Bai et al. (Journal of Technology Informatics and Engineering).
  Cites ``fetch_hillstrom`` as the source for the email experiment. `Dataset reference, PDF p. 22 <https://jtie.stekom.ac.id/index.php/jtie/article/download/468/297#page=22>`__.

* `Reliability of Uplift Targeting and Detectability of Retention Effects at the Scale of a Small Subscription Business <https://doi.org/10.5281/zenodo.23358953>`__.
  Prasham Jain and Rishi Gupta (Zenodo research manuscript).
  Credits scikit-uplift for distributing the Lenta dataset used in the study. `Reference 16 <https://zenodo.org/records/23358953/files/RetainIQ_Research_Paper.pdf#page=13>`__.

* `Spark Policy Toolkit: Semantic Contracts and Scalable Execution for Policy Learning in Spark <https://doi.org/10.48550/arxiv.2604.25061>`__.
  Zeyu Bai (arXiv preprint).
  Cites the scikit-uplift contributors and repository. `Reference 17 <https://arxiv.org/pdf/2604.25061#page=18>`__.

* `TabPFN-3: Technical Report <https://doi.org/10.48550/arxiv.2605.13986>`__.
  Prior Labs Team (technical report).
  Evaluates models on the scikit-uplift benchmark and cites the project’s User Guide. `Reference 68 <https://arxiv.org/pdf/2605.13986#page=29>`__.

* `The Cost of Freezing the Logging Policy in Finite-Alphabet Policy Evaluation <https://arxiv.org/abs/2612.27533v1>`__.
  Kourosh Shahnazari (arXiv preprint).
  Cites the scikit-uplift mirror of the Hillstrom email experiment. `Hillstrom v1 reference, p. 27 <https://arxiv.org/pdf/2612.27533v1#page=27>`__.

* `UpliftBench: Revealing Outcome-Regime and Objective Mismatch in Uplift Evaluation <https://doi.org/10.48550/arxiv.2608.00915>`__.
  Binshuang Li (arXiv preprint).
  Compares AUUC definitions and cites both the repository and dataset documentation. `References, p. 9 <https://arxiv.org/pdf/2608.00915#page=9>`__.

* `Експертна система аналізу даних користувачів онлайн бібліотеки <https://dglib.nubip.edu.ua/items/9e00ece0-9b3a-4bc3-8cbf-9f959b7ca99d>`__.
  Володимир Грегуль (master’s thesis, National University of Life and Environmental Sciences of Ukraine).
  Cites the documentation when describing scikit-uplift’s estimators and Qini curve. `Software comparison, p. 30 <https://dglib.nubip.edu.ua/server/api/core/bitstreams/7e6e703d-1b47-4f88-88ac-b8dd2c988b75/content#page=30>`__.

* `Оптимизация CRM-стратегии банка на основе результатов uplift-моделирования <https://www.hse.ru/edu/vkr/1159676489>`__.
  Павел Романов (student thesis, HSE University).
  The author’s abstract identifies scikit-uplift as the implementation used for the S-learner and T-learner.

2025
----

* `AutoCATE: End-to-End, Automated Treatment Effect Estimation <https://proceedings.mlr.press/v267/vanderschueren25a.html>`__.
  Toon Vanderschueren et al. (ICML).
  Compares scikit-uplift with other packages for estimating conditional average treatment effects. `Table 12 <https://proceedings.mlr.press/v267/vanderschueren25a/vanderschueren25a.pdf#page=25>`__.

* `CausalPFN: Amortized Causal Effect Estimation via In-Context Learning <https://proceedings.neurips.cc/paper_files/paper/2025/hash/e3d3db07c1bfb63e1d0b998996de1d12-Abstract-Conference.html>`__.
  Vahid Balazadeh et al. (NeurIPS).
  Benchmarks CausalPFN on five marketing datasets from scikit-uplift and cites the User Guide. `Benchmark description, p. 8 <https://arxiv.org/pdf/2506.07918#page=8>`__.

* `Deep Disentangled Representation Network for Treatment Effect Estimation <https://doi.org/10.48550/arxiv.2507.06650>`__.
  Hui Meng et al. (arXiv preprint).
  Uses the package to calculate uplift metrics for treatment effect estimates. `Footnote 5, p. 6 <https://arxiv.org/pdf/2507.06650#page=6>`__.

* `Denoised IPW-Lasso for Heterogeneous Treatment Effect Estimation in Randomized Experiments <https://doi.org/10.48550/arxiv.2510.10527>`__.
  Mingqian Guan et al. (arXiv preprint).
  Relates the paper’s definition of the uplift curve to the implementation in scikit-uplift. `Uplift curve, p. 14 <https://arxiv.org/pdf/2510.10527#page=14>`__.

* `Enhancing Online Video Recommendation via a Coarse-to-fine Dynamic Uplift Modeling Framework <https://doi.org/10.1145/3705328.3748070>`__.
  Chang Meng et al. (ACM RecSys).
  The preprint identifies scikit-uplift as the implementation used for AUUC, QINI and ``LIFT@30``. `Preprint, footnote 1 <https://arxiv.org/pdf/2410.16755#page=6>`__.

* `Leveraging Unlabeled Data to Enhance Uplift Meta-Learners: A General Approach for S-Learner and T-Learner <https://doi.org/10.52058/2786-6025-2025-1(42)-1000-1019>`__.
  Serhii Yershov and Bohdan Zaika (Наука і техніка сьогодні).
  Cites ``fetch_megafon`` as the source of the MegaFon dataset. `Reference 22 <https://perspectives.pp.ua/index.php/nts/article/download/19311/19320#page=19>`__.

* `Personalized Pricing Based on Behavioral Signals: Revenue Uplift and Fairness Tradeoffs in E-Commerce <https://doi.org/10.14445/22312803/ijctt-v73i4p116>`__.
  Anmol Aggarwal (International Journal of Computer Trends and Technology).
  Uses scikit-uplift for model training and links to the repository. `Reference 8 <https://www.ijcttjournal.org/2025/Volume-73/Issue-4/IJCTT-V73I4P116.pdf#page=6>`__.

* `Rethinking Causal Ranking: A Balanced Perspective on Uplift Model Evaluation <https://proceedings.mlr.press/v267/zhu25s.html>`__.
  Minqin Zhu et al. (ICML).
  Uses scikit-uplift for all reported areas under the uplift or Qini curve (AUUQC). `Experimental details, p. 19 <https://proceedings.mlr.press/v267/zhu25s/zhu25s.pdf#page=19>`__.

* `Uplift Model Evaluation with Ordinal Dominance Graphs <https://jmlr.org/papers/v26/22-1455.html>`__.
  Brecht Verbeken et al. (Journal of Machine Learning Research).
  Uses ``sklift`` to evaluate eight combinations of uplift models and strategies. `Section 4.1 <https://jmlr.org/papers/volume26/22-1455/22-1455.pdf#page=34>`__.

* `We Have It Covered: A Resampling-based Method for Uplift Model Comparison <https://arxiv.org/abs/2509.04315>`__.
  Yang Liu and Chaoyu Yuan (arXiv preprint).
  Links to the Criteo and MegaFon dataset loaders when describing the experiments. `MegaFon experiment, PDF p. 25 <https://arxiv.org/pdf/2509.04315#page=25>`__.

* `Методы оценки причинно-следственных эффектов на основе машинного обучения <https://doi.org/10.58168/aiarmtoes2025_224-231>`__.
  А. М. Михайлов and И. В. Щербакова (conference proceedings, Voronezh).
  Cites the scikit-uplift documentation in both the Russian and English reference lists. `Reference 6 <https://bibl.vgltu.ru/en/storage/download/212714#page=8>`__.

2024
----

* `A Churn Prediction Dataset from the Telecom Sector: A New Benchmark for Uplift Modeling <https://doi.org/10.1007/978-3-031-74640-6_21>`__.
  Théo Verhelst et al. (ECML PKDD 2023 Workshops, proceedings published in 2024).
  Links to the Lenta dataset in a survey of public uplift benchmarks. `Footnote 2 <https://arxiv.org/pdf/2312.07206#page=1>`__.

* `A Strategic Study on Improving Targeting Accuracy of Marketing Campaigns Using Factor Analysis <https://doi.org/10.2478/amns-2024-1735>`__.
  Min Xiong and Yingxuan Li (Applied Mathematics and Nonlinear Sciences).
  Uses the MegaFon dataset from scikit-uplift to evaluate marketing response. `Section 5.2.2 <https://amns.sciendo.com/2/v2/download/article/10.2478/amns-2024-1735.pdf#page=16>`__.

* `Active learning for treatment effects <https://doi.org/10.26116/tsb.19835607>`__.
  Zoltán Puha (doctoral thesis, Tilburg University).
  Describes how the ``asbe`` package uses ``qini_auc_score`` to evaluate active learning simulations.
  `Section 4.3.5, PDF p. 97 <https://repository.tilburguniversity.edu/server/api/core/bitstreams/ca047f89-9c53-45bd-aa8d-99255a350401/content#page=97>`__.

* `Benchmarking for Deep Uplift Modeling in Online Marketing <https://arxiv.org/abs/2406.00335>`__.
  Dugang Liu et al. (arXiv preprint).
  Uses scikit-uplift to calculate metrics for a deep uplift modeling benchmark. `Footnote 3, p. 5 <https://arxiv.org/pdf/2406.00335#page=5>`__.

* `Causal and Predictive Modeling of Customer Churn: Lessons Learned from Empirical and Theoretical Research <https://difusion.ulb.ac.be/vufind/Record/ULB-DIPOT%3Aoai%3Adipot.ulb.ac.be%3A2013/368384/Details>`__.
  Théo Verhelst (doctoral thesis, Université libre de Bruxelles).
  Links to the project’s Lenta dataset documentation. `Footnote 2, p. 68 <https://theoverhelst.com/assets/documents/theo_verhelst_phd_thesis.pdf#page=86>`__.

* `Detecting critical treatment effect bias in small subgroups <https://proceedings.mlr.press/v244/de-bartolomeis24a.html>`__.
  Piersilvio De Bartolomeis et al. (UAI).
  The authors’ `data loader <https://github.com/jaabmar/kernel-test-bias/blob/ace0fc2928f041778b4d874225c5baec57f13395/src/datasets/hillstrom.py#L8-L30>`__
  calls ``fetch_hillstrom`` for their semi-synthetic experiments.

* `Effectiveness of Uplift Modeling When Multiple Treatments are Tested in Fashion E-Commerce Campaigns <https://norma.ncirl.ie/8582/>`__.
  Prajwal Keshav Kongi (master’s thesis, National College of Ireland).
  Uses the two-model and class transformation approaches to compare campaign treatments. `Implementation, PDF p. 14 <https://norma.ncirl.ie/8582/1/prajwalkeshavkongi.pdf#page=14>`__.

* `End-To-End Causal Effect Estimation from Unstructured Natural Language Data <https://proceedings.neurips.cc/paper_files/paper/2024/hash/8d2aad53fa148791ffd004a7c9cce5ad-Abstract-Conference.html>`__.
  Nikita Dhawan et al. (NeurIPS).
  The authors’ code uses scikit-uplift to load the `Hillstrom <https://github.com/nikitadhawan/natural/blob/a5f275a3dbeeadf4c161291a1b2f836b0e7343d3/causality_llm/datasets/hillstrom.py#L117-L127>`__
  and `X5 RetailHero <https://github.com/nikitadhawan/natural/blob/a5f275a3dbeeadf4c161291a1b2f836b0e7343d3/causality_llm/datasets/retail_hero.py#L91-L98>`__ datasets.

* `Fairness testing for uplift models <https://doi.org/10.1057/s41270-024-00339-6>`__.
  Victor S. Y. Lo et al. (Journal of Marketing Analytics, published online in 2024).
  Builds transformation, solo and two-model estimators with scikit-uplift for a fairness evaluation. `Uplift modeling section <https://link.springer.com/article/10.1057/s41270-024-00339-6>`__.

* `Hidden yet quantifiable: A lower bound for confounding strength using randomized trials <https://proceedings.mlr.press/v238/de-bartolomeis24a.html>`__.
  Piersilvio De Bartolomeis et al. (AISTATS).
  The authors’ `data loader <https://github.com/jaabmar/confounder-lower-bound/blob/d8517178ce6c1ae1adcd282752935e21ed6b5d36/src/test_confounding/datasets/semi_synthetic/fetch_hillstrom.py#L7-L36>`__
  calls ``fetch_hillstrom`` for their study of hidden confounding.

* `Optimizing Campaigns with Uplift Modeling: An Empirical Study in Turkish Financial Sector <https://avesis.bogazici.edu.tr/advisingtheses/showdocument/308c2c08-0085-4e0d-8551-6b6b080459ba>`__.
  Mert Güneş (master’s thesis, Boğaziçi University).
  Uses scikit-uplift to calculate uplift and Qini curves for campaign models and cites the documentation in reference 66.

* `Statistical Approaches to Enhance Decision Support in Time Series and Causality Problems <https://edoc.hu-berlin.de/server/api/core/bitstreams/bc398403-ada7-4a1e-a53a-dd1014f41878/content>`__.
  Björn Bokelmann (doctoral thesis, Humboldt-Universität zu Berlin).
  Uses Lenta data in a sampling experiment and links to ``fetch_lenta``. `Chapter 5, PDF p. 128 <https://edoc.hu-berlin.de/server/api/core/bitstreams/bc398403-ada7-4a1e-a53a-dd1014f41878/content#page=128>`__.

* `Uplift Modelling via Gradient Boosting <https://doi.org/10.1145/3637528.3672019>`__.
  Bulat Ibragimov and Anton Vakhrushev (KDD).
  The authors’ `evaluation code <https://github.com/sb-ai-lab/uplift-via-gbdt/blob/d1727c7aa19b6c1a5ba274a894f2f85cfd4ae5c1/source/runner.py#L6-L19>`__
  calls ``uplift_auc_score`` for each treatment group against the control group.

* `UTBoost: A Tree-boosting based System for Uplift Modeling <https://arxiv.org/abs/2312.02573v1>`__.
  Junjie Gao et al. (OpenReview manuscript).
  The OpenReview version specifies that scikit-uplift was used to compute the Qini coefficient. `Footnote 1, p. 16 <https://openreview.net/pdf?id=j0BMHtYuO7#page=16>`__.

2023
----

* `A Non-parametric Bayesian Approach for Uplift Discretization and Feature Selection <https://doi.org/10.1007/978-3-031-26419-1_15>`__.
  Mina Rafla et al. (ECML PKDD 2022, proceedings published in 2023).
  The authors’ `feature selection experiments <https://github.com/MinaWagdi/UMODL/blob/953e21963bfb11fee4f54c936936cab245ee289b/FeatureSelectionExperimentalProtocol.py#L125-L139>`__
  use ``qini_auc_score`` to evaluate the difference between treatment and control predictions.

* `Activity-Oriented Causal Process Mining: An End-to-End Approach Utilizing Ylearn <https://hdl.handle.net/10062/93829>`__.
  Lukas Baltramaitis (master’s thesis, University of Tartu).
  Compares scikit-uplift with other causal inference tools when selecting software.
  `Table 4, p. 28 <https://dspace.ut.ee/server/api/core/bitstreams/521de6fd-5fb8-40c5-9e6a-2ec464c1d763/content#page=28>`__.

* `Explicit Feature Interaction-aware Uplift Network for Online Marketing <https://doi.org/10.1145/3580305.3599820>`__.
  Dugang Liu et al. (KDD).
  Computes ``LIFT@30``, AUUC, QINI and weighted average uplift with scikit-uplift. `Evaluation metrics, p. 6 <https://arxiv.org/pdf/2306.00315#page=6>`__.

* `Modeling Uplift from Observational Time-Series in Continual Scenarios <https://proceedings.mlr.press/v208/kim23a.html>`__.
  Sanghyun Kim et al. (AAAI Bridge Program on Continual Causality).
  The authors’ `evaluation code <https://github.com/nannullna/ts4uplift/blob/43924d9438a07d0b08b2d057f6c44871f1913e49/train.py#L210-L223>`__
  uses scikit-uplift to plot uplift and Qini curves and calculate their areas on the Backend-TS dataset.

* `Parameter-Free Bayesian Decision Trees for Uplift Modeling <https://doi.org/10.1007/978-3-031-33377-4_24>`__.
  Mina Rafla et al. (PAKDD).
  The authors’ `evaluation script <https://github.com/MinaWagdi/UB-DT/blob/65eb4aa72a54044e0a8467983c0b5a7e5bf372e9/Experiments.py#L277-L293>`__
  calls ``qini_auc_score`` for both their uplift tree and a causal forest baseline.

* `Retargeting Customers Using Uplift Modeling <https://www.iki.bas.bg/Journals/EconomicStudies/2023/2023-2/2023-02_bodytext.pdf#page=78>`__.
  Todor Krastevich (Economic Studies).
  Cites scikit-uplift in a discussion of software for customer retargeting. `References, p. 93 <https://www.iki.bas.bg/Journals/EconomicStudies/2023/2023-2/2023-02_bodytext.pdf#page=93>`__.

* `Retargeting Environmentally Conscious Consumers Using Uplift Modeling <https://ue-varna.bg/uploads/filemanager/303/publishing-complex/2022/Reality-remarketing-2022.pdf#page=95>`__.
  Todor Krastevich (Remarketing the Reality, 2022 conference proceedings published in 2023).
  Lists scikit-uplift among the tools for uplift modeling. `References, p. 107 <https://ue-varna.bg/uploads/filemanager/303/publishing-complex/2022/Reality-remarketing-2022.pdf#page=107>`__.

* `Task-specific experimental design for treatment effect estimation <https://proceedings.mlr.press/v202/connolly23a.html>`__.
  Bethany M. Connolly et al. (ICML).
  Uses the X5 RetailHero data and links to the ``fetch_x5`` documentation. `Appendix, footnote 2 <https://arxiv.org/pdf/2306.05484#page=13>`__.

2022
----

* `DESCN: Deep Entire Space Cross Networks for Individual Treatment Effect Estimation <https://doi.org/10.1145/3534678.3539198>`__.
  Kailiang Zhong et al. (KDD).
  The authors’ `evaluation script for the Lazada dataset <https://github.com/kailiang-zhong/DESCN/blob/80fd11e02d05af241eeaf67d701be599da528cb1/eval4real_data.py#L128>`__
  calls ``qini_auc_score`` on the predicted treatment effects.

* `Interpretable Personalized Experimentation <https://doi.org/10.1145/3534678.3539175>`__.
  Han Wu et al. (KDD).
  Links to the project’s documentation for the Hillstrom email experiment. `Data reference, p. 9 <https://arxiv.org/pdf/2111.03267#page=9>`__.

2021
----

* `A Large Scale Benchmark for Individual Treatment Effect Prediction and Uplift Modeling <https://doi.org/10.48550/arxiv.2111.10106>`__.
  Eustache Diemert et al. (arXiv preprint).
  Credits Maksim Shevchenko and contributors and links to the repository. `Reference 17 <https://arxiv.org/pdf/2111.10106#page=17>`__.

* `Relabel Process for Direct and Unbiased Optimization in Uplift Modeling <https://doi.org/10.6342/NTU202200072>`__.
  Yi-Fu Fu (master’s thesis, National Taiwan University).
  Cites the project’s User Guide. `Reference 10 <https://tdr.lib.ntu.edu.tw/jspui/bitstream/123456789/79248/1/U0001-1601202215552400.pdf#page=33>`__.

* `Використання Uplift-моделювання для виявлення груп впливу <https://ela.kpi.ua/server/api/core/bitstreams/8f7d6368-bc5f-492f-ba9e-e5d10b3fb126/content>`__.
  Марія Бондар (bachelor’s thesis, Igor Sikorsky Kyiv Polytechnic Institute).
  Uses the two-model and class transformation approaches from ``sklift.models``. `Methods, pp. 30–32 <https://ela.kpi.ua/server/api/core/bitstreams/8f7d6368-bc5f-492f-ba9e-e5d10b3fb126/content#page=31>`__.

Courses and seminars
====================

* `AI Marketing Attribution <https://www.coursera.org/learn/ai-marketing-attribution#modules>`__.
  SkillsBooster Academy (English-language course on Coursera).
  In module 4, learners fit separate models for the treatment and control groups on email campaign data
  using scikit-uplift in Google Colab. They use a Qini curve to decide which customers should receive an offer.

* `Causal Decision Making <https://causaldm.github.io/Causal-Decision-Making/Overview.html>`__.
  Causal Decision Making Team (online tutorial).
  The `example on quantile optimal treatment regimes <https://causaldm.github.io/Causal-Decision-Making/4_Causal_Policy_Learning/Scenario1/Quantile/QuantileOTR_test.html#demo-on-real-dataset>`__
  calls ``fetch_hillstrom`` with customer spending as the outcome.

* `Machine Learning <https://www.hse.ru/edu/courses/1048921618>`__.
  HSE University (Artificial Intelligence master’s program).
  Slides 8 and 11 of the `2025–26 lecture <https://github.com/Murcha1990/ML_AI25/blob/93bf9c51bf6cbbf6c4b7c72f5a8eeba0d6497d2a/Lesson15_Uplift/UPLIFT-%D0%BC%D0%BE%D0%B4%D0%B5%D0%BB%D0%B8%D1%80%D0%BE%D0%B2%D0%B0%D0%BD%D0%B8%D0%B5.pdf>`__
  use the scikit-uplift User Guide diagrams for the single-model and two-model approaches, respectively.
  The homework rubrics for
  `2024–25 <https://github.com/Murcha1990/ML_AI24/blob/17feb92085107ef3ce35ad5f999f7b7d72c2e425/Hometasks/Base/AI_HW6_uplift.ipynb>`__
  and `2025–26 <https://github.com/Murcha1990/ML_AI25/blob/93bf9c51bf6cbbf6c4b7c72f5a8eeba0d6497d2a/Hometasks/Base/AI_HW6_uplift.ipynb>`__
  both award two points for using scikit-uplift pipelines.

* `ML-инженер с опытом <https://practicum.yandex.com/machine-learning/#Curriculum>`__.
  Yandex Practicum (Russian-language course).
  Module 6 lists scikit-uplift among the tools for uplift modeling. Students choose a campaign audience and estimate the financial impact.

* `Uplift-моделирование <https://github.com/VShilovich/uplift-modeling-hse/blob/b4cd6b4ea3c608ab2dd2c6ce363e7830a93293da/README.md?plain=1#L1-L22>`__.
  Вадим Шилович, Вадим Козлов, Максим Каверин and Даниил Смирнов (HSE University master’s project).
  The team combines `two logistic regression models <https://github.com/VShilovich/uplift-modeling-hse/blob/b4cd6b4ea3c608ab2dd2c6ce363e7830a93293da/Classic-ml-models/extractors/models_extraction.py#L143-L152>`__
  with ``TwoModels``. It uses `scikit-uplift metrics <https://github.com/VShilovich/uplift-modeling-hse/blob/b4cd6b4ea3c608ab2dd2c6ce363e7830a93293da/DL-ml-models/helpers/metrics.py#L206-L215>`__
  to compare models by AUUC, Qini and uplift at several targeting thresholds.

.. _books-and-talks:

Books, talks and tools
======================

* `Marketing Science in Python <https://marketing-science-in-python.com/>`__.
  Hajime Takeda (online book, 2026).
  Uses ``sklift`` for uplift and Qini curves and their areas. `References and further reading <https://marketing-science-in-python.com/appendix/further-reading.html>`__.

* `Uplift-археология: как откопать эффект в слоях шума <https://habr.com/ru/companies/magnit/articles/1104886/>`__.
  Александр Мистергазе (Magnit Tech Night talk, 2026 write-up).
  In “Какие алгоритмы сработали у нас”, the author describes how the team used scikit-uplift and CausalML
  to fit meta-learners and calculate AUUC and Qini across about 20 loyalty campaigns.

* `Causal AI in Business Practices <https://www.niss.org/sites/default/files/news_attachments/Victor%20Lo%20Slides%20-%20Causal%20AI%20in%20Business%20Practices%2001.24.25.pdf>`__.
  Victor S. Y. Lo (National Institute of Statistical Sciences talk, 2025).
  Lists the single-model, two-model and transformed-outcome approaches available in scikit-uplift. `Slide 28 <https://www.niss.org/sites/default/files/news_attachments/Victor%20Lo%20Slides%20-%20Causal%20AI%20in%20Business%20Practices%2001.24.25.pdf#page=28>`__.

* `Models Demystified <https://m-clark.github.io/book-of-models/>`__.
  Michael Clark and Seth Berry (online book, 2025).
  The `uplift modeling section <https://m-clark.github.io/book-of-models/causal.html#sec-causal-uplift>`__
  points readers to the scikit-uplift tutorials and documentation.

* `scikit-upliftで始めるアップリフトモデリング入門 <https://www.codemajin.net/scikit-uplift-modeling-intro/>`__.
  Tomonobu Inayama (Japanese-language tutorial, 2025).
  Trains a ``SoloModel`` with LightGBM on synthetic data, computes uplift at a fixed targeting fraction and the Qini coefficient, and plots the Qini curve.

* `Beyond Predictions: Uplift Modeling & the Science of Influence (Part I) <https://medium.com/data-science/beyond-predictions-uplift-modeling-the-science-of-influence-part-i-cb28c47d1b04>`__.
  Lina Faik (technical article, 2024).
  Uses scikit-uplift and CausalML to compare tree-based uplift models on Criteo, including uplift by percentile, AUUC and uplift at 30%.

* `Introduction to Causal Inference with Machine Learning <https://doi.org/10.25080/tufy8474>`__.
  Hajime Takeda (SciPy talk, 2024).
  Shows how to fetch the Criteo dataset with ``sklift``. `Slide 51 <https://zenodo.org/records/13942325/files/Hajime%20Takeda%20-%20Introduction%20to%20Causal%20Inference%20with%20Machine%20Learning.pdf#page=51>`__.

* `Pythonで学ぶ効果検証入門 <https://www.ohmsha.co.jp/book/9784274231162.html>`__.
  伊藤 寛武 and 金子 雄祐, supervised by 安井 翔太 (Ohmsha, 2024).
  The `companion repository <https://github.com/HirotakeIto/intro_to_impact_evaluation_with_python/blob/bf89985465b0bda95d8596b4496f33ffb93b464d/README.md?plain=1#L63-L66>`__
  credits scikit-uplift as the source of the Lenta dataset used in the book.

* `Causal Inference and Discovery in Python <https://www.packtpub.com/en-us/product/causal-inference-and-discovery-in-python-9781804611739>`__.
  Aleksander Molak (Packt, 2023).
  Lists scikit-uplift in its overview of Python causal inference libraries and links to the User Guide. `Chapter 7, p. 127 <https://subscription.packtpub.com/book/data/9781804612989/9/ch09lvl1sec50/introduction-to-dowhy-and-econml>`__.

* `Uplift Modeling: From Causal Inference to Personalization <https://sites.google.com/view/uplift-modeling-cikm23>`__.
  Felipe Moraes et al. (CIKM tutorial, 2023).
  The `recorded tutorial <https://www.youtube.com/watch?v=OkWTEF3icFA>`__ includes scikit-uplift in its overview of open-source causal inference and uplift libraries.

* `Introduction to Uplift Modeling <https://pycon.de/archive/2022/talks/introduction-to-uplift-modeling/>`__.
  Juan Camilo Orduz (PyCon DE & PyData Berlin, 2022).
  The `companion notebook <https://juanitorduz.github.io/uplift/>`__ builds on the scikit-uplift RetailHero tutorial
  and uses the package to compare models with Qini curves and uplift by percentile.

* `Uplift Modelling - throw away your churn model <https://www.youtube.com/watch?v=A6a1MbH4fFk>`__.
  Ivan Klimuk (Danske Tech Night talk, 2022).
  Uses the four customer types illustration and the single-model approach diagram from the scikit-uplift User Guide and lists the package among uplift modeling libraries.

* `Uplift Modeling Methods 1 <https://upliftworkshop.ipipan.waw.pl/pdf/01_methods1.pdf>`__.
  Szymon Jaroszewicz and Wouter Verbeke (ECML PKDD tutorial, 2022).
  Includes scikit-uplift in the tutorial’s overview of software packages. `Slide 46 <https://upliftworkshop.ipipan.waw.pl/pdf/01_methods1.pdf#page=46>`__.

* `Automatic Uplift Framework (AUF) <https://github.com/Alfa-Advanced-Analytics/auf>`__ uses scikit-uplift’s ``qini_auc_score``.

* `CausalML <https://github.com/uber/causalml>`__ from Uber lists scikit-uplift’s ``fetch_criteo`` and ``fetch_hillstrom`` in its
  `guide to benchmark datasets <https://github.com/uber/causalml/blob/79de11398a8c39f472ae8d7693c3227ddfeb59c2/docs/datasets.rst#L132-L142>`__.

* `libuplift <https://github.com/jszymon/libuplift>`__ by Szymon Jaroszewicz and Krzysztof Rudaś credits scikit-uplift
  for its versions of the `MegaFon <https://github.com/jszymon/libuplift/blob/b757834ee67e04d1f1dbec67efc836c33d77087f/libuplift/datasets/Megafon.py#L1-L4>`__
  and `Lenta <https://github.com/jszymon/libuplift/blob/b757834ee67e04d1f1dbec67efc836c33d77087f/libuplift/datasets/Lenta.py#L1-L4>`__ datasets.

* `ModelEvo <https://github.com/QFIN-tech/model-evo>`__ from QFIN-tech uses ``uplift_curve`` and ``uplift_auc_score``
  in its `uplift model tuning script <https://github.com/QFIN-tech/model-evo/blob/27b1693607af033ab4806a1cc8b55a9cf60bf41d/model-skills/uplift-model-tuning/scripts/run.py#L1146-L1155>`__.

Library directories
===================

* `Awesome Causal Inference <https://github.com/matteocourthoud/awesome-causal-inference/blob/ded3e4a6ff4daafb5205c5ef6bc712a926fb50e7/src/libraries.md?plain=1#L100>`__
  by Matteo Courthoud lists scikit-uplift among Python libraries for causal inference.

* `awesome-causality-algorithms <https://github.com/rguo12/awesome-causality-algorithms/blob/20acc98e658e430c833682659f125814e6ac5382/README.md?plain=1#L42-L50>`__
  by Ruocheng Guo and contributors links to the documentation and User Guide under “Treatment Effect Estimation / Uplift Modeling”.

* `Awesome Python Data Science <https://github.com/krzjoa/awesome-python-data-science/blob/e40543c759d59e9d0b7684fb8c6536bdfa75e912/README.md?plain=1#L101>`__
  by Krzysztof Joachimiak lists scikit-uplift under “General Purpose Machine Learning”.
