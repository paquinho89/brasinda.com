import { useEffect, useState } from 'react';
import { useAuth } from './pages/AuthContext';
import { AuthModalProvider } from './context/AuthModalContext';
import GlobalLoginModal from './pages/componentes/GlobalLoginModal';
import SuperAdminBanner from './pages/componentes/SuperAdminBanner';
import SuperAdmin from './pages/SuperAdmin';
import { useLocation, useNavigate } from 'react-router-dom';
// Limpa as seleccións de butacas cando se navega a páxinas non permitidas
function useLimparSeleccionButacas() {
  const location = useLocation();
  useEffect(() => {
    const rutasPermitidas = [
      '/reservar-entrada-auditorio',
      '/info-pagamento',
      '/reservar-entrada-con-plano',
      '/reservar-entrada',
    ];
    const enRutaPermitida = rutasPermitidas.some(r => location.pathname.startsWith(r));
    if (!enRutaPermitida) {
      const zonas = ['central', 'dereita', 'anfiteatro', 'esquerda'];
      Object.keys(localStorage).forEach(key => {
        if (zonas.some(z => key.startsWith(`auditorio_verin_selected_${z}_`))) {
          localStorage.removeItem(key);
        }
      });
    }
  }, [location.pathname]);
}
import SeleccionZonaAuditorio from './pages/reservarEntrada/SeleccionZonaAuditorio';
import SeleccionButacaAuditorio from './pages/reservarEntrada/SeleccionButacaAuditorio';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Home from './pages/Home';
import DescripcionEvento from './pages/reservarEntrada/descripcionEvento';
import ReservarEntrada from './pages/reservarEntrada/reservarEntradaConPlano';
import ReservarEntradaSinPlano from './pages/reservarEntrada/reservarEntradaSinPlano';
// import InfoPagamento from './pages/reservarEntrada/infoPagamento_tua_version.tsx';
import InfoPagamento from './pages/reservarEntrada/infoPagamento.tsx';
import ReservaExitosa from './pages/reservarEntrada/ReservaExitosa';
import ReservaPendente from './pages/reservarEntrada/ReservaPendente';
import PanelOrganizador from './pages/panelOrganizador/panelOrganizador';
import EventoDetalle from './pages/panelOrganizador/eventoDetalle';
import CobroEvento from './pages/panelOrganizador/cobroEvento';
import CobroExitoso from './pages/panelOrganizador/cobroExitoso';
import ListadoEntradas from './pages/panelOrganizador/componentes/listadoEntradas';
import SettingsOrganizador from './pages/panelOrganizador/settingsOrganizador';
import VerificacionEmailPage from './pages/componentes/VerificacionEmailPage';
import BaixaNewsletter from './pages/componentes/BaixaNewsletter';
import { CreateEventLayout } from './pages/crearEvento/0ElementoPadre';
import TipoEvento from './pages/crearEvento/1TipoEvento';
import TituloEvento from './pages/crearEvento/2TituloEventoDescripcion';
import Imagen from './pages/crearEvento/3Imagen';
import Preguntas from './pages/crearEvento/3bPreguntas';
import Fecha from './pages/crearEvento/4Fecha';
import PecheTaquilla from './pages/crearEvento/4bPecheTaquilla';
import Lugar from './pages/crearEvento/5Lugar';
import Entradas from './pages/crearEvento/6Entradas';
import GestionEntradas from './pages/crearEvento/7GestionEntradas';
import PrezoContaBancaria from './pages/crearEvento/8Prezo';
import CondicionesLegales from './pages/crearEvento/9CondicionesLegales';
import Resumen from './pages/crearEvento/10Resumen';
import PublicacionExitosa from './pages/crearEvento/11PublicacionExitosa.tsx';
import EscanearEntrada from './pages/lector_entradas';

