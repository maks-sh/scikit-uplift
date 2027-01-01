import warnings
from copy import deepcopy

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, clone
from sklearn.utils.multiclass import type_of_target
from sklearn.utils.validation import check_consistent_length, check_is_fitted

from ..metrics.metrics import _finite_score
from ..utils import check_is_binary
from ..utils._validation import _check_indices, _numeric, _same_index
from ._base import _UpliftEstimator, _declares_allow_nan, _routed_weight_names


def _stringify_integer_columns(X):
    """Normalize integer labels before adding named features for an estimator."""
    if not isinstance(X, pd.DataFrame):
        return X
    if pd.api.types.infer_dtype(np.asarray(X.columns), skipna=False) == 'integer':
        X = X.copy(deep=False)
        X.columns = X.columns.map(str)
    return X


class SoloModel(BaseEstimator):
    """aka Treatment Dummy approach, or Single model approach, or S-Learner.

    .. deprecated:: 0.8.0
        SoloModel will be removed in 1.0.0. See :ref:`Migrating to SLearner <migrate-to-slearner>`.

    Fit solo model on whole dataset with 'treatment' as an additional feature.

    Each object from the test sample is scored twice:
    with the communication flag equal to 1 and equal to 0.
    Subtracting the probabilities for each observation, we get the uplift.

    Return delta of predictions for each example.

    Read more in the :ref:`User Guide <SoloModel>`.

    Args:
        estimator (estimator object implementing 'fit'): The object to use to fit the data.
        method (string, ’dummy’ or ’treatment_interaction’, default='dummy'):
            Specifies the approach:

            * ``'dummy'``:
                Single model;
            * ``'treatment_interaction'``:
                Single model including treatment interactions.

    Attributes:
        trmnt_preds_ (array-like, shape (n_samples, )):
            Estimator predictions on samples when treatment.
        ctrl_preds_ (array-like, shape (n_samples, )):
            Estimator predictions on samples when control.

    For new code with control 0 and treatment 1, use :class:`~sklift.models.SLearner`::

        from catboost import CatBoostClassifier
        from sklift.models import SLearner

        model = SLearner(CatBoostClassifier(silent=True, random_state=42))
        model.fit(X_train, y_train, treat_train)
        uplift = model.predict(X_val)[:, 0]

    References:
        Lo, Victor. (2002). The True Lift Model - A Novel Data Mining Approach to Response Modeling
        in Database Marketing. SIGKDD Explorations. 4. 78-86.

    See Also:

        **Other approaches:**

        * :class:`.ClassTransformation`: Class Variable Transformation approach.
        * :class:`.ClassTransformationReg`: Transformed Outcome approach.
        * :class:`~sklift.models.TLearner`: One model per group.

        **Other:**

        * :func:`.plot_uplift_preds`: Plot histograms of treatment, control and uplift predictions.
    """

    def __init__(self, estimator, method='dummy'):
        self.estimator = estimator
        self.method = method
        self.trmnt_preds_ = None
        self.ctrl_preds_ = None
        self._type_of_target = None

        all_methods = ['dummy', 'treatment_interaction']
        if method not in all_methods:
            raise ValueError("SoloModel approach supports only methods in %s, got"
                             " %s." % (all_methods, method))

    def fit(self, X, y, treatment, estimator_fit_params=None):
        """Fit the model according to the given training data.

        For each test example calculate predictions on new set twice:
        by the first and second models.
        After that calculate uplift as a delta between these predictions.

        Return delta of predictions for each example.

        Keep ``X``, ``y`` and ``treatment`` in the same row order. Any pandas
        Series or DataFrames among them must have matching row indexes.
        Lists and NumPy arrays are matched by position.

        Args:
            X (array-like, shape (n_samples, n_features)):
                Training vector, where n_samples is the number of samples
                and n_features is the number of features.
            y (array-like, shape (n_samples,)): Binary target vector relative to X.
            treatment (array-like, shape (n_samples,)): Binary treatment vector relative to X.
            estimator_fit_params (dict, optional): Parameters to pass
                to the fit method of the estimator.

        Returns:
            object: self

        Raises:
            ValueError: If pandas inputs have different row labels or a different row order.
        """

        if not getattr(self, "_deprecation_warned", False):
            warnings.warn(
                "SoloModel is deprecated as of 0.8.0 and will be removed in 1.0.0. "
                "Use SLearner instead. For one treatment, use model.predict(X)[:, 0] "
                "to get a 1D array.",
                FutureWarning,
                stacklevel=2,
            )
            self._deprecation_warned = True
        check_consistent_length(X, y, treatment)
        check_is_binary(treatment)
        treatment_values = np.unique(treatment)

        if len(treatment_values) != 2:
            raise ValueError(
                "Expected only two unique values in treatment vector, got %s"
                % len(treatment_values)
            )

        # The treatment column is added to a DataFrame by index, not by position.
        if (isinstance(X, pd.DataFrame) and isinstance(treatment, pd.Series)
                and not _same_index(X.index, treatment.index)):
            raise ValueError("X and treatment must have the same pandas index in the same order.")
        _check_indices(X, y, treatment)

        X = _stringify_integer_columns(X)
        if self.method == 'dummy':
            if isinstance(X, np.ndarray):
                X_mod = np.column_stack((X, treatment))
            elif isinstance(X, pd.DataFrame):
                X_mod = X.assign(treatment=treatment)
            else:
                raise TypeError(
                    "Expected numpy.ndarray or pandas.DataFrame in training vector X, got %s"
                    % type(X)
                )

        if self.method == 'treatment_interaction':
            if isinstance(X, np.ndarray):
                X_mod = np.column_stack((
                    X, np.multiply(X, np.array(treatment).reshape(-1, 1)), treatment
                ))
            elif isinstance(X, pd.DataFrame):
                X_mod = pd.concat([
                    X,
                    X.apply(lambda x: x * treatment)
                    .rename(columns=lambda x: str(x) + '_treatment_interaction')
                ], axis=1).assign(treatment=treatment)
            else:
                raise TypeError(
                    "Expected numpy.ndarray or pandas.DataFrame in training vector X, got %s"
                    % type(X)
                )

        self._type_of_target = type_of_target(y)

        if estimator_fit_params is None:
            estimator_fit_params = {}
        self.estimator.fit(X_mod, y, **estimator_fit_params)
        return self

    def predict(self, X):
        """Perform uplift on samples in X.

        Args:
            X (array-like, shape (n_samples, n_features)):
                Training vector, where n_samples is the number of samples
                and n_features is the number of features.

        Returns:
            array (shape (n_samples,)): uplift
        """

        X = _stringify_integer_columns(X)
        if self.method == 'dummy':
            if isinstance(X, np.ndarray):
                X_mod_trmnt = np.column_stack((X, np.ones(X.shape[0])))
                X_mod_ctrl = np.column_stack((X, np.zeros(X.shape[0])))
            elif isinstance(X, pd.DataFrame):
                X_mod_trmnt = X.assign(treatment=np.ones(X.shape[0]))
                X_mod_ctrl = X.assign(treatment=np.zeros(X.shape[0]))
            else:
                raise TypeError(
                    "Expected numpy.ndarray or pandas.DataFrame in training vector X, got %s"
                    % type(X)
                )

        if self.method == 'treatment_interaction':
            if isinstance(X, np.ndarray):
                X_mod_trmnt = np.column_stack((
                    X, np.multiply(X, np.ones((X.shape[0], 1))), np.ones(X.shape[0])
                ))
                X_mod_ctrl = np.column_stack((
                    X, np.multiply(X, np.zeros((X.shape[0], 1))), np.zeros(X.shape[0])
                ))
            elif isinstance(X, pd.DataFrame):
                X_mod_trmnt = pd.concat([
                    X,
                    X.apply(lambda x: x * np.ones(X.shape[0]))
                    .rename(columns=lambda x: str(x) + '_treatment_interaction')
                ], axis=1).assign(treatment=np.ones(X.shape[0]))
                X_mod_ctrl = pd.concat([
                    X,
                    X.apply(lambda x: x * np.zeros(X.shape[0]))
                    .rename(columns=lambda x: str(x) + '_treatment_interaction')
                ], axis=1).assign(treatment=np.zeros(X.shape[0]))
            else:
                raise TypeError(
                    "Expected numpy.ndarray or pandas.DataFrame in training vector X, got %s"
                    % type(X)
                )

        if self._type_of_target == 'binary':
            self.trmnt_preds_ = self.estimator.predict_proba(X_mod_trmnt)[:, 1]
            self.ctrl_preds_ = self.estimator.predict_proba(X_mod_ctrl)[:, 1]
        else:
            self.trmnt_preds_ = self.estimator.predict(X_mod_trmnt)
            self.ctrl_preds_ = self.estimator.predict(X_mod_ctrl)

        uplift = self.trmnt_preds_ - self.ctrl_preds_
        return uplift


