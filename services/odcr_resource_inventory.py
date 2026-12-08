"""ARG-only aggregate coverage inventory and canonical AKS ownership."""
from __future__ import annotations

import concurrent.futures
import logging
import time

from clients.resource_graph import run_graph_query
from services.odcr_coverage import build_capacity_reservation_graph_query

VM = "microsoft.compute/virtualmachines"
VMSS = "microsoft.compute/virtualmachinescalesets"
POOL = "microsoft.containerservice/managedclusters/agentpools"
_SUBSCRIPTION_NAMES = """
| join kind=leftouter (
    resourcecontainers
    | where type =~ 'microsoft.resources/subscriptions'
    | project subscriptionId, subscriptionName = name
) on subscriptionId
| project-away subscriptionId1
| order by id asc, name asc"""


def normalized_id(value) -> str | None:
    return str(value or "").strip().rstrip("/").lower() or None


def build_uniform_vmss_query() -> str:
    return """resources
| where type =~ 'microsoft.compute/virtualmachinescalesets'
| where properties.orchestrationMode =~ 'Uniform'
| project id = tolower(id), resourceType = tolower(type), name, subscriptionId,
    resourceGroup, location, logicalZones = zones, vmSize = tostring(sku.name),
    _skuSourceUsable = gettype(sku) == 'dictionary' and gettype(sku.name) == 'string',
    desiredInstanceCount = toint(sku.capacity),
    poolName = tostring(tags['aks-managed-poolName']),
    _tagEvidenceUsable = gettype(tags) == 'dictionary' or isnull(tags),
    hasLegacyVMNVATag = coalesce(array_index_of(parse_json(tolower(tostring(bag_keys(tags)))), 'legacyvmnva'), -1) >= 0,
    capacityReservationGroupId = tostring(properties.virtualMachineProfile.capacityReservation.capacityReservationGroup.id),
    modelConfiguration = properties""" + _SUBSCRIPTION_NAMES


def build_aks_pool_query() -> str:
    return """resources
| where type =~ 'microsoft.containerservice/managedclusters'
| mv-expand pool = properties.agentPoolProfiles
| where tostring(pool['type']) =~ 'VirtualMachineScaleSets'
| where isnotempty(tostring(pool['name']))
| project id, clusterName = name, subscriptionId, resourceGroup, location,
    nodeResourceGroup = tostring(properties.nodeResourceGroup),
    name = tostring(pool['name']), logicalZones = pool['availabilityZones'],
    vmSize = tostring(pool['vmSize']), desiredInstanceCount = toint(pool['count']),
    _skuSourceUsable = gettype(pool) == 'dictionary' and gettype(pool['vmSize']) == 'string',
    capacityReservationGroupId = tostring(pool['capacityReservationGroupID']),
    poolConfiguration = pool""" + _SUBSCRIPTION_NAMES


def load_coverage_inventory(
    vm_query: str, token: str, subscription_ids: tuple[str, ...],
) -> tuple[list[dict], list[dict], list[dict], dict[str, float]]:
    started_at = time.perf_counter()

    def query(graph_query: str, subscriptions: tuple[str, ...] | None = None):
        query_started_at = time.perf_counter()
        rows = run_graph_query(graph_query, token, subscription_ids=subscriptions)
        # ARG objectArray encodes projected booleans as 0/1, unlike nested native booleans.
        for row in rows:
            for field in (
                "_prerequisiteSourceUsable", "_tagEvidenceUsable",
                "_skuSourceUsable", "hasLegacyVMNVATag",
            ):
                value = row.get(field)
                if type(value) is int and value in (0, 1):
                    row[field] = bool(value)
        return rows, time.perf_counter() - query_started_at

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        vm_future = executor.submit(query, vm_query, subscription_ids)
        reservation_future = executor.submit(query, build_capacity_reservation_graph_query())
        vmss_future = executor.submit(query, build_uniform_vmss_query(), subscription_ids)
        pool_future = executor.submit(query, build_aks_pool_query(), subscription_ids)
        vm_rows, vm_time = vm_future.result()
        reservation_rows, reservation_time = reservation_future.result()
        vmss_rows, vmss_time = vmss_future.result()
        pool_rows, pool_time = pool_future.result()

    vm_rows = list({
        str(row["id"]).lower(): {**row, "resourceType": VM} for row in vm_rows
    }.values())
    aggregate_rows = reconcile_aggregate_resources(vmss_rows, pool_rows)
    return vm_rows, reservation_rows, aggregate_rows, {
        "vm_resource_graph": vm_time,
        "capacity_reservation_resource_graph": reservation_time,
        "vmss_resource_graph": vmss_time,
        "pool_resource_graph": pool_time,
        "resource_graph": time.perf_counter() - started_at,
    }


def _ownership_key(row: dict, *, pool: bool) -> tuple[str, str, str] | None:
    parts = (
        row.get("subscriptionId"),
        row.get("nodeResourceGroup" if pool else "resourceGroup"),
        row.get("name" if pool else "poolName"),
    )
    normalized = tuple(str(value or "").strip().lower() for value in parts)
    return normalized if all(normalized) else None


