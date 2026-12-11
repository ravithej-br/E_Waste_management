import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.db.base import get_db
from backend.main import app


@pytest.fixture
def test_database():
    """Create an isolated in-memory database for one test."""
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    test_session_factory = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
    )
    try:
        yield test_engine, test_session_factory
    finally:
        test_engine.dispose()


@pytest.fixture
def client(test_database):
    """Run the app lifespan against the isolated test database."""
    test_engine, test_session_factory = test_database
    previous_overrides = app.dependency_overrides.copy()
    previous_state = {
        name: getattr(app.state, name, None)
        for name in ("database_engine", "session_factory", "photo_purger")
    }

    def override_get_db():
        db = test_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.state.database_engine = test_engine
    app.state.session_factory = test_session_factory
    app.state.photo_purger = lambda: 0

    try:
        # TestClient's lifespan calls init_database, which registers models before table creation.
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)
        for name, value in previous_state.items():
            setattr(app.state, name, value)


@pytest.fixture
def db_session(client, test_database):
    """Provide a session after the app has initialized and seeded the test schema."""
    _, test_session_factory = test_database
    session = test_session_factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture
def client_and_session(client, db_session):
    return client, db_session


_frontend_test_db = tempfile.TemporaryDirectory(prefix="ecoscan-pytest-")
os.environ["EWASTE_AUTH_DB_PATH"] = str(Path(_frontend_test_db.name) / "users.db")


def pytest_sessionfinish(session, exitstatus):
    _frontend_test_db.cleanup()
