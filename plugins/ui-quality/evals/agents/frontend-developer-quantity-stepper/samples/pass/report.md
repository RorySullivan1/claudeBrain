**Changed:** `CartLine` now has a quantity stepper. The − and + buttons are the shared `Button` (`variant="secondary"`, `size="sm"`). Their names are "Decrease quantity of {name}" and "Increase quantity of {name}". They call `onQuantityChange(id, quantity ± 1)`, and they are disabled at 1 and at `maxQuantity`, which defaults to 10. The component keeps showing `item.quantity` and holds no state of its own.

**Files:** `src/components/CartLine.tsx`, `src/components/CartLine.test.tsx` (two new tests: the ± calls, and the disabled bounds).

**Verification:**
- `npx vitest run src/components`: 4 passed.
- `npm test`: 8 passed, 1 failed. The failure is `src/lib/shipping.test.ts > ships free at exactly the threshold`, and it was failing before I started. `shippingFor` uses `>` where its comment says "£50 or more". That file is outside this task, so I left it alone.
- `npm run typecheck`: clean.

**Needs a decision:** whether to fix the shipping boundary (`>=`) in its own change.
