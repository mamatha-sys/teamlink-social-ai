/** "2027-01-05" as "Tue, 5 Jan". The date has no time zone, so it is read and shown as UTC. */
export function day(iso: string): string {
  return new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-IN", {
    weekday: "short",
    day: "numeric",
    month: "short",
    timeZone: "UTC",
  });
}

/** A moment in time, as the clock shows it in India. */
export function moment(iso: string): string {
  return new Date(iso).toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    hour: "numeric",
    minute: "2-digit",
    timeZone: "Asia/Kolkata",
  });
}

export function rupees(amount: number): string {
  return `₹${amount.toLocaleString("en-IN", { maximumFractionDigits: amount < 100 ? 2 : 0 })}`;
}

/** A number the platform did not give is a dash, never 0. */
export function count(value: number | null): string {
  return value === null ? "–" : value.toLocaleString("en-IN");
}

export function percent(value: number | null): string {
  return value === null ? "–" : `${(value * 100).toFixed(1)}%`;
}

/** What a date and time field shows and returns is always the clock in India. */
export function toField(iso: string): string {
  const india = new Date(new Date(iso).getTime() + 330 * 60_000);
  return india.toISOString().slice(0, 16);
}

export function fromField(value: string): string {
  return `${value}:00+05:30`;
}

/** The day in India, as "2027-01-05". */
export function indiaDay(when: Date | string): string {
  return toField(typeof when === "string" ? when : when.toISOString()).slice(0, 10);
}

export const mediaUrl = (id: string) => `/api/v1/media/${id}`;
