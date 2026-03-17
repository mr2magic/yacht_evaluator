from app.config import Settings


def test_settings_defaults() -> None:
    s = Settings()
    assert "postgresql" in s.database_url
    assert "chroma" in s.chroma_persist_path


def test_settings_env_override(monkeypatch: object) -> None:
    import pytest

    with pytest.MonkeyPatch().context() as mp:
        mp.setenv("DATABASE_URL", "postgresql://test:test@localhost/test")
        s = Settings()
        assert s.database_url == "postgresql://test:test@localhost/test"
