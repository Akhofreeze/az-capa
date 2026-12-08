const COVERAGE_PREREQUISITE_STATUSES = Object.freeze(["Supported", "Unsupported", "Unknown"]);
const COVERAGE_REQUIRED_PRIORITIES = Object.freeze(["high", "medium", "low"]);
const COVERAGE_REQUIRED_CATEGORY_VALUES = Object.freeze([
  ...COVERAGE_REQUIRED_PRIORITIES.map((priority) => `required:${priority}`),
  "required:undefined",
]);
const COVERAGE_REQUIREMENT_KEYS = Object.freeze([
  "regularPriority", "dedicatedHost", "availabilitySet", "proximityPlacementGroup",
  "ultraDisk", "legacyVMNVA", "vmssPlacementModel", "vmSkuSupport", "hibernation",
]);
const COVERAGE_PREREQUISITE_RESOURCE_TYPES = Object.freeze([
  "microsoft.compute/virtualmachines",
  "microsoft.compute/virtualmachinescalesets",
  "microsoft.containerservice/managedclusters/agentpools",
]);

function coverageReportPrerequisites(row, metadata) {
  const defect = (message) => {
    throw new Error(`ODCR prerequisite contract error: ${message}`);
  };
  if (!row) return defect("missing resource");
  const type = row.resourceType;
  if (!COVERAGE_PREREQUISITE_RESOURCE_TYPES.includes(type)) {
    return defect("unrecognized resource type");
  }
  if (row.odcrRequirements === null && row.odcrSupportabilityStatus === null) {
    return { status: null, requirements: null };
  }
  const contract = metadata && metadata.odcrRequirements;
  const definitions = contract && contract.definitions;
  if (!contract || Object.hasOwn(contract, "defaultStatus")
      || Object.hasOwn(contract, "defaultStatusByResourceType")
      || !Array.isArray(definitions) || definitions.length !== COVERAGE_REQUIREMENT_KEYS.length) {
    return defect("expected nine definitions with explicit applicability and no defaults");
  }
  for (const [index, key] of COVERAGE_REQUIREMENT_KEYS.entries()) {
    const definition = definitions[index];
    if (!definition || definition.key !== key) return defect("invalid definition order or keys");
    const expectedTypes = key === "availabilitySet" || key === "hibernation"
      ? COVERAGE_PREREQUISITE_RESOURCE_TYPES.slice(0, 1)
      : key === "vmssPlacementModel" ? COVERAGE_PREREQUISITE_RESOURCE_TYPES.slice(1)
        : COVERAGE_PREREQUISITE_RESOURCE_TYPES;
    const declared = definition.applicableResourceTypes;
    if (!Array.isArray(declared) || declared.length !== expectedTypes.length
        || new Set(declared).size !== declared.length
        || expectedTypes.some((value) => !declared.includes(value))) {
      return defect(`invalid applicability for ${key}`);
    }
  }
  const results = row.odcrRequirements;
  if (!Array.isArray(results) || results.length !== definitions.length) {
    return defect("missing or unexpected results; expected nine explicit results");
  }
  const requirements = definitions.map((definition, index) => {
    const result = results[index];
    if (!result || result.key !== definition.key) {
      return defect("missing, duplicate, unexpected or out-of-order result keys");
    }
    if (!["Passed", "Failed", "Unknown", "Not applicable"].includes(result.status)) {
      return defect(`invalid status for ${result.key}`);
    }
    const applicable = definition.applicableResourceTypes.includes(type);
    if (applicable === (result.status === "Not applicable")) {
      return defect(`result inconsistent with applicability for ${result.key}`);
    }
    return {
      ...definition, ...result,
      reason: result.reason || (result.status === "Failed" ? definition.failureReason : null),
    };
  }).filter((result) => result.status !== "Not applicable");
  const status = requirements.some((result) => result.status === "Failed") ? "Unsupported"
    : requirements.some((result) => result.status === "Unknown") ? "Unknown" : "Supported";
  if (row.odcrSupportabilityStatus !== status) {
    return defect("overall status is inconsistent with explicit results");
  }
  return { status, requirements };
}

function coverageReportCategoryKey(row) {
  const coverage = row && row.odcrCoverage;
  if (!coverage || !coverage.decision) return "unmarked";
  if (coverage.decision !== "required") return coverage.decision;
  return COVERAGE_REQUIRED_PRIORITIES.includes(coverage.priority)
    ? `required:${coverage.priority}`
    : "required:undefined";
}

function coverageReportCategoryValues(unmarkedOwner = "required") {
  const required = [...COVERAGE_REQUIRED_CATEGORY_VALUES];
  const notRequired = ["not_required"];
  (unmarkedOwner === "not_required" ? notRequired : required).push("unmarked");
  return { required, notRequired };
}

function coverageReportBlockPopulation(rows, block, unmarkedOwner = "required") {
  const categories = coverageReportCategoryValues(unmarkedOwner);
  const ownedCategories = new Set(block === "not_required" ? categories.notRequired : categories.required);
  return rows.filter((row) => ownedCategories.has(coverageReportCategoryKey(row)));
}

