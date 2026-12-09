"""Authoritative schema-5 capacity backing from the caller-visible ARG snapshot."""
from __future__ import annotations

import re
from copy import deepcopy

from services.odcr_prerequisites import VM, VMSS, POOL, prerequisite_evidence, prerequisite_sources

CHILD = VMSS + "/virtualmachines"
GROUP = "microsoft.compute/capacityreservationgroups"
RESERVATION = GROUP + "/capacityreservations"
KINDS = {
    VM: r"microsoft\.compute/virtualmachines/[^/\s]+",
    VMSS: r"microsoft\.compute/virtualmachinescalesets/[^/\s]+",
    CHILD: r"microsoft\.compute/virtualmachinescalesets/[^/\s]+/virtualmachines/[^/\s]+",
    GROUP: r"microsoft\.compute/capacityreservationgroups/[^/\s]+",
    RESERVATION: r"microsoft\.compute/capacityreservationgroups/[^/\s]+/capacityreservations/[^/\s]+",
    POOL: r"microsoft\.containerservice/managedclusters/[^/\s]+/agentpools/[^/\s]+",
}


def identifier(value, kind=None):
    if not isinstance(value, str):
        return None
    value = value.strip().rstrip("/").lower()
    prefix = r"/subscriptions/[^/\s]+/resourcegroups/[^/\s]+/providers/"
    patterns = [KINDS[kind]] if kind else list(KINDS.values())
    return value if any(re.fullmatch(prefix + pattern, value) for pattern in patterns) else None


def issue(record, code, field, message, related=()):
    record["issues"].append({
        "code": code, "field": field, "message": message,
        "relatedIds": sorted(set(related)),
    })


def ids(values=(), state="complete"):
    return {"state": state, "ids": sorted(set(values))}


def quantity(value):
    return value if type(value) is int and value >= 0 else None


def collection(value, record, field, kind=None):
    if value is None:
        issue(record, "unavailable_collection", field, f"{field} is unavailable.")
        return ids(state="unavailable")
    if not isinstance(value, list):
        issue(record, "invalid_collection", field, f"{field} must be an array.")
        return ids(state="invalid")
    known, invalid = [], False
    for item in value:
        normalized = identifier(item.get("id"), kind) if isinstance(item, dict) else None
        if kind is None and normalized and not (identifier(normalized, VM) or identifier(normalized, CHILD)):
            normalized = None
        if normalized:
            known.append(normalized)
        else:
            invalid = True
    if invalid:
        issue(record, "invalid_collection", field, f"{field} contains invalid references.", known)
    return ids(known, "invalid" if invalid else "complete")


def association(config, *, pool=False):
    if not isinstance(config, dict):
        return None, {"status": "unknown", "reason": "Native configuration is unavailable or invalid."}
    if pool:
        if "capacityReservationGroupID" not in config:
            return None, {"status": "not_configured"}
        raw = config["capacityReservationGroupID"]
    else:
        if "capacityReservation" not in config:
            return None, {"status": "not_configured"}
        parent = config["capacityReservation"]
        if not isinstance(parent, dict):
            return None, {"status": "unknown", "reason": "capacityReservation is null or malformed."}
        ref = parent.get("capacityReservationGroup")
        raw = ref.get("id") if isinstance(ref, dict) else None
    normalized = identifier(raw, GROUP)
    if normalized:
        return normalized, {"status": "configured"}
    return None, {"status": "unknown", "reason": "Configured CRG reference is null, blank or malformed."}


def _native_config(row, kind):
    if kind == POOL:
        return row.get("poolConfiguration")
    if kind == VMSS:
        config = row.get("modelConfiguration")
        return config.get("virtualMachineProfile") if isinstance(config, dict) else None
    return row.get("configuration")


def _base(row, resource_id, mappings):
    record = {
        "id": resource_id, "sourceState": "available", "issues": [],
        **{field: row[field].strip() or None if isinstance(row.get(field), str) else None for field in (
            "name", "subscriptionId", "subscriptionName", "resourceGroup", "location", "vmSize",
        )},
    }
    # Identity ownership comes from a validated full ID, not optional projected metadata.
    record["subscriptionId"] = resource_id.split("/")[2]
    zones = row.get("logicalZones")
    if zones is None:
        # Native ARM zones is optional for regional resources.
        record["logicalZones"] = []
    elif isinstance(zones, list) and all(isinstance(z, str) and re.fullmatch(r"[1-9][0-9]*", z) for z in zones):
        record["logicalZones"] = sorted(set(zones))
    else:
        record["logicalZones"] = None
        issue(record, "invalid_zones", "logicalZones", "Native zones must be an array of nonblank strings.")
    logical = record["logicalZones"]
    mapping = mappings.get((record["subscriptionId"], (record["location"] or "").lower()), {})
    mapping = {
        key: value.strip() for key, value in mapping.items()
        if isinstance(value, str) and value.strip()
    } if isinstance(mapping, dict) else {}
    record["physicalZones"] = (
        [mapping.get(z) for z in logical] if logical else [] if logical == [] else None
    )
    if logical and not all(record["physicalZones"]):
        record["physicalZones"] = None
    return record


