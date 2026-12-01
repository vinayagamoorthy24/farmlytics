# Farmlytics — Reproducible Demonstration Scenarios

All 5 scenarios below were executed directly against the live Farmlytics API (`POST http://127.0.0.1:8000/api/analyze`) with the frozen agronomic model (`0.40 Climate / 0.30 Soil / 0.30 Water`, `65 / 35` suitability tiers).

---

## Scenario 1: High Suitability (`>= 65`) with IMD Direct Weather & Optimal Soil pH

Demonstrates a high-confidence recommendation backed by a direct **IMD AWS station** (live 5-day forecast enabled) and measured optimal soil pH, alongside clear exclusion of biologically incompatible temperate crops.

- **UI Selections (`/analyzer.html`):**
  - District: `Coimbatore` (`Western Zone`)
  - Season: `Kharif`
  - Irrigation: `Borewell`
  - Soil Overrides: Optional, **Measured Soil pH = `6.5`**
- **API Call:**
  ```json
  {
    "district": "Coimbatore",
    "season": "kharif",
    "irrigation": "borewell",
    "soil_ph": 6.5
  }
  ```
- **Verified Live Output:**
  - **Recommended Count:** `20 / 25` feasible crops
  - **Weather Provenance:** `IMD` (`Coimbatore Agromet AWS`, `forecast_available: true`, IMD 5-day summary displayed)
  - **Top Ranked Crops:**
    - `#1` **Rice (Paddy)** — Suitability: **`91`** (`Highly Suitable`), Climate Risk: `22.0`, Soil Risk: `0.0`, Water Risk: `0.0`, `soil_ph_eval.status: "optimal"` (preferential range `5.5–8.0`), Market Provenance: `STORED_BASELINE` (`₹2,472/quintal`)
    - `#2` **Maize (Corn)** — Suitability: **`91`** (`Highly Suitable`), Climate Risk: `22.0`, Soil Risk: `0.0`, Water Risk: `0.0`, `soil_ph_eval.status: "optimal"` (`6.0–7.5`), Market Provenance: `LIVE_UPSTREAM` (`₹3,750/quintal` at `Vadavalli(Uzhavar Sandhai )`)
    - `#3` **Sorghum (Jowar)** & **Finger Millet (Ragi)** — Suitability: **`91`** (`Highly Suitable`)
  - **Contrasting Exclusions:** `Wheat` and `Mustard (Rapeseed)` return `score = 0` (`Low / Unsuitable`) due to biological season mismatch (`Rabi`-adapted) and tropical plain agro-climatic zone incompatibility.

---

## Scenario 2: Moderate Suitability (`35–64`) Under Combined Drainage & Climate Pressure

Demonstrates honest `Moderately Suitable` scoring without inflating borderline outcomes to `Highly Suitable` or discarding viable dry-season alternatives.

- **UI Selections (`/analyzer.html`):**
  - District: `Tiruvarur`
  - Season: `Rabi`
  - Irrigation: `Rainfed`
  - Soil pH: *(Leave blank — Unmeasured)*
- **API Call:**
  ```json
  {
    "district": "Tiruvarur",
    "season": "rabi",
    "irrigation": "rainfed"
  }
  ```
- **Verified Live Output:**
  - **Weather Provenance:** `NASA_POWER` (`10.7725°N, 79.6365°E`, `forecast_available: false` — forecasts cleanly omitted)
  - **Moderately Suitable Crops:**
    - **Finger Millet (Ragi)** — Suitability: **`61`** (`Moderately Suitable`), Climate Risk: `56.0`, Soil Risk: `54.0`, Water Risk: `0.0`
    - **Horse Gram** — Suitability: **`61`** (`Moderately Suitable`), Climate Risk: `56.0`, Soil Risk: `54.0`, Water Risk: `0.0`
    - **Groundnut (Peanut)** — Suitability: **`58`** (`Moderately Suitable`), Climate Risk: `56.0`, Soil Risk: `54.0`, Water Risk: `12.0`
    - **Maize (Corn)** — Suitability: **`55`** (`Moderately Suitable`), Climate Risk: `56.0`, Soil Risk: `54.0`, Water Risk: `20.0`
  - **Contrasting Water Infeasibility:** **Rice (Paddy)** scores `0` (`Low / Unsuitable`, `Water Risk: 100.0`) because rainfed Rabi supply is biologically insufficient for paddy.

