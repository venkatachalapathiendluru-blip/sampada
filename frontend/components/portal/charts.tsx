export function MiniBars({ data, unit = "" }: { data: { label: string; value: number }[]; unit?: string }) {
  const max = Math.max(...data.map((item) => item.value), 1);
  const palettes = [
    "from-emerald-600 to-teal-400",
    "from-amber-500 to-orange-300",
    "from-sky-600 to-cyan-400",
    "from-forest-700 to-emerald-400",
    "from-rose-500 to-pink-300",
    "from-violet-500 to-indigo-300",
  ];
  return (
    <div className="flex h-44 items-end gap-3 rounded-xl bg-gradient-to-b from-mintSoft/40 to-white p-3">
      {data.map((item, i) => (
        <div key={item.label} className="group flex flex-1 flex-col items-center gap-2">
          <span className="text-[10px] font-semibold text-slateInk opacity-0 transition-opacity group-hover:opacity-100">{item.value}{unit}</span>
          <div className="flex w-full flex-1 items-end">
            <div
              className={`w-full rounded-t-xl bg-gradient-to-t ${palettes[i % palettes.length]} shadow-sm transition-all duration-500 hover:brightness-105`}
              style={{ height: `${Math.max(8, (item.value / max) * 100)}%` }}
              title={`${item.label}: ${item.value}${unit}`}
            />
          </div>
          <span className="text-[10px] font-bold uppercase tracking-wide text-slateInk">{item.label}</span>
        </div>
      ))}
    </div>
  );
}

export function Donut({ value, label }: { value: number; label: string }) {
  const clamped = Math.max(0, Math.min(100, value));
  const radius = 52;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;
  return (
    <div className="flex flex-col items-start gap-4 sm:flex-row sm:items-center sm:gap-5">
      <div className="relative shrink-0">
        <svg viewBox="0 0 130 130" className="h-[120px] w-[120px] sm:h-[138px] sm:w-[138px]" role="img" aria-label={`${label}: ${clamped}%`}>
          <defs>
            <linearGradient id="donut-g" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#2f8f6b" />
              <stop offset="55%" stopColor="#4fb38a" />
              <stop offset="100%" stopColor="#e3c36a" />
            </linearGradient>
            <filter id="donut-glow"><feDropShadow dx="0" dy="2" stdDeviation="2" floodColor="#2f8f6b" floodOpacity="0.25" /></filter>
          </defs>
          <circle cx="65" cy="65" r={radius} fill="none" stroke="#e8f1ec" strokeWidth="14" />
          <circle
            cx="65"
            cy="65"
            r={radius}
            fill="none"
            stroke="url(#donut-g)"
            strokeWidth="14"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            transform="rotate(-90 65 65)"
            filter="url(#donut-glow)"
            style={{ transition: "stroke-dashoffset .8s cubic-bezier(.22,1,.36,1)" }}
          />
          <text x="65" y="69" textAnchor="middle" className="fill-ink" style={{ fontSize: 24, fontWeight: 700 }}>
            {clamped.toFixed(0)}%
          </text>
        </svg>
      </div>
      <div className="min-w-0">
        <p className="text-sm font-semibold text-ink">{label}</p>
        <p className="mt-1 text-xs text-slateInk">Of the current plan completed</p>
        <div className="mt-3 flex items-center gap-2 text-[11px] text-slateInk">
          <span className="inline-block h-2.5 w-2.5 rounded-full bg-emerald-500" /> Paid progress
        </div>
      </div>
    </div>
  );
}
