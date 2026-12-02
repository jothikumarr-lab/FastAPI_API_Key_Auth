import pytest
from fastapi.testclient import TestClient
from app import InMemoryDatabase, MockLLMClient, UserRecord, app, get_db, get_llm_client, hash_api_key


@pytest.fixture
def fake_database():
    return InMemoryDatabase(
        users={
            "user1": UserRecord("user1", "Alice", hash_api_key("test-user1-key")),
            "user2": UserRecord("user2", "Bob", hash_api_key("test-user2-key")),
        },
        sessions={"demo": [{"role": "assistant", "content": "Test session ready."}]},
    )


@pytest.fixture
def fake_llm():
    return MockLLMClient()


@pytest.fixture
def client(fake_database, fake_llm):
    app.dependency_overrides[get_db] = lambda: fake_database
    app.dependency_overrides[get_llm_client] = lambda: fake_llm
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def valid_headers():
    return {"x-api-key": "test-user1-key"}
