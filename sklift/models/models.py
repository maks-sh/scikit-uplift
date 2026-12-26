import warnings

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator
from sklearn.utils.multiclass import type_of_target
from sklearn.utils.validation import check_consistent_length

from ..utils import check_is_binary
from ..utils._validation import _check_indices, _same_index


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

    Each object from the test sample is scored twice: with the communication flag equal to 1 and equal to 0.
    Subtracting the probabilities for each observation, we get the uplift.

    Return delta of predictions for each example.

    Read more in the :ref:`User Guide <SoloModel>`.

    Args:
        estimator (estimator object implementing 'fit'): The object to use to fit the data.
        method (string, ’dummy’ or ’treatment_interaction’, default='dummy'): Specifies the approach:

            * ``'dummy'``:
                Single model;
            * ``'treatment_interaction'``:
                Single model including treatment interactions.

    Attributes:
        trmnt_preds_ (array-like, shape (n_samples, )): Estimator predictions on samples when treatment.
        ctrl_preds_ (array-like, shape (n_samples, )): Estimator predictions on samples when control.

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

        For each test example calculate predictions on new set twice: by the first and second models.
        After that calculate uplift as a delta between these predictions.

        Return delta of predictions for each example.

        Keep ``X``, ``y`` and ``treatment`` in the same row order. Any pandas
        Series or DataFrames among them must have matching row indexes.
        Lists and NumPy arrays are matched by position.

        Args:
            X (array-like, shape (n_samples, n_features)): Training vector, where n_samples is the number of
                samples and n_features is the number of features.
            y (array-like, shape (n_samples,)): Binary target vector relative to X.
            treatment (array-like, shape (n_samples,)): Binary treatment vector relative to X.
            estimator_fit_params (dict, optional): Parameters to pass to the fit method of the estimator.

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
            raise ValueError("Expected only two unique values in treatment vector, got %s" % len(treatment_values))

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
                raise TypeError("Expected numpy.ndarray or pandas.DataFrame in training vector X, got %s" % type(X))

        if self.method == 'treatment_interaction':
            if isinstance(X, np.ndarray):
                X_mod = np.column_stack((X, np.multiply(X, np.array(treatment).reshape(-1, 1)), treatment))
            elif isinstance(X, pd.DataFrame):
                X_mod = pd.concat([
                    X,
                    X.apply(lambda x: x * treatment)
                        .rename(columns=lambda x: str(x) + '_treatment_interaction')
                ], axis=1) \
                    .assign(treatment=treatment)
            else:
                raise TypeError("Expected numpy.ndarray or pandas.DataFrame in training vector X, got %s" % type(X))

        self._type_of_target = type_of_target(y)

        if estimator_fit_params is None:
            estimator_fit_params = {}
        self.estimator.fit(X_mod, y, **estimator_fit_params)
        return self

    def predict(self, X):
        """Perform uplift on samples in X.

        Args:
            X (array-like, shape (n_samples, n_features)): Training vector, where n_samples is the number of samples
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
                raise TypeError("Expected numpy.ndarray or pandas.DataFrame in training vector X, got %s" % type(X))

        if self.method == 'treatment_interaction':
            if isinstance(X, np.ndarray):
                X_mod_trmnt = np.column_stack((X, np.multiply(X, np.ones((X.shape[0], 1))), np.ones(X.shape[0])))
                X_mod_ctrl = np.column_stack((X, np.multiply(X, np.zeros((X.shape[0], 1))), np.zeros(X.shape[0])))
            elif isinstance(X, pd.DataFrame):
                X_mod_trmnt = pd.concat([
                    X,
                    X.apply(lambda x: x * np.ones(X.shape[0]))
                        .rename(columns=lambda x: str(x) + '_treatment_interaction')
                ], axis=1) \
                    .assign(treatment=np.ones(X.shape[0]))
                X_mod_ctrl = pd.concat([
                    X,
                    X.apply(lambda x: x * np.zeros(X.shape[0]))
                        .rename(columns=lambda x: str(x) + '_treatment_interaction')
                ], axis=1) \
                    .assign(treatment=np.zeros(X.shape[0]))
            else:
                raise TypeError("Expected numpy.ndarray or pandas.DataFrame in training vector X, got %s" % type(X))

        if self._type_of_target == 'binary':
            self.trmnt_preds_ = self.estimator.predict_proba(X_mod_trmnt)[:, 1]
            self.ctrl_preds_ = self.estimator.predict_proba(X_mod_ctrl)[:, 1]
        else:
            self.trmnt_preds_ = self.estimator.predict(X_mod_trmnt)
            self.ctrl_preds_ = self.estimator.predict(X_mod_ctrl)

        uplift = self.trmnt_preds_ - self.ctrl_preds_
        return uplift


class ClassTransformation(BaseEstimator):
    """aka Class Variable Transformation or Revert Label approach.

    Encode the outcome ``Y`` and treatment flag ``W`` as 0 or 1. The classifier
    learns ``Z = (Y == W)``, keeping treated outcomes and flipping control outcomes.
    Under random assignment with a 50% chance of treatment for each customer,
    ``predict`` estimates uplift as ``2 * P(Z = 1 | X) - 1``.

    Read more in the :ref:`User Guide <ClassTransformation>`.

    Args:
        estimator (classifier): A classifier with ``fit`` and ``predict_proba``.

    Example::

        from sklearn.linear_model import LogisticRegression
        from sklift.models import ClassTransformation

        ct = ClassTransformation(LogisticRegression())
        ct.fit(X_train, y_train, treat_train)
        uplift_ct = ct.predict(X_val)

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
        self._type_of_target = None

    def fit(self, X, y, treatment, estimator_fit_params=None):
        """Fit the model according to the given training data.

        Keep ``X``, ``y`` and ``treatment`` in the same row order. Any pandas
        Series or DataFrames among them must have matching row indexes.
        Lists and NumPy arrays are matched by position.

        Args:
            X (array-like, shape (n_samples, n_features)): Training vector, where n_samples is the number of samples and
                n_features is the number of features.
            y (array-like, shape (n_samples,)): Target vector relative to X.
            treatment (array-like, shape (n_samples,)): Binary treatment vector relative to X.
            estimator_fit_params (dict, optional): Parameters to pass to the fit method of the estimator.

        Returns:
            object: self

        Raises:
            ValueError: If pandas inputs have different row labels or a different row order.
        """

        check_consistent_length(X, y, treatment)
        _check_indices(X, y, treatment)
        check_is_binary(treatment)
        self._type_of_target = type_of_target(y)

        if self._type_of_target != 'binary':
            raise ValueError("This approach is only suitable for binary classification problem")

        y_mod = (np.array(y) == np.array(treatment)).astype(int)

        if estimator_fit_params is None:
            estimator_fit_params = {}
        self.estimator.fit(X, y_mod, **estimator_fit_params)
        self.is_fitted_ = True
        return self

    def predict(self, X):
        """Perform uplift on samples in X.

        Args:
            X (array-like, shape (n_samples, n_features)): Training vector, where n_samples is the number of samples
                and n_features is the number of features.

        Returns:
            array (shape (n_samples,)): uplift
        """
        uplift = 2 * self.estimator.predict_proba(X)[:, 1] - 1
        return uplift


