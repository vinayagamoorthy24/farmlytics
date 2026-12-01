"""
===============================================================================
Farmlytics — NASA POWER Climate Data Integration
===============================================================================
Retrieves historical and near-real-time daily agricultural climate observations
from the NASA POWER (Prediction of Worldwide Energy Resources) Daily API.
API Documentation: https://power.larc.nasa.gov/docs/services/api/temporal/daily/
"""

from __future__ import annotations

import time
import logging
from datetime import datetime, date, timedelta
from typing import Any
import httpx

try:
    from database import get_connection, upsert_climate_historical, IST
except ImportError:
    from backend.database import get_connection, upsert_climate_historical, IST

logger = logging.getLogger("farmlytics.nasa_power")

NASA_POWER_BASE_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"

# Representative coordinates for Tamil Nadu districts (Latitude, Longitude)
DISTRICT_COORDINATES: dict[str, tuple[float, float]] = {
    "ariyalur": (11.1401, 79.0786),
    "chengalpattu": (12.6841, 79.9836),
    "chennai": (13.0827, 80.2707),
    "coimbatore": (11.0168, 76.9558),
    "cuddalore": (11.7480, 79.7714),
    "dharmapuri": (12.1211, 78.1582),
    "dindigul": (10.3673, 77.9803),
    "erode": (11.3410, 77.7172),
    "kallakurichi": (11.7383, 78.9639),
    "kancheepuram": (12.8342, 79.7036),
    "kanyakumari": (8.0883, 77.5385),
    "karur": (10.9601, 78.0766),
    "krishnagiri": (12.5186, 78.2137),
    "madurai": (9.9252, 78.1198),
    "mayiladuthurai": (11.1075, 79.6523),
    "nagapattinam": (10.7656, 79.8424),
    "namakkal": (11.2189, 78.1674),
    "nilgiris": (11.4102, 76.6950),
    "perambalur": (11.2342, 78.8820),
    "pudukkottai": (10.3833, 78.8001),
    "ramanathapuram": (9.3639, 78.8395),
    "ranipet": (12.9229, 79.3326),
    "salem": (11.6643, 78.1460),
    "sivagangai": (9.8433, 78.4809),
    "tenkasi": (8.9594, 77.3161),
    "thanjavur": (10.7870, 79.1378),
    "theni": (10.0104, 77.4768),
    "thoothukudi": (8.7642, 78.1348),
    "tiruchirappalli": (10.7905, 78.7047),
    "tirunelveli": (8.7139, 77.7567),
    "tirupattur": (12.4958, 78.5678),
    "tiruppur": (11.1085, 77.3411),
    "tiruvallur": (13.1432, 79.9083),
    "tiruvannamalai": (12.2253, 79.0747),
    "tiruvarur": (10.7725, 79.6365),
    "vellore": (12.9165, 79.1325),
    "viluppuram": (11.9401, 79.4861),
    "virudhunagar": (9.5680, 77.9624),
}


def fetch_and_sync_nasa_power(
    district_id: str = "coimbatore",
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    """
    Fetches daily climate records from NASA POWER for a given district.
    Checks database first so historical dates already cached are not re-fetched.
    """
    clean_id = district_id.lower().replace(" ", "_")
    coords = DISTRICT_COORDINATES.get(clean_id, (11.0168, 76.9558))

    today = datetime.now(IST).date()
    # NASA POWER near-real-time lag is typically 2-3 days
    end_dt = datetime.strptime(end_date, "%Y%m%d").date() if end_date else (today - timedelta(days=3))
    start_dt = datetime.strptime(start_date, "%Y%m%d").date() if start_date else (end_dt - timedelta(days=14))

    start_str = start_dt.strftime("%Y%m%d")
    end_str = end_dt.strftime("%Y%m%d")

    # Check which dates already exist in SQLite
    cached_dates = set()
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT record_date FROM climate_historical
            WHERE district = ? AND record_date BETWEEN ? AND ?
            """,
            (district_id.title(), start_dt.isoformat(), end_dt.isoformat()),
        )
        for row in cursor.fetchall():
            cached_dates.add(row[0])

    # If all requested dates are already cached, return cache hit
    expected_days = (end_dt - start_dt).days + 1
    if len(cached_dates) >= expected_days:
        return {
            "status": "CACHE_HIT",
            "message": f"All {len(cached_dates)} records for {district_id} already cached.",
            "fetched": 0,
            "inserted": 0,
        }

    params = {
        "parameters": "T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,RH2M",
        "community": "AG",
        "longitude": str(coords[1]),
        "latitude": str(coords[0]),
        "start": start_str,
        "end": end_str,
        "format": "JSON",
    }

    records_inserted = 0
    now_ist = datetime.now(IST).isoformat()

    try:
        with httpx.Client(timeout=20.0) as client:
            resp = client.get(NASA_POWER_BASE_URL, params=params)
            if resp.status_code != 200:
                return {
                    "status": "FAILED",
                    "message": f"NASA POWER API returned HTTP {resp.status_code}",
                    "fetched": 0,
                    "inserted": 0,
                }

            data = resp.json()
            param_data = data.get("properties", {}).get("parameter", {})
            t2m_dict = param_data.get("T2M", {})
            t2m_max_dict = param_data.get("T2M_MAX", {})
            t2m_min_dict = param_data.get("T2M_MIN", {})
            prec_dict = param_data.get("PRECTOTCORR", {})
            rh_dict = param_data.get("RH2M", {})

            for d_key, t_val in t2m_dict.items():
                if t_val == -999.0:
                    continue  # NASA POWER null fill-value

                # Parse date from YYYYMMDD to YYYY-MM-DD
                try:
                    iso_date = datetime.strptime(d_key, "%Y%m%d").date().isoformat()
                except ValueError:
                    continue

                row = {
                    "district": district_id.title(),
                    "record_date": iso_date,
                    "temp_avg_c": round(float(t_val), 2),
                    "temp_max_c": round(float(t2m_max_dict.get(d_key, t_val)), 2),
                    "temp_min_c": round(float(t2m_min_dict.get(d_key, t_val)), 2),
                    "rainfall_mm": max(0.0, round(float(prec_dict.get(d_key, 0.0)), 2)),
                    "humidity_pct": round(float(rh_dict.get(d_key, 65.0)), 2),
                    "source": "NASA POWER",
                    "fetched_at": now_ist,
                }
                if upsert_climate_historical(row):
                    records_inserted += 1

            return {
                "status": "SUCCESS",
                "message": f"Successfully retrieved and cached {len(t2m_dict)} daily records from NASA POWER.",
                "fetched": len(t2m_dict),
                "inserted": records_inserted,
            }

    except Exception as exc:
        logger.warning("NASA POWER request failed: %s", exc)
        return {
            "status": "FAILED",
            "message": f"NASA POWER error: {exc}",
            "fetched": 0,
            "inserted": 0,
        }
