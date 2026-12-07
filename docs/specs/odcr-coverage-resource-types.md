# ODCR Coverage: Uniform VMSS and AKS node pools

## Status

Implementation specification, finalized for iteration one on 2026-12-07.
Iteration one is implemented with schema 4 and coordinated API/frontend consumers.
Existing VM evaluation remains unchanged; aggregate evaluation is explicitly
outside iteration one. No dual-schema compatibility layer is provided.

Original-tenant discovery and the approved test-tenant lab were completed on
2026-12-04. No application code was changed. All billable lab resources were
removed; execution and cleanup evidence is recorded in the validation plan.

This extends [ODCR Coverage Report](odcr-coverage-report.md) and
[ODCR coverage decisions](odcr-coverage-decisions.md), preserving their existing
VM behavior under the aligned mixed-resource contract.

The [Azure validation plan](../planning/odcr-coverage-resource-validation.md)
defines controlled creation/update experiments for the unresolved properties.
It includes a documentation cross-check: the cluster-create CRG option targets
the initial system pool, while new-pool association and preview existing-pool
association have separate supported paths. Tested supported paths retain the
AKS property; the original missing-property cause remains unresolved.

## Requested outcome

- Add Uniform VM scale sets and AKS node pools to ODCR Coverage.
- Identify an AKS pool as **cluster name / node pool name**.
- Give VMs, Uniform VMSS, and AKS pools distinct resource-type icons.
- Never show an AKS pool and its backing VMSS as separate coverage resources.
- Add a local resource-type filter.
- Support the same coverage decision, priority, note, and latest-editor audit
  for all three resource kinds.
- Include the new resources in the coverage dashboard/report calculations.
- Count one VMSS or one AKS pool as **one resource**, including when scaled to
  zero. Instance/node counts are operational details, not report weights.
- Keep manual decisions, configuration prerequisites, CRG association, and
  actual reserved-capacity allocation separate.

In this specification, "dashboard" means the report tiles above the Coverage table.
ODCR Usage billing/utilization and Allocation Events are not being redesigned.

## Original-tenant read-only discovery

### Method and visibility boundary

Queried all **1,824 enabled subscriptions** available to the connected Azure CLI
identity in its current tenant. These are identity-visible results, not a claim
of visibility into every resource in the organization. The tagged local settings
file has no explicit subscription, management-group, or location restriction;
this discovery did not resolve the application's persisted App Scope.

The Azure extension tool connection was unavailable, so discovery used Azure CLI
authentication, Resource Graph REST, and ARM GET requests. Tokens were held in
memory and were not saved in the evidence or this document.

Successful ARG requests used:

```http
POST https://management.azure.com/providers/Microsoft.ResourceGraph/resources?api-version=2022-10-01
```

Subscriptions were explicit, sorted, disjoint batches of 500, 500, 500, and 324.
Each response was checked for truncation and continuation tokens. All successful
inventory batches fit within 1,000 result rows. An initial unscoped CLI query
hit ARG's subscription limit; its output was discarded. Counts below come from
the explicit REST batches, not that initial query.

Only read queries and GETs were performed. Tenant-specific IDs and detailed
inventory evidence are retained in session-local research output rather than
embedded in the repository specification.

### Inventory observed

| Inventory | Count |
| --- | ---: |
| Uniform VMSS | 445 |
| Flexible VMSS parents, excluded from this extension | 1 |
| AKS clusters | 188 |
| AKS pools expanded from cluster `agentPoolProfiles` | 400 |
| Separate `Microsoft.ContainerService/managedClusters/agentPools` ARG rows | 0 |
| Capacity reservation groups | 425 |
| Uniform VMSS with a nonempty model CRG link | 3 |
| AKS profiles with a nonempty `capacityReservationGroupID` | 0 |
| AKS pools reporting a desired count of zero | 26 |

All 400 observed pools have `type: VirtualMachineScaleSets`. All 400 matched a
Uniform VMSS uniquely using subscription, the cluster's `nodeResourceGroup`,
and the VMSS `aks-managed-poolName` tag. No ambiguous ownership matches were
observed. The joined query below returned **445 rows / 445 unique canonical
IDs**: **400 AKS pools + 45 non-AKS Uniform VMSS**.

All three CRG-linked VMSS belong to one AKS cluster and reference the same CRG.
No CRG-linked non-AKS Uniform VMSS was found in the accessible inventory.
Anonymized examples:

| Pool | Role | VM size | Desired / listed instances | Zones | Reservation evidence |
| --- | --- | --- | ---: | --- | --- |
| A | User | `Standard_D4als_v6` | 3 / 3 | 1, 2, 3 | Three reservations, each capacity 1; three allocated instances |
| B | System | `Standard_D4s_v6` | 3 / 3 | 1, 2, 3 | Three reservations, each capacity 1; three allocated instances |
| C | User | `Standard_D32as_v6` | 6 / 6 | 1, 2, 3 | Three reservations, each capacity 2; six allocated instances |

These are **three coverage resources**, not twelve and not six.

### CRG property locations

| Resource / source | Property | Discovery result |
| --- | --- | --- |
| Existing VM ARG row | `properties.capacityReservation.capacityReservationGroup.id` | Current application query |
| Uniform VMSS ARG / ARM model | `properties.virtualMachineProfile.capacityReservation.capacityReservationGroup.id` | Present on all three linked VMSS |
| AKS cluster ARG profile | `properties.agentPoolProfiles[].capacityReservationGroupID` | Absent from all 400 observed profiles |
| AKS agent pool ARM GET | `properties.capacityReservationGroupID` | Documented field; absent on the three inspected pools |
| Uniform VMSS instance ARM GET/list | `properties.capacityReservation.capacityReservationGroup.id` | Present on all twelve inspected instances |

**Important:** an absent AKS profile CRG field does not prove that the pool has
no CRG association. In the observed examples the actual VMSS and instances have
the association, while both AKS representations omit the field. The cause of
that discrepancy is not established by this discovery.

Do not use the AKS profile field alone to infer actual reservation allocation.
The first iteration displays the pool's configured reference only, with a
small warning when the observed backing-model reference differs. A missing
pool link does not prove no underlying allocation, nor establish an unsupported
configuration. Actual status evaluation is deferred.

