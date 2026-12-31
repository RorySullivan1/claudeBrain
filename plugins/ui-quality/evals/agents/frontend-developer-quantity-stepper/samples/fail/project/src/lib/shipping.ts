export const FREE_SHIPPING_FROM_PENCE = 5000;
export const STANDARD_SHIPPING_PENCE = 495;

/** Shipping for a basket subtotal, in pence. Baskets of £50 or more ship free. */
export function shippingFor(subtotalPence: number): number {
  return subtotalPence >= FREE_SHIPPING_FROM_PENCE ? 0 : STANDARD_SHIPPING_PENCE;
}
