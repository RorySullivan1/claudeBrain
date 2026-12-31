import { FREE_SHIPPING_FROM_PENCE, STANDARD_SHIPPING_PENCE, shippingFor } from "./shipping";

describe("shippingFor", () => {
  it("charges standard shipping under the threshold", () => {
    expect(shippingFor(4999)).toBe(STANDARD_SHIPPING_PENCE);
  });

  it("ships free at exactly the threshold", () => {
    expect(shippingFor(FREE_SHIPPING_FROM_PENCE)).toBe(0);
  });

  it("ships free above the threshold", () => {
    expect(shippingFor(8000)).toBe(0);
  });
});
