"""
===============================================================================
AgroRisk Advisor (Farmlytics) — Main FastAPI Backend Application (v10.0)
===============================================================================
Upgraded with:
1. Automated Daily Synchronization at 06:00 AM IST (AGMARKNET, IMD, NASA POWER).
2. Decoupled Market Price & 6-Period Historical Trend Analysis (English & Tamil).
3. Real-time Weather Observations, Forecasts, and Severe Weather Warnings (IMD).
4. Protected Administrator Manual Synchronization Trigger.
5. Preserved Agronomic Scoring Formula & Explainable Decision Engine.
"""

from __future__ import annotations

import os
import sys
import json
import hmac
import math
import logging
import asyncio
import pathlib
from contextlib import asynccontextmanager
from typing import Any

# Step 1: Set up module search paths so imports work smoothly
BASE_DIR = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / ".env")
    load_dotenv(BASE_DIR.parent / ".env")
except ImportError:
    pass

from fastapi import FastAPI, HTTPException, Header, Query, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

# Import persistence, sync, and domain engines
from database import init_db, get_connection, IST
from seed_data import seed_baseline_market_data, seed_baseline_weather_data
from sync.sync_service import (
    run_full_synchronization,
    background_scheduler_loop,
    get_sync_status,
)
from engines.crop_engine import analyze_crops
from engines.recommendation_orchestrator import orchestrate_crop_recommendations
from engines.recommendation_models import UnifiedRecommendationResponse
from engines.market_analysis_engine import (
    analyze_crop_market_trends,
    get_latest_price,
    get_historical_price_series,
    get_market_health_status,
)
from engines.weather_engine import (
    resolve_district_weather,
    get_weather_coverage_diagnostics,
    IMD_AWS_STATIONS,
    DISTRICT_COORDINATES,
)
from identity import resolve_crop, resolve_district, get_all_crops, get_all_districts

# Step 2: Define file paths for datasets and frontend files
DATA_DIR = BASE_DIR.parent / "data"
FRONTEND_DIR = BASE_DIR.parent / "frontend"


# Step 3: Helper function to load JSON dataset files safely
def _load_json(filename: str) -> list[dict] | dict:
    filepath = DATA_DIR / filename
    if not filepath.exists():
        raise RuntimeError(f"Data file not found: {filepath}")
    with open(filepath, "r", encoding="utf-8") as fh:
        return json.load(fh)


# Load core datasets into memory
CROPS: list[dict] = _load_json("crops.json")
DISTRICTS: list[dict] = _load_json("districts.json")
CLIMATE_CONSTANTS: dict = _load_json("climate_constants.json")
SOIL_RULES: dict = _load_json("soil_rules.json")

DISTRICT_MAP = {d["id"]: d for d in DISTRICTS}
CROP_MAP = {c["id"]: c for c in CROPS}