---

## Scenario 3: Elevated Climate Risk Alongside High Suitability (`suitability >= 65 AND climate_risk > 50`)

Demonstrates risk transparency: a crop can achieve a `>= 65` weighted suitability score when Soil and Water risks are very low, yet still carry `> 50` climate risk requiring an explicit farmer warning.

- **UI Selections (`/analyzer.html`):**
  - District: `Chengalpattu`
  - Season: `Rabi`
  - Irrigation: `Rainfed`
  - Soil pH: *(Leave blank)*
- **API Call:**
  ```json
  {
    "district": "Chengalpattu",
    "season": "rabi",
    "irrigation": "rainfed"
  }
  ```
- **Verified Live Output:**
  - **Weather Provenance:** `NASA_POWER` (`12.6841°N, 79.9836°E`, `forecast_available: false`)
  - **Affected Crops:**
    - **Horse Gram** — Suitability: **`78`** (`Highly Suitable`), Climate Risk: **`56.0`** (`> 50`), Soil Risk: `0.0`, Water Risk: `0.0`
    - **Finger Millet (Ragi)** — Suitability: **`75`** (`Highly Suitable`), Climate Risk: **`56.0`** (`> 50`), Soil Risk: `0.0`, Water Risk: `10.0`
  - **Dashboard Presentation:** Retains the `Highly Suitable` tier and `78` / `75` scores untouched while surfacing the elevated climate-risk highlight chip and warning banner on the crop card alongside caution text in `ranking_rationale`.

---

## Scenario 4: Hard Water Infeasibility (`< 35` / `0` Score Gate)

Demonstrates strict biological protection when rainfed moisture in a sandy coastal/dry-zone district cannot meet minimum crop water thresholds.

- **UI Selections (`/analyzer.html`):**
  - District: `Ramanathapuram` (`Southern Zone`)
  - Season: `Kharif`
  - Irrigation: `Rainfed`
- **API Call:**
  ```json
  {
    "district": "Ramanathapuram",
    "season": "kharif",
    "irrigation": "rainfed"
  }
  ```
- **Verified Live Output:**
  - **Recommended Count:** `0 / 25` feasible crops
  - **Weather Provenance:** `NASA_POWER` (`forecast_available: false`)
  - **Diagnostic Output:** Effective rainfed supply (`123 mm`, reduced by sandy infiltration factor `0.50`) falls below crop minimum biological thresholds (e.g., `Rice (Paddy): 1200 mm`, `Mustard: 250 mm`), gating crops to `score = 0` (`Low / Unsuitable`, `Water Risk: 100.0`) with explicit shortfall messaging in `reasons`.

---

## Scenario 5: Soil pH Sensitivity (`Unmeasured` vs `Optimal` vs `Incompatible`)

Demonstrates that omitted `soil_ph` is treated strictly as **unmeasured** (never assumed `7.0`), whereas strongly alkaline field measurements measurably increase `Soil Risk` and lower suitability scores without altering the frozen formula.

- **Base Scenario:** `Coimbatore` | `Kharif` | `Borewell`
- **Compare Three Submissions:**
  1. **Unmeasured (`soil_ph: null`):**
     - `Rice (Paddy)` / `Groundnut` / `Maize` / `Finger Millet`: Suitability = **`91`**, `Soil Risk = 0.0`
     - `soil_ph_eval.status`: **`"unmeasured"`** (`"Field soil pH not measured... soil test recommended before sowing."`)
  2. **Optimal Measured (`soil_ph: 6.5`):**
     - `Rice (Paddy)` / `Groundnut` / `Maize` / `Finger Millet`: Suitability = **`91`**, `Soil Risk = 0.0`
     - `soil_ph_eval.status`: **`"optimal"`** (`penalty = 0`)
  3. **Strongly Alkaline (`soil_ph: 8.8`):**
     - `Rice (Paddy)` (range `5.5–8.0`), `Groundnut` (`6.0–7.5`), `Maize` (`6.0–7.5`), `Finger Millet` (`5.5–7.5`) drop **`−12` suitability points** (`91` → **`79`**)
     - `Soil Risk` increases from `0.0` → **`40.0`** (`0.30 × 40.0 = 12.0` penalty points)
     - `soil_ph_eval.status`: **`"incompatible"`**, triggering explicit nutrient-lockup warnings and soil amendment guidance.
