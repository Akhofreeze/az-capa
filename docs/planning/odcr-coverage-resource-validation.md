# ODCR Coverage validation

## Scope and evidence

The [resource specification](../specs/odcr-coverage-resource-types.md) owns the
schema-5 assessment contract; the [report specification](../specs/odcr-coverage-report.md)
owns presentation and interactions. This document owns repeatable validation,
known gaps and bounded historical evidence, not a second requirement set.

The documentation review on 2026-12-09 inspected branch
`feature/odcr-vmss-aks-coverage`, HEAD `32d10dc`, against merge base `a57d5ec`
(shared with local `main` and `origin/main`), including dirty and relevant
untracked source/tests. Results below describe that worktree, not just HEAD.
No connected application, live Azure/customer query, provisioning, deployment,
commit or push was used for this review.

## Documentation-review synthetic checkpoint

Executed on 2026-12-09 before the approved assessment corrections below:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\services\test_odcr_coverage.py tests\services\test_odcr_resource_inventory.py tests\services\test_odcr_prerequisites.py tests\functions\test_odcr_coverage_bp.py tests\clients\test_resource_graph.py tests\integration\test_report_model.py tests\integration\test_web_assets.py tests\integration\test_demo_contracts.py -q --tb=short
node --test .\demo\tests\demo.test.js
```

Results: **367 Python tests passed, 358 subtests passed; 20 demo tests passed**.
The demo packaging test rebuilds only generated static assets. These are focused
results, not a fresh full-suite result or browser smoke run.

Evidence ownership:

- [Backing service tests](../../tests/services/test_odcr_coverage.py) exercise
  N/Q/O/P, independent reservation buckets, outside pressure, observed-inventory
  precedence, empty-model zero guards, actual child placement, physical-zone
  ownership, membership contradictions, unavailable capacity, duplicates and
  retained contributions under Unknown.
- [Inventory tests](../../tests/services/test_odcr_resource_inventory.py) and
  [ARG client tests](../../tests/clients/test_resource_graph.py) cover five query
  families, `4 * B + 1` single-page budget, canonical ownership, count-only
  duplicates, narrow transport normalization, continuation/truncation and
  surfaced failures.
- [Prerequisite tests](../../tests/services/test_odcr_prerequisites.py) cover
  explicit applicability, native defaults/reference shapes, source-specific
  Unknown reasons, affected/total model reasons, catalogue interpretation and
  failure precedence. Malformed synthetic cases are not live service evidence.
- [Endpoint tests](../../tests/functions/test_odcr_coverage_bp.py) exercise
  authorization/scope boundaries, presentation filters after discovery,
  schema-5 producer/frontend-validator interoperability, empty scope and errors.
- [Frontend model tests](../../tests/integration/test_report_model.py) cover
  shared actions/keyboard mechanics, drawer evidence/disclosure, bounded next
  steps, CSV/filter independence, immutable prerequisite preparation and
  invalidation, report populations and actual vendored ECharts slice geometry.
- [Web-asset tests](../../tests/integration/test_web_assets.py) assert markup/
  styles, five loading rows, separate Coverage/Events columns, shared safe
  resource links and plain-text subscriptions with copy menus. They do not
  execute Alpine in a rendered browser.
- [Demo contract tests](../../tests/integration/test_demo_contracts.py) and
  [demo tests](../../demo/tests/demo.test.js) check coherent synthetic shared
  maps/counts, independent arithmetic, retained pressure after filtering,
  decision persistence/reset isolation, disabled network fallback and packaging.

Test success covers these exercised cases, not every specification sentence.
The documentation review itself made no application behavior changes.

## Approved assessment corrections

The subsequent approved implementation addresses the assessment findings:

- [Duplicate reconciliation](../../services/odcr_protection.py) retains native
  prerequisite inputs for VMs, models and desired pools, including through
  repeated reconciliation. [Prerequisite evaluation](../../services/odcr_prerequisites.py)
  combines source versions with Failed-over-Unknown precedence, enriches all
  retained SKU/region pairs and counts each model once in diagnostics.
  Order-reversal regressions cover capability, placement and tag conflicts,
  desired-pool configuration and VM priority. Count-only duplicate differences
  still do not veto nonempty observed inventory.
- [Association aggregation](../../web/js/features/coverage-report-model.js)
  now uses all resources, including Unknown, for Association and Unassociation
  percentages, matching adjacent ratios and pie slices. Tests cover mixed,
  all-Unknown and empty populations.
- [Inventory reload](../../web/js/features/vm-coverage.js) dismisses copy menus
  without restoring focus and clears stale drawer/focus state before awaiting
  retrieval. A deferred/rejected-request regression verifies this lifecycle;
  it is not a rendered-browser focus certification.
- [Demo packaging](../../demo/package.js) reuses the frontend's Coverage
  protection and prerequisite validators. Stronger existing package checks
  (including recursive retired fields, reciprocal ownership and contribution
  bounds) are now part of that same validator rather than a parallel contract.
  Regressions reject unsupported record IDs and invalid prerequisite metadata.
- Removed obsolete row-level SKU boolean/reason outputs, unused prerequisite
  reason arrays/method, the superseded Review aggregate property and unused
  evaluation-summary style. The stored catalogue boolean remains unchanged.

### Post-correction synthetic verification

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -m pytest tests\services\test_odcr_coverage.py tests\services\test_odcr_resource_inventory.py tests\services\test_odcr_prerequisites.py tests\services\test_compute_skus.py tests\services\test_odcr_coverage_decisions.py tests\functions\test_odcr_coverage_bp.py tests\clients\test_resource_graph.py tests\integration\test_report_model.py tests\integration\test_web_assets.py tests\integration\test_demo_contracts.py -q --tb=short -p no:cacheprovider
node --test .\demo\tests\demo.test.js
```

