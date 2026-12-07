# ODCR resource types: Azure validation plan

## Status and purpose

Iteration-one implementation plan finalized on 2026-12-07 and implemented with
repository-owned sanitized regression cases. The
[feature specification](../specs/odcr-coverage-resource-types.md) owns the
target contract and behavior. Existing VM features are preserved while API and
frontend consumers migrate together, without old-schema compatibility code.

The infrastructure experiments completed on 2026-12-04 and cleanup was verified.
The remaining lab sections preserve research questions, procedures, outcomes
and exceptions, not current provisioning instructions. Further infrastructure
tests require fresh tenant/subscription checks and approval.

## Evidence for implementation

Reuse the existing observations and sanitized cases rather than repeating the
successful lab. Supported completed AKS paths retained matching pool/model CRG
references; transient updates could differ. The original tenant's absent-pool/
present-backing reference does not establish its origin or unsupported status.
Iteration one displays the pool reference only and an observed mismatch
tooltip. Allocation and instance application are not inferred.

Local-only evidence is retained under
`%USERPROFILE%\.copilot\session-state\6e522d73-c5d5-4fd1-9669-7759e4fae376\files`.
The `odcr-lab-20261204` directory contains the ledger, timestamped snapshots,
final invariants, execution exception, and cleanup confirmation.
`odcr-resource-validation-cases.json` contains sanitized observations and
expected canonical rows for future tests. The original-tenant discovery is in
`odcr-vmss-aks-arg-evidence.json`. These files are not repository fixtures or
application API contracts; keep raw tenant-specific evidence out of commits.

### Application verification

Iteration-one implementation was checked locally on 2026-12-07:

- Full repository pytest run: **654 passed, 143 subtests passed**.
- Final affected Coverage, ARG, decision/storage, frontend-model, demo-contract
  and web-asset tests: **122 passed, 141 subtests passed**.
- `node --test demo\tests\demo.test.js`: **11 passed**, including static packaging.
- `git diff --check` and Pylance syntax checks passed.
- Integrated-browser checks with an in-memory sanitized mixed inventory verified
  type filtering, zero desired count, not-evaluated populations, resource icons,
  pool identity/backing-CRG details, warning hover/keyboard focus, and pool editing.

Architecture-review follow-up on 2026-12-07:

- Affected service, endpoint, frontend-model, asset, demo-contract and discovery
  tests: **92 passed, 141 subtests passed**. Static demo tests: **11 passed**.
- Inventory fan-out and mixed-resource decision visibility now live in services;
  listing and authorization continue to share canonical ownership reconciliation.
- Coverage-only frontend helpers are feature-owned. Null-evaluation facets use
  stable `not_evaluated` keys independently of their display label.
- Resource type follows Deployment. Names have no disclosure; only the accessible
  icon identifies type in the Name column. The decision-focused editor retains
  the icon/name and existing header context, without resource-type fields, ARM
  IDs or additional resource details.
- Browser assertions at 1440px and 390px confirmed nonblank charts, zero clipped
  legend buttons, viewport-contained CRG tooltips, keyboard focus/Escape, and
  not-evaluated selection/clearing. Warning positioning follows focus scrolling.
  Grouped legend controls remain keyboard-reachable through their scroll viewport.

Chart-selection and local decision follow-up on 2026-12-07:

- Vendored ECharts runtime tests verify persistent selection and clearing for
  grouped/ungrouped charts, including Not evaluated slices. Browser checks
  confirm segment and legend clicks select and clear the same report facet.
- A controlled VM decision round-trip against the running local API verified
  Required, priority edits, Not required, clearing, reloads and audit metadata.
  Decision storage was verified as loopback Azurite before writing. The
  test-created entity was removed with ETag protection, and the API confirmed
  the VM's original unmarked state was restored. No Azure resource was modified.
- Frontend-model/web-asset tests: **55 passed, 47 subtests passed**.
  Static demo tests: **14 passed**.

The repository-owned fixture is `tests/fixtures/odcr-resource-inventory.json`. Synthetic
multiple-model/replacement cases verify identity invariants, not Azure lifecycle
claims. Existing VM storage keys/audit and version-1 browser preferences are
covered by repository regression tests. No live Azure queries, provisioning,
decision-table changes or production deployment were performed for this slice.
Post-deployment confirmation against an existing real VM decision remains a
release check, not a local-test claim.

## Iteration-one implementation plan

