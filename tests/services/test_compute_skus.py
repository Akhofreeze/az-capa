from __future__ import annotations

import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import MagicMock, call, patch

from services.compute_skus import (
    ComputeSkuPipeline,
    SkuCatalogConflict,
    _fetch_catalog,
    build_unique_catalog,
    friendly_family_name,
)
from services.odcr_prerequisites import POOL, VM, VMSS, required_sku_rows


def _sku(name="Standard_D4ps_v5", family="standardDPSv5Family", memory="16"):
    return {
        "resourceType": "virtualMachines",
        "name": name,
        "size": name.removeprefix("Standard_"),
        "tier": "Standard",
        "family": family,
        "locations": ["eastus"],
        "capabilities": [
            {"name": "vCPUs", "value": "4"},
            {"name": "MemoryGB", "value": memory},
            {"name": "CapacityReservationSupported", "value": "True"},
            {"name": "RetirementDateUtc", "value": "01/01/9999"},
        ],
    }


class ComputeSkuCatalogTests(unittest.TestCase):
    def test_builds_unique_union_across_all_regions(self):
        east = _sku()
        west = _sku()
        west["name"] = "standard_d4ps_v5"
        west["locations"] = ["westeurope"]
        other = _sku("Standard_E8as_v5", "standardEASv5Family", "64")
        disk = {"resourceType": "disks", "name": "Premium_LRS"}

        result = build_unique_catalog([east, west, other, disk], date(2026, 8, 21))

        self.assertEqual(3, len(result))
        self.assertEqual(
            {("standard_d4ps_v5", "eastus"), ("standard_d4ps_v5", "westeurope"), ("standard_e8as_v5", "eastus")},
            {(row["name"].lower(), row["location"]) for row in result},
        )
        self.assertEqual("Dpsv5", result[0]["friendlyFamily"])
        self.assertEqual("General purpose", result[0]["category"])
        self.assertEqual("ARM", result[0]["processor"])
        self.assertEqual(4, result[0]["vcpus"])
        self.assertEqual(16.0, result[0]["memoryGB"])
        self.assertTrue(result[0]["capacityReservationSupported"])
        self.assertEqual("eastus", result[0]["location"])

    def test_rejects_conflicting_properties_within_same_sku_location(self):
        first = _sku()
        second = _sku(memory="32")

        with self.assertRaisesRegex(SkuCatalogConflict, "memoryGB"):
            build_unique_catalog([first, second])

    def test_capacity_reservation_support_is_preserved_per_region(self):
        supported = _sku()
        unsupported = _sku()
        unsupported["capabilities"][2]["value"] = "False"
        unsupported["locations"] = ["westeurope"]

        result = build_unique_catalog([unsupported, supported])
        by_location = {row["location"]: row for row in result}

        self.assertTrue(by_location["eastus"]["capacityReservationSupported"])
        self.assertFalse(by_location["westeurope"]["capacityReservationSupported"])

    def test_missing_capacity_reservation_capability_is_unknown(self):
        item = _sku()
        item["capabilities"] = [
            capability
            for capability in item["capabilities"]
            if capability["name"] != "CapacityReservationSupported"
        ]

        result = build_unique_catalog([item])

        self.assertIsNone(result[0]["capacityReservationSupported"])

    def test_reservation_types_are_copied_raw_to_every_region_without_changing_boolean(self):
        for value in (
            "Open,Targeted", " DeferredSpot,FutureType ", "", " ", False, 0,
            [], {}, ["Targeted"], {"types": ["Targeted"]},
        ):
            with self.subTest(value=value):
                item = _sku()
                item["locations"] = ["eastus", "westeurope"]
                item["capabilities"][2]["value"] = "False"
                item["capabilities"].append({
                    "name": "sUpPoRtEdCaPaCiTyReSeRvAtIoNtYpEs", "value": value,
                })

                result = build_unique_catalog([item])

                self.assertEqual(2, len(result))
                for row in result:
                    self.assertIn("supportedCapacityReservationTypes", row)
                    self.assertEqual(value, row["supportedCapacityReservationTypes"])
                    self.assertIs(type(value), type(row["supportedCapacityReservationTypes"]))
                    self.assertFalse(row["capacityReservationSupported"])

    def test_missing_and_explicit_null_reservation_types_become_explicit_null(self):
        for capabilities in ([], None, [{"name": "SupportedCapacityReservationTypes", "value": None}]):
            with self.subTest(capabilities=capabilities):
                item = _sku()
                item["capabilities"] = capabilities

                row = build_unique_catalog([item])[0]

                self.assertIn("supportedCapacityReservationTypes", row)
                self.assertIsNone(row["supportedCapacityReservationTypes"])
        item = _sku()
        del item["capabilities"]
        self.assertIn("supportedCapacityReservationTypes", build_unique_catalog([item])[0])
        self.assertIsNone(build_unique_catalog([item])[0]["supportedCapacityReservationTypes"])

    def test_reservation_types_are_preserved_per_region_and_conflicts_are_rejected(self):
        east = _sku()
        east["capabilities"].append({"name": "SupportedCapacityReservationTypes", "value": "Targeted"})
        west = _sku()
        west["locations"] = ["westeurope"]
        west["capabilities"].append({"name": "SupportedCapacityReservationTypes", "value": "DeferredSpot"})

        by_location = {row["location"]: row for row in build_unique_catalog([east, west])}

        self.assertEqual("Targeted", by_location["eastus"]["supportedCapacityReservationTypes"])
        self.assertEqual("DeferredSpot", by_location["westeurope"]["supportedCapacityReservationTypes"])
        west["locations"] = ["eastus"]
        with self.assertRaisesRegex(SkuCatalogConflict, "supportedCapacityReservationTypes"):
            build_unique_catalog([east, west])

    @patch("services.compute_skus.fetch_catalog_pages")
    def test_malformed_capability_collection_cannot_become_null_success(self, fetch):
        for capabilities in ("", False, 0, {}, {"SupportedCapacityReservationTypes": "Targeted"}, [None], [{"name": 1}], [
            {"name": "SupportedCapacityReservationTypes"},
        ], [
            {"name": "SupportedCapacityReservationTypes", "value": "Targeted"},
            {"name": "supportedcapacityreservationtypes", "value": None},
        ]):
            with self.subTest(capabilities=capabilities):
                item = _sku()
                item["capabilities"] = capabilities
                fetch.return_value = {"status": "ok", "items": [item], "records": 1, "pages": 1}

                result = _fetch_catalog("sub-a", "token")

                self.assertEqual("error", result["status"])
                self.assertNotIn("catalog", result)
                self.assertIsInstance(result["error"], str)
                self.assertTrue(result["error"])

    def test_api_retirement_and_curated_fallback(self):
        api = _sku("Standard_D2s_v5", "standardDSv5Family")
        api["capabilities"][-1]["value"] = "11/16/2028"
        curated = _sku("Standard_NC6s_v3", "standardNCSv3Family")

        result = build_unique_catalog([api, curated], date(2026, 8, 21))
        by_name = {row["name"]: row for row in result}

        self.assertEqual("Announced", by_name["Standard_D2s_v5"]["retirementStatus"])
        self.assertEqual("2028-11-16", by_name["Standard_D2s_v5"]["retirementDate"])
        self.assertEqual("Retired", by_name["Standard_NC6s_v3"]["retirementStatus"])
        self.assertEqual("2025-09-30", by_name["Standard_NC6s_v3"]["retirementDate"])

    def test_friendly_family_normalization(self):
        self.assertEqual("Dsv5", friendly_family_name("standardDSv5Family"))
        self.assertEqual("Dv2", friendly_family_name("standardDv2PromoFamily"))

