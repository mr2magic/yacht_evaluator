from sqlalchemy.orm import Session

from app.models.checklist import ChecklistGroup, ChecklistItem
from app.seed import GROUPS, RAW_ITEMS, SKIP_ITEMS, _assign_group, seed


def test_seed_inserts_groups(db: Session) -> None:
    seed(db)
    count = db.query(ChecklistGroup).count()
    assert count == len(GROUPS)


def test_seed_inserts_items(db: Session) -> None:
    seed(db)
    expected = len([n for n, _ in RAW_ITEMS if n not in SKIP_ITEMS])
    count = db.query(ChecklistItem).count()
    assert count == expected


def test_seed_idempotent(db: Session) -> None:
    seed(db)
    seed(db)  # second call should not duplicate
    count = db.query(ChecklistGroup).count()
    assert count == len(GROUPS)


def test_all_items_have_valid_group(db: Session) -> None:
    seed(db)
    items = db.query(ChecklistItem).all()
    group_ids = {g.id for g in db.query(ChecklistGroup).all()}
    for item in items:
        assert item.group_id in group_ids


def test_assign_group_boundaries() -> None:
    assert _assign_group(90) == 1
    assert _assign_group(200) == 1
    assert _assign_group(205) == 2
    assert _assign_group(305) == 2
    assert _assign_group(310) == 3
    assert _assign_group(505) == 3
    assert _assign_group(510) == 4
    assert _assign_group(725) == 4
    assert _assign_group(1915) == 18
    assert _assign_group(1935) == 18


def test_no_placeholder_items(db: Session) -> None:
    seed(db)
    items = db.query(ChecklistItem).all()
    texts = {item.item_text for item in items}
    assert "ITEM" not in texts
