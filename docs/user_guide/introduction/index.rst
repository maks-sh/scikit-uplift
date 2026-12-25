*************
Introduction
*************

.. meta::
    :description:
        Learn how uplift modeling uses treatment and control groups to estimate causal effects
        and choose who might benefit from an intervention.

A prediction model estimates how likely someone is to buy a product. **Uplift modeling** uses
causal inference to estimate how much sending a coupon changes that probability. The effect can
vary from one customer to another.

Use uplift modeling when you can choose among actions, including no treatment. In a field
experiment, for example, a city could compare a letter and a text reminder with no reminder to
learn which option increases recycling participation for different households.

Start with :doc:`uplift versus response <comparison>` and the :doc:`conditional average
treatment effect (CATE) <cate>`. Explore :doc:`types of customers <clients>` and learn to
:doc:`collect experimental data <data_collection>` from treatment and control groups.
Then compare :doc:`models <../models/index>`, :doc:`evaluate predictions <../metrics/index>`
and :doc:`choose a treatment <../policies/index>`.

.. toctree::
   :maxdepth: 2
   :caption: Contents

   ./comparison
   ./cate
   ./clients
   ./data_collection
