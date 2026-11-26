import re
from fastapi.testclient import TestClient
from apps.api.app.main import app

client = TestClient(app)


def test_success_response_contract():
    response = client.post(
        "/v1/inference/validate",
        json={"prompt": "Hello"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "status": "accepted",
        "model": "demo",
        "prompt_length": 5,
    }


def test_error_response_contract():
    response = client.post(
        "/v1/inference/validate",
        json={"prompt": "Hello", "model": "invalid"},
    )

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "Invalid request payload",
            "details": [
                {"field": "body.model", "code": "literal_error"}
            ],
        },
    }


def test_request_id_contract():
    first = client.get("/health/live").headers["X-Request-ID"]
    second = client.get("/health/live").headers["X-Request-ID"]

    assert re.fullmatch(r"[0-9a-f]{32}", first)
    assert re.fullmatch(r"[0-9a-f]{32}", second)
    assert first != second