def validate_api_key_configuration() -> dict[str, Any]:
    """
    Validates DATA_GOV_IN_API_KEY at startup and administrative diagnostic calls.
    Never exposes or logs secret credentials.
    """
    raw_key = os.getenv("DATA_GOV_IN_API_KEY", "").strip()
    if not raw_key:
        logging.warning(
            "[ADMIN_DIAGNOSTIC] DATA_GOV_IN_API_KEY is NOT set in environment. "
            "Operating in resilient fallback mode (serving verified local baseline cache). "
            "To activate live daily AGMARKNET synchronization, set DATA_GOV_IN_API_KEY in .env or environment."
        )
        return {
            "status": "MISSING",
            "api_key_configured": False,
            "key_preview": None,
            "key_length": 0,
            "provider": "AGMARKNET / data.gov.in",
            "resource_id": "9ef84268-d588-465a-a308-a864a43d0070",
            "endpoint": "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070",
            "message": "DATA_GOV_IN_API_KEY environment variable is not configured. Serving local cache baseline.",
        }

    placeholders = ["your_actual_key_here", "your_key", "dummy", "test_key", "placeholder", "xxx"]
    if any(p in raw_key.lower() for p in placeholders):
        logging.warning(
            "[ADMIN_DIAGNOSTIC] DATA_GOV_IN_API_KEY appears to contain placeholder text ('%s...'). "
            "Requests will be rejected by data.gov.in Tyk Gateway with HTTP 403 Forbidden.",
            raw_key[:8],
        )
        return {
            "status": "PLACEHOLDER",
            "api_key_configured": True,
            "key_preview": raw_key[:4] + "...[PLACEHOLDER]",
            "key_length": len(raw_key),
            "provider": "AGMARKNET / data.gov.in",
            "resource_id": "9ef84268-d588-465a-a308-a864a43d0070",
            "endpoint": "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070",
            "message": "DATA_GOV_IN_API_KEY is configured with a placeholder value. Please replace with your official key from data.gov.in.",
        }

    masked = raw_key[:4] + "..." + raw_key[-4:] if len(raw_key) >= 10 else "***"
    logging.info(
        "[ADMIN_DIAGNOSTIC] DATA_GOV_IN_API_KEY is configured (Key Preview: %s, Length: %d chars). Live AGMARKNET synchronization enabled.",
        masked,
        len(raw_key),
    )
    return {
        "status": "CONFIGURED",
        "api_key_configured": True,
        "key_preview": masked,
        "key_length": len(raw_key),
        "provider": "AGMARKNET / data.gov.in",
        "resource_id": "9ef84268-d588-465a-a308-a864a43d0070",
        "endpoint": "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070",
        "message": "DATA_GOV_IN_API_KEY is configured in backend environment. Live synchronization is active.",
    }


# Step 4: Lifespan Management (Startup and Shutdown)
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manages application startup and shutdown lifecycle:
    - Initializes SQLite schema and seeds baseline verified records.
    - Validates external API credentials and outputs administrative diagnostics.
    - Launches background scheduler for daily 06:00 AM IST execution.
    """
    # Startup actions
    init_db()
    seed_baseline_market_data(force=False)
    seed_baseline_weather_data()

    # Validate external API configuration at startup
    validate_api_key_configuration()

    # Start the in-process 06:00 AM IST background scheduler
    scheduler_task = asyncio.create_task(background_scheduler_loop())

    yield

    # Shutdown actions
    scheduler_task.cancel()
    try:
        await scheduler_task
    except asyncio.CancelledError:
        pass


# Step 5: Initialize the FastAPI Web Application
app = FastAPI(
    title="Farmlytics — Agricultural Decision Support & Market Advisory API",
    version="10.0.0",
    description=(
        "Rule-based agricultural decision support system with real-time AGMARKNET market prices, "
        "IMD weather forecasts, NASA POWER historical climate data, and 06:00 AM IST daily automation."
    ),
    lifespan=lifespan,
)

# Enable CORS (restricted by default to local origins; override via CORS_ORIGINS env var)
_DEFAULT_CORS_ORIGINS = "http://127.0.0.1:8000,http://localhost:8000"
_CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", _DEFAULT_CORS_ORIGINS).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_CORS_ORIGINS,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Admin-Token"],
)

_api_logger = logging.getLogger("farmlytics.api")


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Logs unexpected errors server-side and returns sanitized JSON without stack traces."""
    _api_logger.error("Unhandled exception on %s %s: %s", request.method, request.url.path, exc, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "status": "ERROR",
            "detail": "An internal server error occurred. Please try again later.",
        },
    )

# Development No-Cache Middleware: guarantees latest files are immediately served to browser
@app.middleware("http")
async def add_no_cache_headers(request, call_next):
    response = await call_next(request)
    path = request.url.path
    if (
        path.endswith((".js", ".css", ".html", ".json"))
        or path == "/"
        or path.startswith(("/services", "/models", "/translations", "/data"))
    ):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


# Step 6: Data Validation Schemas
_VALID_SEASONS = {"kharif", "rabi", "summer"}
_VALID_IRRIGATION_MODES = {"rainfed", "canal", "borewell"}
_VALID_SOIL_TEXTURES = {"loam", "clay", "sand"}
_VALID_SOIL_DRAINAGE = {"good": "Good", "moderate": "Moderate", "poor": "Poor"}
_VALID_SOIL_TYPES = {k.lower(): k for k in SOIL_RULES.get("soil_type_advice", {}).keys()}


