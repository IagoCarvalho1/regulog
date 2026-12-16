# Changelog

All notable changes to the `regulog` meta-package are recorded here. Format:
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versioning:
[SemVer](https://semver.org/spec/v2.0.0.html).

## [0.3.0] — 2026-04-30

### Added
- Initial release of the `regulog` meta-package as part of the v0.3 modular
  workspace rollout. The distribution is intentionally empty: it ships only a
  version string and a docstring, and its sole purpose is to declare the
  umbrella dependency set covering every workspace member.
- Runtime dependencies (each pinned `>=0.3.0,<0.4.0`):
  `regulog-core`, `regulog-search`, `regulog-runtime`, `regulog-llm`, `regulog-pipeline`,
  `regulog-integrations`, `regulog-cli`, `regulog-server`.

### Notes
- This package contains no re-exports. Users must import from the concrete
  sub-packages (e.g. `from regulog_core import ComplianceVerifier`). The legacy
  monolithic `from regulog import ...` paths live in the parent `python/regulog/`
  source tree and will be removed in v1.0.
- For minimal installs, depend on individual workspace members directly
  (`regulog-core`, `regulog-cli`, etc.) rather than this
  meta-package.
