*****************************************
`sklift.metrics <./>`_.uplift_curve
*****************************************

.. autofunction:: sklift.metrics.metrics.uplift_curve

See :ref:`equal coverage in both groups <auuc-group-coverage>` and
:ref:`why normalized AUUC and Qini coincide <auuc-qini-equality>`.

.. code-block:: python

   from sklift.metrics import uplift_curve

   y = [1, 0, 1, 0, 1]
   treatment = [1, 0, 0, 0, 0]
   scores = [5, 4, 3, 2, 1]
   x, gain = uplift_curve(y, scores, treatment, strategy="by_group")
   print(x, gain)
