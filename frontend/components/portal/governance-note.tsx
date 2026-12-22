import { API_BASE } from "@/lib/api";

export function backendAdminUrl(path = ""): string {
  const base = API_BASE.replace(/\/api\/v1\/?$/, "");
  return `${base}/admin/${path}`;
}

export function BackendAdminLink({ path = "", label = "Open in backend admin" }: { path?: string; label?: string }) {
  return (
    <a
      href={backendAdminUrl(path)}
      target="_blank"
      rel="noreferrer"
      className="btn-secondary"
    >
      {label} ↗
    </a>
  );
}

export function GovernanceNote({
  title,
  description,
  points,
  adminPath = "",
}: {
  title: string;
  description: string;
  points: string[];
  adminPath?: string;
}) {
  return (
    <div className="card overflow-hidden p-0">
      <div className="h-1.5 w-full bg-gradient-to-r from-forest-800 via-emeraldRich to-champagne" />
      <div className="p-7">
        <div className="flex items-start justify-between gap-4">
          <div>
            <span className="inline-flex rounded-full bg-emerald-50 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.08em] text-emerald-800 ring-1 ring-emerald-100">Governance</span>
            <h2 className="mt-3 font-display text-xl font-semibold text-ink">{title}</h2>
          </div>
        </div>
        <p className="mt-2 text-sm leading-relaxed text-slateInk">{description}</p>
        <ul className="mt-5 grid gap-3 sm:grid-cols-2">
          {points.map((point, i) => {
            const tones = ["bg-emerald-400", "bg-amber-400", "bg-sky-400", "bg-rose-400"];
            return (
              <li key={point} className="flex items-start gap-3 rounded-xl border border-forest-100 bg-gradient-to-r from-white to-mintSoft/30 p-3 text-sm text-slateInk">
                <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${tones[i % tones.length]}`} />
                <span>{point}</span>
              </li>
            );
          })}
        </ul>
        <div className="mt-6">
          <BackendAdminLink path={adminPath} />
        </div>
      </div>
    </div>
  );
}
