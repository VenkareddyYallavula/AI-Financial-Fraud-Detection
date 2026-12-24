# Advanced AI-Driven Financial Fraud Detection

An academic implementation of an adaptive, explainable financial fraud detection framework using traditional machine learning and temporal transaction graph learning.

## Project status

Phase 1 is complete: workspace inspection, project structure, architecture, and dataset selection strategy are established.

No transaction dataset is currently present in the workspace.

## Initial dataset recommendation

Use the [PaySim synthetic mobile money dataset](https://www.kaggle.com/datasets/ealaxi/paysim1) for the initial implementation.

PaySim is suitable because it provides:

- Transaction timestamps.
- Sender and receiver account identifiers.
- Transaction amounts and types.
- A binary fraud label.
- Explicitly synthetic transaction records.

It is less suitable for card, device, merchant, and customer-rich implementations. A configurable column mapping and transaction graph node types will support future datasets.

## Workspace structure

```text
backend/
  app/
  tests/
ai_engine/
  preprocessing/
  feature_engineering/
  machine_learning/
  temporal_graph/
  transformer/
  llm_agent/
  rag/
  explainability/
  federated_learning/
  privacy/
  online_learning/
  synthetic_data/
  adversarial/
frontend/
data/
  raw/
  processed/
  synthetic/
artifacts/
  models/
  metrics/
  reports/
docs/
notebooks/
scripts/
```

## Module status

| Module | Status |
|---|---|
| Architecture and dataset strategy | Implemented |
| Dataset loading and preprocessing | Pending Phase 2 |
| Traditional ML | Pending Phase 3 |
| Temporal graph and TGN | Pending Phase 4 |
| Transformer | Pending Phase 5 |
| LLM/RAG agent | Pending Phase 6 |
| Explainability | Pending Phase 7 |
| FastAPI and database | Pending Phase 8 |
| React dashboard | Pending Phase 9 |
| Experimental modules | Pending Phase 10 |

## Phase 2–12 implementation summary

The project now contains a working PaySim-style synthetic demo, backend, database, ML comparison, temporal graph/TGN structures, transaction Transformer, rule-based and configurable LLM investigation, lightweight RAG, explainability proxies, and experimental privacy, federated, synthetic, adversarial, and online-monitoring modules.

## Run on Windows

```powershell
cd "C:\Users\yalla\OneDrive\Pictures\Desktop\Final Year"
py -3.12 -m venv .venv
.\\.venv\\Scripts\\activate
python -m pip install -r backend\requirements.txt
python scripts\generate_demo_data.py
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000>.

The dashboard requires no Node.js installation and runs as browser assets served by FastAPI.

## Key API endpoints

- `GET /api/health`
- `POST /api/predict`
- `POST /api/transactions`
- `GET /api/transactions`
- `GET /api/transactions/{transaction_id}`
- `GET /api/fraud/alerts`
- `GET /api/analytics/summary`
- `GET /api/models/performance`
- `GET /api/explanations/{transaction_id}`
- `GET /api/graph/{account_id}`
- `POST /api/investigation/{transaction_id}`
- `POST /api/dataset/upload`
- `GET /api/privacy/demo`
- `GET /api/federated/demo`
- `GET /api/synthetic/demo`
- `GET /api/adversarial/demo`
- `GET /api/online/monitor`

## Tests

```powershell
python -m pytest backend\tests -q
```

## Implemented status

| Module | Implementation |
|---|---|
| Dataset loader | CSV loading and configurable mappings |
| Preprocessing | Missing values, duplicate profile, numeric conversion, chronological splitting |
| Traditional ML | Logistic Regression, Random Forest, XGBoost, LightGBM |
| Temporal graph | Account/merchant/device graph and PyTorch TGN components |
| Transformer | Transaction sequence Transformer component |
| RAG/LLM | Lightweight retrieval plus rule-based investigator and configurable API provider |
| Explainability | SHAP-style proxy and hypothetical DiCE-style counterfactual |
| FastAPI/SQLite | Complete local API and SQLAlchemy database |
| Dashboard | Monitoring, transaction, alert, graph, investigation, model, privacy, and settings views |
| Federated learning | FedAvg-style three-partition simulation |
| Privacy | TenSEAL optional CKKS and additive-sharing demonstration |
| Synthetic data | Bounded resampling fallback and distribution comparison |
| Adversarial | Controlled bounded-perturbation proxy; no live IBM ART dependency claimed |
| Online learning | Windowed drift monitor and verified-label policy |

## Academic limitations

- Demo data is synthetic and must not be presented as real bank records.
- Native SHAP/DiCE integrations are represented by modular, documented proxies until trained artifacts are loaded for the selected dataset.
- The TGN and Transformer are implemented components, but the demo dashboard uses the trained Random Forest for API probability.
- Federated learning is a local simulation.
- Privacy demonstrations are educational and do not claim production-grade encryption or full-model encrypted training.
- Adversarial results use a bounded perturbation proxy, not a claimed IBM ART evaluation.

## Project title

Advanced AI-Driven Financial Fraud Detection Using Temporal Graph Neural Networks and LLM Agents

