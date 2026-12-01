# FARMLYTICS — PHASE 7: AGRICULTURAL VALIDATION & RECOMMENDATION RELIABILITY AUDIT

**Date:** 2026-11-29  
**Scope:** Agronomic rules, suitability thresholds, 25 portfolio crops, 38 Tamil Nadu districts, weather provenance, AGMARKNET market provenance & trends, and Phase 6 unified ranking logic.  

---

## 1. Audit Methodology

1. **Source Code & Data Inspection:** Audited `backend/engines/crop_engine.py`, `climate_engine.py`, `soil_engine.py`, `irrigation_engine.py`, `zone_engine.py`, `weather_engine.py`, `market_analysis_engine.py`, `recommendation_models.py`, `recommendation_orchestrator.py`, `frontend/components/crop_cards.js`, `data/crops.json`, `data/districts.json`, and `data/soil_rules.json`.
2. **Authoritative Reference Cross-Check:** Compared crop requirements and Tamil Nadu agro-climatic zone classifications against Tamil Nadu Agricultural University (TNAU) Agritech Portal and Indian Council of Agricultural Research (ICAR) guidelines.
3. **Provenance & Boundary Testing:** Verified IMD vs NASA POWER weather handling, `LIVE_UPSTREAM` vs `CACHED_DATA` vs `STORED_BASELINE` market labels, missing-data behavior, and 2-stage ranking invariants.
4. **Regression Verification:** Executed full backend `pytest` suite (61 tests) and `scripts/verify_parity.py` (342 runs across 38 districts × 3 seasons × 3 irrigation modes).

> **Note:** Automated test passes verify software logic and regression parity; they do not by themselves establish field-level agronomic validation. Source-backed facts are explicitly separated from district-level approximations below.

---

## 2. Sources Consulted

| Reference Title | Authority | URL / Identifier | Relevant Domain |
| :--- | :--- | :--- | :--- |
| TNAU Agritech Portal — Crop Production (Cereals, Millets, Pulses, Oilseeds, Horticulture) | Tamil Nadu Agricultural University | https://agritech.tnau.ac.in | Seasons, varieties, water & soil management in Tamil Nadu |
| TNAU Agro-Climatic Zones of Tamil Nadu | TNAU / ICAR Regional Planning | https://agritech.tnau.ac.in | 7-zone classification, district coverage, rainfall & soils |
| TNAU Turmeric Irrigation & Raised Bed Guidelines | TNAU Agritech Portal | https://agritech.tnau.ac.in | Turmeric water requirement (~1,200–1,280 mm) & rhizome rot drainage |
| ICAR-IIWBR & TNAU Wheat Zone Guidelines | ICAR / TNAU | Referenced in `backend/engines/zone_engine.py` | Wheat Hilly Zone constraint (Nilgiris / Kodaikanal) |
| ICAR-CPRI & TNAU Potato Guidelines | ICAR / TNAU | Referenced in `backend/engines/zone_engine.py` | Potato Hilly & North Western Zone constraint |
| FAO Irrigation & Drainage Paper / IRRI | FAO / IRRI | Referenced in `data/crops.json` | Crop ETc and paddy total field water demand |

---

## 3. Suitability Classification Audit

| Check | Status | Finding |
| :--- | :---: | :--- |
| Original agronomic formula (`40% Climate + 30% Soil + 30% Water`, `Suitability = 100 - Final Penalty`) | **PASS** | Unchanged in `crop_engine.py`; verified across all 342 parity runs. |
| Original threshold consistency (`>= 65` Highly Suitable / `safe`, `35–64` Moderately Suitable / `moderate`, `< 35` Low / Unsuitable / `high`) | **FAIL -> FIXED** | Phase 6 `recommendation_orchestrator.py` had unintentionally changed thresholds to `>= 80` / `50–79` / `< 50`, and `frontend/components/crop_cards.js` used a 4-tier `80/65/50` split. Restored `65 / 35` across both files to match `crop_engine.py`. |

---

## 4. Crop-Wise Validation Findings (25 Portfolio Crops)

### A. Verified Consistent with TNAU / ICAR Baselines (**PASS**)

