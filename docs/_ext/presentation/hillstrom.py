"""Reproduce the homepage comparison on the Hillstrom email experiment.

Run with Python 3.11 and scikit-uplift >= 0.8. The first run downloads the
public Hillstrom dataset. The reference fit uses scikit-learn 1.9.1.
The example prints a CSV table of aggregates, without customer records.
"""
import csv
import sys

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklift.datasets import fetch_hillstrom
from sklift.models import TLearner


def compare():
    X, y, treatment = fetch_hillstrom(target_col='visit', return_X_y_t=True)
    keep = treatment.isin(['No E-Mail', 'Mens E-Mail'])
    X = X.loc[keep].reset_index(drop=True)
    y = y[keep].to_numpy(dtype=int)
    treatment = treatment[keep].reset_index(drop=True)
    train, test = train_test_split(np.arange(len(X)), test_size=0.30, random_state=42)
    preprocess = ColumnTransformer([
        ('numeric', StandardScaler(), ['recency', 'history']),
        ('binary', 'passthrough', ['mens', 'womens', 'newbie']),
        ('categorical', OneHotEncoder(handle_unknown='ignore'), ['zip_code', 'channel']),
    ])
    model = TLearner(make_pipeline(
        preprocess, LogisticRegression(max_iter=1000, random_state=42)
    ), control='No E-Mail')
    model.fit(X.iloc[train], y[train], treatment.iloc[train])
    p = model.predict_outcomes(X.iloc[test])
    assert list(model.outcome_labels_) == ['No E-Mail', 'Mens E-Mail']

    # Resolve ties identically in both rankings, without consulting the outcomes.
    n = len(test)
    ties = np.random.default_rng(2026).permutation(n)
    ranks = [np.lexsort((ties, -score)) for score in (p[:, 1], p[:, 1] - p[:, 0])]
    # Equal assignment probabilities after restricting to these two arms.
    treated = treatment.iloc[test].to_numpy() == 'Mens E-Mail'
    contribution = np.where(treated, 2, -2) * y[test]
    for percent in range(101):
        k = round(n * percent / 100)
        chosen = np.zeros((2, n), dtype=bool)
        for mask, order in zip(chosen, ranks):
            mask[order[:k]] = True
        response, uplift = chosen * contribution
        delta = uplift - response
        yield {
            'percent': percent, 'k': k,
            'response': int(response.sum()), 'uplift': int(uplift.sum()),
            'overlap': int((chosen[0] & chosen[1]).sum()),
            'delta': int(delta.sum()),
            'delta_se': round(float(np.std(delta, ddof=1) * np.sqrt(n)), 5),
        }


if __name__ == '__main__':
    rows = list(compare())
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0])
    writer.writeheader()
    writer.writerows(rows)