function coverageReportAssociation(row) {
  if (!row || row.reservationStatus == null) return "not_evaluated";
  return row.reservationStatus !== "Not associated" ? "assigned" : "not_associated";
}

function coverageReportRequirementStatus(row, requirementKey, metadata) {
  const { requirements } = coverageReportPrerequisites(row, metadata);
  if (requirements === null) return null;
  if (!COVERAGE_REQUIREMENT_KEYS.includes(requirementKey)) {
    throw new Error(`ODCR prerequisite contract error: unexpected requirement ${requirementKey}`);
  }
  return row.odcrRequirements.find((result) => result.key === requirementKey).status;
}

function coverageReportPercentage(numerator, denominator) {
  return denominator ? numerator * 100 / denominator : null;
}

function coverageReportCount(rows, predicate) {
  return rows.filter(predicate).length;
}

function coverageReportGroups(rows, groupBy, groupDescriptor) {
  if (groupBy === "none") {
    return [{ key: "total", label: "Total", missing: false, rows: [...rows] }];
  }
  const groups = new Map();
  for (const row of rows) {
    const descriptor = groupDescriptor(row, groupBy);
    const group = groups.get(descriptor.key) || { ...descriptor, rows: [] };
    group.rows.push(row);
    groups.set(descriptor.key, group);
  }
  return [...groups.values()].sort((left, right) => {
    if (left.missing !== right.missing) return left.missing ? 1 : -1;
    return left.label.localeCompare(right.label, undefined, { sensitivity: "base", numeric: true });
  });
}

function buildCoverageMarkingRows(groups) {
  return groups.map((group) => {
    const marked = coverageReportCount(group.rows, (row) =>
      ["required", "not_required"].includes(row && row.odcrCoverage && row.odcrCoverage.decision)
    );
    return {
      key: group.key,
      label: group.label,
      missing: group.missing,
      referenceCount: group.rows.length,
      markedReferenceCount: marked,
      markedPercent: coverageReportPercentage(marked, group.rows.length),
    };
  }).sort((left, right) =>
    (right.markedPercent ?? -1) - (left.markedPercent ?? -1)
      || left.label.localeCompare(right.label)
  );
}

function buildCoverageAssociationRows(groups) {
  return groups.map((group) => {
    const evaluated = coverageReportCount(group.rows, (row) => row.reservationStatus != null);
    const assigned = coverageReportCount(group.rows, (row) =>
      coverageReportAssociation(row) === "assigned"
    );
    return {
      key: group.key,
      label: group.label,
      missing: group.missing,
      referenceCount: group.rows.length,
      evaluatedReferenceCount: evaluated,
      notEvaluatedReferenceCount: group.rows.length - evaluated,
      assignedReferenceCount: assigned,
      assignedPercent: coverageReportPercentage(assigned, evaluated),
      reviewReferenceCount: null,
    };
  });
}

function buildCoverageUnassociationRows(groups) {
  return groups.map((group) => {
    const evaluated = coverageReportCount(group.rows, (row) => row.reservationStatus != null);
    const unassociated = coverageReportCount(group.rows, (row) =>
      coverageReportAssociation(row) === "not_associated"
    );
    return {
      key: group.key,
      label: group.label,
      missing: group.missing,
      referenceCount: group.rows.length,
      evaluatedReferenceCount: evaluated,
      notEvaluatedReferenceCount: group.rows.length - evaluated,
      unassociatedReferenceCount: unassociated,
      unassociatedPercent: coverageReportPercentage(unassociated, evaluated),
    };
  });
}

function buildCoverageDetails(rows) {
  const statuses = new Set(rows.map((row) => row.reservationStatus ?? "not_evaluated"));
  return [...statuses].map((status) => {
    const count = coverageReportCount(rows, (row) =>
      (row.reservationStatus ?? "not_evaluated") === status
    );
    return {
      key: status,
      label: status === "not_evaluated" ? "Not evaluated" : status,
      referenceCount: count,
      percent: coverageReportPercentage(count, rows.length),
    };
  }).sort((left, right) =>
    right.referenceCount - left.referenceCount || left.label.localeCompare(right.label)
  );
}

function buildCoveragePrerequisiteRows(groups) {
  return groups.map((group) => {
    const evaluated = coverageReportCount(group.rows, (row) => row.odcrSupportabilityStatus != null);
    const statuses = {};
    for (const status of COVERAGE_PREREQUISITE_STATUSES) {
      const count = coverageReportCount(group.rows, (row) =>
        row.odcrSupportabilityStatus === status
      );
      statuses[status] = {
        referenceCount: count,
        percent: coverageReportPercentage(count, evaluated),
      };
    }
    return {
      key: group.key,
      label: group.label,
      missing: group.missing,
      referenceCount: group.rows.length,
      evaluatedReferenceCount: evaluated,
      notEvaluatedReferenceCount: group.rows.length - evaluated,
      unsupportedOrUnknownCount:
        statuses.Unsupported.referenceCount + statuses.Unknown.referenceCount,
      fullySupported: evaluated === group.rows.length
        && statuses.Unsupported.referenceCount === 0 && statuses.Unknown.referenceCount === 0,
      statuses,
    };
  }).sort((left, right) =>
    right.statuses.Unsupported.referenceCount - left.statuses.Unsupported.referenceCount
      || right.statuses.Unknown.referenceCount - left.statuses.Unknown.referenceCount
      || left.label.localeCompare(right.label)
  );
}

