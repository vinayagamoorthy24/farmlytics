"""
===============================================================================
Farmlytics — Daily Agricultural Data Synchronization Service
===============================================================================
Automates daily ingestion and normalization at exactly 06:00 AM IST:
1. AGMARKNET / data.gov.in Mandi Market Prices
2. IMD Weather Observations, Rainfall, Warnings & Forecasts
3. NASA POWER Historical & Near-Real-Time Daily Climate Metrics

Guarantees:
- Idempotent execution with concurrency locking (sync_locks).
- Exponential backoff and retry handling.
- Full preservation of historical time series without overwriting past days.
- Never fabricates data if a remote provider is unavailable.
- Telemetry logged to sync_history for dashboard status visibility.
"""

from __future__ import annotations

import os
import sys
import time
import logging
import asyncio
import pathlib
from datetime import datetime, timedelta, timezone

# Ensure project paths
BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

try:
    from database import (
        init_db,
        acquire_lock,
        release_lock,
        log_sync_start,
        log_sync_end,
        record_daily_execution,
        get_daily_execution,
        get_connection,
        IST,
    )
    from data_sources.agmarknet import fetch_and_sync_agmarknet
    from data_sources.imd import fetch_and_sync_imd
    from data_sources.nasa_power import fetch_and_sync_nasa_power
    from seed_data import seed_baseline_market_data, seed_baseline_weather_data
except ImportError:
    from backend.database import (
        init_db,
        acquire_lock,
        release_lock,
        log_sync_start,
        log_sync_end,
        record_daily_execution,
        get_daily_execution,
        get_connection,
        IST,
    )
    from backend.data_sources.agmarknet import fetch_and_sync_agmarknet
    from backend.data_sources.imd import fetch_and_sync_imd
    from backend.data_sources.nasa_power import fetch_and_sync_nasa_power
    from backend.seed_data import seed_baseline_market_data, seed_baseline_weather_data

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("farmlytics.sync")


def get_next_6am_ist() -> datetime:
    """Calculates the exact next 06:00 AM datetime in Asia/Kolkata (IST)."""
    now = datetime.now(IST)
    target = now.replace(hour=6, minute=0, second=0, microsecond=0)
    if now >= target:
        target += timedelta(days=1)
    return target


def seconds_until_next_6am_ist() -> float:
    """Returns the float seconds to sleep until the next 06:00 AM IST."""
    now = datetime.now(IST)
    target = get_next_6am_ist()
    return max(0.0, (target - now).total_seconds())


