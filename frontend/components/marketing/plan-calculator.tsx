"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { BadgeCheck, CalendarDays, Info, Sparkles, TrendingUp } from "lucide-react";
import { api } from "@/lib/api";
import { computePlan } from "@/lib/calculator";
import { formatINR, formatINRPrecise } from "@/lib/format";
import type { Calculation } from "@/lib/types";
import { InlineAlert } from "@/components/ui/kit";

const PRESETS = [10000, 50000, 100000, 500000, 1000000, 5000000, 10000000];

function parseAmount(raw: string): number {
  const cleaned = raw.replace(/[^0-9.]/g, "");
  const value = Number.parseFloat(cleaned);
  return Number.isFinite(value) ? value : 0;
}

export function PlanCalculator({
  compact = false,
  initialAmount,
}: {
  compact?: boolean;
  initialAmount?: number;
}) {
  const [amount, setAmount] = useState(String(initialAmount && initialAmount > 0 ? initialAmount : 100000));
  const [startDate, setStartDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [data, setData] = useState<Calculation | null>(null);
  const [loading, setLoading] = useState(false);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    if (initialAmount && initialAmount > 0) setAmount(String(initialAmount));
  }, [initialAmount]);

  const numeric = useMemo(() => parseAmount(amount), [amount]);
  const local = useMemo(() => computePlan(numeric || 0, 24, 1, startDate), [numeric, startDate]);

  const fetchPlan = useCallback(async (value: number, start: string) => {
    if (!value || value < 1) {
      setData(null);
      return;
    }
    setLoading(true);
    setOffline(false);
    try {
      const result = await api<Calculation>("/public/calculator/", {
        method: "POST",
        auth: false,
        body: { purchase_amount: String(value), start_date: start || undefined },
      });
      setData(result);
    } catch {
      setData(null);
      setOffline(true);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => void fetchPlan(numeric, startDate), 450);
    return () => clearTimeout(timer);
  }, [numeric, startDate, fetchPlan]);

  const monthly = data?.monthly_amount ?? String(local.monthly.toFixed(2));
  const finalAmount = data?.final_instalment_amount ?? String(local.final.toFixed(2));
  const count = data?.instalment_count ?? local.count;
  const total = data?.total_cashback ?? String(local.total.toFixed(2));
  const firstDate = data?.first_payment_date ?? local.schedule[0]?.due_date;
  const finalDate = data?.final_payment_date ?? local.schedule[local.schedule.length - 1]?.due_date;
  const monthlyValue = Number(monthly);
  const monthlyPercent = numeric > 0 && Number.isFinite(monthlyValue) ? (monthlyValue / numeric) * 100 : 0;
  const totalPercent = numeric > 0 && Number.isFinite(Number(total)) ? (Number(total) / numeric) * 100 : 0;
  const monthlyPerLakh = numeric > 0 && Number.isFinite(monthlyValue) ? (monthlyValue / numeric) * 100000 : 0;

  return (
    <div className="grid min-w-0 gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.05fr)] xl:gap-8">
      <div className="card min-w-0 overflow-hidden border-forest-100">
        <div className="relative overflow-hidden bg-[linear-gradient(125deg,#122722_0%,#23473a_52%,#3f8a6d_100%)] px-6 py-7 text-white sm:px-8 sm:py-8">
          <div className="pointer-events-none absolute -right-10 -top-16 h-52 w-52 rounded-full bg-champagne/15 blur-3xl" />
          <div className="pointer-events-none absolute -bottom-20 left-1/3 h-40 w-40 rounded-full bg-emerald-300/15 blur-3xl" />
          <div className="relative flex items-start justify-between gap-4">
            <div className="min-w-0">
              <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-champagneSoft">Cashback calculator</p>
              <h3 className="mt-3 font-display text-2xl font-semibold sm:text-3xl">See your monthly cashback</h3>
              <p className="mt-3 max-w-xl text-sm leading-relaxed text-white/75">
                One eligible purchase amount. A proposed schedule for review.
              </p>
            </div>
            <span className="inline-flex shrink-0 items-center gap-1.5 rounded-full border border-white/25 bg-white/10 px-3 py-1.5 text-[11px] font-bold text-white backdrop-blur">
              <Sparkles size={12} className="text-champagneSoft" /> Illustrative
            </span>
          </div>
        </div>

        <div className="p-6 sm:p-8">
          <label htmlFor="purchase-amount" className="block text-sm font-semibold text-ink">
            Eligible property purchase amount
          </label>
          <div className="mt-2 flex items-center rounded-2xl border border-forest-100 bg-gradient-to-r from-white to-mintSoft/60 px-4 shadow-inset ring-1 ring-transparent transition focus-within:border-emeraldBrand/50 focus-within:ring-4 focus-within:ring-emeraldBrand/10">
            <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-emeraldBrand to-forest-700 text-base font-bold text-white shadow-sm">₹</span>
            <input
              id="purchase-amount"
              inputMode="numeric"
              value={amount}
              onChange={(event) => setAmount(event.target.value)}
              className="h-14 min-w-0 w-full bg-transparent px-3 text-xl font-semibold text-ink outline-none"
              aria-describedby="amount-hint"
              placeholder="1000000"
            />
          </div>
          <p id="amount-hint" className="mt-2 text-xs leading-relaxed text-slateInk">
            Illustrative only—not a quotation, unconditional commitment or payment request.
          </p>

          <div className="mt-6">
            <p className="mb-3 text-[11px] font-bold uppercase tracking-[0.14em] text-slateInk">Suggested denominations</p>
            <div className="flex flex-wrap gap-2">
              {PRESETS.map((preset) => (
                <button
                  key={preset}
                  type="button"
                  onClick={() => setAmount(String(preset))}
                  className={`rounded-full border px-3.5 py-2 text-xs font-semibold transition-all duration-200 ${
                    numeric === preset
                      ? "border-emeraldBrand bg-gradient-to-r from-emeraldBrand to-forest-700 text-white shadow-[0_6px_14px_rgba(43,88,69,.2)]"
                      : "border-forest-100 bg-white text-slateInk hover:-translate-y-0.5 hover:border-emeraldBrand hover:text-emeraldBrand"
                  }`}
                >
                  {formatINR(preset)}
                </button>
              ))}
            </div>
          </div>

          <label htmlFor="start-date" className="mt-7 block text-sm font-semibold text-ink">
            Expected start date <span className="font-normal text-slateInk">(to view instalment dates)</span>
          </label>
          <div className="relative mt-2 max-w-sm">
            <CalendarDays size={18} className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-emeraldBrand" />
            <input
              id="start-date"
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="field pl-11"
            />
          </div>

          <div className="relative mt-7 overflow-hidden rounded-2xl border border-emerald-100 bg-gradient-to-r from-emerald-50 via-mintSoft to-champagneSoft/70 p-5 shadow-sm">
            <span className="pointer-events-none absolute -right-8 -top-12 h-32 w-32 rounded-full bg-champagne/20 blur-2xl" />
            <div className="relative flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.14em] text-emerald-800">
                  <TrendingUp size={14} /> Proposed monthly instalment
                </p>
                <p className="mt-2 font-display text-4xl font-semibold text-forest-800 sm:text-5xl">{monthlyPercent.toFixed(2)}%</p>
                <p className="mt-1 text-xs text-slateInk">of your purchase amount per proposed instalment</p>
              </div>
              <div className="rounded-xl border border-white/80 bg-white/70 px-4 py-3 sm:text-right">
                <p className="text-[11px] font-bold uppercase tracking-[0.12em] text-slateInk">For every ₹1,00,000</p>
                <p className="mt-1 font-display text-xl font-semibold text-forest-800">{formatINRPrecise(monthlyPerLakh)} / month</p>
                <p className="mt-1 text-xs text-slateInk">24 proposed instalments</p>
              </div>
            </div>
          </div>

          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <div className="relative overflow-hidden rounded-2xl border border-emerald-100 bg-gradient-to-br from-emerald-50 via-mintSoft to-white p-5 shadow-[inset_0_1px_0_rgba(255,255,255,.9)]">
              <span className="pointer-events-none absolute -right-8 -top-10 h-28 w-28 rounded-full bg-emeraldBrand/10 blur-2xl" />
              <p className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.14em] text-emerald-800">
                <TrendingUp size={14} /> Proposed monthly cashback
              </p>
              <p className="mt-3 font-display text-3xl font-semibold text-forest-800">{formatINRPrecise(monthly)}</p>
              <p className="mt-2 text-xs text-slateInk">Proposed after the cooling period</p>
            </div>
            <div className="relative overflow-hidden rounded-2xl border border-champagne/30 bg-gradient-to-br from-champagneSoft via-[#fdf9ef] to-white p-5 shadow-[inset_0_1px_0_rgba(255,255,255,.9)]">
              <span className="pointer-events-none absolute -right-8 -top-10 h-28 w-28 rounded-full bg-champagneDeep/10 blur-2xl" />
              <p className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.14em] text-champagneDeep">
                <BadgeCheck size={14} /> Final cashback
              </p>
              <p className="mt-3 font-display text-3xl font-semibold text-champagneDeep">{formatINRPrecise(finalAmount)}</p>
              <p className="mt-2 text-xs text-slateInk">Adjusted for final rounding</p>
            </div>
          </div>

          <div className="mt-6 rounded-2xl border border-forest-100 bg-gradient-to-r from-forest-50 via-mintSoft/60 to-champagneSoft/50 px-4 py-3 text-sm text-slateInk">
            <span className="font-semibold text-ink">{count} proposed monthly instalments</span> after a 1-month cooling period (25 months total).
            <div className="mt-1 text-xs">First instalment: <span className="font-medium text-ink">{firstDate ?? "—"}</span> · Last instalment: <span className="font-medium text-ink">{finalDate ?? "—"}</span></div>
          </div>

          {loading ? <p className="mt-4 text-xs font-medium text-emeraldBrand">Calculating…</p> : null}
          {offline ? (
            <p className="mt-4 flex items-start gap-2 text-xs text-slateInk">
              <Info size={14} className="mt-0.5 shrink-0 text-champagneDeep" />
              Showing a local illustrative estimate. Final terms are confirmed only after review and approvals.
            </p>
          ) : null}
        </div>
      </div>

      <div className="flex min-w-0 flex-col gap-5">
        <div className="relative overflow-hidden rounded-3xl bg-[linear-gradient(145deg,#122722_0%,#23473a_55%,#2f6f57_100%)] p-6 text-white shadow-[0_20px_44px_rgba(18,39,34,.18)] sm:p-8">
          <div className="pointer-events-none absolute -right-12 -top-16 h-56 w-56 rounded-full bg-champagne/20 blur-3xl" />
          <div className="pointer-events-none absolute -bottom-24 -left-10 h-52 w-52 rounded-full bg-emerald-300/10 blur-3xl" />
          <div className="relative">
            <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-champagneSoft">Plan summary</p>
            <div className="mt-5 rounded-2xl border border-white/15 bg-white/10 p-5 backdrop-blur-sm">
              <p className="text-xs uppercase tracking-[0.12em] text-white/70">Total proposed cashback</p>
              <p className="mt-2 break-words font-display text-3xl font-semibold text-white sm:text-4xl">{formatINRPrecise(total)}</p>
              <p className="mt-2 text-sm text-white/70">
                {totalPercent.toFixed(2)}% of the illustrative purchase amount of{" "}
                <span className="font-semibold text-white">{formatINR(numeric || 0)}</span>
              </p>
              <div className="mt-4 flex items-center gap-3">
                <div className="h-2 flex-1 overflow-hidden rounded-full bg-white/15">
                  <div className="h-full w-full rounded-full bg-gradient-to-r from-champagne via-emerald-300 to-white" />
                </div>
                <span className="text-xs font-bold text-champagneSoft">{totalPercent.toFixed(2)}% proposed</span>
              </div>
            </div>
            <div className="mt-5 grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
              {[
                ["Cooling period", "1 month"],
                ["Proposed payments", `${count} months`],
              ].map(([label, value]) => (
                <div key={label} className="rounded-xl border border-white/10 bg-white/10 px-4 py-3 backdrop-blur-sm">
                  <p className="text-xs text-white/65">{label}</p>
                  <p className="mt-1 break-words text-base font-semibold text-white">{value}</p>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="card overflow-hidden p-6">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-sm font-semibold text-ink">25-month timeline</p>
              <p className="mt-1 text-xs text-slateInk">Cooling period followed by 24 monthly instalments.</p>
            </div>
            <span className="shrink-0 rounded-full bg-gradient-to-r from-emeraldBrand to-forest-700 px-3 py-1 text-[11px] font-bold text-white">25 months</span>
          </div>
          <div className="mt-5">
            <div className="flex h-4 overflow-hidden rounded-full bg-forest-50 ring-1 ring-forest-100" aria-hidden>
              <div className="h-full w-[4%] min-w-[14px] bg-gradient-to-r from-champagneDeep to-champagne" title="Cooling period" />
              <div className="h-full flex-1 animate-shimmer bg-[length:200%_100%] bg-gradient-to-r from-forest-600 via-emeraldRich to-forest-700" title="24 monthly instalments" />
            </div>
            <div className="mt-3 flex flex-col gap-2 text-[11px] text-slateInk sm:flex-row sm:justify-between sm:gap-4">
              <span><span className="font-semibold text-champagneDeep">Month 1</span> Cooling period</span>
              <span><span className="font-semibold text-forest-700">Months 2–25</span> 24 instalments</span>
            </div>
          </div>
        </div>

        <InlineAlert tone="info">
          {data?.disclaimer ??
            "Illustrative calculation only — not a guaranteed payment commitment or investment offer. Actual terms are subject to approved agreements, eligibility, and applicable legal and regulatory requirements."}
        </InlineAlert>
      </div>
    </div>
  );
}
