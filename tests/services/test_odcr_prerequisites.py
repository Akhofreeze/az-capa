import copy

import pytest

from services.odcr_coverage import apply_odcr_eligibility, project_vm_list_row, vm_list_metadata
from services.odcr_prerequisites import VM, VMSS, POOL, required_sku_rows
from services.odcr_resource_inventory import reconcile_aggregate_resources
from services.odcr_protection import _deduplicate


def vm(config=None, **extra):
    config = {} if config is None else config
    return {
        "id": "/vm/test", "resourceType": VM, "location": "eastus", "vmSize": "Standard_Test",
        "_prerequisiteSourceUsable": True, "_prerequisiteConfiguration": config,
        "_prerequisiteKeys": list(config), "_tagEvidenceUsable": True,
        "hasLegacyVMNVATag": False,
        "_skuSourceUsable": True,
        "_skuRecord": {"supportedCapacityReservationTypes": "Targeted"},
        **extra,
    }


def model(**extra):
    return {
        "id": "/subscriptions/sub/resourcegroups/nodes/providers/microsoft.compute/virtualmachinescalesets/test", "name": "model", "resourceType": VMSS,
        "subscriptionId": "sub", "resourceGroup": "nodes", "poolName": "system",
        "location": "eastus", "vmSize": "Standard_Test",
        "modelConfiguration": {
            "singlePlacementGroup": False, "platformFaultDomainCount": 1,
            "virtualMachineProfile": {},
        },
        "_tagEvidenceUsable": True, "hasLegacyVMNVATag": False,
        "_skuSourceUsable": True,
        "_skuRecord": {"supportedCapacityReservationTypes": "Targeted"},
        **extra,
    }


def pool(models=None, **extra):
    return {
        "id": "/cluster/test/agentpools/system", "resourceType": POOL, "name": "system",
        "location": "eastus", "vmSize": "Standard_Test", "poolConfiguration": {},
        "_backingVmss": [model()] if models is None else models,
        "_skuRecord": {"supportedCapacityReservationTypes": "Targeted"},
        "_skuSourceUsable": True,
        **extra,
    }


def check(row, key):
    apply_odcr_eligibility([row])
    return next(value for value in row["odcrRequirements"] if value["key"] == key)


@pytest.mark.parametrize("row,applicable", [(vm(), 8), (model(), 7), (pool(), 7)])
def test_exhaustive_contract_supported_and_internal_evidence_hidden(row, applicable):
    apply_odcr_eligibility([row])
    assert row["odcrSupportabilityStatus"] == "Supported"
    projected = project_vm_list_row(row)
    definitions = vm_list_metadata()["odcrRequirements"]["definitions"]
    assert [value["key"] for value in projected["odcrRequirements"]] == [
        value["key"] for value in definitions
    ]
    assert len({value["key"] for value in projected["odcrRequirements"]}) == 9
    assert sum(value["status"] == "Passed" for value in projected["odcrRequirements"]) == applicable
    assert not any(key.startswith("_") for key in projected)
    assert "defaultStatus" not in vm_list_metadata()["odcrRequirements"]
    assert all(value["applicableResourceTypes"] for value in definitions)
    assert "reporting policy" in check(row, "ultraDisk")["reason"]


@pytest.mark.parametrize("value,status", [
    ("Regular", "Passed"), ("rEgUlAr", "Passed"), ("Spot", "Failed"),
    ("LOW", "Failed"), ("SpotPlus", "Failed"), (None, "Unknown"),
    (" ", "Unknown"), ("other", "Unknown"), (False, "Unknown"),
])
@pytest.mark.parametrize("kind", [VM, VMSS, POOL])
def test_priority_native_sources(value, status, kind):
    row = vm({"priority": value}) if kind == VM else (
        model(modelConfiguration={"virtualMachineProfile": {"priority": value}})
        if kind == VMSS else pool(poolConfiguration={"scaleSetPriority": value})
    )
    row["azureSpot"] = value == "Regular"
    assert check(row, "regularPriority")["status"] == status


