"""Validation and wire contracts for shared manual ODCR coverage decisions."""
from __future__ import annotations

import concurrent.futures
import re
from dataclasses import dataclass
from datetime import datetime

from clients.resource_graph import run_graph_query
from clients.resource_graph_kql import in_filter
from services.odcr_resource_inventory import (
    build_aks_pool_query, build_uniform_vmss_query, filter_aggregate_rows,
    reconcile_aggregate_resources,
)

DECISION_REQUIRED = "required"
DECISION_NOT_REQUIRED = "not_required"
VALID_DECISIONS = (DECISION_REQUIRED, DECISION_NOT_REQUIRED)
VALID_PRIORITIES = ("low", "medium", "high")
MAX_NOTE_LENGTH = 500
MAX_RESOURCE_IDS = 500
_VISIBILITY_QUERY_CHUNK = 100

_RESOURCE_ID_RE = re.compile(
    r"^/subscriptions/([^/]+)/resourcegroups/([^/]+)/providers/"
    r"(?:microsoft\.compute/(?:virtualmachines|virtualmachinescalesets)/[^/]+"
    r"|microsoft\.containerservice/managedclusters/[^/]+/agentpools/[^/]+)$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class CoverageDecisionChange:
    resource_ids: tuple[str, ...]
    decision: str | None
    priority: str | None
    note: str | None


def normalize_vm_resource_id(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("Each resourceIds item must be a coverage resource ID string.")
    normalized = value.strip().rstrip("/").lower()
    if not _RESOURCE_ID_RE.fullmatch(normalized):
        raise ValueError(f"Invalid coverage resource ID: {value!r}.")
    return normalized


def subscription_id_from_resource_id(resource_id: str) -> str:
    match = _RESOURCE_ID_RE.fullmatch(resource_id)
    if not match:
        raise ValueError(f"Invalid coverage resource ID: {resource_id!r}.")
    return match.group(1).lower()


def parse_decision_change(payload: object) -> CoverageDecisionChange:
    if not isinstance(payload, dict):
        raise ValueError("Request body must be a JSON object.")
    raw_ids = payload.get("resourceIds")
    if not isinstance(raw_ids, list) or not raw_ids:
        raise ValueError("resourceIds must be a non-empty array.")
    if len(raw_ids) > MAX_RESOURCE_IDS:
        raise ValueError(f"resourceIds cannot contain more than {MAX_RESOURCE_IDS} items.")

    resource_ids = tuple(dict.fromkeys(normalize_vm_resource_id(value) for value in raw_ids))
    decision = payload.get("decision")
    if decision is not None:
        if not isinstance(decision, str) or decision.lower() not in VALID_DECISIONS:
            raise ValueError(f"decision must be one of {VALID_DECISIONS} or null.")
        decision = decision.lower()

    priority = payload.get("priority")
    if priority is not None:
        if not isinstance(priority, str) or priority.lower() not in VALID_PRIORITIES:
            raise ValueError(f"priority must be one of {VALID_PRIORITIES}.")
        priority = priority.lower()
    if decision == DECISION_REQUIRED and priority is None:
        raise ValueError("priority is required when ODCR coverage is required.")
    if decision != DECISION_REQUIRED and priority is not None:
        raise ValueError("priority is only valid when ODCR coverage is required.")

    note = payload.get("note")
    if note is not None and not isinstance(note, str):
        raise ValueError("note must be a string or null.")
    note = note.strip() if note else None
    if note and len(note) > MAX_NOTE_LENGTH:
        raise ValueError(f"note cannot exceed {MAX_NOTE_LENGTH} characters.")
    if decision is None and note is not None:
        raise ValueError("note must be null when clearing an ODCR coverage decision.")
    return CoverageDecisionChange(resource_ids, decision, priority, note)


def coverage_decision_json(entity: dict) -> dict:
    decision = entity.get("Decision")
    return {
        "decision": None if decision == "cleared" else decision,
        "priority": entity.get("Priority") or None,
        "note": entity.get("Note") or None,
        "updatedBy": {
            "tenantId": entity.get("UpdatedByTenantId"),
            "objectId": entity.get("UpdatedByObjectId"),
            "displayName": entity.get("UpdatedByDisplayName"),
        },
        "updatedAt": _iso(entity.get("UpdatedAt")),
    }


def _iso(value) -> str | None:
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value) if value else None


def get_for_subscriptions(subscription_ids) -> dict[str, dict]:
    from storage.odcr_coverage_store import store

    return {
        resource_id: coverage_decision_json(entity)
        for resource_id, entity in store.get_for_subscriptions(subscription_ids).items()
    }


def upsert_change(change: CoverageDecisionChange, audit) -> list[dict]:
    from storage.odcr_coverage_store import store

    entities = store.upsert_change(change, audit)
    return [
        {"resourceId": entity["ResourceId"], "odcrCoverage": coverage_decision_json(entity)}
        for entity in entities
    ]


def build_visibility_query(resource_ids: tuple[str, ...], *, locations: tuple[str, ...] = ()) -> str:
    values = ", ".join(f"'{value.replace(chr(39), chr(39) * 2)}'" for value in resource_ids)
    location_filter = f"{in_filter('location', locations)} " if locations else ""
    return (
        "resources "
        "| where type =~ 'microsoft.compute/virtualmachines' "
        f"| where id in~ ({values}) "
        f"{location_filter}| project id = tolower(id)"
    )


def visible_resource_ids(
    resource_ids: tuple[str, ...], token: str, *, locations: tuple[str, ...] = (),
) -> set[str]:
    """Resolve caller-visible canonical targets with the listing ownership rules."""
    visible_ids: set[str] = set()
    vm_ids = tuple(resource_id for resource_id in resource_ids
                   if "/microsoft.compute/virtualmachines/" in resource_id)
    for start in range(0, len(vm_ids), _VISIBILITY_QUERY_CHUNK):
        chunk = vm_ids[start:start + _VISIBILITY_QUERY_CHUNK]
        visible_ids.update(
            str(row["id"]).lower()
            for row in run_graph_query(build_visibility_query(chunk, locations=locations), token)
            if row.get("id")
        )
    if len(vm_ids) != len(resource_ids):
        subscriptions = tuple(sorted({subscription_id_from_resource_id(value) for value in resource_ids}))
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            vmss_future = executor.submit(
                run_graph_query, build_uniform_vmss_query(), token, subscription_ids=subscriptions,
            )
            pools_future = executor.submit(
                run_graph_query, build_aks_pool_query(), token, subscription_ids=subscriptions,
            )
            aggregates = reconcile_aggregate_resources(vmss_future.result(), pools_future.result())
        visible_ids.update(row["id"] for row in filter_aggregate_rows(aggregates, locations=locations))
    return visible_ids