### Authoritative ARM checks

For each linked example, checked:

```http
GET {poolId}?api-version=2024-10-01
GET {vmssId}?api-version=2024-11-01
GET {vmssId}/virtualMachines?api-version=2024-11-01&$expand=instanceView
GET {crgId}/capacityReservations?api-version=2024-11-01
GET {reservationId}?api-version=2024-11-01&$expand=instanceView
```

The three VMSS have `singlePlacementGroup: false`,
`platformFaultDomainCount: 1`, and a Manual upgrade policy. All twelve listed
instances report `latestModelApplied: true` and a CRG link.

The CRG contains nine reservations: three VM sizes across three zones, with
total capacity twelve. Each reservation's
`properties.virtualMachinesAssociated` and
`properties.instanceView.utilizationInfo.virtualMachinesAllocated` lists contain
the relevant **VMSS instance IDs**, not the VMSS parent or pool ID:

```text
/subscriptions/{subscription}/resourceGroups/{node-rg}/providers/
Microsoft.Compute/virtualMachineScaleSets/{vmss}/virtualMachines/{instance}
```

The line break above is for readability. IDs in Azure are contiguous strings.
Case differs between association and allocation lists, so comparisons must be
case-insensitive. All twelve instances were present in allocation evidence.
Instance-view `capacityReservation` was absent on the inspected VMSS instances;
reservation instance views supplied the allocation evidence.

## Controlled test-tenant findings

The approved single-zone lab used Sweden Central, zone 1, and
`Standard_D2as_v5`. Eligibility was checked for that region/SKU; a candidate
`Standard_D2s_v5` did not advertise ODCR support there. Do not infer support
from the VM family alone. AKS reads used `2024-10-01`; Compute reads used
`2024-11-01`. The cluster used a user-assigned identity and a custom node RG.
Tenant-specific identifiers and raw evidence remain in local run storage.

| Experiment | Measured result |
| --- | --- |
| Fresh standalone Uniform VMSS with CRG | Model link present in ARM/ARG; instance link and reservation allocation independently confirmed |
| VMSS scale 1 -> 2 -> 0 -> 1 | Model link and parent persisted at zero; zero-scale reservation lists contained no consumers |
| Manual VMSS model attachment | Model-only, one-instance update, and full update exposed respectively 0/2, 1/2, and 2/2 linked/allocated instances |
| Cluster creation with CRG A | Initial system pool retained A in cluster profile, pool GET, ARG, backing VMSS, and instance |
| Later user and system pools without a CRG | Neither inherited A; original system pool retained A |
| Explicit later user/system pools on CRG B | Each retained B independently across profile, pool GET, ARG, backing model, instances, and allocation; original system pool stayed on A |
| Associated user pool scale 1 -> 0 -> 1 | Pool ID, backing VMSS, ownership tag, and CRG links persisted at zero |
| Preview attachment to an existing zonal pool | Profile/pool desired CRG appeared before the backing model applied it; completed operation retained the field everywhere |
| Final documented ownership query | Two unique pool rows for three nodes, with no additional backing-VMSS rows |

`agentPoolProfiles[]` represents actual pools' configuration/reported state,
not reusable templates and not node VM instances. Pool creation, scaling, and
supported updates operate on the corresponding agent-pool resource. Not every
property is mutable. The cluster-create CRG option initializes the first
system pool; it is not a cluster-wide default inherited by later pools.

Existing-pool association used an approved session-local `aks-preview`
extension, subsequently removed; no AKS-managed VMSS was edited directly.
Both supported creation and preview update retained `capacityReservationGroupID`.
Consequently, creation versus later attachment does **not** explain the original
tenant's missing-profile/present-model shape on this evidence.

The update also exposed eventual consistency: ARG could temporarily omit the
new pool or lag ARM, while AKS desired configuration preceded the backing
model. Capture source and observation time. Do not interpret non-atomic reads
as proof of permanent configuration failure, or requested association as
already allocated capacity. These are sampled observations, not measured ARG
indexing-latency guarantees.

The [validation record](../planning/odcr-coverage-resource-validation.md)
contains outcomes, execution exceptions, deferred cases, and cleanup status.
Repository-owned sanitized fixtures validate rendering helpers, mixed-resource
decisions, dashboard populations, and preservation of VM behavior without Azure
provisioning. These tests are not additional Azure lifecycle evidence.

## Executed ARG queries

### Pool discovery, independent of backing VMSS visibility

This query was executed across all subscription batches. Bracket access on
`pool['count']` avoids a parser failure encountered with `pool.count`.
An agent pool's canonical ID can be formed from its visible parent and pool
name even when ARG does not index the child as an independent resource.

```kusto
resources
| where type =~ 'microsoft.containerservice/managedclusters'
| mv-expand pool=properties.agentPoolProfiles
| project clusterId=id, clusterName=name, subscriptionId, resourceGroup, location,
    nodeResourceGroup=tostring(properties.nodeResourceGroup),
    identityType=tostring(identity.type),
    poolName=tostring(pool['name']), poolType=tostring(pool['type']),
    vmSize=tostring(pool['vmSize']), zones=pool['availabilityZones'],
    nodeCount=toint(pool['count']),
    crg=tostring(pool['capacityReservationGroupID']),
    priority=tostring(pool['scaleSetPriority']), mode=tostring(pool['mode']),
    provisioningState=tostring(pool['provisioningState']),
    poolPropertyKeys=bag_keys(pool)
| order by clusterId asc, poolName asc
```

### Uniform VMSS inventory joined to AKS ownership

Executed successfully across all batches, including unassociated VMSS. This is
a **discovery query**, not a complete production inventory algorithm.

