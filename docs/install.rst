*************
Installation
*************

.. meta::
   :description: Check Python and scikit-learn requirements, install scikit-uplift with pip or build it from source.

.. _PyPI: https://pypi.org/project/scikit-uplift/
.. _source: https://github.com/maks-sh/scikit-uplift

This version requires Python 3.11 or later and scikit-learn 1.1.3 or later. To install from PyPI_:

.. code-block:: bash
    :class: pip-install

    python -m pip install scikit-uplift

If you pin scikit-learn to 1.1.3 on Python 3.11, install NumPy below 2 in the same environment. The scikit-learn 1.1.3 wheels were built for NumPy 1.x.

Or install from source_:

.. code-block:: bash

    git clone https://github.com/maks-sh/scikit-uplift.git
    cd scikit-uplift
    python -m pip install .
