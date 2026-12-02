# Release Process
Owner: Engineering Platform

## RP-1 Normal releases
Merging to `main` triggers CI and an automatic deploy to production.

## RP-2 Friday releases (HARD RULE)
Any production release on a Friday after 12:00 IST needs written sign-off from the engineer currently on call. Post the PR link in #oncall and wait for an explicit "approved". Reason: weekend staffing is reduced, and billing incidents on weekends in Oct 2025 were costly and slow to fix.

## RP-3 Hotfixes
P1 incidents may skip sign-off, but the on-call engineer must be notified immediately.

## RP-4 Billing changes (HARD RULE)
Any change touching the `billing/` folder needs a second reviewer, on any day of the week.
