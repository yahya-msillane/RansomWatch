import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from features import FEATURE_COLUMNS

def samples(seed, n=300):
    """Generate consistent counts for each synthetic five-second window."""
    rng = np.random.default_rng(seed)
    rows, names = [], []
    for name in ("Office", "Backup", "Copy", "Compression", "Batch rename", "Mass change"):
        for _ in range(n):
            size = int(rng.integers(1, 111))
            c, m, r, changes = size, size * int(rng.integers(0, 5)), 0, 0
            if name == "Office":
                c, m, r = rng.integers([0, 1, 0], [6, 20, 4])
                changes = rng.binomial(r, .4)
            elif name == "Copy":
                m = rng.binomial(size, .8)
            elif name == "Compression":
                c, m, r = 1, size, int(rng.integers(0, 2))
                changes = r
            elif name == "Batch rename":
                c, m, r = 0, 0, size
                changes = rng.binomial(r, .08)
            elif name == "Mass change":
                r = size
                changes = rng.binomial(r, rng.uniform(.3, 1))
                if rng.random() < .4:
                    c = m = 0
            total = c + m + r
            paths = max(c, r, 1)
            rows.append([c, m, r, total, paths, r / total,
                         min(paths, rng.choice([1, 1, 1, 2, 4])), changes])
            names.append(name)
    names = np.array(names)
    return np.array(rows, float), (names == "Mass change").astype(int), names

class RansomDetector:
    def __init__(self, event_threshold=18, random_state=17):
        self.event_threshold = event_threshold
        x, y, _ = samples(random_state)
        self.iso = IsolationForest(n_estimators=120, random_state=random_state).fit(x[y == 0])
        self.rf = RandomForestClassifier(n_estimators=160, max_depth=10,
            class_weight="balanced", random_state=random_state).fit(x, y)
        val, labels, _ = samples(random_state + 1, 120)
        self.iso_limit = np.quantile(self.iso.score_samples(val[labels == 0]), .02)
        prob = self.rf.predict_proba(val)[:, 1]
        # Prefer recall subject to a 1% validation false-positive budget.
        self.rf_limit = next((t for t in np.arange(.5, 1.01, .05)
                              if np.mean(prob[labels == 0] >= t) <= .01), 1.)

    def predict(self, x):
        col = lambda key: x[:, FEATURE_COLUMNS.index(key)]
        baseline = col("modified") + col("renamed") >= self.event_threshold
        anomaly = self.iso.score_samples(x)
        iso = anomaly < self.iso_limit
        prob = self.rf.predict_proba(x)[:, 1]
        rf = prob >= self.rf_limit
        alert = rf & (baseline | iso)
        return baseline, iso, rf, alert, anomaly, prob

    def score(self, features):
        x = np.array([[features[k] for k in FEATURE_COLUMNS]], float)
        base, iso, rf, alert, anomaly, prob = [a[0].item() for a in self.predict(x)]
        return dict(baseline_flag=base, isolation_flag=iso, isolation_score=round(anomaly, 4),
                    random_forest_probability=round(prob, 4), random_forest_flag=rf,
                    alert=alert, score=round(prob, 4),
                    reason=f"{features['renamed']} renames, {features['extension_changes']} extension changes. "
                           f"RF confirmed by {'baseline' if base else 'Isolation Forest'}." if alert
                           else "No confirmed RF alert.")
