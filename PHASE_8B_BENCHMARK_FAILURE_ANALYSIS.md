# FARMLYTICS — PHASE 8B: BENCHMARK FAILURE ANALYSIS

**Date:** 2026-12-01  
**Scope:** Full step-by-step calculation trace and root-cause classification for all **5 agricultural benchmark disagreements** identified in Phase 8 (`PHASE_8_AGRICULTURAL_BENCHMARK.csv`).  
*(Note: No scoring rules or datasets were modified to force agreement.)*

---

## Classification Key
- **A.** Farmlytics implementation defect  
- **B.** Incorrect or overly simplified Farmlytics assumption  
- **C.** Benchmark/reference interpretation mismatch  
- **D.** Geographic-resolution limitation  
- **E.** Legitimate difference between rule systems  
- **F.** Insufficient evidence to determine  

---

## Disagreement 1: Thanjavur / Kharif / Rice (Paddy) / Canal

- **Inputs:** District = `Thanjavur` (`Cauvery Delta Zone`), Season = `kharif`, Crop = `Rice (Paddy)`, Irrigation = `canal`
- **Weather / Rainfall Inputs:** Annual rainfall = `1,053 mm`; Kharif share = `0.30`; Raw seasonal rain = `316 mm`; Seasonal temp = `30.5°C`; Rainfall CV = `27%`; Soil = `Clayey Delta Soil (clay, Poor)`
- **Effective Rainfall:** `316 × 0.75 (clay) = 237 mm`
- **Crop Water Requirement:** `1,200 – 1,500 mm` (`95%` biological infeasibility threshold = `1,140 mm`)
- **Water Adequacy Calculation:** `effSupply = 800 (canal) + round(237 × 0.8) = 990 mm < 1,140 mm` -> **Infeasible**
- **Component Risks:** Climate Risk = `22.0` (`drySpellPct = 11`, `floodScore = 40`), Soil Risk = `0`, Water Risk = `100`
- **Liebig / Override Logic:** `is_infeasible = True` -> `selectionMode = "Infeasible"`, `limitingFactorName = "Water"`, `finalPenalty = 100` (overrides `weightedAvg = 39`)
- **Final Score & Classification:** Suitability = **`0%`** (`Low / Unsuitable`)
- **Reference Comparison:** TNAU Agritech Portal (`https://agritech.tnau.ac.in`) classifies Thanjavur (*Cauvery Delta Zone*, "Rice Bowl of Tamil Nadu") as **Highly Suitable** for Kharif (*Kuruvai*) canal-irrigated paddy.
- **Classification:** **B — Incorrect or overly simplified Farmlytics assumption.**
- **Explanation:** `data/climate_constants.json` assigns a flat `canal = 800 mm` capacity statewide. Combined with Thanjavur's Kharif rain (`237 mm` effective, `189 mm` at `0.8`), total supply (`990 mm`) falls `150 mm` short of Rice's `1,140 mm` gate (`1,200 × 0.95`), falsely marking delta canal paddy infeasible.

---

## Disagreement 2: Ramanathapuram / Kharif / Pearl Millet (Bajra) / Rainfed

- **Inputs:** District = `Ramanathapuram` (`Southern Zone`), Season = `kharif`, Crop = `Pearl Millet (Bajra)`, Irrigation = `rainfed`
- **Weather / Rainfall Inputs:** Annual rainfall = `821 mm`; Kharif share = `0.30`; Raw seasonal rain = `246 mm`; Seasonal temp = `30.0°C`; Rainfall CV = `35%`; Soil = `Sandy Soil (sand, Good)`
- **Effective Rainfall:** `246 × 0.50 (sand) = 123 mm`
- **Crop Water Requirement:** `300 – 500 mm` (`95%` threshold = `285 mm`)
- **Water Adequacy Calculation:** `effSupply = 123 mm < 285 mm` -> **Infeasible**
- **Component Risks:** Climate Risk = `80.0` (`drySpellPct = 40`), Soil Risk = `0`, Water Risk = `100`
- **Liebig / Override Logic:** `is_infeasible = True` -> `selectionMode = "Infeasible"`, `limitingFactorName = "Water"`, `finalPenalty = 100` (`weightedAvg = 62`)
- **Final Score & Classification:** Suitability = **`0%`** (`Low / Unsuitable`)
- **Reference Comparison:** TNAU Agritech Portal (`https://agritech.tnau.ac.in`) lists *Cumbu* (Pearl Millet) as a primary drought-tolerant dryland crop in Ramanathapuram.
- **Classification:** **C — Benchmark/reference interpretation mismatch (compounded by B).**
- **Explanation:** In Ramanathapuram (a North-East Monsoon dominant district), rainfed *Cumbu* is primarily sown around the NE monsoon onset (Sept–Oct / Rabi transition) rather than dry SW Kharif, and `irrigation_engine.py` applies a strict `0.50` sandy-soil runoff factor (`123 mm < 285 mm`) with no soil-moisture carryover or short-duration millet tolerance.

---

## Disagreement 3: Salem / Kharif / Groundnut (Peanut) / Rainfed

