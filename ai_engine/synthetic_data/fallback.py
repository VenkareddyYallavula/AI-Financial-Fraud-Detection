import pandas as pd
import numpy as np


def generate_fallback(frame, count=500):
    numeric = frame.select_dtypes(include=[np.number]).columns
    generated = frame[numeric].drop(columns=["is_fraud"], errors="ignore").sample(count, replace=True, random_state=42)
    noise = np.random.default_rng(42)
    for column in generated:
        std = float(generated[column].std() or 1)
        generated[column] = generated[column] + noise.normal(0, std * 0.02, len(generated))
    if "is_fraud" in frame:
        generated["is_fraud"] = frame["is_fraud"].sample(count, replace=True, random_state=42).values
    return generated


def compare_distributions(original, synthetic):
    columns = [column for column in original.select_dtypes(include=[np.number]).columns if column != "is_fraud" and column in synthetic]
    return {
        column: {
            "original_mean": float(original[column].mean()),
            "synthetic_mean": float(synthetic[column].mean()),
            "original_min": float(original[column].min()),
            "synthetic_min": float(synthetic[column].min()),
        }
        for column in columns[:10]
    }