import AuditorioOurenseZonaCentral from './pages/planoAuditorios/Planos/auditorioOurense/zonaCentral';
import AuditorioOurenseDereita from './pages/planoAuditorios/Planos/auditorioOurense/zonaLateralDereita.tsx';
import AuditorioOurenseEsquerda from './pages/planoAuditorios/Planos/auditorioOurense/zonaLateralEsquerda.tsx';
import AuditorioOurenseAnfiteatro from './pages/planoAuditorios/Planos/auditorioOurense/anfiteatro';
import AuditorioVerinZonaCentral from './pages/planoAuditorios/Planos/auditorioVerin/zonaCentral';
import AuditorioVerinLateralEsquerda from './pages/planoAuditorios/Planos/auditorioVerin/zonaLateralEsquerda';
import AuditorioVerinLateralDereita from './pages/planoAuditorios/Planos/auditorioVerin/zonaLateralDereita';
import AuditorioVerinAnfiteatro from './pages/planoAuditorios/Planos/auditorioVerin/anfiteatro';
import AuditorioVigoAnfiteatro from './pages/planoAuditorios/Planos/auditorioVigo/anfiteatro';

// import { useLocation } from 'react-router-dom';
import IntroducirNuevaContraseña from './pages/componentes/IntroducirNuevaContraseña';
import CookieFloatingButton from './pages/componentes/CookieFloatingButton';
import SupportFloatingButton from './pages/componentes/SupportFloatingButton';
import AvisoLegal from './pages/componentes/Políticas/AvisoLegal';
import Nosotros from './pages/componentes/Políticas/Nosotros';
import PoliticaPrivacidad from './pages/componentes/Políticas/PoliticaPrivacidad';
import TerminosCondiciones from './pages/componentes/Políticas/TerminosCondiciones';
import PoliticaCookies from './pages/componentes/Políticas/PolíticaCookies';
import {
  applyCookieConsentEffects,
  COOKIE_CONSENT_UPDATED_EVENT,
  getCookiePreferences,
} from './utils/cookieConsent';

// Wrapper to pass entryPoint prop from query param
function IntroducirNuevaContraseñaWrapper() {
  const location = useLocation();
  const params = new URLSearchParams(location.search);
  const entryPoint = params.get("entryPoint") === "panel" ? "panel" : "publish";
  return <IntroducirNuevaContraseña entryPoint={entryPoint} />;
}


function LimparSeleccionButacasWrapper() {
  useLimparSeleccionButacas();
  return null;
}

