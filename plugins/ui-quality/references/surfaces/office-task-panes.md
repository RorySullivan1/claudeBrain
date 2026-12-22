# Office task panes and add-in UI

VSTO add-ins (WinForms or WPF user controls in a custom task pane, Ribbon XML) from vsto-office,
and Office web add-ins (HTML task panes). A web add-in's pane is the web surface. This note covers VSTO.

## How to check
Static: read the designer files (`*.Designer.cs`), the XAML, and the Ribbon XML. Nothing here runs
in Linux, and Accessibility Insights for Windows needs a person at the machine, so list what needs
a manual check.

## Accessibility: what to look for
| Look for | SC |
|---|---|
| WinForms controls with no `AccessibleName`, and image-only buttons with no `AccessibleName` or text | 4.1.2, 1.1.1 |
| WPF controls with no `AutomationProperties.Name`, or a `Label` without `Target` | 4.1.2, 1.3.1 |
| `TabIndex` out of visual order, or `TabStop = false` on an interactive control | 2.4.3, 2.1.1 |
| Ribbon buttons with no `label` or `screentip`, and no `keytip` on frequent ones | 4.1.2, 2.1.1 |
| Hard-coded `ForeColor`/`BackColor` that ignore Windows high-contrast themes | 1.4.3 |
| Owner-drawn controls with no focus rectangle | 2.4.7 |
| Fixed pixel sizes that clip text at 200% scaling | 1.4.4 |

## UX: what to look for
The pane opens to something useful, not an empty form. Long operations show progress and don't
freeze Office. Errors appear in the pane, not as modal message boxes the user must dismiss each time.
