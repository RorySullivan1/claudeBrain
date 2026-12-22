export function CartLine({ name, quantity, onRemove }: { name: string; quantity: number; onRemove: () => void }) {
  return (<li>{name} x {quantity} <button onClick={onRemove}>Remove</button></li>);
}