def _stub(resource_id):
    record = {
        "id": resource_id, "sourceState": "unavailable", "issues": [],
        "name": None, "subscriptionId": resource_id.split("/")[2],
        "subscriptionName": None, "resourceGroup": None,
        "location": None, "vmSize": None, "logicalZones": None, "physicalZones": None,
    }
    issue(record, "unavailable_source", None, "Referenced resource was not returned by ARG.", [resource_id])
    return record


def _deduplicate(rows, kind=None):
    result = {}
    for raw in rows:
        key = identifier(raw.get("id"), kind)
        if not key:
            raise ValueError("ARG returned an invalid resource ID.")
        value = deepcopy(raw)
        value["id"] = key
        if key in result:
            previous = result[key]
            for flag in ("_duplicateConflict", "_associationConflict", "_configuredCountConflict"):
                if value.get(flag):
                    previous[flag] = True
            # Casing does not make identical ARM IDs or matching fields contradictory.
            def canonical(item):
                if isinstance(item, str):
                    return item.lower().rstrip("/")
                if isinstance(item, dict):
                    return {k: canonical(v) for k, v in item.items() if not k.startswith("_duplicate")}
                if isinstance(item, list):
                    return sorted((canonical(v) for v in item), key=repr)
                if isinstance(item, tuple):
                    return tuple(canonical(v) for v in item)
                if isinstance(item, (bool, int, float)):
                    return (type(item).__name__, item)
                return item
            required = {"vmSize", "location", "logicalZones"}
            if identifier(key, VMSS):
                required.add("poolName")
                if value.get("_configuredCountConflict") or canonical(previous.get("desiredInstanceCount")) != canonical(value.get("desiredInstanceCount")):
                    previous["_configuredCountConflict"] = True
                if isinstance(previous.get("modelConfiguration"), dict) != isinstance(value.get("modelConfiguration"), dict):
                    previous["_duplicateConflict"] = True
            elif identifier(key, POOL):
                required.add("nodeResourceGroup")
            if identifier(key, RESERVATION):
                def reservation_values(source):
                    props = source.get("properties")
                    props = props if isinstance(props, dict) else {}
                    view = props.get("instanceView")
                    view = view if isinstance(view, dict) else {}
                    utilization = view.get("utilizationInfo")
                    utilization = utilization if isinstance(utilization, dict) else {}
                    return props, utilization
                a, au = reservation_values(previous)
                b, bu = reservation_values(value)
                for flag, left, right in (
                    ("_capacityConflict", au.get("currentCapacity"), bu.get("currentCapacity")),
                    ("_membershipConflict", a.get("virtualMachinesAssociated"), b.get("virtualMachinesAssociated")),
                    ("_allocationConflict", au.get("virtualMachinesAllocated"), bu.get("virtualMachinesAllocated")),
                ):
                    if canonical(left) != canonical(right):
                        previous[flag] = True
                        if flag != "_capacityConflict":
                            raw_field = "virtualMachinesAssociated" if flag == "_membershipConflict" else "virtualMachinesAllocated"
                            existing = previous.setdefault("_conflictingCollections", {}).setdefault(raw_field, [])
                            existing.extend(left if isinstance(left, list) else [])
                            existing.extend(right if isinstance(right, list) else [])
                if isinstance(previous.get("properties"), dict) != isinstance(value.get("properties"), dict):
                    previous["_duplicateConflict"] = True
            elif identifier(key, GROUP):
                required = {"properties"}
            else:
                native_kind = POOL if identifier(key, POOL) else VMSS if identifier(key, VMSS) else VM
                if identifier(key, native_kind):
                    variants = previous.get("_duplicatePrerequisiteSources", [])
                    known = [canonical(prerequisite_evidence(previous)), *map(canonical, variants)]
                    for source in prerequisite_sources(value):
                        evidence = prerequisite_evidence(source)
                        normalized = canonical(evidence)
                        if normalized not in known:
                            variants.append(evidence)
                            known.append(normalized)
                    if variants:
                        previous["_duplicatePrerequisiteSources"] = variants
                a = association(_native_config(previous, native_kind), pool=native_kind == POOL)
                b = association(_native_config(value, native_kind), pool=native_kind == POOL)
                if canonical(a) != canonical(b):
                    previous["_associationConflict"] = True
                    if native_kind == VM:
                        previous["_duplicateConflict"] = True
            if canonical({k: previous.get(k) for k in required}) != canonical({k: value.get(k) for k in required}):
                previous["_duplicateConflict"] = True
        else:
            result[key] = value
    return result


