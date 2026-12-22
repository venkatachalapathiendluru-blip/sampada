"use client";

import { Download, X } from "lucide-react";
import { useEffect, useState } from "react";

type InstallPromptEvent = Event & { prompt: () => Promise<void>; userChoice: Promise<{ outcome: "accepted" | "dismissed" }> };

export function InstallAppPrompt() {
  const [installEvent, setInstallEvent] = useState<InstallPromptEvent | null>(null);
  const [visible, setVisible] = useState(false);
  const [instructionsOpen, setInstructionsOpen] = useState(false);
  const [installError, setInstallError] = useState("");

  useEffect(() => {
    if (window.matchMedia("(display-mode: standalone)").matches) return;
    setVisible(true);
    if ("serviceWorker" in navigator) void navigator.serviceWorker.register("/sw.js").catch(() => undefined);
    const onBeforeInstall = (event: Event) => {
      event.preventDefault();
      setInstallEvent(event as InstallPromptEvent);
    };
    const onInstalled = () => setVisible(false);
    window.addEventListener("beforeinstallprompt", onBeforeInstall);
    window.addEventListener("appinstalled", onInstalled);
    return () => {
      window.removeEventListener("beforeinstallprompt", onBeforeInstall);
      window.removeEventListener("appinstalled", onInstalled);
    };
  }, []);

  if (!visible) return null;

  const install = async () => {
    setInstallError("");
    if (!installEvent) {
      setInstructionsOpen(true);
      return;
    }
    try {
      await installEvent.prompt();
      const choice = await installEvent.userChoice;
      if (choice.outcome === "accepted") setVisible(false);
      setInstallEvent(null);
    } catch {
      setInstallError("Automatic install is unavailable in this browser. Use the steps below instead.");
      setInstructionsOpen(true);
      setInstallEvent(null);
    }
  };

  return (
    <aside className="install-prompt" aria-label="Install EDR GROUPS">
      <div className="flex min-w-0 items-center gap-3">
        <span className="install-prompt-icon"><Download size={16} /></span>
        <div className="min-w-0">
          <p className="text-sm font-semibold text-forest-800">Install EDR GROUPS PVT LTD</p>
          <p className="mt-0.5 text-xs text-slateInk">Add this website to your home screen for quick access.</p>
        </div>
      </div>
      {installError ? <p role="status" className="mt-3 text-xs text-red-700">{installError}</p> : null}
      {instructionsOpen ? (
        <div className="mt-3 rounded-xl bg-mintSoft p-3 text-xs leading-relaxed text-forest-800">
          <p className="font-semibold">Install from your browser menu:</p>
          <ul className="mt-1 list-disc space-y-1 pl-4">
            <li>Android: open the browser menu (⋮), then choose “Install app” or “Add to Home screen”.</li>
            <li>iPhone or iPad: in Safari, tap Share, then “Add to Home Screen”.</li>
            <li>Computer: use the install icon in the address bar, or the browser’s “Install page” option.</li>
          </ul>
        </div>
      ) : null}
      <div className="mt-3 flex items-center gap-2">
        <button type="button" onClick={install} className="btn-primary min-h-[38px] flex-1 px-4 text-xs">
          {installEvent ? "Install app" : instructionsOpen ? "Try install again" : "How to install"}
        </button>
        <button type="button" onClick={() => setVisible(false)} aria-label="Dismiss install prompt" className="flex h-9 w-9 items-center justify-center rounded-lg text-slateInk transition hover:bg-mintSoft"><X size={16} /></button>
      </div>
    </aside>
  );
}
