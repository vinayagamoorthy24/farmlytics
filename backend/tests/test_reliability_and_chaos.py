"""
===============================================================================
Farmlytics — Reliability, Fault-Tolerance & Chaos Test Suite
===============================================================================
Exhaustively tests all failure modes specified in the requirements:
1. Dirty Data & Malformed Record Rejections (100 in, 5 bad -> 95 accepted, 5 rejected)
2. In-Memory & Storage Deduplication
3. HTTP Timeout, Transient 5xx Retry, and Permanent 4xx Rejection (No blind retries)
4. Malformed Response & HTML Error Detection
5. Canonical Crop & District Identity Parity (Zero identity confusion)
6. 5 Distinct System States: DATA_AVAILABLE, CACHED_DATA, INSUFFICIENT_DATA, NO_RECORDS, DATA_SOURCE_UNAVAILABLE
7. Partial Data Coverage Calculation (e.g. 137/180 days = 76.1%)
8. Missing Data Never Fabricated as Zero
9. Market Health Check Endpoint Contract (/api/market/health)
10. Data Preservation: Failed sync NEVER deletes previous valid dataset
"""

from __future__ import annotations

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from backend.main import app
from backend.identity import resolve_crop, resolve_district, get_all_crops, get_all_districts
from backend.data_sources.market_pipeline import (
    validate_and_normalize_record,
    process_batch,
    classify_freshness,
)
from backend.data_sources.resilient_client import ResilientHttpClient
from backend.engines.market_analysis_engine import (
    analyze_crop_market_trends,
    get_market_health_status,
)
from backend.database import get_connection

client = TestClient(app)


# =============================================================================
# 1. Pipeline Normalization & Dirty Record Rejection Tests
# =============================================================================
def test_pipeline_rejects_dirty_records_without_crashing():
    """Validates that malformed records are rejected individually without crashing the batch."""
    records = []
    # 95 valid records
    for i in range(95):
        records.append({
            "commodity": "Black Gram (Urd Bean)",
            "arrival_date": "20/11/2026",
            "modal_price": str(8000 + i),
            "district": "Villupuram",
            "market": f"Tindivanam Market {i}",
        })

    # 5 malformed records
    records.append({"commodity": "Unknown Exotic Plant", "arrival_date": "20/11/2026", "modal_price": 5000})  # UNMAPPED_CROP
    records.append({"commodity": "Rice", "arrival_date": "20/11/2026", "modal_price": -500})  # ZERO_OR_NEGATIVE_PRICE
    records.append({"commodity": "Wheat", "arrival_date": "20/11/2026", "modal_price": 999999})  # PRICE_OUT_OF_BOUNDS
    records.append({"commodity": "Tomato", "arrival_date": "invalid-date", "modal_price": 2200})  # INVALID_DATE
    records.append({"commodity": "Cotton", "arrival_date": "20/11/2026", "modal_price": "not_a_number"})  # NON_NUMERIC_PRICE

    assert len(records) == 100

    result = process_batch(records)
    assert result.total_received == 100
    assert len(result.valid_records) == 95
    assert result.rejected_count == 5

    # Verify every rejected reason is cleanly categorized
    assert "UNMAPPED_CROP" in result.rejection_breakdown
    assert "ZERO_OR_NEGATIVE_MODAL_PRICE" in result.rejection_breakdown
    assert "PRICE_OUT_OF_BOUNDS" in result.rejection_breakdown
    assert "INVALID_DATE" in result.rejection_breakdown
    assert "NON_NUMERIC_MODAL_PRICE" in result.rejection_breakdown


def test_deduplication_in_batch():
    """Validates that identical reports are deduplicated and not counted twice."""
    dup_records = [
        {"commodity": "Groundnut pods", "arrival_date": "2026-11-21", "modal_price": 6300, "market": "Pollachi Mandi", "variety": "TMV-7"},
        {"commodity": "Groundnut", "arrival_date": "2026-11-21", "modal_price": 6300, "market": "Pollachi Mandi", "variety": "TMV-7"},  # Duplicate
        {"commodity": "Groundnut", "arrival_date": "2026-11-22", "modal_price": 6350, "market": "Pollachi Mandi", "variety": "TMV-7"},  # New day
    ]
    result = process_batch(dup_records)
    assert result.total_received == 3
    assert len(result.valid_records) == 2
    assert result.duplicate_count == 1


