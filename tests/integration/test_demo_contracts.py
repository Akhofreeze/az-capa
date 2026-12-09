from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

from services.cr_usage import USAGE_FIELDS, _rolling_total
from services.odcr_coverage import project_vm_list_row, vm_list_metadata
from services.odcr_coverage_decisions import parse_decision_change

ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(shutil.which("node"), "Node.js is required for demo contract tests")
class DemoContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        result = subprocess.run(
            ["node", "-e", "console.log(JSON.stringify(require('./demo/generate-fixtures').generateFixtures()))"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        cls.fixture = json.loads(result.stdout)

    def test_synthetic_coverage_matches_backend_projection_and_prerequisite_contract(self):
        coverage = self.fixture["coverage"]
        self.assertEqual(
            vm_list_metadata(coverage["metadata"]["businessContext"]),
            {key: coverage["metadata"][key] for key in ("schemaVersion", "odcrRequirements", "businessContext")},
        )
        for row in coverage["value"]:
            with self.subTest(vm=row["name"]):
                self.assertEqual(row, project_vm_list_row(row))
                decision = row["odcrCoverage"]
                if decision:
                    change = parse_decision_change({"resourceIds": [row["id"]], **decision})
                    self.assertEqual((row["id"],), change.resource_ids)
                    self.assertEqual(decision["priority"], change.priority)

    def test_synthetic_reservations_match_backend_usage_metrics(self):
        usage = self.fixture["usage"]
        dates = usage["metadata"]["usage"]["dates"]
        self.assertEqual(dates[0], usage["metadata"]["usage"]["coverageStart"])
        self.assertEqual(dates[-1], usage["metadata"]["usage"]["coverageEnd"])
        groups = {row["id"] for row in usage["capacityReservationGroups"]}
        for row in usage["capacityReservations"]:
            with self.subTest(reservation=row["id"]):
                self.assertTrue(set(USAGE_FIELDS).issubset(row))
                self.assertIn(row["capacityReservationGroupId"], groups)
                self.assertEqual(len(dates), len(row["unusedHours"]))
                self.assertEqual(len(dates), len(row["unusedCost"]))
                for prefix, days in (("lastDay", 1), ("last7Days", 7), ("last30Days", 30)):
                    self.assertEqual(
                        _rolling_total(row["unusedHours"], days),
                        row[f"{prefix}UnusedHours"],
                    )
                    self.assertEqual(
                        _rolling_total(row["unusedCost"], days),
                        row[f"{prefix}UnusedCost"],
                    )

    def test_schema_five_shared_references_and_retired_fields(self):
        coverage = self.fixture["coverage"]
        details = coverage["protectionDetails"]
        self.assertEqual(coverage["metadata"]["schemaVersion"], 5)
        self.assertEqual(coverage["count"], len(coverage["value"]))
        self.assertEqual(set(details), {
            "resources", "models", "instances",
            "capacityReservationGroups", "capacityReservations",
        })
        retired = {
            "reservationStatus", "matchingCapacityReservationId", "matchingCapacityReservationName",
            "reservationCapacity", "reservationAssociatedCount", "reservationAllocatedCount",
            "isCapacityReservationAllocated", "desiredInstanceCount", "powerState",
        }

        def check_retired(value):
            if isinstance(value, dict):
                self.assertFalse(retired.intersection(value))
                for child in value.values():
                    check_retired(child)
            elif isinstance(value, list):
                for child in value:
                    check_retired(child)

        check_retired(coverage)
        for map_name, records in details.items():
            for resource_id, record in records.items():
                with self.subTest(map=map_name, resource=resource_id):
                    self.assertEqual(resource_id, resource_id.lower().rstrip("/"))
                    self.assertEqual(record["id"], resource_id)
                    self.assertIsInstance(record["issues"], list)
                    if map_name != "resources":
                        self.assertIn(record["sourceState"], {"available", "unavailable", "invalid"})
                    for field in (
                        "modelIds", "instanceIds", "matchingReservationIds", "unmatchedInstanceIds",
                        "reservationIds", "associatedInstanceIds", "allocatedInstanceIds",
                    ):
                        if field not in record:
                            continue
                        evidence = record[field]
                        self.assertIn(evidence["state"], {"complete", "incomplete", "unavailable", "invalid"})
                        self.assertEqual(evidence["ids"], sorted(set(evidence["ids"])))
                        if evidence["state"] == "unavailable":
                            self.assertEqual(evidence["ids"], [])
                    if map_name == "resources":
                        for field, target in (
                            ("modelIds", "models"), ("instanceIds", "instances"),
                            ("matchingReservationIds", "capacityReservations"),
                        ):
                            self.assertTrue(set(record[field]["ids"]).issubset(details[target]))
                    elif map_name in {"models", "instances"}:
                        self.assertIn(record["ownerResourceId"], details["resources"])
                        group_id = record["capacityReservationGroupId"]
                        if group_id is not None:
                            self.assertIn(group_id, details["capacityReservationGroups"])
                        if map_name == "instances" and record["modelId"] is not None:
                            self.assertIn(record["modelId"], details["models"])
                    elif map_name == "capacityReservationGroups":
                        self.assertTrue(set(record["reservationIds"]["ids"]).issubset(details["capacityReservations"]))
                    elif map_name == "capacityReservations":
                        self.assertIn(record["capacityReservationGroupId"], details["capacityReservationGroups"])
        self.assertTrue(any(
            consumer not in details["instances"]
            for record in details["capacityReservations"].values()
            for consumer in record["associatedInstanceIds"]["ids"]
        ), "Outside membership IDs do not require optional metadata records.")

    def test_synthetic_backing_matches_shared_capacity_and_pressure(self):
        coverage = self.fixture["coverage"]
        details = coverage["protectionDetails"]
        usage = {row["id"]: row for row in self.fixture["usage"]["capacityReservations"]}
        self.assertEqual(
            {row["protection"]["status"] for row in coverage["value"]},
            {"protected", "partially_protected", "not_protected", "unknown", "no_current_instances"},
        )
        for reservation_id, reservation in details["capacityReservations"].items():
            self.assertEqual(reservation["name"], usage[reservation_id]["name"])
            self.assertEqual(reservation["configuredCapacity"], usage[reservation_id]["reservedQuantity"])
            state = reservation["currentCapacityState"]
            expected_q = reservation["currentCapacity"] if state == "available" else 0 if state == "unavailable" else None
            self.assertEqual(reservation["assessedCapacity"], expected_q)
        for row in coverage["value"]:
            with self.subTest(resource=row["id"]):
                resource = details["resources"][row["id"]]
                result = row["protection"]
                if resource["instanceIds"]["state"] == "complete":
                    self.assertEqual(result["currentInstanceCount"], len(resource["instanceIds"]["ids"]))
                if row["resourceType"] == "microsoft.compute/virtualmachines":
                    self.assertEqual(result["currentInstanceCount"], 1)
                    self.assertNotIn(result["status"], {"partially_protected", "no_current_instances"})
                total = 0
                for reservation_id, contribution in resource["contributions"].items():
                    reservation = details["capacityReservations"][reservation_id]
                    n = contribution["currentInstanceCount"]
                    o = contribution["otherAssociatedInstanceCount"]
                    p = contribution["backedInstanceCount"]
                    if p is None:
                        continue
                    q = reservation["assessedCapacity"]
                    if q == 0:
                        self.assertEqual(p, 0)
                    else:
                        self.assertEqual(reservation["associatedInstanceIds"]["state"], "complete")
                        membership = set(reservation["associatedInstanceIds"]["ids"])
                        own = set(resource["instanceIds"]["ids"])
                        self.assertEqual(n, len(membership & own))
                        self.assertEqual(o, len(membership - own))
                        self.assertEqual(p, min(n, max(0, q - o)))
                    total += p
                if result["status"] == "unknown":
                    self.assertIsNone(result["backedInstanceCount"])
                else:
                    self.assertEqual(result["backedInstanceCount"], total)
                    n = result["currentInstanceCount"]
                    expected = "no_current_instances" if n == 0 else (
                        "protected" if total == n else "partially_protected" if total > 0 else "not_protected"
                    )
                    self.assertEqual(result["status"], expected)