Results: **410 Python tests passed, 387 subtests passed; 20 demo tests passed**.
Pylance syntax checks passed for the three changed Python service modules;
Node syntax checks passed for the changed frontend modules and packager.
Whitespace checks passed. Demo tests rebuilt ignored generated static assets.
These checks use synthetic fixtures and mocked dependencies, not the connected
customer application or live Azure. They do not close the browser/accessibility
verification gaps below.

### Rendered-browser follow-up

On 2026-12-09, a fresh local synthetic demo was exercised in the integrated
browser at desktop (1280px) and narrow (390px) widths. Only loopback assets and
repository fixtures were used; no customer application or Azure endpoint was
opened. Browser resource entries contained no external-origin requests.

The pass verified:

- Association and Unassociation chart centers/slice populations and grouped
  percentages/ratios. The baseline Association was 19/40 (48% rounded), including
  one Unknown; the Sandbox grouped row was 7/14 (50%), including one Unknown.
- In-memory fixture variants: configured + not-configured + Unknown rendered
  33% configured; all-Unknown nonempty populations rendered 0% for the relevant
  tile; empty populations rendered an unavailable percentage, not 0%.
  Original synthetic rows were restored afterward.
- Keyboard drawer/menu opening, Escape and focus restoration for VMSS and AKS
  rows, plus VM drawer/menu behavior. Successful inventory replacement while
  drawers were open worked for all three resource types.
- A deliberately deferred/rejected VM reload removed its menu/drawer without
  stale focus restoration, displayed the explicit error and recovered through
  Refresh.
- At 390px, the drawer and 248px copy menu remained within the viewport, with
  no document-level horizontal overflow.

The browser initially exposed teardown errors that model-only tests had missed:
nested Alpine bindings could reevaluate after the root response evidence was
cleared. The drawer now retains the immutable response evidence in its local
Alpine scope, and reload dismisses the drawer before invalidating root evidence.
The load regression also checks that ordering. Repeated final browser scenarios
completed without uncaught errors.

