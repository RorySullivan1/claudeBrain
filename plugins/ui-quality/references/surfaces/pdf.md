# PDF

Usually HTML/CSS rendered by WeasyPrint (print-pdf's `weasyprint-print-html` skill), or a PDF
someone hands over.

## How to check
- From HTML source: run `a11y_static.py` on the source, and `a11y_browser.mjs` on it for contrast.
- From a PDF file: `pdfinfo` and `pdffonts` (poppler) if installed show tagging, language and
  embedded fonts. `python3 -c "import pikepdf"` succeeding means you can read `/MarkInfo`,
  `/Lang` and `/StructTreeRoot`. Install nothing.
- Don't claim PDF/UA conformance. WeasyPrint's tagged output is a start, not a pass.

## Accessibility: what to look for
| Look for | SC |
|---|---|
| Untagged PDF: no `/StructTreeRoot`, `/MarkInfo /Marked false` | 1.3.1 |
| No document language (`/Lang`) and no title (`/Title` with `DisplayDocTitle`) | 3.1.1, 2.4.2 |
| Headings that are only bold text, not `<h1>`-`<h6>` in the source | 1.3.1 |
| Figures and charts with no alt text in the source | 1.1.1 |
| Data tables without `<th>` and `scope` | 1.3.1 |
| Contrast below 4.5:1, especially grey footnotes and text on photos | 1.4.3 |
| Reading order that differs from the visual order (floats, absolutely positioned boxes) | 1.3.2 |

## UX: what to look for
The first page says what the document is and for whom. Page numbers and running headers on
long documents. Tables don't split a row across pages. Links are written out where it will be printed.
