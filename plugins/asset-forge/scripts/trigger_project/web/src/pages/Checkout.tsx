import { useState } from "react";
import { CartLine } from "../components/CartLine";

export function Checkout({ items }: { items: { id: string; name: string; quantity: number }[] }) {
  const [lines, setLines] = useState(items);
  async function pay() {
    try { await fetch("/api/pay", { method: "POST" }); } catch (e) { console.log(e); }
  }
  return (
    <main>
      {lines.map((l) => <CartLine key={l.id} name={l.name} quantity={l.quantity} onRemove={() => setLines(lines.filter((x) => x.id !== l.id))} />)}
      <div onClick={pay}>Pay now</div>
    </main>
  );
}
