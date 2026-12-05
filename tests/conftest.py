import os

import pytest
from dotenv import load_dotenv

# 1. Point the app at the TEST database. This must happen before `app` is imported,
#    because app/config.py reads DATABASE_URL the moment it is imported.
load_dotenv()
TEST_DATABASE_URL = os.environ["TEST_DATABASE_URL"]
assert TEST_DATABASE_URL.endswith("_test"), "Tests must use a database whose name ends in _test"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["DEBUG"] = "false"  # don't print every SQL query

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def create_tables() -> None:
    """2. Build the tables once, with our real Alembic migrations."""
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def empty_tables():
    """3. After every test, empty all tables so tests don't affect each other."""
    yield
    with engine.begin() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
        for table in ["note_tags", "tags", "notes", "users"]:
            conn.execute(text(f"TRUNCATE TABLE {table}"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def login_as(client: TestClient, email: str) -> dict[str, str]:
    """Register a user, log in, and return the header that authenticates them."""
    password = "password123"
    client.post("/auth/register", json={"email": email, "name": "Test", "password": password})
    token = client.post("/auth/login", data={"username": email, "password": password}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture 
def alice(client: TestClient) -> dict[str, str]:
    return login_as(client, "alice@example.com")


@pytest.fixture
def bob(client: TestClient) -> dict[str, str]:
    return login_as(client, "bob@example.com")