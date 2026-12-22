export function formatINR(value: string | number | null | undefined): string {
  const numeric = typeof value === "number" ? value : Number.parseFloat(value ?? "0");
  if (!Number.isFinite(numeric)) return "₹0";
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(numeric);
}

export function formatINRPrecise(value: string | number | null | undefined): string {
  const numeric = typeof value === "number" ? value : Number.parseFloat(value ?? "0");
  if (!Number.isFinite(numeric)) return "₹0.00";
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(numeric);
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return new Intl.DateTimeFormat("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(date);
}

export function titleCase(value: string | null | undefined): string {
  if (!value) return "—";
  return value
    .toLowerCase()
    .split(/[_\s]+/)
    .filter(Boolean)
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
    .join(" ");
}

export type Tone = "success" | "progress" | "warning" | "danger" | "neutral" | "info";

export function statusTone(status: string | null | undefined): Tone {
  switch ((status || "").toUpperCase()) {
    case "ACTIVE":
    case "APPROVED":
    case "VERIFIED":
    case "PAID":
    case "SUCCESS":
    case "PUBLISHED":
    case "COMPLETED":
      return "success";
    case "SUBMITTED":
    case "UNDER_REVIEW":
    case "PENDING":
    case "GENERATED":
    case "DUE":
    case "SCHEDULED":
      return "progress";
    case "REVERSED":
    case "REJECTED":
    case "FAILED":
    case "CANCELLED":
    case "DISBURSEMENT_FAILED":
      return "danger";
    case "DRAFT":
    case "NOT_VERIFIED":
      return "neutral";
    default:
      return "info";
  }
}

export function initials(name: string | null | undefined): string {
  if (!name) return "SP";
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join("");
}
