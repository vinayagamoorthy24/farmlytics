# FARMLYTICS — PHASE 8: SYSTEM EVALUATION, BENCHMARKING & PERFORMANCE ANALYSIS

**Date:** 2026-11-29  
**Evaluation Baseline:** 38 Tamil Nadu districts × 25 portfolio crops × 3 seasons × 3 irrigation modes; rule-based agronomic engine (`0.40 × Climate + 0.30 × Soil + 0.30 × Water`, `Suitability = 100 − Final Penalty`, thresholds `65 / 35`); IMD AWS + NASA POWER weather; AGMARKNET SQLite market analysis; FastAPI backend + Vanilla JS frontend.

---

## 1. Evaluation Methodology & Environment

- **Hardware / Software Environment:**
  - OS: `Windows-11-10.0.26300-SP0`
  - CPU: `AMD64 Family 25 Model 80 Stepping 0, AuthenticAMD` (4 logical cores)
  - Python: `3.13.1`
  - Test Harness: `scripts/phase8_evaluate.py` using FastAPI `TestClient(app)`, `analyze_crops()`, `orchestrate_crop_recommendations()`, `analyze_crop_market_trends()`, and direct SQLite (`market_prices`) queries.
- **Generated Artifacts:**
  - `PHASE_8_RECOMMENDATION_DISTRIBUTION.csv` (342 scenario rows)
  - `PHASE_8_AGRICULTURAL_BENCHMARK.csv` (18 TNAU/ICAR reference benchmark cases)
  - `PHASE_8_PERFORMANCE_RESULTS.csv` (8 API & SQLite latency/concurrency benchmarks)
  - `scripts/phase8_evaluate.py` (reproducible evaluation script)

---

## 2. Recommendation Distribution Evaluation (`PHASE_8_RECOMMENDATION_DISTRIBUTION.csv`)

Across **342 scenarios** (`8,550` crop evaluations):
- **Determinism:** **100% deterministic** across 5 repeated evaluations of Coimbatore / Kharif / Borewell.
- **Classification Distribution:**
  - `Highly Suitable (>=65)`: **2,989** (`34.96%`)
  - `Moderately Suitable (35–64)`: **12** (`0.14%`)
  - `Low / Unsuitable (<35 or Infeasible)`: **5,549** (`64.90%`)
  - Mean score: **30.84**, Median: **0.0**, Std Dev: **41.11**.
- **Effect of Irrigation:**
  - `rainfed`: **163 feasible / 2,687 infeasible** (5.7% feasible; mean score **3.34**)
  - `canal`: **1,350 feasible / 1,500 infeasible** (47.4% feasible; mean score **39.05**)
  - `borewell`: **1,721 feasible / 1,129 infeasible** (60.4% feasible; mean score **50.11**)
- **Effect of Season:**
  - `kharif`: **1,402 feasible / 1,448 infeasible** (mean score **41.20**)
  - `rabi`: **1,147 feasible / 1,703 infeasible** (mean score **32.94**)
  - `summer`: **685 feasible / 2,165 infeasible** (mean score **18.37**)

### Identified Anomalies (Reported Without Modifying Rules)
1. **Bimodal Score Compression (`0.14%` in Moderate Tier):** Only `12 / 8,550` evaluations fall between `35` and `64`. Because `is_infeasible` sets `suitability = 0` and Liebig's `critical_threshold = 65` jumps `final_penalty` above `65` (`suitability < 35`) whenever any single risk exceeds `65`, intermediate scores (`35–64`) rarely occur.
2. **High Suitability Under Moderate-High Climate Risk (528 cases):** In 528 evaluations, crops scored `>= 65` despite `climate_risk > 50` (e.g., `Ariyalur rabi rainfed Horse Gram: suitability=78, climate_risk=56.0`), because `56 <= 65` avoids the Liebig override and contributes `0.40 × 56 = 22.4` penalty.
3. **Identical District Top-3 Outputs (7 groups / 17 districts):** Districts sharing the same discrete threshold buckets (e.g., `coimbatore, erode, tiruppur`; `ariyalur, ranipet, sivagangai, vellore`; `cuddalore, thanjavur`) produced identical top-3 crop ranks and scores across all 9 `(season, irrigation)` combinations.

---

