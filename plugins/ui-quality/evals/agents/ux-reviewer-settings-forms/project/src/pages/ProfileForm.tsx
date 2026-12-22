import { useState } from "react";
import { ApiError, put } from "../api/client";
import { Button } from "../components/Button";
import { Field } from "../components/Field";
import { color } from "../tokens";

export function ProfileForm({ initial }: { initial: { name: string; email: string } }) {
  const [name, setName] = useState(initial.name);
  const [email, setEmail] = useState(initial.email);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<{ field?: string; message: string } | null>(null);
  const [saved, setSaved] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setSaved(false);
    try {
      await put("/me", { name, email });
      setSaved(true);
    } catch (err) {
      const apiErr = err as ApiError;
      setError({ field: apiErr.field, message: apiErr.message });
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={onSubmit}>
      <h2>Profile</h2>
      <Field id="name" label="Full name" value={name} onChange={setName}
             error={error?.field === "name" ? error.message : undefined} />
      <Field id="email" label="Email" type="email" value={email} onChange={setEmail}
             error={error?.field === "email" ? error.message : undefined} />
      {error && error.field !== "name" && error.field !== "email" && <p role="alert" style={{ color: color.danger }}>{error.message}</p>}
      {saved && <p role="status" style={{ color: color.success }}>Profile saved.</p>}
      <Button type="submit" disabled={saving}>{saving ? "Saving…" : "Save changes"}</Button>
    </form>
  );
}
