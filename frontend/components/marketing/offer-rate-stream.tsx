"use client";

import { useEffect, useState } from "react";

const messages = [
  "1 month cooling period",
  "Illustrative figures for review",
  "Final terms in writing",
];

export function OfferRateStream() {
  const [index, setIndex] = useState(0);

  useEffect(() => {
    const timer = window.setInterval(() => setIndex((current) => (current + 1) % messages.length), 2800);
    return () => window.clearInterval(timer);
  }, []);

  return (
    <div className="offer-rate-stream" aria-live="polite">
      <span className="offer-rate-dot" />
      <strong className="offer-rate-value">24</strong>
      <span className="offer-rate-copy"><span>proposed payments</span><small key={messages[index]} className="offer-rate-message">{messages[index]}</small></span>
    </div>
  );
}
