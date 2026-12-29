Kevin Hillstrom Dataset: MineThatData
=====================================

Data description
################

This is a copy of `MineThatData E-Mail Analytics And Data Mining Challenge dataset <https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html>`_.

The experiment tested two emails, one promoting men's merchandise and
the other promoting women's merchandise. All 64,000 customers had made a
purchase in the previous year. Random assignment split them into three
roughly equal groups, one for each email and a control group that received
no email.

To estimate the effect of either email, compare its group with the control
group over the two weeks after the emails went out.

Fields
################

The first eight columns describe each customer before the experiment.

* ``recency`` counts the months since the customer's most recent purchase.
* ``history`` gives the total amount spent in dollars over the previous year.
  ``history_segment`` groups customers by that amount.
* ``mens`` and ``womens`` indicate whether the customer bought items from
  each category that year (1 for yes, 0 for no).
* ``zip_code`` classifies ZIP codes as urban, suburban or rural. The CSV
  uses the labels ``Urban``, ``Surburban`` and ``Rural``, respectively.
* ``newbie`` indicates whether the customer was new during that year
  (1 for yes, 0 for no).
* ``channel`` records how the customer shopped that year (``Phone``, ``Web``
  or ``Multichannel``).

The treatment column, ``segment``, records the assigned group (``Mens E-Mail``,
``Womens E-Mail`` or ``No E-Mail``).

The last three columns cover the two weeks after the campaign. A website
visit sets ``visit`` to 1 and a purchase sets ``conversion`` to 1. Each
indicator is 0 if the corresponding event did not occur. The ``spend``
column gives the total amount spent in dollars during those two weeks.

Key figures
################

* Format: CSV
* Size: 433KB (compressed) 4,935KB (uncompressed)
* Rows: 64,000
* Response Ratio:

    * Average `visit` Rate: .15,
    * Average `conversion` Rate: .009,
    * the values in the `spend` column are unevenly distributed from 0.0 to 499.0

* Treatment Ratio: The parts are distributed evenly between the *three* classes