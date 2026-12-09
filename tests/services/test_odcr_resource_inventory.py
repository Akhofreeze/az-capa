from copy import deepcopy
from unittest.mock import patch

import pytest

from services.odcr_resource_inventory import (
    build_aks_pool_query, build_uniform_vmss_query, build_vmss_instance_query,
    load_coverage_inventory, reconcile_aggregate_resources,
)
from services.odcr_protection import assess_protection
from tests.services.test_odcr_coverage import M, VMSS, POOL, model, vm, children, inventory, reservation

CLUSTER = "/subscriptions/sub/resourcegroups/clusters/providers/microsoft.containerservice/managedclusters/cluster"


def pool(**overrides):
    return {
        "id": CLUSTER, "name": "system", "subscriptionId": "sub",
        "nodeResourceGroup": "rg", "resourceGroup": "clusters",
        "poolConfiguration": {}, **overrides,
    }


def test_native_queries_keep_counts_configuration_and_child_actual_metadata():
    query = build_uniform_vmss_query()
    assert "properties.orchestrationMode =~ 'Uniform'" in query
    assert "vmSize = sku.name" in query
    assert "desiredInstanceCount = sku.capacity" in query
    assert "modelConfiguration = properties" in query
    assert "tostring(sku.name)" not in query
    query = build_aks_pool_query()
    assert "mv-expand pool = properties.agentPoolProfiles" in query
    assert "poolConfiguration = pool" in query
    assert "pool['count']" in query
    query = build_vmss_instance_query()
    assert query.startswith("ComputeResources")
    assert "vmSize = sku.name" in query
    assert "configuration = properties" in query
    assert "logicalZones = zones" in query
    assert "powerState" not in query
    assert "order by id asc" in query


def test_five_families_unfiltered_children_unscoped_reservations():
    def graph(query, token, *, subscription_ids):
        assert token == "caller"
        if "capacityreservationgroups" in query:
            assert subscription_ids is None
        else:
            assert subscription_ids == ("sub",)
        if query == "vm query":
            return [vm(), vm()]
        return []
    with patch("services.odcr_resource_inventory.run_graph_query", side_effect=graph) as query:
        vms, reservations, aggregates, children, timings = load_coverage_inventory("vm query", "caller", ("sub",))
    assert len(vms) == 1
    assert reservations == aggregates == children == []
    assert query.call_count == 5
    assert "vmss_instance_resource_graph" in timings


@pytest.mark.parametrize("subscription_count,expected_requests", [(1, 5), (500, 5), (501, 9), (1001, 13)])
def test_five_family_request_budget_uses_four_scoped_batches_and_one_global(subscription_count, expected_requests):
    with patch("clients.resource_graph._post", return_value={"data": []}) as post:
        load_coverage_inventory("vm query", "caller", tuple(f"sub-{i}" for i in range(subscription_count)))
    assert post.call_count == expected_requests
    global_requests = [call.args[2] for call in post.call_args_list if "subscriptions" not in call.args[2]]
    assert len(global_requests) == 1
    assert all(len(call.args[2].get("subscriptions", [])) <= 500 for call in post.call_args_list)


def test_projected_integer_flags_only_are_normalized():
    source = vm()
    source.update({
        "_prerequisiteSourceUsable": 1, "_tagEvidenceUsable": 0,
        "_skuSourceUsable": 1, "hasLegacyVMNVATag": 0, "isVmssFlexible": 1,
        "configuration": {"additionalCapabilities": {"ultraSSDEnabled": 0}},
    })
    with patch("services.odcr_resource_inventory.run_graph_query",
               side_effect=lambda q, *_args, **_kwargs: [source] if q == "vm query" else []):
        vms, *_ = load_coverage_inventory("vm query", "caller", ("sub",))
    assert vms[0]["_prerequisiteSourceUsable"] is True
    assert vms[0]["_tagEvidenceUsable"] is False
    assert vms[0]["isVmssFlexible"] is True
    assert type(vms[0]["configuration"]["additionalCapabilities"]["ultraSSDEnabled"]) is int


