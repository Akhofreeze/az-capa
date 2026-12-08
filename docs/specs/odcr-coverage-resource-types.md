# ODCR Coverage: Uniform VMSS and AKS node pools

## Status

Current implementation specification, including the configuration-prerequisite
slice implemented locally on 2026-12-08. Iteration one was finalized on
2026-12-07 with schema 4 and coordinated API/frontend consumers; its historical
boundary preserved VM evaluation and deferred aggregate evaluation. Iteration
two implements the approved prerequisite changes below, not aggregate
reservation/association/allocation. No dual-schema compatibility layer is provided.

Iteration-two scope was agreed on 2026-12-07: configuration prerequisites only,
including VM/VMSS resource-tag checks for `LegacyVMNVA`, without instance
discovery. Association-process readiness, effective permissions and aggregate
association/allocation are not part of this iteration. All nine checks in the
[approved check register](#approved-check-register) are approved. Candidate
check 10 is deferred and is not part of the requirement set. The uniform,
exhaustive prerequisite API contract and drawer/count behavior were approved
on 2026-12-08, as were the single-field SKU catalogue storage decision and
reference-value edge-case handling.
Iteration-two application implementation was authorized on 2026-12-08 and is
implemented locally. This approval does not authorize commits, pushes,
deployment, Azure resource changes or additional infrastructure experiments.
The approved iteration-two rules below supersede historical iteration-one
sparse/default-Passed behavior and aggregate prerequisite nulls.
The [final slice review](#final-iteration-two-slice-review) records implementation
coverage, the corrected ARG boolean transport handling, current verification
and the subsequent resolution of the multi-model diagnostic-detail gap.

The approved controlled lab was completed on
2026-12-04. That lab work did not change application code. All billable
lab resources were removed; execution and cleanup evidence is recorded in the
validation plan.

This extends [ODCR Coverage Report](odcr-coverage-report.md) and
[ODCR coverage decisions](odcr-coverage-decisions.md), preserving their existing
VM reservation/decision behavior under the aligned mixed-resource contract,
with only the explicitly approved prerequisite changes.

The [validation record](../planning/odcr-coverage-resource-validation.md)
preserves the historical controlled creation/update experiments and records
local implementation verification; it is not authorization to repeat experiments.
It includes a documentation cross-check: the cluster-create CRG option targets
the initial system pool, while new-pool association and preview existing-pool
association have separate supported paths. Tested supported paths retain the
AKS property; a missing property alone does not establish configuration history.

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

## Inventory and evidence boundaries

Inventory uses caller-visible ARG results with explicit bounded subscription
batches, continuation handling and truncation checks. Inventory visibility is
not proof of organization-wide completeness or of the persisted App Scope.

### CRG property locations

| Resource / source | Property |
| --- | --- |
| VM ARG row | `properties.capacityReservation.capacityReservationGroup.id` |
| Uniform VMSS ARG / ARM model | `properties.virtualMachineProfile.capacityReservation.capacityReservationGroup.id` |
| AKS cluster ARG profile | `properties.agentPoolProfiles[].capacityReservationGroupID` |
| AKS agent pool ARM GET | `properties.capacityReservationGroupID` |
| Uniform VMSS instance ARM GET/list | `properties.capacityReservation.capacityReservationGroup.id` |

An absent AKS profile CRG field does not establish backing-model association,
allocation, unsupported configuration or the history of a discrepancy. Display
the pool's configured reference only, with a warning when a readable, uniquely
matched backing-model reference differs. Aggregate status evaluation is deferred.

Reservation `properties.virtualMachinesAssociated` and
`properties.instanceView.utilizationInfo.virtualMachinesAllocated` must be
compared with **VMSS instance IDs**, not parent VMSS or pool IDs. Compare ARM
IDs case-insensitively. Model references and `latestModelApplied` alone are
not reservation-allocation evidence.

## Controlled test-tenant findings

The approved single-zone lab used Sweden Central, zone 1, and
`Standard_D2as_v5`. Eligibility was checked for that region/SKU; a candidate
`Standard_D2s_v5` did not advertise ODCR support there. Do not infer support
from the VM family alone. AKS reads used `2024-10-01`; Compute reads used
`2024-11-01`. The cluster used a user-assigned identity and a custom node RG.
Controlled-lab identifiers and raw evidence are excluded from this specification.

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
These results do not establish a general cause for a
missing-profile/present-model reference discrepancy.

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

Bracket access on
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

This **discovery query** includes unassociated VMSS; it is
not a complete production inventory algorithm.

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
  Custom node resource-group names must be supported.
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
key. Pool discovery must not depend on separately indexed agent-pool rows.
The first iteration derives this address from the caller-visible cluster ID
and exact profile pool name rather than adding ARM List/Get calls merely to
retrieve the same ID. Constructing an ID alone does not prove visibility.

### Pool decision identity and backing-resource lifecycle

Store AKS decisions under the normalized **agent-pool ARM ID**, never its
backing VMSS ID. The decision belongs to the logical pool, not the compute
implementation. Reconstructing Azure's documented pool address from ARG does
not change the decision key compared with an ARM-returned pool ID.

Stable controlled-lab snapshots showed one VMSS per pool.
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
is a Uniform VMSS row with evaluated, Supported prerequisites and unevaluated
reservation fields, using synthetic data:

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
  "odcrSupportabilityStatus": "Supported",
  "odcrRequirements": [
    { "key": "regularPriority", "status": "Passed" },
    { "key": "dedicatedHost", "status": "Passed" },
    { "key": "availabilitySet", "status": "Not applicable" },
    { "key": "proximityPlacementGroup", "status": "Passed" },
    { "key": "ultraDisk", "status": "Passed" },
    { "key": "legacyVMNVA", "status": "Passed" },
    { "key": "vmssPlacementModel", "status": "Passed" },
    { "key": "vmSkuSupport", "status": "Passed" },
    { "key": "hibernation", "status": "Not applicable" }
  ],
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
- Existing VM reservation metrics/statuses are preserved. VMSS/pool power
  state and reservation metrics/status remain null. Their prerequisites are
  now evaluated independently and return nine explicit results. No observed
  instance count is fabricated.
- Null evaluation fields mean **not evaluated**, displayed as **Not implemented**
  for aggregate reservation/allocation fields. `"Unknown"` means an implemented
  evaluation lacked sufficient evidence. An empty `odcrRequirements: []` is a
  contract defect, never a successful checklist. Historical iteration-one
  sparse/default-Passed results are not a supported compatibility path.
  Handle reservation evaluation and prerequisite evaluation independently in
  shared report helpers. Do not introduce a single resource-wide evaluated flag:
  iteration two implements prerequisites while leaving aggregate reservations
  unevaluated. Preserve both prerequisite properties as null only when that
  domain genuinely was not evaluated.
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
tag. This correlation was demonstrated in the controlled lab and is accepted for the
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

"AKS node pool = Uniform VMSS" is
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
| Prerequisite status | Immediately after ODCR coverage; evaluated for all three types, with eight/seven/seven applicable drawer checks |
| Reservation status | Immediately after Prerequisite status; VM lifecycle unchanged, aggregates remain Not implemented |
| CRG / CR | Existing VM CRG/CR display unchanged; new types show CRG only, with AKS backing mismatch warning/tooltip |
| Allocation | Preserve VM semantics; new-type metrics are null until evaluation is implemented |
| Instances | Desired count for VMSS/pools; observed counts deferred, never invented as zero |
| Power state | VM state unchanged; new types null/not implemented in iteration one |

The loading skeleton, populated table and CSV use the same
**ODCR coverage -> Prerequisite status -> Reservation status** order.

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
| Persisted App Scope, Business Context and shared SKU/zone reference data | Preserve their formats and semantics for the row-contract update; map reference data into the new response arrays. Approved iteration-two check 8 adds only `supportedCapacityReservationTypes` to SKU records, with absent-key versus explicit-null semantics defined below. App Scope, Business Context and zone reference formats remain unchanged. |

The coverage endpoint builds inventory/enriched rows per request rather than
persisting the response payload. Changing JSON field placement does not change
coverage decision entities. If implementation introduces any persistent schema,
key, stored criterion or cache-format change beyond this list, flag it and
define its migration before release; a browser reload cannot repair it.

## Iteration two: configuration prerequisites

### Agreed scope and approval boundary

Implement configuration supportability for standalone Uniform VMSS and standard
VMSS-backed AKS pools, while preserving VM evaluation except for individually
approved changes: unified priority recognition, detection of VM host-group
placement, availability-set/PPG/tag evidence guards and capability-based Ultra
evaluation, plus type-aware SKU support and the new hibernation prerequisite
below. The report answers
whether the observed configuration supports ODCR, not whether the current user
can apply an association. Do not add cluster-identity readiness, caller/cluster
effective RBAC, CLI/preview readiness, CRG capacity readiness or upgrade-surge
headroom checks. These are not prerequisite failures or Unknown checks in this
iteration; they are outside the evaluated configuration contract.

Use existing ARG inventory and SKU reference data. In the existing VM query,
retain only the native values and source/parent/key/type guards needed for
approved direct-priority, host/host-group, availability-set, PPG, Ultra,
hibernation and resource-tag rules. Inspect those guards before lossy
string/boolean conversion. Reuse full aggregate model/pool configuration,
project only the required VMSS tag-evidence flags, and retain ownership
ambiguity from existing reconciliation for prerequisite evaluation.
Retain reservation-type evidence during the existing catalogue refresh.
These are narrow changes to existing queries and internal working evidence,
not new public configuration fields or discovery calls. Preserve the existing
ARG query set, resource/subscription scopes, filter semantics, batching and
pagination: enrich required projections only, with no additional ARG queries
or discovery passes and no additional ARM retrieval. Existing pagination still
follows continuation as needed; this is not a fixed HTTP-request-count guarantee.
Existing VM ARM enrichment remains unchanged, and report evaluation must not
trigger a SKU catalogue refresh. No `ComputeResources` instance discovery,
allocation evaluation or operation tracking. The completed, separately authorized Ultra, SKU and
hibernation experiments do not authorize further provisioning.
Observed-instance UI, model application and allocation
features remain outside this iteration.

### Approved check register

This specification owns the approved evaluation rules. The
[validation plan](../planning/odcr-coverage-resource-validation.md#iteration-two-plan-configuration-prerequisites)
owns the supporting observations, experiment limits and focused test plan.
All nine checks below were approved on 2026-12-07. Application implementation
was separately authorized on 2026-12-08; commits, pushes and deployment were not.

| Check | Requirement key | Applicability |
| --- | --- | --- |
| [1. Regular priority / not Spot](#approved-check-1-regular-priority--not-spot) | `regularPriority` | All three resource types |
| [2. No Dedicated Host](#approved-check-2-no-dedicated-host) | `dedicatedHost` | All three resource types |
| [3. No availability set](#approved-check-3-no-availability-set) | `availabilitySet` | VM; structurally Not applicable to aggregates |
| [4. No proximity placement group](#approved-check-4-no-proximity-placement-group) | `proximityPlacementGroup` | All three resource types |
| [5. Ultra Disk capability disabled](#approved-check-5-ultra-disk-capability-disabled) | `ultraDisk` | All three resource types |
| [6. LegacyVMNVA SLA eligibility](#approved-check-6-legacyvmnva-sla-eligibility) | `legacyVMNVA` | All three resource types; VM/VMSS resource tags only |
| [7. VMSS placement model](#approved-check-7-vmss-placement-model) | `vmssPlacementModel` | Aggregates; Not applicable to VM rows |
| [8. Targeted SKU support](#approved-check-8-targeted-sku-support) | `vmSkuSupport` | All three resource types |
| [9. Hibernation capability disabled](#approved-check-9-hibernation-capability-disabled) | `hibernation` | VM; structurally Not applicable to aggregates |

"VM" includes Flexible-member VM rows. "Aggregates" means standalone Uniform
VMSS and recognized standard VMSS-backed AKS pools, not arbitrary AKS pool
types. Zero scale does not change applicability. The numbers identify the
reviewed decisions, not a proposed wire-array order.

Read each check's source/default rules before applying the common precedence:
a known incompatible required source fails; otherwise unresolved required
evidence is Unknown; otherwise all required applicable sources pass.
Structural Not applicable does not require backing evidence. Missing source
configuration, optional-property omission and a missing API check result are
different conditions.

Approval and remaining gates:
- [Candidate check 10](#deferred-candidate-explicit-capacity-reservation-opt-out)
  is deferred, not a tenth requirement or placeholder result.
- The [shared API contract](#approved-schema-4-prerequisite-contract)
  and [UI/report/export behavior](#ui-report-and-export-behavior) were approved
  on 2026-12-08. They supersede the earlier mixed sparse-VM/exhaustive-aggregate
  proposal. Single-field catalogue representation under check 8 was also
  approved on that date. The subsequent application-only implementation request
  satisfied the implementation gate, without authorizing release or Azure changes.
- [Aggregate association/allocation](#future-iteration-aggregate-association-and-allocation-unapproved-draft)
  remains an unapproved future iteration.

### Implemented foundation and evidence limits

The inventory retains full model properties in `modelConfiguration`,
pool properties in `poolConfiguration`, all unambiguously owned models in `_backingVmss`
and known zone pairs in `_zonePairs`. Iteration two reuses these working fields
and canonical ownership rules. The existing VMSS query now projects only tag
usability and complete case-insensitive LegacyVMNVA key presence, not tag values.
Native VM prerequisite inputs and key/source guards are retained narrowly before
lossy normalization; native SKU size guards accompany all three inventory types.
Ambiguously owned candidates remain suppressed but are not evaluated as known
required backing models.

ARG `objectArray` encodes projected boolean columns as integer `0`/`1`.
The existing inventory boundary normalizes only the four computed prerequisite
flags (`_prerequisiteSourceUsable`, `_tagEvidenceUsable`, `_skuSourceUsable`,
`hasLegacyVMNVATag`) from exact integers to booleans. Native nested configuration
booleans are not coerced: a numeric/string capability value still yields Unknown.
Missing or malformed computed flags never establish usable evidence.

Iteration-one VM evaluation and compact projection defaulted omitted checks to Passed.
The prerequisite drawer and report issue calculations reconstructed those
defaults independently. This describes iteration one, not the approved target
contract: iteration two returns exhaustive results for every evaluated resource
type and removes default-Passed reconstruction in a coordinated API/frontend
update. Configuration checks live in `services/odcr_prerequisites.py`; the
existing VM reservation lifecycle enrichment remains independent. One stored
catalogue lookup deduplicates all required VM, standalone, desired-pool and
owned-model size/region pairs; no report-time refresh is added.

The retained lab establishes model-only, partial and complete application at
0/2, 1/2 and 2/2 instances, stable zero-scale identity, and a desired-pool/model
configuration difference during an update. It does not establish negative
prerequisite cases, optional-property defaults, complete visibility during
replacement, or a lifetime single-backing-model guarantee.

Microsoft documents VMSS VM children under `ComputeResources`, separately from
`Resources`, and documents the tag's applicability to Uniform VMSS.
Approved check 6 requires VMSS resource-tag evidence, not child-instance
discovery: Microsoft's policy tags the VMSS resource itself.

### Approved check 1: regular priority / not Spot

Approved on 2026-12-07 as recorded in the
[validation plan](../planning/odcr-coverage-resource-validation.md#check-1-priority-comparison-and-approved-decision).
Use one recognition principle for VMs, standalone Uniform VMSS and AKS pools,
not the current VM eviction-policy proxy.

#### Sources and evaluation rule

| Resource/source | Direct priority property |
| --- | --- |
| VM, including a Flexible member VM | `properties.priority` |
| Uniform VMSS, including an AKS backing model | `properties.virtualMachineProfile.priority` |
| AKS desired pool profile | `agentPoolProfiles[].scaleSetPriority` |

| Evidence on an otherwise readable configuration | Check result |
| --- | --- |
| Explicit `Regular` | Passed |
| Priority property omitted | Passed: apply the documented Regular default |
| Known non-Regular priority, including `Spot`, legacy `Low`, or `SpotPlus` | Failed |
| Explicit null, empty/whitespace, malformed or unrecognized value | Unknown |
| Configuration object unavailable, unreadable or incomplete | Unknown, not a default-Regular pass |

Compare recognized priority strings case-insensitively. The omission exception
is specific to this property and its documented default; it does not permit
other missing evidence to pass. Microsoft documents Regular as the default
for Compute VM/VMSS priority and for AKS `scaleSetPriority`.
Eviction policy is not the priority classifier or an alternative fallback.
Unusable/conflicting source evidence cannot produce a reassuring pass.

For a standalone Uniform VMSS, evaluate its model. For AKS, evaluate the desired
pool profile and every unambiguously owned observed backing model: any known
non-Regular priority fails; otherwise unresolved required evidence is Unknown;
otherwise Passed. Missing backing evidence is not an omitted priority property.
Different desired/model priorities are explained as observations, not diagnosed
as a pending operation or permanent drift. Zero scale does not change this
configuration check, and no instance enumeration is needed.

#### Implementation and limits

The VM change is intentional and approved: replace `isnotempty(evictionPolicy)`
recognition with direct priority plus its documented default, using the same
normalization/evaluation semantics as the new types. Keep `regularPriority`,
existing result statuses, prerequisite UI behavior and independent reservation
lifecycle behavior. No additional application ARM calls or new wire fields.
Malformed/conflicting cases require focused synthetic tests; direct priority
and eviction-policy recognition are not equivalent for every possible shape.
Direct-priority classification is implemented for all three resource types;
the application-only implementation gate was satisfied on 2026-12-08.

### Approved check 2: no Dedicated Host

Approved as recorded in the
[validation plan](../planning/odcr-coverage-resource-validation.md#check-2-dedicated-host-comparison-and-approved-decision).
Keep the existing `dedicatedHost` check and apply one configuration principle
to VMs, standalone Uniform VMSS and AKS pools: no Dedicated Host placement.
Use the shared [approved reference-value handling](#approved-reference-value-handling)
for omitted/null references versus unusable reference objects or IDs.

#### Sources and evaluation rule

| Resource/source | Dedicated-host evidence |
| --- | --- |
| VM, including a Flexible member VM | `properties.host.id` and `properties.hostGroup.id` |
| Uniform VMSS, including an AKS backing model | `properties.hostGroup.id` |
| AKS desired pool profile | `agentPoolProfiles[].hostGroupID` |

| Evidence | Check result |
| --- | --- |
| A dedicated host or host-group reference is configured on a required source | Failed |
| Readable configuration establishes that neither applicable reference is configured | Passed |
| Required source configuration is unavailable, incomplete or unreadable, or a reference is malformed | Unknown, unless another required source already establishes incompatibility |

An omitted optional host/host-group reference on a readable configuration
means no configured constraint; it is not the same as an unavailable source
object or a projection that discarded the field. Do not turn malformed
references into absence through string conversion or boolean defaults.

For a standalone Uniform VMSS, inspect its model. For AKS, inspect the desired
pool and every unambiguously owned observed backing model. Any configured
host group fails; otherwise unresolved required backing evidence is Unknown;
otherwise Passed. Explain differing desired/backing observations without
claiming update progress, instance application or actual allocation.
Zero scale does not waive an incompatible configuration or require instance
enumeration for this check.

#### Implementation and limits

The VM change is intentional and approved: the current query examines only
`properties.host.id`; add `properties.hostGroup.id`. Microsoft documents
host-group automatic placement as an alternative to selecting an individual
host. Synthetic host-group-only cases protect this distinction without
claiming live positive-case validation.

Reuse `reason`, `observedValue` and `resourceId` to distinguish a host from a
host-group reference. No new check key, result statuses, wire fields, host
resource GETs, permission checks or instance inventory are needed for this
check. Do not invent additional host constraints inside the VMSS VM profile.
Preserve reservation evaluation independently.

#### References

- [ODCR unsupported configurations](https://learn.microsoft.com/en-us/azure/virtual-machines/capacity-reservation-overview).
- [VM host and host-group properties](https://learn.microsoft.com/en-us/python/api/azure-mgmt-compute/azure.mgmt.compute.models.virtualmachineproperties?view=azure-python).
- [Dedicated Host automatic placement for VMs and Uniform VMSS](https://learn.microsoft.com/en-us/azure/virtual-machines/dedicated-hosts/how-to).
- [Uniform VMSS host-group property](https://learn.microsoft.com/en-us/azure/templates/microsoft.compute/2024-11-01/virtualmachinescalesets).
- [AKS Dedicated Host pools](https://learn.microsoft.com/en-us/azure/aks/use-azure-dedicated-hosts)
  and [agent-pool host-group property](https://learn.microsoft.com/en-us/azure/templates/microsoft.containerservice/2024-10-01/managedclusters/agentpools).

### Approved check 3: no availability set

Approved on 2026-12-07 with the applicability
clarification recorded in the
[validation plan](../planning/odcr-coverage-resource-validation.md#check-3-availability-set-comparison-and-approved-decision).
Keep the existing `availabilitySet` key. Availability-set membership is a VM
configuration check, not a generic prohibition on fault domains.
For applicable VM rows, use the shared
[approved reference-value handling](#approved-reference-value-handling).

#### Sources and evaluation rule

| Resource/evidence | Check result |
| --- | --- |
| VM with a configured `properties.availabilitySet.id` | Failed |
| VM with readable configuration establishing no availability-set reference | Passed |
| VM with unavailable/incomplete configuration or a malformed reference | Unknown |
| Standalone Uniform VMSS | Not applicable |
| Recognized standard AKS pool with profile type `VirtualMachineScaleSets` | Not applicable, regardless of backing-model visibility |

#### Implementation and limits

For VMs, preserve normal classifications and the existing availability-set
name/link. An omitted optional reference on readable configuration establishes
no configured membership; an unavailable source or a malformed reference does
not. Guard the current boolean-default path so unusable source evidence cannot
silently become Passed. Return an explicit result under the exhaustive
iteration-two contract; missing source evidence is not a successful check.

Uniform VMSS does not join a separate availability-set resource. Its placement
groups can have fault/upgrade domains, but those are not availability-set
membership. Evaluate `singlePlacementGroup` and series-specific placement
restrictions only in `vmssPlacementModel`; do not fail this check merely
because a model has fault domains.

Standard AKS VMSS-backed pools use Uniform orchestration, not Flexible.
Recognizing that pool type is sufficient for this structural Not applicable
result. Do not require a readable backing model, unique ownership or nonzero
capacity for this check, and do not infer Flexible backing from missing model
evidence. Other applicable checks still require their own model evidence.
Legacy AKS `AvailabilitySet` pools remain outside the agreed inventory scope.

Return explicit Not applicable for these aggregate types, not a Passed result
derived from a missing VM-only property. Explain that the resource type does
not use a separate availability set; do not require a model/resource link.
An unrecognized/unavailable resource type cannot establish applicability, and
a missing aggregate check result is not automatically Not applicable.
Zero scale does not change this rule.

No availability-set GETs, instance enumeration, new result statuses, check keys
or wire fields are needed. Reuse existing explanation fields and preserve
reservation evaluation independently.

#### References

- [ODCR unsupported deployment types](https://learn.microsoft.com/en-us/azure/virtual-machines/capacity-reservation-overview#limitations-and-restrictions).
- [VMSS placement groups versus availability sets](https://learn.microsoft.com/en-us/azure/virtual-machine-scale-sets/virtual-machine-scale-sets-placement-groups).
- [AKS support by VMSS orchestration mode](https://learn.microsoft.com/en-us/azure/virtual-machine-scale-sets/virtual-machine-scale-sets-orchestration-modes#basic-setup).

This approval supersedes the earlier draft requiring backing-model evidence
for an AKS availability-set Not applicable result. The implemented structural
Not-applicable result is independent of model visibility and ownership.

### Approved check 4: no proximity placement group

Approved on 2026-12-07 as recorded in the
[validation plan](../planning/odcr-coverage-resource-validation.md#check-4-ppg-comparison-and-approved-decision).
Keep the existing `proximityPlacementGroup` key. Unlike availability-set
membership, this check applies to all three resource types.
Use the shared [approved reference-value handling](#approved-reference-value-handling)
for both native source shapes.

#### Sources and evaluation rule

| Resource/source | PPG reference |
| --- | --- |
| VM, including a Flexible member VM | `properties.proximityPlacementGroup.id` |
| Uniform VMSS, including an AKS backing model | `properties.proximityPlacementGroup.id` |
| AKS desired pool profile | `agentPoolProfiles[].proximityPlacementGroupID` |

| Evidence | Check result |
| --- | --- |
| A PPG reference is configured on a required source | Failed |
| Readable configuration establishes no PPG constraint on every required source | Passed |
| Required source configuration is unavailable/incomplete or a reference is malformed | Unknown, unless another required source already establishes incompatibility |

An omitted optional PPG reference on a readable configuration means no configured
constraint. Missing source evidence or a projection-incomplete source is not an
omitted optional reference. Preserve normal VM classifications and the existing
PPG name/link, but guard the current boolean-default path so unusable source
evidence cannot silently become Passed.

For standalone Uniform VMSS, inspect its model. For AKS, inspect the desired
pool and every unambiguously owned observed backing model. Any configured PPG
fails; otherwise unresolved required evidence is Unknown; otherwise Passed.
The pool setting is per pool, not inherited from a cluster-wide value or another
pool. Explain desired/backing observations separately without diagnosing update
progress, permanent drift or instance application. A constraint on a required
source is incompatible even if other sources omit it or reference another PPG.

#### Implementation and limits

Zero scale does not waive a configured PPG constraint. Do not query PPG alignment,
physical data-center pinning or allocation to decide compatibility: the configured
constraint is sufficient regardless of running-instance count. No PPG-resource
GETs, instance enumeration, new check keys, statuses or wire fields are needed.
Reuse `reason`, `observedValue` and `resourceId`, identifying the desired-pool or
backing-model source where relevant. Preserve reservation evaluation independently.

Configured aggregate PPG cases, desired/backing differences and unavailable/
malformed evidence require synthetic tests, not provisioning or assumed live validation.

#### References

- [ODCR unsupported deployment constraints](https://learn.microsoft.com/en-us/troubleshoot/azure/virtual-machines/windows/capacity-reservation-cant-deploy-vm-vmss).
- [Uniform VMSS PPG property](https://learn.microsoft.com/en-us/azure/templates/microsoft.compute/2024-11-01/virtualmachinescalesets).
- [AKS per-pool PPG configuration](https://learn.microsoft.com/en-us/azure/aks/reduce-latency-ppg)
  and [agent-pool PPG property](https://learn.microsoft.com/en-us/azure/templates/microsoft.containerservice/2024-10-01/managedclusters/agentpools).

### Approved check 5: Ultra Disk capability disabled

Approved on 2026-12-07 following the controlled VM association experiment,
ARG visibility experiment and explicit agreement to assume omitted capability
means disabled. Evidence and limits are recorded in the
[validation plan](../planning/odcr-coverage-resource-validation.md#check-5-ultra-capability-experiments-and-approved-decision).
Keep the `ultraDisk` key; change its label to "Ultra Disk capability disabled".
This check applies to all three resource types.

#### Sources and evaluation rule

| Resource/source | Capability property |
| --- | --- |
| VM, including a Flexible member VM | `properties.additionalCapabilities.ultraSSDEnabled` |
| Uniform VMSS, including an AKS backing model | `properties.additionalCapabilities.ultraSSDEnabled` |
| AKS desired pool profile | `agentPoolProfiles[].enableUltraSSD` |

| Evidence on a readable source configuration | Check result |
| --- | --- |
| Explicit boolean `true` | Failed, regardless of attached disks or instance count |
| Explicit boolean `false` | Passed for this source |
| Capability property omitted; for Compute, also an omitted `additionalCapabilities` object | Passed for this source: assume disabled under the agreed reporting policy |
| Explicit null, empty/string/numeric value, malformed capability or malformed/null parent object | Unknown |
| Required source configuration unavailable, unreadable or incomplete | Unknown, not assumed disabled |

The omission rule is an explicit reporting assumption, not a proven Azure
service default. It applies only when the source configuration is otherwise
readable and the optional property or optional Compute parent is genuinely
omitted. A projection that discarded the property, an unavailable VM/model/pool
configuration, missing backing models or a missing check result must not
receive this assumption. Do not coerce strings or numbers into booleans.

For standalone Uniform VMSS, evaluate its model. For AKS, evaluate the desired
pool and every unambiguously owned observed backing model: any enabled
capability fails; otherwise unresolved required evidence is Unknown; otherwise
Passed. Desired false/omitted does not override backing true, and backing
false/omitted does not override desired true. Explain source differences
without diagnosing update progress or certifying instance application.
Zero scale does not waive an enabled capability.

#### Implementation and limits

Replace the current VM disk-array substring detector with this capability-only
rule. Do not retain disk-SKU detection as a fallback or add disk/instance
inventory, ARM disk GETs or Kubernetes access. The controlled VM had capability
enabled and zero data disks, yet association was rejected specifically for
Ultra capability; disabling capability on the same VM allowed association and
startup against the same size/zone reservation with quantity zero.

Reuse `reason`, `observedValue` and `resourceId`. Show Enabled, Disabled or
Unknown, distinguishing "assumed disabled: property omitted" from an explicit
false observation. For AKS, identify desired-pool/backing-model evidence where
relevant using existing explanation fields. Do not describe disk attachment
as the evaluated condition. Preserve reservation evaluation independently.

#### Backing-evidence reason precision

Clarified on 2026-12-08: "Required backing-model Ultra capability evidence is
unavailable" alone is too broad. Distinguish the observable causes below, using
existing `reason`, `observedValue` and `resourceId`, not a new evidence object.
These are synthetic diagnostic/contract cases, not claims of live inventory findings.

| Observable condition | Specific reason wording |
| --- | --- |
| Required pool ownership input is missing, for example node resource group | "The pool's node resource group is missing from inventory; backing VMSS ownership cannot be resolved." Identify the actual missing input. |
| Ownership inputs are usable, but no Uniform VMSS matches the pool | "No backing Uniform VMSS could be matched to this AKS pool in the returned inventory." |
| Candidate VMSS ownership is ambiguous between pools | "Backing VMSS ownership is ambiguous between AKS pools; the required models cannot be identified reliably." |
| A matched model's required configuration is missing or malformed | "A matched backing VMSS has missing or malformed model configuration; its Ultra capability cannot be evaluated." Distinguish missing from malformed when known. |
| The optional `additionalCapabilities` parent is explicitly null or malformed | "A matched backing VMSS has a null additionalCapabilities object; its Ultra capability cannot be evaluated." Say malformed instead when that is the observed condition. |
| `ultraSSDEnabled` is explicitly null or not a boolean | "A matched backing VMSS has a null Ultra capability value; expected true or false." For other invalid types, identify the type rather than coerce it. |
| The application is known to have discarded required source evidence | "The inventory projection did not retain the backing VMSS Ultra capability evidence." Do not infer this from ordinary ARG property omission. |

Use the matched model's existing `resourceId` where relevant; do not invent a
backing ID when no model was matched. If several models are involved, state
observed affected/total counts when available, rather than implying every model
is missing or unusable. Multiple unambiguously owned models are not themselves
ambiguous ownership; evaluate them all.

No match means no match in the returned inventory, not proof that no VMSS
exists in Azure. Do not guess missing permissions, indexing lag, tag problems
or deletion as the cause. Failed/truncated ARG queries retain the existing
explicit query-error path; do not turn them into a successful empty inventory
and a no-match reason.

Genuine optional flag/Compute-parent omission on usable configuration still
passes under the approved assumed-disabled rule. Zero scale alone supplies no
Unknown reason. A known enabled capability on another required source still
takes failure precedence over unresolved evidence.

ARG exposed true and false for the controlled VM, with an observed stale true
value before the false update appeared. This proves field visibility for that
VM, not universal freshness or direct VMSS/AKS rejection behavior. Known
unresolved/stale source evidence cannot certify a compatible current state.
The reporting assumption does not eliminate ARG's eventual-consistency limit.

#### References

- [Compute VM/VMSS Ultra capability property](https://learn.microsoft.com/en-us/dotnet/api/azure.resourcemanager.compute.models.additionalcapabilities.ultrassdenabled?view=azure-dotnet).
- [AKS per-pool Ultra capability](https://learn.microsoft.com/en-us/azure/aks/use-ultra-disks).

This decision supersedes both the earlier disk-only VM recognition and the
intermediate proposal to inspect actual disk usage or classify every omission
Unknown. Capability-only evaluation is implemented; the reporting assumption
and evidence limits remain unchanged.

### Approved check 6: LegacyVMNVA SLA eligibility

Approved on 2026-12-07 after inspecting Microsoft's built-in policy. Keep
`legacyVMNVA` and the existing label "Eligible for the ODCR capacity SLA (no
LegacyVMNVA tag)". This is an SLA exclusion, not an assertion that Azure blocks
CRG association. Preserve existing prerequisite rollup semantics without
describing a tagged resource as impossible to associate.

#### Sources and evaluation rule

| Resource | Required tag evidence |
| --- | --- |
| VM, including a Flexible member VM | The VM resource's own tags |
| Standalone Uniform VMSS | The VMSS resource's own tags |
| Standard VMSS-backed AKS pool | Each unambiguously owned backing VMSS resource's own tags |

| Evidence | Check result |
| --- | --- |
| `LegacyVMNVA` key present on any required resource, regardless of tag value | Failed: ODCR capacity SLA excluded |
| All required resources readable and key absent, including empty, omitted or null tag bags | Passed |
| Required source resource unavailable, tag data malformed or ownership unresolved | Unknown, unless a known tag already establishes failure |

On a readable resource, an empty, omitted or null `tags` bag represents an
untagged resource and passes. This explicit clarification supersedes the
earlier conservative Unknown treatment of absent/null tag bags. Do not confuse
an absent tag bag with a missing resource/model, a query that discarded tag
evidence or unresolved ownership; those cannot establish an untagged resource.

Match tag names case-insensitively and by complete key, not substring. The
current ARG `bag_has_key(tags, 'LegacyVMNVA')` expression already recognized
canonical/lowercase/uppercase keys in a synthetic ARG probe; preserve that
behavior. Empty, "false" or other values do not undo key presence. Do not copy
tag values into observations or decide tag application/reapply progress.

#### Implementation and limits

Microsoft's built-in policy
`e87a87f5-e6dd-4919-be21-abb0a4ea4630`, version 1.4.0, targets only
`Microsoft.Compute/virtualMachines` and
`Microsoft.Compute/virtualMachineScaleSets`. Its Modify operation writes
`tags['LegacyVMNVA']` on the matched resource; its default tag value is empty.
It does not target Uniform child instances. Publisher/offer conditions decide
policy application, not this check: any observed matching key is sufficient,
regardless of how it was applied.

Do not inspect Uniform instance tags, cluster/pool tags or resource-group/
subscription tags as substitutes for the required resource tags. Do not query
policy assignments/compliance to infer actual tag presence. The policy defines
the intended tagging surface; it does not prove arbitrary child tags can never
exist, and discovering those is not required by this contract.

Project only VMSS tag-evidence usability and case-insensitive key presence in the
existing inventory query; preserve evidence for every reconciled backing model.
VM evaluation needs the same availability guard so missing source evidence
cannot silently pass. Do not introduce a separate enrichment query/framework
or expose raw tags/values. Reuse existing result fields, identifying an offending
VM/model where appropriate.

For AKS, evaluate all unambiguously owned models, not an arbitrary one. A known
tag fails; otherwise missing/ambiguous required evidence is Unknown; otherwise
Passed. Zero scale changes nothing: readable untagged models can pass without
instance queries, count matching or desired/model capacity reconciliation.
Missing backing evidence remains Unknown, not a zero-scale exception.

#### References

- [Microsoft policy source, pinned version 1.4.0](https://github.com/Azure/azure-policy/blob/f00a11fea9d0ed9db48f9eed7d1fa04ff7a9810e/built-in-policies/policyDefinitions/Compute/MANAExistingVMNVASupport_Modify.json).
- [MANA opt-out tagging and ODCR SLA caveat](https://learn.microsoft.com/en-us/azure/virtual-network/accelerated-networking-mana-network-virtual-appliance-opt-out).
- [Azure tag-name casing semantics](https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-resources#tag-usage-and-recommendations).

This decision supersedes the earlier agreement/proposal for instance-tag
discovery and its completeness/count/fan-out machinery. Resource-tag evaluation
is implemented without instance discovery. Tag writes, reapply operations and
new infrastructure experiments remain unauthorized.
The [validation plan](../planning/odcr-coverage-resource-validation.md#check-6-policy-target-and-approved-decision)
records evidence and focused tests.

### Approved check 7: VMSS placement model

Approved on 2026-12-07 after AKS schema inspection
and Sweden Central SKU capability inspection recorded in the
[validation plan](../planning/odcr-coverage-resource-validation.md#check-7-placement-rule-and-approved-decision).
Keep `vmssPlacementModel`, its existing label and result statuses.

#### Sources and evaluation rule

| Resource | Required evidence |
| --- | --- |
| VM, including a Flexible member VM | Not applicable, unchanged |
| Standalone Uniform VMSS | Its model's `properties.singlePlacementGroup` and `properties.platformFaultDomainCount` |
| Standard VMSS-backed AKS pool | Those properties on every unambiguously owned backing Uniform model |

Use the native source of each setting, consistently with the other checks.
The inspected AKS `2024-10-01` profile schema exposes neither placement property;
do not fabricate profile defaults or require nonexistent profile fields.
Use backing models for these settings, not an arbitrary profile-or-model
fallback. Where checks have overlapping desired/backing settings, the existing
per-source combination rules still apply.

| Model evidence | Result |
| --- | --- |
| Explicit `singlePlacementGroup: true` | Failed |
| Valid positive integer fault-domain count greater than three | Failed |
| Explicit `singlePlacementGroup: false` and fault-domain count one | Passed: Max Spreading |
| Explicit false and fault-domain count two or three | Unknown unless a verified series-specific rule establishes compatibility/incompatibility |
| Missing/null/malformed required settings, incomplete model or unresolved required backing evidence | Unknown unless a known incompatible setting already establishes failure |

Do not coerce strings, booleans or invalid/nonpositive numbers into fault-domain
counts, or default omitted placement settings. A known incompatible setting
takes precedence over missing evidence. For an AKS pool, any unambiguously
owned incompatible model fails; otherwise any missing/ambiguous/unresolved
required model evidence is Unknown; otherwise all models passing gives Passed.

Count one means Max Spreading, not confinement to one physical fault domain.
Do not infer compatibility from zone count or instance count. Zero-scale models
use the same configuration rule, including failure for an incompatible model.
VM rows remain Not applicable; Flexible parent evaluation is not introduced.

#### Implementation and limits

Microsoft documents different series-specific fault-domain support, so counts
two/three must not receive a universal pass. No hardcoded family catalogue,
persisted SKU-format extension or live SKU lookup is approved for this check.
Absent sufficient existing evidence, return Unknown with a series-compatibility
explanation. The inspected Resource SKUs response exposed no VM ODCR-specific
fault-domain limit. Availability-set/disk capability limits are not substitutes.

The actual reservation's `platformFaultDomainCount` can constrain a consumer,
but checking a specific reservation belongs to later reservation matching, not
this intrinsic configuration check. Passing placement does not establish SKU
eligibility, target compatibility, applied instance configuration or allocation.

Reuse `reason`, `observedValue` and `resourceId` to show model placement settings
and an offending model where relevant. Do not diagnose update progress or
permanent drift. No instance queries, ARM enrichment, new result fields or
changes to independent reservation evaluation are needed.

#### References

- [Uniform VMSS ODCR placement restrictions](https://learn.microsoft.com/en-us/azure/virtual-machines/capacity-reservation-associate-virtual-machine-scale-set#limitations-of-scale-sets-in-uniform-orchestration).
- [Max Spreading and fault-domain settings](https://learn.microsoft.com/en-us/azure/virtual-machine-scale-sets/virtual-machine-scale-sets-manage-fault-domains).
- [Series-specific ODCR limitations](https://learn.microsoft.com/en-us/azure/virtual-machines/capacity-reservation-overview#limitations-and-restrictions).
- [Actual reservation fault-domain limit](https://learn.microsoft.com/en-us/javascript/api/@azure/arm-compute/capacityreservation?view=azure-node-latest#@azure-arm-compute-capacityreservation-platformfaultdomaincount).

This placement rule is implemented. Counts two/three remain Unknown without
verified series-specific evidence; no family catalogue or live SKU lookup was added.

### Approved check 8: Targeted SKU support

Approved on 2026-12-07 after API-version comparison, explicit user agreement
about genuine capability omission, and authorized quantity-zero/one probes in
Sweden Central. The
[validation plan](../planning/odcr-coverage-resource-validation.md#check-8-sku-capability-investigation-and-quantity-zeroone-probes)
records the capability matrix, quota constraints, successful allocations,
unsupported rejection, Microsoft Learn command and verified cleanup.
The single-field storage and explicit-null clarification was approved on
2026-12-08, superseding the earlier null-as-Unknown rule.

#### Sources and evaluation rule

Preserve `vmSkuSupport` and the existing
shared size/region catalogue lookup. Resolve support for Targeted reservations,
the explicit-CRG association used by this report. Use
`SupportedCapacityReservationTypes`, not `CapacityReservationSupported`, to
classify this requirement. Do not infer support from a family-name catalogue,
API-version acceptance, quota availability or current association.

The observed boolean is not a mandatory gate or fallback: F1s and B1ls both
advertised False plus Targeted and successfully reserved quantity one, verified
by ARM instance view. Conversely, an older SKU API reported True for
DeferredSpot-only sizes. Retain the source boolean for existing reference-data
consumers; do not silently rewrite it to agree with the ODCR result.

| Complete, usable catalogue evidence for the size/region | Result |
| --- | --- |
| Well-formed advertised type list includes Targeted | Passed, regardless of the boolean |
| Valid recognized type list excludes Targeted | Failed |
| `supportedCapacityReservationTypes` present with explicit null, including source capability omission | Failed, under the explicitly approved unsupported reporting assumption |
| Empty, malformed, wrong-type or unrecognized-only type evidence | Unknown |
| No Targeted token and unrecognized type values prevent a supported interpretation | Unknown |
| Required size/region/configuration unavailable, catalogue entry missing or lookup failed | Unknown |
| `supportedCapacityReservationTypes` key absent from the catalogue record | Unknown; ask an administrator to refresh the catalogue, never infer an explicit null |

Normalize the API's comma-separated type values consistently without substring
matching. A recognizable Targeted token in an otherwise well-formed list
establishes advertised Targeted support; other newly advertised type tokens do
not negate it. Distinguish an absent catalogue key from explicit null, unusable
values, projection loss and a missing record. Present null means no advertised
type value under the approved reporting policy; this includes a source omission
normalized to null and an explicit source null. The omission rejection for
L1ps_v5 supports the assumption, not universal empirical proof across all SKUs
or a separately tested explicit-null Azure response.

#### Applicability and combination

- **VM:** use the configured VM size and region.
- **Standalone Uniform VMSS:** use its model size and region, including zero
  scale; no instance inventory is required.
- **Standard VMSS-backed AKS pool:** evaluate the desired profile size and the
  size of every unambiguously owned backing model in the resource's region.
  Do not choose an arbitrary model or require identical sizes to pass.

A known unsupported required size takes precedence over missing evidence.
Otherwise incomplete required configuration/catalogue evidence is Unknown.
Passed requires all required size/region pairs to establish advertised
Targeted support. Zero scale does not waive the check. Pool/model differences
do not establish applied instance configuration or permanent drift.

#### Implementation and limits

Add only `supportedCapacityReservationTypes` to each SKU/region record, copying
the source capability value rather than persisting another support verdict.
Its expected value is the API's comma-separated string or explicit null.
Every newly refreshed, usable record includes the key; source omission becomes
explicit null. Do not coerce malformed/empty values or unsuccessful collection
into null. Preserve the existing `capacityReservationSupported` boolean and all
unrelated properties; add no evidence wrapper or source-state marker.

```json
{
  "capacityReservationSupported": false,
  "supportedCapacityReservationTypes": "Open,Targeted"
}
```

An old record without the new key is Unknown, with the reason:
"Reservation-type information is missing from the SKU catalogue for this size
and region. Ask an administrator to refresh the SKU catalogue." A present null
instead fails with an explanation that no reservation-type value is reported
and is treated as unsupported under the reporting policy. Malformed values,
missing records and read failures need their own specific Unknown reasons.

Reuse the existing snapshot/generation and explicit refresh workflow. Old
entries remain readable but cannot be reclassified using a field they discarded.
Refresh supplies the key, not necessarily a non-null value. Do not add
automatic migration, live per-resource ARM/SKU calls, hidden refreshes during
report evaluation, a generic enrichment framework, decision migration or
changes to browser preferences. Deduplicate required size/region pairs using
the existing lookup mechanism.

Reuse `reason`, `observedValue` and `resourceId` for advertised types, the
unsupported-omission assumption and unavailable evidence. Passing this check is
not a quota, physical-capacity, target-reservation, VMSS-placement, allocation or
association-permission guarantee. Other prerequisite and reservation checks stay
independent. The Microsoft Learn boolean-only selection command produced
demonstrated false negatives in the test environment; its documented condition
does not override the approved reporting rule.

#### Focused tests

Focused sanitized cases must cover False plus Targeted passing; True plus
DeferredSpot-only failing; present null failing regardless of boolean; source
omission becoming a present null; explicit source null failing; absent catalogue
key Unknown/refresh needed; empty/malformed/wrong-type/unrecognized evidence
Unknown; token parsing; missing pairs/read/collection failures; mixed
desired/model sizes; missing/multiple models; failure precedence and zero scale.
Assert malformed values and failures are never converted into null, and no
wrapper, boolean rewrite or automatic refresh is introduced. The single-field
catalogue change and type-aware evaluation are implemented and covered by
focused catalogue, storage and prerequisite tests.

### Approved check 9: hibernation capability disabled

Approved on 2026-12-07 after the controlled same-VM association experiment
recorded in the
[validation plan](../planning/odcr-coverage-resource-validation.md#check-9-hibernation-capability-evidence-and-approved-decision).
Add the ninth requirement with key `hibernation` and label "Hibernation
capability disabled"; do not replace or rename any existing key.

#### Sources and evaluation rule

For VMs, read
`properties.additionalCapabilities.hibernationEnabled`, including VM rows that
are members of Flexible VMSS.

| Evidence on the required VM configuration | Result |
| --- | --- |
| Explicit boolean true | Failed |
| Explicit boolean false | Passed |
| Flag genuinely omitted from a readable, usable additional-capabilities object | Passed under the approved disabled-by-default reporting assumption |
| Optional additional-capabilities parent genuinely omitted from readable, usable VM properties | Passed under the same approved assumption |
| Explicit null/malformed parent or flag, unavailable source properties or projection loss | Unknown |

Inspect source/parent type and key presence before normalization. Strings such
as `"false"` are malformed boolean evidence, not false. The omission policy is
an explicit reporting assumption, not an ARM/ARG claim that every omitted value
was observed as false. Missing required configuration cannot supply the
optional-omission default. Unknown results must be retained explicitly, like
every other result under the exhaustive iteration-two contract.

Use the failure reason: "Hibernation capability is enabled. Azure does not
support associating this VM with a capacity reservation group." The failure
depends on the capability, not current power state, guest extension presence
or whether the VM has ever hibernated. Do not add lifecycle tracking,
hibernate/resume actions, guest/OS-disk enrichment or an operation-readiness
check.

Standalone Uniform VMSS and recognized
standard AKS `VirtualMachineScaleSets` pools return Not applicable. Hibernation
is unsupported on Uniform orchestration; this classification does not depend
on scale, backing-model visibility/ownership ambiguity or a readable model
capability flag. A zero-scale aggregate remains Not applicable. Do not
fabricate an AKS profile hibernation flag or infer disabled capability from a
missing backing model. Flexible-member VM rows continue to use the VM rule.

#### Evidence and limits

In the isolated test subscription, the same
`Standard_D2s_v5` VM with explicit true was rejected while running and normally
deallocated, with HTTP 409 explicitly citing "Hibernation capability".
Changing the same VM's flag to false, restarting it and associating while
running succeeded. A matching zone/size reservation remained at quantity zero;
no actual hibernation was needed. All lab resources were deleted and ARM
absence verified.

The controlled experiment read capability through ARM. It does not establish
true/false ARG visibility or freshness relative to ARM. Synthetic cases cover
explicit false, optional-parent omission and structural aggregate applicability;
omission remains an approved reporting assumption, not observed explicit false.

#### Implementation and focused tests

Project only the VM flag and enough
source/parent presence/usability evidence through the existing ARG query; no
new ARM calls or instance inventory. `hibernation` is included in shared requirement
metadata, evaluation, explicit checklist resolution, report/issue filters and
exports as one coordinated change. Keep the
other eight keys, schema 4, canonical IDs, decisions, audit, browser preferences,
reservation evaluation and existing VM power-state display unchanged.

Cover true failing while running or deallocated; false passing; genuine
flag/parent omission passing; null/string/malformed/unavailable evidence
Unknown; and structural aggregate Not applicable at zero scale and with missing
or ambiguous backing evidence. Assert missing projection evidence is not
defaulted to Passed and Not applicable is not counted as Passed. Synthetic
null/malformed and omitted-flag cases are contract tests. Passing this requirement does not imply overall supportability,
assignment, allocation or reserved capacity. This check is implemented;
synthetic edge cases remain contract tests, not additional Azure experiments.

### Deferred candidate: explicit capacity reservation opt-out

On 2026-12-07 the user deferred candidate check 10,
`disableCapacityReservationAssignment`, outside the current implementation slice.
The approved requirement set remains the eight existing keys plus `hibernation`;
do not add a tenth key, placeholder Unknown/Not-applicable result, feature
registration check or additional enrichment.

The public Compute schema introduces this property in API `2026-04-01` and
describes true as opting out of implicit or explicit association with any
reservation type. Its VM path is
`properties.capacityReservation.disableCapacityReservationAssignment`; the
Uniform model path is under
`properties.virtualMachineProfile.capacityReservation`. The inspected AKS
profile has no corresponding native flag.

Property omission cannot establish that ARG exposes this new field.
An omission-as-not-opted-out policy is not approved.

The authorized isolated test first found that explicitly supplying
`reservationType: "Targeted"` on the CRG was rejected; omitting it succeeded,
and GET reported Targeted with a matching quantity-zero reservation. VM creation
with opt-out true then failed HTTP 400, stating that
`Microsoft.Compute/OpenCapacityReservation` was not enabled. A read-only
feature GET confirmed NotRegistered. No VM was created; both isolated groups
were deleted with ARM 404 verification. No feature registration was performed.

The user's hypothesis that this flag probably concerns Open Capacity
Reservations is retained as a hypothesis, not a proven Open-only scope rule:
the observed feature gate does not override the broader public property
description. ARG true/false visibility, association errors/behavior and
existing-VM editability remain untested. Do not infer creation-only mutability,
Targeted incompatibility or a disabled flag from the failed creation.

See the
[deferred check-10 evidence](../planning/odcr-coverage-resource-validation.md#check-10-candidate-explicit-capacity-reservation-opt-out).
Any future investigation needs fresh explicit authorization for the relevant
environment and any subscription-wide feature changes. No such changes are
authorized by the completed lab.

### Approved schema-4 prerequisite contract

Approved on 2026-12-08 after reviewing representative VM, Uniform VMSS and AKS
payloads. Use one exhaustive prerequisite-result principle for every evaluated
resource type. This supersedes both sparse VM compaction and the intermediate
proposal for sparse VMs plus exhaustive aggregates/type-specific defaults.

Keep the common response envelope, canonical identities, decisions, browser
preferences and schema version 4. Do not add aggregate reservation fields, new
decision/preference formats or a new status vocabulary. The narrow catalogue
evidence extension required by check 8 is the only persisted reference-data
exception for this slice. Its single-field representation and application-only
implementation were separately approved on 2026-12-08. No commit, push or
deployment is authorized.

- Preserve the eight existing requirement keys and add approved `hibernation`
  as the ninth. Every evaluated VM, standalone Uniform VMSS and standard
  VMSS-backed AKS pool returns exactly one result per definition: nine results
  currently, including Passed and Not applicable. Preserve the existing
  definition order and append `hibernation`; return results in definition order.
  Projection must not strip Passed results for any resource type.
- Result statuses remain `Passed`, `Failed`, `Unknown`, and `Not applicable`.
  Each result carries `key` and `status`; reuse optional `reason`,
  `observedValue` and `resourceId`. Labels and standard failure reasons remain
  shared in metadata. Retain explanations needed to distinguish an assumed
  compatible value from an explicit observation, including on Passed checks.
  An Unknown reason identifies the required source and observable cause, such
  as no backing match, ambiguous ownership, unusable configuration or an invalid
  field, rather than only saying "evidence unavailable". Use the same specific
  underlying cause across affected checks when appropriate; do not invent
  separate field failures when the entire backing model is unmatched.
  No generic evidence/enrichment object or additional count fields are needed.
- Add `applicableResourceTypes` to every
  `metadata.odcrRequirements.definitions` entry. Use normalized ARM types:
  `microsoft.compute/virtualmachines`,
  `microsoft.compute/virtualmachinescalesets`, and
  `microsoft.containerservice/managedclusters/agentpools`. Six checks apply to
  all three; `availabilitySet` and `hibernation` apply only to VMs;
  `vmssPlacementModel` applies only to the two aggregate types.
- Not applicable depends only on these recognized inventory types, not scale,
  flag values, backing visibility or ownership ambiguity. Applicable missing
  source evidence yields an explicit Unknown result, unless known
  incompatibility takes precedence; it does not change applicability.
- Remove `metadata.odcrRequirements.defaultStatus` in the coordinated update.
  Do not introduce `defaultStatusByResourceType` or reconstruct omitted results
  as Passed. Missing, duplicate or unexpected keys, an empty evaluated array,
  invalid statuses or results inconsistent with declared applicability are
  contract defects. Surface them explicitly through existing error handling;
  never silently hide an applicable check or produce a reassuring Supported
  result. Unknown is a valid explicit result for insufficient source evidence,
  not permission to emit an incomplete result array.
- Preserve `odcrRequirements: null` together with
  `odcrSupportabilityStatus: null` for a prerequisite domain not evaluated/
  implemented. This is not an empty successful checklist or nine Unknown
  results. Missing evidence encountered by an implemented evaluation is
  represented by explicit Unknown results instead.
- `odcrSupportabilityStatus` uses existing values: any Failed result gives
  `Unsupported`; otherwise any Unknown gives `Unknown`; otherwise all applicable
  checks Passed gives `Supported`. Not applicable is excluded from successful
  check counts; it is not a Passed result. All supported types have applicable
  checks, so an all-Not-applicable set cannot yield Supported.
- Reservation fields remain null for aggregates, even when prerequisites are
  Supported or Unsupported. Prerequisite results never modify configured CRG
  fields, the backing-CRG warning, reservation facets or manual decisions.

Illustrative metadata definition excerpt; all nine definitions declare
applicability in the complete response:

```json
{
  "key": "vmssPlacementModel",
  "label": "VMSS placement model",
  "applicableResourceTypes": [
    "microsoft.compute/virtualmachinescalesets",
    "microsoft.containerservice/managedclusters/agentpools"
  ]
}
```

Synthetic Supported VM prerequisite fragment:

```json
{
  "resourceType": "microsoft.compute/virtualmachines",
  "odcrSupportabilityStatus": "Supported",
  "odcrRequirements": [
    { "key": "regularPriority", "status": "Passed" },
    { "key": "dedicatedHost", "status": "Passed" },
    { "key": "availabilitySet", "status": "Passed" },
    { "key": "proximityPlacementGroup", "status": "Passed" },
    {
      "key": "ultraDisk",
      "status": "Passed",
      "observedValue": "Disabled (assumed)",
      "reason": "The optional Ultra capability property was omitted; treated as disabled under the reporting policy."
    },
    { "key": "legacyVMNVA", "status": "Passed" },
    { "key": "vmssPlacementModel", "status": "Not applicable" },
    { "key": "vmSkuSupport", "status": "Passed" },
    { "key": "hibernation", "status": "Passed" }
  ]
}
```

The drawer shows eight Passed checks, not nine. Aggregate rows follow exactly
the same nine-result shape, with availability set and hibernation Not applicable
and seven applicable checks. The validation plan records representative
Supported, Unsupported, Unknown and not-evaluated acceptance cases.

### Applicability and source rules

Applicable model-dependent configuration checks inspect the standalone model,
or the desired pool profile and every unambiguously owned observed backing
model. Structural applicability is decided first: approved check 3 does not
require backing evidence for a recognized standard VMSS pool, and check 9 is
also structurally Not applicable to aggregates. Checks do not prove that
instances applied that configuration. Multiple models remain evidence for one
pool; never select one arbitrarily or weight the report by model/instance count.

For each applicable check, a directly observed incompatible setting on a
relevant source is Failed. Otherwise missing required evidence is Unknown.
Passed requires every required source to establish compatibility. Different
values are not automatically failures: two different ODCR-supported sizes can
both pass the size check. A pool/model discrepancy is not by itself a permanent
failure or proof of an operation in progress.

| Requirement key | Applicability and evidence summary |
| --- | --- |
| `vmSkuSupport` | Approved for all three types: resolve every distinct required size/region using the shared catalogue's `supportedCapacityReservationTypes`. Advertised Targeted passes regardless of boolean; a recognized list excluding Targeted or present null fails. Absent catalogue key, unusable evidence and missing records/read failures are Unknown. Evaluate desired pool and every owned model; do not infer support from a family name or silently refresh per resource. See approved check 8 above. |
| `regularPriority` | Approved for all three types: use direct priority and the documented Regular default when the property is omitted on a readable configuration. Known non-Regular values fail; unavailable/malformed evidence is Unknown. See approved check 1 above. |
| `dedicatedHost` | Approved for all three types: VM host or host-group reference; Uniform model `properties.hostGroup.id`; pool `hostGroupID`, plus every owned backing model. A configured constraint fails; verified absence on readable configuration passes; unavailable/malformed required evidence is Unknown. See approved check 2 above. |
| `proximityPlacementGroup` | Approved for all three types: VM/model `properties.proximityPlacementGroup.id`; desired pool `proximityPlacementGroupID`, plus every owned backing model. A configured constraint fails; verified absence on all readable required sources passes; unavailable/malformed required evidence is Unknown. Zero scale does not waive the check. See approved check 4 above. |
| `ultraDisk` | Approved: capability-only evaluation for all three types. VM/model `properties.additionalCapabilities.ultraSSDEnabled`; desired pool `enableUltraSSD`, plus every owned backing model. True fails; false or genuine optional-property/Compute-parent omission on readable configuration passes under the agreed disabled assumption; unavailable/null/malformed required evidence is Unknown. No disk detection/fallback. See approved check 5 above. |
| `legacyVMNVA` | Approved: VM resource tags or each unambiguously owned VMSS resource's tags only. Case-insensitive key presence fails regardless of value; readable untagged bags pass; unavailable/malformed required evidence is Unknown. No Uniform instance discovery, capacity reconciliation or cluster/pool-tag substitution. See approved check 6 above. |
| `vmssPlacementModel` | Approved: VM rows remain Not applicable. Evaluate every required Uniform model: explicit single-placement true or valid fault-domain count above three fails; false plus count one passes; counts two/three without verified series-specific compatibility, or missing/malformed required evidence, are Unknown. No AKS profile defaults or target-reservation comparison. See approved check 7 above. |
| `availabilitySet` | Approved: structurally Not applicable for standalone Uniform VMSS and recognized standard AKS `VirtualMachineScaleSets` pools, including zero scale and missing/unreadable/ambiguous backing evidence. Do not confuse VMSS fault domains with availability-set membership. VM reference/absence/unusable evidence yields Failed/Passed/Unknown respectively. See approved check 3 above. |
| `hibernation` | Approved new ninth key: structurally Not applicable for standalone Uniform VMSS and recognized standard AKS `VirtualMachineScaleSets` pools, independently of scale/backing visibility. VM flag true fails, false or genuine optional flag/parent omission passes under the approved reporting assumption, and unusable evidence is Unknown. Flexible-member VM rows follow the VM rule. See approved check 9 above. |

Only a check's approved absence/default rule can establish no configured
constraint; absence of its source object or an unreadable/projection-incomplete
source cannot. Maintain an explicit, source-specific omission/default allowlist
with documentation and sanitized fixtures. Distinguish absent, explicit null,
empty and malformed values before normalization. Only explicitly approved
source-specific rules may supply defaults: check 1 uses the documented Regular
default; check 5 assumes omitted Ultra capability disabled as a reporting
policy; checks 2/3/4 treat omitted or explicitly null optional references as
unconfigured under the matrix below; check 6 treats empty/omitted/null tag bags
on readable resources as untagged; check 8 treats a present null reservation-type
value as unsupported
(including genuine source omission), not an absent old catalogue key or missing
record; check 9 assumes genuine optional
hibernation flag/parent omission means disabled on readable VM configuration.
Other unproven defaults remain Unknown; never apply generic
falsy-to-Passed rules or confuse missing source evidence with optional omission.

Placement follows approved check 7 independently of `capacityReservationSupported`.
False single-placement plus count one establishes Max Spreading compatibility;
counts two/three need verified series-specific evidence, otherwise Unknown.
Neither "fault domains <= 3" nor a SKU support boolean is a universal pass.
Do not extend persisted SKU formats, hardcode a family catalogue or add live
SKU calls for this check.

### Approved reference-value handling

Approved on 2026-12-08 for Dedicated Host/host group, availability-set and PPG
references. These rules apply only where the check is applicable and the
required source configuration is readable, usable and retains the relevant
fields. They do not change structural applicability or the separate
boolean/tag/SKU null policies.

| Reference evidence | Check result |
| --- | --- |
| Optional reference property genuinely omitted | Passed: no configured constraint |
| Optional reference explicitly null | Passed: no configured constraint |
| Valid configured reference in the expected shape | Failed |
| Compute reference object present but empty, such as `{}` | Unknown |
| Compute reference object has missing/null/blank/malformed `id` | Unknown |
| Wrong-type reference value | Unknown |
| Required source configuration missing/unusable, or relevant fields known to have been discarded | Unknown, not inferred absence |

Compute sources expose optional reference objects, such as
`properties.hostGroup`; AKS profiles expose direct ID properties such as
`hostGroupID`. For the latter, genuine omission or explicit null passes, a
valid configured ID fails, and blank/malformed/wrong-type values are Unknown.
In particular, `"hostGroup": null` passes but
`"hostGroup": {"id": null}` is Unknown. Inspect the reference shape and key
presence before normalizing the ID; do not collapse these cases with generic
falsy conversion.

Evaluate each applicable native reference and every required owned backing
model. A known configured constraint takes failure precedence over Unknown;
otherwise unresolved required evidence is Unknown; otherwise all verified
absent/null references pass. A null desired-pool reference cannot override a
configured backing constraint. Zero scale does not waive required evidence.
No host/host-group, availability-set or PPG resource GET is required.

Null/empty/malformed distinctions above are
approved defensive contract rules, not additional live validation. Use
synthetic fixtures for reference-shape cases. These reference rules are implemented; their defensive
test coverage is not a claim that every malformed shape was observed in Azure.

### Resource-tag evidence and completeness

Approved check 6 requires only flags from the existing VM/Uniform model inventory.
There is no child-instance query, parent-batch/fan-out budget or instance-count
threshold for this prerequisite. Reuse existing inventory subscription batching,
pagination, canonical ownership and error handling. ARG failure/truncation must
surface explicitly, never become an empty successful inventory.

Do not infer allocation or model application from resource tags. Treat inventory
as eventually consistent observations; recognized conflicting/stale evidence
cannot establish a compatible current state. Do not diagnose update progress,
measured staleness duration or permanent drift without evidence. Query time
does not establish underlying property freshness.

### UI, report and export behavior

Approved and implemented locally on 2026-12-08.

The table, loading skeleton and CSV place Prerequisite status immediately
after ODCR coverage and before Reservation status.

Reuse the prerequisite status column and existing prerequisite drawer. For
every evaluated resource type, allow the badge to open the checklist for
Supported, Unsupported and Unknown rows. Hide structurally Not-applicable
checks entirely: no entries, green icons or separate Not-applicable group.
Show the applicable Passed, Failed and Unknown checks. For Supported rows,
expand Passed by default so all applicable checks are visible and green.
Keep explanations for assumed/defaulted Passed results visible where needed.
Explain desired/profile versus backing-model evidence in existing check
observations/reasons, without adding resource-detail sections to the decision
editor or a general backing-resource browser.

For check counts, the applicable denominator is Passed + Failed + Unknown:
eight for VMs, including Flexible members, and seven for either aggregate type.
A Supported VM shows Passed (8/8); a Supported Uniform VMSS or AKS pool shows
Passed (7/7). Not applicable contributes to no check numerator or denominator.
For any per-check population measure, exclude resource types to which the
check does not apply; an empty applicable population cannot imply 100% success.
Resource-level totals and percentages retain their existing evaluated-resource
denominators and one-canonical-resource weights. Do not drop a resource merely
because some of its checks are Not applicable.

The overall prerequisite badge and report tiles use existing Supported,
Unsupported and Unknown categories. Preserve not-evaluated semantics for null
domains. Issue rows count Failed/Unknown checks once per canonical resource,
including when several instances/models have the issue. Active prerequisite
issue filters, table/export values and drawer reconstruction use the same
explicit-result/applicability resolver, without missing-result defaults.
Preserve current VM detail behavior and
VM-only results, except for the explicitly approved priority recognition,
host-group detection, availability-set/PPG/tag evidence guards, capability-based
Ultra evaluation, type-aware SKU support and the new hibernation check.

Reservation status/allocation for aggregates still display Not implemented.
Association/reservation report populations remain not evaluated for them,
independently of evaluated prerequisites. Do not change the existing VM
association formula in this slice. Preserve all type/zone/Flexible/CRG filters,
configured pool-only CRG display, compact icons/names, resource weights,
decision/audit storage and unaffected Usage/Allocation Events behavior.

### Final iteration-two slice review

Reviewed against the application implementation on 2026-12-08, after the ARG
boolean transport correction and prerequisite-column reorder. This review is
limited to configuration prerequisites; it does not reopen the approved rules,
claim new Azure lifecycle evidence or approve aggregate reservation work.

| Approved requirement | Current implementation |
| --- | --- |
| `regularPriority` | Native VM/profile/pool priority; documented omitted-Regular default; all required owned models; no eviction-policy fallback |
| `dedicatedHost` | VM host and host group, model host group and desired-pool direct ID; native null/reference-shape rules |
| `availabilitySet` | Guarded VM reference check; structural aggregate Not applicable |
| `proximityPlacementGroup` | VM/model reference and desired-pool direct ID; every required source |
| `ultraDisk` | Native capability only; strict booleans and explicit omitted-disabled assumption; desired plus owned-model precedence |
| `legacyVMNVA` | Complete case-insensitive VM/VMSS resource-tag key presence, independent of value; no pool/instance-tag substitution |
| `vmssPlacementModel` | False/count-one Passed; true or valid count above three Failed; unresolved two/three Unknown; VM Not applicable |
| `vmSkuSupport` | Raw `supportedCapacityReservationTypes`; Targeted tokens, explicit null, old absent keys and unusable/read-failure evidence distinguished; all required pairs deduplicated |
| `hibernation` | Strict native VM capability and omitted-disabled assumption, independent of power state; structural aggregate Not applicable |
| Exhaustive schema 4 | Nine ordered explicit results; applicability metadata; no default status or sparse compatibility; malformed contracts rejected; null domains preserved together |
| Drawer/report/filter/export | Shared resolver; Not applicable hidden/excluded from check counts; eight/seven/seven applicable checks; Supported opens Passed expanded; assumptions retained |
| Column order | ODCR coverage, Prerequisite status, Reservation status in populated rows, loading skeleton and CSV |
| Retrieval and iteration-one preservation | Existing ARG query set/scopes/filters/batching/pagination; unchanged VM ARM enrichment; no aggregate/instance/SKU retrieval or hidden refresh added; identities, decisions, zone pairs and null aggregate reservations preserved |

Implementation evidence is in the
[prerequisite tests](../../tests/services/test_odcr_prerequisites.py),
[inventory/transport tests](../../tests/services/test_odcr_resource_inventory.py),
[endpoint tests](../../tests/functions/test_odcr_coverage_bp.py),
[SKU tests](../../tests/services/test_compute_skus.py),
[frontend-model tests](../../tests/integration/test_report_model.py),
[web-asset tests](../../tests/integration/test_web_assets.py) and
[demo tests](../../demo/tests/demo.test.js). The
[validation record](../planning/odcr-coverage-resource-validation.md#iteration-two-local-implementation-verification-2026-12-08)
separates full-suite checkpoints, targeted follow-ups, sanitized browser checks
and synthetic transport-shape verification. Final local verification passed
**857 Python tests, 209 subtests** and **16 demo tests**; syntax checks were clean.

**Resolved in-slice diagnostic gap:** the
[backing-evidence precision requirement](#backing-evidence-reason-precision)
requires affected/total counts when several owned models are observed.
The initial review reproduced a synthetic two-model case whose Ultra Unknown
reason omitted "1 of 2 models", despite correct classification. The subsequent
local correction prefixes each multi-model Failed/Unknown reason with per-cause
affected/total counts over known owned models, before adding desired-pool or
unresolved-ownership evidence. Six focused regression cases protect this
reporting detail. Classification and precedence remain unchanged; no new wire
fields, queries, discovery or changes to the nine rules were needed.

No additional missing check or classification rule was identified in this
review. Intentional limits are not unimplemented requirements: catalogue
records without reservation-type evidence need administrator refresh; missing
records/read failures remain Unknown; placement counts two/three need verified
series evidence; zero scale does not infer allocation; ARG observations do not
certify freshness or model application. Candidate check 10, readiness/RBAC,
non-VMSS pools/NAP and aggregate association/allocation remain excluded.

## Future iteration: aggregate association and allocation (unapproved draft)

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
- Synthetic ownership example: two AKS pools with two matched backing VMSS
  and one standalone Uniform VMSS produce **three resources**, not five.

Instance counts may appear as labeled supporting details, never as implicit
weights in coverage percentages. Do not sum shared reservation capacity once
per resource; this report is not a replacement for ODCR Usage.

Preserve existing VM reservation evaluation and report-population formulas.
Iteration two changes only the explicitly approved prerequisite rules,
serialization and drawer/check-count behavior above. Planning totals use
all canonical resources after applicable filters. Evaluation tiles show an
explicit not-evaluated count and use evaluated rows as their percentage
denominator, labeled accordingly. New rows with null results are not Passed,
Unsupported, Unknown, assigned or Not associated. With a VM-only population,
the current evaluated counts, percentages and interactions remain equivalent.
No new allocation-derived association status is implemented for aggregates.

## Existing implementation touchpoints

- [Coverage inventory and enrichment](../../services/odcr_coverage.py):
  VM query, schema-4 metadata/validated projection, prerequisite orchestration, and
  single-reservation/per-VM lifecycle reconciliation.
- [Configuration prerequisites](../../services/odcr_prerequisites.py): all nine
  rules, required-source combination, catalogue interpretation and result validation.
- [Aggregate inventory](../../services/odcr_resource_inventory.py): ARG queries,
  projected-boolean normalization, shared canonical ownership, internal backing
  evidence and aggregate zone mapping.
- [SKU catalogue service](../../services/compute_skus.py) and
  [store](../../storage/compute_sku_store.py): raw reservation-type persistence
  through the existing snapshot workflow and deduplicated report-time reads.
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

## Approval and later-work gates

Iteration two is prerequisites-only, as defined above. Its exhaustive API and
drawer/count contract and single-field SKU catalogue representation were
approved on 2026-12-08, followed by application-only implementation approval.
The slice is implemented locally, with the diagnostic-detail gap resolved as
recorded in the final review above. Commits, pushes and deployment remain unauthorized.
The resource-tag check requires no child-instance
inventory and does not approve ARM instance enumeration or allocation work.

Aggregate association/allocation requires separate approval for a future iteration.
Before that work, finalize its status labels, explicit association facet,
model/instance application distinction, per-workload intersections, per-zone
matching, shared-pressure explanations and bounded/deduplicated ARM budget.
Keep the draft above as research, not finalized wire enums. In particular,
`latestModelApplied` concerns the entire VMSS model, not just CRG application.
Regional/cross-subscription matching, unreadable resources, pagination and
non-atomic evidence need contract tests; the existing VM single-reservation
evaluator and reservation-wide metrics cannot be applied unchanged.

Non-VMSS AKS pools/NAP, association-process readiness and automatic decision
migration are not implicit follow-up work.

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
- [ARG supported tables and resource types](https://learn.microsoft.com/en-us/azure/governance/resource-graph/reference/supported-tables-resources):
  lists VMSS VM children under `ComputeResources`, not `Resources`.
- [MANA NVA opt-out](https://learn.microsoft.com/en-us/azure/virtual-network/accelerated-networking-mana-network-virtual-appliance-opt-out):
  documents `LegacyVMNVA` for Uniform VMSS and its ODCR SLA caveat.
- [Compute VMSS 2024-11-01 properties](https://learn.microsoft.com/en-us/azure/templates/microsoft.compute/2024-11-01/virtualmachinescalesets)
  and [AKS pool 2024-10-01 properties](https://learn.microsoft.com/en-us/azure/templates/microsoft.containerservice/2024-10-01/managedclusters/agentpools):
  property paths for prerequisite checks; a property description is not proof
  of an omitted-field default.
- [Compute priority values and Regular default](https://learn.microsoft.com/en-us/javascript/api/@azure/arm-compute/knownvirtualmachineprioritytypes?view=azure-node-latest)
  and [AKS pool priority default](https://learn.microsoft.com/en-us/dotnet/api/microsoft.azure.powershell.cmdlets.aks.models.agentpool.scalesetpriority?view=az-ps-latest):
  source-specific defaults approved for check 1, not a general missing-evidence
  fallback.

References were consulted on 2026-12-04. Documented capability is not treated as
proof that a property is populated in every returned resource.
The resize/lifetime-identity clarification was cross-checked on 2026-12-07;
no permanent one-to-one backing-VMSS guarantee was established.
The ARG instance-table, LegacyVMNVA and prerequisite-property references were
cross-checked on 2026-12-07 without changing Azure resources.
