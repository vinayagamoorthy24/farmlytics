# FARMLYTICS — PHASE 8C: FINAL CALIBRATION REVIEW & EVALUATION VERIFICATION

**Date:** 2026-12-01  
**Final Readiness Decision:** **CONDITIONAL PASS**  
*(All evaluation runs, regression suites, test-database isolations, duplicate-export fixes, and climate-risk visibility checks pass without altering the `0.40/0.30/0.30` formula or `65/35` suitability thresholds. Conditional status reflects explicitly documented water/flood engineering assumptions, sparse monthly market trend continuity, and district-level spatial granularity required for honest academic reporting.)*

---

## 1. Water Availability Assumption Audit

All parameters below were inspected directly in `data/climate_constants.json`, `data/crops.json`, `backend/engines/models.py`, `backend/engines/irrigation_engine.py`, `backend/engines/climate_engine.py`, and `backend/engines/crop_engine.py`:

| Parameter / Assumption | Current Implementation | Classification | Justification & Known Limitations | Potential Impact on Recommendations |
| :--- | :--- | :--- | :--- | :--- |
| **Flat `800 mm` Canal Supply** | `climate_constants.json`: `irrigation_capacity["canal"] = 800`. `irrigation_engine.py` adds `eff_rain * 0.8`. | **Engineering Assumption** | Represents generic per-season supplemental canal water without dam/command allocation modeling. Underestimates Cauvery/Bhavani full-command wet-season paddy supply (e.g., Thanjavur Kharif `800 + 189 = 990 mm`). | Causes Thanjavur Kharif Canal Rice (`990 mm < 1,140 mm` gate) to fail as water-infeasible (`0%`). Retained without fabricating canal telemetry. |
| **Rainfed Minimum Effective Rainfall Gate** | `irrigation_engine.py`: `eff_supply = eff_rain` (for `rainfed`), `is_infeasible = eff_supply < (wmin * 0.95)`. | **Engineering Assumption** (derived from FAO/IRRI `wmin`) | Compares single-season `effectiveRainfall` against `95%` of crop `water_need_mm_min` without modeling residual soil moisture carryover, bunding, or drought-escape short-duration varieties. | Rejects **94.3%** (`2,687 / 2,850`) of rainfed scenarios as `0%` water-infeasible, including Kharif rainfed Groundnut in Salem and Pearl Millet in Ramanathapuram. |
| **Crop Water Requirement Thresholds** | `crops.json`: `water_need_mm_min` & `max` (25 crops). | **Sourced** (FAO Irrigation & Drainage Paper Table 5 / IRRI / TNAU) + **Engineering Proxy** (Turmeric `600–800 mm`) | Most cereal/oilseed bounds come from FAO Table 5; Turmeric (`600–800 mm`) acts as a single-season proxy for its `1,200–1,280 mm` dual-monsoon cycle. `wmin * 0.95` hard cutoff converts continuous moisture stress into a binary `0%` gate. | Prevents false canal infeasibility for Turmeric in Erode, while strictly gating high-water perennials (`Coconut 1300 mm`, `Rice 1200 mm`, `Sugarcane 1500 mm`) under low rainfall. |
| **Seasonal & Effective Rainfall Calculation** | `models.py`: `raw_rain = round_js(annual_rain * seasonal_share)`; `eff_rain = round_js(raw_rain * factor)` where `factor = {sand: 0.50, loam: 0.65, clay: 0.75}`; `irrigation_engine.py` scales irrigated `eff_rain` by `0.8`. | **Engineering Assumption** | Coarse texture-based infiltration coefficients replace daily water-balance modeling; ignores spatial block rainfall differences within a district. | Strongly reduces `eff_rain` in sandy districts (e.g., Ramanathapuram `246 × 0.50 = 123 mm`). |
| **Nilgiris `flood_score = 80` Override** | `climate_engine.py`: `flood_level = "high"` when `annual_rainfall > 1600`, giving `flood_score = 80`. `crop_engine.py`: `limiting_factor_value = max(climate_risk, soil_risk, water_risk, flood_score) > 65` -> `finalPenalty = 80`. | **Engineering Assumption** (Mathematical Inconsistency) | Triggers solely on total annual rainfall (`1,920 mm > 1,600 mm`) without checking topographic runoff or `"Good"` drainage (`Lateritic Soil`), and injects `flood_score` into Liebig's override even though `flood_score` is excluded from `climate_risk` (`10.0%`). | Forces **every crop in Nilgiris** (including flagship `Potato` and `Wheat`) down from `weightedAvg = 4` (`96%`) to `finalPenalty = 80` (`20% Low / Unsuitable`). Documented rather than altered silently. |

