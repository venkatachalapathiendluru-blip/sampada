"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { InlineAlert } from "@/components/ui/kit";
import type { CashbackPlanOption, Project } from "@/lib/types";

export function ApplicationForm({ onCreated }: { onCreated: () => void }) {
  const { data: projects } = useApi<Project[]>("/public/projects/");
  const { data: planData } = useApi<{ plans: CashbackPlanOption[] }>("/public/plans/");
  const plans = planData?.plans ?? [];
  const [project, setProject] = useState("");
  const [plan, setPlan] = useState("");
  const [amount, setAmount] = useState("");
  const [notes, setNotes] = useState("");
  const [state, setState] = useState<"idle" | "loading" | "done" | "error">("idle");
  const [message, setMessage] = useState("");

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setState("loading");
    setMessage("");
    try {
      await api("/customer/purchases/", {
        method: "POST",
        body: { project, plan: Number(plan), amount, notes },
      });
      setState("done");
      setMessage("Application submitted. An authorised reviewer will assess it.");
      setProject("");
      setPlan("");
      setAmount("");
      setNotes("");
      onCreated();
    } catch (err) {
      setState("error");
      setMessage(err instanceof Error ? err.message : "Could not submit the application.");
    }
  }

  return (
    <form onSubmit={submit} className="card space-y-4 p-6">
      <div>
        <h2 className="font-display text-xl font-semibold">New purchase application</h2>
        <p className="mt-1 text-sm text-slateInk">
          Submit an application for review. Approval, allocation and cashback scheduling are handled
          by authorised roles.
        </p>
      </div>
      {message ? <InlineAlert tone={state === "error" ? "danger" : "success"}>{message}</InlineAlert> : null}
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block text-sm font-semibold text-slateInk">
          Project
          <select required className="field mt-1" value={project} onChange={(e) => setProject(e.target.value)}>
            <option value="">Select a project</option>
            {(projects ?? []).map((item) => (
              <option key={item.slug} value={item.slug}>{item.name} — {item.location}</option>
            ))}
          </select>
        </label>
        <label className="block text-sm font-semibold text-slateInk">
          Amount (₹)
          <input required inputMode="decimal" className="field mt-1" value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="1000000" />
        </label>
        <label className="block text-sm font-semibold text-slateInk sm:col-span-2">
          Cashback plan
          <select required className="field mt-1" value={plan} onChange={(e) => setPlan(e.target.value)}>
            <option value="">{plans.length ? "Select an active plan" : "No active plan available"}</option>
            {plans.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name} — {item.payout_months} instalments at {item.proposed_total_percentage}%
              </option>
            ))}
          </select>
        </label>
      </div>
      {plans.length === 0 ? (
        <InlineAlert tone="info">
          No cashback plan is active yet. An application can only be submitted once a plan has legal
          and financial approval.
        </InlineAlert>
      ) : null}
      <label className="block text-sm font-semibold text-slateInk">
        Notes (optional)
        <textarea className="field field-textarea mt-1" rows={3} value={notes} onChange={(e) => setNotes(e.target.value)} />
      </label>
      <button type="submit" disabled={state === "loading" || !plan} className="btn-primary disabled:opacity-60">
        {state === "loading" ? "Submitting…" : "Submit application"}
      </button>
    </form>
  );
}
