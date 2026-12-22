function labelize(key: string): string {
  return key
    .replace(/([a-z0-9])([A-Z])/g, "$1 $2")
    .replace(/[_-]+/g, " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());
}

function formatValue(value: unknown): string {
  if (value === null || value === undefined) {
    return "";
  }
  if (typeof value === "string") {
    return value;
  }
  if (typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  if (Array.isArray(value)) {
    return value.map(formatValue).filter(Boolean).join(", ");
  }
  if (typeof value === "object") {
    return Object.entries(value as Record<string, unknown>)
      .map(([key, nested]) => `${labelize(key)}: ${formatValue(nested)}`)
      .filter((entry) => !entry.endsWith(": "))
      .join("; ");
  }
  return String(value);
}

export function formatStatementSummary(summary: unknown): string {
  if (summary === null || summary === undefined) {
    return "—";
  }
  if (typeof summary === "string") {
    return summary.trim() ? summary : "—";
  }
  if (Array.isArray(summary)) {
    return summary.map(formatValue).filter(Boolean).join(", ") || "—";
  }
  if (typeof summary === "object") {
    const entries = Object.entries(summary as Record<string, unknown>)
      .map(([key, value]) => [labelize(key), formatValue(value)] as const)
      .filter(([, value]) => Boolean(value));
    if (!entries.length) {
      return "—";
    }
    return entries.map(([label, value]) => `${label}: ${value}`).join(" · ");
  }
  return String(summary);
}
