import json
from pathlib import Path
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, average_precision_score, confusion_matrix
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier
from lightgbm import LGBMClassifier


FEATURE_COLUMNS = ["amount", "velocity", "frequency", "account_age", "hour", "amount_deviation"]


def prepare_features(frame: pd.DataFrame) -> pd.DataFrame:
    result = pd.DataFrame(index=frame.index)
    result["amount"] = pd.to_numeric(frame.get("amount"), errors="coerce").fillna(0).clip(0)
    result["velocity"] = pd.to_numeric(frame.get("velocity"), errors="coerce").fillna(0).clip(0)
    result["frequency"] = pd.to_numeric(frame.get("frequency"), errors="coerce").fillna(0).clip(0)
    result["account_age"] = pd.to_numeric(frame.get("account_age"), errors="coerce").fillna(365).clip(0)
    result["hour"] = pd.to_numeric(frame.get("hour"), errors="coerce").fillna(12).clip(0, 23)
    result["amount_deviation"] = pd.to_numeric(frame.get("amount_deviation"), errors="coerce").fillna(0)
    return result


def train_all(train: pd.DataFrame, label_column="is_fraud"):
    x_train = prepare_features(train)
    y_train = pd.to_numeric(train[label_column], errors="coerce").fillna(0).astype(int)
    models = {
        "logistic_regression": Pipeline([("scale", StandardScaler()), ("model", LogisticRegression(max_iter=500, class_weight="balanced"))]),
        "random_forest": RandomForestClassifier(n_estimators=120, max_depth=10, class_weight="balanced", random_state=42, n_jobs=-1),
        "xgboost": XGBClassifier(n_estimators=120, max_depth=5, learning_rate=0.08, scale_pos_weight=max(1, int((y_train == 0).sum() / max(1, (y_train == 1).sum()))), eval_metric="logloss", random_state=42),
        "lightgbm": LGBMClassifier(n_estimators=120, max_depth=5, class_weight="balanced", random_state=42, verbose=-1),
    }
    for name, model in models.items():
        model.fit(x_train, y_train)
    return models


def evaluate(models, frame: pd.DataFrame, label_column="is_fraud"):
    x = prepare_features(frame)
    y = pd.to_numeric(frame[label_column], errors="coerce").fillna(0).astype(int)
    output = {}
    for name, model in models.items():
        probability = model.predict_proba(x)[:, 1]
        prediction = (probability >= 0.5).astype(int)
        tn, fp, fn, tp = confusion_matrix(y, prediction, labels=[0, 1]).ravel()
        output[name] = {
            "accuracy": float(accuracy_score(y, prediction)),
            "precision": float(precision_score(y, prediction, zero_division=0)),
            "recall": float(recall_score(y, prediction, zero_division=0)),
            "f1": float(f1_score(y, prediction, zero_division=0)),
            "roc_auc": float(roc_auc_score(y, probability)) if y.nunique() > 1 else 0.0,
            "pr_auc": float(average_precision_score(y, probability)) if y.nunique() > 1 else 0.0,
            "false_positive_rate": float(fp / (fp + tn)) if fp + tn else 0.0,
            "confusion_matrix": [[int(tn), int(fp)], [int(fn), int(tp)]],
        }
    return output


def save_models(models, directory="artifacts/models", metrics=None):
    path = Path(directory)
    path.mkdir(parents=True, exist_ok=True)
    for name, model in models.items():
        joblib.dump(model, path / f"{name}.joblib")
    if metrics is not None:
        metrics_path = Path("artifacts/metrics")
        metrics_path.mkdir(parents=True, exist_ok=True)
        (metrics_path / "model_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