@pytest.mark.parametrize("key,field", [
    ("dedicatedHost", "host"), ("dedicatedHost", "hostGroup"),
    ("availabilitySet", "availabilitySet"), ("proximityPlacementGroup", "proximityPlacementGroup"),
])
@pytest.mark.parametrize("value,status", [
    (None, "Passed"), ({}, "Unknown"), ({"id": None}, "Unknown"),
    ({"id": ""}, "Unknown"), ({"id": "/wrong"}, "Unknown"), ("bad", "Unknown"),
    ({"id": "/subscriptions/sub/resourceGroups/rg/providers/Microsoft.Compute/hosts/host"}, "Failed"),
])
def test_compute_reference_shape_and_null_rules(key, field, value, status):
    assert check(vm({field: value}), key)["status"] == status


@pytest.mark.parametrize("key,field", [
    ("dedicatedHost", "hostGroupID"), ("proximityPlacementGroup", "proximityPlacementGroupID"),
])
@pytest.mark.parametrize("value,status", [
    (None, "Passed"), ("", "Unknown"), ({}, "Unknown"), ("bad", "Unknown"),
    ("/subscriptions/sub/resourceGroups/rg/providers/Microsoft.Compute/hostGroups/host", "Failed"),
])
def test_pool_direct_reference_rules(key, field, value, status):
    assert check(pool(poolConfiguration={field: value}), key)["status"] == status


@pytest.mark.parametrize("key,flag", [("ultraDisk", "ultraSSDEnabled"), ("hibernation", "hibernationEnabled")])
@pytest.mark.parametrize("capabilities,status", [
    ({}, "Passed"), (None, "Unknown"), ("bad", "Unknown"),
    (True, "Unknown"),
])
def test_optional_capability_parent_rules(key, flag, capabilities, status):
    assert check(vm({"additionalCapabilities": capabilities}), key)["status"] == status


@pytest.mark.parametrize("key,flag", [("ultraDisk", "ultraSSDEnabled"), ("hibernation", "hibernationEnabled")])
@pytest.mark.parametrize("value,status", [(True, "Failed"), (False, "Passed"), (None, "Unknown"), ("false", "Unknown"), (0, "Unknown")])
def test_native_boolean_capabilities_not_disk_or_power_state(key, flag, value, status):
    for power in ("VM running", "VM deallocated"):
        row = vm({"additionalCapabilities": {flag: value}}, powerState=power, hasUltraDiskStorageAttached=False)
        assert check(row, key)["status"] == status


@pytest.mark.parametrize("kind", [VMSS, POOL])
@pytest.mark.parametrize("value,status", [
    (True, "Failed"), (False, "Passed"), (None, "Unknown"),
    ("false", "Unknown"), (0, "Unknown"), (1, "Unknown"),
])
def test_aggregate_ultra_capability_requires_native_booleans(kind, value, status):
    row = (
        model(modelConfiguration={"additionalCapabilities": {"ultraSSDEnabled": value}})
        if kind == VMSS else pool(poolConfiguration={"enableUltraSSD": value})
    )
    assert check(row, "ultraDisk")["status"] == status


@pytest.mark.parametrize("single,count,status", [
    (False, 1, "Passed"), (True, None, "Failed"), (None, 4, "Failed"),
    (False, 2, "Unknown"), (False, 3, "Unknown"), (False, True, "Unknown"),
    (False, "1", "Unknown"), ("false", 1, "Unknown"), (False, 0, "Unknown"),
    (False, 1.0, "Unknown"), (None, None, "Unknown"),
])
def test_placement_exact_types_and_failure_precedence(single, count, status):
    row = model(modelConfiguration={"singlePlacementGroup": single, "platformFaultDomainCount": count})
    assert check(row, "vmssPlacementModel")["status"] == status


@pytest.mark.parametrize("record,status", [
    ({}, "Unknown"), (None, "Unknown"),
    ({"supportedCapacityReservationTypes": None}, "Failed"),
    ({"supportedCapacityReservationTypes": "DeferredSpot", "capacityReservationSupported": True}, "Failed"),
    ({"supportedCapacityReservationTypes": "Open, Targeted", "capacityReservationSupported": False}, "Passed"),
    ({"supportedCapacityReservationTypes": "tArGeTeD,Future"}, "Passed"),
    ({"supportedCapacityReservationTypes": "NotTargeted"}, "Unknown"),
    ({"supportedCapacityReservationTypes": "DeferredSpot,Future"}, "Unknown"),
    ({"supportedCapacityReservationTypes": "Targeted,"}, "Unknown"),
    ({"supportedCapacityReservationTypes": ""}, "Unknown"),
    ({"supportedCapacityReservationTypes": ["Targeted"]}, "Unknown"),
])
def test_reservation_type_catalogue_contract(record, status):
    result = check(vm(_skuRecord=record), "vmSkuSupport")
    assert result["status"] == status
    if record == {}:
        assert "administrator" in result["reason"]


