import Link from "next/link";
import Image from "next/image";

export function Brand({ variant = "dark" }: { variant?: "dark" | "light" }) {
  const light = variant === "light";
  return (
    <Link href="/" className="brand-lockup group items-center gap-3">
      <Image src="/assets/branding/edr-groups-summit-logo.png" alt="EDR GROUPS PVT LTD" width={64} height={64} priority className="h-12 w-12 object-contain transition-transform duration-300 group-hover:scale-[1.04]" />
      <span className={`hidden flex-col leading-none sm:flex ${light ? "text-white" : "text-forest-900"}`}>
        <span className="font-display text-[1.35rem] font-semibold tracking-[.08em]">EDR GROUPS</span>
        <span className={`mt-1 text-[.5rem] font-bold tracking-[.34em] ${light ? "text-champagneSoft" : "text-champagneDeep"}`}>PVT LTD</span>
      </span>
    </Link>
  );
}
