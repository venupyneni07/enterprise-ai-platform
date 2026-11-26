import pytest
from unittest.mock import MagicMock
from apps.api.app import backend_checks as backend


def test_default_file_mode(monkeypatch):
    monkeypatch.delenv("APP_SECRET_SOURCE", raising=False)
    path = MagicMock()
    path.return_value.read_text.return_value = "test-secret\n"
    monkeypatch.setattr(backend, "Path", path)

    assert backend.read_secret("POSTGRES_PASSWORD") == "test-secret"
    path.assert_called_once_with("/run/secrets/postgres_password")


def test_ecs_environment_mode(monkeypatch):
    monkeypatch.setenv("APP_SECRET_SOURCE", "env")
    monkeypatch.setenv("POSTGRES_PASSWORD", "test-secret")

    assert backend.read_secret("POSTGRES_PASSWORD") == "test-secret"


def test_missing_secret(monkeypatch):
    monkeypatch.setenv("APP_SECRET_SOURCE", "env")
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)

    with pytest.raises(KeyError):
        backend.read_secret("POSTGRES_PASSWORD")


def test_empty_secret(monkeypatch):
    monkeypatch.setenv("APP_SECRET_SOURCE", "env")
    monkeypatch.setenv("POSTGRES_PASSWORD", "")

    with pytest.raises(ValueError):
        backend.read_secret("POSTGRES_PASSWORD")


def test_invalid_secret_source(monkeypatch):
    monkeypatch.setenv("APP_SECRET_SOURCE", "invalid")

    with pytest.raises(ValueError):
        backend.read_secret("POSTGRES_PASSWORD")
