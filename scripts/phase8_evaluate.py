"""
Phase 8: Reproducible System Evaluation, Benchmarking & Performance Analysis Script
Generates:
- PHASE_8_RECOMMENDATION_DISTRIBUTION.csv
- PHASE_8_AGRICULTURAL_BENCHMARK.csv
- PHASE_8_PERFORMANCE_RESULTS.csv
And prints structured metrics for PHASE_8_SYSTEM_EVALUATION_REPORT.md.
"""
from __future__ import annotations

import concurrent.futures
import csv
import json
import os
import pathlib
import platform
import statistics
import sys
import time
from collections import Counter

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))

from fastapi.testclient import TestClient
from main import app
from database import get_connection
from engines.crop_engine import analyze_crops
from engines.market_analysis_engine import analyze_crop_market_trends
from engines.recommendation_orchestrator import orchestrate_crop_recommendations
from engines.weather_engine import get_weather_coverage_diagnostics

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


def percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = (len(sorted_vals) - 1) * (pct / 100.0)
    lo = int(idx)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = idx - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def run_recommendation_distribution() -> dict:
    print("\n--- 1. Running Recommendation Distribution Experiment (38 x 3 x 3 = 342 scenarios) ---")
    rows = []
    all_scores = []
    tier_counts = Counter()
    irrigation_stats = {irr: {"feasible": 0, "infeasible": 0, "scores": []} for irr in IRRIGATIONS}
    season_stats = {s: {"feasible": 0, "infeasible": 0, "scores": []} for s in SEASONS}
    anomalies = []
    district_signatures = {}

    for d in DISTRICTS:
        sig_parts = []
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
                crops_out = res["crops"]
                feasible = [c for c in crops_out if not c["isInfeasible"]]
                infeasible = [c for c in crops_out if c["isInfeasible"]]
                safe_cnt = sum(1 for c in crops_out if not c["isInfeasible"] and c["suitability"] >= 65)
                mod_cnt = sum(1 for c in crops_out if not c["isInfeasible"] and 35 <= c["suitability"] < 65)
                low_cnt = sum(1 for c in crops_out if c["isInfeasible"] or c["suitability"] < 35)

                scores = [c["suitability"] for c in crops_out]
                all_scores.extend(scores)
                tier_counts["Highly Suitable (>=65)"] += safe_cnt
                tier_counts["Moderately Suitable (35-64)"] += mod_cnt
                tier_counts["Low / Unsuitable (<35 or Infeasible)"] += low_cnt

                irrigation_stats[irr]["feasible"] += len(feasible)
                irrigation_stats[irr]["infeasible"] += len(infeasible)
                irrigation_stats[irr]["scores"].extend(scores)

                season_stats[s]["feasible"] += len(feasible)
                season_stats[s]["infeasible"] += len(infeasible)
                season_stats[s]["scores"].extend(scores)

                # Anomaly check: high suitability (>=65) despite high climate risk (>50)
                for c in feasible:
                    if c["suitability"] >= 65 and c["scores"]["climate"] > 50:
                        anomalies.append(
                            f"{d['district']} {s} {irr} {c['name']}: suitability={c['suitability']} with climate_risk={c['scores']['climate']}"
                        )

                top_crop = crops_out[0]
                sig_parts.append((s, irr, tuple((c["crop_id"], c["suitability"]) for c in crops_out[:3])))

                rows.append({
                    "district_id": d["id"],
                    "district": d["district"],
                    "agro_climatic_zone": d["agro_climatic_zone"],
                    "season": s,
                    "irrigation": irr,
                    "total_crops": len(crops_out),
                    "feasible_crops": len(feasible),
                    "infeasible_crops": len(infeasible),
                    "highly_suitable_count": safe_cnt,
                    "moderately_suitable_count": mod_cnt,
                    "low_unsuitable_count": low_cnt,
                    "mean_suitability": round(statistics.mean(scores), 2),
                    "max_suitability": max(scores),
                    "top_crop": top_crop["name"],
                    "top_crop_score": top_crop["suitability"],
                })
        district_signatures[d["id"]] = tuple(sig_parts)

    # Check identical district outputs
    sig_groups = {}
    for did, sig in district_signatures.items():
        sig_groups.setdefault(sig, []).append(did)
    identical_districts = [grp for grp in sig_groups.values() if len(grp) > 1]

    # Consistency check: repeat Coimbatore kharif borewell 5 times
    repeat_results = []
    for _ in range(5):
        r = analyze_crops(
            crops=CROPS,
            district=DIST_MAP["coimbatore"],
            season="kharif",
            irrigation="borewell",
            previous_crop=None,
            has_residue=False,
            has_fertilizer=False,
            climate_constants=CLIMATE_CONSTANTS,
            soil_rules=SOIL_RULES,
        )
        repeat_results.append([(c["crop_id"], c["suitability"], c["rank"]) for c in r["crops"]])
    is_deterministic = all(x == repeat_results[0] for x in repeat_results)

    csv_path = BASE_DIR / "PHASE_8_RECOMMENDATION_DISTRIBUTION.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    summary = {
        "total_scenarios": len(rows),
        "total_crop_evaluations": len(all_scores),
        "tier_counts": dict(tier_counts),
        "score_mean": round(statistics.mean(all_scores), 2),
        "score_median": statistics.median(all_scores),
        "score_stdev": round(statistics.stdev(all_scores), 2),
        "irrigation_summary": {
            irr: {
                "feasible": v["feasible"],
                "infeasible": v["infeasible"],
                "mean_score": round(statistics.mean(v["scores"]), 2),
            }
            for irr, v in irrigation_stats.items()
        },
        "season_summary": {
            s: {
                "feasible": v["feasible"],
                "infeasible": v["infeasible"],
                "mean_score": round(statistics.mean(v["scores"]), 2),
            }
            for s, v in season_stats.items()
        },
        "is_deterministic": is_deterministic,
        "identical_district_groups": identical_districts,
        "anomalies": anomalies[:10],
        "anomaly_count": len(anomalies),
    }
    print("Distribution Summary:", json.dumps(summary, indent=2))
    return summary


