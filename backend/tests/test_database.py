import contextlib

from app.database import Base, engine, get_db


def test_base_metadata_exists() -> None:
    assert Base.metadata is not None


def test_engine_created() -> None:
    assert engine is not None


def test_get_db_yields_session() -> None:
    gen = get_db()
    session = next(gen)
    assert session is not None
    with contextlib.suppress(StopIteration):
        next(gen)
