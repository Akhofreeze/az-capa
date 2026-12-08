const fs = require("node:fs");

const REFERENCE_TIME = "2026-01-31T12:00:00.000Z";
const RESOURCE_TYPES = [
  "microsoft.compute/virtualmachines",
  "microsoft.compute/virtualmachinescalesets",
  "microsoft.containerservice/managedclusters/agentpools",
];
const REQUIREMENTS = [
  { key: "regularPriority", label: "Not an Azure Spot instance", failureReason: "Spot VMs aren't supported by on-demand capacity reservations." },
  { key: "dedicatedHost", label: "No dedicated host", failureReason: "VMs deployed on Azure Dedicated Hosts aren't supported by ODCR." },
  { key: "availabilitySet", label: "No availability set", failureReason: "Availability sets aren't supported by ODCR. The VM's update-domain placement is inherited from this availability set and isn't reported as a separate failure." },
  { key: "proximityPlacementGroup", label: "No proximity placement group", failureReason: "Proximity placement groups are an unsupported ODCR deployment constraint." },
  { key: "ultraDisk", label: "Ultra Disk capability disabled", failureReason: "Ultra capability is enabled and is not supported by ODCR." },
  { key: "legacyVMNVA", label: "Eligible for the ODCR capacity SLA (no LegacyVMNVA tag)", failureReason: "The ODCR SLA doesn't apply to deployments using the LegacyVMNVA tag." },
  { key: "vmssPlacementModel", label: "VMSS placement model" },
  { key: "vmSkuSupport", label: "VM SKU supports ODCR", failureReason: "This VM SKU doesn't support on-demand capacity reservations in this region." },
  { key: "hibernation", label: "Hibernation capability disabled", failureReason: "Hibernation capability is enabled. Azure does not support associating this VM with a capacity reservation group." },
].map((definition) => ({
  ...definition,
  applicableResourceTypes: ["availabilitySet", "hibernation"].includes(definition.key)
    ? RESOURCE_TYPES.slice(0, 1)
    : definition.key === "vmssPlacementModel" ? RESOURCE_TYPES.slice(1) : [...RESOURCE_TYPES],
}));

function prerequisites(resourceType, overrides = {}) {
  const results = REQUIREMENTS.map((definition) => ({
    key: definition.key,
    status: definition.applicableResourceTypes.includes(resourceType) ? "Passed" : "Not applicable",
    ...overrides[definition.key],
  }));
  return {
    odcrRequirements: results,
    odcrSupportabilityStatus: results.some((result) => result.status === "Failed") ? "Unsupported"
      : results.some((result) => result.status === "Unknown") ? "Unknown" : "Supported",
  };
}

function aggregatePrerequisites(resourceType, scenario) {
  if (resourceType === RESOURCE_TYPES[2] && scenario === 4) {
    return prerequisites(resourceType, Object.fromEntries(
      REQUIREMENTS.filter((definition) => definition.applicableResourceTypes.includes(resourceType))
        .map((definition) => [definition.key, {
          status: "Unknown",
          reason: "No backing VMSS model matched the synthetic pool's usable ownership inputs.",
        }])
    ));
  }
  if (scenario % 3 === 1 || resourceType === RESOURCE_TYPES[2] && scenario === 5) {
    return prerequisites(resourceType, {
      legacyVMNVA: { status: "Failed", reason: "The synthetic backing model has a LegacyVMNVA tag key (its value is irrelevant to SLA eligibility)." },
    });
  }
  if (scenario % 3 === 2) {
    return prerequisites(resourceType, {
      vmssPlacementModel: {
        status: "Unknown", observedValue: "platformFaultDomainCount: 2",
        reason: "The synthetic model has two fault domains without verified series-specific support.",
      },
    });
  }
  return prerequisites(resourceType, {
    ultraDisk: { status: "Passed", observedValue: "Disabled (assumed)", reason: "The optional Ultra capability property was omitted on the readable synthetic sources; treated as disabled under the reporting policy." },
  });
}

