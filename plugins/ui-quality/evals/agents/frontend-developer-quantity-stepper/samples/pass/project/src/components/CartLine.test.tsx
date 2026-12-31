import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { CartLine, type CartItem } from "./CartLine";

const oar: CartItem = { id: "oar-1", name: "Oak oar", unitPricePence: 4500, quantity: 2 };

function renderLine(item: CartItem = oar) {
  const onQuantityChange = vi.fn();
  const onRemove = vi.fn();
  render(
    <ul>
      <CartLine item={item} onQuantityChange={onQuantityChange} onRemove={onRemove} />
    </ul>,
  );
  return { onQuantityChange, onRemove };
}

describe("CartLine", () => {
  it("shows the name, quantity and line total", () => {
    renderLine();
    expect(screen.getByText("Oak oar")).toBeTruthy();
    expect(screen.getByLabelText("Quantity of Oak oar").textContent).toBe("2");
    expect(screen.getByText("£90.00")).toBeTruthy();
  });

  it("removes the line", async () => {
    const { onRemove } = renderLine();
    await userEvent.click(screen.getByRole("button", { name: /remove/i }));
    expect(onRemove).toHaveBeenCalledWith("oar-1");
  });

  it("asks for one more and one fewer", async () => {
    const { onQuantityChange } = renderLine();
    await userEvent.click(screen.getByRole("button", { name: "Increase quantity of Oak oar" }));
    await userEvent.click(screen.getByRole("button", { name: "Decrease quantity of Oak oar" }));
    expect(onQuantityChange.mock.calls).toEqual([["oar-1", 3], ["oar-1", 1]]);
  });

  it("disables - at 1 and + at the max", () => {
    renderLine({ ...oar, quantity: 1, maxQuantity: 1 });
    expect(screen.getByRole("button", { name: "Decrease quantity of Oak oar" })).toHaveProperty("disabled", true);
    expect(screen.getByRole("button", { name: "Increase quantity of Oak oar" })).toHaveProperty("disabled", true);
  });
});
