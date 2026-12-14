"""Synthetic randomized holdout; the score rule is fixed before observing y."""
import matplotlib.pyplot as plt
import numpy as np

from sklift.metrics import uplift_calibration_by_percentile

rng = np.random.default_rng(42)
x = rng.uniform(-1, 1, 6000)
treatment = rng.binomial(1, .5, len(x))
true_effect = .15 * x
# Coarse model scores understate the effects and contain ties.
uplift = np.round(.6 * true_effect, 2)
y_true = rng.binomial(1, .3 + treatment * true_effect)

table = uplift_calibration_by_percentile(y_true, uplift, treatment, bins=5)
print(table.round(4).to_string())

# Convert probability differences to percentage points for the plot.
valid = table.dropna(subset=['observed_uplift'])
ax = (100 * valid[['predicted_uplift', 'observed_uplift']]).plot(
    marker='o', figsize=(6, 3.5),
)
ax.axhline(0, color='grey', linewidth=.7)
ax.set(xlabel='Rank band (1 = highest scores)',
       ylabel='Uplift (percentage points)')
ax.set_xticks(table.index)
ax.legend(['Mean predicted uplift', 'Observed uplift'])
plt.tight_layout()
plt.show()
