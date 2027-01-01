"""Cross-fitted R-learning for each treatment against a shared control."""

import numpy as np
import pandas as pd
from sklearn import get_config
from sklearn.base import clone
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.utils.validation import has_fit_parameter

from ..utils._validation import _check_indices
from ._base import _UpliftEstimator
from ._effect import (
    _check_effect_estimator, _cross_fit_strata, _encode_treatment, _ordered_propensity,
    _predict_effect, _predict_outcome, _predict_propensity,
)
from .multi_treatment import (
    _check_prediction_data, _check_training_data, _fit_classifier, _set_feature_info,
    _uses_regression,
)


def _rows(X, indices):
    return X.iloc[indices] if isinstance(X, pd.DataFrame) else X[indices]


def _weight_parameter(estimator):
    """Find the fit keyword that delivers R-loss weights to the regressor."""
    routing = get_config().get("enable_metadata_routing", False)
    path = []
    while isinstance(estimator, Pipeline):
        name, final = estimator.steps[-1]
        if routing:
            # A transformer alone can consume weights. Follow the final step
            # at every nesting level to verify that the regressor gets them.
            if "sample_weight" in (getattr(estimator, "transform_input", None) or ()):
                raise TypeError("The effect pipeline must not transform sample_weight.")
            router = estimator.get_metadata_routing()
            if not hasattr(router, "route_params"):
                raise TypeError(
                    "Routing sample_weight through Pipeline requires scikit-learn >= 1.4."
                )
            routed = router.route_params(caller="fit", params={"sample_weight": object()})
            if "sample_weight" not in routed[name]["fit"]:
                raise TypeError("The final regressor must request sample_weight for fit.")
        else:
            path.append(name)
        estimator = final

    if routing:
        from sklearn.utils.metadata_routing import MetadataRouter, get_routing_for_object

        # A meta-estimator can route sample_weight exclusively to score.
        if isinstance(get_routing_for_object(estimator), MetadataRouter):
            raise TypeError(
                "Cannot verify sample_weight delivery through another metadata router. "
                "Use a direct regressor or a Pipeline ending in one."
            )

    if not has_fit_parameter(estimator, "sample_weight"):
        raise TypeError("The effect regressor's fit must accept sample_weight.")
    return "__".join([*path, "sample_weight"])


