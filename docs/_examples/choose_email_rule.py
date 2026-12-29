"""Choose an email rule, then estimate its gain on new customers."""
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import SplineTransformer

from sklift.metrics import evaluate_policy
from sklift.models import RLearner


allocation = {0: 0.8, 1: 0.2}
alphas = (0.1, 1, 10, 100, 1000)


def customers(split):
    rng = np.random.default_rng([115, 68, split])
    X = rng.uniform(-1, 1, (6000, 5))
    w = rng.binomial(1, allocation[1], len(X))
    # The effect on profit already accounts for the cost of sending the email.
    effect = 0.35 * np.sin(np.pi * X[:, 1])
    y = X[:, 0] + w * effect + rng.normal(size=len(X))
    return X, w, y


def fit_rule(X, w, y, alpha):
    effect = make_pipeline(
        SplineTransformer(n_knots=4, include_bias=False),
        Ridge(alpha=alpha),
    )
    model = RLearner(Ridge(), effect, cv=3, random_state=41)
    return model.fit(X, y, w, propensity=allocation)


X, w, y = customers(0)
folds = StratifiedKFold(4, shuffle=True, random_state=28)
loss = np.zeros(len(alphas))
for train, valid in folds.split(X, w):
    m = Ridge().fit(X[train], y[train]).predict(X[valid])
    for j, alpha in enumerate(alphas):
        model = fit_rule(X[train], w[train], y[train], alpha)
        tau = model.predict(X[valid])[:, 0]
        error = y[valid] - m - (w[valid] - allocation[1]) * tau
        loss[j] += error @ error

alpha = alphas[np.argmin(loss)]
model = fit_rule(X, w, y, alpha)
arms = [Ridge().fit(X[w == k], y[w == k]) for k in (0, 1)]


def evaluate(sample, cutoff, draws=None):
    features, assigned, outcome = sample
    policy = (model.predict(features)[:, 0] > cutoff).astype(int)
    means = np.column_stack([a.predict(features) for a in arms])
    return evaluate_policy(
        outcome, assigned, policy, control=0, propensity=allocation,
        outcome_predictions=means, outcome_labels=[0, 1],
        n_bootstrap=draws, random_state=13,
    )


validation = customers(1)
cutoffs = (0, 0.05, 0.10)
cutoff = max(cutoffs, key=lambda c: evaluate(validation, c).gain)
test = customers(2)
result = evaluate(test, cutoff, draws=1999)
selected = model.predict(test[0])[:, 0] > cutoff
low, high = result.gain_interval
print(f"alpha={alpha}, cutoff=${cutoff:.2f}")
print(f"Rule selects {selected.sum():,} of {len(selected):,} ({selected.mean():.0%})")
print(f"gain=${result.gain:.2f}, 95% interval [${low:.2f}, ${high:.2f}]")
