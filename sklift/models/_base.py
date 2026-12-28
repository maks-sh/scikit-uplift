"""Shared scikit-learn tags for treatment-effect estimators."""

from sklearn.base import BaseEstimator


class _UpliftEstimator(BaseEstimator):
    """Fit requires an observed outcome, while predict returns a treatment contrast."""

    if hasattr(BaseEstimator, "__sklearn_tags__"):
        def __sklearn_tags__(self):
            tags = super().__sklearn_tags__()
            tags.target_tags.required = True
            return tags
    else:
        def _more_tags(self):
            return {"requires_y": True}
