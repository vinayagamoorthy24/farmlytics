"""
===============================================================================
Farmlytics — Robust Market Analysis & Price Trend Calculation Engine
===============================================================================
Computes historical price trends across 6 human-understandable time periods:
1. Latest Available Report
2. This Week (last 7 calendar days vs preceding 7 days)
3. This Month (month-to-date vs prior month)
4. Last 3 Months (previous 90 days vs prior 90 days)
5. Last 6 Months (previous 180 days vs prior 180 days)
6. Last 1 Year (previous 365 days vs prior 365 days)

Architectural Guarantees:
- Enforces Canonical Crop & District Identities (Zero identity mismatch)
- Rejects crop mismatch structurally (requested crop == response crop)
- Distinguishes 5 separate states:
  * DATA_SOURCE_UNAVAILABLE
  * NO_RECORDS
  * INSUFFICIENT_DATA
  * DATA_AVAILABLE
  * CACHED_DATA
- Handles partial data with coverage percentages (137/180 days = 76.1%)
- Never fabricates or interpolates missing prices (missing != 0)
- Generates dynamic, farmer-friendly bilingual explanations (English & Tamil)
"""

from __future__ import annotations

import sqlite3
import logging
from datetime import datetime, date, timedelta
from typing import Any

try:
    from database import get_connection, IST
    from identity import resolve_crop, resolve_district, CropIdentity, DistrictIdentity
    from data_sources.market_pipeline import classify_freshness
except ImportError:
    from backend.database import get_connection, IST
    from backend.identity import resolve_crop, resolve_district, CropIdentity, DistrictIdentity
    from backend.data_sources.market_pipeline import classify_freshness

logger = logging.getLogger("farmlytics.market_engine")

# Transparent threshold for price trend classification (> +3% = Rising, < -3% = Falling, else Stable)
TREND_THRESHOLD_PERCENT = 3.0

# Minimum reporting days required to declare a statistical trend
MIN_REPORTING_DAYS_FOR_TREND = {
    "this_week": 1,
    "this_month": 2,
    "last_3_months": 3,
    "last_6_months": 4,
    "last_1_year": 5,
}


