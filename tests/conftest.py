import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

os.environ["PULSEWATCH_API_KEY"] = "test-key"

from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402

TEST_DB = Path(__file__).parent / "test_pulsewatch.db"


@pytest.fixture()
def client():
    if TEST_DB.exists():
        TEST_DB.unlink()
    engine = create_engine(
        f"sqlite:///{TEST_DB}", connect_args={"check_same_thread": False}, future=True
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    engine.dispose()
    if TEST_DB.exists():
        TEST_DB.unlink()


@pytest.fixture()
def auth_headers():
    return {"X-API-Key": "test-key"}