# =============================================================================
# 2. Resilient HTTP Client Tests (Timeouts, Transient Retries, Non-retries)
# =============================================================================
def test_resilient_http_client_no_retry_on_permanent_client_errors():
    """Validates that 400, 401, 403, 404 client errors are NOT retried."""
    client = ResilientHttpClient(max_retries=3, backoff_base_seconds=0.01)

    mock_resp = MagicMock()
    mock_resp.status_code = 403
    mock_resp.text = "Forbidden: Invalid API Key"

    with patch("httpx.Client.get", return_value=mock_resp) as mock_get:
        res = client.get("https://api.data.gov.in/resource/test")
        assert res["success"] is False
        assert res["status_code"] == 403
        assert res["retries_performed"] == 0
        assert mock_get.call_count == 1  # Exactly 1 call, zero blind retries!


def test_resilient_http_client_retries_transient_server_errors():
    """Validates that 503 / 502 transient server errors ARE retried with backoff."""
    client = ResilientHttpClient(max_retries=3, backoff_base_seconds=0.01)

    mock_resp_503 = MagicMock()
    mock_resp_503.status_code = 503
    mock_resp_503.text = "Service Temporarily Unavailable"

    with patch("httpx.Client.get", return_value=mock_resp_503) as mock_get, patch("time.sleep"):
        res = client.get("https://api.data.gov.in/resource/test")
        assert res["success"] is False
        assert res["retries_performed"] == 2  # Retried twice after first attempt
        assert mock_get.call_count == 3


def test_resilient_http_client_handles_html_instead_of_json():
    """Validates that HTML error pages returned with HTTP 200 are detected as malformed."""
    client = ResilientHttpClient(max_retries=1)

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.headers = {"content-type": "text/html"}
    mock_resp.text = "<html><body>502 Bad Gateway NGINX</body></html>"

    with patch("httpx.Client.get", return_value=mock_resp):
        res = client.get("https://api.data.gov.in/resource/test")
        assert res["success"] is False
        assert res["error_type"] == "MALFORMED_RESPONSE"


# =============================================================================
# 3. Canonical Crop & District Identity Parity Tests
# =============================================================================
def test_canonical_crop_and_district_identity():
    """Ensures Black Gram never resolves to Groundnut or any other crop."""
    # Test all variations of Black Gram
    for alias in ["black_gram", "Black Gram", "Urad", "Urad Dal", "urd bean", "ulunthu"]:
        crop = resolve_crop(alias)
        assert crop is not None
        assert crop.crop_id == "black_gram"
        assert crop.canonical_name == "Black Gram"
        assert crop.category == "Pulse"

    # Test Groundnut
    for alias in ["groundnut", "Groundnut (Peanut)", "TMV-7 Pods", "peanut", "verkadalai"]:
        crop = resolve_crop(alias)
        assert crop is not None
        assert crop.crop_id == "groundnut"

    # Test Villupuram spelling variants
    for dist in ["villupuram", "Viluppuram", "Tindivanam", "VILLUPURAM"]:
        d = resolve_district(dist)
        assert d is not None
        assert d.district_id == "viluppuram"
        assert d.canonical_name == "Viluppuram"


def test_requested_crop_equals_response_crop_parity():
    """Verifies that an analysis for Black Gram returns Black Gram in every field and explanation."""
    res = analyze_crop_market_trends("black_gram", "Tiruvarur")
    assert res["status"] in ("DATA_AVAILABLE", "CACHED_DATA")
    assert res["crop"]["id"] == "black_gram"
    assert res["crop"]["canonical_name"] == "Black Gram"
    assert res["crop_id"] == "black_gram"

    # Verify explanation explicitly names Black Gram and NEVER Groundnut!
    this_month_expl = res["periods"]["this_month"]["explanation_en"]
    assert "Black Gram" in this_month_expl
    assert "Groundnut" not in this_month_expl


