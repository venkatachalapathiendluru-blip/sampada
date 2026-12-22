"use client";

import Image from "next/image";
import Link from "next/link";
import { motion, useReducedMotion } from "framer-motion";
import { ArrowRight, MapPin } from "lucide-react";
import type { Project } from "@/lib/types";
import { Badge } from "@/components/ui/kit";

function typeLabel(value?: string) {
  if (!value) return "Property";
  return value.replaceAll("_", " ").toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
}

function relationshipLabel(value?: Project["relationship_type"]) {
  switch (value) {
    case "COMPANY_OWNED": return "EDR-owned inventory";
    case "DEVELOPER_PARTNERSHIP": return "Developer partnership";
    case "MARKETING_ONLY": return "Marketing-only introduction";
    default: return "Ownership relationship being confirmed";
  }
}

const ILLUSTRATIVE_IMAGES = [
  "/assets/banners/green-layout.jpeg",
  "/assets/banners/estate-aerial.jpeg",
  "/assets/lifestyle/consultation.jpeg",
];

export function ProjectCard({ project, index = 0 }: { project: Project; index?: number }) {
  const reduce = useReducedMotion();
  const imageSrc = project.hero_image_url || ILLUSTRATIVE_IMAGES[index % ILLUSTRATIVE_IMAGES.length];
  const isIllustrative = !project.hero_image_url;

  return (
    <motion.article
      initial={reduce ? false : { opacity: 0, y: 26, scale: 0.97 }}
      whileInView={reduce ? undefined : { opacity: 1, y: 0, scale: 1 }}
      viewport={{ once: true, margin: "-60px" }}
      transition={{ duration: 0.55, delay: Math.min(index * 0.09, 0.5), ease: [0.22, 1, 0.36, 1] }}
      whileHover={reduce ? undefined : { y: -6 }}
      className="project-card card group flex h-full flex-col overflow-hidden border-forest-100"
    >
      <div className="relative aspect-[4/3] w-full overflow-hidden bg-[#eceae5]">
        <Image src={imageSrc} alt={isIllustrative ? `Illustrative property image for ${project.name}` : `${project.name} project photo`} fill sizes="(max-width: 640px) 100vw, (max-width: 1280px) 50vw, 25vw" className="object-cover transition-transform duration-[900ms] ease-out group-hover:scale-[1.09]" unoptimized={Boolean(project.hero_image_url)} />
        <div className="absolute inset-0 bg-gradient-to-t from-forest-950/35 via-transparent to-transparent opacity-80" />
        <div className="project-sheen" />
        <div className="absolute left-3 top-3">
          <Badge tone="info" className="bg-white/95 text-forest-800 ring-white/70 shadow-sm backdrop-blur">
            <span className="relative mr-1.5 inline-flex h-2 w-2">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emeraldRich opacity-70" />
              <span className="relative inline-flex h-2 w-2 rounded-full bg-emeraldBrand" />
            </span>
            {typeLabel(project.property_type)}
          </Badge>
        </div>
        {isIllustrative ? <span className="absolute bottom-3 left-3 rounded-full bg-forest-950/70 px-2.5 py-1 text-[10px] font-semibold text-white backdrop-blur">Illustrative image</span> : null}
        <span className="absolute right-3 top-3 rounded-full bg-white/90 px-2 py-1 font-display text-xs font-semibold text-champagneDeep shadow-sm backdrop-blur">
          {String(index + 1).padStart(2, "0")}
        </span>
      </div>

      <div className="relative flex flex-1 flex-col p-5">
        <h3 className="font-display text-xl font-semibold leading-tight text-ink transition-colors duration-300 group-hover:text-forest-700">
          {project.name}
        </h3>
        <p className="mt-2 flex items-center gap-1.5 text-sm text-slateInk">
          <MapPin size={14} className="shrink-0 text-emeraldBrand transition-transform duration-300 group-hover:scale-110" />
          {project.location}
        </p>
        <p className="mt-3 line-clamp-2 text-sm leading-relaxed text-slateInk">
          {project.short_description || "Details will be shared on enquiry."}
        </p>
        <div className="mt-4 rounded-xl border border-forest-100 bg-ivory/70 px-3 py-2.5 text-xs leading-relaxed text-slateInk">
          <span className="font-bold text-forest-800">EDR role:</span> {project.edr_role || relationshipLabel(project.relationship_type)}
          {project.seller_name ? <><br /><span className="font-bold text-forest-800">Seller:</span> {project.seller_name}</> : null}
        </div>
        <p className="mt-4 inline-flex w-fit rounded-full bg-mint px-2.5 py-1 text-[11px] font-semibold text-forest-700 ring-1 ring-emerald-100">
          Verified listing
        </p>
        <div className="mt-5 flex-1" />
        <div className="mt-4 flex flex-col gap-3 min-[380px]:flex-row">
          <Link href={`/projects/${project.slug}`} className="btn-secondary min-h-[42px] flex-1 px-3 text-sm">
            View details
          </Link>
          <Link href={`/contact?project=${encodeURIComponent(project.name)}`} className="btn-primary min-h-[42px] flex-1 px-3 text-sm">
            Enquire <ArrowRight size={14} className="transition-transform duration-300 group-hover:translate-x-1" />
          </Link>
        </div>
      </div>
      <span className="absolute inset-x-0 bottom-0 h-[3px] origin-left scale-x-0 bg-gradient-to-r from-emeraldBrand via-champagneDeep to-coral transition-transform duration-500 ease-out group-hover:scale-x-100" />
    </motion.article>
  );
}
