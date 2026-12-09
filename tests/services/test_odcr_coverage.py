from copy import deepcopy
from unittest.mock import patch

import pytest

from services.odcr_coverage import (
    apply_odcr_eligibility, build_capacity_reservation_graph_query,
    build_vm_graph_query, project_vm_list_row, vm_list_metadata, zone_mapping_pairs,
)
from services.odcr_prerequisites import VM, VMSS, POOL
from services.odcr_protection import (
    assess_protection, empty_details, validate_protection_contract, GROUP, RESERVATION,
)

ROOT = "/subscriptions/sub/resourcegroups/rg/providers/"
G = ROOT + GROUP + "/group"
R = G + "/capacityreservations/r"
M = ROOT + VMSS + "/model"
V = ROOT + VM + "/vm"
OTHER = ROOT + VM + "/outside"


def config(group=G):
    return {"capacityReservation": {"capacityReservationGroup": {"id": group}}} if group else {}


def vm(resource_id=V, **overrides):
    return {
        "id": resource_id, "resourceType": VM, "subscriptionId": "sub", "name": "vm",
        "resourceGroup": "rg", "location": "eastus", "logicalZones": [],
        "vmSize": "Standard_Test", "configuration": config(),
        "_prerequisiteSourceUsable": True, "_prerequisiteConfiguration": {},
        "_prerequisiteKeys": [], "_tagEvidenceUsable": True, "hasLegacyVMNVATag": False,
        "_skuSourceUsable": True, "_skuRecord": {"supportedCapacityReservationTypes": "Targeted"},
        **overrides,
    }


def model(resource_id=M, count=3, **overrides):
    return {
        "id": resource_id, "name": "model", "resourceType": VMSS, "subscriptionId": "sub",
        "resourceGroup": "rg", "location": "eastus", "vmSize": "Standard_Test",
        "logicalZones": [], "desiredInstanceCount": count, "typeDetails": {},
        "modelConfiguration": {"virtualMachineProfile": config()},
        **overrides,
    }


def children(count=3, model_id=M, **overrides):
    return [vm(model_id + "/virtualmachines/" + str(i), **overrides) for i in range(count)]


def reservation(capacity=3, members=None, allocated=None, **overrides):
    props = {
        "provisioningState": "Succeeded",
        "virtualMachinesAssociated": [{"id": i} for i in (members if members is not None else [V])],
        "instanceView": {"utilizationInfo": {
            "currentCapacity": capacity,
            "virtualMachinesAllocated": [{"id": i} for i in (allocated or [])],
        }},
    }
    return {
        "id": R, "name": "r", "resourceType": RESERVATION, "subscriptionId": "sub",
        "resourceGroup": "rg", "location": "eastus", "vmSize": "Standard_Test",
        "logicalZones": [], "sku": {"name": "Standard_Test", "capacity": 3},
        "properties": props, **overrides,
    }


def inventory(cr=None, **group_overrides):
    return [{
        "id": G, "name": "group", "properties": {}, "subscriptionId": "sub",
        "location": "eastus", **group_overrides,
    }, cr if cr is not None else reservation()]


@pytest.mark.parametrize("q,other,expected,backed", [
    (3, 0, "protected", 3), (2, 0, "partially_protected", 2),
    (3, 1, "partially_protected", 2), (1, 1, "not_protected", 0),
    (0, 0, "not_protected", 0),
])
def test_conservative_accounting_uses_all_demand(q, other, expected, backed):
    row, observed = model(count=1), children()
    members = [child["id"] for child in observed] + ([OTHER] if other else [])
    details = assess_protection([row], inventory(reservation(q, members)), observed)
    assert details["resources"][M]["id"] == M
    assert row["protection"] == {
        "status": expected, "reason": row["protection"]["reason"],
        "currentInstanceCount": 3, "backedInstanceCount": backed,
    }
    assert details["resources"][M]["contributions"][R] == {
        "currentInstanceCount": 3, "otherAssociatedInstanceCount": other,
        "backedInstanceCount": backed,
    }
    assert OTHER not in details["instances"]


