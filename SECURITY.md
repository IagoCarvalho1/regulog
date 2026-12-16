# Security Policy

## Supported versions

regulog is experimental and has no stable release yet. Security fixes are made on
the `main` branch only.

| Version | Supported |
| --- | --- |
| `main` | Yes |
| anything older | No |

## Reporting a vulnerability

**Please do not report security vulnerabilities through public GitHub issues,
discussions or pull requests.**

Report them privately through GitHub's private vulnerability reporting:

1. Go to the [Security tab](https://github.com/esploro-group/regulog/security) of this repository.
2. Click **Report a vulnerability**.
3. Describe the issue, the affected package(s) and version or commit, and steps to
   reproduce. A proof of concept helps.

We aim to acknowledge reports within 5 working days and to keep you updated as we
investigate. Once a fix is available we will publish a GitHub security advisory and
credit you, unless you prefer to stay anonymous.

## Scope

In scope:

- The Python packages under `packages/`, including `regulog-server` (the HTTP service)
  and `regulog-cli`.
- The Rust crate under `regulog-core/`.
- The CI and release workflows in `.github/workflows/`.

Things that are useful to report include injection through rule packs, scenario text
or regulation text; ways to make a stored proof replay with a different verdict
without detection; and path traversal or unsafe deserialisation in proof storage.

Out of scope:

- Incorrect compliance verdicts caused by incomplete or wrong rule sets. These are
  correctness bugs, not security issues: please open a normal issue.
- Vulnerabilities in third-party dependencies that are already publicly known.
  Please report those upstream.
