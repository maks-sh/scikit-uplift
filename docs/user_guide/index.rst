.. _user_guide:

**********
User Guide
**********

.. meta::
    :description:
        Learn how to collect campaign data and train uplift models in Python with
        scikit-uplift, then evaluate targeting with uplift@k, AUUC and Qini curves.

.. image:: https://habrastorage.org/webt/hf/7i/nu/hf7inuu3agtnwl1yo0g--mznzno.jpeg
   :alt: Cover of User Guide for uplift modeling and causal inference

Some customers would buy even without a message. Uplift modeling estimates how
much the message changes the chance of a purchase. This helps you choose the
customers whose purchase probability is likely to increase the most.

.. toctree::
   :maxdepth: 3
   :caption: Contents

   ./introduction/index
   Models <./models/index>
   ./metrics/index
   ./policies/index
   Datasets <./datasets/index>

Credits
--------

**Authors:**

- `Irina Elisova <https://github.com/ElisovaIra>`_
- `Maksim Shevchenko <https://github.com/maks-sh>`_

**Acknowledgements:**

- `Kirill Liksakov <https://github.com/kirrlix1994>`_ - uplift metrics research
- `Alina Zhukova <https://www.linkedin.com/in/alina-zhukova-a307b677/>`_ - artwork: User Guide cover and key pictures

Citations
----------

If this guide helps with your research, we'd love it if you cited our work.
Your citations help others discover the project and give credit to the people
who build it.

Share a link to your publication by
`opening an issue <https://github.com/maks-sh/scikit-uplift/issues/new>`__
or emailing `team@uplift-modeling.com <mailto:team@uplift-modeling.com>`__,
and we'll add it to our :doc:`Hall of Fame <../hall_of_fame>`!

.. literalinclude:: ../../CITATION.bib
   :language: bibtex
   :start-at: @misc{user-guide-for-uplift-modeling,

If you also use the scikit-uplift library, you can cite it separately. See the
:ref:`Citation section <citation>` for the library entry and a download of both
BibTeX entries.