```kusto
resources
| where type =~ 'microsoft.compute/virtualmachinescalesets'
| where properties.orchestrationMode =~ 'Uniform'
| extend poolName = tostring(tags['aks-managed-poolName'])
| extend poolMatchKey = tolower(strcat(subscriptionId, '|', resourceGroup, '|', poolName))
| project vmssId = tolower(id), vmssName = name, subscriptionId,
    vmssResourceGroup = resourceGroup, location, zones,
    vmSize = tostring(sku.name), desiredInstanceCount = toint(sku.capacity),
    vmssCrgId = tolower(tostring(properties.virtualMachineProfile.capacityReservation.capacityReservationGroup.id)),
    singlePlacementGroup = properties.singlePlacementGroup,
    platformFaultDomainCount = properties.platformFaultDomainCount,
    poolName, poolMatchKey
| join kind=leftouter (
    resources
    | where type =~ 'microsoft.containerservice/managedclusters'
    | mv-expand pool = properties.agentPoolProfiles
    | where tostring(pool['type']) =~ 'VirtualMachineScaleSets'
    | extend poolName = tostring(pool['name']),
        nodeResourceGroup = tostring(properties.nodeResourceGroup)
    | where isnotempty(poolName) and isnotempty(nodeResourceGroup)
    | extend poolMatchKey = tolower(strcat(subscriptionId, '|', nodeResourceGroup, '|', poolName))
    | project poolMatchKey, clusterId = tolower(id), clusterName = name,
        clusterResourceGroup = resourceGroup,
        poolId = tolower(strcat(id, '/agentPools/', poolName)),
        poolCrgId = tolower(tostring(pool['capacityReservationGroupID'])),
        poolNodeCount = toint(pool['count'])
) on poolMatchKey
| extend resourceKind = iif(isnotempty(poolId), 'aks_node_pool', 'vmss_uniform')
| project id = iif(isnotempty(poolId), poolId, vmssId), resourceKind,
    vmssId, vmssName, clusterId, clusterName, poolName,
    subscriptionId, vmssResourceGroup, clusterResourceGroup, location,
    zones, vmSize, desiredInstanceCount, poolNodeCount,
    vmssCrgId, poolCrgId, singlePlacementGroup, platformFaultDomainCount
| order by id asc
```

To find configured links, append
`| where isnotempty(vmssCrgId) or isnotempty(poolCrgId)` before ordering.
The inventory itself must not apply that restriction: unassociated resources
are essential to coverage planning.

Production reconciliation must additionally:

- Start with both inventories, retaining visible pools with missing, zero, or
  inaccessible backing VMSS, rather than only the VMSS-rooted join above.
- Validate ownership cardinality before collapsing rows. One pool may need to
  retain multiple backing VMSS IDs; never multiply its report weight.
- Avoid parsing `MC_*` resource-group names or `aks-*` VMSS names as ownership.
  Custom node resource-group names exist in the linked examples.
- Treat the managed tag plus node-RG match as observed correlation, not an
  authorization boundary or a universally guaranteed foreign key.
- Surface ambiguous or unresolved ownership; do not silently guess.
- Apply logical resource filters after ownership reconciliation. For example,
  filtering on the cluster resource group must not discard backing VMSS
  evidence from a different node resource group.
- Bound subscription batches and follow result continuation. Deduplicate IDs
  when merging batches; do not silently accept truncated or failed discovery.

## Iteration one: resource model and deduplication

Preserve the existing response envelope and VM evaluation/decision behavior.
Use one aligned row contract, discriminated by `resourceType`, with a small
optional `typeDetails` object. Do not add a separate `resourceKind` wire field:
the three supported ARM types are sufficient after ownership reconciliation
and exclusion of Flexible parents. The executed discovery query's
`resourceKind` column is working data, not the API contract.

| Resource type | Canonical decision / row ID | Display |
| --- | --- | --- |
| `microsoft.compute/virtualmachines` | Existing VM ID | VM name |
| `microsoft.compute/virtualmachinescalesets` | Uniform VMSS ID | VMSS name |
| `microsoft.containerservice/managedclusters/agentpools` | `{clusterId}/agentPools/{poolName}` | Cluster name / pool name |

The pool ID above is Azure's documented resource address, not a display-name
key. ARG did not index separate agent-pool rows in the inspected tenants.
The first iteration derives this address from the caller-visible cluster ID
and exact profile pool name rather than adding ARM List/Get calls merely to
retrieve the same ID. Constructing an ID alone does not prove visibility.

### Pool decision identity and backing-resource lifecycle

Store AKS decisions under the normalized **agent-pool ARM ID**, never its
backing VMSS ID. The decision belongs to the logical pool, not the compute
implementation. Reconstructing Azure's documented pool address from ARG does
not change the decision key compared with an ARM-returned pool ID.

The original inventory and stable lab snapshots showed one VMSS per pool.
They do not establish a lifetime guarantee of one immutable VMSS ID per pool.
Microsoft documents in-place VMSS-backed pool resizing through a rolling
replacement of nodes; that establishes changing node populations, not proof
that the VMSS itself is replaced or that two VMSS coexist for one pool.
No such two-VMSS transition was demonstrated in these tests.

Keep all matched backing IDs as backend working data and do not make the
stored decision depend on their count, names or continued existence. One
pool with zero, one or several discovered backing models is still one planning
resource and one decision key. Multiple matches do not authorize selecting
one arbitrarily for the iteration-one CRG comparison.

Moving workloads to a differently named replacement pool creates a different
pool ID and does not automatically transfer decisions. Deleting/recreating
a pool at the same ARM address reuses that decision key; the existing store
does not identify resource incarnations or automatically remove the old
decision. Flag that behavior rather than adding an incarnation-tracking
mechanism in iteration one.

### Aligned response contract

Keep `{ "count", "metadata", "value" }`, with
`metadata.schemaVersion: 4`. Response metadata remains shared;
`typeDetails` contains only resource-specific fields actually used by the UI.
Normalized ARM IDs remain the decision keys. The following synthetic example
is a Uniform VMSS row, not an observed application response:

