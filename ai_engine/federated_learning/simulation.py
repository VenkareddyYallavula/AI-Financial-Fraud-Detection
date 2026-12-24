import pandas as pd
from sklearn.linear_model import LogisticRegression


def __partition_ranges(length, partitions):
    base, remainder = divmod(length, partitions)
    start = 0
    for index in range(partitions):
        size = base + (1 if index < remainder else 0)
        yield start, start + size
        start += size


def federated_simulation(frame, partitions=3, label_column="is_fraud"):
    if partitions < 1:
        raise ValueError("partitions must be at least 1")
    feature_columns = [column for column in ("amount", "velocity", "frequency", "account_age", "hour", "amount_deviation") if column in frame]
    chunks = [chunk for chunk in (frame.iloc[start:end] for start, end in __partition_ranges(len(frame), partitions)) if len(chunk)]
    weights = []
    for chunk in chunks:
        x = chunk[feature_columns].fillna(0)
        y = chunk[label_column].fillna(0).astype(int)
        if y.nunique() < 2:
            continue
        model = LogisticRegression(max_iter=300, class_weight="balanced")
        model.fit(x, y)
        weights.append((len(chunk), model.coef_[0], model.intercept_[0]))
    if not weights:
        return {
            "institutions": partitions,
            "aggregated_model": "No valid federated update",
            "feature_names": feature_columns,
            "average_coef": [0.0] * len(feature_columns),
            "average_intercept": 0.0,
            "limitation": "No partition contained both labels, so no client model was aggregated.",
        }
    total = sum(weight[0] for weight in weights)
    average_coef = sum(weight[0] * weight[1] for weight in weights) / total
    average_intercept = sum(weight[0] * weight[2] for weight in weights) / total
    return {
        "institutions": partitions,
        "aggregated_model": "FedAvg-style logistic parameter average",
        "feature_names": feature_columns,
        "average_coef": average_coef.tolist(),
        "average_intercept": float(average_intercept),
        "limitation": "This is a simulated partition study. It does not provide secure transport or cross-institution aggregation.",
    }
