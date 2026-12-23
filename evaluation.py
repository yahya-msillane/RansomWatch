import pandas as pd
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from detector import RansomDetector, samples

def run_evaluation(seed=2026, detector=None):
    x, y, names = samples(seed)
    outputs = (detector or RansomDetector()).predict(x)
    pred = outputs[3]
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    metrics = {
        "Accuracy": accuracy_score(y, pred),
        "Precision": precision_score(y, pred, zero_division=0),
        "Recall": recall_score(y, pred, zero_division=0),
        "F1": f1_score(y, pred, zero_division=0),
        "False-positive rate": fp / max(fp + tn, 1),
        "False positives": int(fp),
        "False negatives": int(fn),
        "True positives": int(tp),
        "True negatives": int(tn),
    }
    matrix = pd.DataFrame([[tn, fp], [fn, tp]],
        index=["Actual normal", "Actual simulated mass-change"],
        columns=["Predicted normal", "Predicted suspicious"])
    table = pd.DataFrame(dict(zip(["Baseline", "Isolation Forest", "Random Forest", "Combined"], outputs[:4])))
    table["Windows"] = 1
    table["False positives"] = pred & (y == 0)
    return metrics, matrix, table.groupby(names).sum()
