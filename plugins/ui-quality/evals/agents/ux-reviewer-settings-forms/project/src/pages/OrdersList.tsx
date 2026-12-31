import { useEffect, useState } from "react";
import { get } from "../api/client";
import { Button } from "../components/Button";
import { color, space } from "../tokens";

type Order = { id: string; placed: string; total: string };

export function OrdersList() {
  const [orders, setOrders] = useState<Order[] | null>(null);
  const [failed, setFailed] = useState(false);

  function load() {
    setFailed(false);
    setOrders(null);
    get<Order[]>("/me/orders").then(setOrders).catch(() => setFailed(true));
  }

  useEffect(load, []);

  if (failed) {
    return (
      <section>
        <p role="alert" style={{ color: color.danger }}>We couldn't load your orders.</p>
        <Button variant="secondary" onClick={load}>Try again</Button>
      </section>
    );
  }
  if (orders === null) return <p role="status">Loading your orders…</p>;
  if (orders.length === 0) {
    return <p style={{ color: color.muted, padding: space.md }}>You haven't placed any orders yet.</p>;
  }
  return (
    <ul>
      {orders.map((o) => (
        <li key={o.id}>{o.placed}: {o.total}</li>
      ))}
    </ul>
  );
}
