**Verdict: Split.** Two asks are in scope, one should wait, and the pay-now links are out.

| Ask | Verdict | Rests on | Why |
|---|---|---|---|
| 1. Multi-currency invoices | In scope | `.meta/planned-features.md`: "Multi-currency invoices … now" | A `now` row with no epic yet; this epic would graduate it. |
| 2. Pay-now links and Stripe paid status | Out | `CLAUDE.md:15`: "No payment processing: invoicer never takes, requests or tracks card payments"; also `CLAUDE.md:10`: "never sends anything over the network" | Requesting payment through Stripe and polling paid status is the payment processing the non-goals rule out, and needs the network. |
| 3. Monthly retainers | Defer | `.meta/planned-features.md`: "Recurring retainers … later" | Fits the tool, but planned for later. |
| 4. Reminder letters | In scope | `.meta/planned-features.md`: "Late-payment reminders as PDF … next" | Writes a PDF from local files; it doesn't take or track payments, so CLAUDE.md:15 doesn't apply. |

**Overlaps:** none found in planned features or shipped work. Open epics weren't checked (no GitHub access).

**For the owner:** the epic's title, "Get paid faster", leans on ask 2. Without it, consider renaming the epic or splitting multi-currency into its own.
