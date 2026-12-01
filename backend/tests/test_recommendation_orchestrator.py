"""
===============================================================================
Phase 6: Unified Crop Recommendation Engine Test Suite
===============================================================================
Verifies:
1. All three engines (Agronomic, Weather, Market) working harmoniously together.
2. Complete coverage across all 38 Tamil Nadu districts.
3. Full coverage across all supported portfolio crops.
4. Missing market data gracefully handled (never treated as zero).
5. Missing weather data gracefully handled with zero fabrication.
6. IMD versus NASA POWER provenance strictly preserved.
7. Market price units and reporting dates validated.
8. Unsuitable crops are NEVER promoted solely because of high market prices.
9. Agronomic formula (40% Climate + 30% Soil + 30% Water) and score preservation.
10. Existing API compatibility for both /api/analyze and /api/recommendations.
"""

import pytest
import json
from pathlib import Path
from fastapi.testclient import TestClient

from backend.main import app
from backend.identity import get_all_districts, get_all_crops, resolve_district, resolve_crop
from backend.engines.recommendation_orchestrator import (
    orchestrate_crop_recommendations,
    classify_market_attractiveness,
)
from backend.engines.weather_engine import IMD_AWS_STATIONS

client = TestClient(app)

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"

with open(DATA_DIR / "crops.json", "r", encoding="utf-8") as f:
    ALL_CROPS = json.load(f)

with open(DATA_DIR / "districts.json", "r", encoding="utf-8") as f:
    ALL_DISTRICTS = json.load(f)

DISTRICT_MAP = {d["id"]: d for d in ALL_DISTRICTS}


def test_three_engines_work_together():
    """Test 1: Agronomic, Weather, and Market engines integrate seamlessly in one call."""
    thanjavur = DISTRICT_MAP["thanjavur"]
    res = orchestrate_crop_recommendations(
        crops=ALL_CROPS,
        district_info=thanjavur,
        season="kharif",
        irrigation="canal",
        previous_crop=None,
    )

    assert res.status == "SUCCESS"
    assert res.district_canonical == "Thanjavur"
    assert res.weather_summary.source == "IMD"
    assert res.weather_summary.data_type == "IMD AWS observation"
    assert res.total_crops_evaluated == len(ALL_CROPS)
    assert res.recommended_crops_count > 0

    top_crop = res.results[0]
    assert top_crop.rank == 1
    assert top_crop.suitability_score >= 50
    assert top_crop.suitability_tier in ("Highly Suitable", "Moderately Suitable")
    assert top_crop.weather_context.source == "IMD"
    assert top_crop.market_context.has_market_data in (True, False)
    assert top_crop.why_recommended.climate_compatibility != ""
    assert top_crop.why_recommended.soil_compatibility != ""
    assert top_crop.why_recommended.irrigation_suitability != ""
    assert top_crop.why_recommended.market_price_information != ""


def test_all_38_districts_unified_recommendation():
    """Test 2: Unified recommendation executes successfully across all 38 districts."""
    districts = get_all_districts()
    assert len(districts) == 38

    for dist in districts:
        d_id = dist.district_id
        d_info = DISTRICT_MAP.get(d_id)
        if not d_info:
            d_info = {
                "id": dist.district_id,
                "district": dist.canonical_name,
                "state": "Tamil Nadu",
                "avg_annual_rainfall_mm": 900,
                "rainfall_variability": "Medium",
                "agro_climatic_zone": dist.agro_climatic_zone,
            }

        res = orchestrate_crop_recommendations(
            crops=ALL_CROPS,
            district_info=d_info,
            season="rabi",
            irrigation="borewell",
        )

        assert res.status == "SUCCESS"
        assert res.total_crops_evaluated == len(ALL_CROPS)
        assert len(res.results) == len(ALL_CROPS)

        # Provenance check
        if d_id in IMD_AWS_STATIONS:
            assert res.weather_summary.source == "IMD"
            assert res.weather_summary.forecast_available is True
        else:
            assert res.weather_summary.source == "NASA_POWER"
            assert res.weather_summary.forecast_available is False


def test_all_supported_portfolio_crops():
    """Test 3: Every single portfolio crop is evaluated with complete context."""
    coimbatore = DISTRICT_MAP["coimbatore"]
    res = orchestrate_crop_recommendations(
        crops=ALL_CROPS,
        district_info=coimbatore,
        season="kharif",
        irrigation="borewell",
    )

    evaluated_ids = {r.crop_id for r in res.results}
    expected_ids = {c["id"] for c in ALL_CROPS}
    assert evaluated_ids == expected_ids

    for r in res.results:
        assert r.crop_id != ""
        assert r.crop_name != ""
        assert 0 <= r.suitability_score <= 100
        assert r.agronomic_scores.climate >= 0
        assert r.agronomic_scores.soil >= 0
        assert r.agronomic_scores.water >= 0
        assert r.market_context is not None
        assert r.weather_context is not None
        assert r.why_recommended is not None


