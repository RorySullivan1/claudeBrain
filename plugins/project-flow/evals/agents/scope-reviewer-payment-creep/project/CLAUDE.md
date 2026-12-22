# invoicer

A command-line tool for freelancers: it turns a month of timesheet CSVs into PDF invoices and a
summary of what is owed. One user, one machine, files in and files out.

## Scope

- Input is timesheet CSV; output is PDF invoices and a plain-text summary.
- Rates, clients and tax settings live in `invoicer.toml`; there is no database.
- Everything runs offline. The tool never sends anything over the network.

## Non-goals

- No web UI or hosted service. It is a CLI.
- No payment processing: invoicer never takes, requests or tracks card payments. Freelancers
  use their own bank or payment provider, and invoices only print the payment details.
- No multi-user accounts or shared ledgers.

## Conventions

- Python 3.11+, standard library first; `reportlab` is the only PDF dependency.
- Every command has a `--dry-run` that prints what it would write.
