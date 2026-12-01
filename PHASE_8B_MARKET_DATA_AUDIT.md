# FARMLYTICS — PHASE 8B: MARKET DATA & WEATHER COVERAGE AUDIT

**Date:** 2026-12-01

---

## 1. Market Database Audit (`market_prices`)

- **Leaked Test Fixture Found & Remediated:**
  - Located `1` row (`id=451`, `crop_id='groundnut'`, `district='Coimbatore'`, `market='Pollachi Test Market'`, `report_date='2026-11-20'`, `modal_price=6250.0`, `source='AGMARKNET Unit Test'`).
  - **Root Cause:** `backend/tests/test_agmarknet_parser.py::test_duplicate_prevention_upsert()` called `init_db()` and `upsert_market_price()` directly against the production SQLite file (`data/farmlytics.db`) without `tmp_path` isolation.
  - **Remediation:**
    1. Deleted the single leaked row (`DELETE FROM market_prices WHERE source = 'AGMARKNET Unit Test'`).
    2. Isolated `test_duplicate_prevention_upsert()` using `tmp_path` + `monkeypatch.setattr(database, "DB_PATH", test_db)`.
    3. Added regression test `test_no_test_fixtures_in_production_market_db()` in `backend/tests/test_agmarknet_parser.py`.
- **Current Clean Production Database Counts (`5,138` rows):**
  - `AGMARKNET / data.gov.in` (Live Sync): **4,688 rows** (`2026-11-22` to `2026-12-01`)
  - `AGMARKNET / data.gov.in (Official Mandi Baseline)`: **450 rows** (`2025-12-07` to `2026-11-22`)
  - Test fixture rows: **0**

---

## 2. Provenance & Frontend Representation

- **38 Districts × 25 Crops (`950` pairs) Provenance Breakdown (Phase 8 Baseline):**
  - Direct district mandi records: **334** (`35.2%`)
  - Regional reference fallback: **616** (`64.8%`)
  - Provenance labels: `STORED_BASELINE`: **631**, `LIVE_UPSTREAM`: **285**, `CACHED_DATA`: **34**
- **Frontend Audit (`frontend/components/crop_cards.js`):**
  - **Defect Found & Fixed:** `crop_cards.js` previously rendered `"Market Price (AGMARKNET):"` regardless of `market.provenance`, and rendered `"null°C"` when `weather.temperature_c === null`.
  - Updated `crop_cards.js` to explicitly display `"Stored Baseline Ref (Not Live):"` for `STORED_BASELINE`, `"Cached Market Price (AGMARKNET):"` for `CACHED_DATA`, and `"Live Market Price (AGMARKNET):"` only for `LIVE_UPSTREAM`, and guarded `weather.temperature_c !== null`.

---

## 3. Market Trend Limitation (`925 / 950` `insufficient_data` Monthly Trends)

Inspection of all `925` `insufficient_data` monthly trend pairs shows the exact causes:
1. **No direct district records (regional fallback only):** **614 / 925** (`66.4%`) — the district has 0 mandi transactions for that commodity.
2. **Direct district records exist, but `< 2` reporting days in `this_month`:** **295 / 925** (`31.9%`) — live upstream AGMARKNET sync has only `4` distinct recent reporting dates (`2026-11-22` to `2026-12-01`), and individual district-commodity mandis do not trade every day.
3. **Direct district records exist, `< 2` days in BOTH `this_month` and `prior_month`:** **41 / 925** (`4.4%` — overlapping sparse reporting).

- **Conclusion:** This is caused by **sparse source observations and regional fallback**, NOT an aggregation bug. `market_analysis_engine.py` correctly refuses to fabricate trends without `>= 2` days in both current and prior windows.
- **Characterization:** The current market trend feature must be described as **limited / supplementary** (never a primary agronomic driver).

---

## 4. Weather Coverage Audit (`38 / 38` Districts)

- **11 Districts with IMD AWS + Forecasts (`forecast_available = true`):** Coimbatore, Thanjavur, Madurai, Salem, Erode, Tiruchirappalli, Nilgiris, Cuddalore, Dharmapuri, Dindigul, Tirunelveli.
- **27 Districts with NASA POWER Fallback (`forecast_available = false`, `forecast = null`):** All remaining 27 districts use historical/daily meteorological fallback, not live AWS observations or weather forecasts.
- **Limitation Statement:** `"38/38 district coverage"` means every district resolves a valid meteorological source without failing or fabricating data; it does **not** mean all 38 districts have equivalent real-time station or forecast quality.