def _restore_transformation_state(state):
    """Recover fitted models stored in constructor parameters before cloning."""
    if state.get("is_fitted_") and "estimator_" not in state:
        state = state.copy()
        for name in ("estimator", "propensity_estimator"):
            if name in state:
                state[name + "_"] = state[name]
                state[name] = clone(state[name], safe=False)
    return state


class _Transformation(_UpliftEstimator):
    """Expose the input schema even when the fitted predictor ignores it."""

    def __sklearn_is_fitted__(self):
        return hasattr(self, "is_fitted_")

    def _allows_nan(self):
        return _declares_allow_nan(self.estimator)

    def _check_weight_indices(self, X, y, treatment, params):
        if params is None:
            return
        indexed = {key for key, value in dict(**params).items()
                   if isinstance(value, (pd.Series, pd.DataFrame))}
        if not indexed:
            return
        # With routing, even the literal "sample_weight" can name validation weights.
        names = _routed_weight_names(self.estimator)
        if names is None:
            names = {key for key in indexed if key.split("__")[-1] == "sample_weight"}
        for key in names & indexed:
            _check_indices(X, y, treatment, params[key])

    def _record_features(self, X):
        self.__dict__.pop("feature_names_in_", None)
        self.__dict__.pop("n_features_in_", None)
        # A list of token sequences can have a different width on every row.
        # Only use a matrix shape declared by the input itself.
        shape = getattr(X, "shape", None)
        if shape is not None and len(shape) == 2:
            self.n_features_in_ = shape[1]
        if isinstance(X, pd.DataFrame) and all(isinstance(c, str) for c in X.columns):
            self.feature_names_in_ = X.columns.to_numpy(dtype=object, copy=True)

    def _check_features(self, X):
        shape = getattr(X, "shape", None)
        if (shape is not None and len(shape) == 2 and hasattr(self, "n_features_in_")
                and shape[1] != self.n_features_in_):
            raise ValueError(f"Expected {self.n_features_in_} features.")
        if (isinstance(X, pd.DataFrame) and hasattr(self, "feature_names_in_")
                and not X.columns.equals(pd.Index(self.feature_names_in_))):
            raise ValueError("X must have the same columns in the same order as during fit.")


