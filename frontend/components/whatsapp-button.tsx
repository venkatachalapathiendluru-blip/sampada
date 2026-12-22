"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { MessageCircle } from "lucide-react";

const rawNumber = (process.env.NEXT_PUBLIC_WHATSAPP_NUMBER || "").replace(/[^\d]/g, "");
const number = rawNumber.length === 10 ? `91${rawNumber}` : rawNumber;
const message = "Hello EDR GROUPS PVT LTD, I would like to know more about your properties.";
const chatHref = number
  ? `https://wa.me/${number}?text=${encodeURIComponent(message)}`
  : "/contact";

function WhatsAppIcon({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" fill="currentColor" className={className} aria-hidden="true">
      <path d="M16.004 2.002c-7.698 0-13.96 6.26-13.96 13.96 0 2.46.644 4.86 1.864 6.976L2 30l7.222-1.89a13.89 13.89 0 0 0 6.782 1.73h.006c7.697 0 13.96-6.26 13.96-13.96 0-3.73-1.45-7.235-4.083-9.87a13.85 13.85 0 0 0-9.883-4.008Zm0 25.44h-.005a11.57 11.57 0 0 1-5.895-1.615l-.423-.25-4.287 1.122 1.143-4.176-.275-.433a11.53 11.53 0 0 1-1.77-6.148c0-6.383 5.194-11.576 11.58-11.576a11.5 11.5 0 0 1 8.19 3.394 11.5 11.5 0 0 1 3.39 8.187c0 6.387-5.194 11.58-11.58 11.58Zm6.35-8.68c-.347-.174-2.054-1.013-2.372-1.13-.318-.116-.55-.174-.783.174-.232.347-.897 1.13-1.099 1.362-.203.233-.405.262-.752.087-.347-.174-1.465-.54-2.79-1.72-1.032-.92-1.729-2.054-1.931-2.402-.203-.347-.022-.534.152-.707.155-.154.347-.405.52-.607.174-.203.232-.347.347-.579.116-.232.058-.434-.029-.607-.087-.174-.783-1.887-1.073-2.581-.282-.677-.569-.585-.783-.596l-.668-.012c-.232 0-.607.087-.925.434-.318.347-1.214 1.186-1.214 2.894s1.243 3.357 1.417 3.588c.174.232 2.444 3.73 5.924 5.23.828.358 1.473.572 1.976.733.83.264 1.585.227 2.183.138.666-.1 2.054-.84 2.344-1.65.29-.81.29-1.503.203-1.65-.087-.146-.319-.233-.666-.407Z" />
    </svg>
  );
}

export function WhatsAppLink({
  className = "",
  label = "Chat on WhatsApp",
}: {
  className?: string;
  label?: string;
}) {
  const external = chatHref.startsWith("http");
  return (
    <a
      href={chatHref}
      {...(external ? { target: "_blank", rel: "noopener noreferrer" } : {})}
      className={className}
      aria-label={label}
    >
      <WhatsAppIcon className="h-5 w-5 shrink-0" />
      <span>{label}</span>
    </a>
  );
}

export function WhatsAppFab() {
  const pathname = usePathname();
  if (/^\/(admin|agent|customer|owner|login|register)/.test(pathname)) return null;

  return (
    <div className="whatsapp-fab fixed bottom-5 right-5 z-[60] flex items-center gap-3 sm:bottom-7 sm:right-7">
      <span className="hidden rounded-full border border-white/80 bg-white/95 px-4 py-2 text-sm font-semibold text-forest-800 shadow-[0_8px_24px_rgba(28,58,48,.12)] sm:inline-flex">
        Need help? Chat with us
      </span>
      <Link
        href={chatHref}
        {...(chatHref.startsWith("http") ? { target: "_blank", rel: "noopener noreferrer" } : {})}
        aria-label="Chat with us on WhatsApp"
        className="group relative inline-flex h-14 w-14 items-center justify-center rounded-full bg-gradient-to-br from-[#25d366] via-[#1ebe63] to-[#128c7e] text-white shadow-[0_12px_28px_rgba(18,140,126,.35)] ring-4 ring-white/80 transition-transform duration-300 hover:scale-110 active:scale-95"
      >
        <span className="absolute inset-0 -z-10 animate-ping rounded-full bg-[#25d366]/40" />
        <span className="absolute inset-0 rounded-full ring-1 ring-white/50" />
        <WhatsAppIcon className="h-7 w-7 transition-transform duration-300 group-hover:rotate-[-8deg]" />
        <span className="absolute -right-1 -top-1 flex h-5 w-5 items-center justify-center rounded-full bg-white text-forest-800 shadow-md">
          <MessageCircle size={12} strokeWidth={2.6} />
        </span>
      </Link>
    </div>
  );
}
