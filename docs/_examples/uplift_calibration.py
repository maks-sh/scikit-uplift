import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import PercentFormatter

from sklift.viz import plot_policy_calibration

rng = np.random.default_rng(42)
x = rng.uniform(-1, 1, 50_000)
predicted = 0.10 * x
treatment = rng.binomial(1, 0.5, size=x.size)
p_purchase = 0.30 + treatment * 0.15 * x
y = rng.binomial(1, p_purchase)

ax = plot_policy_calibration(
    y, predicted[:, None], treatment,
    control=0, treatment_labels=[1], propensity={0: 0.5, 1: 0.5}, bins=5,
)

# Display changes in purchase probability in percentage points.
for axis in (ax.xaxis, ax.yaxis):
    axis.set_major_formatter(PercentFormatter(xmax=1, decimals=0, symbol=""))
ax.set(xlabel="Mean predicted uplift (percentage points)",
       ylabel="Estimated uplift (percentage points)")
ax.figure.tight_layout()
plt.show()