def _matches(instance, reservation):
    missing = False
    for field in ("vmSize", "location"):
        left, right = instance[field], reservation[field]
        if not left or not right:
            missing = True
        elif left.lower() != right.lower():
            return False
    left, right = instance["logicalZones"], reservation["logicalZones"]
    if left is None or right is None or len(left) > 1 or len(right) > 1:
        return None
    if not left or not right:
        return False if left != right else None if missing else True
    if instance["subscriptionId"] == reservation["subscriptionId"]:
        return False if left != right else None if missing else True
    a, b = instance["physicalZones"], reservation["physicalZones"]
    return False if a and b and a != b else None if missing or not a or not b else True


def empty_details():
    return {name: {} for name in (
        "resources", "models", "instances", "capacityReservationGroups", "capacityReservations",
    )}


def assess_protection(rows, reservation_rows, instance_rows, mappings=None):
    """Mutate canonical rows with assessment; return the five normalized evidence maps.

    All input families must be completely paginated. Model counts are internal
    consistency checks; only enumerated instance IDs are the demand denominator.
    """
    mappings = mappings or {}
    details = empty_details()
    resources, models, instances, groups, reservations = details.values()
    sources = _deduplicate(reservation_rows)
    for resource_id, source in sources.items():
        if identifier(resource_id, GROUP):
            record = _base(source, resource_id, mappings)
            props = source.get("properties")
            record["reservationIds"] = collection(
                props.get("capacityReservations") if isinstance(props, dict) else None,
                record, "reservationIds", RESERVATION,
            )
            # An omitted optional CRG child list is supplemented by fully retrieved CR inventory.
            if isinstance(props, dict) and "capacityReservations" not in props:
                record["reservationIds"] = ids()
                record["issues"] = []
            if not isinstance(props, dict):
                record["sourceState"] = "invalid"
                issue(record, "invalid_source", "properties", "CRG properties are unavailable or invalid.")
            groups[resource_id] = record
        elif identifier(resource_id, RESERVATION):
            record = _base(source, resource_id, mappings)
            props, sku = source.get("properties"), source.get("sku")
            record["capacityReservationGroupId"] = resource_id.rsplit("/capacityreservations/", 1)[0]
            if not isinstance(props, dict):
                record["sourceState"] = "invalid"
                issue(record, "invalid_source", "properties", "Reservation properties are unavailable or invalid.")
                props = {}
            view = props.get("instanceView")
            utilization = view.get("utilizationInfo") if isinstance(view, dict) else None
            raw = utilization.get("currentCapacity") if isinstance(utilization, dict) else None
            malformed_parent = (
                ("instanceView" in props and view is not None and not isinstance(view, dict))
                or (isinstance(view, dict) and "utilizationInfo" in view
                    and utilization is not None and not isinstance(utilization, dict))
            )
            q = quantity(raw)
            state = "available" if q is not None else "unavailable" if raw is None and not malformed_parent else "invalid"
            if source.get("_capacityConflict"):
                q, state = None, "invalid"
            record.update({
                "currentCapacity": q, "currentCapacityState": state,
                "assessedCapacity": q if state == "available" else 0 if state == "unavailable" and record["sourceState"] == "available" else None,
                "configuredCapacity": quantity(sku.get("capacity")) if isinstance(sku, dict) else None,
                "provisioningState": props.get("provisioningState") if isinstance(props.get("provisioningState"), str) else None,
                "associatedInstanceIds": collection(props.get("virtualMachinesAssociated"), record, "associatedInstanceIds"),
                "allocatedInstanceIds": collection(utilization.get("virtualMachinesAllocated") if isinstance(utilization, dict) else None, record, "allocatedInstanceIds"),
            })
            if state == "unavailable":
                issue(record, "zero_capacity_assumption", "currentCapacity", "Runtime capacity is unavailable; assess zero confirmed units, not an observed zero.")
            if state == "invalid":
                issue(record, "invalid_capacity", "currentCapacity", "Runtime capacity must be a nonnegative integer excluding booleans.")
            if record["provisioningState"] and record["provisioningState"].lower() != "succeeded":
                capacity_message = (
                    f"Capacity backing is assessed using the {q} reserved units Azure currently reports."
                    if state == "available" else
                    "Azure has not reported a usable reserved capacity value."
                )
                operation = "the failed operation" if record["provisioningState"].lower() == "failed" else "the operation"
                issue(record, "operation_state", "provisioningState",
                      f"Azure reports this reservation's provisioning state as {record['provisioningState']}. "
                      f"{capacity_message} Check the reservation in Azure for details of {operation}.")
            if q is not None and record["configuredCapacity"] is not None and q != record["configuredCapacity"]:
                issue(record, "quantity_difference", "configuredCapacity",
                      f"Configured quantity: {record['configuredCapacity']} units; "
                      f"Azure-reported current capacity: {q} units. "
                      "Capacity backing uses the reported current capacity.")
            reservations[resource_id] = record
            for flag, raw_field, evidence_field in (
                ("_membershipConflict", "virtualMachinesAssociated", "associatedInstanceIds"),
                ("_allocationConflict", "virtualMachinesAllocated", "allocatedInstanceIds"),
            ):
                if source.get(flag):
                    record[evidence_field] = collection(
                        source["_conflictingCollections"][raw_field], record, evidence_field,
                    )
                    record[evidence_field]["state"] = "invalid"
                    issue(record, "duplicate_collection_conflict", evidence_field, "Duplicate source records contain conflicting consumer evidence.", record[evidence_field]["ids"])
        else:
            raise ValueError("Unexpected resource kind in reservation inventory.")
        if source.get("_duplicateConflict"):
            record["sourceState"] = "invalid"
            issue(record, "duplicate_conflict", None, "Conflicting duplicate source records.", [resource_id])

    for reservation_id, record in reservations.items():
        group_id = record["capacityReservationGroupId"]
        if group_id not in groups:
            groups[group_id] = {**_stub(group_id), "reservationIds": ids(state="unavailable")}
        evidence = groups[group_id]["reservationIds"]
        evidence["ids"] = sorted(set(evidence["ids"]) | {reservation_id})
        if evidence["state"] == "unavailable":
            evidence["state"] = "incomplete"
    for group in groups.values():
        for reservation_id in group["reservationIds"]["ids"]:
            if reservation_id not in reservations:
                reservations[reservation_id] = {
                    **_stub(reservation_id), "capacityReservationGroupId": group["id"],
                    "currentCapacity": None, "currentCapacityState": "unavailable",
                    "assessedCapacity": None, "configuredCapacity": None, "provisioningState": None,
                    "associatedInstanceIds": ids(state="unavailable"), "allocatedInstanceIds": ids(state="unavailable"),
                }

    canonical = _deduplicate(rows)
    child_sources = _deduplicate(instance_rows, CHILD)
    owner_models = {}
    for resource_id, row in canonical.items():
        kind = row.get("resourceType")
        native_models = row.get("_backingVmss", []) if kind == POOL else [row] if kind == VMSS else []
        model_sources = _deduplicate(native_models, VMSS)
        owner_models[resource_id] = model_sources
        for model_id, source in model_sources.items():
            model = _base(source, model_id, mappings)
            group_id, configured = association(_native_config(source, VMSS))
            if source.get("_associationConflict"):
                group_id, configured = None, {"status": "unknown", "reason": "Conflicting model CRG references."}
            model.update({
                "ownerResourceId": resource_id,
                "capacityReservationGroupId": group_id, "configuredAssociation": configured,
                "instanceIds": ids(i for i in child_sources if i.rsplit("/virtualmachines/", 1)[0] == model_id),
            })
            if source.get("_duplicateConflict"):
                model["sourceState"] = "invalid"
                issue(model, "duplicate_conflict", None, "Conflicting model inventory.", [model_id])
            if model_id in models and models[model_id]["ownerResourceId"] != resource_id:
                models[model_id]["ownerResourceId"] = None
                models[model_id]["sourceState"] = "invalid"
                model = models[model_id]
            models[model_id] = model
        for model_id, source in _deduplicate(row.get("_ambiguousBackingVmss", []), VMSS).items():
            record = _base(source, model_id, mappings)
            group_id, configured = association(_native_config(source, VMSS))
            record.update({
                "sourceState": "invalid", "ownerResourceId": None,
                "capacityReservationGroupId": group_id, "configuredAssociation": configured,
                "instanceIds": ids(i for i in child_sources if i.rsplit("/virtualmachines/", 1)[0] == model_id),
            })
            issue(record, "ambiguous_owner", "ownerResourceId", "Model ownership is ambiguous between canonical pools.", [model_id])
            models[model_id] = record
    for instance_id, source in child_sources.items():
        model_id = instance_id.rsplit("/virtualmachines/", 1)[0]
        model = models.get(model_id)
        record = _base(source, instance_id, mappings)
        group_id, configured = association(_native_config(source, CHILD))
        if source.get("_associationConflict"):
            group_id, configured = None, {"status": "unknown", "reason": "Conflicting instance CRG references."}
        record.update({
            "ownerResourceId": model["ownerResourceId"] if model else None,
            "modelId": model_id, "capacityReservationGroupId": group_id,
            "configuredAssociation": configured,
            "latestModelApplied": source.get("configuration", {}).get("latestModelApplied") if isinstance(source.get("configuration"), dict) else None,
        })
        if record["latestModelApplied"] is not None and type(record["latestModelApplied"]) is not bool:
            record["latestModelApplied"] = None
            issue(record, "invalid_diagnostic", "latestModelApplied", "Native latestModelApplied is not a boolean.")
        if source.get("_duplicateConflict"):
            record["sourceState"] = "invalid"
            issue(record, "duplicate_conflict", None, "Conflicting instance inventory.", [instance_id])
        instances[instance_id] = record
        if model is None:
            models[model_id] = {
                **_stub(model_id), "ownerResourceId": None,
                "capacityReservationGroupId": None,
                "configuredAssociation": {"status": "unknown", "reason": "Model is unavailable."},
                "instanceIds": ids([instance_id], "incomplete"),
            }
    for reservation in reservations.values():
        referenced = set(reservation["associatedInstanceIds"]["ids"]) | set(reservation["allocatedInstanceIds"]["ids"])
        for instance_id in referenced:
            if not identifier(instance_id, CHILD) or instance_id in child_sources:
                continue
            model_id = instance_id.rsplit("/virtualmachines/", 1)[0]
            model = models.get(model_id)
            if model is not None and model["ownerResourceId"] is not None:
                model["instanceIds"]["state"] = "incomplete"
                issue(model, "inventory_reference_gap", "instanceIds", "Reservation evidence references an owned instance absent from the fully retrieved child inventory.", [instance_id, reservation["id"]])
                instances[instance_id] = {
                    **_stub(instance_id), "ownerResourceId": model["ownerResourceId"],
                    "modelId": model_id, "capacityReservationGroupId": None,
                    "configuredAssociation": {"status": "unknown", "reason": "Referenced instance was not returned by the child inventory."},
                    "latestModelApplied": None,
                }
    for resource_id, row in canonical.items():
        kind = row["resourceType"]
        group_id, configured = association(_native_config(row, kind), pool=kind == POOL)
        if row.get("_associationConflict"):
            group_id, configured = None, {"status": "unknown", "reason": "Conflicting configured CRG references."}
        row["capacityReservationGroupId"], row["configuredAssociation"] = group_id, configured
        model_ids = list(owner_models[resource_id])
        current_ids = [resource_id] if kind == VM else sorted({
            i for m in model_ids for i in models[m]["instanceIds"]["ids"]
        })
        if kind == VM:
            record = _base(row, resource_id, mappings)
            record.update({
                "ownerResourceId": resource_id, "modelId": None,
                "capacityReservationGroupId": group_id, "configuredAssociation": configured,
                "latestModelApplied": None,
            })
            if row.get("_duplicateConflict"):
                record["sourceState"] = "invalid"
                issue(record, "duplicate_conflict", None, "Conflicting VM inventory.", [resource_id])
            instances[resource_id] = record
        detail = {
            "id": resource_id,
            "modelIds": ids(model_ids), "instanceIds": ids(current_ids),
            "matchingReservationIds": ids(), "unmatchedInstanceIds": ids(),
            "contributions": {}, "issues": [],
        }
        resources[resource_id] = detail
        inventory_bad = bool(row.get("_backingEvidenceReason") or row.get("_duplicateConflict"))
        if row.get("_backingEvidenceReason"):
            issue(detail, "ownership_unavailable", "modelIds", row["_backingEvidenceReason"])
        if kind == POOL and not model_ids:
            inventory_bad = True
        for model_id, source in owner_models[resource_id].items():
            model = models[model_id]
            observed = len(model["instanceIds"]["ids"])
            zero_unproven = observed == 0 and (
                quantity(source.get("desiredInstanceCount")) != 0 or source.get("_configuredCountConflict")
            )
            if zero_unproven or model["sourceState"] != "available" or model["ownerResourceId"] != resource_id or model["instanceIds"]["state"] != "complete":
                inventory_bad = True
                message = (
                    "Empty instance inventory requires a readable model consistently configured for zero."
                    if zero_unproven else
                    "Model ownership or observed instance inventory is unavailable, ambiguous or inconsistent."
                )
                issue(detail, "inventory_conflict", "instanceIds", message, [model_id])
            if not isinstance(source.get("modelConfiguration"), dict):
                inventory_bad = True
            if models[model_id]["capacityReservationGroupId"] != group_id:
                issue(detail, "model_configuration_difference", "modelIds", "Desired resource and owned model CRG references differ.", [model_id])
        if inventory_bad:
            detail["instanceIds"]["state"] = "incomplete"
            issue(detail, "incomplete_inventory", "instanceIds", "Current-instance ownership/inventory is not established.")
        buckets, unmatched, evidence_bad = {}, [], inventory_bad
        for instance_id in current_ids:
            instance = instances[instance_id]
            assoc = instance["configuredAssociation"]["status"]
            for reservation in reservations.values():
                if reservation["assessedCapacity"] is None or reservation["assessedCapacity"] <= 0:
                    continue
                if instance_id not in reservation["associatedInstanceIds"]["ids"]:
                    continue
                if instance["capacityReservationGroupId"] != reservation["capacityReservationGroupId"] or _matches(instance, reservation) is False:
                    evidence_bad = True
                    issue(detail, "instance_reservation_conflict", "instanceIds", "Positive reservation membership contradicts the native effective association or actual matching metadata.", [instance_id, reservation["id"]])
            if instance["sourceState"] != "available":
                evidence_bad = True
            if assoc == "not_configured":
                unmatched.append(instance_id)
                continue
            if assoc == "unknown":
                evidence_bad = True
                issue(detail, "effective_configuration", "instanceIds", "Effective instance CRG configuration is unavailable or invalid.", [instance_id])
                continue
            effective = instance["capacityReservationGroupId"]
            if effective != group_id:
                issue(detail, "configuration_difference", "instanceIds", "Configured resource and effective instance CRG references differ.", [instance_id, effective])
            group = groups.get(effective)
            if group is None:
                group = {**_stub(effective), "reservationIds": ids(state="unavailable")}
                groups[effective] = group
            if group["sourceState"] != "available" or group["reservationIds"]["state"] != "complete":
                evidence_bad = True
            candidates, unresolved = [], False
            for reservation_id in group["reservationIds"]["ids"]:
                reservation = reservations[reservation_id]
                matching = _matches(instance, reservation)
                if matching is None:
                    unresolved = True
                elif matching:
                    candidates.append(reservation_id)
            if unresolved:
                evidence_bad = True
                issue(detail, "matching_unavailable", "matchingReservationIds", "Required reservation size, location or physical-zone matching evidence is unavailable.", [instance_id])
            if len(candidates) > 1:
                positive = [r for r in candidates if reservations[r]["assessedCapacity"] != 0]
                confirmed = [r for r in positive if instance_id in reservations[r]["associatedInstanceIds"]["ids"]
                             and reservations[r]["associatedInstanceIds"]["state"] == "complete"]
                if len(confirmed) == 1 and all(reservations[r]["associatedInstanceIds"]["state"] == "complete" for r in positive):
                    candidates = confirmed
                else:
                    evidence_bad = True
                    issue(detail, "competing_reservations", "matchingReservationIds", "Competing reservation matches cannot be assigned unambiguously.", candidates)
                    continue
            if not candidates:
                if not unresolved and group["sourceState"] == "available" and group["reservationIds"]["state"] == "complete":
                    unmatched.append(instance_id)
                continue
            buckets.setdefault(candidates[0], set()).add(instance_id)
        total = 0
        for reservation_id, current in sorted(buckets.items()):
            reservation = reservations[reservation_id]
            q = reservation["assessedCapacity"]
            membership = reservation["associatedInstanceIds"]
            contribution = {
                "currentInstanceCount": len(current), "otherAssociatedInstanceCount": None,
                "backedInstanceCount": None,
            }
            detail["contributions"][reservation_id] = contribution
            if reservation["sourceState"] != "available" or q is None:
                evidence_bad = True
            elif q == 0:
                contribution["backedInstanceCount"] = 0
                if membership["state"] == "complete" and current <= set(membership["ids"]):
                    contribution["otherAssociatedInstanceCount"] = len(set(membership["ids"]) - current)
                else:
                    contribution["currentInstanceCount"] = None
            elif membership["state"] != "complete" or not current <= set(membership["ids"]):
                evidence_bad = True
                issue(detail, "membership_conflict", "contributions", "Positive-capacity associated membership is incomplete or omits a matching current instance.", [reservation_id, *current])
            else:
                allocated = reservation["allocatedInstanceIds"]
                contradiction = set(allocated["ids"]) - set(membership["ids"])
                if contradiction:
                    evidence_bad = True
                    issue(detail, "allocation_association_conflict", "contributions", "Allocated consumer IDs are absent from complete associated membership.", [reservation_id, *contradiction])
                else:
                    other = len(set(membership["ids"]) - current)
                    contribution["otherAssociatedInstanceCount"] = other
                    contribution["backedInstanceCount"] = min(len(current), max(0, q - other))
            if contribution["backedInstanceCount"] is not None:
                total += contribution["backedInstanceCount"]
        detail["matchingReservationIds"] = ids(buckets, "incomplete" if evidence_bad else "complete")
        detail["unmatchedInstanceIds"] = ids(unmatched, "incomplete" if evidence_bad else "complete")
        count = len(current_ids) if not inventory_bad or kind == VM else None
        if inventory_bad:
            status, reason = "unknown", "Current-instance ownership or inventory is incomplete or inconsistent."
        elif not current_ids:
            status, reason = "no_current_instances", "Readable zero-configured models and complete ARG inventory establish no current instances."
        elif evidence_bad:
            status, reason = "unknown", "Required capacity-backing evidence is unavailable, invalid or conflicting."
            issue(detail, "required_evidence", None, reason)
        elif total > len(current_ids):
            raise ValueError("Backing contributions exceed the enumerated instance count.")
        elif total == len(current_ids):
            status, reason = "protected", "Reported matching capacity covers current instances under observed associated demand."
        elif total:
            status, reason = "partially_protected", "Only part of current demand has conservative matching capacity."
        else:
            status, reason = "not_protected", "No restart capacity is assured under observed configuration and associated demand."
        row["protection"] = {
            "status": status, "reason": reason, "currentInstanceCount": count,
            "backedInstanceCount": None if status == "unknown" else total,
        }
        if group_id and group_id not in groups:
            groups[group_id] = {**_stub(group_id), "reservationIds": ids(state="unavailable")}
        row["capacityReservationGroupName"] = groups[group_id]["name"] if group_id else None
        row["logicalZones"] = _base(row, resource_id, mappings)["logicalZones"]
        row["physicalZones"] = _base(row, resource_id, mappings)["physicalZones"]
        type_details = row.get("typeDetails")
        if isinstance(type_details, dict) and "backingVmssCapacityReservationGroupId" in type_details:
            backing_group = groups.get(type_details["backingVmssCapacityReservationGroupId"])
            type_details["backingVmssCapacityReservationGroupName"] = backing_group.get("name") if backing_group else None
    for record in [*models.values(), *instances.values()]:
        group_id = record["capacityReservationGroupId"]
        if group_id and group_id not in groups:
            groups[group_id] = {**_stub(group_id), "reservationIds": ids(state="unavailable")}
        if record["configuredAssociation"]["status"] == "unknown":
            issue(record, "configuration_unavailable", "configuredAssociation", record["configuredAssociation"]["reason"])
    for row in rows:
        row.update(canonical[identifier(row["id"])])
    validate_protection_contract(rows, details)
    return details


