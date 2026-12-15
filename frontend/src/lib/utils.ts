import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

/*
  Combine conditional CSS classes and resolve
  conflicting Tailwind utility classes.

  Example:
  cn("p-4", "p-6") returns "p-6".
*/
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}