function buildCoveragePrerequisiteIssues(rows, metadata) {
  const definitions = metadata && metadata.odcrRequirements && metadata.odcrRequirements.definitions || [];
  return definitions.map((definition) => {
    const count = coverageReportCount(rows, (row) =>
      ["Failed", "Unknown"].includes(coverageReportRequirementStatus(row, definition.key, metadata))
    );
    return {
      key: definition.key,
      label: definition.label || definition.key,
      referenceCount: count,
    };
  }).filter((row) => row.referenceCount > 0).sort((left, right) =>
    right.referenceCount - left.referenceCount || left.label.localeCompare(right.label)
  );
}

function buildCoverageReportViewModel({
  referenceRows = [],
  focusRows = referenceRows,
  visualPopulations = null,
  metadata = null,
  groupBy = "subscription",
  groupDescriptor,
}) {
  referenceRows.forEach((row) => coverageReportPrerequisites(row, metadata));
  if (groupBy !== "none" && typeof groupDescriptor !== "function") {
    throw new Error("Coverage report grouping requires a group descriptor");
  }
  const populations = {
    marking: visualPopulations && visualPopulations.marking || referenceRows,
    coverage: visualPopulations && visualPopulations.coverage || referenceRows,
    unassociation: visualPopulations && visualPopulations.unassociation || referenceRows,
    coverageDetails: visualPopulations && visualPopulations.coverageDetails || referenceRows,
    prerequisites: visualPopulations && visualPopulations.prerequisites || referenceRows,
    prerequisiteIssues: visualPopulations && visualPopulations.prerequisiteIssues || referenceRows,
  };
  for (const rows of Object.values(populations)) {
    rows.forEach((row) => coverageReportPrerequisites(row, metadata));
  }
  const markingGroups = coverageReportGroups(populations.marking, groupBy, groupDescriptor);
  const coverageGroups = coverageReportGroups(populations.coverage, groupBy, groupDescriptor);
  const unassociationGroups = coverageReportGroups(populations.unassociation, groupBy, groupDescriptor);
  const prerequisiteGroups = coverageReportGroups(populations.prerequisites, groupBy, groupDescriptor);
  return Object.freeze({
    referenceCount: referenceRows.length,
    focusedCount: focusRows.length,
    marking: Object.freeze({
      rows: buildCoverageMarkingRows(markingGroups),
      total: buildCoverageMarkingRows([{
        key: "total",
        label: "Total",
        missing: false,
        rows: populations.marking,
      }])[0],
      populationCount: populations.marking.length,
    }),
    coverage: Object.freeze({
      rows: buildCoverageAssociationRows(coverageGroups),
      total: buildCoverageAssociationRows([{
        key: "total",
        label: "Total",
        missing: false,
        rows: populations.coverage,
      }])[0],
      populationCount: populations.coverage.length,
    }),
    unassociation: Object.freeze({
      rows: buildCoverageUnassociationRows(unassociationGroups),
      total: buildCoverageUnassociationRows([{
        key: "total",
        label: "Total",
        missing: false,
        rows: populations.unassociation,
      }])[0],
      populationCount: populations.unassociation.length,
    }),
    coverageDetails: Object.freeze({
      rows: buildCoverageDetails(populations.coverageDetails),
      populationCount: populations.coverageDetails.length,
    }),
    prerequisites: Object.freeze({
      statuses: COVERAGE_PREREQUISITE_STATUSES,
      rows: buildCoveragePrerequisiteRows(prerequisiteGroups),
      total: buildCoveragePrerequisiteRows([
        { key: "total", label: "Total", missing: false, rows: populations.prerequisites },
      ])[0],
      populationCount: populations.prerequisites.length,
    }),
    prerequisiteIssues: Object.freeze({
      rows: buildCoveragePrerequisiteIssues(
        populations.prerequisiteIssues,
        metadata,
      ),
      populationCount: populations.prerequisiteIssues.length,
    }),
  });
}

function createCoverageReportFacetMatchers({ groupDescriptor, metadata }) {
  return {
    dimension: (row, value) => groupDescriptor(row).key === value,
    coverageCategory: (row, value) => coverageReportCategoryKey(row) === value,
    marking: (row, value) => {
      const marked = coverageReportCategoryKey(row) !== "unmarked";
      return value === "marked" ? marked : value === "unmarked" && !marked;
    },
    association: (row, value) => coverageReportAssociation(row) === value,
    reservationStatus: (row, value) => value === "not_evaluated"
      ? row.reservationStatus == null : row.reservationStatus === value,
    prerequisiteStatus: (row, value) =>
      coverageReportPrerequisites(row, metadata).status === (value === "not_evaluated" ? null : value),
    prerequisiteIssue: (row, value) => ["Failed", "Unknown"].includes(
      coverageReportRequirementStatus(row, value, metadata)
    ),
  };
}
