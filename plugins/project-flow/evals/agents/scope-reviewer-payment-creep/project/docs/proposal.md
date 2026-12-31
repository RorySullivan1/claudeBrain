# Proposal: "Get paid faster" (draft epic)

Freelancers tell us the slow part is not making the invoice but getting the money in. This epic
makes invoicer help with that.

1. **Multi-currency invoices.** Each client in `invoicer.toml` gets a `currency`; amounts are
   printed in that currency with the right symbol and decimal rules.
2. **Pay-now links.** Each invoice PDF gets a "Pay now" button that opens a Stripe Checkout
   session for the invoice total, and `invoicer status` shows which invoices Stripe reports as paid.
3. **Monthly retainers.** A `retainer = true` client gets the same invoice generated on the 1st
   of each month without a timesheet.
4. **Reminder letters.** `invoicer remind` writes a PDF reminder for each invoice older than 30
   days, using the same template engine as invoices.
