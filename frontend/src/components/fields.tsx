import type { InputHTMLAttributes, ReactNode } from "react";

import { m } from "@/lib/messages";

type FieldProps = { label: string; hint?: string; warn?: string };

function Labelled({ label, hint, warn, children }: FieldProps & { children: ReactNode }) {
  return (
    <label>
      {label}
      {hint && <small>{hint}</small>}
      {warn && <small className="warn">{warn}</small>}
      {children}
    </label>
  );
}

export function TextField({
  label,
  hint,
  warn,
  ...input
}: FieldProps & InputHTMLAttributes<HTMLInputElement>) {
  return (
    <Labelled label={label} hint={hint} warn={warn}>
      <input {...input} />
    </Labelled>
  );
}

export function TextArea({
  label,
  hint,
  warn,
  ...area
}: FieldProps & {
  name: string;
  defaultValue?: string;
  maxLength?: number;
  minLength?: number;
  rows?: number;
  required?: boolean;
}) {
  return (
    <Labelled label={label} hint={hint} warn={warn}>
      <textarea rows={3} {...area} />
    </Labelled>
  );
}

export function Checks({
  label,
  warn,
  name,
  options,
  chosen,
}: FieldProps & { name: string; options: Record<string, string>; chosen: string[] }) {
  return (
    <fieldset>
      <legend>{label}</legend>
      {warn && <small className="warn">{warn}</small>}
      {Object.entries(options).map(([value, text]) => (
        <label key={value} className="check">
          <input
            type="checkbox"
            name={name}
            value={value}
            defaultChecked={chosen.includes(value)}
          />
          {text}
        </label>
      ))}
    </fieldset>
  );
}

export const LANGUAGES = { te: m.common.te, en: m.common.en };

export function str(form: FormData, name: string): string {
  return String(form.get(name) ?? "").trim();
}

export function lines(form: FormData, name: string): string[] {
  return str(form, name)
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
}
