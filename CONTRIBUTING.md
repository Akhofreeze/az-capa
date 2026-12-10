# Contributing

Thank you for helping improve Azure Capacity. Contributions can include bug
reports, documentation, tests, and code.

## Community

We adopt the [Contributor Covenant, version 2.1](https://www.contributor-covenant.org/version/2/1/code_of_conduct/).
Be respectful and constructive in issues, reviews, and other project spaces.
The maintainers still need to establish a private reporting channel for
conduct concerns.

## Reporting issues

Search existing issues before opening a new one. For a bug, describe the
expected and actual behavior, steps to reproduce it, and relevant environment
details. For a feature, explain the problem and the proposed outcome. Discuss
substantial changes in an issue before implementing them.

Never include tokens, credentials, tenant or subscription data, customer data,
or other sensitive information in issues, screenshots, logs, or pull requests.
Use synthetic or redacted examples.

**Do not report suspected vulnerabilities in public issues or pull requests.**
A private security reporting channel has not yet been established; the
maintainers need to define one before security reports can be accepted.

## Development setup

For the synthetic UI demo, follow the [demo guide](demo/README.md); it requires
Node.js 22+ and PowerShell 7+, but no Azure account or backend.

For Python tests, use Python 3.12 and create a virtual environment. From the
repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

On Linux, use `.venv/bin/python` instead of `.\.venv\Scripts\python.exe`.
Some frontend integration tests require Node.js. See the [package build
guide](docs/operations/function-package-deployment.md) for a containerized
build that runs the Python test suite.

### Run the Function App locally (WSL)

Use WSL for local development and sign in first:

```bash
az login --use-device-code
az account show
```

Install Python dependencies:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Install local toolchain (repository-scoped, no global install required):

```bash
mkdir -p artifacts/local-tools
cd artifacts/local-tools
curl -fsSLo SHASUMS256.txt https://nodejs.org/dist/latest-v22.x/SHASUMS256.txt
archive=$(awk '$2 ~ /^node-v22\..*-linux-x64\.tar\.xz$/ {print $2; exit}' SHASUMS256.txt)
curl -fsSLo "$archive" "https://nodejs.org/dist/latest-v22.x/$archive"
grep "  $archive$" SHASUMS256.txt | sha256sum -c -
tar -xf "$archive"
NODE_DIR="$PWD/${archive%.tar.xz}"
export PATH="$NODE_DIR/bin:$PATH"
npm install --prefix "$PWD/functions" --no-audit --no-fund --no-save azure-functions-core-tools@4
cd ../..
```

Start two local Azurite instances (app + Durable) with API-version check disabled:

```bash
mkdir -p artifacts/local-storage/app artifacts/local-storage/durable
root=$(pwd -P)
docker run -d --name az-capa-local-app \
  -p 127.0.0.1:11000:10000 -p 127.0.0.1:11001:10001 -p 127.0.0.1:11002:10002 \
  --mount "type=bind,source=$root/artifacts/local-storage/app,target=/data" \
  mcr.microsoft.com/azure-storage/azurite:3.35.0 \
  azurite -l /data --blobHost 0.0.0.0 --queueHost 0.0.0.0 --tableHost 0.0.0.0 --skipApiVersionCheck

docker run -d --name az-capa-local-durable \
  -p 127.0.0.1:12000:10000 -p 127.0.0.1:12001:10001 -p 127.0.0.1:12002:10002 \
  --mount "type=bind,source=$root/artifacts/local-storage/durable,target=/data" \
  mcr.microsoft.com/azure-storage/azurite:3.35.0 \
  azurite -l /data --blobHost 0.0.0.0 --queueHost 0.0.0.0 --tableHost 0.0.0.0 --skipApiVersionCheck
```

Create local profile files:

Create `local.settings.ENTREPRISE.json` in the repository root with this local
profile. Replace the storage placeholders with your Azurite connection strings.
Use separate local instances for application data and Durable Functions:

```json
{
  "IsEncrypted": false,
  "Values": {
    "FUNCTIONS_WORKER_RUNTIME": "python",
    "AzureWebJobsStorage": "<AZURITE_APP_CONNECTION_STRING>",
    "AzureDurableFunctionStorage": "<AZURITE_DURABLE_CONNECTION_STRING>",
    "AZ_CAPACITY_LOCAL_DEVELOPMENT": "true",
    "AZ_CAPACITY_START_STANDALONE_AZURITE": "true",
    "AzureWebJobsSecretStorageType": "files",
    "AzureWebJobsDisableHomepage": "true",
    "SCOPE_SUBSCRIPTION_IDS": "",
    "SCOPE_MANAGEMENT_GROUP_IDS": "",
    "SCOPE_LOCATIONS": "",
    "DATA_COLLECTION_DISPATCH_SCHEDULE": "0 */5 * * * *",
    "COST_MANAGEMENT_METHOD": "per-billing",
    "COST_MANAGEMENT_AGREEMENT_TYPE": "mca",
    "COST_MANAGEMENT_BILLING_ACCOUNT_ID": "",
    "COST_MANAGEMENT_BILLING_PROFILE_ID": "",
    "COST_MANAGEMENT_MAX_CONCURRENCY": "1",
    "COST_MANAGEMENT_TIME_CHUNK_DAYS": "0",
    "COST_FINALIZATION_LAG_DAYS": "2",
    "USAGE_HISTORICAL_DAYS": "30",
    "ACTIVITY_LOG_HISTORICAL_DAYS": "10",
    "ACTIVITY_LOG_INLINE_PAYLOAD_MAX_BYTES": "0",
    "ACTIVITY_LOG_MAX_CONCURRENCY": "20",
    "VM_USAGE_TABLE_NAME": "VmDailyUsage",
    "VM_USAGE_CHECKPOINT_TABLE_NAME": "VmUsageCheckpoints",
    "CR_USAGE_TABLE_NAME": "CrDailyUsage",
    "CR_USAGE_CHECKPOINT_TABLE_NAME": "CrUsageCheckpoints"
  }
}
```

Configure the app connection string for Azurite blob, queue, and table ports
`11000`, `11001`, and `11002`, and the Durable connection string for ports
`12000`, `12001`, and `12002`. See the [Azurite documentation](https://learn.microsoft.com/en-us/azure/storage/common/storage-connect-azurite)
for local connection string format and development credentials.

Set the scope and, if using billing-based Cost Management, the billing account
and profile IDs for your own environment. An empty subscription and management
group scope discovers subscriptions visible to the signed-in account; restrict
it if needed. See [environment variables](docs/operations/environment-variables.md)
for configuration details. Keep local settings private and never commit real
credentials or organization-specific identifiers.

Start the app with the local launcher script:

```powershell
.\start-local.ps1 ENTREPRISE
```

The launcher starts the two Azurite instances when needed and **overwrites**
`local.settings.json` with the selected profile before running `func start`.
Both local settings files are ignored by Git.

### Run the Function App locally on Windows

After installing the Python dependencies, install Azure Functions Core Tools,
Azure CLI, Node.js, and the Azurite VS Code extension. Sign in with `az login`
using an account with access to the Azure resources you intend to query.

Run the relevant JavaScript tests for frontend changes as well:

```powershell
node --test tests\web\auth-transport.test.js
node --test demo\tests\demo.test.js
```

The demo test command above is for Windows. See the demo guide for preview and
packaging instructions.

## Pull requests

1. Fork the repository and create a branch from an up-to-date `main`.
2. Keep the change focused, follow existing conventions, and add or update
   tests for changed behavior. Update documentation when behavior or setup
   changes.
3. Run the relevant tests and include results and any untested scenarios in
   the pull request. Never deploy to a shared Azure environment without its
   owner's permission.
4. Push your branch to your fork and open a pull request against the original
   repository's `main`. Describe the problem, the change, and how it was
   validated; link any relevant issue. Include screenshots for visual changes
   when useful, using only synthetic or redacted data.
5. Address review feedback and keep the branch current. Maintainers review
   and decide whether to merge the contribution.

Maintainers with write access may use branches in the original repository.
No DCO sign-off or CLA is currently required.

## License

Contributions to this project are made under the [Apache License 2.0](LICENSE).
Only submit material you have the right to contribute, and preserve applicable
third-party licenses and notices.