## 3. Agricultural Reference Benchmark (`PHASE_8_AGRICULTURAL_BENCHMARK.csv`)

Evaluated **18 representative district-season-crop-irrigation cases** against TNAU Agritech Portal / ICAR references:
- **Agree:** **12 / 18** (`66.7%`)
- **Partial / Structural Limitation:** **1 / 18** (`5.6%`) — Dindigul / Rabi / Wheat / Canal (primary `Western Zone` marks Wheat infeasible, missing Kodaikanal `Hilly Zone`).
- **Disagree (Failed Benchmark Cases):** **5 / 18** (`27.8%`)

| Failed Benchmark Case | Reference Suitability (TNAU / ICAR) | Farmlytics Result | Root Cause |
| :--- | :--- | :--- | :--- |
| **Thanjavur / Kharif / Rice / Canal** | Highly Suitable (*Kuruvai/Samba* Rice Bowl) | **Low / Unsuitable (`0%`, Water Infeasible)** | Effective Kharif rain (`~276 mm`) + `canal (800 mm)` = `1,076 mm`, just below `0.95 × 1,200 = 1,140 mm` paddy minimum. |
| **Ramanathapuram / Kharif / Pearl Millet / Rainfed** | Suitable (Dryland *Cumbu*) | **Low / Unsuitable (`0%`, Water Infeasible)** | Kharif rain in NE-monsoon-dominant Ramanathapuram (`~200 mm`) × `0.50` sandy efficiency = `~100 mm < 285 mm`. |
| **Salem / Kharif / Groundnut / Rainfed** | Suitable (*Adipattam* rainfed oilseed) | **Low / Unsuitable (`0%`, Water Infeasible)** | Seasonal effective rain falls below `0.95 × 500 = 475 mm` without soil-moisture carryover modeling. |
| **Nilgiris / Rabi / Potato / Canal** | Suitable (Hilly Zone flagship crop) | **Low / Unsuitable (`20%`, `factor=Flood`)** | `flood_score = 80` from high district rainfall triggers Liebig `limiting_factor_value > 65`, capping suitability at `20%`. |
| **Nilgiris / Rabi / Wheat / Canal** | Suitable (Hilly Zone chilling) | **Low / Unsuitable (`20%`, `factor=Flood`)** | Same `flood_score = 80` Liebig penalty overrides hill-zone suitability. |

---

## 4. Weather & Market Data Evaluation

### Weather Integration
- **Coverage:** **38 / 38 districts** (`11` IMD AWS with `forecast_available = true`, `27` NASA POWER fallback with `forecast_available = false`, `0` missing weather districts).
- **Missing Weather Behavior:** When weather fields are absent, `WeatherContextModel` retains `None` and omits crop-weather advisories instead of fabricating defaults.

### Market Integration (AGMARKNET SQLite)
- **Database Records:** **3,515 rows** (`2025-12-07` to `2026-11-29`):
  - `AGMARKNET / data.gov.in`: `3,064`
  - `AGMARKNET / data.gov.in (Official Mandi Baseline)`: `450`
  - `AGMARKNET Unit Test` (leftover test artifact in DB): `1`
- **38 Districts × 25 Crops Coverage (`950` pairs):**
  - Direct district mandi records: **334** (`35.2%`)
  - Regional reference fallback: **616** (`64.8%`)
  - No market data (`0` treated as `None`, never `0`): **0**
  - Provenance breakdown: `STORED_BASELINE`: **631**, `LIVE_UPSTREAM`: **285**, `CACHED_DATA`: **34** (never mislabeled as live).
  - Monthly trend availability: `insufficient_data`: **925** (`97.4%`), `falling`: **17**, `rising`: **7**, `stable`: **1**. (High `insufficient_data` rate reflects sparse daily continuity per district-commodity pair within the current month window.)

---

## 5. Soil pH Sensitivity Analysis

Tested `unmeasured (None)`, `optimal (0)`, `marginal (20)`, and `incompatible (40)` across 4 crops:

| Crop (District / Season / Irr) | Unmeasured (`None`) | Optimal (`0`) | Marginal (`20`) | Incompatible (`40`) |
| :--- | :---: | :---: | :---: | :---: |
| **Rice** (Coimbatore / Kharif / Borewell) | `91%` (High) | `91%` (High) | `85%` (High, `soil_risk=20`) | `79%` (High, `soil_risk=40`) |
| **Maize** (Coimbatore / Kharif / Borewell) | `91%` (High) | `91%` (High) | `85%` (High, `soil_risk=20`) | `79%` (High, `soil_risk=40`) |
| **Turmeric** (Erode / Kharif / Canal) | `91%` (High) | `91%` (High) | `85%` (High, `soil_risk=20`) | `79%` (High, `soil_risk=40`) |
| **Potato** (Nilgiris / Rabi / Canal) | `20%` (Low, Flood=80) | `20%` (Low) | `20%` (Low, `soil_risk=20`) | `20%` (Low, `soil_risk=40`) |

**Observation on Engineering-Assumption Penalties (`20` / `40`):** Because `Soil Risk` carries a `0.30` weight and `40 < 65` (Liebig threshold), an incompatible soil pH (`40`) reduces suitability by `0.30 × 40 = 12` percentage points (e.g., `91% -> 79%`), which **does not** demote an otherwise optimal crop out of `Highly Suitable (>=65)` on its own. Thus, the `20/40` tiers do **not** cause abrupt rank collapses, though an incompatible pH (`40`) leaving a crop at `79% Highly Suitable` may slightly under-penalize severe pH mismatch (e.g., `pH 4.0` for Rice or `8.5` for Turmeric).

---

## 6. Software Performance Evaluation (`PHASE_8_PERFORMANCE_RESULTS.csv`)

| Benchmark | Concurrency | Requests | Errors | Avg (ms) | Median (ms) | P95 (ms) | Max (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `GET /api/sync/status` | 1 | 20 | 0 (0%) | 8.81 | 7.62 | 11.48 | 29.89 |
| `GET /api/weather/current?district=coimbatore` | 1 | 10 | 0 (0%) | 7.68 | 7.34 | 9.65 | 10.03 |
| `GET /api/market/health` | 1 | 15 | 0 (0%) | 10.66 | 10.01 | 14.27 | 16.49 |
| `POST /api/analyze` (Coimbatore) | 1 | 15 | 0 (0%) | 154.70 | 161.31 | 174.64 | 184.15 |
| `POST /api/recommendations` (Coimbatore) | 1 | 15 | 0 (0%) | 152.67 | 149.86 | 202.39 | 241.44 |
| `POST /api/recommendations` (Ramanathapuram) | 1 | 15 | 0 (0%) | 163.89 | 138.62 | 286.02 | 310.78 |
| `POST /api/recommendations` (10-Thread) | 10 | 20 | 0 (0%) | 657.53 | 641.67 | 834.00 | 915.03 |
| SQLite Direct Query (`market_prices`) | 1 | 50 | 0 (0%) | 0.11 | 0.07 | 0.26 | 1.29 |

---

## 7. Explainability & Regression Verification

- **Explainability Audit:** Checked **125 recommendations** across 5 representative districts (`coimbatore`, `thanjavur`, `ariyalur`, `ramanathapuram`, `nilgiris`): **0 failures** (all 6 pillars populated, rank matches rationale, `STORED_BASELINE` never mislabeled as live).
- **Automated Test Suites:**
  - `pytest backend/tests -q`: **`73 passed in 17.52s`**
  - `python scripts/verify_parity.py`: **`342/342 runs PASSED`**

---

## 8. Recommendations for Future Improvements (Post-Evaluation)

1. **Calibrate `canal` Irrigation & Rainfed Carryover:** Review `canal = 800 mm` and `eff_rain` thresholds so Cauvery Delta Kharif Canal Rice (Thanjavur) and dryland Kharif Millets/Groundnut are not falsely marked water-infeasible.
2. **Hill-Slope Drainage vs `flood_score` in Nilgiris:** Separate flat-delta waterlogging flood risk from well-drained hilly terrain in `climate_engine.py` so Nilgiris Potato and Wheat are not capped at `20%`.
3. **Clean DB Test Artifact:** Remove the single `"AGMARKNET Unit Test"` row from `market_prices`.
4. **Sub-District Taluk Support:** Enable `zone_engine.py` to accept optional block/taluk selection for multi-zone districts like Dindigul (Kodaikanal vs plains).
