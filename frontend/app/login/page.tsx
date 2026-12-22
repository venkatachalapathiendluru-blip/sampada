"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { AuthShell } from "@/components/auth/auth-shell";
import { InlineAlert } from "@/components/ui/kit";
import { portalForRole, useAuth } from "@/lib/auth";
import { roleCanAccessPath } from "@/lib/role-access";

function LoginForm() {
  const { login } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const user = await login(username, password);
      const next = searchParams.get("next");
      const destinationPath = next?.split(/[?#]/, 1)[0] ?? "";
      const isAccountForm = destinationPath === "/login" || destinationPath === "/register";
      const canContinue = next !== null
        && next.startsWith("/")
        && !next.startsWith("//")
        && !next.includes("\\")
        && !isAccountForm
        && roleCanAccessPath(user.role, destinationPath);
      router.replace(canContinue ? next : portalForRole(user.role));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to sign in. Check your details.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      {error ? <InlineAlert tone="danger">{error}</InlineAlert> : null}
      <label className="auth-field-label">
        Username
        <input required autoComplete="username" className="field mt-1" placeholder="Enter your username" value={username} onChange={(e) => setUsername(e.target.value)} />
      </label>
      <label className="auth-field-label">
        Password
        <span className="auth-password-wrap">
          <input required type={showPassword ? "text" : "password"} autoComplete="current-password" className="field mt-1" placeholder="Enter your password" value={password} onChange={(e) => setPassword(e.target.value)} />
          <button type="button" className="auth-password-toggle" onClick={() => setShowPassword((value) => !value)} aria-pressed={showPassword}>
            {showPassword ? "Hide" : "Show"}
          </button>
        </span>
      </label>
      <div className="auth-form-row"><span>Secure role-based access</span><Link href="/contact" className="auth-help-link">Need help?</Link></div>
      <button type="submit" disabled={loading} className="btn-primary auth-submit disabled:opacity-60">
        {loading ? "Signing in…" : "Sign in"}
      </button>
    </form>
  );
}

export default function LoginPage() {
  return (
    <AuthShell eyebrow="Welcome back" title="Continue your property journey." description="Sign in to keep your enquiries, applications and next steps close at hand." bullets={["Track property enquiries and applications", "Keep documents and updates together", "Secure access for every account"]}>
      <div className="auth-form-card">
            <p className="auth-switch-copy">
              New here? <Link href="/register" className="font-semibold text-emeraldBrand underline decoration-emerald-200 underline-offset-4 hover:text-forest-800">Create an account</Link>
            </p>
            <Suspense fallback={<div className="h-40 animate-pulse rounded-xl bg-mint" />}>
              <LoginForm />
            </Suspense>
      </div>
    </AuthShell>
  );
}