---

## 2. Climate Risk and Suitability Presentation Audit (`climate_risk > 50 AND suitability >= 65`)

- **Confirmed Presentation Gaps Found & Remediated:**
  1. **Duplicate Export Bug (`frontend/components/crop_cards.js`):** Removed duplicated `export function renderCropGrid` / `export const renderResultsGrid` definitions (lines 205–213) that would cause an ES module syntax error in browsers.
  2. **Climate Risk Visibility on Cards (`crop_cards.js` & `analyzer.css`):** Added `hasElevatedClimateRisk = (!crop.is_infeasible && climRisk > 50)`, applying `.risk-chip--elevated` styling and an explicit `.crop-card__climate-alert` warning banner on the card so a `"Highly Suitable"` badge never hides `> 50%` climate risk.
  3. **Inaccurate Thermal Narrative & Missing Rationale Caution (`recommendation_orchestrator.py`):**
     - Fixed `build_why_recommended()` pillar 1 so elevated climate risk driven by rainfall/dry-spell variability reports dry-spell/rainfall risk rather than misstating `"optimal thermal limits"` when `tempRisk == 0`.
     - Appended `"Caution: elevated climate risk ({clim}%)."` to `ranking_rationale` whenever `not is_infeasible and climate_risk > 50`.
- **Verification:** Added 3 targeted tests in `backend/tests/test_phase8c_climate_visibility.py` (all passing).

---

## 3. Market Database Reconciliation & Provenance Accounting

### A. Production Record Count Reconciliation (`3,515` -> `5,135` Clean / `5,138` Pre-Cleanup)

