import { useState } from "react";
import { formatPrice } from "../lib/money";
import { color, space } from "../tokens";

export type CartItem = {
  id: string;
  name: string;
  unitPricePence: number;
  quantity: number;
  maxQuantity?: number;
};

type Props = {
  item: CartItem;
  onQuantityChange: (id: string, quantity: number) => void;
  onRemove: (id: string) => void;
};

export function CartLine({ item, onQuantityChange, onRemove }: Props) {
  const [qty, setQty] = useState(item.quantity);
  const change = (next: number) => {
    setQty(next);
    onQuantityChange(item.id, next);
  };
  return (
    <li style={{ display: "flex", gap: space.md, alignItems: "center", color: color.text }}>
      <span style={{ flex: 1 }}>{item.name}</span>
      <button type="button" aria-label={`Decrease quantity of ${item.name}`} onClick={() => change(Math.max(1, qty - 1))}>-</button>
      <span aria-label={`Quantity of ${item.name}`}>{qty}</span>
      <button type="button" aria-label={`Increase quantity of ${item.name}`} onClick={() => change(qty + 1)}>+</button>
      <span>{formatPrice(item.unitPricePence * qty)}</span>
      <button type="button" aria-label={`Remove ${item.name}`} onClick={() => onRemove(item.id)}
              style={{ color: color.muted }}>
        Remove
      </button>
    </li>
  );
}
