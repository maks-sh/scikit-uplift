*********************************
X-learner for multiple treatments
*********************************

.. meta::
    :description:
        Learn how the X-learner estimates uplift from two groups, combines
        the estimates and compares several treatments with one control.

A shop sends email A to a quarter of its customers, email B to another
quarter and no email to the remaining half (control C). How can the
shop use the larger control group to learn which email to send?

The **X-learner** estimates the effect of A twice, once from customers
who received A and once from customers who received no email. It then
combines the estimates. It repeats the same steps for B, using the same
control customers.

Where do the two estimates come from?
=====================================

Start as in a :doc:`T-learner <two_models>`. Fit one classifier per group
to predict the chance of a visit. Each customer gives us one observed
outcome, either a visit (1) or no visit (0). To compare A with C, use
the classifier from the **other group** to fill in the missing outcome.

* A customer received A and visited. The control model gives them a
  0.2 chance of visiting without an email. The training target on this
  row is **1 − 0.2 = 0.8**.
* A customer received no email and visited. The model for A gives them
  a 0.6 chance of visiting with A. The target is **0.6 − 1 = −0.4**.

Both differences measure the change from no email to A. A single target
is noisy. Fit a regressor in each group to learn the average difference
for customers with similar features.

.. figure:: ../../_static/images/user_guide/x_learner.svg
    :name: x-learner-imputation
    :align: center
    :width: 520px
    :alt: The model trained on A predicts visits for controls and the control model predicts visits for A recipients. Each group trains its own uplift regressor.

For B, reuse the control classifier and make new targets. If the model
for B predicts 0.4 for the same control customer, their target for B is
**0.4 − 1 = −0.6**. With two emails we fit three visit classifiers and
four uplift regressors. Each pair of regressors uses only the rows
for that email and control.

How much weight does each estimate get?
=======================================

For a new customer, both regressors predict the effect of A. The one
trained on **control rows** gets the probability of A within the pair,
0.25 / (0.25 + 0.50) = **⅓**. The one trained on **A rows** gets the
remaining **⅔**. We leave B out of this calculation.

Why does the smaller group get more weight here? The targets on A rows
use predictions from the control classifier. With more customers to
learn from, that classifier may estimate the missing outcomes more
accurately. This can help when group sizes differ and uplift follows
a simpler pattern than the visit probabilities.

Suppose the two regressors predict increases of 3 and 9 percentage
points on the same customer. The combined estimate for A is
**⅓ × 3 + ⅔ × 9 = 7 percentage points**. Compute the estimate for B
in the same way. If it is negative, a rule that chooses the largest
positive uplift will send A.

Which probabilities should I supply?
=====================================

Use the assignment probabilities from the experiment. Give
:doc:`XLearner </api/models/XLearner>`
the full allocation, including control. It calculates the weights for
each pair. For a common allocation, pass a dictionary to ``fit``.

The default control label is ``0``. With one active treatment, ``predict(X)``
returns a matrix of shape ``(n_samples, 1)``. Use ``model.predict(X)[:, 0]``
for a one-dimensional array.

.. code-block:: python

    from sklearn.linear_model import LinearRegression, LogisticRegression
    from sklift.models import XLearner

    model = XLearner(
        LogisticRegression(), LinearRegression(), control="C"
    )
    model.fit(X_train, y_train, treatment_train,
              propensity={"A": 0.25, "B": 0.25, "C": 0.50})
    uplift = model.predict(X_test)  # Columns follow model.treatment_labels_

If probabilities vary by customer, leave them out of ``fit`` and call
``model.predict(X_test, propensity=p_test)``. Use a DataFrame with one
column per group and one row per **test customer**, in the same order
as the features. If ``X_test`` is a DataFrame, ``p_test`` must also have
the same index. If the probabilities are unknown, set
``propensity_estimator`` to a classifier with ``predict_proba``. It learns
the assignment from the training features and predicts it for new rows.

For :doc:`cross-validation <../metrics/validation>` with
``make_policy_scorer``, pass a common allocation to ``fit`` or use a
propensity classifier. The scorer calls ``predict(X)`` and uses its own
assignment probabilities to evaluate the choices. If you supply external
probabilities per customer, split the data manually. On each fold, call
``model.predict(X_valid, propensity=p_valid)`` with the probabilities for
that fold's validation rows. For pandas inputs, preserve the same index
and row order in ``X_valid`` and ``p_valid``.

Use features measured before assignment. Each training group needs
both visitors and non-visitors. A causal interpretation requires that
assignment be random given those features and that each action be
possible for every customer. A model for assignment cannot account
for unmeasured factors that affect both assignment and visits.

The :doc:`Hillstrom tutorial </tutorials/x-learner-hillstrom>`
compares the X-learner, T-learner and :doc:`DR-learner <dr_learner>`
on the same test customers. The X-learner returns uplift. For doubly
robust :doc:`policy evaluation <../metrics/policy>`, the tutorial uses
separate visit probabilities from the T-learner.

References
==========

Künzel, S. R., Sekhon, J. S., Bickel, P. J. and Yu, B. (2019).
`Meta-learners for estimating heterogeneous treatment effects using machine learning <https://arxiv.org/abs/1706.03461>`_.
We apply Algorithm 3 separately to each treatment and the shared control.
