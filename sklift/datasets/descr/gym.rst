Gym attendance incentive experiments
------------------------------------

Simon Condliffe, Ebru Isgin and Matt Saboe studied financial incentives for gym
attendance. The released CSV has 389 rows. The authors' flags select 196 rows in
experiment 1 and 94 in experiment 2, with 45 participants in both experiments.
Keep the experiments separate when evaluating a treatment contrast.

The loader returns the original color-coded arm (``group_str``) and the number of
visits during the experiment (``total_visits_exp``). Experiment 1 includes green,
red, yellow and aqua. Experiment 2 includes green and grey. For a binary comparison,
select two arms and encode the reference as 0. The features are age and attendance
before the intervention. The source file also contains treatment and post-assignment
variables, including prize receipts and visits after the intervention.

Copyright 2026 Ebru Isgin, Simon Condliffe and Matt Saboe. The release stores the
authors' CSV with lossless gzip compression under CC BY 4.0.

`Original dataset and DOI <https://doi.org/10.5281/zenodo.18866086>`_ ·
`CC BY 4.0 <https://creativecommons.org/licenses/by/4.0/>`_
