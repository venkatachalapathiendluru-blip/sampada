"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { portalForRole, useAuth } from "@/lib/auth";
import { roleCanAccessPath } from "@/lib/role-access";
import type { UserRole } from "@/lib/types";

export function RoleGate({
  allow,
  children,
}: {
  allow: UserRole[];
  children: React.ReactNode;
}) {
  const { user, loading } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (!loading && !user) {
      router.replace(`/login?next=${encodeURIComponent(pathname)}`);
    }
  }, [loading, user, router, pathname]);

  if (loading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <div className="h-10 w-10 animate-spin rounded-full border-2 border-forest-200 border-t-emeraldBrand" />
      </div>
    );
  }

  if (!user) {
    return (
      <div className="mx-auto max-w-md px-6 py-24 text-center">
        <h1 className="text-2xl font-semibold">Please sign in</h1>
        <p className="mt-2 text-slateInk">Your session is required to view this area.</p>
        <Link href="/login" className="btn-primary mt-6 inline-flex">
          Go to sign in
        </Link>
      </div>
    );
  }

  if (!allow.includes(user.role) || !roleCanAccessPath(user.role, pathname)) {
    return (
      <div className="mx-auto max-w-md px-6 py-24 text-center">
        <p className="eyebrow">Restricted</p>
        <h1 className="mt-3 text-2xl font-semibold">You do not have access to this area</h1>
        <p className="mt-2 text-slateInk">
          Your role ({user.role.toLowerCase()}) is not authorised for this page.
        </p>
        <Link href={portalForRole(user.role)} className="btn-primary mt-6 inline-flex">
          Return to my dashboard
        </Link>
      </div>
    );
  }

  return <>{children}</>;
}