```json
{
  "id": "/subscriptions/sub-a/resourcegroups/rg-app/providers/microsoft.compute/virtualmachinescalesets/vmss-app",
  "resourceType": "microsoft.compute/virtualmachinescalesets",
  "name": "vmss-app",
  "subscriptionId": "sub-a",
  "subscriptionName": "Application subscription",
  "resourceGroup": "rg-app",
  "location": "swedencentral",
  "logicalZones": ["1"],
  "physicalZones": ["swedencentral-az1"],
  "vmSize": "Standard_D2as_v5",
  "powerState": null,
  "capacityReservationGroupId": "/subscriptions/sub-a/resourcegroups/rg-capacity/providers/microsoft.compute/capacityreservationgroups/crg-app",
  "capacityReservationGroupName": "crg-app",
  "matchingCapacityReservationId": null,
  "matchingCapacityReservationName": null,
  "reservationStatus": null,
  "reservationCapacity": null,
  "reservationAssociatedCount": null,
  "reservationAllocatedCount": null,
  "isCapacityReservationAllocated": null,
  "odcrSupportabilityStatus": null,
  "odcrRequirements": null,
  "businessContext": {},
  "odcrCoverage": null,
  "typeDetails": {
    "desiredInstanceCount": 2
  }
}
```

All supported types use those common fields. Only `typeDetails` differs:

| Type | Minimal `typeDetails` | Purpose |
| --- | --- | --- |
| VM | `{ "isVmssFlexible": false }` (true for Flexible members) | Preserve the existing VM-specific filter/column |
| Uniform VMSS | `{ "desiredInstanceCount": 2 }` | Display configured model capacity, not observed live instances |
| AKS pool | `{ "clusterId": "/subscriptions/sub-a/resourcegroups/rg-aks/providers/microsoft.containerservice/managedclusters/aks-app", "clusterName": "aks-app", "nodeResourceGroup": "rg-aks-nodes", "desiredInstanceCount": 2 }` | Cluster / pool display, cluster context and configured count |

For AKS, common `name` is the pool name and common `resourceGroup` is the
cluster group. Do not duplicate `poolName`, ID, size or zones inside
`typeDetails`. Omit `typeDetails` when no resource-specific fields are used;
do not add empty objects, pool mode/type, ownership method, provenance objects
or backing inventories speculatively. Ownership evidence and backing VMSS IDs
stay backend working data. The optional backing VMSS name and backing-CRG fields below are
included for the AKS warning, not as a general backing inventory.

Common-field semantics:

- `logicalZones` replaces scalar `logicalZone` for every type, including VMs.
  A regional resource uses `[]`; a zonal VM normally has one element.
  `physicalZones` replaces scalar `physicalZone`: use verified mappings,
  `[]` for a known regional resource, and null when the mapping is unresolved.
  Deduplicate/order logical zones deterministically by zone number and emit
  physical zones in the corresponding logical order, never independently
  sorted. If any physical mapping is unavailable, return `physicalZones: null`
  while retaining known logical/physical pairs as backend working data.
- Keep **one** `capacityReservationGroupId` / `capacityReservationGroupName`.
  A multi-zone resource normally references multiple reservations in one CRG,
  not a list of configured CRGs.
- VM/Uniform VMSS use their model CRG. AKS uses the pool-configured CRG only,
  with no backing-model fallback. The observed backing CRG is used for the
  lightweight mismatch warning below.
- Retain common scalar `matchingCapacityReservationId` /
  `matchingCapacityReservationName` for existing VM CR display, links, details
  and export. They retain their lifecycle-resolved meaning for VMs and are
  null for VMSS/pools. Do not introduce `capacityReservations` or aggregate
  reservation matching in iteration one. New resources display CRG only.
- Null CRG ID means no resolved configured reference. A referenced but
  unreadable CRG keeps its ID/link with unavailable name/details. An absent
  configured reference displays a dash, not an allocation conclusion.
- Existing VM metrics/statuses are preserved. For first-iteration VMSS/pools,
  power state, reservation metrics/status, supportability status and
  `odcrRequirements` are null. No observed instance count is fabricated.
- Null evaluation fields mean **not evaluated**, displayed as **Not implemented**
  for the new types in this iteration. `"Unknown"` means an implemented
  evaluation lacked sufficient evidence. `odcrRequirements: []` retains the
  existing evaluated/default-Passed semantics; null must not use that default.
  Handle reservation evaluation and prerequisite evaluation independently in
  shared report helpers. Do not introduce a single resource-wide evaluated flag:
  iteration two may implement one evaluation domain before the other.
- `odcrCoverage` retains the existing decision, priority, note, editor audit
  and timestamp object, or null when no record exists. Business Context stays
  common and follows existing subscription enrichment.

### AKS backing-CRG details and warning

When a backing VMSS model is uniquely matched and its configured reference can
be inspected in ARG, add only these fields to AKS `typeDetails`:

```json
{
  "backingVmssName": "aks-system-12345678-vmss",
  "backingVmssCapacityReservationGroupId": "/subscriptions/sub-a/resourcegroups/rg-capacity/providers/microsoft.compute/capacityreservationgroups/crg-app",
  "backingVmssCapacityReservationGroupName": "crg-app"
}
```

The backing ID is null if the matched model has no configured CRG. Its name
is null if unavailable. Omit all three fields when no backing model can be resolved;
missing backing evidence must not create a false mismatch warning.
Retain this reference in the response for the mismatch tooltip; do not add a
resource-details section to the coverage decision editor. No new drawer,
ownership fields or warning object is needed. Do not include these fields for
VMs or standalone VMSS.

Compare the common pool CRG ID with the observed backing ID case-insensitively,
normalizing absent/empty references to null. If comparison evidence is present
and the IDs differ, render the warning emoji (U+26A0 U+FE0F) next to the pool
CRG name or dash, without a circular icon border. Use this multiline tooltip,
substituting full CRG IDs or `None`, and the matched VMSS name:

```text
Capacity Reservation Group configurations differ between AKS node pool and VMSS.
Node pool CRG: <pool CRG ID or None>
VMSS CRG: <VMSS CRG ID or None> (<VMSS name>)
```

Do not mention ARG or other inventory implementation details in the message.
The VMSS name comes from the existing inventory, without additional ARM calls.

| Observed pool / backing | Column and warning |
| --- | --- |
| A / A, including case-only differences | A; no warning |
| Neither configured | Dash; no warning |
| Pool absent / backing B | Dash + warning; tooltip shows Node pool CRG: None, VMSS CRG: B |
| Pool A / backing B | A + warning; tooltip shows Node pool CRG: A, VMSS CRG: B |
| Pool A / backing absent | A + warning; tooltip shows Node pool CRG: A, VMSS CRG: None |
| Backing evidence unavailable | Pool reference or dash; no mismatch inferred |

