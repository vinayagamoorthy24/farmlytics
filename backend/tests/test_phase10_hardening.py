"""
===============================================================================
Farmlytics — Phase 10 Release Hardening & Security Hygiene Test Suite
===============================================================================
Tests:
1. Fresh empty database initialization & reproducible SQLite backup/export
2. FARMLYTICS_DB_PATH environment override behavior
3. Strict AnalyzeRequest validation (season, irrigation, soil, crop, pH)
4. Removal of hardcoded admin fallback tokens & auth enforcement
5. CORS origin restriction & sanitized 500 error responses (no trace leaks)
6. Fixed /services and /models static mounts serving updated frontend files
"""
from __future__ import annotations

import os
import pathlib
import sqlite3
import subprocess
import sys
from contextlib import closing
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

import backend.database as backend_db
from backend.main import app, AnalyzeRequest
from backend.seed_data import seed_baseline_market_data, seed_baseline_weather_data

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]
client = TestClient(app)


def _patch_db_path(monkeypatch, target_db: pathlib.Path) -> None:
    monkeypatch.setattr(backend_db, "DB_PATH", target_db)
    bare_db = sys.modules.get("database")
    if bare_db is not None:
        monkeypatch.setattr(bare_db, "DB_PATH", target_db)


def test_fresh_empty_db_initialization_seed_and_backup(tmp_path, monkeypatch):
    """Verify clean initialization on an empty DB, baseline seeding, and SQLite backup."""
    fresh_db = pathlib.Path(tmp_path) / "nested" / "fresh_farmlytics.db"
    _patch_db_path(monkeypatch, fresh_db)

    backend_db.init_db()
    assert fresh_db.exists()

    with backend_db.get_connection() as conn:
        tables = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        expected_tables = {
            "market_prices",
            "weather_observations",
            "climate_historical",
            "sync_history",
            "sync_locks",
            "daily_schedule_executions",
        }
        assert expected_tables.issubset(tables)

    # Empty DB read endpoints must respond cleanly without crashing
    latest_resp = client.get("/api/market/latest")
    assert latest_resp.status_code == 200
    assert latest_resp.json()["count"] == 0

    health_resp = client.get("/api/market/health")
    assert health_resp.status_code == 200

    # Baseline seeding on fresh DB populates market + weather records
    inserted_count = seed_baseline_market_data()
    seed_baseline_weather_data()
    assert inserted_count > 0

    # Reproducible online backup preserves exact market_prices row count
    backup_path = pathlib.Path(tmp_path) / "backup_farmlytics.db"
    with closing(sqlite3.connect(str(fresh_db))) as src_conn, closing(sqlite3.connect(str(backup_path))) as dst_conn:
        src_conn.backup(dst_conn)

    with closing(sqlite3.connect(str(fresh_db))) as src_conn, closing(sqlite3.connect(str(backup_path))) as dst_conn:
        src_count = src_conn.execute("SELECT COUNT(*) FROM market_prices").fetchone()[0]
        dst_count = dst_conn.execute("SELECT COUNT(*) FROM market_prices").fetchone()[0]
        assert src_count == dst_count > 0


