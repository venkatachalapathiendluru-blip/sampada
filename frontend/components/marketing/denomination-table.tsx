"use client";

import { ArrowRight, Sparkles } from "lucide-react";
import { useMemo, useState } from "react";
import { computePlan, REFERENCE_AMOUNT } from "@/lib/calculator";
import { formatINR, formatINRPrecise } from "@/lib/format";

const DENOMINATIONS = [
  10000, 50000, 100000, 200000, 500000, 1000000, 1500000, 2000000, 5000000, 7500000, 10000000,
];

const HIGHLIGHT = new Set([100000, 1000000]);

type Filter = "all" | "below1l" | "1lto10l" | "above10l";

const FILTERS: { value: Filter; label: string; accent: string; dot: string }[] = [
  { value: "all", label: "All amounts", accent: "from-forest-800 to-emeraldBrand", dot: "bg-emerald-200" },
  { value: "below1l", label: "Below ₹1 lakh", accent: "from-sky-700 to-cyan-600", dot: "bg-sky-200" },
  { value: "1lto10l", label: "₹1 lakh–₹10 lakh", accent: "from-emeraldBrand to-emeraldRich", dot: "bg-emerald-200" },
  { value: "above10l", label: "Above ₹10 lakh", accent: "from-amber-700 to-champagneDeep", dot: "bg-amber-200" },
];

function matchesFilter(amount: number, filter: Filter) {
  if (filter === "below1l") return amount < 100000;
  if (filter === "1lto10l") return amount >= 100000 && amount <= 1000000;
  if (filter === "above10l") return amount > 1000000;
  return true;
}

function amountTone(amount: number) {
  if (amount <= 50000) return { chip: "bg-sky-50 text-sky-800 ring-sky-200", stripe: "border-l-sky-400" };
  if (amount <= 500000) return { chip: "bg-emerald-50 text-emerald-800 ring-emerald-200", stripe: "border-l-emerald-400" };
  if (amount <= 2000000) return { chip: "bg-amber-50 text-amber-800 ring-amber-200", stripe: "border-l-amber-400" };
  return { chip: "bg-rose-50 text-rose-800 ring-rose-200", stripe: "border-l-rose-400" };
}

