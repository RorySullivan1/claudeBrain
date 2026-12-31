# HTML email

Table-based markup that must survive classic Outlook (Word rendering). outlook-email's
`outlook-html-specifications` skill is the rendering contract. Read it if outlook-email is enabled.

## How to check
`python3 ${CLAUDE_PLUGIN_ROOT}/scripts/a11y_static.py email.html`, and `a11y_browser.mjs` on the
same file for contrast and reading order in a browser. A browser pass isn't an Outlook pass.

## Accessibility: what to look for
| Look for | SC |
|---|---|
| Layout tables without `role="presentation"`, so screen readers announce rows and columns | 1.3.1 |
| Images with no `alt`, and `alt` that repeats the filename. Images carrying the message need the message in the alt | 1.1.1 |
| Text set in images (a banner with the offer in it) and no live-text equivalent | 1.4.5 |
| No `lang` on `<html>` or on the main content table | 3.1.1 |
| Contrast below 4.5:1, including on a background image's fallback `bgcolor` | 1.4.3 |
| Links named "click here" or "read more" with no context | 2.4.4 |
| Reading order: the source order of cells, which is what assistive tech reads, against the visual order | 1.3.2 |
| Buttons smaller than 24x24 px, or several links crowded in a footer row | 2.5.8 |

## UX: what to look for
One primary call to action, above the fold at 600 px wide. A plain-text preheader. The sender
and subject say what the email is. The unsubscribe link is easy to find.