class ClassTransformation(_Transformation):
    """aka Class Variable Transformation or Revert Label approach.

    Encode the outcome ``Y`` and treatment flag ``W`` as 0 or 1. The classifier
    learns ``Z = (Y == W)``, keeping treated outcomes and flipping control outcomes.
    Under random assignment with a 50% chance of treatment for each customer,
    ``predict`` estimates uplift as ``2 * P(Z = 1 | X) - 1``.

    Read more in the :ref:`User Guide <ClassTransformation>`.

    Each fit copies ``estimator``.
    Estimators with ``get_params`` must support ``sklearn.base.clone``.
    Store constructor parameters unchanged and process them in ``fit``.
    Objects without a cloning interface must support ``copy.deepcopy``.
    These requirements also apply when loading models saved by 0.8.0.

    For inputs with a two-dimensional ``shape``, ``n_features_in_`` records the feature count.
    For DataFrames with string column names, ``feature_names_in_`` records their order.

    Args:
        estimator (classifier): A classifier with ``fit`` and ``predict_proba``.
            After fitting, ``classes_`` must list the transformed labels in
            probability-column order. A single label (0 or 1) is allowed.
            Custom classifiers must expose these labels even for two columns.
            After upgrading, test ``predict`` on saved models before deployment.
            A model can load successfully but fail to predict if its fitted
            classifier lacks ``classes_``.

    Attributes:
        estimator_: Fitted copy of the classifier. The supplied estimator remains unchanged.

    Example::

        from sklearn.linear_model import LogisticRegression
        from sklift.datasets import make_uplift_classification
        from sklift.models import ClassTransformation

        X_train, y_train, treatment_train = make_uplift_classification(random_state=42)
        X_test, _, _ = make_uplift_classification(n_samples=200, random_state=43)

        model = ClassTransformation(LogisticRegression())
        model.fit(X_train, y_train, treatment_train)
        uplift = model.predict(X_test)
        print(uplift.shape)  # (200,)

    References:
        Maciej Jaskowski and Szymon Jaroszewicz. Uplift modeling for clinical trial data.
        ICML Workshop on Clinical Data Analysis, 2012.

    See Also:

        **Other approaches:**

        * :class:`.ClassTransformationReg`: Transformed Outcome approach.
        * :class:`~sklift.models.SLearner`: One model with treatment indicators.
        * :class:`~sklift.models.TLearner`: One model per group.
    """

    def __init__(self, estimator):
        self.estimator = estimator

    def __setstate__(self, state):
        super().__setstate__(_restore_transformation_state(state))

    def fit(self, X, y, treatment, estimator_fit_params=None):
        """Fit the model according to the given training data.

        Keep ``X``, ``y`` and ``treatment`` in the same row order. Any pandas
        Series or DataFrames among them must have matching row indexes.
        Lists and NumPy arrays are matched by position.

        Args:
            X (array-like, shape (n_samples, n_features)):
                Training vector, where n_samples is the number of samples
                and n_features is the number of features.
            y (array-like, shape (n_samples,)): Target vector relative to X.
            treatment (array-like, shape (n_samples,)): Binary treatment vector relative to X.
            estimator_fit_params (dict, optional): Parameters passed to the estimator's
                fit method. Pandas training weights (``sample_weight``, including pipeline
                parameters and routed aliases) must match the index and order of indexed
                training rows. Use a NumPy array for positional weights.

        Returns:
            object: self

        Raises:
            ValueError: If pandas row labels or order differ, or the outcome
                and treatment are not one-dimensional vectors encoded as 0 and 1.
        """

        check_consistent_length(X, y, treatment)
        self._check_weight_indices(X, y, treatment, estimator_fit_params)
        _check_indices(X, y, treatment)
        # Comparing a column with a vector would create a square label matrix.
        if np.ndim(y) != 1 or np.ndim(treatment) != 1:
            raise ValueError("y and treatment must be one-dimensional.")
        for name, vector in (("y", y), ("treatment", treatment)):
            values = np.asarray(vector, dtype=object)
            if (np.ma.is_masked(vector) or pd.isna(values).any()
                    or not np.isin(values, [0, 1]).all()):
                raise ValueError(f"Encode {name} as 0 and 1 without missing values.")
        check_is_binary(treatment)
        self._type_of_target = type_of_target(y)

        if self._type_of_target != 'binary':
            raise ValueError("This approach is only suitable for binary classification problem")

        y_mod = (np.array(y) == np.array(treatment)).astype(int)

        if estimator_fit_params is None:
            estimator_fit_params = {}
        self.__dict__.pop("is_fitted_", None)
        self.__dict__.pop("estimator_", None)
        # safe=False also copies estimators without the sklearn parameter API.
        estimator = clone(self.estimator, safe=False)
        estimator.fit(deepcopy(X), y_mod, **estimator_fit_params)
        self.estimator_ = estimator
        self._record_features(X)
        self.is_fitted_ = True
        return self

    def predict(self, X):
        """Perform uplift on samples in X.

        Args:
            X (array-like, shape (n_samples, n_features)):
                Training vector, where n_samples is the number of samples
                and n_features is the number of features.

        Returns:
            array (shape (n_samples,)): uplift

        Raises:
            ValueError: If the classifier returns invalid probabilities, classes or row labels.
        """
        check_is_fitted(self, "is_fitted_")
        self._check_features(X)
        probabilities = self.estimator_.predict_proba(deepcopy(X))
        _check_indices(X, probabilities)
        classes = getattr(self.estimator_, "classes_", None)
        if np.ma.is_masked(classes):
            raise ValueError("The classifier's classes_ must not contain masked labels.")
        classes = np.asarray(classes)
        if (classes.shape not in ((1,), (2,)) or pd.isna(classes).any()
                or not np.isin(classes.astype(object), [0, 1]).all()
                or np.unique(classes).size != classes.size):
            raise ValueError(
                "The classifier must expose distinct transformed labels 0 or 1 in classes_."
            )
        raw = np.asarray(probabilities)
        # Some classifiers support empty batches. Still check the input row count below.
        if raw.shape == (0, classes.size) and raw.dtype.kind in "iuf":
            values = raw.astype(float, copy=False)
        else:
            values = _numeric(probabilities, "predict_proba", 2)
        check_consistent_length(X, values)
        if values.shape[1] != classes.size:
            raise ValueError("predict_proba must return one column per class.")
        tolerance = (
            np.finfo(np.float16).eps / 2 if raw.dtype.type is np.float16
            else 2 * np.finfo(np.float32).eps
        )
        if (np.any((values < 0) | (values > 1))
                or not np.allclose(values.sum(axis=1), 1, rtol=tolerance, atol=0)):
            raise ValueError("Class probabilities must be in [0, 1] and sum to one.")

        # Even when both arms occur, all transformed labels can coincide.
        if classes.size == 1:
            return np.full(values.shape[0], 1. if classes[0] == 1 else -1.)
        # Preserve the arithmetic of classifiers returning float32 scores.
        scores = raw if raw.dtype.kind == "f" else values
        return 2 * scores[:, np.flatnonzero(classes == 1)[0]] - 1


