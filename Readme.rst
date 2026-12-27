.. -*- mode: rst -*-

|Python3|_ |PyPi|_ |Downloads|_ |Docs|_ |License|_

.. |Python3| image:: https://img.shields.io/badge/python-3.11%2B-blue.svg
.. _Python3: https://badge.fury.io/py/scikit-uplift

.. |PyPi| image:: https://badge.fury.io/py/scikit-uplift.svg
.. _PyPi: https://badge.fury.io/py/scikit-uplift

.. |Downloads| image:: https://api.pepy.tech/badge/scikit-uplift
   :alt: Total PyPI downloads
.. _Downloads: https://pepy.tech/projects/scikit-uplift

.. |Docs| image:: https://readthedocs.org/projects/scikit-uplift/badge/?version=latest
.. _Docs: https://www.uplift-modeling.com/en/latest/

.. |License| image:: https://img.shields.io/badge/license-MIT-green
.. _License: https://github.com/maks-sh/scikit-uplift/blob/master/LICENSE

.. _uplift-modeling.com: https://www.uplift-modeling.com/en/latest/

.. image:: https://raw.githubusercontent.com/maks-sh/scikit-uplift/dev/docs/_static/sklift-github-logo.png
    :align: center
    :alt: scikit-uplift: uplift modeling in scikit-learn style in Python

.. |Contribs| image:: https://contrib.rocks/image?repo=maks-sh/scikit-uplift
   :target: https://github.com/maks-sh/scikit-uplift/graphs/contributors
   :alt: Contributors

scikit-uplift
===============

**scikit-uplift (sklift)** is a Python package for uplift modeling, with fast model implementations, evaluation metrics, and visualization tools built around the scikit-learn API.

Uplift modeling estimates the causal effect of a treatment, helping identify customers whose behavior is most likely to change because of a marketing campaign.

**Use cases for uplift modeling:**

* Identify customers whose behavior is likely to change because of a campaign. This is especially useful when many customers would take the desired action anyway, such as installing an app without receiving a push notification.

* Combine a churn model and an uplift model to offer some bonus to a group of customers who are likely to churn.

* Focus campaigns on a small group of customers when the cost per customer is high.

Read more about uplift modeling problem in `User Guide <https://www.uplift-modeling.com/en/latest/user_guide/index.html>`__.

Articles in Russian on habr.com: `Part 1 <https://habr.com/ru/company/ru_mts/blog/485980/>`__,
`Part 2 <https://habr.com/ru/company/ru_mts/blog/485976/>`__
and `Part 3 <https://habr.com/ru/company/ru_mts/blog/538934/>`__.

Why sklift
----------

- **Learn uplift modeling.** The practical `User Guide <https://www.uplift-modeling.com/en/latest/user_guide/index.html>`__
  walks you through the methods with diagrams and worked examples.

- **Compare uplift models.** Use the familiar scikit-learn ``fit`` and ``predict``
  interface with S-, T-, X-, R- and DR-learners, class transformation
  and transformed outcomes.

- **Evaluate campaign targeting.** If you can contact only 10% of your customers,
  use uplift@10% to estimate the effect among those your model ranks highest.
  Qini curves show how the ranking performs as you contact a larger share.

- **Compare treatment policies.** Choose a treatment or no treatment for each
  customer, share a budget across customers and estimate policy value on a
  randomized test sample.

- **Experiment with ten uplift datasets.** Explore different treatment settings,
  compare modeling approaches, and benchmark new methods for uplift research.

Build scikit-learn pipelines and compare uplift models with cross-validation.

Installation
-------------

This version requires Python 3.11 or later. To install from PyPI:

.. code-block:: bash

    python -m pip install scikit-uplift

Or install from source:

.. code-block:: bash

    git clone https://github.com/maks-sh/scikit-uplift.git
    cd scikit-uplift
    python -m pip install .

Documentation
--------------

The full documentation is available at `uplift-modeling.com`_.

