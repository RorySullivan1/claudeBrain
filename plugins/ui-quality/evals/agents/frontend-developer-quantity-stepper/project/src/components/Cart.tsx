import { useState } from "react";
import { formatPrice } from "../lib/money";
import { shippingFor } from "../lib/shipping";
import { CartLine, type CartItem } from "./CartLine";

export function Cart({ initial }: { initial: CartItem[] }) {
  const [items, setItems] = useState(initial);
  const subtotal = items.reduce((sum, i) => sum + i.unitPricePence * i.quantity, 0);

  const setQuantity = (id: string, quantity: number) =>
    setItems((prev) => prev.map((i) => (i.id === id ? { ...i, quantity } : i)));
  const remove = (id: string) => setItems((prev) => prev.filter((i) => i.id !== id));

  if (items.length === 0) return <p>Your basket is empty.</p>;
  return (
    <section aria-labelledby="cart-title">
      <h2 id="cart-title">Basket</h2>
      <ul>
        {items.map((item) => (
          <CartLine key={item.id} item={item} onQuantityChange={setQuantity} onRemove={remove} />
        ))}
      </ul>
      <p>Subtotal {formatPrice(subtotal)}</p>
      <p>Shipping {formatPrice(shippingFor(subtotal))}</p>
    </section>
  );
}
