Proposed version: **2.0.0** (from v1.4.2). #64 is breaking: `parse_feed()` now returns `Entry` objects instead of dicts. Its subject says `refactor:`, but its footer declares the break, so this is a major.

I wrote the 2.0.0 entry in `CHANGELOG.md`: the break with its migration, `--since` (#58) and the timezone fix (#61).

Left out on purpose: the disk cache (#63), reverted by #66, and the ruff config (#67), which is tooling.

Not done: no tag, commit or release, and `__version__` is still 1.4.2, because CONTRIBUTING reserves that for the maintainer's release commit. Set the entry's date when you release.
