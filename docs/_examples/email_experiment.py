import numpy as np

X_train = np.zeros((80, 1))
treatment_train = ["A"] * 20 + ["B"] * 20 + ["C"] * 40
y_train = [1] * 10 + [0] * 10 + [1] * 2 + [0] * 18 + [1] * 8 + [0] * 32
X_test = np.array([[0]])
allocation = {"A": 0.25, "B": 0.25, "C": 0.50}