def test_missing_projection_never_receives_optional_defaults():
    row = vm(_prerequisiteSourceUsable=False, _tagEvidenceUsable=None, _skuSourceUsable=False)
    apply_odcr_eligibility([row])
    assert {value["status"] for value in row["odcrRequirements"]} == {"Unknown", "Not applicable"}


@pytest.mark.parametrize("usable,present,status", [
    (True, True, "Failed"), (True, False, "Passed"), (False, False, "Unknown"),
    (None, True, "Unknown"), (True, None, "Unknown"), (True, "false", "Unknown"),
])
def test_resource_tag_evidence_guards(usable, present, status):
    row = model(_tagEvidenceUsable=usable, hasLegacyVMNVATag=present, desiredInstanceCount=0)
    assert check(row, "legacyVMNVA")["status"] == status


def test_pool_tags_cannot_substitute_for_model_tags():
    row = pool([model(_tagEvidenceUsable=False)], hasLegacyVMNVATag=False, _tagEvidenceUsable=True)
    assert check(row, "legacyVMNVA")["status"] == "Unknown"
    row = pool([model(hasLegacyVMNVATag=True)])
    assert check(row, "legacyVMNVA")["status"] == "Failed"


@pytest.mark.parametrize("desired,backing", [(True, False), (False, True)])
def test_pool_and_backing_ultra_failure_precedence(desired, backing):
    backing_model = model()
    backing_model["modelConfiguration"]["additionalCapabilities"] = {"ultraSSDEnabled": backing}
    row = pool([backing_model], poolConfiguration={"enableUltraSSD": desired})
    assert check(row, "ultraDisk")["status"] == "Failed"


def test_unretained_native_sku_input_is_unknown_even_with_a_catalogue_hit():
    assert check(vm(_skuSourceUsable=None), "vmSkuSupport")["status"] == "Unknown"


def test_model_top_level_sku_evidence_does_not_depend_on_vm_profile_or_properties():
    row = model(modelConfiguration=None, _skuRecord={"supportedCapacityReservationTypes": None})
    assert check(row, "vmSkuSupport")["status"] == "Failed"
    assert check(row, "regularPriority")["status"] == "Unknown"


def test_multiple_owned_models_mixed_sizes_and_failure_precedence():
    first, second = model(), model(id="/model/second", vmSize="Standard_Other")
    row = pool([first, second], desiredInstanceCount=0)
    assert check(row, "vmSkuSupport")["status"] == "Passed"
    assert row["odcrSupportabilityStatus"] == "Supported"
    second["modelConfiguration"]["additionalCapabilities"] = {"ultraSSDEnabled": True}
    row["_backingEvidenceReason"] = "Other required evidence is unresolved."
    assert check(row, "ultraDisk")["status"] == "Failed"
    assert "enabled" in check(row, "ultraDisk")["reason"]
    assert check(row, "vmSkuSupport")["status"] == "Unknown"
    assert required_sku_rows([vm(), row])[1:] == [row, first, second]


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("change,key,status", [
    ({"modelConfiguration": {"additionalCapabilities": {"ultraSSDEnabled": True}}}, "ultraDisk", "Failed"),
    ({"modelConfiguration": {"additionalCapabilities": {"ultraSSDEnabled": None}}}, "ultraDisk", "Unknown"),
    ({"modelConfiguration": {"singlePlacementGroup": True}}, "vmssPlacementModel", "Failed"),
    ({"hasLegacyVMNVATag": True}, "legacyVMNVA", "Failed"),
])
def test_duplicate_model_prerequisites_survive_reconciliation(change, key, status, reverse):
    first = model(poolName="")
    second = {**copy.deepcopy(first), **change}
    sources = [first, second]
    if reverse:
        sources.reverse()
    rows = reconcile_aggregate_resources(sources, [])
    rows = reconcile_aggregate_resources([first, *rows], [])
    assert check(rows[0], key)["status"] == status
    assert len(rows) == 1
    assert not any(key.startswith("_") for key in project_vm_list_row(rows[0]))