function unusedHoursForDay(day, seed, deleted) {
  if (deleted) return day >= 15 + Math.floor(seed / 3) * 2 ? 0 : 4 + (day * 3 + seed) % 17;
  const scenario = ["efficient", "persistent", "reduced", "recent", "intermittent", "growing"][seed % 6];
  switch (scenario) {
    case "efficient":
      return (day + seed) % (5 + seed % 4) === 0 ? 0.25 * (1 + Math.floor(seed / 6)) : 0;
    case "persistent":
      return 18 + (day * 5 + seed * 3) % 7;
    case "reduced":
      return day < 14 + Math.floor(seed / 6) * 3 ? 18 + (day + seed) % 7 : ((day + seed) % 5) * 0.25;
    case "recent":
      return day < 10 + seed % 8 ? 0 : 7 + (day * 3 + seed) % 16;
    case "intermittent":
      return (day + seed * 3) % 7 < 2 ? 10 + (day + seed) % 12 : ((day + seed) % 4) * 0.5;
    default:
      return Math.min(24, Math.max(0, day - (4 + seed % 5)) * 0.75 + ((day + seed) % 4) * 0.25);
  }
}

function coverageDecision(decision, priority = null) {
  return decision ? {
    decision, priority,
    note: decision === "required" ? "Synthetic workload: review coverage before the next release." : "Synthetic non-critical workload.",
    updatedAt: "2026-01-29T12:00:00.000Z",
    updatedBy: { tenantId: "demo", objectId: "demo-editor", displayName: "Demo editor" },
  } : null;
}

