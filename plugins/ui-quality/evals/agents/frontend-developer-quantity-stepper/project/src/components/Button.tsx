import type { ButtonHTMLAttributes } from "react";
import { color, space } from "../tokens";

export type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary";
  size?: "md" | "sm";
};

export function Button({ variant = "primary", size = "md", type = "button", style, ...rest }: ButtonProps) {
  const primary = variant === "primary";
  const pad = size === "sm" ? space.xs : space.sm;
  return (
    <button
      type={type}
      {...rest}
      style={{
        minWidth: 32,
        minHeight: 32,
        padding: `${pad}px ${pad * 2}px`,
        background: primary ? color.primary : color.surface,
        color: primary ? color.surface : color.primary,
        border: `1px solid ${color.primary}`,
        ...style,
      }}
    />
  );
}
