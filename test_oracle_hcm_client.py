"""Offline behavioural tests for Oracle HCM Connector's API boundary."""
from __future__ import annotations

import asyncio
import base64
import unittest

import oracle_hcm_client as oc


class OracleHCMClientTests(unittest.TestCase):
    def test_normalizes_tenant_root(self):
        self.assertEqual(
            oc.normalize_base_url("https://acme.fa.us2.oraclecloud.com/"),
            "https://acme.fa.us2.oraclecloud.com/hcmRestApi/resources/latest",
        )
        self.assertEqual(
            oc.normalize_base_url("https://acme.fa.us2.oraclecloud.com/hcmRestApi/resources/25b/"),
            "https://acme.fa.us2.oraclecloud.com/hcmRestApi/resources/latest",
        )

    def test_rejects_non_https_connection_url(self):
        for value in ("http://example.com", "", "https:///no-host"):
            with self.assertRaises(oc.OracleHCMAPIError):
                oc.normalize_base_url(value)

    def test_basic_auth_header_is_encoded_not_echoed(self):
        headers = oc._headers({"auth_mode": "basic", "username": "hr.integration", "password": "do-not-print"})
        expected = base64.b64encode(b"hr.integration:do-not-print").decode()
        self.assertEqual(headers["Authorization"], f"Basic {expected}")
        self.assertNotIn("do-not-print", headers["Authorization"])

    def test_bearer_auth_header(self):
        headers = oc._headers({"auth_mode": "bearer", "bearer_token": "opaque-token"})
        self.assertEqual(headers["Authorization"], "Bearer opaque-token")

    def test_rejects_absolute_and_traversal_resource_paths_before_network(self):
        connection = {"base_url": "https://acme.fa.us2.oraclecloud.com", "auth_mode": "bearer", "bearer_token": "opaque"}
        for path in ("/workers", "https://127.0.0.1/metadata", "workers/../secrets"):
            with self.assertRaises(oc.OracleHCMAPIError):
                asyncio.run(oc.request(connection, "GET", path))

    def test_collection_rows_and_pagination(self):
        rows, count, has_more = oc.rows({"items": [{"PersonId": "1"}], "count": 7, "hasMore": True})
        self.assertEqual(rows, [{"PersonId": "1"}])
        self.assertEqual(count, 7)
        self.assertTrue(has_more)


if __name__ == "__main__":
    unittest.main()
