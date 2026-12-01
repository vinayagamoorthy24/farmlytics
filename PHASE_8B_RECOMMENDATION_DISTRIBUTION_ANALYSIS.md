# FARMLYTICS — PHASE 8B: RECOMMENDATION DISTRIBUTION & LIEBIG SCORING AUDIT

**Date:** 2026-12-01

---

## 1. Liebig Override Logic Trace (`backend/engines/crop_engine.py`)

In `evaluate_crop_risk()` (`crop_engine.py`, lines 105–130):
1. **Weighted Aggregation (Computed First):**
   $$\text{weighted\_avg} = \text{round}(0.40 \times \text{climate\_risk} + 0.30 \times \text{soil\_risk} + 0.30 \times \text{water\_risk})$$
2. **Liebig Override Check (Evaluated Against `critical_threshold = 65`):**
   $$\text{limiting\_factor\_value} = \max(\text{climate\_risk}, \text{soil\_risk}, \text{water\_risk}, \text{flood\_score})$$
   - **Condition 1 (`is_infeasible == True`):** Hard gate (water supply `< 0.95 × wmin`, season mismatch, or incompatible agro-climatic zone) sets `final_penalty = 100` -> `suitability = 0`.
   - **Condition 2 (`limiting_factor_value > 65`):** Liebig override activates and replaces `weighted_avg` with `final_penalty = limiting_factor_value` (`selectionMode = "Limiting Factor"`).
   - **Condition 3 (`limiting_factor_value <= 65`):** Uses `final_penalty = weighted_avg` (`selectionMode = "Weighted Average"`).
3. **Suitability & Classification:**
   - `suitability = max(0, 100 - final_penalty)`
   - `>= 65` (`final_penalty <= 35`) -> `Highly Suitable` (`safe`)
   - `35–64` (`35 < final_penalty <= 65`) -> `Moderately Suitable` (`moderate`)
   - `< 35` (`final_penalty > 65`) -> `Low / Unsuitable` (`high`)

### Technical Assessment of Liebig Logic
- **Design Intent:** Prevent a high score in two dimensions from masking a fatal constraint in one dimension (Liebig's Law of the Minimum).
- **Identified Mathematical Inconsistency (`flood_score`):** `flood_score` is **not** included in `climate_risk = max(temp_risk, rain_score)` or `weighted_avg`, yet it **is** included in `limiting_factor_value = max(climate_risk, soil_risk, water_risk, flood_score)`. When `flood_score = 80 > 65` (e.g., Nilgiris), it overrides `weighted_avg = 4` (`climate_risk = 10`) to `final_penalty = 80` (`suitability = 20%`).

---

## 2. Investigation of the 528 `climate_risk > 50 AND suitability >= 65` Cases

All **528** cases were traced and exported to `PHASE_8B_CLIMATE_CONTRADICTION_ANALYSIS.csv`.

- **Exact Mathematical Cause:**
  Every single one of the 528 cases has `climate_risk` strictly in **`(50, 65]`** (`50.1–55`: `414`, `55.1–60`: `96`, `60.1–65`: `18`), paired with low `soil_risk` (`0–15`) and low `water_risk` (`0–20`). Because `climate_risk <= 65`, the Liebig override (`> 65`) does **not** trigger, so `weighted_avg = 0.40 × climate_risk + ...` remains `<= 35`, yielding `suitability = 100 - weighted_avg >= 65` (`65%` to `79%`).
- **Distribution Summary (`528` cases):**
  - **By Season:** `summer`: **432** (`81.8%`), `rabi`: **84** (`15.9%`), `kharif`: **12** (`2.3%`)
  - **By Irrigation:** `borewell`: **240**, `canal`: **192**, `rainfed`: **96**
  - **Top Crops:** Finger Millet (`61`), Green Gram (`53`), Groundnut (`50`), Tomato (`50`), Pearl Millet (`49`), Sesame (`49`), Sunflower (`48`), Cotton (`48`).
  - **Suitability Range:** `65%` to `79%` (most common: `79%` with `253` cases, `74%` with `95` cases).
- **Verdict:** This is **mathematically intentional** under the `0.40` weight + `65` Liebig threshold, **but semantically misleading** to a farmer: a crop experiencing `52–64%` climate stress (e.g., summer dry-spell/heat stress) is labeled `"Highly Suitable"` (`79%`) instead of `"Moderately Suitable"`.

---

## 3. Why Only 12 of 8,550 Evaluations Are "Moderately Suitable" (`35–64`)

Across `8,550` evaluations (`342 × 25`):
- `0` (Infeasible / Max Penalty): **5,316** (`62.18%`)
- `1–34` (Low / Unsuitable): **233** (`2.73%`)
- `35–64` (Moderately Suitable): **12** (`0.14%` — exact scores: `{53:1, 55:1, 56:2, 58:1, 60:1, 61:2, 63:1, 64:3}`)
- `65–100` (Highly Suitable): **2,989** (`34.96%`)

**Why the `35–64` band is nearly empty:**
1. **Liebig Cliff at `65`:** Any single risk `> 65` immediately forces `final_penalty > 65` -> `suitability < 35`, skipping `35–64` completely.
2. **Hard Infeasibility Gate:** Any season, zone, or `< 0.95 × wmin` water mismatch jumps straight to `suitability = 0` (`5,316` cases).
3. **Low Bounded Weighted Penalty Below `65`:** When all three risks are `<= 65`, `0.40 C + 0.30 S + 0.30 W` rarely exceeds `35` (`suitability < 65`) unless *multiple* factors simultaneously sit near `40–64` (e.g., `climate=56` + `soil=15` + `water=30` -> `weightedAvg = 36` -> `suitability = 64`).

Thus, the bimodal distribution (`65–100` vs `0–34`) is a **legitimate mathematical consequence** of combining hard infeasibility gates with a `65` Liebig ceiling and `65/35` classification thresholds.
