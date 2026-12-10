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

Uplift modeling estimates the effect of communication action on some customer outcomes and gives an opportunity to efficiently target customers which are most likely to respond to a marketing campaign.
It is relatively easy to implement, but surprisingly poorly covered in the machine learning courses and literature.
This guide is going to shed some light on the essentials of causal inference estimating and uplift modeling.

.. toctree::
   :maxdepth: 3
   :caption: Contents

   ./introduction/index
   Datasets <./datasets/index>
   ./models/index
   ./metrics/index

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

If you find this User Guide useful for your research, please consider citing:

.. code:: latex

    @misc{user-guide-for-uplift-modeling,
      author = {Maksim Shevchenko and Irina Elisova},
      title = {User Guide for uplift modeling and causal inference},
      year = {2020},
      publisher = {GitHub},
      journal = {GitHub repository},
      howpublished = {\url{https://www.uplift-modeling.com/en/latest/user_guide/index.html}}
    }
