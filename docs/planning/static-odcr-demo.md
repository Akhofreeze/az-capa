# Static ODCR demo on GitHub Pages

## Status and objective

Local implementation is available: the package-selected transport, synthetic
fixtures, local edits/reset, packaging, preview server, and focused tests.
See [the local demo guide](../../demo/README.md) for usage.
Manual branch-based Pages publication is implemented in
[publish-demo.ps1](../../publish-demo.ps1). The
[public demo](https://gibet-code.github.io/az-capa/) is deployed and verified.
Custom GitHub Actions workflow automation remains deferred.

Publish a public, interactive demonstration of ODCR Coverage and Usage at
`https://gibet-code.github.io/az-capa/`, using the actual frontend and entirely
synthetic, bundled data. Host it on GitHub Pages without Azure infrastructure,
credentials, a backend, or a separately maintained frontend fork.

## Scope

Include:

- Coverage charts, tables, prerequisites, reservation states, and detail views.
- Single and bulk coverage decisions, priorities, and notes, saved only in the
  visitor's browser.
- Usage charts and tables, reservation/group views, hours/cost, existing usage
  periods, and the deleted-reservation option.
- Global subscription, location, and Business Context filters; existing report
  filters, grouping, search, pagination, zone switching, and CSV export.
- A persistent Demo indicator beside the app name, with synthetic-data details
  and Reset demo available on hover, focus, or tap.

Exclude Settings, Allocation Events, notifications, collection controls,
uploads, authentication, real Azure resource operations, and shared edits.
Do not simulate an operational backend or claim the demo validates collection,
Azure RBAC, or orchestration.

## Design

### 1. Select the data transport during packaging

Keep the current classic-script Alpine.js application and frontend report models.
Do not introduce a frontend framework, bundler, service worker, or mock server.

Extract only the network invocation from
[the shared HTTP helper](../../web/js/shared/http.js) into a small transport
script loaded before that helper:

```text
Production reports -> shared HTTP helpers -> production transport -> fetch/API
Demo reports       -> shared HTTP helpers -> demo transport -> bundled JSON
                                                          -> local edits
```

The production transport delegates to browser `fetch`. The demo transport
returns compatible responses for explicitly supported method/path combinations.
Keep error extraction, JSON handling, and latest-request cancellation shared.
Preserve abort behavior so changing filters cannot commit stale responses.

The demo packager substitutes the transport in its output only. There is no
query parameter, localStorage setting, or production feature flag that selects
synthetic data. Unhandled demo requests fail explicitly; they never fall through
to a real API.

### 2. Bundle a coherent synthetic environment

Store demo-only source files under a new top-level `demo` directory, outside
[the production frontend](../../web). Include the adapter, bootstrap behavior,
synthetic JSON, and a short maintenance guide.

Use one consistent synthetic resource inventory across both reports:

- Several fictional subscriptions, locations, resource groups, and VM sizes.
- Zonal and regional resources with logical/physical zone mappings.
- Required, not-required, and unmarked coverage; multiple priorities.
- Passed, failed, and unknown prerequisites and representative reservation states.
- Reserved capacity with full, partial, and unused usage; deleted reservations.
- Business Context values, including an unmapped value.
- Enough rows for pagination and meaningful multi-dimensional filtering.

Use no captured production payloads, tenant information, account configuration,
or real editor identities. Prefer deterministic fixtures with explicit expected
totals over independent random records.

Supply API-ready synthetic report records rather than reimplementing Azure
eligibility, reconciliation, or cost aggregation logic. Reuse the real frontend
models to calculate the charts and report views.

Use one clearly labeled reference time per demo session. Shift only declared
fixture timestamps relative to that reference time so history stays coherent
without changing durations or historical cost/hour totals. Tests pin that clock.

### 3. Implement only the contracts the reports consume

| Method and logical path | Demo behavior |
| --- | --- |
| `GET /api/me` | Fictional visitor, report access only, no administrator or local-role switching capabilities; not actually authenticated |
| `GET /api/features` | ODCR enabled, Allocation Events disabled |
| `GET /api/global-filters/catalogue` | Catalogue derived from the synthetic inventory |
| `POST /api/odcr/coverage` | Scoped coverage records, metadata, and visitor-local decision overlays |
| `POST /api/odcr_usage/list` | Scoped reservation/group records, counts, and usage metadata |
| `PUT /api/odcr/coverage/decisions` | Validate input, update local decisions, return the existing update response shape |

Confirm exact fields against current endpoint projections and frontend consumers
before constructing the fixtures. Preserve schema versions, metadata, counts,
and any compatibility aliases consumed by the application.

Apply subscription, location, and Business Context scope semantics consistently
to both reports, including empty results and unmapped values. Do not copy
frontend chart calculations into the adapter.

Read bundled JSON using asset-relative URLs that work under `/az-capa/`.
Logical `/api/...` names are adapter dispatch keys, not outgoing demo requests.
External Azure links must not navigate to fictional resources; disable or replace
those actions in the demo with an explicit explanation.

### 4. Reuse routing and authorization-aware presentation

Use existing capability and feature gates in
[the application root](../../web/app.js) and
[feature activation](../../web/js/features/feature-activation.js).
The demo starts on Coverage and exposes Coverage and Usage only.

Verify direct hashes for Settings and Allocation Events redirect to Coverage.
Handle unknown hashes explicitly as well; existing routing must not accidentally
display Settings in the demo.

Add a minimal, explicitly selected demo bootstrap/presentation hook for the
header indicator, reset action, and demo navigation rules. Keep production defaults and
authentication behavior unchanged. Do not duplicate the HTML or strip arbitrary
sections with brittle string replacements. If packaging replaces a script
reference or explicit marker, assert that it matches exactly once.

Retain shared feature scripts where needed by Alpine root composition and
template expressions. Hiding excluded modules does not require a separate
frontend dependency-pruning project.

Use a demo-specific, versioned storage namespace for decisions and preferences.
Reset removes only this demo's keys and restores the original inventory,
filters, and selections. Never clear all origin storage: other GitHub Pages
projects can share the same origin. Surface storage read/write failures rather
than reporting an edit as successfully persisted.

### 5. Produce separate deployment artifacts

Add a lightweight local demo packaging command, preferably PowerShell to match
[the existing packaging entry point](../../build-function-package.ps1).
Run the same command in GitHub Actions using PowerShell Core.

The command assembles a clean staging directory under ignored `artifacts`,
copies the required shared assets and licenses, selects the demo transport and
bootstrap, and includes only the approved synthetic files. It does not modify
source files, install Python dependencies, or build the Function container.
Validate output paths before replacing any previous generated directory.

Production packaging remains independent:

- Keep all demo-only sources outside the application directories copied by
  [the Function packager](../../tools/function-package/package.sh).
- Add the production transport to the static asset allowlist in
  [the web blueprint](../../functions/web_bp.py).
- Extend [package validation](../../build-function-package.ps1) to reject
  demo-only files and verify that production HTML selects the real transport.
- Apply equivalent composition checks before a Pages artifact can be published.
- Never publish the repository root, local settings, or a Function deployment ZIP.

### 6. Publish through GitHub Actions (deferred)

The current publishing path uses the local publisher to push generated assets
and `.nojekyll` to `gh-pages`, with Pages serving the branch root. GitHub manages
its internal Pages deployment; no custom workflow is configured. The workflow
below remains a future automation option.

Add one Pages workflow with:

- Manual dispatch and relevant changes pushed to `main`.
- Pull-request validation for the same paths, without deployment privileges.
- Path filters covering the shared frontend, demo source, packaging scripts,
  relevant contract tests, and the workflow itself.
- A standard GitHub-hosted Ubuntu runner and a pinned supported Node runtime.
- Packaging and focused tests before uploading the generated Pages directory.
- Official configure/upload/deploy Pages actions pinned according to repository
  policy; short artifact retention and no unnecessary caches.
- A separate deploy job, restricted to trusted `main` pushes or manual runs on
  `main`, with `pages: write`, `id-token: write`, and the `github-pages` environment.
- Read-only permissions for validation, deployment concurrency control, and no
  `pull_request_target` execution of contributor code.

One-time repository setup: enable Pages with GitHub Actions as the publishing
source and confirm environment deployment rules. No Azure credentials or paid
runner are required. Standard hosted runner compute is free for this public
repository; storage allowances and Pages usage limits still apply.

## Implementation sequence

1. Establish report fixtures and expected scenario totals; document their contracts.
2. Extract the transport seam and verify unchanged production request behavior.
3. Implement the demo adapter, local persistence, scoped data, and reset behavior.
4. Add demo presentation and routing, preserving shared report rendering.
5. Add reproducible static packaging and production/demo isolation checks.
6. Add focused automated validation and the Pages workflow.
7. Enable Pages, deploy, and verify the actual project-site URL.

Steps 3 and 4 depend on the transport/contracts; packaging depends on the selected
entry points. Publication depends on packaging and passing validation.

## Validation and acceptance

Use existing pytest/Node integration conventions in
[report model tests](../../tests/integration/test_report_model.py) and
[web asset tests](../../tests/integration/test_web_assets.py) for applicable checks.
Keep demo packaging validation executable without the Python backend.

Required checks:

- Production HTTP behavior, identity, routing, and report tests remain unchanged.
- Demo fixtures feed the actual Coverage and Usage models with expected totals,
  coherent resource relationships, and the required nonempty scenarios.
- Scope combinations, unmapped Business Context, and empty results work in both
  modules; scoped counts and metadata agree with the returned records.
- Single/bulk edits, clearing a decision, reload persistence, invalid input,
  storage errors, reset, and cancellation behave correctly.
- Adapter contract checks cover required fields against backend projections;
  frontend-only smoke tests must not be the sole protection against API drift.
- Unknown methods/routes produce visible errors and never make network requests.
- Browser smoke tests serve the generated site beneath `/az-capa/`, exercise both
  reports, chart interactions, filtering, CSV contents, edits, reload, and reset.
- Browser checks assert no uncaught errors, missing assets, API/authentication
  requests, or unexpected external requests. Include a narrow viewport check.
- Settings, Allocation Events, role switching, and sign-out are unavailable,
  including direct hash navigation.
- Production artifacts contain neither demo data nor demo entry points; the demo
  artifact contains no backend, settings files, or credentials.
- Deployed Pages URL loads over HTTPS and both report deep links survive refresh.

Use existing browser tooling first. If repeatable CI browser checks require a
new test dependency, add only the minimal browser-test tooling for these journeys.
Run targeted tests during implementation; final release validation includes the
existing production package checks.

## Documentation and ongoing maintenance

Add the live demo link and its synthetic-data disclaimer to
[the README](../../README.md) once the deployment is verified. The demo guide
documents local packaging/preview, Pages setup, reset/storage behavior, fixture
updates, publication triggers, and supported/non-supported interactions.

For each ODCR feature change, review whether the request/response contract,
synthetic scenarios, adapter, or smoke journeys need an update. Presentation-only
changes should flow through the shared UI without a second implementation.
Keep expected fixture totals and backend contract checks current. Disable Pages
publication on validation failure rather than deploying a partially working demo.

## Estimate

Approximately 2-3 engineering days for the initial implementation, subject to
contract details and browser-test setup, plus repository-owner Pages enablement.
Do not add excluded modules or backend simulation to meet this estimate.
