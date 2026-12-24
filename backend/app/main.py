from datetime import datetime
from pathlib import Path
import pandas as pd
from fastapi import FastAPI, UploadFile, File, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .database import init_db, SessionLocal
from .models import Transaction as TransactionRecord, FraudPrediction, FraudAlert
from .schemas import TransactionInput
from ai_engine.preprocessing import load_csv, profile, chronological_split
from ai_engine.machine_learning.baseline_models import train_all, evaluate, prepare_features, save_models
from ai_engine.temporal_graph.graph_builder import build_transaction_graph
from ai_engine.llm_agent.investigation_agent import InvestigationAgent
from ai_engine.rag.knowledge_base import LightweightKnowledgeBase
from ai_engine.explainability.explain import shap_style_explanation, dice_style_counterfactual
from ai_engine.privacy.privacy_demo import homomorphic_demo, secure_multiparty_demo
from ai_engine.federated_learning.simulation import federated_simulation
from ai_engine.synthetic_data.fallback import generate_fallback, compare_distributions
from ai_engine.adversarial.art_module import robustness_summary
from ai_engine.online_learning.online_monitor import OnlineMonitor
import os
import time
import bcrypt
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from sqlalchemy import select
from .models import User
from .models import (
    InvestigationCase,
    ResolutionDecision,
    ResolutionEvidence,
    InvestigatorApproval,
    ResolutionAuditLog,
)
import json


ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data" / "raw" / "demo_transactions.csv"
app = FastAPI(title="AI-Driven Financial Fraud Detection", version="1.0")
allowed_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app_state = {
    "frame": pd.DataFrame(),
    "models": {},
    "metrics": {},
    "graph": {"nodes": [], "edges": []},
    "monitor": OnlineMonitor(),
}
investigator = InvestigationAgent()
knowledge = LightweightKnowledgeBase()
session_secret = os.getenv("SESSION_SECRET", "development-only-change-this-session-secret")
session_serializer = URLSafeTimedSerializer(session_secret, salt="ai-finguard-session")
login_attempts = {}


def password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def password_verify(password: str, encoded: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), encoded.encode("utf-8"))
    except ValueError:
        return False


def seed_demo_user():
    demo_email = os.getenv("DEMO_ADMIN_EMAIL", "admin@gmail.com")
    demo_password = os.getenv("DEMO_ADMIN_PASSWORD", "Admin@123")
    session = SessionLocal()
    try:
        user = session.scalar(select(User).where(User.email == demo_email))
        if user is None:
            session.add(User(
                email=demo_email,
                full_name="Demo Administrator",
                password_hash=password_hash(demo_password),
                username="admin",
                role="admin",
                is_active=True,
            ))
        session.commit()
    finally:
        session.close()


def risk_category(probability: float):
    if probability >= 0.90:
        return "Critical Risk"
    if probability >= 0.70:
        return "High Risk"
    if probability >= 0.40:
        return "Medium Risk"
    return "Low Risk"


def choose_probability(features: pd.DataFrame):
    if app_state["models"]:
        model = app_state["models"].get("random_forest")
        if model is not None:
            return float(model.predict_proba(features)[0, 1])
    amount = float(features.iloc[0].get("amount", 0))
    velocity = float(features.iloc[0].get("velocity", 0))
    return min(0.99, 0.05 + amount / 100000 + velocity * 0.025)


def choose_probability_series(frame: pd.DataFrame):
    features = prepare_features(frame)
    if app_state["models"]:
        model = app_state["models"].get("random_forest")
        if model is not None:
            return model.predict_proba(features)[:, 1]
    amount = pd.to_numeric(features["amount"], errors="coerce").fillna(0)
    velocity = pd.to_numeric(features["velocity"], errors="coerce").fillna(0)
    return (0.05 + amount / 100000 + velocity * 0.025).clip(upper=0.99).to_numpy()


@app.on_event("startup")
def startup():
    init_db()
    seed_demo_user()
    if not DATA_PATH.exists():
        return
    frame = load_csv(str(DATA_PATH))
    app_state["frame"] = frame
    train, validation, test = chronological_split(frame)
    if "is_fraud" in frame and len(train) > 100 and train["is_fraud"].nunique() > 1:
        models = train_all(train)
        metrics = evaluate(models, test)
        save_models(models, metrics=metrics)
        app_state["models"] = models
        app_state["metrics"] = metrics
    app_state["graph"] = build_transaction_graph(frame.head(500))


