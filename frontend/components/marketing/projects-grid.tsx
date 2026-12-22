"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import type { Project } from "@/lib/types";
import { ProjectCard } from "@/components/marketing/project-card";
import { ErrorState } from "@/components/ui/kit";

const TICKER_ITEMS = [
  "Verified listings",
  "Tirupati and Andhra Pradesh",
  "Details published after review",
  "Talk to our team",
];

let projectsCache: { data: Project[]; expiresAt: number } | null = null;
let projectsRequest: Promise<Project[]> | null = null;

function requestProjects() {
  if (projectsCache && projectsCache.expiresAt > Date.now()) return Promise.resolve(projectsCache.data);
  if (!projectsRequest) {
    projectsRequest = api<Project[]>("/public/projects/", { auth: false })
      .then((data) => {
        projectsCache = { data, expiresAt: Date.now() + 30_000 };
        return data;
      })
      .finally(() => {
        projectsRequest = null;
      });
  }
  return projectsRequest;
}

export function ProjectsGrid({
  limit,
  filterable = false,
  ticker = false,
}: {
  limit?: number;
  filterable?: boolean;
  ticker?: boolean;
}) {
  const [projects, setProjects] = useState<Project[] | null>(null);
  const [query, setQuery] = useState("");
  const [type, setType] = useState("ALL");
  const [loadError, setLoadError] = useState("");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    let timedOut = false;
    const timeout = window.setTimeout(() => {
      timedOut = true;
    }, 5000);
    requestProjects()
      .then((data) => {
        if (timedOut) throw new Error("timeout");
        return data;
      })
      .then((data) => {
        if (active) {
          setProjects(data);
          setLoadError("");
        }
      })
      .catch(() => {
        if (active) {
          setProjects([]);
          setLoadError(
            timedOut
              ? "The project list took too long to load. Please try again or contact our team."
              : "We couldn't load the project list. Please try again or contact our team.",
          );
        }
      })
      .finally(() => {
        window.clearTimeout(timeout);
      });
    return () => {
      active = false;
      window.clearTimeout(timeout);
    };
  }, [attempt]);

  const types = useMemo(() => {
    const set = new Set((projects ?? []).map((project) => project.property_type).filter(Boolean));
    return ["ALL", ...Array.from(set)];
  }, [projects]);

  const filtered = useMemo(() => {
    // Admin controls publication. A published, non-demo project is eligible for
    // the landing page even before a photo is uploaded; ProjectCard supplies a
    // clearly illustrative local image instead of rendering a blank rectangle.
    let list = (projects ?? []).filter((project) => !project.is_demo && project.publication_status === "PUBLISHED");
    if (query.trim()) {
      const q = query.toLowerCase();
      list = list.filter((project) => `${project.name} ${project.location}`.toLowerCase().includes(q));
    }
    if (type !== "ALL") list = list.filter((project) => project.property_type === type);
    return limit ? list.slice(0, limit) : list;
  }, [projects, query, type, limit]);

  if (projects === null) {
    return (
      <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-4" aria-busy="true" aria-label="Loading properties">
        {Array.from({ length: limit ?? 4 }).map((_, index) => (
          <div key={index} className="card overflow-hidden border-forest-100">
            <div className="skeleton-shimmer aspect-[4/3]" />
            <div className="space-y-3 p-5"><div className="skeleton-shimmer h-5 w-2/3 rounded" /><div className="skeleton-shimmer h-4 w-1/2 rounded" /><div className="skeleton-shimmer h-10 w-full rounded-lg" /></div>
          </div>
        ))}
      </div>
    );
  }

  if (loadError) {
    return (
      <ErrorState
        message={loadError}
        onRetry={() => {
          setProjects(null);
          setLoadError("");
          projectsCache = null;
          projectsRequest = null;
          setAttempt((value) => value + 1);
        }}
      />
    );
  }

  return (
    <div>
      {filterable ? (
        <div className="mb-8 flex flex-col gap-3 sm:flex-row sm:items-center">
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search by project or location"
            className="field sm:max-w-sm"
            aria-label="Search projects"
          />
          <div className="flex flex-wrap gap-2">
            {types.map((option) => {
              const active = type === option;
              return (
                <button
                  key={option}
                  onClick={() => setType(option)}
                  className={`rounded-full border px-3.5 py-2 text-xs font-bold uppercase tracking-wide transition-all duration-200 ${
                    active
                      ? "border-emeraldBrand bg-gradient-to-r from-emeraldBrand to-forest-700 text-white shadow-sm"
                      : "border-forest-100 bg-white text-slateInk hover:-translate-y-0.5 hover:border-emerald-200 hover:bg-mintSoft hover:text-forest-800"
                  }`}
                >
                  {option.replaceAll("_", " ")}
                </button>
              );
            })}
          </div>
        </div>
      ) : null}

      {ticker && filtered.length > 0 ? (
        <div className="mb-8 flex items-center gap-3 rounded-full border border-forest-100 bg-gradient-to-r from-mintSoft via-white to-champagneSoft/60 py-2 pl-2 pr-4 shadow-sm">
          <span className="inline-flex shrink-0 items-center gap-1.5 rounded-full bg-gradient-to-r from-forest-800 to-emeraldBrand px-3 py-1.5 text-[10px] font-bold uppercase tracking-[0.14em] text-white shadow-sm">
            <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-champagne" /> Live
          </span>
          <div className="project-ticker relative min-w-0 flex-1 overflow-hidden">
            <div className="project-ticker-track flex w-max items-center gap-5 pr-5 sm:gap-8 sm:pr-8">
              {[...TICKER_ITEMS, ...TICKER_ITEMS].map((item, index) => (
                <span key={`${item}-${index}`} className="inline-flex items-center gap-2 whitespace-nowrap text-[11px] font-bold uppercase tracking-[0.12em] text-forest-700 sm:text-xs">
                  <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-champagneDeep" />
                  {item}
                </span>
              ))}
            </div>
          </div>
        </div>
      ) : null}

      {filtered.length === 0 ? (
        <div className="rounded-3xl border border-forest-100 bg-ivory px-6 py-12 text-center sm:px-10">
          <p className="eyebrow">{projects.length > 0 ? "No matching properties" : "Verified listings"}</p>
          <h3 className="mt-3 font-display text-2xl font-semibold text-ink">
            {projects.length > 0
              ? "No projects match your search."
              : "No verified projects are currently published."}
          </h3>
          <p className="mx-auto mt-3 max-w-lg text-sm leading-relaxed text-slateInk">
            {projects.length > 0
              ? "Try a different search or property type."
              : "Listings appear here after the project details have been reviewed and approved. Contact our team for current availability."}
          </p>
          {projects.length > 0 ? (
            <button
              type="button"
              onClick={() => {
                setQuery("");
                setType("ALL");
              }}
              className="btn-secondary mt-7"
            >
              Clear filters
            </button>
          ) : (
            <Link href="/contact" className="btn-primary mt-7">Ask about availability</Link>
          )}
        </div>
      ) : (
        <div key={`${query}-${type}-${limit ?? "all"}`} className="grid gap-6 md:grid-cols-2 xl:grid-cols-4">
          {filtered.map((project, index) => (
            <ProjectCard key={project.slug} project={project} index={index} />
          ))}
        </div>
      )}
    </div>
  );
}
