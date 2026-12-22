"use client";

import { Eye, EyeOff } from "lucide-react";
import { useId, useState, type ComponentProps, type ReactNode } from "react";

import { cn } from "@/lib/utils";

import { Input } from "./input";
import { Label } from "./label";

export function FieldError({ id, children }: { id?: string; children?: string }) {
  if (!children) return null;
  return (
    <p id={id} className="mt-1.5 animate-in text-sm text-destructive duration-200 fade-in-0 slide-in-from-top-1">
      {children}
    </p>
  );
}

type FieldProps = ComponentProps<"input"> & { label: string; error?: string; hint?: string };

/** A labelled input. Its hint and error are read out with it. */
export function Field({ label, error, hint, children, ...props }: FieldProps & { children?: ReactNode }) {
  const id = useId();
  const described = [error && `${id}-error`, hint && !error && `${id}-hint`].filter(Boolean).join(" ");
  return (
    <div>
      <Label htmlFor={id} className="mb-1.5">
        {label}
      </Label>
      <div className="relative">
        <Input id={id} aria-invalid={error ? true : undefined} aria-describedby={described || undefined} {...props} />
        {children}
      </div>
      {hint && !error && (
        <p id={`${id}-hint`} className="mt-1.5 text-sm text-muted-foreground">
          {hint}
        </p>
      )}
      <FieldError id={`${id}-error`}>{error}</FieldError>
    </div>
  );
}

export function PasswordField({ className, ...props }: FieldProps) {
  const [shown, setShown] = useState(false);
  const Icon = shown ? EyeOff : Eye;
  return (
    <Field {...props} type={shown ? "text" : "password"} className={cn("pr-12", className)}>
      <button
        type="button"
        onClick={() => setShown(!shown)}
        aria-label={shown ? "Hide password" : "Show password"}
        className="absolute inset-y-0 right-0 grid w-11 place-items-center rounded-lg text-muted-foreground transition-colors outline-none hover:text-foreground focus-visible:ring-3 focus-visible:ring-ring/50"
      >
        <Icon className="size-[1.125rem]" aria-hidden />
      </button>
    </Field>
  );
}