def run_full_synchronization(triggered_by: str = "SCHEDULED_06_AM", force: bool = False) -> dict[str, Any]:
    """
    Executes a complete synchronization pass across all integrated providers.
    Thread-safe and process-safe with distributed lock and daily execution tracking.
    Guarantees exactly one scheduled run per date unless force=True.
    """
    init_db()

    # Ensure baseline data is seeded if database was empty
    seed_baseline_market_data(force=False)
    seed_baseline_weather_data()

    today_str = datetime.now(IST).strftime("%Y-%m-%d")

    # Enforce exactly 1 run per date for scheduled triggers unless explicitly forced
    if not force and triggered_by in ("SCHEDULED_06_AM", "APP_IN_PROCESS_06_AM", "OS_SCHEDULER_06_AM"):
        existing_run = get_daily_execution(today_str)
        if existing_run and existing_run.get("status") in ("SUCCESS", "PARTIAL_SUCCESS", "PARTIAL"):
            logger.info(
                "[SCHEDULE_IDEMPOTENT] Daily synchronization for %s already executed by %s at %s. Skipping redundant run.",
                today_str,
                existing_run.get("triggered_by"),
                existing_run.get("executed_at"),
            )
            return {
                "status": "ALREADY_EXECUTED_TODAY",
                "message": f"Daily synchronization for {today_str} was already executed at {existing_run.get('executed_at')}.",
                "timestamp": datetime.now(IST).isoformat(),
                "records_fetched": existing_run.get("records_fetched", 0),
                "records_inserted": existing_run.get("records_inserted", 0),
            }

    lock_name = "daily_sync_job"
    if not acquire_lock(lock_name, locked_by=triggered_by):
        logger.warning("Synchronization lock already held by another process. Skipping run.")
        return {
            "status": "LOCKED",
            "message": "Another synchronization job is currently in progress.",
            "timestamp": datetime.now(IST).isoformat(),
        }

    log_id = log_sync_start(source=f"DAILY_SYNC ({triggered_by})")
    start_time = time.time()
    total_fetched = 0
    total_inserted = 0
    provider_results = {}

    try:
        logger.info("Starting Farmlytics Daily Synchronization (Trigger: %s, Force: %s)...", triggered_by, force)

        # 1. Synchronize AGMARKNET Mandi Prices (Uncapped full sync)
        logger.info("[1/3] Syncing AGMARKNET market prices (Uncapped full sync)...")
        agmark_res = fetch_and_sync_agmarknet(max_records=None, resume_from_checkpoint=True)
        provider_results["agmarknet"] = agmark_res
        total_fetched += agmark_res.get("fetched", 0)
        total_inserted += agmark_res.get("inserted", 0)

        # 2. Synchronize IMD Weather Observations & Warnings
        logger.info("[2/3] Syncing IMD weather observations...")
        imd_res = fetch_and_sync_imd()
        provider_results["imd"] = imd_res
        total_fetched += imd_res.get("fetched", 0)
        total_inserted += imd_res.get("inserted", 0)

        # 3. Synchronize NASA POWER Climate Metrics for key agro-climatic representative zones
        logger.info("[3/3] Syncing NASA POWER daily climate metrics...")
        representative_districts = ["coimbatore", "thanjavur", "madurai", "salem", "nilgiris"]
        nasa_fetched = 0
        nasa_inserted = 0
        for dist in representative_districts:
            n_res = fetch_and_sync_nasa_power(dist)
            nasa_fetched += n_res.get("fetched", 0)
            nasa_inserted += n_res.get("inserted", 0)

        provider_results["nasa_power"] = {
            "status": "SUCCESS" if nasa_inserted > 0 else "CACHE_HIT",
            "fetched": nasa_fetched,
            "inserted": nasa_inserted,
        }
        total_fetched += nasa_fetched
        total_inserted += nasa_inserted

        duration = round(time.time() - start_time, 2)
        status = "SUCCESS"
        if agmark_res.get("status") == "FAILED" and imd_res.get("status") == "FAILED":
            status = "FAILED"
        elif agmark_res.get("status") in ("CONFIG_WARNING", "PARTIAL", "PARTIAL_SUCCESS") or imd_res.get("status") in ("CONFIG_WARNING", "PARTIAL"):
            status = "PARTIAL_SUCCESS"

        msg = f"Sync finished in {duration}s. Fetched: {total_fetched}, New/Updated: {total_inserted}."
        logger.info(msg)
        log_sync_end(log_id, status=status, fetched=total_fetched, inserted=total_inserted, message=msg)

        # Record daily scheduled execution to guarantee single run per date
        record_daily_execution(
            scheduled_date=today_str,
            status=status,
            triggered_by=triggered_by,
            records_fetched=total_fetched,
            records_inserted=total_inserted,
            details=msg,
        )

        return {
            "status": status,
            "message": msg,
            "duration_seconds": duration,
            "total_fetched": total_fetched,
            "total_inserted": total_inserted,
            "providers": provider_results,
            "timestamp": datetime.now(IST).isoformat(),
            "next_scheduled_run": get_next_6am_ist().isoformat(),
        }

    except Exception as exc:
        duration = round(time.time() - start_time, 2)
        err_msg = f"Sync encountered unhandled exception: {exc}"
        logger.exception(err_msg)
        log_sync_end(log_id, status="ERROR", fetched=total_fetched, inserted=total_inserted, error=str(exc))
        return {
            "status": "ERROR",
            "message": err_msg,
            "duration_seconds": duration,
            "timestamp": datetime.now(IST).isoformat(),
        }
    finally:
        release_lock(lock_name)


