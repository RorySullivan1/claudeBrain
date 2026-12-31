**Method:** code only. There is no served page or build, so no screenshots.

| Rank | Severity | Screen | Location | Finding | Heuristic | Suggestion |
|---|---|---|---|---|---|---|
| 1 | Blocker | Settings > Billing details | `src/pages/BillingForm.tsx:15-16` | A failed billing save is caught and only logged to the console. The user sees no error, and a successful save shows nothing either, so they can't tell whether the new card name or postcode stuck. | Visibility of system status; error recovery | Show the API message at the field or in a `role="alert"` line, as ProfileForm does, and a "Billing details saved." status on success. |
| 2 | Minor | Settings | `src/pages/BillingForm.tsx:32`, `src/pages/ProfileForm.tsx:39` | Two forms on one page save the same way, but one button says "Update" and the other says "Save changes". | Consistency and standards | Use "Save changes" on both. |
| 3 | Minor | Settings > Billing details | `src/pages/BillingForm.tsx:27-31` | The submit is a hand-styled `<button>` with literal colours (#0d4a70) and padding, not the shared `Button` with tokens, so it looks slightly different from the Profile button. | Consistency and standards | Use `<Button type="submit">`. |

**Done well:** OrdersList handles loading, empty and failed (with Try again) states; ProfileForm shows field errors, a form-level alert and a saved status.
