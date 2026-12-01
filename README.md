# Farmlytics — Explainable Crop Suitability & Risk Decision Support System

**Farmlytics** is a deterministic, rule-based agricultural decision-support system for **Tamil Nadu, India**, designed for academic transparency, reproducibility, and bilingual usability (**English** and **Tamil**). It evaluates **25 portfolio crops** across all **38 Tamil Nadu districts**, **3 cropping seasons** (`kharif`, `rabi`, `summer`), and **3 irrigation regimes** (`rainfed`, `canal`, `borewell`).

> [!IMPORTANT]
> **Deterministic Architecture (Zero Machine Learning):** All crop suitability scores, risk classifications, and hard agronomic exclusions are generated strictly by transparent, inspectable agronomic rules calibrated against TNAU, ICAR, FAO, and IRRI thresholds. Weather and market integrations act strictly as supporting decision context and never override frozen suitability formulas.

---

## 1. System Architecture

```text
+-------------------------------------------------------------------------+
|                       Frontend UI (Vanilla HTML/CSS/ES6)                |
|  analyzer.html  |  index.html  |  about.html  |  terms.html  |  i18n    |
+------------------------------------+------------------------------------+
                                     | REST / JSON (FastAPI)
                                     v
+-------------------------------------------------------------------------+
|                     Unified API Layer (backend/main.py)                 |
|  Pydantic v2 Input Validation | CORS Policy | Sanitized Error Handler   |
|  /api/analyze | /api/recommendations | /api/weather/* | /api/market/*   |
+------------------+----------------------------------+-------------------+
                   |                                  |
                   v                                  v
+--------------------------------------+  +-------------------------------+
| Core Agronomic Decision Engine       |  | Supporting Intelligence       |
| (FROZEN Deterministic Rules)         |  | (Non-Scoring Context)         |
|                                      |  |                               |
| - Climate Risk Engine    (40% wt)    |  | - Weather Engine:             |
| - Soil Health & pH Engine (30% wt)   |  |   IMD AWS (11 districts) +    |
| - Water Balance Engine   (30% wt)    |  |   NASA POWER (27 fallback)    |
| - Liebig Limiting-Factor Override    |  | - Market Engine:              |
| - Zone & Biological Season Gates     |  |   AGMARKNET / data.gov.in +   |
| - Bilingual Trace & Explanation      |  |   SQLite WAL Historical Store |
+--------------------------------------+  +-------------------------------+
```

### Core Agronomic Model (Frozen)

For every district–season–irrigation–crop tuple, Farmlytics computes:

- **Weighted Risk:** `0.40 × Climate Risk + 0.30 × Soil Risk + 0.30 × Water Risk`
- **Limiting-Factor Rule (Liebig's Law):** `Final Penalty = max(Climate Risk, Soil Risk, Water Risk, Flood Score)` when any factor exceeds `65`; otherwise `Weighted Risk` (clamped `0–100`)
- **Suitability Score:** `100 − Final Penalty`
- **Suitability Classification Tiers:**
  - `>= 65` → **Highly Suitable** (`Safe`)
  - `35–64` → **Moderately Suitable** (`Moderate`)
  - `< 35` → **Low / Unsuitable** (`Unsuitable` / hard biological infeasibility)
- **Elevated Climate Risk Visibility:** When a feasible crop has `Suitability Score >= 65` **and** `Climate Risk > 50`, the raw score remains unchanged while an explicit elevated climate-risk warning badge and advisory caution are surfaced.
- **Optional Field Soil pH (`0–14`):** Leaving `soil_ph` blank treats field pH as **unmeasured** (`0` penalty, non-neutral soil-test prompt). Providing a measurement evaluates crop-specific pH tolerance (`optimal`: `0`, `marginal ±0.5`: `20`, `incompatible >0.5`: `40`) within the `30%` Soil Risk factor.

---

## 2. Data Provenance, Engineering Assumptions & Known Limitations

Farmlytics explicitly distinguishes authoritative agricultural references from heuristic engineering assumptions:

| Component | Authoritative Sources | Engineering Assumptions & Documented Limitations |
| :--- | :--- | :--- |
| **Crop Biology & Soil pH (`data/crops.json`)** | TNAU Agritech Portal, ICAR crop guides, FAO Irrigation & Drainage Paper Table 5, IRRI | Turmeric uses a `600–800 mm` single-season water proxy (dual-monsoon full cycle is `1,200–1,280 mm`). Soil pH penalties use discrete `0 / 20 / 40` tiers. |
| **District Baselines (`data/districts.json`)** | India Meteorological Department (IMD) normals, Tamil Nadu Statistical Handbook, TNAU Agro-Climatic Zones | Macro district soil types (`type`, `texture`, `drainage`) approximate heterogeneous blocks within a district; farmers are encouraged to enter field soil overrides. |
| **Irrigation & Water Gate (`irrigation_engine.py`, `climate_constants.json`)** | FAO/IRRI seasonal `water_need_mm_min` & `max` | Statewide flat capacities (`canal = 800 mm`, `borewell = 1,400 mm`), coarse infiltration multipliers (`sand: 0.50`, `loam: 0.65`, `clay: 0.75`), `0.8 × effective_rain` under irrigation, and a strict rainfed gate (`effective_rain < 0.95 × wmin`). |
| **Flood & Liebig Cliff (`climate_engine.py`, `crop_engine.py`)** | Liebig's Law of the Minimum (conceptual basis) | Annual rainfall `> 1,600 mm` triggers `flood_score = 80` regardless of slope/drainage (penalizing Nilgiris highlands); hard cutoff at `65` yields few Moderate (`35–64`) scores (`12 / 8,550` baseline evaluations). |
| **Weather Coverage (`weather_engine.py`)** | IMD Agromet AWS (`11` districts), NASA POWER (`27` districts fallback) | Non-IMD districts display NASA POWER representative-coordinate observations with `forecast_available = false` (forecasts are never fabricated). |
| **Market Intelligence (`agmarknet.py`, `market_analysis_engine.py`)** | AGMARKNET (`data.gov.in` resource `9ef84268-d588-465a-a308-a864a43d0070`) + verified Official Mandi Baseline | Monthly trends require `>= 2` distinct reporting days in both current and prior periods; sparse regional mandis surface explicit provenance (`LIVE_UPSTREAM`, `CACHED_DATA`, `STORED_BASELINE`) or `"Insufficient Data"`. Market prices are advisory only — not profitability forecasts. |

---

## 3. Quick Start: Install -> Configure -> Initialize -> Start -> Open

### Prerequisites
- Python **3.11+** (verified on Python **3.13.1**)
- Optional (for developer lint checks only): Node.js (`v22+`)

### Step 1: Install Dependencies
From the repository root (`cropriskadvisor/`):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

*(Linux/macOS: `source .venv/bin/activate && pip install -r requirements.txt`)*

### Step 2: Configure Environment Variables
Copy the safe configuration template and set your local secrets:

```powershell
Copy-Item .env.example .env
```

Edit `.env`:
- `ADMIN_SYNC_TOKEN` — Set a strong private token to enable `POST /api/admin/sync` (leaving it unset disables admin sync with HTTP `503`).
- `DATA_GOV_IN_API_KEY` *(optional)* — Official `data.gov.in` API key for live AGMARKNET updates. If omitted or set to the placeholder, Farmlytics operates offline-ready using its seeded historical database (`data/farmlytics.db`).
- `CORS_ORIGINS` — Comma-separated allowed origins (defaults to `http://127.0.0.1:8000,http://localhost:8000`).
- `FARMLYTICS_DB_PATH` *(optional)* — Custom SQLite file path for staging/testing isolation (defaults to `data/farmlytics.db`).
- `HOST` / `PORT` / `RELOAD` — Server bind settings (`127.0.0.1`, `8000`, `true`).

### Step 3: Initialize Database
Database schema creation and baseline seeding run automatically on server startup via FastAPI `lifespan`, or can be invoked explicitly before running offline tools:

```powershell
python -c "from backend.database import init_db; init_db()"
```

*(Note: The repository includes a clean `data/farmlytics.db` SQLite WAL database containing verified Official Mandi Baseline records and live AGMARKNET sync snapshots.)*

### Step 4: Start the Server

```powershell
python run.py
```

Or without reload (recommended for production/benchmarking):

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

### Step 5: Open the Dashboard
- **Crop Advisor Dashboard:** `http://127.0.0.1:8000/analyzer.html`
- **Landing Overview:** `http://127.0.0.1:8000/`
- **Interactive API Docs (Swagger UI):** `http://127.0.0.1:8000/docs`
- **Methodology & Disclaimers:** `http://127.0.0.1:8000/about.html` & `http://127.0.0.1:8000/terms.html`

---

## 4. Backup & Export Procedure

Because `data/farmlytics.db` runs in SQLite **WAL (Write-Ahead Logging)** mode, **do not copy `.db` alone while the server is writing**. Use SQLite's online backup API to generate an atomic, self-contained snapshot:

```powershell
New-Item -ItemType Directory -Force backups | Out-Null
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
.\.venv\Scripts\python.exe -c "import sqlite3, sys; src = sqlite3.connect('data/farmlytics.db'); dst = sqlite3.connect(sys.argv[1]); src.backup(dst); dst.close(); src.close()" "backups\farmlytics_$stamp.db"
```

### Exporting Research Datasets & Evaluation Artifacts
- **Market Prices CSV Export:**
  ```powershell
  .\.venv\Scripts\python.exe -c "
  import csv, sqlite3
  conn = sqlite3.connect('data/farmlytics.db')
  cur = conn.execute('SELECT crop_id, commodity, variety, state, district, market, report_date, min_price, max_price, modal_price, source FROM market_prices ORDER BY report_date DESC, crop_id')
  with open('backups/market_prices_export.csv', 'w', newline='', encoding='utf-8') as f:
      w = csv.writer(f)
      w.writerow([d[0] for d in cur.description])
      w.writerows(cur.fetchall())
  conn.close()
  "
  ```
- **Reproducible Evaluation CSVs (Phase 8):** Generated in root (`PHASE_8_RECOMMENDATION_DISTRIBUTION.csv`, `PHASE_8_AGRICULTURAL_BENCHMARK.csv`, `PHASE_8_PERFORMANCE_RESULTS.csv`) via `python scripts/phase8_evaluate.py`.
- **Restore from Backup:** Stop the server cleanly, delete stale `data/farmlytics.db-wal` / `data/farmlytics.db-shm`, copy your verified backup `.db` over `data/farmlytics.db`, and restart `python run.py`.

---

## 5. Verification, Reproducibility & Key Scripts

Run the full verification suite from the project root:

```powershell
# 1. Automated pytest suite (unit, integration, parity, UX, hardening)
.\.venv\Scripts\pytest.exe backend\tests -v

# 2. Full 342-scenario agronomic parity verification (38 districts x 3 seasons x 3 irrigations)
.\.venv\Scripts\python.exe scripts\verify_parity.py

# 3. 125-case bilingual explainability & rationale audit
.\.venv\Scripts\python.exe -c "import sys; sys.path.insert(0, 'scripts'); from phase8_evaluate import run_explainability_audit; res = run_explainability_audit(); print(res); assert res['passed'] is True and not res['failures']"

# 4. Frontend JS syntax & JSON dataset/translation check
Get-ChildItem frontend\*.js,frontend\components\*.js,frontend\services\*.js,frontend\models\*.js | ForEach-Object { node --check $_.FullName }
```

For reproducible walkthroughs of core suitability, climate warning, water-gate, and soil pH scenarios, see [DEMO_SCENARIOS.md](DEMO_SCENARIOS.md).
