"""
Test suite verifying that English and Tamil translation dictionaries are present,
valid JSON, and match across all required dashboard keys.
"""

import json
import pathlib

FRONTEND_DIR = pathlib.Path(__file__).resolve().parent.parent.parent / "frontend"


def test_translation_dictionaries_structure():
    en_path = FRONTEND_DIR / "translations" / "en.json"
    ta_path = FRONTEND_DIR / "translations" / "ta.json"

    assert en_path.exists(), "English translations file missing"
    assert ta_path.exists(), "Tamil translations file missing"

    with open(en_path, "r", encoding="utf-8") as f:
        en = json.load(f)
    with open(ta_path, "r", encoding="utf-8") as f:
        ta = json.load(f)

    # Verify top-level sections match
    top_keys = ["brand", "nav", "form", "results", "market", "weather", "status"]
    for k in top_keys:
        assert k in en, f"Missing section '{k}' in en.json"
        assert k in ta, f"Missing section '{k}' in ta.json"

    # Verify market keys
    market_keys = [
        "title", "filter_crop", "filter_district", "period_this_week",
        "period_this_month", "period_last_3_months", "period_last_6_months",
        "period_last_1_year", "trend_rising", "trend_stable", "trend_falling", "disclaimer"
    ]
    for mk in market_keys:
        assert mk in en["market"], f"Missing market key '{mk}' in en.json"
        assert mk in ta["market"], f"Missing market key '{mk}' in ta.json"