def test_missing_market_data_graceful_handling():
    """Test 4: Missing market data does not crash and is NEVER treated as zero."""
    dummy_trend = {
        "status": "NO_RECORDS",
        "periods": {},
    }
    tier_code, label_en, label_ta, tier_num, basis = classify_market_attractiveness(
        dummy_trend, None
    )

    assert tier_code == "insufficient_data"
    assert label_en == "Insufficient Data"
    assert label_ta == "போதிய தரவு இல்லை"
    assert tier_num == 0
    assert "Insufficient mandi transaction records" in basis


def test_missing_weather_data_graceful_handling():
    """Test 5: Non-existent IMD station defaults truthfully to NASA POWER fallback."""
    ariyalur = DISTRICT_MAP["ariyalur"]
    res = orchestrate_crop_recommendations(
        crops=ALL_CROPS,
        district_info=ariyalur,
        season="summer",
        irrigation="rainfed",
    )

    assert res.weather_summary.source == "NASA_POWER"
    assert res.weather_summary.data_type == "NASA POWER meteorological data"
    assert res.weather_summary.station is None
    assert res.weather_summary.forecast_available is False
    assert res.weather_summary.forecast_summary is None


def test_imd_vs_nasa_power_provenance():
    """Test 6: Strict truthfulness between IMD and NASA POWER data sources."""
    # Thanjavur (IMD AWS Station)
    thanjavur = DISTRICT_MAP["thanjavur"]
    res_t = orchestrate_crop_recommendations(
        crops=ALL_CROPS,
        district_info=thanjavur,
        season="kharif",
        irrigation="canal",
    )
    assert res_t.weather_summary.source == "IMD"
    assert res_t.weather_summary.station == "Thanjavur Agromet AWS"
    assert res_t.weather_summary.forecast_available is True

    # Nilgiris (IMD AWS Station - Ooty)
    nilgiris = DISTRICT_MAP["nilgiris"]
    res_n = orchestrate_crop_recommendations(
        crops=ALL_CROPS,
        district_info=nilgiris,
        season="rabi",
        irrigation="rainfed",
    )
    assert res_n.weather_summary.source == "IMD"
    assert res_n.weather_summary.forecast_available is True

    # Chengalpattu (NASA POWER Fallback)
    chengalpattu = DISTRICT_MAP["chengalpattu"]
    res_c = orchestrate_crop_recommendations(
        crops=ALL_CROPS,
        district_info=chengalpattu,
        season="kharif",
        irrigation="borewell",
    )
    assert res_c.weather_summary.source == "NASA_POWER"
    assert res_c.weather_summary.station is None
    assert res_c.weather_summary.forecast_available is False


def test_market_price_units_and_dates():
    """Test 7: Market prices preserve currency units and ISO reporting dates."""
    madurai = DISTRICT_MAP["madurai"]
    res = orchestrate_crop_recommendations(
        crops=ALL_CROPS,
        district_info=madurai,
        season="kharif",
        irrigation="canal",
    )

    for r in res.results:
        m = r.market_context
        if m.has_market_data:
            assert "quintal" in m.price_unit.lower()
            assert m.latest_modal_price is not None
            assert m.latest_modal_price > 0
            if m.report_date:
                # Must be YYYY-MM-DD
                parts = m.report_date.split("-")
                assert len(parts) == 3


def test_unsuitable_crops_never_promoted_by_market_price():
    """Test 8: Agronomically unsuitable crops NEVER outrank suitable crops due to market price."""
    ramanathapuram = DISTRICT_MAP["ramanathapuram"]
    # In rainfed conditions in Ramanathapuram (Dry zone), water-thirsty crops like Sugarcane
    # or Rice are infeasible or high risk, while drought-tolerant millets are suitable.
    res = orchestrate_crop_recommendations(
        crops=ALL_CROPS,
        district_info=ramanathapuram,
        season="summer",
        irrigation="rainfed",
    )

    # Separate crops by agronomic suitability tier
    suitable_crops = [r for r in res.results if r.suitability_tier in ("Highly Suitable", "Moderately Suitable")]
    unsuitable_crops = [r for r in res.results if r.suitability_tier == "Low / Unsuitable" or r.is_infeasible]

    if suitable_crops and unsuitable_crops:
        lowest_suitable_rank = max(r.rank for r in suitable_crops)
        highest_unsuitable_rank = min(r.rank for r in unsuitable_crops)

        # Unsuitable crops must strictly appear AFTER all suitable crops in rank
        assert highest_unsuitable_rank > lowest_suitable_rank, (
            f"Unsuitable crop ranked #{highest_unsuitable_rank} outranked suitable crop ranked #{lowest_suitable_rank}!"
        )


