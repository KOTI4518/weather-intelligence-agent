import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ["DATABASE_URL"] = f"sqlite+pysqlite:///{(ROOT / 'test-results' / 'pytest.db').as_posix()}"
os.environ["OPENAI_API_KEY"] = ""
os.environ["LANGFUSE_PUBLIC_KEY"] = ""
os.environ["LANGFUSE_SECRET_KEY"] = ""
os.environ["LANGWATCH_API_KEY"] = ""

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.db.models import Base
from app.db.session import get_engine, reset_engine
from app.main import app


@pytest.fixture(autouse=True)
def fresh_database():
    Path(ROOT / "test-results").mkdir(exist_ok=True)
    get_settings.cache_clear()
    reset_engine()
    engine = get_engine()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    reset_engine()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
