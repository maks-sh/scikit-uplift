"""Synthetic datasets for uplift models."""
from numbers import Integral, Real

import numpy as np
from sklearn.utils import check_random_state


def make_uplift_classification(n_samples=1000, n_features=2, *, baseline=0.3,
                               effect_range=(-0.1, 0.3), treatment_probability=0.5,
                               random_state=None, return_cate=False):
    """Generate a randomized experiment with a binary outcome and known uplift.

    Each row represents a customer. Treatment is assigned at random, independently
    of the customer's features. The outcome is drawn using the response
    probability for the assigned group.

    Args:
        n_samples (int): Number of observations. Must be positive. Default is 1000.
        n_features (int): Number of features. Must be positive. Features are
            independent uniform draws in [0, 1). Only the first affects uplift;
            the others are unrelated to the outcome. Default is 2.
        baseline (float): Probability of a positive outcome without treatment,
            between 0 and 1. Default is 0.3.
        effect_range (tuple of float): Lower and upper bounds on the change in
            response probability caused by treatment. Default is (-0.1, 0.3):
            a decrease of up to 10 percentage points or an increase of up to 30.
            With baseline=0.3, treated response probabilities range from 0.2 to
            0.6. Negative, zero and constant effects are allowed. Both endpoints
            added to baseline must lie in [0, 1]; invalid effects are not clipped.
        treatment_probability (float): Probability of assigning treatment to
            each row, strictly between 0 and 1. This is the assignment
            probability, not the response probability. Default is 0.5.
        random_state (int, numpy.random.RandomState or None): Controls features,
            assignment and outcomes. An integer produces repeatable results
            without changing NumPy's global random state. A RandomState instance
            is consumed; None uses NumPy's global random state. Default is None.
        return_cate (bool): If True, append the known conditional average
            treatment effect to the returned tuple. Default is False.

    Returns:
        tuple: (X, y, treatment), or (X, y, treatment, cate) if return_cate=True.
        X is a float array of shape (n_samples, n_features). y and treatment
        are integer arrays of shape (n_samples,) containing 0 or 1; treatment=1
        denotes the treated group. cate is a float array of shape (n_samples,)
        giving the difference in response probabilities for each row's features.
        It is neither a model prediction nor an observed individual effect.

    Raises:
        ValueError: If a size is not a positive integer, probabilities or effect
            bounds are invalid, return_cate is not boolean, or random_state
            cannot be used by scikit-learn's check_random_state.

    Notes:
        For effect_range=(low, high), the data-generating model is::

            cate = low + (high - low) * X[:, 0]
            P(y=1 | X, treatment=0) = baseline
            P(y=1 | X, treatment=1) = baseline + cate

        Control response probability is constant; uplift is linear in the first
        feature. Only the assigned outcome is sampled, not both potential
        outcomes. Finite samples need not contain both treatment arms or both
        outcome classes. Observed response-rate differences fluctuate around the
        specified effects. Ranking by CATE does not guarantee a perfect empirical
        Qini curve. Add noise to a prediction separately to study ranking errors.

    Examples:
        Generate training data and fit a two-model estimator::

            from sklearn.linear_model import LogisticRegression
            from sklift.datasets import make_uplift_classification
            from sklift.models import TwoModels

            X, y, treatment = make_uplift_classification(random_state=42)
            model = TwoModels(LogisticRegression(), LogisticRegression())
            model.fit(X, y, treatment)

        Request the true effect for an independent evaluation sample::

            X_test, y_test, t_test, cate = make_uplift_classification(
                random_state=43, return_cate=True)
            prediction = model.predict(X_test)
    """
    for name, value in (("n_samples", n_samples), ("n_features", n_features)):
        if isinstance(value, (bool, np.bool_)) or not isinstance(value, Integral) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    endpoints = np.asarray(effect_range, dtype=object)
    if endpoints.shape != (2,):
        raise ValueError("effect_range must contain two numbers")

    def finite_float(name, value):
        message = f"{name} must contain finite real numbers"
        if isinstance(value, (bool, np.bool_)) or not isinstance(value, Real):
            raise ValueError(message)
        try:
            value = float(value)
        except OverflowError as exc:
            raise ValueError(message) from exc
        if not np.isfinite(value):
            raise ValueError(message)
        return value

    baseline = finite_float("baseline", baseline)
    low, high = (finite_float("effect_range", v) for v in endpoints)
    treatment_probability = finite_float("treatment_probability", treatment_probability)
    if not (0 <= baseline <= 1 and low <= high and
            0 <= baseline + low and baseline + high <= 1):
        raise ValueError("baseline and baseline + effect_range must stay in [0, 1]")
    if not 0 < treatment_probability < 1:
        raise ValueError("treatment_probability must be in (0, 1)")
    if not isinstance(return_cate, (bool, np.bool_)):
        raise ValueError("return_cate must be boolean")
    rng = check_random_state(random_state)
    X = rng.uniform(size=(n_samples, n_features))
    cate = low + (high - low) * X[:, 0]
    treatment = rng.binomial(1, treatment_probability, n_samples)
    y = rng.binomial(1, baseline + treatment * cate)
    return (X, y, treatment, cate) if return_cate else (X, y, treatment)