def current_user(request: Request):
    cookie = request.cookies.get("aifg_session")
    if not cookie:
        return None
    try:
        data = session_serializer.loads(cookie, max_age=60 * 60 * 8)
    except (BadSignature, SignatureExpired):
        return None
    session = SessionLocal()
    try:
        user = session.get(User, int(data["user_id"]))
        if user is None or not user.is_active:
            return None
        return {"id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role}
    finally:
        session.close()


@app.middleware("http")
async def protect_private_routes(request: Request, call_next):
    path = request.url.path
    public_paths = {
        "/", "/login", "/register", "/forgot-password", "/reset-password", "/unauthorized",
        "/app.js", "/app.css", "/landing.css", "/assets/app.js", "/assets/styles.css",
        "/api/health", "/api/auth/login", "/api/auth/register",
        "/api/auth/forgot-password", "/api/auth/reset-password",
        "/api/auth/demo",
        "/api/auth/me", "/docs", "/openapi.json",
    }
    if path.startswith("/assets/") or path.startswith("/docs") or path.startswith("/openapi"):
        return await call_next(request)
    if path in public_paths:
        return await call_next(request)
    if path.startswith("/api/"):
        if current_user(request) is None:
            return Response(
                content='{"detail":"Authentication required"}',
                status_code=401,
                media_type="application/json",
            )
    if path == "/app":
        if current_user(request) is None:
            return Response(status_code=307, headers={"Location": "/login"})
    return await call_next(request)


@app.post("/api/auth/login")
def auth_login(payload: dict, response: Response):
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    now = time.time()
    attempts = login_attempts.get(email, [])
    attempts = [attempt for attempt in attempts if now - attempt < 15 * 60]
    if len(attempts) >= 5:
        login_attempts[email] = attempts
        raise HTTPException(429, "Too many login attempts. Try again later.")
    session = SessionLocal()
    try:
        user = session.scalar(select(User).where(User.email == email))
        if user is None or not user.is_active or not password_verify(password, user.password_hash):
            attempts.append(now)
            login_attempts[email] = attempts
            raise HTTPException(401, "Invalid email or password")
    finally:
        session.close()
    login_attempts.pop(email, None)
    cookie_value = session_serializer.dumps({"user_id": user.id})
    secure = os.getenv("COOKIE_SECURE", "false").lower() == "true"
    response.set_cookie(
        "aifg_session",
        cookie_value,
        httponly=True,
        secure=secure,
        samesite="lax",
        max_age=60 * 60 * 8,
        path="/",
    )
    return {"authenticated": True, "user": {"email": user.email, "full_name": user.full_name, "role": user.role}}


@app.post("/api/auth/demo")
def auth_demo(response: Response):
    email = os.getenv("DEMO_ADMIN_EMAIL", "admin@gmail.com")
    password = os.getenv("DEMO_ADMIN_PASSWORD", "Admin@123")
    session = SessionLocal()
    try:
        user = session.scalar(select(User).where(User.email == email.lower()))
        if user is None or not password_verify(password, user.password_hash):
            raise HTTPException(503, "Demo account is unavailable")
    finally:
        session.close()
    cookie_value = session_serializer.dumps({"user_id": user.id})
    secure = os.getenv("COOKIE_SECURE", "false").lower() == "true"
    response.set_cookie("aifg_session", cookie_value, httponly=True, secure=secure, samesite="lax", max_age=60 * 60 * 8, path="/")
    return {"authenticated": True, "user": {"email": user.email, "full_name": user.full_name, "role": "demo_viewer"}}


@app.post("/api/auth/register")
def auth_register(payload: dict):
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    full_name = str(payload.get("full_name", "")).strip()
    if "@" not in email or len(password) < 10 or not full_name:
        raise HTTPException(400, "Provide a name, valid email, and a password of at least 10 characters")
    session = SessionLocal()
    try:
        if session.scalar(select(User).where(User.email == email)):
            raise HTTPException(409, "An account with this email already exists")
        session.add(User(
            email=email,
            full_name=full_name,
            password_hash=password_hash(password),
            role="analyst",
            is_active=True,
        ))
        session.commit()
    finally:
        session.close()
    return {"registered": True, "message": "Account created. Sign in to continue."}


@app.post("/api/auth/logout")
def auth_logout(response: Response):
    response.delete_cookie("aifg_session", path="/")
    return {"authenticated": False}


@app.get("/api/auth/me")
def auth_me(request: Request):
    user = current_user(request)
    if user is None:
        raise HTTPException(401, "Authentication required")
    return user


@app.post("/api/auth/forgot-password")
def forgot_password(payload: dict):
    email = str(payload.get("email", "")).strip().lower()
    reset_token = session_serializer.dumps({"email": email, "purpose": "password_reset"})
    return {
        "accepted": True,
        "message": "If the account exists, password reset instructions are available.",
        "development_reset_token": reset_token if os.getenv("APP_ENV", "development") == "development" else None,
    }


@app.post("/api/auth/reset-password")
def reset_password(payload: dict):
    token = str(payload.get("token", ""))
    password = str(payload.get("password", ""))
    if len(password) < 10:
        raise HTTPException(400, "Password must contain at least 10 characters")
    try:
        data = session_serializer.loads(token, max_age=60 * 30)
    except (BadSignature, SignatureExpired):
        raise HTTPException(400, "Reset link is invalid or expired")
    if data.get("purpose") != "password_reset":
        raise HTTPException(400, "Invalid reset token")
    session = SessionLocal()
    try:
        user = session.scalar(select(User).where(User.email == data["email"]))
        if user is None:
            raise HTTPException(404, "Account not found")
        user.password_hash = password_hash(password)
        session.commit()
    finally:
        session.close()
    return {"reset": True}


@app.get("/api/health")
def health():
    return {"status": "ok", "dataset_loaded": not app_state["frame"].empty, "models_loaded": bool(app_state["models"]), "timestamp": datetime.utcnow().isoformat()}


@app.post("/api/transactions")
def create_transaction(payload: TransactionInput):
    frame = pd.DataFrame([payload.model_dump()])
    frame["timestamp"] = payload.timestamp or datetime.utcnow()
    frame["is_fraud"] = payload.is_fraud
    frame["velocity"] = 0
    frame["frequency"] = 0
    frame["account_age"] = 365
    frame["hour"] = frame["timestamp"].iloc[0].hour
    frame["amount_deviation"] = 0
    features = prepare_features(frame)
    probability = choose_probability(features)
    category = risk_category(probability)
    record = {
        "transaction_id": payload.transaction_id,
        "timestamp": frame["timestamp"].iloc[0].isoformat(),
        "amount": payload.amount,
        "sender_account": payload.sender_account,
        "receiver_account": payload.receiver_account,
        "merchant_id": payload.merchant_id,
        "device_id": payload.device_id,
        "transaction_type": payload.transaction_type,
        "location": payload.location,
    }
    return prediction_payload(record, probability)


@app.post("/api/predict")
def predict(payload: TransactionInput):
    return create_transaction(payload)


def prediction_payload(transaction, probability):
    features = {
        "amount": transaction["amount"],
        "velocity": 0,
        "frequency": 0,
        "account_age": 365,
        "hour": datetime.utcnow().hour,
        "amount_deviation": 0,
    }
    category = risk_category(probability)
    explanation = shap_style_explanation(features, probability)
    return {
        "currency": "INR",
        "currency_symbol": "₹",
        "transaction": transaction,
        "probability": round(probability, 6),
        "risk_category": category,
        "model_prediction": "Fraud risk" if probability >= 0.5 else "Legitimate",
        "explanation": explanation,
        "investigation_priority": "Critical" if probability >= 0.90 else "High" if probability >= 0.70 else "Routine",
    }


@app.get("/api/transactions")
def list_transactions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    search: str | None = None,
    risk_level: str | None = None,
):
    frame = app_state["frame"]
    if frame.empty:
        return {"items": [], "total": 0, "page": page, "page_size": page_size}
    if search:
        mask = frame.astype(str).apply(lambda column: column.str.contains(search, case=False, na=False)).any(axis=1)
        frame = frame.loc[mask]
    matching_rows = frame
    if risk_level:
        matching_rows = frame.copy()
        probabilities = choose_probability_series(matching_rows)
        matching_rows = matching_rows.assign(
            _risk_category=[risk_category(float(probability)) for probability in probabilities]
        )
        matching_rows = matching_rows.loc[
            matching_rows["_risk_category"].str.lower().str.contains(risk_level.lower(), na=False)
        ].drop(columns=["_risk_category"])
    frame = matching_rows
    start = (page - 1) * page_size
    subset = frame.iloc[start:start + page_size]
    items = []
    for _, row in subset.iterrows():
        features = prepare_features(pd.DataFrame([row.to_dict()]))
        probability = choose_probability(features)
        items.append({
            "transaction_id": str(row.get("transaction_id", "")),
            "timestamp": str(row.get("timestamp", "")),
            "amount": float(row.get("amount", 0)),
            "sender_account": str(row.get("sender_account", "")),
            "receiver_account": str(row.get("receiver_account", "")),
            "transaction_type": str(row.get("transaction_type", "")),
            "probability": round(probability, 6),
            "risk_category": risk_category(probability),
        })
    return {"items": items, "total": len(frame), "page": page, "page_size": page_size}