def get_latest_price(
    crop_ident: CropIdentity,
    dist_ident: DistrictIdentity | None = None,
    market: str | None = None,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """
    Returns: (district_record or None, regional_reference_record or None)
    Guarantees strict separation between local mandi records and regional reference benchmarks.
    """
    with get_connection() as conn:
        cursor = conn.cursor()

        # 1. District-specific lookup
        if dist_ident:
            query = """
                SELECT * FROM market_prices
                WHERE crop_id = ? AND (
                    LOWER(district) = LOWER(?)
                    OR LOWER(district) = LOWER(?)
                )
            """
            params: list[Any] = [crop_ident.crop_id, dist_ident.district_id, dist_ident.canonical_name]
            if market:
                query += " AND LOWER(market) = LOWER(?)"
                params.append(market)

            query += " ORDER BY report_date DESC, id DESC LIMIT 1"
            cursor.execute(query, params)
            row = cursor.fetchone()
            if row:
                return dict(row), None

            # Local district has 0 records; look for regional reference record across Tamil Nadu
            cursor.execute(
                """
                SELECT * FROM market_prices
                WHERE crop_id = ?
                ORDER BY report_date DESC, id DESC LIMIT 1
                """,
                (crop_ident.crop_id,),
            )
            reg_row = cursor.fetchone()
            return None, (dict(reg_row) if reg_row else None)

        # 2. State-wide lookup (no specific district requested)
        cursor.execute(
            """
            SELECT * FROM market_prices
            WHERE crop_id = ?
            ORDER BY report_date DESC, id DESC LIMIT 1
            """,
            (crop_ident.crop_id,),
        )
        row = cursor.fetchone()
        return (dict(row) if row else None), None


def calculate_period_stats(
    conn: sqlite3.Connection,
    crop_ident: CropIdentity,
    dist_ident: DistrictIdentity | None,
    market: str | None,
    start_date: str,
    end_date: str,
    expected_days: int,
) -> dict[str, Any]:
    """
    Computes average modal price, min/max, reporting count, and coverage for a date range.
    Missing records are NEVER treated as zero.
    STRICT ISOLATION: Never executes cross-district or state fallback inside district statistics.
    """
    cursor = conn.cursor()
    query = """
        SELECT
            AVG(modal_price) as avg_modal,
            MIN(modal_price) as min_price,
            MAX(modal_price) as max_price,
            COUNT(DISTINCT report_date) as reporting_days,
            COUNT(*) as total_observations
        FROM market_prices
        WHERE crop_id = ? AND report_date BETWEEN ? AND ?
    """
    params: list[Any] = [crop_ident.crop_id, start_date, end_date]

    if dist_ident:
        query += " AND (LOWER(district) = LOWER(?) OR LOWER(district) = LOWER(?))"
        params.extend([dist_ident.district_id, dist_ident.canonical_name])
    if market:
        query += " AND LOWER(market) = LOWER(?)"
        params.append(market)

    cursor.execute(query, params)
    row = cursor.fetchone()

    avg_modal = row["avg_modal"] if row else None
    reporting_days = int(row["reporting_days"]) if (row and row["reporting_days"]) else 0
    total_obs = int(row["total_observations"]) if (row and row["total_observations"]) else 0

    coverage_pct = round((reporting_days / max(1, expected_days)) * 100.0, 1)

    if avg_modal is not None and reporting_days > 0:
        return {
            "avg_modal_price": round(float(avg_modal), 2),
            "min_recorded_price": round(float(row["min_price"]), 2),
            "max_recorded_price": round(float(row["max_price"]), 2),
            "reporting_days": reporting_days,
            "total_observations": total_obs,
            "expected_days": expected_days,
            "coverage_pct": coverage_pct,
            "has_data": True,
        }

    return {
        "avg_modal_price": None,
        "min_recorded_price": None,
        "max_recorded_price": None,
        "reporting_days": 0,
        "total_observations": 0,
        "expected_days": expected_days,
        "coverage_pct": 0.0,
        "has_data": False,
    }


def classify_trend(
    pct_change: float | None,
    reporting_days: int,
    prior_reporting_days: int,
    min_required_days: int = 1,
) -> dict[str, str]:
    """Classifies trend into Rising, Relatively Stable, Falling, or Insufficient Data."""
    if (
        pct_change is None
        or reporting_days < min_required_days
        or prior_reporting_days < min_required_days
    ):
        return {
            "code": "insufficient_data",
            "en": "Insufficient Data",
            "ta": "போதிய தரவு இல்லை",
        }
    if pct_change > TREND_THRESHOLD_PERCENT:
        return {
            "code": "rising",
            "en": "Rising",
            "ta": "விலை உயர்கிறது",
        }
    elif pct_change < -TREND_THRESHOLD_PERCENT:
        return {
            "code": "falling",
            "en": "Falling",
            "ta": "விலை குறைகிறது",
        }
    else:
        return {
            "code": "stable",
            "en": "Relatively Stable",
            "ta": "நிலையானது",
        }


def format_farmer_explanation(
    crop_ident: CropIdentity,
    period_label_en: str,
    period_label_ta: str,
    dates_en: str,
    dates_ta: str,
    trend: dict[str, str],
    pct_change: float | None,
    current_avg: float | None,
    prior_avg: float | None,
    reporting_days: int,
    expected_days: int,
    coverage_pct: float,
) -> dict[str, str]:
    """Generates an explainable, farmer-friendly explanation bound to the canonical crop identity."""
    disclaimer_en = " This describes historical market movement and does not guarantee future prices."
    disclaimer_ta = " இது கடந்த கால சந்தை நகர்வுகளை மட்டுமே விவரிக்கிறது, எதிர்கால விலைகளுக்கு எந்த உத்தரவாதமும் இல்லை."

    crop_en = crop_ident.display_name
    crop_ta = crop_ident.tamil_name

    if trend["code"] == "insufficient_data" or current_avg is None:
        coverage_detail_en = f" (Available: {reporting_days} of {expected_days} days, {coverage_pct}% coverage)"
        coverage_detail_ta = f" (கிடைத்த நாட்கள்: {reporting_days}/{expected_days}, {coverage_pct}%)"

        text_en = f"Insufficient market reporting records were available for {crop_en} during {period_label_en} ({dates_en}){coverage_detail_en} to calculate a reliable price trend.{disclaimer_en}"
        text_ta = f"{crop_ta} பயிருக்கான {period_label_ta} ({dates_ta}){coverage_detail_ta} சந்தை விலை தகவல்கள் குறைவாக உள்ளதால் உறுதியான விலை மாற்றத்தை கணக்கிட இயலவில்லை.{disclaimer_ta}"
        return {"en": text_en, "ta": text_ta}

    sign = "+" if (pct_change or 0) > 0 else ""
    pct_str = f"{sign}{pct_change:.1f}%" if pct_change is not None else "0%"

    if trend["code"] == "rising":
        action_en = f"increased by {pct_str} (from ₹{prior_avg:,.0f} to ₹{current_avg:,.0f}/quintal)"
        action_ta = f"{pct_str} உயர்ந்துள்ளது (₹{prior_avg:,.0f} இலிருந்து ₹{current_avg:,.0f}/குவிண்டால்)"
    elif trend["code"] == "falling":
        action_en = f"declined by {pct_str} (from ₹{prior_avg:,.0f} to ₹{current_avg:,.0f}/quintal)"
        action_ta = f"{pct_str} குறைந்துள்ளது (₹{prior_avg:,.0f} இலிருந்து ₹{current_avg:,.0f}/குவிண்டால்)"
    else:
        action_en = f"remained relatively stable ({pct_str}, averaging ₹{current_avg:,.0f}/quintal)"
        action_ta = f"பெரிய மாற்றமின்றி நிலையாக உள்ளது ({pct_str}, சராசரி ₹{current_avg:,.0f}/குவிண்டால்)"

    text_en = f"{crop_en} wholesale prices {action_en} during {period_label_en} ({dates_en}) across {reporting_days} reporting days compared with the preceding equivalent period.{disclaimer_en}"
    text_ta = f"{crop_ta} மொத்த விலை {period_label_ta} ({dates_ta}) காலத்தில் {reporting_days} பதிவு நாட்களில் முந்தைய காலகட்டத்துடன் ஒப்பிடுகையில் {action_ta}.{disclaimer_ta}"

    return {"en": text_en, "ta": text_ta}


def analyze_crop_market_trends(
    crop_id: str,
    district: str | None = None,
    market: str | None = None,
) -> dict[str, Any]:
    """
    Computes full market analysis for all 6 understandable periods.
    Guarantees:
    - Requested crop == response crop with 0% chance of identity confusion.
    - District statistics are 100% isolated (no cross-district leakage).
    - Regional reference benchmarks are explicitly segregated and labeled.
    - Accurate statuses: INVALID_CROP, INVALID_DISTRICT, DATA_SOURCE_UNAVAILABLE,
      NO_RECORDS, INSUFFICIENT_DATA, DATA_AVAILABLE, CACHED_DATA.
    """
    warnings: list[str] = []
    errors: list[str] = []

    # 1. Canonical Crop Identity Resolution
    crop_ident = resolve_crop(crop_id)
    if not crop_ident:
        logger.warning("[INVALID_CROP] Could not resolve crop identifier: %s", crop_id)
        return {
            "status": "INVALID_CROP",
            "error_code": "INVALID_CROP",
            "error_message": f"Crop '{crop_id}' is not in the recognized 25-crop portfolio.",
            "crop": {"id": crop_id, "canonical_name": crop_id, "name": crop_id.title(), "tamil_name": crop_id},
            "district": {"id": district or "tamil_nadu", "canonical_name": district or "Tamil Nadu", "name": district or "Tamil Nadu"},
            "source": {"name": "AGMARKNET / data.gov.in", "status": "unmapped_crop"},
            "latest_record": None,
            "regional_reference": None,
            "overall_trend": {"code": "insufficient_data", "en": "Insufficient Data", "ta": "போதிய தரவு இல்லை"},
            "periods": {},
            "metadata": {"records": 0, "reporting_days": 0, "error": f"Crop '{crop_id}' is not in portfolio."},
            "warnings": [f"Unrecognized crop identifier '{crop_id}'"],
            "errors": [f"Unrecognized crop '{crop_id}'"],
        }

    # 2. Canonical District Identity Resolution
    dist_ident = None
    if district and str(district).strip().lower() not in ("tamil_nadu", "tamil nadu", "all", "state", "none", ""):
        dist_ident = resolve_district(district)
        if not dist_ident:
            logger.warning("[INVALID_DISTRICT] Could not resolve district identifier: %s", district)
            return {
                "status": "INVALID_DISTRICT",
                "error_code": "INVALID_DISTRICT",
                "error_message": f"District '{district}' is not recognized in Tamil Nadu.",
                "crop": {
                    "id": crop_ident.crop_id,
                    "canonical_name": crop_ident.canonical_name,
                    "name": crop_ident.display_name,
                    "tamil_name": crop_ident.tamil_name,
                    "category": crop_ident.category,
                },
                "district": {"id": district, "canonical_name": district, "name": district},
                "source": {"name": "AGMARKNET / data.gov.in", "status": "unmapped_district"},
                "latest_record": None,
                "regional_reference": None,
                "overall_trend": {"code": "insufficient_data", "en": "Insufficient Data", "ta": "போதிய தரவு இல்லை"},
                "periods": {},
                "metadata": {"records": 0, "reporting_days": 0, "error": f"District '{district}' is not recognized."},
                "warnings": [f"Unrecognized district identifier '{district}'"],
                "errors": [f"Unrecognized district '{district}'"],
            }

    # 3. Latest Price & Regional Fallback Lookup
    latest_district_rec, regional_ref_rec = get_latest_price(crop_ident, dist_ident, market)
    regional_reference: dict[str, Any] | None = None

    if dist_ident and latest_district_rec is None and regional_ref_rec is not None:
        warnings.append(
            f"No direct mandi transactions recorded in {dist_ident.canonical_name}; "
            f"showing regional benchmark from {regional_ref_rec['market']} Mandi, {regional_ref_rec['district']}."
        )
        regional_reference = {
            "is_reference": True,
            "badge_en": "Regional Reference — Not Local Mandi",
            "badge_ta": "மண்டல குறிப்பு — உள்ளூர் சந்தை அல்ல",
            "actual_mandi": regional_ref_rec["market"],
            "actual_district": regional_ref_rec["district"],
            "modal_price": regional_ref_rec["modal_price"],
            "min_price": regional_ref_rec["min_price"],
            "max_price": regional_ref_rec["max_price"],
            "unit": regional_ref_rec.get("unit", "₹/quintal"),
            "report_date": regional_ref_rec["report_date"],
            "source": regional_ref_rec.get("source", "AGMARKNET / data.gov.in"),
            "explanation_en": (
                f"No arrivals reported in {dist_ident.canonical_name} this period; "
                f"showing regional benchmark from {regional_ref_rec['market']} Mandi, {regional_ref_rec['district']}."
            ),
            "explanation_ta": (
                f"{dist_ident.tamil_name} மாவட்டத்தில் இந்த காலகட்டத்தில் நேரடி வரத்து பதிவாகவில்லை; "
                f"{regional_ref_rec['market']} சந்தை ({regional_ref_rec['district']}) மண்டல குறிப்பு விலை காட்டப்படுகிறது."
            ),
        }

    now_ist = datetime.now(IST)
    today = now_ist.date()

    with get_connection() as conn:
        cursor = conn.cursor()

        # Check total database records for this crop
        cursor.execute("SELECT COUNT(*) FROM market_prices WHERE crop_id = ?", (crop_ident.crop_id,))
        crop_total_db_records = cursor.fetchone()[0] or 0

        # Check last sync status for upstream outage detection
        cursor.execute("SELECT status FROM sync_history ORDER BY id DESC LIMIT 1")
        last_sync_row = cursor.fetchone()
        last_sync_status = last_sync_row[0] if last_sync_row else "INITIALIZED"

        # Determine database freshness for this crop
        cursor.execute("SELECT MAX(report_date), MAX(fetched_at) FROM market_prices WHERE crop_id = ?", (crop_ident.crop_id,))
        row_fresh = cursor.fetchone()
        latest_source_date = row_fresh[0] if row_fresh else None
        last_fetched_at = row_fresh[1] if row_fresh else None

        freshness_info = classify_freshness(latest_source_date, last_fetched_at)

        # 4. Define the 6 explicit understandable periods
        tw_start = today - timedelta(days=6)
        tw_end = today
        tw_prior_start = today - timedelta(days=13)
        tw_prior_end = today - timedelta(days=7)

        tm_start = today.replace(day=1)
        tm_end = today
        prior_month_end = tm_start - timedelta(days=1)
        prior_month_start = prior_month_end.replace(day=1)

        l3m_start = today - timedelta(days=90)
        l3m_end = today
        l3m_prior_start = today - timedelta(days=180)
        l3m_prior_end = today - timedelta(days=91)

        l6m_start = today - timedelta(days=180)
        l6m_end = today
        l6m_prior_start = today - timedelta(days=360)
        l6m_prior_end = today - timedelta(days=181)

        l1y_start = today - timedelta(days=365)
        l1y_end = today
        l1y_prior_start = today - timedelta(days=730)
        l1y_prior_end = today - timedelta(days=366)

        period_definitions = [
            {
                "key": "this_week",
                "label_en": "This Week",
                "label_ta": "இந்த வாரம்",
                "start": tw_start,
                "end": tw_end,
                "prior_start": tw_prior_start,
                "prior_end": tw_prior_end,
                "expected_days": 7,
            },
            {
                "key": "this_month",
                "label_en": "This Month",
                "label_ta": "இந்த மாதம்",
                "start": tm_start,
                "end": tm_end,
                "prior_start": prior_month_start,
                "prior_end": prior_month_end,
                "expected_days": max(1, (tm_end - tm_start).days + 1),
            },
            {
                "key": "last_3_months",
                "label_en": "Last 3 Months",
                "label_ta": "கடந்த 3 மாதங்கள்",
                "start": l3m_start,
                "end": l3m_end,
                "prior_start": l3m_prior_start,
                "prior_end": l3m_prior_end,
                "expected_days": 90,
            },
            {
                "key": "last_6_months",
                "label_en": "Last 6 Months",
                "label_ta": "கடந்த 6 மாதங்கள்",
                "start": l6m_start,
                "end": l6m_end,
                "prior_start": l6m_prior_start,
                "prior_end": l6m_prior_end,
                "expected_days": 180,
            },
            {
                "key": "last_1_year",
                "label_en": "Last 1 Year",
                "label_ta": "கடந்த 1 வருடம்",
                "start": l1y_start,
                "end": l1y_end,
                "prior_start": l1y_prior_start,
                "prior_end": l1y_prior_end,
                "expected_days": 365,
            },
        ]

        periods_result = {}
        total_valid_days = 0

        for p in period_definitions:
            min_req = MIN_REPORTING_DAYS_FOR_TREND.get(p["key"], 2)
            curr_stats = calculate_period_stats(
                conn, crop_ident, dist_ident, market, p["start"].isoformat(), p["end"].isoformat(), p["expected_days"]
            )
            prior_stats = calculate_period_stats(
                conn, crop_ident, dist_ident, market, p["prior_start"].isoformat(), p["prior_end"].isoformat(), p["expected_days"]
            )

            pct_change = None
            price_change = None
            if curr_stats["avg_modal_price"] is not None and prior_stats["avg_modal_price"] is not None:
                price_change = round(curr_stats["avg_modal_price"] - prior_stats["avg_modal_price"], 2)
                if prior_stats["avg_modal_price"] > 0:
                    pct_change = round((price_change / prior_stats["avg_modal_price"]) * 100.0, 2)

            trend = classify_trend(pct_change, curr_stats["reporting_days"], prior_stats["reporting_days"], min_req)

            dates_en = f"{p['start'].strftime('%d %b %Y')} – {p['end'].strftime('%d %b %Y')}"
            dates_ta = f"{p['start'].strftime('%d-%m-%Y')} முதல் {p['end'].strftime('%d-%m-%Y')} வரை"

            explanation = format_farmer_explanation(
                crop_ident=crop_ident,
                period_label_en=p["label_en"],
                period_label_ta=p["label_ta"],
                dates_en=dates_en,
                dates_ta=dates_ta,
                trend=trend,
                pct_change=pct_change,
                current_avg=curr_stats["avg_modal_price"],
                prior_avg=prior_stats["avg_modal_price"],
                reporting_days=curr_stats["reporting_days"],
                expected_days=p["expected_days"],
                coverage_pct=curr_stats["coverage_pct"],
            )

            # Determine period status
            if not curr_stats["has_data"]:
                p_status = "NO_RECORDS"
            elif curr_stats["reporting_days"] < min_req:
                p_status = "INSUFFICIENT_DATA"
            elif freshness_info["is_stale"]:
                p_status = "CACHED_DATA"
            else:
                p_status = "DATA_AVAILABLE"

            total_valid_days += curr_stats["reporting_days"]

            periods_result[p["key"]] = {
                "period_key": p["key"],
                "status": p_status,
                "label_en": p["label_en"],
                "label_ta": p["label_ta"],
                "start_date": p["start"].isoformat(),
                "end_date": p["end"].isoformat(),
                "prior_start_date": p["prior_start"].isoformat(),
                "prior_end_date": p["prior_end"].isoformat(),
                "dates_display_en": dates_en,
                "dates_display_ta": dates_ta,
                "avg_modal_price": curr_stats["avg_modal_price"],
                "min_recorded_price": curr_stats["min_recorded_price"],
                "max_recorded_price": curr_stats["max_recorded_price"],
                "prior_avg_modal_price": prior_stats["avg_modal_price"],
                "price_change": price_change,
                "percentage_change": pct_change,
                "reporting_days": curr_stats["reporting_days"],
                "expected_days": p["expected_days"],
                "coverage_pct": curr_stats["coverage_pct"],
                "prior_reporting_days": prior_stats["reporting_days"],
                "trend_code": trend["code"],
                "trend_en": trend["en"],
                "trend_ta": trend["ta"],
                "explanation_en": explanation["en"],
                "explanation_ta": explanation["ta"],
            }

        # 5. Resolve Overall State
        month_period = periods_result.get("this_month", {})
        overall_trend_code = month_period.get("trend_code", "stable")
        overall_trend_en = month_period.get("trend_en", "Relatively Stable")
        overall_trend_ta = month_period.get("trend_ta", "நிலையானது")

        if crop_total_db_records == 0 and last_sync_status in ("FAILED", "ERROR"):
            overall_status = "DATA_SOURCE_UNAVAILABLE"
        elif latest_district_rec is None:
            overall_status = "NO_RECORDS"
        elif freshness_info["is_stale"]:
            overall_status = "CACHED_DATA"
        elif total_valid_days < 2:
            overall_status = "INSUFFICIENT_DATA"
        else:
            overall_status = "DATA_AVAILABLE"

        # Determine exact data provenance: LIVE_UPSTREAM, STORED_BASELINE, or CACHED_DATA
        target_rec = latest_district_rec or (regional_reference.get("latest_record") if isinstance(regional_reference, dict) else None)
        if target_rec:
            rec_source = str(target_rec.get("source", ""))
            rec_fetched = target_rec.get("fetched_at")
            if "Baseline" in rec_source or "Seed" in rec_source:
                provenance = "STORED_BASELINE"
                provenance_en = "Stored Baseline Reference"
                provenance_ta = "சேமிக்கப்பட்ட அடிப்படை குறிப்பு"
            else:
                try:
                    fetch_dt = datetime.fromisoformat(rec_fetched) if rec_fetched else None
                    is_recent_fetch = bool(fetch_dt and (datetime.now(IST) - fetch_dt).total_seconds() < 86400)
                except Exception:
                    is_recent_fetch = False

                rec_date_str = target_rec.get("report_date")
                try:
                    rec_date = datetime.strptime(rec_date_str, "%Y-%m-%d").date() if rec_date_str else None
                    is_recent_date = bool(rec_date and (today - rec_date).days <= 3)
                except Exception:
                    is_recent_date = False

                if is_recent_fetch and is_recent_date:
                    provenance = "LIVE_UPSTREAM"
                    provenance_en = "Live Upstream Record"
                    provenance_ta = "நேரடி அக்மார்க்நெட் பதிவு"
                else:
                    provenance = "CACHED_DATA"
                    provenance_en = "Previously Cached Record"
                    provenance_ta = "முந்தைய காப்பக பதிவு"
        else:
            provenance = "STORED_BASELINE"
            provenance_en = "Stored Baseline Reference"
            provenance_ta = "சேமிக்கப்பட்ட அடிப்படை குறிப்பு"

        resolved_district_name = dist_ident.canonical_name if dist_ident else ("Tamil Nadu")
        resolved_market_name = market or (latest_district_rec.get("market") if latest_district_rec else ("All Mandis"))

        return {
            "status": overall_status,
            "crop": {
                "id": crop_ident.crop_id,
                "canonical_name": crop_ident.canonical_name,
                "name": crop_ident.display_name,
                "tamil_name": crop_ident.tamil_name,
                "category": crop_ident.category,
            },
            "district": {
                "id": dist_ident.district_id if dist_ident else "tamil_nadu",
                "canonical_name": resolved_district_name,
                "name": resolved_district_name,
                "tamil_name": dist_ident.tamil_name if dist_ident else "தமிழ்நாடு",
                "zone": dist_ident.agro_climatic_zone if dist_ident else "State-wide",
                "is_state_level": (dist_ident is None),
            },
            "source": {
                "name": "AGMARKNET / data.gov.in",
                "status": "available" if overall_status != "DATA_SOURCE_UNAVAILABLE" else "unavailable",
                "provenance": provenance,
                "provenance_en": provenance_en,
                "provenance_ta": provenance_ta,
                "freshness": freshness_info["freshness"],
                "data_age_days": freshness_info["data_age_days"],
                "source_record_date": freshness_info["source_record_date"],
                "fetched_at": freshness_info["fetched_at"],
                "last_sync_time": freshness_info["last_sync_time"],
                "latest_source_date": freshness_info["latest_source_date"],
                "badge_en": freshness_info["badge_en"],
                "badge_ta": freshness_info["badge_ta"],
                "is_stale": freshness_info["is_stale"],
            },
            # Top-level backward compatibility fields
            "crop_id": crop_ident.crop_id,
            "crop_name": crop_ident.display_name,
            "district_name": resolved_district_name,
            "market_name": resolved_market_name,
            "latest_record": latest_district_rec,
            "regional_reference": regional_reference,
            "overall_trend": {
                "code": overall_trend_code,
                "en": overall_trend_en,
                "ta": overall_trend_ta,
            },
            "periods": periods_result,
            "metadata": {
                "records": total_valid_days,
                "reporting_days": total_valid_days,
                "source_record_date": freshness_info["source_record_date"],
                "fetched_at": freshness_info["fetched_at"],
                "latest_source_date": freshness_info["latest_source_date"],
                "data_age_days": freshness_info["data_age_days"],
                "requested_crop_id": crop_id,
                "resolved_crop_id": crop_ident.crop_id,
                "requested_district": district,
                "resolved_district": resolved_district_name,
            },
            "warnings": warnings,
            "errors": errors,
        }


def get_historical_price_series(
    crop_id: str,
    district: str | None = None,
    period: str = "1m",
) -> list[dict[str, Any]]:
    """
    Returns time-series points (date, modal_price, min_price, max_price, market, district)
    for interactive frontend price trend charts.
    """
    crop_ident = resolve_crop(crop_id)
    if not crop_ident:
        return []

    dist_ident = resolve_district(district) if district else None

    days_map = {"7d": 7, "1m": 30, "3m": 90, "6m": 180, "1y": 365}
    days = days_map.get(period, 30)

    now_ist = datetime.now(IST).date()
    cutoff_date = (now_ist - timedelta(days=days)).isoformat()

    with get_connection() as conn:
        cursor = conn.cursor()

        if dist_ident:
            query = """
                SELECT report_date, modal_price, min_price, max_price, market, district
                FROM market_prices
                WHERE crop_id = ? AND report_date >= ?
                  AND (LOWER(district) = LOWER(?) OR LOWER(district) = LOWER(?))
                ORDER BY report_date ASC
            """
            cursor.execute(query, (crop_ident.crop_id, cutoff_date, dist_ident.district_id, dist_ident.canonical_name))
            rows = cursor.fetchall()
            return [
                {
                    "date": r["report_date"],
                    "modal_price": r["modal_price"],
                    "min_price": r["min_price"],
                    "max_price": r["max_price"],
                    "market": r["market"],
                    "district": r["district"],
                }
                for r in rows
            ]

        # State-level query (when no specific district requested)
        query = """
            SELECT report_date, modal_price, min_price, max_price, market, district
            FROM market_prices
            WHERE crop_id = ? AND report_date >= ?
            ORDER BY report_date ASC
        """
        cursor.execute(query, (crop_ident.crop_id, cutoff_date))
        rows = cursor.fetchall()

        return [
            {
                "date": r["report_date"],
                "modal_price": r["modal_price"],
                "min_price": r["min_price"],
                "max_price": r["max_price"],
                "market": r["market"],
                "district": r["district"],
            }
            for r in rows
        ]


def get_market_health_status() -> dict[str, Any]:
    """
    Checks the comprehensive health of the market analysis subsystem:
    - Database storage connectivity and integrity
    - Record count and coverage across 25 crops & 38 districts
    - Latest observation date and data freshness
    - Remote AGMARKNET source connection status
    - Synchronization telemetry with distinct last_attempt vs last_successful_sync
    """
    import os
    now_ist = datetime.now(IST)
    api_key_configured = bool(os.getenv("DATA_GOV_IN_API_KEY"))

    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 
                    COUNT(*), 
                    COUNT(DISTINCT crop_id), 
                    COUNT(DISTINCT district), 
                    MIN(report_date), 
                    MAX(report_date), 
                    MAX(fetched_at) 
                FROM market_prices
            """)
            row = cursor.fetchone()
            total_records = row[0] or 0
            unique_crops = row[1] or 0
            unique_districts = row[2] or 0
            earliest_date = row[3]
            latest_date = row[4]
            last_fetched = row[5]

            # Dedicated AGMARKNET sync attempt (strictly isolated from climate/weather)
            cursor.execute("""
                SELECT * FROM sync_history 
                WHERE source = 'AGMARKNET'
                ORDER BY id DESC LIMIT 1
            """)
            last_attempt_row = cursor.fetchone()
            if not last_attempt_row:
                # Fallback to any general sync if no dedicated AGMARKNET row exists
                cursor.execute("SELECT * FROM sync_history ORDER BY id DESC LIMIT 1")
                last_attempt_row = cursor.fetchone()
            last_attempt = dict(last_attempt_row) if last_attempt_row else None

            # Most recent SUCCESSFUL AGMARKNET sync (strictly isolated from climate/weather)
            cursor.execute("""
                SELECT * FROM sync_history 
                WHERE source = 'AGMARKNET' AND status IN ('SUCCESS', 'PARTIAL_SUCCESS')
                ORDER BY id DESC LIMIT 1
            """)
            last_success_row = cursor.fetchone()
            last_success = dict(last_success_row) if last_success_row else None

            freshness = classify_freshness(latest_date, last_fetched)

            # Health classification
            if total_records == 0:
                health_status = "UNHEALTHY"
                health_msg = "Database contains 0 market price records."
            elif api_key_configured and last_success and last_success.get("status") in ("SUCCESS", "PARTIAL_SUCCESS"):
                health_status = "HEALTHY"
                health_msg = "Market intelligence system is operating normally with live data updates."
            elif total_records > 100:
                health_status = "DEGRADED"
                health_msg = "Serving verified local historical cache baseline. Upstream live sync requires DATA_GOV_IN_API_KEY or has temporary network delay."
            else:
                health_status = "DEGRADED"
                health_msg = "Minimal cache records available."

            return {
                "status": health_status,
                "message": health_msg,
                "timestamp": now_ist.isoformat(),
                "source": {
                    "name": "AGMARKNET / data.gov.in",
                    "resource_id": "9ef84268-d588-465a-a308-a864a43d0070",
                    "api_key_configured": api_key_configured,
                    "connection": "Configured & Monitored" if api_key_configured else "Unset (Preserving Local Baseline)",
                },
                "cache": {
                    "status": "Healthy" if total_records > 100 else ("Degraded" if total_records > 0 else "Empty"),
                    "stored_records": total_records,
                    "crops_represented": unique_crops,
                    "districts_represented": unique_districts,
                    "earliest_reported_date": earliest_date,
                    "latest_reported_date": latest_date,
                    "source_record_date": freshness["source_record_date"],
                    "fetched_at": freshness["fetched_at"],
                    "freshness": freshness["freshness"],
                    "data_age_days": freshness["data_age_days"],
                    "badge_en": freshness["badge_en"],
                    "badge_ta": freshness["badge_ta"],
                },
                "synchronization": {
                    "last_attempt": {
                        "time": last_attempt.get("end_time") or last_attempt.get("start_time") if last_attempt else None,
                        "status": last_attempt.get("status") if last_attempt else "INITIALIZED",
                        "message": last_attempt.get("message") if last_attempt else "No attempts recorded",
                        "records_fetched": last_attempt.get("records_fetched", 0) if last_attempt else 0,
                        "records_inserted": last_attempt.get("records_inserted", 0) if last_attempt else 0,
                    },
                    "last_successful_sync": {
                        "time": last_success.get("end_time") or last_success.get("start_time") if last_success else None,
                        "status": "SUCCESS" if last_success else "NONE",
                        "records_inserted": last_success.get("records_inserted", 0) if last_success else 0,
                    },
                },
                "last_synchronization": {
                    "time": last_attempt.get("end_time") or last_attempt.get("start_time") if last_attempt else None,
                    "status": last_attempt.get("status") if last_attempt else "INITIALIZED",
                    "records_fetched": last_attempt.get("records_fetched", 0) if last_attempt else 0,
                    "records_inserted": last_attempt.get("records_inserted", 0) if last_attempt else 0,
                },
            }
    except Exception as exc:
        logger.exception("[HEALTH_CHECK_FAILED] Database or engine error: %s", exc)
        return {
            "status": "UNHEALTHY",
            "message": f"Market database health check failed: {exc}",
            "timestamp": now_ist.isoformat(),
            "source": {"name": "AGMARKNET", "connection": "Unavailable"},
            "cache": {"status": "Error", "stored_records": 0},
        }

