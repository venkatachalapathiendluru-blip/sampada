import Link from "next/link";
import type { Tone } from "@/lib/format";

const toneStyles: Record<Tone, string> = {
  success: "bg-emerald-50 text-emerald-800 ring-emerald-200",
  progress: "bg-amber-50 text-amber-800 ring-amber-200",
  warning: "bg-orange-50 text-orange-800 ring-orange-200",
  danger: "bg-rose-50 text-rose-800 ring-rose-200",
  neutral: "bg-slate-100 text-slate-700 ring-slate-200",
  info: "bg-sky-50 text-sky-800 ring-sky-200",
};

export function Badge({
  children,
  tone = "neutral",
  className = "",
}: {
  children: React.ReactNode;
  tone?: Tone;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-semibold tracking-wide ring-1 ring-inset ${toneStyles[tone]} ${className}`}
    >
      {children}
    </span>
  );
}

export function StatusBadge({ status }: { status: string | null | undefined }) {
  const tone = status ? toneFromStatus(status) : "neutral";
  return <Badge tone={tone}>{(status || "unknown").replaceAll("_", " ")}</Badge>;
}

export function RoleBadge({ role, className = "" }: { role?: string | null; className?: string }) {
  const tone = role === "OWNER" ? "role-owner" : role === "ADMIN" ? "role-admin" : role === "AGENT" ? "role-agent" : role === "ACCOUNTS" ? "role-accounts" : role === "DOCUMENTS" ? "role-documents" : role === "SALES" ? "role-sales" : "role-customer";
  return <span className={`role-badge ${tone} ${className}`}>{role || "—"}</span>;
}

export function FundChip({ label, value, accent = false, className = "" }: { label: string; value: string; accent?: boolean; className?: string }) {
  return (
    <div className={`fund-chip ${accent ? "accent" : ""} ${className}`}>
      <span className="fund-label">{label}</span>
      <span className="fund-value">{value}</span>
    </div>
  );
}

function toneFromStatus(status: string): Tone {
  switch (status.toUpperCase()) {
    case "ACTIVE":
    case "APPROVED":
    case "VERIFIED":
    case "PAID":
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
      return "danger";
    case "DRAFT":
    case "NOT_VERIFIED":
      return "neutral";
    default:
      return "info";
  }
}

type ButtonProps = {
  children: React.ReactNode;
  href?: string;
  variant?: "primary" | "gold" | "secondary" | "ghost";
  className?: string;
  disabled?: boolean;
  type?: "button" | "submit";
  onClick?: () => void;
};

export function Button({
  children,
  href,
  variant = "primary",
  className = "",
  disabled,
  type = "button",
  onClick,
}: ButtonProps) {
  const variantClass =
    variant === "gold" ? "btn-gold" : variant === "secondary" ? "btn-secondary" : variant === "ghost" ? `btn-ghost ${className}` : "btn-primary";
  if (href) {
    return (
      <Link href={href} className={`${variantClass} ${className}`}>
        {children}
      </Link>
    );
  }
  return (
    <button type={type} onClick={onClick} disabled={disabled} className={`${variantClass} ${className} disabled:cursor-not-allowed disabled:opacity-60`}>
      {children}
    </button>
  );
}

export function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <div className={`card p-6 ${className}`}>{children}</div>;
}

export function SectionLabel({ children }: { children: React.ReactNode }) {
  return <p className="eyebrow">{children}</p>;
}

export function StatCard({
  label,
  value,
  hint,
  accent = false,
  className = "",
}: {
  label: string;
  value: string;
  hint?: string;
  accent?: boolean;
  className?: string;
}) {
  return (
    <div
      className={`group relative overflow-hidden rounded-2xl border p-5 transition-all duration-300 hover:-translate-y-1 ${className} ${
        accent
          ? "border-forest-800 bg-gradient-to-br from-forest-800 via-forest-700 to-emeraldBrand text-white shadow-[0_14px_30px_rgba(35,71,58,.24)]"
          : "border-forest-100 bg-white text-ink shadow-soft hover:border-emerald-200 hover:shadow-card"
      }`}
    >
      <div className={`pointer-events-none absolute -right-8 -top-8 h-24 w-24 rounded-full blur-2xl transition-opacity ${accent ? "bg-champagne/20 opacity-100" : "bg-emerald-100 opacity-0 group-hover:opacity-100"}`} />
      <p className={`text-xs font-bold uppercase tracking-[0.08em] ${accent ? "text-emerald-50/80" : "text-slateInk"}`}>{label}</p>
      <p className="mt-2 font-display text-3xl font-semibold leading-tight">{value}</p>
      {hint ? <p className={`mt-2 text-xs leading-relaxed ${accent ? "text-emerald-50/80" : "text-slateInk"}`}>{hint}</p> : null}
    </div>
  );
}

export function ProgressBar({ value, label }: { value: number; label?: string }) {
  const clamped = Math.max(0, Math.min(100, value));
  return (
    <div>
      {label ? (
        <div className="mb-1 flex items-center justify-between text-xs font-medium text-slateInk">
          <span>{label}</span>
          <span>{clamped.toFixed(0)}%</span>
        </div>
      ) : null}
      <div className="h-2.5 w-full overflow-hidden rounded-full bg-forest-100/80 ring-1 ring-inset ring-forest-100">
        <div className="h-full rounded-full bg-gradient-to-r from-emeraldBrand via-emeraldRich to-champagne transition-all duration-500" style={{ width: `${clamped}%` }} />
      </div>
    </div>
  );
}

export function EmptyState({ title, description, action }: { title: string; description?: string; action?: React.ReactNode }) {
  return (
    <div className="rounded-2xl border border-dashed border-forest-200 bg-gradient-to-b from-white to-mintSoft/50 px-6 py-12 text-center">
      <div className="mx-auto mb-3 h-10 w-10 rounded-full bg-mint ring-1 ring-emerald-100" />
      <h3 className="font-display text-xl font-semibold text-ink">{title}</h3>
      {description ? <p className="mx-auto mt-2 max-w-md text-sm leading-relaxed text-slateInk">{description}</p> : null}
      {action ? <div className="mt-5 flex justify-center">{action}</div> : null}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="rounded-2xl border border-rose-200 bg-gradient-to-b from-rose-50 to-white px-6 py-8 text-center shadow-sm">
      <p className="font-semibold text-rose-800">Could not load this</p>
      <p className="mt-1 text-sm text-rose-700">{message}</p>
      {onRetry ? (
        <button onClick={onRetry} className="btn-secondary mt-4">
          Try again
        </button>
      ) : null}
    </div>
  );
}

export function LoadingBlock({ rows = 3 }: { rows?: number }) {
  return (
    <div className="space-y-3" aria-busy="true">
      {Array.from({ length: rows }).map((_, index) => (
        <div key={index} className="h-14 animate-pulse rounded-xl bg-gradient-to-r from-forest-50 via-mint to-forest-50" style={{ animationDelay: `${index * 80}ms` }} />
      ))}
    </div>
  );
}

export function DataTable({ head, children, empty }: { head: string[]; children: React.ReactNode; empty?: boolean }) {
  return (
    <div className="overflow-hidden rounded-2xl border border-forest-100 bg-white shadow-[0_10px_30px_-18px_rgba(31,61,48,0.35)]">
      <div className="overflow-x-auto">
        <table className="min-w-full text-left text-sm">
          <thead className="bg-gradient-to-r from-forest-900 via-forest-800 to-emeraldBrand text-[11px] font-semibold uppercase tracking-[0.08em] text-white/90">
            <tr>
              {head.map((cell) => (
                <th key={cell} className="whitespace-nowrap px-5 py-4 font-semibold">
                  {cell}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-forest-100/80 [&>tr]:transition-colors [&>tr:hover]:bg-mintSoft/70 [&>tr:nth-child(even)]:bg-[#fbfcfa]">
            {empty ? (
              <tr>
                <td colSpan={head.length} className="px-5 py-10 text-center text-slateInk">
                  No records yet.
                </td>
              </tr>
            ) : (
              children
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function InlineAlert({ tone = "info", children }: { tone?: Tone; children: React.ReactNode }) {
  return (
    <div className={`rounded-2xl px-4 py-3 text-sm ring-1 ring-inset ${toneStyles[tone]}`}>{children}</div>
  );
}