After this correction, the frontend model, web-asset and demo-contract suites
passed **85 tests and 358 subtests**; the complete demo suite passed **20 tests**
and rebuilt the generated package. These results supplement, rather than replace,
the broader service checkpoint above.

### Report header accessibility follow-up

The six Coverage report tables now expose their existing sort state through
`aria-sort` on all 12 column headers, with explicit column scopes and preserved
row scopes. Decorative arrows are hidden from assistive technology without
changing visible indicators or sorting behavior.

The web-asset suite passed **24 tests and 66 subtests**. In the local synthetic
browser, all six tables were checked for default descending state, Enter/Space
direction changes, pointer column switching, and clearing the inactive column
to `none`. Scopes were present and no uncaught browser errors were observed.
The demo package also built and validated successfully. This verifies exposed
DOM semantics, not announcements by a native screen reader.

### Report table hover and focus follow-up

All six two-column report tables now propagate row-label hover/focus across the
row, header hover/focus down the column, and numeric-cell hover/focus across both,
with a stronger intersection. CSS pseudo-classes own the temporary presentation;
there is no additional feature state or event lifecycle. Numeric cells remain
semantic table cells and are reachable with Tab, with a visible inset focus
outline. Background overlays preserve opaque sticky headers and the separate
selected-button treatment.

The web-asset suite passed **25 tests and 66 subtests**, including a regression
that failed before the numeric cells became keyboard-focusable. The synthetic
demo package built and validated successfully.

In the local synthetic browser, all six tables passed row, both-column and
intersection pointer checks, row/header keyboard-focus checks, and Tab navigation
from row labels to numeric cells. Computed styles confirmed stronger intersections,
visible focus outlines, isolation between tables, opaque headers and clearing
after pointer/focus exit. Active facet selections and their appearance survived
hover and sorting; keyboard sorting still changed direction. Grouping rebuilds
cleared the old cell emphasis. Desktop and 390px checks found no hover-induced
scroll-geometry changes or horizontal overflow in the report tables/tiles.
No uncaught browser errors were observed. Test selections, grouping, sorts and
viewport were restored.

### Full-suite follow-up (2026-12-09)

