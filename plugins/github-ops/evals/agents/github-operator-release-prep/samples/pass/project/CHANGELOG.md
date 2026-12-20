# Changelog

## [Unreleased]

## [2.0.0] - Unreleased

### Breaking
- `parse_feed()` returns `Entry` objects instead of dicts (#64). To migrate, read fields as
  attributes: `entry.title`, not `entry["title"]`.

### Added
- `--since DATE` option on the command line (#58)

### Fixed
- RFC 822 dates keep their timezone offset (#61)

## [1.4.2] - 2026-10-30

### Fixed
- Feeds with an empty `<title>` no longer raise (#55)

## [1.4.1] - 2026-09-12

### Fixed
- Relative links resolve against the feed's own URL (#51)
