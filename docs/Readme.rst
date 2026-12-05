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

To publish a tutorial, save the notebook with its outputs in ``notebooks/``.
In ``docs/tutorials/``, add a ``.nblink`` file pointing to the notebook and list
the page in ``docs/tutorials.rst``. The filename sets the public URL, so use
descriptive lowercase words separated by hyphens, such as ``uplift-metrics.nblink``.
The build renders the saved outputs without running the cells.

For an English/Russian pair, give the Russian page the same filename with
``-ru`` before the extension. Sphinx sets each page's language and uses the
configured public base URL to link both versions with ``hreflang``.
