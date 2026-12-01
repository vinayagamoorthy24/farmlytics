"""
===============================================================================
Farmlytics — Resilient HTTP Client with Adaptive Retries & Jitter
===============================================================================
Encapsulates all external network interactions with:
- Explicit separate connect & read timeouts (no indefinite hangs)
- Controlled exponential backoff with randomized jitter
- Selective retries: ONLY transient network/gateway errors (502, 503, 504, timeouts)
- Explicit non-retries for client/auth errors (400, 401, 403, 404)
- Structured security-safe logging (never logs API keys or credentials)
"""

from __future__ import annotations

import time
import random
import logging
import email.utils
from typing import Any
import httpx

logger = logging.getLogger("farmlytics.http_client")


class ResilientHttpClient:
    """
    Fault-tolerant HTTP Client with configurable timeouts and transient-only retries.
    """

    RETRYABLE_STATUS_CODES = {429, 502, 503, 504}
    NON_RETRYABLE_STATUS_CODES = {400, 401, 403, 404, 405, 422}
    MAX_RETRY_AFTER_SECONDS = 30.0

    def __init__(
        self,
        connect_timeout: float = 5.0,
        read_timeout: float = 12.0,
        max_retries: int = 3,
        backoff_base_seconds: float = 1.5,
    ) -> None:
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout
        self.max_retries = max_retries
        self.backoff_base_seconds = backoff_base_seconds

    def _sanitize_log_url(self, url: str) -> str:
        """Strips query parameters from log messages to prevent credential leaks."""
        return url.split("?")[0]

    def _parse_retry_after(self, retry_after_header: str | None) -> float | None:
        """
        Parses standard Retry-After header (seconds integer or HTTP-date).
        Returns bounded delay in seconds (capped at MAX_RETRY_AFTER_SECONDS) or None.
        """
        if not retry_after_header:
            return None
        val_str = retry_after_header.strip()
        if not val_str:
            return None

        # 1. Try parsing as numeric seconds (integer or float)
        try:
            secs = float(val_str)
            if secs >= 0:
                return min(secs, self.MAX_RETRY_AFTER_SECONDS)
        except ValueError:
            pass

        # 2. Try parsing as HTTP-date (RFC 7231 / RFC 2616 format)
        try:
            dt = email.utils.parsedate_to_datetime(val_str)
            now_ts = time.time()
            diff = dt.timestamp() - now_ts
            if diff > 0:
                return min(diff, self.MAX_RETRY_AFTER_SECONDS)
            return 0.0
        except Exception:
            pass

        return None

    def get(
        self,
        url: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """
        Executes an HTTP GET request with retry, backoff, and Retry-After support.

        Returns a structured dictionary:
        {
            "success": bool,
            "status_code": int | None,
            "data": Any (parsed json or None),
            "raw_text": str,
            "error_type": str | None,
            "error_message": str | None,
            "retries_performed": int,
            "is_transient": bool,
        }
        """
        safe_url = self._sanitize_log_url(url)
        timeout = httpx.Timeout(self.read_timeout, connect=self.connect_timeout)
        last_status_code: int | None = None
        last_raw_text: str = ""
        last_error_type = None
        last_error_msg = None
        retries_performed = 0

        for attempt in range(1, self.max_retries + 1):
            try:
                with httpx.Client(timeout=timeout) as client:
                    resp = client.get(url, params=params, headers=headers)
                    status_code = resp.status_code
                    last_status_code = status_code
                    last_raw_text = resp.text[:500]

                    # 1. Success case
                    if status_code == 200:
                        content_type = resp.headers.get("content-type", "").lower()
                        if "json" not in content_type and not resp.text.strip().startswith(("{", "[")):
                            # Unexpected HTML / text payload returned with 200
                            logger.warning(
                                "[API_RESPONSE_MALFORMED] %s returned HTTP 200 with non-JSON content-type: %s",
                                safe_url,
                                content_type,
                            )
                            return {
                                "success": False,
                                "status_code": 200,
                                "data": None,
                                "raw_text": resp.text[:500],
                                "error_type": "MALFORMED_RESPONSE",
                                "error_message": "External API returned HTML/text instead of expected JSON payload.",
                                "retries_performed": retries_performed,
                                "is_transient": True,
                            }

                        try:
                            json_payload = resp.json()
                            return {
                                "success": True,
                                "status_code": 200,
                                "data": json_payload,
                                "raw_text": resp.text[:200],
                                "error_type": None,
                                "error_message": None,
                                "retries_performed": retries_performed,
                                "is_transient": False,
                            }
                        except Exception as json_err:
                            logger.warning(
                                "[API_JSON_PARSE_ERROR] Failed parsing JSON from %s: %s",
                                safe_url,
                                json_err,
                            )
                            return {
                                "success": False,
                                "status_code": 200,
                                "data": None,
                                "raw_text": resp.text[:500],
                                "error_type": "INVALID_JSON",
                                "error_message": f"Malformed JSON: {json_err}",
                                "retries_performed": retries_performed,
                                "is_transient": False,
                            }

                    # 2. Rate limiting (429) - Respect Retry-After
                    if status_code == 429:
                        last_error_type = "SOURCE_RATE_LIMITED"
                        retry_after_hdr = resp.headers.get("Retry-After")
                        parsed_delay = self._parse_retry_after(retry_after_hdr)

                        last_error_msg = f"HTTP 429: Upstream rate limit reached on {safe_url}"
                        logger.warning(
                            "[SOURCE_RATE_LIMITED] Attempt %d/%d for %s (Retry-After: %s)",
                            attempt,
                            self.max_retries,
                            safe_url,
                            retry_after_hdr or "none",
                        )
                        if attempt < self.max_retries:
                            retries_performed += 1
                            if parsed_delay is not None:
                                delay = parsed_delay + random.uniform(0.1, 0.5)
                            else:
                                delay = min(self.backoff_base_seconds * (2 ** (attempt - 1)), 30.0) + random.uniform(0.5, 1.5)
                            time.sleep(delay)
                            continue
                        break

                    # 3. Permanent Client Errors (400, 401, 403, 404, 405, 422) -> DO NOT RETRY
                    if status_code in self.NON_RETRYABLE_STATUS_CODES:
                        last_error_type = f"HTTP_{status_code}"
                        last_error_msg = f"Non-retryable client error HTTP {status_code} on {safe_url}"
                        logger.error("[SOURCE_PERMANENT_ERROR] %s (No retry performed)", last_error_msg)
                        return {
                            "success": False,
                            "status_code": status_code,
                            "data": None,
                            "raw_text": resp.text[:300],
                            "error_type": last_error_type,
                            "error_message": last_error_msg,
                            "retries_performed": retries_performed,
                            "is_transient": False,
                        }

                    # 4. Transient Server Errors (502, 503, 504) -> RETRY
                    if status_code in self.RETRYABLE_STATUS_CODES or 500 <= status_code <= 599:
                        last_error_type = f"HTTP_{status_code}"
                        last_error_msg = f"Transient gateway/server error HTTP {status_code} on {safe_url}"
                        logger.warning("[SOURCE_TRANSIENT_ERROR] Attempt %d/%d: %s", attempt, self.max_retries, last_error_msg)
                        if attempt < self.max_retries:
                            retries_performed += 1
                            delay = min(self.backoff_base_seconds * (2 ** (attempt - 1)), 30.0) + random.uniform(0.1, 0.5)
                            time.sleep(delay)
                            continue
                        break

                    # Any other unexpected status
                    last_error_type = f"HTTP_{status_code}"
                    last_error_msg = f"Unexpected status HTTP {status_code}: {resp.text[:200]}"
                    break

            except httpx.ConnectTimeout as conn_err:
                last_error_type = "SOURCE_TIMEOUT"
                last_error_msg = f"Connection timeout ({self.connect_timeout}s) connecting to {safe_url}"
                logger.warning("[SOURCE_TIMEOUT] Attempt %d/%d: %s", attempt, self.max_retries, last_error_msg)
            except httpx.ReadTimeout as read_err:
                last_error_type = "SOURCE_TIMEOUT"
                last_error_msg = f"Read timeout ({self.read_timeout}s) awaiting response from {safe_url}"
                logger.warning("[SOURCE_TIMEOUT] Attempt %d/%d: %s", attempt, self.max_retries, last_error_msg)
            except httpx.NetworkError as net_err:
                last_error_type = "SOURCE_UNAVAILABLE"
                last_error_msg = f"Network connection error to {safe_url}: {net_err}"
                logger.warning("[SOURCE_UNAVAILABLE] Attempt %d/%d: %s", attempt, self.max_retries, last_error_msg)
            except Exception as unk_err:
                last_error_type = "UNKNOWN_NETWORK_ERROR"
                last_error_msg = f"Unexpected error requesting {safe_url}: {unk_err}"
                logger.exception("[SOURCE_ERROR] %s", last_error_msg)

            if attempt < self.max_retries:
                retries_performed += 1
                delay = min(self.backoff_base_seconds * (2 ** (attempt - 1)), 30.0) + random.uniform(0.1, 0.5)
                time.sleep(delay)

        return {
            "success": False,
            "status_code": last_status_code,
            "data": None,
            "raw_text": last_raw_text,
            "error_type": last_error_type or "REQUEST_FAILED",
            "error_message": last_error_msg or "Request failed after all retry attempts.",
            "retries_performed": retries_performed,
            "is_transient": True,
        }
