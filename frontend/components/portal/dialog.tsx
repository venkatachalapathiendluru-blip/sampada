"use client";

export function Dialog({
  open,
  title,
  description,
  onClose,
  children,
}: {
  open: boolean;
  title: string;
  description?: string;
  onClose: () => void;
  children: React.ReactNode;
}) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-forest-950/40 p-4 backdrop-blur-md" role="dialog" aria-modal="true" aria-label={title}>
      <div className="w-full max-w-md overflow-hidden rounded-2xl border border-forest-100 bg-white shadow-[0_20px_60px_rgba(28,58,48,.22)] animate-fadeUp">
        <div className="h-1.5 w-full bg-gradient-to-r from-forest-800 via-emeraldRich to-champagne" />
        <div className="p-6">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h2 className="font-display text-xl font-semibold text-ink">{title}</h2>
              {description ? <p className="mt-1 text-sm text-slateInk">{description}</p> : null}
            </div>
            <button onClick={onClose} className="rounded-lg px-2.5 py-1.5 text-slateInk transition hover:bg-rose-50 hover:text-rose-700" aria-label="Close">✕</button>
          </div>
          <div className="mt-5">{children}</div>
        </div>
      </div>
    </div>
  );
}
