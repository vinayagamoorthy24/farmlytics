"""
Test suite verifying that existing agronomic scoring formulas, Liebig's law of minimum,
and hard zone constraints are completely preserved without alteration.
"""

import json
import pathlib
from backend.engines.crop_engine import analyze_crops

DATA_DIR = pathlib.Path(__file__).resolve().parent.parent.parent / "data"

def load_json(name):
    with open(DATA_DIR / name, "r", encoding="utf-8") as f:
        return json.load(f)

CROPS = load_json("crops.json")
DISTRICTS = load_json("districts.json")
CLIMATE_CONSTANTS = load_json("climate_constants.json")
SOIL_RULES = load_json("soil_rules.json")
DISTRICT_MAP = {d["id"]: d for d in DISTRICTS}


def test_agronomic_formula_preservation():
    """Verifies that the agronomic suitability score remains 100% deterministic."""
    d = DISTRICT_MAP["coimbatore"]
    res = analyze_crops(
        crops=CROPS,
        district=d,
        season="kharif",
        irrigation="borewell",
        previous_crop="maize",
        has_residue=True,
        has_fertilizer=True,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
    )

    # Wheat must be infeasible (hard agro-climatic constraint)
    wheat = next(c for c in res["crops"] if c["crop_id"] == "wheat")
    assert wheat["isInfeasible"] is True
    assert wheat["suitability"] == 0

    # Rice (Paddy) in Coimbatore Kharif Borewell must match baseline score
    rice = next(c for c in res["crops"] if c["crop_id"] == "rice_paddy")
    assert rice["suitability"] == 91
    assert rice["scores"]["climate"] == 22.0
    assert rice["scores"]["soil"] == 0
    assert rice["scores"]["water"] == 0


def test_market_analysis_does_not_modify_agronomic_score():
    """Verifies that market price trends are decoupled and do not change agronomic suitability."""
    d = DISTRICT_MAP["thanjavur"]
    res = analyze_crops(
        crops=CROPS,
        district=d,
        season="kharif",
        irrigation="canal",
        previous_crop=None,
        has_residue=False,
        has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
    )

    for c in res["crops"]:
        # Verify scores dictionary has climate, soil, water, overall
        assert "climate" in c["scores"]
        assert "soil" in c["scores"]
        assert "water" in c["scores"]
        assert "overall" in c["scores"]
        # The overall agronomic score must strictly be derived from agronomics
        assert c["overall_score"] == c["suitability"]
