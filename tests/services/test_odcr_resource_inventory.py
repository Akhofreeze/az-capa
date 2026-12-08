from __future__ import annotations

import copy
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from services.odcr_coverage import apply_odcr_eligibility, project_vm_list_row
from services.odcr_prerequisites import required_sku_rows
from services.odcr_resource_inventory import (
    POOL, VMSS, build_aks_pool_query, build_uniform_vmss_query,
    filter_aggregate_rows, load_coverage_inventory, prepare_aggregate_rows, reconcile_aggregate_resources,
)


@pytest.fixture
def inventory():
    return json.loads((Path(__file__).parents[1] / "fixtures" / "odcr-resource-inventory.json").read_text())


def test_inventory_uses_explicit_uniform_mode_and_exact_profile_membership():
    assert "properties.orchestrationMode =~ 'Uniform'" in build_uniform_vmss_query()
    query = build_aks_pool_query()
    assert "mv-expand pool = properties.agentPoolProfiles" in query
    assert "tostring(pool['type']) =~ 'VirtualMachineScaleSets'" in query
    assert "pool['count']" in query
    assert "pool['capacityReservationGroupID']" in query
    assert "aks-managed-poolName" in build_uniform_vmss_query()
    model_query = build_uniform_vmss_query()
    assert "vmSize = tostring(sku.name)" in model_query
    assert "hardwareProfile" not in model_query
    assert "bag_keys(tags)" in model_query
    assert "'legacyvmnva'), -1) >= 0" in model_query
    assert "gettype(tags) == 'dictionary' or isnull(tags)" in model_query
    assert "modelConfiguration = properties" in model_query
    assert "virtualmachinescalesets/virtualmachines" not in model_query


def test_inventory_service_keeps_reservations_unscoped_and_reconciles_canonical_resources(inventory):
    vm = {"id": "/subscriptions/sub-a/resourcegroups/rg/providers/microsoft.compute/virtualmachines/vm"}

    def graph(query, token, *, subscription_ids):
        assert token == "caller"
        if query == "vm query":
            assert subscription_ids == ("sub-a",)
            return [vm, vm]
        if "'microsoft.compute/virtualmachinescalesets'" in query:
            assert subscription_ids == ("sub-a",)
            return inventory["vmss"]
        if "'microsoft.containerservice/managedclusters'" in query:
            assert subscription_ids == ("sub-a",)
            return inventory["pools"]
        assert "microsoft.compute/capacityreservationgroups" in query
        assert subscription_ids is None
        return inventory["reservations"]

    with patch("services.odcr_resource_inventory.run_graph_query", side_effect=graph):
        vms, reservations, aggregates, _timings = load_coverage_inventory("vm query", "caller", ("sub-a",))
    assert vms == [{**vm, "resourceType": "microsoft.compute/virtualmachines"}]
    assert reservations == inventory["reservations"]
    assert len(aggregates) == 2
    assert inventory["vmss"][0]["id"] not in {row["id"] for row in aggregates}