function App() {
  useEffect(() => {
    const applyCurrentPreferences = () => {
      applyCookieConsentEffects(getCookiePreferences());
    };

    applyCurrentPreferences();
    window.addEventListener(COOKIE_CONSENT_UPDATED_EVENT, applyCurrentPreferences);

    return () => {
      window.removeEventListener(COOKIE_CONSENT_UPDATED_EVENT, applyCurrentPreferences);
    };
  }, []);

  return (
    <AuthModalProvider>
      <Router>
        <LimparSeleccionButacasWrapper />
        <GlobalLoginModal />
        <SuperAdminBanner />
        <GlobalLogoutButton />
        <>
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="evento/:id" element={<DescripcionEvento />} />
            <Route path="evento/:slug/:id" element={<DescripcionEvento />} />
            <Route path="reservar-entrada/:id" element={<ReservarEntrada />} />
            <Route path="reservar-entrada-auditorio/:id" element={<SeleccionZonaAuditorio />} />
            <Route path="reservar-entrada-auditorio/:id/:zona" element={<SeleccionButacaAuditorio />} />
            <Route path="reservar-entrada-sen-plano/:id" element={<ReservarEntradaSinPlano />} />
            <Route path="reservar-entrada-con-plano/:id/:zona" element={<ReservarEntrada />} />
            <Route path="pago/:eventoId/:zona" element={<InfoPagamento />} />
            <Route path="info-pagamento/:eventoId/:zona" element={<InfoPagamento />} />

            <Route path="reserva-exitosa" element={<ReservaExitosa />} />
            <Route path="reserva-pendente" element={<ReservaPendente />} />

            <Route path="auditorio-ourense-central" element={<AuditorioOurenseZonaCentral />}></Route>
            <Route path="auditorio-ourense-dereita" element={<AuditorioOurenseDereita />}></Route>
            <Route path="auditorio-ourense-esquerda" element={<AuditorioOurenseEsquerda />}></Route>
            <Route path="auditorio-ourense-anfiteatro" element={<AuditorioOurenseAnfiteatro />}></Route>

            <Route path="auditorio-verin-central" element={<AuditorioVerinZonaCentral />}></Route>
            <Route path="auditorio-verin-dereita" element={<AuditorioVerinLateralDereita />}></Route>
            <Route path="auditorio-verin-esquerda" element={<AuditorioVerinLateralEsquerda />}></Route>
            <Route path="auditorio-verin-anfiteatro" element={<AuditorioVerinAnfiteatro />}></Route>
          
            <Route path="auditorio-vigo-anfiteatro" element={<AuditorioVigoAnfiteatro />}></Route>

            <Route path="panel-organizador" element={<PanelOrganizador />} />
            <Route path="superadmin" element={<SuperAdmin />} />
            <Route path="panel-organizador/evento/:id" element={<EventoDetalle />} />
            <Route path="panel-organizador/evento/:id/entradas" element={<ListadoEntradas />} />
            <Route path="panel-organizador/cobro/:id" element={<CobroEvento />} />
            <Route path="/panelOrganizador/cobroExitoso" element={<CobroExitoso />} />
            <Route path="panel-organizador/settings" element={<SettingsOrganizador />} />
            <Route path="verificacion" element={<VerificacionEmailPage />} />
            <Route path="verificacion/:uid/:token" element={<VerificacionEmailPage />} />
            <Route path="newsletter/baixa" element={<BaixaNewsletter />} />
            <Route path="reset-password/:uid/:token" element={<IntroducirNuevaContraseñaWrapper />} />
            <Route path="sobre-nos" element={<Nosotros />} />
            <Route path="aviso-legal" element={<AvisoLegal />} />
            <Route path="politica-privacidade" element={<PoliticaPrivacidad />} />
            <Route path="condicions-uso" element={<TerminosCondiciones />} />
            <Route path="cookies" element={<PoliticaCookies />} />
    
            <Route path="crear-evento" element={<CreateEventLayout />}>
              <Route path="tipo" element={<TipoEvento />} />
              <Route path="titulo" element={<TituloEvento />} />
              <Route path="cartel" element={<Imagen />} />
              <Route path="preguntas" element={<Preguntas />} />
              <Route path="fecha" element={<Fecha />} />
              <Route path="peche-taquilla" element={<PecheTaquilla />} />
              <Route path="lugar" element={<Lugar />} />
              <Route path="entradas" element={<Entradas />} />
              <Route path="gestion-entradas" element={<GestionEntradas />} />
              <Route path="prezo" element={<PrezoContaBancaria />} />
              <Route path="condiciones-legales" element={<CondicionesLegales />} />
              <Route path="resumen" element={<Resumen />} />
            </Route>
            <Route path="publicacion-exitosa" element={<PublicacionExitosa />} />
            <Route path="escanear-entradas" element={<EscanearEntrada />} />
          </Routes>

          <CookieFloatingButtonWrapper />
          <SupportFloatingButton />
        </>
      </Router>
    </AuthModalProvider>
  );
}

function GlobalLogoutButton() {
  const { organizador, logout } = useAuth();
  const navigate = useNavigate();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  if (!organizador) return null;
  const closeSession = async () => {
    setPending(true);
    setError("");
    try {
      await logout();
      navigate("/");
    } catch {
      setError("Non se puido pechar a sesión. Inténtao de novo.");
    } finally {
      setPending(false);
    }
  };
  return (
    <div style={{ position: "fixed", left: "1rem", bottom: "5rem", zIndex: 1200 }}>
      <button type="button" className="btn btn-dark btn-sm" disabled={pending} onClick={closeSession}>
        Pechar sesión
      </button>
      {error && <div role="alert" className="alert alert-danger mt-2">{error}</div>}
    </div>
  );
}

function CookieFloatingButtonWrapper() {
  const location = useLocation();
  if (location.pathname !== "/") return null;
  return <CookieFloatingButton />;
}

export default App;
