from sklearn.linear_model import LogisticRegression
from sklift.datasets import make_uplift_classification
from sklift.models import TLearner

X, y, t = make_uplift_classification(random_state=42)
model = TLearner(LogisticRegression())
model.fit(X[1:], y[1:], t[1:])

uplift = model.predict(X[:1])[0, 0]
print(f"{100 * uplift:+.1f} pp")
