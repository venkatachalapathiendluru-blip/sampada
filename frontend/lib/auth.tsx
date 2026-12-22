"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { api, getToken, setToken } from "@/lib/api";
import type { AuthResponse, AuthUser, UserRole } from "@/lib/types";

type AuthContextValue = {
  user: AuthUser | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<AuthUser>;
  register: (payload: {
    username: string;
    password: string;
    email?: string;
    first_name?: string;
    last_name?: string;
  }) => Promise<AuthUser>;
  logout: () => void;
  refresh: () => Promise<void>;
  hasRole: (...roles: UserRole[]) => boolean;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    if (!getToken()) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await api<AuthUser>("/auth/me/");
      setUser(me);
    } catch {
      setToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const login = useCallback(async (username: string, password: string) => {
    const response = await api<AuthResponse>("/auth/login/", {
      method: "POST",
      auth: false,
      body: { username, password },
    });
    setToken(response.token);
    const me = await api<AuthUser>("/auth/me/");
    setUser(me);
    return me;
  }, []);

  const register = useCallback(
    async (payload: { username: string; password: string; email?: string; first_name?: string; last_name?: string }) => {
      const response = await api<AuthResponse>("/auth/register/", {
        method: "POST",
        auth: false,
        body: payload,
      });
      setToken(response.token);
      const me = await api<AuthUser>("/auth/me/");
      setUser(me);
      return me;
    },
    [],
  );

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
  }, []);

  const hasRole = useCallback(
    (...roles: UserRole[]) => !!user && roles.includes(user.role),
    [user],
  );

  const value = useMemo(
    () => ({ user, loading, login, register, logout, refresh, hasRole }),
    [user, loading, login, register, logout, refresh, hasRole],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within AuthProvider");
  return context;
}

export const PORTAL_HOME: Record<UserRole, string> = {
  OWNER: "/owner",
  ADMIN: "/admin",
  SALES: "/admin/purchases",
  ACCOUNTS: "/admin/payments",
  DOCUMENTS: "/admin/documents",
  AGENT: "/agent",
  CUSTOMER: "/customer",
  DEVELOPER: "/developer",
};

export function portalForRole(role: UserRole): string {
  return PORTAL_HOME[role] || "/";
}