class ClassTransformationReg(BaseEstimator):
    """Estimate uplift by regressing a transformed outcome on pre-treatment features.

    The training target is ``Z = Y * (W - p) / (p * (1 - p))``, where ``Y`` is
    the observed outcome, ``W`` is the treatment indicator and ``p`` is the
    probability of treatment given the features. Use a known constant
    probability or estimate it with a classifier. Probabilities must lie
    strictly between zero and one.

    ``predict(X)`` returns uplift. Use ``predict_propensity(X)`` separately
    to retrieve the constant probability or the classifier's predictions.

    Read more in the :ref:`User Guide <ClassTransformationReg>`.

    Args:
        estimator (estimator object implementing 'fit'): The object to use to fit the data.
        propensity_val (float): A constant propensity value, which assumes every subject has equal probability of assignment to the treatment group.
        propensity_estimator (estimator object with `predict_proba`): The object used to predict the propensity score if `propensity_val` is not given.


    Example::

        # import approach
        from sklift.models import ClassTransformationReg
        # import any estimator adheres to scikit-learn conventions
        from sklearn.linear_model import LinearRegression, LogisticRegression


        # define approach
        ct = ClassTransformationReg(estimator=LinearRegression(), propensity_estimator=LogisticRegression())
        # fit the model
        ct = ct.fit(X_train, y_train, treat_train)
        # predict uplift
        uplift_ct = ct.predict(X_val)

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

        if (propensity_val is None) and (propensity_estimator is None):
            raise ValueError('`propensity_val` and `propensity_estimator` cannot both be equal to `None`. Both arguments are currently null.')
        elif (propensity_val is not None) and (propensity_estimator is not None):
            raise ValueError('Exactly one of (`propensity_val`, `propensity_estimator`) must be None, and the other must be defined. Both arguments are currently non-null.')

        self.estimator = estimator
        self.propensity_val = propensity_val
        self.propensity_estimator = propensity_estimator

        self._type_of_target = None

    def fit(self, X, y, treatment, estimator_fit_params=None):
        """Fit the model according to the given training data.

        Keep ``X``, ``y`` and ``treatment`` in the same row order. Any pandas
        Series or DataFrames among them must have matching row indexes.
        Lists and NumPy arrays are matched by position.

        Args:
            X (array-like, shape (n_samples, n_features)): Training vector, where n_samples is the number of samples and
                n_features is the number of features.
            y (array-like, shape (n_samples,)): Target vector relative to X.
            treatment (array-like, shape (n_samples,)): Binary treatment vector relative to X.
            estimator_fit_params (dict, optional): Parameters to pass to the fit method of the estimator.

        Returns:
            object: self

        Raises:
            ValueError: If pandas inputs have different row labels or a different row order.
        """

        indexed_inputs = [
            (name, data.index) for name, data in (("X", X), ("y", y), ("treatment", treatment))
            if isinstance(data, (pd.Series, pd.DataFrame))
        ]
        for name, index in indexed_inputs[1:]:
            first_name, first_index = indexed_inputs[0]
            if not _same_index(first_index, index):
                raise ValueError(f"{first_name} and {name} must have the same pandas index in the same order.")

        check_consistent_length(X, y, treatment)
        check_is_binary(treatment)
        self._type_of_target = type_of_target(y)

        if self.propensity_val is not None:
            p = self.propensity_val

        elif self.propensity_estimator is not None:
            self.propensity_estimator.fit(X, treatment)
            p = self.propensity_estimator.predict_proba(X)[:, 1]

        y_mod = np.asarray(y) * ((np.asarray(treatment) - p) / (p * (1 - p)))

        if estimator_fit_params is None:
                estimator_fit_params = {}

        self.estimator.fit(X, y_mod, **estimator_fit_params)
        self.is_fitted_ = True
        return self


    def predict_propensity(self, X):
        """Predict propensity values.

        Args:
            X (array-like, shape (n_samples, n_features)): Training vector, where n_samples is the number of samples
                and n_features is the number of features.

        Returns:
            float or array of shape (n_samples,): The supplied constant or one probability per row.
        """

        if self.propensity_estimator is not None:
            return self.propensity_estimator.predict_proba(X)[:, 1]
        else:
            return self.propensity_val

    def predict(self, X):
        """Perform uplift on samples in X.

        Args:
            X (array-like, shape (n_samples, n_features)): Training vector, where n_samples is the number of samples
                and n_features is the number of features.

        Returns:
            array (shape (n_samples,)): uplift
        """

        uplift = self.estimator.predict(X)
        return uplift


class TwoModels(BaseEstimator):
    """aka naïve approach, or difference score method, or double classifier approach.

    .. deprecated:: 0.8.0
        TwoModels will be removed in 1.0.0. See :ref:`Migrating to TLearner <migrate-to-tlearner>`.

    Fit two separate models: on the treatment data and on the control data.

    Read more in the :ref:`User Guide <TwoModels>`.

    Args:
        estimator_trmnt (estimator object implementing 'fit'): The object to use to fit the treatment data.
        estimator_ctrl (estimator object implementing 'fit'): The object to use to fit the control data.
        method (string, 'vanilla', 'ddr_control' or 'ddr_treatment', default='vanilla'): Specifies the approach:

            * ``'vanilla'``:
                Two independent models;
            * ``'ddr_control'``:
                Dependent data representation (First train control estimator).
            * ``'ddr_treatment'``:
                Dependent data representation (First train treatment estimator).

    Attributes:
        trmnt_preds_ (array-like, shape (n_samples, )): Estimator predictions on samples when treatment.
        ctrl_preds_ (array-like, shape (n_samples, )): Estimator predictions on samples when control.

    For new code with control 0 and treatment 1, use :class:`~sklift.models.TLearner`::

        from catboost import CatBoostClassifier
        from sklift.models import TLearner

        model = TLearner(CatBoostClassifier(silent=True, random_state=42), method="ddr_control")
        model.fit(X_train, y_train, treat_train)
        uplift = model.predict(X_val)[:, 0]

    References
        Betlei, Artem & Diemert, Eustache & Amini, Massih-Reza. (2018).
        Uplift Prediction with Dependent Feature Representation in Imbalanced Treatment and Control Conditions:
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

    def fit(self, X, y, treatment, estimator_trmnt_fit_params=None, estimator_ctrl_fit_params=None):
        """Fit the model according to the given training data.

        For each test example calculate predictions on new set twice: by the first and second models.
        After that calculate uplift as a delta between these predictions.

        Return delta of predictions for each example.

        Keep ``X``, ``y`` and ``treatment`` in the same row order. If ``X`` is a
        pandas DataFrame, a Series ``y`` or ``treatment`` with another index is
        matched by position with a warning. Other pandas inputs must have matching
        row indexes.

        Args:
            X (array-like, shape (n_samples, n_features)): Training vector, where n_samples is the number
                of samples and n_features is the number of features.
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
        treatment_copy = np.asarray(treatment) if isinstance(treatment, (list, tuple)) else treatment.copy()

        if (isinstance(X, pd.Series) or isinstance(X, pd.DataFrame)) and isinstance(y_copy, pd.Series) and not _same_index(X.index, y_copy.index):
            y_copy.index = X.index
            warnings.warn("Target indexes do not match data indexes, re-indexing has been performed")
        if (isinstance(X, pd.Series) or isinstance(X, pd.DataFrame)) and isinstance(treatment_copy, pd.Series) and not _same_index(X.index, treatment_copy.index):
            treatment_copy.index = X.index
            warnings.warn("Treatment indexes do not match data indexes, re-indexing has been performed")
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
                raise TypeError("Expected numpy.ndarray or pandas.DataFrame, got %s" % type(X_trmnt))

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
                raise TypeError("Expected numpy.ndarray or pandas.DataFrame, got %s" % type(X_ctrl))

            self.estimator_ctrl.fit(
                X_ctrl_mod, y_ctrl, **estimator_ctrl_fit_params
            )

        return self

    def predict(self, X):
        """Perform uplift on samples in X.

        Args:
            X (array-like, shape (n_samples, n_features)): Training vector, where n_samples is the number of samples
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
