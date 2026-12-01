"""
Test suite for 06:00 AM IST Daily Synchronization Service, Timezone math, and Locks.
"""

import sys
import pathlib
from datetime import datetime
import backend.database as backend_db
from backend.sync.sync_service import (
    get_next_6am_ist,
    seconds_until_next_6am_ist,
    get_sync_status,
)
from backend.database import acquire_lock, release_lock, IST


def test_next_6am_ist_calculation():
    next_6am = get_next_6am_ist()
    now_ist = datetime.now(IST)

    # Next 6 AM must be in the future
    assert next_6am > now_ist
    # Hour must be exactly 6, minute 0, second 0
    assert next_6am.hour == 6
    assert next_6am.minute == 0
    assert next_6am.second == 0

    secs = seconds_until_next_6am_ist()
    assert secs > 0.0
    # Must be less than or equal to 24 hours (86400 seconds)
    assert secs <= 86400.0


def test_concurrency_locking(tmp_path, monkeypatch):
    isolated_db = pathlib.Path(tmp_path) / "test_locks.db"
    monkeypatch.setattr(backend_db, "DB_PATH", isolated_db)
    bare_db = sys.modules.get("database")
    if bare_db is not None:
        monkeypatch.setattr(bare_db, "DB_PATH", isolated_db)
    backend_db.init_db()

    lock_name = "test_unit_lock"
    # First acquisition succeeds
    assert acquire_lock(lock_name, locked_by="test_worker_1") is True
    # Concurrent acquisition fails
    assert acquire_lock(lock_name, locked_by="test_worker_2") is False
    # Release lock
    release_lock(lock_name)
    # Re-acquisition now succeeds
    assert acquire_lock(lock_name, locked_by="test_worker_3") is True
    release_lock(lock_name)


def test_sync_status_telemetry():
    status = get_sync_status()
    assert "status_text" in status
    assert "next_scheduled_update" in status
    assert "06:00:00 IST" in status["next_scheduled_update"]
    assert "market_data" in status
    assert "weather_data" in status
