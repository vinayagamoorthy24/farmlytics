"""
Regression Tests: Agro-Climatic and Biological Season Eligibility
===================================================================
Tests that crops with documented biological and agro-climatic constraints
(e.g., Wheat in Tamil Nadu plains or out-of-season planting) are not given
high suitability scores, and that borewell irrigation cannot override
these constraints.

Also validates that representative crops remain eligible and recommended
in their documented, appropriate agro-climatic zones and seasons.
"""
import json
import pathlib
import sys

BASE_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from engines.crop_engine import analyze_crops

DATA_DIR = BASE_DIR.parent / "data"

def load_json(filename):
    with open(DATA_DIR / filename, "r", encoding="utf-8") as fh:
        return json.load(fh)

CROPS = load_json("crops.json")
DISTRICTS = load_json("districts.json")
CLIMATE_CONSTANTS = load_json("climate_constants.json")
SOIL_RULES = load_json("soil_rules.json")
DISTRICT_MAP = {d["id"]: d for d in DISTRICTS}


def test_wheat_in_coimbatore_kharif():
    """Wheat in Coimbatore Kharif Borewell must be INFEASIBLE (was 91% in baseline audit)."""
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
        soil_rules=SOIL_RULES
    )
    wheat = next(c for c in res["crops"] if c["crop_id"] == "wheat")
    assert wheat["isInfeasible"] is True, f"Wheat in Kharif must be infeasible, got {wheat['isInfeasible']}"
    assert wheat["suitability"] == 0, f"Wheat suitability must be 0, got {wheat['suitability']}"
    assert wheat["risk_level"] == "high", f"Wheat risk level must be high, got {wheat['risk_level']}"
    assert any("season mismatch" in r.lower() for r in wheat["reasons"]), "Expected season mismatch reason"
    print("[PASS] Test 1: Wheat in Coimbatore (Kharif, Borewell) correctly marked INFEASIBLE (0% suitability).")


def test_wheat_in_thanjavur_rabi():
    """Wheat in Thanjavur Rabi Borewell must be INFEASIBLE due to Cauvery Delta agro-climatic incompatibility (was 91% in baseline)."""
    d = DISTRICT_MAP["thanjavur"]
    res = analyze_crops(
        crops=CROPS,
        district=d,
        season="rabi",
        irrigation="borewell",
        previous_crop="rice_paddy",
        has_residue=True,
        has_fertilizer=True,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES
    )
    wheat = next(c for c in res["crops"] if c["crop_id"] == "wheat")
    assert wheat["isInfeasible"] is True, f"Wheat in Thanjavur Rabi must be infeasible, got {wheat['isInfeasible']}"
    assert wheat["suitability"] == 0, f"Wheat suitability must be 0, got {wheat['suitability']}"
    assert wheat["risk_level"] == "high", f"Wheat risk level must be high, got {wheat['risk_level']}"
    assert any("agro-climatic" in r.lower() for r in wheat["reasons"]), "Expected agro-climatic incompatibility reason"
    print("[PASS] Test 2: Wheat in Thanjavur (Rabi, Borewell) correctly marked INFEASIBLE due to zone incompatibility.")


def test_wheat_in_nilgiris_rabi():
    """Wheat in Nilgiris Rabi Borewell MUST REMAIN ELIGIBLE (Hilly Zone is wheat's adapted zone in TN)."""
    d = DISTRICT_MAP["nilgiris"]
    res = analyze_crops(
        crops=CROPS,
        district=d,
        season="rabi",
        irrigation="borewell",
        previous_crop=None,
        has_residue=True,
        has_fertilizer=True,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES
    )
    wheat = next(c for c in res["crops"] if c["crop_id"] == "wheat")
    assert wheat["isInfeasible"] is False, f"Wheat in Nilgiris Rabi must be feasible, got {wheat['isInfeasible']}"
    assert not any("agro-climatic" in r.lower() for r in wheat["reasons"]), "Wheat should have no zone incompatibility in Nilgiris"
    assert not any("season mismatch" in r.lower() for r in wheat["reasons"]), "Wheat should have no season mismatch in Rabi"
    assert wheat["rank"] <= 5, f"Wheat should rank in the top group in Nilgiris Rabi, got rank {wheat['rank']}"
    print(f"[PASS] Test 3: Wheat in Nilgiris (Rabi, Borewell) correctly ELIGIBLE and in top ranks (Rank: {wheat['rank']}, Feasible: {not wheat['isInfeasible']}).")


