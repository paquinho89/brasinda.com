import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import 'bootstrap/dist/css/bootstrap.min.css'
import App from './App.tsx'
import { AuthProvider } from './pages/AuthContext.tsx'
import { LanguageProvider } from './pages/LanguageContext.tsx'
import { NavBarMessageContext } from './pages/componentes/NavBar';
import { useState } from 'react';
import { GoogleOAuthProvider } from '@react-oauth/google';
import axios from 'axios';
import API_BASE_URL from './utils/api';
import { ensureFreshSession, getAccessToken, getCsrfToken, refreshSession } from './utils/authSession';




function ProvidersWrapper({ children }: { children: React.ReactNode }) {
  const [message, setMessage] = useState("");
  return (
    <NavBarMessageContext.Provider value={{ message, setMessage }}>
      {children}
    </NavBarMessageContext.Provider>
  );
}


const googleClientId = import.meta.env.VITE_GOOGLE_CLIENT_ID;
const configuredApiUrl = (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/+$/, '');
const legacyApiBases = ['http://localhost:8000', 'http://127.0.0.1:8000', configuredApiUrl]
  .filter((value): value is string => !!value);

const rewriteApiUrl = (url: string) => {
  const parsed = new URL(url, window.location.href);
  if (parsed.origin === window.location.origin &&
      (parsed.pathname === API_BASE_URL || parsed.pathname.startsWith(`${API_BASE_URL}/`))) {
    return url;
  }
  for (const base of legacyApiBases) {
    const old = new URL(base, window.location.href);
    const prefix = old.pathname.replace(/\/+$/, '');
    if (parsed.origin === old.origin && (parsed.pathname === prefix || parsed.pathname.startsWith(`${prefix}/`))) {
      return `${API_BASE_URL}${parsed.pathname.slice(prefix.length)}${parsed.search}`;
    }
  }
  return url;
};

const isApiUrl = (url: string) => {
  const parsed = new URL(url, window.location.href);
  return parsed.origin === window.location.origin &&
    (parsed.pathname === API_BASE_URL || parsed.pathname.startsWith(`${API_BASE_URL}/`));
};

const originalFetch = window.fetch.bind(window);
window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
  const source = input instanceof Request ? input.url : input.toString();
  const url = rewriteApiUrl(source);
  if (!isApiUrl(url)) return originalFetch(input, init);
  const request = new Request(url, input instanceof Request ? input : undefined);
  const method = (init?.method || request.method).toUpperCase();
  await ensureFreshSession();
  const headers = new Headers(init?.headers || request.headers);
  const access = getAccessToken();
  if (access) headers.set('Authorization', `Bearer ${access}`);
  else headers.delete('Authorization');
  if (!['GET', 'HEAD', 'OPTIONS', 'TRACE'].includes(method)) {
    headers.set('X-CSRFToken', await getCsrfToken());
  }
  const response = await originalFetch(request, { ...init, headers, credentials: 'same-origin' });
  if (response.status === 401 && access && !url.includes('/organizador/login/')) {
    await refreshSession();
  }
  return response;
};

axios.interceptors.request.use(async (config) => {
  if (!config.url) return config;
  config.url = rewriteApiUrl(config.url);
  if (!isApiUrl(config.url)) return config;
  await ensureFreshSession();
  const access = getAccessToken();
  if (access) config.headers.set('Authorization', `Bearer ${access}`);
  else config.headers.delete('Authorization');
  if (!['GET', 'HEAD', 'OPTIONS', 'TRACE'].includes((config.method || 'get').toUpperCase())) {
    config.headers.set('X-CSRFToken', await getCsrfToken());
  }
  return config;
});

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <GoogleOAuthProvider clientId={googleClientId}>
      <AuthProvider>
        <LanguageProvider>
          <ProvidersWrapper>
            <App />
          </ProvidersWrapper>
        </LanguageProvider>
      </AuthProvider>
    </GoogleOAuthProvider>
  </StrictMode>
);
