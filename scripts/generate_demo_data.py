from pathlib import Path
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
np.random.seed(42)
rows = 5000
timestamp = pd.Timestamp("2026-01-01") + pd.to_timedelta(np.cumsum(np.random.exponential(8, rows)), unit="minutes")
fraud = (np.random.random(rows) < 0.035).astype(int)
amount = np.round(np.where(fraud == 1, np.random.lognormal(10.2, 1.2, rows), np.random.lognormal(8.0, 0.9, rows)), 2)
velocity = np.where(fraud == 1, np.random.randint(8, 40, rows), np.random.randint(0, 8, rows))
frequency = np.where(fraud == 1, np.random.randint(5, 25, rows), np.random.randint(0, 10, rows))
account_age = np.random.randint(1, 3000, rows)
hour = timestamp.hour
amount_deviation = np.where(fraud == 1, np.random.uniform(2.5, 12, rows), np.random.normal(0.2, 0.8, rows))

frame = pd.DataFrame({
    "transaction_id": [f"TXN-{i:06d}" for i in range(rows)],
    "timestamp": timestamp,
    "amount": amount,
    "sender_account": [f"ACC-{np.random.randint(1, 350):04d}" for _ in range(rows)],
    "receiver_account": [f"ACC-{np.random.randint(350, 700):04d}" for _ in range(rows)],
    "merchant_id": [f"MRC-{np.random.randint(1, 80):03d}" for _ in range(rows)],
    "device_id": [f"DEV-{np.random.randint(1, 500):04d}" for _ in range(rows)],
    "transaction_type": np.random.choice(["TRANSFER", "PAYMENT", "CASH_OUT", "PURCHASE"], rows),
    "location": np.random.choice(["IN", "US", "SG", "AE", "GB"], rows),
    "velocity": velocity,
    "frequency": frequency,
    "account_age": account_age,
    "hour": hour,
    "amount_deviation": amount_deviation,
    "is_fraud": fraud,
})
output = ROOT / "data" / "raw" / "demo_transactions.csv"
frame.to_csv(output, index=False)
print(output)
