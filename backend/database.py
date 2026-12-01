"""
===============================================================================
Farmlytics — Database & Persistence Layer
===============================================================================
Manages SQLite database for:
1. Historical & live AGMARKNET market prices across Tamil Nadu mandis.
2. IMD weather observations, forecasts, and warning bulletins.
3. NASA POWER historical daily climate metrics.
4. Synchronization history and distributed execution locks.
"""

from __future__ import annotations

import os
import sqlite3
import pathlib
from datetime import datetime, timezone, timedelta
from typing import Any

# Database path (configurable via FARMLYTICS_DB_PATH for test/staging isolation)
BASE_DIR = pathlib.Path(__file__).resolve().parent
DATA_DIR = BASE_DIR.parent / "data"
_ENV_DB_PATH = os.getenv("FARMLYTICS_DB_PATH", "").strip()
DB_PATH = pathlib.Path(_ENV_DB_PATH) if _ENV_DB_PATH else (DATA_DIR / "farmlytics.db")

# IST timezone helper
IST = timezone(timedelta(hours=5, minutes=30))


def get_connection() -> sqlite3.Connection:
    """Creates a configured connection to the SQLite database with WAL mode."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA synchronous = NORMAL;")
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    """Initializes all database tables, constraints, and indexes idempotently."""
    with get_connection() as conn:
        cursor = conn.cursor()

        # 1. Market prices table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS market_prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                crop_id TEXT NOT NULL,
                commodity TEXT NOT NULL,
                variety TEXT NOT NULL DEFAULT 'Common',
                state TEXT NOT NULL DEFAULT 'Tamil Nadu',
                district TEXT NOT NULL,
                market TEXT NOT NULL,
                report_date TEXT NOT NULL,
                min_price REAL,
                max_price REAL,
                modal_price REAL NOT NULL,
                unit TEXT NOT NULL DEFAULT '₹/quintal',
                raw_price REAL,
                raw_unit TEXT DEFAULT '₹/quintal',
                arrival_quantity REAL,
                source TEXT NOT NULL DEFAULT 'AGMARKNET / data.gov.in',
                provider_updated_at TEXT,
                fetched_at TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(crop_id, variety, state, district, market, report_date)
            );
        """)

        # Idempotent migration for raw traceability columns
        cursor.execute("PRAGMA table_info(market_prices);")
        existing_cols = [row[1] for row in cursor.fetchall()]
        if "raw_price" not in existing_cols:
            cursor.execute("ALTER TABLE market_prices ADD COLUMN raw_price REAL;")
        if "raw_unit" not in existing_cols:
            cursor.execute("ALTER TABLE market_prices ADD COLUMN raw_unit TEXT DEFAULT '₹/quintal';")

        cursor.execute("CREATE INDEX IF NOT EXISTS idx_mp_crop_date ON market_prices(crop_id, report_date);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_mp_district ON market_prices(district);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_mp_market ON market_prices(market);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_mp_date ON market_prices(report_date);")

        # 2. Weather observations & forecasts table (IMD)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS weather_observations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                district TEXT NOT NULL,
                station_name TEXT,
                observation_date TEXT NOT NULL,
                observation_time TEXT,
                temp_c REAL,
                temp_max_c REAL,
                temp_min_c REAL,
                rainfall_mm REAL,
                humidity_pct REAL,
                weather_condition TEXT,
                source TEXT NOT NULL DEFAULT 'IMD',
                forecast_issue_time TEXT,
                forecast_summary TEXT,
                warning_level TEXT DEFAULT 'Green',
                warning_text TEXT,
                fetched_at TEXT NOT NULL,
                UNIQUE(district, observation_date, source)
            );
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_weather_dist_date ON weather_observations(district, observation_date);")

        # 3. Climate historical daily metrics (NASA POWER)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS climate_historical (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                district TEXT NOT NULL,
                record_date TEXT NOT NULL,
                temp_avg_c REAL,
                temp_max_c REAL,
                temp_min_c REAL,
                rainfall_mm REAL,
                humidity_pct REAL,
                source TEXT NOT NULL DEFAULT 'NASA POWER',
                fetched_at TEXT NOT NULL,
                UNIQUE(district, record_date, source)
            );
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_climate_dist_date ON climate_historical(district, record_date);")

        # 4. Synchronization history table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sync_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT,
                status TEXT NOT NULL,
                records_fetched INTEGER DEFAULT 0,
                records_inserted INTEGER DEFAULT 0,
                message TEXT,
                error_details TEXT
            );
        """)
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_sync_time ON sync_history(start_time);")

        # 5. Synchronization lock table (prevents concurrent jobs)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sync_locks (
                job_name TEXT PRIMARY KEY,
                locked_at TEXT NOT NULL,
                locked_by TEXT NOT NULL
            );
        """)

        # 6. Daily schedule executions table (ensures exactly 1 scheduled run per date)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS daily_schedule_executions (
                scheduled_date TEXT PRIMARY KEY,
                executed_at TEXT NOT NULL,
                status TEXT NOT NULL,
                triggered_by TEXT NOT NULL,
                records_fetched INTEGER DEFAULT 0,
                records_inserted INTEGER DEFAULT 0,
                details TEXT
            );
        """)

        # 7. Checkpoints table for transactional multi-page sync resumption
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sync_checkpoints (
                source TEXT PRIMARY KEY,
                last_offset INTEGER NOT NULL DEFAULT 0,
                page_num INTEGER NOT NULL DEFAULT 0,
                total_raw INTEGER NOT NULL DEFAULT 0,
                total_inserted INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'IN_PROGRESS',
                updated_at TEXT NOT NULL
            );
        """)

        # 8. Idempotent canonicalization migration for district names in market_prices
        cursor.execute("""
            DELETE FROM market_prices 
            WHERE district IN ('Chengalpet', 'Kannyiakumari', 'Thenkasi', 'Thiruchirappalli', 'Thirupathur', 'Thiruppur')
              AND EXISTS (
                  SELECT 1 FROM market_prices m2
                  WHERE m2.district IN ('Chengalpattu', 'Kanyakumari', 'Tenkasi', 'Tiruchirappalli', 'Tirupattur', 'Tiruppur')
                    AND m2.crop_id = market_prices.crop_id
                    AND m2.variety = market_prices.variety
                    AND m2.market = market_prices.market
                    AND m2.report_date = market_prices.report_date
              );
        """)
        cursor.execute("UPDATE market_prices SET district = 'Viluppuram' WHERE district = 'Villupuram';")
        cursor.execute("UPDATE market_prices SET district = 'Chengalpattu' WHERE district = 'Chengalpet';")
        cursor.execute("UPDATE market_prices SET district = 'Kanyakumari' WHERE district = 'Kannyiakumari';")
        cursor.execute("UPDATE market_prices SET district = 'Tenkasi' WHERE district = 'Thenkasi';")
        cursor.execute("UPDATE market_prices SET district = 'Tiruchirappalli' WHERE district = 'Thiruchirappalli';")
        cursor.execute("UPDATE market_prices SET district = 'Tirupattur' WHERE district = 'Thirupathur';")
        cursor.execute("UPDATE market_prices SET district = 'Tiruppur' WHERE district = 'Thiruppur';")

        conn.commit()


