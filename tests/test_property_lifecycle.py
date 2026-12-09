from datetime import date

from src.property_lifecycle import PropertyObject, should_expire


def test_expiration_is_at_the_retention_boundary():
    item = PropertyObject("tenant_document", "tenant/doc-17", date(2026, 1, 1), 30)

    assert should_expire(item, date(2026, 1, 30)) is False
    assert should_expire(item, date(2026, 1, 31)) is True
