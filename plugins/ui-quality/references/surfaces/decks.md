# Slide decks

PowerPoint (`.pptx`) and HTML decks. brand-publishing's `presentation-design` and `deck-builder`
skills own the look. This note covers only whether people can use it.

## How to check
- `.pptx`: unzip it and read `ppt/slides/slideN.xml`. `python3 -c "import pptx"` succeeding means
  python-pptx can list shapes, titles and alt text (`descr` on `p:cNvPr`). Install nothing.
- HTML decks: the web surface's checks apply, per slide.

## Accessibility: what to look for
| Look for | SC |
|---|---|
| A slide with no title placeholder, or two slides with the same title | 2.4.2, 2.4.6 |
| Pictures, charts and icons with no alt text (`descr`), or decorative ones not marked decorative | 1.1.1 |
| Reading order: the shape order in the XML against the visual order | 1.3.2 |
| Text below 4.5:1 against the slide or picture behind it, chart labels included | 1.4.3 |
| Meaning carried only by colour in charts (red and green series with no labels) | 1.4.1 |
| Text boxes drawn as shapes instead of placeholders, so the outline view loses them | 1.3.1 |
| Auto-advancing slides or animation with no way to pause | 2.2.2 |

## UX: what to look for
One message per slide, said in the title. Dense tables moved to an appendix. Consistent placement
of recurring elements. Speaker notes where the slide says less than the speaker will.
