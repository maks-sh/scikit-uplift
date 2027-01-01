from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklift.datasets import fetch_hillstrom
from sklift.models import TLearner

X, outcomes, arm = fetch_hillstrom(target_col="all", return_X_y_t=True)
y = outcomes["visit"]
keep = arm.isin(["Mens E-Mail", "No E-Mail"])
X = X.loc[keep, ["recency", "history"]]
w = (arm[keep] == "Mens E-Mail").astype(int)
train, test = train_test_split(X.index, test_size=0.3, random_state=42)

tree = DecisionTreeClassifier(max_depth=4, min_samples_leaf=200, random_state=42)
model = TLearner(tree)
model.fit(X.loc[train], y.loc[train], w.loc[train])
X_test = X.loc[test]
score = model.predict(X_test).reshape(-1)
y_test, w_test = y.loc[test].to_numpy(), w.loc[test].to_numpy()