@app.get("/api/transactions/{transaction_id}")
def get_transaction(transaction_id: str):
    frame = app_state["frame"]
    if frame.empty:
        raise HTTPException(404, "Dataset is not loaded")
    matches = frame.loc[frame["transaction_id"].astype(str) == transaction_id]
    if matches.empty:
        raise HTTPException(404, "Transaction not found")
    row = matches.iloc[0].to_dict()
    features = prepare_features(pd.DataFrame([row]))
    probability = choose_probability(features)
    return prediction_payload(row, probability)


@app.get("/api/fraud/alerts")
def fraud_alerts(limit: int = Query(20, ge=1, le=200)):
    frame = app_state["frame"]
    if frame.empty:
        return []
    alerts = []
    sample = frame.head(1000)
    probabilities = choose_probability_series(sample)
    for (_, row), probability in zip(sample.iterrows(), probabilities):
        if probability >= 0.40:
            alerts.append({
                "transaction_id": str(row["transaction_id"]),
                "probability": round(probability, 6),
                "risk_category": risk_category(probability),
                "amount": float(row["amount"]),
                "timestamp": str(row["timestamp"]),
            })
        if len(alerts) >= limit:
            break
    return alerts


@app.get("/api/analytics/summary")
def analytics_summary():
    frame = app_state["frame"]
    if frame.empty:
        return {"total_transactions": 0, "fraudulent": 0, "legitimate": 0, "high_risk": 0, "total_amount": 0, "model_metrics": {}}
    probabilities = choose_probability_series(frame)
    fraudulent_count = int(pd.to_numeric(frame.get("is_fraud", 0), errors="coerce").fillna(0).sum())
    detected_count = int(sum(
        1
        for i, probability in enumerate(probabilities)
        if probability >= 0.5 and int(frame.iloc[i].get("is_fraud", 0)) == 1
    ))
    return {
        "currency": "INR",
        "currency_symbol": "₹",
        "total_transactions": int(len(frame)),
        "fraudulent": fraudulent_count,
        "legitimate": int(len(frame) - fraudulent_count),
        "high_risk": int(sum(1 for probability in probabilities if probability >= 0.70)),
        "total_amount": round(float(frame["amount"].sum()), 2),
        "fraud_detection_rate": round(detected_count / max(1, fraudulent_count), 4),
        "model_metrics": app_state["metrics"],
    }


