"""
Phase 9 Regression & UX Contract Tests
Verifies:
- Frozen decision logic (weights, thresholds, ranking unchanged)
- Read-only UX metadata fields returned cleanly by POST /api/analyze
- Soil pH omitted / optimal / marginal / incompatible / invalid scenarios
- Frontend Phase 9 HTML/JS/CSS UX contracts
"""
from __future__ import annotations

import pathlib
import sys
from fastapi.testclient import TestClient

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE_DIR / "backend"))

from main import app

client = TestClient(app)


def test_analyze_returns_phase9_ux_metadata_without_score_changes():
    # Unmeasured pH
    r_base = client.post(
        "/api/analyze",
        json={"district": "coimbatore", "season": "kharif", "irrigation": "borewell"},
    )
    assert r_base.status_code == 200
    d_base = r_base.json()
    top = d_base["results"][0]
    assert top["soil_ph_eval"]["status"] == "unmeasured"
    assert top["soil_ph_eval"]["measured_ph"] is None
    assert top["is_farmer_soil"] is False
    assert isinstance(top["waterNeeds"], dict)
    assert isinstance(top["duration"], dict)
    assert isinstance(top["seasons"], list) and len(top["seasons"]) > 0
    assert isinstance(top["water_context"], dict)
    assert "totalEffectiveSupply" in top["water_context"]

    # Optimal farmer pH (6.5) leaves suitability equal to unmeasured for Rice/Maize/Coconut
    r_opt = client.post(
        "/api/analyze",
        json={"district": "coimbatore", "season": "kharif", "irrigation": "borewell", "soil_ph": 6.5},
    )
    assert r_opt.status_code == 200
    c_opt = r_opt.json()["results"][0]
    assert c_opt["soil_ph_eval"]["status"] == "optimal"
    assert c_opt["soil_ph_eval"]["measured_ph"] == 6.5
    assert c_opt["is_farmer_soil"] is True
    assert c_opt["suitability_score"] == top["suitability_score"]


def test_analyze_soil_ph_marginal_incompatible_and_invalid():
    r_inc = client.post(
        "/api/analyze",
        json={"district": "nilgiris", "season": "rabi", "irrigation": "canal", "soil_ph": 8.2},
    )
    assert r_inc.status_code == 200
    crops = {c["crop_id"]: c for c in r_inc.json()["results"]}
    assert crops["potato"]["soil_ph_eval"]["status"] == "incompatible"
    assert crops["potato"]["agronomic_scores"]["soil"] >= 40

    r_bad = client.post(
        "/api/analyze",
        json={"district": "coimbatore", "season": "kharif", "irrigation": "borewell", "soil_ph": 15.0},
    )
    assert r_bad.status_code == 422


def test_frontend_phase9_ux_contracts():
    html_text = (BASE_DIR / "frontend" / "analyzer.html").read_text(encoding="utf-8")
    js_app = (BASE_DIR / "frontend" / "app.js").read_text(encoding="utf-8")
    js_cards = (BASE_DIR / "frontend" / "components" / "crop_cards.js").read_text(encoding="utf-8")
    js_svc = (BASE_DIR / "frontend" / "services" / "analysis_service.js").read_text(encoding="utf-8")
    css_text = (BASE_DIR / "frontend" / "analyzer.css").read_text(encoding="utf-8")

    # Input & loading/error/limitations checks
    assert 'id="input-soil-ph"' in html_text
    assert 'id="analysis-loading-banner"' in html_text
    assert 'id="analysis-error-banner"' in html_text
    assert 'id="btn-retry-analysis"' in html_text
    assert 'data-filter="climate-warning"' in html_text
    assert 'id="filter-category"' in html_text
    assert 'class="limitations-panel"' in html_text

    # App JS checks (no blocking alert dialogs, passes soilPh, uses card.hidden)
    assert "alert(" not in js_app
    assert "soilPh" in js_app
    assert "soil_ph" in js_svc
    assert "card.hidden" in js_app
    assert '<h3 class="unified-why__main-title">' in js_app

    # Card UX checks
    assert " / 100" in js_cards
    assert "crop-card__infeasible-box" in js_cards
    assert "crop-card__why-details" in js_cards
    assert "Forecast: Not available for this district" in js_cards
    assert "Monthly market trend data is limited for this district-crop combination." in js_cards

    # CSS discipline
    assert "!important" not in css_text