@pytest.mark.parametrize("tagged", [False, True])
def test_arg_integer_flags_are_normalized_without_coercing_native_configuration(inventory, tagged):
    config = {"additionalCapabilities": {"ultraSSDEnabled": False, "hibernationEnabled": False}}
    vm = {
        "id": "/vm/sanitized", "vmSize": "Standard_Test", "location": "swedencentral",
        "_prerequisiteConfiguration": config, "_prerequisiteKeys": list(config),
        "_prerequisiteSourceUsable": 1, "_tagEvidenceUsable": 1,
        "_skuSourceUsable": 1, "hasLegacyVMNVATag": int(tagged),
    }
    for row in [*inventory["vmss"], *inventory["pools"]]:
        for field in ("_tagEvidenceUsable", "_skuSourceUsable", "hasLegacyVMNVATag"):
            if field in row:
                row[field] = int(row[field])
    raw_rows = {
        "vm query": [vm], build_uniform_vmss_query(): inventory["vmss"],
        build_aks_pool_query(): inventory["pools"],
    }
    with patch(
        "services.odcr_resource_inventory.run_graph_query",
        side_effect=lambda query, *_args, **_kwargs: raw_rows.get(query, []),
    ) as graph:
        vms, _, aggregates, _ = load_coverage_inventory("vm query", "caller", ("sub-a",))
    rows = [*vms, *aggregates]
    for source in required_sku_rows(rows):
        source["_skuRecord"] = {"supportedCapacityReservationTypes": "Targeted"}
        assert source["_skuSourceUsable"] is True
    apply_odcr_eligibility(rows)
    assert [row["odcrSupportabilityStatus"] for row in rows] == [
        "Unsupported" if tagged else "Supported", "Supported", "Supported",
    ]
    assert vms[0]["hasLegacyVMNVATag"] is tagged
    assert config["additionalCapabilities"]["ultraSSDEnabled"] is False
    assert graph.call_count == 4
    config["additionalCapabilities"]["hibernationEnabled"] = 0
    apply_odcr_eligibility(vms)
    assert vms[0]["odcrRequirements"][-1]["status"] == "Unknown"
    vms[0]["hasLegacyVMNVATag"] = True
    apply_odcr_eligibility(vms)
    assert vms[0]["odcrRequirements"][5]["status"] == "Failed"


@pytest.mark.parametrize("value", [None, "true", 2, 1.0, -1])
def test_invalid_arg_guard_flags_never_become_usable_evidence(value):
    raw_vm = {"id": "/vm/sanitized", "_prerequisiteSourceUsable": value}
    with patch(
        "services.odcr_resource_inventory.run_graph_query",
        side_effect=lambda query, *_args, **_kwargs: [raw_vm] if query == "vm query" else [],
    ):
        vms, _, _, _ = load_coverage_inventory("vm query", "caller", ("sub",))
    apply_odcr_eligibility(vms)
    assert vms[0]["odcrRequirements"][0]["status"] == "Unknown"
    assert type(vms[0]["_prerequisiteSourceUsable"]) is type(value)


def test_zero_scale_deduplication_zones_and_minimal_projection(inventory):
    rows = reconcile_aggregate_resources(inventory["vmss"] * 2, inventory["pools"] * 2)
    assert len(rows) == 2
    assert {row["resourceType"] for row in rows} == {POOL, VMSS}
    prepare_aggregate_rows(rows, inventory["reservations"], {
        ("sub-a", "swedencentral"): inventory["zoneMapping"],
    })
    pool = next(row for row in rows if row["resourceType"] == POOL)
    assert pool["id"] == inventory["pools"][0]["id"].lower() + "/agentpools/system"
    assert pool["capacityReservationGroupId"] is None
    assert pool["capacityReservationGroupName"] is None
    assert pool["resourceGroup"] == "clusters"
    assert pool["typeDetails"]["nodeResourceGroup"] == "CUSTOM-NODES"
    assert project_vm_list_row(pool)["typeDetails"]["backingVmssName"] == "backing"
    assert pool["typeDetails"]["backingVmssCapacityReservationGroupName"] == "backing"
    assert pool["_backingVmss"][0]["modelConfiguration"]["singlePlacementGroup"] is False
    assert pool["poolConfiguration"]["count"] == 0
    for row in rows:
        assert row["logicalZones"] == ["1", "2", "3"]
        assert row["physicalZones"] == ["swedencentral-az3", "swedencentral-az1", "swedencentral-az2"]
        assert row["typeDetails"]["desiredInstanceCount"] == 0
        projected = project_vm_list_row(row)
        assert projected["odcrRequirements"] is None
        assert projected["reservationStatus"] is None
        assert projected["reservationAllocatedCount"] is None
        assert projected["matchingCapacityReservationId"] is None
        assert not set(projected) & {
            "logicalZone", "physicalZone", "capacityReservations", "isVmssFlexible",
            "resourceKind", "_backingVmss", "modelConfiguration", "poolConfiguration", "_zonePairs",
        }
    filtered = filter_aggregate_rows(rows, resource_groups=["clusters"], deployment_types=["Zone 2"])
    assert [row["id"] for row in filtered] == [pool["id"]]
    assert filter_aggregate_rows(rows, vmss_flexible=["false"]) == []
    assert filter_aggregate_rows(rows, reservation_statuses=["Not associated"]) == []
    assert filter_aggregate_rows(rows, vm_sizes=["other"]) == []