| Crop (`id`) | Farmlytics Rule (`data/crops.json` / `zone_engine.py`) | Authoritative Reference Alignment | Status |
| :--- | :--- | :--- | :---: |
| Rice (`rice_paddy`) | `kharif`, `rabi`; 1,200–1,500 mm (`high`); heat 35°C; rotate with Fabaceae | Matches TNAU (*Kuruvai/Samba/Navarai*) & IRRI field water demand (1,300–1,500 mm) | **PASS** |
| Wheat (`wheat`) | `rabi`; 450–650 mm; Hilly Zone hard constraint | Matches TNAU & ICAR-IIWBR (temperate chilling; TN viable only in Hilly Zone) | **PASS** |
| Maize (`maize`) | `kharif`, `rabi`; 500–800 mm (`medium`); heat 38°C | Matches TNAU maize seasons & moisture profile | **PASS** |
| Sorghum (`sorghum`) | `kharif`, `rabi`; 450–650 mm (`low`); heat 40°C | Matches TNAU dryland/irrigated *Cholam* tolerance | **PASS** |
| Pearl Millet (`pearl_millet`) | `kharif`, `summer`; 300–500 mm (`low`); heat 42°C | Matches TNAU dryland *Cumbu* heat/drought resilience | **PASS** |
| Groundnut (`groundnut`) | `kharif`, `rabi`, `summer`; 500–700 mm (`medium`) | Matches TNAU *Adipattam/Purattasi/Summer* seasons & moisture need | **PASS** |
| Sesame (`sesame`) | `kharif`, `summer`; 300–400 mm (`low`); heat 40°C | Matches TNAU *Chithirai/Adipattam* & low-water/drainage sensitivity | **PASS** |
| Sunflower (`sunflower`) | `rabi`, `summer`; 600–1,000 mm (`medium`) | Matches TNAU year-round/irrigated oilseed guidelines | **PASS** |
| Sugarcane (`sugarcane`) | `kharif`, `rabi`; 1,500–2,500 mm (`high`) | Matches TNAU early/mid/special planting & high water demand | **PASS** |
| Black Gram (`black_gram`) | `kharif`, `rabi`; 250–400 mm (`low`); N-fixer (`Fabaceae`) | Matches TNAU rainfed/rice-fallow *Uzhunthu* | **PASS** |
| Green Gram (`green_gram`) | `kharif`, `summer`; 250–350 mm (`low`); N-fixer | Matches TNAU short-duration *Pachaipayaru* | **PASS** |
| Red Gram (`red_gram`) | `kharif`; 350–500 mm (`low`); N-fixer | Matches TNAU rainfed *Thuvarai* | **PASS** |
| Soybean (`soybean`) | `kharif`; 450–700 mm (`medium`); N-fixer | Matches TNAU *Bradyrhizobium* pulse/oilseed profile | **PASS** |
| Tomato (`tomato`) | `rabi`, `summer`, `kharif`; 400–800 mm (`medium`); heat 33°C | Matches TNAU vegetable cultivation & heat sensitivity | **PASS** |
| Onion (`onion`) | `rabi`, `kharif`; 350–550 mm (`medium`); heat 33°C | Matches TNAU small/Bellary onion moisture profile | **PASS** |
| Chilli (`chilli`) | `kharif`, `rabi`; 600–900 mm (`medium`) | Matches TNAU irrigated/rainfed chilli | **PASS** |
| Banana (`banana`) | `kharif`, `rabi`, `summer`; 1,200–2,200 mm (`high`) | Matches TNAU perennial/annual high water demand | **PASS** |
| Potato (`potato`) | `rabi`; 500–700 mm; Hilly + North Western Zone constraint | Matches TNAU & ICAR-CPRI tuberization thermal limit (<21°C soil) | **PASS** |
| Horse Gram (`horsegram`) | `rabi`; 200–300 mm (`low`) | Matches TNAU dryland/late-season *Kollu* | **PASS** |
| Ginger (`ginger`) | `kharif`; 1,000–1,200 mm (`high`) | Matches TNAU humid/well-drained rhizome demand | **PASS** |

### B. Crop Rules Flagged with Warnings (**WARNING**)

