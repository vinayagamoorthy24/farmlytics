"""
Phase 8B: Evaluation Failure Analysis & Scoring Audit Script
Traces:
1. All 5 agricultural benchmark disagreements in full calculation detail
2. All 528 climate_risk > 50 AND suitability >= 65 cases -> PHASE_8B_CLIMATE_CONTRADICTION_ANALYSIS.csv
3. Market DB inspection (AGMARKNET Unit Test row + 925/950 trend breakdown)
4. Recommendation distribution histogram & Liebig threshold mechanics
"""
from __future__ import annotations

import csv
import json
import pathlib
import sys
from collections import Counter

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))

from database import get_connection
from engines.crop_engine import analyze_crops
from engines.market_analysis_engine import analyze_crop_market_trends

DATA_DIR = BASE_DIR / "data"
with open(DATA_DIR / "crops.json", encoding="utf-8") as f:
    CROPS = json.load(f)
with open(DATA_DIR / "districts.json", encoding="utf-8") as f:
    DISTRICTS = json.load(f)
with open(DATA_DIR / "climate_constants.json", encoding="utf-8") as f:
    CLIMATE_CONSTANTS = json.load(f)
with open(DATA_DIR / "soil_rules.json", encoding="utf-8") as f:
    SOIL_RULES = json.load(f)

CROP_MAP = {c["id"]: c for c in CROPS}
DIST_MAP = {d["id"]: d for d in DISTRICTS}

SEASONS = ["kharif", "rabi", "summer"]
IRRIGATIONS = ["rainfed", "canal", "borewell"]


def trace_five_disagreements():
    print("\n=== 1. FULL CALCULATION TRACE FOR 5 BENCHMARK DISAGREEMENTS ===")
    cases = [
        ("thanjavur", "kharif", "rice_paddy", "canal"),
        ("ramanathapuram", "kharif", "pearl_millet", "rainfed"),
        ("salem", "kharif", "groundnut", "rainfed"),
        ("nilgiris", "rabi", "potato", "canal"),
        ("nilgiris", "rabi", "wheat", "canal"),
    ]
    traces = []
    for dist_id, season, crop_id, irr in cases:
        d = DIST_MAP[dist_id]
        c = CROP_MAP[crop_id]
        res = analyze_crops(
            crops=[c],
            district=d,
            season=season,
            irrigation=irr,
            previous_crop=None,
            has_residue=False,
            has_fertilizer=False,
            climate_constants=CLIMATE_CONSTANTS,
            soil_rules=SOIL_RULES,
        )
        out = res["crops"][0]
        trace = out["analysisTrace"]
        summary_entry = {
            "district": d["district"],
            "zone": d["agro_climatic_zone"],
            "annual_rain_mm": d["avg_annual_rainfall_mm"],
            "season_rain_share": d["seasonal_rainfall_share"][season],
            "seasonal_temp_c": d["seasonal_temp_avg"][season],
            "rainfall_cv": d["rainfall_cv_percent"],
            "soil": f"{d['soil_type']} ({d['soil_texture']}, {d['soil_drainage']})",
            "season": season,
            "crop": c["name"],
            "crop_water_min_max": [c["water_need_mm_min"], c["water_need_mm_max"]],
            "irrigation": irr,
            "irrigation_capacity_mm": CLIMATE_CONSTANTS["irrigation_capacity"][irr],
            "effective_seasonal_rain_mm": trace["climate"]["effectiveRainfall"],
            "effective_water_supply_mm": trace["water"]["totalEffectiveSupply"],
            "water_adequacy_min_95pct": trace["water"]["biologicalThreshold"],
            "scores": out["scores"],
            "aggregation": trace["aggregation"],
            "climate_details": trace["climate"],
            "reasons": out["reasons"],
            "suitability": out["suitability"],
            "is_infeasible": out["isInfeasible"],
        }
        traces.append(summary_entry)
        print(json.dumps(summary_entry, indent=2))
    return traces