class ComputeSkuPipelineTests(unittest.TestCase):
    def test_flattened_vm_standalone_and_owned_models_share_one_catalog_only_lookup(self):
        vm = {"resourceType": VM, "vmSize": "Standard_Shared", "location": "eastus"}
        standalone = {"resourceType": VMSS, "vmSize": "Standard_Shared", "location": "eastus"}
        models = [
            {"resourceType": VMSS, "vmSize": "Standard_Shared", "location": "eastus"},
            {"resourceType": VMSS, "vmSize": "Standard_Model", "location": "eastus"},
            {"resourceType": VMSS, "vmSize": "Standard_Shared", "location": "westeurope"},
        ]
        pool = {
            "resourceType": POOL, "vmSize": "Standard_Desired", "location": "eastus",
            "_backingVmss": models,
        }
        expected_pairs = {
            ("Standard_Shared", "eastus"), ("Standard_Desired", "eastus"),
            ("Standard_Model", "eastus"), ("Standard_Shared", "westeurope"),
        }
        matches = {
            (size.lower(), region): {
                "name": size, "location": region, "capacityReservationSupported": False,
                "supportedCapacityReservationTypes": "Open,Targeted",
            }
            for size, region in expected_pairs
        }
        store = MagicMock()
        store.find_pairs.return_value = (matches, {})
        pipeline = ComputeSkuPipeline(store)

        with (
            patch("services.compute_skus.fetch_catalog_pages") as fetch,
            patch.object(pipeline, "fetch_and_store") as refresh,
        ):
            pipeline.enrich_vm_rows(required_sku_rows([vm, standalone, pool]))

        self.assertEqual([call.find_pairs(expected_pairs)], store.mock_calls)
        fetch.assert_not_called()
        refresh.assert_not_called()
        for source in [vm, standalone, pool, *models]:
            self.assertIs(matches[(source["vmSize"].lower(), source["location"])], source["_skuRecord"])
            self.assertIsNone(source["_skuLookupReason"])
            self.assertFalse(source["capacityReservationSupported"])
        self.assertIs(vm["_skuRecord"], standalone["_skuRecord"])
        self.assertIs(vm["_skuRecord"], models[0]["_skuRecord"])

    @patch("services.compute_skus.for_backend_operation")
    @patch("services.compute_skus.fetch_catalog_pages")
    def test_refresh_publishes_raw_types_and_explicit_null(self, fetch, identity):
        item = _sku()
        item["locations"] = ["eastus", "westeurope"]
        item["capabilities"][2]["value"] = "False"
        item["capabilities"].append({"name": "SupportedCapacityReservationTypes", "value": "Open,Targeted"})
        missing = _sku("Standard_E8as_v5")
        fetch.return_value = {"status": "ok", "items": [item, missing], "records": 2, "pages": 1}
        store = MagicMock()
        request = {"sourceSubscriptionId": "sub-a", "scope": {"subs": ["sub-a"]}}

        result = ComputeSkuPipeline(store).fetch_and_store(request)

        self.assertEqual("ok", result["status"])
        catalog, subscription, scope = store.publish_catalog.call_args.args
        self.assertEqual("sub-a", subscription)
        self.assertEqual(request["scope"], scope)
        self.assertEqual(3, len(catalog))
        for row in catalog:
            self.assertIn("supportedCapacityReservationTypes", row)
            if row["name"] == item["name"]:
                self.assertEqual("Open,Targeted", row["supportedCapacityReservationTypes"])
                self.assertFalse(row["capacityReservationSupported"])
            else:
                self.assertIsNone(row["supportedCapacityReservationTypes"])

    @patch("services.compute_skus.for_backend_operation")
    @patch("services.compute_skus.fetch_catalog_pages")
    def test_collection_failures_do_not_publish_catalog(self, fetch, identity):
        store = MagicMock()
        pipeline = ComputeSkuPipeline(store)
        for status in ("error", "transient", "throttled"):
            with self.subTest(status=status):
                fetch.return_value = {"status": status, "error": "collection failed"}

                result = pipeline.fetch_and_store({"sourceSubscriptionId": "sub-a", "scope": {}})

                self.assertEqual(status, result["status"])
                store.publish_catalog.assert_not_called()

    @patch("services.compute_skus.for_backend_operation")
    @patch("services.compute_skus.resolve_app_scope")
    @patch("services.compute_skus.configured_scope")
    def test_resolve_plan_uses_first_sorted_in_scope_subscription(
        self, configured_scope, resolve_app_scope, for_backend_operation
    ):
        configured_scope.return_value = SimpleNamespace(mode="all", selectors=())
        resolve_app_scope.return_value = SimpleNamespace(subscription_ids=("sub-z", "sub-a"))
        pipeline = ComputeSkuPipeline(MagicMock())

        result = pipeline.resolve_plan({})

        self.assertEqual("sub-a", result["sourceSubscriptionId"])
        resolve_app_scope.assert_called_once_with(
            for_backend_operation.return_value,
            configured_scope.return_value,
            allow_live_fallback=True,
        )

    def test_enriches_vm_rows_with_supported_unsupported_and_unknown_results(self):
        store = MagicMock()
        store.find_pairs.return_value = (
            {
                ("standard_d2s_v5", "eastus"): {"capacityReservationSupported": True},
                ("standard_d4s_v5", "eastus"): {"capacityReservationSupported": False},
            },
            {("standard_d8s_v5", "eastus"): "table unavailable"},
        )
        rows = [
            {"vmSize": "Standard_D2s_v5", "location": "EASTUS"},
            {"vmSize": "Standard_D4s_v5", "location": "eastus"},
            {"vmSize": "Standard_D8s_v5", "location": "eastus"},
            {"vmSize": "Standard_D16s_v5", "location": "eastus"},
        ]

        result = ComputeSkuPipeline(store).enrich_vm_rows(rows)

        self.assertIs(result, rows)
        self.assertTrue(result[0]["capacityReservationSupported"])
        self.assertFalse(result[1]["capacityReservationSupported"])
        self.assertIsNone(result[2]["capacityReservationSupported"])
        self.assertEqual("table unavailable", result[2]["capacityReservationSupportReason"])
        self.assertIn("No Compute SKU catalog record", result[3]["capacityReservationSupportReason"])
        store.find_pairs.assert_called_once()

    def test_enrichment_retains_raw_records_including_old_missing_keys_without_boolean_fallback(self):
        old = {"capacityReservationSupported": True}
        null_types = {"capacityReservationSupported": False, "supportedCapacityReservationTypes": None}
        malformed_types = {"capacityReservationSupported": None, "supportedCapacityReservationTypes": []}
        store = MagicMock()
        store.find_pairs.return_value = ({
            ("old", "eastus"): old,
            ("null", "eastus"): null_types,
            ("malformed", "eastus"): malformed_types,
        }, {})
        rows = [
            {"vmSize": "old", "location": "EASTUS"},
            {"vmSize": "null", "location": "eastus"},
            {"vmSize": "malformed", "location": "eastus"},
            {"vmSize": "old", "location": "EASTUS"},
        ]

        result = ComputeSkuPipeline(store).enrich_vm_rows(rows)

        self.assertIs(rows, result)
        store.find_pairs.assert_called_once_with({
            ("old", "EASTUS"), ("null", "eastus"), ("malformed", "eastus"),
        })
        for row, record in zip(result, (old, null_types, malformed_types, old)):
            self.assertIs(record, row["_skuRecord"])
            self.assertIsNone(row["_skuLookupReason"])
        self.assertNotIn("supportedCapacityReservationTypes", old)
        self.assertTrue(result[0]["capacityReservationSupported"])
        self.assertFalse(result[1]["capacityReservationSupported"])
        self.assertIsNone(result[2]["capacityReservationSupported"])
        self.assertIn("does not report ODCR support", result[2]["capacityReservationSupportReason"])

    def test_enrichment_reports_missing_configuration_missing_record_and_lookup_errors(self):
        store = MagicMock()
        store.find_pairs.return_value = ({}, {("failed", "eastus"): "catalog read failed"})
        rows = [
            {"vmSize": "missing", "location": "eastus"},
            {"vmSize": "failed", "location": "eastus"},
            {"location": "eastus"},
            {"vmSize": "no-region"},
        ]

        result = ComputeSkuPipeline(store).enrich_vm_rows(rows)

        for row in result:
            self.assertIsNone(row["_skuRecord"])
            self.assertIsNone(row["capacityReservationSupported"])
            self.assertEqual(row["capacityReservationSupportReason"], row["_skuLookupReason"])
        self.assertIn("No Compute SKU catalog record", result[0]["_skuLookupReason"])
        self.assertEqual("catalog read failed", result[1]["_skuLookupReason"])
        self.assertIn("VM size", result[2]["_skuLookupReason"])
        self.assertIn("location", result[3]["_skuLookupReason"])

    def test_enrichment_lookup_exception_is_not_a_null_record_success(self):
        store = MagicMock()
        store.find_pairs.side_effect = RuntimeError("unavailable")
        rows = [{"vmSize": " Standard_D2s_v5 ", "location": " EASTUS "}]

        result = ComputeSkuPipeline(store).enrich_vm_rows(rows)

        self.assertIsNone(result[0]["_skuRecord"])
        self.assertIn("lookup failed: unavailable", result[0]["_skuLookupReason"])
        self.assertEqual(result[0]["capacityReservationSupportReason"], result[0]["_skuLookupReason"])


if __name__ == "__main__":
    unittest.main()