| Crop (`id`) | Farmlytics Rule | Discrepancy / Limitation vs TNAU / ICAR | Status |
| :--- | :--- | :--- | :---: |
| Coconut (`coconut`) | `water_need_mm_min: 1300–2000`, but `water_requirement: "medium"` | Internal label inconsistency: 1,300–2,000 mm exceeds Rice (`1200–1500`, `high`). Left unchanged to preserve parity baselines. | **WARNING** |
| Turmeric (`turmeric`) | `water_need_mm_min: 600–800`, `water_requirement: "medium"` | TNAU field trials in Tamil Nadu estimate **1,200–1,280 mm** over 7–9 months. Current figure underestimates seasonal irrigation demand. | **WARNING** |
| Finger Millet (`finger_millet`) | `seasons: ["kharif"]` | TNAU also recommends irrigated Rabi/winter (*Margazhi/Thaipattam*) Ragi in Tamil Nadu. | **WARNING** |
| Cotton (`cotton`) | `seasons: ["kharif"]` | TNAU distinguishes Winter Irrigated (Aug–Sep) and Summer Irrigated (Feb–Mar) cotton in Tamil Nadu. | **WARNING** |
| Mustard (`mustard`) | `seasons: ["rabi"]`, `heat_stress: 35` (no zone constraint) | TNAU/ICAR note rapeseed-mustard is primarily a cool-season crop (`18–25°C` optimum) rarely cultivated commercially in Tamil Nadu's warm plains. | **WARNING** |
| Soil pH & Texture Preferences (All Crops) | `soil_engine.py` evaluates drainage, texture vs rainfall, and N-rotation only | Crop-specific soil pH ranges (e.g., acidic vs alkaline tolerance) and pegging/rhizome texture preferences (e.g., sandy loam for Groundnut) are **not modeled**. | **WARNING** |

---

## 5. District-Wise Validation Findings (38 Tamil Nadu Districts)

| Check | Status | Finding |
| :--- | :---: | :--- |
| Complete 38-district coverage & TN coordinates (`8.0–13.6°N`, `76.1–80.4°E`) | **PASS** | All 38 districts present in `data/districts.json` and `weather_engine.py` (`DISTRICT_COORDINATES`) within valid Tamil Nadu bounds. |
| Separation of district baseline vs field-level farmer soil input | **PASS** | `soil_engine.py` explicitly tags `"Farmer-provided soil information"` when `soil_override` is supplied vs `"District soil baseline"` otherwise. |
| Kanyakumari annual rainfall (`avg_annual_rainfall_mm: 860`) | **WARNING** | Kanyakumari is assigned `"High Rainfall Zone"`, but TNAU High Rainfall Zone averages **>1,400 mm/year** (`860 mm` understates actual rainfall). |
| Over-generalized `"Red Loam"` soil baseline (28 of 38 districts) | **WARNING** | Districts with major Vertisol/Black Cotton tracts (e.g., Thoothukudi, Virudhunagar, Perambalur) are generalized as `Red Loam` or `Sandy Soil` at district level. |
| Agro-climatic zone boundaries (Tiruchirappalli, Dindigul, Theni) | **WARNING** | `districts.json` assigns Tiruchirappalli, Dindigul, and Theni to `Southern Zone`; TNAU places Trichy primarily in `Cauvery Delta Zone` and Dindigul/Theni in `Western Zone` (Kodaikanal hills in `Hilly Zone`). |

---

## 6. Weather & Market Data Quality Audit

### Weather Engine
| Check | Status | Finding |
| :--- | :---: | :--- |
| IMD AWS (11 districts) vs NASA POWER (27 districts) provenance | **PASS** | `weather_engine.py` strictly separates `source: "IMD"` from `source: "NASA_POWER"`, with `forecast_available: false` and `forecast: null` for NASA POWER. |
| Missing weather value handling | **FAIL -> FIXED** | `build_weather_context()` previously substituted fabricated defaults (`28.0°C`, `70.0%` humidity, `"Partly Cloudy"`) when fields were missing. Updated `WeatherContextModel` fields to `Optional` (`None` when absent) and omitted advisories when temperature is unavailable. |