function generateFixtures() {
  const subscriptions = [
    { id: "00000000-0000-4000-8000-000000000001", name: "Demo - Retail", businessContext: { business_unit: "Retail", environment: "Production" } },
    { id: "00000000-0000-4000-8000-000000000002", name: "Demo - Platform", businessContext: { business_unit: "Platform", environment: "Production" } },
    { id: "00000000-0000-4000-8000-000000000003", name: "Demo - Sandbox", businessContext: { business_unit: null, environment: "Development" } },
  ];
  const locations = [
    { id: "westeurope", name: "West Europe" },
    { id: "eastus", name: "East US" },
  ];
  const metadata = {
    referenceData: {},
    businessContext: { fields: { business_unit: "Business Unit", environment: "Environment" } },
  };
  const dates = Array.from({ length: 30 }, (_, index) =>
    new Date(Date.UTC(2026, 0, index + 1)).toISOString().slice(0, 10)
  );
  const groups = [];
  const reservations = [];
  const resources = [];
  for (const [subscriptionIndex, subscription] of subscriptions.entries()) {
    for (const [locationIndex, location] of locations.entries()) {
      const resourceGroup = `rg-demo-${subscriptionIndex + 1}-${location.id}`;
      const groupName = `crg-demo-${subscriptionIndex + 1}-${location.id}`;
      const groupId = `/subscriptions/${subscription.id}/resourcegroups/${resourceGroup}/providers/microsoft.compute/capacityreservationgroups/${groupName}`;
      const common = {
        subscriptionId: subscription.id, subscriptionName: subscription.name,
        resourceGroup, location: location.id, locationDisplayName: location.name,
        businessContext: { ...subscription.businessContext },
      };
      const constrained = (subscriptionIndex + locationIndex) % 2 === 1;
      const allocatedStatus = constrained ? "Allocated, overallocated" : "Allocated, within capacity";
      const statuses = [
        allocatedStatus, constrained ? "Associated, no capacity" : "Associated, capacity available",
        "Associated, capacity fully used", allocatedStatus, "Allocated, within capacity",
        "Configuration issue", "Not associated",
      ];
      groups.push({
        ...common, id: groupId, name: groupName,
        resourceType: "microsoft.compute/capacityreservationgroups",
        deploymentType: locationIndex === 0 ? "Zonal" : "Regional", resourceExists: true,
      });
      for (let index = 0; index < 4; index += 1) {
        const name = `cr-demo-${index + 1}`;
        const deleted = index === 3;
        const seed = (subscriptionIndex * locations.length + locationIndex) * 3 + (deleted ? 0 : index);
        const unusedHours = dates.map((_, day) => unusedHoursForDay(day, seed, deleted));
        const hourlyRate = [0.125, 0.25, 0.5, 0.25][index];
        const unusedCost = unusedHours.map((hours) => hours * hourlyRate);
        const rolling = {};
        for (const [prefix, days] of [["lastDay", 1], ["last7Days", 7], ["last30Days", 30]]) {
          rolling[`${prefix}UnusedHours`] = unusedHours.slice(-days).reduce((sum, value) => sum + value, 0);
          rolling[`${prefix}UnusedCost`] = unusedCost.slice(-days).reduce((sum, value) => sum + value, 0);
        }
        reservations.push({
          ...common, id: `${groupId}/capacityreservations/${name}`, name,
          resourceType: "microsoft.compute/capacityreservationgroups/capacityreservations",
          capacityReservationGroupId: groupId, capacityReservationGroupName: groupName,
          logicalZone: !deleted && locationIndex === 0 ? String(index + 1) : null,
          physicalZone: !deleted && locationIndex === 0 ? String((index + subscriptionIndex + 1) % 3 + 1) : null,
          vmSize: deleted ? null : ["Standard_D2s_v5", "Standard_D4s_v5", "Standard_E4s_v5"][index],
          reservedQuantity: deleted ? null : index === 0 ? (constrained ? 1 : 2) : index === 1 ? (constrained ? 0 : 1) : 1,
          resourceExists: !deleted,
          unusedHours, unusedCost, ...rolling,
        });
      }
      for (let index = 0; index < 7; index += 1) {
        const name = `vm-demo-${subscriptionIndex + 1}-${location.id}-${index + 1}`;
        const associated = index !== 6;
        const matched = index < 5;
        const reservationIndex = [0, 1, 2, 0, 2, 1, 0][index];
        const reservation = reservations[reservations.length - 4 + reservationIndex];
        const requirement = index === 4
          ? { vmSkuSupport: { status: "Unknown", reason: "Synthetic SKU reference is unavailable for this VM." } }
          : index === 5
            ? { regularPriority: { status: "Failed", observedValue: "Spot" } }
            : { hibernation: { status: "Passed", observedValue: "Disabled (assumed)", reason: "The optional VM hibernation capability property was omitted; treated as disabled under the reporting policy." } };
        const decision = ["required", "required", "required", "not_required", null, "not_required", null][index];
        resources.push({
          ...common, id: `/subscriptions/${subscription.id}/resourcegroups/${resourceGroup}/providers/microsoft.compute/virtualmachines/${name}`,
          resourceType: "microsoft.compute/virtualmachines", name,
          vmSize: reservation.vmSize, logicalZones: reservation.logicalZone ? [reservation.logicalZone] : [],
          physicalZones: reservation.physicalZone ? [reservation.physicalZone] : [],
          typeDetails: { isVmssFlexible: index === 2 }, powerState: index === 1 || index === 2 ? "VM deallocated" : "VM running",
          reservationStatus: statuses[index],
          capacityReservationGroupId: associated ? groupId : null,
          capacityReservationGroupName: associated ? groupName : null,
          matchingCapacityReservationId: matched ? reservation.id : null,
          matchingCapacityReservationName: matched ? reservation.name : null,
          reservationCapacity: matched ? reservation.reservedQuantity : null,
          reservationAssociatedCount: matched ? [2, 1, 2][reservationIndex] : null,
          reservationAllocatedCount: matched ? [2, 0, 1][reservationIndex] : null,
          isCapacityReservationAllocated: matched ? [0, 3, 4].includes(index) : null,
          ...prerequisites(RESOURCE_TYPES[0], requirement),
          odcrCoverage: coverageDecision(decision, decision === "required" ? ["high", "medium", "low"][index] : null),
        });
      }
      const logicalZones = locationIndex === 0 ? ["1", "2", "3"] : [];
      const aggregate = {
        ...common, logicalZones,
        physicalZones: logicalZones.map((zone) => String((Number(zone) + subscriptionIndex) % 3 + 1)),
        vmSize: "Standard_D4s_v5", powerState: null,
        matchingCapacityReservationId: null, matchingCapacityReservationName: null,
        reservationStatus: null, reservationCapacity: null,
        reservationAssociatedCount: null, reservationAllocatedCount: null,
        isCapacityReservationAllocated: null,
      };
      const vmssName = `vmss-demo-${subscriptionIndex + 1}-${location.id}`;
      const vmssAssociated = subscriptionIndex !== 1;
      resources.push({
        ...aggregate,
        id: `/subscriptions/${subscription.id}/resourcegroups/${resourceGroup}/providers/microsoft.compute/virtualmachinescalesets/${vmssName}`,
        resourceType: "microsoft.compute/virtualmachinescalesets", name: vmssName,
        capacityReservationGroupId: vmssAssociated ? groupId : null,
        capacityReservationGroupName: vmssAssociated ? groupName : null,
        typeDetails: { desiredInstanceCount: (subscriptionIndex + locationIndex) % 3 === 0 ? 0 : 3 + subscriptionIndex },
        ...aggregatePrerequisites(RESOURCE_TYPES[1], subscriptionIndex * locations.length + locationIndex),
        odcrCoverage: coverageDecision(["required", "not_required", null][subscriptionIndex], subscriptionIndex === 0 ? "high" : null),
      });

      const clusterName = `aks-demo-${subscriptionIndex + 1}-${location.id}`;
      const clusterId = `/subscriptions/${subscription.id}/resourcegroups/${resourceGroup}/providers/microsoft.containerservice/managedclusters/${clusterName}`;
      const poolName = locationIndex === 0 ? "system" : "user";
      const scenario = subscriptionIndex * locations.length + locationIndex;
      const poolAssociated = ![1, 5].includes(scenario);
      const typeDetails = {
        clusterId, clusterName, nodeResourceGroup: `rg-nodes-demo-${subscriptionIndex + 1}-${location.id}`,
        desiredInstanceCount: locationIndex === 0 ? 3 : subscriptionIndex === 2 ? 0 : 2 + subscriptionIndex,
      };
      if (scenario !== 4) {
        const backingGroup = scenario === 3
          ? groups.find((group) => group.subscriptionId === subscription.id && group.location !== location.id)
          : groups[groups.length - 1];
        const backingAssociated = ![2, 5].includes(scenario);
        typeDetails.backingVmssName = `aks-${poolName}-${subscriptionIndex + 1}-${location.id}-vmss`;
        typeDetails.backingVmssCapacityReservationGroupId = backingAssociated ? backingGroup.id : null;
        typeDetails.backingVmssCapacityReservationGroupName = backingAssociated ? backingGroup.name : null;
      }
      resources.push({
        ...aggregate, id: `${clusterId}/agentpools/${poolName}`,
        resourceType: "microsoft.containerservice/managedclusters/agentpools", name: poolName,
        capacityReservationGroupId: poolAssociated ? groupId : null,
        capacityReservationGroupName: poolAssociated ? groupName : null,
        typeDetails, ...aggregatePrerequisites(RESOURCE_TYPES[2], scenario),
        odcrCoverage: coverageDecision(locationIndex === 0 ? "required" : null, locationIndex === 0 ? "medium" : null),
      });
    }
  }
  return {
    referenceTime: REFERENCE_TIME, subscriptions, locations,
    coverage: {
      metadata: { ...metadata, schemaVersion: 4, odcrRequirements: { definitions: REQUIREMENTS } },
      value: resources,
    },
    usage: {
      schemaVersion: 2,
      metadata: {
        ...metadata, schemaVersion: 1,
        usage: { currency: "USD", dates, coverageStart: dates[0], coverageEnd: dates.at(-1), finalizationLagDays: 1, isAvailable: true },
      },
      capacityReservationGroups: groups, capacityReservations: reservations,
    },
  };
}

if (require.main === module) {
  if (process.argv.length !== 3) throw new Error("Usage: node generate-fixtures.js <output.json>");
  fs.writeFileSync(process.argv[2], `${JSON.stringify(generateFixtures(), null, 2)}\n`);
}

module.exports = { generateFixtures };