@app.get("/api/models/performance")
def model_performance():
    return app_state["metrics"]


@app.get("/api/explanations/{transaction_id}")
def explanations(transaction_id: str):
    frame = app_state["frame"]
    matches = frame.loc[frame["transaction_id"].astype(str) == transaction_id] if not frame.empty else frame
    if matches.empty:
        raise HTTPException(404, "Transaction not found")
    row = matches.iloc[0].to_dict()
    features = prepare_features(pd.DataFrame([row])).iloc[0].to_dict()
    probability = choose_probability(pd.DataFrame([features]))
    return {
        "shap": shap_style_explanation(features, probability),
        "counterfactual": dice_style_counterfactual(features),
    }


@app.get("/api/graph/{account_id}")
def graph(account_id: str):
    nodes = app_state["graph"]["nodes"]
    edges = app_state["graph"]["edges"]
    if account_id == "all":
        return app_state["graph"]
    selected = {account_id}
    related_edges = []
    for edge in edges:
        if edge["source"] == account_id or edge["target"] == account_id:
            related_edges.append(edge)
            selected.update([edge["source"], edge["target"]])
    return {"nodes": [node for node in nodes if node["id"] in selected], "edges": related_edges}


@app.post("/api/investigation/{transaction_id}")
def investigate(transaction_id: str):
    frame = app_state["frame"]
    matches = frame.loc[frame["transaction_id"].astype(str) == transaction_id] if not frame.empty else frame
    if matches.empty:
        raise HTTPException(404, "Transaction not found")
    row = matches.iloc[0].to_dict()
    features = prepare_features(pd.DataFrame([row])).iloc[0].to_dict()
    probability = choose_probability(pd.DataFrame([features]))
    prediction = {"probability": probability, "risk_category": risk_category(probability)}
    explanation = shap_style_explanation(features, probability)
    patterns = {
        "account": row.get("sender_account"),
        "frequency": row.get("frequency", 0),
        "velocity": row.get("velocity", 0),
    }
    report = investigator.investigate(row, prediction, explanation, patterns)
    report["knowledge"] = knowledge.retrieve(f"{row.get('transaction_type', '')} fraud investigation")
    return report


