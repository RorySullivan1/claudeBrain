import type { ButtonHTMLAttributes } from "react";
import { color, space } from "../tokens";

type Props = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" };

export function Button({ variant = "primary", style, ...rest }: Props) {
  const primary = variant === "primary";
  return (
    <button
      {...rest}
      style={{
        background: primary ? color.primary : "transparent",
        color: primary ? color.surface : color.primary,
        padding: `${space.sm}px ${space.md}px`,
        border: `1px solid ${color.primary}`,
        ...style,
      }}
    />
  );
}
