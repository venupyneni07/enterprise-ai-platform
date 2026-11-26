import pytest
from unittest.mock import MagicMock
from apps.api.app import backend_checks as backend


@pytest.fixture
def mock_postgres(monkeypatch):
    for key, value in {
        "POSTGRES_HOST": "mock-postgres",
        "POSTGRES_PORT": "5432",
        "POSTGRES_DB": "test",
        "POSTGRES_USER": "test",
    }.items():
        monkeypatch.setenv(key, value)

    monkeypatch.setattr(backend, "Path", MagicMock())
    backend.Path.return_value.read_text.return_value = "fake-password"

    connect = MagicMock()
    monkeypatch.setattr(backend.psycopg, "connect", connect)

    cursor = connect.return_value.__enter__.return_value \
        .cursor.return_value.__enter__.return_value

    cursor.fetchone.return_value = (1,)
    return connect, cursor


def test_postgres_healthy(mock_postgres):
    connect, cursor = mock_postgres

    assert backend.postgres_ready() is True
    cursor.execute.assert_called_once_with("SELECT 1")

    assert connect.call_args.kwargs["connect_timeout"] == 3
    assert connect.call_args.kwargs["options"] == "-c statement_timeout=2000"


def test_postgres_unavailable(mock_postgres):
    connect, _ = mock_postgres
    connect.side_effect = backend.psycopg.OperationalError("Simulated failure")

    assert backend.postgres_ready() is False
