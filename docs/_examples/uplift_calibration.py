import matplotlib.pyplot as plt
import numpy as np

from sklift.metrics import policy_calibration_table

rng = np.random.default_rng(42)
x = rng.uniform(-1, 1, 50_000)
predicted = 0.10 * x
treatment = rng.binomial(1, 0.5, size=x.size)
p_purchase = 0.30 + treatment * 0.15 * x
y = rng.binomial(1, p_purchase)

bands = policy_calibration_table(
    y, predicted[:, None], treatment,
    control=0, treatment_labels=[1], propensity={0: 0.5, 1: 0.5}, bins=5,
)

fig, ax = plt.subplots(figsize=(5, 5))
limits = (-15, 15)
ax.plot(limits, limits, "--", color="slategray")
ax.scatter(100 * bands["predicted_uplift"], 100 * bands["estimated_uplift"],
           color="#036c73", s=85, zorder=3)
ax.set(xlim=limits, ylim=limits, aspect="equal",
       xlabel="Mean predicted uplift (percentage points)",
       ylabel="IPS estimate of uplift (percentage points)")
ax.grid(color="#e1e7ea")
fig.tight_layout()
plt.show()