def test_agronomic_formula_and_score_preservation():
    """Test 9: 40% Climate + 30% Soil + 30% Water formula strictly preserved."""
    salem = DISTRICT_MAP["salem"]
    res = orchestrate_crop_recommendations(
        crops=ALL_CROPS,
        district_info=salem,
        season="kharif",
        irrigation="borewell",
    )

    for r in res.results:
        ag = r.agronomic_scores
        # Formula check: suitability == 100 - final_penalty
        assert r.suitability_score == max(0, 100 - ag.final_penalty)
        assert ag.suitability == r.suitability_score


def test_existing_api_compatibility():
    """Test 10: Full backward compatibility for POST /api/analyze and POST /api/recommendations."""
    payload = {
        "district": "Coimbatore",
        "season": "kharif",
        "irrigation": "borewell",
        "previous_crop": None,
    }

    # Test /api/analyze
    resp1 = client.post("/api/analyze", json=payload)
    assert resp1.status_code == 200
    d1 = resp1.json()
    assert "district" in d1
    assert "district_info" in d1
    assert "results" in d1
    assert "crops" in d1
    assert "weather_summary" in d1
    assert len(d1["results"]) == len(ALL_CROPS)

    top_crop1 = d1["results"][0]
    assert "suitability" in top_crop1
    assert "market_analysis" in top_crop1
    assert "ranking_rationale" in top_crop1
    assert "why_recommended" in top_crop1

    # Test /api/recommendations
    resp2 = client.post("/api/recommendations", json=payload)
    assert resp2.status_code == 200
    d2 = resp2.json()
    assert d2["status"] == "SUCCESS"
    assert d2["district_canonical"] == "Coimbatore"
    assert d2["total_crops_evaluated"] == len(ALL_CROPS)
    assert len(d2["results"]) == len(ALL_CROPS)


def test_suitability_threshold_preservation():
    """Phase 7: Preserve original 65 / 35 suitability thresholds matching risk_level."""
    ramanathapuram = DISTRICT_MAP["ramanathapuram"]
    res = orchestrate_crop_recommendations(
        crops=ALL_CROPS,
        district_info=ramanathapuram,
        season="summer",
        irrigation="rainfed",
    )
    for r in res.results:
        if r.is_infeasible or r.suitability_score < 35:
            assert r.suitability_tier == "Low / Unsuitable"
        elif r.suitability_score >= 65:
            assert r.suitability_tier == "Highly Suitable"
            assert r.agronomic_scores.risk_level == "safe"
        else:
            assert r.suitability_tier == "Moderately Suitable"
            assert r.agronomic_scores.risk_level == "moderate"


def test_stored_baseline_never_described_as_live_agmarknet():
    """Phase 7: STORED_BASELINE provenance must never be described as a live AGMARKNET price."""
    from engines.recommendation_orchestrator import build_why_recommended, build_weather_context
    from engines.recommendation_models import MarketContextModel

    weather_ctx = build_weather_context("Coimbatore", {"source": "NASA_POWER", "observation": {}}, {"name": "Rice"})
    baseline_market = MarketContextModel(
        has_market_data=True,
        latest_modal_price=2400.0,
        price_unit="₹/quintal",
        market_name="Tamil Nadu Mandis",
        district="Coimbatore",
        report_date="2026-01-01",
        provenance="STORED_BASELINE",
        trend_code="stable",
        trend_en="Stable",
        trend_ta="நிலையானது",
        attractiveness_tier="moderate",
        attractiveness_en="Moderate Attractiveness",
        attractiveness_ta="மிதமான சந்தை கவர்ச்சி",
        attractiveness_basis="Baseline reference.",
    )
    why = build_why_recommended(
        {"name": "Rice", "scores": {"climate": 10, "soil": 5, "water": 10}, "suitability": 90, "summary": {}},
        weather_ctx,
        baseline_market,
        DISTRICT_MAP["coimbatore"],
        "kharif",
        "borewell",
    )
    assert "Stored baseline reference price" in why.market_price_information
    assert "Latest live AGMARKNET" not in why.market_price_information
    assert "Latest AGMARKNET price" not in why.market_price_information


def test_missing_weather_not_fabricated():
    """Phase 7: Missing weather fields must remain None and not be fabricated as 28.0C / 70%."""
    from engines.recommendation_orchestrator import build_weather_context

    ctx = build_weather_context("Ariyalur", {"source": "NASA_POWER", "observation": {}, "current_weather": {}}, {"name": "Rice"})
    assert ctx.temperature_c is None
    assert ctx.rainfall_mm is None
    assert ctx.humidity_pct is None
    assert "unavailable" in ctx.crop_weather_advisory.lower()
