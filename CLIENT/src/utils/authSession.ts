import API_BASE_URL from "./api";

export interface Organizador {
  id?: number;
  email?: string;
  nome_organizador: string;
  foto_url?: string | null;
  is_superadmin?: boolean;
}

export interface SessionData {
  organizador: Organizador;
  access_token: string;
  csrf_token: string;
  impersonating: boolean;
}

const originalFetch = window.fetch.bind(window);
let currentSession: SessionData | null = null;
let csrfToken = "";
let refreshAfter = 0;
let refreshPromise: Promise<SessionData | null> | null = null;
let generation = 0;
const listeners = new Set<(session: SessionData | null) => void>();

export function getAccessToken() {
  return currentSession?.access_token ?? null;
}

export function subscribeSession(listener: (session: SessionData | null) => void) {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
}

export function setSession(data: SessionData | null) {
  if (data && (!data.access_token || !data.organizador || !data.csrf_token)) {
    throw new Error("Resposta de sesión inválida.");
  }
  currentSession = data;
  generation += 1;
  if (data) csrfToken = data.csrf_token;
  refreshAfter = Date.now() + 5 * 60 * 1000;
  listeners.forEach(listener => listener(data));
}

export async function getCsrfToken(force = false) {
  if (!csrfToken || force) {
    const response = await originalFetch(`${API_BASE_URL}/organizador/auth/csrf/`, {
      credentials: "same-origin",
      cache: "no-store",
    });
    if (!response.ok) throw new Error("Non se puido preparar a sesión.");
    const data = await response.json();
    if (typeof data.csrf_token !== "string" || !data.csrf_token) {
      throw new Error("Resposta de seguridade inválida.");
    }
    csrfToken = data.csrf_token;
  }
  return csrfToken;
}

async function postSession(path: string) {
  const csrf = await getCsrfToken(true);
  return originalFetch(`${API_BASE_URL}/organizador/auth/${path}/`, {
    method: "POST",
    credentials: "same-origin",
    headers: { "X-CSRFToken": csrf },
  });
}

export function refreshSession() {
  if (!refreshPromise) {
    const started = generation;
    refreshPromise = (async () => {
      try {
        const response = await postSession("refresh");
        if (started !== generation) return currentSession;
        if (response.status === 401) {
          setSession(null);
          return null;
        }
        if (!response.ok) throw new Error("Non se puido renovar a sesión.");
        const data: SessionData = await response.json();
        if (started !== generation) return currentSession;
        setSession(data);
        return data;
      } catch (error) {
        if (started !== generation) return currentSession;
        refreshAfter = Date.now() + 30 * 1000;
        throw error;
      }
    })().finally(() => { refreshPromise = null; });
  }
  return refreshPromise;
}

export async function ensureFreshSession() {
  if (currentSession && Date.now() >= refreshAfter) {
    await refreshSession();
  }
}

export async function endSession() {
  generation += 1;
  const response = await postSession("logout");
  if (!response.ok) throw new Error("Non se puido pechar a sesión. Inténtao de novo.");
  setSession(null);
}
