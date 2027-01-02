[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://badge.fury.io/py/scikit-uplift)
[![PyPI version](https://badge.fury.io/py/scikit-uplift.svg)](https://badge.fury.io/py/scikit-uplift)
[![Total PyPI downloads](https://api.pepy.tech/badge/scikit-uplift)](https://pepy.tech/projects/scikit-uplift)
[![Documentation](https://readthedocs.org/projects/scikit-uplift/badge/?version=latest)](https://www.uplift-modeling.com/en/latest/)
[![MIT license](https://img.shields.io/badge/license-MIT-green)](https://github.com/maks-sh/scikit-uplift/blob/master/LICENSE)

<p align="center">
  <img src="https://raw.githubusercontent.com/maks-sh/scikit-uplift/dev/docs/_static/sklift-github-logo.png" alt="scikit-uplift: uplift modeling in scikit-learn style in Python">
</p>

# scikit-uplift — Uplift modeling in Python

Does sending a message make a customer more likely to buy? Uplift modeling
estimates that change. Use **scikit-uplift** (`sklift`) to train and evaluate
uplift models with a scikit-learn-style API.

```bash
python -m pip install scikit-uplift
```

[Train your first uplift model](https://www.uplift-modeling.com/en/latest/quick_start.html) ·
[Understand uplift vs. response](https://www.uplift-modeling.com/en/latest/user_guide/introduction/comparison.html) ·
[Browse the API](https://www.uplift-modeling.com/en/latest/api/index.html)

## Why sklift

- Follow the Hillstrom email experiment in the [User Guide](https://www.uplift-modeling.com/en/latest/user_guide/index.html). The men’s email raised
  the visit rate by an estimated 7.66 percentage points on average. With a budget of 10,000 emails,
  [whom would you contact](https://github.com/maks-sh/scikit-uplift/blob/dev/notebooks/hillstrom_campaign.ipynb)?
- [Choose an uplift model](https://www.uplift-modeling.com/en/latest/user_guide/models/index.html).
  One approach trains a single model with a feature that records who received the message. Another
  trains two models, one for customers who received it and one for those who did not. Both work with
  scikit-learn estimators.
- [Evaluate an uplift model with uplift@k and Qini curves](https://www.uplift-modeling.com/en/latest/tutorials/uplift-metrics.html). If you can
  contact only 10% of your customers, use uplift@10% to estimate the effect among the customers your
  model ranks highest. A Qini curve shows how the ranking performs as you contact a larger share.
- [Compare uplift models on real retail data](https://www.uplift-modeling.com/en/latest/tutorials/retailhero-uplift-models.html).
  Use the X5 RetailHero SMS experiment to compare nine model variants on the same dataset.
  Also available in [Russian](https://www.uplift-modeling.com/en/latest/tutorials/retailhero-uplift-models-ru.html) and [Simplified Chinese](https://www.uplift-modeling.com/zh-cn/latest/tutorials/retailhero-uplift-models.html).
- [Reproduce a result with Papers in
  Practice](https://www.uplift-modeling.com/en/latest/papers_in_practice.html). Get feedback on your
  experiment and author credit for your accepted notebook in the official documentation.
- [See how others use scikit-uplift](https://www.uplift-modeling.com/en/latest/hall_of_fame.html).
  Explore research papers, courses, books and competition solutions.
  The second-place solution in the X5 RetailHero competition
  used scikit-uplift’s `ClassTransformation` with XGBoost.

You can also [build a scikit-learn pipeline](https://www.uplift-modeling.com/en/latest/tutorials/scikit-learn-uplift-pipeline.html) or
[compare uplift models with cross-validation](https://www.uplift-modeling.com/en/latest/tutorials/uplift-model-cross-validation.html).

**Uplift models**

- [SLearner](https://www.uplift-modeling.com/en/latest/user_guide/models/solo_model.html) uses
  treatment as a feature in a single model.
- [TLearner](https://www.uplift-modeling.com/en/latest/user_guide/models/two_models.html) fits a
  model for each treatment and one for the control group.
- [XLearner](https://www.uplift-modeling.com/en/latest/user_guide/models/x_learner.html) estimates
  missing outcomes to learn treatment effects.
- [RLearner](https://www.uplift-modeling.com/en/latest/user_guide/models/r_learner.html) learns from
  residuals of the outcome and treatment models.
- [DRLearner](https://www.uplift-modeling.com/en/latest/user_guide/models/dr_learner.html) combines
  outcome predictions with treatment probabilities.
- [Class transformation](https://www.uplift-modeling.com/en/latest/user_guide/models/revert_label.html#classtransformation)
  flips binary labels for controls and trains a classifier under 50/50 random assignment.
- [Transformed outcome](https://www.uplift-modeling.com/en/latest/user_guide/models/transformed_outcome.html#classtransformationreg)
  fits a regressor to outcomes scaled by inverse assignment probabilities and negated for controls.

**Upgrading scikit-uplift?** Check the [migration guide](https://www.uplift-modeling.com/en/latest/migration.html) for API changes, deprecated features and code examples.

**Ranking metrics**

1. [Uplift@k](https://www.uplift-modeling.com/en/latest/user_guide/metrics/uplift-at-k.html)
2. [Area under the uplift curve (AUUC)](https://www.uplift-modeling.com/en/latest/user_guide/metrics/uplift-curve.html)
3. [Qini coefficient](https://www.uplift-modeling.com/en/latest/user_guide/metrics/qini-curve.html)
4. [Cumulative gain](https://www.uplift-modeling.com/en/latest/user_guide/metrics/cumulative-gain-curve.html)
5. [Rank-weighted average treatment effects (RATE)](https://www.uplift-modeling.com/en/latest/user_guide/metrics/rate.html)

[Choose a metric](https://www.uplift-modeling.com/en/latest/user_guide/metrics/choosing-an-uplift-metric.html) to
compare rankings. To check the size of predicted effects, see [uplift calibration](https://www.uplift-modeling.com/en/latest/user_guide/metrics/uplift-calibration.html).

**Treatment policies**

- [Choose a treatment](https://www.uplift-modeling.com/en/latest/user_guide/policies/index.html) for
  each customer, including the option of no treatment.
- [Share a budget](https://www.uplift-modeling.com/en/latest/user_guide/metrics/budget.html#multi-treatment-budget)
  across customers when treatments have different costs.
- [Estimate policy value](https://www.uplift-modeling.com/en/latest/user_guide/metrics/policy.html#treatment-policy)
  on a randomized test sample using inverse propensity scoring (IPS) or doubly robust estimation
  (DR).

The User Guide explains [how to collect training data from treatment and control groups](https://www.uplift-modeling.com/en/latest/user_guide/introduction/data_collection.html).

Read the three-part introduction on Habr in Russian ([Part 1](https://habr.com/ru/company/ru_mts/blog/485980/), [Part 2](https://habr.com/ru/company/ru_mts/blog/485976/) and [Part 3](https://habr.com/ru/company/ru_mts/blog/538934/)).

## Project info

- [Compare uplift modeling datasets](https://www.uplift-modeling.com/en/latest/user_guide/datasets/index.html)
- [GitHub examples](https://github.com/maks-sh/scikit-uplift/tree/master/notebooks)
- [Contributing guide](https://www.uplift-modeling.com/en/latest/contributing.html)
- [MIT license](https://github.com/maks-sh/scikit-uplift/blob/master/LICENSE)

## Installation

Use Python 3.11 or later. To install from source, run the following commands.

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

<img src="https://raw.githubusercontent.com/maks-sh/scikit-uplift/15f728e73ccdccb2030d7d87100bbc726f84f450/docs/_static/images/readme_qini.png" width="620" alt="S-learner Qini curve above random selection at 600 customers, with a Qini AUC of 0.11">

**How does uplift vary across the ranking?** [Uplift by percentile](https://www.uplift-modeling.com/en/latest/api/viz/plot_uplift_by_percentile.html)
splits the ranking into ten groups of 200. The observed purchase-rate difference
is positive in the first five groups and negative in the last five.
The error bars show one standard error. From 0.9.0, the title reports the
purchase-rate difference across all 2,000 customers (5.62 percentage points).

```python
from sklift.viz import plot_uplift_by_percentile

axes = plot_uplift_by_percentile(y_val, scores, treatment_val, kind="bar")
axes[1].legend(loc="upper right", ncol=2)
plt.subplots_adjust(bottom=0.15)
plt.show()
```

<img src="https://raw.githubusercontent.com/maks-sh/scikit-uplift/2157041bcf93c12058447f21c49926dd99ceecbd/docs/_static/images/quick_start_uplift_by_percentile.png" width="620" alt="Purchase rates with and without the message by score decile. Observed uplift ranges from +25.8 percentage points in the first decile to −10.3 in the last.">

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

<img src="https://raw.githubusercontent.com/maks-sh/scikit-uplift/15f728e73ccdccb2030d7d87100bbc726f84f450/docs/_static/images/readme_balance.png" width="620" alt="The share sent a message varies from 41.5% to 59.5% in windows of 200 customers, compared with 51.65% overall.">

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

Explore the [reading list](https://www.uplift-modeling.com/en/latest/index.html#papers-and-materials)
for research on uplift modeling, ranking metrics and treatment policies.

[Contribute a Papers in Practice notebook](https://github.com/maks-sh/scikit-uplift/tree/dev/notebooks/papers_in_practice)
to compare your results with a published finding.

---

### Tags

**EN**: uplift modeling, uplift modelling, causal inference, causal effect, causality, individual treatment effect, true lift, net lift, incremental modeling

**RU**: аплифт моделирование, Uplift модель

**ZH**: uplift增量建模, 因果推断, 因果效应, 因果关系, 个体干预因果效应, 真实增量, 净增量, 增量建模