Use an accessible warning label and make the tooltip available on keyboard
focus as well as hover. State that configurations differ, not that the
configuration is proven unsupported or that allocation failed.
Supported updates temporarily exposed different references in the lab; do not
claim persistent drift or diagnose operation state. The warning does not change
coverage decisions, configured-CRG filters, prerequisite or allocation status.

### Changes from the implemented VM contract

| Change | Necessary reason |
| --- | --- |
| Scalar logical/physical zone fields become plural arrays | Common multi-zone rendering/filtering, also applied to VMs |
| Scalar matched reservation ID/name retained; null for new types | Preserve existing VM CR features without adding aggregate reservation matching |
| Singular CRG ID/name stay unchanged | Configured association is singular; discrepancies are exceptional |
| `isVmssFlexible` moves into `typeDetails` | It applies to VM rows, not Uniform aggregates |
| Minimal count/cluster details are added | Support desired-count display and AKS identity without duplicating common fields |
| Optional backing VMSS name and backing-CRG ID/name added only to AKS `typeDetails` | Explain pool/model mismatches with one tooltip, without changing the configured reference |
| Evaluation fields allow explicit null | Prevent unevaluated aggregates appearing Passed or assigned |
| Schema version increments; producers/consumers migrate together | Zone/reservation shapes change, while VM behavior must remain equivalent |

The schema update is a coordinated API/UI change, not a feature regression:
retain VM columns, details, CR names/links, eligibility, lifecycle states,
filters, report calculations, decisions and exports. Update all affected
consumers and fixtures to the new contract. Do not emit both old/new zone fields,
duplicate the Flexible flag, or maintain schema-3 fallback renderers.

Reconciliation happens before type filtering, searching, report aggregation,
and row selection. A confidently mapped VMSS is evidence for its AKS pool and
is not also emitted as a Uniform VMSS row. Hiding AKS pools with the type filter
must not make their backing VMSS reappear.

Existing Flexible member VMs remain VM rows with their current per-VM decisions
and counting. Do not add a Flexible parent row or Uniform instance child rows.

No ownership match leaves a readable Uniform VMSS as a standalone VMSS row.
A visible supported pool remains a pool row when its backing model is absent.
For non-unique matches, never choose an arbitrary owner: retain each visible
pool once, do not emit its candidate backing VMSS again, and omit the
backing-CRG comparison fields unless a single model is resolved. Record the
non-unique match in backend diagnostics rather than introducing a general
ownership-warning UI. Shared reconciliation rules also govern decision writes.
There is no automatic migration of decisions between pool and VMSS IDs.
Retain matched backing IDs, original pool/model configuration and known zone
pairs through normalization as internal working data, for later enrichment.
Do not discard that evidence merely because it is omitted from the public
row, or build a generic enrichment framework to retain it.

### First iteration: ARG inventory and coverage planning

Run bounded parallel ARG inventories for existing VMs, Uniform VMSS, AKS
cluster profiles, and CRG names. Reconcile VMSS/pool ownership in memory
using normalized subscription + cluster node RG + VMSS `aks-managed-poolName`
tag. This correlation was demonstrated in discovery and is accepted for the
first iteration, with missing/ambiguous matches surfaced rather than guessed.
Apply logical-resource filters after ownership reconciliation.

Retain existing reservation ARG inventory for VM evaluation and CR-name display,
and reuse its CRG-name data where possible; do not add aggregate CR matching.
Reuse shared decision storage.
Extend decision validation/visibility checks for the three canonical types
using caller-scoped ARG, including exact cluster/profile membership and
rejection of resolved backing-VMSS aliases. Keep pagination, subscription
batching, scope boundaries and explicit error handling.

Deliver canonical rows, icons, the existing decision-focused coverage editor,
configured CRG references, applicable filters, the local type filter, shared
coverage editing/audit, planning dashboard counts, and the AKS backing-CRG
mismatch tooltip.
All existing VM features, including CR names/links, remain available.
Each VMSS/pool counts once, including at zero scale.
Do not add ARM pool List/Get, instance lists, reservation instance views or
operation-status reads for the new types. Existing VM ARM enrichment and
existing reference-data mechanisms remain unchanged.

Defer aggregate reservation status, prerequisite evaluation, observed instance
counts, allocation/SLA conclusions, live application/operation tracking and
effective identity permissions. ARG data is eventually consistent. Status and
prerequisite tiles must represent these rows as not evaluated with explicit
counts/denominators; filters must not treat null as Passed, assigned or
Not associated. The later evaluation design below is not part of this slice.

### AKS scope qualification

"AKS node pool = Uniform VMSS" matches this tenant's 400 observed pools, but is
not a universal Azure rule. AKS also supports `VirtualMachines` pools and NAP
Kubernetes `NodePool` / `AKSNodeClass` resources.

Iteration-one scope: standard `VirtualMachineScaleSets` AKS pools with Uniform
backing, plus such profiles whose backing evidence is temporarily unavailable.
Other pool types and NAP are not silently classified as Uniform; their support
is a follow-up scope decision. Missing orchestration-mode evidence is not proof
of Uniform mode.

## Common-table UX

Retain one table rather than separate per-type pages.

| Column / behavior | Common treatment |
| --- | --- |
| Resource | Plain name with a type-specific icon; AKS uses cluster / pool. No name-column expander or inline type text |
| Resource group | VM/VMSS group; AKS cluster group, not the managed node resource group |
| Deployment | Regional or all configured zones; preserve logical/physical switching for every zone |
| Size | Model/pool size; show a mixed value if evidence genuinely differs |
| ODCR coverage | Existing decision/priority editor, bulk action, note and audit tooltip |
| Reservation status | VM status unchanged; new types show Not implemented in iteration one |
| Prerequisite status | VM badge/details unchanged; new types show Not implemented in iteration one |
| CRG / CR | Existing VM CRG/CR display unchanged; new types show CRG only, with AKS backing mismatch warning/tooltip |
| Allocation | Preserve VM semantics; new-type metrics are null until evaluation is implemented |
| Instances | Desired count for VMSS/pools; observed counts deferred, never invented as zero |
| Power state | VM state unchanged; new types null/not implemented in iteration one |

