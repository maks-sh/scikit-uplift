***********************************************
`sklift.viz <./>`_.plot_qini_curve
***********************************************

.. title:: Plot a Qini curve in Python — plot_qini_curve

.. meta::
   :description: Plot a Qini curve in Python with scikit-uplift and Matplotlib. Compare the model with random targeting and read the Qini coefficient in the legend.

.. autofunction:: sklift.viz.base.plot_qini_curve

Plot each strategy with its own reference
=========================================

Use separate axes to see why the :doc:`same model curve can give two
coefficients <../metrics/perfect_qini_curve>`.

.. code-block:: python

    import matplotlib.pyplot as plt
    from sklift.viz import plot_qini_curve

    purchased = [1, 0, 1, 0]
    email = [1, 1, 0, 0]
    scores = [1, 0, 0, 1]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for ax, strategy in zip(axes, ("overall", "by_group")):
        plot_qini_curve(purchased, scores, email, ax=ax, name="Email",
                        strategy=strategy)
        ax.set_title(strategy)
    fig.tight_layout()
    plt.show()

On the right, the model and perfect curves overlap. To compare more
models on the same axes, keep the strategy fixed and pass ``random=False,
perfect=False`` on subsequent calls to draw the reference lines only once.

In the Lenta tutorial, :ref:`read the Qini plot at a 10% contact budget </tutorials/uplift-metrics.nblink#read-the-qini-curve>`.