def run_agricultural_benchmark() -> dict:
    print("\n--- 2. Running Agricultural Reference Benchmark (TNAU / ICAR Ground Truth) ---")
    cases = [
        ("thanjavur", "kharif", "rice_paddy", "canal", "Highly Suitable", "TNAU Agritech Portal — Cauvery Delta Zone (Kuruvai/Samba Paddy)", "https://agritech.tnau.ac.in"),
        ("thanjavur", "rabi", "black_gram", "rainfed", "Suitable (Rice-Fallow / Residual Moisture)", "TNAU Agritech Portal — Rice-Fallow Blackgram in Delta", "https://agritech.tnau.ac.in"),
        ("erode", "kharif", "turmeric", "canal", "Suitable (Irrigated Kharif Turmeric)", "TNAU Agritech Portal — Spices / Turmeric (Erode)", "https://agritech.tnau.ac.in"),
        ("erode", "kharif", "turmeric", "rainfed", "Unsuitable / High Risk (Water Deficit)", "TNAU Agritech Portal — Turmeric requires 1,200-1,280 mm irrigated", "https://agritech.tnau.ac.in"),
        ("coimbatore", "kharif", "coconut", "borewell", "Highly Suitable (Irrigated Plantation)", "TNAU Agritech Portal — Coconut (Western Zone)", "https://agritech.tnau.ac.in"),
        ("coimbatore", "kharif", "coconut", "rainfed", "Unsuitable / Moisture Stressed (Low Annual Rain 666mm)", "TNAU Agritech Portal — Coconut requires 1,500-2,000 mm or irrigation", "https://agritech.tnau.ac.in"),
        ("madurai", "summer", "cotton", "borewell", "Suitable (Summer Irrigated Chithirai Pattam)", "TNAU Agritech Portal — Cotton (Summer Irrigated)", "https://agritech.tnau.ac.in"),
        ("madurai", "summer", "cotton", "rainfed", "Unsuitable (Summer Rainfed Deficit)", "TNAU Agritech Portal — Summer cotton requires irrigation", "https://agritech.tnau.ac.in"),
        ("ramanathapuram", "kharif", "pearl_millet", "rainfed", "Suitable (Dryland Drought-Tolerant Millet)", "TNAU Agritech Portal — Cumbu (Dryland Southern Zone)", "https://agritech.tnau.ac.in"),
        ("ramanathapuram", "summer", "rice_paddy", "rainfed", "Unsuitable (Severe Water Deficit)", "TNAU Agritech Portal — Paddy requires 1,200-1,500 mm", "https://agritech.tnau.ac.in"),
        ("nilgiris", "rabi", "potato", "canal", "Suitable (Hilly Zone Cool Tuberization)", "TNAU / ICAR-CPRI Potato Guidelines (Nilgiris)", "https://agritech.tnau.ac.in"),
        ("nilgiris", "rabi", "wheat", "canal", "Suitable (Hilly Zone Cool Chilling)", "TNAU / ICAR-IIWBR Wheat Zones (Nilgiris)", "https://agritech.tnau.ac.in"),
        ("thanjavur", "rabi", "wheat", "canal", "Unsuitable (Tropical Plain Heat)", "TNAU / ICAR-IIWBR (Wheat unviable in TN plains)", "https://agritech.tnau.ac.in"),
        ("thanjavur", "rabi", "mustard", "canal", "Unsuitable (Warm Tropical Plain)", "ICAR / eAgri Rapeseed-Mustard (18-25C cool-season)", "https://eagri.org"),
        ("krishnagiri", "rabi", "finger_millet", "borewell", "Suitable (North Western Zone Ragi)", "TNAU Agritech Portal — Finger Millet (Ragi)", "https://agritech.tnau.ac.in"),
        ("kanyakumari", "kharif", "rice_paddy", "canal", "Suitable (High Rainfall Zone)", "TNAU Agritech Portal — High Rainfall Zone", "https://agritech.tnau.ac.in"),
        ("salem", "kharif", "groundnut", "rainfed", "Suitable (North Western Zone Rainfed Oilseed)", "TNAU Agritech Portal — Groundnut (Adipattam)", "https://agritech.tnau.ac.in"),
        ("dindigul", "rabi", "wheat", "canal", "Zone-Dependent (Unsuitable in Plains / Suitable in Kodaikanal Hills)", "TNAU Agro-Climatic Zones (Dindigul Multi-Zone)", "https://agritech.tnau.ac.in"),
    ]

    results = []
    agree_cnt = 0
    partial_cnt = 0
    disagree_cnt = 0

    for dist_id, season, crop_id, irr, ref_suit, ref_src, ref_url in cases:
        res = analyze_crops(
            crops=[CROP_MAP[crop_id]],
            district=DIST_MAP[dist_id],
            season=season,
            irrigation=irr,
            previous_crop=None,
            has_residue=False,
            has_fertilizer=False,
            climate_constants=CLIMATE_CONSTANTS,
            soil_rules=SOIL_RULES,
        )
        c = res["crops"][0]
        score = c["suitability"]
        is_inf = c["isInfeasible"]
        tier = "Low / Unsuitable" if (is_inf or score < 35) else ("Highly Suitable" if score >= 65 else "Moderately Suitable")

        ref_is_unsuitable = "Unsuitable" in ref_suit
        ref_is_zone_dep = "Zone-Dependent" in ref_suit
        farm_is_unsuitable = (tier == "Low / Unsuitable")

        if ref_is_zone_dep:
            status = "Partial / Limitation"
            partial_cnt += 1
            expl = "Farmlytics evaluates Dindigul using primary Western Zone only; marks Wheat infeasible district-wide, missing Kodaikanal Hilly Zone pocket."
        elif ref_is_unsuitable == farm_is_unsuitable:
            status = "Agree"
            agree_cnt += 1
            expl = f"Farmlytics ({tier}, {score}%) aligns with reference ({ref_suit})."
        else:
            status = "Disagree"
            disagree_cnt += 1
            expl = f"Farmlytics returned {tier} ({score}%, infeasible={is_inf}, factor={c['summary']['limitingFactor']}) vs reference {ref_suit}."

        results.append({
            "district": DIST_MAP[dist_id]["district"],
            "season": season,
            "crop": CROP_MAP[crop_id]["name"],
            "irrigation": irr,
            "reference_suitability": ref_suit,
            "reference_source": ref_src,
            "reference_url": ref_url,
            "farmlytics_score": score,
            "farmlytics_tier": tier,
            "farmlytics_infeasible": is_inf,
            "agreement": status,
            "explanation": expl,
        })

    csv_path = BASE_DIR / "PHASE_8_AGRICULTURAL_BENCHMARK.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    summary = {
        "total_cases": len(results),
        "agree": agree_cnt,
        "partial_limitation": partial_cnt,
        "disagree": disagree_cnt,
    }
    print("Benchmark Summary:", json.dumps(summary, indent=2))
    return summary


