"""
===============================================================================
Farmlytics — Market Data Normalization, Quality & Deduplication Pipeline
===============================================================================
Ensures raw external data NEVER reaches the database or UI directly.
Implements:
1. Field-level Type & Sanity Validation (non-zero positive numeric prices, realistic bounds)
2. Canonical Crop & District Identity Normalization (prevents identity confusion)
3. Deterministic In-memory & Database Deduplication
4. Rejection Diagnostics & Tracking (100 in, 5 bad -> 95 accepted, 5 rejected)
5. Data Freshness & Age Categorization (LIVE, RECENT, STALE, UNAVAILABLE)
"""

from __future__ import annotations

import logging
from datetime import datetime, date, timedelta, timezone
from dataclasses import dataclass, field
from typing import Any

try:
    from database import IST
    from identity import resolve_crop, resolve_district, CropIdentity, DistrictIdentity
except ImportError:
    from backend.database import IST
    from backend.identity import resolve_crop, resolve_district, CropIdentity, DistrictIdentity

logger = logging.getLogger("farmlytics.pipeline")


@dataclass
class BatchProcessingResult:
    total_received: int
    valid_records: list[dict[str, Any]] = field(default_factory=list)
    rejected_count: int = 0
    duplicate_count: int = 0
    rejection_breakdown: dict[str, int] = field(default_factory=dict)
    earliest_date: str | None = None
    latest_date: str | None = None


