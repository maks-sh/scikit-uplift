Michigan household experiment
-----------------------------

Alan S. Gerber, Donald P. Green and Christopher W. Larimer studied turnout in
Michigan's August 2006 primary election. The researchers randomly assigned
households within geographic blocks to no mailing (0), Hawthorne (1), Civic
Duty (2), Neighbors (3) or Self (4). The outcome, ``voted``, records participation
(1 for yes, 0 for no). It does not record vote choice.

The 344,084 rows represent 180,002 households in 10,000 blocks. A household
has one assignment. Keep each block together when splitting the data and
account for dependence within blocks when estimating uncertainty. A row
average weights larger households more heavily. Neighbors may affect one
another, so a comparison of arms may include spillovers.

In 9,997 blocks the counts of households in arms 0 through 4 are (10, 2, 2, 2, 2).
The other three have counts (9, 3, 2, 2, 2), (10, 2, 3, 2, 2) and (10, 3, 2, 2, 2).
The loader does not infer assignment probabilities from these counts.

The features are general and primary election participation indicators
(``g`` and ``p`` for 2000, 2002 and 2004) and household size (``hh_size``).
``g2004`` is constant in this sample. There are no missing values in the
returned columns. The loader excludes sex, birth year and mailing-specific
fields. It preserves household IDs as text because two have fractional
values. Use both IDs only for grouping.

The cache holds the original file, including the omitted columns. Use a
private cache and report aggregate statistics. The Yale Dataverse V2.0
dataset is dedicated to the public domain under CC0 1.0. This dedication
does not waive other people's privacy rights.

`Dataset and design <https://doi.org/10.60600/YU/CGMWNW>`_ ·
`File 42238 dictionary <https://dataverse.yale.edu/api/access/datafile/42238/metadata>`_ ·
`Study <https://doi.org/10.1017/S000305540808009X>`_ ·
`CC0 1.0 <https://creativecommons.org/publicdomain/zero/1.0/>`_
