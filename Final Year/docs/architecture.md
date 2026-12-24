# Phase 1 Architecture

## Scope

This project is a simulation and academic research platform for transaction fraud detection. It does not claim live bank connectivity or real-world fraud adjudication.

## Logical architecture

```mermaid
flowchart LR
  CSV[Uploaded or mapped CSV] --> Loader[Dataset loader]
  Loader --> Preprocess[Cleaning and feature engineering]
  Preprocess --> Split[Chronological split]
  Split --> ML[Traditional ML models]
  Split --> Graph[Temporal transaction graph]
  Graph --> TGN[Temporal Graph Network]
  Split --> Sequence[Transaction sequence transformer]
  ML --> Ensemble[Risk scoring]
  TGN --> Ensemble
  Sequence --> Ensemble
  Ensemble --> API[FastAPI]
  Ensemble --> Explain[SHAP and DiCE]
  API --> DB[(SQLite / PostgreSQL-ready SQLAlchemy)]
  API --> Dashboard[React dashboard]
  Explain --> Dashboard
  RAG[RAG knowledge base] --> Investigator[LLM or rule-based investigator]
  API --> Investigator
  Investigator --> Dashboard
```

## Core data flow

1. The loader detects mapped fields and validates required transaction identifiers, amount, timestamp, and label when present.
2. Preprocessing produces leakage-controlled feature tables using chronological partitions.
3. Traditional models produce calibrated fraud probabilities.
4. Transaction edges are ordered by event timestamp and represent sender, receiver, merchant, device, and card relationships where available.
5. The temporal graph model maintains node state and aggregates temporal neighborhood messages.
6. A sequence component learns behavior over recent transaction history.
7. Risk scoring combines available validated model signals and configurable thresholds.
8. The API stores predictions, explanations, alerts, and investigation reports.
9. The dashboard presents monitoring, graph, explanation, investigation, privacy, and testing views.

## Dataset strategy

The initial recommended dataset is PaySim. It has an account-to-account transaction graph and fraud labels, but it is synthetic. The dataset loader will use configurable mappings instead of assuming hard-coded column names.

Alternative datasets can be added later:

- IEEE-CIS: richer features but no universal account graph mapping.
- Credit Card Fraud Detection: useful baseline modeling but limited identity and graph relationships.
- Custom CSV: supported through documented mappings.

## Persistence

SQLAlchemy will be the database abstraction. SQLite is the local default. PostgreSQL can replace it through a database URL without changing application models.

## Security boundaries

- API keys remain in environment variables.
- Personal information is not seeded or intentionally stored.
- Homomorphic encryption and federated learning are experimental modules, not claims of live institutional deployment.
- Predictions are risk signals, not proof of fraud.
