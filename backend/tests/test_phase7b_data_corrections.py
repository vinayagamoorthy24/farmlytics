"""
Phase 7B Regression Tests: Agricultural Data Corrections & Soil pH Compatibility
"""
from __future__ import annotations

import json
import pathlib
import sys

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))

from engines.crop_engine import analyze_crops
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


def test_coconut_high_water_label():
    coconut = CROP_MAP["coconut"]
    assert coconut["water_requirement"] == "high"
    assert coconut["water_need_mm_min"] == 1300
    assert coconut["water_need_mm_max"] == 2000


def test_turmeric_erode_canal_remains_feasible():
    turmeric = CROP_MAP["turmeric"]
    assert turmeric["water_need_mm_min"] == 600
    assert turmeric["water_need_mm_max"] == 800
    res = analyze_crops(
        crops=[turmeric],
        district=DIST_MAP["erode"],
        season="kharif",
        irrigation="canal",
        previous_crop=None,
        has_residue=False,
        has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
    )
    assert res["crops"][0]["isInfeasible"] is False


def test_finger_millet_seasons():
    ragi = CROP_MAP["finger_millet"]
    assert set(["kharif", "rabi", "summer"]).issubset(set(ragi["seasons"]))


def test_cotton_summer_irrigated_vs_rainfed():
    cotton = CROP_MAP["cotton"]
    assert set(["kharif", "rabi", "summer"]).issubset(set(cotton["seasons"]))

    # Borewell summer cotton in Madurai should be feasible
    res_irr = analyze_crops(
        crops=[cotton],
        district=DIST_MAP["madurai"],
        season="summer",
        irrigation="borewell",
        previous_crop=None,
        has_residue=False,
        has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
    )
    assert res_irr["crops"][0]["isInfeasible"] is False

    # Rainfed summer cotton in Madurai should be infeasible due to water deficit
    res_rf = analyze_crops(
        crops=[cotton],
        district=DIST_MAP["madurai"],
        season="summer",
        irrigation="rainfed",
        previous_crop=None,
        has_residue=False,
        has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
    )
    assert res_rf["crops"][0]["isInfeasible"] is True


def test_mustard_zone_and_heat_constraints():
    mustard = CROP_MAP["mustard"]
    assert mustard["heat_stress"] == 30

    # Thanjavur (Cauvery Delta Zone) must be infeasible for Mustard
    res_plain = analyze_crops(
        crops=[mustard],
        district=DIST_MAP["thanjavur"],
        season="rabi",
        irrigation="canal",
        previous_crop=None,
        has_residue=False,
        has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
    )
    assert res_plain["crops"][0]["isInfeasible"] is True
    assert res_plain["crops"][0]["summary"]["limitingFactor"] == "Agro-Climatic Zone"

    # Nilgiris (Hilly Zone) should be compatible
    res_hill = analyze_crops(
        crops=[mustard],
        district=DIST_MAP["nilgiris"],
        season="rabi",
        irrigation="canal",
        previous_crop=None,
        has_residue=False,
        has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
    )
    assert res_hill["crops"][0]["isInfeasible"] is False


def test_district_corrections_and_multi_zone_metadata():
    kk = DIST_MAP["kanyakumari"]
    assert kk["agro_climatic_zone"] == "High Rainfall Zone"
    assert kk["avg_annual_rainfall_mm"] == 1456
    assert "rainfall_note" in kk

    trichy = DIST_MAP["tiruchirappalli"]
    assert trichy["agro_climatic_zone"] == "Cauvery Delta Zone"
    assert "Southern Zone" in trichy["sub_zones"]

    dgl = DIST_MAP["dindigul"]
    assert dgl["agro_climatic_zone"] == "Western Zone"
    assert "Hilly Zone" in dgl["sub_zones"]

    theni = DIST_MAP["theni"]
    assert theni["agro_climatic_zone"] == "Western Zone"
    assert "Southern Zone" in theni["sub_zones"]


def test_soil_ph_missing_vs_farmer_measured():
    # 1. Missing pH (district baseline) -> unmeasured, 0 penalty, does not fabricate pH
    res_base = orchestrate_crop_recommendations(
        crops=[CROP_MAP["potato"]],
        district_info=DIST_MAP["nilgiris"],
        season="rabi",
        irrigation="canal",
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
    )
    rec_base = res_base.results[0]
    assert "not measured" in rec_base.why_recommended.soil_compatibility.lower()

    # 2. Farmer provides alkaline pH (8.5) for Potato (optimal 4.8-6.5) -> incompatible penalty applied
    res_alk = orchestrate_crop_recommendations(
        crops=[CROP_MAP["potato"]],
        district_info=DIST_MAP["nilgiris"],
        season="rabi",
        irrigation="canal",
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
        soil_override={"soil_ph": 8.5},
    )
    rec_alk = res_alk.results[0]
    assert rec_alk.agronomic_scores.soil >= 40
    assert "outside potato's optimal range" in rec_alk.why_recommended.soil_compatibility.lower()
    assert rec_alk.suitability_score <= rec_base.suitability_score