def test_missing_partial_and_regional_zone_mappings(inventory):
    rows = reconcile_aggregate_resources(inventory["vmss"], inventory["pools"])
    prepare_aggregate_rows(rows, [], {("sub-a", "swedencentral"): {"1": "az3"}})
    assert all(row["physicalZones"] is None for row in rows)
    assert rows[0]["_zonePairs"] == [("1", "az3"), ("2", None), ("3", None)]
    rows[0]["logicalZones"] = []
    prepare_aggregate_rows(rows, [], {})
    assert rows[0]["physicalZones"] == []


def test_backing_replacement_and_multiple_models_do_not_change_pool_identity(inventory):
    original = reconcile_aggregate_resources(inventory["vmss"][:1], inventory["pools"])[0]
    replacement = copy.deepcopy(inventory["vmss"][0])
    replacement["id"] += "-replacement"
    replaced = reconcile_aggregate_resources([replacement], inventory["pools"])[0]
    multiple = reconcile_aggregate_resources([inventory["vmss"][0], replacement], inventory["pools"])
    assert len(multiple) == 1
    assert original["id"] == replaced["id"] == multiple[0]["id"]
    assert len(multiple[0]["_backingVmss"]) == 2
    assert "backingVmssCapacityReservationGroupId" not in multiple[0]["typeDetails"]
    assert "backingVmssName" not in multiple[0]["typeDetails"]


def test_missing_and_ambiguous_owners_are_not_guessed(inventory, caplog):
    missing = reconcile_aggregate_resources([], inventory["pools"])
    assert len(missing) == 1
    assert "backingVmssCapacityReservationGroupId" not in missing[0]["typeDetails"]
    assert "backingVmssName" not in missing[0]["typeDetails"]
    standalone = reconcile_aggregate_resources(inventory["vmss"][:1], [])
    assert standalone[0]["resourceType"] == VMSS
    other_cluster = {**inventory["pools"][0], "id": inventory["pools"][0]["id"] + "-other"}
    ambiguous = reconcile_aggregate_resources(inventory["vmss"][:1], [*inventory["pools"], other_cluster])
    assert len(ambiguous) == 2
    assert all(row["resourceType"] == POOL for row in ambiguous)
    assert all("backingVmssCapacityReservationGroupId" not in row["typeDetails"] for row in ambiguous)
    assert all("backingVmssName" not in row["typeDetails"] for row in ambiguous)
    assert "Ambiguous AKS ownership" in caplog.text


@pytest.mark.parametrize("field,value", [
    ("subscriptionId", "sub-other"), ("resourceGroup", "different-nodes"), ("poolName", "user"),
])
def test_every_ownership_component_must_match(inventory, field, value):
    model = {**inventory["vmss"][0], field: value}
    rows = reconcile_aggregate_resources([model], inventory["pools"])
    assert len(rows) == 2


@pytest.mark.parametrize("error", ["query failed", "truncated without continuation"])
def test_inventory_query_failures_never_become_empty_success(error):
    with patch("services.odcr_resource_inventory.run_graph_query", side_effect=RuntimeError(error)):
        with pytest.raises(RuntimeError, match=error):
            load_coverage_inventory("vm query", "caller", ("sub",))
