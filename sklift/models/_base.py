"""Shared scikit-learn support for treatment-effect estimators."""

from sklearn import get_config
from sklearn.base import BaseEstimator


class _UpliftEstimator(BaseEstimator):
    """Fit requires an observed outcome, while predict returns a treatment contrast."""

    def _allows_nan(self):
        return False

    if hasattr(BaseEstimator, "__sklearn_tags__"):
        def __sklearn_tags__(self):
            tags = super().__sklearn_tags__()
            tags.target_tags.required = True
            tags.input_tags.allow_nan = self._allows_nan()
            return tags
    else:
        def _more_tags(self):
            return {"requires_y": True, "allow_nan": self._allows_nan()}


def _declares_allow_nan(estimator):
    # Only trust the template's own declaration, including for pipelines.
    try:
        if hasattr(_UpliftEstimator, '__sklearn_tags__'):
            from sklearn.utils import get_tags
            return get_tags(estimator).input_tags.allow_nan is True
        return estimator._get_tags().get('allow_nan') is True
    except (AttributeError, TypeError):
        return False


def _routed_weight_names(estimator, *, include_self_aliases=False):
    """Return training weight names for a metadata router, or None for plain fit."""
    if not get_config().get("enable_metadata_routing"):
        return None

    from sklearn.utils.metadata_routing import MetadataRouter, get_routing_for_object

    try:
        router = get_routing_for_object(estimator)
    except NotImplementedError:
        return None
    # A direct fit call does not translate aliases. Only routers do.
    if not isinstance(router, MetadataRouter):
        return None

    def weight_names(node, method):
        if not isinstance(node, MetadataRouter):
            request = node.fit.requests.get("sample_weight")
            if request is True:
                yield "sample_weight"
            elif isinstance(request, str):
                yield request
            return
        for name, child in node:
            # At the top level fit receives its own arguments without translation.
            if node is router and name == "$self_request" and not include_self_aliases:
                if "sample_weight" in child.router.fit.requests:
                    yield "sample_weight"
                continue
            for step in child.mapping:
                if step.caller == method and step.callee in ("fit", "fit_transform"):
                    yield from weight_names(child.router, step.callee)

    return set(weight_names(router, "fit"))
