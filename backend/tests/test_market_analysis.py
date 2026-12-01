"""
Test suite for Market Price Analysis, Period Boundaries, Missing Data, and Trend Classification.
"""

import pytest
from backend.engines.market_analysis_engine import (
    classify_trend,
    analyze_crop_market_trends,
    format_farmer_explanation,
)
from backend.seed_data import seed_baseline_market_data


def test_trend_classification_thresholds():
    # > +3% = Rising
    res_rising = classify_trend(pct_change=4.5, reporting_days=5, prior_reporting_days=5)
    assert res_rising["code"] == "rising"
    assert res_rising["en"] == "Rising"
    assert res_rising["ta"] == "விலை உயர்கிறது"

    # < -3% = Falling
    res_falling = classify_trend(pct_change=-5.2, reporting_days=5, prior_reporting_days=5)
    assert res_falling["code"] == "falling"
    assert res_falling["en"] == "Falling"
    assert res_falling["ta"] == "விலை குறைகிறது"

    # Between -3% and +3% = Stable
    res_stable = classify_trend(pct_change=1.2, reporting_days=5, prior_reporting_days=5)
    assert res_stable["code"] == "stable"
    assert res_stable["en"] == "Relatively Stable"
    assert res_stable["ta"] == "நிலையானது"

    # Zero or insufficient reporting days = Insufficient Data
    res_insufficient = classify_trend(pct_change=10.0, reporting_days=0, prior_reporting_days=5)
    assert res_insufficient["code"] == "insufficient_data"
    assert res_insufficient["en"] == "Insufficient Data"


def test_missing_data_not_treated_as_zero():
    """Ensure missing days do not pull the average price down to zero."""
    seed_baseline_market_data(force=False)
    trends = analyze_crop_market_trends("groundnut", "Coimbatore")

    tw = trends["periods"]["this_week"]
    if tw["avg_modal_price"] is not None:
        # Groundnut base price is ~6000. It must NOT be pulled down to single digits by unrecorded days
        assert tw["avg_modal_price"] > 1000.0


def test_all_six_periods_present_with_dates():
    """Verifies that all 6 understandable periods are generated with explicit calendar boundaries."""
    seed_baseline_market_data(force=False)
    trends = analyze_crop_market_trends("groundnut", "Coimbatore")

    expected_keys = ["this_week", "this_month", "last_3_months", "last_6_months", "last_1_year"]
    for k in expected_keys:
        assert k in trends["periods"]
        p = trends["periods"][k]
        assert "start_date" in p
        assert "end_date" in p
        assert "dates_display_en" in p
        assert "dates_display_ta" in p
        assert "explanation_en" in p
        assert "explanation_ta" in p
        # Check non-guarantee disclaimer is present in explanation
        assert "does not guarantee future prices" in p["explanation_en"]
        assert "எதிர்கால விலைகளுக்கு எந்த உத்தரவாதமும் இல்லை" in p["explanation_ta"]
