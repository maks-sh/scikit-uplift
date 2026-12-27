**scikit-uplift** (`sklift`) is a Python library for uplift modeling with
scikit-learn. Use data from a randomized experiment to estimate how much
a message changes a customer's chance of buying.

[Quick Start](https://www.uplift-modeling.com/en/latest/quick_start.html) ·
[User Guide](https://www.uplift-modeling.com/en/latest/user_guide/index.html) ·
[API reference](https://www.uplift-modeling.com/en/latest/api/index.html) ·
[中文文档](https://www.uplift-modeling.com/zh-cn/latest/)

## Why sklift

- [Compare uplift models](https://www.uplift-modeling.com/en/latest/user_guide/models/index.html).
  Try an S-learner and a T-learner with the same `fit` and `predict` methods.
- [Reuse your scikit-learn pipeline](https://www.uplift-modeling.com/en/latest/tutorials/scikit-learn-uplift-pipeline.html).
  Keep your preprocessing steps and fit an uplift model as the final step.
- [Choose among multiple treatments](https://www.uplift-modeling.com/en/latest/user_guide/metrics/budget.html).
  With a fixed budget, decide who gets a call, a postcard or neither.

## Installation

```bash
python -m pip install scikit-uplift
```

## Which 10% of customers should get a message?

In this simulated experiment, `treatment` records who received a message
and `y` records who made a purchase. A T-learner fits one model for customers
who received a message and another for those who didn't. The difference
between the two predicted purchase probabilities is the estimated **uplift**.

```python
from sklearn.linear_model import LogisticRegression
from sklift.datasets import make_uplift_classification
from sklift.metrics import uplift_at_k
from sklift.models import TLearner

X, y, treatment = make_uplift_classification(
    n_samples=4000, random_state=42
)
X_test, y_test, t_test = make_uplift_classification(
    n_samples=2000, random_state=43
)

model = TLearner(LogisticRegression())
model.fit(X, y, treatment)
scores = model.predict(X_test)[:, 0]  # One treatment, one column

lift = uplift_at_k(y_test, scores, t_test, strategy="overall", k=0.1)
print(f"{100 * lift:.1f} percentage points")
```

Select the 10% of customers with the highest predicted uplift. To evaluate
that choice on the test set, `uplift_at_k` compares purchase rates within
that top 10% and reports the difference (message minus no message).

## Try it on real campaigns

- Compare models on the RetailHero SMS experiment in
  [English](https://www.uplift-modeling.com/en/latest/tutorials/retailhero-uplift-models.html),
  [Русский](https://www.uplift-modeling.com/en/latest/tutorials/retailhero-uplift-models-ru.html)
  or [简体中文](https://www.uplift-modeling.com/zh-cn/latest/tutorials/retailhero-uplift-models.html).
- [Evaluate a ranking with uplift@k, Qini curves and AUUC](https://www.uplift-modeling.com/en/latest/tutorials/uplift-metrics.html).
- [Explore uplift modeling datasets](https://www.uplift-modeling.com/en/latest/user_guide/datasets/index.html)
  from retail, email marketing and online advertising.
