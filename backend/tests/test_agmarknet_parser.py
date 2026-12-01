"""
Test suite for AGMARKNET commodity mapping, data validation, and deduplication.
"""

import pytest
from datetime import datetime
from backend.data_sources.agmarknet import normalize_commodity_name, parse_date
from backend.database import get_connection, init_db, upsert_market_price


def test_commodity_mapping():
    assert normalize_commodity_name("Paddy(Dhan)(Common)") == "rice_paddy"
    assert normalize_commodity_name("Groundnut") == "groundnut"
    assert normalize_commodity_name("Cotton") == "cotton"
    assert normalize_commodity_name("Turmeric") == "turmeric"
    assert normalize_commodity_name("Black Gram (Urd Bean)") == "black_gram"
    assert normalize_commodity_name("Unknown Alien Crop") is None


def test_date_parser():
    assert parse_date("22/11/2026") == "2026-11-22"
    assert parse_date("2026-11-22") == "2026-11-22"
    assert parse_date("22-11-2026") == "2026-11-22"
    assert parse_date("InvalidDate") is None


def test_duplicate_prevention_upsert(tmp_path, monkeypatch):
    import sys
    import backend.database as db
    test_db = tmp_path / "test_farmlytics.db"
    monkeypatch.setattr(db, "DB_PATH", test_db)
    if "database" in sys.modules:
        monkeypatch.setattr(sys.modules["database"], "DB_PATH", test_db)
    init_db()
    test_rec = {
        "crop_id": "groundnut",
        "commodity": "Groundnut",
        "variety": "TMV-7",
        "state": "Tamil Nadu",
        "district": "Coimbatore",
        "market": "Pollachi Test Market",
        "report_date": "2026-11-20",
        "min_price": 5800.0,
        "max_price": 6400.0,
        "modal_price": 6100.0,
        "unit": "₹/quintal",
        "arrival_quantity": 250.0,
        "source": "AGMARKNET Unit Test",
        "provider_updated_at": "2026-11-20T18:00:00+05:30",
        "fetched_at": "2026-11-22T00:00:00+05:30",
        "created_at": "2026-11-22T00:00:00+05:30",
    }

    # First insert
    res1 = upsert_market_price(test_rec)
    assert res1 is True

    # Duplicate insert with updated price (idempotent upsert)
    test_rec["modal_price"] = 6250.0
    res2 = upsert_market_price(test_rec)
    assert res2 is True

    # Verify record in DB is updated, not duplicated
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT COUNT(*), modal_price FROM market_prices
            WHERE crop_id = 'groundnut' AND market = 'Pollachi Test Market' AND report_date = '2026-11-20'
            """
        )
        row = cursor.fetchone()
        assert row[0] == 1  # Exactly 1 row, no duplicates
        assert row[1] == 6250.0  # Value updated


def test_no_test_fixtures_in_production_market_db():
    """Phase 8B/8C regression: ensure no unit-test fixtures or mock mandis leak into production market_prices."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT COUNT(*) FROM market_prices
            WHERE LOWER(source) LIKE '%test%'
               OR LOWER(market) LIKE '%test market%'
               OR (market IN ('Pollachi Mandi', 'Anaimalai Mandi', 'Udumalpet Mandi') AND report_date = '2026-11-22')
            """
        )
        leaked_count = cursor.fetchone()[0]
        assert leaked_count == 0, f"Found {leaked_count} test-fixture row(s) in production market_prices!"