def save_sync_checkpoint(
    source: str,
    offset: int,
    page_num: int,
    total_raw: int,
    total_inserted: int,
    status: str = "IN_PROGRESS",
) -> None:
    """Saves or updates progress checkpoint for transactional multi-page sync."""
    now_ist = datetime.now(IST).isoformat()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO sync_checkpoints (source, last_offset, page_num, total_raw, total_inserted, status, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(source) DO UPDATE SET
                last_offset = excluded.last_offset,
                page_num = excluded.page_num,
                total_raw = excluded.total_raw,
                total_inserted = excluded.total_inserted,
                status = excluded.status,
                updated_at = excluded.updated_at
            """,
            (source, offset, page_num, total_raw, total_inserted, status, now_ist),
        )
        conn.commit()


def get_sync_checkpoint(source: str) -> dict[str, Any] | None:
    """Retrieves active checkpoint for a sync source if one exists."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM sync_checkpoints WHERE source = ?", (source,))
        row = cursor.fetchone()
        return dict(row) if row else None


def clear_sync_checkpoint(source: str) -> None:
    """Clears checkpoint upon successful completion."""
    with get_connection() as conn:
        conn.execute("DELETE FROM sync_checkpoints WHERE source = ?", (source,))
        conn.commit()


def record_daily_execution(
    scheduled_date: str,
    status: str,
    triggered_by: str,
    records_fetched: int = 0,
    records_inserted: int = 0,
    details: str = "",
) -> None:
    """Records or updates a scheduled daily execution for a specific date."""
    now_ist = datetime.now(IST).isoformat()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO daily_schedule_executions (
                scheduled_date, executed_at, status, triggered_by, records_fetched, records_inserted, details
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(scheduled_date) DO UPDATE SET
                executed_at = excluded.executed_at,
                status = excluded.status,
                triggered_by = excluded.triggered_by,
                records_fetched = excluded.records_fetched,
                records_inserted = excluded.records_inserted,
                details = excluded.details
            """,
            (scheduled_date, now_ist, status, triggered_by, records_fetched, records_inserted, details),
        )
        conn.commit()


def get_daily_execution(scheduled_date: str) -> dict[str, Any] | None:
    """Retrieves execution record for a specific date if it ran."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM daily_schedule_executions WHERE scheduled_date = ?", (scheduled_date,))
        row = cursor.fetchone()
        return dict(row) if row else None


def acquire_lock(job_name: str, locked_by: str = "app") -> bool:
    """Attempts to acquire a named lock. Stale locks older than 30 minutes are evicted."""
    now_ist = datetime.now(IST).isoformat()
    thirty_mins_ago = (datetime.now(IST) - timedelta(minutes=30)).isoformat()

    with get_connection() as conn:
        cursor = conn.cursor()
        # Clean expired locks
        cursor.execute("DELETE FROM sync_locks WHERE job_name = ? AND locked_at < ?", (job_name, thirty_mins_ago))
        try:
            cursor.execute("INSERT INTO sync_locks (job_name, locked_at, locked_by) VALUES (?, ?, ?)", (job_name, now_ist, locked_by))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False