@pytest.mark.parametrize("capacity,state,expected", [
    (None, "unavailable", "not_protected"), (0, "available", "not_protected"),
    (1, "available", "protected"), (-1, "invalid", "unknown"),
    (True, "invalid", "unknown"), ("1", "invalid", "unknown"),
    (1.0, "invalid", "unknown"), ({}, "invalid", "unknown"),
])
def test_capacity_native_types_and_raw_unavailable_distinction(capacity, state, expected):
    row, cr = vm(), reservation(capacity)
    cr["properties"]["provisioningState"] = "Failed"
    details = assess_protection([row], inventory(cr), [])
    evidence = details["capacityReservations"][R]
    assert evidence["currentCapacityState"] == state
    assert row["protection"]["status"] == expected
    assert evidence["assessedCapacity"] == (capacity if state == "available" else 0 if state == "unavailable" else None)
    message = next(i["message"] for i in evidence["issues"] if i["code"] == "operation_state")
    assert "provisioning state as Failed" in message
    assert "details of the failed operation" in message
    if state == "available":
        assert f"using the {capacity} reserved units Azure currently reports" in message
    else:
        assert "has not reported a usable reserved capacity value" in message
        assert "Capacity backing is assessed using" not in message


@pytest.mark.parametrize("configured,current", [(1, 4), (5, 0), (0, 1), (3, 3)])
def test_quantity_difference_message_reports_both_observed_values(configured, current):
    row, cr = vm(), reservation(current)
    cr["sku"]["capacity"] = configured
    details = assess_protection([row], inventory(cr), [])
    evidence = details["capacityReservations"][R]
    messages = [i["message"] for i in evidence["issues"] if i["code"] == "quantity_difference"]
    if configured == current:
        assert messages == []
    else:
        assert messages == [
            f"Configured quantity: {configured} units; Azure-reported current capacity: {current} units. "
            "Capacity backing uses the reported current capacity."
        ]
    assert evidence["assessedCapacity"] == current


def test_absent_runtime_capacity_and_missing_membership_use_zero_without_fabrication():
    row, cr = vm(), reservation()
    del cr["properties"]["instanceView"]
    del cr["properties"]["virtualMachinesAssociated"]
    details = assess_protection([row], inventory(cr), [])
    evidence = details["capacityReservations"][R]
    assert row["protection"]["status"] == "not_protected"
    assert evidence["currentCapacity"] is None and evidence["assessedCapacity"] == 0
    assert evidence["associatedInstanceIds"] == {"state": "unavailable", "ids": []}
    assert details["resources"][V]["contributions"][R]["otherAssociatedInstanceCount"] is None


@pytest.mark.parametrize("members", [None, "bad", [{"id": V}, {"id": False}]])
def test_positive_capacity_requires_complete_valid_association_membership(members):
    row, cr = vm(), reservation()
    cr["properties"]["virtualMachinesAssociated"] = members
    details = assess_protection([row], inventory(cr), [])
    assert row["protection"]["status"] == "unknown"
    evidence = details["capacityReservations"][R]["associatedInstanceIds"]
    assert evidence["state"] == ("unavailable" if members is None else "invalid")
    if isinstance(members, list):
        assert evidence["ids"] == [V]


def test_allocated_associated_contradiction_is_local_and_no_silent_union():
    rows = [vm(), vm(OTHER, configuration={})]
    cr = reservation(2, [V, V.upper()], [V.upper(), OTHER])
    details = assess_protection(rows, inventory(cr), [])
    assert [row["protection"]["status"] for row in rows] == ["unknown", "not_protected"]
    assert details["capacityReservations"][R]["associatedInstanceIds"]["ids"] == [V]
    assert details["capacityReservations"][R]["allocatedInstanceIds"]["ids"] == sorted([V, OTHER])
    assert any(i["code"] == "allocation_association_conflict" for i in details["resources"][V]["issues"])
    cr["properties"]["instanceView"]["utilizationInfo"]["currentCapacity"] = 0
    assess_protection(rows, inventory(cr), [])
    assert rows[0]["protection"]["status"] == "not_protected"


