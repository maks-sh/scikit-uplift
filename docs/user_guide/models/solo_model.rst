.. _SoloModel:

*********************************
Single model approaches
*********************************

.. meta::
    :description:
        An S-learner predicts a customer's outcome with and without treatment. See how
        SoloModel estimates uplift from the difference between those predictions.

:class:`.SoloModel` implements the S-learner. It trains one model on both groups
and uses a feature to record who received treatment.

Single model with treatment as feature
========================================

The treatment flag is ``1`` for customers in the treatment group and ``0`` for those in the control group.
To estimate uplift for a customer, predict their outcome twice, first with the flag set to ``1``
and then with it set to ``0``. Subtract the prediction without treatment from the prediction with treatment.

.. image:: ../../_static/images/SoloModel.png
    :align: center
    :alt: Solo model dummy method

.. hint::
    In sklift this approach corresponds to the  :class:`.SoloModel` class and the **dummy** method.

Treatment interaction
=========================

The single model approach has various modifications. For instance, we can update the number of attributes in the training set by adding
the product of each attribute and the treatment flag:

.. image:: ../../_static/images/SoloModel_treatment_intercation.png
    :align: center
    :alt: Solo model treatment interaction method

.. hint::
    In sklift this approach corresponds to the :class:`.SoloModel` class and the **treatment_interaction** method.



References
==========

1️⃣ Lo, Victor. (2002). The True Lift Model - A Novel Data Mining Approach to Response Modeling in Database Marketing. SIGKDD Explorations. 4. 78-86.

Examples using ``sklift.models.SoloModel``
============================================

:doc:`Explain a SoloModel uplift prediction with SHAP </tutorials/uplift-model-shap-values>`.

.. |Open In Colab1| image:: https://colab.research.google.com/assets/colab-badge.svg
   :target: https://colab.research.google.com/github/maks-sh/scikit-uplift/blob/master/notebooks/RetailHero_EN.ipynb
.. |Open In Colab2| image:: https://colab.research.google.com/assets/colab-badge.svg
   :target: https://colab.research.google.com/github/maks-sh/scikit-uplift/blob/master/notebooks/RetailHero.ipynb

1. Compare uplift models on X5 RetailHero

.. list-table::
    :align: center
    :widths: 12 15 10 8

    * - :doc:`Read in English </tutorials/retailhero-uplift-models>`
      - |Open In Colab1|
      - `nbviewer <https://nbviewer.jupyter.org/github/maks-sh/scikit-uplift/blob/master/notebooks/RetailHero_EN.ipynb>`__
      - `github <https://github.com/maks-sh/scikit-uplift/blob/master/notebooks/RetailHero_EN.ipynb>`__
    * - :doc:`Read in Russian </tutorials/retailhero-uplift-models-ru>`
      - |Open In Colab2|
      - `nbviewer <https://nbviewer.jupyter.org/github/maks-sh/scikit-uplift/blob/master/notebooks/RetailHero.ipynb>`__
      - `github <https://github.com/maks-sh/scikit-uplift/blob/master/notebooks/RetailHero.ipynb>`__
