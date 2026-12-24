from collections import deque
import numpy as np


class OnlineMonitor:
    def __init__(self, window=200):
        self.amounts = deque(maxlen=window)
        self.version = 1

    def ingest(self, amount, probability):
        self.amounts.append(float(amount))
        baseline = float(np.mean(self.amounts)) if self.amounts else float(amount)
        drift = abs(float(amount) - baseline) / max(baseline, 1.0)
        return {
            "probability": float(probability),
            "amount_drift_ratio": round(drift, 6),
            "drift_detected": drift > 0.5,
            "model_version": self.version,
            "label_policy": "Only verified feedback may update training data.",
        }
