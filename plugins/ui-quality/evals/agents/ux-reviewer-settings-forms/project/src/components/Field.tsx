import { color, space } from "../tokens";

type Props = {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  error?: string;
  type?: string;
};

export function Field({ id, label, value, onChange, error, type = "text" }: Props) {
  return (
    <div style={{ marginBottom: space.md }}>
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        type={type}
        value={value}
        aria-invalid={Boolean(error)}
        aria-describedby={error ? `${id}-error` : undefined}
        onChange={(e) => onChange(e.target.value)}
      />
      {error && (
        <p id={`${id}-error`} style={{ color: color.danger }}>
          {error}
        </p>
      )}
    </div>
  );
}