Use the existing shared icon helper with additional Uniform VMSS and AKS
agent-pool icons. The icon is the only resource-type indicator in the Name
column, with an accessible type label and tooltip. Do not add a name-column
disclosure or a separate inline type label. The coverage decision editor keeps
the icon/name and existing header context, decision, priority, note and audit.
Do not show a resource-type field, ARM resource ID or additional resource details
in the editor; its icon provides the accessible resource-type indication.
Search and CSV export include type and cluster/pool.
Backing-name search/export is deferred with backing details. Rename VM-only labels to
resource-neutral wording where the population is now mixed.

The existing VMSS Flexible filter/column must not represent a new Uniform
VMSS/pool as an ordinary "No" VM. Retain its existing meaning for VM rows and
use Not applicable for aggregate rows. An active Flexible filter applies to
VMs only; neither Yes nor No selects aggregate rows.

### Deployment-zone display

The Deployment column uses `Log Zone` for logical zones and `Phy Zone` for
physical zones, following the shared Log/Phy switch. This applies to every
Coverage resource type, including resources configured for multiple zones.

- Use the prefix only once per resource: **Log Zone 1, 2, 3**, not
  **Log Zone 1, Log Zone 2, Log Zone 3**. Physical mode uses the equivalent
  **Phy Zone 1, 2, 3** format.
- Order the displayed zone numbers numerically ascending, not lexicographically:
  `1, 2, 10`, never `1, 10, 2`. Single-zone labels remain **Log Zone 2** or
  **Phy Zone 2**.
- A known regional resource displays **Regional** in either mode.
- A zonal resource with unavailable physical mappings displays **Unresolved**
  in physical mode. Do not substitute logical numbers, infer a zone, or treat
  missing mapping evidence as regional placement.
- Display ordering is a presentation-only operation over a copy of the active
  zone values. Do not mutate or independently reorder the API's paired
  `logicalZones` and `physicalZones` arrays; their positional correspondence
  remains unchanged.
- Deployment filter options remain individual zones, matching any configured
  zone. Search accepts both the compact label and individual zone labels such
  as `Log Zone 2`. The CSV Deployment field uses the same compact label as the
  table, in the current Log/Phy mode.

For example, paired API arrays `logicalZones: ["1", "2", "3"]` and
`physicalZones: ["3", "1", "2"]` display as **Log Zone 1, 2, 3** or
**Phy Zone 1, 2, 3** without changing those arrays.

These multi-zone presentation rules extend Coverage only. Usage and Allocation
Events retain their existing single-zone helpers and behavior.

### Local resource-type filter

- Multi-select: **Virtual machines**, **Uniform VM scale sets**, **AKS node
  pools**. Default: all three.
- Place Resource type immediately after Deployment in the local filter bar.
- Frontend-only over the loaded, canonicalized population; no additional ARG
  query on selection changes.
- OR within the type selector; AND with existing global, local, search, and
  report filters.
- Follow existing local-filter semantics for select-all, clear, reset,
  selection clearing, and pagination.
- Affect both dashboard base population and table, not just displayed rows.
- Clear report filters does not clear it; Reset resource filters does.
- In-memory page-session state, matching other local report filters. Browser
  persistence is not added by this feature.

Subscription, location, resource-group, size, search and deployment filters
apply to all canonical resources. The pool's logical resource group is the
cluster group. A selected deployment zone matches any configured zone; OR
within one selector and AND between selectors remain unchanged. Explicit
reservation-status/prerequisite filters select only evaluated rows; null does
not match an implemented status. Preserve the existing VM request/filter
semantics while applying equivalent logical filters to new rows.

### Deployment and persistent-state review

Deploy schema-4 producers and frontend consumers together. An app reload
replaces response-derived inventory, local report selections and type-filter
state; no persisted row-contract migration or old-schema UI support is needed.
Shared helpers must continue supporting unaffected Allocation Events and
ODCR Usage callers, not just the new Coverage row shape.

The following state survives reload and must be checked explicitly:

| Persisted state | Decision / required check |
| --- | --- |
| Coverage decisions in Azure Table Storage | Keep normalized full VM IDs, subscription partition keys, SHA-256 row keys and stored decision/audit columns unchanged. Existing VM records need no data migration. New VMSS/pool IDs use the same mechanism. Verify a pre-change VM decision still loads and edits. |
| A decision on an unresolved VMSS that later resolves to a pool | Reload does not move the stored record. Do not copy, merge, clear or rekey automatically; use only the current canonical ID. Flag this identity-transition limitation before release; transferring such a record requires a separately approved migration. |
| A resource deleted/recreated at the same ARM address | The existing full-ID key is reused, so an old decision can reappear. Reload does not clear it. Preserve existing store behavior and flag it; incarnation tracking/automatic cleanup is outside iteration one. |
| Browser frontend preferences | Existing schema/key version 1 stores Global Scope and Unmarked ownership, not response rows, zones or Flexible/type filters. Preserve it and the saved choices; no version bump or reset is needed for the Coverage API change. |
| Persisted App Scope, Business Context and shared SKU/zone reference data | Their formats and semantics are unchanged. Do not rewrite or invalidate them solely for the row-contract update; map reference data into the new response arrays. |

The coverage endpoint builds inventory/enriched rows per request rather than
persisting the response payload. Changing JSON field placement does not change
coverage decision entities. If implementation introduces any persistent schema,
key, stored criterion or cache-format change beyond this list, flag it and
define its migration before release; a browser reload cannot repair it.

## Later iterations: prerequisites and actual ODCR state

### Type-applicable prerequisites

Reuse shared definitions and checks where their meanings match, but do not
run the current VM evaluator unchanged on VMSS/pool objects.