def run_weather_and_market_evaluation() -> dict:
    print("\n--- 3. Running Weather & Market Data Evaluation ---")
    weather_diag = get_weather_coverage_diagnostics()

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*), MIN(report_date), MAX(report_date) FROM market_prices")
        total_rows, min_date, max_date = cur.fetchone()
        cur.execute("SELECT source, COUNT(*) FROM market_prices GROUP BY source")
        source_breakdown = dict(cur.fetchall())

    # Check coverage across 38 districts x 25 crops
    direct_hits = 0
    regional_ref_hits = 0
    no_data_hits = 0
    provenance_counts = Counter()
    trend_counts = Counter()

    for d in DISTRICTS:
        for c in CROPS:
            mt = analyze_crop_market_trends(c["id"], d["district"])
            prov = (mt.get("source") or {}).get("provenance", "UNKNOWN")
            provenance_counts[prov] += 1
            tr = (mt.get("periods") or {}).get("this_month", {}).get("trend_code", "insufficient_data")
            trend_counts[tr] += 1
            if mt.get("latest_record"):
                direct_hits += 1
            elif mt.get("regional_reference"):
                regional_ref_hits += 1
            else:
                no_data_hits += 1

    summary = {
        "weather": {
            "total_districts": weather_diag.get("total_districts"),
            "imd_districts": weather_diag.get("imd_direct"),
            "nasa_power_fallback_districts": weather_diag.get("nasa_power"),
            "forecast_available": weather_diag.get("forecast_available"),
            "missing_weather": weather_diag.get("missing_weather"),
        },
        "market_db": {
            "total_records": total_rows,
            "min_report_date": min_date,
            "max_report_date": max_date,
            "source_breakdown": source_breakdown,
        },
        "market_coverage_38x25": {
            "total_pairs": len(DISTRICTS) * len(CROPS),
            "direct_district_records": direct_hits,
            "regional_reference_fallback": regional_ref_hits,
            "no_market_data": no_data_hits,
            "provenance_counts": dict(provenance_counts),
            "monthly_trend_counts": dict(trend_counts),
        },
    }
    print("Weather & Market Summary:", json.dumps(summary, indent=2))
    return summary