def reconcile_aggregate_resources(vmss_rows: list[dict], pool_rows: list[dict]) -> list[dict]:
    """Keep every visible pool once; suppress every correlated backing model."""
    pools: dict[str, dict] = {}
    owners: dict[tuple[str, str, str], list[dict]] = {}
    for source in pool_rows:
        cluster_id = normalized_id(source.get("id"))
        name = source.get("name")
        if not cluster_id or not name:
            raise ValueError("AKS inventory is missing a cluster ID or exact pool name.")
        pool_id = f"{cluster_id}/agentpools/{name}".lower()
        if pool_id in pools:
            continue
        row = {
            **source, "id": pool_id, "resourceType": POOL,
            "typeDetails": {
                "clusterId": cluster_id,
                "clusterName": source.get("clusterName"),
                "nodeResourceGroup": source.get("nodeResourceGroup"),
                "desiredInstanceCount": source.get("desiredInstanceCount"),
            },
            "_backingVmss": [],
            "_backingEvidenceReason": None,
        }
        pools[pool_id] = row
        key = _ownership_key(row, pool=True)
        if key:
            owners.setdefault(key, []).append(row)
        else:
            missing = [
                label for field, label in (
                    ("subscriptionId", "subscription ID"),
                    ("nodeResourceGroup", "node resource group"),
                    ("name", "pool name"),
                ) if not str(row.get(field) or "").strip()
            ]
            row["_backingEvidenceReason"] = (
                f"The pool's {', '.join(missing)} is missing from inventory; "
                "backing VMSS ownership cannot be resolved."
            )

    standalone: dict[str, dict] = {}
    models = {normalized_id(row.get("id")): row for row in vmss_rows}
    for resource_id, source in models.items():
        if not resource_id:
            raise ValueError("Uniform VMSS inventory is missing an ID.")
        matched = owners.get(_ownership_key(source, pool=False), [])
        if matched:
            if len(matched) == 1:
                matched[0]["_backingVmss"].append(source)
            else:
                for pool in matched:
                    pool["_backingEvidenceReason"] = (
                        "Backing VMSS ownership is ambiguous between AKS pools; "
                        "the required models cannot be identified reliably."
                    )
                logging.warning("Ambiguous AKS ownership for VMSS %s: %d pools", resource_id, len(matched))
            continue
        if source.get("poolName"):
            logging.warning("Unresolved AKS ownership for VMSS %s", resource_id)
        standalone[resource_id] = {
            **source, "id": resource_id, "resourceType": VMSS,
            "typeDetails": {"desiredInstanceCount": source.get("desiredInstanceCount")},
        }

    for pool in pools.values():
        backing = pool["_backingVmss"]
        if len(backing) == 1 and len(owners.get(_ownership_key(pool, pool=True), [])) == 1:
            pool["typeDetails"]["backingVmssName"] = backing[0]["name"]
            pool["typeDetails"]["backingVmssCapacityReservationGroupId"] = normalized_id(
                backing[0].get("capacityReservationGroupId")
            )
        elif len(backing) != 1:
            logging.warning("AKS pool %s has %d observed backing models", pool["id"], len(backing))
        if not backing and not pool["_backingEvidenceReason"]:
            pool["_backingEvidenceReason"] = (
                "No backing Uniform VMSS could be matched to this AKS pool in the returned inventory."
            )

    return sorted([*standalone.values(), *pools.values()], key=lambda row: row["id"])


def prepare_aggregate_rows(rows: list[dict], reservation_rows: list[dict], mappings: dict) -> list[dict]:
    names = {
        normalized_id(row.get("capacityReservationGroupId")): row["capacityReservationGroupName"]
        for row in reservation_rows if row.get("capacityReservationGroupName")
    }
    for row in rows:
        group_id = normalized_id(row.get("capacityReservationGroupId"))
        row["capacityReservationGroupId"] = group_id
        row["capacityReservationGroupName"] = names.get(group_id)
        details = row["typeDetails"]
        if "backingVmssCapacityReservationGroupId" in details:
            details["backingVmssCapacityReservationGroupName"] = names.get(
                details["backingVmssCapacityReservationGroupId"]
            )
        zones = sorted({str(zone) for zone in row.get("logicalZones") or []}, key=lambda zone: (
            0, int(zone)
        ) if zone.isdigit() else (1, zone))
        mapping = mappings.get((
            str(row.get("subscriptionId") or "").lower(),
            str(row.get("location") or "").lower(),
        ), {})
        row["logicalZones"] = zones
        row["_zonePairs"] = [(zone, mapping.get(zone)) for zone in zones]
        physical = [mapping.get(zone) for zone in zones]
        row["physicalZones"] = physical if all(physical) else None
        for field in (
            "powerState", "matchingCapacityReservationId", "matchingCapacityReservationName",
            "reservationStatus", "reservationCapacity", "reservationAssociatedCount",
            "reservationAllocatedCount", "isCapacityReservationAllocated",
        ):
            row[field] = None
        row.setdefault("odcrSupportabilityStatus", None)
        row.setdefault("odcrRequirements", None)
    return rows


def filter_aggregate_rows(rows: list[dict], *, resource_groups=None, locations=None,
                          deployment_types=None, vm_sizes=None, vmss_flexible=None,
                          reservation_statuses=None) -> list[dict]:
    if vmss_flexible or reservation_statuses:
        return []
    def matches(row):
        for field, selected in (
            ("resourceGroup", resource_groups), ("location", locations), ("vmSize", vm_sizes),
        ):
            if selected and str(row.get(field) or "").lower() not in {
                value.lower() for value in selected
            }:
                return False
        deployment = [f"Zone {zone}" for zone in row.get("logicalZones") or []] or ["Regional"]
        return not deployment_types or bool(set(deployment) & set(deployment_types))
    return [row for row in rows if matches(row)]
