Lazada voucher experiment
-------------------------

The DESCN authors released two samples from Lazada's voucher campaign. The training
sample has 926,669 rows collected under the production targeting policy. In the
181,669-row test sample, vouchers were randomly assigned. Use the original test
split to evaluate an uplift ranking. Both splits provide 83 numeric features,
the binary response ``label`` and voucher assignment ``is_treat``. The row identifier
``data_id`` is excluded from the features.

scikit-uplift-data hosts the original ZIP, including its two-clause BSD-style
license and copyright notices. Credit Kailiang Zhong and coauthors, *DESCN:
Deep Entire Space Cross Networks for Individual Treatment Effect Estimation* (KDD 2022).

`Authors' data and license <https://github.com/kailiang-zhong/DESCN/tree/main/data/Lazada_dataset>`_ ·
`Paper <https://arxiv.org/abs/2207.09920>`_
