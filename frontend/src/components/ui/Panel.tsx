import type { ComponentPropsWithoutRef } from "react";
import { cn } from "../../lib/utils";

// Allow all standard HTML section properties.
type PanelProps = ComponentPropsWithoutRef<"section">;

export function Panel({
  children,
  className,
  ...props
}: PanelProps) {
  return (
    <section
      {...props}
      className={cn(
        "rounded-xl border border-outline",
        "bg-surface p-5 neo-shadow",
        className
      )}
    >
      {children}
    </section>
  );
}