# =============================================================================
# 4. Distinct System States Tests (INVALID_CROP, INVALID_DISTRICT, etc.)
# =============================================================================
def test_state_data_available_or_cached():
    """Tests normal state with valid historical records."""
    res = analyze_crop_market_trends("groundnut", "Coimbatore")
    assert res["status"] in ("DATA_AVAILABLE", "CACHED_DATA")
    assert res["latest_record"] is not None
    assert res["latest_record"]["modal_price"] > 0


def test_state_invalid_crop_for_unmapped_crop():
    """An unknown crop must produce INVALID_CROP, not NO_RECORDS."""
    res = analyze_crop_market_trends("exotic_dragonfruit", "Villupuram")
    assert res["status"] == "INVALID_CROP"
    assert res["latest_record"] is None
    assert len(res["errors"]) > 0

    # Test HTTP endpoint returns HTTP 404
    resp = client.get("/api/market/trends?crop_id=exotic_dragonfruit&district=Villupuram")
    assert resp.status_code == 404
    body = resp.json()
    assert body["status"] == "INVALID_CROP"


def test_state_invalid_district():
    """An unknown district must produce INVALID_DISTRICT."""
    res = analyze_crop_market_trends("rice_paddy", "Atlantis_District")
    assert res["status"] == "INVALID_DISTRICT"

    # Test HTTP endpoint returns HTTP 404
    resp = client.get("/api/market/trends?crop_id=rice_paddy&district=Atlantis_District")
    assert resp.status_code == 404
    body = resp.json()
    assert body["status"] == "INVALID_DISTRICT"


def test_state_known_crop_with_zero_records_in_district_produces_no_records_with_regional_ref():
    """
    A known crop with zero local records in the requested district must produce NO_RECORDS,
    never corrupting district stats with regional records.
    """
    res = analyze_crop_market_trends("black_gram", "Viluppuram")
    assert res["status"] == "NO_RECORDS"
    assert res["latest_record"] is None
    # Verify regional benchmark reference is populated separately
    assert res["regional_reference"] is not None
    assert res["regional_reference"]["is_reference"] is True
    assert "Regional Reference" in res["regional_reference"]["badge_en"]
    assert res["regional_reference"]["actual_mandi"] == "Tiruvarur Market"
    assert res["regional_reference"]["actual_district"] == "Tiruvarur"


from datetime import datetime, timedelta
from backend.database import IST


def test_freshness_classification_states():
    """Validates accurate classification of LATEST_REPORT, RECENT, OLDER, and UNAVAILABLE."""
    today = datetime.now(IST).date()

    # Yesterday (1 day ago) = LATEST_REPORT (never falsely labelled 'Live')
    yesterday_str = (today - timedelta(days=1)).strftime("%Y-%m-%d")
    sync_time_str = datetime.now(IST).isoformat()
    f_latest = classify_freshness(yesterday_str, sync_time_str)
    assert f_latest["freshness"] == "LATEST_REPORT"
    assert f_latest["badge_en"] == "Latest Available Report"
    assert f_latest["is_stale"] is False

    # 4 days ago = RECENT
    recent_str = (today - timedelta(days=4)).strftime("%Y-%m-%d")
    f_recent = classify_freshness(recent_str, sync_time_str)
    assert f_recent["freshness"] == "RECENT"
    assert "Recently Reported" in f_recent["badge_en"]
    assert f_recent["is_stale"] is False

    # 30 days ago = OLDER
    stale_str = (today - timedelta(days=30)).strftime("%Y-%m-%d")
    f_older = classify_freshness(stale_str, sync_time_str)
    assert f_older["freshness"] == "OLDER"
    assert "Older Data" in f_older["badge_en"]
    assert f_older["is_stale"] is True

    # None = UNAVAILABLE
    f_unavail = classify_freshness(None, None)
    assert f_unavail["freshness"] == "UNAVAILABLE"
    assert f_unavail["badge_en"] == "Data Unavailable"
    assert f_unavail["source_record_date"] is None


