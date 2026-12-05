.. _uplift-modeling.com: https://www.uplift-modeling.com/en/latest/index.html

Documentation
===============

The full documentation is available at `uplift-modeling.com`_.

To build the documentation locally, install `Pandoc <https://pandoc.org/installing.html>`_
and run the following commands from the repository root.

.. code-block:: bash

    python -m pip install . -r docs/requirements.txt
    make -C docs html

Open ``docs/_build/html/index.html`` in your browser.

To publish a tutorial, save the notebook with its outputs in ``notebooks/``,
add a matching ``.nblink`` file in ``docs/tutorials/``, and list it in
``docs/tutorials.rst``. The build renders the saved outputs without running the cells.
