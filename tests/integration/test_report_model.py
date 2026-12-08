from __future__ import annotations

import json
import shutil
import subprocess
import unittest

from functions.web_bp import WEB_DIR


@unittest.skipUnless(shutil.which("node"), "Node.js is required for frontend model tests")
class ReportModelTests(unittest.TestCase):
    def run_model_scenario(self, scenario: str, scripts: list[str] | None = None) -> dict:
        script_paths = scripts or ["js/shared/report-model.js"]
        if "js/features/vm-coverage.js" in script_paths and "js/shared/resources.js" not in script_paths:
            script_paths = ["js/shared/resources.js", *script_paths]
        if "js/shared/http.js" in script_paths:
            script_paths = ["js/shared/transport.js", *script_paths]
        script_loaders = "\n".join(
            f'vm.runInThisContext(fs.readFileSync({json.dumps(str(WEB_DIR / path))}, "utf8"));'
            for path in script_paths
        )
        script = f"""
const fs = require("fs");
const vm = require("vm");
{script_loaders}
const testMetadata = require(require("path").join(process.cwd(), "demo", "generate-fixtures.js"))
  .generateFixtures().coverage.metadata;
function testPrerequisites(status, overrides = {{}}) {{
  const resourceType = "microsoft.compute/virtualmachines";
  const odcrRequirements = testMetadata.odcrRequirements.definitions.map((definition) => ({{
    key: definition.key,
    status: definition.applicableResourceTypes.includes(resourceType) ? "Passed" : "Not applicable",
    ...overrides[definition.key],
  }}));
  if (status !== "Supported" && !Object.keys(overrides).length) {{
    odcrRequirements[0].status = status === "Unsupported" ? "Failed" : "Unknown";
  }}
  return {{ resourceType, odcrSupportabilityStatus: status, odcrRequirements }};
}}
{scenario}
"""
        result = subprocess.run(
            ["node", "-e", script],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        return json.loads(result.stdout)

    def test_explicit_prerequisite_contract_rejects_defects_in_every_consumer(self):
        result = self.run_model_scenario("""
const assert = require("node:assert/strict");
const valid = testPrerequisites("Supported");
const defects = [
  (row) => row.odcrRequirements.pop(),
  (row) => row.odcrRequirements.splice(0),
  (row) => row.odcrRequirements.push({ key: "extra", status: "Passed" }),
  (row) => row.odcrRequirements[1].key = row.odcrRequirements[0].key,
  (row) => row.odcrRequirements[1].key = "unexpected",
  (row) => row.odcrRequirements[0].status = "To be implemented",
  (row) => row.odcrRequirements[0].status = "Not applicable",
  (row) => row.odcrRequirements[6].status = "Passed",
  (row) => row.odcrRequirements.reverse(),
  (row) => row.odcrRequirements = null,
  (row) => row.odcrSupportabilityStatus = null,
  (row) => row.odcrSupportabilityStatus = "Unsupported",
  (row) => delete row.odcrRequirements,
  (row) => row.resourceType = "unexpected",
  (row) => delete row.resourceType,
  (_row, metadata) => delete metadata.odcrRequirements.definitions[0].applicableResourceTypes,
  (_row, metadata) => metadata.odcrRequirements.definitions[2].applicableResourceTypes.push(
    "microsoft.compute/virtualmachinescalesets"),
  (_row, metadata) => metadata.odcrRequirements.definitions[1].applicableResourceTypes[1] =
    "microsoft.compute/virtualmachines",
  (_row, metadata) => metadata.odcrRequirements.defaultStatus = "Passed",
  (_row, metadata) => metadata.odcrRequirements.defaultStatusByResourceType = {},
];
let assertions = 0;
for (const mutate of defects) {
  const row = structuredClone(valid);
  const metadata = structuredClone(testMetadata);
  mutate(row, metadata);
  const feature = createVmCoverageFeature();
  feature.vmMetadata = metadata;
  feature.filteredVms = [row];
  const match = createCoverageReportFacetMatchers({ groupDescriptor: () => ({}), metadata });
  for (const consume of [
    () => coverageReportPrerequisites(row, metadata),
    () => buildCoverageReportViewModel({ referenceRows: [row], metadata, groupBy: "none" }),
    () => match.prerequisiteStatus(row, "Supported"),
    () => match.prerequisiteIssue(row, "regularPriority"),
    () => feature.openOdcrDetails(row),
    () => feature.exportVmsCsv(),
  ]) {
    assert.throws(consume, /ODCR prerequisite contract error/);
    assertions++;
  }
}
const unevaluated = { resourceType: COVERAGE_PREREQUISITE_RESOURCE_TYPES[0],
  odcrRequirements: null, odcrSupportabilityStatus: null };
assert.deepEqual(coverageReportPrerequisites(unevaluated, null), { status: null, requirements: null });
console.log(JSON.stringify({ defects: defects.length, assertions }));
""", scripts=["js/shared/http.js", "js/features/coverage-report-model.js", "js/features/vm-coverage.js"])
        self.assertEqual(20, result["defects"])
        self.assertEqual(120, result["assertions"])

    def test_prerequisite_drawers_hide_not_applicable_and_preserve_assumed_passes(self):
        result = self.run_model_scenario("""
const fixture = require(require("path").join(process.cwd(), "demo", "generate-fixtures.js")).generateFixtures();
const feature = createVmCoverageFeature();
feature.vmMetadata = fixture.coverage.metadata;
const before = JSON.stringify(fixture);
const checks = [];
for (const type of COVERAGE_RESOURCE_TYPES) {
  for (const status of ["Supported", "Unsupported", "Unknown"]) {
    const row = fixture.coverage.value.find((row) =>
      row.resourceType === type.value && row.odcrSupportabilityStatus === status);
    feature.openOdcrDetails(row);
    const groups = feature.odcrRequirementGroups();
    const passed = groups.find((group) => group.key === "passed");
    const assumed = passed.items.find((item) => item.reason && item.status === "Passed");
    checks.push({
      type: type.value, status, clickable: feature.hasOdcrDetails(row),
      open: feature.odcrGroupOpen, labels: groups.map((group) => group.label),
      count: groups.flatMap((group) => group.items).length,
      notApplicable: groups.flatMap((group) => group.items).some((item) => item.status === "Not applicable"),
      green: passed.items.every((item) => feature.odcrRequirementClass(item.status) === "ok"),
      assumedVisible: assumed ? feature.showOdcrRequirementReason(assumed) : false,
    });
    feature.closeOdcrDetails();
  }
}
const nullRow = { resourceType: COVERAGE_PREREQUISITE_RESOURCE_TYPES[0],
  odcrRequirements: null, odcrSupportabilityStatus: null };
console.log(JSON.stringify({ checks, nullClickable: feature.hasOdcrDetails(nullRow),
  unchanged: before === JSON.stringify(fixture) }));
""", scripts=["js/shared/http.js", "js/features/coverage-report-model.js", "js/features/vm-coverage.js"])
        self.assertTrue(result["unchanged"])
        self.assertFalse(result["nullClickable"])
        for check in result["checks"]:
            with self.subTest(resource_type=check["type"], status=check["status"]):
                count = 8 if check["type"].endswith("/virtualmachines") else 7
                self.assertEqual(count, check["count"])
                self.assertTrue(check["clickable"])
                self.assertFalse(check["notApplicable"])
                self.assertTrue(check["green"])
                opened = {"Supported": "passed", "Unsupported": "failed", "Unknown": "unknown"}[check["status"]]
                self.assertTrue(check["open"][opened])
                self.assertEqual(1, sum(check["open"].values()))
                if check["status"] == "Supported":
                    self.assertEqual(f"Passed ({count}/{count})", check["labels"][0])
                    self.assertTrue(check["assumedVisible"])

    def test_prerequisite_contract_failure_uses_load_error_path_without_stale_success(self):
        result = self.run_model_scenario("""
(async () => {
  const feature = createVmCoverageFeature();
  feature.globalScopeRequest = () => ({});
  feature.filteredVms = [testPrerequisites("Supported")];
  feature.paginatedVms = feature.filteredVms;
  feature.coverageReportView = { previous: true };
  feature.vmsLoaded = true;
  const errors = [];
  feature.notify = (message) => errors.push(message);
  global.requestJson = async () => ({ metadata: testMetadata, value: [
    { ...testPrerequisites("Supported"), odcrRequirements: [] },
  ] });
  await feature.loadVms();
  console.log(JSON.stringify({ errors, vms: feature.vms, table: feature.filteredVms,
    page: feature.paginatedVms, report: feature.coverageReportView,
    loaded: feature.vmsLoaded, loading: feature.vmsLoading }));
})().catch((error) => { console.error(error); process.exitCode = 1; });
""", scripts=["js/shared/http.js", "js/features/coverage-report-model.js", "js/features/vm-coverage.js"])
        self.assertIn("Failed to load resources: ODCR prerequisite contract error", result["errors"][0])
        self.assertEqual([], result["vms"])
        self.assertEqual([], result["table"])
        self.assertEqual([], result["page"])
        self.assertIsNone(result["report"])
        self.assertFalse(result["loaded"])
        self.assertFalse(result["loading"])

    def test_coverage_null_domains_remain_independent_and_denominators_are_evaluated(self):
        result = self.run_model_scenario("""
const rows = [
  { id: 1, reservationStatus: "Not associated", ...testPrerequisites("Supported") },
  { id: 2, resourceType: "microsoft.compute/virtualmachinescalesets",
    reservationStatus: null, odcrSupportabilityStatus: null, odcrRequirements: null },
  { id: 3, resourceType: "microsoft.compute/virtualmachines",
    reservationStatus: "Allocated, within capacity", odcrSupportabilityStatus: null, odcrRequirements: null },
  { id: 4, reservationStatus: null, ...testPrerequisites("Unsupported") },
];
const metadata = testMetadata;
const view = buildCoverageReportViewModel({ referenceRows: rows, metadata, groupBy: "none" });
const match = createCoverageReportFacetMatchers({ groupDescriptor: () => ({}), metadata });
console.log(JSON.stringify({
  association: rows.map(coverageReportAssociation),
  requirements: rows.map((row) => coverageReportRequirementStatus(row, "regularPriority", metadata)),
  coverage: view.coverage.total, prerequisites: view.prerequisites.total,
  details: view.coverageDetails.rows, issues: view.prerequisiteIssues.rows,
  notAssociated: rows.filter((row) => match.association(row, "not_associated")).map((row) => row.id),
  supported: rows.filter((row) => match.prerequisiteStatus(row, "Supported")).map((row) => row.id),
  reservationNotEvaluated: rows.filter((row) => match.reservationStatus(row, "not_evaluated")).map((row) => row.id),
  prerequisiteNotEvaluated: rows.filter((row) => match.prerequisiteStatus(row, "not_evaluated")).map((row) => row.id),
}));
""", scripts=["js/features/coverage-report-model.js"])
        self.assertEqual(["not_associated", "not_evaluated", "assigned", "not_evaluated"], result["association"])
        self.assertEqual(["Passed", None, None, "Failed"], result["requirements"])
        self.assertEqual(2, result["coverage"]["evaluatedReferenceCount"])
        self.assertEqual(2, result["coverage"]["notEvaluatedReferenceCount"])
        self.assertEqual(50, result["coverage"]["assignedPercent"])
        self.assertEqual(2, result["prerequisites"]["evaluatedReferenceCount"])
        self.assertFalse(result["prerequisites"]["fullySupported"])
        self.assertEqual(50, result["prerequisites"]["statuses"]["Supported"]["percent"])
        self.assertEqual([1], result["notAssociated"])
        self.assertEqual([1], result["supported"])
        self.assertEqual(1, result["issues"][0]["referenceCount"])
        unavailable = next(row for row in result["details"] if row["key"] == "not_evaluated")
        self.assertEqual(2, unavailable["referenceCount"])
        self.assertEqual("Not evaluated", unavailable["label"])
        self.assertEqual([2, 4], result["reservationNotEvaluated"])
        self.assertEqual([2, 3], result["prerequisiteNotEvaluated"])

    def test_coverage_pie_selection_tracks_report_facets_and_clears(self):
        result = self.run_model_scenario("""
const echarts = require(require("path").join(process.cwd(), "web", "echarts.min.js"));
const ODCR_CHART_PALETTE = ["#3fb950", "#8b949e"];
const rows = [
  { reservationStatus: "Allocated, within capacity", ...testPrerequisites("Supported"),
    odcrCoverage: { decision: "required", priority: "high" } },
  { reservationStatus: "Not associated", ...testPrerequisites("Unsupported"),
    odcrCoverage: { decision: "not_required" } },
  { resourceType: "microsoft.compute/virtualmachinescalesets",
    reservationStatus: null, odcrSupportabilityStatus: null, odcrRequirements: null },
];
const feature = createVmCoverageChartsFeature();
feature.odcrTab = "coverage";
const rendered = {};
feature.coverageChartAdapter = (name) => ({
  render: (_, option) => { rendered[name] = option; }, clear: () => {},
});
let active = null;
feature.coverageFacetSelected = (facet, value) => active?.[0] === facet && active?.[1] === value;
const checks = [];
for (const mode of ["none", "subscription"]) {
  feature.coverageReportGroupBy = mode;
  feature.coverageReportView = buildCoverageReportViewModel({
    referenceRows: rows, groupBy: mode, metadata: testMetadata,
    groupDescriptor: () => ({ key: "s", label: "Subscription", missing: false }),
  });
  for (const [name, facet, key] of [
    ["coverage", "association", "assigned"],
    ["coverage", "association", "not_evaluated"],
    ["unassociation", "association", "not_evaluated"],
    ["prerequisites", "prerequisiteStatus", "Supported"],
    ["prerequisites", "prerequisiteStatus", "not_evaluated"],
    ["marking", "marking", "marked"],
    ["details", "reservationStatus", "not_evaluated"],
  ]) {
    const chartName = mode !== "none" && name !== "details" ? name + "Grouped" : name;
    const chart = echarts.init(null, null, { renderer: "svg", ssr: true, width: 240, height: 240 });
    try {
      active = [facet, key];
      feature.renderCoverageReportCharts();
      const option = rendered[chartName];
      const index = option.series[0].data.findIndex((item) => item.key === key);
      if (index < 0) throw new Error("Missing selectable slice");
      chart.setOption({ ...option, animation: false }, { notMerge: true });
      const selected = chart.getModel().getSeriesByIndex(0).isSelected(index);
      active = null;
      feature.renderCoverageReportCharts();
      chart.setOption({ ...rendered[chartName], animation: false }, { notMerge: true });
      const cleared = !chart.getModel().getSeriesByIndex(0).isSelected(index);
      checks.push({ mode, name, key, selected, cleared });
    } finally {
      chart.dispose();
    }
  }
}
console.log(JSON.stringify(checks));
""", scripts=["js/shared/resources.js", "js/features/coverage-report-model.js",
              "js/features/vm-coverage-charts.js"])
        self.assertEqual(14, len(result))
        for check in result:
            with self.subTest(mode=check["mode"], chart=check["name"], key=check["key"]):
                self.assertTrue(check["selected"])
                self.assertTrue(check["cleared"])

    def test_aks_crg_warning_requires_comparison_evidence_and_compares_ids_not_names(self):
        result = self.run_model_scenario("""
const cases = [
  ["A", "A"], ["a", "A"], [null, null], [null, "B"], ["A", "B"], ["A", null],
];
const warnings = cases.map(([pool, backing]) => coverageCrgWarning({
  capacityReservationGroupId: pool, capacityReservationGroupName: "Pool name",
  typeDetails: { backingVmssCapacityReservationGroupId: backing,
    backingVmssCapacityReservationGroupName: "Backing name", backingVmssName: "aks-system-vmss" },
}));
warnings.push(coverageCrgWarning({ capacityReservationGroupId: "A", typeDetails: {} }));
console.log(JSON.stringify(warnings));
""", scripts=["js/features/vm-coverage.js"])
        self.assertEqual([False, False, False, True, True, True, False], [bool(item) for item in result])
        heading = "Capacity Reservation Group configurations differ between AKS node pool and VMSS."
        self.assertEqual(f"{heading}\nNode pool CRG: None\nVMSS CRG: B (aks-system-vmss)", result[3])
        self.assertEqual(f"{heading}\nNode pool CRG: A\nVMSS CRG: B (aks-system-vmss)", result[4])
        self.assertEqual(f"{heading}\nNode pool CRG: A\nVMSS CRG: None (aks-system-vmss)", result[5])

    def test_mixed_coverage_type_zone_flexible_search_export_and_bulk_edit(self):
        result = self.run_model_scenario("""
(async () => {
const feature = Object.assign(createVmCoverageFeature(), createCoverageEditorFeature());
feature.scheduleCoverageReportCharts = () => {};
feature.notify = () => {};
feature.vmMetadata = { ...testMetadata, businessContext: { fields: {} } };
const base = { subscriptionId: "s", resourceGroup: "rg", location: "region", vmSize: "size",
  logicalZones: ["1", "3"], physicalZones: ["az3", "az1"], odcrCoverage: null };
feature.vms = [
  { ...base, id: "vm", name: "vm", resourceType: COVERAGE_RESOURCE_TYPES[0].value,
    typeDetails: { isVmssFlexible: false }, reservationStatus: "Not associated",
    ...testPrerequisites("Supported"), matchingCapacityReservationId: "/cr/id",
    matchingCapacityReservationName: "VM reservation" },
  { ...base, id: "vmss", name: "scale-set", resourceType: COVERAGE_RESOURCE_TYPES[1].value,
    typeDetails: { desiredInstanceCount: 0 }, reservationStatus: null, odcrRequirements: null,
    odcrSupportabilityStatus: null },
  { ...base, id: "pool", name: "system", resourceType: COVERAGE_RESOURCE_TYPES[2].value,
    typeDetails: { clusterName: "cluster", desiredInstanceCount: 0 }, reservationStatus: null,
    odcrRequirements: null, odcrSupportabilityStatus: null },
];
feature.seedVmFilterOptions(feature.vms);
feature.rebuildVmView();
const all = { ids: feature.filteredVms.map((row) => row.id),
  population: feature.coverageReportView.referenceCount };
const types = feature.vmFilters.find((filter) => filter.key === "resourceType");
types.selected = [COVERAGE_RESOURCE_TYPES[2].value];
feature.rebuildVmView();
const pools = { ids: feature.filteredVms.map((row) => row.id), count: feature.coverageReportView.referenceCount };
feature.clearCoverageReportSelections();
const typesRetained = [...types.selected];
feature.resetLocalVmFilters();
const zones = feature.vmFilters.find((filter) => filter.key === "deploymentType");
zones.selected = ["Zone 3"];
feature.rebuildVmView();
const anyZone = feature.filteredVms.length;
feature.resetLocalVmFilters();
feature.vmFilters.find((filter) => filter.key === "vmssFlexible").selected = [false];
feature.rebuildVmView();
const nonFlexible = feature.filteredVms.map((row) => row.id);
feature.resetLocalVmFilters();
feature.onVmSearchInput("cluster / system");
const searched = feature.filteredVms.map((row) => row.id);
feature.resetLocalVmFilters();
feature.onVmSearchInput("Log Zone 3");
const searchedZone = feature.filteredVms.map((row) => row.id);
feature.resetLocalVmFilters();
feature.onVmSearchInput("Log Zone 1, 3");
const searchedZoneList = feature.filteredVms.map((row) => row.id);
feature.resetLocalVmFilters();
let exported;
global.downloadCsv = (name, columns, rows) => { exported = { name, rows: rows.map((row) =>
  Object.fromEntries(columns.map(([key, value]) => [key, value(row)]))) }; };
feature.exportVmsCsv();
global.requestJson = async (_url, options) => {
  const body = JSON.parse(options.body);
  return { value: body.resourceIds.map((resourceId) => ({ resourceId, odcrCoverage: {
    decision: body.decision, priority: body.priority, updatedBy: { displayName: "Editor" },
    updatedAt: "2026-12-07T10:00:00Z",
  } })) };
};
feature.openCoverageEditorForVms(feature.vms);
feature.selectCoverageDecision("required");
await feature.saveCoverageDecision();
console.log(JSON.stringify({ all, pools, typesRetained, anyZone, nonFlexible, searched, searchedZone, searchedZoneList, exported,
  filterOrder: feature.vmFilters.map((filter) => filter.key),
  decisions: feature.vms.map((row) => row.odcrCoverage),
  flexible: feature.vms.map((row) => feature.vmFlexibleText(row)),
  allocation: feature.reservationAllocationText(feature.vms[1]),
}));
})().catch((error) => { console.error(error); process.exitCode = 1; });
""", scripts=[
            "js/shared/http.js", "js/shared/tables.js", "js/shared/resources.js",
            "js/shared/business-context.js", "js/shared/report-model.js",
            "js/features/coverage-report-model.js", "js/features/vm-coverage.js",
            "js/features/coverage-editor.js",
        ])
        self.assertEqual(3, result["all"]["population"])
        self.assertEqual(
            result["filterOrder"].index("deploymentType") + 1,
            result["filterOrder"].index("resourceType"),
        )
        self.assertEqual({"ids": ["pool"], "count": 1}, result["pools"])
        self.assertEqual(["microsoft.containerservice/managedclusters/agentpools"], result["typesRetained"])
        self.assertEqual(3, result["anyZone"])
        self.assertEqual(["vm"], result["nonFlexible"])
        self.assertEqual(["pool"], result["searched"])
        self.assertEqual(["vm", "vmss", "pool"], result["searchedZone"])
        self.assertEqual(["vm", "vmss", "pool"], result["searchedZoneList"])
        self.assertEqual(["No", "Not applicable", "Not applicable"], result["flexible"])
        self.assertEqual("Not implemented", result["allocation"])
        self.assertEqual("VM reservation", result["exported"]["rows"][0]["Capacity reservation"])
        self.assertEqual("Log Zone 1, 3", result["exported"]["rows"][0]["Deployment"])
        self.assertEqual("cluster / system", result["exported"]["rows"][2]["Name"])
        self.assertTrue(all(item["updatedBy"]["displayName"] == "Editor" for item in result["decisions"]))

    def test_coverage_warning_tooltip_fits_viewport_and_follows_focus_scrolling(self):
        result = self.run_model_scenario("""
global.window = { innerWidth: 390, innerHeight: 300 };
const feature = createVmCoverageFeature();
const pending = [];
feature.$nextTick = (callback) => pending.push(callback);
let height = 250;
feature.$refs = { coverageCrgTooltip: { getBoundingClientRect: () => ({ height }) } };
const rect = { left: 360, right: 378, top: 240, bottom: 258 };
const anchor = { getBoundingClientRect: () => rect };
feature.showCoverageCrgTooltip({ id: "pool", capacityReservationGroupId: null,
  typeDetails: { backingVmssCapacityReservationGroupId: "/backing" } }, anchor);
pending.shift()();
const first = { left: feature.coverageCrgTooltip.left,
  top: feature.coverageCrgTooltip.top - height,
  bottom: feature.coverageCrgTooltip.top };
rect.top = 60;
rect.bottom = 78;
height = 100;
feature.positionCoverageCrgTooltip();
const moved = { top: feature.coverageCrgTooltip.top, above: feature.coverageCrgTooltip.showAbove };
feature.hideCoverageCrgTooltip();
pending.forEach((callback) => callback());
const dismissed = feature.coverageCrgTooltip === null;
feature.showCoverageCrgTooltip({ id: "unresolved", typeDetails: {} }, anchor);
console.log(JSON.stringify({ first, moved, dismissed, noWarning: feature.coverageCrgTooltip === null }));
""", scripts=["js/shared/http.js", "js/features/vm-coverage.js"])
        self.assertGreaterEqual(result["first"]["left"], 12)
        self.assertGreaterEqual(result["first"]["top"], 12)
        self.assertLessEqual(result["first"]["bottom"], 288)
        self.assertEqual({"top": 86, "above": False}, result["moved"])
        self.assertTrue(result["dismissed"])
        self.assertTrue(result["noWarning"])

    def test_business_context_fields_unwrap_generation_metadata(self):
        result = self.run_model_scenario("""
console.log(JSON.stringify(businessContextFields({ businessContext: {
  generation: "context-1",
  publishedAt: "2026-08-28T19:00:12.211Z",
  fields: { environment: "Environment", costCenter: "Cost Center" },
}})));
""", scripts=["js/shared/business-context.js"])

        self.assertEqual(
            [
                {"key": "environment", "name": "Environment"},
                {"key": "costCenter", "name": "Cost Center"},
            ],
            result,
        )

    def test_feature_composition_rejects_duplicate_properties(self):
        result = self.run_model_scenario("""
let message = "";
try {
  applyFeatures({ shared: 1 }, { distinct: 2 }, { shared: 3 });
} catch (error) {
  message = error.message;
}
console.log(JSON.stringify({ message }));
""", scripts=["app.js"])

        self.assertEqual("Duplicate Alpine feature property: shared", result["message"])

    def test_business_context_fields_support_legacy_flat_metadata(self):
        result = self.run_model_scenario("""
console.log(JSON.stringify(businessContextFields({ businessContext: {
  environment: "Environment",
}})));
""", scripts=["js/shared/business-context.js"])

        self.assertEqual([{"key": "environment", "name": "Environment"}], result)

    def test_location_options_use_display_labels_and_canonical_values(self):
        result = self.run_model_scenario("""
console.log(JSON.stringify(locationTableOptions([
  { location: "westus", locationDisplayName: "West US" },
  { location: "northeurope", locationDisplayName: "North Europe" },
])));
""", scripts=["js/shared/resources.js"])

        self.assertEqual(
            [
                {"value": "northeurope", "label": "North Europe"},
                {"value": "westus", "label": "West US"},
            ],
            result,
        )

    def test_allocation_events_vm_list_uses_shared_filters_sorting_and_pagination(self):
        result = self.run_model_scenario("""
const feature = createAllocationEventsFeature();
feature.zoneDisplayMode = "logical";
Object.defineProperty(feature, "zoneDisplayPrefix", {
  get() { return this.zoneDisplayMode === "physical" ? "Phy" : "Log"; },
});
feature.allocationVmMetadata = { businessContext: { fields: { service: "Service" } } };
feature.allocationVms = [
  { id: "3", name: "vm-c", subscriptionId: "sub-b", subscriptionName: "B", resourceGroup: "rg-2",
    location: "eastus", locationDisplayName: "East US", logicalZone: "1", physicalZone: "3", vmSize: "Standard_D4s_v5",
    powerState: "VM deallocated", businessContext: { service: "Payments" } },
  { id: "1", name: "vm-a", subscriptionId: "sub-a", subscriptionName: "A", resourceGroup: "rg-1",
    location: "westeurope", locationDisplayName: "West Europe", logicalZone: null, vmSize: "Standard_D2s_v5",
    powerState: "VM running", businessContext: { service: "Core" } },
  { id: "2", name: "vm-b", subscriptionId: "sub-a", subscriptionName: "A", resourceGroup: "rg-1",
    location: "eastus", locationDisplayName: "East US", logicalZone: "2", physicalZone: "1", vmSize: "Standard_D2s_v5",
    powerState: "VM running", businessContext: { service: "Payments" } },
];
feature.syncAllocationVmBusinessContextFilters();
feature.seedAllocationVmFilterOptions();
feature.rebuildAllocationVmView();
const initial = feature.allocationVmRows.map((row) => row.name);
const deploymentFilter = feature.allocationVmFilters.find((item) => item.key === "deploymentType");
const logicalOptionLabels = deploymentFilter.options.map((option) => option.label);
deploymentFilter.selected = ["Zone 1"];
feature.zoneDisplayMode = "physical";
feature.seedAllocationVmDeploymentFilterOptions();
feature.rebuildAllocationVmView();
const physicalOptionLabels = deploymentFilter.options.map((option) => option.label);
const physicalSelectionReset = [...deploymentFilter.selected];
const physicalDeployments = feature.allocationVmRows.map((row) => feature.allocationVmDeploymentDisplay(row));
feature.zoneDisplayMode = "logical";
feature.seedAllocationVmDeploymentFilterOptions();
feature.rebuildAllocationVmView();
feature.allocationVmSearch = "payments";
feature.rebuildAllocationVmView();
const searched = feature.allocationVmRows.map((row) => row.name);
feature.allocationVmSearch = "";
const power = feature.allocationVmFilters.find((item) => item.key === "powerState");
power.selected = ["VM running"];
feature.rebuildAllocationVmView();
const filtered = feature.allocationVmRows.map((row) => row.name);
feature.allocationVmPageSize = 1;
feature.rebuildAllocationVmView();
feature.setAllocationVmPage(2);
console.log(JSON.stringify({
  initial,
  logicalOptionLabels,
  physicalOptionLabels,
  physicalSelectionReset,
  physicalDeployments,
  searched,
  filtered,
  pageCount: feature.allocationVmPageCount,
  secondPage: feature.paginatedAllocationVms.map((row) => row.name),
}));
""", scripts=[
            "js/shared/http.js",
            "js/shared/tables.js",
            "js/shared/resources.js",
            "js/shared/business-context.js",
            "js/features/allocation-events.js",
        ])

        self.assertEqual(["vm-a", "vm-b", "vm-c"], result["initial"])
        self.assertEqual(["Regional", "Log Zone 1", "Log Zone 2"], result["logicalOptionLabels"])
        self.assertEqual(["Regional", "Phy Zone 1", "Phy Zone 3"], result["physicalOptionLabels"])
        self.assertEqual(
            ["Regional", "Zone 1", "Zone 3"],
            result["physicalSelectionReset"],
        )
        self.assertEqual(["Regional", "Phy Zone 1", "Phy Zone 3"], result["physicalDeployments"])
        self.assertEqual(["vm-b", "vm-c"], result["searched"])
        self.assertEqual(["vm-a", "vm-b"], result["filtered"])
        self.assertEqual(2, result["pageCount"])
        self.assertEqual(["vm-b"], result["secondPage"])

    def test_allocation_events_metrics_follow_period_and_failure_scope(self):
        result = self.run_model_scenario("""
const feature = createAllocationEventsFeature();
feature.relativeTimeText = () => "2 hours ago";
feature.formatDateTimeWithTimeZone = (value) => `LOCAL(${new Date(value).toISOString()}) (Europe/Paris)`;
feature.allocationVmMetadata = {
  activityLog: {
    coverageEnd: "2026-09-23T14:40:00Z",
  },
};
feature.allocationVms = [
  {
    id: "a", name: "vm-a",
    allocation: {
      periods: {
        "7d": { succeeded: 3, failed: 1, confirmedAllocationFailures: 1, complete: true },
        "30d": {
          succeeded: 39, failed: 3, confirmedAllocationFailures: 1, complete: true,
          start: "2026-08-24T14:40:00Z", end: "2026-09-23T14:40:00Z",
        },
      },
      lastAllocation: { timestamp: "2026-09-23T12:40:00Z", outcome: "succeeded", action: "restart" },
      lastFailure: {
        timestamp: "2026-09-20T12:40:00Z", action: "start",
        errorCode: "ZonalAllocationFailed", errorMessage: "No zonal capacity.",
      },
    },
  },
  {
    id: "b", name: "vm-b",
    allocation: {
      periods: {
        "7d": { succeeded: 1, failed: 0, confirmedAllocationFailures: 0, complete: true },
        "30d": { succeeded: 1, failed: 0, confirmedAllocationFailures: 0, complete: true },
      },
      lastAllocation: null, lastFailure: null,
    },
  },
  {
    id: "c", name: "vm-c",
    allocation: {
      periods: {
        "7d": { succeeded: 0, failed: 0, confirmedAllocationFailures: 0, complete: false },
        "30d": { succeeded: 0, failed: 0, confirmedAllocationFailures: 0, complete: false },
      },
    },
  },
  {
    id: "d", name: "vm-d",
    allocation: {
      periods: {
        "7d": { succeeded: 0, failed: 2, confirmedAllocationFailures: 0, complete: true },
        "30d": { succeeded: 0, failed: 2, confirmedAllocationFailures: 0, complete: true },
      },
    },
  },
];
const confirmed = {
  counts: feature.allocationVmSuccessCounts(feature.allocationVms[0]),
  rate: feature.allocationVmSuccessRate(feature.allocationVms[0]),
  excludedState: feature.allocationVmSuccessEmptyText(feature.allocationVms[3]),
};
feature.toggleAllocationVmConfirmedFailuresOnly();
const allFailures = {
  counts: feature.allocationVmSuccessCounts(feature.allocationVms[0]),
  rate: feature.allocationVmSuccessRate(feature.allocationVms[0]),
  failedOnlyRate: feature.allocationVmSuccessRate(feature.allocationVms[3]),
};
feature.setAllocationVmPeriod("7d");
const sevenDays = {
  counts: feature.allocationVmSuccessCounts(feature.allocationVms[0]),
  rate: feature.allocationVmSuccessRate(feature.allocationVms[0]),
};
feature.allocationVmPeriod = "30d";
feature.allocationVmSort = { key: "allocationSuccess", direction: "desc" };
const sorted = feature.sortAllocationVmsBySuccess([...feature.allocationVms]).map((row) => row.name);
feature.allocationVmSort = { key: "name", direction: "asc" };
feature.toggleAllocationVmFailuresOnly();
const allFailureVmNames = feature.allocationVmRows.map((row) => row.name);
feature.toggleAllocationVmConfirmedFailuresOnly();
const confirmedFailureVmNames = feature.allocationVmRows.map((row) => row.name);
console.log(JSON.stringify({
  confirmed,
  allFailures,
  sevenDays,
  sorted,
  allFailureVmNames,
  confirmedFailureVmNames,
  periodTooltip: feature.allocationVmPeriodTooltip(),
  successTooltip: feature.allocationVmSuccessTooltip(feature.allocationVms[0]),
  lastAllocation: feature.allocationVmLastAllocationText(feature.allocationVms[0]),
  lastAllocationTitle: feature.allocationVmLastAllocationTitle(feature.allocationVms[0]),
  lastFailure: feature.allocationVmLastFailureText(feature.allocationVms[0]),
}));
""", scripts=[
            "js/shared/http.js",
            "js/shared/tables.js",
            "js/shared/resources.js",
            "js/shared/business-context.js",
            "js/features/allocation-events.js",
        ])

        self.assertTrue(result["confirmed"]["counts"].startswith("39 ok"))
        self.assertIn("1 failed", result["confirmed"]["counts"])
        self.assertEqual("97.5%", result["confirmed"]["rate"])
        self.assertEqual("No matching events", result["confirmed"]["excludedState"])
        self.assertTrue(result["allFailures"]["counts"].startswith("39 ok"))
        self.assertIn("3 failed", result["allFailures"]["counts"])
        self.assertEqual("92.9%", result["allFailures"]["rate"])
        self.assertEqual("0%", result["allFailures"]["failedOnlyRate"])
        self.assertTrue(result["sevenDays"]["counts"].startswith("3 ok"))
        self.assertIn("1 failed", result["sevenDays"]["counts"])
        self.assertEqual("75%", result["sevenDays"]["rate"])
        self.assertEqual(["vm-b", "vm-a", "vm-d", "vm-c"], result["sorted"])
        self.assertEqual(["vm-a", "vm-d"], result["allFailureVmNames"])
        self.assertEqual(["vm-a"], result["confirmedFailureVmNames"])
        self.assertIn("LOCAL(2026-08-24T14:40:00.000Z) (Europe/Paris)", result["periodTooltip"])
        self.assertIn("LOCAL(2026-09-23T14:40:00.000Z) (Europe/Paris)", result["periodTooltip"])
        self.assertIn("latest complete UTC day", result["periodTooltip"])
        self.assertIn("VM create operations", result["periodTooltip"])
        self.assertIn("Only AllocationFailed and ZonalAllocationFailed", result["successTooltip"])
        self.assertIn("LOCAL(2026-08-24T14:40:00.000Z) (Europe/Paris)", result["successTooltip"])
        self.assertTrue(result["lastAllocation"].startswith("Succeeded"))
        self.assertTrue(result["lastAllocation"].endswith("2 hours ago"))
        self.assertIn("LOCAL(2026-09-23T12:40:00.000Z) (Europe/Paris)", result["lastAllocationTitle"])
        self.assertTrue(result["lastFailure"].startswith("ZonalAllocationFailed"))
        self.assertTrue(result["lastFailure"].endswith("2 hours ago"))

    def test_allocation_csv_leaves_incomplete_period_counts_blank(self):
        result = self.run_model_scenario("""
const feature = createAllocationEventsFeature();
const incomplete = {
  allocation: {
    periods: {
      "30d": {
        complete: false,
        succeeded: 4,
        failed: 2,
        confirmedAllocationFailures: 1,
      },
    },
  },
};
const complete = {
  allocation: {
    periods: {
      "30d": {
        complete: true,
        succeeded: 4,
        failed: 2,
        confirmedAllocationFailures: 1,
      },
    },
  },
};
console.log(JSON.stringify({
  incompleteSuccess: feature.allocationVmCsvMetricValue(incomplete, "succeeded"),
  incompleteFailure: feature.allocationVmCsvPeriodValue(incomplete, "failed"),
  completeSuccess: feature.allocationVmCsvMetricValue(complete, "succeeded"),
  completeFailure: feature.allocationVmCsvPeriodValue(complete, "failed"),
}));
""", scripts=[
            "js/shared/http.js",
            "js/shared/tables.js",
            "js/shared/resources.js",
            "js/shared/business-context.js",
            "js/features/allocation-events.js",
        ])

        self.assertEqual("", result["incompleteSuccess"])
        self.assertEqual("", result["incompleteFailure"])
        self.assertEqual(4, result["completeSuccess"])
        self.assertEqual(2, result["completeFailure"])

    def test_allocation_refresh_failure_does_not_present_empty_success_state(self):
        result = self.run_model_scenario("""
requestJson = async () => { throw new Error("graph unavailable"); };
(async () => {
  const feature = createAllocationEventsFeature();
  feature.allocationVmsLoaded = true;
  feature.allocationVms = [{ id: "old" }];
  feature.globalScopeRequest = () => ({});
  feature.notify = (message) => { feature.notification = message; };
  await feature.loadAllocationEventVms();
  console.log(JSON.stringify({
    loaded: feature.allocationVmsLoaded,
    loading: feature.allocationVmsLoading,
    rows: feature.allocationVms.length,
    notification: feature.notification,
  }));
})();
""", scripts=[
            "js/shared/http.js",
            "js/shared/tables.js",
            "js/shared/resources.js",
            "js/shared/business-context.js",
            "js/features/allocation-events.js",
        ])

        self.assertFalse(result["loaded"])
        self.assertFalse(result["loading"])
        self.assertEqual(0, result["rows"])
        self.assertIn("graph unavailable", result["notification"])

    def test_allocation_timeline_groups_events_and_projects_details(self):
        result = self.run_model_scenario("""
const feature = createAllocationEventsFeature();
feature.humanDuration = (seconds) => `${seconds}s`;
feature.formatDateTimeWithTimeZone = (value) => `local:${value}`;
feature.relativeTimeText = () => "relative";
feature.allocationTimelineData = {
  metadata: { schemaVersion: 1 },
  coverage: {
    start: "2026-08-24T12:00:00Z",
    end: "2026-09-23T12:00:00Z",
    complete: true,
    stale: false,
  },
  events: [
    {
      id: "newest", recipe: "vm-lifecycle", type: "lifecycle", action: "Start",
      timestamp: "2026-09-23T12:00:00Z", outcome: "failed",
      details: {},
      error: {
        code: "ResourceOperationFailure",
        message: "The operation failed.",
        detailCount: 2,
        details: [
          { code: "OtherFailure", message: "Other detail." },
          { code: "AllocationFailed", message: "No capacity." },
        ],
        codes: ["ResourceOperationFailure", "OtherFailure", "AllocationFailed"],
        hasAllocationFailure: true,
      },
    },
    {
      id: "config", recipe: "vm-configuration", type: "configuration", action: "Write",
      timestamp: "2026-09-23T10:30:00Z", outcome: "succeeded",
      details: {
        vmSize: "Standard_D4s_v5", zones: ["1"], physicalZones: ["2"],
        location: "eastus", locationDisplayName: "East US",
        provisioningState: "Updating", errorCode: null,
      },
    },
    {
      id: "oldest", recipe: "vm-lifecycle", type: "lifecycle", action: "Deallocate",
      timestamp: "2026-09-21T10:30:00Z", outcome: "succeeded", details: {},
    },
  ],
};
const groups = feature.allocationTimelineGroups;
console.log(JSON.stringify({
  coverage: feature.allocationTimelineCoverageText(),
  coverageState: feature.allocationTimelineCoverageState(),
  groupKeys: groups.map((group) => group.key),
  eventIds: groups.flatMap((group) => group.events.map((event) => event.id)),
  gaps: groups.flatMap((group) => group.events.map((event) => event.gapText)),
  lastFlags: groups.flatMap((group) => group.events.map((event) => event.isLast)),
  lifecycleTitle: feature.allocationTimelineEventTitle(groups[0].events[0]),
  configTitle: feature.allocationTimelineEventTitle(groups[0].events[1]),
  createTitle: feature.allocationTimelineEventTitle({
    recipe: "vm-configuration", action: "Write", details: { provisioningState: "Creating" },
  }),
  currentTitle: feature.allocationTimelineEventTitle({ recipe: "current-state" }),
  outcomeClass: feature.allocationTimelineOutcomeClass("failed"),
  details: feature.allocationTimelineDetailEntries(groups[0].events[1]),
  createDetails: feature.allocationTimelineDetailEntries({
    recipe: "vm-configuration",
    details: {
      location: "eastus", locationDisplayName: "East US", provisioningState: "Creating",
    },
  }),
  logicalZone: feature.allocationTimelineZoneDisplay(groups[0].events[1]),
  physicalZone: (() => {
    feature.zoneDisplayMode = "physical";
    return feature.allocationTimelineZoneDisplay(groups[0].events[1]);
  })(),
  missingZone: feature.allocationTimelineZoneDisplay({ details: {} }),
  regionalCreate: feature.allocationTimelineZoneDisplay({
    recipe: "vm-configuration", details: { provisioningState: "Creating" },
  }),
  regionalZone: feature.allocationTimelineZoneDisplay({ details: { zones: [] } }),
  errorTitle: feature.allocationTimelineErrorDetailTitle(groups[0].events[0].error.details[1], 1),
  errorJson: feature.allocationTimelineErrorJson(groups[0].events[0]),
}));
""", scripts=[
            "js/shared/http.js",
            "js/shared/tables.js",
            "js/shared/resources.js",
            "js/shared/business-context.js",
            "js/features/allocation-events.js",
        ])

        self.assertIn("local:2026-08-24T12:00:00Z", result["coverage"])
        self.assertEqual("complete", result["coverageState"])
        self.assertEqual(["2026-09-23", "2026-09-21"], result["groupKeys"])
        self.assertEqual(["newest", "config", "oldest"], result["eventIds"])
        self.assertEqual(["5400s between events", "172800s between events", ""], result["gaps"])
        self.assertEqual([False, False, True], result["lastFlags"])
        self.assertEqual("Start", result["lifecycleTitle"])
        self.assertEqual("VM configuration updated", result["configTitle"])
        self.assertEqual("VM created", result["createTitle"])
        self.assertEqual("Current configuration", result["currentTitle"])
        self.assertEqual("err", result["outcomeClass"])
        self.assertEqual("Log Zone 1", result["logicalZone"])
        self.assertEqual("Phy Zone 2", result["physicalZone"])
        self.assertEqual("Not provided", result["missingZone"])
        self.assertEqual("Regional", result["regionalCreate"])
        self.assertEqual("Regional", result["regionalZone"])
        self.assertEqual("AllocationFailed", result["errorTitle"])
        self.assertIn('"OtherFailure"', result["errorJson"])
        self.assertIn('"AllocationFailed"', result["errorJson"])
        self.assertEqual(
            [
                {"key": "vmSize", "label": "VM size", "value": "Standard_D4s_v5"},
                {"key": "provisioningState", "label": "Provisioning state", "value": "Updating"},
            ],
            result["details"],
        )
        self.assertEqual(
            [
                {"key": "location", "label": "Location", "value": "East US"},
                {"key": "provisioningState", "label": "Provisioning state", "value": "Creating"},
            ],
            result["createDetails"],
        )

    def test_location_report_groups_display_reference_name_with_canonical_key(self):
        result = self.run_model_scenario("""
const row = { location: "northeurope", locationDisplayName: "North Europe" };
const coverage = createVmCoverageFeature();
coverage.coverageReportGroupBy = "location";
console.log(JSON.stringify({
  coverage: coverage.coverageReportGroupDescriptor(row),
  usage: odcrUsageChartGroup(row, "location"),
}));
""", scripts=[
            "js/shared/resources.js",
            "js/shared/http.js",
            "js/shared/business-context.js",
            "js/features/vm-coverage.js",
            "js/features/odcr-usage-model.js",
        ])

        self.assertEqual(
            {"key": "location:northeurope", "label": "North Europe", "missing": False},
            result["coverage"],
        )
        self.assertEqual(
            {"name": "North Europe", "filterValue": "northeurope"},
            result["usage"],
        )

    def test_deployment_labels_follow_zone_display_mode(self):
        result = self.run_model_scenario("""
const feature = createVmCoverageFeature();
const zonal = { logicalZones: ["1"], physicalZones: ["3"] };
const unresolved = { logicalZones: ["2"], physicalZones: null };
const regional = { logicalZones: [], physicalZones: [] };
const multi = { logicalZones: ["3", "1", "2"], physicalZones: ["2", "3", "1"] };
const numbered = { logicalZones: ["10", "2", "1"], physicalZones: ["2", "10", "1"] };
const rows = [zonal, unresolved, regional, multi, numbered];
const before = JSON.stringify(rows);
const logical = rows.map((row) => ({
  filter: feature.deploymentFilterValue(row),
  display: feature.deploymentDisplay(row),
}));
feature.zoneDisplayMode = "physical";
const physical = rows.map((row) => ({
  filter: feature.deploymentFilterValue(row),
  display: feature.deploymentDisplay(row),
}));
console.log(JSON.stringify({ logical, physical, unchanged: JSON.stringify(rows) === before }));
""", scripts=[
            "js/shared/resources.js",
            "js/shared/http.js",
            "js/features/vm-coverage.js",
        ])

        self.assertEqual(
            [
                {"filter": "Zone 1", "display": "Log Zone 1"},
                {"filter": "Zone 2", "display": "Log Zone 2"},
                {"filter": "Regional", "display": "Regional"},
                {"filter": "Zone 1, Zone 2, Zone 3", "display": "Log Zone 1, 2, 3"},
                {"filter": "Zone 1, Zone 2, Zone 10", "display": "Log Zone 1, 2, 10"},
            ],
            result["logical"],
        )
        self.assertEqual(
            [
                {"filter": "Zone 3", "display": "Phy Zone 3"},
                {"filter": "Unresolved", "display": "Unresolved"},
                {"filter": "Regional", "display": "Regional"},
                {"filter": "Zone 1, Zone 2, Zone 3", "display": "Phy Zone 1, 2, 3"},
                {"filter": "Zone 1, Zone 2, Zone 10", "display": "Phy Zone 1, 2, 10"},
            ],
            result["physical"],
        )
        self.assertTrue(result["unchanged"])

    def test_report_pagination_clamps_pages_and_slices_rows(self):
        result = self.run_model_scenario("""
const coverage = createVmCoverageFeature();
coverage.filteredVms = Array.from({ length: 45 }, (_, index) => ({ id: index + 1 }));
coverage.vmPageCount = 3;
coverage.setVmPage(9);
const vmState = {
  page: coverage.vmPage,
  ids: coverage.paginatedVms.map((row) => row.id),
  start: coverage.vmPageStart(),
  end: coverage.vmPageEnd(),
};

const usage = createOdcrUsageFeature();
usage.filteredOdcrUsageRows = Array.from({ length: 45 }, (_, index) => ({ id: index + 1 }));
usage.odcrUsagePageCount = 3;
usage.setOdcrUsagePage(2);
const odcr = {
  page: usage.odcrUsagePage,
  ids: usage.paginatedOdcrUsageRows.map((row) => row.id),
  start: usage.odcrUsagePageStart(),
  end: usage.odcrUsagePageEnd(),
};
console.log(JSON.stringify({ vm: vmState, odcr }));
""", scripts=[
            "js/shared/http.js",
      "js/shared/tables.js",
            "js/features/vm-coverage.js",
            "js/features/odcr-usage.js",
        ])

        self.assertEqual(3, result["vm"]["page"])
        self.assertEqual([41, 42, 43, 44, 45], result["vm"]["ids"])
        self.assertEqual(41, result["vm"]["start"])
        self.assertEqual(45, result["vm"]["end"])
        self.assertEqual(2, result["odcr"]["page"])
        self.assertEqual(list(range(21, 41)), result["odcr"]["ids"])
        self.assertEqual(21, result["odcr"]["start"])
        self.assertEqual(40, result["odcr"]["end"])

    def test_table_filter_and_search_helpers_share_common_semantics(self):
        result = self.run_model_scenario("""
const rows = [
  { id: 1, location: "westus", name: "Alpha" },
  { id: 2, location: "northeurope", name: "Bravo" },
  { id: 3, location: "westus", name: null },
];
const filters = [{
  key: "location",
  options: [{ value: "westus" }, { value: "northeurope" }],
  selected: ["westus"],
}];
const filtered = filterTableRows(rows, filters, (row, filter) =>
  filter.selected.includes(row[filter.key])
);
const searched = searchTableRows(filtered, "ALP", (row) => [row.name, row.location]);
console.log(JSON.stringify({
  filtered: filtered.map((row) => row.id),
  searched: searched.map((row) => row.id),
  emptyQuerySameReference: searchTableRows(rows, "  ", (row) => [row.name]) === rows,
}));
""", scripts=["js/shared/tables.js"])

        self.assertEqual([1, 3], result["filtered"])
        self.assertEqual([1], result["searched"])
        self.assertTrue(result["emptyQuerySameReference"])

    def test_csv_serialization_quotes_values_and_preserves_rows(self):
        result = self.run_model_scenario("""
const csv = serializeCsv([
  ["Name", (row) => row.name],
  ["Note", (row) => row.note],
  ["Empty", (row) => row.empty],
], [
  { name: "Alpha, Inc.", note: 'A "quoted" value', empty: null },
  { name: "Line break", note: "first\\nsecond", empty: undefined },
]);
console.log(JSON.stringify({ csv }));
""", scripts=["js/shared/csv.js"])

        self.assertEqual(
            '"Name","Note","Empty"\r\n'
            '"Alpha, Inc.","A ""quoted"" value",""\r\n'
            '"Line break","first\nsecond",""',
            result["csv"],
        )

    def test_request_json_normalizes_json_and_text_errors(self):
        result = self.run_model_scenario("""
const responses = [
  new Response(JSON.stringify({ message: "Scope unavailable" }), {
    status: 409,
    headers: { "Content-Type": "application/json" },
  }),
  new Response("Gateway unavailable", { status: 503 }),
  new Response(JSON.stringify({ value: [1, 2] }), {
    status: 200,
    headers: { "Content-Type": "application/json" },
  }),
];
global.fetch = async () => responses.shift();
(async () => {
  const errors = [];
  for (let index = 0; index < 2; index += 1) {
    try { await requestJson("/api/test"); } catch (error) { errors.push(error.message); }
  }
  const data = await requestJson("/api/test");
  console.log(JSON.stringify({ errors, data }));
})();
""", scripts=["js/shared/http.js"])

        self.assertEqual(
            ["Scope unavailable (HTTP 409)", "Gateway unavailable (HTTP 503)"],
            result["errors"],
        )
        self.assertEqual({"value": [1, 2]}, result["data"])

    def test_latest_request_aborts_previous_and_tracks_current(self):
        result = self.run_model_scenario("""
const requests = createLatestRequest();
const first = requests.begin();
const second = requests.begin();
const beforeFinish = {
  firstAborted: first.signal.aborted,
  secondAborted: second.signal.aborted,
  firstCurrent: requests.isCurrent(first.id),
  secondCurrent: requests.isCurrent(second.id),
};
requests.finish(first.id);
const third = requests.begin();
console.log(JSON.stringify({
  beforeFinish,
  secondAbortedAfterThird: second.signal.aborted,
  thirdCurrent: requests.isCurrent(third.id),
}));
""", scripts=["js/shared/http.js"])

        self.assertEqual(
            {
                "firstAborted": True,
                "secondAborted": False,
                "firstCurrent": False,
                "secondCurrent": True,
            },
            result["beforeFinish"],
        )
        self.assertTrue(result["secondAbortedAfterThird"])
        self.assertTrue(result["thirdCurrent"])

    def test_business_context_filter_keeps_identity_when_options_are_reseeded(self):
        result = self.run_model_scenario("""
const existing = {
  key: "businessContext:itOrganization",
  businessContextKey: "itOrganization",
  label: "IT Organization",
  clientOnly: true,
  searchable: true,
  showSelectAll: true,
  options: [
    { value: "IT INFRASTRUCTURE", label: "IT INFRASTRUCTURE" },
    { value: "IT OPERATIONS & FINANCE", label: "IT OPERATIONS & FINANCE" },
  ],
  selected: ["IT INFRASTRUCTURE", "IT OPERATIONS & FINANCE"],
};
const filters = syncBusinessContextFilters(
  [{ key: "subscriptionId", options: [], selected: [] }, existing],
  { businessContext: { fields: { itOrganization: "IT Organization" } } },
);
seedBusinessContextFilterOptions(filters, { businessContext: {
  fields: { itOrganization: "IT Organization" },
}}, [{ businessContext: { itOrganization: "IT INFRASTRUCTURE" } }]);
const current = filters.find((filter) => filter.businessContextKey === "itOrganization");
console.log(JSON.stringify({
  sameObject: current === existing,
  options: current.options.map((option) => option.value),
  selected: current.selected,
}));
""", scripts=["js/shared/tables.js", "js/shared/business-context.js"])

        self.assertEqual(
            {
                "sameObject": True,
                "options": ["IT INFRASTRUCTURE"],
                "selected": ["IT INFRASTRUCTURE"],
            },
            result,
        )

    def test_global_scope_marks_only_corresponding_local_filters(self):
        result = self.run_model_scenario("""
const feature = createScopeFeature();
feature.globalScope = {
  subscriptionIds: null,
  locations: ["westeurope"],
  contextFilters: [{ fieldKey: "itOrganization", values: ["Operations"] }],
};
console.log(JSON.stringify({
  subscription: feature.globalScopeAppliesToFilter({ key: "subscriptionId" }),
  location: feature.globalScopeAppliesToFilter({ key: "location" }),
  itOrganization: feature.globalScopeAppliesToFilter({
    key: "businessContext:itOrganization",
    businessContextKey: "itOrganization",
  }),
  environment: feature.globalScopeAppliesToFilter({
    key: "businessContext:environment",
    businessContextKey: "environment",
  }),
}));
""", scripts=[
      "js/shared/http.js",
      "js/features/scope.js",
    ])

        self.assertEqual(
            {
                "subscription": False,
                "location": True,
                "itOrganization": True,
                "environment": False,
            },
            result,
        )

    def test_frontend_preferences_validate_partition_and_round_trip(self):
        result = self.run_model_scenario("""
const values = new Map();
global.window = { localStorage: {
  getItem: (key) => values.has(key) ? values.get(key) : null,
  setItem: (key, value) => values.set(key, value),
  removeItem: (key) => values.delete(key),
}};

const feature = createPreferenceStoreFeature();
feature.initializePreferences({ local: true });
feature.persistGlobalScope({
  subscriptionIds: ["sub-1"],
  locations: ["westeurope"],
  contextFilters: [{ fieldKey: "environment", values: ["Production", null] }],
});
feature.persistCoverageUnmarkedOwner("not_required");

const restored = createPreferenceStoreFeature();
restored.initializePreferences({ local: true });
const partiallyInvalid = validateFrontendPreferenceRecord({
  schemaVersion: 1,
  globalScope: { subscriptionIds: [], locations: null, contextFilters: [] },
  coverageUnmarkedOwner: "not_required",
});

console.log(JSON.stringify({
  localKey: frontendPreferenceStorageKey({ local: true }),
  productionKey: frontendPreferenceStorageKey({
    local: false, tenantId: "tenant-1", objectId: "object-1",
  }),
  missingIdentityKey: frontendPreferenceStorageKey({ local: false, tenantId: "tenant-1" }),
  restoredScope: restored.globalScope,
  restoredOwner: restored.coverageUnmarkedOwner,
  partiallyInvalid,
  unknownVersion: validateFrontendPreferenceRecord({ schemaVersion: 2 }),
}));
""", scripts=["js/shared/preference-store.js"])

        self.assertEqual("az-capacity.frontend-preferences.v1.local", result["localKey"])
        self.assertEqual(
            "az-capacity.frontend-preferences.v1.tenant-1.object-1",
            result["productionKey"],
        )
        self.assertIsNone(result["missingIdentityKey"])
        self.assertEqual(
            {
                "subscriptionIds": ["sub-1"],
                "locations": ["westeurope"],
                "contextFilters": [
                    {"fieldKey": "environment", "values": ["Production", None]},
                ],
            },
            result["restoredScope"],
        )
        self.assertEqual("not_required", result["restoredOwner"])
        self.assertEqual(
            {"subscriptionIds": None, "locations": None, "contextFilters": []},
            result["partiallyInvalid"]["globalScope"],
        )
        self.assertEqual("not_required", result["partiallyInvalid"]["coverageUnmarkedOwner"])
        self.assertIsNone(result["unknownVersion"])

    def test_frontend_preferences_fail_open_when_storage_throws(self):
        result = self.run_model_scenario("""
global.window = { localStorage: {
  getItem: () => { throw new Error("blocked"); },
  setItem: () => { throw new Error("blocked"); },
  removeItem: () => { throw new Error("blocked"); },
}};
console.warn = () => {};
const feature = createPreferenceStoreFeature();
feature.initializePreferences({ local: true });
feature.persistGlobalScope({ subscriptionIds: ["sub-1"], locations: null, contextFilters: [] });
feature.persistCoverageUnmarkedOwner("not_required");
console.log(JSON.stringify({
  initialized: feature.preferenceStoreInitialized,
  scope: feature.globalScope,
  owner: feature.coverageUnmarkedOwner,
}));
""", scripts=["js/shared/preference-store.js"])

        self.assertEqual(
            {
                "initialized": True,
                "scope": {"subscriptionIds": None, "locations": None, "contextFilters": []},
                "owner": "required",
            },
            result,
        )

    def test_initial_report_waits_for_restored_preferences(self):
        result = self.run_model_scenario("""
const stored = JSON.stringify({
  schemaVersion: 1,
  globalScope: { subscriptionIds: ["sub-1"], locations: null, contextFilters: [] },
  coverageUnmarkedOwner: "not_required",
});
global.window = {
  location: { hash: "#/odcr/usage" },
  addEventListener: () => {},
  localStorage: {
    getItem: (key) => key === "az-capacity.frontend-preferences.v1.local" ? stored : null,
    setItem: () => {},
    removeItem: () => {},
  },
};
global.fetch = async (url) => {
  if (url === "/api/me") return {
    ok: true,
    json: async () => ({
      local: true,
      capabilities: { useOdcr: true, administer: false },
    }),
  };
  if (url === "/api/features") return {
    ok: true,
    json: async () => ({ features: [{ id: "odcr", enabled: true }] }),
  };
  throw new Error(`Unexpected fetch: ${url}`);
};
global.setInterval = () => 0;
global.resourceTypeIcon = () => "";
global.useGenericResourceIcon = () => {};
global.createNotificationsFeature = () => ({
  notificationDrawerOpen: false,
  loadNotifications() {},
});
global.createAdministrationFeature = () => ({
  loadSettings() {},
  loadBusinessContextFields() {},
});
global.createDataCollectionFeature = () => ({
  statuses: {},
  loadPipelines() {},
});
global.createAllocationEventsFeature = () => ({
  allocationVmsLoaded: false,
  loadAllocationEventVms() {},
});
global.createVmCoverageFeature = () => ({
  vmsLoaded: false,
  coverageUnmarkedOwner: "required",
  loadVms() { this.reportCalls.push({ kind: "coverage", scope: this.globalScopeRequest() }); },
});
global.createVmCoverageChartsFeature = () => ({ resizeCoverageReportCharts() {} });
global.createCoverageEditorFeature = () => ({});
global.createOdcrUsageFeature = () => ({
  odcrUsageLoaded: false,
  loadOdcrUsage() { this.reportCalls.push({ kind: "usage", scope: this.globalScopeRequest() }); },
  scheduleOdcrUsageChartRender() {},
});

const root = app();
root.reportCalls = [];
root.init();
const callsBeforeInitialization = root.reportCalls.length;
root._preferenceInitialization.then(() => {
  console.log(JSON.stringify({
    callsBeforeInitialization,
    calls: root.reportCalls,
    owner: root.coverageUnmarkedOwner,
  }));
});
""", scripts=[
            "js/shared/preference-store.js",
            "js/shared/http.js",
            "js/features/scope.js",
            "js/features/feature-activation.js",
            "app.js",
        ])

        self.assertEqual(0, result["callsBeforeInitialization"])
        self.assertEqual(
            [{"kind": "usage", "scope": {"subscriptionIds": ["sub-1"]}}],
            result["calls"],
        )
        self.assertEqual("not_required", result["owner"])

    def test_initial_report_reconciles_unavailable_context_fields(self):
        result = self.run_model_scenario("""
const writes = [];
const stored = JSON.stringify({
  schemaVersion: 1,
  globalScope: {
    subscriptionIds: ["sub-1"],
    locations: null,
    contextFilters: [
      { fieldKey: "deleted_field", values: ["Old"] },
      { fieldKey: "environment", values: ["Removed value"] },
    ],
  },
  coverageUnmarkedOwner: "required",
});
global.window = {
  location: { hash: "#/odcr/coverage" },
  addEventListener: () => {},
  localStorage: {
    getItem: (key) => key === "az-capacity.frontend-preferences.v1.local" ? stored : null,
    setItem: (key, value) => writes.push(JSON.parse(value)),
    removeItem: () => {},
  },
};
global.fetch = async (url) => {
  if (url === "/api/me") return {
    ok: true,
    json: async () => ({ local: true, capabilities: { useOdcr: true, administer: false } }),
  };
  if (url === "/api/features") return {
    ok: true,
    json: async () => ({ features: [{ id: "odcr", enabled: true }] }),
  };
  if (url === "/api/global-filters/catalogue") return {
    ok: true,
    json: async () => ({
      subscriptions: [], locations: [],
      contextFields: [{ fieldKey: "environment", name: "Environment", values: [] }],
    }),
  };
  throw new Error(`Unexpected fetch: ${url}`);
};
global.setInterval = () => 0;
global.resourceTypeIcon = () => "";
global.useGenericResourceIcon = () => {};
global.createNotificationsFeature = () => ({ notificationDrawerOpen: false, loadNotifications() {} });
global.createAdministrationFeature = () => ({
  loadSettings() {}, loadBusinessContextFields() {},
});
global.createDataCollectionFeature = () => ({ statuses: {}, loadPipelines() {} });
global.createAllocationEventsFeature = () => ({
  allocationVmsLoaded: false, loadAllocationEventVms() {},
});
global.createVmCoverageFeature = () => ({
  vmsLoaded: false,
  coverageUnmarkedOwner: "required",
  loadVms() { this.reportCalls.push(this.globalScopeRequest()); },
});
global.createVmCoverageChartsFeature = () => ({ resizeCoverageReportCharts() {} });
global.createCoverageEditorFeature = () => ({});
global.createOdcrUsageFeature = () => ({
  odcrUsageLoaded: false, loadOdcrUsage() {}, scheduleOdcrUsageChartRender() {},
});

const root = app();
root.reportCalls = [];
root.init();
root._preferenceInitialization.then(() => {
  console.log(JSON.stringify({
    reportCalls: root.reportCalls,
    persistedScope: writes[0].globalScope,
    notifications: root.toasts.map((toast) => toast.message),
  }));
});
""", scripts=[
            "js/shared/preference-store.js",
            "js/shared/http.js",
            "js/features/scope.js",
            "js/features/feature-activation.js",
            "app.js",
        ])

        expected_scope = {
            "subscriptionIds": ["sub-1"],
            "locations": None,
            "contextFilters": [
                {"fieldKey": "environment", "values": ["Removed value"]},
            ],
        }
        self.assertEqual([{"subscriptionIds": ["sub-1"], "contextFilters": expected_scope["contextFilters"]}], result["reportCalls"])
        self.assertEqual(expected_scope, result["persistedScope"])
        self.assertEqual(
            ["Removed unavailable global Context filter: deleted_field."],
            result["notifications"],
        )

    def test_catalogue_failure_preserves_restored_context_filters(self):
        result = self.run_model_scenario("""
const stored = JSON.stringify({
  schemaVersion: 1,
  globalScope: {
    subscriptionIds: null, locations: null,
    contextFilters: [{ fieldKey: "deleted_field", values: ["Old"] }],
  },
  coverageUnmarkedOwner: "required",
});
global.window = {
  location: { hash: "#/odcr/coverage" },
  addEventListener: () => {},
  localStorage: {
    getItem: (key) => key === "az-capacity.frontend-preferences.v1.local" ? stored : null,
    setItem: () => { throw new Error("Preference must not be rewritten"); },
    removeItem: () => {},
  },
};
global.fetch = async (url) => {
  if (url === "/api/me") return {
    ok: true,
    json: async () => ({ local: true, capabilities: { useOdcr: true, administer: false } }),
  };
  if (url === "/api/features") return {
    ok: true,
    json: async () => ({ features: [{ id: "odcr", enabled: true }] }),
  };
  if (url === "/api/global-filters/catalogue") throw new Error("Catalogue unavailable");
  throw new Error(`Unexpected fetch: ${url}`);
};
global.setInterval = () => 0;
global.resourceTypeIcon = () => "";
global.useGenericResourceIcon = () => {};
global.createNotificationsFeature = () => ({ notificationDrawerOpen: false, loadNotifications() {} });
global.createAdministrationFeature = () => ({
  loadSettings() {}, loadBusinessContextFields() {},
});
global.createDataCollectionFeature = () => ({ statuses: {}, loadPipelines() {} });
global.createAllocationEventsFeature = () => ({
  allocationVmsLoaded: false, loadAllocationEventVms() {},
});
global.createVmCoverageFeature = () => ({
  vmsLoaded: false,
  coverageUnmarkedOwner: "required",
  loadVms() { this.reportCalls.push(this.globalScopeRequest()); },
});
global.createVmCoverageChartsFeature = () => ({ resizeCoverageReportCharts() {} });
global.createCoverageEditorFeature = () => ({});
global.createOdcrUsageFeature = () => ({
  odcrUsageLoaded: false, loadOdcrUsage() {}, scheduleOdcrUsageChartRender() {},
});

const root = app();
root.reportCalls = [];
root.init();
root._preferenceInitialization.then(() => console.log(JSON.stringify({
  reportCalls: root.reportCalls,
  scopeInventoryError: root.scopeInventoryError,
})));
""", scripts=[
            "js/shared/preference-store.js",
            "js/shared/http.js",
            "js/features/scope.js",
            "js/features/feature-activation.js",
            "app.js",
        ])

        self.assertEqual(
            [{"contextFilters": [{"fieldKey": "deleted_field", "values": ["Old"]}]}],
            result["reportCalls"],
        )
        self.assertEqual("Catalogue unavailable", result["scopeInventoryError"])

    def test_remove_all_global_filters_persists_and_reloads_active_report(self):
        result = self.run_model_scenario("""
const feature = createScopeFeature();
feature.globalScope = {
  subscriptionIds: ["sub-1"], locations: ["westeurope"],
  contextFilters: [{ fieldKey: "environment", values: ["Production"] }],
};
feature.globalScopeDraft = JSON.parse(JSON.stringify(feature.globalScope));
feature.scopeMenuOpen = true;
feature.odcrTab = "usage";
feature.vmsLoaded = true;
feature.persisted = [];
feature.persistGlobalScope = (scope) => feature.persisted.push(JSON.parse(JSON.stringify(scope)));
feature.loadOdcrUsage = async (force) => { feature.reloadForce = force; };
feature.removeAllGlobalScope().then(() => console.log(JSON.stringify({
  scope: feature.globalScope,
  draft: feature.globalScopeDraft,
  persisted: feature.persisted,
  scopeMenuOpen: feature.scopeMenuOpen,
  vmsLoaded: feature.vmsLoaded,
  reloadForce: feature.reloadForce,
})));
""", scripts=["js/shared/http.js", "js/features/scope.js"])

        unrestricted = {"subscriptionIds": None, "locations": None, "contextFilters": []}
        self.assertEqual(unrestricted, result["scope"])
        self.assertEqual(unrestricted, result["draft"])
        self.assertEqual([unrestricted], result["persisted"])
        self.assertFalse(result["scopeMenuOpen"])
        self.assertFalse(result["vmsLoaded"])
        self.assertTrue(result["reloadForce"])

    def test_facets_or_within_and_across(self):
        result = self.run_model_scenario("""
const model = createReportModel({ facetMatchers: {
  subscription: (row, value) => row.subscription === value,
  status: (row, value) => row.status === value,
}});
model.setSourceRecords([
  { id: 1, subscription: "A", status: "Supported" },
  { id: 2, subscription: "B", status: "Supported" },
  { id: 3, subscription: "B", status: "Unknown" },
  { id: 4, subscription: "C", status: "Supported" },
]);
model.applySelection({ facet: "subscription", operation: "replace", values: ["A", "B"] });
const snapshot = model.applySelection({ facet: "status", operation: "replace", value: "Supported" });
console.log(JSON.stringify({
  reference: snapshot.referenceRecords.map((row) => row.id),
  focus: snapshot.focusRecords.map((row) => row.id),
  selections: snapshot.selections,
}));
""")

        self.assertEqual([1, 2, 3, 4], result["reference"])
        self.assertEqual([1, 2], result["focus"])
        self.assertEqual(
            {"subscription": ["A", "B"], "status": ["Supported"]},
            result["selections"],
        )

    def test_compound_selection_publishes_one_revision(self):
        result = self.run_model_scenario("""
const model = createReportModel({ facetMatchers: {
  dimension: (row, value) => row.dimension === value,
  category: (row, value) => row.category === value,
}});
model.setSourceRecords([
  { id: 1, dimension: "A", category: "High" },
  { id: 2, dimension: "A", category: "Low" },
  { id: 3, dimension: "B", category: "High" },
]);
const revisions = [];
model.subscribe((snapshot) => revisions.push(snapshot.revision));
const snapshot = model.applySelection([
  { facet: "dimension", operation: "replace", value: "A" },
  { facet: "category", operation: "replace", value: "High" },
]);
console.log(JSON.stringify({
  revisions,
  revision: snapshot.revision,
  focus: snapshot.focusRecords.map((row) => row.id),
}));
""")

        self.assertEqual([2], result["revisions"])
        self.assertEqual(2, result["revision"])
        self.assertEqual([1], result["focus"])

    def test_population_can_exclude_visual_owned_facets(self):
        result = self.run_model_scenario("""
const model = createReportModel({ facetMatchers: {
  subscription: (row, value) => row.subscription === value,
  status: (row, value) => row.status === value,
}});
model.setSourceRecords([
  { id: 1, subscription: "A", status: "Supported" },
  { id: 2, subscription: "A", status: "Unknown" },
  { id: 3, subscription: "B", status: "Supported" },
]);
model.applySelection([
  { facet: "subscription", operation: "replace", value: "A" },
  { facet: "status", operation: "replace", value: "Supported" },
]);
console.log(JSON.stringify({
  all: model.getSnapshot().focusRecords.map((row) => row.id),
  withoutStatus: model.getPopulationExcluding("status").map((row) => row.id),
  withoutSubscription: model.getPopulationExcluding(["subscription"]).map((row) => row.id),
}));
""")

        self.assertEqual([1], result["all"])
        self.assertEqual([1, 2], result["withoutStatus"])
        self.assertEqual([1, 3], result["withoutSubscription"])

    def test_reference_population_is_stable_across_selection_changes(self):
        result = self.run_model_scenario("""
const records = [
  { id: 1, inPageScope: true, status: "Supported" },
  { id: 2, inPageScope: true, status: "Unknown" },
  { id: 3, inPageScope: false, status: "Supported" },
];
const model = createReportModel({ facetMatchers: {
  status: (row, value) => row.status === value,
}});
model.setSourceRecords(records, (row) => row.inPageScope);
const selected = model.applySelection({ facet: "status", operation: "replace", value: "Supported" });
const cleared = model.clearSelections();
console.log(JSON.stringify({
  selectedReference: selected.referenceRecords.map((row) => row.id),
  selectedFocus: selected.focusRecords.map((row) => row.id),
  clearedReference: cleared.referenceRecords.map((row) => row.id),
  clearedFocus: cleared.focusRecords.map((row) => row.id),
  sourceUnchanged: records.map((row) => row.id),
}));
""")

        self.assertEqual([1, 2], result["selectedReference"])
        self.assertEqual([1], result["selectedFocus"])
        self.assertEqual([1, 2], result["clearedReference"])
        self.assertEqual([1, 2], result["clearedFocus"])
        self.assertEqual([1, 2, 3], result["sourceUnchanged"])

    def test_odcr_association_and_explicit_prerequisite_aggregation(self):
        result = self.run_model_scenario("""
const metadata = testMetadata;
const rows = [
  { id: 1, subscriptionId: "A", odcrCoverage: { decision: "required", priority: "high" },
    reservationStatus: "Allocated, within capacity", ...testPrerequisites("Supported") },
  { id: 2, subscriptionId: "A", odcrCoverage: { decision: "not_required" },
    reservationStatus: "Not associated", ...testPrerequisites("Unsupported", {
      vmSkuSupport: { status: "Failed" }, dedicatedHost: { status: "Unknown" },
    }) },
  { id: 3, subscriptionId: "B", odcrCoverage: null,
    reservationStatus: "Not associated", ...testPrerequisites("Unknown", {
      vmSkuSupport: { status: "Unknown" },
    }) },
  { id: 4, subscriptionId: "B", odcrCoverage: { decision: "required", priority: "low" },
    reservationStatus: "Allocated, within capacity", ...testPrerequisites("Unsupported", {
      vmSkuSupport: { status: "Failed" },
    }) },
];
const view = buildCoverageReportViewModel({
  referenceRows: rows,
  focusRows: [rows[1]],
  metadata,
  groupBy: "subscription",
  groupDescriptor: (row) => ({ key: row.subscriptionId, label: row.subscriptionId, missing: false }),
});
console.log(JSON.stringify({
  associationTotal: view.coverage.total,
  associationRows: view.coverage.rows,
  unassociationTotal: view.unassociation.total,
  prerequisiteTotal: view.prerequisites.total,
  prerequisiteRows: view.prerequisites.rows,
  issues: view.prerequisiteIssues.rows,
}));
""", scripts=["js/features/coverage-report-model.js"])

        self.assertEqual(4, result["associationTotal"]["referenceCount"])
        self.assertEqual(2, result["associationTotal"]["assignedReferenceCount"])
        self.assertEqual(50, result["associationTotal"]["assignedPercent"])
        self.assertIsNone(result["associationTotal"]["reviewReferenceCount"])
        self.assertEqual(2, result["unassociationTotal"]["unassociatedReferenceCount"])
        self.assertEqual(50, result["unassociationTotal"]["unassociatedPercent"])
        self.assertEqual(
          [("A", 1, 2), ("B", 1, 2)],
          sorted(
            (row["key"], row["assignedReferenceCount"], row["referenceCount"])
            for row in result["associationRows"]
          ),
        )
        self.assertEqual(2, result["prerequisiteTotal"]["statuses"]["Unsupported"]["referenceCount"])
        self.assertEqual(1, result["prerequisiteTotal"]["statuses"]["Unknown"]["referenceCount"])
        self.assertEqual(
            [1, 2],
            sorted(row["unsupportedOrUnknownCount"] for row in result["prerequisiteRows"]),
        )
        self.assertEqual(
          [("vmSkuSupport", 3), ("dedicatedHost", 1)],
            [
            (row["key"], row["referenceCount"])
                for row in result["issues"]
            ],
        )
        self.assertNotIn("hibernation", [row["key"] for row in result["issues"]])

    def test_coverage_tiles_use_independent_cross_filtered_populations(self):
        result = self.run_model_scenario("""
const rows = [
  { id: 1, odcrCoverage: { decision: "required", priority: "high" },
    reservationStatus: "Allocated, within capacity", ...testPrerequisites("Supported") },
  { id: 2, odcrCoverage: { decision: "required", priority: "medium" },
    reservationStatus: "Not associated", ...testPrerequisites("Unsupported") },
  { id: 3, odcrCoverage: null,
    reservationStatus: "Not associated", ...testPrerequisites("Unknown") },
];
const view = buildCoverageReportViewModel({
  referenceRows: rows,
  focusRows: [rows[0]],
  metadata: testMetadata,
  visualPopulations: {
    marking: rows.slice(0, 2),
    coverage: rows,
    coverageDetails: [rows[0]],
    prerequisites: rows.slice(0, 2),
    prerequisiteIssues: [rows[1]],
  },
  groupBy: "none",
});
console.log(JSON.stringify({
  focusCount: view.focusedCount,
  markingCount: view.marking.populationCount,
  coverageCount: view.coverage.populationCount,
  detailsCount: view.coverageDetails.populationCount,
  prerequisiteCount: view.prerequisites.populationCount,
  issueCount: view.prerequisiteIssues.populationCount,
  markingTotal: view.marking.total,
  associationTotal: view.coverage.total,
}));
""", scripts=["js/features/coverage-report-model.js"])

        self.assertEqual(1, result["focusCount"])
        self.assertEqual(2, result["markingCount"])
        self.assertEqual(3, result["coverageCount"])
        self.assertEqual(1, result["detailsCount"])
        self.assertEqual(2, result["prerequisiteCount"])
        self.assertEqual(1, result["issueCount"])
        self.assertEqual(2, result["markingTotal"]["markedReferenceCount"])
        self.assertEqual(2, result["markingTotal"]["referenceCount"])
        self.assertEqual(3, result["associationTotal"]["referenceCount"])
        self.assertEqual(1, result["associationTotal"]["assignedReferenceCount"])

    def test_odcr_association_rows_sort_by_percentage(self):
        result = self.run_model_scenario("""
const feature = createVmCoverageFeature();
feature.coverageReportView = { coverage: {
  rows: [
    { key: "a", label: "A", referenceCount: 10, assignedReferenceCount: 8, assignedPercent: 80, reviewReferenceCount: null },
    { key: "b", label: "B", referenceCount: 5, assignedReferenceCount: 4, assignedPercent: 80, reviewReferenceCount: null },
    { key: "c", label: "C", referenceCount: 8, assignedReferenceCount: 2, assignedPercent: 25, reviewReferenceCount: null },
  ],
}, unassociation: {
  rows: [
    { key: "a", label: "A", referenceCount: 10, unassociatedReferenceCount: 2, unassociatedPercent: 20 },
    { key: "b", label: "B", referenceCount: 5, unassociatedReferenceCount: 1, unassociatedPercent: 20 },
    { key: "c", label: "C", referenceCount: 8, unassociatedReferenceCount: 6, unassociatedPercent: 75 },
  ],
} };
const rows = () => feature.coverageSortedRows("coverage").map((row) => row.label);
const percent = rows();
feature.cycleCoverageReportSort("coverage", "review");
const review = rows();
feature.cycleCoverageReportSort("coverage", "label");
const label = rows();
const unassociationPercent = feature.coverageSortedRows("unassociation").map((row) => row.label);
console.log(JSON.stringify({ percent, review, label, unassociationPercent }));
""", scripts=[
      "js/shared/http.js",
      "js/features/vm-coverage.js",
    ])

        self.assertEqual(["A", "B", "C"], result["percent"])
        self.assertEqual(["A", "B", "C"], result["review"])
        self.assertEqual(["C", "B", "A"], result["label"])
        self.assertEqual(["C", "A", "B"], result["unassociationPercent"])

    def test_coverage_progressive_filtering_tracks_latest_visual_context(self):
        result = self.run_model_scenario("""
const feature = createVmCoverageFeature();
feature.coverageReportGroupBy = "location";
feature.vmMetadata = testMetadata;
feature.vmReportBaseRows = [
  { id: 1, location: "A", odcrCoverage: null, reservationStatus: "Allocated, within capacity", ...testPrerequisites("Supported") },
  { id: 2, location: "A", odcrCoverage: null, reservationStatus: "Not associated", ...testPrerequisites("Unsupported") },
  { id: 3, location: "B", odcrCoverage: null, reservationStatus: "Not associated", ...testPrerequisites("Unsupported") },
];
feature.rebuildVmView = function() { this.syncCoverageReportModel(); };
feature.syncCoverageReportModel();
const labels = (rows) => rows.map((row) => row.label);

feature.setCoverageFacet("coverage", "dimension", "location:a");
const afterLocation = {
  coverage: labels(feature.coverageReportView.coverage.rows),
  marking: labels(feature.coverageReportView.marking.rows),
  prerequisites: labels(feature.coverageReportView.prerequisites.rows),
};

feature.setCoverageFacet("prerequisites", "prerequisiteStatus", "Unsupported");
const afterPrerequisite = {
  coverage: labels(feature.coverageReportView.coverage.rows),
  marking: labels(feature.coverageReportView.marking.rows),
  prerequisites: labels(feature.coverageReportView.prerequisites.rows),
};

feature.setCoverageFacet("coverage", "dimension", "location:a", { ctrlKey: true });
const afterControlRemove = {
  selections: feature.coverageFacetSelections,
  context: feature.coverageReportEditingContext,
};

feature.setCoverageFacet("coverage", "dimension", "location:b");
feature.setCoverageFacet("prerequisites", "prerequisiteStatus", "Unsupported");
feature.setCoverageFacet("coverage", "dimension", "location:b");
const afterRestart = {
  selections: feature.coverageFacetSelections,
  context: feature.coverageReportEditingContext,
};

console.log(JSON.stringify({ afterLocation, afterPrerequisite, afterControlRemove, afterRestart }));
""", scripts=[
            "js/shared/http.js",
            "js/shared/resources.js",
            "js/shared/report-model.js",
            "js/features/coverage-report-model.js",
            "js/features/vm-coverage.js",
        ])

        self.assertEqual(["A", "B"], result["afterLocation"]["coverage"])
        self.assertEqual(["A"], result["afterLocation"]["marking"])
        self.assertEqual(["A"], result["afterLocation"]["prerequisites"])
        self.assertEqual(["A"], result["afterPrerequisite"]["coverage"])
        self.assertEqual(["A"], result["afterPrerequisite"]["marking"])
        self.assertEqual(["A"], result["afterPrerequisite"]["prerequisites"])
        self.assertEqual([], result["afterControlRemove"]["selections"]["dimension"])
        self.assertEqual(
            ["Unsupported"],
            result["afterControlRemove"]["selections"]["prerequisiteStatus"],
        )
        self.assertEqual(
            {"visual": "prerequisites", "facets": ["prerequisiteStatus"]},
            result["afterControlRemove"]["context"],
        )
        self.assertEqual({"dimension": ["location:b"]}, result["afterRestart"]["selections"])
        self.assertEqual(
            {"visual": "coverage", "facets": ["dimension"]},
            result["afterRestart"]["context"],
        )

    def test_coverage_category_filters_globally_and_prefilters_block_populations(self):
        result = self.run_model_scenario("""
const feature = createVmCoverageFeature();
feature.coverageReportGroupBy = "none";
feature.vmMetadata = testMetadata;
feature.vmReportBaseRows = [
  { id: 1, odcrCoverage: { decision: "required", priority: "high" }, reservationStatus: "Allocated, within capacity", ...testPrerequisites("Supported") },
  { id: 2, odcrCoverage: { decision: "required", priority: "low" }, reservationStatus: "Not associated", ...testPrerequisites("Unsupported") },
  { id: 3, odcrCoverage: null, reservationStatus: "Not associated", ...testPrerequisites("Unknown") },
  { id: 4, odcrCoverage: { decision: "not_required" }, reservationStatus: "Allocated, within capacity", ...testPrerequisites("Supported") },
  { id: 5, odcrCoverage: { decision: "required", priority: "unexpected" }, reservationStatus: "Not associated", ...testPrerequisites("Unknown") },
];
feature.rebuildVmView = function() { this.syncCoverageReportModel(); };
feature.syncCoverageReportModel();
const initial = {
  focus: feature.coverageReportFocusRows.map((row) => row.id),
  required: feature.coverageReportView.coverage.populationCount,
  notRequired: feature.coverageReportView.unassociation.populationCount,
  categories: feature.coverageCategoryCounts,
};
feature.setCoverageFacet("categories", "coverageCategory", "required:high");
const selected = {
  focus: feature.coverageReportFocusRows.map((row) => row.id),
  required: feature.coverageReportView.coverage.populationCount,
  notRequired: feature.coverageReportView.unassociation.populationCount,
  categories: feature.coverageCategoryCounts,
};
console.log(JSON.stringify({ initial, selected }));
""", scripts=[
            "js/shared/http.js",
            "js/shared/report-model.js",
            "js/features/coverage-report-model.js",
            "js/features/vm-coverage.js",
        ])

        self.assertEqual([1, 2, 3, 4, 5], result["initial"]["focus"])
        self.assertEqual(4, result["initial"]["required"])
        self.assertEqual(1, result["initial"]["notRequired"])
        self.assertEqual({"required:high": 1, "required:medium": 0, "required:low": 1, "required:undefined": 1, "unmarked": 1, "not_required": 1}, result["initial"]["categories"])
        self.assertEqual([1], result["selected"]["focus"])
        self.assertEqual(1, result["selected"]["required"])
        self.assertEqual(0, result["selected"]["notRequired"])
        self.assertEqual(result["initial"]["categories"], result["selected"]["categories"])

    def test_coverage_category_interactions_and_transient_unmarked_ownership(self):
        result = self.run_model_scenario("""
const feature = createVmCoverageFeature();
feature.coverageReportGroupBy = "none";
feature.vmMetadata = testMetadata;
feature.vmReportBaseRows = [
  { id: 1, odcrCoverage: { decision: "required", priority: "high" }, reservationStatus: "Allocated, within capacity", ...testPrerequisites("Supported") },
  { id: 2, odcrCoverage: { decision: "required", priority: "low" }, reservationStatus: "Not associated", ...testPrerequisites("Unsupported") },
  { id: 3, odcrCoverage: null, reservationStatus: "Not associated", ...testPrerequisites("Unknown") },
  { id: 4, odcrCoverage: { decision: "not_required" }, reservationStatus: "Allocated, within capacity", ...testPrerequisites("Supported") },
];
feature.rebuildVmView = function() { this.syncCoverageReportModel(); };
feature.syncCoverageReportModel();

feature.setCoverageFacet("categories", "coverageCategory", "required:high");
feature.setCoverageFacet("categories", "coverageCategory", "not_required", { ctrlKey: true });
const additive = feature.coverageReportFocusRows.map((row) => row.id);
feature.setCoverageFacet("categories", "coverageCategory", "required:low");
const replaced = feature.coverageReportFocusRows.map((row) => row.id);
feature.setCoverageFacet("categories", "coverageCategory", "required:low");
const cleared = feature.coverageReportFocusRows.map((row) => row.id);

feature.setCoverageFacet("categories", "coverageCategory", "unmarked");
feature.moveCoverageUnmarked("not_required");
const moved = {
  owner: feature.coverageUnmarkedOwner,
  selection: feature.coverageFacetSelections.coverageCategory,
  required: feature.coverageReportView.coverage.populationCount,
  notRequired: feature.coverageReportView.unassociation.populationCount,
};
feature.clearCoverageReportSelections();
const ownerAfterReportReset = feature.coverageUnmarkedOwner;
feature.vmFilters = [];
feature.resetLocalVmFilters();
const ownerAfterLocalReset = feature.coverageUnmarkedOwner;
const freshOwner = createVmCoverageFeature().coverageUnmarkedOwner;

console.log(JSON.stringify({
  additive, replaced, cleared, moved, ownerAfterReportReset, ownerAfterLocalReset, freshOwner,
}));
""", scripts=[
            "js/shared/http.js",
            "js/shared/report-model.js",
            "js/features/coverage-report-model.js",
            "js/features/vm-coverage.js",
        ])

        self.assertEqual([1, 4], result["additive"])
        self.assertEqual([2], result["replaced"])
        self.assertEqual([1, 2, 3, 4], result["cleared"])
        self.assertEqual(
            {
                "owner": "not_required",
                "selection": ["unmarked"],
                "required": 0,
                "notRequired": 1,
            },
            result["moved"],
        )
        self.assertEqual("not_required", result["ownerAfterReportReset"])
        self.assertEqual("not_required", result["ownerAfterLocalReset"])
        self.assertEqual("required", result["freshOwner"])


if __name__ == "__main__":
    unittest.main()