def test_missing_optional_allocation_names_and_failed_state_do_not_gate_positive_capacity():
    row, cr = vm(), reservation(1)
    del cr["name"]
    cr["properties"]["provisioningState"] = "Failed"
    del cr["properties"]["instanceView"]["utilizationInfo"]["virtualMachinesAllocated"]
    details = assess_protection([row], inventory(cr), [])
    assert row["protection"]["status"] == "protected"
    assert details["capacityReservations"][R]["name"] is None
    assert details["capacityReservations"][R]["allocatedInstanceIds"]["state"] == "unavailable"


@pytest.mark.parametrize("count,observed,status", [
    (0, 0, "no_current_instances"), (1, 0, "unknown"),
    (None, 0, "unknown"), (False, 0, "unknown"), ("0", 0, "unknown"),
])
def test_empty_inventory_still_requires_readable_zero_configured_models(count, observed, status):
    row = model(count=count)
    details = assess_protection([row], [], children(observed))
    assert row["protection"]["status"] == status
    assert row["protection"]["currentInstanceCount"] == (0 if status == "no_current_instances" else None)
    assert len(details["resources"][M]["instanceIds"]["ids"]) == observed
    assert "desiredInstanceCount" not in repr(details)


@pytest.mark.parametrize("configured", [0, 1, 7, None, False, "invalid"])
def test_nonempty_inventory_uses_observed_instances_not_configured_count(configured):
    row, observed = model(count=configured), children(3)
    members = [child["id"] for child in observed]
    details = assess_protection([row], inventory(reservation(3, members)), observed)
    assert row["protection"]["status"] == "protected"
    assert row["protection"]["currentInstanceCount"] == 3
    assert row["protection"]["backedInstanceCount"] == 3
    assert details["resources"][M]["instanceIds"]["state"] == "complete"
    assert not any(issue["code"] == "inventory_conflict" for issue in details["resources"][M]["issues"])


def test_nonempty_unassociated_model_is_not_backed_despite_configured_count_mismatch():
    row = model(count=1, modelConfiguration={"virtualMachineProfile": {}})
    details = assess_protection([row], [], children(4, configuration={}))
    assert row["protection"]["status"] == "not_protected"
    assert row["protection"]["currentInstanceCount"] == 4
    assert row["protection"]["backedInstanceCount"] == 0
    assert details["resources"][M]["unmatchedInstanceIds"]["state"] == "complete"


@pytest.mark.parametrize("configured", [(2, 1), (0, 7), (None, "invalid")])
def test_pool_combines_all_models_and_credits_shared_reservation_once(configured):
    a, b = model(count=configured[0]), model(M + "-b", count=configured[1])
    observed = children(2) + children(1, M + "-b")
    pool_id = ROOT + POOL.replace("/agentpools", "/cluster/agentpools") + "/system"
    row = {
        "id": pool_id, "resourceType": POOL, "poolConfiguration": {},
        "_backingVmss": [a, b], "logicalZones": [], "location": "eastus",
    }
    cr = reservation(3, [child["id"] for child in observed])
    details = assess_protection([row], inventory(cr), observed)
    assert row["configuredAssociation"]["status"] == "not_configured"
    assert row["protection"]["status"] == "protected"
    assert row["protection"]["backedInstanceCount"] == 3
    assert len(details["resources"][pool_id]["contributions"]) == 1
    assert details["resources"][pool_id]["modelIds"]["ids"] == [M, M + "-b"]
    assert all(record["ownerResourceId"] == pool_id for record in details["models"].values())
    assert len(details["capacityReservations"]) == 1


