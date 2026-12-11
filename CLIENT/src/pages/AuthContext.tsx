import { createContext, useContext, useEffect, useState } from "react";
import {
  endSession, ensureFreshSession, refreshSession, setSession, subscribeSession,
  type Organizador, type SessionData,
} from "../utils/authSession";

interface AuthContextType {
  organizador: Organizador | null;
  token: string | null;
  impersonating: boolean;
  login: (session: SessionData) => void;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider = ({ children }: { children: React.ReactNode }) => {
  const [session, setCurrentSession] = useState<SessionData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    let active = true;
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    localStorage.removeItem("organizador");
    localStorage.removeItem("superadmin_session");
    const unsubscribe = subscribeSession(value => {
      setCurrentSession(value);
      setError("");
    });
    setLoading(true);
    setError("");
    refreshSession()
      .then(data => { if (active) setCurrentSession(data); })
      .catch(() => { if (active) setError("Non se puido recuperar a sesión. Comproba a conexión."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; unsubscribe(); };
  }, [retry]);

  useEffect(() => {
    if (!session) return;
    const onActivity = () => {
      ensureFreshSession().catch(() => setError("Non se puido renovar a sesión. Comproba a conexión."));
    };
    window.addEventListener("pointerdown", onActivity);
    window.addEventListener("keydown", onActivity);
    window.addEventListener("focus", onActivity);
    window.addEventListener("scroll", onActivity, { passive: true });
    return () => {
      window.removeEventListener("pointerdown", onActivity);
      window.removeEventListener("keydown", onActivity);
      window.removeEventListener("focus", onActivity);
      window.removeEventListener("scroll", onActivity);
    };
  }, [!!session]);

  if (loading) return <p role="status">Comprobando a sesión...</p>;
  if (error && !session) {
    return <div role="alert">{error} <button type="button" onClick={() => setRetry(value => value + 1)}>Reintentar</button></div>;
  }

  return (
    <AuthContext.Provider value={{
      organizador: session?.organizador ?? null,
      token: session?.access_token ?? null,
      impersonating: session?.impersonating ?? false,
      login: setSession,
      logout: endSession,
    }}>
      {error && <div role="alert">{error} <button type="button" onClick={() => { setError(""); refreshSession().catch(() => setError("Non se puido renovar a sesión.")); }}>Reintentar</button></div>}
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth debe usarse dentro de AuthProvider");
  return context;
};
