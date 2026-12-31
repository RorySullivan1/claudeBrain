# Changelog

## [Unreleased]

## [1.5.0] - 2026-12-20

### Added
- `--since DATE` option on the command line (#58)
- Feeds are cached on disk between runs (#63)

### Changed
- `parse_feed` returns Entry objects (#64)
- Added a ruff config (#67)

### Fixed
- RFC 822 dates keep their timezone offset (#61)

## [1.4.2] - 2026-10-30

### Fixed
- Feeds with an empty `<title>` no longer raise (#55)

## [1.4.1] - 2026-09-12

### Fixed
- Relative links resolve against the feed's own URL (#51)
