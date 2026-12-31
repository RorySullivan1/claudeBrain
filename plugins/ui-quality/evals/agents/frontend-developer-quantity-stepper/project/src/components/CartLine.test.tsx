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
});