export function DenominationTable({ onOpenCalculator }: { onOpenCalculator?: (amount?: number) => void }) {
  const [filter, setFilter] = useState<Filter>("all");
  const [selected, setSelected] = useState<number>(REFERENCE_AMOUNT);

  const rows = useMemo(
    () =>
      DENOMINATIONS.filter((amount) => matchesFilter(amount, filter)).map((amount) => ({
        amount,
        ...computePlan(amount),
      })),
    [filter],
  );

  const selectedRow = useMemo(() => {
    const amount = rows.some((r) => r.amount === selected) ? selected : rows[0]?.amount ?? 100000;
    return { amount, ...computePlan(amount) };
  }, [rows, selected]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="no-scrollbar -mx-1 flex gap-2 overflow-x-auto px-1 pb-1">
          {FILTERS.map((option) => {
            const active = filter === option.value;
            const count = DENOMINATIONS.filter((amount) => matchesFilter(amount, option.value)).length;
            return (
              <button
                key={option.value}
                type="button"
                onClick={() => setFilter(option.value)}
                className={`inline-flex shrink-0 items-center gap-2 rounded-full border px-4 py-2 text-sm font-semibold transition-all duration-200 ${
                  active
                    ? `border-transparent bg-gradient-to-r ${option.accent} text-white shadow-[0_8px_18px_rgba(28,58,48,.18)]`
                    : "border-forest-100 bg-white/90 text-slateInk hover:-translate-y-0.5 hover:border-forest-300 hover:bg-mintSoft/60 hover:shadow-sm"
                }`}
              >
                <span className={`h-2 w-2 rounded-full ${active ? "bg-white/80" : option.dot}`} />
                {option.label}
                <span className={`rounded-full px-1.5 py-0.5 text-[10px] ${active ? "bg-white/20 text-white" : "bg-forest-50 text-forest-700"}`}>{count}</span>
              </button>
            );
          })}
        </div>
        <button type="button" onClick={() => onOpenCalculator?.()} className="btn-primary self-start whitespace-nowrap">
          Calculate a custom amount <ArrowRight size={15} />
        </button>
      </div>

      <div className="relative overflow-hidden rounded-3xl bg-[linear-gradient(135deg,#122722_0%,#23473a_55%,#2f6f57_100%)] p-6 text-white shadow-[0_20px_44px_rgba(18,39,34,.2)] sm:p-8">
        <div className="pointer-events-none absolute -right-10 -top-16 h-56 w-56 rounded-full bg-champagne/20 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 -left-12 h-56 w-56 rounded-full bg-emerald-300/10 blur-3xl" />
        <div className="relative flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <p className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.16em] text-champagneSoft">
              <Sparkles size={13} /> Selected amount
            </p>
            <p className="mt-2 font-display text-4xl font-semibold sm:text-5xl">{formatINR(selectedRow.amount)}</p>
            <p className="mt-2 text-sm text-white/70">Proposed ~4.17% cashback every month · 24 payments</p>
          </div>
          <div className="grid flex-1 gap-3 sm:grid-cols-2 lg:max-w-2xl">
            <div className="rounded-2xl border border-white/15 bg-white/10 p-4 backdrop-blur-sm">
              <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-white/70">Monthly cashback</p>
              <p className="mt-2 break-words font-display text-2xl font-semibold text-white sm:text-3xl">{formatINRPrecise(selectedRow.monthly)}</p>
              <p className="mt-1 text-xs text-white/60">After 1 cooling month</p>
            </div>
            <div className="rounded-2xl border border-champagne/25 bg-champagne/10 p-4 backdrop-blur-sm">
              <p className="text-[11px] font-bold uppercase tracking-[0.14em] text-champagneSoft">Final cashback</p>
              <p className="mt-2 break-words font-display text-2xl font-semibold text-white sm:text-3xl">{formatINRPrecise(selectedRow.final)}</p>
              <p className="mt-1 text-xs text-white/60">Adjusted to settle the exact total</p>
            </div>
          </div>
        </div>
        <div className="relative mt-6 flex items-center gap-3">
          <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-white/15">
            <div className="gold-sheen h-full w-full rounded-full" />
          </div>
          <span className="text-[11px] font-bold uppercase tracking-[0.12em] text-champagneSoft">1 + 24 = 25 months</span>
        </div>
      </div>

      <div className="overflow-hidden rounded-2xl border border-forest-100 bg-white shadow-[0_18px_44px_-26px_rgba(31,61,48,.45)]">
        <div className="desktop-only overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="sticky top-0 z-10 bg-gradient-to-r from-forest-900 via-forest-800 to-emeraldBrand text-[11px] font-semibold uppercase tracking-[0.08em] text-white/90">
              <tr>
                {["Purchase amount", "Monthly cashback", "Final cashback", "Total", ""].map((head) => (
                  <th key={head} className={`whitespace-nowrap px-5 py-4 font-semibold ${head === "Monthly cashback" || head === "Final cashback" || head === "Total" ? "text-right" : ""}`}>
                    {head}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-forest-100/80">
              {rows.map((row, index) => {
                const tone = amountTone(row.amount);
                const isSelected = selectedRow.amount === row.amount;
                const isPopular = HIGHLIGHT.has(row.amount);
                return (
                  <tr
                    key={row.amount}
                    onClick={() => setSelected(row.amount)}
                    className={`group relative cursor-pointer border-l-4 transition-all duration-200 ${
                      isSelected
                        ? `bg-gradient-to-r from-mintSoft/90 via-white to-champagneSoft/40 ${tone.stripe} shadow-[inset_0_0_0_1px_rgba(45,106,79,.12)]`
                        : index % 2 === 0
                          ? "border-l-transparent bg-white hover:bg-gradient-to-r hover:from-mintSoft/60 hover:to-champagneSoft/30"
                          : "border-l-transparent bg-[#fbfcfa] hover:bg-gradient-to-r hover:from-mintSoft/60 hover:to-champagneSoft/30"
                    }`}
                  >
                    <td className="whitespace-nowrap px-5 py-4">
                      <div className="flex items-center gap-3">
                        <span className={`inline-flex min-w-[7.5rem] items-center justify-center rounded-full px-3 py-1.5 text-xs font-bold ring-1 ${tone.chip}`}>
                          {formatINR(row.amount)}
                        </span>
                        {isPopular ? (
                          <span className="rounded-full bg-gradient-to-r from-champagneDeep to-champagne px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide text-white shadow-sm">Popular</span>
                        ) : null}
                        <span className="hidden text-[11px] text-slateInk xl:inline">1 cooling month · 24 payments</span>
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-5 py-4 text-right font-semibold text-emerald-800">{formatINRPrecise(row.monthly)}</td>
                    <td className="whitespace-nowrap px-5 py-4 text-right font-medium text-amber-800">{formatINRPrecise(row.final)}</td>
                    <td className="whitespace-nowrap px-5 py-4 text-right">
                      <span className="font-semibold text-ink">{formatINRPrecise(row.total)}</span>
                    </td>
                    <td className="whitespace-nowrap px-5 py-4 text-right">
                      <button
                        type="button"
                        onClick={(e) => { e.stopPropagation(); onOpenCalculator?.(row.amount); }}
                        className="inline-flex items-center gap-1 rounded-full border border-forest-200 bg-white px-3 py-1.5 text-xs font-semibold text-forest-800 transition-all duration-200 group-hover:border-emeraldBrand group-hover:bg-emeraldBrand group-hover:text-white"
                      >
                        View details <ArrowRight size={12} />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      <div className="mobile-only grid gap-3">
        {rows.map((row) => {
          const tone = amountTone(row.amount);
          const isSelected = selectedRow.amount === row.amount;
          const isPopular = HIGHLIGHT.has(row.amount);
          return (
            <div
              key={row.amount}
              role="button"
              tabIndex={0}
              onClick={() => setSelected(row.amount)}
              onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); setSelected(row.amount); } }}
              className={`relative overflow-hidden rounded-2xl border p-4 text-left transition-all duration-200 ${
                isSelected ? "border-emeraldBrand bg-gradient-to-br from-mintSoft/80 to-champagneSoft/40 shadow-md" : "border-forest-100 bg-white hover:border-forest-200"
              }`}
            >
              {isPopular ? <span className="absolute right-0 top-0 rounded-bl-xl bg-gradient-to-r from-champagneDeep to-champagne px-2.5 py-1 text-[10px] font-bold uppercase tracking-wide text-white">Popular</span> : null}
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-xs text-slateInk">Purchase amount</p>
                  <p className={`mt-2 inline-flex rounded-full px-3 py-1 text-sm font-bold ring-1 ${tone.chip}`}>{formatINR(row.amount)}</p>
                </div>
                <button type="button" onClick={(e) => { e.stopPropagation(); onOpenCalculator?.(row.amount); }} className="mt-6 inline-flex items-center gap-1 text-sm font-semibold text-emeraldBrand underline underline-offset-4">
                  View <ArrowRight size={13} />
                </button>
              </div>
              <dl className="mt-4 grid grid-cols-2 gap-3 text-sm">
                <div className="rounded-lg bg-emerald-50/70 p-3"><dt className="text-xs text-emerald-800">Monthly cashback</dt><dd className="mt-1 break-words font-semibold text-ink">{formatINRPrecise(row.monthly)}</dd></div>
                <div className="rounded-lg bg-amber-50/70 p-3"><dt className="text-xs text-amber-800">Final cashback</dt><dd className="mt-1 break-words font-semibold text-ink">{formatINRPrecise(row.final)}</dd></div>
                <div className="rounded-lg bg-slate-50 p-3"><dt className="text-xs text-slateInk">Cooling period</dt><dd className="mt-1 font-medium text-ink">1 month</dd></div>
                <div className="rounded-lg bg-sky-50/70 p-3"><dt className="text-xs text-sky-800">Payment period</dt><dd className="mt-1 font-medium text-ink">24 months</dd></div>
              </dl>
            </div>
          );
        })}
      </div>

      <p className="max-w-3xl text-xs leading-relaxed text-slateInk">
        Illustrative calculation only. Actual terms depend on approved agreements and applicable legal and regulatory requirements. Click a row to preview its values.
      </p>
    </div>
  );
}