def run_soil_ph_sensitivity() -> list[dict]:
    print("\n--- 4. Running Soil pH Sensitivity Analysis ---")
    scenarios = [
        ("coimbatore", "kharif", "borewell", "rice_paddy", [None, 6.5, 5.2, 4.0]),
        ("coimbatore", "kharif", "borewell", "maize", [None, 6.8, 5.7, 4.5]),
        ("nilgiris", "rabi", "canal", "potato", [None, 5.5, 6.8, 8.2]),
        ("erode", "kharif", "canal", "turmeric", [None, 6.0, 4.8, 8.5]),
    ]
    rows = []
    for dist_id, season, irr, crop_id, ph_vals in scenarios:
        for ph in ph_vals:
            override = {"soil_ph": ph} if ph is not None else None
            res = analyze_crops(
                crops=[CROP_MAP[crop_id]],
                district=DIST_MAP[dist_id],
                season=season,
                irrigation=irr,
                previous_crop=None,
                has_residue=False,
                has_fertilizer=False,
                climate_constants=CLIMATE_CONSTANTS,
                soil_rules=SOIL_RULES,
                soil_override=override,
            )
            c = res["crops"][0]
            score = c["suitability"]
            tier = "Low / Unsuitable" if (c["isInfeasible"] or score < 35) else ("Highly Suitable" if score >= 65 else "Moderately Suitable")
            rows.append({
                "district": DIST_MAP[dist_id]["district"],
                "crop": CROP_MAP[crop_id]["name"],
                "soil_ph_input": "Unmeasured (None)" if ph is None else ph,
                "ph_status": c["soil_ph_eval"]["status"],
                "ph_penalty": c["soil_ph_eval"]["penalty"],
                "soil_risk": c["scores"]["soil"],
                "suitability_score": score,
                "tier": tier,
            })
    print(json.dumps(rows, indent=2))
    return rows


