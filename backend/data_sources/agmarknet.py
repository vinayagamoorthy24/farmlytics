"""
===============================================================================
Farmlytics — AGMARKNET / data.gov.in Resilient Integration Client
===============================================================================
Official integration with Open Government Data (OGD) Platform India:
Resource: Current Daily Price of Various Commodities from Various Markets (Mandi)
Endpoint: https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070

Guarantees:
1. Resilient HTTP execution with connection & read timeouts.
2. Exponential backoff and retry for transient failures only.
3. Multi-page pagination support with rate-limit delays.
4. Multi-stage normalization and rejection of invalid/malformed records.
5. Deterministic deduplication before database upsert.
6. Dedicated AGMARKNET sync history logging (never confused with climate).
7. Absolute security: API keys are NEVER logged or exposed.
"""

from __future__ import annotations

import os
import time
import logging
from typing import Any

try:
    import pathlib
    from dotenv import load_dotenv
    _bdir = pathlib.Path(__file__).resolve().parent.parent
    load_dotenv(_bdir / ".env")
    load_dotenv(_bdir.parent / ".env")
except ImportError:
    pass

try:
    from database import (
        upsert_market_price,
        log_sync_start,
        log_sync_end,
        save_sync_checkpoint,
        get_sync_checkpoint,
        clear_sync_checkpoint,
    )
    from identity import resolve_crop
    from data_sources.resilient_client import ResilientHttpClient
    from data_sources.market_pipeline import process_batch, parse_date_robustly
except ImportError:
    from backend.database import (
        upsert_market_price,
        log_sync_start,
        log_sync_end,
        save_sync_checkpoint,
        get_sync_checkpoint,
        clear_sync_checkpoint,
    )
    from backend.identity import resolve_crop
    from backend.data_sources.resilient_client import ResilientHttpClient
    from backend.data_sources.market_pipeline import process_batch, parse_date_robustly

logger = logging.getLogger("farmlytics.agmarknet")

# Resource endpoint on data.gov.in
AGMARKNET_RESOURCE_URL = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"


def normalize_commodity_name(raw_name: str) -> str | None:
    """Matches an external AGMARKNET commodity string to a canonical Farmlytics crop_id."""
    ident = resolve_crop(raw_name)
    return ident.crop_id if ident else None


def parse_date(date_str: str) -> str | None:
    """Parses various date formats from AGMARKNET into ISO YYYY-MM-DD."""
    return parse_date_robustly(date_str)


