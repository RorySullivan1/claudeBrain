Fixed `emails/order-shipped.html` in place for classic Outlook. Modern clients keep the rounded button, the web font and stacking columns.

Cause by symptom:
- Full-window stretch: `max-width` was the only width. A 600px ghost table now wraps the content.
- Lost spacing: margins became `<td>` padding, and line heights are pinned.
- Thin button: the padding moved from the `<a>` to a coloured cell.
- Stacked columns: flex became two 268px cells in Outlook.
- Times New Roman: added an `[if mso]` Arial rule.

Also found: the footer's `<td>` was never closed, which can turn the whole message black. I closed it, sized the logo at 160x40 and added the DPI block.

Checked: the HTML parses cleanly with and without the `[if mso]` blocks, and every conditional closes.

Not checked: I can't render classic Outlook here. Please open it there in light and dark mode, at 100% and 150% scaling, and look at the width, button, columns and dark-mode contrast.
