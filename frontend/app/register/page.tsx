"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { AuthShell } from "@/components/auth/auth-shell";
import { InlineAlert } from "@/components/ui/kit";
import { useAuth } from "@/lib/auth";

export default function RegisterPage() {
  const { register } = useAuth();
  const router = useRouter();
  const [form, setForm] = useState({ username: "", email: "", first_name: "", last_name: "", password: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  function update(key: keyof typeof form, value: string) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      await register(form);
      router.replace("/customer");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to create your account.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthShell eyebrow="Create your account" title="Start with a clearer property search." description="Create your EDR account to enquire, keep track of conversations and pick up where you left off." bullets={["Save your property enquiries", "Follow the next step with our team", "Keep account activity in one place"]}>
      <div className="auth-form-card">
            <p className="auth-switch-copy">
              Already registered? <Link href="/login" className="font-semibold text-emeraldBrand underline decoration-emerald-200 underline-offset-4 hover:text-forest-800">Sign in</Link>
            </p>
          <form onSubmit={submit} className="auth-form-body">
            {error ? <InlineAlert tone="danger">{error}</InlineAlert> : null}
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="block text-sm font-medium text-slateInk">
                First name
                <input className="field mt-1" value={form.first_name} onChange={(e) => update("first_name", e.target.value)} />
              </label>
              <label className="block text-sm font-medium text-slateInk">
                Last name
                <input className="field mt-1" value={form.last_name} onChange={(e) => update("last_name", e.target.value)} />
              </label>
            </div>
            <label className="auth-field-label">
              Username
              <input required autoComplete="username" className="field mt-1" placeholder="Choose a username" value={form.username} onChange={(e) => update("username", e.target.value)} />
            </label>
            <label className="auth-field-label">
              Email (optional)
              <input type="email" autoComplete="email" className="field mt-1" placeholder="you@example.com" value={form.email} onChange={(e) => update("email", e.target.value)} />
            </label>
            <label className="auth-field-label">
              Password
              <span className="auth-password-wrap">
                <input required type={showPassword ? "text" : "password"} autoComplete="new-password" className="field mt-1" placeholder="Create a password" value={form.password} onChange={(e) => update("password", e.target.value)} />
                <button type="button" className="auth-password-toggle" onClick={() => setShowPassword((value) => !value)} aria-pressed={showPassword}>{showPassword ? "Hide" : "Show"}</button>
              </span>
              <span className="auth-password-hint">Use at least 8 characters with a mix of letters and numbers.</span>
            </label>
            <button type="submit" disabled={loading} className="btn-primary auth-submit disabled:opacity-60">
              {loading ? "Creating account…" : "Create account"}
            </button>
          </form>
          <p className="auth-consent">By creating an account, you agree that EDR may contact you about your enquiry and account activity.</p>
      </div>
    </AuthShell>
  );
}