class ClassTransformationReg(_Transformation):
    """Estimate uplift by regressing a transformed outcome on pre-treatment features.

    The training target is ``Z = Y * (W - p) / (p * (1 - p))``, where ``Y`` is
    the observed outcome, ``W`` is the treatment indicator and ``p`` is the
    probability of treatment given the features. Use a known constant
    probability or estimate it with a classifier. Probabilities must lie
    strictly between zero and one.

    ``predict(X)`` returns uplift. Use ``predict_propensity(X)`` separately
    to retrieve the constant probability or the classifier's predictions.

    Read more in the :ref:`User Guide <ClassTransformationReg>`.

    Each fit copies ``estimator`` and any ``propensity_estimator``.
    Estimators with ``get_params`` must support ``sklearn.base.clone``.
    Store constructor parameters unchanged and process them in ``fit``.
    Objects without a cloning interface must support ``copy.deepcopy``.
    These requirements also apply when loading models saved by 0.8.0.

    For inputs with a two-dimensional ``shape``, ``n_features_in_`` records the feature count.
    For DataFrames with string column names, ``feature_names_in_`` records their order.

    Args:
        estimator (estimator object implementing 'fit'): The object to use to fit the data.
        propensity_val (float): A constant propensity value,
            which assumes every subject has equal probability
            of assignment to the treatment group.
        propensity_estimator (estimator object with `predict_proba`):
            The object used to predict the propensity score
            if `propensity_val` is not given.

    Attributes:
        estimator_: Fitted copy of the regressor.
        propensity_estimator_: Fitted copy of the propensity classifier, or ``None``
            when using a constant propensity.

    Example::

        from sklearn.linear_model import LinearRegression
        from sklift.datasets import make_uplift_classification
        from sklift.models import ClassTransformationReg

        X_train, y_train, treatment_train = make_uplift_classification(random_state=42)
        X_test, _, _ = make_uplift_classification(n_samples=200, random_state=43)

        model = ClassTransformationReg(LinearRegression(), propensity_val=0.5)
        model.fit(X_train, y_train, treatment_train)
        uplift = model.predict(X_test)
        print(uplift.shape)  # (200,)

    References:
        Athey, Susan & Imbens, Guido & Ramachandra, Vikas. (2015).
        Machine Learning Methods for Estimating Heterogeneous Causal Effects.

    See Also:

        **Other approaches:**

        * :class:`~sklift.models.SLearner`: One model with treatment indicators.
        * :class:`~sklift.models.TLearner`: One model per group.
        * :class:`.ClassTransformation`: Binary classifier transformation approach.
    """

    def __init__(self, estimator, propensity_val=None, propensity_estimator=None):

        self.estimator = estimator
        self.propensity_val = propensity_val
        self.propensity_estimator = propensity_estimator
        self._check_propensity_source()

    def _check_propensity_source(self):
        if (self.propensity_val is None) == (self.propensity_estimator is None):
            raise ValueError("Supply exactly one of propensity_val and propensity_estimator.")

    def _allows_nan(self):
        if (self.propensity_val is None) == (self.propensity_estimator is None):
            return False
        return super()._allows_nan() and (
            self.propensity_estimator is None or _declares_allow_nan(self.propensity_estimator)
        )

    def _propensity(self, X, estimator, *indexed_inputs):
        if self.propensity_val is not None:
            p = _numeric(self.propensity_val, "propensity_val", 0)[()]
            # A valid extended-precision probability may round to 0 or 1 in float64.
            original = np.asarray(self.propensity_val)[()]
            if isinstance(original, np.longdouble):
                p = original
            if not 0 < p < 1:
                raise ValueError("propensity_val must be strictly between zero and one.")
            return p

        probabilities = estimator.predict_proba(deepcopy(X))
        _check_indices(X, *indexed_inputs, probabilities)
        classes = np.asarray(getattr(estimator, "classes_", None))
        if classes.shape != (2,) or set(classes) != {0, 1}:
            raise ValueError("The propensity estimator must expose classes 0 and 1.")
        raw = np.asarray(probabilities)
        probabilities = _numeric(probabilities, "propensity predictions", 2)
        if raw.dtype == np.longdouble:
            probabilities = raw
        check_consistent_length(X, probabilities)
        if probabilities.shape[1] != 2:
            raise ValueError("predict_proba must return two columns.")
        # Widening two rounded float16 values can reveal a small sum error.
        tolerance = (
            np.finfo(np.float16).eps / 2 if raw.dtype == np.float16
            else 2 * np.finfo(np.float32).eps
        )
        if (np.any((probabilities <= 0) | (probabilities >= 1))
                or not np.allclose(probabilities.sum(axis=1), 1, rtol=tolerance, atol=0)):
            raise ValueError(
                "Both probabilities must lie strictly between zero and one and sum to one."
            )
        return probabilities[:, np.flatnonzero(classes == 1)[0]]

    def __setstate__(self, state):
        super().__setstate__(_restore_transformation_state(state))

    def fit(self, X, y, treatment, estimator_fit_params=None):
        """Fit the model according to the given training data.

        Keep ``X``, ``y`` and ``treatment`` in the same row order. Any pandas
        Series or DataFrames among them must have matching row indexes.
        Lists and NumPy arrays are matched by position.

        Args:
            X (array-like, shape (n_samples, n_features)):
                Training vector, where n_samples is the number of samples
                and n_features is the number of features.
            y (array-like, shape (n_samples,)): Target vector relative to X.
            treatment (array-like, shape (n_samples,)): Binary treatment vector relative to X.
            estimator_fit_params (dict, optional): Parameters passed to the estimator's
                fit method. Pandas training weights (``sample_weight``, including pipeline
                parameters and routed aliases) must match the index and order of indexed
                training rows. Use a NumPy array for positional weights.

        Returns:
            object: self

        Raises:
            ValueError: If y or treatment is not one-dimensional or contains
                masked values, pandas row indexes disagree, the propensity
                source is ambiguous or missing, or assignment probabilities
                are invalid.
        """

        indexed_inputs = [
            (name, data.index) for name, data in (("X", X), ("y", y), ("treatment", treatment))
            if isinstance(data, (pd.Series, pd.DataFrame))
        ]
        for name, index in indexed_inputs[1:]:
            first_name, first_index = indexed_inputs[0]
            if not _same_index(first_index, index):
                raise ValueError(
                    f"{first_name} and {name} must have the same pandas index in the same order."
                )

        check_consistent_length(X, y, treatment)
        self._check_weight_indices(X, y, treatment, estimator_fit_params)
        # A column times a vector would broadcast to a square target matrix.
        if np.ndim(y) != 1 or np.ndim(treatment) != 1:
            raise ValueError("y and treatment must be one-dimensional.")
        # np.asarray would expose masked values in the transformed target.
        for name, vector in (("y", y), ("treatment", treatment)):
            if np.ma.is_masked(vector):
                raise ValueError(f"{name} must not contain masked values.")
        check_is_binary(treatment)
        self._type_of_target = type_of_target(y)

        # set_params can change the source after construction. Each pipeline
        # needs the original features even when a transformer works in place.
        self._check_propensity_source()
        # A failed refit must not pair a new classifier with the old regressor.
        for name in ("is_fitted_", "estimator_", "propensity_estimator_"):
            self.__dict__.pop(name, None)
        propensity = clone(self.propensity_estimator, safe=False)
        if propensity is not None:
            propensity.fit(deepcopy(X), deepcopy(treatment))
        p = self._propensity(X, propensity, y, treatment)

        # A reciprocal can overflow even when the final quotient is finite.
        denominator = np.where(treatment, p, p - 1)
        with np.errstate(over="ignore", invalid="ignore"):
            y_mod = np.asarray(y) / denominator
        # Object arrays support division but not NumPy's isfinite.
        values = y_mod.astype(np.longdouble) if y_mod.dtype.kind == "O" else y_mod
        if not np.isfinite(values).all():
            raise ValueError("The transformed outcome must contain only finite values.")

        if estimator_fit_params is None:
            estimator_fit_params = {}

        estimator = clone(self.estimator, safe=False)
        estimator.fit(deepcopy(X), y_mod, **estimator_fit_params)
        self.estimator_ = estimator
        self.propensity_estimator_ = propensity
        self._record_features(X)
        self.is_fitted_ = True
        return self

    def predict_propensity(self, X):
        """Predict propensity values.

        Args:
            X (array-like, shape (n_samples, n_features)):
                Training vector, where n_samples is the number of samples
                and n_features is the number of features.

        Returns:
            float or array of shape (n_samples,): The supplied constant or one
            probability of treatment (class 1) per row.

        Raises:
            ValueError: If the propensity source, probabilities or row alignment are invalid.
        """

        self._check_propensity_source()
        if self.propensity_val is not None:
            return self._propensity(X, None)
        check_is_fitted(self, "is_fitted_")
        if self.propensity_estimator_ is None:
            raise ValueError("Refit after changing the propensity source.")
        self._check_features(X)
        return self._propensity(X, self.propensity_estimator_)

    def predict(self, X):
        """Perform uplift on samples in X.

        Args:
            X (array-like, shape (n_samples, n_features)):
                Training vector, where n_samples is the number of samples
                and n_features is the number of features.

        Returns:
            array-like of shape (n_samples,) or (n_samples, 1): Uplift
            in the regressor's original output format.

        Raises:
            ValueError: If the regressor does not return one finite real
                prediction per row, or pandas indices differ in value or
                order. Without indices, row order is assumed.
        """

        check_is_fitted(self, "is_fitted_")
        self._check_features(X)
        predictions = self.estimator_.predict(deepcopy(X))
        _check_indices(X, predictions)
        sequence = isinstance(predictions, (list, tuple))
        if np.ma.is_masked(predictions) or (sequence and any(map(np.ma.is_masked, predictions))):
            raise ValueError("Masked predictions are not supported.")
        values = np.asarray(predictions, dtype=object if sequence else None)
        if values.ndim != 1 and not (values.ndim == 2 and values.shape[1] == 1):
            raise ValueError("Expected one prediction per row, shape (n,) or (n, 1).")
        check_consistent_length(X, predictions)

        # Check finiteness without narrowing extended-precision predictions.
        if values.dtype.kind == "O":
            valid = all(map(_finite_score, values.flat))
        else:
            valid = values.dtype.kind in "biuf" and np.isfinite(values).all()
        if not valid:
            raise ValueError("Predictions must contain finite real numbers without missing values.")
        return predictions