### Market Analysis Engine
| Check | Status | Finding |
| :--- | :---: | :--- |
| 6-period trend calculation & insufficient-data handling | **PASS** | `market_analysis_engine.py` compares comparable windows (`this_week`, `this_month`, `last_3_months`, `last_6_months`, `last_1_year` + latest) using `> +3%` / `< -3%` thresholds and requires `MIN_REPORTING_DAYS_FOR_TREND` in both current and prior periods, returning `insufficient_data` otherwise. |
| Price units & regional reference separation | **PASS** | Normalized to `₹/quintal`; regional references carry `is_regional_reference: true` and an explicit warning. Missing data stays `None` (never `0`). |
| `STORED_BASELINE` vs `LIVE_UPSTREAM` provenance propagation & narrative | **FAIL -> FIXED** | `recommendation_orchestrator.py` checked `chosen_record.get("source") == "LIVE_UPSTREAM"` instead of `market_trends["source"]["provenance"]`, misclassifying live AGMARKNET records (`source: "AGMARKNET / data.gov.in"`) as `STORED_BASELINE`, while `build_why_recommended()` labeled all prices `"Latest AGMARKNET price"`. Fixed to read `market_trends["source"]["provenance"]` and explicitly distinguish `"Latest live AGMARKNET price"`, `"Previously cached AGMARKNET price"`, and `"Stored baseline reference price (not live AGMARKNET)"`. |

---

## 7. Ranking Logic & Rationale Audit

| Check | Status | Finding |
| :--- | :---: | :--- |
| Agronomic tier primary, market attractiveness secondary (5-point bin), no unsuitable promotion | **PASS** | Verified in `ranking_sort_key()` and tested across Ramanathapuram dryland scenarios (`test_unsuitable_crops_never_promoted_by_market_price`). |
| Ranking rationale accuracy | **WARNING -> FIXED** | Rank #1 rationale previously stated `"High agronomic suitability"` even when the top crop was `"Moderately Suitable"`. Updated to emit `{s_tier} ({s_score}%)` matching the actual tier. |

---

## 8. Changes Made (Evidence-Backed Fixes Only)

1. **`backend/engines/recommendation_models.py`**: Made weather observation fields (`observation_date`, `observation_time`, `temperature_c`, `temp_max_c`, `temp_min_c`, `rainfall_mm`, `humidity_pct`, `weather_condition`) `Optional` so missing weather is never coerced to fabricated numbers.
2. **`backend/engines/recommendation_orchestrator.py`**:
   - Restored original suitability thresholds (`>= 65` Highly Suitable, `35–64` Moderately Suitable, `< 35` Low / Unsuitable).
   - Fixed `provenance` lookup to read `market_trends["source"]["provenance"]`.
   - Updated `build_why_recommended()` so `STORED_BASELINE` is explicitly labeled `"Stored baseline reference price (not live AGMARKNET)"`.
   - Removed fabricated `28.0°C` / `70.0%` weather fallbacks in `build_weather_context()`.
   - Updated `ranking_rationale` to report actual `{s_tier}` instead of hardcoded `"High agronomic suitability"`.
3. **`frontend/components/crop_cards.js`**: Aligned suitability pill thresholds to `>= 65` (Highly Suitable), `>= 35` (Moderately Suitable), `< 35` (Less Suitable).
4. **`backend/tests/test_recommendation_orchestrator.py`**: Added 3 Phase 7 regression tests (`test_suitability_threshold_preservation`, `test_stored_baseline_never_described_as_live_agmarknet`, `test_missing_weather_not_fabricated`).

---

## 9. Tests Performed

| Test Suite / Command | Scope | Result |
| :--- | :--- | :--- |
| `.venv\Scripts\pytest.exe backend\tests -v` | All backend unit, integration, reliability, weather, market, and orchestrator tests (incl. 38 districts, 25 crops, missing data, provenance, thresholds) | **61 passed in 19.97s (0 failed, 0 skipped)** |
| `.venv\Scripts\python.exe scripts\verify_parity.py` | Agronomic formula parity across 38 districts × 3 seasons × 3 irrigation modes | **342/342 runs PASSED (0 regressions)** |

---

## 10. Remaining Limitations

1. **Soil pH & Micro-level Soil Variability:** `soil_engine.py` uses district-level texture/drainage baselines unless the farmer supplies field soil overrides; crop-specific soil pH tolerances are not modeled.
2. **Static `data/crops.json` & `data/districts.json` Calibrations:** Documented warnings (Kanyakumari rainfall `860 mm`, Turmeric `600–800 mm`, Coconut `"medium"` tag, Mustard lack of plain-heat constraint, Trichy/Dindigul/Theni zone boundaries) remain in the JSON datasets to avoid silently altering existing parity baselines without explicit user approval.
3. **IMD Station Coverage:** 27 of 38 districts rely on NASA POWER daily meteorological data with no short-term weather forecast (`forecast_available = false`).
