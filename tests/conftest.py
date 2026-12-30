import pytest

from backend.app import create_app


@pytest.fixture
def app(tmp_path):
    application = create_app(
        {
            "TESTING": True,
            "DATABASE_DRIVER": "sqlite",
            "SQLITE_PATH": str(tmp_path / "hearth-test.sqlite3"),
            "DEFAULT_USER_ID": 1,
            "CURRENCY_CODE": "USD",
        }
    )
    yield application


@pytest.fixture
def client(app):
    return app.test_client()