def analyze_528_climate_cases():
    print("\n=== 2. ANALYZING climate_risk > 50 AND suitability >= 65 CASES ===")
    rows = []
    by_dist = Counter()
    by_crop = Counter()
    by_season = Counter()
    by_irr = Counter()
    by_clim_band = Counter()
    by_suit = Counter()

    all_scores_hist = Counter()

    for d in DISTRICTS:
        for s in SEASONS:
            for irr in IRRIGATIONS:
                res = analyze_crops(
                    crops=CROPS,
                    district=d,
                    season=s,
                    irrigation=irr,
                    previous_crop=None,
                    has_residue=False,
                    has_fertilizer=False,
                    climate_constants=CLIMATE_CONSTANTS,
                    soil_rules=SOIL_RULES,
                )
                for c in res["crops"]:
                    suit = c["suitability"]
                    all_scores_hist[suit] += 1
                    clim = c["scores"]["climate"]
                    if clim > 50 and suit >= 65:
                        band = "50.1-55" if clim <= 55 else ("55.1-60" if clim <= 60 else "60.1-65")
                        rows.append({
                            "district": d["district"],
                            "agro_climatic_zone": d["agro_climatic_zone"],
                            "season": s,
                            "irrigation": irr,
                            "crop": c["name"],
                            "climate_risk": round(clim, 2),
                            "soil_risk": c["scores"]["soil"],
                            "water_risk": c["scores"]["water"],
                            "weighted_penalty": c["analysisTrace"]["aggregation"]["weightedAvg"],
                            "final_penalty": c["analysisTrace"]["aggregation"]["finalPenalty"],
                            "selection_mode": c["summary"]["selectionMode"],
                            "limiting_factor": c["summary"]["limitingFactor"],
                            "suitability_score": suit,
                            "risk_level": c["risk_level"],
                        })
                        by_dist[d["district"]] += 1
                        by_crop[c["name"]] += 1
                        by_season[s] += 1
                        by_irr[irr] += 1
                        by_clim_band[band] += 1
                        by_suit[suit] += 1

    csv_path = BASE_DIR / "PHASE_8B_CLIMATE_CONTRADICTION_ANALYSIS.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Total climate_risk > 50 & suitability >= 65 cases: {len(rows)}")
    print("By Season:", dict(by_season))
    print("By Irrigation:", dict(by_irr))
    print("By Climate Risk Band:", dict(by_clim_band))
    print("Top 10 Crops:", by_crop.most_common(10))
    print("Top 10 Districts:", by_dist.most_common(10))
    print("Suitability Score Range:", min(by_suit.keys()), "to", max(by_suit.keys()))
    print("Top Suitability Scores:", by_suit.most_common(10))

    # Distribution histogram bins
    bins = Counter()
    for score, cnt in all_scores_hist.items():
        if score == 0:
            bins["0 (Infeasible/Max Penalty)"] += cnt
        elif score < 35:
            bins["1-34 (Low/Unsuitable)"] += cnt
        elif score < 65:
            bins["35-64 (Moderately Suitable)"] += cnt
        else:
            bins["65-100 (Highly Suitable)"] += cnt
    print("Overall 8,550 Score Bins:", dict(bins))
    print("Exact scores in 35-64:", {k: v for k, v in sorted(all_scores_hist.items()) if 35 <= k < 65})
    return len(rows)


def inspect_market_db_and_trends():
    print("\n=== 3. MARKET DB & TREND CONTINUITY INSPECTION ===")
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, crop_id, commodity, district, market, report_date, modal_price, source, fetched_at FROM market_prices WHERE source = 'AGMARKNET Unit Test'")
        test_rows = [dict(r) for r in cur.fetchall()]
        print("Test-artifact rows found:", test_rows)

        cur.execute("SELECT COUNT(DISTINCT report_date), MIN(report_date), MAX(report_date) FROM market_prices WHERE source = 'AGMARKNET / data.gov.in'")
        live_dates = cur.fetchone()
        print("Live AGMARKNET distinct report_dates, min, max:", tuple(live_dates))

        cur.execute("SELECT report_date, COUNT(*) FROM market_prices WHERE source = 'AGMARKNET / data.gov.in' GROUP BY report_date ORDER BY report_date DESC LIMIT 15")
        print("Recent live AGMARKNET dates & row counts:", cur.fetchall())

        cur.execute("SELECT COUNT(DISTINCT report_date) FROM market_prices WHERE source = 'AGMARKNET / data.gov.in (Official Mandi Baseline)'")
        print("Baseline distinct report_dates:", cur.fetchone()[0])

    # Sample reason why 925/950 have insufficient_data
    reasons_insuff = Counter()
    for d in DISTRICTS:
        for c in CROPS:
            mt = analyze_crop_market_trends(c["id"], d["district"])
            tm = (mt.get("periods") or {}).get("this_month", {})
            if tm.get("trend_code") == "insufficient_data":
                if not mt.get("latest_record"):
                    reasons_insuff["No direct district records (regional fallback only)"] += 1
                else:
                    curr_days = tm.get("reporting_days", 0)
                    prior_days = tm.get("prior_reporting_days", 0)
                    if curr_days < 2 and prior_days < 2:
                        reasons_insuff["Direct district exists, but <2 days in BOTH this_month & prior_month"] += 1
                    elif curr_days < 2:
                        reasons_insuff["Direct district exists, but <2 days in this_month"] += 1
                    elif prior_days < 2:
                        reasons_insuff["Direct district exists, but <2 days in prior_month"] += 1
                    else:
                        reasons_insuff["Other"] += 1
    print("Reasons for 925 insufficient_data monthly trends:", dict(reasons_insuff))


if __name__ == "__main__":
    trace_five_disagreements()
    analyze_528_climate_cases()
    inspect_market_db_and_trends()