def test_farmlytics_db_path_env_override(tmp_path):
    """Verify FARMLYTICS_DB_PATH configures backend.database.DB_PATH at startup."""
    custom_db = (pathlib.Path(tmp_path) / "custom_env.db").resolve()
    env = os.environ.copy()
    env["FARMLYTICS_DB_PATH"] = str(custom_db)

    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            "import backend.database as db; print(db.DB_PATH.resolve())",
        ],
        cwd=str(PROJECT_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert pathlib.Path(proc.stdout.strip()).resolve() == custom_db


@pytest.mark.parametrize(
    "payload_override",
    [
        {"district": "   "},
        {"season": "monsoon"},
        {"irrigation": "sprinkler_invalid"},
        {"soil_type": "Volcanic Ash"},
        {"soil_texture": "gravel"},
        {"soil_drainage": "swampy"},
        {"previous_crop": "mars_cactus"},
        {"soil_ph": -0.1},
        {"soil_ph": 14.1},
    ],
)
def test_analyze_rejects_invalid_inputs_with_422(payload_override):
    payload = {
        "district": "Coimbatore",
        "season": "kharif",
        "irrigation": "borewell",
    }
    payload.update(payload_override)
    resp = client.post("/api/analyze", json=payload)
    assert resp.status_code == 422


def test_analyze_rejects_non_finite_soil_ph():
    with pytest.raises(ValidationError):
        AnalyzeRequest(
            district="Coimbatore",
            season="kharif",
            irrigation="borewell",
            soil_ph=float("nan"),
        )


def test_analyze_unknown_district_returns_404():
    resp = client.post(
        "/api/analyze",
        json={"district": "Atlantis", "season": "kharif", "irrigation": "borewell"},
    )
    assert resp.status_code == 404


def test_analyze_accepts_valid_aliases_and_boundary_ph():
    for ph_val in (None, 0.0, 6.5, 14.0):
        resp = client.post(
            "/api/analyze",
            json={
                "district": "Coimbatore",
                "season": "Kharif",
                "irrigation": "Borewell",
                "previous_crop": "rice",
                "soil_type": "Red Loam",
                "soil_texture": "loam",
                "soil_drainage": "good",
                "soil_ph": ph_val,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["district_info"]["id"] == "coimbatore"


def test_admin_sync_requires_configured_token():
    with patch.dict(os.environ, {}, clear=True):
        resp_unconfigured = client.post("/api/admin/sync", headers={"X-Admin-Token": "farmlytics-admin-secure-2026"})
        assert resp_unconfigured.status_code == 503

    with patch.dict(os.environ, {"ADMIN_SYNC_TOKEN": "phase10-rotated-token"}, clear=True):
        resp_wrong = client.post("/api/admin/sync", headers={"X-Admin-Token": "farmlytics-admin-secure-2026"})
        assert resp_wrong.status_code == 403

        resp_missing = client.post("/api/admin/sync")
        assert resp_missing.status_code == 403

    with patch.dict(os.environ, {"DATA_GOV_IN_API_KEY": "live_key_without_admin"}, clear=True):
        resp_market = client.post("/api/market/sync")
        assert resp_market.status_code == 503


def test_no_hardcoded_legacy_admin_token_in_code_or_template():
    legacy_token = "farmlytics-admin-secure-2026"
    targets = [
        PROJECT_ROOT / ".env.example",
        PROJECT_ROOT / "backend" / "main.py",
        PROJECT_ROOT / "frontend" / "components" / "status_view.js",
    ]
    for target in targets:
        content = target.read_text(encoding="utf-8")
        assert legacy_token not in content, f"Legacy default admin token leaked in {target}"


def test_sanitized_internal_error_response():
    no_raise_client = TestClient(app, raise_server_exceptions=False)
    with patch(
        "backend.main.orchestrate_crop_recommendations",
        side_effect=RuntimeError("INTERNAL_SECRET_PATH=/var/private/token"),
    ):
        resp = no_raise_client.post(
            "/api/analyze",
            json={"district": "Coimbatore", "season": "kharif", "irrigation": "borewell"},
        )
    assert resp.status_code == 500
    body = resp.json()
    assert body["status"] == "ERROR"
    assert "INTERNAL_SECRET_PATH" not in resp.text
    assert "Traceback" not in resp.text


def test_cors_restricts_untrusted_origins():
    allowed_resp = client.options(
        "/api/analyze",
        headers={
            "Origin": "http://127.0.0.1:8000",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert allowed_resp.headers.get("access-control-allow-origin") == "http://127.0.0.1:8000"

    blocked_resp = client.options(
        "/api/analyze",
        headers={
            "Origin": "https://untrusted.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert "access-control-allow-origin" not in blocked_resp.headers


def test_static_mounts_serve_current_frontend_assets():
    svc_resp = client.get("/services/analysis_service.js")
    assert svc_resp.status_code == 200
    assert "soil_ph" in svc_resp.text

    model_resp = client.get("/models/crop_model.js")
    assert model_resp.status_code == 200
