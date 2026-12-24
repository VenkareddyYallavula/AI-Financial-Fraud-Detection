from dataclasses import dataclass
import pandas as pd


@dataclass
class DatasetProfile:
    rows: int
    columns: list[str]
    missing: dict[str, int]
    duplicates: int
    fraud_count: int | None
    legitimate_count: int | None


def load_csv(path: str, mapping: dict[str, str] | None = None) -> pd.DataFrame:
    frame = pd.read_csv(path)
    if mapping:
        aliases = {source: target for target, source in mapping.items()}
        frame = frame.rename(columns=aliases)
    for column in ("amount", "is_fraud", "fraud"):
        if column in frame.columns:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
    if "is_fraud" not in frame.columns and "fraud" in frame.columns:
        frame["is_fraud"] = frame["fraud"]
    return frame


def profile(frame: pd.DataFrame) -> DatasetProfile:
    label = frame["is_fraud"] if "is_fraud" in frame else frame.get("fraud")
    counts = label.value_counts(dropna=True).to_dict() if label is not None else {}
    return DatasetProfile(
        rows=len(frame),
        columns=list(frame.columns),
        missing={column: int(count) for column, count in frame.isna().sum().items()},
        duplicates=int(frame.duplicated().sum()),
        fraud_count=int(counts.get(1, 0)) if counts else None,
        legitimate_count=int(counts.get(0, 0)) if counts else None,
    )


def chronological_split(frame: pd.DataFrame, ratios=(0.70, 0.15, 0.15)):
    if "timestamp" in frame.columns:
        frame = frame.sort_values("timestamp")
    n = len(frame)
    train_end = int(n * ratios[0])
    validation_end = train_end + int(n * ratios[1])
    return frame.iloc[:train_end].copy(), frame.iloc[train_end:validation_end].copy(), frame.iloc[validation_end:].copy()
