# ODCR resource types: Azure validation plan

## Status and purpose

Iteration-one implementation plan finalized on 2026-12-07 and implemented with
repository-owned sanitized regression cases. The
[feature specification](../specs/odcr-coverage-resource-types.md) owns the
target contract and behavior. Existing VM features are preserved while API and
frontend consumers migrate together, without old-schema compatibility code.

Iteration-two scope was agreed on 2026-12-07: configuration prerequisites only,
including VM/VMSS resource-tag `LegacyVMNVA` evidence without child-instance
inventory. All nine checks in the specification's
[approved check register](../specs/odcr-coverage-resource-types.md#approved-check-register)
are approved. Candidate check 10 is explicitly deferred after the feature-gated
experiment below; it is not part of the current nine-requirement slice.
The exhaustive API and drawer/count contract, single-field SKU catalogue
storage and reference-value edge-case decisions were approved on 2026-12-08.
Iteration-two application implementation was authorized on 2026-12-08 and is
implemented locally. Commits, pushes, deployment, Azure resource changes and
additional infrastructure experiments remain unauthorized. Historical approval
gates and research records below describe their original checkpoints; the
implementation request satisfied the application-only gate.

The infrastructure experiments completed on 2026-12-04 and cleanup was verified.
The remaining lab sections preserve research questions, procedures, outcomes
and exceptions, not current provisioning instructions. Further infrastructure
tests require fresh tenant/subscription checks and approval.

## Evidence for implementation

Reuse controlled-lab observations and synthetic cases rather than repeating the
successful lab. Supported completed AKS paths retained matching pool/model CRG
references; transient updates could differ. An absent-pool/
present-backing reference does not establish its origin or unsupported status.
Iteration one displays the pool reference only and an observed mismatch
tooltip. Allocation and instance application are not inferred.

Controlled-lab records include the ledger, timestamped snapshots, final
invariants, execution exception and cleanup confirmation. Repository tests use
synthetic fixtures and expected canonical rows, not local evidence paths or raw
environment inventories. Lab records are not application API contracts.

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
- Local decision persistence checks used loopback Azurite, with ETag-protected
  cleanup of the test-created entity. No Azure resource was modified.
- Frontend-model/web-asset tests: **55 passed, 47 subtests passed**.
  Static demo tests: **14 passed**.

The repository-owned fixture is `tests/fixtures/odcr-resource-inventory.json`. Synthetic
multiple-model/replacement cases verify identity invariants, not Azure lifecycle
claims. Existing VM storage keys/audit and version-1 browser preferences are
covered by repository regression tests. No live Azure queries, provisioning,
decision-table changes or production deployment were performed for this slice.
Post-deployment confirmation against an existing real VM decision remains a
release check, not a local-test claim.

## Iteration-two local implementation verification (2026-12-08)

The application-only implementation request satisfied the prior approval gate.
The approved nine-check configuration slice is implemented locally for VMs,
standalone Uniform VMSS and standard VMSS-backed AKS pools. Historical plans,
approval wording and infrastructure observations below remain decision records,
not instructions to repeat experiments.

- Native VM values, key/source guards and native size guards are retained in
  the existing inventory projections. VMSS resource-tag flags and explicit
  ownership uncertainty are retained without tag values or instance discovery.
- Every evaluated row returns nine ordered, explicit results. Metadata declares
  applicability without `defaultStatus`; backend projection and shared frontend
  resolution reject contract defects. Passed assumption reasons survive
  projection. Null prerequisite domains remain distinct from explicit Unknown.
- The stored SKU record adds only raw `supportedCapacityReservationTypes`.
  Absent old keys request administrator refresh; present null is unsupported
  under policy. Malformed evidence and lookup failures are not normalized to
  null. One catalogue-only enrichment deduplicates all required size/region
  pairs across logical resources and owned models, without automatic refresh.
- Targeted backend/catalogue tests passed before integrated validation.
  Final `.\.venv\Scripts\python.exe -m pytest -q`: **830 passed, 209 subtests passed**.
  Final `node --test .\demo\tests\demo.test.js`: **16 passed**.
  `git diff --check` passed; changed backend files passed Pylance syntax checks.
- Browser assertions against regenerated, repository-owned synthetic demo data
  verified Supported VM/VMSS/AKS drawers with eight/seven/seven green applicable
  checks, Passed expanded, retained assumption text and no Not-applicable
  entries. Unsupported and Unknown drawers opened with their issue group
  expanded; an Unknown pool showed seven applicable Unknown checks.
  Enter/Space activation, Escape dismissal, report Supported selection/clearing
  and keyboard prerequisite-issue selection were exercised. The issue filter
  selected one canonical affected pool, consistent with the displayed count.
  A 390px viewport contained the complete drawer width and retained eight
  applicable VM checks; its visible green checklist was inspected.
- The generated static demo was rebuilt with the coordinated contract.
  The temporary loopback static server used only generated synthetic assets;
  no environment-backed API validation or decision writes were performed.

Intentional VM behavior changes are direct-priority classification, host-group
detection, guarded native reference/tag evidence, capability-based Ultra checks,
Targeted reservation-type SKU evaluation and the new hibernation capability
check. Existing VM reservation lifecycle enrichment remains unchanged.
Aggregate reservation/association/allocation stays null independently of
evaluated prerequisites. ARG queries, scopes, filters, batching and continuation
handling retain their existing paths; focused tests protect query fan-out,
catalogue deduplication, surfaced failures and absence of aggregate ARM calls.

Remaining limits are intentional: old SKU records need an explicit administrator
refresh to supply discarded reservation-type information; placement counts two
or three remain Unknown without verified series evidence; ARG observations do
not prove instance application or allocation. There is no live Azure execution
claim. All application changes remain local and uncommitted; no pushes,
deployment, Azure resource changes or additional infrastructure experiments
were performed.

### Follow-up: projected ARG booleans (2026-12-08)

ARG `objectArray` encodes projected boolean
columns as integer `1`/`0`, while booleans nested in native configuration
objects remain JSON booleans. Strict `is True` guards therefore incorrectly
rejected usable VM source, resource-tag and native-SKU evidence. Synthetic
constant-only ARG projections confirmed both representations.

The existing inventory retrieval boundary now normalizes only the four known
computed prerequisite flags from exact integer `0`/`1` to booleans. Missing,
malformed and other values remain unusable. Native priority, reference,
capability and placement configuration is untouched; in particular a native
numeric hibernation flag still yields Unknown rather than becoming false.
No application query, scope, pagination, ARM or catalogue retrieval path changed.

A transport-shaped sanitized regression failed before the fix and now covers
VMs, standalone models and owned backing models together, tag presence/absence,
invalid guard values and preservation of strict native capability checks.
Validation after the correction:

- Targeted inventory/prerequisite/endpoint/ARG tests: **204 passed**.
- Full pytest: **837 passed, 209 subtests passed**.
- Static demo: **16 passed**; whitespace and Pylance syntax checks passed.

This follow-up verifies the specific transport defect through synthetic
regressions; it does not claim live validation of every prerequisite edge case
or authorize additional infrastructure experiments.

### Column order and final slice review (2026-12-08)

The requested column order is implemented consistently in populated rows,
loading skeleton and CSV: **ODCR coverage -> Prerequisite status ->
Reservation status**. Its focused verification passed **18 web-asset tests,
33 subtests** and **16 demo tests**; sanitized browser assertions confirmed
header order and data-cell alignment.

The subsequent
[specification review](../specs/odcr-coverage-resource-types.md#final-iteration-two-slice-review)
checked only the approved configuration-prerequisite slice against source,
tests and recorded validation. It updated the current aggregate response
example, removed obsolete application-approval gates, recorded the boolean
transport correction and kept research/future association work separate.

The review initially identified an incomplete diagnostic detail: combined
reasons for several owned backing models omitted affected/total counts. A synthetic
two-model case with one null configuration reproduced correct Ultra Unknown
classification but a reason without "1 of 2 models". At that checkpoint, tests covered
classification and source cause, not that required count. The specification
recorded this as an in-slice reporting gap, not an accepted omission or an
allocation/association feature. No additional missing check or classification
rule was identified.

The review reran the focused prerequisite, inventory, endpoint, SKU/client/store,
frontend-model, web-asset and demo-contract Python tests:
**287 passed, 203 subtests passed**. This is a new focused run, not a new
full-suite total. The full-suite checkpoint then remained the separately
recorded **837 passed, 209 subtests passed** before the column-order follow-up.
The final review changed documentation only; it did not repair the diagnostic
gap, issue live inventory queries, refresh the catalogue, write decisions,
commit, push, deploy or modify Azure resources.

The subsequent local correction resolves that gap. Each multi-model Failed or
Unknown reason now includes per-cause affected/total counts over known owned
models, before desired-pool or unresolved-ownership evidence is combined.
Classification and precedence are unchanged; no API fields or queries were
added. Focused prerequisite, inventory and endpoint regressions passed:
**178 passed**. This is not a new full-suite result.

### Final local verification and privacy review (2026-12-08)

Final verification after the diagnostic correction passed **857 Python tests,
209 subtests** and **16 demo tests**; syntax checks were clean. Nineteen added
cases cover affected/total reasons (six), aggregate native Ultra booleans
(twelve), and backend rejection of out-of-order results (one).

Privacy review is limited to the five ODCR-slice documents and the separately
reviewed application/test slice, not the whole repository. The documents retain
approved technical rules, public Azure identifiers, synthetic examples,
controlled-lab outcomes and verification records. Environment inventories,
scope details, anonymized operational observations and local evidence-location
identifiers were removed or replaced by neutral technical descriptions.
The application/test review found only synthetic identifiers/examples, public
Azure URLs, loopback addresses and mock private IPs; no identity or PII findings
remained in that reviewed slice.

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

## Iteration-two plan: configuration prerequisites

### Scope decisions and implementation gate

The agreed slice is prerequisites first, with aggregate association/allocation
in a separately approved later iteration. Reuse existing ARG configuration/SKU
references. Preserve native values and source/parent/key/type guards for all
approved VM checks in the existing VM query; add narrow resource-tag evidence
to the existing VMSS query and retain ownership ambiguity from reconciliation.
Retain reservation-type evidence during the existing shared catalogue refresh.
Preserve the existing ARG query set, scopes, filters, batching and pagination;
change only required projections, with no additional ARG queries/discovery
passes, ARM retrieval or report-time catalogue refresh. Existing VM ARM
enrichment remains unchanged. Pagination still follows continuation as needed,
so total HTTP request counts are not fixed. No child-instance enrichment is needed.
The [iteration-two contract](../specs/odcr-coverage-resource-types.md#iteration-two-configuration-prerequisites)
owns the approved check-specific rules and the exhaustive API/drawer contract
approved on 2026-12-08. Checks 1-9 are approved below; candidate check 10 is
deferred. The single-field catalogue representation was also approved on
2026-12-08; application changes still require explicit approval.

The user explicitly excluded association-process readiness: this report checks
configuration support, not whether a caller can apply an association. Do not
add cluster-identity, effective user/cluster permissions, CLI readiness or
surge/capacity-readiness checks to supportability. Existing VM behavior stays
unchanged except for individually approved changes, currently unified priority
recognition, VM host-group detection, availability-set/PPG/tag evidence guards and
capability-based Ultra evaluation, type-aware SKU support and the new hibernation
check. No new application ARM enrichment or generic framework is approved.
The approved single-field catalogue adaptation under check 8 is the only
persisted reference-data exception for this slice.

Use the specification's
[check register](../specs/odcr-coverage-resource-types.md#approved-check-register)
to navigate the rules, and the matching numbered records below for evidence and
tests. Historical proposals and experiment procedures are not current rules or
authorization to repeat Azure operations. Counts belong to their recorded
snapshots; differences between observations are not discrepancies to normalize.
Source-model counts include suppressed AKS backing models and must not be added
to canonical pool counts. Synthetic check counts concern that check alone.

### Approved API and drawer decision (2026-12-08)

The user rejected the mixed sparse-VM/exhaustive-aggregate proposal, reviewed
representative JSON cases and approved one exhaustive principle for all
resource types. The specification's
[approved schema-4 contract](../specs/odcr-coverage-resource-types.md#approved-schema-4-prerequisite-contract)
is authoritative. This decision supersedes earlier sparse-projection/default
wording in the check discussions below; it does not repeat any Azure query or
approve application changes.

- Keep schema 4, existing identities and the eight existing keys plus
  `hibernation`. Every evaluated resource returns all nine results, once each,
  in shared definition order, including Passed and Not applicable.
- Metadata retains shared labels/failure reasons and declares
  `applicableResourceTypes` for every definition. Remove the old global
  `defaultStatus`; do not add type-specific result defaults. Every result has
  `key` and `status`, with existing explanation/observation/resource fields
  where relevant, including explanations on assumed Passed results.
- Missing/duplicate/unexpected results, invalid statuses and inconsistent
  applicability are contract defects, not successful defaults. Insufficient
  required configuration produces a complete array containing explicit
  Unknown results. Preserve null requirements/status for a not-evaluated domain.
- Not applicable is structural by recognized resource type only. Hide these
  checks from the drawer and all check-count numerators/denominators. There are
  eight applicable checks per VM and seven per Uniform VMSS or standard AKS
  pool. Resource-level population counts still include each canonical row once.
- Allow every evaluated row, including Supported, to open the drawer. Expand
  Passed by default for Supported rows and show all applicable checks green.
  Do not conceal a reporting assumption behind a claim of explicit false.
- Update backend projection, metadata and every frontend report/filter/export/
  drawer consumer together. No dual sparse/exhaustive compatibility path,
  decision migration, new enrichment or aggregate reservation evaluation.

Representative sanitized contract cases, not new live observations:

| Case | API result shape | Drawer/count expectation |
| --- | --- | --- |
| Supported VM, including an assumed-disabled Ultra pass | Nine explicit results: eight Passed, placement Not applicable; retain the pass explanation | Eight green checks; Passed (8/8) |
| Zero-scale Uniform VMSS with Ultra enabled and unresolved fault-domain-count-two compatibility | Nine explicit results: five Passed, one Failed, one Unknown, availability set and hibernation Not applicable; overall Unsupported | Passed (5/7), Failed (1/7), Unknown (1/7); no Not-applicable group |
| AKS desired profile compatible, ownership inputs usable, but no backing Uniform VMSS matched in the returned inventory | Nine explicit results: seven Unknown with the specific no-match reason, availability set and hibernation Not applicable; overall Unknown | Seven applicable Unknown checks, even at zero scale; do not imply the VMSS does not exist in Azure |
| Supported AKS pool | Nine explicit results: seven Passed, two structural Not applicable | Seven green checks; Passed (7/7) |
| Prerequisite evaluation not performed | Null requirements and supportability status, for any type | Not evaluated, not a successful or all-Unknown checklist |

Reason wording clarified on 2026-12-08: the earlier generic Ultra example
intended a missing backing match, not genuine omission of the optional Ultra
flag. See the specification's
[backing-evidence reason cases](../specs/odcr-coverage-resource-types.md#backing-evidence-reason-precision).
Focused sanitized cases must distinguish missing ownership inputs, no match,
ambiguous ownership, missing/malformed matched configuration, null/malformed
capability parent, invalid flag and known projection loss. Assert that genuine
optional omission still passes with the approved assumption explanation,
multiple unambiguously owned models are evaluated rather than labeled
ambiguous, and reasons identify the actual observed cause using existing
fields. Do not claim a permission error or stale inventory without evidence;
query failure/truncation remains an explicit pipeline error, not a no-match
row. No additional environment reads, provisioning or application implementation
is authorized by this wording clarification.

### Approved reference-value decision (2026-12-08)

The proposed reference edge-case matrix was approved. The specification's
[approved reference-value handling](../specs/odcr-coverage-resource-types.md#approved-reference-value-handling)
applies to Dedicated Host/host group, VM availability-set and PPG checks.

- On readable, usable required source configuration, genuine optional-reference
  omission or an explicitly null reference passes; a valid configured
  reference fails.
- A present empty Compute reference object, missing/null/blank/malformed `id`,
  or wrong-type reference is Unknown. For native AKS direct-ID fields,
  omitted/null passes, a valid ID fails and blank/malformed/wrong-type values
  are Unknown.
- Missing/unusable required source configuration or known projection loss
  remains Unknown, not a default absence. Failure precedence, all-required-model
  evaluation and zero-scale rules are unchanged.
- Structural aggregate availability-set Not applicable is unchanged. Do not
  apply these null rules to Ultra/hibernation booleans, tags or SKU evidence.

Add focused sanitized cases for every matrix row, especially null optional
reference versus a present object with null `id`, and both Compute-object and
AKS direct-ID shapes. Cover a known failure alongside an unusable second
reference/model, desired null with configured backing, zero scale and missing
source/projection evidence. These shapes remain defensive contract
tests, not live Azure rejection evidence. No live discovery,
provisioning or application changes are authorized by this approval.

### Public source and controlled-lab evidence

Microsoft lists VMSS VM children in `ComputeResources`, separately from
`Resources`, and documents the tag for Uniform VMSS. Neither table membership
nor complete pagination guarantees a current, authoritative live snapshot.

The sanitized retained V03 cases independently show model-only, partial and
complete application at 0/2, 1/2 and 2/2 instances. K04 covers zero scale; K05
covers desired/model differences. Reuse these when relevant, without claiming
the prerequisite tag query implements application/allocation.
This earlier child-table investigation is historical evidence only: approved
check 6 replaces the proposed instance discovery with VMSS resource-tag checks.

### Check 1: priority comparison and approved decision

#### Evidence

Microsoft's Compute priority documentation identifies Regular as the VM/VMSS
default; the AKS `2024-10-01` contract explicitly describes Regular as the
unspecified `scaleSetPriority` default. This documented default
supersedes the earlier proposal to classify every absent priority Unknown.

#### Approved decision

All three resource types use direct priority, not an
eviction-policy classifier. Explicit Regular or an omitted priority property
on a readable configuration passes; known non-Regular priorities fail.
Unavailable configuration, explicit null/empty, malformed/unrecognized values
or unresolved conflicting evidence do not receive the omission default.
See the specification's
[approved check 1](../specs/odcr-coverage-resource-types.md#approved-check-1-regular-priority--not-spot)
for exact source paths and aggregate combination rules.

The user approved uniformizing recognition for VMs too. Implement this narrow
VM change when application work is approved. It does not imply old/new methods are equivalent for
every possible response shape. Application implementation still requires approval.

#### Focused tests

Focused implementation tests for this decision must cover explicit Regular,
the documented omitted-property default, Spot and other known non-Regular
values, explicit null/blank/unrecognized values, missing configuration objects,
case normalization, zero scale and missing/multiple/mixed backing models.
Include a synthetic Spot-without-eviction-policy case that the current VM proxy
misses, and assert the check does not depend on eviction-policy presence.
Use sanitized fixtures, not a repeat live inventory or new provisioning.

### Check 2: Dedicated Host comparison and approved decision

#### Evidence

Required source paths are VM `properties.host.id` and
`properties.hostGroup.id`, Uniform model `properties.hostGroup.id`, and
AKS profile `hostGroupID`. Microsoft documents host-group-only placement as an
alternative to selecting an individual host. Host-only detection therefore
does not cover the full configuration contract. Synthetic cases validate the
distinction without claiming provider rejection or actual instance placement.

#### Approved decision

A configured dedicated host or host group fails; readable
configuration establishing neither configured passes; unavailable, incomplete
or malformed required evidence is Unknown unless another source already
establishes incompatibility. Fix the VM host-group omission and evaluate the
Uniform model, or AKS desired pool plus every unambiguously owned backing model.
Zero scale does not waive this configuration check. Reuse the existing key and
explanation fields without new application ARM calls or instance enumeration.
See [approved check 2](../specs/odcr-coverage-resource-types.md#approved-check-2-no-dedicated-host).
Application implementation still requires explicit approval.

#### Focused tests

Focused implementation tests must cover VM host-only and host-group-only
failures, verified absent references, malformed references and unavailable
source objects; Uniform host-group placement at nonzero and zero scale; and
AKS desired-only/backing-only host-group constraints, multiple/mixed backing
models and missing backing evidence. Assert failure precedence, correct
host-versus-group explanations, and independence from allocation/permissions.
Use repository-owned sanitized fixtures for positive cases; do not provision
Dedicated Hosts or repeat live inventory to manufacture coverage.

### Check 3: availability-set comparison and approved decision

#### Evidence

The absence of aggregate availability-set references alone does not
prove structural inapplicability. Microsoft distinguishes Uniform placement
groups from availability-set resources and documents standard AKS VMSS support
under Uniform, not Flexible orchestration. Use that architecture to establish
applicability rather than inferring it from an inventory snapshot.

#### Approved decision

Correction after review: standalone Uniform VMSS and recognized
standard AKS `VirtualMachineScaleSets` pools return Not applicable without
requiring backing-model visibility, unique ownership or nonzero scale. The
earlier proposed Unknown result for missing AKS backing evidence was too
restrictive for this check and is superseded. Missing model evidence remains
relevant to other checks that actually depend on model properties; it does not
imply Flexible backing or widen the supported resource scope.

VM membership remains applicable: a configured reference fails, verified
absence on readable configuration passes, and unavailable/incomplete or
malformed source evidence is Unknown. Keep the existing key/name/link and add
the narrow evidence guard rather than conflating unavailable evidence with an
absent optional reference. See
[approved check 3](../specs/odcr-coverage-resource-types.md#approved-check-3-no-availability-set).
Application implementation remains blocked.

#### Focused tests

Focused sanitized tests must cover VM membership, legitimate optional-reference
omission, unavailable/malformed evidence, and aggregate explicit Not applicable.
For recognized AKS pools, assert Not applicable survives missing/unreadable,
multiple or ambiguous backing evidence and zero scale. Confirm placement/fault
domains do not cause an availability-set failure, and missing check results are
not automatically decoded as Not applicable. Malformed/unavailable cases
remain contract tests, not Azure rejection evidence.

### Check 4: PPG comparison and approved decision

#### Evidence

PPG references use native VM/model `properties.proximityPlacementGroup.id`
and AKS desired-profile `proximityPlacementGroupID`. Desired and backing
sources must be evaluated independently; a compatible source cannot cancel a
configured incompatible constraint on another required source.

#### Approved decision

All three types have an applicable PPG check. A configured
reference fails; readable configuration establishing no PPG on every required
source passes; unavailable/incomplete or malformed required evidence is Unknown
unless another required source establishes incompatibility. Evaluate the
standalone model, or the desired AKS pool plus every unambiguously owned backing
model. Zero scale does not waive the check. Reuse existing keys/explanation
fields; guard unavailable/malformed VM evidence without changing valid VM
classifications. See
[approved check 4](../specs/odcr-coverage-resource-types.md#approved-check-4-no-proximity-placement-group).
Application implementation remains blocked.

This check does not establish overall supportability, reservation allocation,
PPG alignment or instance behavior.

#### Focused tests

Focused sanitized tests must cover configured/omitted/malformed PPG references
and unavailable source evidence for the relevant types. Include desired-only
and backing-only constraints, multiple/mixed backing models, missing/ambiguous
ownership, and zero scale. Assert any known incompatible constraint takes
precedence over unresolved required evidence; a compatible desired profile
alone cannot pass without required backing evidence. Keep observations and
links source-specific without diagnosing update progress. No PPG-resource GETs,
alignment checks or instance enumeration are required.

### Check 5: Ultra capability experiments and approved decision

#### Evidence

Isolated disposable experiments were authorized in a controlled test lab on
2026-12-07. They did not authorize application changes or broader provisioning.

**Association experiment:** Sweden Central, zone 1, `Standard_D2s_v3`, Compute
API `2024-11-01`. A matching CRG/reservation was created with quantity zero
and verified before and after the test. The zonal VM had Ultra capability
explicitly true and an empty data-disk array; ARM verified both properties.
After deallocation, the CRG-association PATCH failed with HTTP 409,
`OperationNotAllowed`:

> Referencing the Capacity Reservation Group is not supported for a VM with Ultra SSD capability.

On the same deallocated VM, changing capability to false allowed association
and subsequent VM startup. ARM verified the CRG link, false capability, zero
data disks and running state. The reservation remained quantity zero. This
isolates capability as the rejected condition without provisioning Ultra disks.
It is a VM experiment, not direct VMSS/AKS rejection or reserved-capacity SLA
validation.

An initial attempt failed before VM creation because explicit Standard security
required a subscription feature registration. The group was deleted; the
successful retry used the platform security default without registering any
features. The SKU catalog also reported capacity-reservation support false
for the tested small SKU, but the actual zero-quantity reservation and
capability-disabled association/start succeeded. This observation is not a
change to the separate SKU-check contract.

**ARG visibility experiment:** separately authorized after recognizing that
the association experiment had verified ARM only. A new isolated zonal VM of
the same size/region, with no data disks and no CRG, was checked against ARM and
ARG at each phase. ARG exposed the exact boolean property
`properties.additionalCapabilities.ultraSSDEnabled`:

| ARM-verified state | ARG observation |
| --- | --- |
| True, zero data disks | True on first poll; VM indexing still reported Creating |
| Changed to false, zero data disks | Initially stale true/old phase marker; false and the updated phase marker after approximately 34 seconds |

Each phase allowed a bounded five-minute indexing wait; both completed early.
Controlled phase tags distinguished update visibility without printing resource
identifiers. The experiment establishes ARG visibility for true/false on this
VM and demonstrates lag; it does not establish a universal omission default.

Both experiments used private networking, no public IP, blocked inbound traffic
and no actual Ultra disks. Each newly created isolated group was deleted, with
ARM GET absence verified, including the first unsuccessful attempt's group.
No existing resources or subscription settings were modified. No credentials
were printed or persisted. Only controlled-lab observations were retained in
session evidence; temporary execution
helpers were removed. The local Functions host, settings and decision storage
were not used.

#### Approved decision

Capability-only evaluation, retaining `ultraDisk` and
renaming its label to "Ultra Disk capability disabled". Any required source
true fails, even with no disks or zero instances. All required sources false
or genuinely omitted pass. On explicit user agreement, an omitted flag or
optional Compute `additionalCapabilities` parent on readable configuration is
assumed disabled: this is reporting policy, not a proven Azure default.
Explicit null/malformed evidence, unavailable/incomplete source configuration
and unresolved required backing evidence remain Unknown unless another source
already fails. Evaluate the standalone model, or desired pool plus every
unambiguously owned backing model.

Remove the VM disk-substring detector entirely, with no disk-SKU fallback,
disk ARM GETs, instance enumeration or Kubernetes access. Explain explicit
false versus assumed disabled in existing result fields. The omission policy
does not imply overall supportability or allocation.
See [approved check 5](../specs/odcr-coverage-resource-types.md#approved-check-5-ultra-disk-capability-disabled).
Application implementation remains blocked.

#### Focused tests

Focused sanitized tests must cover the true-with-no-disks lab regression,
false, omitted flag, omitted Compute parent, null parent/flag, wrong-type
parent/flag, and missing/incomplete source objects. Include desired-only and
backing-only true, mixed/multiple/missing/ambiguous backing models and zero
scale. Assert omission defaults are source-specific, known failure precedes
Unknown, and a missing aggregate result is not an omitted source flag. Disk
contents must not affect capability-based classification; disk names containing
`UltraSSD_LRS` must not trigger the removed substring detector. UI/export
explanations must identify capability and the omission assumption, not disk use.

### Check 6: policy target and approved decision

#### Evidence

On 2026-12-07, inspected Microsoft's built-in policy
`e87a87f5-e6dd-4919-be21-abb0a4ea4630`, version 1.4.0, in the
[official pinned source](https://github.com/Azure/azure-policy/blob/f00a11fea9d0ed9db48f9eed7d1fa04ff7a9810e/built-in-policies/policyDefinitions/Compute/MANAExistingVMNVASupport_Modify.json).
It targets `Microsoft.Compute/virtualMachines` and
`Microsoft.Compute/virtualMachineScaleSets`, conditioned on Marketplace image
publisher/offer and an absent `LegacyVMNVA` key. The Modify operation writes
`tags['LegacyVMNVA']` to that resource; the tag-value parameter defaults to an
empty string. No child-instance resource type, deployment or enumeration appears.
Microsoft's guidance likewise specifies Uniform VMSS-level reapply.

#### Approved decision

Inspect each VM's own tags, or standalone/backing VMSS
resource tags. For AKS, inspect all unambiguously owned backing models, not
cluster/pool tags. A matching key on any required resource fails this SLA check
regardless of value; all required resources readable and key absent passes,
including empty, omitted or null tag bags. Missing resource/model evidence,
malformed tag data or unresolved ownership is Unknown unless a known tag already
establishes failure. The user explicitly clarified that untagged resources pass;
absent/null bags are not access failures. Preserve the existing SLA-focused key/label and explain
failure as excluded SLA coverage, not an association prohibition.

This supersedes the earlier instance-tag scope agreement: remove
`ComputeResources` discovery, instance-count reconciliation, 100-parent batches
and four-query fan-out. Project only tag-evidence usability and key presence in
the existing model query, retaining each reconciled model's evidence. No
publisher/offer certification, policy-compliance calls, tag writes or reapply
operations are needed to report observed presence.

**Case-sensitivity check:** the current expression
`bag_has_key(tags, 'LegacyVMNVA')` was tested in one successful explicitly scoped
ARG REST `2022-10-01` query against synthetic literal bags.
Canonical `LegacyVMNVA`, lowercase `legacyvmnva` and uppercase `LEGACYVMNVA`
keys each returned true with an empty tag value. Thus current ARG behavior
already recognizes these casing variants; preserve case-insensitive complete-key
matching in any implementation. This literal-only probe returned synthetic data
and performed no Azure writes.

Zero-scale standalone models and pools use the same resource-tag rule without
an instance query or count threshold. Missing pool backing evidence still means
Unknown rather than an inferred untagged model. Capacity differences are not
tag-check completeness criteria. The policy establishes the intended placement
of the tag; it is not proof arbitrary child tags could never exist.

#### Focused tests

Focused sanitized tests must cover canonical/lower/upper/mixed-case complete keys,
near-match nonkeys, empty/"false"/other values, and empty/omitted/null bags that
pass on readable resources. Separately test missing resource/model evidence and
malformed bags as Unknown. Cover tagged standalone and backing models, tagged/untagged
multiple models, missing/ambiguous ownership and zero scale. Assert cluster/pool
tags cannot substitute for VMSS evidence and that no child query or capacity
reconciliation is performed. Keep ordinary readable VM classifications and
case-insensitive behavior, while guarding unavailable evidence.

See [approved check 6](../specs/odcr-coverage-resource-types.md#approved-check-6-legacyvmnva-sla-eligibility).
Application implementation remains blocked.

### Check 7: placement rule and approved decision

#### Evidence

Approved on 2026-12-07 after public schema review
and a read-only Sweden Central SKU inspection in the authorized test lab.
No application changes, infrastructure creation or Azure writes were involved.

**Source validation:** the official AKS `2024-10-01` REST definitions for
`ManagedClusterAgentPoolProfile` and its properties do not expose
`singlePlacementGroup` or `platformFaultDomainCount`. The relevant settings come
from backing VMSS models; this is native-source selection, not a desired-profile
default or a fallback that ignores conflicting evidence.

**Sweden Central SKU inspection:** one complete Resource SKUs List response,
API `2021-07-01`, in the test subscription. It contained 1,358 VM SKUs, two
availability-set SKUs, 69 disk SKUs, 42 host SKUs and three snapshot SKUs.
No VM ODCR-specific fault-domain maximum was exposed in the inspected
SKU/location/zone capabilities. `MaximumPlatformFaultDomainCount: 3` appeared
on the two availability-set SKUs; `PlatformFaultDomainCount: 3` appeared on two
disk SKUs. Neither is a VM ODCR limit. VM entries exposed reservation support/
type capabilities, not the required fault-domain limit.

Microsoft Learn instead documents series-dependent restrictions. Actual
capacity reservations expose `platformFaultDomainCount`, but target comparison
belongs to later reservation matching. Do not introduce a hardcoded family list
or use unrelated availability-set/disk limits. The SKU response also showed
reservation-type information alongside support booleans; that observation is
not approval to change the separate SKU check.

#### Approved decision

Keep VM rows Not applicable; for Uniform models, known
single-placement true or a valid positive integer count above three fails.
False plus count one passes as Max Spreading. Counts two/three require verified
series-specific evidence; otherwise Unknown. Missing/null/malformed settings or
required model evidence are Unknown unless a known incompatible setting already
fails. Combine every unambiguously owned backing model with failure precedence.
No defaulting of missing settings, no instance enumeration, new application ARM
calls, persisted SKU-format changes or family catalogue.

Results apply to placement alone, not SKU eligibility, overall prerequisites,
target-reservation compatibility, instance application or allocation. The
controlled SKU inspection made no resource GETs or writes and retained only
public SKU/schema fields and lab catalogue counts.

#### Focused tests

Focused sanitized tests must cover false/count-one pass; true/count-one failure;
false/count-five failure; counts two/three without series evidence Unknown;
missing/null/string/boolean/nonpositive fault-domain counts; malformed/omitted
single-placement settings; zero scale; and missing/multiple/mixed/ambiguous
backing models. Assert any known incompatible setting takes precedence over
missing evidence, VM Not applicable is unchanged, and AKS does not require or
invent profile placement fields. Count-two/three and malformed cases were not
observed live and remain contract tests.

See [approved check 7](../specs/odcr-coverage-resource-types.md#approved-check-7-vmss-placement-model).
Application implementation still requires explicit approval.

### Check 8: SKU capability investigation and quantity-zero/one probes

#### Evidence

Evidence collected and the check-8 reporting rule approved on 2026-12-07.
The user explicitly authorized read-only SKU/quota investigation and up to four
sequential quantity-zero-to-one reservation probes in the previously used test
subscription, with immediate cleanup. No existing Azure
resource, quota limit, application setting or application code was changed.

The current SKU client uses API `2021-07-01`. The normalizer retains
`CapacityReservationSupported` but discards `SupportedCapacityReservationTypes`;
the evaluator maps the stored boolean directly to Passed/Failed. Raw test
responses contradict interpreting the boolean alone as Targeted support:

| Sweden Central VM SKU capability combination | SKU count |
| --- | ---: |
| False; DeferredSpot, Open, Targeted | 302 |
| False; Open, Targeted | 909 |
| True; Open, Targeted | 2 |
| False; DeferredSpot only | 18 |
| False; type capability omitted | 127 |

These are public SKU catalogue counts from the controlled test lab, not
resource-inventory counts. Pagination completed in one response. An exact unfiltered
application-style request and a region-filtered request returned the same 1,358
Sweden Central VM SKUs and identical relevant capability values. Duplicate
capability keys did not explain the disagreement.

The boolean is API-version-dependent in the observed responses:
`Standard_D2s_v3` reports False under `2017-09-01` and `2021-07-01`, but True under
`2019-04-01`; all three advertise DeferredSpot, Open and Targeted. Under
`2019-04-01`, DeferredSpot-only SKUs also report True, so a positive boolean does
not by itself distinguish Targeted support. No official explanation for these
differences was established.

The [current Resource SKUs operation reference](https://learn.microsoft.com/en-us/rest/api/compute/resource-skus/list?view=rest-compute-2026-04-01)
still specifies `2021-07-01`. The invalid-version discovery technique did not
enumerate versions: this endpoint accepted both `1900-01-01` and
`not-a-valid-api-version` with HTTP 200. Provider metadata did not expose a
Resource SKUs version entry. A request using `2026-04-01` returned the same
capability matrix as `2021-07-01`; accepting that parameter is not proof of a
supported newer operation version.

**Probe selection and quota.** Selected the smallest available, quota-eligible
representative for each observed combination, ordered by vCPUs then memory.
Regional regular-vCPU quota was 16 used out of 100; each selected family had
zero used out of 100. The probe procedure required revalidating selection and
both regional/family quota before writes, including immediately before each
quantity-one attempt.

| SKU | vCPUs / memory GiB | Zone | Boolean / advertised types | Quantity 0 | Increase to 1 |
| --- | --- | --- | --- | --- | --- |
| `Standard_F1s` | 1 / 2 | 1 | False / DeferredSpot, Open, Targeted | HTTP 201; Succeeded; current capacity 0 | HTTP 200; Succeeded; current capacity 1 |
| `Standard_B1ls` | 1 / 0.5 | 1 | False / Open, Targeted | HTTP 201; Succeeded; current capacity 0 | HTTP 200; Succeeded; current capacity 1 |
| `Standard_L1ps_v5` | 1 / 8 | 2 | False / omitted | HTTP 409; NotSupported | Not attempted: no reservation was created to increase |

The rejected request's message was: "Capacity Reservation Group Type Targeted is
not supported for VM size Standard_L1ps_v5."

The remaining combinations had no quota-eligible representative:

- False / DeferredSpot only: the smallest was `Standard_NC40ads_H100_v5`,
  requiring 40 vCPUs; its family quota was zero.
- True / Open, Targeted: both available SKUs, `Standard_M128pds_v4` and
  `Standard_M128ps_v4`, require 128 vCPUs, exceeding the available regional quota
  of 84 and each family's limit of 100.

Do not treat these two untested combinations as empirical success or rejection.
No quota increase or large/GPU reservation was attempted.

**Execution and cleanup.** Used Compute API `2024-11-01`, a fresh isolated
resource group and a zonal CRG with no explicit reservation type, matching the
previous controlled lab. Its response omitted `reservationType`; the rejection
above explicitly identified the effective type as Targeted. No VMs or CRG
associations were created. For both successful increases, a subsequent
`GET ...?$expand=instanceView` verified the exact SKU, zone, quantity one,
Succeeded provisioning and
`properties.instanceView.utilizationInfo.currentCapacity == 1`, with zero
associated VMs. This verifies actual reserved capacity, not just request
acceptance or VM association against an empty reservation.

Each successful reservation was immediately deleted and absence verified before
the next probe. From quantity-one request start to verified deletion took 9.39
seconds for F1s and 8.59 seconds for B1ls; these are observation intervals, not a
claim about Azure billing granularity. Quantity-zero creation began at
20:52 UTC; final isolated resource-group absence was verified by ARM HTTP 404 at
20:54:23 UTC. The session retains only a sanitized result record; no credentials
or raw environment responses were persisted.

**Microsoft Learn selection condition.** The
[creation guide's available-size command](https://learn.microsoft.com/en-us/azure/virtual-machines/capacity-reservation-create#check-vm-sizes-that-are-available-for-capacity-reservation-in-a-region)
filters `az vm list-skus` to `virtualMachines` in the selected region and then
selects rows having capability name `CapacityReservationSupported` and string
value `True`. Its PowerShell example uses the same boolean capability (the
PowerShell string comparison is case-insensitive). Neither example examines
`SupportedCapacityReservationTypes`, checks remaining regional/family quota or
attempts an allocation. CLI/SDK defaults and subscription restriction filtering
can also affect the returned population; the documented condition is not a
live allocation test.

Running the exact Learn CLI filter in Sweden Central with an explicit test
subscription under Azure CLI 2.94.0 returned only `Standard_M128pds_v4` and
`Standard_M128ps_v4`. It excluded both successfully allocated probe SKUs and
the previously validated `Standard_D2s_v3`. The command's boolean-only filter
therefore produced demonstrated false negatives in this environment.

The [CRG type definition](https://learn.microsoft.com/en-us/python/api/azure-mgmt-compute/azure.mgmt.compute.types.capacityreservationgroupproperties?view=azure-python)
identifies Targeted with explicit CRG association. The reservation reference
still describes a true boolean as required; the successful quantity-one probes
contradict treating false as a universal prohibition.

**Evidence limits.** Two false-plus-Targeted examples
successfully reserved real capacity. One omitted-type example was rejected as
Targeted-unsupported, supporting but not universally proving the user's proposed
missing-property-means-unsupported reporting assumption. These observations do
not prove support for every advertised SKU, region, zone or subscription, nor
available quota/capacity at another time. Missing/unreadable catalogue entries
and malformed evidence are not genuine optional-capability omission.

#### Approved decision

Use advertised Targeted support, independently of the
boolean: a well-formed list including Targeted passes; a valid recognized list
excluding Targeted fails. Genuine source omission fails under the user's
explicit unsupported assumption. The subsequent storage decision below makes
an explicit stored null Failed too, superseding the earlier null-as-Unknown
rule. Empty/malformed/uninterpretable values, missing required
configuration/pairs, lookup failures and old entries without the new field
remain Unknown. No boolean fallback.
Evaluate every required desired/model size and region; known failure wins,
otherwise incomplete required evidence is Unknown. Zero scale uses the same
configuration rule.

Use the approved single-field storage representation below, preserving the
source boolean. Old entries without the field require an explicit
existing-workflow refresh before classification; do not introduce hidden
report-time refreshes or per-resource ARM/SKU calls. Decisions, browser
preferences, ownership and unrelated reservation evaluation do not change.

#### Approved catalogue storage decision (2026-12-08)

The user approved adding only `supportedCapacityReservationTypes` to each
SKU/region record. Copy the Azure `SupportedCapacityReservationTypes` capability
value; the expected value is its comma-separated string or explicit JSON null.
Do not add an evidence wrapper, source-state marker, another support boolean or
a raw capabilities dump. Keep the existing `capacityReservationSupported`
boolean and all unrelated properties unchanged.

Every newly refreshed, usable SKU record must include the key. If Azure
genuinely omits the capability, write explicit null. Preserve an explicit
source null as null too; it receives the same Failed result under this revised
reporting assumption. Do not coerce empty/malformed source values, incomplete
collection or errors into null. Check key presence before reading its value:
missing and explicit null have different meanings.

| Catalogue evidence | Check result and explanation |
| --- | --- |
| Key absent from an existing record | Unknown: "Reservation-type information is missing from the SKU catalogue for this size and region. Ask an administrator to refresh the SKU catalogue." |
| Key present with explicit null | Failed: no reservation-type value reported; treated as unsupported under the approved reporting policy |
| Well-formed string includes Targeted | Passed regardless of the existing support boolean |
| Valid recognized type list excludes Targeted | Failed |
| Empty/whitespace, malformed, wrong-type or uninterpretable value | Unknown; explain the unusable field rather than asking for a refresh as if the key were absent |
| No usable SKU record, required size/region unavailable, collection or lookup failure | Unknown with the specific cause; never manufacture a null-valued successful record |

Preserve unfamiliar type tokens for interpretation; do not silently discard
them. Keep the existing rule that a well-formed list including Targeted passes,
while unrecognized-only values or unknown tokens preventing a non-Targeted
interpretation remain Unknown.

Reuse the existing catalogue snapshot/generation and explicit refresh workflow.
Old records remain readable without automatic migration. Refresh populates the
new key for successfully collected records, but cannot guarantee a non-null
value: Azure may omit the capability. There is no report-time refresh, extra
ARM/SKU call or change to decision/browser-preference formats.

The retained lab outcomes are consistent with this decision:

| Probe SKU | Retained type evidence | Observed reservation result | Expected check result |
| --- | --- | --- | --- |
| `Standard_F1s` | `DeferredSpot,Open,Targeted` | Quantity zero and increase to one succeeded | Passed |
| `Standard_B1ls` | `Open,Targeted` | Quantity zero and increase to one succeeded | Passed |
| `Standard_L1ps_v5` | Source capability omitted; sanitized probe record already stores null | Quantity-zero creation rejected HTTP 409 NotSupported, explicitly citing Targeted | Failed |

The source-omission rejection supports the reporting assumption; it does not
prove every null-valued SKU is unsupported. An explicit-null Azure response
was not separately reservation-tested. Missing old keys and malformed cases
remain contract tests. No new Azure tests or application changes were
authorized by this approval.

#### Focused tests

Focused sanitized tests must cover contradictory booleans, Targeted versus
DeferredSpot-only, absent key versus explicit null, old catalogue generations,
source omission becoming a present null, explicit source null failing,
empty/malformed/wrong-type values staying Unknown, token parsing, lookup and
collection failures, mixed desired/model sizes, missing/multiple models,
failure precedence and zero scale. Assert that new usable records always
contain the key, malformed values/errors never become null, the original
boolean is unchanged and no evidence wrapper or hidden refresh is introduced.

See [approved check 8](../specs/odcr-coverage-resource-types.md#approved-check-8-targeted-sku-support).
Application implementation still requires explicit approval.

### Check 9: hibernation capability evidence and approved decision

#### Evidence

The user authorized this isolated experiment on 2026-12-07 to determine whether
enabling hibernation prevents CRG association even when the VM is running and
has never actually hibernated. The experiment and approved reporting policy
support the ninth requirement approved below; application implementation is
still not authorized.

**Preflight and configuration.** Revalidated the previously approved test
tenant/subscription; no existing environment, CLI default or application setting
was used or changed. Sweden Central `Standard_D2s_v5` advertised
`HibernationSupported=True`, Targeted support and zones 1/2/3, without SKU
restrictions. Regional vCPU quota was 16/100 and the DSv5 family was 0/100.
The pinned Canonical Ubuntu 22.04 image
`0001-com-ubuntu-server-jammy:22_04-lts:22.04.202611110` explicitly advertised
`IsHibernateSupported=True`. Its Generation-1 variant, supported by the selected
size, was used to avoid the documented Linux Trusted Launch limitation without
changing feature registrations or setting an unsupported security profile.

The fresh isolated resource group contained one private VM, a matching
`Standard_D2s_v5` zone-1 reservation at quantity zero and its zonal CRG.
Compute API `2024-11-01` was used throughout. The VM had 2 vCPUs, 8 GiB memory,
a 32-GiB Standard LRS managed OS disk and no data disks. It had no public IP;
an NSG blocked all inbound traffic and the subnet disabled default outbound
access. No guest hibernation extension was installed and no actual hibernation
was attempted: the experiment deliberately tests the Azure capability flag,
not whether the guest can complete a hibernate/resume operation.

**Controlled results, same VM and same matching reservation.**

| VM capability | Verified state before association | Association result |
| --- | --- | --- |
| `hibernationEnabled=true` | Running; no CRG reference; never hibernated | HTTP 409, `OperationNotAllowed`; VM remained running and unassociated |
| `hibernationEnabled=true` | Normally deallocated, not hibernated; no CRG reference | HTTP 409, `OperationNotAllowed`; VM remained unassociated |
| `hibernationEnabled=false` | Running after changing the flag on the same VM; no CRG reference | HTTP 200; CRG reference present and VM still running on subsequent ARM GET |

Both enabled-capability rejections explicitly stated:

> Referencing a Capacity Reservation Group is not supported for a VM with
> Hibernation capability. For more information, see
> https://aka.ms/hibernate-resume/errors.

After the rejection, the ordinary deallocated retry kept the capability true.
For the control, PATCH of the same deallocated VM to
`properties.additionalCapabilities.hibernationEnabled=false` succeeded; then
the VM was restarted and associated while running. No replacement VM, new disk,
image change, different SKU/zone, different CRG or reservation increase was
needed. Subsequent VM GETs verified the explicit capability value, size, zone,
power state and expected association for each attempt. Reservation GETs before
and after the attempts verified matching SKU/zone, quantity zero and instance
view current capacity zero.

This directly establishes a capability-level attachment prohibition in the
tested configuration, not just a limitation on resuming an already hibernated
VM. Running state alone did not prevent association: the disabled-capability
running control succeeded. It supports checking the configuration flag rather
than inferring incompatibility from current power state or adding lifecycle
tracking. It does not prove hibernation guest behavior, allocated reserved
capacity or every OS/size combination.

**Cleanup and evidence limits.** The experiment completed at 21:21 UTC.
Deletion of the whole isolated resource group was verified by ARM HTTP 404 at
21:26:13 UTC, followed by an independent absence read. All lab VM, disk, network
and reservation resources were removed. The session retains only sanitized
results; credentials and private keys were neither printed nor persisted.
The temporary helper was removed.

ARG visibility/default handling was not tested by this lab, which read the VM
capability through ARM. Omission is governed by the separately approved
reporting assumption, not an inference from this experiment. No Uniform
VMSS/AKS hibernation experiment was performed; their approved
structural Not-applicable treatment comes from
[Uniform hibernation being unsupported](https://learn.microsoft.com/en-us/azure/virtual-machines/hibernate-resume#azure-feature-limitations),
not from this standalone-VM lab.

The [Linux configuration documentation](https://learn.microsoft.com/en-us/azure/virtual-machines/linux/hibernate-resume-linux)
distinguishes enabling the Azure capability from configuring the guest to
hibernate and documents the Trusted Launch limitation used in image selection.
The lab closes the enabled-versus-actually-hibernated attachment evidence gap.
It does not itself authorize application implementation.

A synthetic literal-only ARG probe verified that booleans, strings,
dictionaries and nulls have distinct types, and that key absence differs from
a present null key. Classification must use source/parent type guards and key
presence before reading the flag, not string conversion or a falsy default.
Returned ARG rows do not establish completeness or freshness relative to ARM.

#### Approved decision

Approved on 2026-12-07: add key `hibernation`, label "Hibernation
capability disabled". For all VM rows, including Flexible members, evaluate
`properties.additionalCapabilities.hibernationEnabled`: explicit boolean true
fails; false passes. Genuine flag or optional-parent omission on usable VM
configuration passes under the explicitly approved disabled-by-default
reporting assumption. Null/malformed parent or flag, unavailable properties
and projection loss remain Unknown; do not coerce strings or default missing
source evidence to Passed.

Standalone Uniform VMSS and recognized standard VMSS-backed AKS pools are
structurally Not applicable, including zero scale and missing/ambiguous backing
evidence. Do not query instances, fabricate a pool flag, track lifecycle or
inspect guest extensions/OS disks for this requirement.

Project narrow VM flag-presence/usability evidence through the existing ARG
query. Add the ninth key consistently to backend definitions/evaluation and
frontend checklist, report/issue filters and export decoding, retaining all
existing keys, statuses, schema 4, decisions/preferences and independent
reservation behavior. All results, including Passed and Unknown, must survive
projection under the subsequently approved exhaustive contract.

#### Focused tests

Tests cover true in running/deallocated states; false; approved
flag/parent omissions; null/malformed/unavailable inputs; projection loss and
structural aggregate applicability at zero scale/without backing visibility.
Null/malformed and omitted-flag cases remain synthetic; true-value ARG
visibility/freshness was not established.

See [approved check 9](../specs/odcr-coverage-resource-types.md#approved-check-9-hibernation-capability-disabled).
This records rule approval, not authorization to implement, commit or deploy.

### Check 10 candidate: explicit capacity reservation opt-out

**Status: Deferred.** This is not a tenth requirement or an implementation
prerequisite. The controlled-lab evidence below preserves the
investigation; it does not approve a rule or omission default. The user declined
feature registration. See the [deferral decision](#deferred-decision).

#### Evidence

**Public schema evidence, not an approved reporting rule.** The
[Compute property reference](https://learn.microsoft.com/en-us/dotnet/api/azure.resourcemanager.compute.models.capacityreservationprofile.disablecapacityreservationassignment?view=azure-dotnet)
defines `disableCapacityReservationAssignment`: true explicitly opts a VM out
of both implicit and explicit capacity reservation association. Its minimum
Compute API version is `2026-04-01`. The pinned official Compute model source
at commit `ed8861e7acd8ca3a4ad8867826a2d122ad95879e` defines the property on the
shared `CapacityReservationProfile`, referenced by VM properties, the parent
VMSS VM profile and VMSS instance properties. The proposed configuration sources
are therefore:

- VM: `properties.capacityReservation.disableCapacityReservationAssignment`.
- Uniform model:
  `properties.virtualMachineProfile.capacityReservation.disableCapacityReservationAssignment`.
- Standard AKS VMSS pool: every unambiguously owned backing model. The inspected
  AKS `2024-10-01` schema exposes `capacityReservationGroupID` but not this
  opt-out flag; do not fabricate a desired-pool property or default.

No instance enumeration or inference about applied configuration is proposed.
An absent CRG reference is not itself an opt-out or a failure of this candidate
check, and no association/allocation status is inferred.

**Remaining evidence gap.** Omission is compatible with ordinary not-opted-out
configuration but cannot distinguish it from an ARG schema/projection that
does not expose a flag introduced in Compute API `2026-04-01`. Do not describe
an omitted flag as verified explicit false or as proof of
field visibility. A controlled true/false API-and-ARG visibility comparison would be needed before
finalizing this candidate. The subsequently authorized attempt below was blocked
before VM creation. Known projection loss
cannot receive an omission default. Further investigation is deferred, not a
current validation requirement.

**Authorized test-subscription attempt, 2026-12-07.** The user authorized an
isolated test in the previously used test subscription to validate ARG
true/false visibility, association errors/behavior and whether the property is
editable after VM creation. Revalidated tenant, regional/family quota and
Sweden Central `Standard_D2s_v3` zone 1 with the previously used Ubuntu 22.04
Gen1 image. The authorized design used Compute API `2026-04-01`, one private VM,
no public IP, an inbound-deny NSG, disabled default outbound access and a matching
quantity-zero reservation. No feature registration, quota changes or writes
outside the isolated lab were included in that authorization.

| Stage | Observed outcome |
| --- | --- |
| First isolated CRG creation, explicit `reservationType: "Targeted"` | HTTP 400 `InvalidParameter`: "The value 'Targeted' of property 'reservationType' is invalid." No VM was attempted; group deletion verified by ARM 404 at 21:51:37 UTC. |
| New isolated CRG with reservation type omitted | Created successfully; subsequent API `2026-04-01` GET explicitly reported `reservationType=Targeted`. |
| Matching reservation | Created and verified at quantity zero and instance-view current capacity zero, matching SKU and zone. |
| VM creation with `properties.capacityReservation.disableCapacityReservationAssignment=true` | HTTP 400 `BadRequest`: "'OpenCapacityReservation' is not enabled for the Subscription. Please register the Subscription for 'Microsoft.Compute/OpenCapacityReservation' to use the feature." |
| Read-only feature GET | `Microsoft.Compute/OpenCapacityReservation` state NotRegistered. No registration attempted. |
| Second isolated group cleanup | ARM 404 verified at 21:55:57 UTC, including the CRG, quantity-zero reservation and private network resources. No VM was created. |

This is a feature-gated creation rejection, not an association rejection.
Because VM creation failed, no opt-out ARG query, association attempt or
existing-VM true/false edit could be performed. Do not infer immutability or
creation-only configuration from that failure. No reserved quantity one or
billable VM was successfully created. Sanitized initial/retry evidence is
retained in the session; the temporary provisioning helper was removed.

#### Deferred decision

After the feature gate was explained, the
user explicitly declined registration and requested recording the observed
behavior and deferring this check. Do not register
`Microsoft.Compute/OpenCapacityReservation`, refresh provider registration,
repeat provisioning or change subscriptions without fresh authorization.
The approved current requirement set remains nine; do not add a tenth key,
placeholder result, feature-readiness check or extra ARM enrichment.

The user's assumption is that this probably applies to Open Capacity
Reservations. Record that as a hypothesis: the feature-gate name supports a
connection, but does not prove Open-only applicability, while the public
property description says implicit/explicit association with any reservation
type. Runtime association semantics, ARG field visibility and editability
remain unresolved. The proposed omission default
is not approved application behavior.

### Evidence gaps and conservative decisions

| Gap | Iteration-two handling / closure |
| --- | --- |
| Optional-property omission/defaults | Check 1's omitted-priority Regular default, checks 2/3/4's omitted/null optional-reference matrix, check 5's omitted-Ultra-disabled assumption, check 8's present-null unsupported assumption and check 9's omitted-hibernation-disabled assumption are approved. Empty reference objects and null/missing/blank IDs remain Unknown, unlike a null optional reference. Other defaults require separate review and sanitized fixtures. Missing source configuration is never optional-property omission. |
| Negative Spot, host, PPG, Ultra, tag and placement cases | Use documented paths and focused synthetic fixtures for incompatible configurations, malformed inputs and desired/backing disagreements. Mark synthetic cases as contract tests, not Azure rejection/lifecycle evidence. No provisioning is needed. |
| Series-specific placement compatibility | Approved check 7 covers false/count-one passes and true/count-five failures through synthetic contract tests. Counts two/three need verified series evidence, otherwise Unknown. The controlled Sweden Central SKU inspection exposed no VM ODCR-specific fault-domain limit. No hardcoded family catalogue, unconditional count-at-most-three pass or catalog format extension. |
| Targeted SKU support versus boolean capability | Closed for check 8 by the approved type-aware rule, quantity-one evidence and single-field storage decision. Store `supportedCapacityReservationTypes` on every new usable record: absent old key is Unknown/refresh needed; explicit null is Failed. Keep malformed/unavailable evidence Unknown and the source boolean unchanged; no wrapper, automatic migration or live per-resource SKU enrichment. |
| Hibernation capability versus actual state | Closed for check 9 by controlled same-VM true/false association control. Evaluate VM capability only, not current power/hibernation state; Uniform and standard AKS pools are structurally Not applicable. Omission is an approved reporting assumption, not observed ARM false. |
| Explicit capacity reservation opt-out | Check 10 explicitly deferred. Test VM creation required unregistered OpenCapacityReservation; user declined registration. No VM, association, ARG true/false or editability evidence was obtained. Keep the approved nine-key slice; no feature-readiness requirement or speculative omission default. |
| Model versus instance tags | Closed by policy-source review: check 6 inspects VM/VMSS resource tags only. Project model availability/presence flags; do not query Uniform child instances or substitute cluster/pool tags. Key presence fails regardless of value, case-insensitively. |
| Zero, missing, multiple or ambiguous backing models | Preserve canonical ownership; for model-dependent checks, evaluate all unambiguously owned models, not an arbitrary one. Missing/ambiguous required evidence is Unknown unless a known incompatible required source establishes failure. Availability-set and hibernation applicability are structural and do not require aggregate backing visibility. |
| Partial visibility, lag and replacement/surge | Reuse existing inventory paging and ownership evidence. Missing required model/tag evidence remains Unknown; count mismatches are not tag criteria. Do not infer update progress or allocation. |
| Regional/cross-subscription reservation matching, pressure and allocation | Not required for this slice; retain existing evidence for the later allocation contract. Do not reopen VM matching or add aggregate reservation statuses now. |

### Final acceptance review (2026-12-08)

Prepared for user review against the approved rules, exhaustive API, drawer,
SKU storage and reference-value decisions. These are expected outcomes for
future automated/manual validation, not claims that application changes or new
tests have run. All other applicable checks are assumed Passed unless the
case says otherwise.

| Case | Expected acceptance outcome |
| --- | --- |
| Supported VM, including a Flexible member | Nine explicit API results; placement Not applicable; drawer opens with eight green checks and Passed (8/8) |
| Supported standalone Uniform VMSS or standard AKS pool | Nine explicit results; availability set and hibernation Not applicable; drawer opens with seven green checks and Passed (7/7) |
| Genuine optional priority omission | Direct-priority check Passed under Regular default, not an eviction-policy inference |
| Genuine optional Ultra omission, or VM hibernation omission | Relevant applicable check Passed under approved policy; retain an assumption explanation rather than claim explicit false |
| Null optional host/host-group, availability-set or PPG reference | Applicable reference check Passed; a present empty object or missing/null/blank/malformed ID is instead Unknown |
| Pool Ultra false, owned model Ultra true, or the reverse | Ultra Failed; overall Unsupported; compatible desired/backing settings never cancel a known incompatible source |
| Multiple unambiguously owned models, all required evidence compatible | One pool row, all models evaluated, not ambiguous merely because there are several; prerequisites Supported |
| Different desired/model sizes, each advertising Targeted | SKU check Passed; different compatible values are not automatically a failure or update-progress diagnosis |
| One required model compatible, another unusable | Relevant model-dependent check Unknown with the specific cause; do not assume every model is missing |
| Compatible desired profile but no backing match with usable ownership inputs | Seven model-dependent checks Unknown with the no-match reason; two structural Not-applicable results; overall Unknown |
| Missing ownership input or ambiguous ownership | Specific missing-input/ambiguity reason; no guessed model ownership or compatible result from an ambiguous candidate |
| Known incompatible required source plus another unresolved source | Failed takes precedence over Unknown; an ambiguously owned candidate alone is not a known required source |
| Zero scale with readable compatible configuration | Same prerequisite rules and eight/seven applicable counts as the resource type normally has; no inferred allocation or extra instance requirements |
| LegacyVMNVA key present, including empty or "false" value | SLA check Failed, case-insensitively; do not claim Azure association is prohibited |
| Readable empty/omitted/null tag bag | Tag check Passed; unavailable resource/model or malformed bag remains Unknown |
| Placement false/count one; true or valid count above three; unresolved count two/three | Respectively Passed; Failed; Unknown absent verified series-specific support; no fabricated AKS profile defaults |
| SKU field absent in old record; present null; Targeted string; unusable value | Respectively Unknown/refresh instruction; Failed; Passed regardless of boolean; Unknown with the actual cause |
| New catalogue refresh | Include the direct new field on every usable record; source omission becomes null; preserve malformed values as unusable, source boolean unchanged, no automatic/report-time refresh |
| Prerequisites not evaluated | Both prerequisite properties null; not an empty successful or all-Unknown checklist |
| Missing/duplicate/unexpected API check, invalid status or inconsistent applicability | Explicit contract error; no default-Passed reconstruction or silently hidden applicable check |
| ARG query failure/truncation | Explicit existing error path, never a successful empty inventory or fabricated no-match row |
| Drawer, issues, filters, report and CSV | Same explicit-result/applicability interpretation; Not applicable hidden from drawers and excluded from check counts; each canonical resource still counts once |
| Existing reservation/decision behavior | Aggregate reservation fields remain null; VM lifecycle/CR display, canonical IDs, decisions/audit, preferences, zone pairs and other reports preserved |

Implementation cross-checks found no additional prerequisite decision to add,
but the existing code requires these coordinated safeguards:

- The [VM ARG query](../../services/odcr_coverage.py) currently converts
  references to strings and derived booleans. Preserve the needed native
  source/reference shapes and presence guards before those conversions, without
  fetching whole VM resource details or leaking internal evidence into the
  public response.
- [Reconciliation](../../services/odcr_resource_inventory.py) currently logs
  ambiguous ownership and attaches candidate models to matching pools.
  Retain/derive that ambiguity from the same reconciliation, distinguishing it
  from multiple uniquely owned models;
  neither list length nor the single-backing display fields prove ownership.
- [Aggregate preparation](../../services/odcr_resource_inventory.py) currently
  initializes prerequisite fields to null.
  Prepare common fields before evaluation, or otherwise ensure preparation
  cannot clear evaluated results. Reservation fields still remain null.
- Deduplicate shared catalogue lookup across all required VM, desired-pool and
  owned-model size/region pairs; do not add one lookup per resource or reuse
  the old boolean as the new type-aware verdict.
- [Demo generation](../../demo/generate-fixtures.js) still emits sparse VM
  results and global default-status metadata. Update the generator, generated
  fixtures and their tests with backend projection and every frontend consumer;
  do not ship mixed contracts.

This review adds acceptance detail and clarifies already-required query/
pipeline changes; it does not approve application implementation, commits,
pushes, deployment, new environment queries or further infrastructure experiments.

### Phased implementation after approval

1. **Implement exhaustive prerequisite decoding and sanitized cases.** Keep
   schema 4 and the eight existing keys, adding approved `hibernation` as the
   ninth. Return all nine results for every evaluated type, including Passed
   and Not applicable. Add applicability to shared definitions, remove sparse
   projection and default-status metadata, and centralize explicit-result
   resolution for reports, issues, filters, exports and drawer reconstruction.
   Surface contract defects explicitly; preserve null-domain semantics.
2. **Retain prerequisite evidence in existing inventory.** Preserve narrow
   native VM inputs and source/parent/key/type guards for all approved checks
   before lossy conversion; do not add full VM properties to the public API.
   Add tag-evidence usability and case-insensitive LegacyVMNVA key presence to
   the existing VMSS query, retaining flags for every reconciled model. Guard
   VM tag-source availability and retain ownership-resolution evidence from
   existing correlation. Reuse ARG batching/paging; add no instance query, tag
   values, count reconciliation or generic enrichment framework.
3. **Evaluate aggregate configuration.** Keep rules in services, outside the
   Functions adapter. Reuse SKU lookup for distinct size/region pairs; retain
   `supportedCapacityReservationTypes` during the existing catalogue refresh
   under approved check 8. Use key presence to distinguish old missing fields
   (Unknown) from explicit null (Failed); never turn malformed evidence or
   collection/lookup failure into null. Do not add report-time ARM calls or
   hidden refreshes. Deduplicate lookup across required VM, desired-pool and
   owned-model pairs. Prepare aggregate common fields without later clearing
   evaluated prerequisites; preserve null reservation fields. Reconcile desired
   pool and all unambiguous backing configuration per check; failure takes precedence over Unknown,
   and Supported requires all applicable checks Passed. Return reasons for
   missing/conflicting evidence. Share the approved direct-priority normalization/
   check across the three types and implement the approved host/host-group
   detection, including the VM omission fix. Add the approved VM availability-set
   evidence guards and structurally Not applicable aggregate result without a
   backing-visibility dependency. Apply the approved PPG reference rules and VM
   evidence guards, evaluating desired pool and required backing sources without
   PPG-resource enrichment. Replace VM disk-substring recognition with the
   approved capability-only Ultra rule, including the explicit optional-omission
   disabled assumption on readable sources and Unknown guards elsewhere.
   Evaluate LegacyVMNVA using only VM/VMSS resource tags under approved check 6,
   without requiring matching instance counts. Implement approved check 7 from
   required backing/model placement properties, with no nonexistent AKS profile
   defaults and no universal fault-domains-at-most-three pass. Keep VM placement
   Not applicable. Add approved check 9 from narrow VM capability
   presence/usability evidence, with the agreed omitted-disabled policy and
   structural aggregate Not applicable; do not introduce lifecycle or guest
   enrichment. Do not run the remaining VM evaluator unchanged on aggregates.
   The route coordinates the service calls and projects the unchanged envelope.
4. **Wire prerequisite UI/report consumers together.** Keep existing overall
   statuses/facets and one-resource weights. Hide Not-applicable checks from
   every drawer and exclude them from check counts. Allow Supported badges for
   all types to open the checklist with Passed expanded and every applicable
   check green. Retain assumption explanations. Preserve VM detail behavior,
   the decision-focused editor, pool-only CRG display and null aggregate
   reservation fields. Update demo generation and sanitized generated fixtures
   to the same explicit-result/applicability contract.
5. **Validate and request implementation acceptance.** Run affected tests first,
   then the complete existing commands below for final acceptance. Record actual
   results, not the previous checkpoint's totals. Do not commit unless requested.

These phases are one coordinated API/UI release, not approval to deploy
partially migrated prerequisite consumers.

### Focused acceptance/test matrix

Extend existing service, endpoint, frontend-model and demo tests, using only
repository-owned sanitized fixtures:

1. All three resource types return nine unique explicit check results in shared
   definition order; Passed results and assumption explanations survive
   projection. No default-status metadata or missing-means-Passed decoding.
   Missing/duplicate/unexpected results, empty evaluated arrays, invalid
   statuses and inconsistent applicability surface as contract defects.
   Null requirements/status remain not evaluated. Preserve existing VM
   semantics except for approved rule changes, the ninth requirement and this
   intentional exhaustive-serialization/drawer change.
2. Metadata applicability matches all nine rules. Uniform VMSS and recognized
   standard AKS pool availability-set/hibernation checks are structurally Not
   applicable, even without backing visibility or at zero scale. VM placement
   is Not applicable, including Flexible members. Other model-dependent checks
   must not use missing backing evidence as a pass. Hide Not applicable from
   every drawer and all check counts: eight applicable VM checks, seven for
   each aggregate type, without removing canonical resources from populations.
3. Parameterize the exact source paths and defaults for Spot, host, PPG, Ultra,
   SKU, placement and VM hibernation. Cover explicit compatible/incompatible values, absent,
   null, empty and malformed inputs, supported/unsupported/missing SKU data,
   documented placement combinations and unknown series.
4. Cover VM/model-tag presence with case variants, near-match nonkeys, arbitrary
   values and empty/omitted/null bags on readable resources (Passed). Missing
   resources and malformed tag data remain Unknown. Assert complete-key
   presence is used, not tag values. Do not substitute cluster/pool tags for VMSS
   evidence or enumerate Uniform instances.
5. Cover zero-scale tagged/untagged models and missing/unreadable backing
   evidence. Model/pool capacity differences or missing counts do not affect
   the resource-tag check. No inferred zero allocation, missing-evidence pass
   or extra planning weight.
6. Cover multiple distinct backing models and mixed desired/model settings,
   missing backing models and ambiguous ownership. One pool remains one row/key;
   no backing aliases reappear or inherit a different decision.
7. Preserve the existing ARG query set, resource/subscription scopes, filter
   semantics, batching, pagination and explicit truncation/failure handling.
   Assert that required projection changes introduce no additional ARG queries/
   discovery passes or ARM retrieval, including per-resource SKU calls or hidden
   catalogue refreshes. Existing VM ARM enrichment remains unchanged; do not
   assert a fixed request count when pagination is needed. No catch-and-empty path.
8. A prerequisite can be Supported, Unsupported or Unknown while reservation
   evaluation remains null. Verify tiles, denominators, issue counts, filters,
   CSV and drawer reconstruction agree and count each canonical resource once.
9. Preserve zone pairs, compact numeric zone display, type/Flexible/CRG filters,
   configured AKS CRG/mismatch tooltip, VM CR display/lifecycle, decisions/audit,
   SHA-256 keys, version-1 preferences, Usage and Allocation Events behavior.
10. Browser-check Supported, Unsupported and Unknown prerequisite badges/drawers
    and report selection with sanitized in-memory/demo data, keyboard interaction
    and narrow layout. Supported drawers open with all eight/seven applicable
    checks green and Passed expanded; assumed passes retain their explanations.
    No Not-applicable group/entry, environment response capture or repeat decision
    writes are needed.

Last complete baseline supplied for the iteration-one checkpoint:
**663 Python tests + 173 subtests**, **14 demo tests**, whitespace checks passed.
This planning-only work does not claim a new application test run.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
node --test .\demo\tests\demo.test.js
git diff --check
```

No local API use is needed for this design slice. Before any later use,
reconfirm host availability and storage targeting without printing secrets.
No decision writes are planned; the previous Azurite round-trip remains valid
evidence rather than an instruction to repeat it.

### Future association/allocation gate

Finalize a separate contract before implementing model/instance association,
model application, per-workload allocation intersections, zone-specific
reservation matching or shared pressure. The draft categories in the feature
specification are not API enums. Define an explicit association facet rather
than treating every status except Not associated as assigned. Preserve VM
lifecycle behavior and do not repurpose reservation-wide metrics as per-pool
counts. Deduplicate reservation reads with existing VM enrichment and agree a
bounded ARM request/concurrency/deadline policy before enabling broad enrichment.

Reuse controlled-lab observations and synthetic multi-zone cases. Regional, partial-visibility,
node-replacement, empty/zero-quantity CRG and shared-pressure gaps need explicit
conservative rules and sanitized tests; new Azure experiments require fresh
approval. Non-VMSS pools/NAP and automatic decision migration remain separate.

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
- A missing AKS property alone does not establish creation/update history.
  Out-of-band changes, API-version differences and projection differences
  require independent evidence; do not infer history from current state.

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
- Inventory only the approved test scope. Do not use unrelated
  resources or carry their resource IDs into mutation commands.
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

Start with AKS `2024-10-01` and Compute `2024-11-01`.
If a property differs or a write requires another version, compare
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

**Do not directly modify an AKS-managed backing VMSS to manufacture a reference
discrepancy.** Supported AKS paths are the experiment. Use synthetic
fixtures for differing-reference shapes rather than an unsupported infrastructure edit.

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
| X01 | Pass, sampled | Final exact documented lab join returned two unique pool IDs for three nodes, without duplicate backing rows |
| X02 | Pass, sampled | Creation/update persistence and transient ARG/ARM differences captured; no separate agent-pool ARG rows observed |
| V04-V06, K07-K08, X03-X05 | Not run | Deferred zero-quantity/empty CRG, incompatible placement, regional, multi-zone, partial-visibility, and shared-pressure experiments |

Final pre-cleanup invariants were checked independently: two logical pools,
three listed physical instances, three matching allocated instance IDs, and
three reserved units across A/B. These validate discovery/counting inputs,
not application dashboard or decision behavior, which is not implemented.

### Findings and execution exceptions

- Neither later user nor system pools inherited the cluster-create CRG.
  Explicit per-pool A/B configuration worked independently.
- Supported create and preview-update paths retained the AKS property.
  Property absence alone is not evidence of no backing association.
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
  controlled-lab evidence, without inferring configuration history from absence.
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
