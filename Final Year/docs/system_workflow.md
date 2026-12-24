# System workflow

```mermaid
sequenceDiagram
  participant U as User
  participant F as Dashboard
  participant A as FastAPI
  participant P as ML Pipeline
  participant D as SQLite
  participant I as Investigator

  U->>F: Upload or monitor transaction
  F->>A: POST /api/predict or upload CSV
  A->>P: Clean and extract features
  P->>P: Generate model probability
  P->>P: Generate explanation and graph context
  P-->>A: Prediction and risk category
  A->>D: Store transaction and prediction
  A-->>F: Structured JSON response
  U->>F: Open transaction investigation
  F->>A: POST /api/investigation/{id}
  A->>I: Retrieve evidence and knowledge
  I-->>A: Rule-based or configured LLM summary
  A-->>F: Investigation report
```

All data is processed locally. Predictions are risk signals, not proof of fraud.
