from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from services.odcr_coverage_decisions import build_visibility_query, parse_decision_change, visible_resource_ids


VM_1 = "/subscriptions/SUB-A/resourceGroups/RG/providers/Microsoft.Compute/virtualMachines/VM-1"


class OdcrCoverageDecisionsDomainTests(unittest.TestCase):
    def test_required_normalizes_values_and_deduplicates_ids(self):
        change = parse_decision_change({
            "resourceIds": [VM_1, VM_1.lower()],
            "decision": "REQUIRED",
            "priority": "HIGH",
            "note": "  business critical  ",
        })

        self.assertEqual((VM_1.lower(),), change.resource_ids)
        self.assertEqual("required", change.decision)
        self.assertEqual("high", change.priority)
        self.assertEqual("business critical", change.note)

    def test_required_needs_priority(self):
        with self.assertRaisesRegex(ValueError, "priority is required"):
            parse_decision_change({"resourceIds": [VM_1], "decision": "required"})

    def test_not_required_rejects_priority(self):
        with self.assertRaisesRegex(ValueError, "only valid"):
            parse_decision_change({"resourceIds": [VM_1], "decision": "not_required", "priority": "low"})

    def test_note_limit_and_clear_rules(self):
        self.assertEqual(500, len(parse_decision_change({
            "resourceIds": [VM_1], "decision": "not_required", "note": "x" * 500,
        }).note))
        with self.assertRaisesRegex(ValueError, "500"):
            parse_decision_change({"resourceIds": [VM_1], "decision": "not_required", "note": "x" * 501})
        with self.assertRaisesRegex(ValueError, "clearing"):
            parse_decision_change({"resourceIds": [VM_1], "decision": None, "note": "keep me"})

    def test_accepts_500_ids_and_rejects_501(self):
        resource_ids = [VM_1.replace("VM-1", f"VM-{index}") for index in range(500)]
        self.assertEqual(500, len(parse_decision_change({
            "resourceIds": resource_ids, "decision": "not_required",
        }).resource_ids))
        with self.assertRaisesRegex(ValueError, "more than 500"):
            parse_decision_change({
                "resourceIds": resource_ids + [VM_1.replace("VM-1", "VM-500")],
                "decision": "not_required",
            })

    def test_visibility_query_is_vm_scoped(self):
        query = build_visibility_query((VM_1.lower(),))
        self.assertIn("microsoft.compute/virtualmachines", query)
        self.assertIn(VM_1.lower(), query)
        self.assertIn("project id = tolower(id)", query)

    def test_three_canonical_shapes_preserve_normalized_vm_ids(self):
        vmss = VM_1.replace("virtualMachines/VM-1", "virtualMachineScaleSets/ScaleSet")
        pool = VM_1.replace("Microsoft.Compute/virtualMachines/VM-1",
                            "Microsoft.ContainerService/managedClusters/Cluster/agentPools/System")
        change = parse_decision_change({
            "resourceIds": [VM_1, vmss, pool], "decision": "not_required",
        })
        self.assertEqual(tuple(value.lower() for value in (VM_1, vmss, pool)), change.resource_ids)
        for invalid in (
            vmss + "/virtualMachines/0", pool + "/instances/0",
            pool.rsplit("/agentPools", 1)[0], VM_1 + "/extensions/ext",
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                parse_decision_change({"resourceIds": [invalid], "decision": "not_required"})

    def test_mixed_visibility_uses_caller_inventory_ownership_and_location_scope(self):
        fixture = json.loads((Path(__file__).parents[1] / "fixtures" / "odcr-resource-inventory.json").read_text())
        pool_id = fixture["pools"][0]["id"].lower() + "/agentpools/system"
        standalone_id = fixture["vmss"][1]["id"]
        allowed = {VM_1.lower(), pool_id, standalone_id}
        rejected = {
            fixture["vmss"][0]["id"],
            pool_id.replace("/system", "/unseen"),
            standalone_id.replace("/standalone", "/flexible-parent"),
        }

        def graph(query, token, **kwargs):
            self.assertEqual("caller", token)
            if "'microsoft.compute/virtualmachines'" in query:
                self.assertIn(VM_1.lower(), query)
                self.assertIn("project id = tolower(id)", query)
                return [] if "location in~ ('eastus')" in query else [{"id": VM_1}]
            self.assertEqual(("sub-a",), kwargs["subscription_ids"])
            if "'microsoft.compute/virtualmachinescalesets'" in query:
                return fixture["vmss"]
            return fixture["pools"]

        with patch("services.odcr_coverage_decisions.run_graph_query", side_effect=graph):
            requested = tuple(sorted(allowed | rejected))
            self.assertEqual(allowed, visible_resource_ids(requested, "caller"))
            self.assertEqual(set(), visible_resource_ids(requested, "caller", locations=("eastus",)))

    def test_vm_visibility_is_chunked_and_query_failures_propagate(self):
        ids = tuple(VM_1.lower().replace("vm-1", f"vm-{index}") for index in range(201))
        with patch("services.odcr_coverage_decisions.run_graph_query", return_value=[]) as graph:
            self.assertEqual(set(), visible_resource_ids(ids, "caller"))
        self.assertEqual(3, graph.call_count)
        with patch("services.odcr_coverage_decisions.run_graph_query", side_effect=RuntimeError("ARG failed")):
            with self.assertRaisesRegex(RuntimeError, "ARG failed"):
                visible_resource_ids(ids, "caller")


if __name__ == "__main__":
    unittest.main()