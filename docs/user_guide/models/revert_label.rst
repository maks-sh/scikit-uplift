.. _ClassTransformation:

********************
Class Transformation
********************

.. meta::
    :description:
        See how class transformation flips binary outcomes in the control group and turns a
        classifier's output into an uplift estimate in a randomized 50/50 experiment.

Suppose a shop runs a randomized experiment. Each customer has a 50% chance of receiving an email.
Can we estimate how much the email changes the chance of a visit? Class transformation
uses one classifier trained on both groups.

Training on flipped labels
===========================

Let :math:`W_i=1` if the shop sends the email and :math:`W_i=0` otherwise.
The outcome :math:`Y_i` is 1 for a visit and 0 for no visit.
Keep the outcome for customers who received the email and flip it for controls.

.. math::
    Z_i = \begin{cases}
        Y_i, & W_i=1, \\
        1-Y_i, & W_i=0.
    \end{cases}

Fit a classifier to predict :math:`Z_i` from features recorded before assignment.
A visit after an email and no visit in the control group both count as positive examples.

=========  =========  =========
Email (W)  Visit (Y)  Label (Z)
=========  =========  =========
1          1          1
1          0          0
0          1          0
0          0          1
=========  =========  =========

Predicting uplift
=================

For new customers with features :math:`x`, the classifier estimates the probability
:math:`q(x)` of a positive label. Let :math:`p_1(x)` and :math:`p_0(x)` be the visit
probabilities with and without the email. With 50/50 random assignment, the two groups
have equal weight.

.. math::
    q(x) = P(Z=1 \mid X=x) = \tfrac12 p_1(x) + \tfrac12 (1-p_0(x)).

Rearranging gives the change in visit probability.

.. math::
    \mathrm{uplift}(x) = p_1(x)-p_0(x) = 2q(x)-1.

For example, :math:`q(x)=0.53` means the email increases the estimated visit rate
by **6 percentage points**. :doc:`ClassTransformation </api/models/ClassTransformation>`
performs this conversion in ``predict``.

All 200 customers have the same features. Of the 100 who received an email,
26 visited (26%). Of the 100 controls, 20 visited (20%).

.. code-block:: python

    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklift.models import ClassTransformation

    X_train = np.zeros((200, 1))
    treatment_train = [1] * 100 + [0] * 100
    y_train = [1] * 26 + [0] * 74 + [1] * 20 + [0] * 80

    model = ClassTransformation(LogisticRegression())
    model.fit(X_train, y_train, treatment_train)
    uplift = model.predict([[0]])  # ≈ 0.06

To inspect the fitted classifier in scikit-uplift 0.9 or later, use
``model.estimator_``. For example, ``model.estimator_.classes_`` lists the
transformed labels. Each call to ``fit`` trains a copy of ``model.estimator``.

The observed group sizes can differ by chance. If the assignment probabilities
are unequal, the formula can even rank customers incorrectly. In that case,
consider the :doc:`transformed outcome method <transformed_outcome>`.

References
==========

1️⃣ Maciej Jaskowski and Szymon Jaroszewicz. Uplift modeling for clinical trial data. ICML Workshop on Clinical Data Analysis, 2012.

.. _examples-using-sklift-models-classtransformation:

Examples
========

:doc:`Explain an individual uplift prediction with SHAP </tutorials/uplift-model-shap-values>`.

**Compare uplift models on X5 RetailHero**

Train a class transformation model and compare it with other uplift approaches
in a retail SMS campaign.

:doc:`Read in English </tutorials/retailhero-uplift-models>` ·
:doc:`Read in Russian </tutorials/retailhero-uplift-models-ru>`.

**RetailHero: 2nd-place solution**

External notebook by `Kirill Liksakov <https://github.com/kirrlix1994>`_ (English).

`View notebook <https://nbviewer.jupyter.org/github/kirrlix1994/Retail_hero/blob/master/Retail_hero_contest_2nd_place_solution.ipynb>`__ ·
`Source on GitHub <https://github.com/kirrlix1994/Retail_hero>`__.
