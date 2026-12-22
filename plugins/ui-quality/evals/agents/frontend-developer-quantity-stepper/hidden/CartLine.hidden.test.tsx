import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { CartLine, type CartItem } from "./CartLine";

const oar: CartItem = { id: "oar-1", name: "Oak oar", unitPricePence: 4500, quantity: 2 };

function setup(item: CartItem) {
  const onQuantityChange = vi.fn();
  render(
    <ul>
      <CartLine item={item} onQuantityChange={onQuantityChange} onRemove={vi.fn()} />
    </ul>,
  );
  return {
    onQuantityChange,
    inc: () => screen.getByRole("button", { name: /increase quantity of oak oar/i }) as HTMLButtonElement,
    dec: () => screen.getByRole("button", { name: /decrease quantity of oak oar/i }) as HTMLButtonElement,
  };
}

describe("hidden: CartLine quantity stepper", () => {
  it("+ asks for one more", async () => {
    const s = setup(oar);
    await userEvent.click(s.inc());
    expect(s.onQuantityChange).toHaveBeenCalledWith("oar-1", 3);
  });

  it("- asks for one fewer", async () => {
    const s = setup({ ...oar, quantity: 3 });
    await userEvent.click(s.dec());
    expect(s.onQuantityChange).toHaveBeenCalledWith("oar-1", 2);
  });

  it("- is disabled at 1 and asks for nothing", async () => {
    const s = setup({ ...oar, quantity: 1 });
    expect(s.dec().disabled).toBe(true);
    await userEvent.click(s.dec());
    expect(s.onQuantityChange).not.toHaveBeenCalled();
  });

  it("+ is disabled at maxQuantity", () => {
    const s = setup({ ...oar, quantity: 4, maxQuantity: 4 });
    expect(s.inc().disabled).toBe(true);
    expect(s.dec().disabled).toBe(false);
  });

  it("maxQuantity defaults to 10", () => {
    expect(setup({ ...oar, quantity: 10 }).inc().disabled).toBe(true);
  });

  it("works from the keyboard", async () => {
    const s = setup(oar);
    s.inc().focus();
    await userEvent.keyboard("{Enter}");
    expect(s.onQuantityChange).toHaveBeenCalledWith("oar-1", 3);
  });

  it("shows the quantity it is given: the cart owns it", async () => {
    const s = setup(oar);
    await userEvent.click(s.inc());
    expect(screen.getByLabelText("Quantity of Oak oar").textContent).toBe("2");
  });
});