def test_multiple_pool_models_suppressed_but_retained_without_first_model_authority():
    a = model(poolName="system")
    b = model(M + "-b", poolName="system")
    rows = reconcile_aggregate_resources([a, b, deepcopy(a)], [pool(), pool()])
    assert len(rows) == 1
    assert rows[0]["resourceType"] == POOL
    assert len(rows[0]["_backingVmss"]) == 2
    assert "backingVmssName" not in rows[0]["typeDetails"]
    assert "desiredInstanceCount" not in rows[0]["typeDetails"]


def test_ambiguous_pool_ownership_is_not_assigned_or_made_zero_success():
    rows = reconcile_aggregate_resources([model(count=0, poolName="system")], [
        pool(), pool(id=CLUSTER + "-other"),
    ])
    assert len(rows) == 2
    assert all(row["resourceType"] == POOL and row["_backingVmss"] == [] for row in rows)
    assess_protection(rows, [], [])
    assert all(row["protection"]["status"] == "unknown" for row in rows)


def test_missing_pool_backing_and_unresolved_tagged_model_are_unknown():
    rows = reconcile_aggregate_resources([model(count=0, poolName="other")], [pool()])
    assert {row["resourceType"] for row in rows} == {POOL, VMSS}
    assess_protection(rows, [], [])
    assert all(row["protection"]["status"] == "unknown" for row in rows)


def test_duplicate_model_conflict_survives_canonicalization():
    a, b = model(count=2), model(count=2, poolName="conflicting-owner")
    rows = reconcile_aggregate_resources([a, b], [])
    assert rows[0]["_duplicateConflict"]
    observed = children(2)
    assess_protection(rows, inventory(reservation(2, [child["id"] for child in observed])), observed)
    assert rows[0]["protection"]["status"] == "unknown"


@pytest.mark.parametrize("counts,observed,status", [
    ((0, 2), 2, "not_protected"), ((2, 0), 2, "not_protected"),
    ((0, 2), 0, "unknown"), ((2, 0), 0, "unknown"),
    ((0, 0), 0, "no_current_instances"),
])
def test_count_only_duplicates_do_not_invalidate_nonempty_inventory(counts, observed, status):
    rows = reconcile_aggregate_resources([
        model(count=count, modelConfiguration={"virtualMachineProfile": {}}) for count in counts
    ], [])
    assess_protection(rows, [], children(observed, configuration={}))
    assert rows[0]["protection"]["status"] == status
    assert rows[0]["protection"]["currentInstanceCount"] == (None if status == "unknown" else observed)


def test_zero_count_conflict_survives_repeated_model_reconciliation():
    conflicted = reconcile_aggregate_resources([model(count=0), model(count=2)], [])
    rows = reconcile_aggregate_resources([model(count=0), *conflicted], [])
    assess_protection(rows, [], [])
    assert rows[0]["protection"]["status"] == "unknown"


def test_required_model_metadata_conflicts_survive_repeated_reconciliation():
    first = model(count=1)
    conflicted = reconcile_aggregate_resources([first, model(count=1, vmSize="Standard_Other")], [])
    rows = reconcile_aggregate_resources([first, *conflicted], [])
    observed = children(1)
    assess_protection(rows, inventory(reservation(1, [observed[0]["id"]])), observed)
    assert rows[0]["protection"]["status"] == "unknown"


@pytest.mark.parametrize("error", ["query failed", "truncated without continuation"])
def test_inventory_query_failures_never_become_empty_success(error):
    with patch("services.odcr_resource_inventory.run_graph_query", side_effect=RuntimeError(error)):
        with pytest.raises(RuntimeError, match=error):
            load_coverage_inventory("vm query", "caller", ("sub",))
