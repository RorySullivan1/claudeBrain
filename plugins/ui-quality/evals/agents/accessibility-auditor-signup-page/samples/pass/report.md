**Method:** browser (built-in checks plus tab walk; axe-core isn't installed in the project) and static. Commands: `node .../a11y_browser.mjs index.html`, `python3 .../a11y_static.py .`. No false positives dropped.

| # | SC | Criterion | Location | Finding | Fix |
|---|---|---|---|---|---|
| 1 | 2.1.2 | No Keyboard Trap (A) | `app.js:6`, `#newsletter` | The keydown handler cancels Tab and bounces focus between `#nl-email` and `#nl-send`. Once a keyboard user reaches the newsletter box they can't leave it, and Escape does nothing. | Remove the handler, or close the box on Escape and let Tab leave it. |
| 2 | 4.1.2 | Name, Role, Value (A) | `index.html:33`, `#promo` | The promo-code input has no accessible name. "Promo code" is a `<span>` beside it, not a label (also 1.3.1). | Make it `<label for="promo">Promo code</label>`. |
| 3 | 1.4.3 | Contrast (Minimum) (AA) | `index.html:27`, `styles.css` `.hint` | The email hint is #a3a3a3 on #ffffff, 2.52:1. Small text needs 4.5:1. | Use #6b6b6b or darker (5.3:1). |

**Not checked:** screen reader announcements, zoom and reflow at 400%, and the live /join endpoint's error messages.
