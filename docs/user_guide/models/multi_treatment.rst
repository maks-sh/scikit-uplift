Multiple treatments and one control
===================================

.. meta::
    :description:
        Estimate how two emails change the chance of a visit compared with no email.
        Read the response probabilities and uplift columns of the S- and T-learners.

A shop tests two emails. Each customer receives one email or no email.
How much does each email change the chance of a visit?

Suppose a model gives these estimates for one customer.

.. list-table::
   :header-rows: 1

   * - Group
     - Chance of a visit
     - Uplift
   * - No email
     - 10%
     - Reference
   * - Email A
     - 18%
     - +8 percentage points
   * - Email B
     - 7%
     - −3 percentage points

**Subtract the same 10% twice.** For A, the estimated chance of a visit
rises from 10% to 18%. For B, it falls from 10% to 7%. We only observe
one outcome per customer. The other outcomes are unknown.

Two ways to fit the model
-------------------------

* :doc:`MultiTreatmentTLearner </api/models/MultiTreatmentTLearner>` fits a separate classifier
  for each group. Both comparisons share the same control classifier.
  Each group needs examples of both visits and non-visits.
* :doc:`MultiTreatmentSLearner </api/models/MultiTreatmentSLearner>` fits one classifier on
  all groups. It adds one flag per email. Both flags are zero for control.
  By default it also multiplies the features by each flag so a feature
  can have a different effect in each group. Use ``method="dummy"`` to
  add only the flags.

Use features measured before assignment. For a causal interpretation,
the example relies on random assignment and a positive chance of each
action for each customer.

Which column is which?
----------------------

Pass the control label explicitly. In the Hillstrom experiment,
``"No E-Mail"`` comes second alphabetically. It is always the first
column of ``predict_outcomes`` when used as the control.

.. code-block:: python

    import pandas as pd
    from sklearn.linear_model import LogisticRegression
    from sklift.models import MultiTreatmentTLearner

    model = MultiTreatmentTLearner(LogisticRegression(), control="No E-Mail")
    model.fit(X_train, visits_train, email_train)
    visits = pd.DataFrame(model.predict_outcomes(X_test), columns=model.outcome_labels_)
    uplift = pd.DataFrame(model.predict(X_test), columns=model.treatment_labels_)

``visits`` has a column for control followed by the two emails in sorted
order. ``uplift`` has just the two email columns in that same order.
Multiply uplift by 100 to read it in percentage points.

Explore the :doc:`Hillstrom experiment </tutorials/hillstrom-email-data-analysis>`
or :doc:`fit both learners on the same customers </tutorials/multi-treatment-uplift>`.
