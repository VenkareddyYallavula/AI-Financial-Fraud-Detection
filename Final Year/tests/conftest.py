import os
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app import database
from backend.app.database import Base


TEMP_DB = None
TEMP_ENGINE = None
TEMP_SESSION = None


@pytest.fixture(scope="session", autouse=True)
def isolated_test_database(tmp_path_factory):
    global TEMP_DB, TEMP_ENGINE, TEMP_SESSION
    tmp = tmp_path_factory.mktemp("aifg-tests")
    TEMP_DB = tmp / "test.db"
    TEMP_ENGINE = create_engine(
        f"sqlite:///{TEMP_DB}",
        connect_args={"check_same_thread": False},
    )
    TEMP_SESSION = sessionmaker(
        bind=TEMP_ENGINE,
        autoflush=False,
        autocommit=False,
    )
    database.database_url = f"sqlite:///{TEMP_DB}"
    database.engine = TEMP_ENGINE
    database.SessionLocal = TEMP_SESSION
    Base.metadata.create_all(bind=TEMP_ENGINE)
    yield
    TEMP_ENGINE.dispose()


@pytest.fixture
def app_module(isolated_test_database):
    from backend.app import main

    main.SessionLocal = TEMP_SESSION
    os.environ.setdefault("DEMO_ADMIN_EMAIL", "admin@gmail.com")
    os.environ.setdefault("DEMO_ADMIN_PASSWORD", "Admin@123")
    os.environ.setdefault("APP_ENV", "test")
    main.app_state["frame"] = main.pd.DataFrame()
    main.app_state["models"] = {}
    main.app_state["metrics"] = {}
    main.app_state["graph"] = {"nodes": [], "edges": []}
    return main


@pytest.fixture
def client(app_module):
    with TestClient(app_module.app) as test_client:
        yield test_client


@pytest.fixture
def authenticated_client(client):
    response = client.post("/api/auth/demo")
    assert response.status_code == 200
    return client


@pytest.fixture
def synthetic_transactions():
    import pandas as pd

    rows = []
    for index in range(20):
        label = index % 2
        rows.append({
            "transaction_id": f"TX-{index:03d}",
            "timestamp": f"2026-01-01 {10 + index // 4:02d}:{index % 60:02d}:00",
            "amount": 1000.0 if label == 0 else 85000.0,
            "sender_account": f"A{index % 4}",
            "receiver_account": f"B{index % 5}",
            "merchant_id": f"M{index % 3}",
            "device_id": f"D{index % 6}",
            "transaction_type": "TRANSFER" if label == 0 else "CASH_OUT",
            "velocity": 2 + label * 20,
            "frequency": 3 + label * 15,
            "account_age": 400 - label * 370,
            "hour": 10 + index % 8,
            "amount_deviation": 0.2 + label * 8.3,
            "is_fraud": label,
        })
    import pandas as pd
    return pd.DataFrame(rows)


@pytest.fixture
def temp_session():
    return TEMP_SESSION