def test_pool_with_observed_instances_still_checks_empty_models_for_zero():
    a, b = model(count=2), model(M + "-b", count=1)
    observed = children(1, M + "-b")
    row = {
        "id": ROOT + "microsoft.containerservice/managedclusters/cluster/agentpools/system",
        "resourceType": POOL, "poolConfiguration": {}, "_backingVmss": [a, b],
        "logicalZones": [], "location": "eastus",
    }
    reservations = inventory(reservation(1, [observed[0]["id"]]))
    assess_protection([row], reservations, observed)
    assert row["protection"]["status"] == "unknown"
    assert row["protection"]["currentInstanceCount"] is None
    row["_backingVmss"][0]["desiredInstanceCount"] = 0
    assess_protection([row], reservations, observed)
    assert row["protection"]["status"] == "protected"
    assert row["protection"]["currentInstanceCount"] == 1


def test_unresolved_pool_zero_never_means_no_current_instances():
    pool_id = ROOT + "microsoft.containerservice/managedclusters/cluster/agentpools/system"
    row = {"id": pool_id, "resourceType": POOL, "poolConfiguration": {"count": 0}, "_backingVmss": []}
    assess_protection([row], [], [])
    assert row["protection"]["status"] == "unknown"


@pytest.mark.parametrize("instance_zone,reservation_zone,mappings,status", [
    ("1", "2", {("sub", "eastus"): {"1": "physical-a"}, ("cr-sub", "eastus"): {"2": "physical-a"}}, "protected"),
    ("1", "1", {("sub", "eastus"): {"1": "physical-a"}, ("cr-sub", "eastus"): {"1": "physical-b"}}, "not_protected"),
    ("1", "1", {}, "unknown"),
])
def test_cross_subscription_zones_use_each_owner(instance_zone, reservation_zone, mappings, status):
    group = G.replace("/sub/", "/cr-sub/")
    cr = reservation(1, [] if status == "not_protected" else [V],
                     id=R.replace("/sub/", "/cr-sub/"), logicalZones=[reservation_zone])
    row = vm(configuration=config(group), logicalZones=[instance_zone])
    group_record = {"id": group, "properties": {}}
    details = assess_protection([row], [group_record, cr], [], mappings)
    assert row["protection"]["status"] == status
    assert details["capacityReservations"][cr["id"]]["subscriptionId"] == "cr-sub"


def test_same_subscription_logical_zones_need_no_physical_mapping():
    row = vm(logicalZones=["2"])
    assess_protection([row], inventory(reservation(1, logicalZones=["2"])), [])
    assert row["protection"]["status"] == "protected"
    assert row["physicalZones"] is None


def test_vmss_child_actual_zone_overrides_parent_configured_zone_without_fallback():
    row = model(count=1, logicalZones=["1"])
    observed = children(1, logicalZones=["2"])
    child_id = observed[0]["id"]
    cr = reservation(1, [child_id], logicalZones=["2"])

    details = assess_protection([row], inventory(cr), observed)

    assert row["protection"]["status"] == "protected"
    assert row["protection"]["backedInstanceCount"] == 1
    assert details["models"][M]["logicalZones"] == ["1"]
    assert details["instances"][child_id]["logicalZones"] == ["2"]
    assert details["resources"][M]["matchingReservationIds"]["ids"] == [R]

    row["logicalZones"] = ["2"]
    observed[0]["logicalZones"] = ["1"]
    cr["properties"]["virtualMachinesAssociated"] = []

    details = assess_protection([row], inventory(cr), observed)

    assert row["protection"]["status"] == "not_protected"
    assert row["protection"]["backedInstanceCount"] == 0
    assert details["resources"][M]["matchingReservationIds"]["ids"] == []
    assert details["resources"][M]["unmatchedInstanceIds"]["ids"] == [child_id]


def test_no_association_requires_no_matching_metadata_and_vm_always_counts_one():
    row = vm(configuration={}, vmSize=None, location=None, logicalZones=False)
    details = assess_protection([row], [], [])
    assert row["protection"]["status"] == "not_protected"
    assert row["protection"]["currentInstanceCount"] == 1
    assert details["resources"][V]["unmatchedInstanceIds"]["ids"] == [V]
    assert details["resources"][V]["modelIds"]["ids"] == []


