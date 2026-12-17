import pandas as pd
import sys
sys.stdout.reconfigure(encoding="utf-8")
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from pipeline import PetitionTriage

triage = PetitionTriage()
test = pd.read_csv("data/test.csv")

preds = [triage.predict(t) for t in test["text"]]
test["pred_dept"] = [p["department"] for p in preds]
test["pred_urg"] = [p["urgency"] for p in preds]

print("=== Department accuracy (test set) ===")
print(f"Overall: {accuracy_score(test['department'], test['pred_dept']):.1%}")
print(classification_report(test["department"], test["pred_dept"], zero_division=0))

print("=== Urgency accuracy (test set) ===")
print(f"Overall: {accuracy_score(test['urgency'], test['pred_urg']):.1%}")

print("=== By language (department accuracy) ===")
for lang, g in test.groupby("language"):
    print(f"{lang}: {accuracy_score(g['department'], g['pred_dept']):.1%} ({len(g)} petitions)")

print("=== Confusion matrix (department) ===")
labels = sorted(test["department"].unique())
print(pd.DataFrame(confusion_matrix(test["department"], test["pred_dept"], labels=labels),
                   index=labels, columns=labels))

errors = test[test["department"] != test["pred_dept"]]
print(f"=== Department errors: {len(errors)} ===")
print(errors[["text", "department", "pred_dept", "language"]].head(10).to_string())

test.to_csv("data/test_results.csv", index=False)