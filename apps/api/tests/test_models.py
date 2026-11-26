import pytest
from pydantic import ValidationError
from apps.api.app.main import InferenceRequest


@pytest.mark.parametrize("length", [1, 250, 500])
def test_valid_prompt_length(length):
    request = InferenceRequest(prompt="A" * length)
    assert len(request.prompt) == length
    assert request.model == "demo"


@pytest.mark.parametrize("payload,error_code", [
    ({"prompt": ""}, "string_too_short"),
    ({"prompt": "A" * 501}, "string_too_long"),
    ({}, "missing"),
    ({"prompt": "hello", "model": "invalid"}, "literal_error"),
])
def test_invalid_request(payload, error_code):
    with pytest.raises(ValidationError) as exc:
        InferenceRequest(**payload)

    assert exc.value.errors()[0]["type"] == error_code
