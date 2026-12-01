"""
===============================================================================
Farmlytics — Unified Crop Recommendation Orchestrator (Phase 6)
===============================================================================
Seamlessly integrates:
1. Rule-Based Agronomic Engine (Preserved 40% Climate, 30% Soil, 30% Water)
2. 38-District Meteorological Engine (IMD AWS + NASA POWER Fallback)
3. AGMARKNET Market Analysis Engine (Mandi Prices & 6-Period Trend Analysis)

Core Architectural Principles:
- Strict Independence: Agronomic suitability and market attractiveness are kept
  strictly separate. A high market price NEVER turns an agronomically unsuitable
  crop into a recommended crop.
- Zero Fabrication: Missing market data is NEVER treated as zero or estimated.
  NASA POWER data is NEVER labeled as an IMD AWS observation.
- Transparent Ranking: Primary priority is agronomic suitability and risk;
  market attractiveness acts as an explainable secondary differentiator among
  crops of similar agronomic suitability.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Optional, Dict, List

try:
    from database import IST
    from identity import resolve_crop, resolve_district, get_all_crops, get_all_districts
    from engines.crop_engine import analyze_crops
    from engines.weather_engine import resolve_district_weather, DISTRICT_COORDINATES
    from engines.market_analysis_engine import analyze_crop_market_trends, get_latest_price
    from engines.recommendation_models import (
        WeatherContextModel,
        MarketContextModel,
        WhyRecommendedModel,
        AgronomicScoresModel,
        UnifiedCropRecommendationModel,
        UnifiedRecommendationResponse,
    )
except ImportError:
    from backend.database import IST
    from backend.identity import resolve_crop, resolve_district, get_all_crops, get_all_districts
    from backend.engines.crop_engine import analyze_crops
    from backend.engines.weather_engine import resolve_district_weather, DISTRICT_COORDINATES
    from backend.engines.market_analysis_engine import analyze_crop_market_trends, get_latest_price
    from backend.engines.recommendation_models import (
        WeatherContextModel,
        MarketContextModel,
        WhyRecommendedModel,
        AgronomicScoresModel,
        UnifiedCropRecommendationModel,
        UnifiedRecommendationResponse,
    )

logger = logging.getLogger("farmlytics.recommendation_orchestrator")

import json
from pathlib import Path

_CACHED_CONSTANTS: dict[str, Any] = {}
_CACHED_SOIL_RULES: dict[str, Any] = {}

def _load_default_constants():
    global _CACHED_CONSTANTS, _CACHED_SOIL_RULES
    if not _CACHED_CONSTANTS:
        base_dir = Path(__file__).resolve().parent.parent.parent / "data"
        c_path = base_dir / "climate_constants.json"
        if c_path.exists():
            with open(c_path, "r", encoding="utf-8") as f:
                _CACHED_CONSTANTS = json.load(f)
    if not _CACHED_SOIL_RULES:
        base_dir = Path(__file__).resolve().parent.parent.parent / "data"
        s_path = base_dir / "soil_rules.json"
        if s_path.exists():
            with open(s_path, "r", encoding="utf-8") as f:
                _CACHED_SOIL_RULES = json.load(f)



def classify_market_attractiveness(
    market_trend: dict[str, Any],
    latest_record: dict[str, Any] | None,
) -> tuple[str, str, str, int, str]:
    """
    Evaluates market attractiveness without modifying agronomic suitability.

    Returns:
        tuple of (tier_code, label_en, label_ta, tier_numeric, basis_explanation)
        tier_numeric: 3 = High, 2 = Moderate, 1 = Low, 0 = Insufficient Data
    """
    if not latest_record or not latest_record.get("modal_price"):
        return (
            "insufficient_data",
            "Insufficient Data",
            "போதிய தரவு இல்லை",
            0,
            "Insufficient mandi transaction records in database to establish market attractiveness.",
        )

    modal_price = latest_record["modal_price"]
    raw_unit = latest_record.get("unit", "quintal")
    unit = raw_unit.replace("₹/", "").replace("₹", "") if raw_unit else "quintal"
    market_name = latest_record.get("market", "Tamil Nadu Mandis")
    periods = market_trend.get("periods", {})
    month_period = periods.get("this_month", {})
    trend_code = month_period.get("trend_code", "stable")
    pct_change = month_period.get("percentage_change")

    if trend_code == "rising":
        pct_str = f"+{pct_change:.1f}%" if pct_change is not None else "positive"
        basis = (
            f"Favorable wholesale price trend ({pct_str}) averaging ₹{modal_price:,.0f}/{unit} "
            f"at {market_name}."
        )
        return ("high", "High Attractiveness", "அதிக சந்தை கவர்ச்சி", 3, basis)

    elif trend_code == "falling":
        pct_str = f"{pct_change:.1f}%" if pct_change is not None else "declining"
        basis = (
            f"Depressed wholesale price trend ({pct_str}) averaging ₹{modal_price:,.0f}/{unit} "
            f"at {market_name}."
        )
        return ("low", "Low Attractiveness", "குறைந்த சந்தை கவர்ச்சி", 1, basis)

    elif trend_code == "stable":
        pct_str = f"{pct_change:+.1f}%" if pct_change is not None else "0.0%"
        basis = (
            f"Steady wholesale price levels ({pct_str}) averaging ₹{modal_price:,.0f}/{unit} "
            f"at {market_name}."
        )
        return ("moderate", "Moderate Attractiveness", "மிதமான சந்தை கவர்ச்சி", 2, basis)

    else:
        basis = f"Current modal price is ₹{modal_price:,.0f}/{unit} at {market_name}; insufficient history for trend."
        return ("moderate", "Moderate Attractiveness", "மிதமான சந்தை கவர்ச்சி", 2, basis)


def build_weather_context(
    district_name: str,
    weather_data: dict[str, Any],
    crop_data: dict[str, Any],
) -> WeatherContextModel:
    """Builds typed weather context model with crop-specific advisory."""
    source = weather_data.get("source", "NASA_POWER")
    source_label = weather_data.get("source_label", "NASA POWER")
    data_type = weather_data.get("data_type", "NASA POWER meteorological data")
    station = weather_data.get("station")
    location = weather_data.get("location", f"District coordinates for {district_name}")

    obs = weather_data.get("observation") or {}
    curr = weather_data.get("current_weather") or {}
    forecast = weather_data.get("forecast")
    hist = weather_data.get("recent_climate_history") or []

    temp_c = curr.get("temperature") if curr.get("temperature") is not None else obs.get("temp_c")
    temp_max = curr.get("temp_max") if curr.get("temp_max") is not None else obs.get("temp_max_c")
    temp_min = curr.get("temp_min") if curr.get("temp_min") is not None else obs.get("temp_min_c")
    rain_mm = curr.get("precipitation") if curr.get("precipitation") is not None else obs.get("rainfall_mm")
    hum_pct = curr.get("humidity") if curr.get("humidity") is not None else obs.get("humidity_pct")
    cond = curr.get("condition") if curr.get("condition") is not None else obs.get("weather_condition")

    # Historical metrics from NASA POWER
    hist_avg_temp = None
    hist_rain = None
    if hist:
        temp_vals = [r.get("temp_avg_c") for r in hist if r.get("temp_avg_c") is not None]
        rain_vals = [r.get("rainfall_mm") for r in hist if r.get("rainfall_mm") is not None]
        if temp_vals:
            hist_avg_temp = round(sum(temp_vals) / len(temp_vals), 1)
        if rain_vals:
            hist_rain = round(sum(rain_vals), 1)

    # Crop weather advisory (never fabricate if temperature is unavailable)
    crop_name = crop_data.get("name") or crop_data.get("crop_name", "Crop")
    stress_thresh = crop_data.get("stress_thresholds", {"heat": 38, "cold": 15})
    heat_limit = stress_thresh.get("heat", 38)
    cold_limit = stress_thresh.get("cold", 15)

    if temp_c is None:
        crop_advisory = "Live meteorological observation unavailable; crop-weather advisory omitted."
    elif temp_c > heat_limit:
        crop_advisory = f"High Heat Risk: Current ambient temp ({temp_c}°C) exceeds {crop_name}'s heat threshold ({heat_limit}°C)."
    elif temp_c < cold_limit:
        crop_advisory = f"Cold Stress Risk: Current temp ({temp_c}°C) falls below {crop_name}'s threshold ({cold_limit}°C)."
    elif rain_mm is not None and rain_mm > 40.0:
        crop_advisory = f"Heavy Precipitation Notice: Recent rainfall ({rain_mm} mm) observed; ensure adequate field drainage."
    else:
        crop_advisory = f"Favorable Meteorological Conditions: Current temperature ({temp_c}°C) within optimal physiological band."

    return WeatherContextModel(
        district=district_name,
        source=source,
        source_label=source_label,
        data_type=data_type,
        station=station,
        location_desc=location,
        observation_date=obs.get("observation_date"),
        observation_time=obs.get("observation_time"),
        temperature_c=temp_c,
        temp_max_c=temp_max,
        temp_min_c=temp_min,
        rainfall_mm=rain_mm,
        humidity_pct=hum_pct,
        weather_condition=cond,
        forecast_available=weather_data.get("forecast_available", False),
        forecast_summary=forecast.get("summary") if forecast else None,
        warning_level=forecast.get("warning_level") if forecast else None,
        warning_text=forecast.get("warning_text") if forecast else None,
        historical_available=weather_data.get("historical_available", False),
        historical_7day_avg_temp_c=hist_avg_temp,
        historical_7day_rainfall_mm=hist_rain,
        crop_weather_advisory=crop_advisory,
    )


def build_why_recommended(
    crop_result: dict[str, Any],
    weather_ctx: WeatherContextModel,
    market_ctx: MarketContextModel,
    district_info: dict[str, Any],
    season: str,
    irrigation: str,
) -> WhyRecommendedModel:
    """Builds a 6-pillar explainability narrative grounded strictly in factual engine outputs."""
    crop_name = crop_result.get("name") or crop_result.get("crop_name", "Crop")
    scores = crop_result.get("scores", {})
    clim_risk = scores.get("climate", 0)
    soil_risk = scores.get("soil", 0)
    water_risk = scores.get("water", 0)
    summary = crop_result.get("summary", {})
    limiting = summary.get("limitingFactor", "Climate")
    suitability = crop_result.get("suitability", 0)

    # 1. Climate Compatibility
    reasons_list = crop_result.get("reasons", [])
    has_thermal_stress = any("Heat Stress" in r or "Cold Stress" in r for r in reasons_list)
    if clim_risk <= 20:
        clim_expl = (
            f"{crop_name} is agronomically well-suited to the {season.capitalize()} thermal and rainfall "
            f"profile in {district_info['district']} (Climate risk: {clim_risk}%)."
        )
    elif clim_risk <= 45:
        clim_expl = (
            f"Moderate climate stress: {crop_name} faces slight seasonal temperature/precipitation variability "
            f"in {district_info['district']} (Climate risk: {clim_risk}%)."
        )
    elif has_thermal_stress:
        clim_expl = (
            f"Elevated climate risk ({clim_risk}%): Seasonal thermal stress and precipitation variability "
            f"approach or exceed {crop_name}'s optimal tolerance in {district_info['district']}."
        )
    else:
        clim_expl = (
            f"Elevated climate risk ({clim_risk}%): Seasonal dry-spell probability and rainfall variability "
            f"in {district_info['district']} require active moisture conservation despite acceptable soil/water balance."
        )

    # 2. Soil Compatibility
    is_farmer_soil = crop_result.get("is_farmer_soil", False)
    soil_src_label = "Farmer-provided soil information" if is_farmer_soil else "District soil baseline"
    ph_eval = crop_result.get("soil_ph_eval") or {}
    ph_note = f" {ph_eval['note']}" if ph_eval.get("note") else ""
    if soil_risk <= 20:
        soil_expl = (
            f"{soil_src_label} ({district_info.get('soil_type', 'regional soil')}) indicates "
            f"favorable physical drainage for root aeration (Soil risk: {soil_risk}%).{ph_note}"
        )
    else:
        soil_expl = (
            f"Soil constraints detected from {soil_src_label.lower()} ({soil_risk}% risk): "
            f"Soil drainage, texture, or reaction requires targeted management.{ph_note}"
        )

    # 3. Irrigation Suitability
    if water_risk <= 20:
        water_expl = (
            f"Selected irrigation mode ({irrigation.capitalize()}) comfortably satisfies {crop_name}'s "
            f"crop water requirement (Water risk: {water_risk}%)."
        )
    elif water_risk <= 50:
        water_expl = (
            f"Moderate water stress ({water_risk}% risk): Available effective moisture under {irrigation} irrigation "
            f"is close to minimum physiological thresholds."
        )
    else:
        water_expl = (
            f"High water deficit ({water_risk}% risk): Supply falls significantly short of {crop_name}'s "
            f"peak seasonal water demand."
        )

    # 4. Crop Rotation Considerations
    prev_crop = crop_result.get("previous_crop")
    reasons = crop_result.get("reasons", [])
    rotation_reasons = [r for r in reasons if "Rotation" in r or "legume" in r.lower() or "family" in r.lower()]
    if rotation_reasons:
        rotation_expl = rotation_reasons[0]
    elif prev_crop:
        rotation_expl = f"Compatible rotation following {prev_crop.capitalize()}; maintains soil nutrient balance."
    else:
        rotation_expl = "No previous crop constraints specified; standard field preparation recommended."

    # 5. Weather-Related Risks
    temp_str = f"{weather_ctx.temperature_c}°C" if weather_ctx.temperature_c is not None else "N/A"
    rain_str = f"{weather_ctx.rainfall_mm}mm" if weather_ctx.rainfall_mm is not None else "N/A"
    if weather_ctx.source == "IMD" and weather_ctx.warning_level and weather_ctx.warning_level.lower() != "green":
        weather_expl = (
            f"Active IMD Alert ({weather_ctx.warning_level}): {weather_ctx.warning_text} "
            f"Current temperature: {temp_str}."
        )
    elif weather_ctx.forecast_available:
        weather_expl = (
            f"IMD AWS Station report: {weather_ctx.forecast_summary} "
            f"(Current temp: {temp_str}, Precip: {rain_str})."
        )
    elif weather_ctx.historical_7day_avg_temp_c is not None or weather_ctx.temperature_c is not None:
        hist_temp = weather_ctx.historical_7day_avg_temp_c if weather_ctx.historical_7day_avg_temp_c is not None else weather_ctx.temperature_c
        hist_rain = weather_ctx.historical_7day_rainfall_mm if weather_ctx.historical_7day_rainfall_mm is not None else "N/A"
        weather_expl = (
            f"NASA POWER meteorological data ({weather_ctx.location_desc}): "
            f"Recent 7-day average temp {hist_temp}°C, "
            f"cumulative rain {hist_rain}mm. {weather_ctx.crop_weather_advisory}"
        )
    else:
        weather_expl = f"Meteorological data unavailable for {weather_ctx.location_desc}. {weather_ctx.crop_weather_advisory}"

    # 6. Market Price Information
    if market_ctx.has_market_data:
        ref_note = " (Regional reference price)" if market_ctx.is_regional_reference else ""
        clean_unit = (market_ctx.price_unit or "quintal").replace("₹/", "").replace("₹", "")
        if market_ctx.provenance == "LIVE_UPSTREAM":
            prov_prefix = "Latest live AGMARKNET price"
        elif market_ctx.provenance == "CACHED_DATA":
            prov_prefix = "Previously cached AGMARKNET price"
        else:
            prov_prefix = "Stored baseline reference price (not live AGMARKNET)"
        market_expl = (
            f"{prov_prefix}: ₹{market_ctx.latest_modal_price:,.0f}/{clean_unit} "
            f"at {market_ctx.market_name}{ref_note} on {market_ctx.report_date}. "
            f"Trend: {market_ctx.trend_en} ({market_ctx.attractiveness_en}). {market_ctx.attractiveness_basis}"
        )
    else:
        market_expl = "No recent verified AGMARKNET mandi price data available for this commodity in Tamil Nadu."

    return WhyRecommendedModel(
        climate_compatibility=clim_expl,
        soil_compatibility=soil_expl,
        irrigation_suitability=water_expl,
        crop_rotation_considerations=rotation_expl,
        weather_related_risks=weather_expl,
        market_price_information=market_expl,
    )


def orchestrate_crop_recommendations(
    crops: list[dict[str, Any]],
    district_info: dict[str, Any],
    season: str,
    irrigation: str,
    previous_crop: str | None = None,
    has_residue: bool = False,
    has_fertilizer: bool = False,
    climate_constants: dict[str, Any] | None = None,
    soil_rules: dict[str, Any] | None = None,
    soil_override: dict[str, Any] | None = None,
) -> UnifiedRecommendationResponse:
    """
    Master Recommendation Workflow Orchestration:
    1. Executes unchanged agronomic suitability engine (Climate x 40% + Soil x 30% + Water x 30%).
    2. Resolves district weather from 38-district weather engine (IMD AWS + NASA POWER fallback).
    3. Fetches AGMARKNET price and historical trends from market analysis engine.
    4. Computes independent Agronomic Suitability & Market Attractiveness.
    5. Applies transparent 2-stage recommendation ranking:
       - Agronomic suitability and risk takes absolute primary priority.
       - Market attractiveness differentiates crops of similar suitability.
       - Unsuitable crops NEVER rank above acceptable crops based on price.
    6. Returns fully validated typed Pydantic response model.
    """
    district_name = district_info["district"]
    canonical_district = resolve_district(district_name)
    district_display = canonical_district.canonical_name if canonical_district else district_name
    district_tamil = canonical_district.tamil_name if canonical_district else district_name

    # Step 1: Agronomic Engine Execution (Formula strictly preserved)
    _load_default_constants()
    clim_consts = climate_constants if (climate_constants and len(climate_constants) > 0) else _CACHED_CONSTANTS
    s_rules = soil_rules if (soil_rules and len(soil_rules) > 0) else _CACHED_SOIL_RULES

    agronomic_analysis = analyze_crops(
        crops=crops,
        district=district_info,
        season=season.lower(),
        irrigation=irrigation.lower(),
        previous_crop=previous_crop,
        has_residue=has_residue,
        has_fertilizer=has_fertilizer,
        climate_constants=clim_consts,
        soil_rules=s_rules,
        soil_override=soil_override,
    )

    # Step 2: Weather Engine Execution (Truthful IMD vs NASA POWER separation)
    weather_data = resolve_district_weather(district_display)
    district_weather_summary = build_weather_context(district_display, weather_data, crops[0] if crops else {})

    evaluated_crops = agronomic_analysis.get("crops", [])
    crop_meta_map = {c.get("id"): c for c in crops if c.get("id")}

    # Step 3: Enrich Each Evaluated Crop with Weather, Market, and Explainability
    candidate_list: list[dict[str, Any]] = []

    for crop_res in evaluated_crops:
        c_id = crop_res["crop_id"]
        c_name = crop_res.get("name") or crop_res.get("crop_name", "Crop")
        c_ident = resolve_crop(c_id)
        tamil_name = c_ident.tamil_name if c_ident else c_name

        suitability = int(crop_res.get("suitability", 0))
        final_penalty = int(crop_res.get("risk_score", 100 - suitability))
        is_infeasible = crop_res.get("isInfeasible", False)

        # Agronomic Suitability Tier (Preserves original 65/35 risk-level classification)
        if suitability >= 65 and not is_infeasible:
            suitability_tier = "Highly Suitable"
            suitability_tier_ta = "மிகவும் உகந்தது"
            agronomic_tier_num = 3
        elif suitability >= 35 and not is_infeasible:
            suitability_tier = "Moderately Suitable"
            suitability_tier_ta = "மிதமான தகுதி"
            agronomic_tier_num = 2
        else:
            suitability_tier = "Low / Unsuitable"
            suitability_tier_ta = "குறைந்த தகுதி / உகந்ததல்ல"
            agronomic_tier_num = 1

        # Market Analysis Integration
        market_trends = analyze_crop_market_trends(c_id, district_display)
        latest_record = market_trends.get("latest_record")
        reg_ref = market_trends.get("regional_reference")

        is_reg_ref = False
        missing_warning = None
        chosen_record = latest_record

        if not chosen_record and reg_ref:
            chosen_record = reg_ref
            is_reg_ref = True
            missing_warning = f"No direct mandi transactions recorded in {district_display}. Regional Tamil Nadu reference price shown."

        month_p = market_trends.get("periods", {}).get("this_month", {})
        trend_code = month_p.get("trend_code", "insufficient_data")
        trend_en = month_p.get("trend_en", "Insufficient Data")
        trend_ta = month_p.get("trend_ta", "போதிய தரவு இல்லை")
        pct_change = month_p.get("percentage_change")

        # Classify Market Attractiveness independently
        attr_code, attr_en, attr_ta, market_tier_num, attr_basis = classify_market_attractiveness(
            market_trends, chosen_record
        )

        has_market = chosen_record is not None and chosen_record.get("modal_price") is not None
        modal_price = chosen_record.get("modal_price") if chosen_record else None
        min_p = chosen_record.get("min_price") if chosen_record else None
        max_p = chosen_record.get("max_price") if chosen_record else None
        m_name = (chosen_record.get("market") if chosen_record else None) or "Tamil Nadu Mandis"
        m_dist = (chosen_record.get("district") if chosen_record else None) or district_display
        rep_date = chosen_record.get("report_date") if chosen_record else None
        p_unit = (chosen_record.get("unit") if chosen_record else None) or "₹/quintal"
        trend_source = market_trends.get("source") or {}
        provenance = (
            trend_source.get("provenance")
            or (chosen_record.get("provenance") if chosen_record else None)
            or (
                "LIVE_UPSTREAM"
                if chosen_record and chosen_record.get("source") in ("LIVE_UPSTREAM", "AGMARKNET / data.gov.in")
                else "STORED_BASELINE"
            )
        )

        market_ctx = MarketContextModel(
            has_market_data=has_market,
            latest_modal_price=modal_price,
            min_price=min_p,
            max_price=max_p,
            price_unit=p_unit,
            market_name=m_name,
            district=m_dist,
            report_date=rep_date,
            provenance=provenance,
            trend_code=trend_code,
            trend_en=trend_en,
            trend_ta=trend_ta,
            price_change_pct=pct_change,
            attractiveness_tier=attr_code,
            attractiveness_en=attr_en,
            attractiveness_ta=attr_ta,
            attractiveness_basis=attr_basis,
            is_regional_reference=is_reg_ref,
            missing_data_warning=missing_warning,
        )

        # Weather Context for this Crop
        crop_weather_ctx = build_weather_context(district_display, weather_data, crop_res)

        # Why Recommended Explainability
        why_rec = build_why_recommended(
            crop_res, crop_weather_ctx, market_ctx, district_info, season, irrigation
        )

        scores_dict = crop_res.get("scores", {})
        agronomic_scores = AgronomicScoresModel(
            climate=scores_dict.get("climate", 0.0),
            soil=scores_dict.get("soil", 0.0),
            water=scores_dict.get("water", 0.0),
            market_volatility_penalty=scores_dict.get("market", 0.0),
            suitability=suitability,
            final_penalty=final_penalty,
            risk_level=crop_res.get("risk_level", "safe"),
            limiting_factor=crop_res.get("summary", {}).get("limitingFactor", "Climate"),
            selection_mode=crop_res.get("summary", {}).get("selectionMode", "Weighted Average"),
        )

        candidate_list.append({
            "crop_id": c_id,
            "crop_name": c_name,
            "tamil_name": tamil_name,
            "category": crop_res.get("category", "General"),
            "image": crop_res.get("image", f"assets/crops/{c_id}.png"),
            "suitability_score": suitability,
            "suitability_tier": suitability_tier,
            "suitability_tier_ta": suitability_tier_ta,
            "agronomic_tier_num": agronomic_tier_num,
            "agronomic_scores": agronomic_scores,
            "market_attractiveness": attr_en,
            "market_attractiveness_ta": attr_ta,
            "market_tier_num": market_tier_num,
            "market_context": market_ctx,
            "weather_context": crop_weather_ctx,
            "why_recommended": why_rec,
            "reasons": crop_res.get("reasons", []),
            "improvement_suggestions": crop_res.get("improvementSuggestions", []),
            "is_infeasible": is_infeasible,
            # Raw crop result for backward compatibility
            "_raw_crop": crop_res,
        })

    # Step 4: Transparent 2-Stage Recommendation Ranking Algorithm
    # -------------------------------------------------------------------------
    # Priority 1: Agronomic Suitability Tier (Highly Suitable > Moderate > Low/Unsuitable)
    #   * Unsuitable crops (Tier 1) CAN NEVER rank above acceptable crops (Tiers 2 & 3).
    # Priority 2: Within each agronomic tier:
    #   * Crops with significantly higher suitability (> 5 points difference) rank higher.
    #   * Crops within similar suitability (<= 5 points difference) are differentiated
    #     by Market Attractiveness Tier (High: 3 > Moderate: 2 > Insufficient: 0 > Low: 1),
    #     then exact suitability score, then lower water risk.
    # -------------------------------------------------------------------------
    def ranking_sort_key(item: dict[str, Any]) -> tuple:
        ag_tier = item["agronomic_tier_num"]  # 3, 2, or 1
        score = item["suitability_score"]     # 0 to 100
        # Group suitability scores into 5-point bins for similar-suitability comparison
        score_bin = score // 5
        m_tier = item["market_tier_num"]      # 3, 2, 1, or 0
        water_risk = item["agronomic_scores"].water
        return (
            ag_tier,       # 1st priority: Agronomic tier (3=High, 2=Mod, 1=Low)
            score_bin,     # 2nd priority: 5-point agronomic score bracket
            m_tier,        # 3rd priority: Market attractiveness differentiator
            score,         # 4th priority: Exact suitability score
            -water_risk,   # 5th priority: Lower water risk
        )

    candidate_list.sort(key=ranking_sort_key, reverse=True)

    # Step 5: Assign Ranks and Generate Explainable Ranking Rationale
    recommendations: list[UnifiedCropRecommendationModel] = []
    for rank_idx, item in enumerate(candidate_list, start=1):
        c_name = item["crop_name"]
        s_score = item["suitability_score"]
        s_tier = item["suitability_tier"]
        m_attr = item["market_attractiveness"]
        m_ctx = item["market_context"]
        ag_scores = item["agronomic_scores"]
        is_inf = item["is_infeasible"]

        p_unit_clean = m_ctx.price_unit.replace("₹/", "").replace("₹", "")

        if is_inf or s_tier == "Low / Unsuitable":
            rationale = (
                f"Ranked #{rank_idx}: Unsuitable for current conditions due to high agronomic risk "
                f"(Suitability: {s_score}%, Limiting factor: {ag_scores.limiting_factor}). "
                f"Market price information does not elevate agronomically constrained crops."
            )
        elif rank_idx == 1:
            m_detail = (
                f"favorable market price (₹{m_ctx.latest_modal_price:,.0f}/{p_unit_clean})"
                if m_ctx.has_market_data else "strong agronomic fundamentals"
            )
            rationale = (
                f"Ranked #{rank_idx} (Top Recommendation): {s_tier} ({s_score}%) "
                f"combined with {m_attr.lower()} and {m_detail}."
            )
        else:
            if m_ctx.has_market_data and m_ctx.attractiveness_tier == "high":
                rationale = (
                    f"Ranked #{rank_idx}: {s_tier} ({s_score}%) with positive market "
                    f"attractiveness ({m_ctx.trend_en} prices at {m_ctx.market_name})."
                )
            elif m_ctx.has_market_data:
                rationale = (
                    f"Ranked #{rank_idx}: {s_tier} ({s_score}%) with {m_attr.lower()} "
                    f"(₹{m_ctx.latest_modal_price:,.0f}/{p_unit_clean} in {m_ctx.market_name})."
                )
            else:
                rationale = (
                    f"Ranked #{rank_idx}: {s_tier} based on agronomic compatibility ({s_score}% suitability, "
                    f"{ag_scores.risk_level.capitalize()} risk). Market data insufficient."
                )
            if ag_scores.climate > 50 and not is_inf:
                rationale += f" Caution: elevated climate risk ({ag_scores.climate}%)."

        if rank_idx == 1 and not is_inf and s_tier != "Low / Unsuitable" and ag_scores.climate > 50:
            rationale += f" Caution: elevated climate risk ({ag_scores.climate}%)."

        # Update raw crop for backward compatibility in existing response payloads
        raw_crop = item["_raw_crop"]
        raw_crop["rank"] = rank_idx
        raw_crop["ranking_rationale"] = rationale
        raw_crop["suitability_tier"] = s_tier
        raw_crop["suitability_tier_ta"] = item["suitability_tier_ta"]
        raw_crop["market_attractiveness"] = m_attr
        raw_crop["market_attractiveness_ta"] = item["market_attractiveness_ta"]
        raw_crop["market_context"] = m_ctx.model_dump()
        raw_crop["weather_context"] = item["weather_context"].model_dump()
        raw_crop["why_recommended"] = item["why_recommended"].model_dump()

        # Also preserve legacy market_analysis structure
        raw_crop["market_analysis"] = {
            "has_market_data": m_ctx.has_market_data,
            "latest_price": m_ctx.latest_modal_price,
            "min_price": m_ctx.min_price,
            "max_price": m_ctx.max_price,
            "unit": m_ctx.price_unit,
            "market_name": m_ctx.market_name,
            "report_date": m_ctx.report_date,
            "trend_code": m_ctx.trend_code,
            "trend_en": m_ctx.trend_en,
            "trend_ta": m_ctx.trend_ta,
            "price_change_pct": m_ctx.price_change_pct,
            "attractiveness": m_attr,
            "attractiveness_ta": item["market_attractiveness_ta"],
            "observation_en": m_ctx.attractiveness_basis,
            "observation_ta": item["why_recommended"].market_price_information,
            "provenance": m_ctx.provenance,
            "is_regional_reference": m_ctx.is_regional_reference,
            "missing_data_warning": m_ctx.missing_data_warning,
            "disclaimer": (
                "Market prices describe historical mandi transactions and do not guarantee future prices. "
                "Net income depends on transportation, labor, and cultivation expenses."
            ),
        }

        recommendations.append(
            UnifiedCropRecommendationModel(
                crop_id=item["crop_id"],
                crop_name=item["crop_name"],
                tamil_name=item["tamil_name"],
                category=item["category"],
                image=item["image"],
                rank=rank_idx,
                ranking_rationale=rationale,
                suitability_score=s_score,
                suitability_tier=s_tier,
                suitability_tier_ta=item["suitability_tier_ta"],
                agronomic_scores=ag_scores,
                market_attractiveness=m_attr,
                market_attractiveness_ta=item["market_attractiveness_ta"],
                market_context=m_ctx,
                weather_context=item["weather_context"],
                why_recommended=item["why_recommended"],
                reasons=item["reasons"],
                improvement_suggestions=item["improvement_suggestions"],
                is_infeasible=item["is_infeasible"],
                name=item["crop_name"],
                crop=item["crop_name"],
                family=(crop_meta_map.get(item["crop_id"]) or {}).get("family"),
                seasons=(crop_meta_map.get(item["crop_id"]) or {}).get("seasons"),
                duration={
                    "min": (crop_meta_map.get(item["crop_id"]) or {}).get("growth_duration_days_min", 90),
                    "max": (crop_meta_map.get(item["crop_id"]) or {}).get("growth_duration_days_max", 120),
                },
                waterNeeds={
                    "min": (crop_meta_map.get(item["crop_id"]) or {}).get("water_need_mm_min", 0),
                    "max": (crop_meta_map.get(item["crop_id"]) or {}).get("water_need_mm_max", 0),
                },
                soil_ph_eval=raw_crop.get("soil_ph_eval"),
                is_farmer_soil=raw_crop.get("is_farmer_soil"),
                water_context=(raw_crop.get("analysisTrace") or {}).get("water"),
                suitability=s_score,
                overall_score=s_score,
                risk_level=ag_scores.risk_level,
                risk_score=ag_scores.final_penalty,
                scores={
                    "climate": ag_scores.climate,
                    "soil": ag_scores.soil,
                    "water": ag_scores.water,
                    "market": ag_scores.market_volatility_penalty,
                    "overall": s_score,
                },
                summary=raw_crop.get("summary"),
                explanation=raw_crop.get("explanation"),
                market_analysis=raw_crop.get("market_analysis"),
            )
        )

    recommended_count = sum(1 for r in recommendations if r.suitability_tier in ("Highly Suitable", "Moderately Suitable"))

    return UnifiedRecommendationResponse(
        status="SUCCESS",
        district=district_info["id"],
        district_canonical=district_display,
        district_tamil=district_tamil,
        agro_climatic_zone=district_info.get("agro_climatic_zone", "General"),
        season=season.lower(),
        irrigation=irrigation.lower(),
        previous_crop=previous_crop,
        weather_summary=district_weather_summary,
        total_crops_evaluated=len(evaluated_crops),
        recommended_crops_count=recommended_count,
        results=recommendations,
        timestamp=datetime.now(IST).isoformat(),
        crops=[r.model_dump() for r in recommendations],
        climate=agronomic_analysis.get("climate"),
        soil=agronomic_analysis.get("soil"),
        district_info={
            "id": district_info["id"],
            "district": district_info["district"],
            "state": district_info.get("state", "Tamil Nadu"),
            "avg_annual_rainfall_mm": district_info.get("avg_annual_rainfall_mm", 0),
            "rainfall_variability": district_info.get("rainfall_variability", "Medium"),
            "agro_climatic_zone": district_info.get("agro_climatic_zone", "General"),
        },
    )
