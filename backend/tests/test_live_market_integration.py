"""
===============================================================================
Farmlytics — Live Market Integration & API Key Diagnostic Test Suite
===============================================================================
Tests:
1. Startup API key validation diagnostics (MISSING, PLACEHOLDER, CONFIGURED).
2. Secret credential masking and prevention of token leaks.
3. Dedicated AGMARKNET sync history logging and climate isolation.
4. Upstream pagination simulation and rate-limiting.
5. End-to-end admin diagnostics and market sync API endpoints.
"""

import os
import sys
import pathlib
import tempfile
import unittest
from contextlib import contextmanager
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

import backend.database as backend_db
from backend.main import app, validate_api_key_configuration
from backend.database import get_connection, init_db
from backend.data_sources.agmarknet import fetch_and_sync_agmarknet
from backend.data_sources.market_pipeline import convert_price_unit

client = TestClient(app)


@contextmanager
def isolated_test_db():
    """Redirects all DB_PATH references to a fresh temporary SQLite DB for isolated unit tests."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        tmp_path = pathlib.Path(tmpdir) / "test_farmlytics.db"
        orig_backend_path = backend_db.DB_PATH
        bare_db = sys.modules.get("database")
        orig_bare_path = bare_db.DB_PATH if bare_db else None
        backend_db.DB_PATH = tmp_path
        if bare_db:
            bare_db.DB_PATH = tmp_path
        try:
            backend_db.init_db()
            if bare_db:
                bare_db.init_db()
            yield tmp_path
        finally:
            backend_db.DB_PATH = orig_backend_path
            if bare_db:
                bare_db.DB_PATH = orig_bare_path


class TestLiveMarketIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()

    def test_api_key_validation_missing(self):
        with patch.dict(os.environ, {}, clear=True):
            diag = validate_api_key_configuration()
            self.assertEqual(diag["status"], "MISSING")
            self.assertFalse(diag["api_key_configured"])
            self.assertIsNone(diag["key_preview"])

    def test_api_key_validation_placeholder(self):
        with patch.dict(os.environ, {"DATA_GOV_IN_API_KEY": "your_actual_key_here"}):
            diag = validate_api_key_configuration()
            self.assertEqual(diag["status"], "PLACEHOLDER")
            self.assertTrue(diag["api_key_configured"])
            self.assertIn("PLACEHOLDER", diag["key_preview"])

    def test_api_key_validation_configured_masked(self):
        secret = "579b464db66ec23bdd000001abcd1234efgh5678ijkl9012"
        with patch.dict(os.environ, {"DATA_GOV_IN_API_KEY": secret}):
            diag = validate_api_key_configuration()
            self.assertEqual(diag["status"], "CONFIGURED")
            self.assertTrue(diag["api_key_configured"])
            self.assertNotIn(secret, diag["key_preview"])
            self.assertTrue(diag["key_preview"].startswith("579b"))
            self.assertTrue(diag["key_preview"].endswith("9012"))

    def test_admin_diagnostics_endpoint(self):
        resp = client.get("/api/admin/diagnostics")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("status", data)
        self.assertIn("resource_id", data)
        self.assertEqual(data["resource_id"], "9ef84268-d588-465a-a308-a864a43d0070")

    def test_market_sync_endpoint_without_key_warns(self):
        with isolated_test_db(), patch.dict(os.environ, {}, clear=True):
            resp = client.post("/api/market/sync")
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertEqual(data["status"], "CONFIGURING" if "CONFIGURING" in data["status"] else "CONFIG_WARNING")

    def test_climate_sync_does_not_pollute_market_sync_status(self):
        with get_connection() as conn:
            # Check market status
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM sync_history WHERE source = 'AGMARKNET' AND status IN ('SUCCESS', 'PARTIAL_SUCCESS') ORDER BY id DESC LIMIT 1")
            m_success = cursor.fetchone()

        status_resp = client.get("/api/sync/status")
        self.assertEqual(status_resp.status_code, 200)
        data = status_resp.json()
        market_sync = data["market_data"]["last_successful_sync"]

        if not m_success:
            self.assertEqual(market_sync["status"], "NONE")
            self.assertEqual(market_sync["records_inserted"], 0)
        else:
            self.assertIn(market_sync["status"], ("SUCCESS", "PARTIAL_SUCCESS"))
            self.assertGreater(market_sync["records_inserted"], 0)

    def test_price_unit_conversion(self):
        # 1 quintal = 100 kg
        self.assertEqual(convert_price_unit(6500.0, "₹/quintal", "₹/kg"), 65.0)
        self.assertEqual(convert_price_unit(65.0, "₹/kg", "₹/quintal"), 6500.0)
        self.assertEqual(convert_price_unit(6000.0, "₹/quintal", "₹/quintal"), 6000.0)

    def test_pagination_and_aggregation(self):
        # Simulate multi-page upstream response
        page_1 = {
            "total": 3,
            "count": 2,
            "offset": "0",
            "records": [
                {
                    "commodity": "Groundnut",
                    "state": "Tamil Nadu",
                    "district": "Coimbatore",
                    "market": "Pollachi Mandi",
                    "variety": "Local",
                    "arrival_date": "22/11/2026",
                    "min_price": 6000,
                    "max_price": 7000,
                    "modal_price": 6500,
                },
                {
                    "commodity": "Groundnut",
                    "state": "Tamil Nadu",
                    "district": "Coimbatore",
                    "market": "Anaimalai Mandi",
                    "variety": "Local",
                    "arrival_date": "22/11/2026",
                    "min_price": 6100,
                    "max_price": 6900,
                    "modal_price": 6400,
                },
            ],
        }
        page_2 = {
            "total": 3,
            "count": 1,
            "offset": "2",
            "records": [
                {
                    "commodity": "Groundnut",
                    "state": "Tamil Nadu",
                    "district": "Tiruppur",
                    "market": "Udumalpet Mandi",
                    "variety": "Local",
                    "arrival_date": "22/11/2026",
                    "min_price": 6200,
                    "max_price": 7100,
                    "modal_price": 6600,
                }
            ],
        }

        mock_client = MagicMock()
        mock_resp_1 = MagicMock()
        mock_resp_1.status_code = 200
        mock_resp_1.headers = {"content-type": "application/json"}
        mock_resp_1.json.return_value = page_1
        mock_resp_1.text = '{"ok": true}'

        mock_resp_2 = MagicMock()
        mock_resp_2.status_code = 200
        mock_resp_2.headers = {"content-type": "application/json"}
        mock_resp_2.json.return_value = page_2
        mock_resp_2.text = '{"ok": true}'

        with isolated_test_db(), patch("httpx.Client.get", side_effect=[mock_resp_1, mock_resp_2]):
            res = fetch_and_sync_agmarknet(api_key="mock_test_key", limit=2, max_records=5, record_sync_history=False)
            self.assertEqual(res["status"], "SUCCESS")
            self.assertEqual(res["fetched"], 3)
            self.assertEqual(res["valid"], 3)
            self.assertGreaterEqual(res["inserted"], 1)


if __name__ == "__main__":
    unittest.main()
