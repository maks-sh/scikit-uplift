Criteo UVET bid-multiplier experiment
-------------------------------------

Criteo randomized the bid multiplier (``policy``) among 0.8, 0.9, 1.0, 1.1
and 1.2 on 86,708,561 advertising opportunities. Five anonymized covariates
(``f0`` through ``f4``) describe each opportunity. The continuous outcomes
are ``value`` and ``spend``. They are scaled and perturbed. Follow the authors'
evaluation protocol for budget comparisons. In particular, raw per-row means
for the reference arm are on a different scale from the other arms.

The loader respects the publisher's validation flag in the original training
file. The splits contain 43,354,280 training rows, 21,677,140 validation rows and
21,677,141 test rows. Each split is divided into consecutive CSV.gz files of at
most 5,000,000 rows (9, 5 and 5 files respectively). For a bounded download, use
``fetch_criteo_uvet(split="test", part=1)``. Loading an entire split requires
several gigabytes of memory. Binary-outcome Qini and uplift AUC metrics require
binary treatment and outcomes.

Credit Artem Betlei, Mariia Vladimirova, Victor Girou and Thibaud Rahier,
*UVET: A Partitioning Approach for Continuous Treatment Assignment At Scale*
(NeurIPS 2026). The mirror partitions and gzip-compresses the CSVs, retaining the
original rows, header and order within each split. Data and release parts are
licensed under CC BY-NC-SA 4.0.

`Criteo dataset and evaluation guidance <https://huggingface.co/datasets/criteo/uvet-benchmark>`_ ·
`CC BY-NC-SA 4.0 <https://creativecommons.org/licenses/by-nc-sa/4.0/>`_
