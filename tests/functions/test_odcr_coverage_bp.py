import json
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from core.app_scope import ConfiguredAppScope, MODE_ALL, ResolvedAppScope
from functions.odcr_coverage_bp import vm_list, subscription_inventory
from tests.services.test_odcr_coverage import (
    VM, VMSS, POOL, V, M, G, R, vm, model, children, inventory, reservation,
)
from tests.services.test_odcr_resource_inventory import pool


class Dimensions:
    def filter_subscriptions(self, allowed, requested=None, context_filters=None):
        return tuple(v for v in allowed if requested is None or v in requested)

    def filter_locations(self, allowed, requested=None):
        if requested is None:
            return allowed
        requested = tuple(v.lower() for v in requested if v)
        return tuple(v for v in requested if not allowed or v in allowed)

    def enrich_rows(self, rows):
        for row in rows:
            row["businessContext"] = {"environment": "test"}
            row["locationDisplayName"] = "East US"
        return rows

    def metadata(self):
        return {"businessContext": {"fields": {"environment": "Environment"}}}


@pytest.fixture
def endpoint():
    scope = ResolvedAppScope(ConfiguredAppScope(MODE_ALL, (), ()), ("sub",))
    with (
        patch("functions.odcr_coverage_bp.authorization.require_user"),
        patch("functions.odcr_coverage_bp.identity.for_user_action",
              return_value=SimpleNamespace(get_token=lambda: "caller", source="test")),
        patch("functions.odcr_coverage_bp.identity.for_backend_operation"),
        patch("functions.odcr_coverage_bp.resolve_app_scope", return_value=scope) as resolve,
        patch("functions.odcr_coverage_bp.request_dimensions.open_current_view", return_value=Dimensions()),
        patch("services.compute_skus.pipeline.enrich_vm_rows", side_effect=lambda rows: rows),
        patch("services.zone_mapping.pipeline.get_mappings", return_value={}),
        patch("services.odcr_coverage_decisions.get_for_subscriptions", return_value={}),
        patch("services.odcr_resource_inventory.run_graph_query", return_value=[]) as graph,
    ):
        yield graph, resolve


def request(query="", body=None):
    return SimpleNamespace(
        url="http://localhost/api/odcr/coverage" + query,
        method="POST" if body is not None else "GET", get_json=lambda: body,
    )


def validate_with_frontend(payload):
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node is unavailable for the coordinated producer/consumer contract test.")
    script = r"""
const fs = require('fs'), path = require('path'), vm = require('vm');
vm.runInThisContext(fs.readFileSync(path.join('web', 'js', 'features', 'coverage-report-model.js'), 'utf8'));
validateCoverageProtection(JSON.parse(fs.readFileSync(0, 'utf8')));
"""
    result = subprocess.run(
        [node, "-e", script], input=json.dumps(payload), text=True, capture_output=True,
        cwd=Path(__file__).parents[2], timeout=20, check=False,
    )
    assert result.returncode == 0, result.stderr


def test_schema5_end_to_end_same_assessment_for_vm_vmss_and_pool(endpoint):
    graph, _ = endpoint
    backing = model(M + "-pool", count=1, poolName="system")
    standalone = model(count=2)
    observed = children(2) + children(1, M + "-pool")
    membership = [V, *[child["id"] for child in observed]]

    def query(kql, token, *, subscription_ids):
        assert token == "caller"
        if "'microsoft.compute/virtualmachines'" in kql:
            return [vm()]
        if kql.startswith("ComputeResources"):
            assert "where location" not in kql
            return observed
        if "'microsoft.compute/virtualmachinescalesets'" in kql:
            return [backing, standalone]
        if "'microsoft.containerservice/managedclusters'" in kql:
            return [pool()]
        assert subscription_ids is None
        return inventory(reservation(4, membership))
    graph.side_effect = query
    response = vm_list(request())
    assert response.status_code == 200, response.get_body()
    body = json.loads(response.get_body())
    assert body["metadata"]["schemaVersion"] == 5
    assert body["count"] == 3
    assert {row["resourceType"] for row in body["value"]} == {VM, VMSS, POOL}
    for row in body["value"]:
        # All other associated demand competes with each resource independently.
        assert row["protection"]["status"] == "protected"
        assert len(row["odcrRequirements"]) == 9
        assert row["businessContext"] == {"environment": "test"}
        assert row["locationDisplayName"] == "East US"
        assert row["id"] in body["protectionDetails"]["resources"]
        assert not {"powerState", "reservationStatus", "reservationAllocatedCount"} & row.keys()
        assert "desiredInstanceCount" not in row["typeDetails"]
    assert len(body["protectionDetails"]["capacityReservations"]) == 1
    assert graph.call_count == 5
    validate_with_frontend(body)


