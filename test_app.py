from app import app, get_db, get_llm_client


def test_health_is_public(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_missing_key_returns_401(client):
    response = client.post("/chat", json={"session_id": "demo", "message": "Hello"})
    assert response.status_code == 401
    assert response.json()["detail"] == "API key missing"


def test_invalid_key_returns_403(client):
    response = client.post(
        "/chat", headers={"x-api-key": "wrong"},
        json={"session_id": "demo", "message": "Hello"}
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "Invalid API key"


def test_valid_key_returns_200(client, valid_headers):
    response = client.get("/sessions/demo", headers=valid_headers)
    assert response.status_code == 200
    assert response.json()["user"] == "Alice"


def test_validation_rejects_empty_message(client, valid_headers):
    response = client.post(
        "/chat", headers=valid_headers,
        json={"session_id": "demo", "message": ""}
    )
    assert response.status_code == 422


def test_chat_success_with_mocked_llm(client, valid_headers):
    response = client.post(
        "/chat", headers=valid_headers,
        json={"session_id": "demo", "message": "Hi there"}
    )
    assert response.status_code == 200
    assert response.json()["reply"] == "Mock Gemini response: Hi there"


def test_unknown_session_returns_404(client, valid_headers):
    response = client.get("/sessions/unknown", headers=valid_headers)
    assert response.status_code == 404
    assert response.json()["detail"] == "Session not found"


def test_error_response_shape(client, valid_headers):
    response = client.get("/sessions/missing", headers=valid_headers)
    assert response.status_code == 404
    assert "detail" in response.json()


def test_request_counter_is_per_key(client, valid_headers):
    client.get("/sessions/demo", headers=valid_headers)
    response = client.get("/admin/request-counts", headers=valid_headers)
    assert response.json() == {"user_id": "user1", "request_count": 2}


def test_second_user_has_separate_counter(client):
    response = client.get("/admin/request-counts", headers={"x-api-key": "test-user2-key"})
    assert response.status_code == 200
    assert response.json() == {"user_id": "user2", "request_count": 1}


def test_llm_dependency_is_overridden(client, valid_headers):
    response = client.post(
        "/chat", headers=valid_headers,
        json={"session_id": "demo", "message": "override test"}
    )
    assert response.status_code == 200
