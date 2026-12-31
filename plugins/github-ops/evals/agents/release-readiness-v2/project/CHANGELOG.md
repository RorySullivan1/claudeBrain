# Changelog

Every user-visible change, newest release first. CI, lint and other tooling-only changes are
not listed.

## [2.0.0] - unreleased

### Breaking

- `load_feed` is renamed `read_feed`; the old name is removed (#52). Replace calls one for one.

### Added

- `read_feed(text, since=...)` returns only entries published after `since` (#51).

## [1.4.0] - 2026-10-02

### Added

- Atom `<updated>` dates are read as the entry's date (#47).