The [aligned response contract](../specs/odcr-coverage-resource-types.md#aligned-response-contract)
is the source of truth. Documentation updates do not themselves implement the
feature or authorize new Azure provisioning.

- One common row shape for VMs, Uniform VMSS and AKS pools. Use `resourceType`
  as the discriminator, not an additional `resourceKind` wire field.
- Retain the existing count/metadata/value envelope; use schema version 4.
- Use `logicalZones` / `physicalZones` arrays for VMs too; regional arrays are
  empty and unavailable physical mappings remain null.
  Order logical zones deterministically and keep corresponding physical zones
  in that order. Do not sort the arrays independently; unresolved partial
  physical mappings yield null while known pairs remain internal working data.
- Keep singular `capacityReservationGroupId` / `capacityReservationGroupName`.
  Keep scalar `matchingCapacityReservationId` / `matchingCapacityReservationName`
  for existing VM features; return null for new types. Do not add
  `capacityReservations` or aggregate CR matching. VM CR names/links, details,
  exports and reservation evaluation remain available; new types show CRG only.
- Optional `typeDetails` contains only UI-used specifics: VM Flexible flag;
  Uniform VMSS desired count; AKS cluster ID/name, node RG and desired count.
  Common pool `name` is its pool name; do not duplicate it in details.
- Preserve shared decision/audit and Business Context contracts. Keep ownership
  evidence and backing inventories as backend working data. Only the observed
  backing CRG ID/name and matched VMSS name are added to AKS `typeDetails` for
  the mismatch tooltip.
- Use bounded parallel ARG discovery, then reconcile subscription + node RG +
  ownership tag in memory before logical-resource filters. Derive each pool's
  documented ARM address from its caller-visible cluster/profile; do not add
  ARM calls merely to obtain a returned child ID.
  Store decisions under this pool ID, not a backing VMSS ID. Retain matched
  backing IDs/configuration internally without assuming a lifetime one-to-one
  relationship; backing changes do not change the logical decision key.
- Resolve model CRG for VM/VMSS; AKS common fields use the pool property only,
  never the backing reference as fallback. When a backing model is uniquely
  resolved, include `typeDetails.backingVmssCapacityReservationGroupId` and
  `backingVmssCapacityReservationGroupName` (null for absent ID/unavailable name),
  plus `backingVmssName` from the existing inventory.
  Omit them when backing comparison evidence is unavailable.
- Keep resource details out of the coverage decision editor. If the backing **CRG ID** differs
  from the pool-configured **CRG ID**, including one absent reference, show a
  warning emoji next to the CRG name or dash. The multiline tooltip says that
  Capacity Reservation Group configurations differ, then lists `Node pool CRG:`
  and `VMSS CRG:` with full IDs or `None`, and the VMSS name in parentheses on
  the VMSS line. Do not mention ARG in user-facing warning text.
  Compare IDs case-insensitively. No drawer, warning
  object or new ARM calls; do not label the configuration unsupported or claim
  persistent drift/allocation failure. Missing comparison evidence is not
  itself a mismatch.
- Deliver rows, icons, configured CRG names and links,
  applicable filters/local type filter, coverage editing and planning tiles.
  Default to all three types. One VMSS/pool counts as one resource, including
  at zero instances. Preserve existing VM features, not just backend calculations.
- No additional ARM enrichment for new types. Existing VM lifecycle evaluation
  and ARM calls remain unchanged. New-type power state, reservation metrics/
  status, supportability status and requirements are null: displayed as
  Not implemented, never Passed, assigned, Not associated or zero allocation.
  Defer instance enumeration, model application, allocation/SLA conclusions,
  prerequisites and live operation/identity-permission checks.
  Reservation/prerequisite availability is handled independently in shared
  report helpers, not by a blanket resource-wide evaluated flag.

### Implementation sequence

1. Extend ARG inventory and shared ownership reconciliation; normalize the
   aligned response and preserve existing VM enrichment/projection semantics.
2. Extend canonical ID and caller-visibility validation for mixed-type decisions;
   reuse the existing store, audit and normalized VM keys.
3. Migrate Coverage consumers/fixtures to schema 4 in the same release. Reuse
   the common table/card/editor and add only minimal type details, icons,
   resource-type filtering and the AKS backing-CRG tooltip.
4. Update dashboard null handling and evaluated/not-evaluated populations.
   Validate VM-only equivalence, mixed-resource counting, filters and exports.

No generic resource plugin framework, dual scalar/array contract, automatic
decision migration or broad warning framework is needed.

### Deployment and state that survives reload

Deploy API/UI changes together; reload refreshes transient row/filter state.
Do not add schema-3 fallback UI or duplicate legacy zone/Flexible fields.
Shared helpers must preserve their existing unaffected consumers.

See the specification's
[persistent-state review](../specs/odcr-coverage-resource-types.md#deployment-and-persistent-state-review).
Explicit release checks:

- Existing Azure Table VM decisions retain the same normalized resource ID,
  subscription partition, SHA-256 row key, decision/note/priority and audit
  columns. No migration is needed for the current VM records; verify an
  existing record loads and edits after deployment.
- An unresolved VMSS decision does not transfer to a pool when ownership later
  resolves, nor vice versa when visibility changes. Reload cannot move that
  persisted record. Flag this limitation; a transfer requires a separately
  approved migration, not automatic copying or deletion.
- A pool's decision key is its normalized agent-pool ID; replacement nodes or
  discovered backing IDs do not move it. A differently named replacement pool
  has a new key. Deletion/recreation at the same ARM address reuses the old key
  and may expose an existing decision; reload does not clear stored decisions.
  Preserve that existing store behavior and flag it without adding incarnation
  tracking or automatic migration.
- Browser preference schema/key version 1 remains unchanged: Global Scope and
  Unmarked ownership survive reload. Keep them intact; zones, local filters
  and the new type selector are not stored there.
- App Scope, Business Context and shared SKU/zone reference formats remain
  unchanged. Do not reset stored configuration or reference data for this API
  shape change. Flag any additional persistent-format change before release.

### Focused validation when implementing this slice

Use existing test runners and a small set of sanitized repository-owned
fixtures/cases, not session-local paths or a live tenant. No new Azure lab is
required merely to validate the first-iteration contract. Synthetic backing
replacement/multiple-match cases validate invariants, not observed Azure
lifecycle behavior:

1. Existing standalone/Flexible VM columns/cards, CR names/links, decisions,
   status/prerequisite evaluation, filters, report results and exports remain
   equivalent after array-field and `typeDetails` migration.
2. Uniform VMSS and AKS rows use the same common fields; no speculative details
   or duplicate pool-name/resource-kind fields are emitted.
3. Deduplication remains stable under resource-type and cluster-group filtering;
   zero-scale resources count once and unresolved ownership is not guessed.
4. AKS column uses only the pool CRG. Validate equal IDs, case-only differences,
   both absent, pool absent/backing present, two different IDs, pool present/
   backing absent and unavailable backing evidence. Only observable mismatches
   show the icon; absent pool/present backing shows a dash plus the reference
   tooltip, not fallback. Details and tooltip work on keyboard focus and hover.
5. Null requirements/statuses do not trigger the existing default-Passed or
   anything-except-Not-associated-is-assigned behavior. Dashboard populations
   and evaluated/not-evaluated counts are explicit; evaluation percentages use
   evaluated rows with a labeled denominator. Active evaluation filters do not
   select unevaluated rows; Flexible criteria select VMs only.
6. Mixed-type decision edits round-trip with audit; visibility checks reject
   out-of-scope IDs, Flexible parents, instance IDs and resolved backing aliases.
7. New aggregate rows do not enter ARM instance/lifecycle enrichment. Existing
   VM calls, ARG batching/pagination and surfaced failures are preserved.
8. No `capacityReservations` in the first-iteration response. Scalar matched CR
   fields retain existing VM values and are null for aggregates. Validate
   current VM CR display, not just internal calculation.
9. Pre-change decision records and browser preferences remain usable without
   migration, reset or rekeying. There is no old/new-contract fallback path.
10. Multi-zone output preserves logical/physical correspondence, including
    partial missing mappings. Reservation/prerequisite null handling works
    independently so later enrichment of one domain needs no report redesign.
11. Replacing discovered backing IDs or presenting several synthetic matches
    does not change a pool's decision key or planning weight. No arbitrary
    single-model CRG comparison is produced from multiple matches.

## Iteration-two follow-up

Close multi-zone/regional matching, incomplete visibility and node-replacement
evidence gaps before implementing aggregate evaluation. Reuse original
three-zone observations and fixtures where possible. Later work adds applicable
prerequisites, observed/application counts, reservation matching/allocation and
status explanations with bounded enrichment. Do not repurpose the current
reservation-wide metrics as per-workload instance counts.

Effective identity permissions, operation tracking, additional prerequisite
samples, zero-quantity/empty CRGs and shared reservation pressure remain deferred.
Non-VMSS pools/NAP and automatic decision migration are separate scope changes.

## Lab documentation cross-check (research record)

Microsoft's [AKS CRG guide](https://learn.microsoft.com/en-us/azure/aks/use-capacity-reservation-groups)
currently documents:

| Operation | Documented behavior |
| --- | --- |
| `az aks create --crg-id` | Associates the default system pool during cluster creation |
| `az aks nodepool add --crg-id` | Associates a new user pool, or a new system pool with `--mode System` |
| `az aks nodepool update --crg-id` | Associates an existing pool; currently documented as Preview |
| Existing zonal pool update | Rolling cordon/drain and reboot to apply the change |
| Existing regional user pool update | Scale the user pool to zero before association during preview |
| Existing regional system pool | Create an associated replacement system pool; never scale the existing system pool to zero |

The [managed-cluster ARM schema](https://learn.microsoft.com/en-us/azure/templates/microsoft.containerservice/2024-10-01/managedclusters)
places `capacityReservationGroupID` inside individual
`properties.agentPoolProfiles[]` entries. The
[agent-pool GET contract](https://learn.microsoft.com/en-us/rest/api/aks/agent-pools/get?view=rest-aks-2024-10-01)
also exposes it as `properties.capacityReservationGroupID`.

Therefore:

- The cluster-create CLI option targets the initial system pool. It is not
  evidence of a separate, cluster-wide CRG property or an inheritance default.
- CRG association is **not universally create-only**: subsequent pool creation
  and preview pool updates have documented paths.
- A cluster GET's embedded pool profile and an agent-pool GET are separate
  representations of per-pool configuration. Whether each retains the property
  for each creation/update path is an empirical question.
- Neither creation-time association nor later association is established as the
  cause of the missing AKS property in the original tenant. An out-of-band
  VMSS change, API-version differences, or projection differences also remain
  hypotheses; do not infer history from current state.

The guide specifies Azure CLI 2.56+ generally and `aks-preview` 20.0.0b7+ for
the existing-pool update scenario. Check actual command help, API support, and
preview requirements at execution time. Do not silently install/upgrade shared
CLI tooling or register preview features.

## Lab research questions

These were the questions guiding the completed experiments. The results below
record which were answered and which remain deferred; they are not all open
implementation decisions.

1. What do ARM and ARG return after each supported association path: absent,
   explicit null, empty string, or the expected CRG ID?
2. Is an association supplied at cluster creation confined to the initial pool?
3. Does a new user/system pool retain its CRG field in both AKS representations?
4. Does preview attachment to an existing pool populate the same fields?
5. Can ARG omission be distinguished from ARM omission or API-version behavior?
6. For a fresh, non-AKS Uniform VMSS, which model, instance, association, and
   allocation properties are populated?
7. How do model drift, partial model application, zero instances, and
   overallocated reservations differ?
8. Does ownership reconciliation remain stable during zero scale and rollout,
   and what evidence is available when it does not?

## Lab preflight and approval gate

Before any writes:

- Verify the expected tenant and subscription after the operator signs in.
  Record their identifiers in local run evidence, not this repository.
  Pin every Azure operation to the approved subscription; never rely only on
  a changing default account.
- Inventory only the approved test scope. Do not reuse the original tenant's
  resources or carry its resource IDs into mutation commands.
- Choose an approved region, one zone, one Linux image, and one small VM SKU
  supported by both AKS system pools and ODCR. Verify SKU restrictions,
  regional/family vCPU quota, reservation eligibility, and actual capacity.
  The smallest/cheapest VM SKU is not necessarily AKS-system-pool compatible.
- Check Compute, ContainerService, Network, and ManagedIdentity provider
  registration, policy restrictions, and role-assignment permission.
- Use a dedicated test resource group, CRG, user-assigned cluster identity,
  and custom AKS node resource-group name. Record all created resource IDs.
- Approve the identity's documented Contributor assignment only on the dedicated
  test resource group containing the CRG. Keep any networking roles similarly
  scoped. Do not grant subscription-wide roles for convenience.
- Approve estimated hourly cost, maximum reservation quantity, maximum running
  instances, run deadline, and cleanup ownership. Include disks, networking,
  AKS tier, and unused reserved capacity. Budgets/tags are not spending caps.
- Confirm preview/tooling changes separately. If unavailable, record the
  existing-pool update case as Blocked and continue other approved cases.

### Lab footprint

Run standalone VMSS tests first, delete their compute, then reuse the CRG for
AKS tests. Use one cluster, one one-node system pool, and at most one one-node
user pool at a time; allow one extra node for an approved rollout.

The lab's planned ceiling for the initial single-zone tranche was **three concurrent
instances and three reserved units**, with quota checked for both consumed and
unused reservations. The execution exception is recorded in the results.
These limits are not approval for another lab.

One system node is a disposable lab configuration, not a production
recommendation. Keep autoscaling and optional addons off. Disable standalone
VMSS overprovisioning. Do not allow unconstrained surge or automatic capacity
growth.

Use SSH public-key authentication, no public SSH access, and only the outbound
networking needed for provisioning. Do not fetch AKS kubeconfig or touch the
operator's Kubernetes context merely to inspect ARM properties.

## Lab evidence protocol

Capture a timestamped baseline, the sanitized mutation inputs/result, and the
same reads after completion. Preserve the selected ARM API version and CLI /
extension version so that different client behavior is distinguishable.

### Read surfaces

| Surface | Required fields |
| --- | --- |
| Cluster ARM GET | Matching `agentPoolProfiles[]` entry, CRG property presence/value, node RG, pool type, size, zones, desired count, identity type |
| Pool ARM GET | `capacityReservationGroupID` presence/value, provisioning/power state, pool type, size, zones, count, upgrade settings |
| VMSS ARM GET | Orchestration mode, profile CRG link, placement/fault-domain settings, SKU, capacity, upgrade policy, ownership tag keys used for mapping |
| VMSS instance list / GET | ID, instance ID, zone, CRG link, `latestModelApplied`, provisioning/power status |
| Reservation ARM GET with instance view | SKU/quantity, zone, associated IDs, allocated IDs, utilization/current-capacity fields |
| ARG cluster and VMSS queries | The same available configuration fields and canonical ownership join from the feature spec |
| ARG type discovery | Whether separate agent-pool or VMSS-instance child rows appear at all |

Start with AKS `2024-10-01` and Compute `2024-11-01`, matching the original
discovery. If a property differs or a write requires another version, compare
reads with the API version used by that operation and a current supported
stable version. Record the version difference; do not label it an ARG problem
until ARM versions have been compared.

For each expected CRG property, record **hasProperty**, raw value, and normalized
ID independently. Do not flatten absent, null, and empty values into one string.
Do not treat a successful CLI command as proof of association.

Follow every ARM/ARG continuation token. The lab protocol recommended querying
ARG every 30 seconds for at most 10 minutes after ARM convergence.
Record time to first observation and stable observation. A timeout is
Inconclusive for ARG convergence, not proof the field will never appear.

Normalize ARM IDs case-insensitively. Compute, per workload:

- Desired count versus actually listed instances.
- Instance IDs with the expected CRG link.
- Intersection of its instance IDs with reservation-associated IDs.
- Intersection with reservation-allocated IDs.
- Total reservation quantity and shared reservation allocation pressure.

Keep evidence in local run storage with test ID and UTC timestamps. Save
allowlisted resource properties and sanitized request bodies, not tokens,
authorization headers, kubeconfigs, SSH private keys, or unfiltered CLI debug
logs. Sanitize reusable fixtures before adding them to the repository.

## Test matrix

The tables below define the experiments; actual outcomes appear in the
execution record. P0 formed the approved first tranche, including the separately
approved preview case. K09-K11 were explicitly approved extensions. Other P1
cases remain deferred.

### Standalone Uniform VMSS

| ID | Priority | Action | Observation / success criterion |
| --- | --- | --- | --- |
| V01 | P0 | Create a fresh zonal, non-AKS Uniform VMSS with one instance and a compatible one-unit CRG supplied at creation | Explicit Uniform mode, `singlePlacementGroup=false`, compatible fault domains, profile CRG in ARM/ARG, instance CRG, and reservation association/allocation verified independently; no AKS classification |
| V02 | P0 | Increase reserved quantity before scaling 1 -> 2, then scale 2 -> 0 -> 1 | Each live instance's association/allocation is checked; the parent and model link persist at zero; desired/observed counts differ explicitly during transitions |
| V03 | P0 | After deleting the first VMSS, create a fresh unattached two-instance zonal Uniform VMSS with Manual upgrades; attach the model, update one instance, then the other | Capture baseline, model-only link, one updated instance, and full convergence. Establish whether model/instance/reservation evidence exposes a partial state rather than treating the model link as full allocation |
| V04 | P1 | With no other CRG consumers, test the documented zero-quantity reservation path for an existing zonal VMSS, then increase quantity to its allocated count | Distinguish an empty CRG from a compatible zero-quantity reservation; record allocation lists and reservation pressure without inventing instance-level SLA guarantees |
| V05 | P1 | Attempt a disposable incompatible `singlePlacementGroup=true` association, preferably through validation before allocation | Capture provider rejection or actual behavior and exact settings; do not silently repair the prerequisite and report a pass |
| V06 | P1 | Recreate an unattached regional Uniform VMSS and follow the documented deallocate -> associate -> apply required model updates -> start sequence | Compare with zonal attachment; establish deallocated-state evidence and allocation transition |

For V03, maintain enough matching reserved quantity for the intended test. A
model-only or partial state may be brief or not exposed as documented; preserve
the observations instead of forcing an expected result.

The [Uniform VMSS guide](https://learn.microsoft.com/en-us/azure/virtual-machines/capacity-reservation-associate-virtual-machine-scale-set)
documents Manual model application separately from Automatic/Rolling behavior,
and different existing-regional versus zonal attachment procedures.
Explicitly request Uniform mode: current CLI defaults must not determine it.

### AKS creation versus later association

Retain the initial system pool throughout. Create/delete disposable user pools
sequentially so the lab does not accumulate nodes.

| ID | Priority | Action | Observation / success criterion |
| --- | --- | --- | --- |
| K01 | P0 | Create a new cluster with a user-assigned identity, one zonal system node, custom node RG, and `az aks create --crg-id` | Compare the system pool's cluster profile, pool GET, backing model, instances, reservation evidence, and ARG; determine exactly where the create-time CRG is retained |
| K02 | P0 | Add a one-node user pool without `--crg-id` to that cluster | Test, rather than assume, no cluster-wide inheritance; retain the CRG-bearing initial system pool as a control |
| K03 | P0 | Delete the control user pool, then add a differently named user pool with `az aks nodepool add --crg-id` | Compare persisted CRG properties with K01; verify reserved-quantity headroom before allocation |
| K04 | P0 | Scale that associated user pool 1 -> 0 -> 1, with autoscaling disabled | Pool identity remains discoverable at zero; record whether backing VMSS/tag evidence remains available and reappears consistently |
| K05 | P0, conditional Preview | Delete the prior user pool; create a zonal user pool without a CRG, then use the documented `az aks nodepool update --crg-id` path | Capture before/during/after profile/model/instance fields, rollout behavior and surge; compare with K01/K03 to test the creation-versus-update hypothesis |
| K06 | P1 | Add a new system pool using `nodepool add --mode System --crg-id`, while retaining the original system pool | Establish that the feature is not restricted to the initial system pool; compare fields with a newly added user pool |
| K07 | P1, conditional Preview | Create a regional user pool without a CRG, scale it to zero, attach using the supported path, then restore one node | Validate the documented regional-user-pool procedure using compatible regional reservation capacity; never apply this to the system pool |
| K08 | P1 | Supply an empty CRG when adding a disposable pool | Capture the documented warning/no-association behavior and distinguish it from a zero-quantity compatible reservation and authorization failure |
| K09 | Approved extension | Add a user pool explicitly targeting CRG B while the initial system pool targets CRG A | Pool profile, child API, backing model, instances, ARG, and reservation allocation all identify B; initial pool remains on A |
| K10 | Approved extension | Add a new system pool without a CRG, retaining the initial system pool on A | Verify independently that later system pools do not inherit A; do not infer this from the user-pool control |
| K11 | Approved extension | Replace the disposable system pool with a differently named system pool explicitly targeting B | Verify independent per-pool association for system pools and unchanged initial-pool association with A |

K06 must not overlap with a disposable user pool if that would exceed the
approved footprint. K07 needs separately approved regional reservation setup;
do not mix regional and zonal assumptions or expand the footprint silently.

K09-K11 were explicitly approved during execution. Run them sequentially:
use A=2/B=1 for the user-pool case, then A=1/B=2 for two-node disposable
system-pool cases, preserving the three-unit total. Retain the initial system
pool and never exceed three nodes.

`agentPoolProfiles[]` is the cluster representation of actual pool configuration
and reported state, not a catalogue of reusable templates or node VM instances.
Use supported `az aks nodepool` / agent-pool API operations to add or edit pools;
not every property is mutable. See
[Create node pools](https://learn.microsoft.com/en-us/azure/aks/create-node-pools)
and the
[agent-pool create/update contract](https://learn.microsoft.com/en-us/rest/api/aks/agent-pools/create-or-update?view=rest-aks-2024-10-01).

For K05/K07, inspect actual command availability first. Unsupported preview,
feature registration, or permissions produce a Blocked result, not a reason to
patch the AKS-managed VMSS directly.

**Do not directly modify an AKS-managed backing VMSS to manufacture the original
tenant's discrepancy.** Supported AKS paths are the experiment. If those do not
reproduce the discrepancy, leave the original cause unresolved; use sanitized
fixtures for that observed shape rather than an unsupported infrastructure edit.

### Cross-cutting discovery and report-contract checks

| ID | Priority | Check | Evidence required |
| --- | --- | --- | --- |
| X01 | P0 | Repeat spec inventory/ownership queries at each stable state | Non-AKS VMSS maps once as VMSS; each supported pool maps once as pool, not also its backing VMSS; custom node RG is handled without name parsing |
| X02 | P0 | Compare ARM and ARG property presence over time | Separate service persistence, API serialization, ARG projection, and indexing delay; test separate child-resource discovery rather than presuming it |
| X03 | P1 | Deploy a two-zone Uniform VMSS with compatible reservations in each zone | Validate plural zones/reservations and per-instance intersections; require an explicit revised capacity/budget envelope first |
| X04 | P1 | Use an existing approved read-only identity/scope to compare pool-only or VMSS-only visibility, if available | Retain readable logical resources and mark missing evidence Unknown; do not create broad roles or alter existing access just to run this case |
| X05 | P1 | Shared-reservation pressure from two disposable standalone consumers | Establish per-workload intersections versus shared totals; remain within the approved maximum and avoid attributing a shared reservation's full capacity to each row |

Application icons, filters, decision writes and dashboard rendering were not
implemented during the lab; they are now covered by application regression tests.
The retained sanitized evidence covers unattached/
attached VMSS, partial model application, zero instances, AKS creation, pool
addition and pool update. Its expected canonical IDs and resource weights
support implementation tests; the observation bundle is not the target API
contract and must not dictate obsolete response fields.

## Lab execution order and stop conditions

1. Approve scope, quota, cost, identity permissions, and any preview tooling.
2. Create dedicated networking/CRG resources; run V01-V03, recording each state.
3. Delete standalone compute and verify reservation association/allocation lists
   are clear before reusing its capacity. Do not change reservation placement
   in place if recreation is required.
4. Create the AKS identity and scoped access, then run K01-K04.
5. Run K05 only if explicitly approved and supported; otherwise mark Blocked.
6. Review findings before any P1 expansion. Run P1 cases only within an
   explicitly approved revised envelope where needed.
7. Collect final evidence, clean up, and update the feature spec with measured
   results and any remaining unknowns.

Stop mutations if tenant/subscription differs, quotas or costs exceed approval,
unexpected production/shared resources appear in scope, prerequisite
permissions are missing, or a deployment would require unapproved networking,
role, preview, or SKU changes. Capture failures; do not repeatedly retry
capacity failures across new regions/SKUs without approval.

## Results and decision record

### Executed scope and tooling

- Sweden Central, zone 1, Linux `Standard_D2as_v5`; verified regional SKU
  eligibility and vCPU quotas before creation. `Standard_D2s_v5` was rejected
  as a candidate because it did not advertise ODCR support in that region.
- Dedicated main/node resource groups, custom networking, user-assigned AKS
  identity, and Contributor access only on the dedicated main group.
- Azure CLI `2.94.0`; AKS reads `2024-10-01`, Compute reads `2024-11-01`,
  ARG `2022-10-01`. AKS Kubernetes version `1.36`.
- K05 used session-local `aks-preview 22.0.0b17`; those packages were removed
  after the test without changing shared CLI extensions.
- Intended maximum: three concurrent instances and three reserved units,
  three-hour cleanup deadline. No monetary cap was imposed by the operator.
  A temporary reserved-quantity exception is recorded below.
- Standalone VMSS were deleted before AKS allocation tests. No application
  workloads, kubeconfig changes, or direct AKS-managed VMSS edits were used.

### Outcomes

| ID | Outcome | Measured result / limitation |
| --- | --- | --- |
| V01 | Pass | Fresh associated Uniform VMSS: model ARM/ARG, instance link, and reservation allocation agreed |
| V02 | Pass | 1 -> 2 -> 0 -> 1; parent/model link persisted at zero and reservation consumer lists were empty |
| V03 | Pass | Manual attachment exposed model-only 0/2, partial 1/2, and complete 2/2 linked/allocated instances |
| K01 | Pass | Initial system pool retained A in profile, child GET, ARG, VMSS, instance, and allocation evidence |
| K02 | Pass | Later user pool without a CRG did not inherit A |
| K03 | Pass | Explicit later user-pool association retained A across all inspected surfaces |
| K04 | Pass | 1 -> 0 -> 1 retained pool identity, backing VMSS/tag, and CRG references |
| K05 | Pass, Preview | Existing zonal user-pool attachment populated desired AKS fields before model application; completed state agreed across surfaces |
| K06 | Covered by K11 | Explicit new-system-pool association exercised using B rather than repeating A |
| K09 | Pass | New user pool explicitly used B while the initial system pool remained on A |
| K10 | Pass | New two-node system pool without a CRG did not inherit A |
| K11 | Pass | New two-node system pool explicitly used B; original one-node system pool remained on A |
| X01 | Pass, sampled | Original inventory and final lab query deduplicated correctly; final exact documented join returned two unique pool IDs for three nodes |
| X02 | Pass, sampled | Creation/update persistence and transient ARG/ARM differences captured; no separate agent-pool ARG rows observed |
| V04-V06, K07-K08, X03-X05 | Not run | Deferred zero-quantity/empty CRG, incompatible placement, regional, multi-zone, partial-visibility, and shared-pressure experiments |

Final pre-cleanup invariants were checked independently: two logical pools,
three listed physical instances, three matching allocated instance IDs, and
three reserved units across A/B. These validate discovery/counting inputs,
not application dashboard or decision behavior, which is not implemented.

### Findings and execution exceptions

- Neither later user nor system pools inherited the cluster-create CRG.
  Explicit per-pool A/B configuration worked independently.
- Supported create and preview-update paths retained the AKS property. The
  original tenant's missing field remains unexplained; absence is still not
  evidence of no backing association.
- During K05, desired pool configuration changed before the backing VMSS.
  ARG also lagged or temporarily omitted a pool. Pending application and
  incomplete evidence must not become false success or permanent failure.
- The zero-scale reservation evidence showed no consumers. An early display
  count incorrectly counted a PowerShell null as one; the raw snapshots were
  correct. No zero-scale reservation-lag finding is claimed.
- K11 initially encountered an in-progress managed-cluster update. Activity
  evidence showed a policy-triggered update; its operation subsequently ended
  with `AKSOperationPreemptedByDelete`. The exact operation was confirmed
  terminal before resuming only K11; no operation was forcibly aborted.
- An initial resume-driver error briefly raised combined reserved quantity
  from three to four, without adding nodes. It was corrected to A=1/B=2
  before retrying K11. This breached the planned reserved-unit ceiling;
  final invariants do not establish continuous compliance with that ceiling.
  The local correction record preserves the exception.

### Evidence retained

The local run ledger and timestamped JSON snapshots use the V/K/X case names
above. They include allowlisted ARM/ARG projections, reservation instance views,
sanitized mutation inputs, final invariants, and cleanup evidence. A separate
sanitized observation bundle contains synthetic resource identifiers and
expected canonical rows weighted one each for future implementation tests.
No tenant identifiers, tokens, private keys, or kubeconfigs were added to the
repository.

ARG observations were sampled around mutations and stable states. They do
not establish continuous polling coverage or first-seen/stable indexing
latency for every case. The final documented ownership join was executed
against the dedicated main/node groups; X01 does not claim the exact joined
query was rerun at every intermediate snapshot.

### Record format for further approved experiments

For each future test record:

```text
Test ID / timestamp / outcome: Pass, Fail, Blocked, or Inconclusive
Approved scope and tool/API versions
Sanitized operation inputs and resulting resource IDs
Cluster profile CRG: property present? raw value?
Agent pool CRG: property present? raw value?
VMSS model CRG and instance CRG counts
Desired / observed / associated / allocated instance counts
Reservation quantity and shared pressure
ARG first-seen / stable times and ownership cardinality
Conclusion, limitations, and local evidence paths
```

An outcome is Pass when the stated evidence question is answered and invariants
hold; the service need not reproduce the original missing-field shape.
Contradictory behavior is recorded as a finding, not relabeled to fit a
hypothesis.

The completed first tranche used the following completion criteria:

- Compare initial-system-pool creation, new-user-pool creation, and existing-pool
  update, or explicitly identify the blocked path.
- Confirm standalone Uniform VMSS association through model, instance,
  reservation, and ARG evidence.
- Explain the observed zero/partial states without confusing association,
  allocation, or number of logical coverage resources.
- Update the specification's property-precedence and completeness rules from
  evidence, without asserting an unproven cause for the original tenant.
- Confirm cleanup or explicitly hand off a costed list of resources retained
  with the operator's approval.

## Cleanup

Completed at **2026-12-04 17:49 UTC**. ARM absence checks confirmed deletion of
the AKS cluster, dedicated node group, both reservations and CRGs, scoped test
role assignment, and main resource group. Reservation consumer lists were empty
before reservation deletion. No billable lab resources were retained.
The local cleanup manifest is preserved. The nonbillable
`Microsoft.ContainerService` provider registration remains registered.

Inventory exact test resource IDs before deletion. Delete only resources from
the approved run; no wildcard matching across the subscription.

Delete the test AKS cluster through AKS, allowing it to remove managed resources;
verify its dedicated node RG is gone or inspect any leftovers. Remove any
remaining standalone test VMSS and their dedicated disks/networking. Verify
consumers are dissociated before deleting reservations and their CRG.

Remove test-only role assignments, identity, and remaining resources in the
dedicated test group. Delete the group only after confirming it contains no
unrelated resources. Check ARM for absence; stale ARG rows alone do not prove
deletion failed or succeeded.

Verify no reserved units, disks, load balancers, public IPs, or other billable
test resources remain. Scaling to zero, stopping AKS, or deallocating VMs is
**not cleanup of billed reserved capacity**. Keep the final cleanup manifest and
local evidence; do not remove shared CLI extensions or provider registrations
that predated this run.
