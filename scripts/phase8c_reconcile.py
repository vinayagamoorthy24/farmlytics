"""
Phase 8C Diagnostic: Market Database & 950 District-Crop Pair Reconciliation
"""
from __future__ import annotations

import json
import pathlib
import sys
from collections import Counter

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))

from database import get_connection
from engines.market_analysis_engine import analyze_crop_market_trends

DATA_DIR = BASE_DIR / "data"
with open(DATA_DIR / "crops.json", encoding="utf-8") as f:
    CROPS = json.load(f)
with open(DATA_DIR / "districts.json", encoding="utf-8") as f:
    DISTRICTS = json.load(f)


def main():
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [r[0] for r in cur.fetchall()]
        print("Tables:", tables)

        cur.execute("SELECT COUNT(*) FROM market_prices")
        print("Total market_prices:", cur.fetchone()[0])

        cur.execute(
            "SELECT source, COUNT(*), MIN(report_date), MAX(report_date), MIN(fetched_at), MAX(fetched_at) "
            "FROM market_prices GROUP BY source"
        )
        print("\nBy source:")
        for r in cur.fetchall():
            print(" ", tuple(r))

        cur.execute(
            "SELECT substr(fetched_at, 1, 10) AS fdate, source, COUNT(*) "
            "FROM market_prices GROUP BY fdate, source ORDER BY fdate DESC"
        )
        print("\nBy fetched_at date & source:")
        for r in cur.fetchall():
            print(" ", tuple(r))

        cur.execute(
            "SELECT report_date, source, COUNT(*) FROM market_prices "
            "GROUP BY report_date, source ORDER BY report_date DESC LIMIT 20"
        )
        print("\nTop 20 report_dates:")
        for r in cur.fetchall():
            print(" ", tuple(r))

        cur.execute(
            "SELECT COUNT(*) FROM ("
            "SELECT crop_id, district, market, variety, report_date FROM market_prices "
            "GROUP BY crop_id, district, market, variety, report_date HAVING COUNT(*) > 1)"
        )
        print("\nDuplicate (crop_id, district, market, variety, report_date) groups:", cur.fetchone()[0])

        cur.execute(
            "SELECT COUNT(*) FROM market_prices WHERE LOWER(source) LIKE '%test%' OR LOWER(market) LIKE '%test market%'"
        )
        print("Test rows in market_prices:", cur.fetchone()[0])

        if "sync_logs" in tables:
            cur.execute("SELECT * FROM sync_logs ORDER BY id DESC LIMIT 15")
            print("\nRecent sync_logs:")
            for r in cur.fetchall():
                print(" ", dict(r))

    # Reconcile all 950 pairs mutually exclusively
    direct_count = 0
    regional_count = 0
    no_data_count = 0
    prov_counts = Counter()
    trend_counts = Counter()
    insuff_breakdown = Counter()
    non_insuff_breakdown = Counter()

    for d in DISTRICTS:
        for c in CROPS:
            mt = analyze_crop_market_trends(c["id"], d["district"])
            prov = (mt.get("source") or {}).get("provenance", "UNKNOWN")
            prov_counts[prov] += 1
            tm = (mt.get("periods") or {}).get("this_month", {})
            tcode = tm.get("trend_code", "insufficient_data")
            trend_counts[tcode] += 1

            has_direct = mt.get("latest_record") is not None
            has_reg = mt.get("regional_reference") is not None
            if has_direct:
                direct_count += 1
            elif has_reg:
                regional_count += 1
            else:
                no_data_count += 1

            if tcode == "insufficient_data":
                curr_d = tm.get("reporting_days", 0)
                prior_d = tm.get("prior_reporting_days", 0)
                if not has_direct:
                    insuff_breakdown["Regional-only (0 direct district records)"] += 1
                elif curr_d < 2 and prior_d < 2:
                    insuff_breakdown["Direct exists: BOTH this_month <2 AND prior_month <2"] += 1
                elif curr_d < 2:
                    insuff_breakdown["Direct exists: ONLY this_month <2 (prior >=2)"] += 1
                elif prior_d < 2:
                    insuff_breakdown["Direct exists: ONLY prior_month <2 (this_month >=2)"] += 1
                else:
                    insuff_breakdown["Direct exists: other"] += 1
            else:
                non_insuff_breakdown[f"{tcode} (direct={has_direct})"] += 1

    print("\n=== 950 PAIR RECONCILIATION (CURRENT DB) ===")
    print("Direct:", direct_count, "Regional:", regional_count, "None:", no_data_count, "Sum:", direct_count + regional_count + no_data_count)
    print("Provenance:", dict(prov_counts))
    print("Monthly trend codes:", dict(trend_counts))
    print("Insufficient breakdown (sum =", sum(insuff_breakdown.values()), "):", dict(insuff_breakdown))
    print("Sufficient breakdown (sum =", sum(non_insuff_breakdown.values()), "):", dict(non_insuff_breakdown))


if __name__ == "__main__":
    main()
