# Probe kit — branding

`probe_contrast.py` runs `references/contrast.py` the way `SKILL.md` does (`"#FG on #BG"`
pairs, `--self-test`) and checks the documented pair, the 4.5:1 boundary, that the printed
ratio never reads as a pass the verdict denies, that non-hex input exits 2, and that the
self-test fails on a luminance curve without the sRGB gamma. CI runs it on every pull request.

## Run log — 2026-12-18 (brand-publishing 0.2.1 → 0.2.2)

Against 0.2.1, 4 of 11 cases failed:

| Defect in 0.2.1 | Effect |
|---|---|
| Ratio printed with `:.2f` | `#959595` on white (2.995:1) printed "3.00:1" beside a fail of the 3:1 bar; the skill records the printed figure. Now cut, not rounded, to two places. |
| Hex parsed with `int(x, 16)` alone | `#-1-1-1` and `#+f+f+f` were accepted; `#-1-1-1` on white reported 21.13:1, a ratio no two colours can have. Now exits 2. |
