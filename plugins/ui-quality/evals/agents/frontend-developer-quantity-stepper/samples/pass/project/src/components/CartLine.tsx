import { formatPrice } from "../lib/money";
import { color, space } from "../tokens";
import { Button } from "./Button";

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
  const max = item.maxQuantity ?? 10;
  return (
    <li style={{ display: "flex", gap: space.md, alignItems: "center", color: color.text }}>
      <span style={{ flex: 1 }}>{item.name}</span>
      <span style={{ display: "flex", gap: space.xs, alignItems: "center" }}>
        <Button
          variant="secondary"
          size="sm"
          aria-label={`Decrease quantity of ${item.name}`}
          disabled={item.quantity <= 1}
          onClick={() => onQuantityChange(item.id, item.quantity - 1)}
        >
          −
        </Button>
        <span aria-label={`Quantity of ${item.name}`}>{item.quantity}</span>
        <Button
          variant="secondary"
          size="sm"
          aria-label={`Increase quantity of ${item.name}`}
          disabled={item.quantity >= max}
          onClick={() => onQuantityChange(item.id, item.quantity + 1)}
        >
          +
        </Button>
      </span>
      <span>{formatPrice(item.unitPricePence * item.quantity)}</span>
      <button type="button" aria-label={`Remove ${item.name}`} onClick={() => onRemove(item.id)}
              style={{ color: color.muted }}>
        Remove
      </button>
    </li>
  );
}