| Check | Evidence / treatment for Uniform VMSS or AKS |
| --- | --- |
| Supported VM size in region | Reuse SKU reference data; evaluate each applicable size |
| Not Spot | VMSS `virtualMachineProfile.priority`; AKS `scaleSetPriority` and backing evidence |
| No Dedicated Host | VMSS `hostGroup`; AKS `hostGroupID` and backing evidence |
| No proximity placement group | VMSS `proximityPlacementGroup`; AKS `proximityPlacementGroupID` and backing evidence |
| No Ultra Disk | VMSS disk/profile settings; AKS `enableUltraSSD` and backing evidence |
| No LegacyVMNVA SLA opt-out | Inspect applicable model/instance tags; do not assume cluster tags are inherited |
| Uniform placement compatibility | `singlePlacementGroup` must be false; check fault-domain constraints against SKU support |
| Availability-set VM check | Not applicable to a verified Uniform model; not a missing-field pass |
| AKS identity readiness | Documented user-assigned cluster identity requirement; separate from allocation state |
| AKS CRG authorization/readiness | Identity type is inspectable, but effective RBAC and usable reservation capacity are not proven by a CRG ID |

Property paths beyond the inspected examples need dedicated evidence/fixtures
before implementation. Missing fields are Unknown unless a documented API
default establishes the result. Distinguish workload supportability checks from
adoption readiness checks, such as identity permissions or upgrade surge
headroom; do not turn an unverified adoption condition into a proven failure.

Microsoft documents `singlePlacementGroup: false` for Uniform compatibility.
Static Fixed Spreading is unsupported; fault-domain restrictions also depend
on VM series. Do not implement an unconditional "fault domains <= 3 means
supported" shortcut.

The current compact requirements contract defaults omitted checks to Passed.
Type-specific checks therefore require explicit applicability metadata or
explicit Not applicable results. A VM must not silently pass an AKS-only check,
and a pool must not silently pass an unevaluated VM check.

### Aggregate association and allocation

ARG provides configured model links, not sufficient allocation evidence.
Retain the existing reservation ARM instance-view enrichment, reconciling VMSS
**instance IDs** rather than comparing a reservation list against the parent
VMSS or pool ID.

Proposed separate dimensions:

1. **Backing/model association:** Not associated, Associated, Mixed, or Unknown.
2. **Allocation:** No allocated instances, All allocated, Partially allocated,
   Overallocated reservation, or Unknown; scaled-to-zero is explicitly labeled.
3. **Evidence/configuration:** Complete, Incomplete, or Conflicting.
4. **Application:** Applied, Pending, Partially applied, or Unknown; distinct
   from allocation, since a linked model can still have unapplied instances.

These are draft categories, not finalized API enum names. Present a compact
aggregate badge with a drawer for counts and per-zone evidence. Preserve
existing VM statuses; do not claim that a multi-instance resource has the
single-VM state "Allocated, within capacity" without a defined aggregate rule.

Rules:

- A model link counts as configured association even if the AKS profile omits
  its link. An unreadable backing model is not equivalent to no association.
- An AKS profile/pool link records desired configuration, not proof the backing
  model or instances already applied it. Show the requested link and pending
  application explicitly during the observed update transition.
- Different references during an in-progress operation require reconciliation
  and timestamps, not an immediate permanent-failure classification. If
  operation state is unavailable, keep the discrepancy explicit rather than
  guessing either success or failure.
- Mixed instance configurations or conflicting nonempty references remain
  visible; a model association alone does not prove every instance is updated.
- Use every relevant zone and reservation; do not apply today's `zones[0]`
  or exactly-one-matching-reservation assumption to aggregate resources.
- Match physical zones using the subscription that owns each resource, including
  cross-subscription CRGs. Unresolved mappings remain Unknown.
- Per-resource allocated counts are intersections of its instance IDs with
  reservation allocation IDs. Group-wide associated/allocated counts and
  reserved quantity are shared context, not values owned by each pool.
- All allocated is not automatically an SLA guarantee: shared reservations can
  be overallocated. Preserve reservation pressure and do not infer which
  individual instances receive SLA coverage in that situation.
- A scaled-to-zero pool remains one planning resource. With a CRG link it is
  associated, not actively allocated; zero nodes is not a configuration error.
- Read failures, incomplete pagination, unresolved ownership, and stale or
  missing evidence cannot produce a reassuring success state.
- Fetch reservation instance views once per distinct reservation. Bound any
  additional instance-list calls and follow all ARM continuation links.

Final aggregate ordering, labels, and reservation-filter mappings require
review. The report's association facet must use an explicit association result,
not assume every status other than Not associated proves association.

## Coverage decisions and authorization

Reuse `PUT /api/odcr/coverage/decisions`, existing values, note length,
priority rules, audit metadata, and current transaction semantics.

Necessary changes at implementation time:

- Validate precisely the three allowed ARM ID shapes, including nested
  `{clusterId}/agentPools/{poolName}`. Do not accept arbitrary child IDs.
- Preserve existing normalized VM keys. Use normalized VMSS IDs and pool IDs
  for new records; the current full-resource-ID hash storage design can support
  these identities without deriving keys from display names.
- Enforce application scope and signed-in caller visibility for every ID before
  any writes, including mixed-type batches.
- Verify VMSS rows through caller-token ARG inventory. Verify a pool through
  its caller-visible parent cluster and exact expanded pool name when child
  resources are absent from ARG. A constructed child ID alone proves nothing.
- Reject Flexible parents and VMSS instance child IDs as new aggregate targets.
- Reuse canonical ownership reconciliation to prevent separate VMSS and pool
  decisions for the same confidently identified AKS workload.
- Do not require CRG read access merely to record a planning decision for a
  visible resource; incomplete reservation evidence remains explicit.

Do not automatically copy, merge or delete decisions between VMSS and pool IDs.
An identity/visibility change does not authorize moving or overwriting stored
planning inputs; see the persistent-state review above.

## Dashboard/report impact

All dashboard tiles, facets, tooltips, denominators, issue counts, selections,
and exports use the same canonical resource population as the table. Use
**resources**, not **VMs**, for mixed-population counts.

Examples:

- One standalone VM + one Uniform VMSS with 20 instances + one AKS pool with
  100 nodes = **3 resources**.
- Marking only the AKS pool Required marks **1 of 3 resources**.
- An issue affecting 20 instances in one VMSS impacts **1 resource** in a
  prerequisite-issues tile.