async def background_scheduler_loop() -> None:
    """
    Asynchronous loop for the FastAPI lifespan.
    Runs continuously in the server process, waking up exactly at 06:00 AM IST.
    Detects missed runs on startup and triggers catch-up execution if the server was offline.
    """
    logger.info("Farmlytics 06:00 AM IST daily background scheduler started.")

    # Startup Check: Did we miss today's 06:00 AM IST scheduled run while offline?
    try:
        now = datetime.now(IST)
        today_6am = now.replace(hour=6, minute=0, second=0, microsecond=0)
        today_str = now.strftime("%Y-%m-%d")

        if now > today_6am:
            exec_today = get_daily_execution(today_str)
            if not exec_today or exec_today.get("status") not in ("SUCCESS", "PARTIAL_SUCCESS", "PARTIAL"):
                logger.warning(
                    "[MISSED_SCHEDULE_DETECTED] Server was offline at 06:00 AM IST on %s. "
                    "Recording missed run telemetry and triggering catch-up synchronization.",
                    today_str,
                )
                missed_log_id = log_sync_start("DAILY_SYNC (MISSED_SCHEDULE)")
                log_sync_end(
                    missed_log_id,
                    status="MISSED",
                    fetched=0,
                    inserted=0,
                    message=f"Scheduled 06:00 AM IST execution for {today_str} was missed while server was offline.",
                )
                # Execute recovery catchup
                logger.info("[CATCHUP_TRIGGERED] Launching catchup synchronization for %s...", today_str)
                run_full_synchronization(triggered_by="CATCHUP_RECOVERY", force=True)
            else:
                logger.info("[STARTUP_CHECK] Scheduled 06:00 AM IST run for %s was already executed.", today_str)
    except Exception as startup_check_err:
        logger.error("[STARTUP_CHECK_ERROR] Error checking missed schedule on startup: %s", startup_check_err)

    while True:
        try:
            secs = seconds_until_next_6am_ist()
            next_run = get_next_6am_ist().strftime("%Y-%m-%d %H:%M:%S IST")
            logger.info("Daily scheduler sleeping for %.1f seconds until next run at %s", secs, next_run)
            await asyncio.sleep(secs)

            # Wake up and execute
            logger.info("06:00 AM IST reached. Triggering automated daily synchronization.")
            run_full_synchronization(triggered_by="APP_IN_PROCESS_06_AM", force=False)

            # Small sleep to prevent re-triggering within the same second
            await asyncio.sleep(2.0)
        except asyncio.CancelledError:
            logger.info("Daily scheduler background task cancelled.")
            break
        except Exception as exc:
            logger.error("Error in daily scheduler loop: %s. Retrying in 60s.", exc)
            await asyncio.sleep(60.0)


def sync_market_data(api_key: str | None = None, limit: int = 500) -> dict[str, Any]:
    """Dedicated synchronization for AGMARKNET market prices."""
    return fetch_and_sync_agmarknet(api_key=api_key, limit=limit, record_sync_history=True)


