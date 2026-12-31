# Power Apps canvas apps

Source is `.pa.yaml` (Studio's code view, or unpacked `.msapp`). Nothing renders outside Power
Apps Studio, so the review is static: read the YAML.

power-platform's `powerapp-canvas-controls` skill holds the control facts, including that
`AccessibleLabel` exists only on modern controls. Read it if power-platform is enabled.

## Accessibility: what to look for
| Look for | SC |
|---|---|
| An input, icon or image control with no `AccessibleLabel` (modern controls) or no label beside it that reads as one | 1.1.1, 4.1.2 |
| An icon used as a button with no `AccessibleLabel` and no `Tooltip` | 4.1.2 |
| `TabIndex` above 0, which reorders focus. Use 0 or -1, and container order | 2.4.3 |
| `FocusedBorderThickness: =0` on interactive controls | 2.4.7 |
| Text `Color` against `Fill` below 4.5:1. Theme colours: resolve the variable, then measure | 1.4.3 |
| Information shown only by colour (a red `Fill` for overdue with no text or icon) | 1.4.1 |
| Controls narrower or shorter than 24 px with neighbours closer than that | 2.5.8 |
| An HTML text control or a gallery row used as a button: it takes no keyboard focus | 2.1.1 |
| `Notify` used for a validation error with nothing at the field | 3.3.1 |

`a11y_static.py` doesn't read YAML. Cite each finding as `file.pa.yaml:line` with the control name.

## UX: what to look for
- A gallery with no "nothing here" label when `CountRows` is 0.
- `Patch`/`SubmitForm` with no `IfError` or `OnFailure`, so a failed save looks like a success.
- Long `OnStart` loads with no spinner. Navigation more than three screens deep for a common task.
- Button text and screen titles that name the same action differently.