- **Inputs:** District = `Salem` (`North Western Zone`), Season = `kharif`, Crop = `Groundnut (Peanut)`, Irrigation = `rainfed`
- **Weather / Rainfall Inputs:** Annual rainfall = `930 mm`; Kharif share = `0.45`; Raw seasonal rain = `419 mm`; Seasonal temp = `29.0°C`; Rainfall CV = `26%`; Soil = `Red Loam (loam, Good)`
- **Effective Rainfall:** `419 × 0.65 (loam) = 272 mm`
- **Crop Water Requirement:** `500 – 700 mm` (`95%` threshold = `475 mm`)
- **Water Adequacy Calculation:** `effSupply = 272 mm < 475 mm` -> **Infeasible**
- **Component Risks:** Climate Risk = `56.0`, Soil Risk = `0`, Water Risk = `100`
- **Liebig / Override Logic:** `is_infeasible = True` -> `selectionMode = "Infeasible"`, `limitingFactorName = "Water"`, `finalPenalty = 100` (`weightedAvg = 52`)
- **Final Score & Classification:** Suitability = **`0%`** (`Low / Unsuitable`)
- **Reference Comparison:** TNAU Agritech Portal (`https://agritech.tnau.ac.in`) recommends *Adipattam* (Kharif) rainfed groundnut in Salem / North Western Zone.
- **Classification:** **B — Incorrect or overly simplified Farmlytics assumption.**
- **Explanation:** Using `water_need_mm_min = 500 mm` (full ETc demand) as a hard `0.95 × 500 = 475 mm` biological survival gate against `effectiveRainfall = 0.65 × rawRain` causes `94.3%` (`2,687 / 2,850`) of all rainfed evaluations across Tamil Nadu to fail as water-infeasible.

---

## Disagreement 4: Nilgiris / Rabi / Potato / Canal

- **Inputs:** District = `Nilgiris` (`Hilly Zone`), Season = `rabi`, Crop = `Potato`, Irrigation = `canal`
- **Weather / Rainfall Inputs:** Annual rainfall = `1,920 mm`; Rabi share = `0.25`; Raw seasonal rain = `480 mm`; Seasonal temp = `15.5°C`; Rainfall CV = `17%`; Soil = `Lateritic Soil (loam, Good)`
- **Effective Rainfall:** `480 × 0.65 = 312 mm`
- **Crop Water Requirement:** `500 – 700 mm` (`95%` threshold = `475 mm`)
- **Water Adequacy Calculation:** `effSupply = 800 + round(312 × 0.8) = 1,050 mm >= 475 mm` -> **Feasible** (`water_risk = 0`)
- **Component Risks:** Climate Risk = `10.0` (`drySpellPct = 5`), `floodScore = 80` (`floodLevel = "high"`), Soil Risk = `0`, Water Risk = `0`
- **Liebig / Override Logic:** `weightedAvg = 4`, **BUT** `limitingFactorValue = max(10.0, 0, 0, 80) = 80 > 65` -> `selectionMode = "Limiting Factor"`, `limitingFactorName = "Flood"`, `finalPenalty = 80`
- **Final Score & Classification:** Suitability = **`20%`** (`Low / Unsuitable`)
- **Reference Comparison:** TNAU / ICAR-CPRI (`https://agritech.tnau.ac.in`) designates The Nilgiris as Tamil Nadu's primary Potato-growing zone.
- **Classification:** **B — Incorrect or overly simplified Farmlytics assumption.**
- **Explanation:** `climate_engine.py` assigns `floodScore = 80` based on total annual/seasonal rainfall (`1,920 mm`), ignoring that Nilgiris has sloped terrain and `"Good"` drainage (`Lateritic Soil`), and `crop_engine.py` passes `floodScore = 80` into Liebig's `limiting_factor_value > 65`, forcing `suitability = 20%` even when `climateRisk = 10`, `soilRisk = 0`, and `waterRisk = 0`.

---

## Disagreement 5: Nilgiris / Rabi / Wheat / Canal

- **Inputs:** District = `Nilgiris` (`Hilly Zone`), Season = `rabi`, Crop = `Wheat`, Irrigation = `canal`
- **Effective Rainfall & Supply:** `312 mm` effective rain; `effSupply = 1,050 mm >= 428 mm` (`0.95 × 450`) -> **Feasible** (`water_risk = 0`)
- **Component Risks:** Climate Risk = `10.0`, `floodScore = 80`, Soil Risk = `0`, Water Risk = `0`
- **Liebig / Override Logic:** `weightedAvg = 4`, **BUT** `limitingFactorValue = 80 > 65` (`Flood`) -> `finalPenalty = 80`
- **Final Score & Classification:** Suitability = **`20%`** (`Low / Unsuitable`)
- **Reference Comparison:** TNAU / ICAR-IIWBR identifies Nilgiris (`Hilly Zone`) as the only viable wheat zone in Tamil Nadu.
- **Classification:** **B — Incorrect or overly simplified Farmlytics assumption.**
- **Explanation:** Identical root cause to Disagreement 4: `floodScore = 80` overrides `weightedAvg = 4` via Liebig's `critical_threshold = 65`, capping Nilgiris Wheat at `20%`.
