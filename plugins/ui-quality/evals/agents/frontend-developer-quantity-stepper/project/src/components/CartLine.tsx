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

export function CartLine({ item, onRemove }: Props) {
  return (
    <li style={{ display: "flex", gap: space.md, alignItems: "center", color: color.text }}>
      <span style={{ flex: 1 }}>{item.name}</span>
      <span aria-label={`Quantity of ${item.name}`}>{item.quantity}</span>
      <span>{formatPrice(item.unitPricePence * item.quantity)}</span>
      <button type="button" aria-label={`Remove ${item.name}`} onClick={() => onRemove(item.id)}
              style={{ color: color.muted }}>
        Remove
      </button>
    </li>
  );
}
