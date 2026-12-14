uplift_calibration_by_percentile
==================================================

.. autofunction:: sklift.metrics.uplift_calibration_by_percentile

See :ref:`uplift-calibration` for assumptions, shared bands, ties, missing arms,
the maximum-bin contract, and an executed synthetic example with a table and
plot. To inspect only observed effects and response rates, use
:func:`.uplift_by_percentile`.

``bins`` is an upper bound. Equal predictions stay together, so there may be
fewer rows; a constant score yields one full-audience row. The boundary rule
uses predictions alone and is independent of row order.
