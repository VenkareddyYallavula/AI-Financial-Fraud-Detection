import pytest
from sqlalchemy import select
from backend.app.models import User
from backend.app.database import Base


@pytest.mark.implemented
def test_database_fixture_is_temporary(temp_session):
    session = temp_session()
    try:
        session.query(User).delete()
        session.commit()
        user = User(
            email="test@example.com",
            full_name="Test User",
            password_hash="synthetic-test-hash",
            role="analyst",
            is_active=True,
        )
        session.add(user)
        session.commit()
        found = session.scalar(select(User).where(User.email == "test@example.com"))
        assert found is not None
        assert found.full_name == "Test User"
    finally:
        session.close()
