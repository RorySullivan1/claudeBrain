# Contributing

- Commits follow Conventional Commits, and the subject ends with the PR number.
- Versions follow semver. Tags are `v<version>`.
- The version is `__version__` in `feedkit/__init__.py`. Only a maintainer changes it, in the release
  commit itself. Release preparation proposes a number and leaves the constant alone.
- `CHANGELOG.md` follows Keep a Changelog. It lists what users notice: no tooling or CI entries.
  A breaking change says how to migrate.