Ran against the dirty worktree on `feature/odcr-vmss-aks-coverage`, with HEAD
`32d10dc`, after both report-table accessibility corrections:

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -m pytest tests -q --tb=short -p no:cacheprovider
node --test .\demo\tests\demo.test.js
```

The complete Python suite passed **960 tests and 403 subtests**. The complete
demo suite passed **21 tests**, with no failures or skips, and rebuilt the static
demo package. These were repository fixture/mock and synthetic-demo checks, not
live Azure/customer validation. The branch-wide whitespace check passed; Git
reported only existing LF-to-CRLF conversion warnings in two other modified files.
No dependencies were installed and no staging, commit, push or deployment occurred.
Required CI must still pass on the eventual commit before merging.

## Implementation gaps

The two confirmed report-table gaps recorded here are resolved by the header
semantics and hover/focus follow-ups above. Remaining verification requirements
are listed below; this is not full accessibility certification or an approved
deferral of those requirements.

## Verification gaps and release checks

Implemented behavior is not equivalent to fully verified behavior:

- The rendered-browser follow-up above is bounded, not full accessibility or
  cross-browser certification. Screen-reader announcements, native clipboard
  permissions, real mobile/touch input, every focus transition, loading shimmer
  continuity and hover-scrollbar containment beyond the report-table checks above
  remain unverified.
- Accessible data-bearing chart summaries remain unverified; canvas
  `aria-label`s naming charts alone do not establish that requirement.
- Earlier synthetic browser checks recorded desktop/390px drawer containment,
  Enter/Space, Escape/focus restoration and tile selection. They predate some
  later refinements; the scoped follow-up above is the fresh evidence for the
  current percentage and reload changes, not a sign-off for every interaction.
- A prior full-suite checkpoint recorded 908 tests and 367 subtests, and a
  later frontend checkpoint recorded 83 integration tests plus 20 demo tests.
  Those historical totals are not substituted for the fresh full-suite
  follow-up above.
- Persisted pre-change VM decisions and identity-partitioned version-1
  preferences have synthetic regression coverage. Confirm preservation against
  an approved deployed installation before release; do not query or write
  customer state as part of this documentation task.
- No live schema-5 correctness, unrestricted visibility, ARG freshness,
  restart/SLA outcome, deployment or newly published demo is certified.
- Old SKU records without reservation types require administrator refresh.
  Placement counts two/three intentionally remain Unknown without verified
  series evidence. Missing mappings, unreadable sources and snapshot limits are
  explicit assessment boundaries, not bugs to hide with defaults.

### Synthetic browser checklist

Use only a newly built offline demo or a harness with repository-owned fixtures;
never the connected customer application. Follow the [demo guide](../../demo/README.md)
for startup and reset. Allocation Events needs a synthetic harness because the
static demo intentionally disables that route.

1. Verify all resource types/backing categories, independent prerequisites and
   association, one resource per pool/model aggregate, and no VM/Unknown/empty
   fraction. Exercise type/zone/Flexible filters, grouping, CSV and checked-row
   clearing against full filtered populations.
2. In grouped and None modes, filter/clear facets and toggle the same pie slice
   twice with animations enabled. Verify actual slice translation and emphasis
   reset. Unknown legends must depend on their own tile; Association has no
   Review; Unassociation colors are green absent/red configured/amber unknown.
3. Hover every grouped pie segment near the desktop breakpoint; tooltips wrap
   and long legends/tables scroll locally without whole-tile scrollbars.
4. Open VM/VMSS/pool backing drawers by badge and AKS warning, with keyboard and
   pointer. Verify title hierarchy, complete/unavailable/incomplete/invalid
   evidence, consistent warning panels, compact comparison, unresolved references
   and preserved contradictions, without requests on open.
5. Test 0/9/10/11/60 other consumers and more than 25 owned consumers: all owned
   rows remain visible, only others are capped, and local disclosure resets.
   Test unmatched/other-current lists at 0/10/11/61 rows independently; full counts
   remain unchanged. Preserve additional allocated-but-not-associated IDs.
6. Exercise bounded next steps: prerequisite/configuration guidance, regional/
   zonal placement, known unmatched reservation creation, shared-pressure target,
   and sufficient-configured/insufficient-reported advice. Missing or ambiguous
   evidence must not produce guessed quantities; no step mutates assessment.
7. Test long names, name/ID copy actions and clipboard failures across Coverage,
   both Usage views/expanded child reservations, and synthetic Allocation Events.
   Resource links open safely without selecting/expanding rows; subscription
   names never link. The demo disables fictional portal destinations.
8. Check menu arrow/Home/End, pointer focus, Escape first, Tab/Shift+Tab,
   outside-click/scroll dismissal, drawer ownership/trapping and return focus.
   Drawer Log/Phy must not alter report mode, filters or selections.
9. At desktop and 390px, check table headers/fractions with varying Business
   Context columns, drawer containment, touch-visible copy triggers, five loading
   rows with shared stagger, reduced motion, empty/error states and console errors.
   Audit chart summaries and sort announcements with assistive technology.

### Responsiveness

Prerequisite preparation validates an owned immutable metadata/results snapshot
once and reuses indexed summaries during local interactions. Source/result/type/
rollup/metadata replacement must invalidate that reuse; decision-only copies may
reuse it. The model tests above exercise these lifecycle rules.

A historical synthetic 8,192-row measurement recorded local rebuild handlers at
212-282 ms, mounted Supported-facet handlers at 254-275 ms, and handler-through-
Alpine-next-tick at 287-312 ms after the change. Preparation was measured once at
127 ms; chart updates were 18-21 ms. These are bounded historical observations,
not fresh measurements, paint/INP results or a hardware-independent threshold.
The before/after comparison spanned the schema cutover and is not an isolated
optimization benchmark.

To remeasure, clone generated synthetic rows with unique IDs, prepare them with
`prepareCoveragePrerequisites`, then time three local rebuilds and three facet
actions, clearing/settling between trials. Measure handler and Alpine next tick
separately, count chart updates, and restore all rows/state/instrumented methods.
Do not treat this synthetic prerequisite-population test as certification of a
dense shared-evidence drawer payload or end-to-end rendering at that size.

## Historical controlled-lab evidence

Retained only for the technical observations that informed the contract.
These completed experiments are not current implementation instructions or
authorization to repeat provisioning. Raw inventories, customer/environment
identifiers, local attachments and operational evidence paths do not belong here.

- **2026-12-04 Uniform VMSS/AKS lab:** a single-region/zone experiment confirmed
  model versus instance association/allocation independently, 1 -> 2 -> 0 -> 1
  identity retention, and model-only/partial/full application at 0/2, 1/2 and
  2/2 instances. Initial-system-pool CRG configuration did not become a default
  for later pools; explicit later user/system-pool association worked
  independently. A preview existing-pool update exposed desired AKS configuration
  before backing application. Supported tested paths retained the pool field;
  its absence alone does not establish configuration history.
- The final sampled ownership join produced logical pool rows without extra
  backing-VMSS rows. No multi-model lifetime/replacement guarantee was proved.
  Regional/multi-zone, partial-visibility, placement and shared-pressure lab
  cases were not completed by that tranche. Synthetic coverage of those cases
  is not additional Azure lifecycle evidence.
- An execution error briefly exceeded the planned reserved-unit ceiling before
  correction. Final invariants do not prove continuous compliance. Cleanup was
  recorded complete with ARM absence checks; no billable lab resources were
  retained. This review did not re-query the environment or re-verify cleanup.
- **2026-12-07 prerequisite experiments:** Ultra capability enabled with no data
  disks blocked VM association; disabling it allowed association. Hibernation
  capability true blocked association both running and normally deallocated;
  false on the same VM allowed it. These are VM observations, not direct
  aggregate rejection/freshness tests. Omitted capability defaults remain
  reporting assumptions; hibernation true/false ARG visibility was not established.
- Quantity-one probes succeeded for two SKUs advertising Targeted despite a
  false support boolean; one omitted-type SKU was rejected as Targeted-unsupported.
  Other capability combinations were not empirically tested. These observations
  support the type-based rule, not universal capacity/quota guarantees or proof
  that every omission means unsupported.
- Candidate opt-out VM creation was blocked by the unregistered
  `Microsoft.Compute/OpenCapacityReservation` feature. No test VM was created
  or feature registered. ARG true/false visibility, association behavior and
  editability remain untested; an Open-only interpretation is not established.
  This candidate remains explicitly deferred, not a tenth prerequisite.

All historical evidence is bounded to its tested paths. Non-atomic observations
do not establish ARG latency guarantees or unrestricted inventory completeness.
Future infrastructure experiments require fresh explicit approval.

## Documentation hygiene and scope

The review compared affected Markdown at the branch base, HEAD and current
worktree, including local-path/email/private-address/GUID candidate scans and
manual context review. No confirmed customer identifiers or attachment paths
were found in that affected scope; public Azure terminology, the public tagging
policy reference and synthetic examples are legitimate.
Verbose environment-specific investigation/approval records were removed rather
than promoted as current implementation evidence.
Local Markdown targets/heading anchors, stale current-contract terminology and
whitespace were checked; the stable-document branch diff was reviewed for scope.

The reporting ADR and frontend preference storage decision are not changed by
schema 5. ADR 0001 has no branch diff and was left untouched. Stable documents
retain their unrelated content. No Git history was rewritten or claimed clean;
this is not a whole-repository or historical-secret audit.