@pytest.mark.parametrize("scenario", [
    "missing_group", "missing_reservation", "missing_child", "zero_unavailable_membership",
    "malformed_capacity", "unknown_configuration",
])
def test_backend_producer_matches_frontend_validator_for_evidence_boundaries(endpoint, scenario):
    graph, _ = endpoint
    vms, models, observed, reservations = [vm()], [], [], inventory(reservation(1))
    if scenario == "missing_group":
        reservations = []
    elif scenario == "missing_reservation":
        reservations = [{"id": G, "properties": {"capacityReservations": [{"id": R}]}}]
    elif scenario == "missing_child":
        vms, models = [], [model(count=1)]
        reservations = inventory(reservation(1, [M + "/virtualmachines/missing"]))
    elif scenario == "zero_unavailable_membership":
        reservations = inventory(reservation(None))
        del reservations[1]["properties"]["virtualMachinesAssociated"]
    elif scenario == "malformed_capacity":
        reservations = inventory(reservation(True))
    elif scenario == "unknown_configuration":
        vms = [vm(configuration=None)]

    def query(kql, *_args, **_kwargs):
        if "'microsoft.compute/virtualmachines'" in kql:
            return vms
        if kql.startswith("ComputeResources"):
            return observed
        if "'microsoft.compute/virtualmachinescalesets'" in kql:
            return models
        if "'microsoft.containerservice/managedclusters'" in kql:
            return []
        return reservations
    graph.side_effect = query
    response = vm_list(request())
    assert response.status_code == 200, response.get_body()
    validate_with_frontend(json.loads(response.get_body()))


def test_local_status_parameters_are_retired_not_translated(endpoint):
    graph, _ = endpoint
    response = vm_list(request("?reservationStatus=anything&protectionStatus=protected"))
    assert response.status_code == 200
    assert graph.call_count == 5
    assert all("reservationStatus" not in call.args[0] and "protectionStatus" not in call.args[0]
               for call in graph.call_args_list)


def test_presentation_filters_never_limit_discovery(endpoint):
    graph, _ = endpoint
    graph.side_effect = lambda q, *_args, **_kwargs: [vm()] if "'microsoft.compute/virtualmachines'" in q else []
    response = vm_list(request("?resourceGroup=other&location=westus&vmSize=other&vmssFlexible=false"))
    assert response.status_code == 200
    assert json.loads(response.get_body())["count"] == 0
    for call in graph.call_args_list:
        assert "resourceGroup in~" not in call.args[0]
        assert "location in~" not in call.args[0]
        assert "vmSize in~" not in call.args[0]


@pytest.mark.parametrize("body", [{"subscriptionIds": []}, {"locations": []}, {"subscriptionIds": ["outside"]}])
def test_empty_scope_returns_required_empty_shared_maps_without_queries(endpoint, body):
    graph, _ = endpoint
    response = vm_list(request(body=body))
    assert response.status_code == 200
    payload = json.loads(response.get_body())
    assert payload["count"] == 0
    assert len(payload["protectionDetails"]) == 5
    assert not any(payload["protectionDetails"].values())
    graph.assert_not_called()


@pytest.mark.parametrize("query,body", [
    ("?deploymentType=Zonal+1", None), ("?vmssFlexible=maybe", None),
    ("", {"subscriptionIds": "sub"}), ("", {"locations": [1]}),
])
def test_invalid_request_filters_fail_before_inventory(endpoint, query, body):
    graph, _ = endpoint
    response = vm_list(request(query, body))
    assert response.status_code == 400
    assert json.loads(response.get_body())["error"] == "invalid_filter"
    graph.assert_not_called()


def test_query_failure_is_report_error_not_unknown_or_empty_success(endpoint):
    graph, _ = endpoint
    graph.side_effect = RuntimeError("incomplete pagination")
    response = vm_list(request())
    assert response.status_code == 502
    assert json.loads(response.get_body())["error"] == "query_failed"


def test_scope_failure_is_explicit(endpoint):
    _, resolve = endpoint
    resolve.side_effect = RuntimeError("scope unavailable")
    response = vm_list(request())
    assert response.status_code == 502
    assert json.loads(response.get_body())["error"] == "scope_resolution_failed"


def test_subscription_inventory_still_intersects_user_visibility_and_scope(endpoint):
    with patch("functions.odcr_coverage_bp.get_subscription_inventory", return_value=[
        {"id": "sub", "name": "Allowed"}, {"id": "outside", "name": "Outside"},
    ]):
        response = subscription_inventory(SimpleNamespace())
    assert response.status_code == 200
    assert [row["id"] for row in json.loads(response.get_body())["value"]] == ["sub"]
