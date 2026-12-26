/** "2027-01-05" as "Tue, 5 Jan". The date has no time zone, so it is read and shown as UTC. */
export function day(iso: string): string {
  return new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-IN", {
    weekday: "short",
    day: "numeric",
    month: "short",
    timeZone: "UTC",
  });
}

export function rupees(amount: number): string {
  return `₹${amount.toLocaleString("en-IN", { maximumFractionDigits: amount < 100 ? 2 : 0 })}`;
}