@pytest.mark.parametrize("configuration", [None, False, {"capacityReservation": None},
                                           {"capacityReservation": {"capacityReservationGroup": {"id": False}}}])
def test_unusable_effective_configuration_is_unknown_not_confirmed_absence(configuration):
    row = vm(configuration=configuration)
    assess_protection([row], inventory(), [])
    assert row["configuredAssociation"]["status"] == "unknown"
    assert row["protection"]["status"] == "unknown"


def test_known_contributions_survive_unknown_other_reservation():
    a, b = children(2)
    b["configuration"] = config(G + "-missing")
    row = model(count=2)
    details = assess_protection([row], inventory(reservation(1, [a["id"]])), [a, b])
    assert row["protection"]["status"] == "unknown"
    assert row["protection"]["currentInstanceCount"] == 2
    assert row["protection"]["backedInstanceCount"] is None
    assert details["resources"][M]["contributions"][R]["backedInstanceCount"] == 1
    assert details["capacityReservationGroups"][G + "-missing"]["sourceState"] == "unavailable"


def test_referenced_unavailable_child_is_not_a_confirmed_match():
    row = vm()
    missing = R + "-missing"
    details = assess_protection([row], inventory(
        properties={"capacityReservations": [{"id": R}, {"id": missing}]},
    ), [])
    assert row["protection"]["status"] == "unknown"
    assert details["capacityReservations"][missing]["sourceState"] == "unavailable"
    assert missing not in details["resources"][V]["matchingReservationIds"]["ids"]


def test_matching_current_instance_missing_from_positive_membership_is_conflict():
    row = vm()
    assess_protection([row], inventory(reservation(1, [OTHER])), [])
    assert row["protection"]["status"] == "unknown"


def test_owned_child_referenced_by_reservation_but_missing_from_inventory_is_unknown():
    row, observed = model(count=1), children(1)
    missing = M + "/virtualmachines/missing"
    details = assess_protection([row], inventory(reservation(2, [observed[0]["id"], missing])), observed)
    assert row["protection"]["status"] == "unknown"
    assert row["protection"]["currentInstanceCount"] is None
    assert details["instances"][missing]["sourceState"] == "unavailable"
    assert details["models"][M]["instanceIds"]["state"] == "incomplete"


@pytest.mark.parametrize("override", [
    {"configuration": {}}, {"vmSize": "Different"}, {"location": "other"},
])
def test_positive_membership_cannot_override_contradictory_native_instance_fields(override):
    row = vm(**override)
    assess_protection([row], inventory(reservation(1)), [])
    assert row["protection"]["status"] == "unknown"


def test_competing_matches_cannot_double_credit_or_choose_first():
    row, a = vm(), reservation(1)
    b = deepcopy(a)
    b["id"] += "-b"
    details = assess_protection([row], [*inventory(a), b], [])
    assert row["protection"]["status"] == "unknown"
    assert row["protection"]["backedInstanceCount"] is None
    assert not details["resources"][V]["contributions"]


@pytest.mark.parametrize("field,value", [
    ("vmSize", "Different"), ("configuration", {}),
    ("location", "other"), ("logicalZones", ["1"]),
])
def test_conflicting_duplicates_are_unknown_not_last_wins(field, value):
    a, b = vm(), vm(**{field: value})
    rows = [a, b]
    assess_protection(rows, inventory(reservation(1)), [])
    assert all(row["protection"]["status"] == "unknown" for row in rows)


def test_identical_case_duplicates_and_membership_ids_collapse():
    row = vm()
    duplicate = deepcopy(row)
    duplicate["id"] = V.upper()
    details = assess_protection([row, duplicate], inventory(reservation(1, [V, V.upper()])), [])
    assert row["protection"]["status"] == "protected"
    assert list(details["instances"]) == [V]
    assert details["capacityReservations"][R]["associatedInstanceIds"]["ids"] == [V]


