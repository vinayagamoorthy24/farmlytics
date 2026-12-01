"""
===============================================================================
Farmlytics — Unified Crop Recommendation Pydantic Models (Phase 6)
===============================================================================
Defines typed schemas for the unified recommendation workflow that integrates:
1. Rule-based Agronomic Suitability Engine
2. Weather Engine (IMD AWS + NASA POWER Fallback across 38 districts)
3. AGMARKNET Market Analysis Engine
"""

from __future__ import annotations
from typing import Any, Optional, List, Dict
from pydantic import BaseModel, Field


class WeatherContextModel(BaseModel):
    """District meteorological intelligence attached to crop recommendations."""
    district: str
    source: str = Field(description="'IMD' or 'NASA_POWER'")
    source_label: str
    data_type: str = Field(description="'IMD AWS observation' or 'NASA POWER meteorological data'")
    station: Optional[str] = None
    location_desc: str
    observation_date: Optional[str] = None
    observation_time: Optional[str] = None
    temperature_c: Optional[float] = None
    temp_max_c: Optional[float] = None
    temp_min_c: Optional[float] = None
    rainfall_mm: Optional[float] = None
    humidity_pct: Optional[float] = None
    weather_condition: Optional[str] = None
    forecast_available: bool = False
    forecast_summary: Optional[str] = None
    warning_level: Optional[str] = None
    warning_text: Optional[str] = None
    historical_available: bool = False
    historical_7day_avg_temp_c: Optional[float] = None
    historical_7day_rainfall_mm: Optional[float] = None
    crop_weather_advisory: str


class MarketContextModel(BaseModel):
    """AGMARKNET price intelligence attached to crop recommendations."""
    has_market_data: bool
    latest_modal_price: Optional[float] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    price_unit: str = "₹/quintal"
    market_name: str
    district: str
    report_date: Optional[str] = None
    provenance: str = Field(description="'LIVE_UPSTREAM', 'CACHED_DATA', or 'STORED_BASELINE'")
    trend_code: str = Field(description="'rising', 'falling', 'stable', or 'insufficient_data'")
    trend_en: str
    trend_ta: str
    price_change_pct: Optional[float] = None
    attractiveness_tier: str = Field(description="'high', 'moderate', 'low', or 'insufficient_data'")
    attractiveness_en: str
    attractiveness_ta: str
    attractiveness_basis: str
    is_regional_reference: bool = False
    missing_data_warning: Optional[str] = None


class WhyRecommendedModel(BaseModel):
    """Transparent explainability narrative decomposing all decision dimensions."""
    climate_compatibility: str
    soil_compatibility: str
    irrigation_suitability: str
    crop_rotation_considerations: str
    weather_related_risks: str
    market_price_information: str


class AgronomicScoresModel(BaseModel):
    """Unchanged agronomic formula metrics (40% Climate, 30% Soil, 30% Water)."""
    climate: float
    soil: float
    water: float
    market_volatility_penalty: float = 0.0
    suitability: int
    final_penalty: int
    risk_level: str
    limiting_factor: str
    selection_mode: str


class UnifiedCropRecommendationModel(BaseModel):
    """Complete unified crop recommendation object."""
    crop_id: str
    crop_name: str
    tamil_name: str
    category: str
    image: str
    rank: int
    ranking_rationale: str

    # 1. Independent Agronomic Suitability Assessment
    suitability_score: int
    suitability_tier: str = Field(description="'Highly Suitable', 'Moderately Suitable', or 'Low / Unsuitable'")
    suitability_tier_ta: str
    agronomic_scores: AgronomicScoresModel

    # 2. Independent Market Attractiveness Assessment
    market_attractiveness: str
    market_attractiveness_ta: str
    market_context: MarketContextModel

    # 3. Weather Integration
    weather_context: WeatherContextModel

    # 4. Transparent Explainability
    why_recommended: WhyRecommendedModel
    reasons: List[str]
    improvement_suggestions: List[str]

    # Status flag
    is_infeasible: bool = False

    # Backward compatibility attributes for existing frontend views and modals
    name: Optional[str] = None
    crop: Optional[str] = None
    family: Optional[str] = None
    seasons: Optional[List[str]] = None
    duration: Optional[Dict[str, int]] = None
    waterNeeds: Optional[Dict[str, float]] = None
    soil_ph_eval: Optional[Dict[str, Any]] = None
    is_farmer_soil: Optional[bool] = None
    water_context: Optional[Dict[str, Any]] = None
    suitability: Optional[int] = None
    overall_score: Optional[int] = None
    risk_level: Optional[str] = None
    risk_score: Optional[int] = None
    scores: Optional[Dict[str, Any]] = None
    summary: Optional[Dict[str, Any]] = None
    explanation: Optional[Dict[str, Any]] = None
    market_analysis: Optional[Dict[str, Any]] = None


class UnifiedRecommendationResponse(BaseModel):
    """Master response for unified crop recommendation workflow."""
    status: str = "SUCCESS"
    district: str
    district_canonical: str
    district_tamil: str
    agro_climatic_zone: str
    season: str
    irrigation: str
    previous_crop: Optional[str] = None
    weather_summary: WeatherContextModel
    total_crops_evaluated: int
    recommended_crops_count: int
    results: List[UnifiedCropRecommendationModel]
    timestamp: str

    # Backward compatibility fields
    crops: Optional[List[Dict[str, Any]]] = None
    climate: Optional[Dict[str, Any]] = None
    soil: Optional[Dict[str, Any]] = None
    district_info: Optional[Dict[str, Any]] = None
