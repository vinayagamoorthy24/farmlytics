"""
===============================================================================
Farmlytics — Standalone Daily Synchronization Runner
===============================================================================
Executed daily at 06:00 AM IST by:
- Windows Task Scheduler (setup_windows_task.ps1)
- Linux Systemd Timer (farmlytics-sync.timer)
- Linux Cron (crontab)
- Manual CLI invocation
"""

from __future__ import annotations

import sys
import pathlib

# Add project root to sys.path
PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from backend.sync.sync_service import run_full_synchronization


def main():
    print("=================================================================")
    print("Farmlytics — Scheduled Agricultural Data Synchronization Engine")
    print("Timezone: Asia/Kolkata (IST)")
    print("=================================================================")
    force = "--force" in sys.argv
    result = run_full_synchronization(triggered_by="OS_SCHEDULER_06_AM", force=force)
    print(f"Status: {result.get('status')}")
    print(f"Message: {result.get('message')}")
    print(f"Total Fetched: {result.get('total_fetched', 0)}")
    print(f"Total Inserted: {result.get('total_inserted', 0)}")
    print(f"Duration: {result.get('duration_seconds', 0)} seconds")
    print(f"Next Scheduled Run: {result.get('next_scheduled_run')}")
    print("=================================================================")

    if result.get("status") == "ERROR":
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