Or you can build the documentation locally using `Sphinx <http://sphinx-doc.org/>`_ 1.4 or later:

.. code-block:: bash

    cd docs
    pip install -r requirements.txt
    make html

And if you now point your browser to ``_build/html/index.html``, you should see a documentation site.

Quick Start
-----------

This example requires scikit-uplift 0.8.0 or later.

Follow the **RetailHero tutorial** in
`English <https://www.uplift-modeling.com/en/latest/tutorials/retailhero-uplift-models.html>`__,
`Russian <https://www.uplift-modeling.com/en/latest/tutorials/retailhero-uplift-models-ru.html>`__
or `Simplified Chinese <https://www.uplift-modeling.com/zh-cn/latest/tutorials/retailhero-uplift-models.html>`__
for a worked example.

**Train an uplift model and make predictions**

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

**Evaluate your uplift model**

With one treatment and a control group, ``SLearner.predict`` returns an array
of shape ``(n_samples, 1)``. Its only column gives the estimated change in
purchase probability for each customer. Pass this column to the ranking metrics.

.. code-block:: python

    from sklift.metrics import (
        uplift_at_k, qini_auc_score, uplift_auc_score, weighted_average_uplift
    )

    scores = uplift[:, 0]
    uplift_30 = uplift_at_k(y_val, scores, treatment_val, strategy="overall", k=0.3)
    qini = qini_auc_score(y_val, scores, treatment_val)
    uplift_auc = uplift_auc_score(y_val, scores, treatment_val)
    wau = weighted_average_uplift(y_val, scores, treatment_val)
    print(f"Uplift in the top 30% = {100 * uplift_30:.1f} percentage points")

**Visualize the results**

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

.. image:: https://raw.githubusercontent.com/maks-sh/scikit-uplift/master/docs/_static/images/quick_start_qini.png
    :width: 514px
    :alt: Qini curves for the S-learner and class transformation (both AUCs round to 0.11), with random and perfect rankings

See the API for `sklift.models <https://www.uplift-modeling.com/en/latest/api/models/index.html>`__,
`sklift.metrics <https://www.uplift-modeling.com/en/latest/api/metrics/index.html>`__
and `sklift.viz <https://www.uplift-modeling.com/en/latest/api/viz/index.html>`__.

Citation
--------

If scikit-uplift or our User Guide helps with your research, we'd love it if
you cited our work. Your citations help others discover the project and give
credit to the people who build it.

Share a link to your publication by
`opening an issue <https://github.com/maks-sh/scikit-uplift/issues/new>`__
or emailing `team@uplift-modeling.com <mailto:team@uplift-modeling.com>`__,
and we'll add it to our
`Hall of Fame <https://www.uplift-modeling.com/en/latest/hall_of_fame.html>`__!

**scikit-uplift library**

To cite the library, you can use the entry below. Please also mention the
version used in your experiments in the methods section of your work.
For classic BibTeX styles, load the ``url`` or ``hyperref`` package in your LaTeX document.