def release_lock(job_name: str) -> None:
    """Releases a named lock."""
    with get_connection() as conn:
        conn.execute("DELETE FROM sync_locks WHERE job_name = ?", (job_name,))
        conn.commit()


def log_sync_start(source: str) -> int:
    """Logs the beginning of a synchronization task and returns the record ID."""
    now_ist = datetime.now(IST).isoformat()
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO sync_history (source, start_time, status) VALUES (?, ?, 'IN_PROGRESS')",
            (source, now_ist),
        )
        conn.commit()
        return cursor.lastrowid or 0


def log_sync_end(
    log_id: int,
    status: str,
    fetched: int = 0,
    inserted: int = 0,
    message: str = "",
    error: str = "",
) -> None:
    """Updates a synchronization log entry with final status and metrics."""
    now_ist = datetime.now(IST).isoformat()
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE sync_history
            SET end_time = ?, status = ?, records_fetched = ?, records_inserted = ?, message = ?, error_details = ?
            WHERE id = ?
            """,
            (now_ist, status, fetched, inserted, message, error, log_id),
        )
        conn.commit()


def upsert_market_price(record: dict[str, Any]) -> bool:
    """
    Inserts or updates a market price observation idempotently.
    Returns True if a new row was inserted or updated.
    """
    rec = dict(record)
    rec.setdefault("raw_price", rec.get("modal_price"))
    rec.setdefault("raw_unit", rec.get("unit", "₹/quintal"))

    sql = """
        INSERT INTO market_prices (
            crop_id, commodity, variety, state, district, market, report_date,
            min_price, max_price, modal_price, unit, raw_price, raw_unit, arrival_quantity,
            source, provider_updated_at, fetched_at, created_at
        ) VALUES (
            :crop_id, :commodity, :variety, :state, :district, :market, :report_date,
            :min_price, :max_price, :modal_price, :unit, :raw_price, :raw_unit, :arrival_quantity,
            :source, :provider_updated_at, :fetched_at, :created_at
        )
        ON CONFLICT(crop_id, variety, state, district, market, report_date) DO UPDATE SET
            min_price = excluded.min_price,
            max_price = excluded.max_price,
            modal_price = excluded.modal_price,
            unit = excluded.unit,
            raw_price = COALESCE(excluded.raw_price, market_prices.raw_price),
            raw_unit = COALESCE(excluded.raw_unit, market_prices.raw_unit),
            arrival_quantity = COALESCE(excluded.arrival_quantity, market_prices.arrival_quantity),
            provider_updated_at = excluded.provider_updated_at,
            fetched_at = excluded.fetched_at;
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, rec)
        conn.commit()
        return cursor.rowcount > 0


def upsert_weather_observation(record: dict[str, Any]) -> bool:
    """Inserts or updates a weather observation idempotently."""
    sql = """
        INSERT INTO weather_observations (
            district, station_name, observation_date, observation_time,
            temp_c, temp_max_c, temp_min_c, rainfall_mm, humidity_pct,
            weather_condition, source, forecast_issue_time, forecast_summary,
            warning_level, warning_text, fetched_at
        ) VALUES (
            :district, :station_name, :observation_date, :observation_time,
            :temp_c, :temp_max_c, :temp_min_c, :rainfall_mm, :humidity_pct,
            :weather_condition, :source, :forecast_issue_time, :forecast_summary,
            :warning_level, :warning_text, :fetched_at
        )
        ON CONFLICT(district, observation_date, source) DO UPDATE SET
            temp_c = excluded.temp_c,
            temp_max_c = excluded.temp_max_c,
            temp_min_c = excluded.temp_min_c,
            rainfall_mm = excluded.rainfall_mm,
            humidity_pct = excluded.humidity_pct,
            weather_condition = excluded.weather_condition,
            forecast_issue_time = excluded.forecast_issue_time,
            forecast_summary = excluded.forecast_summary,
            warning_level = excluded.warning_level,
            warning_text = excluded.warning_text,
            fetched_at = excluded.fetched_at;
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, record)
        conn.commit()
        return cursor.rowcount > 0


def upsert_climate_historical(record: dict[str, Any]) -> bool:
    """Inserts or updates a NASA POWER daily historical record idempotently."""
    sql = """
        INSERT INTO climate_historical (
            district, record_date, temp_avg_c, temp_max_c, temp_min_c,
            rainfall_mm, humidity_pct, source, fetched_at
        ) VALUES (
            :district, :record_date, :temp_avg_c, :temp_max_c, :temp_min_c,
            :rainfall_mm, :humidity_pct, :source, :fetched_at
        )
        ON CONFLICT(district, record_date, source) DO UPDATE SET
            temp_avg_c = excluded.temp_avg_c,
            temp_max_c = excluded.temp_max_c,
            temp_min_c = excluded.temp_min_c,
            rainfall_mm = excluded.rainfall_mm,
            humidity_pct = excluded.humidity_pct,
            fetched_at = excluded.fetched_at;
    """
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(sql, record)
        conn.commit()
        return cursor.rowcount > 0