def test_optional_duplicate_context_conflicts_do_not_invalidate_backing():
    row, a = vm(), reservation(1)
    b = deepcopy(a)
    b["properties"]["provisioningState"] = "Failed"
    b["sku"]["capacity"] = 20
    del b["properties"]["instanceView"]["utilizationInfo"]["virtualMachinesAllocated"]
    details = assess_protection([row], [*inventory(a), b], [])
    assert row["protection"]["status"] == "protected"
    assert details["capacityReservations"][R]["allocatedInstanceIds"]["state"] == "invalid"


def test_duplicate_membership_conflict_is_required_only_for_positive_capacity():
    row, a = vm(), reservation(0)
    b = deepcopy(a)
    b["properties"]["virtualMachinesAssociated"] = [{"id": OTHER}]
    details = assess_protection([row], [*inventory(a), b], [])
    assert row["protection"]["status"] == "not_protected"
    assert details["capacityReservations"][R]["associatedInstanceIds"]["state"] == "invalid"
    for cr in (a, b):
        cr["properties"]["instanceView"]["utilizationInfo"]["currentCapacity"] = 1
    assess_protection([row], [*inventory(a), b], [])
    assert row["protection"]["status"] == "unknown"


def test_duplicate_native_capacity_boolean_is_not_equal_to_integer_one():
    row, a = vm(), reservation(1)
    b = deepcopy(a)
    b["properties"]["instanceView"]["utilizationInfo"]["currentCapacity"] = True
    details = assess_protection([row], [*inventory(a), b], [])
    assert row["protection"]["status"] == "unknown"
    assert details["capacityReservations"][R]["currentCapacityState"] == "invalid"


def test_prerequisites_remain_independent_and_projection_has_no_retired_fields():
    row = vm(hasLegacyVMNVATag=True, powerState="deallocated",
             reservationStatus="legacy", typeDetails={"desiredInstanceCount": 2})
    details = assess_protection([row], inventory(reservation(1)), [])
    apply_odcr_eligibility([row])
    result = project_vm_list_row(row)
    assert result["protection"]["status"] == "protected"
    assert result["odcrSupportabilityStatus"] == "Unsupported"
    assert len(result["odcrRequirements"]) == 9
    assert not {"powerState", "reservationStatus", "configuration"} & result.keys()
    assert "desiredInstanceCount" not in result["typeDetails"]
    assert "powerState" not in repr(details)


def test_query_native_evidence_and_no_lifecycle_filter_or_arm_path():
    query = build_vm_graph_query(resource_groups=["a'b"], deployment_types=["Zone 2"], vmss_flexible=["false"])
    assert "resourceGroup in~ ('a''b')" in query
    assert "vmSize = properties.hardwareProfile.vmSize" in query
    assert "configuration = properties" in query
    assert "powerState" not in query
    reservation_query = build_capacity_reservation_graph_query()
    assert "sku, properties" in reservation_query
    assert "join" not in reservation_query
    assert "id = tolower(id)" in reservation_query
    with pytest.raises(TypeError):
        build_vm_graph_query(reservation_statuses=["Not associated"])
    with pytest.raises(ValueError):
        build_vm_graph_query(deployment_types=["Zonal"])


def test_wire_contract_defects_are_explicit_errors():
    row = vm()
    details = assess_protection([row], [], [])
    del details["resources"][V]
    with pytest.raises(ValueError, match="details|owner reference"):
        validate_protection_contract([row], details)
    assert vm_list_metadata()["schemaVersion"] == 5
    assert set(empty_details()) == {"resources", "models", "instances", "capacityReservationGroups", "capacityReservations"}


def test_zone_lookup_pairs_come_from_owner_ids_and_actual_instances():
    row = vm(subscriptionId="wrong")
    child = children(1)[0]
    child["id"] = child["id"].replace("/sub/", "/child-sub/")
    assert zone_mapping_pairs([row, child], []) == {("sub", "eastus"), ("child-sub", "eastus")}
