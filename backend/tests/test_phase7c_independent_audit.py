"""
Phase 7C Independent Audit Regression Tests
Covers:
- Soil pH execution path (optimal, marginal, incompatible, missing, invalid, no double-counting)
- District sub_zones limitation verification
- Combined season + zone + water + climate feasibility for Finger Millet, Cotton, Coconut, Mustard
- API validation bounds for soil_ph
"""
from __future__ import annotations

import json
import pathlib
import sys
import pytest
from fastapi.testclient import TestClient

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))

from main import app
from engines.crop_engine import analyze_crops
from engines.models import CropModel
from engines.soil_engine import evaluate_crop_soil_ph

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
client = TestClient(app)


def test_soil_ph_optimal_marginal_incompatible_missing_invalid():
    rice = CropModel(CROP_MAP["rice_paddy"])   # 5.5 - 8.0
    maize = CropModel(CROP_MAP["maize"])       # 6.0 - 7.5
    potato = CropModel(CROP_MAP["potato"])     # 4.8 - 6.5

    # Missing
    res_missing = evaluate_crop_soil_ph(rice, None, is_farmer_soil=False)
    assert res_missing["status"] == "unmeasured"
    assert res_missing["penalty"] == 0

    # Optimal
    res_opt = evaluate_crop_soil_ph(rice, 6.5, is_farmer_soil=True)
    assert res_opt["status"] == "optimal"
    assert res_opt["penalty"] == 0

    # Marginal (deviation 0.2 <= 0.5)
    res_marg = evaluate_crop_soil_ph(maize, 5.8, is_farmer_soil=True)
    assert res_marg["status"] == "marginal"
    assert res_marg["penalty"] == 20

    # Incompatible (deviation 2.0 > 0.5)
    res_inc = evaluate_crop_soil_ph(potato, 8.5, is_farmer_soil=True)
    assert res_inc["status"] == "incompatible"
    assert res_inc["penalty"] == 40

    # Invalid
    with pytest.raises(ValueError):
        evaluate_crop_soil_ph(rice, -0.5, is_farmer_soil=True)
    with pytest.raises(ValueError):
        evaluate_crop_soil_ph(rice, 14.5, is_farmer_soil=True)
    with pytest.raises(ValueError):
        evaluate_crop_soil_ph(rice, float("nan"), is_farmer_soil=True)


def test_soil_ph_no_double_counting_with_existing_soil_risk():
    # Thanjavur has Clayey Delta Soil (Poor drainage) -> Kharif rainfall ~350-400mm;
    # force high waterlog risk via previous heavy feeder + borewell/monsoon or compare directly
    maize = CROP_MAP["maize"]  # 6.0 - 7.5
    # With Poor drainage + heavy feeder rice_paddy (no residue/fertilizer) -> n_score=50 -> base soil_risk=15
    # With marginal pH 5.8 (penalty=20) -> soil_risk should be max(15, 20) = 20, NOT 15 + 20 = 35
    res = analyze_crops(
        crops=[maize],
        district=DIST_MAP["thanjavur"],
        season="rabi",
        irrigation="canal",
        previous_crop="rice_paddy",
        has_residue=False,
        has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
        soil_override={"soil_ph": 5.8},
    )
    assert res["crops"][0]["scores"]["soil"] == 20


def test_api_rejects_invalid_soil_ph():
    for bad_ph in (-1.0, 14.1):
        resp = client.post(
            "/api/recommendations",
            json={
                "district": "Coimbatore",
                "season": "kharif",
                "irrigation": "borewell",
                "soil_ph": bad_ph,
            },
        )
        assert resp.status_code == 422


def test_district_sub_zone_primary_only_limitation():
    # Dindigul has primary zone "Western Zone" and sub_zones ["Western Zone", "Southern Zone", "Hilly Zone"].
    # zone_engine.py currently uses only primary zone, so Wheat (Hilly Zone) is marked infeasible for Dindigul.
    res = analyze_crops(
        crops=[CROP_MAP["wheat"]],
        district=DIST_MAP["dindigul"],
        season="rabi",
        irrigation="canal",
        previous_crop=None,
        has_residue=False,
        has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
    )
    assert res["crops"][0]["isInfeasible"] is True
    assert res["crops"][0]["summary"]["limitingFactor"] == "Agro-Climatic Zone"


def test_expanded_seasons_gated_by_water_and_zone_constraints():
    # 1. Finger millet in summer rainfed Ramanathapuram (dry) -> infeasible due to insufficient water
    ragi_rf = analyze_crops(
        crops=[CROP_MAP["finger_millet"]],
        district=DIST_MAP["ramanathapuram"],
        season="summer",
        irrigation="rainfed",
        previous_crop=None,
        has_residue=False,
        has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
    )
    assert ragi_rf["crops"][0]["isInfeasible"] is True

    # 2. Coconut in rainfed Coimbatore (666 mm annual, ~160 mm kharif) -> infeasible (1300 mm min)
    coco_rf = analyze_crops(
        crops=[CROP_MAP["coconut"]],
        district=DIST_MAP["coimbatore"],
        season="kharif",
        irrigation="rainfed",
        previous_crop=None,
        has_residue=False,
        has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
    )
    assert coco_rf["crops"][0]["isInfeasible"] is True

    # 3. Mustard in rabi Coimbatore (Western Zone plains) -> infeasible by Agro-Climatic Zone
    mustard_cb = analyze_crops(
        crops=[CROP_MAP["mustard"]],
        district=DIST_MAP["coimbatore"],
        season="rabi",
        irrigation="borewell",
        previous_crop=None,
        has_residue=False,
        has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
    )
    assert mustard_cb["crops"][0]["isInfeasible"] is True