@pytest.mark.parametrize("reverse", [False, True])
def test_duplicate_vm_configuration_and_tag_evidence_cannot_be_discarded(reverse):
    first = vm()
    first["id"] = "/subscriptions/sub/resourcegroups/rg/providers/microsoft.compute/virtualmachines/test"
    second = vm({"priority": "Spot"}, id=first["id"], hasLegacyVMNVATag=True)
    rows = list(_deduplicate([second, first] if reverse else [first, second]).values())
    assert check(rows[0], "regularPriority")["status"] == "Failed"
    assert check(rows[0], "legacyVMNVA")["status"] == "Failed"


@pytest.mark.parametrize("reverse", [False, True])
def test_duplicate_pool_profiles_preserve_desired_configuration(reverse):
    desired = {
        "id": "/subscriptions/sub/resourcegroups/clusters/providers/microsoft.containerservice/managedclusters/test",
        "name": "system", "subscriptionId": "sub", "nodeResourceGroup": "nodes",
        "poolConfiguration": {"enableUltraSSD": False},
    }
    conflicting = {**desired, "poolConfiguration": {"enableUltraSSD": True}}
    profiles = [conflicting, desired] if reverse else [desired, conflicting]
    row = reconcile_aggregate_resources([model()], profiles)[0]
    assert check(row, "ultraDisk")["status"] == "Failed"
    assert len(row["_backingVmss"]) == 1


def test_owned_duplicate_models_count_once_and_enrich_every_required_sku():
    first = model()
    second = model(vmSize="Standard_Other", _skuRecord={"supportedCapacityReservationTypes": None})
    backing = reconcile_aggregate_resources([first, second], [])[0]
    row = pool([backing, model(id=first["id"] + "-other")])
    assert {source["vmSize"] for source in required_sku_rows([row])} == {"Standard_Test", "Standard_Other"}
    result = check(row, "vmSkuSupport")
    assert result["status"] == "Failed"
    assert "1 of 2 observed backing models" in result["reason"]


def test_no_backing_missing_inputs_and_ambiguity_have_distinct_reasons():
    desired = {
        "id": "/subscriptions/sub/resourcegroups/clusters/providers/microsoft.containerservice/managedclusters/test", "name": "system", "subscriptionId": "sub",
        "nodeResourceGroup": "nodes", "poolConfiguration": {}, "vmSize": "Standard_Test",
        "location": "eastus", "_skuRecord": {"supportedCapacityReservationTypes": "Targeted"},
    }
    no_match = reconcile_aggregate_resources([], [desired])[0]
    assert "No backing Uniform VMSS" in check(no_match, "ultraDisk")["reason"]
    missing = reconcile_aggregate_resources([], [{**desired, "nodeResourceGroup": None}])[0]
    assert "node resource group is missing" in check(missing, "ultraDisk")["reason"]
    bad_model = model()
    bad_model["modelConfiguration"]["additionalCapabilities"] = {"ultraSSDEnabled": True}
    ambiguous = reconcile_aggregate_resources([bad_model], [desired, {**desired, "id": desired["id"] + "-other"}])
    for row in ambiguous:
        assert row["_backingVmss"] == []
        assert check(row, "ultraDisk")["status"] == "Unknown"
        assert "ambiguous between AKS pools" in check(row, "ultraDisk")["reason"]
        assert check(row, "availabilitySet")["status"] == "Not applicable"
        assert check(row, "hibernation")["status"] == "Not applicable"


@pytest.mark.parametrize("config,phrase", [
    (None, "null"), ("bad", "malformed"), ({}, "omitted"),
    ({"additionalCapabilities": None}, "null additionalCapabilities"),
    ({"additionalCapabilities": {"ultraSSDEnabled": None}}, "null Ultra"),
    ({"additionalCapabilities": {"ultraSSDEnabled": "false"}}, "invalid str"),
])
def test_backing_capability_reasons_identify_actual_cause(config, phrase):
    result = check(pool([model(modelConfiguration=config)]), "ultraDisk")
    assert phrase in result["reason"]
    assert result["status"] == ("Passed" if config == {} else "Unknown")