def test_borewell_cannot_override_incompatibility():
    """Verify that borewell irrigation does not override season or zone incompatibility."""
    d = DISTRICT_MAP["madurai"]
    res_rainfed = analyze_crops(
        crops=CROPS, district=d, season="kharif", irrigation="rainfed",
        previous_crop=None, has_residue=False, has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS, soil_rules=SOIL_RULES
    )
    res_borewell = analyze_crops(
        crops=CROPS, district=d, season="kharif", irrigation="borewell",
        previous_crop=None, has_residue=False, has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS, soil_rules=SOIL_RULES
    )
    wheat_rf = next(c for c in res_rainfed["crops"] if c["crop_id"] == "wheat")
    wheat_bw = next(c for c in res_borewell["crops"] if c["crop_id"] == "wheat")
    assert wheat_rf["isInfeasible"] is True
    assert wheat_bw["isInfeasible"] is True
    assert wheat_bw["suitability"] == 0
    print("[PASS] Test 4: Borewell irrigation cannot override biological/zone incompatibility.")


def test_representative_crops_remain_eligible():
    """Verify that legitimate regional crops remain eligible and recommended."""
    # 1. Rice in Thanjavur (Cauvery Delta) Rabi Canal
    thanjavur = DISTRICT_MAP["thanjavur"]
    res_thanj = analyze_crops(
        crops=CROPS, district=thanjavur, season="rabi", irrigation="canal",
        previous_crop="rice_paddy", has_residue=True, has_fertilizer=True,
        climate_constants=CLIMATE_CONSTANTS, soil_rules=SOIL_RULES
    )
    rice = next(c for c in res_thanj["crops"] if c["crop_id"] == "rice_paddy")
    assert rice["isInfeasible"] is False, "Rice in Thanjavur Rabi Canal must be feasible"
    assert rice["suitability"] >= 60, f"Rice in Thanjavur should have high suitability, got {rice['suitability']}"

    # 2. Maize in Coimbatore (Western Zone) Kharif Borewell
    cbe = DISTRICT_MAP["coimbatore"]
    res_cbe = analyze_crops(
        crops=CROPS, district=cbe, season="kharif", irrigation="borewell",
        previous_crop=None, has_residue=True, has_fertilizer=True,
        climate_constants=CLIMATE_CONSTANTS, soil_rules=SOIL_RULES
    )
    maize = next(c for c in res_cbe["crops"] if c["crop_id"] == "maize")
    assert maize["isInfeasible"] is False, "Maize in Coimbatore Kharif must be feasible"
    assert maize["suitability"] >= 75, f"Maize in Coimbatore should be >=75, got {maize['suitability']}"

    # 3. Cotton in Coimbatore Kharif Borewell
    cotton = next(c for c in res_cbe["crops"] if c["crop_id"] == "cotton")
    assert cotton["isInfeasible"] is False, "Cotton in Coimbatore Kharif must be feasible"
    assert cotton["suitability"] >= 75, f"Cotton in Coimbatore should be >=75, got {cotton['suitability']}"

    # 4. Groundnut in Dharmapuri (North Western Zone) Kharif Borewell
    dharmapuri = DISTRICT_MAP["dharmapuri"]
    res_dharm = analyze_crops(
        crops=CROPS, district=dharmapuri, season="kharif", irrigation="borewell",
        previous_crop=None, has_residue=True, has_fertilizer=True,
        climate_constants=CLIMATE_CONSTANTS, soil_rules=SOIL_RULES
    )
    gnut = next(c for c in res_dharm["crops"] if c["crop_id"] == "groundnut")
    assert gnut["isInfeasible"] is False, "Groundnut in Dharmapuri Kharif must be feasible"
    assert gnut["suitability"] >= 75, f"Groundnut in Dharmapuri should be >=75, got {gnut['suitability']}"

    print("[PASS] Test 5: All representative regional crops (Rice, Maize, Cotton, Groundnut) remain eligible and highly ranked.")


def run_all_tests():
    print("==================================================================")
    print("RUNNING AGRO-CLIMATIC & BIOLOGICAL ELIGIBILITY REGRESSION SUITE")
    print("==================================================================")
    test_wheat_in_coimbatore_kharif()
    test_wheat_in_thanjavur_rabi()
    test_wheat_in_nilgiris_rabi()
    test_borewell_cannot_override_incompatibility()
    test_representative_crops_remain_eligible()
    print("==================================================================")
    print("ALL 5 AGRO-CLIMATIC ELIGIBILITY REGRESSION TESTS PASSED!")
    print("==================================================================")


if __name__ == "__main__":
    run_all_tests()
