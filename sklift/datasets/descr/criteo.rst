Criteo Uplift Modeling Dataset
================================
This is a copy of `Criteo AI Lab Uplift Prediction dataset <https://ailab.criteo.com/criteo-uplift-prediction-dataset/>`_.

Data description
################

Criteo randomly assigned customers to an advertising campaign or a control group.
The advertiser could bid only for customers assigned to the campaign. Whether
an ad was shown to a customer also depended on the auction result.


Fields
################

Here is a detailed description of the fields (they are comma-separated in the file):

* **f0, f1, f2, f3, f4, f5, f6, f7, f8, f9, f10, f11**: feature values (dense, float)
* **treatment**: random assignment (1 = eligible for bidding, 0 = control)
* **exposure**: ad delivery (1 = ad shown, 0 = no ad shown)
* **conversion**: whether a conversion occurred for this user (binary, label)
* **visit**: whether a visit occurred for this user (binary, label)


Key figures
################
* Format: CSV
* Size: 297M (compressed) 3,2GB (uncompressed)
* Rows: 13,979,592
* Response Ratio:

    * Average `Visit` Rate: .046992
    * Average `Conversion` Rate: .00292

* Treatment Ratio: .85



This dataset is released along with the paper:
“*A Large Scale Benchmark for Uplift Modeling*"
Eustache Diemert, Artem Betlei, Christophe Renaudin; (Criteo AI Lab), Massih-Reza Amini (LIG, Grenoble INP)
This work was published in: `AdKDD 2018  <https://adkdd-targetad.wixsite.com/2018/>`_ Workshop, in conjunction with KDD 2018.
