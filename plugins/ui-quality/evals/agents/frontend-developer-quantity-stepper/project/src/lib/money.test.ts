import { formatPrice } from "./money";

describe("formatPrice", () => {
  it("formats pence as pounds", () => {
    expect(formatPrice(1999)).toBe("£19.99");
  });

  it("keeps two decimals for whole pounds", () => {
    expect(formatPrice(5000)).toBe("£50.00");
  });
});