def run_performance_evaluation() -> list[dict]:
    print("\n--- 5. Running Software Performance Evaluation ---")
    client = TestClient(app)
    perf_rows = []

    endpoints = [
        ("GET /api/sync/status", "GET", "/api/sync/status", None, 20),
        ("GET /api/weather/current?district=coimbatore", "GET", "/api/weather/current?district=coimbatore", None, 10),
        ("GET /api/market/health", "GET", "/api/market/health", None, 15),
        ("POST /api/analyze (Coimbatore Kharif Borewell)", "POST", "/api/analyze", {"district": "coimbatore", "season": "kharif", "irrigation": "borewell"}, 15),
        ("POST /api/recommendations (Coimbatore Kharif Borewell)", "POST", "/api/recommendations", {"district": "coimbatore", "season": "kharif", "irrigation": "borewell"}, 15),
        ("POST /api/recommendations (Ramanathapuram Summer Rainfed)", "POST", "/api/recommendations", {"district": "ramanathapuram", "season": "summer", "irrigation": "rainfed"}, 15),
    ]

    for label, method, url, payload, n_runs in endpoints:
        latencies_ms = []
        errors = 0
        for _ in range(n_runs):
            t0 = time.perf_counter()
            if method == "GET":
                r = client.get(url)
            else:
                r = client.post(url, json=payload)
            dt = (time.perf_counter() - t0) * 1000.0
            latencies_ms.append(dt)
            if r.status_code != 200:
                errors += 1
        latencies_ms.sort()
        perf_rows.append({
            "benchmark": label,
            "concurrency": 1,
            "requests": n_runs,
            "errors": errors,
            "error_rate_pct": round((errors / n_runs) * 100.0, 2),
            "min_ms": round(latencies_ms[0], 2),
            "avg_ms": round(statistics.mean(latencies_ms), 2),
            "median_ms": round(statistics.median(latencies_ms), 2),
            "p95_ms": round(percentile(latencies_ms, 95), 2),
            "max_ms": round(latencies_ms[-1], 2),
        })

    # Concurrent Test: 10 threads x 2 requests = 20 concurrent requests to /api/recommendations
    def worker_call(_):
        t0 = time.perf_counter()
        r = client.post("/api/recommendations", json={"district": "madurai", "season": "rabi", "irrigation": "canal"})
        return (time.perf_counter() - t0) * 1000.0, r.status_code

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        res_list = list(ex.map(worker_call, range(20)))
    conc_lat = sorted(x[0] for x in res_list)
    conc_err = sum(1 for x in res_list if x[1] != 200)
    perf_rows.append({
        "benchmark": "POST /api/recommendations (10-Thread Concurrent)",
        "concurrency": 10,
        "requests": 20,
        "errors": conc_err,
        "error_rate_pct": round((conc_err / 20) * 100.0, 2),
        "min_ms": round(conc_lat[0], 2),
        "avg_ms": round(statistics.mean(conc_lat), 2),
        "median_ms": round(statistics.median(conc_lat), 2),
        "p95_ms": round(percentile(conc_lat, 95), 2),
        "max_ms": round(conc_lat[-1], 2),
    })

    # Direct SQLite query performance
    db_lat = []
    with get_connection() as conn:
        cur = conn.cursor()
        for _ in range(50):
            t0 = time.perf_counter()
            cur.execute("SELECT * FROM market_prices WHERE crop_id = 'rice_paddy' AND LOWER(district) = 'thanjavur' ORDER BY report_date DESC LIMIT 10")
            cur.fetchall()
            db_lat.append((time.perf_counter() - t0) * 1000.0)
    db_lat.sort()
    perf_rows.append({
        "benchmark": "SQLite Direct Query (market_prices lookup)",
        "concurrency": 1,
        "requests": 50,
        "errors": 0,
        "error_rate_pct": 0.0,
        "min_ms": round(db_lat[0], 2),
        "avg_ms": round(statistics.mean(db_lat), 2),
        "median_ms": round(statistics.median(db_lat), 2),
        "p95_ms": round(percentile(db_lat, 95), 2),
        "max_ms": round(db_lat[-1], 2),
    })

    csv_path = BASE_DIR / "PHASE_8_PERFORMANCE_RESULTS.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(perf_rows[0].keys()))
        writer.writeheader()
        writer.writerows(perf_rows)

    print("Performance Results:", json.dumps(perf_rows, indent=2))
    return perf_rows