def parse_date_robustly(date_val: Any) -> str | None:
    """Parses various date representations from external APIs into ISO YYYY-MM-DD."""
    if not date_val:
        return None
    s = str(date_val).strip()
    if not s:
        return None

    formats = [
        "%d/%m/%Y",
        "%Y-%m-%d",
        "%d-%m-%Y",
        "%d/%b/%Y",
        "%d-%b-%Y",
        "%Y/%m/%d",
        "%d.%m.%Y",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def convert_price_unit(price: float, from_unit: str, to_unit: str) -> float:
    """
    Explicitly converts prices between ₹/quintal and ₹/kg without heuristic guessing.
    1 quintal = 100 kg.
    """
    from_u = from_unit.strip().lower()
    to_u = to_unit.strip().lower()

    if ("quintal" in from_u or "qtl" in from_u) and ("kg" in to_u or "kilogram" in to_u):
        return round(price / 100.0, 2)
    elif ("kg" in from_u or "kilogram" in from_u) and ("quintal" in to_u or "qtl" in to_u):
        return round(price * 100.0, 2)
    return round(price, 2)


def validate_and_normalize_record(
    raw: dict[str, Any],
    source: str = "AGMARKNET / data.gov.in",
) -> tuple[dict[str, Any] | None, str | None]:
    """
    Validates a single external record against canonical rules.
    Returns:
        (normalized_record, None) if valid.
        (None, rejection_reason) if invalid.
    """
    if not isinstance(raw, dict):
        return None, "RECORD_NOT_A_DICT"

    # 1. Resolve Crop Identity
    raw_commodity = raw.get("commodity") or raw.get("crop") or raw.get("Commodity") or ""
    crop_ident = resolve_crop(raw_commodity)
    if not crop_ident:
        return None, f"UNMAPPED_CROP: '{raw_commodity}'"

    # 2. Validate and Parse Arrival Date
    raw_date = raw.get("arrival_date") or raw.get("date") or raw.get("Arrival_Date") or ""
    rep_date = parse_date_robustly(raw_date)
    if not rep_date:
        return None, f"INVALID_DATE: '{raw_date}'"

    # Sanity check on date: must not be in future, and not older than 10 years
    now_ist = datetime.now(IST).date()
    try:
        parsed_d = datetime.strptime(rep_date, "%Y-%m-%d").date()
        if parsed_d > now_ist:
            return None, f"FUTURE_DATE: '{rep_date}'"
        if parsed_d < now_ist - timedelta(days=3650):
            return None, f"OUTDATED_DATE: '{rep_date}'"
    except Exception:
        return None, f"MALFORMED_DATE: '{rep_date}'"

    # 3. Validate Numeric Prices & Documented Units (Never infer units from magnitude)
    raw_modal = raw.get("modal_price") or raw.get("Modal_Price") or raw.get("modal") or 0
    try:
        modal_p_orig = float(str(raw_modal).replace(",", "").strip())
    except (ValueError, TypeError):
        return None, f"NON_NUMERIC_MODAL_PRICE: '{raw_modal}'"

    if modal_p_orig <= 0:
        return None, f"ZERO_OR_NEGATIVE_MODAL_PRICE: {modal_p_orig}"

    raw_unit_str = str(raw.get("unit") or raw.get("Unit") or "₹/quintal").strip()
    raw_unit_lower = raw_unit_str.lower()
    is_per_kg = "kg" in raw_unit_lower or "kilogram" in raw_unit_lower

    # Apply strict documented unit conversion (never infer purely from price magnitude)
    if is_per_kg:
        modal_p = round(modal_p_orig * 100.0, 2)
    else:
        modal_p = modal_p_orig

    # Price bounds validation against agronomic thresholds for this crop
    if modal_p < crop_ident.min_reasonable_price or modal_p > crop_ident.max_reasonable_price:
        return None, f"PRICE_OUT_OF_BOUNDS: ₹{modal_p:.2f}/quintal not in [₹{crop_ident.min_reasonable_price:.0f}, ₹{crop_ident.max_reasonable_price:.0f}] for {crop_ident.canonical_name}"

    # Min and max prices: must follow the exact same unit scaling
    raw_min = raw.get("min_price") or raw.get("Min_Price") or (modal_p_orig * 0.95)
    raw_max = raw.get("max_price") or raw.get("Max_Price") or (modal_p_orig * 1.05)
    try:
        min_p_orig = float(str(raw_min).replace(",", "").strip())
        max_p_orig = float(str(raw_max).replace(",", "").strip())
        if is_per_kg:
            min_p = round(min_p_orig * 100.0, 2)
            max_p = round(max_p_orig * 100.0, 2)
        else:
            min_p = min_p_orig
            max_p = max_p_orig
    except (ValueError, TypeError):
        min_p = round(modal_p * 0.95, 2)
        max_p = round(modal_p * 1.05, 2)

    if min_p <= 0:
        min_p = round(modal_p * 0.95, 2)
    if max_p <= 0 or max_p < min_p:
        max_p = round(modal_p * 1.05, 2)

    # 4. Resolve District & Market
    raw_district = raw.get("district") or raw.get("District") or "Tamil Nadu"
    dist_ident = resolve_district(raw_district)
    district_name = dist_ident.canonical_name if dist_ident else str(raw_district).strip().title()

    raw_market = raw.get("market") or raw.get("Market") or f"{district_name} Mandi"
    market_name = str(raw_market).strip().title()

    raw_variety = raw.get("variety") or raw.get("Variety") or "Common"
    variety_name = str(raw_variety).strip().title()

    # 5. Arrival Quantity
    raw_arrival = raw.get("arrival_quantity") or raw.get("Arrival_Quantity") or 0
    try:
        arrival_q = float(str(raw_arrival).replace(",", "").strip())
    except (ValueError, TypeError):
        arrival_q = 0.0

    state_name = str(raw.get("state") or raw.get("State") or "Tamil Nadu").strip().title()
    now_iso = datetime.now(IST).isoformat()

    normalized = {
        "crop_id": crop_ident.crop_id,
        "commodity": crop_ident.canonical_name,
        "variety": variety_name,
        "state": state_name,
        "district": district_name,
        "market": market_name,
        "report_date": rep_date,
        "min_price": round(min_p, 2),
        "max_price": round(max_p, 2),
        "modal_price": round(modal_p, 2),
        "unit": "₹/quintal",
        "raw_price": round(modal_p_orig, 2),
        "raw_unit": raw_unit_str,
        "arrival_quantity": round(arrival_q, 2),
        "source": source,
        "provider_updated_at": f"{rep_date}T18:00:00+05:30",
        "fetched_at": now_iso,
        "created_at": now_iso,
    }

    return normalized, None


def process_batch(
    raw_records: list[dict[str, Any]],
    source: str = "AGMARKNET / data.gov.in",
) -> BatchProcessingResult:
    """
    Executes multi-stage validation, normalization, and deduplication over an entire batch.
    Rejects malformed records individually without failing the entire set.
    """
    result = BatchProcessingResult(total_received=len(raw_records))
    seen_keys: set[tuple[str, str, str, str, str]] = set()

    for raw in raw_records:
        norm_rec, error_reason = validate_and_normalize_record(raw, source=source)
        if norm_rec is None:
            result.rejected_count += 1
            cat = error_reason.split(":")[0] if error_reason else "UNKNOWN_ERROR"
            result.rejection_breakdown[cat] = result.rejection_breakdown.get(cat, 0) + 1
            logger.debug("[RECORD_REJECTED] Reason: %s | Raw: %s", error_reason, raw)
            continue

        # Composite deduplication key: (source, market, crop_id, report_date, variety)
        dedup_key = (
            norm_rec["source"].lower(),
            norm_rec["market"].lower(),
            norm_rec["crop_id"],
            norm_rec["report_date"],
            norm_rec["variety"].lower(),
        )

        if dedup_key in seen_keys:
            result.duplicate_count += 1
            continue

        seen_keys.add(dedup_key)
        result.valid_records.append(norm_rec)

        d_str = norm_rec["report_date"]
        if not result.earliest_date or d_str < result.earliest_date:
            result.earliest_date = d_str
        if not result.latest_date or d_str > result.latest_date:
            result.latest_date = d_str

    logger.info(
        "[PIPELINE_BATCH_COMPLETED] Received: %d, Valid: %d, Rejected: %d, Duplicates: %d",
        result.total_received,
        len(result.valid_records),
        result.rejected_count,
        result.duplicate_count,
    )
    return result


def classify_freshness(
    latest_source_date_str: str | None,
    last_sync_time_str: str | None,
) -> dict[str, Any]:
    """
    Accurately classifies data freshness based on source reporting date without conflating fetch time.
    Uses non-misleading labels:
    - LATEST_REPORT: 'Latest Available Report' (<= 1 day)
    - RECENT: 'Recently Reported' (<= 7 days)
    - OLDER: 'Older Data' (> 7 days)
    - UNAVAILABLE: 'Data Unavailable' (no records)
    """
    if not latest_source_date_str:
        return {
            "freshness": "UNAVAILABLE",
            "data_age_days": None,
            "source_record_date": None,
            "fetched_at": last_sync_time_str,
            "latest_source_date": None,
            "last_sync_time": last_sync_time_str,
            "badge_en": "Data Unavailable",
            "badge_ta": "தரவு கிடைக்கவில்லை",
            "is_stale": True,
        }

    try:
        obs_date = datetime.strptime(latest_source_date_str, "%Y-%m-%d").date()
        today = datetime.now(IST).date()
        age_days = (today - obs_date).days
    except Exception:
        age_days = 999

    if age_days <= 1:
        freshness = "LATEST_REPORT"
        badge_en = "Latest Available Report"
        badge_ta = "சமீபத்திய அறிக்கை"
        is_stale = False
    elif age_days <= 7:
        freshness = "RECENT"
        badge_en = f"Recently Reported ({age_days}d ago)" if age_days > 1 else "Recently Reported"
        badge_ta = f"சமீபத்தில் பதிவானது ({age_days} நாளுக்கு முன்)" if age_days > 1 else "சமீபத்தில் பதிவானது"
        is_stale = False
    else:
        freshness = "OLDER"
        badge_en = f"Older Data ({age_days}d ago)"
        badge_ta = f"முந்தைய தரவு ({age_days} நாட்கள் பழமையானது)"
        is_stale = True

    return {
        "freshness": freshness,
        "data_age_days": age_days,
        "source_record_date": latest_source_date_str,
        "fetched_at": last_sync_time_str,
        "latest_source_date": latest_source_date_str,
        "last_sync_time": last_sync_time_str,
        "badge_en": badge_en,
        "badge_ta": badge_ta,
        "is_stale": is_stale,
    }