.. code-block:: bibtex

    @misc{scikit-uplift,
      author = {Shevchenko, Maksim and {scikit-uplift contributors}},
      title = {{scikit-uplift}},
      howpublished = {\url{https://github.com/maks-sh/scikit-uplift}}
    }

**User Guide for uplift modeling and causal inference**

To cite the User Guide, you can use this entry:

.. code-block:: bibtex

    @misc{user-guide-for-uplift-modeling,
      author = {Shevchenko, Maksim and Elisova, Irina},
      title = {{User Guide for uplift modeling and causal inference}},
      year = {2020},
      howpublished = {\url{https://www.uplift-modeling.com/en/latest/user_guide/index.html}}
    }

If you use both, you can cite both works. Download the two BibTeX entries from
`CITATION.bib <https://github.com/maks-sh/scikit-uplift/blob/master/CITATION.bib>`__ or see the
`Citation in the documentation <https://www.uplift-modeling.com/en/latest/index.html#citation>`__.
Library citation metadata is also available in `CITATION.cff <https://github.com/maks-sh/scikit-uplift/blob/master/CITATION.cff>`__.

Development
-----------

We welcome new contributors of all experience levels.

- Please see our `Contributing Guide <https://www.uplift-modeling.com/en/latest/contributing.html>`_ for more details.
- By participating in this project, you agree to abide by its `Code of Conduct <https://github.com/maks-sh/scikit-uplift/blob/master/.github/CODE_OF_CONDUCT.md>`__.

Thanks to all our contributors!

|Contribs|

If you have any questions, please contact us at team@uplift-modeling.com

Important links
~~~~~~~~~~~~~~~

- Official source code repo: https://github.com/maks-sh/scikit-uplift/
- Issue tracker: https://github.com/maks-sh/scikit-uplift/issues
- Documentation: https://www.uplift-modeling.com/en/latest/
- User Guide: https://www.uplift-modeling.com/en/latest/user_guide/index.html
- Contributing guide: https://www.uplift-modeling.com/en/latest/contributing.html
- Release History: https://www.uplift-modeling.com/en/latest/changelog.html

===============

Papers and materials
---------------------
1. Gutierrez, P., & Gérardy, J. Y.
	Causal Inference and Uplift Modelling: A Review of the Literature.
	In International Conference on Predictive Applications and APIs (pp. 1-13).

2. Artem Betlei, Criteo Research; Eustache Diemert, Criteo Research; Massih-Reza Amini, Univ. Grenoble Alpes
	Dependent and Shared Data Representations improve Uplift Prediction in Imbalanced Treatment Conditions
	FAIM'18 Workshop on CausalML.

3. Eustache Diemert, Artem Betlei, Christophe Renaudin, and Massih-Reza Amini. 2018.
    A Large Scale Benchmark for Uplift Modeling.
    In Proceedings of AdKDD & TargetAd (ADKDD’18). ACM, New York, NY, USA, 6 pages.

4. Athey, Susan, and Imbens, Guido. 2015.
    Machine learning methods for estimating heterogeneous causal effects.
    Preprint, arXiv:1504.01132. Google Scholar.

5. Oscar Mesalles Naranjo. 2012.
    Testing a New Metric for Uplift Models.
    Dissertation Presented for the Degree of MSc in Statistics and Operational Research.

6. Kane, K., V. S. Y. Lo, and J. Zheng. 2014.
    Mining for the Truly Responsive Customers and Prospects Using True-Lift Modeling:
    Comparison of New and Existing Methods.
    Journal of Marketing Analytics 2 (4): 218–238.

7. Maciej Jaskowski and Szymon Jaroszewicz.
    Uplift modeling for clinical trial data.
    ICML Workshop on Clinical Data Analysis, 2012.

8. Lo, Victor. 2002.
    The True Lift Model - A Novel Data Mining Approach to Response Modeling in Database Marketing.
    SIGKDD Explorations. 4. 78-86.

9. Zhao, Yan & Fang, Xiao & Simchi-Levi, David. 2017.
    Uplift Modeling with Multiple Treatments and General Response Types. 10.1137/1.9781611974973.66.

10. Nicholas J Radcliffe. 2007.
	Using control groups to target on predicted lift: Building and assessing uplift model. Direct Marketing Analytics Journal, (3):14–21, 2007.

11. Devriendt, F., Guns, T., & Verbeke, W. 2020.
	Learning to rank for uplift modeling. ArXiv, abs/2002.05897.

===============

Tags
~~~~~~~~~~~~~~~
**EN**: uplift modeling, uplift modelling, causal inference, causal effect, causality, individual treatment effect, true lift, net lift, incremental modeling

**RU**: аплифт моделирование, Uplift модель

**ZH**: uplift增量建模, 因果推断, 因果效应, 因果关系, 个体干预因果效应, 真实增量, 净增量, 增量建模