def run_explainability_audit() -> dict:
    print("\n--- 6. Running Explainability Verification ---")
    sample_districts = ["coimbatore", "thanjavur", "ariyalur", "ramanathapuram", "nilgiris"]
    checked = 0
    failures = []

    for did in sample_districts:
        res = orchestrate_crop_recommendations(
            crops=CROPS,
            district_info=DIST_MAP[did],
            season="kharif",
            irrigation="borewell",
            climate_constants=CLIMATE_CONSTANTS,
            soil_rules=SOIL_RULES,
        )
        for r in res.results:
            checked += 1
            why = r.why_recommended
            if not (why.climate_compatibility and why.soil_compatibility and why.irrigation_suitability and why.crop_rotation_considerations and why.weather_related_risks and why.market_price_information):
                failures.append(f"{did}/{r.crop_id}: missing pillar")
            if not r.ranking_rationale or f"#{r.rank}" not in r.ranking_rationale:
                failures.append(f"{did}/{r.crop_id}: rank mismatch in rationale")
            if r.market_context.provenance == "STORED_BASELINE" and "Latest live AGMARKNET" in why.market_price_information:
                failures.append(f"{did}/{r.crop_id}: STORED_BASELINE mislabeled as live")

    summary = {"recommendations_checked": checked, "failures": failures, "passed": len(failures) == 0}
    print("Explainability Summary:", json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    env = {
        "os": platform.platform(),
        "python": platform.python_version(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
    }
    print("Environment:", json.dumps(env, indent=2))
    dist_sum = run_recommendation_distribution()
    bench_sum = run_agricultural_benchmark()
    wm_sum = run_weather_and_market_evaluation()
    ph_sum = run_soil_ph_sensitivity()
    perf_sum = run_performance_evaluation()
    exp_sum = run_explainability_audit()
