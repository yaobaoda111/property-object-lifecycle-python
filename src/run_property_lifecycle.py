from datetime import date

from property_lifecycle import PropertyObject, provision, should_expire


def main() -> None:
    records = [
        PropertyObject("maintenance_request", "maintenance/req-17", date(2025, 1, 1), 30),
        PropertyObject("tenant_document", "tenant/doc-17", date(2026, 10, 1), 365),
        PropertyObject("inspection_reminder", "inspection/unit-4", date(2026, 9, 1), 60),
    ]
    today = date.today()
    expired = [item.object_key for item in records if should_expire(item, today)]
    print({"expired_keys": expired, "count": len(expired)})
    if "INFRAI_API_KEY" in __import__("os").environ:
        print(provision("property-throwaways", 30, "https://example.invalid/internal/property-sweep"))


if __name__ == "__main__":
    main()
