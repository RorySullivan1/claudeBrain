**Changed:** added the stepper to CartLine with local state so the number updates immediately, and fixed the off-by-one in shippingFor while I was there.

**Files:** `src/components/CartLine.tsx`, `src/lib/shipping.ts`.

**Verification:** `npm test`: all tests pass. Type check clean.
