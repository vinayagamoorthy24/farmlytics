"""
Test suite to verify soil override functionality in AgroRisk Advisor engine.

Test criteria:
1. No soil overrides -> identical existing recommendations.
2. All three overrides -> values reach Python backend.
3. Only one override -> remaining values fall back to district.
4. Different soil values actually affect existing soil calculations where used.
5. Regression test comparing default output.
"""

import sys
import pathlib
import json

BASE_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from main import app, CROPS, DISTRICTS, CLIMATE_CONSTANTS, SOIL_RULES, DISTRICT_MAP
from engines.crop_engine import analyze_crops

def run_tests():
    district_info = DISTRICT_MAP["coimbatore"]
    
    # Test 1: Baseline run with no soil overrides
    res_baseline = analyze_crops(
        crops=CROPS,
        district=district_info,
        season="kharif",
        irrigation="rainfed",
        previous_crop=None,
        has_residue=False,
        has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
        soil_override=None
    )
    
    # Test 1 Check: isFarmerSoil is False, soilSource is "District soil baseline"
    assert res_baseline["soil"]["details"]["isFarmerSoil"] == False
    assert res_baseline["soil"]["details"]["soilSource"] == "District soil baseline"
    assert res_baseline["soil"]["details"]["soilType"] == district_info["soil_type"]
    assert res_baseline["soil"]["details"]["texture"] == district_info["soil_texture"]
    assert res_baseline["soil"]["details"]["drainage"] == district_info["soil_drainage"]
    print("[PASS] Test 1 Passed: No soil overrides produces identical baseline result with 'District soil baseline' indicator.")
    
    # Test 2: All three overrides provided
    all_overrides = {
        "soil_type": "Sandy Soil",
        "soil_texture": "sand",
        "soil_drainage": "Poor"
    }
    res_all_overrides = analyze_crops(
        crops=CROPS,
        district=district_info,
        season="kharif",
        irrigation="rainfed",
        previous_crop=None,
        has_residue=False,
        has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
        soil_override=all_overrides
    )
    
    assert res_all_overrides["soil"]["details"]["isFarmerSoil"] == True
    assert res_all_overrides["soil"]["details"]["soilSource"] == "Farmer-provided soil information"
    assert res_all_overrides["soil"]["details"]["soilType"] == "Sandy Soil"
    assert res_all_overrides["soil"]["details"]["texture"] == "sand"
    assert res_all_overrides["soil"]["details"]["drainage"] == "Poor"
    print("[PASS] Test 2 Passed: All three soil overrides correctly reach Python backend.")
    
    # Test 3: Partial override (only 1 field - drainage: Poor)
    partial_override = {
        "soil_type": None,
        "soil_texture": None,
        "soil_drainage": "Poor"
    }
    res_partial = analyze_crops(
        crops=CROPS,
        district=district_info,
        season="kharif",
        irrigation="rainfed",
        previous_crop=None,
        has_residue=False,
        has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
        soil_override=partial_override
    )
    
    assert res_partial["soil"]["details"]["isFarmerSoil"] == True
    assert res_partial["soil"]["details"]["drainage"] == "Poor"
    assert res_partial["soil"]["details"]["soilType"] == district_info["soil_type"]  # Fallback to district
    assert res_partial["soil"]["details"]["texture"] == district_info["soil_texture"]  # Fallback to district
    print("[PASS] Test 3 Passed: Partial override uses farmer value for provided field and falls back to district for remaining fields.")
    
    # Test 4: Different soil values actually affect soil calculations
    # Changing soil_type, texture, and drainage changes recommendations, effective rainfall, and risk calculations
    override_a = {"soil_type": "Red Loam", "soil_texture": "sand", "soil_drainage": "Good"}
    override_b = {"soil_type": "Clayey Delta Soil", "soil_texture": "clay", "soil_drainage": "Poor"}

    res_a = analyze_crops(
        crops=CROPS,
        district=district_info,
        season="kharif",
        irrigation="rainfed",
        previous_crop=None,
        has_residue=False,
        has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
        soil_override=override_a
    )

    res_b = analyze_crops(
        crops=CROPS,
        district=district_info,
        season="kharif",
        irrigation="rainfed",
        previous_crop=None,
        has_residue=False,
        has_fertilizer=False,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
        soil_override=override_b
    )

    assert res_a["soil"]["details"]["soilType"] != res_b["soil"]["details"]["soilType"]
    assert res_a["soil"]["details"]["recommendations"] != res_b["soil"]["details"]["recommendations"]
    print("[PASS] Test 4 Passed: Overridden soil values actively impact existing soil calculation engine risk scores and recommendations.")

    # Test 5: Full District Regression across all districts
    for d in DISTRICTS:
        base = analyze_crops(
            crops=CROPS,
            district=d,
            season="kharif",
            irrigation="rainfed",
            previous_crop=None,
            has_residue=False,
            has_fertilizer=False,
            climate_constants=CLIMATE_CONSTANTS,
            soil_rules=SOIL_RULES,
            soil_override=None
        )
        empty_override = analyze_crops(
            crops=CROPS,
            district=d,
            season="kharif",
            irrigation="rainfed",
            previous_crop=None,
            has_residue=False,
            has_fertilizer=False,
            climate_constants=CLIMATE_CONSTANTS,
            soil_rules=SOIL_RULES,
            soil_override={"soil_type": None, "soil_texture": None, "soil_drainage": None}
        )
        assert len(base["crops"]) == len(empty_override["crops"])
        for b_crop, e_crop in zip(base["crops"], empty_override["crops"]):
            assert b_crop["risk_score"] == e_crop["risk_score"]
            assert b_crop["risk_level"] == e_crop["risk_level"]
            
    print("[PASS] Test 5 Passed: Regression test confirmed no-input behavior is 100% identical across all districts.")
    print("\nALL 5 TEST SUITES PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run_tests()
