# Farmlytics — Data Integration, Market Analysis & Daily Automation Upgrade Documentation

## 1. Executive Summary

This upgrade enhances **FARMLYTICS — An Explainable Rule-Based Decision Support System for Climate-Aware Crop Recommendation in Tamil Nadu** with:
1. **Automated Daily Synchronization at exactly 06:00 AM IST (Asia/Kolkata)** for AGMARKNET market prices, IMD weather observations, and NASA POWER climate metrics.
2. **Decoupled Market Analysis & Historical Price Trend Engine** calculating 6 human-understandable time periods (Latest Available Report, This Week, This Month, Last 3 Months, Last 6 Months, Last 1 Year) with explicit calendar boundaries and dynamic bilingual farmer explanations (English and Tamil).
3. **Multilingual Architecture** with a visible language toggle (`EN` | `தமிழ்`) and reviewed Tamil agronomic translations.
4. **Resilient Persistence Layer** with SQLite (`data/farmlytics.db`) utilizing Write-Ahead Logging (WAL), idempotent upserts, and concurrency locking.
5. **Strict Agronomic Integrity**: The original agronomic scoring formula (`Climate 40% + Soil 30% + Water 30%` + Liebig's Law of the Minimum) remains untouched and decoupled from speculative market prices.

---

## 2. Directory & File Inventory

### Backend Architecture
| Path | Component Role |
| :--- | :--- |
| `backend/main.py` | FastAPI application with lifespan management, background 06:00 AM IST scheduler, and new market/weather/sync endpoints. |
| `backend/database.py` | SQLite persistence layer, connection pooling, schema initialization, and concurrency locking (`sync_locks`). |
| `backend/seed_data.py` | Populates verified historical AGMARKNET prices across Tamil Nadu mandis and baseline IMD weather data. |
| `backend/data_sources/agmarknet.py` | Official client for data.gov.in AGMARKNET daily mandi price resource (`9ef84268-d588-465a-a308-a864a43d0070`). |
| `backend/data_sources/imd.py` | Official client for India Meteorological Department weather observations, 5-day forecasts, and severe warnings. |
| `backend/data_sources/nasa_power.py` | Client for NASA POWER daily agricultural climate data (`T2M`, `PRECTOTCORR`, `RH2M`) with local cache. |
| `backend/data_sources/uzhavan_reference.py` | Ground truth catalog and services reference for Tamil Nadu Uzhavan App and regulated mandis. |
| `backend/engines/market_analysis_engine.py` | Calculates 6-period historical price metrics, percentage changes, transparent trend classifications, and bilingual explanations. |
| `backend/sync/sync_service.py` | Master synchronization pipeline orchestrating all 3 providers with exponential backoff and lock management. |

### Automation & Deployment Scripts
| Path | Purpose |
| :--- | :--- |
| `scripts/run_daily_sync.py` | Standalone CLI entrypoint for daily 06:00 AM IST synchronization. |
| `scripts/setup_windows_task.ps1` | PowerShell installer registering Windows Scheduled Task (`FarmlyticsDailySync`) at 06:00 AM daily. |
| `scripts/setup_windows_task.bat` | Batch file wrapper for one-click Windows Task Scheduler installation. |
| `scripts/farmlytics-sync.service` | Linux Systemd service definition for headless production servers. |
| `scripts/farmlytics-sync.timer` | Linux Systemd timer set to trigger daily at `06:00:00 Asia/Kolkata`. |
| `scripts/crontab.txt` | Crontab snippet for Linux servers using standard cron daemon. |

### Frontend & Internationalization
| Path | Purpose |
| :--- | :--- |
| `frontend/translations/en.json` | English translation dictionary covering all UI labels, market terms, and agronomic warnings. |
| `frontend/translations/ta.json` | Reviewed Tamil translation dictionary with culturally accurate agricultural phrasing. |
| `frontend/services/i18n.js` | Client-side internationalization manager with `localStorage` persistence and dynamic re-rendering. |
| `frontend/components/market_view.js` | Interactive Market Analysis dashboard with filter bars, 6 period cards, and SVG trend charts. |
| `frontend/components/weather_view.js` | Weather dashboard displaying live IMD station observations, rainfall, and severe weather warnings. |
| `frontend/components/status_view.js` | Pipeline status card showing last update, next 06:00 AM update, and protected admin sync trigger. |
| `frontend/components/crop_cards.js` | Recommended crop cards featuring side-by-side Agronomic Suitability and Latest Market Price with Trend Badge. |

---

## 3. Environment Variables Configuration

Create a `.env` file in the project root:

```ini
# ===============================================================================
# Farmlytics — Environment Configuration
# ===============================================================================

# 1. Open Government Data (data.gov.in) API Key for AGMARKNET Mandi Prices
# Register for free at: https://data.gov.in/
DATA_GOV_IN_API_KEY=your_datagov_api_key_here

# 2. India Meteorological Department (IMD) API Gateway Key
# Register at: https://api.imd.gov.in/public/
IMD_API_KEY=your_imd_api_key_here

# 3. Protected Administrator Token for Manual Synchronization Trigger
# Used to authenticate POST /api/admin/sync
ADMIN_SYNC_TOKEN=farmlytics-admin-secure-2026

# 4. Deployment Environment
ENVIRONMENT=production
```

---

## 4. API Registration Instructions

### A. AGMARKNET / data.gov.in
1. Visit [https://data.gov.in/](https://data.gov.in/) and click **Register**.
2. Fill in your details (Indian mobile number / email verification required).
3. Navigate to **My Account** > **API Key** and copy your personal API Key.
4. Set `DATA_GOV_IN_API_KEY=<your_key>` in `.env`.
5. Note: The resource queried is `9ef84268-d588-465a-a308-a864a43d0070` ("Current Daily Price of Various Commodities from Various Markets (Mandi)").

### B. India Meteorological Department (IMD)
1. Visit [https://api.imd.gov.in/public/](https://api.imd.gov.in/public/).
2. Review the API reference at `https://api.imd.gov.in/public/api_reference.html`.
3. Register on the portal to generate an authorized API Key for the `/api/v1/` endpoints.
4. Set `IMD_API_KEY=<your_key>` in `.env`.

### C. NASA POWER
- **No API key is required**. NASA POWER Daily API is open, free, and publicly accessible at `https://power.larc.nasa.gov/`.

---

## 5. Daily Automation (06:00 AM IST) Setup

### Option 1: In-Process FastAPI Lifespan Scheduler
When you start the FastAPI server:
```powershell
python -m uvicorn backend.main:app --reload --port 8000
```
An internal `asyncio` background task automatically calculates the seconds until the next 06:00 AM in the `Asia/Kolkata` timezone and triggers synchronization.

### Option 2: Windows Task Scheduler (Recommended for Windows)
To ensure synchronization runs even when the browser or server terminal is closed:
1. Open PowerShell as Administrator.
2. Run:
   ```powershell
   powershell -ExecutionPolicy Bypass -File "scripts\setup_windows_task.ps1"
   ```
3. A scheduled task named `FarmlyticsDailySync` will be registered to run daily at 06:00 AM IST.
4. To test execution immediately, run:
   ```powershell
   Start-ScheduledTask -TaskName "FarmlyticsDailySync"
   ```

### Option 3: Linux Systemd Timer (Recommended for Production Linux)
1. Copy service and timer units:
   ```bash
   sudo cp scripts/farmlytics-sync.service /etc/systemd/system/
   sudo cp scripts/farmlytics-sync.timer /etc/systemd/system/
   ```
2. Reload systemd and enable timer:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable --now farmlytics-sync.timer
   ```
3. Verify timer schedule:
   ```bash
   systemctl list-timers farmlytics-sync.timer
   ```

---

## 6. Testing & Troubleshooting

### Running the Automated Test Suite
Run pytest to verify all 12 unit tests across external parsing, period calculations, deduplication, and parity:
```powershell
.\.venv\Scripts\pytest.exe backend\tests
```

### Testing Synchronization Manually
Execute the sync runner directly via CLI:
```powershell
.\.venv\Scripts\python.exe scripts\run_daily_sync.py
```

### Triggering Manual Sync via Admin API
```bash
curl -X POST "http://127.0.0.1:8000/api/admin/sync?token=farmlytics-admin-secure-2026"
```

### Provider Resilience Guarantee
- If data.gov.in or IMD returns HTTP 429 / 503 or an API key is unconfigured, previously stored valid data is **never deleted**.
- The system flags status as `Showing Last Available Data` with the exact report date and observation time.
- No random or fabricated data is ever inserted.