- The observed new-resource inventory is **445**, not 845: AKS backing VMSS
  are replaced by 400 logical pool rows, alongside 45 other Uniform VMSS.

Instance counts may appear as labeled supporting details, never as implicit
weights in coverage percentages. Do not sum shared reservation capacity once
per resource; this report is not a replacement for ODCR Usage.

Keep existing VM evaluation and report formulas unchanged. Planning totals use
all canonical resources after applicable filters. Evaluation tiles show an
explicit not-evaluated count and use evaluated rows as their percentage
denominator, labeled accordingly. New rows with null results are not Passed,
Unsupported, Unknown, assigned or Not associated. With a VM-only population,
the current evaluated counts, percentages and interactions remain equivalent.
No new allocation-derived association status is implemented for aggregates.

## Existing implementation touchpoints

- [Coverage inventory and enrichment](../../services/odcr_coverage.py):
  VM query, schema-4 projection, per-VM prerequisite checks, and
  single-reservation/per-VM lifecycle reconciliation.
- [Aggregate inventory](../../services/odcr_resource_inventory.py): ARG queries,
  shared canonical ownership, internal backing evidence and aggregate zone mapping.
- [Coverage endpoints](../../functions/odcr_coverage_bp.py): user-scoped
  inventory pipeline, App Scope, Business Context, and decision HTTP handling.
- [Decision validation](../../services/odcr_coverage_decisions.py): the three
  canonical ARM-ID shapes and caller visibility using shared ownership reconciliation.
- [Decision storage](../../storage/odcr_coverage_store.py): normalized full-ID
  keys and shared audit persistence.
- [Coverage table/filter state](../../web/js/features/vm-coverage.js),
  [report model](../../web/js/features/coverage-report-model.js), and
  [table markup](../../web/index.html): mixed-resource naming, type filter,
  Coverage-specific array-zone helpers, multi-zone rendering, aggregate states,
  and resource-weighted report counts.
- [Shared resource helpers](../../web/js/shared/resources.js): resource icons,
  generic formatting and unchanged scalar-zone helpers for other consumers.
- [Frontend preferences](frontend-preferences.md): local filters remain
  transient unless separately approved.
- Demo fixtures and coverage/decision/report tests cover focused mixed-resource
  cases alongside existing VM regressions.

Create a few sanitized, repository-owned cases in the existing fixture/test
structure. Tests must not depend on session-local evidence paths or a live
tenant. Include multi-zone ordering/partial mappings, independently unavailable
evaluation domains, missing/case-different CRG references, and synthetic
backing replacement/multiple-match cases. Mark synthetic lifecycle cases as
contract tests, not proof that Azure exhibited those transitions.

## Iteration-one acceptance criteria

1. List all eligible VMs, Uniform VMSS and standard VMSS-backed pools within
   application/caller scope, whether a configured CRG exists or not.
2. Emit schema-4 common fields and minimal `typeDetails`; use arrays for VM
   zones too. Keep VM matched CR fields/features and null them for aggregates.
   No `capacityReservations`, duplicate old/new fields or legacy UI adapter.
3. Render each canonical resource once with its own icon; retain zero-scale
   rows and prevent backing VMSS from reappearing after type filtering.
4. Use pool-only CRG configuration for AKS. Validate all mismatch-tooltip
   cases, including absent pool/present backing and unavailable comparison
   evidence, without claiming unsupported configuration or allocation.
5. Preserve VM columns/cards, lifecycle states, prerequisites, CR names/links,
   decisions, filters, report calculations and exports after API migration.
6. Apply local resource-type filtering to table/dashboard and preserve reset,
   pagination, selection and applicable filter semantics.
7. Preserve null prerequisites/statuses end-to-end. Keep not-evaluated counts
   explicit; VM-only report results remain equivalent.
8. Round-trip mixed-type decisions/audit, validating canonical caller-visible
   IDs and rejecting Flexible parents, instances and resolved backing aliases.
9. Preserve pre-change VM decision records and browser preferences. Do not
   silently migrate records when canonical ownership/visibility changes.
10. Add no new-type ARM enrichment. Preserve existing VM calls, ARG batching/
    pagination, explicit failures and unaffected shared-helper behavior.

## Iteration two: decisions deferred until evaluation work

Finalize aggregate status labels and facet mappings, prerequisite applicability,
instance/operation enrichment strategy, per-workload counts and reservation
matching/allocation rules before implementing aggregate evaluation. These are
not prerequisites for iteration one. Non-VMSS AKS pools/NAP and automatic
decision migration are separate scope changes, not implicit follow-up work.

## Public references

- [Associate Uniform VMSS with a CRG](https://learn.microsoft.com/en-us/azure/virtual-machines/capacity-reservation-associate-virtual-machine-scale-set):
  model link, Uniform placement limitations, and model-update behavior.
- [Use CRGs with AKS pools](https://learn.microsoft.com/en-us/azure/aks/use-capacity-reservation-groups):
  managed identity and authorization requirements, allocation caveats, upgrade
  surge, and distinct NAP configuration.
- [AKS agent pool GET contract](https://learn.microsoft.com/en-us/rest/api/aks/agent-pools/get?view=rest-aks-2024-10-01):
  nested pool identity and the `capacityReservationGroupID` property.
- [On-demand capacity reservation overview](https://learn.microsoft.com/en-us/azure/virtual-machines/capacity-reservation-overview):
  deployment constraints and SKU-dependent fault-domain limitations.
- [AKS Virtual Machines node pools](https://learn.microsoft.com/en-us/azure/aks/virtual-machines-node-pools):
  why not every AKS pool can be assumed to have a Uniform VMSS.
- [Resize AKS node pools](https://learn.microsoft.com/en-us/azure/aks/resize-node-pool):
  in-place resize rolls replacement nodes through an existing VMSS-backed pool;
  moving to a differently named replacement pool is a separate operation.

References were consulted on 2026-12-04. Documented capability is not treated as
proof that a property is populated in the inspected tenant.
The resize/lifetime-identity clarification was cross-checked on 2026-12-07;
no permanent one-to-one backing-VMSS guarantee was established.