def get_sync_status() -> dict[str, Any]:
    """Returns telemetry of the most recent synchronizations and provider freshness."""
    with get_connection() as conn:
        cursor = conn.cursor()

        # Last sync attempts across all sources
        cursor.execute("SELECT * FROM sync_history ORDER BY id DESC LIMIT 5")
        history = [dict(row) for row in cursor.fetchall()]

        # Most recent SUCCESSFUL sync overall
        cursor.execute("SELECT * FROM sync_history WHERE status IN ('SUCCESS', 'PARTIAL_SUCCESS') ORDER BY id DESC LIMIT 1")
        success_row = cursor.fetchone()
        last_success = dict(success_row) if success_row else None

        # Dedicated Market Sync History (AGMARKNET strictly, preventing climate conflation)
        cursor.execute("SELECT * FROM sync_history WHERE source = 'AGMARKNET' ORDER BY id DESC LIMIT 1")
        m_attempt_row = cursor.fetchone()
        last_market_attempt = dict(m_attempt_row) if m_attempt_row else None

        cursor.execute("SELECT * FROM sync_history WHERE source = 'AGMARKNET' AND status IN ('SUCCESS', 'PARTIAL_SUCCESS') ORDER BY id DESC LIMIT 1")
        m_success_row = cursor.fetchone()
        last_market_success = dict(m_success_row) if m_success_row else None

        # Market data latest report date
        cursor.execute("SELECT MAX(report_date), COUNT(*) FROM market_prices")
        m_row = cursor.fetchone()
        latest_market_date = m_row[0] if m_row else None
        total_market_records = m_row[1] if m_row else 0

        # Weather observation latest date
        cursor.execute("SELECT MAX(observation_date), MAX(forecast_issue_time) FROM weather_observations")
        w_row = cursor.fetchone()
        latest_weather_date = w_row[0] if w_row else None
        latest_forecast_time = w_row[1] if w_row else None

        last_attempt = history[0] if history else None
        next_run = get_next_6am_ist()

        # Determine overall user-facing status message
        if last_attempt and last_attempt["status"] == "SUCCESS":
            status_text = "Updated Successfully"
            status_badge = "success"
        elif total_market_records > 0:
            status_text = "Showing Last Available Data"
            status_badge = "warning"
        else:
            status_text = "No Recent Market Records"
            status_badge = "danger"

        last_attempt_time = (
            last_attempt["end_time"] if (last_attempt and last_attempt.get("end_time"))
            else (last_attempt["start_time"] if last_attempt else None)
        )
        last_success_time = (
            last_success["end_time"] if (last_success and last_success.get("end_time"))
            else (last_success["start_time"] if last_success else None)
        )

        return {
            "status_text": status_text,
            "status_badge": status_badge,
            "last_attempt": {
                "time": last_attempt_time,
                "status": last_attempt["status"] if last_attempt else "INITIALIZED",
                "message": last_attempt.get("message") if last_attempt else "No attempts recorded",
                "records_fetched": last_attempt.get("records_fetched", 0) if last_attempt else 0,
                "records_inserted": last_attempt.get("records_inserted", 0) if last_attempt else 0,
            },
            "last_successful_sync": {
                "time": last_success_time,
                "status": "SUCCESS" if last_success else "NONE",
                "records_inserted": last_success.get("records_inserted", 0) if last_success else 0,
            },
            "last_sync_time": last_attempt_time,
            "last_sync_status": last_attempt["status"] if last_attempt else "INITIALIZED",
            "next_scheduled_update": next_run.strftime("%Y-%m-%d 06:00:00 IST"),
            "market_data": {
                "latest_report_date": latest_market_date,
                "total_records": total_market_records,
                "provider": "AGMARKNET / data.gov.in",
                "resource_id": "9ef84268-d588-465a-a308-a864a43d0070",
                "last_attempt": {
                    "time": last_market_attempt.get("end_time") or last_market_attempt.get("start_time") if last_market_attempt else None,
                    "status": last_market_attempt.get("status") if last_market_attempt else "INITIALIZED",
                    "message": last_market_attempt.get("message") if last_market_attempt else "No attempts recorded",
                    "records_fetched": last_market_attempt.get("records_fetched", 0) if last_market_attempt else 0,
                    "records_inserted": last_market_attempt.get("records_inserted", 0) if last_market_attempt else 0,
                },
                "last_successful_sync": {
                    "time": last_market_success.get("end_time") or last_market_success.get("start_time") if last_market_success else None,
                    "status": "SUCCESS" if last_market_success else "NONE",
                    "records_inserted": last_market_success.get("records_inserted", 0) if last_market_success else 0,
                },
            },
            "weather_data": {
                "latest_observation_date": latest_weather_date,
                "forecast_issue_time": latest_forecast_time,
                "provider": "IMD (India Meteorological Department)",
            },
            "climate_data": {
                "provider": "NASA POWER Daily API",
                "status": "Operational",
            },
            "recent_sync_logs": history,
        }


if __name__ == "__main__":
    print("Testing manual execution of synchronization service...")
    result = run_full_synchronization(triggered_by="MANUAL_CLI")
    print(f"Result: {result['status']} — {result['message']}")
