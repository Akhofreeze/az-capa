"""Configuration-only ODCR checks over retained native inventory evidence."""
from __future__ import annotations

import re
from collections import Counter

VM = "microsoft.compute/virtualmachines"
VMSS = "microsoft.compute/virtualmachinescalesets"
POOL = "microsoft.containerservice/managedclusters/agentpools"
RESOURCE_TYPES = [VM, VMSS, POOL]
_REFERENCE_ID = re.compile(
    r"/subscriptions/[^/\s]+/resourcegroups/[^/\s]+/providers/[^/\s]+/"
    r"[^/\s]+/[^/\s]+(?:/[^/\s]+/[^/\s]+)*", re.IGNORECASE,
)


def _result(status, reason=None, observed=None, resource_id=None):
    return {
        "status": status, "reason": reason, "observedValue": observed,
        "resourceId": resource_id,
    }


def _combine(results):
    if not results:
        raise ValueError("A prerequisite must have at least one required evidence source.")
    for status in ("Failed", "Unknown"):
        selected = [item for item in results if item["status"] == status]
        if selected:
            return _result(
                status,
                " ".join(dict.fromkeys(item["reason"] for item in selected if item["reason"])),
                "; ".join(dict.fromkeys(
                    item["observedValue"] for item in selected if item["observedValue"]
                )) or None,
                selected[0]["resourceId"],
            )
    return _result(
        "Passed",
        " ".join(dict.fromkeys(item["reason"] for item in results if item["reason"])) or None,
        "; ".join(dict.fromkeys(
            item["observedValue"] for item in results if item["observedValue"]
        )) or None,
    )


def _configuration(row, kind):
    field = "poolConfiguration" if kind == POOL else "modelConfiguration"
    if kind == VM:
        if row.get("_prerequisiteSourceUsable") is not True:
            return None, "VM source properties are missing or malformed."
        config = row.get("_prerequisiteConfiguration")
        keys = row.get("_prerequisiteKeys")
        if not isinstance(config, dict) or not isinstance(keys, list):
            return None, "The inventory projection did not retain the VM prerequisite evidence."
        native_fields = {
            "priority", "host", "hostGroup", "availabilitySet",
            "proximityPlacementGroup", "additionalCapabilities",
        }
        if not (native_fields & set(keys)) <= config.keys():
            return None, "The inventory projection did not retain the VM prerequisite evidence."
        return {key: value for key, value in config.items() if key in keys}, None
    if field not in row:
        return None, f"Required {field} is missing from inventory."
    config = row[field]
    if not isinstance(config, dict):
        state = "null" if config is None else "malformed"
        return None, f"Required {field} is {state}."
    return config, None


