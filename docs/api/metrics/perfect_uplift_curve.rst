**********************************************
`sklift.metrics <./>`_.perfect_uplift_curve
**********************************************

.. autofunction:: sklift.metrics.metrics.perfect_uplift_curve

See :ref:`equal coverage in both groups <auuc-group-coverage>` and
:ref:`why normalized AUUC and Qini coincide <auuc-qini-equality>`.

.. code-block:: python

   from sklift.metrics import perfect_uplift_curve

   y = [1, 0, 1, 0, 1]
   treatment = [1, 0, 0, 0, 0]
   x, gain = perfect_uplift_curve(y, treatment, strategy="by_group")
   print(x, gain)