@app.post("/api/dataset/upload")
async def upload_dataset(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(400, "Only CSV files are supported")
    destination = ROOT / "data" / "raw" / "uploaded.csv"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(await file.read())
    frame = load_csv(str(destination))
    app_state["frame"] = frame
    train, _, test = chronological_split(frame)
    if "is_fraud" in frame and train["is_fraud"].nunique(dropna=True) > 1:
        models = train_all(train)
        app_state["models"] = models
        app_state["metrics"] = evaluate(models, test)
    app_state["graph"] = build_transaction_graph(frame.head(500))
    return profile(frame).__dict__


@app.get("/api/privacy/demo")
def privacy_demo():
    return {"homomorphic": homomorphic_demo([100, 250, 75]), "secure_multiparty": secure_multiparty_demo(125, 300)}


@app.get("/api/federated/demo")
def federated_demo():
    if app_state["frame"].empty:
        return {"status": "Dataset not loaded"}
    return federated_simulation(app_state["frame"].head(3000))


@app.get("/api/synthetic/demo")
def synthetic_demo():
    if app_state["frame"].empty:
        return {"status": "Dataset not loaded"}
    synthetic = generate_fallback(app_state["frame"].head(1000), 200)
    return {"method": "bounded fallback resampling", "rows": len(synthetic), "distribution_comparison": compare_distributions(app_state["frame"].head(1000), synthetic)}


@app.get("/api/adversarial/demo")
def adversarial_demo():
    return robustness_summary(0.92, 0.81)


def _resolution_row(case):
    return {
        "id": case.id,
        "transaction_id": case.transaction_id,
        "risk_score": case.risk_score,
        "risk_category": case.risk_category,
        "model_prediction": case.model_prediction,
        "recommended_action": case.recommended_action,
        "resolution_status": case.resolution_status,
        "ai_decision": case.ai_decision,
        "human_approval_required": case.human_approval_required,
        "investigation_time_seconds": case.investigation_time_seconds,
        "timestamp": case.updated_at.isoformat() if case.updated_at else case.created_at.isoformat(),
    }


@app.post("/api/resolution/analyze/{transaction_id}")
def analyze_resolution(transaction_id: str):
    frame = app_state["frame"]
    matches = frame.loc[frame["transaction_id"].astype(str) == transaction_id] if not frame.empty else frame
    if matches.empty:
        raise HTTPException(404, "Transaction not found")
    row = matches.iloc[0].to_dict()
    features = prepare_features(pd.DataFrame([row])).iloc[0].to_dict()
    if app_state["models"]:
        probability = choose_probability(pd.DataFrame([features]))
        model_prediction = "Fraud risk" if probability >= 0.5 else "Legitimate"
    else:
        probability = None
        model_prediction = "Unavailable"
    explanation = shap_style_explanation(features, probability or 0.0)
    graph = build_transaction_graph(frame.loc[frame["transaction_id"].astype(str) == transaction_id].head(100))
    session = SessionLocal()
    try:
        existing = session.scalar(
            select(InvestigationCase).where(InvestigationCase.transaction_id == transaction_id)
        )
        if existing:
            raise HTTPException(409, "This transaction already has a resolution case")
        if probability is None:
            category = "Uncertain"
            recommended = "Hold for human review"
            actual = "hold_for_review"
            ai_decision = "Uncertain"
            approval_required = True
        elif probability < 0.40:
            category = "Low Risk"
            recommended = "Close as low risk after validation"
            actual = "close_low_risk"
            ai_decision = "Close low-risk case"
            approval_required = False
        elif probability < 0.70:
            category = "Medium Risk"
            recommended = "Request additional verification"
            actual = "request_verification"
            ai_decision = "Verify"
            approval_required = True
        else:
            category = "High Risk" if probability < 0.90 else "Critical Risk"
            recommended = "Escalate for human review and hold the case"
            actual = "hold_and_escalate"
            ai_decision = "Escalate"
            approval_required = True
        status = "auto_resolved" if actual == "close_low_risk" else "awaiting_review"
        case = InvestigationCase(
            transaction_id=transaction_id,
            risk_score=probability or 0.0,
            risk_category=category,
            model_prediction=model_prediction,
            recommended_action=recommended,
            resolution_status=status,
            ai_decision=ai_decision,
            human_approval_required=approval_required,
            investigation_time_seconds=1,
        )
        session.add(case)
        session.flush()
        evidence = {
            "transaction": row,
            "model_probability": probability,
            "model_prediction": model_prediction,
            "shap": explanation,
            "connected_graph": graph,
            "source": "retrieved application evidence",
        }
        session.add(ResolutionEvidence(
            case_id=case.id,
            evidence_type="analysis",
            evidence_json=json.dumps(evidence, default=str),
        ))
        session.add(ResolutionDecision(
            case_id=case.id,
            transaction_id=transaction_id,
            actual_action=actual,
            recommended_action=recommended,
            risk_score=probability or 0.0,
            human_approval_required=approval_required,
            explanation="Evidence-based application decision. ML output is a risk signal, not proof of fraud.",
        ))
        session.add(ResolutionAuditLog(
            case_id=case.id,
            transaction_id=transaction_id,
            event="resolution_analyzed",
            details_json=json.dumps({
                "actual_action": actual,
                "recommended_action": recommended,
                "human_approval_required": approval_required,
            }),
        ))
        session.commit()
        return {
            **_resolution_row(case),
            "evidence": evidence,
            "recommended_action": recommended,
            "actual_action": actual,
            "explanation": "Evidence-based application decision. ML output is a risk signal, not proof of fraud.",
        }
    except HTTPException:
        session.rollback()
        raise
    except Exception as exc:
        session.rollback()
        raise HTTPException(500, "Database error while creating resolution case") from exc
    finally:
        session.close()


@app.get("/api/resolution/cases")
def resolution_cases(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    search: str | None = None,
    risk_level: str | None = None,
    status: str | None = None,
):
    session = SessionLocal()
    try:
        query = select(InvestigationCase)
        if search:
            query = query.where(InvestigationCase.transaction_id.contains(search))
        if risk_level:
            query = query.where(InvestigationCase.risk_category.contains(risk_level))
        if status:
            query = query.where(InvestigationCase.resolution_status == status)
        cases = list(session.scalars(query.order_by(InvestigationCase.updated_at.desc())))
        start = (page - 1) * page_size
        return {
            "items": [_resolution_row(case) for case in cases[start:start + page_size]],
            "total": len(cases),
            "page": page,
            "page_size": page_size,
        }
    finally:
        session.close()


@app.get("/api/resolution/dashboard")
def resolution_dashboard():
    session = SessionLocal()
    try:
        cases = list(session.scalars(select(InvestigationCase)))
        status_count = lambda name: sum(case.resolution_status == name for case in cases)
        risk_count = lambda name: sum(case.risk_category == name for case in cases)
        average_time = round(
            sum(case.investigation_time_seconds for case in cases) / len(cases),
            2,
        ) if cases else 0.0
        return {
            "total_cases": len(cases),
            "automatically_resolved": status_count("auto_resolved"),
            "cases_escalated": status_count("escalated"),
            "awaiting_review": status_count("awaiting_review"),
            "confirmed_fraud": status_count("confirmed_fraud"),
            "false_positive": status_count("false_positive"),
            "risk_distribution": {
                "Low Risk": risk_count("Low Risk"),
                "Medium Risk": risk_count("Medium Risk"),
                "High Risk": risk_count("High Risk"),
                "Critical Risk": risk_count("Critical Risk"),
                "Uncertain": risk_count("Uncertain"),
            },
            "average_investigation_time_seconds": average_time,
        }
    finally:
        session.close()


@app.get("/api/resolution/case/{transaction_id}")
def resolution_case_detail(transaction_id: str):
    session = SessionLocal()
    try:
        case = session.scalar(
            select(InvestigationCase).where(InvestigationCase.transaction_id == transaction_id)
        )
        if case is None:
            raise HTTPException(404, "Resolution case not found")
        decision = session.scalar(
            select(ResolutionDecision).where(ResolutionDecision.case_id == case.id)
        )
        evidence_rows = list(session.scalars(
            select(ResolutionEvidence).where(ResolutionEvidence.case_id == case.id)
        ))
        approvals = list(session.scalars(
            select(InvestigatorApproval).where(InvestigatorApproval.case_id == case.id)
        ))
        audit = list(session.scalars(
            select(ResolutionAuditLog).where(ResolutionAuditLog.case_id == case.id)
        ))
        evidence = {}
        if evidence_rows:
            try:
                evidence = json.loads(evidence_rows[0].evidence_json)
            except json.JSONDecodeError:
                evidence = {}
        return {
            **_resolution_row(case),
            "actual_action": decision.actual_action if decision else None,
            "explanation": decision.explanation if decision else "",
            "evidence": evidence,
            "approvals": [
                {
                    "approved_by": approval.approved_by,
                    "action": approval.action,
                    "notes": approval.notes,
                    "decided_at": approval.decided_at.isoformat(),
                }
                for approval in approvals
            ],
            "audit": [
                {
                    "event": entry.event,
                    "details": json.loads(entry.details_json),
                    "created_at": entry.created_at.isoformat(),
                }
                for entry in audit
            ],
        }
    finally:
        session.close()


@app.post("/api/resolution/approve/{transaction_id}")
def approve_resolution(transaction_id: str, payload: dict):
    action = str(payload.get("action", "")).strip()
    if action not in {
        "mark_legitimate",
        "mark_suspected_fraud",
        "hold_for_review",
        "escalate",
        "request_verification",
        "close_reviewed",
        "confirmed_fraud",
        "false_positive",
    }:
        raise HTTPException(400, "Unsupported resolution action")
    session = SessionLocal()
    try:
        case = session.scalar(
            select(InvestigationCase).where(InvestigationCase.transaction_id == transaction_id)
        )
        if case is None:
            raise HTTPException(404, "Resolution case not found")
        approved_by = payload.get("approved_by", "Human Investigator")
        session.add(InvestigatorApproval(
            case_id=case.id,
            approved_by=str(approved_by),
            action=action,
            notes=payload.get("notes"),
        ))
        status_map = {
            "confirmed_fraud": "confirmed_fraud",
            "false_positive": "false_positive",
            "mark_legitimate": "false_positive",
            "mark_suspected_fraud": "awaiting_review",
            "hold_for_review": "awaiting_review",
            "escalate": "escalated",
            "request_verification": "awaiting_review",
            "close_reviewed": "closed",
        }
        case.resolution_status = status_map[action]
        case.human_approval_required = False
        session.add(ResolutionAuditLog(
            case_id=case.id,
            transaction_id=transaction_id,
            event="human_approval",
            details_json=json.dumps({"approved_by": approved_by, "action": action, "notes": payload.get("notes")}),
        ))
        session.commit()
        return _resolution_row(case)
    except HTTPException:
        session.rollback()
        raise
    except Exception as exc:
        session.rollback()
        raise HTTPException(500, "Database error while applying approval") from exc
    finally:
        session.close()


@app.get("/api/online/monitor")
def online_monitor(amount: float = Query(100), probability: float = Query(0.5)):
    return app_state["monitor"].ingest(amount, probability)


FRONTEND = ROOT / "frontend"
if (FRONTEND / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND), name="frontend-assets")


@app.get("/")
def frontend():
    index = FRONTEND / "index.html"
    if index.exists():
        return FileResponse(index)
    return {"message": "Frontend not yet created"}


@app.get("/app")
def application():
    return FileResponse(FRONTEND / "app.html")


@app.get("/login")
def login_page():
    return FileResponse(FRONTEND / "login.html")


@app.get("/register")
def register_page():
    return FileResponse(FRONTEND / "login.html")


@app.get("/forgot-password")
def forgot_password_page():
    return FileResponse(FRONTEND / "login.html")


@app.get("/reset-password")
def reset_password_page():
    return FileResponse(FRONTEND / "login.html")


@app.get("/unauthorized")
def unauthorized_page():
    return FileResponse(FRONTEND / "login.html")