def _source_result(row, kind, key, *, backing=False):
    source = "Desired AKS pool" if kind == POOL else (
        "VM" if kind == VM else "Matched backing VMSS" if backing else "Standalone VMSS"
    )
    if key == "vmSkuSupport":
        return _sku_result(row, source)
    config, error = _configuration(row, kind)
    resource_id = row.get("id")
    if error:
        return _result("Unknown", f"{source}: {error}", resource_id=resource_id)

    def result(status, reason=None, observed=None, reference=None):
        return _result(
            status, f"{source}: {reason}" if reason else None,
            f"{source}: {observed}" if observed else None,
            reference or resource_id,
        )

    if key == "regularPriority":
        priority_config = config
        if kind == VMSS:
            priority_config = config.get("virtualMachineProfile")
            if not isinstance(priority_config, dict):
                return result("Unknown", "virtualMachineProfile is missing, null or malformed.")
        name = "scaleSetPriority" if kind == POOL else "priority"
        if name not in priority_config:
            return result("Passed", "Priority omitted; using the documented Regular default.", "Regular (default)")
        value = priority_config[name]
        if isinstance(value, str):
            priority = value.strip().lower()
            if priority == "regular":
                return result("Passed", observed="Regular")
            if priority in {"spot", "low", "spotplus"}:
                return result("Failed", "Non-Regular priority is not supported by ODCR.", value)
        return result("Unknown", "Priority is null, malformed or unrecognized.")

    if key in {"dedicatedHost", "availabilitySet", "proximityPlacementGroup"}:
        names = {
            "dedicatedHost": ["host", "hostGroup"] if kind == VM else (
                ["hostGroupID"] if kind == POOL else ["hostGroup"]
            ),
            "availabilitySet": ["availabilitySet"],
            "proximityPlacementGroup": [
                "proximityPlacementGroupID" if kind == POOL else "proximityPlacementGroup"
            ],
        }[key]
        results = []
        for name in names:
            if name not in config or config[name] is None:
                results.append(result("Passed", observed=f"No configured {name}"))
                continue
            value = config[name]
            reference = value if kind == POOL else (
                value.get("id") if isinstance(value, dict) else None
            )
            if isinstance(reference, str) and _REFERENCE_ID.fullmatch(reference):
                results.append(result("Failed", f"A {name} reference is configured.", reference, reference))
            else:
                results.append(result("Unknown", f"{name} reference is malformed or has a missing/null/blank ID."))
        return _combine(results)

    if key in {"ultraDisk", "hibernation"}:
        label = "Ultra" if key == "ultraDisk" else "Hibernation"
        name = "enableUltraSSD" if kind == POOL else (
            "ultraSSDEnabled" if key == "ultraDisk" else "hibernationEnabled"
        )
        parent = config
        if kind != POOL:
            if "additionalCapabilities" not in config:
                return result(
                    "Passed", f"Optional {label} capability parent omitted; treated as disabled under the reporting policy.",
                    "Disabled (assumed)",
                )
            parent = config["additionalCapabilities"]
            if not isinstance(parent, dict):
                state = "null" if parent is None else "malformed"
                return result("Unknown", f"{state} additionalCapabilities object; {label} capability cannot be evaluated.")
        if name not in parent:
            return result(
                "Passed", f"Optional {label} capability property omitted; treated as disabled under the reporting policy.",
                "Disabled (assumed)",
            )
        value = parent[name]
        if value is True:
            reason = (
                "Hibernation capability is enabled. Azure does not support associating this VM with a capacity reservation group."
                if key == "hibernation" else "Ultra capability is enabled and is not supported by ODCR."
            )
            if key == "hibernation":
                return _result("Failed", reason, "Enabled", resource_id)
            return result("Failed", reason, "Enabled")
        if value is False:
            return result("Passed", observed="Disabled")
        state = "null" if value is None else f"invalid {type(value).__name__}"
        return result("Unknown", f"{state} {label} capability value; expected true or false.")

    if key == "vmssPlacementModel":
        single = config.get("singlePlacementGroup")
        count = config.get("platformFaultDomainCount")
        valid_count = type(count) is int and count > 0
        observed = f"singlePlacementGroup={single}; platformFaultDomainCount={count}"
        if single is True or (valid_count and count > 3):
            return result("Failed", "The model uses an incompatible placement setting.", observed)
        if single is False and valid_count and count == 1:
            return result("Passed", observed=f"Max Spreading; {observed}")
        if single is False and valid_count and count in {2, 3}:
            return result("Unknown", "Series-specific placement compatibility has not been verified.", observed)
        return result("Unknown", "Required placement settings are missing, null or malformed.", observed)

    raise ValueError(f"Unexpected prerequisite key: {key}")


def _tag_result(row):
    if row.get("_tagEvidenceUsable") is not True or type(row.get("hasLegacyVMNVATag")) is not bool:
        return _result("Unknown", "VM/VMSS resource-tag evidence is missing or malformed.", resource_id=row.get("id"))
    if row["hasLegacyVMNVATag"]:
        return _result(
            "Failed", "The LegacyVMNVA resource tag excludes this deployment from the ODCR capacity SLA.",
            "LegacyVMNVA key present", row.get("id"),
        )
    return _result("Passed", observed="LegacyVMNVA resource-tag key absent")


def _sku_result(row, source):
    size, region = row.get("vmSize"), row.get("location")
    observed = f"{source}: {size or 'Unknown size'} in {region or 'unknown region'}"
    if row.get("_skuSourceUsable") is not True:
        return _result(
            "Unknown", "Required native SKU configuration is missing, malformed or was not retained by the inventory projection.",
            observed, row.get("id"),
        )
    if not isinstance(size, str) or not size.strip() or not isinstance(region, str) or not region.strip():
        return _result("Unknown", "Required SKU size or region is missing or malformed.", observed, row.get("id"))
    record = row.get("_skuRecord")
    if not isinstance(record, dict):
        return _result("Unknown", row.get("_skuLookupReason") or "No regional SKU catalogue record was found.", observed, row.get("id"))
    if "supportedCapacityReservationTypes" not in record:
        return _result(
            "Unknown", "Reservation-type information is missing from the SKU catalogue for this size and region. "
            "Ask an administrator to refresh the SKU catalogue.", observed, row.get("id"),
        )
    value = record["supportedCapacityReservationTypes"]
    if value is None:
        return _result(
            "Failed", "No reservation-type value is reported; treated as unsupported under the reporting policy.",
            observed, row.get("id"),
        )
    if isinstance(value, str):
        tokens = [token.strip().lower() for token in value.split(",")]
        if all(token and re.fullmatch(r"[a-z][a-z0-9]*", token) for token in tokens):
            if "targeted" in tokens:
                return _result("Passed", observed=f"{observed}: {value}")
            if set(tokens) <= {"open", "deferredspot"}:
                return _result("Failed", "The advertised reservation types exclude Targeted.", observed, row.get("id"))
    return _result("Unknown", "Reservation-type evidence is empty, malformed or unrecognized.", observed, row.get("id"))


