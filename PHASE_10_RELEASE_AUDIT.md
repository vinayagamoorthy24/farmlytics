# FARMLYTICS — PHASE 10: RELEASE READINESS & REPOSITORY AUDIT

**Date:** 2026-12-01  
**Scope:** Complete repository structure, configuration, secrets hygiene, database isolation, API validation/error-handling, dependencies, and startup reproducibility audit.  
**Model Freeze Guarantee:** Agronomic weights (`0.40/0.30/0.30`), `65/35` thresholds, crop/soil/water/zone rules, and benchmark calibrations remain **frozen**.

---

## 1. Repository Structure Overview

- **Backend (`backend/`):**
  - `backend/main.py` — FastAPI application entrypoint, lifespan startup, routers, and static mounts.
  - `backend/database.py` — SQLite WAL persistence (`market_prices`, `weather_observations`, `climate_historical`, `sync_history`, `sync_locks`, `daily_schedule_executions`, `sync_checkpoints`).
  - `backend/engines/` — Frozen deterministic engines (`crop_engine.py`, `climate_engine.py`, `soil_engine.py`, `irrigation_engine.py`, `zone_engine.py`, `rotation_engine.py`, `market_engine.py`, `confidence_engine.py`), plus `weather_engine.py`, `market_analysis_engine.py`, `recommendation_models.py`, and `recommendation_orchestrator.py`.
  - `backend/data_sources/` — Upstream connectors (`agmarknet.py`, `imd.py`, `nasa_power.py`, `market_pipeline.py`, `resilient_client.py`, `uzhavan_reference.py`).
  - `backend/sync/` — Automated 06:00 AM IST background scheduler & recovery (`sync_service.py`).
  - `backend/tests/` — Automated `pytest` suite (`80` passing tests).
- **Frontend (`frontend/`):**
  - Core pages (`index.html`, `analyzer.html`, `about.html`, `terms.html`)
  - Styling (`common.css`, `analyzer.css`, `index.css`, `docs.css`)
  - JS Modules (`app.js`, `components/*`, `services/*`, `models/*`, `translations/{en,ta}.json`)
  - Note: Legacy root copies `services/` and `models/` existed alongside `frontend/services/` and `frontend/models/`.
- **Datasets & Production DB (`data/`):**
  - Canonical JSON datasets (`crops.json`, `districts.json`, `climate_constants.json`, `soil_rules.json`, `crop_image_sources.json`)
  - Production SQLite database (`data/farmlytics.db`) + historical data audit notes (`*.md`).
- **Scripts & Runners:**
  - `run.py` — Development uvicorn launcher.
  - `scripts/verify_parity.py`, `scripts/phase8_evaluate.py`, `scripts/phase8b_analyze.py`, `scripts/phase8c_reconcile.py`, `scripts/run_daily_sync.py`, scheduler configs.
- **Development-Only / Generated Artifacts:**
  - `scratch/` (one-off debug scripts & screenshots from Stage 3–5).
  - `backend/server_log.txt`, `.pytest_cache/`, `__pycache__/`, `.vscode/`.
  - Phase 7/8/9/10 evaluation CSVs and markdown deliverables (kept cleanly at root for research review).

---

## 2. Dependency Audit (`backend/requirements.txt`)

- **Runtime Dependencies:** `fastapi>=0.110.0`, `uvicorn[standard]>=0.27.0`, `pydantic>=2.0.0`, `httpx>=0.27.0`, `python-dotenv>=1.0.0` (standard Python stdlib `sqlite3`, `asyncio`, `json`, `csv`, `logging`).
- **Development Dependencies:** `pytest>=8.0.0` (+ `anyio` transitive via FastAPI/Starlette).
- **Finding:** `requirements.txt` existed only inside `backend/requirements.txt`, not at repository root (`pip install -r requirements.txt` failed from repo root). Fix: add root `requirements.txt` referencing `-r backend/requirements.txt` while keeping package constraints stable.
- **Node:** Not required at runtime (pure vanilla ES modules in browser); Node v22 used optionally for syntax checks (`node --check`).

---

## 3. Concrete Audit Findings Requiring Remediation in Phase 10

| Category | Severity | Concrete Finding | Planned Hardening Fix |
| :--- | :---: | :--- | :--- |
| **Static Mount Mismatch (`main.py`)** | **HIGH** | `backend/main.py` lines 597–598 mounted `/services` and `/models` to `<root>/services` and `<root>/models` instead of `frontend/services` and `frontend/models`, causing `/services/analysis_service.js` to serve an older copy lacking `soil_ph`! | Point `/services` and `/models` mounts to `FRONTEND_DIR / "services"` and `FRONTEND_DIR / "models"`, and keep `<root>/services/analysis_service.js` synced or deprecated cleanly. |
| **Hardcoded Admin Token (`status_view.js`, `main.py`, `.env.example`)** | **HIGH** | `'farmlytics-admin-secure-2026'` is hardcoded in `frontend/components/status_view.js` (`window.prompt` default) + URL `?token=` param, fallback default in `main.py`, and `.env.example`. | Remove token from frontend JS (`window.prompt` without default, send via `X-Admin-Token` header), remove fallback secret from `main.py`, and replace `.env.example` value with `your_admin_sync_token_here`. |
| **Input Validation Gaps (`main.py`)** | **MEDIUM** | `AnalyzeRequest` validates `district` (404) and `soil_ph` (`0–14`), but accepts arbitrary unsupported strings for `season`, `irrigation`, `previous_crop`, `soil_type`, `soil_texture`, `soil_drainage`. | Add explicit case-insensitive FastAPI/Pydantic validators rejecting unsupported `season`, `irrigation`, `soil_type`, `soil_texture`, `soil_drainage`, and `previous_crop` with HTTP `422`. |
| **Exception Handling & CORS (`main.py`)** | **MEDIUM** | No global unhandled-exception handler; CORS `allow_origins=["*"]` hardcoded. | Add global `Exception` handler returning sanitized 500 JSON (no stack traces), make `CORS_ORIGINS`, `HOST`, `PORT`, `RELOAD` configurable via `.env`. |
| **DB Path Configurability & Test Isolation (`database.py`, `test_sync_service.py`)** | **LOW** | `database.py` did not check `FARMLYTICS_DB_PATH` env var; `test_sync_service.py::test_concurrency_locking` touched production `sync_locks`. | Support `FARMLYTICS_DB_PATH` env override in `database.py` + isolate `test_concurrency_locking` with `tmp_path` + verify empty DB init from scratch. |
| **Missing Root `requirements.txt` & `.gitignore` Gaps** | **LOW** | No root `requirements.txt`; `.gitignore` lacks `*.log`, `backend/server_log.txt`, `scratch/`, and SQLite WAL journal files (`*-wal`, `*-shm`). | Add root `requirements.txt`, update `.gitignore`, remove/clean `backend/server_log.txt` if untracked/temporary, and create comprehensive `README.md`, `DEMO_SCENARIOS.md`, `PHASE_10_RELEASE_CHECKLIST.md`. |
