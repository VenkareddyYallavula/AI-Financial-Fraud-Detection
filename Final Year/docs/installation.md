# Installation and verification

## Requirements

- Windows 10 or 11
- Python 3.11 or 3.12
- 8 GB RAM recommended
- Internet access for initial package installation
- Node.js is not required

## Setup

```powershell
cd "C:\Users\yalla\OneDrive\Pictures\Desktop\Final Year"
py -3.12 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r backend\requirements.txt
python scripts\generate_demo_data.py
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`.

## Alternative

Run `run_project.bat` from the project folder.

## Test

```powershell
python -m pytest backend\tests -q
```

## Dataset upload

Use `/docs` for interactive API documentation or send a CSV to:

```text
POST /api/dataset/upload
```

Use the loader mapping interface when adding a dataset with names different from the demo schema.

## Environment variables

Copy `.env.example` to `.env`. API keys are never included in frontend assets.
