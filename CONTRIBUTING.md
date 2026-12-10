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
