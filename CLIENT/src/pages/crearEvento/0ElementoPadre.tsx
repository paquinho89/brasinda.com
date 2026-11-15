import { Outlet, useLocation } from "react-router-dom";
import { useState, useEffect } from "react";
import MainNavbar from "../componentes/NavBar";
import "../../estilos/Botones.css";
import "../../estilos/ProgressBarEvento.css";

export interface Evento {
  tipo: string;
  tituloEvento: string;
  descripcionEvento: string;
  imagen: File | null;
  pregunta1: string;
  resposta1: string[];
  tipoResposta1: "libre" | "opciones";
  pregunta2: string;
  resposta2: string[];
  tipoResposta2: "libre" | "opciones";
  mostrarPregunta2: boolean;
  fecha: string;
  data_evento_inicio?: string;
  data_evento_fin?: string;
  duracion: number | null;
  peche_taquilla_tipo?: "inicio" | "30min" | "2h" | "personalizado" | null;
  data_peche_taquilla?: string;
  apertura_taquilla_tipo?: "hoxe" | "manha" | "pasado" | "personalizado" | null;
  data_apertura_taquilla?: string;
  lugar: string;
  ubicacion: string;
  localidade?: string;
  nota_lugar?: string;
  coordenadas?: number[];
  esAuditorio?: boolean;
  entradas: number;
  prezo_recibe_organizador: string;
  prezo_venta: string;
  prezo_base: string;
  iban: string;
  tipo_gestion_entrada?: "pagina" | "manual" | "gratis" | null;
  procedimiento_cobro_manual?: string;
  condicionesConfirmacion: boolean;
  precios_zona?: { [zona: string]: string };
  gastosAsume?: "organizador" | "comprador";
  asumeFees?: boolean;
  iveRate?: number | null;
  ive_seleccionado?: 0 | 10 | 21;
  nome_organizador?: string;
  apelidos_organizador?: string;
  tipo_organizador?: string;
  nome_empresa?: string;
  nomeCompleto?: string; // Para contrato
  nifCif?: string; // Para contrato
  dataNacemento?: string; // Para contrato
  enderezoFiscal?: string; // Para contrato
  telefono?: string; // Para contrato
}

export interface OutletContext {
  evento: Evento;
  setEvento: React.Dispatch<React.SetStateAction<Evento>>;
}

export function CreateEventLayout() {
  const defaultEvento: Evento = {
    tipo: "",
    tituloEvento: "",
    descripcionEvento: "",
    imagen: null as File | null,
    pregunta1: "",
    resposta1: ["", ""],
    tipoResposta1: "libre",
    pregunta2: "",
    resposta2: ["", ""],
    tipoResposta2: "libre",
    mostrarPregunta2: false,
    fecha: "",
    data_evento_inicio: "",
    data_evento_fin: "",
    duracion: 0,
    lugar: "",
    ubicacion: "",
    localidade: "",
    nota_lugar: "",
    coordenadas: [],
    entradas: 0,
    prezo_recibe_organizador: "",
    prezo_venta: "",
    prezo_base: "", 
    iban: "",
    tipo_gestion_entrada: null,
    procedimiento_cobro_manual: "",
    esAuditorio: false,
    condicionesConfirmacion: false,
    gastosAsume: "organizador",
    asumeFees: false,
    iveRate: null,
    ive_seleccionado: 0,
    nome_organizador: "",
    apelidos_organizador: "",
    tipo_organizador: "",
    nome_empresa: "",
  };

  const [evento, setEvento] = useState<Evento>(() => {
    try {
      const raw = localStorage.getItem("eventoDraft");
      if (!raw) return defaultEvento;
      const { preguntasVersion, ...parsed }: Partial<Evento> & { preguntasVersion?: number } = JSON.parse(raw);
      const adaptarRespostas = (respostas: string[] | undefined, iniciais: string[]) => {
        const gardadas = respostas ?? iniciais;
        if (!preguntasVersion && gardadas.length === 3 && gardadas[2] === "") {
          return gardadas.slice(0, 2);
        }
        return gardadas;
      };
      return {
        ...defaultEvento,
        ...parsed,
        resposta1: adaptarRespostas(parsed.resposta1, defaultEvento.resposta1),
        resposta2: adaptarRespostas(parsed.resposta2, defaultEvento.resposta2),
        tipoResposta1: parsed.tipoResposta1 ?? (parsed.resposta1?.some(r => r.trim()) ? "opciones" : "libre"),
        tipoResposta2: parsed.tipoResposta2 ?? (parsed.resposta2?.some(r => r.trim()) ? "opciones" : "libre"),
        mostrarPregunta2: parsed.mostrarPregunta2 ?? Boolean(parsed.pregunta2?.trim() || parsed.resposta2?.some(r => r.trim())),
        imagen: null,
      };
    } catch (e) {
      return defaultEvento;
    }
  });

  // Gardar automaticamente no localStorage cada vez que `evento` cambia.
  useEffect(() => {
    try {
      const toSave = { ...evento, imagen: null, preguntasVersion: 1 };
      localStorage.setItem("eventoDraft", JSON.stringify(toSave));
    } catch (e) {
      // Non bloqueamos a UI por erros de almacenamiento
      console.warn("Non se puido gardar eventoDraft en localStorage", e);
    }
  }, [evento]);

  const location = useLocation();

  const pasos = [
    "/crear-evento/tipo",
    "/crear-evento/titulo",
    "/crear-evento/cartel",
    "/crear-evento/preguntas",
    "/crear-evento/fecha",
    "/crear-evento/peche-taquilla",
    "/crear-evento/lugar",
    "/crear-evento/entradas",
    "/crear-evento/gestion-entradas",
    "/crear-evento/prezo",
    "/crear-evento/condiciones-legales",
    "/crear-evento/resumen",
  ];

  const currentStep = pasos.findIndex((p) => location.pathname.startsWith(p)) + 1;

  //const progress = (currentStep / totalSteps) * 100;

  return (
    <>
      <MainNavbar />
      <div className="steps-container">
      {pasos.map((_, index) => {
        const stepNumber = index + 1;
        const isCompleted = stepNumber < currentStep;
        const isActive = stepNumber === currentStep;

        return (
          <div key={index} className="step-wrapper">
            <div
              className={`step-circle 
                ${isCompleted ? "completed" : ""} 
                ${isActive ? "active" : ""}`}
            >
              {stepNumber}
            </div>

            {index !== pasos.length - 1 && (
              <div
                className={`step-line ${
                  stepNumber < currentStep ? "line-completed" : ""
                }`}
              />
            )}
          </div>
        );
      })}
      </div>

      <Outlet context={{ evento, setEvento }} />
      {console.log("Evento actual:", evento)}
    </>
  );
}