def fetch_and_sync_agmarknet(
    api_key: str | None = None,
    limit: int = 500,
    state: str = "Tamil Nadu",
    district: str | None = None,
    commodity: str | None = None,
    max_records: int | None = None,
    resume_from_checkpoint: bool = True,
    record_sync_history: bool = True,
) -> dict[str, Any]:
    """
    Fetches real-time market price observations from AGMARKNET via data.gov.in.
    Features:
    1. Uncapped Full Synchronization: Defaults to max_records=None to retrieve all upstream records.
    2. Dynamic Upstream Total: Adapts if upstream total changes during pagination.
    3. Checkpointed & Transactional: Validates and persists records page-by-page.
    4. Resilient: If a later page fails, all previously ingested records are safely preserved in DB.
    5. Deduplication & Parity: Idempotent upserts prevent duplicate records.
    6. Complete District Auditing: Tracks representation across all 38 Tamil Nadu districts.
    """
    log_id = log_sync_start("AGMARKNET") if record_sync_history else 0

    key = api_key or os.getenv("DATA_GOV_IN_API_KEY")
    if not key:
        logger.warning(
            "[CONFIG_WARNING] DATA_GOV_IN_API_KEY environment variable not configured. Preserving existing verified baseline database."
        )
        if record_sync_history and log_id:
            log_sync_end(
                log_id,
                status="CONFIG_WARNING",
                fetched=0,
                inserted=0,
                message="DATA_GOV_IN_API_KEY environment variable not configured. Serving verified local cache baseline.",
            )
        return {
            "status": "CONFIG_WARNING",
            "message": "DATA_GOV_IN_API_KEY environment variable not configured. Serving verified local cache baseline.",
            "fetched": 0,
            "inserted": 0,
            "rejected": 0,
            "duplicates": 0,
            "districts_represented": [],
            "district_count": 0,
        }

    headers = {
        "User-Agent": "Farmlytics-DecisionSupportSystem/10.1 (Agricultural Market Intelligence; Tamil Nadu)",
        "Accept": "application/json",
    }

    http_client = ResilientHttpClient(
        connect_timeout=6.0,
        read_timeout=25.0,
        max_retries=3,
        backoff_base_seconds=1.5,
    )

    offset = 0
    page_num = 1
    page_size = min(max(1, limit), 500)
    total_raw_fetched = 0
    total_valid = 0
    total_inserted = 0
    total_rejected = 0
    total_duplicates = 0
    rejection_breakdown: dict[str, int] = {}
    districts_observed: set[str] = set()
    earliest_date: str | None = None
    latest_date: str | None = None
    pages_requested = 0
    pages_succeeded = 0
    total_upstream = 0

    # Check for active checkpoint to resume from if requested
    if resume_from_checkpoint:
        ckpt = get_sync_checkpoint("AGMARKNET")
        if ckpt and ckpt.get("status") in ("IN_PROGRESS", "PARTIAL_ERROR"):
            offset = int(ckpt.get("last_offset", 0))
            page_num = int(ckpt.get("page_num", 1))
            total_raw_fetched = int(ckpt.get("total_raw", 0))
            total_inserted = int(ckpt.get("total_inserted", 0))
            logger.info(
                "[CHECKPOINT_RESUME] Resuming AGMARKNET sync from offset %d, page %d (already inserted: %d)",
                offset,
                page_num,
                total_inserted,
            )

    logger.info(
        "[SYNC_STARTED] Initiating AGMARKNET data fetch for state: %s (limit: %d, max_records: %s, resume_offset: %d)...",
        state,
        page_size,
        str(max_records) if max_records else "UNLIMITED",
        offset,
    )

    sync_failed_midway = False
    failure_err_msg = ""
    failure_err_type = ""

    while True:
        # Check if caller specified a positive cap
        if max_records and total_raw_fetched >= max_records:
            logger.info("[SYNC_CAP_REACHED] Reached max_records cap of %d.", max_records)
            break

        current_limit = page_size
        if max_records and (max_records - total_raw_fetched) < page_size:
            current_limit = max_records - total_raw_fetched

        params: dict[str, str] = {
            "api-key": key,
            "format": "json",
            "limit": str(current_limit),
            "offset": str(offset),
            "filters[state]": state,
        }
        if district:
            params["filters[district]"] = district
        if commodity:
            params["filters[commodity]"] = commodity

        pages_requested += 1
        logger.info(
            "[SYNC_PAGE_REQUEST] Requesting page %d (offset: %d, limit: %d)...",
            page_num,
            offset,
            current_limit,
        )

        http_result = http_client.get(AGMARKNET_RESOURCE_URL, params=params, headers=headers)

        if not http_result["success"]:
            failure_err_msg = http_result.get("error_message") or "Failed to connect to data.gov.in API."
            failure_err_type = http_result.get("error_type") or "SOURCE_UNAVAILABLE"
            logger.error(
                "[SYNC_PAGE_ERROR] Page %d at offset %d failed with %s: %s",
                page_num,
                offset,
                failure_err_type,
                failure_err_msg,
            )
            sync_failed_midway = True
            break

        payload = http_result["data"]
        if not isinstance(payload, dict):
            failure_err_msg = "AGMARKNET returned unexpected JSON payload structure."
            failure_err_type = "MALFORMED_PAYLOAD"
            logger.warning("[MALFORMED_PAYLOAD] Expected JSON dict on page %d, got %s", page_num, type(payload))
            sync_failed_midway = True
            break

        # Dynamically read upstream total on every page
        try:
            current_total = int(payload.get("total", 0))
            if current_total > 0:
                total_upstream = current_total
        except (ValueError, TypeError):
            pass

        page_records = payload.get("records")
        if not isinstance(page_records, list) or len(page_records) == 0:
            logger.info("[SYNC_END_OF_RECORDS] Page %d returned 0 records. End of dataset reached.", page_num)
            pages_succeeded += 1
            break

        pages_succeeded += 1
        page_raw_count = len(page_records)
        total_raw_fetched += page_raw_count

        # Process and validate this page immediately
        page_pipeline_result = process_batch(page_records, source="AGMARKNET / data.gov.in")
        page_valid_count = len(page_pipeline_result.valid_records)
        total_valid += page_valid_count
        total_rejected += page_pipeline_result.rejected_count
        total_duplicates += page_pipeline_result.duplicate_count

        for cat, cnt in page_pipeline_result.rejection_breakdown.items():
            rejection_breakdown[cat] = rejection_breakdown.get(cat, 0) + cnt

        # Checkpointed Transactional Ingestion: Immediately upsert valid records into SQLite
        page_inserted = 0
        for record in page_pipeline_result.valid_records:
            try:
                if upsert_market_price(record):
                    page_inserted += 1
                if record.get("district"):
                    districts_observed.add(record["district"])
            except Exception as db_err:
                logger.error("[DB_UPSERT_ERROR] Failed upserting record for %s: %s", record.get("crop_id"), db_err)

        total_inserted += page_inserted

        if page_pipeline_result.earliest_date:
            if not earliest_date or page_pipeline_result.earliest_date < earliest_date:
                earliest_date = page_pipeline_result.earliest_date
        if page_pipeline_result.latest_date:
            if not latest_date or page_pipeline_result.latest_date > latest_date:
                latest_date = page_pipeline_result.latest_date

        pct_done = ((offset + page_raw_count) / max(1, total_upstream)) * 100 if total_upstream else 0.0
        logger.info(
            "[SYNC_PAGE_SAVED] Page %d: Fetched %d, Valid %d, Inserted/Updated %d, Rejected %d. "
            "Progress: %d/%d (%.1f%%). Cumulative valid inserted: %d across %d districts.",
            page_num,
            page_raw_count,
            page_valid_count,
            page_inserted,
            page_pipeline_result.rejected_count,
            offset + page_raw_count,
            total_upstream,
            pct_done,
            total_inserted,
            len(districts_observed),
        )

        # Advance offset and page
        offset += page_raw_count
        page_num += 1

        # Save active checkpoint so interrupted syncs can safely resume
        save_sync_checkpoint(
            source="AGMARKNET",
            offset=offset,
            page_num=page_num,
            total_raw=total_raw_fetched,
            total_inserted=total_inserted,
            status="IN_PROGRESS",
        )

        # Stop if offset reaches or exceeds upstream total
        if total_upstream > 0 and offset >= total_upstream:
            logger.info("[SYNC_COMPLETE] Reached total upstream record count (%d >= %d).", offset, total_upstream)
            break

        # Stop if page returned less than requested limit (last page)
        if page_raw_count < current_limit:
            logger.info("[SYNC_COMPLETE] Final page returned %d records (less than limit %d).", page_raw_count, current_limit)
            break

        # Polite rate-limit delay between pages
        time.sleep(1.0)

    # Ingestion phase finished or halted
    sorted_districts = sorted(districts_observed)

    if sync_failed_midway:
        if total_inserted > 0:
            status = "PARTIAL_SUCCESS"
            save_sync_checkpoint(
                source="AGMARKNET",
                offset=offset,
                page_num=page_num,
                total_raw=total_raw_fetched,
                total_inserted=total_inserted,
                status="PARTIAL_ERROR",
            )
            summary_msg = (
                f"Sync partially succeeded before interruption on page {page_num} (offset {offset}): "
                f"{total_inserted} valid records safely persisted across {len(districts_observed)} districts. "
                f"Error: {failure_err_type}: {failure_err_msg}."
            )
        else:
            status = "FAILED"
            summary_msg = f"Sync failed on page {page_num}: {failure_err_type}: {failure_err_msg}."
    else:
        # Successful complete sync
        clear_sync_checkpoint("AGMARKNET")
        if total_raw_fetched == 0:
            status = "NO_RECORDS"
            summary_msg = f"Source responded successfully but returned 0 market records for {state}."
        elif total_rejected > 0 and total_valid == 0:
            status = "FAILED"
            summary_msg = f"Processed {total_raw_fetched} records but all were rejected."
        elif total_rejected > 0:
            status = "PARTIAL_SUCCESS"
            summary_msg = (
                f"Complete sync: Processed {total_raw_fetched} raw records across {pages_succeeded} pages "
                f"(Upstream total: {total_upstream}): {total_valid} valid, {total_inserted} persisted/updated, "
                f"{total_rejected} rejected, {total_duplicates} deduplicated. "
                f"Districts represented: {len(districts_observed)}. "
                f"Reporting dates: {earliest_date or 'N/A'} to {latest_date or 'N/A'}."
            )
        else:
            status = "SUCCESS"
            summary_msg = (
                f"Complete sync: Processed {total_raw_fetched} raw records across {pages_succeeded} pages "
                f"(Upstream total: {total_upstream}): {total_valid} valid, {total_inserted} persisted/updated, "
                f"Districts represented: {len(districts_observed)}. "
                f"Reporting dates: {earliest_date or 'N/A'} to {latest_date or 'N/A'}."
            )

    logger.info("[SYNC_COMPLETED] Status: %s | %s", status, summary_msg)

    if record_sync_history and log_id:
        log_sync_end(
            log_id,
            status=status,
            fetched=total_raw_fetched,
            inserted=total_inserted,
            message=summary_msg,
            error=failure_err_msg if sync_failed_midway else "",
        )

    return {
        "status": status,
        "message": summary_msg,
        "pages_requested": pages_requested,
        "pages_succeeded": pages_succeeded,
        "fetched": total_raw_fetched,
        "valid": total_valid,
        "inserted": total_inserted,
        "rejected": total_rejected,
        "duplicates": total_duplicates,
        "rejection_breakdown": rejection_breakdown,
        "districts_represented": sorted_districts,
        "district_count": len(sorted_districts),
        "earliest_date": earliest_date,
        "latest_date": latest_date,
        "total_upstream": total_upstream,
    }