def validate_protection_contract(rows, details):
    """Fail explicit producer contract defects; never reinterpret them as Unknown."""
    if set(details) != set(empty_details()):
        raise ValueError("Invalid protectionDetails maps.")
    for name, records in details.items():
        if not isinstance(records, dict):
            raise ValueError("Protection evidence maps must be JSON objects.")
        for key, record in records.items():
            if not identifier(key):
                raise ValueError("Evidence map key is not a normalized supported resource ID.")
            if key != identifier(key):
                raise ValueError("Evidence map key is not normalized.")
            if record.get("id") != key:
                raise ValueError("Evidence record ID does not equal its map key.")
            if name != "resources" and record.get("sourceState") not in {"available", "unavailable", "invalid"}:
                raise ValueError("Invalid source evidence state.")
            if not isinstance(record.get("issues"), list):
                raise ValueError("Missing evidence issues.")
            for entry in record["issues"]:
                if set(entry) != {"code", "field", "message", "relatedIds"} or not all(
                    isinstance(entry[field], str) and entry[field] for field in ("code", "message")
                ) or (entry["field"] is not None and not isinstance(entry["field"], str)):
                    raise ValueError("Invalid evidence issue.")
                if entry["relatedIds"] != sorted(set(entry["relatedIds"])) or any(
                    not identifier(value) or identifier(value) != value for value in entry["relatedIds"]
                ):
                    raise ValueError("Invalid issue references.")
            evidence_fields = {
                "resources": ("modelIds", "instanceIds", "matchingReservationIds", "unmatchedInstanceIds"),
                "models": ("instanceIds",), "instances": (),
                "capacityReservationGroups": ("reservationIds",),
                "capacityReservations": ("associatedInstanceIds", "allocatedInstanceIds"),
            }[name]
            for field in evidence_fields:
                evidence = record.get(field)
                if not isinstance(evidence, dict) or set(evidence) != {"state", "ids"}:
                    raise ValueError("Missing EvidenceIds contract.")
                if evidence["state"] not in {"complete", "incomplete", "unavailable", "invalid"}:
                    raise ValueError("Invalid collection evidence state.")
                values = evidence["ids"]
                if not isinstance(values, list) or any(not identifier(v) or identifier(v) != v for v in values):
                    raise ValueError("Invalid collection evidence IDs.")
                if values != sorted(set(values)) or (evidence["state"] == "unavailable" and values):
                    raise ValueError("Invalid normalized collection evidence.")
            if name == "resources":
                for field, target in (
                    ("modelIds", "models"), ("instanceIds", "instances"),
                    ("matchingReservationIds", "capacityReservations"), ("unmatchedInstanceIds", "instances"),
                ):
                    if any(value not in details[target] for value in record[field]["ids"]):
                        raise ValueError("Unresolved shared resource evidence reference.")
                if not set(record["unmatchedInstanceIds"]["ids"]) <= set(record["instanceIds"]["ids"]):
                    raise ValueError("Unmatched instances are not current instances.")
                contributions = record.get("contributions")
                if not isinstance(contributions, dict) or set(contributions) != set(record["matchingReservationIds"]["ids"]):
                    raise ValueError("Contribution references differ from matching reservations.")
                for contribution in contributions.values():
                    if set(contribution) != {"currentInstanceCount", "otherAssociatedInstanceCount", "backedInstanceCount"}:
                        raise ValueError("Invalid contribution fields.")
                    if any(value is not None and quantity(value) is None for value in contribution.values()):
                        raise ValueError("Invalid contribution counts.")
                    n, p = contribution["currentInstanceCount"], contribution["backedInstanceCount"]
                    if p is not None and n is not None and p > n:
                        raise ValueError("Contribution backing exceeds demand.")
            if name in {"models", "instances"}:
                for field in ("ownerResourceId", "capacityReservationGroupId"):
                    if field not in record:
                        raise ValueError("Missing nullable source reference.")
                owner = record["ownerResourceId"]
                if owner is not None and owner not in details["resources"]:
                    raise ValueError("Unresolved canonical owner reference.")
                if record["capacityReservationGroupId"] is not None and record["capacityReservationGroupId"] not in details["capacityReservationGroups"]:
                    raise ValueError("Unresolved CRG source reference.")
                if record.get("configuredAssociation", {}).get("status") not in {"configured", "not_configured", "unknown"}:
                    raise ValueError("Invalid source configured association.")
            if name == "instances":
                if "modelId" not in record or (record["modelId"] is not None and record["modelId"] not in details["models"]):
                    raise ValueError("Unresolved or missing nullable instance model reference.")
            if name == "capacityReservationGroups":
                if any(value not in details["capacityReservations"] for value in record["reservationIds"]["ids"]):
                    raise ValueError("Unresolved reservation child reference.")
            if name == "capacityReservations":
                if record.get("capacityReservationGroupId") not in details["capacityReservationGroups"]:
                    raise ValueError("Unresolved reservation group reference.")
                if record.get("currentCapacityState") not in {"available", "unavailable", "invalid"}:
                    raise ValueError("Invalid capacity evidence state.")
                for field in ("currentCapacity", "assessedCapacity", "configuredCapacity"):
                    if field not in record or (record[field] is not None and quantity(record[field]) is None):
                        raise ValueError("Invalid reservation quantity.")
    for row in rows:
        if row["id"] not in details["resources"]:
            raise ValueError("Missing canonical resource protection details.")
        protection = row.get("protection", {})
        if protection.get("status") not in {"protected", "partially_protected", "not_protected", "unknown", "no_current_instances"}:
            raise ValueError("Invalid protection status.")
        if row.get("configuredAssociation", {}).get("status") not in {"configured", "not_configured", "unknown"}:
            raise ValueError("Invalid configured association.")
        if row["configuredAssociation"]["status"] == "unknown" and not row["configuredAssociation"].get("reason"):
            raise ValueError("Unknown configuration requires a reason.")
        if row.get("capacityReservationGroupId") is not None and row["capacityReservationGroupId"] not in details["capacityReservationGroups"]:
            raise ValueError("Unresolved configured resource CRG reference.")
        if not isinstance(protection.get("reason"), str) or not protection["reason"]:
            raise ValueError("Missing protection reason.")
        n, p = protection.get("currentInstanceCount"), protection.get("backedInstanceCount")
        if (n is not None and quantity(n) is None) or (p is not None and (quantity(p) is None or n is None or p > n)):
            raise ValueError("Invalid protection counts.")
        status = protection["status"]
        if status == "unknown":
            if p is not None:
                raise ValueError("Unknown backing count must be null.")
        elif n is None or p is None:
            raise ValueError("Established protection requires numeric counts.")
        elif (status == "no_current_instances" and (n != 0 or p != 0)) or (
            status != "no_current_instances" and n == 0
        ):
            raise ValueError("Invalid zero-instance classification.")
        elif (status == "protected" and p != n) or (
            status == "partially_protected" and not 0 < p < n
        ) or (status == "not_protected" and p != 0):
            raise ValueError("Protection classification contradicts counts.")
        if row.get("resourceType") == VM and (n != 1 or status in {"partially_protected", "no_current_instances"}):
            raise ValueError("Invalid single VM assessment.")
