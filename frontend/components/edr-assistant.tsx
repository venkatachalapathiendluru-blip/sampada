"use client";

import Link from "next/link";
import { Bot, MessageCircle, Send, Sparkles, X } from "lucide-react";
import { useState } from "react";

type Message = { from: "assistant" | "visitor"; text: string };

const quickReplies = [
  ["Browse properties", "Published properties appear here with their location, category and available details. If the list is empty, our next opportunities are still being updated."],
  ["How does the offer work?", "The proposed cashback arrangement is separate from the property purchase and may apply only to selected properties. The figures are illustrative until written terms and approvals are confirmed."],
  ["Talk to the team", "A person from EDR can help with locations, site visits and current availability. Use the contact page or WhatsApp and we’ll take it from there."],
] as const;

function answerFor(input: string) {
  const value = input.toLowerCase();
  if (value.includes("property") || value.includes("plot") || value.includes("project")) return quickReplies[0][1];
  if (value.includes("cashback") || value.includes("offer") || value.includes("payment")) return quickReplies[1][1];
  if (value.includes("contact") || value.includes("team") || value.includes("phone") || value.includes("whatsapp")) return quickReplies[2][1];
  return "I can help you find properties, understand the proposed offer, or reach the EDR team. Choose one of the suggestions below and I’ll point you in the right direction.";
}

export function EdrAssistant() {
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<Message[]>([
    { from: "assistant", text: "Hello. I’m the EDR assistant. What would you like to explore?" },
  ]);

  function send(text = input) {
    const trimmed = text.trim();
    if (!trimmed) return;
    setMessages((current) => [...current, { from: "visitor", text: trimmed }, { from: "assistant", text: answerFor(trimmed) }]);
    setInput("");
  }

  return (
    <div className="edr-assistant-wrap">
      {open ? (
        <section className="edr-assistant-panel" aria-label="EDR assistant" role="dialog">
          <div className="edr-assistant-head">
            <div className="flex items-center gap-3">
              <span className="edr-assistant-mark"><Sparkles size={16} /></span>
              <div><p className="text-sm font-semibold text-white">EDR assistant</p><p className="text-[11px] text-white/60">A quick guide to your next step</p></div>
            </div>
            <button type="button" onClick={() => setOpen(false)} aria-label="Close assistant" className="rounded-full p-1.5 text-white/70 transition hover:bg-white/10 hover:text-white"><X size={17} /></button>
          </div>
          <div className="edr-assistant-messages" aria-live="polite">
            {messages.map((message, index) => <div key={`${message.from}-${index}`} className={`edr-assistant-message ${message.from === "visitor" ? "visitor" : "assistant"}`}>{message.text}</div>)}
          </div>
          <div className="flex flex-wrap gap-2 px-4 pb-3">
            {quickReplies.map(([label]) => <button type="button" key={label} onClick={() => send(label)} className="edr-assistant-chip">{label}</button>)}
          </div>
          <form onSubmit={(event) => { event.preventDefault(); send(); }} className="edr-assistant-input">
            <input value={input} onChange={(event) => setInput(event.target.value)} placeholder="Ask a quick question" aria-label="Ask EDR assistant" />
            <button type="submit" aria-label="Send question"><Send size={16} /></button>
          </form>
          <div className="flex items-center justify-between border-t border-forest-100 px-4 py-3 text-[11px] text-slateInk"><span>Need a person?</span><Link href="/contact" onClick={() => setOpen(false)} className="font-semibold text-emeraldBrand hover:text-forest-800">Contact EDR</Link></div>
        </section>
      ) : null}
      <button type="button" onClick={() => setOpen((value) => !value)} aria-expanded={open} aria-label={open ? "Close EDR assistant" : "Open EDR assistant"} className={`edr-assistant-button ${open ? "is-open" : ""}`}>
        {open ? <X size={20} /> : <><Bot size={20} /><MessageCircle size={11} className="absolute -right-0.5 -top-0.5" /></>}
      </button>
    </div>
  );
}