class TwoModels(BaseEstimator):
    """aka naïve approach, or difference score method, or double classifier approach.

    .. deprecated:: 0.8.0
        TwoModels will be removed in 1.0.0. See :ref:`Migrating to TLearner <migrate-to-tlearner>`.

    Fit two separate models: on the treatment data and on the control data.

    Read more in the :ref:`User Guide <TwoModels>`.

    Args:
        estimator_trmnt (estimator object implementing 'fit'):
            The object to use to fit the treatment data.
        estimator_ctrl (estimator object implementing 'fit'):
            The object to use to fit the control data.
        method (string, 'vanilla', 'ddr_control' or 'ddr_treatment', default='vanilla'):
            Specifies the approach:

            * ``'vanilla'``:
                Two independent models;
            * ``'ddr_control'``:
                Dependent data representation (First train control estimator).
            * ``'ddr_treatment'``:
                Dependent data representation (First train treatment estimator).

    Attributes:
        trmnt_preds_ (array-like, shape (n_samples, )):
            Estimator predictions on samples when treatment.
        ctrl_preds_ (array-like, shape (n_samples, )):
            Estimator predictions on samples when control.

    For new code with control 0 and treatment 1, use :class:`~sklift.models.TLearner`::

        from catboost import CatBoostClassifier
        from sklift.models import TLearner

        model = TLearner(CatBoostClassifier(silent=True, random_state=42), method="ddr_control")
        model.fit(X_train, y_train, treat_train)
        uplift = model.predict(X_val)[:, 0]

    References
        Betlei, Artem & Diemert, Eustache & Amini, Massih-Reza. (2018).
        Uplift Prediction with Dependent Feature Representation
        in Imbalanced Treatment and Control Conditions:
        25th International Conference, ICONIP 2018, Siem Reap, Cambodia, December 13–16, 2018,
        Proceedings, Part V. 10.1007/978-3-030-04221-9_5.

        Zhao, Yan & Fang, Xiao & Simchi-Levi, David. (2017).
        Uplift Modeling with Multiple Treatments and General Response Types.
        10.1137/1.9781611974973.66.

    See Also:

        **Other approaches:**

        * :class:`~sklift.models.SLearner`: One model with treatment indicators.
        * :class:`.ClassTransformation`: Class Variable Transformation approach.
        * :class:`.ClassTransformationReg`: Transformed Outcome approach.

        **Other:**

        * :func:`.plot_uplift_preds`: Plot histograms of treatment, control and uplift predictions.
    """

    def __init__(self, estimator_trmnt, estimator_ctrl, method='vanilla'):
        self.estimator_trmnt = estimator_trmnt
        self.estimator_ctrl = estimator_ctrl
        self.method = method
        self.trmnt_preds_ = None
        self.ctrl_preds_ = None
        self._type_of_target = None

        all_methods = ['vanilla', 'ddr_control', 'ddr_treatment']
        if method not in all_methods:
            raise ValueError("Two models approach supports only methods in %s, got"
                             " %s." % (all_methods, method))

        if estimator_trmnt is estimator_ctrl:
            raise ValueError('Control and Treatment estimators should be different objects.')

    def fit(
            self, X, y, treatment, estimator_trmnt_fit_params=None,
            estimator_ctrl_fit_params=None):
        """Fit the model according to the given training data.

        For each test example calculate predictions on new set twice:
        by the first and second models.
        After that calculate uplift as a delta between these predictions.

        Return delta of predictions for each example.

        Keep ``X``, ``y`` and ``treatment`` in the same row order. If ``X`` is a
        pandas DataFrame, a Series ``y`` or ``treatment`` with another index is
        matched by position with a warning. Other pandas inputs must have matching
        row indexes.

        Args:
            X (array-like, shape (n_samples, n_features)):
                Training vector, where n_samples is the number of samples
                and n_features is the number of features.
            y (array-like, shape (n_samples,)): Target vector relative to X.
            treatment (array-like, shape (n_samples,)): Binary treatment vector relative to X.
            estimator_trmnt_fit_params (dict, optional): Parameters to pass to the fit method
                of the treatment estimator.
            estimator_ctrl_fit_params (dict, optional): Parameters to pass to the fit method
                of the control estimator.

        Returns:
            object: self

        Raises:
            ValueError: If ``y`` and ``treatment`` have different pandas indexes and ``X`` is a NumPy array,
                or if a DataFrame ``y`` or ``treatment`` does not match the index of ``X``.
        """

        if not getattr(self, "_deprecation_warned", False):
            warnings.warn(
                "TwoModels is deprecated as of 0.8.0 and will be removed in 1.0.0. "
                "Use TLearner({0: ctrl, 1: treated}, method=method) instead. "
                "For one treatment, use model.predict(X)[:, 0] to get a 1D array.",
                FutureWarning,
                stacklevel=2,
            )
            self._deprecation_warned = True
        check_consistent_length(X, y, treatment)
        check_is_binary(treatment)

        # Lists do not support the boolean masks below.
        y_copy = np.asarray(y) if isinstance(y, (list, tuple)) else y.copy()
        treatment_copy = (
            np.asarray(treatment) if isinstance(treatment, (list, tuple))
            else treatment.copy()
        )

        if (
                (isinstance(X, pd.Series) or isinstance(X, pd.DataFrame))
                and isinstance(y_copy, pd.Series)
                and not _same_index(X.index, y_copy.index)
        ):
            y_copy.index = X.index
            warnings.warn(
                "Target indexes do not match data indexes, re-indexing has been performed"
            )
        if (
                (isinstance(X, pd.Series) or isinstance(X, pd.DataFrame))
                and isinstance(treatment_copy, pd.Series)
                and not _same_index(X.index, treatment_copy.index)
        ):
            treatment_copy.index = X.index
            warnings.warn(
                "Treatment indexes do not match data indexes, re-indexing has been performed"
            )
        # Boolean masks select rows of y by index, not by position.
        _check_indices(X, y_copy, treatment_copy)
        self._type_of_target = type_of_target(y)

        X_ctrl, y_ctrl = X[treatment_copy == 0], y_copy[treatment_copy == 0]
        X_trmnt, y_trmnt = X[treatment_copy == 1], y_copy[treatment_copy == 1]

        if estimator_trmnt_fit_params is None:
            estimator_trmnt_fit_params = {}
        if estimator_ctrl_fit_params is None:
            estimator_ctrl_fit_params = {}

        if self.method == 'vanilla':
            self.estimator_ctrl.fit(
                X_ctrl, y_ctrl, **estimator_ctrl_fit_params
            )
            self.estimator_trmnt.fit(
                X_trmnt, y_trmnt, **estimator_trmnt_fit_params
            )

        if self.method == 'ddr_control':
            self.estimator_ctrl.fit(
                X_ctrl, y_ctrl, **estimator_ctrl_fit_params
            )
            if self._type_of_target == 'binary':
                ddr_control = self.estimator_ctrl.predict_proba(X_trmnt)[:, 1]
            else:
                ddr_control = self.estimator_ctrl.predict(X_trmnt)

            if isinstance(X_trmnt, np.ndarray):
                X_trmnt_mod = np.column_stack((X_trmnt, ddr_control))
            elif isinstance(X_trmnt, pd.DataFrame):
                X_trmnt_mod = _stringify_integer_columns(X_trmnt).assign(ddr_control=ddr_control)
            else:
                raise TypeError(
                    "Expected numpy.ndarray or pandas.DataFrame, got %s" % type(X_trmnt)
                )

            self.estimator_trmnt.fit(
                X_trmnt_mod, y_trmnt, **estimator_trmnt_fit_params
            )

        if self.method == 'ddr_treatment':
            self.estimator_trmnt.fit(
                X_trmnt, y_trmnt, **estimator_trmnt_fit_params
            )
            if self._type_of_target == 'binary':
                ddr_treatment = self.estimator_trmnt.predict_proba(X_ctrl)[:, 1]
            else:
                ddr_treatment = self.estimator_trmnt.predict(X_ctrl)

            if isinstance(X_ctrl, np.ndarray):
                X_ctrl_mod = np.column_stack((X_ctrl, ddr_treatment))
            elif isinstance(X_trmnt, pd.DataFrame):
                X_ctrl_mod = _stringify_integer_columns(X_ctrl).assign(ddr_treatment=ddr_treatment)
            else:
                raise TypeError(
                    "Expected numpy.ndarray or pandas.DataFrame, got %s" % type(X_ctrl)
                )

            self.estimator_ctrl.fit(
                X_ctrl_mod, y_ctrl, **estimator_ctrl_fit_params
            )

        return self

    def predict(self, X):
        """Perform uplift on samples in X.

        Args:
            X (array-like, shape (n_samples, n_features)):
                Training vector, where n_samples is the number of samples
                and n_features is the number of features.

        Returns:
            array (shape (n_samples,)): uplift
        """

        if self.method == 'ddr_control':
            if self._type_of_target == 'binary':
                self.ctrl_preds_ = self.estimator_ctrl.predict_proba(X)[:, 1]
            else:
                self.ctrl_preds_ = self.estimator_ctrl.predict(X)

            if isinstance(X, np.ndarray):
                X_mod = np.column_stack((X, self.ctrl_preds_))
            elif isinstance(X, pd.DataFrame):
                X_mod = _stringify_integer_columns(X).assign(ddr_control=self.ctrl_preds_)
            else:
                raise TypeError("Expected numpy.ndarray or pandas.DataFrame, got %s" % type(X))

            if self._type_of_target == 'binary':
                self.trmnt_preds_ = self.estimator_trmnt.predict_proba(X_mod)[:, 1]
            else:
                self.trmnt_preds_ = self.estimator_trmnt.predict(X_mod)

        elif self.method == 'ddr_treatment':
            if self._type_of_target == 'binary':
                self.trmnt_preds_ = self.estimator_trmnt.predict_proba(X)[:, 1]
            else:
                self.trmnt_preds_ = self.estimator_trmnt.predict(X)

            if isinstance(X, np.ndarray):
                X_mod = np.column_stack((X, self.trmnt_preds_))
            elif isinstance(X, pd.DataFrame):
                X_mod = _stringify_integer_columns(X).assign(ddr_treatment=self.trmnt_preds_)
            else:
                raise TypeError("Expected numpy.ndarray or pandas.DataFrame, got %s" % type(X))

            if self._type_of_target == 'binary':
                self.ctrl_preds_ = self.estimator_ctrl.predict_proba(X_mod)[:, 1]
            else:
                self.ctrl_preds_ = self.estimator_ctrl.predict(X_mod)

        else:
            if self._type_of_target == 'binary':
                self.ctrl_preds_ = self.estimator_ctrl.predict_proba(X)[:, 1]
                self.trmnt_preds_ = self.estimator_trmnt.predict_proba(X)[:, 1]
            else:
                self.ctrl_preds_ = self.estimator_ctrl.predict(X)
                self.trmnt_preds_ = self.estimator_trmnt.predict(X)

        uplift = self.trmnt_preds_ - self.ctrl_preds_

        return uplift
