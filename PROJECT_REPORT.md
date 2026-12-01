# AgroRisk Advisor (Farmlytics) — Full Project Report

## 1. Executive Summary

**AgroRisk Advisor** (also known as **Farmlytics**) is a full-stack agricultural decision support and risk advisory system tailored for all 38 districts of Tamil Nadu, India. It bridges agricultural climatology, soil science, irrigation engineering, and crop economics into an interactive, transparent decision platform.

Unlike black-box AI tools, AgroRisk Advisor implements **Liebig's Law of the Minimum** and rule-based agronomic principles grounded in FAO, IMD, ICAR, NBSS-LUP, and Agmarknet standards. It pairs its scoring engine with an automated **scientific explanation engine** that generates 15-section narrative reports for every evaluated crop.

---

## 2. Technical Stack & Component Architecture

### Architecture Diagram
```mermaid
graph TD
    A[Frontend UI: analyzer.html / index.html] -->|GET /api/meta| B[FastAPI Web Server: backend/main.py]
    A -->|POST /api/analyze| B
    B --> C[Dataset Repository: data/*.json]
    C -->|38 Districts| D[DistrictModel]
    C -->|25 Crops| E[CropModel]
    B --> F[Master Engine: crop_engine.py]
    F --> G[Climate Engine]
    F --> H[Soil Engine + Multi-Soil Dominance]
    F --> I[Irrigation Engine FAO-56]
    F --> J[Crop Rotation Engine]
    F --> K[Market Volatility Engine]
    F --> L[Confidence Engine]
    F --> M[Trace Builder]
    M --> N[Explanation Engine: 15-Section Narrative]
    N --> B
    B -->|Structured JSON + Narratives| A
```

### Component Breakdown
1. **Backend Server (`backend/main.py`)**:
   - Built with **FastAPI** (v0.135.1) and **Pydantic** v2 running on **Python 3.13.1**.
   - Serves high-speed endpoints (`/api/meta` and `/api/analyze`) as well as static frontend assets.
2. **Domain Evaluation Engines (`backend/engines/`)**:
   - `crop_engine.py`: Coordinates domain engines and ranks crops by suitability and risk factors.
   - `climate_engine.py`: Calculates seasonal precipitation, heat stress, and cold stress risks.
   - `soil_engine.py`: Evaluates soil texture, drainage, pH constraints, and farmer overrides.
   - `irrigation_engine.py`: Calculates water deficits vs. irrigation modes (Rainfed, Canal, Borewell).
   - `rotation_engine.py`: Applies biological rotation bonuses/penalties based on prior crops.
   - `market_engine.py`: Evaluates price volatility and profitability ratings.
   - `confidence_engine.py`: Computes data confidence metrics.
   - `explanation_engine.py`: Transforms calculation traces into 15 narrative sections for farmers and agronomists.
3. **Data Layer (`data/`)**:
   - `districts.json`: Comprehensive data for all 38 districts in Tamil Nadu.
   - `crops.json`: Agronomic specifications for 25 major crops.
   - `soil_rules.json`, `climate_constants.json`, `crop_image_sources.json`.
4. **Frontend Layer (`frontend/`)**:
   - Modern, lightweight Vanilla HTML5, CSS3, and ES6 JavaScript.
   - Modular CSS (`common.css`, `analyzer.css`, `index.css`, `docs.css`).
   - Modular UI components (`crop_cards.js`, `advisory_report.js`, `soil_panel.js`, `analysis_summary.js`).

---

## 3. Runtime Verification & Test Results

### 3.1 Dataset Schema Validation (`scripts/validate_datasets.py`)
- Verified all 38 districts and 25 crop records against strict physiological ranges.
- **Status**: `[PASS]` 0 errors, 0 warnings.

### 3.2 Regression & Parity Verification (`scripts/verify_parity.py`)
- Evaluated **342 permutation runs** (38 districts × 3 seasons × 3 irrigation types).
- Verified output schema integrity, score determinism, and trace validity across all runs.
- **Status**: `[PASS]` 100% verified.

### 3.3 Soil Overrides Test Suite (`backend/test_soil_overrides.py`)
- Verified 5 key behavioral criteria:
  - Baseline equality when no overrides are provided.
  - Full 3-parameter override detection.
  - Partial override fallback logic.
  - Dynamic score and recommendation shifts under farmer overrides.
  - Regression stability across all districts.
- **Status**: `[PASS]` 5 / 5 test suites passed.

### 3.4 Live Server Execution
- Server running at **`http://127.0.0.1:8000`**.
- Endpoints `/api/meta` and `/api/analyze` tested and responding with HTTP 200 in sub-150ms.

### 3.5 Automated Browser UI Execution
- Tested using browser subagent at `http://127.0.0.1:8000/analyzer.html`:
  - Successfully loaded district selection (e.g. Coimbatore).
  - Computed and displayed crop recommendation cards (Rice, Wheat, Maize, etc.).
  - Successfully opened and verified the **15-Section Advisory Report Modal**.
  - Confirmed 0 console errors and clean DOM interactions.

---

## 4. Key Strengths & Production Readiness

| Area | Assessment |
| :--- | :--- |
| **Scientific Grounding** | Grounded in FAO Paper 56, IMD normals (2001–2020), ICAR zones, and NBSS-LUP soil data. |
| **Interpretability** | 15 explanatory sections translate complex agronomic calculations into clear farmer advice. |
| **Performance** | Sub-150ms full-portfolio analysis without heavy server dependencies. |
| **Extensibility** | Clean decoupled architecture makes adding new districts or crops straightforward. |
