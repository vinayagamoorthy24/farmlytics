"""
Phase 8C Regression Tests: Climate Risk Visibility & Presentation
Verifies that when climate_risk > 50 AND suitability >= 65 (the 528 Phase 8 cases),
high climate risk is transparently disclosed in both ranking_rationale and
why_recommended.climate_compatibility without changing the scoring formula or 65/35 thresholds.
"""
from __future__ import annotations

import json
import pathlib
import sys

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))

from engines.recommendation_orchestrator import orchestrate_crop_recommendations

DATA_DIR = BASE_DIR / "data"
with open(DATA_DIR / "crops.json", encoding="utf-8") as f:
    CROPS = json.load(f)
with open(DATA_DIR / "districts.json", encoding="utf-8") as f:
    DISTRICTS = json.load(f)
with open(DATA_DIR / "climate_constants.json", encoding="utf-8") as f:
    CLIMATE_CONSTANTS = json.load(f)
with open(DATA_DIR / "soil_rules.json", encoding="utf-8") as f:
    SOIL_RULES = json.load(f)

CROP_MAP = {c["id"]: c for c in CROPS}
DIST_MAP = {d["id"]: d for d in DISTRICTS}


def test_elevated_climate_risk_visible_when_highly_suitable():
    # Ariyalur rabi rainfed Horse Gram -> climate_risk=56.0, suitability=78 (Highly Suitable)
    res = orchestrate_crop_recommendations(
        crops=[CROP_MAP["horsegram"]],
        district_info=DIST_MAP["ariyalur"],
        season="rabi",
        irrigation="rainfed",
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
    )
    rec = res.results[0]
    assert rec.suitability_score >= 65
    assert rec.suitability_tier == "Highly Suitable"
    assert rec.agronomic_scores.climate > 50

    assert "elevated climate risk" in rec.why_recommended.climate_compatibility.lower()
    assert f"{rec.agronomic_scores.climate}%" in rec.why_recommended.climate_compatibility
    assert "caution: elevated climate risk" in rec.ranking_rationale.lower()


def test_all_528_pattern_crops_disclose_climate_risk_in_summer_canal():
    # Ariyalur summer canal -> Pearl Millet, Finger Millet, Groundnut have suitability=79, climate_risk=52.0
    res = orchestrate_crop_recommendations(
        crops=CROPS,
        district_info=DIST_MAP["ariyalur"],
        season="summer",
        irrigation="canal",
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
    )
    flagged = [r for r in res.results if r.suitability_score >= 65 and r.agronomic_scores.climate > 50]
    assert len(flagged) > 0
    for r in flagged:
        assert "elevated climate risk" in r.why_recommended.climate_compatibility.lower()
        assert "caution: elevated climate risk" in r.ranking_rationale.lower()


def test_frontend_crop_cards_no_duplicate_export_and_shows_climate_alert():
    js_path = BASE_DIR / "frontend" / "components" / "crop_cards.js"
    text = js_path.read_text(encoding="utf-8")
    assert text.count("export function renderCropGrid") == 1
    assert text.count("export const renderResultsGrid") == 1
    assert "crop-card__climate-alert" in text
    assert "risk-chip--elevated" in text
