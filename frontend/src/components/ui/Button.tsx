import { motion } from "motion/react";
import type { HTMLMotionProps } from "motion/react";
import { cn } from "../../lib/utils";

// Available button colour variants.
type ButtonVariant =
  | "primary"
  | "secondary"
  | "success"
  | "warning"
  | "danger";

// Extend Motion's native button properties.
interface ButtonProps extends HTMLMotionProps<"button"> {
  variant?: ButtonVariant;
}

// Centralized colour combinations.
// Bright backgrounds always use dark text.
const variants: Record<ButtonVariant, string> = {
  primary:
    "bg-lavender text-ink border-lavender",

  secondary:
    "bg-elevated text-foreground border-outline",

  success:
    "bg-lime text-ink border-lime",

  warning:
    "bg-sunshine text-ink border-sunshine",

  danger:
    "bg-bubblegum text-ink border-bubblegum",
};

export function Button({
  children,
  variant = "primary",
  className,
  disabled,
  type = "button",
  ...props
}: ButtonProps) {
  return (
    <motion.button
      {...props}
      type={type}
      disabled={disabled}

      // Animate only when the button is enabled.
      whileHover={disabled ? undefined : { y: -3 }}
      whileTap={
        disabled ? undefined : { x: 2, y: 2, scale: 0.98 }
      }

      transition={{
        type: "spring",
        stiffness: 450,
        damping: 22,
      }}

      className={cn(
        "inline-flex items-center justify-center gap-2",
        "rounded-lg border-2 px-4 py-3",
        "text-sm font-extrabold neo-shadow",
        "disabled:cursor-not-allowed disabled:opacity-60",
        variants[variant],
        className
      )}
    >
      {children}
    </motion.button>
  );
}