class RLearner(_UpliftEstimator):
    """Estimate each treatment's uplift by regressing residuals within a pair.

    For each treatment, pool its rows with the control rows. Predict the
    outcome from the features alone. Subtract this prediction from the
    outcome and the within-pair treatment probability from the treatment
    indicator. Each nuisance model predicts only on held-out folds.

    With outcome residual u and treatment residual v, fit an effect regressor
    to u / v with sample weights v squared. For squared error this minimizes
    the R-loss, the sum of squared differences between u and v times uplift.
    Only the fitted effect regressors are needed at prediction time.

    Args:
        outcome_estimator (estimator): A classifier with ``predict_proba`` for binary
            outcomes or a regressor with ``predict`` for numeric outcomes. A regressor
            uses ``predict`` even if it also implements ``predict_proba`` or the
            observed values are all zeros and ones.
            One clone is fitted per pair and fold.
        effect_estimator (regressor): Cloneable squared-error regressor with
            an explicit ``sample_weight`` parameter in ``fit``. For a scikit-learn
            Pipeline, the weights go to its final regressor. With metadata
            routing enabled, set ``set_fit_request(sample_weight=True)`` on
            the regressor and configure any transformers that accept weights.
            Use a final regressor that consumes the weights directly. Additional
            metadata routers cannot guarantee delivery to the training step.
            Do not transform the weights.
        control (number or str): Control label in ``treatment``. Defaults to ``0``.
        propensity_estimator (classifier, optional): Binary classifier with
            ``predict_proba`` to estimate assignment within each pair and fold.
            Leave unset when passing known probabilities to ``fit``.
        cv (int): Number of shuffled folds stratified by assignment and,
            for classifiers, by outcome too.
        random_state (int, optional): Seed for the folds. Set seeds on the
            base estimators separately.

    Attributes:
        treatment_labels_ (ndarray): Sorted active labels in prediction order.
        control_ (number or str): Control label used during fit.
        estimators_ (dict): Fitted effect regressors keyed by active label.
        n_features_in_ (int): Number of training features.
        feature_names_in_ (ndarray): Feature names if all training columns are strings.
    """

    def __init__(self, outcome_estimator, effect_estimator, *, control=0,
                 propensity_estimator=None, cv=2, random_state=None):
        self.outcome_estimator = outcome_estimator
        self.effect_estimator = effect_estimator
        self.control = control
        self.propensity_estimator = propensity_estimator
        self.cv = cv
        self.random_state = random_state

    def _fit_pair(self, X, y, treated, strata, known, weight_param, regression):
        folds = StratifiedKFold(self.cv, shuffle=True, random_state=self.random_state)
        outcome_residual = np.empty(len(y))
        p = np.empty((len(y), 2)) if known is None else known
        for train, valid in folds.split(X, strata):
            # Select rows separately: an outcome pipeline can scale its inputs in place.
            outcome = clone(self.outcome_estimator).fit(_rows(X, train), y[train])
            prediction = _predict_outcome(outcome, _rows(X, valid), regression)
            with np.errstate(over="ignore"):
                outcome_residual[valid] = y[valid] - prediction
            if known is None:
                assignment = _fit_classifier(
                    self.propensity_estimator, _rows(X, train), treated[train]
                )
                predicted = _predict_propensity(assignment, _rows(X, valid))
                p[valid] = _ordered_propensity(predicted, len(valid), [0, 1])

        # W - P(W=1 | X, pair). Use the opposite arm's probability directly
        # so a very small control probability survives rounding on treated rows.
        treatment_residual = np.where(treated, p[:, 0], -p[:, 1]) / p.sum(axis=1)
        with np.errstate(over='ignore', under='ignore', divide='ignore', invalid='ignore'):
            target = outcome_residual / treatment_residual
            weights = treatment_residual ** 2
        if not np.isfinite(target).all() or (weights == 0).any():
            raise ValueError("Non-finite R targets or zero weights. Check propensity values.")
        return clone(self.effect_estimator).fit(X, target, **{weight_param: weights})

    def fit(self, X, y, treatment, *, propensity=None):
        """Cross-fit residuals and fit one weighted regressor per treatment.

        Args:
            X (ndarray or DataFrame): Features observed before assignment.
            y (array-like): One outcome per row. A classifier needs at least
                ``cv`` examples of both 0 and 1 per group. A regressor needs
                finite numeric outcomes and at least ``cv`` rows per group.
            treatment (array-like): One assignment per row, all strings or all
                numbers. Pandas inputs must share the same index in the same order.
            propensity (dict or DataFrame, optional): Assignment probabilities
                for all groups, including control. Pass a dict for a common
                allocation or a DataFrame with one row per training sample.
                Probabilities must be positive and sum to one. Each pair is
                normalized separately, without clipping. Supply either this
                argument or ``propensity_estimator``.

        Returns:
            object: self.

        Raises:
            ValueError: If the data, folds, probabilities or residuals are invalid.
            TypeError: If an estimator does not support its role.
        """
        _check_indices(X, y, treatment, propensity)
        regression = _uses_regression(self.outcome_estimator)
        y, treatment, labels, control = _check_training_data(
            X, y, treatment, self.control, regression=regression)
        if (propensity is None) == (self.propensity_estimator is None):
            raise ValueError("Supply exactly one of propensity and propensity_estimator.")
        _check_effect_estimator(self.effect_estimator)
        weight_param = _weight_parameter(self.effect_estimator)

        groups, codes = _encode_treatment(treatment, control, labels)
        if not isinstance(self.cv, (int, np.integer)) or self.cv < 2:
            raise ValueError("cv must be an integer of at least 2.")
        strata = _cross_fit_strata(y, codes, len(groups), self.cv, regression)
        known = None
        if propensity is not None:
            known = _ordered_propensity(propensity, len(y), groups)

        estimators = {}
        for j, label in enumerate(labels, start=1):
            pair = (codes == 0) | (codes == j)
            treated = (codes[pair] == j).astype(int)
            pair_p = None if known is None else known[np.ix_(pair, [0, j])]
            estimators[label] = self._fit_pair(
                X[pair], y[pair], treated, strata[pair], pair_p, weight_param, regression
            )

        self.estimators_ = estimators
        self.treatment_labels_ = labels
        self.control_ = control
        _set_feature_info(self, X)
        return self

    def predict(self, X):
        """Predict effects relative to control using only the new features.

        Args:
            X (ndarray or DataFrame): Features in training order.

        Returns:
            ndarray: Effects of shape (n_samples, n_active_treatments) in
            ``treatment_labels_`` order. With one active treatment the shape is
            (n_samples, 1). Effects are in outcome units and can fall outside [-1, 1].

        Raises:
            ValueError: If the features or effect predictions are invalid.
        """
        _check_prediction_data(self, X)
        return np.column_stack([
            _predict_effect(self.estimators_[label], X) for label in self.treatment_labels_
        ])