def prerequisite_evidence(row):
    return {field: row[field] for field in (
        "id", "vmSize", "location", "modelConfiguration", "poolConfiguration",
        "_prerequisiteSourceUsable", "_prerequisiteConfiguration", "_prerequisiteKeys",
        "_tagEvidenceUsable", "hasLegacyVMNVATag", "_skuSourceUsable",
        "_skuRecord", "_skuLookupReason",
    ) if field in row}


def prerequisite_sources(row):
    return [row, *row.get("_duplicatePrerequisiteSources", [])]


def required_sku_rows(rows):
    """Flatten required sources so the existing catalogue lookup deduplicates all pairs."""
    sources = []
    for row in rows:
        required = [row, *(row.get("_backingVmss") or [])] if row.get("resourceType") == POOL else [row]
        for source in required:
            sources.extend(prerequisite_sources(source))
    return sources


def _prerequisite_result(row, kind, key, *, backing=False):
    return _combine([
        _tag_result(source) if key == "legacyVMNVA"
        else _source_result(source, kind, key, backing=backing)
        for source in prerequisite_sources(row)
    ])


def evaluate(row, definitions):
    kind = row.get("resourceType")
    if kind not in RESOURCE_TYPES:
        raise ValueError(f"Unsupported prerequisite resource type: {kind}")
    model_rows = (row.get("_backingVmss") or []) if kind == POOL else [row]
    unresolved = row.get("_backingEvidenceReason") if kind == POOL else None
    if kind == POOL and not model_rows and not unresolved:
        unresolved = "No backing Uniform VMSS could be matched to this AKS pool in the returned inventory."
    requirements = []
    for key, definition in definitions.items():
        if kind not in definition["applicableResourceTypes"]:
            value = _result("Not applicable", "This check does not apply to this resource type.")
        else:
            if key == "legacyVMNVA":
                results = [_prerequisite_result(model, VMSS if kind == POOL else kind, key) for model in model_rows]
            elif kind == POOL:
                results = [_prerequisite_result(model, VMSS, key, backing=True) for model in model_rows]
            else:
                results = [_prerequisite_result(row, kind, key)]
            if kind == POOL:
                if len(model_rows) > 1:
                    counts = Counter(
                        (item["status"], item["reason"]) for item in results
                    )
                    for item in results:
                        if item["status"] in {"Failed", "Unknown"} and item["reason"]:
                            affected = counts[(item["status"], item["reason"])]
                            item["reason"] = (
                                f"{affected} of {len(model_rows)} observed backing models: "
                                f"{item['reason']}"
                            )
                if key not in {"legacyVMNVA", "vmssPlacementModel"}:
                    results.insert(0, _prerequisite_result(row, POOL, key))
            if unresolved:
                results.append(_result("Unknown", unresolved))
            value = _combine(results)
        requirements.append({"key": key, "label": definition["label"], **value})
    row["odcrRequirements"] = requirements
    failed = [value for value in requirements if value["status"] == "Failed"]
    unknown = [value for value in requirements if value["status"] == "Unknown"]
    row["odcrSupportabilityStatus"] = "Unsupported" if failed else "Unknown" if unknown else "Supported"


def validate_results(row, definitions):
    requirements = row.get("odcrRequirements")
    status = row.get("odcrSupportabilityStatus")
    kind = row.get("resourceType")
    if kind not in RESOURCE_TYPES:
        raise ValueError("Invalid ODCR prerequisite contract: unrecognized resource type.")
    if (
        "odcrRequirements" in row and "odcrSupportabilityStatus" in row
        and requirements is None and status is None
    ):
        return
    if not isinstance(requirements, list) or [
        value.get("key") if isinstance(value, dict) else None for value in requirements
    ] != list(definitions):
        raise ValueError("Invalid ODCR prerequisite contract: expected all nine unique results in definition order.")
    for value in requirements:
        applicable = kind in definitions[value["key"]]["applicableResourceTypes"]
        if value.get("status") not in {"Passed", "Failed", "Unknown", "Not applicable"} or (
            (value["status"] != "Not applicable") != applicable
        ):
            raise ValueError("Invalid ODCR prerequisite contract: status/applicability mismatch.")
    expected = "Unsupported" if any(value["status"] == "Failed" for value in requirements) else (
        "Unknown" if any(value["status"] == "Unknown" for value in requirements) else "Supported"
    )
    if status != expected:
        raise ValueError("Invalid ODCR prerequisite contract: inconsistent overall status.")
