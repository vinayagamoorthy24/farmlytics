# FARMLYTICS — PHASE 9: FRONTEND UX AUDIT

**Date:** 2026-12-01  
**Scope:** Pre-implementation audit of `frontend/` HTML, CSS, JavaScript modules, API integration, explanation components, accessibility, and backend payload compatibility.

---

## 1. Current Frontend Architecture

- **Pages:**
  - `frontend/index.html` — Landing page introducing the scientific pillars (Liebig's Law, FAO-56, 15-point audit) with navigation to `analyzer.html`.
  - `frontend/analyzer.html` — Single-page interactive workspace hosting 4 views (`#view-crop-advisor`, `#market-analysis-view`, `#weather-view`, `#status-view`), sidebar parameter form, filter bar, crop cards grid, explanation modal, comparison bar/modal, and printable advisory report overlay.
  - `frontend/about.html`, `frontend/terms.html` — Methodology and legal terms pages.
- **Styling:**
  - `frontend/common.css`, `frontend/analyzer.css`, `frontend/index.css`, `frontend/docs.css` using custom CSS variables (`--s-*`, `--green-*`, `--amber-*`, `--red-*`, `--slate-*`) on an 8-point mathematical spacing grid.
- **JavaScript Modules (Vanilla ES Modules):**
  - `frontend/app.js` — Main application state, view routing, form population, `/api/analyze` orchestration, explanation modal, comparison matrix, filters.
  - `frontend/services/analysis_service.js` — `POST /api/analyze` fetch wrapper.
  - `frontend/services/dataset_loader.js` & `frontend/services/i18n.js` (`en.json` / `ta.json`).
  - `frontend/components/crop_cards.js` — Crop recommendation card template (`renderCropCard`, `renderCropGrid`).
  - `frontend/components/climate_panel.js`, `soil_panel.js`, `analysis_summary.js`, `advisory_report.js`.
  - `frontend/components/weather_view.js`, `market_view.js`, `status_view.js`.

---

## 2. Existing Useful Components (Keep & Reuse)

1. `frontend/components/weather_view.js`: Supports all 38 districts, distinguishes IMD AWS (`11` districts) vs NASA POWER fallback (`27` districts), and avoids fabricating forecasts.
2. `frontend/components/market_view.js`: Distinguishes `LIVE_UPSTREAM`, `CACHED_DATA`, `STORED_BASELINE`, regional fallback, and `INSUFFICIENT_DATA` across 5 historical timeframes + 6-period summary.
3. `frontend/components/status_view.js`: Live telemetry for AGMARKNET, IMD, and NASA POWER sync schedules.
4. `frontend/components/advisory_report.js`: Printable 15-section farmer report.
5. `frontend/services/i18n.js` & `translations/{en,ta}.json`: Working English/Tamil runtime translation system.
6. `frontend/components/crop_cards.js` & `analyzer.css`: Already have card skeleton, donut gauge (`65/35` thresholds), risk chips, climate-risk warning styling, and `STORED_BASELINE` provenance label.

---

## 3. Missing UX Requirements & Confirmed UI Gaps

1. **Missing `soil_ph` Input & Client Validation (`analyzer.html`, `analysis_service.js`, `app.js`):**
   - Although the backend supports optional `soil_ph` (`0.0–14.0`), `analyzer.html` has no input for measured soil pH inside the `#soil-override` accordion, and `analysis_service.js` omits `soil_ph` from the `POST /api/analyze` JSON payload.
   - No explicit label/help text clarifies that leaving `soil_ph` blank means **unmeasured** (not neutral pH).
2. **Backend-to-Frontend Pass-Through Metadata Dropped in `UnifiedCropRecommendationModel`:**
   - Inspection of `POST /api/analyze` response shows `UnifiedCropRecommendationModel` omits structured read-only fields already produced by `crop_engine.py` / `crops.json`: `soil_ph_eval`, `is_farmer_soil`, `water_needs` (`waterNeeds`), `duration`, `seasons`, and `water` adequacy details (`effSupply` vs `wmin–wmax`).
   - As a result, `renderCompareMatrix()` in `app.js` displays `– – – days` and `– – – mm`, and crop cards cannot show structured Soil pH compatibility (`Optimal / Marginal / Incompatible / Unmeasured`), Water supply vs requirement, or Compare table pH/Climate/Soil/Water rows cleanly.
3. **Loading & Error UX (`analyzer.html`, `app.js`):**
   - Uses browser `alert(...)` popups for missing inputs and API failures instead of accessible inline error banners with a **Retry** button.
   - Loading button lacks descriptive status text (`"Analyzing climate, soil, water and crop compatibility..."`) in the main results region.
4. **Filter Bar & Flex Layout Defect (`analyzer.html`, `app.js`):**
   - `filterBar` only filters by `safe / moderate / high` (`all`, `safe`, `moderate`, `high`), lacking dedicated **Elevated Climate Risk** (`climate_risk > 50`) and **Crop Category** filters.
   - `filterResults()` sets `card.style.display = "block"`, which breaks `.crop-card`'s `display: flex` column layout! Should toggle `card.hidden = true/false` instead.
5. **Crop Card Distinction of `Infeasible` vs `Low / Unsuitable`, Score `/ 100` Format & Progressive Disclosure:**
   - Card score currently reads `${suitability}%` instead of explicit `82 / 100`, and classifies infeasible crops under generic `"Less Suitable"` instead of clearly distinguishing **Agronomically Infeasible** (with exact blocking factor: Insufficient Water / Seasonal Mismatch / Zone Limit) vs **Low / Unsuitable**.
   - Card lacks a compact progressive-disclosure `"Why recommended / Factor summary"` toggle/details block showing Climate, Soil & pH, Water/Irrigation, and Season compatibility directly without requiring modal navigation, while keeping the 15-section modal for deep audit.
6. **Comparison Matrix (`renderCompareMatrix` in `app.js`):**
   - Missing requested comparison rows: **Climate Risk**, **Soil Risk**, **Water Risk**, **Soil pH**, and **Irrigation Sufficiency**, and currently shows broken `– – –` for Duration & Water Needs.
7. **Concise "Important Notes & Model Limitations" Section (`analyzer.html`):**
   - Present disclaimer (`advisory-disclaimer`) is only a 2-line legal warning; needs a clean, concise collapsible/compact **Model Scope & Limitations** panel explaining rule-based determinism, district-level soil/climate approximations, and supplementary market data.
8. **Heading Hierarchy & Accessibility (`analyzer.html`):**
   - Check `h1 -> h2 -> h3 -> h4` continuity (currently sidebar/placeholder use `h2`, modal sections jump directly from `h2` modal title to `h4` in `.unified-why__main-title` — should be `h3`!).

---

## 4. Components to Modify vs Leave Unchanged

- **Modify:**
  - `backend/engines/recommendation_models.py` & `backend/engines/recommendation_orchestrator.py` — **Read-only pass-through ONLY** of `soil_ph_eval`, `is_farmer_soil`, `water_needs`, `duration`, `seasons`, and `water_context` (`eff_supply`, `wmin`, `wmax`, `deficit_mm`, `is_infeasible`). Zero changes to weights, penalties, rankings, or thresholds!
  - `frontend/analyzer.html` — Add `soil_ph` input (`0–14`), loading/error region with retry, climate-warning & category filters, concise Model Limitations card.
  - `frontend/services/analysis_service.js` — Pass `soil_ph`, handle `AbortController` / clear error messages without raw traces.
  - `frontend/components/crop_cards.js` — `82 / 100` format, `Infeasible` pill & blocking reason, Soil pH status row, Water/Irrigation sufficiency row, inline progressive-disclosure `<details>` (`Why this crop?`), `climate_risk > 50` clear non-disqualifying warning, weather & market provenance badges.
  - `frontend/app.js` — Inline validation (`0 <= soil_ph <= 14`), accessible loading/error/empty states with retry, climate/category filters preserving `display: flex`, enriched Comparison Table (`Suitability`, `Climate Risk`, `Soil Risk`, `Water Risk`, `Soil pH`, `Irrigation`), heading fix (`h3` in modal).
  - `frontend/analyzer.css` — Clean agricultural/scientific styles strictly on CSS custom properties and 8-point grid.
  - `frontend/translations/en.json` & `ta.json` — Add clean translations for new Phase 9 UI labels.
- **Keep Unchanged:**
  - All agronomic scoring engines (`crop_engine.py`, `climate_engine.py`, `irrigation_engine.py`, `soil_engine.py`, `zone_engine.py`, `rotation_engine.py`).
  - All market sync and weather pipelines (`agmarknet.py`, `weather_engine.py`, `market_analysis_engine.py`, `database.py`, `sync_service.py`).
  - Existing sub-views (`weather_view.js`, `market_view.js`, `status_view.js`, `advisory_report.js`, `index.html`).

---

## 5. Backend/API Compatibility Check

- Adding optional read-only fields (`soil_ph_eval`, `is_farmer_soil`, `water_needs`, `duration`, `seasons`, `water_context`) to `UnifiedCropRecommendationModel` and passing them through in `orchestrate_crop_recommendations()` is 100% backward-compatible with both `POST /api/analyze` and `POST /api/recommendations`. All 77 existing backend tests and 342 agronomic parity checks will remain unaffected.
