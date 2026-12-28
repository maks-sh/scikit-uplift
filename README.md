[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://badge.fury.io/py/scikit-uplift)
[![PyPI version](https://badge.fury.io/py/scikit-uplift.svg)](https://badge.fury.io/py/scikit-uplift)
[![Total PyPI downloads](https://api.pepy.tech/badge/scikit-uplift)](https://pepy.tech/projects/scikit-uplift)
[![Documentation](https://readthedocs.org/projects/scikit-uplift/badge/?version=latest)](https://www.uplift-modeling.com/en/latest/)
[![MIT license](https://img.shields.io/badge/license-MIT-green)](https://github.com/maks-sh/scikit-uplift/blob/master/LICENSE)

<p align="center">
  <img src="https://raw.githubusercontent.com/maks-sh/scikit-uplift/dev/docs/_static/sklift-github-logo.png" alt="scikit-uplift: uplift modeling in scikit-learn style in Python">
</p>

# scikit-uplift

**scikit-uplift (sklift)** is a Python package for uplift modeling, with fast model implementations, evaluation metrics, and visualization tools built around the scikit-learn API.

Uplift modeling estimates the causal effect of a treatment, helping identify customers whose behavior is most likely to change because of a marketing campaign.

**Use cases for uplift modeling:**

* Identify customers whose behavior is likely to change because of a campaign. This is especially useful when many customers would take the desired action anyway, such as installing an app without receiving a push notification.

* Combine a churn model and an uplift model to offer some bonus to a group of customers who are likely to churn.

* Focus campaigns on a small group of customers when the cost per customer is high.

Read more about uplift modeling problem in [User Guide](https://www.uplift-modeling.com/en/latest/user_guide/index.html).

Articles in Russian on habr.com: [Part 1](https://habr.com/ru/company/ru_mts/blog/485980/),
[Part 2](https://habr.com/ru/company/ru_mts/blog/485976/)
and [Part 3](https://habr.com/ru/company/ru_mts/blog/538934/).

## Why sklift

- **Learn uplift modeling.** The practical [User Guide](https://www.uplift-modeling.com/en/latest/user_guide/index.html)
  walks you through the methods with diagrams and worked examples.

- **Compare uplift models.** Use the familiar scikit-learn `fit` and `predict`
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

## Installation

This version requires Python 3.11 or later and scikit-learn 1.1.3 or later. To install from PyPI:

```bash
python -m pip install scikit-uplift
```

If you pin scikit-learn to 1.1.3 on Python 3.11, install NumPy below 2 in the same environment. The scikit-learn 1.1.3 wheels were built for NumPy 1.x.

Or install from source:

```bash
git clone https://github.com/maks-sh/scikit-uplift.git
cd scikit-uplift
python -m pip install .
```

## Documentation

The full documentation is available at [uplift-modeling.com](https://www.uplift-modeling.com/en/latest/).

To build the documentation locally with [Sphinx](https://www.sphinx-doc.org/),
install [Pandoc](https://pandoc.org/installing.html) and run these commands from the repository root:

```bash
python -m pip install . -r docs/requirements.txt
make -C docs html
```

Open `docs/_build/html/index.html` in your browser.

## Quick Start

This example requires scikit-uplift 0.8.0 or later.

Follow the **RetailHero tutorial** in
[English](https://www.uplift-modeling.com/en/latest/tutorials/retailhero-uplift-models.html),
[Russian](https://www.uplift-modeling.com/en/latest/tutorials/retailhero-uplift-models-ru.html)
or [Simplified Chinese](https://www.uplift-modeling.com/zh-cn/latest/tutorials/retailhero-uplift-models.html)
for a worked example.

### Train an uplift model and make predictions

Generate two independent samples from the same experiment. Each customer has a
50% chance of receiving the message (`treatment=1`). The outcome `y` records
whether the customer bought the product (1 for yes, 0 for no).

```python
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
```

### Evaluate your uplift model

With one treatment and a control group, `SLearner.predict` returns an array
of shape `(n_samples, 1)`. Its only column gives the estimated change in
purchase probability for each customer.

Suppose you can send 600 messages. Rank the 2,000 validation customers by
predicted uplift. Within the top 30%, compare the purchase rates of customers
who received the message and those who did not.

```python
from sklift.metrics import uplift_at_k

scores = uplift[:, 0]
uplift_30 = uplift_at_k(y_val, scores, treatment_val, strategy="overall", k=0.3)
print(f"Uplift in the top 30% = {100 * uplift_30:.1f} percentage points")
```

The purchase rate was 53.6% with the message and 31.6% without it.
That gives an estimated uplift of **22.0 percentage points** in the top 30%.

### Visualize the results

**Does the ranking beat random selection?** At the dashed line, the
[Qini curve](https://www.uplift-modeling.com/en/latest/api/viz/plot_qini_curve.html)
for the S-learner lies above the random baseline. Its height estimates the extra
purchases among the 293 customers in the top 600 who received the message
in the experiment.

```python
import matplotlib.pyplot as plt
from sklift.viz import plot_qini_curve

fig, ax = plt.subplots(figsize=(7, 3.5))
plot_qini_curve(
    y_val, scores, treatment_val, name="S-learner", perfect=False, ax=ax
)
ax.axvline(600, color="0.4", linestyle="--", label="Top 30% (600)")
ax.set_ylabel("Incremental purchases")
ax.legend(loc="lower right")
plt.show()
```

<img src="https://raw.githubusercontent.com/maks-sh/scikit-uplift/refs/pull/374/head/docs/_static/images/readme_qini.png" width="620" alt="S-learner Qini curve above random selection at 600 customers, with a Qini AUC of 0.11">

**How does uplift vary across the ranking?** [Uplift by percentile](https://www.uplift-modeling.com/en/latest/api/viz/plot_uplift_by_percentile.html)
splits the ranking into ten groups of 200. The observed purchase-rate difference
is positive in the first five groups and negative in the last five.
The error bars show one standard error.

```python
from sklift.viz import plot_uplift_by_percentile

axes = plot_uplift_by_percentile(y_val, scores, treatment_val, kind="bar")
axes[1].legend(loc="upper right", ncol=2)
plt.subplots_adjust(bottom=0.15)
plt.show()
```

<img src="https://raw.githubusercontent.com/maks-sh/scikit-uplift/v0.8.0/docs/_static/images/quick_start_wau.png" width="620" alt="Purchase rates with and without the message by score decile. Observed uplift ranges from +25.8 percentage points in the first decile to −10.3 in the last.">

**Are both groups represented throughout the ranking?** The [treatment balance curve](https://www.uplift-modeling.com/en/latest/api/viz/plot_treatment_balance_curve.html)
shows the share of customers who received a message in a sliding window of 200.
Both groups appear in every window. The horizontal line marks the overall
share who received a message (51.65%).

```python
from sklift.viz import plot_treatment_balance_curve

ax = plot_treatment_balance_curve(scores, treatment_val)
ax.figure.set_size_inches(7, 3)
ax.set(xlabel="Window position", ylabel="Share messaged", ylim=(0, 1))
ax.set_xticks([1, 100], ["Highest scores", "Lowest scores"])
ax.legend(["200 customers", "All customers"], loc="upper right", ncol=2)
plt.show()
```

<img src="https://raw.githubusercontent.com/maks-sh/scikit-uplift/refs/pull/374/head/docs/_static/images/readme_balance.png" width="620" alt="The share sent a message varies from 41.5% to 59.5% in windows of 200 customers, compared with 51.65% overall.">

See the API for [sklift.models](https://www.uplift-modeling.com/en/latest/api/models/index.html),
[sklift.metrics](https://www.uplift-modeling.com/en/latest/api/metrics/index.html)
and [sklift.viz](https://www.uplift-modeling.com/en/latest/api/viz/index.html).

## Citation

If scikit-uplift or our User Guide helps with your research, we'd love it if
you cited our work. Your citations help others discover the project and give
credit to the people who build it.

Share a link to your publication by
[opening an issue](https://github.com/maks-sh/scikit-uplift/issues/new)
or emailing [team@uplift-modeling.com](mailto:team@uplift-modeling.com),
and we'll add it to our
[Hall of Fame](https://www.uplift-modeling.com/en/latest/hall_of_fame.html)!

**scikit-uplift library**

To cite the library, you can use the entry below. Please also mention the
version used in your experiments in the methods section of your work.
For classic BibTeX styles, load the `url` or `hyperref` package in your LaTeX document.

```bibtex
@misc{scikit-uplift,
  author = {Shevchenko, Maksim and {scikit-uplift contributors}},
  title = {{scikit-uplift}},
  howpublished = {\url{https://github.com/maks-sh/scikit-uplift}}
}
```

**User Guide for uplift modeling and causal inference**

To cite the User Guide, you can use this entry:

```bibtex
@misc{user-guide-for-uplift-modeling,
  author = {Shevchenko, Maksim and Elisova, Irina},
  title = {{User Guide for uplift modeling and causal inference}},
  year = {2020},
  howpublished = {\url{https://www.uplift-modeling.com/en/latest/user_guide/index.html}}
}
```

If you use both, you can cite both works. Download the two BibTeX entries from
[CITATION.bib](https://github.com/maks-sh/scikit-uplift/blob/master/CITATION.bib) or see the
[Citation in the documentation](https://www.uplift-modeling.com/en/latest/index.html#citation).
Library citation metadata is also available in [CITATION.cff](https://github.com/maks-sh/scikit-uplift/blob/master/CITATION.cff).

## Development

We welcome new contributors of all experience levels.

- Please see our [Contributing Guide](https://www.uplift-modeling.com/en/latest/contributing.html) for more details.
- By participating in this project, you agree to abide by its [Code of Conduct](https://github.com/maks-sh/scikit-uplift/blob/master/.github/CODE_OF_CONDUCT.md).

Thanks to all our contributors!

[![Contributors](https://contrib.rocks/image?repo=maks-sh/scikit-uplift)](https://github.com/maks-sh/scikit-uplift/graphs/contributors)

If you have any questions, please contact us at <team@uplift-modeling.com>

### Important links

- Official source code repo: <https://github.com/maks-sh/scikit-uplift/>
- Issue tracker: <https://github.com/maks-sh/scikit-uplift/issues>
- Documentation: <https://www.uplift-modeling.com/en/latest/>
- User Guide: <https://www.uplift-modeling.com/en/latest/user_guide/index.html>
- Contributing guide: <https://www.uplift-modeling.com/en/latest/contributing.html>
- Release History: <https://www.uplift-modeling.com/en/latest/changelog.html>

---

## Papers and materials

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

---

### Tags

**EN**: uplift modeling, uplift modelling, causal inference, causal effect, causality, individual treatment effect, true lift, net lift, incremental modeling

**RU**: аплифт моделирование, Uplift модель

**ZH**: uplift增量建模, 因果推断, 因果效应, 因果关系, 个体干预因果效应, 真实增量, 净增量, 增量建模
