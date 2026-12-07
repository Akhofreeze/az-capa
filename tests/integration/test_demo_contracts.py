from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

from services.cr_usage import USAGE_FIELDS, _rolling_total
from services.odcr_coverage import enrich_vm_reservation_lifecycle, project_vm_list_row, vm_list_metadata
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

    def test_synthetic_coverage_agrees_with_reservation_inventory_and_lifecycle(self):
        rows = [
            row for row in self.fixture["coverage"]["value"]
            if row["resourceType"] == "microsoft.compute/virtualmachines"
        ]
        reservations = {}
        for reservation in self.fixture["usage"]["capacityReservations"]:
            associated = [
                row for row in rows
                if row["matchingCapacityReservationId"] == reservation["id"]
            ]
            reservations[reservation["id"]] = {
                "name": reservation["name"],
                "sku": {"capacity": reservation["reservedQuantity"]},
                "properties": {
                    "virtualMachinesAssociated": [{"id": row["id"]} for row in associated],
                    "instanceView": {"utilizationInfo": {
                        "virtualMachinesAllocated": [
                            {"id": row["id"]} for row in associated
                            if row["isCapacityReservationAllocated"]
                        ],
                    }},
                },
            }
            for row in associated:
                self.assertEqual(reservation["vmSize"], row["vmSize"])
                self.assertEqual([reservation["logicalZone"]] if reservation["logicalZone"] else [], row["logicalZones"])
                self.assertEqual([reservation["physicalZone"]] if reservation["physicalZone"] else [], row["physicalZones"])
        source = [
            {
                **row,
                "matchingCapacityReservationIds": (
                    [row["matchingCapacityReservationId"]]
                    if row["matchingCapacityReservationId"] else []
                ),
            }
            for row in rows
        ]
        with patch(
            "services.odcr_coverage._fetch_reservation_instance_view",
            side_effect=lambda resource_id, _token: reservations[resource_id],
        ):
            enriched = enrich_vm_reservation_lifecycle(source, "synthetic-token-not-used")
        for original, actual in zip(rows, enriched):
            with self.subTest(vm=original["name"]):
                for key in (
                    "reservationStatus", "reservationCapacity", "reservationAssociatedCount",
                    "reservationAllocatedCount", "isCapacityReservationAllocated",
                ):
                    self.assertEqual(original[key], actual[key])