@pytest.mark.parametrize("key,extra,phrase", [
    ("ultraDisk", {"modelConfiguration": None}, "modelConfiguration is null"),
    ("legacyVMNVA", {"_tagEvidenceUsable": False}, "resource-tag evidence"),
    ("vmSkuSupport", {"_skuRecord": {}}, "administrator"),
    ("vmssPlacementModel", {"modelConfiguration": {}}, "placement settings"),
])
def test_multiple_model_diagnostics_count_only_affected_owned_models(key, extra, phrase):
    row = pool([model(), model(id="/model/second", **extra)])
    result = check(row, key)
    assert result["status"] == "Unknown"
    assert "1 of 2 observed backing models" in result["reason"]
    assert phrase in result["reason"]
    assert result["resourceId"] == "/model/second"


def test_multiple_models_deduplicate_reasons_without_losing_affected_count():
    row = pool([
        model(modelConfiguration=None),
        model(id="/model/second", modelConfiguration=None),
        model(id="/model/third"),
    ])
    reason = check(row, "ultraDisk")["reason"]
    assert "2 of 3 observed backing models" in reason
    assert reason.count("modelConfiguration is null") == 1


def test_model_counts_preserve_failure_precedence_and_exclude_unresolved_candidates():
    row = pool([
        model(modelConfiguration=None),
        model(id="/model/second", modelConfiguration={
            "additionalCapabilities": {"ultraSSDEnabled": True},
        }),
    ], _backingEvidenceReason="Other candidates have ambiguous ownership.")
    result = check(row, "ultraDisk")
    assert result["status"] == "Failed"
    assert "1 of 2 observed backing models" in result["reason"]
    assert "enabled" in result["reason"]
    assert result["resourceId"] == "/model/second"
    assert row["odcrSupportabilityStatus"] == "Unsupported"


def test_projection_preserves_prerequisites_and_removes_retired_fields():
    row = model(typeDetails={"desiredInstanceCount": 0})
    apply_odcr_eligibility([row])
    original = copy.deepcopy(row["odcrRequirements"])
    result = project_vm_list_row(row)
    assert [item["status"] for item in result["odcrRequirements"]] == [item["status"] for item in original]
    assert result["odcrSupportabilityStatus"] == "Supported"
    assert "desiredInstanceCount" not in result["typeDetails"]
    assert "reservationStatus" not in result


@pytest.mark.parametrize("defect", ["missing", "duplicate", "unexpected", "order", "invalid", "applicability", "overall", "resourceType"])
def test_projection_rejects_contract_defects(defect):
    row = vm()
    apply_odcr_eligibility([row])
    requirements = row["odcrRequirements"]
    if defect == "missing":
        requirements.pop()
    elif defect == "duplicate":
        requirements[-1] = requirements[0]
    elif defect == "unexpected":
        requirements[0]["key"] = "extra"
    elif defect == "order":
        requirements.reverse()
    elif defect == "invalid":
        requirements[0]["status"] = "Maybe"
    elif defect == "applicability":
        requirements[0]["status"] = "Not applicable"
    elif defect == "resourceType":
        row.pop("resourceType")
    else:
        row["odcrSupportabilityStatus"] = None
    with pytest.raises(ValueError, match="contract"):
        project_vm_list_row(row)


def test_null_prerequisite_domain_remains_null():
    row = vm(odcrRequirements=None, odcrSupportabilityStatus=None)
    assert project_vm_list_row(row)["odcrRequirements"] is None


@pytest.mark.parametrize("extra", [
    {}, {"odcrRequirements": None}, {"odcrSupportabilityStatus": None},
])
def test_missing_domain_fields_are_not_an_unevaluated_domain(extra):
    with pytest.raises(ValueError, match="contract"):
        project_vm_list_row(vm(**extra))


def test_known_vm_projection_loss_cannot_use_omission_policy():
    row = vm(_prerequisiteKeys=["additionalCapabilities"])
    result = check(row, "ultraDisk")
    assert result["status"] == "Unknown"
    assert "projection did not retain" in result["reason"]
