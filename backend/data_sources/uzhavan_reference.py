"""
===============================================================================
Farmlytics — Tamil Nadu Uzhavan App Reference Documentation
===============================================================================
Reference integration for Tamil Nadu Department of Agriculture Farmer Services:
Portal: https://tnagriculture.in/people_app/
Covers:
1. Uzhavan Santhai (Farmers' Direct Markets) across all 38 districts.
2. TN Seed and Input Schemes.
3. District Agricultural Weather Advisories.
"""

from __future__ import annotations

UZHAVAN_SERVICE_REFERENCE = {
    "app_name": "Uzhavan App (உழவன் செயலி)",
    "authority": "Department of Agriculture and Farmers Welfare, Government of Tamil Nadu",
    "portal_url": "https://tnagriculture.in/people_app/",
    "key_services": [
        "Daily Market Prices (Uzhavan Santhai & Regulated Markets)",
        "Weather Forecasts & Agro-advisories (TNAU / IMD)",
        "Crop Insurance Status (PMFBY)",
        "Farm Machinery Custom Hiring Center (CHC) Booking",
        "Subsidized Seeds and Bio-fertilizer Stock Availability",
        "Dam Water Levels and Canal Irrigation Schedules",
    ],
    "notes": (
        "Uzhavan app mobile interface is primarily citizen-facing without public REST tokens. "
        "Farmlytics references its official mandi classifications and district extension advisories "
        "as a localized ground-truth authority."
    ),
}