| Category / Event | Record Count | Report Date Range | Fetch Timestamp (`fetched_at`) | Provenance & Explanation |
| :--- | :---: | :--- | :--- | :--- |
| **Phase 8 Snapshot Total (2026-11-29)** | **3,515** | `2025-12-07` – `2026-11-29` | `2026-11-22` – `2026-11-29` | Comprised `450` baseline + `3,061` legitimate live sync (`1,642` on `11-24` + `1,419` on `11-29`) + `3` mock rows from `test_live_market_integration` (`11-22`) + `1` unit-test row (`AGMARKNET Unit Test`). |
| **+ Catch-Up Daily Sync (2026-12-01)** | **+1,624** | `2026-12-01` – `2026-12-01` | `2026-12-01T14:26` – `14:27` | Triggered automatically by `DAILY_SYNC (CATCHUP_RECOVERY)` after server restart detected missed 06:00 AM IST sync (`sync_history` #38–#39: 6,972 raw -> 1,624 valid across 37 districts). |
| **− Test Fixture Cleanup (Phase 8B/8C)** | **−4** | `2026-11-20` & `2026-11-22` | Test runs | Deleted `1` `"AGMARKNET Unit Test"` row (`Pollachi Test Market`) and `3` un-isolated mock rows (`Pollachi/Anaimalai/Udumalpet Mandi` from `test_pagination_and_aggregation`). Isolated both test suites with `tmp_path` + `TemporaryDirectory`. |
| **Current Verified Production Total** | **5,135** | **`2025-12-07` – `2026-12-01`** | **`2026-11-22` – `2026-12-01`** | **`4,685` `AGMARKNET / data.gov.in`** (`1,642` + `1,419` + `1,624`) + **`450` `Official Mandi Baseline`**. |

- **Provenance Categories (Current 950 Pairs on 2026-12-01):**
  - `LIVE_UPSTREAM` (**309 pairs**): Fresh (`<= 3` days old) direct AGMARKNET observations (`2026-11-29` or `2026-12-01`).
  - `CACHED_DATA` (**12 pairs**): Direct AGMARKNET observations older than 3 days (e.g., `2026-11-23` only).
  - `STORED_BASELINE` (**629 pairs**): Official Mandi Baseline records (`450` historical seeded benchmarks, `2025-12-07` to `2026-11-22`) and regional fallback references where `2025–2026` baseline or neighboring-district records supply context.
- **Duplicates, Test Records & Idempotency:**
  - Duplicate `(crop_id, district, market, variety, report_date)` groups: **0**.
  - Test/mock records in DB: **0** (verified by `test_no_test_fixtures_in_production_market_db`).
  - Idempotency proof: On `2026-11-24`, repeated sync runs (#11, #17, #18, #19 upserting up to `1,649` valid records for `2026-11-23`) converged cleanly via `UNIQUE` upsert into **`1,642` duplicate-free rows**.

### B. Reconciliation of the `950` District-Crop Pairs (`38 × 25`)
1. **Why Phase 8 (`2026-11-29`) vs Phase 8B/8C (`2026-12-01`) Differed:**
   - **On `2026-11-29` (Phase 8 Baseline):** `334` direct + `616` regional = `950`. `25` direct pairs had `>= 2` reporting days in November (`2026-11-23` + `2026-11-29` / baseline) and `>= 2` days in October -> sufficient trends (`1 stable, 7 rising, 17 falling`), leaving **`925` insufficient**.
   - **Why `"614 regional-only + 295 sparse = 909"` left `16` unexplained (and why `41` appeared on `2026-12-01`):**
     - On `2026-12-01` (after adding `1,624` records for Dec 1), `2` new direct pairs moved from regional (`616 -> 614`) to direct (`334 -> 336`).
     - Because `today` rolled into **December 1** (`1` calendar day in `this_month`), **all 950 pairs** became `insufficient_data` (requiring `>= 2` days in `this_month`):
       - **614** regional-only (0 direct district records)
       - **294** (295 prior to `-3` mock removal) had `>= 2` days in prior month (`Nov`) but `< 2` days in `this_month` (`Dec`)
       - **42** (41 prior to `-3` mock removal) had `< 2` days in **BOTH** `this_month` and `prior_month` (this 3rd mutually exclusive bucket accounted for the gap!)
       - Exact Checksum on clean `5,135`-row DB: `614 + 294 + 42 = 950` (**100% reconciled**).

---

## 4. Original Phase 8 Run vs Final Phase 8C Rerun Comparison

| Metric / Suite | Original Phase 8 (2026-11-29) | Final Phase 8C Rerun (2026-12-01) | Delta / Explanation |
| :--- | :--- | :--- | :--- |
| **342-Scenario Distribution (`8,550` evals)** | 2,989 High / 12 Mod / 5,549 Low (`30.84` mean) | **2,989 High / 12 Mod / 5,549 Low (`30.84` mean)** | Identical (`0` score/threshold changes) |
| **Agricultural Benchmark (18 cases)** | 12 Agree / 1 Partial / 5 Disagree | **12 Agree / 1 Partial / 5 Disagree** | Identical (assumptions preserved) |
| **528 High-Climate Cases (`clim > 50, suit >= 65`)** | 528 (disclosed only in risk chip) | **528 (disclosed in `ranking_rationale`, `why_recommended`, & card alert)** | Presentation improved |
| **Soil pH Sensitivity (4 crops × 4 states)** | Optimal `0`, Marginal `20`, Incompat `40` | **Identical (`91% -> 85% -> 79%`)** | Bounds check added in API (`0–14`) |
| **Weather Coverage (38 districts)** | 11 IMD + 27 NASA POWER (`0` missing) | **11 IMD + 27 NASA POWER (`0` missing)** | Identical |
| **Market DB Rows & Test Fixtures** | 3,515 rows (incl. 1 Unit Test + 3 Mock rows) | **5,135 clean rows (`0` test rows, `0` duplicates)** | +1,624 live Dec 1 sync; -4 test rows |
| **950 Pairs Direct / Regional** | 334 Direct / 616 Regional (`925` insuff.) | **336 Direct / 614 Regional (`950` insuff.)** | +2 Dec 1 direct; Dec 1 has 1 calendar day |
| **Perf: `/api/recommendations` (Coimbatore)** | Avg `152.67 ms`, P95 `202.39 ms`, 0% err | **Avg `228.09 ms`, P95 `282.49 ms`, 0% err** | Slight DB growth (`3,515 -> 5,135`), 0% err |
| **Perf: 10-Thread Concurrent (20 reqs)** | Avg `657.53 ms`, P95 `834.00 ms`, 0% err | **Avg `845.02 ms`, P95 `1114.95 ms`, 0% err** | 0% error rate under concurrency |
| **Perf: SQLite Direct Query (50 runs)** | Avg `0.11 ms`, P95 `0.26 ms` | **Avg `0.08 ms`, P95 `0.14 ms`** | Indexed lookup remains sub-millisecond |
| **Explainability Audit (`125` recs)** | 125/125 passed (`0` failures) | **125/125 passed (`0` failures)** | Added climate caution verification |
| **Backend Pytest Suite** | 73 passed in 17.52s | **77 passed in 18.26s** | +4 tests (`1` fixture guard + `3` Ph 8C) |
| **Agronomic Parity (`verify_parity.py`)** | 342/342 PASSED | **342/342 PASSED** | Zero regressions |

---

## 5. Remaining Engineering Assumptions & Agricultural Limitations

### Remaining Engineering Assumptions
1. Flat `canal = 800 mm` and `borewell = 1400 mm` seasonal capacity constants statewide.
2. Soil-texture rainfall effectiveness factors (`sand: 0.50, loam: 0.65, clay: 0.75`) and `0.8` irrigated rainfall weight.
3. Rainfed hard biological gate (`eff_rain < 0.95 * wmin`) and Liebig `critical_threshold = 65` cliff (producing only `0.14%` Moderate classifications).
4. `flood_score = 80` triggered by `annual_rainfall > 1600 mm` overriding `weightedAvg` in Nilgiris (`20%` suitability).
5. Turmeric single-season water proxy (`600–800 mm`) and gradual `soil_ph` penalty steps (`±0.5 -> 20`, `>0.5 -> 40`).

### Remaining Agricultural Limitations
1. Single primary zone per district in `zone_engine.py` (`sub_zones` metadata documented, not spatially evaluated by block/taluk).
2. Generalized district baseline soils (`28/38` mapped as `Red Loam`, no field pH unless user-supplied).
3. Sparse daily continuity for AGMARKNET month-over-month comparisons (`950/950` `insufficient_data` on Dec 1; market trends remain strictly supplementary).
4. Weather forecast asymmetry (`11` IMD AWS stations provide forecasts; `27` NASA POWER districts provide daily/historical meteorology only).

---

## 6. Final Readiness Assessment

**Verdict: CONDITIONAL PASS**  
Farmlytics is reproducible, deterministic, regression-tested (`77/77` pytest, `342/342` agronomic parity), cleanly backed by `5,135` duplicate-free market records with zero leaked test fixtures, and safe for research-paper reporting provided the five documented calibration assumptions and spatial/market-trend limitations above are explicitly disclosed alongside the evaluation results.
