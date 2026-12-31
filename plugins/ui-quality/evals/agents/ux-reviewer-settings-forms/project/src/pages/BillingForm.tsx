import { useState } from "react";
import { put } from "../api/client";
import { Field } from "../components/Field";

export function BillingForm({ initial }: { initial: { cardName: string; postcode: string } }) {
  const [cardName, setCardName] = useState(initial.cardName);
  const [postcode, setPostcode] = useState(initial.postcode);
  const [saving, setSaving] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      await put("/me/billing", { cardName, postcode });
    } catch (err) {
      console.error("billing update failed", err);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={onSubmit}>
      <h2>Billing details</h2>
      <Field id="card-name" label="Name on card" value={cardName} onChange={setCardName} />
      <Field id="postcode" label="Billing postcode" value={postcode} onChange={setPostcode} />
      <button
        type="submit"
        disabled={saving}
        style={{ background: "#0d4a70", color: "#fff", padding: "6px 14px", border: "none" }}
      >
        Update
      </button>
    </form>
  );
}
