import { Compass, FileText, Moon, ShieldCheck, Wallet } from "lucide-react";
import { Stagger, StaggerItem } from "@/components/ui/reveal";

const phases = [
  {
    title: "Explore properties",
    text: "Browse verified project details, ask questions, and visit the site if you want to.",
    icon: Compass,
    tone: "from-emerald-400 to-emeraldBrand",
  },
  {
    title: "Submit an application",
    text: "When you’re ready, submit an application. It’s reviewed before any financial step is taken.",
    icon: FileText,
    tone: "from-sky-400 to-navyAccent",
  },
  {
    title: "Review and approval",
    text: "Applications and payments are checked by separate roles so no single person controls the whole process.",
    icon: ShieldCheck,
    tone: "from-amber-300 to-champagneDeep",
  },
  {
    title: "Cooling period (month 1)",
    text: "The first month is a cooling period. No cashback payment is due during this time.",
    icon: Moon,
    tone: "from-violet-400 to-indigo-600",
  },
  {
    title: "24 monthly cashback payments",
    text: "From month two, payments follow the approved schedule. You can track each one in your dashboard.",
    icon: Wallet,
    tone: "from-forest-500 to-forest-800",
  },
];

export function PlanTimeline() {
  return (
    <div className="relative">
      <div className="timeline-spine absolute bottom-6 left-[13px] top-6 w-[2px] rounded-full opacity-70 sm:left-[17px]" aria-hidden />
      <Stagger className="relative space-y-4">
        {phases.map((phase, index) => {
          const Icon = phase.icon;
          return (
            <StaggerItem key={phase.title}>
              <article className="card group relative overflow-hidden p-5 pl-14 transition-all duration-300 hover:-translate-y-0.5 hover:border-champagne/50 hover:shadow-glow sm:pl-16">
                <div className="pointer-events-none absolute -right-10 -top-12 h-32 w-32 rounded-full bg-emeraldBrand/5 blur-2xl transition-opacity duration-300 group-hover:opacity-100" />
                <span className={`absolute left-[5px] top-6 grid h-7 w-7 place-items-center rounded-full border-4 border-white bg-gradient-to-br ${phase.tone} text-white shadow-md sm:left-[7px] sm:h-9 sm:w-9`}>
                  <Icon size={13} className="sm:h-4 sm:w-4" />
                </span>
                <div className="relative flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-emeraldBrand/80">Step {String(index + 1).padStart(2, "0")}</p>
                    <h3 className="mt-1 font-display text-lg font-semibold text-ink sm:text-xl">{phase.title}</h3>
                  </div>
                  <span className="font-display text-2xl font-semibold text-forest-100">0{index + 1}</span>
                </div>
                <p className="relative mt-2 text-sm leading-relaxed text-slateInk">{phase.text}</p>
              </article>
            </StaggerItem>
          );
        })}
      </Stagger>
    </div>
  );
}