class AnalyzeRequest(BaseModel):
    district: str
    season: str
    previous_crop: str | None = None
    irrigation: str
    has_residue: bool = False
    has_fertilizer: bool = False
    soil_type: str | None = None
    soil_texture: str | None = None
    soil_drainage: str | None = None
    soil_ph: float | None = Field(default=None, ge=0.0, le=14.0)

    @field_validator("district")
    @classmethod
    def _validate_district_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("District name must not be empty.")
        return cleaned

    @field_validator("season")
    @classmethod
    def _validate_season(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if cleaned not in _VALID_SEASONS:
            raise ValueError("Unsupported season. Expected one of: kharif, rabi, summer.")
        return cleaned

    @field_validator("irrigation")
    @classmethod
    def _validate_irrigation(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if cleaned not in _VALID_IRRIGATION_MODES:
            raise ValueError("Unsupported irrigation mode. Expected one of: rainfed, canal, borewell.")
        return cleaned

    @field_validator("soil_type")
    @classmethod
    def _validate_soil_type(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        canonical = _VALID_SOIL_TYPES.get(value.strip().lower())
        if not canonical:
            raise ValueError(f"Unsupported soil_type '{value}'.")
        return canonical

    @field_validator("soil_texture")
    @classmethod
    def _validate_soil_texture(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = value.strip().lower()
        if cleaned not in _VALID_SOIL_TEXTURES:
            raise ValueError("Unsupported soil_texture. Expected one of: loam, clay, sand.")
        return cleaned

    @field_validator("soil_drainage")
    @classmethod
    def _validate_soil_drainage(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        canonical = _VALID_SOIL_DRAINAGE.get(value.strip().lower())
        if not canonical:
            raise ValueError("Unsupported soil_drainage. Expected one of: Good, Moderate, Poor.")
        return canonical

    @field_validator("previous_crop")
    @classmethod
    def _validate_previous_crop(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if resolve_crop(cleaned) is None:
            raise ValueError(f"Unrecognized previous_crop '{value}'.")
        return cleaned

    @field_validator("soil_ph")
    @classmethod
    def _validate_soil_ph_finite(cls, value: float | None) -> float | None:
        if value is None:
            return None
        if not math.isfinite(value):
            raise ValueError("soil_ph must be a finite numeric value between 0 and 14.")
        return value


# Step 7: Core Agronomic & Metadata Endpoints (Preserved)
@app.get("/api/meta")
def get_meta():
    """Returns metadata options for populating select dropdowns."""
    return {
        "districts": [
            {
                "id": d["id"],
                "name": f"{d['district']} ({d['state']})",
                "state": d["state"],
                "rainfall": d["avg_annual_rainfall_mm"],
                "zone": d["agro_climatic_zone"],
            }
            for d in DISTRICTS
        ],
        "seasons": ["kharif", "rabi", "summer"],
        "irrigation_types": ["rainfed", "canal", "borewell"],
        "crops": [{"id": c["id"], "name": c["name"]} for c in CROPS],
    }


@app.post("/api/analyze")
def analyze(req: AnalyzeRequest):
    """
    POST Endpoint: Performs full crop risk analysis and recommendation.
    Preserves exact agronomic formula:
    Climate Risk x 40% + Soil Risk x 30% + Water Risk x 30% (+ Liebig Limiting Factor).
    Integrates weather intelligence (IMD AWS / NASA POWER) and AGMARKNET market analysis.
    """
    district_id = req.district.lower().replace(" ", "_")
    district_info = DISTRICT_MAP.get(district_id)
    if not district_info:
        raise HTTPException(status_code=404, detail=f"District not found in dataset: {req.district}")

    unified = orchestrate_crop_recommendations(
        crops=CROPS,
        district_info=district_info,
        season=req.season.lower(),
        irrigation=req.irrigation.lower(),
        previous_crop=req.previous_crop,
        has_residue=req.has_residue,
        has_fertilizer=req.has_fertilizer,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
        soil_override={
            "soil_type": req.soil_type,
            "soil_texture": req.soil_texture,
            "soil_drainage": req.soil_drainage,
            "soil_ph": req.soil_ph,
        },
    )
    return unified.model_dump()


@app.post("/api/recommendations", response_model=UnifiedRecommendationResponse)
def get_unified_recommendations(req: AnalyzeRequest):
    """
    POST Endpoint: Unified Crop Recommendation Engine (Phase 6).
    Returns strongly-typed Pydantic model integrating:
    1. Agronomic Suitability Engine (Unchanged 40/30/30 formula)
    2. Weather Engine (IMD AWS + NASA POWER Fallback across 38 districts)
    3. AGMARKNET Market Analysis Engine (Prices & 6-Period Trend Analysis)
    """
    district_id = req.district.lower().replace(" ", "_")
    district_info = DISTRICT_MAP.get(district_id)
    if not district_info:
        raise HTTPException(status_code=404, detail=f"District not found in dataset: {req.district}")

    return orchestrate_crop_recommendations(
        crops=CROPS,
        district_info=district_info,
        season=req.season.lower(),
        irrigation=req.irrigation.lower(),
        previous_crop=req.previous_crop,
        has_residue=req.has_residue,
        has_fertilizer=req.has_fertilizer,
        climate_constants=CLIMATE_CONSTANTS,
        soil_rules=SOIL_RULES,
        soil_override={
            "soil_type": req.soil_type,
            "soil_texture": req.soil_texture,
            "soil_drainage": req.soil_drainage,
            "soil_ph": req.soil_ph,
        },
    )


# Step 8: Market Analysis Endpoints
@app.get("/api/market/latest")
def get_market_latest(
    crop_id: str | None = None,
    district: str | None = None,
    market: str | None = None,
    limit: int = 50,
):
    """Retrieves latest available market price records with optional filtering."""
    with get_connection() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM market_prices WHERE 1=1"
        params: list[Any] = []

        if crop_id:
            query += " AND crop_id = ?"
            params.append(crop_id)
        if district:
            query += " AND LOWER(district) = LOWER(?)"
            params.append(district)
        if market:
            query += " AND LOWER(market) = LOWER(?)"
            params.append(market)

        query += " ORDER BY report_date DESC, id DESC LIMIT ?"
        params.append(min(100, max(1, limit)))

        cursor.execute(query, params)
        records = [dict(row) for row in cursor.fetchall()]
        return {"count": len(records), "records": records}


@app.get("/api/market/trends")
def get_market_trends(
    crop_id: str = Query(..., description="Crop identifier, e.g., 'black_gram' or 'groundnut'"),
    district: str | None = None,
    market: str | None = None,
):
    """
    Computes price trends across all 6 understandable periods:
    Latest Available Price, This Week (7d), This Month (MTD),
    Last 3 Months (90d), Last 6 Months (180d), Last 1 Year (365d).
    Robustly resolves aliases and guarantees crop identity parity.
    Returns standard HTTP status codes:
    - HTTP 404 for INVALID_CROP or INVALID_DISTRICT
    - HTTP 503 for DATA_SOURCE_UNAVAILABLE
    - HTTP 200 for NO_RECORDS, INSUFFICIENT_DATA, CACHED_DATA, DATA_AVAILABLE
    """
    trends = analyze_crop_market_trends(crop_id, district, market)
    status = trends.get("status")

    if status == "INVALID_CROP":
        return JSONResponse(status_code=404, content=trends)
    if status == "INVALID_DISTRICT":
        return JSONResponse(status_code=404, content=trends)
    if status == "DATA_SOURCE_UNAVAILABLE":
        return JSONResponse(status_code=503, content=trends)

    return JSONResponse(status_code=200, content=trends)


@app.get("/api/market/history")
def get_market_history(
    crop_id: str = Query(..., description="Crop identifier, e.g., 'black_gram'"),
    district: str | None = None,
    period: str = Query("1m", description="Period: 7d, 1m, 3m, 6m, 1y"),
):
    """
    Returns chronological data points for rendering interactive price trend charts.
    Enforces strict district isolation and accurate status classification.
    """
    resolved_crop = resolve_crop(crop_id)
    if not resolved_crop:
        return JSONResponse(
            status_code=404,
            content={
                "status": "INVALID_CROP",
                "error_code": "INVALID_CROP",
                "error": f"Crop '{crop_id}' is not in the recognized portfolio.",
                "crop_id": crop_id,
                "crop_name": crop_id.title(),
                "period": period,
                "count": 0,
                "data": [],
            },
        )

    if district and str(district).strip().lower() not in ("tamil_nadu", "tamil nadu", "all", "state", "none", ""):
        resolved_dist = resolve_district(district)
        if not resolved_dist:
            return JSONResponse(
                status_code=404,
                content={
                    "status": "INVALID_DISTRICT",
                    "error_code": "INVALID_DISTRICT",
                    "error": f"District '{district}' is not recognized in Tamil Nadu.",
                    "crop_id": resolved_crop.crop_id,
                    "crop_name": resolved_crop.display_name,
                    "district": district,
                    "period": period,
                    "count": 0,
                    "data": [],
                },
            )

    points = get_historical_price_series(resolved_crop.crop_id, district, period)
    return {
        "status": "DATA_AVAILABLE" if points else "NO_RECORDS",
        "crop_id": resolved_crop.crop_id,
        "crop_name": resolved_crop.display_name,
        "tamil_name": resolved_crop.tamil_name,
        "district": district or "Tamil Nadu",
        "period": period,
        "count": len(points),
        "data": points,
    }


@app.get("/api/market/filters")
def get_market_filters():
    """Returns all 25 canonical portfolio crops and available districts/markets."""
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT DISTINCT district FROM market_prices ORDER BY district ASC")
        db_districts = [row[0] for row in cursor.fetchall() if row[0]]

        cursor.execute("SELECT DISTINCT market FROM market_prices ORDER BY market ASC")
        markets = [row[0] for row in cursor.fetchall() if row[0]]

        # Ensure all 25 portfolio crops are present and ordered
        all_crops = [
            {
                "id": c.crop_id,
                "name": c.display_name,
                "canonical_name": c.canonical_name,
                "tamil_name": c.tamil_name,
                "category": c.category,
            }
            for c in get_all_crops()
        ]
        all_crops.sort(key=lambda x: x["name"])

        # Merge DB districts with all 38 canonical Tamil Nadu districts
        all_dist_names = set(db_districts)
        for d in get_all_districts():
            all_dist_names.add(d.canonical_name)
        sorted_districts = sorted(all_dist_names)

        return {
            "crops": all_crops,
            "districts": sorted_districts,
            "markets": markets,
        }


@app.get("/api/market/health")
def get_market_health():
    """
    Comprehensive internal market data health check:
    Monitors database storage, cache record volume, data freshness,
    AGMARKNET API connection status, and last daily sync execution.
    """
    return get_market_health_status()



# Step 9: Weather & Forecast Endpoints (IMD & NASA POWER)
@app.get("/api/weather/current")
def get_current_weather(district: str = Query(..., description="District name, e.g. 'Coimbatore'")):
    """
    Returns weather observation, forecast, and NASA POWER climate history
    for any of the 38 Tamil Nadu districts.
    Strictly separates direct IMD stations from NASA POWER representative coordinate fallback.
    """
    res = resolve_district_weather(district)
    if res.get("status") == "INVALID_DISTRICT":
        raise HTTPException(status_code=404, detail=res.get("error"))
    return res


@app.get("/api/weather/coverage")
def get_weather_coverage():
    """
    Returns weather coverage metrics across all 38 Tamil Nadu districts:
    - total_districts: 38
    - imd_direct: 11
    - nasa_power: 38
    - forecast_available: 11
    - missing_weather: 0
    """
    return get_weather_coverage_diagnostics()


@app.get("/api/weather/districts")
def get_weather_districts():
    """Returns list of all 38 Tamil Nadu districts for the weather selector."""
    districts = [
        {
            "id": d.district_id,
            "name": d.canonical_name,
            "tamil_name": d.tamil_name,
            "has_imd_station": d.district_id in IMD_AWS_STATIONS,
            "station_name": IMD_AWS_STATIONS.get(d.district_id),
            "primary_source": "IMD" if d.district_id in IMD_AWS_STATIONS else "NASA_POWER",
        }
        for d in get_all_districts()
    ]
    districts.sort(key=lambda x: x["name"])
    return districts


# Step 10: Data Status & Protected Admin Synchronization
@app.get("/api/status/sync")
@app.get("/api/sync/status")
def get_status_sync():
    """Returns telemetry of the most recent synchronizations and provider freshness."""
    return get_sync_status()


@app.post("/api/admin/sync")
def trigger_admin_sync(
    token: str | None = Query(None),
    x_admin_token: str | None = Header(None, alias="X-Admin-Token"),
):
    """
    Protected manual synchronization trigger.
    Requires ADMIN_SYNC_TOKEN to be configured in the server environment.
    """
    expected_token = os.getenv("ADMIN_SYNC_TOKEN", "").strip()
    if not expected_token:
        raise HTTPException(
            status_code=503,
            detail="Administrator synchronization is disabled: ADMIN_SYNC_TOKEN is not configured.",
        )
    provided_token = x_admin_token or token

    if not provided_token or not hmac.compare_digest(provided_token, expected_token):
        raise HTTPException(
            status_code=403,
            detail="Forbidden: Invalid or missing administrator authorization token.",
        )

    result = run_full_synchronization(triggered_by="PROTECTED_ADMIN_API")
    return result


@app.get("/api/admin/diagnostics")
def get_admin_diagnostics():
    """Returns administrative configuration diagnostics for external API keys and sources."""
    return validate_api_key_configuration()


@app.post("/api/market/sync")
def trigger_market_sync(
    limit: int = Query(500, description="Records limit per page"),
    max_records: int | None = Query(None, description="Maximum total records to retrieve across pages (default None: complete full sync)"),
    district: str | None = Query(None, description="Optional district filter"),
    commodity: str | None = Query(None, description="Optional commodity filter"),
    token: str | None = Query(None),
    x_admin_token: str | None = Header(None, alias="X-Admin-Token"),
):
    """
    Triggers dedicated AGMARKNET market price synchronization using the securely configured
    DATA_GOV_IN_API_KEY from the backend environment. Credentials are never accepted via URL query parameters.
    """
    expected_token = os.getenv("ADMIN_SYNC_TOKEN", "").strip()
    provided_token = x_admin_token or token
    if expected_token:
        if not provided_token or not hmac.compare_digest(provided_token, expected_token):
            raise HTTPException(
                status_code=403,
                detail="Forbidden: Invalid or missing administrator authorization token.",
            )
    elif provided_token:
        raise HTTPException(
            status_code=403,
            detail="Forbidden: Administrator authorization token is not configured on the server.",
        )
    elif os.getenv("DATA_GOV_IN_API_KEY", "").strip():
        raise HTTPException(
            status_code=503,
            detail="Administrator synchronization requires ADMIN_SYNC_TOKEN to be configured.",
        )

    from data_sources.agmarknet import fetch_and_sync_agmarknet
    result = fetch_and_sync_agmarknet(
        limit=limit,
        district=district,
        commodity=commodity,
        max_records=max_records,
        record_sync_history=True,
    )
    return result


# Step 11: Static File Serving
app.mount("/data", StaticFiles(directory=str(DATA_DIR)), name="data")
app.mount("/services", StaticFiles(directory=str(FRONTEND_DIR / "services")), name="services")
app.mount("/models", StaticFiles(directory=str(FRONTEND_DIR / "models")), name="models")
app.mount("/translations", StaticFiles(directory=str(FRONTEND_DIR / "translations")), name="translations")
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    host = os.getenv("HOST", "127.0.0.1").strip() or "127.0.0.1"
    port = int(os.getenv("PORT", "8000"))
    reload_enabled = os.getenv("RELOAD", "true").strip().lower() in ("1", "true", "yes")
    print("\n" + "=" * 70)
    print("🌾 Starting Farmlytics Decision Support & Market Intelligence System")
    print(f"🌐 Dashboard URL : http://{host}:{port}/analyzer.html")
    print(f"📖 API Docs URL  : http://{host}:{port}/docs")
    print(f"🔄 Live Reload   : {'Enabled' if reload_enabled else 'Disabled'}")
    print("=" * 70 + "\n")
    uvicorn.run(
        "backend.main:app",
        host=host,
        port=port,
        reload=reload_enabled,
        reload_includes=["*.html", "*.js", "*.css", "*.json"] if reload_enabled else None,
    )