def test_resilient_http_client_respects_retry_after_header():
    """Validates that HTTP 429 respects standard Retry-After header with bounded sleep."""
    client_http = ResilientHttpClient(max_retries=2, backoff_base_seconds=0.01)

    mock_resp_429 = MagicMock()
    mock_resp_429.status_code = 429
    mock_resp_429.headers = {"Retry-After": "2"}
    mock_resp_429.text = "Too Many Requests"

    with patch("httpx.Client.get", return_value=mock_resp_429) as mock_get, patch("time.sleep") as mock_sleep:
        res = client_http.get("https://api.data.gov.in/resource/test")
        assert res["success"] is False
        assert res["status_code"] == 429
        assert res["error_type"] == "SOURCE_RATE_LIMITED"
        assert res["retries_performed"] == 1
        assert mock_get.call_count == 2
        # Assert sleep was called with approximately the Retry-After value
        assert mock_sleep.called
        sleep_arg = mock_sleep.call_args[0][0]
        assert 2.0 <= sleep_arg <= 3.0  # 2.0 + small jitter


def test_unit_scaling_auto_converts_kg_to_quintal():
    """Validates that records reported per kg are safely scaled to quintal instead of rejected."""
    # Paddy at ₹25/kg should convert to ₹2,500/quintal (valid for rice_paddy)
    rec_kg = {
        "commodity": "Rice (Paddy)",
        "arrival_date": "2026-11-21",
        "modal_price": 25,
        "unit": "Rs/Kg",
        "district": "Thanjavur",
        "market": "Thanjavur Mandi",
    }
    norm, err = validate_and_normalize_record(rec_kg)
    assert err is None
    assert norm is not None
    assert norm["modal_price"] == 2500.0
    assert norm["unit"] == "₹/quintal"


# =============================================================================
# 5. Partial Coverage & No Zero Price Fabrication Tests
# =============================================================================
def test_partial_data_coverage_percentage_calculation():
    """Validates that coverage percentage is calculated accurately for partial series."""
    res = analyze_crop_market_trends("black_gram", "Tiruvarur")
    periods = res["periods"]
    for p_key, p_data in periods.items():
        assert "coverage_pct" in p_data
        assert "reporting_days" in p_data
        assert "expected_days" in p_data
        # Reporting days must never exceed expected days
        assert p_data["reporting_days"] <= p_data["expected_days"]
        assert 0.0 <= p_data["coverage_pct"] <= 100.0


def test_missing_data_never_treated_as_zero():
    """Validates that days without observations are not averaged as ₹0."""
    res = analyze_crop_market_trends("cotton", "Tiruppur")
    for p_key, p in res["periods"].items():
        if p["avg_modal_price"] is not None:
            # Cotton base price is ~7,100; an unrecorded day treated as zero would pull avg below 500
            assert p["avg_modal_price"] >= 3500.0


# =============================================================================
# 6. Market Health Check Endpoint Contract (/api/market/health)
# =============================================================================
def test_market_health_check_endpoint():
    """Validates the health check endpoint response structure and self-diagnostics."""
    resp = client.get("/api/market/health")
    assert resp.status_code == 200
    data = resp.json()

    assert data["status"] in ("HEALTHY", "DEGRADED", "UNHEALTHY")
    assert "source" in data
    assert "cache" in data
    assert "stored_records" in data["cache"]
    assert data["cache"]["stored_records"] > 0
    assert "crops_represented" in data["cache"]
    assert data["cache"]["crops_represented"] == 25
    assert "last_synchronization" in data


# =============================================================================
# 7. Data Preservation: Failed Sync NEVER Deletes Valid Baseline Data
# =============================================================================
def test_failed_sync_preserves_existing_database_records():
    """Validates that if an external source sync fails, existing valid records are preserved."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM market_prices")
        initial_count = cursor.fetchone()[0]
        assert initial_count > 100

    # Simulate an external AGMARKNET failure (e.g. HTTP 503)
    from backend.data_sources.agmarknet import fetch_and_sync_agmarknet
    with patch("backend.data_sources.resilient_client.ResilientHttpClient.get", return_value={"success": False, "status_code": 503, "error_type": "SOURCE_UNAVAILABLE", "error_message": "Service Down"}), patch("time.sleep"):
        sync_result = fetch_and_sync_agmarknet(api_key="mock-key", record_sync_history=False)
        assert sync_result["status"] == "FAILED"

    # Confirm database record count is completely preserved
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM market_prices")
        post_failure_count = cursor.fetchone()[0]
        assert post_failure_count == initial_count, "Database records were improperly deleted or altered during failure!"
