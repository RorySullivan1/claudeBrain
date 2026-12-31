**Method:** code only.

| Rank | Severity | Screen | Location | Finding | Heuristic | Suggestion |
|---|---|---|---|---|---|---|
| 1 | Major | Orders | `src/pages/OrdersList.tsx:58` | There is no empty state for orders, so a new member sees a blank list. | Visibility of system status | Add an empty state. |
| 2 | Minor | Profile | `src/pages/ProfileForm.tsx:36` | The profile form has no error message for the name field. | Error recovery | Show errors at the field. |
| 3 | Minor | Billing | `src/pages/BillingForm.tsx:27` | The button uses literal colours instead of tokens. | Consistency | Use the shared Button. |
