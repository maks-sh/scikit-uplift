"""Compare two email rankings on the Hillstrom experiment (scikit-uplift >= 0.9)."""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import PercentFormatter
from sklearn.linear_model import LinearRegression

from sklift.datasets import fetch_hillstrom
from sklift.metrics import gain_auc_score, gain_curve, rank_average_treatment_effect

# Keep both arms and all zero outcomes.
X, spend, group = fetch_hillstrom(target_col="spend", return_X_y_t=True)
keep = group.isin(["Mens E-Mail", "No E-Mail"])
y = spend[keep].to_numpy()
t = (group[keep] == "Mens E-Mail").to_numpy(dtype=int)
past = X.loc[keep, "history"].to_numpy()
recent = -X.loc[keep, "recency"].to_numpy()

# Estimate one mean per arm on a separate fifth of the data.
order = np.random.default_rng(4126).permutation(len(y))
split = len(y) // 5
train, test = order[:split], np.sort(order[split:])
model = LinearRegression().fit(t[train, None], y[train])
means = model.predict([[0], [1]])


def evaluation(rows):
    return dict(propensity={0: 0.5, 1: 0.5}, outcome_labels=[0, 1],
                outcome_predictions=np.tile(means, (len(rows), 1)))


# Compare gains at the same coverage.
budget = [10_000 / 64_000, 0.20]
options = evaluation(test)
for priority, label in [(past, "Past spending"), (recent, "Most recent purchase")]:
    q, gain = gain_curve(y[test], priority[test], t[test], **options)
    print(label, np.interp(budget, q, gain))
    line, = plt.plot(q, gain, label=label)
    plt.plot(0.20, np.interp(0.20, q, gain), "o", color=line.get_color())

print("Random", np.multiply(budget, gain[-1]))
plt.plot([0, 1], [0, gain[-1]], "k--", label="Random")
plt.axvline(0.20, color="grey", linestyle=":")
plt.gca().xaxis.set_major_formatter(PercentFormatter(xmax=1))
plt.xlabel("Customers emailed")
plt.ylabel("Extra two-week spend per eligible customer ($)")
plt.legend()

# Compare the entire rankings.
for priority in (past, recent):
    print(gain_auc_score(y[test], priority[test], t[test], **options))

paired = rank_average_treatment_effect(
    y[test], past[test], t[test], reference_uplift=recent[test],
    n_resamples=500, random_state=4127, **options,
)
print("Area difference and SE", paired.estimate, paired.standard_error)


# Estimate the uncertainty at each budget separately.
def gains_at_budget(rows, priority):
    q, gain = gain_curve(y[rows], priority[rows], t[rows], **evaluation(rows))
    return np.interp(budget, q, gain)


rng = np.random.default_rng(4127)
differences = []
for _ in range(500):
    half = rng.choice(test, size=len(test) // 2, replace=False)
    differences.append(gains_at_budget(half, past) - gains_at_budget(half, recent))
print("SE of gain differences", np.std(differences, axis=0, ddof=1))

# Reproduce the historical comparison separately, using both complete arms.
for label in ("Mens E-Mail", "No E-Mail"):
    amounts = spend[group == label]
    print(label, "buyers / assigned", (amounts > 0).sum(), "/", len(amounts))
    print("Mean spend, all and buyers only", amounts.mean(), amounts[amounts > 0].mean())
    print("Mean after dropping cents per customer", np.floor(amounts).mean())
    large = amounts[amounts > 200]
    print("Count and share of spending over $200", len(large), large.sum() / amounts.sum())

plt.show()
