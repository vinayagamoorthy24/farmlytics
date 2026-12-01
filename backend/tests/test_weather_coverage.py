"""
===============================================================================
Farmlytics — Weather Coverage & Meteorological Resolution Test Suite
===============================================================================
Tests all requirements from the Weather Coverage specification:
1. Master Tamil Nadu district count == 38.
2. Every district has authoritative representative coordinates (38/38).
3. Every district resolves valid weather (0 missing across 38 districts).
4. Truthful source assignment: IMD for 11 station districts, NASA_POWER for 27 others.
5. Forecast correctness: forecast_available is False for non-IMD districts (zero fabricated forecasts).
6. Backward compatibility: original 11 IMD districts continue working.
7. Explicit testing of newly unlocked districts:
   Ariyalur, Chengalpattu, Chennai, Kallakurichi, Mayiladuthurai,
   Ranipet, Tenkasi, Tirupathur, Tiruppur, Virudhunagar.
8. Diagnostics endpoint /api/weather/coverage returns 38/38 coverage with 0 missing.
"""

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.identity import get_all_districts, DISTRICT_REGISTRY
from backend.engines.weather_engine import (
    DISTRICT_COORDINATES,
    IMD_AWS_STATIONS,
    resolve_district_weather,
    get_weather_coverage_diagnostics,
)
from backend.database import init_db

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    init_db()


def test_district_count():
    """Test 1 — Master district count == 38."""
    all_dists = get_all_districts()
    assert len(all_dists) == 38
    assert len(DISTRICT_REGISTRY) == 38


def test_every_district_has_coordinates():
    """Test 2 — 38 districts, 38 coordinate mappings."""
    assert len(DISTRICT_COORDINATES) == 38

    for d in get_all_districts():
        coords = DISTRICT_COORDINATES.get(d.canonical_name)
        assert coords is not None, f"District {d.canonical_name} missing coordinates"
        assert "lat" in coords and "lon" in coords
        assert 8.0 <= coords["lat"] <= 14.0  # Tamil Nadu latitude range
        assert 76.0 <= coords["lon"] <= 81.0  # Tamil Nadu longitude range


def test_every_district_can_resolve_weather():
    """Test 3 — Every district resolves weather (never missing)."""
    for d in get_all_districts():
        res = resolve_district_weather(d.canonical_name)
        assert res.get("status") == "DATA_AVAILABLE"
        assert res.get("source") in ("IMD", "NASA_POWER")
        assert res.get("current_weather") is not None
        curr = res["current_weather"]
        assert "temperature" in curr and curr["temperature"] > 0
        assert "condition" in curr
        assert "humidity" in curr
        assert "precipitation" in curr


def test_source_correctness():
    """Test 4 — Source correctness: IMD only for 11 stations, NASA_POWER for others."""
    imd_ids = set(IMD_AWS_STATIONS.keys())

    for d in get_all_districts():
        res = resolve_district_weather(d.canonical_name)
        dist_id = d.district_id

        if dist_id in imd_ids:
            assert res["source"] == "IMD", f"{d.canonical_name} should use IMD"
            assert res["station"] is not None
            assert res["data_type"] == "IMD AWS observation"
            assert "IMD" in res["observation"]["source"]
        else:
            assert res["source"] == "NASA_POWER", f"{d.canonical_name} should use NASA_POWER"
            assert res["station"] is None
            assert res["data_type"] == "NASA POWER meteorological data"
            assert "NASA POWER" in res["observation"]["source"]


def test_forecast_correctness():
    """Test 5 — Forecast correctness: forecast_available == False if no direct IMD feed."""
    imd_ids = set(IMD_AWS_STATIONS.keys())

    for d in get_all_districts():
        res = resolve_district_weather(d.canonical_name)
        dist_id = d.district_id

        if dist_id in imd_ids:
            assert res["forecast_available"] is True
            assert res["forecast"] is not None
            assert "summary" in res["forecast"]
        else:
            assert res["forecast_available"] is False
            assert res["forecast"] is None, f"{d.canonical_name} must NOT have fabricated forecast"


def test_original_11_districts_continue_working():
    """Test 6 — Verify the original 11 districts continue working."""
    original_11 = [
        "Coimbatore", "Thanjavur", "Madurai", "Salem", "Erode",
        "Tiruchirappalli", "Nilgiris", "Cuddalore", "Dharmapuri",
        "Dindigul", "Tirunelveli"
    ]

    for dist_name in original_11:
        res = resolve_district_weather(dist_name)
        assert res["status"] == "DATA_AVAILABLE"
        assert res["source"] == "IMD"
        assert res["forecast_available"] is True
        assert res["station"] is not None

        # Also test API endpoint
        resp = client.get(f"/api/weather/current?district={dist_name}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["source"] == "IMD"
        assert data["forecast_available"] is True


def test_newly_unlocked_districts():
    """Test 7 — Explicitly test newly unlocked districts."""
    new_districts = [
        "Ariyalur", "Chengalpattu", "Chennai", "Kallakurichi",
        "Mayiladuthurai", "Ranipet", "Tenkasi", "Tirupattur",
        "Tiruppur", "Virudhunagar"
    ]

    for dist_name in new_districts:
        res = resolve_district_weather(dist_name)
        assert res["status"] == "DATA_AVAILABLE"
        assert res["source"] == "NASA_POWER"
        assert res["station"] is None
        assert res["forecast_available"] is False
        assert res["forecast"] is None
        assert res["current_weather"] is not None
        assert len(res["recent_climate_history"]) > 0

        # Also test API endpoint
        resp = client.get(f"/api/weather/current?district={dist_name}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["source"] == "NASA_POWER"
        assert data["forecast_available"] is False
        assert data["station"] is None


def test_weather_coverage_diagnostics_endpoint():
    """Test 8 — Diagnostics endpoint reports 38/38 coverage with 0 missing."""
    resp = client.get("/api/weather/coverage")
    assert resp.status_code == 200
    cov = resp.json()

    assert cov["total_districts"] == 38
    assert cov["imd_direct"] == 11
    assert cov["nasa_power"] == 38
    assert cov["forecast_available"] == 11
    assert cov["missing_weather"] == 0
    assert len(cov["districts_using_imd"]) == 11
    assert len(cov["districts_using_nasa_power"]) == 27
    assert len(cov["forecast_unavailable"]) == 27


def test_invalid_district_returns_404():
    """Test 9 — Invalid district returns 404."""
    resp = client.get("/api/weather/current?district=InvalidDistrictXYZ")
    assert resp.status_code == 404


def test_coordinates_uniqueness_and_bounds():
    """Test 10 — Authoritative coordinates must be unique, non-duplicated, and inside Tamil Nadu bounds."""
    from backend.engines.weather_engine import DISTRICT_COORDINATES
    assert len(DISTRICT_COORDINATES) == 38
    coord_pairs = []
    for d, c in DISTRICT_COORDINATES.items():
        lat = c["lat"]
        lon = c["lon"]
        assert 8.0 <= lat <= 14.0, f"{d} lat {lat} out of Tamil Nadu bounds"
        assert 76.0 <= lon <= 81.0, f"{d} lon {lon} out of Tamil Nadu bounds"
        coord_pairs.append((lat, lon))

    assert len(set(coord_pairs)) == 38, "Found duplicated district coordinates"
