import { getAccessToken } from "../../utils/authSession";
import React, { useEffect, useRef, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { Button } from "react-bootstrap";
import AuditorioSelectorVerin from "../planoAuditorios/auditorioBotonesPanelOrganizador/auditorioVerin";
import AuditorioSelectorOurense from "../planoAuditorios/auditorioBotonesPanelOrganizador/auditorioOurense";
import ReservaSinPlano, { GraficoVendasEvento } from "./componentes/reservaSinPlano";
import MainNavbar from "../componentes/NavBar";
import TablaPrezosZonas from "./TablaPrezosZonas";
import { FaCalendarAlt, FaUsers, FaEuroSign, FaImage, FaRegFileAlt, FaExclamationTriangle, FaArrowLeft, FaTicketAlt, FaMapMarkerAlt, FaCreditCard, FaCoins, FaCashRegister, FaInfoCircle } from "react-icons/fa";
import API_BASE_URL from "../../utils/api";
import DatePicker, { registerLocale } from "react-datepicker";
import { gl } from "date-fns/locale/gl";
import "react-datepicker/dist/react-datepicker.css";
import "../../estilos/datepicker-custom.css";
import CamposPreguntas, { inicializarPreguntas, serializarPreguntas, validarPreguntas } from "../crearEvento/CamposPreguntas";
import IconoPreguntas from "../componentes/IconoPreguntas";

registerLocale("gl", gl);

const pad2 = (n: number) => String(n).padStart(2, "0");
const HORAS = Array.from({ length: 24 }, (_, i) => pad2(i));
const MINUTOS = Array.from({ length: 60 }, (_, i) => pad2(i));


interface Evento {
  id: number;
  imaxe_evento?: string | null;
  nome_evento: string;
  descripcion_evento?: string;
  data_evento: string;
  data_evento_fin?: string | null;
  data_peche_taquilla?: string | null;
  taquilla_pechada?: boolean;
  localizacion: string;
  nota_lugar?: string;
  entradas_venta: number;
  entradas_reservadas?: number;
  entradas_vendidas?: number;
  prezo_evento?: number;
  prezo_recibe_organizador?: number;
  prezo_venta?: number;
  prezo_pvp?: number;
  prezo_areas?: boolean;
  tipo_gestion_entrada?: "pagina" | "manual" | "gratis" | null;
  evento_cancelado?: boolean;
  xustificacion_cancelacion?: string | null;
  contrato_pdf_url?: string | null;
  procedemento_cobro_manual?: string | null;
  pregunta1: string;
  resposta1: string[];
  pregunta2: string;
  resposta2: string[];
}

export default function EventoDetalle() {
  const { id } = useParams<{ id: string }>();
  const [evento, setEvento] = useState<Evento | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isEditing, setIsEditing] = useState(false);
  const [aforoHabilitado, setAforoHabilitado] = useState<number | null>(null);
  const [imageFileName, setImageFileName] = useState("");
  const [imagePreviewUrl, setImagePreviewUrl] = useState<string | null>(null);
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [showCancelModal, setShowCancelModal] = useState(false);
  const [cancelReason, setCancelReason] = useState("");
  const [cancelConfirmText, setCancelConfirmText] = useState("");
  const [showErrorModal, setShowErrorModal] = useState(false);
  const [entradasError, setEntradasError] = useState("");
  const [preguntasError, setPreguntasError] = useState("");
  const [preguntas, setPreguntas] = useState(() => inicializarPreguntas({}));
  const [errorModalMessage, setErrorModalMessage] = useState("");
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [form, setForm] = useState({
    nome_evento: "",
    descripcion_evento: "",
    data_evento: "",
    localizacion: "",
    prezo_evento: "",
    imaxe_evento: "",
    nota_lugar: "",
    procedemento_cobro_manual: "",
    entradas_venta: "",
  });
  const [pecheData, setPecheData] = useState<Date | null>(null);
  const [pecheHora, setPecheHora] = useState("");
  const [pecheError, setPecheError] = useState("");
  const navigate = useNavigate();

  const fetchEvento = async (silent = false) => {
    if (!id) return;
    if (!silent) {
      setLoading(true);
    }
    try {
      const token = getAccessToken();
      const resp = await fetch(`${API_BASE_URL}/crear-eventos/${id}/`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!resp.ok) throw new Error("Evento non atopado");
      const data = await resp.json();
      setEvento(data);
    } catch (e: any) {
      console.error(e);
      setError(e.message || "Erro ao cargar evento");
    } finally {
      if (!silent) {
        setLoading(false);
      }
    }
  };

  useEffect(() => {
    fetchEvento();
  }, [id]);

  if (loading) return <div className="container py-4">Cargando evento…</div>;
  if (error) return <div className="container py-4 text-danger">{error}</div>;
  if (!evento) return <div className="container py-4">Evento non encontrado</div>;

  
  const formatDataCompleta = (dateString: string) => {
  const date = new Date(dateString);

  const data = new Intl.DateTimeFormat("gl-ES", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  }).format(date);

  const hora = new Intl.DateTimeFormat("gl-ES", {
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);

  // Primeira letra en maiúscula
  const dataCapitalizada =
    data.charAt(0).toUpperCase() + data.slice(1);

    return `${dataCapitalizada} ás ${hora}`;
  };
  
  const dataFormato = formatDataCompleta(evento.data_evento);

  const img = evento.imaxe_evento
    ? evento.imaxe_evento.startsWith("http")
      ? evento.imaxe_evento
      : `${API_BASE_URL}${evento.imaxe_evento}`
    : null;

  const editImg = form.imaxe_evento
    ? form.imaxe_evento.startsWith("http")
      ? form.imaxe_evento
      : `${API_BASE_URL}${form.imaxe_evento}`
    : null;

  const startEdit = () => {
    setPreguntas(inicializarPreguntas(evento));
    setPreguntasError("");
    setForm({
      nome_evento: evento.nome_evento || "",
      descripcion_evento: evento.descripcion_evento || "",
      data_evento: evento.data_evento || "",
      localizacion: evento.localizacion || "",
      prezo_evento: evento.prezo_evento != null ? String(evento.prezo_evento) : "",
      imaxe_evento: evento.imaxe_evento || "",
      nota_lugar: evento.nota_lugar || "",
      procedemento_cobro_manual: evento.procedemento_cobro_manual !== undefined && evento.procedemento_cobro_manual !== null ? evento.procedemento_cobro_manual : "",
      entradas_venta: String(evento.entradas_venta ?? ""),
    });
    setImageFileName(evento.imaxe_evento ? evento.imaxe_evento.split("/").pop() || "" : "");
    setImagePreviewUrl(null);
    setImageFile(null);
    setEntradasError("");
    setPecheError("");
    const pecheActual = evento.data_peche_taquilla ? new Date(evento.data_peche_taquilla) : null;
    if (pecheActual && !isNaN(pecheActual.getTime())) {
      setPecheData(pecheActual);
      setPecheHora(`${pad2(pecheActual.getHours())}:${pad2(pecheActual.getMinutes())}`);
    } else {
      setPecheData(null);
      setPecheHora("");
    }
    setIsEditing(true);
  };
  const normalizar = (t: string) =>
    t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

  const lugarKey = normalizar(evento.localizacion);
  const isAuditorioOurenseOuVerin =
    lugarKey.includes("auditorio") &&
    (lugarKey.includes("ourense") || lugarKey.includes("verin"));

  const auditorios = [
    {
      ciudad: "verin",
      componente: AuditorioSelectorVerin,
    },
    {
      ciudad: "ourense",
      componente: AuditorioSelectorOurense,
    },
  ];

  const AuditorioComponente = isAuditorioOurenseOuVerin
    ? auditorios.find((a) => lugarKey.includes(a.ciudad))?.componente
    : null;

  const formatImporteEuro = (value: number) => {
    return Number.isInteger(value) ? String(value) : value.toFixed(2);
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => {
    const { name, value } = e.target;
    setForm((s) => ({ ...s, [name]: value }));
  };

  const handleImagePick = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImageFileName(file.name);
    setImagePreviewUrl(URL.createObjectURL(file));
    setImageFile(file);
  };

  const saveEdit = async () => {
    try {
      const erroPreguntas = validarPreguntas(preguntas);
      setPreguntasError(erroPreguntas);
      if (erroPreguntas) return;
      const datosPreguntas = serializarPreguntas(preguntas);
      const token = getAccessToken();
      let resp: Response;

      const cantidade = Number.parseInt(form.entradas_venta, 10);
      const editaEntradas = !isAuditorioOurenseOuVerin;
      if (editaEntradas) {
        const ocupadas = (evento.entradas_vendidas ?? 0) + (evento.entradas_reservadas ?? 0);
        if (Number.isNaN(cantidade) || cantidade < 1) {
          setEntradasError("Introduce un número de entradas válido (polo menos 1).");
          return;
        }
        if (cantidade < ocupadas) {
          setEntradasError(`Non podes poñer menos de ${ocupadas} entradas: xa hai ${ocupadas} vendidas ou reservadas.`);
          return;
        }
      }
      setEntradasError("");

      let pecheValor: string | null = null;
      if (pecheData || pecheHora) {
        if (!pecheData || !/^\d{2}:\d{2}$/.test(pecheHora)) {
          setPecheError("Selecciona o día e a hora de peche da taquilla.");
          return;
        }
        const [ph, pm] = pecheHora.split(":").map(Number);
        const peche = new Date(pecheData);
        peche.setHours(ph, pm, 0, 0);
        const fin = evento.data_evento_fin ? new Date(evento.data_evento_fin) : new Date(evento.data_evento);
        if (!isNaN(fin.getTime()) && peche > fin) {
          setPecheError("A taquilla non pode pechar despois do fin do evento.");
          return;
        }
        pecheValor = `${peche.getFullYear()}-${pad2(peche.getMonth() + 1)}-${pad2(peche.getDate())}T${pad2(ph)}:${pad2(pm)}:00`;
      }
      setPecheError("");

      if (imageFile) {
        const formData = new FormData();
        formData.append("descripcion_evento", form.descripcion_evento);
        formData.append("imaxe_evento", imageFile);
        formData.append("nota_lugar", form.nota_lugar || "");
        for (const numero of [1, 2] as const) {
          formData.append(`pregunta${numero}`, datosPreguntas[`pregunta${numero}`]);
          formData.append(`resposta${numero}`, JSON.stringify(datosPreguntas[`resposta${numero}`]));
        }
        if (editaEntradas) formData.append("entradas_venta", String(cantidade));
        if (pecheValor) formData.append("data_peche_taquilla", pecheValor);

        resp = await fetch(`${API_BASE_URL}/crear-eventos/${id}/`, {
          method: 'PATCH',
          headers: {
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
          },
          body: formData,
        });
      } else {
        const payload: any = {
          descripcion_evento: form.descripcion_evento,
          nota_lugar: form.nota_lugar || "",
          procedemento_cobro_manual: form.procedemento_cobro_manual || "",
          ...datosPreguntas,
        };
        if (editaEntradas) payload.entradas_venta = cantidade;
        if (pecheValor) payload.data_peche_taquilla = pecheValor;

        resp = await fetch(`${API_BASE_URL}/crear-eventos/${id}/`, {
          method: 'PATCH',
          headers: {
            'Content-Type': 'application/json',
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
          },
          body: JSON.stringify(payload),
        });
      }
      if (!resp.ok) {
        const err = await resp.json().catch(() => null);
        if (err?.entradas_venta) {
          setEntradasError(Array.isArray(err.entradas_venta) ? err.entradas_venta[0] : String(err.entradas_venta));
          return;
        }
        throw new Error('Erro ao gardar cambios');
      }
      const data = await resp.json();
      setEvento(data);
      setIsEditing(false);
    } catch (e) {
      console.error(e);
      setErrorModalMessage('Produciuse un erro ao actualizar o evento. Inténtao de novo.');
      setShowErrorModal(true);
    }
  };

  const deleteEvento = () => {
    setShowCancelModal(true);
    setCancelReason("");
    setCancelConfirmText("");
  };


  const confirmCancelEvento = async () => {
    if (cancelConfirmText.toLowerCase() !== "cancelar evento") {
      alert("Por favor, escribe 'Cancelar evento' para confirmar");
      return;
    }

    if (!cancelReason) {
      alert("Por favor, selecciona una razón para cancelar");
      return;
    }

    try {
      const token = getAccessToken();
      const resp = await fetch(`${API_BASE_URL}/crear-eventos/${id}/`, {
        method: "DELETE",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({ razon: cancelReason }),
      });
      if (resp.status !== 204) throw new Error("Erro ao cancelar evento");
      alert("Evento cancelado correctamente");
      setShowCancelModal(false);
      navigate("/panel-organizador");
    } catch (e) {
      console.error(e);
      alert("Erro ao cancelar o evento");
    }
  };

  const textoXestionImporte =
    evento.tipo_gestion_entrada === "pagina"
      ? "Xestionado a través da páxina"
      : evento.tipo_gestion_entrada === "manual"
      ? "Xestionado polo organizador"
      : null;

  // Eliminar variable innecesaria mostrarProcedementoCobroManual

  return (
    <>
    <MainNavbar />
      <div className="container py-4">
        <div className="card shadow-sm">
          <div className="p-3">
            <div className="d-flex align-items-start pb-3 mb-4">
              <Button
                className="boton-avance me-3"
                onClick={() => navigate('/panel-organizador')}
              >
                <FaArrowLeft className="me-0 me-sm-2" />
                <span className="d-none d-sm-inline">Volver</span>
              </Button>
              <div className="flex-grow-1 text-center">
                <h2 className="m-0 mb-2">
                  {evento.nome_evento}
                </h2>
                <p className="text-center mb-1 mt-0">
                  <FaCalendarAlt className="me-1" />
                  {dataFormato}
                </p>
                <p className="text-center mb-0 mt-0">
                  <FaMapMarkerAlt className="me-2"/>
                  <strong>{evento.localizacion}</strong>
                </p>
              </div>
              {/* Espaciador para equilibrar o botón */}
              <div style={{ width: "100px" }}></div>
            </div>
          {!isEditing && (
            AuditorioComponente ? (
              <AuditorioComponente
                eventoId={evento.id}
                onZonaClick={(zona: any) => {
                  console.log("Zona seleccionada:", zona);
                }}
                onEntradasUpdate={() => fetchEvento(true)}
                onAforoHabilitadoChange={setAforoHabilitado}
              />
            ) : (
              <ReservaSinPlano
                eventoId={evento.id}
                evento={evento}
                entradasVenta={evento.entradas_venta || 0}
                entradasVendidas={evento.entradas_vendidas || 0}
                entradasReservadas={evento.entradas_reservadas || 0}
                onEntradasUpdate={() => fetchEvento(true)}
              />
            )
          )}
          {!isEditing && (
            <p className="text-center mt-1 mb-1">
              <span
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: "0.5rem",
                  fontSize: "1rem",
                  fontWeight: "bold",
                  color: "#222222",
                  borderRadius: "999px",
                  padding: "0.3rem 0.75rem",
                }}
              >
                <FaExclamationTriangle style={{ color: "#ff0093" }} />
                As invitacións reservadas non se porán á venda.
              </span>
              <br />
            </p>
          )}
        </div>
          <div className="card-body">
            {!isEditing ? (
              <>
                {/* Barra visual de estado das entradas */}
                <div className="mb-3 mt-2">
                  {(() => {
                    const aforoTotal = evento.entradas_venta || 0;
                    const aforoHab = isAuditorioOurenseOuVerin
                      ? (aforoHabilitado ?? 0)
                      : (evento.entradas_venta || 0);
                    const vendidas = evento.entradas_vendidas ?? 0;
                    const reservadas = evento.entradas_reservadas ?? 0;
                    const disponibles = Math.max(0, aforoHab - vendidas - reservadas);
                    const inactivas = Math.max(0, aforoTotal - aforoHab);

                    const pctVendidas = aforoTotal > 0 ? (vendidas / aforoTotal) * 100 : 0;
                    const pctReservadas = aforoTotal > 0 ? (reservadas / aforoTotal) * 100 : 0;
                    const pctDisponibles = aforoTotal > 0 ? (disponibles / aforoTotal) * 100 : 0;
                    const pctInactivas = aforoTotal > 0 ? (inactivas / aforoTotal) * 100 : 0;

                    return (
                      <>
                        <div className="mb-3">
                          {isAuditorioOurenseOuVerin ? (
                            <p className="mb-2">
                              <FaUsers className="me-1" style={{ color: '#ff0093', fontSize: '1.3em', verticalAlign: 'middle' }} /><strong>Aforo Habilitado:</strong> {aforoHab} | <strong>Aforo Total:</strong> {aforoTotal}
                            </p>
                          ) : (
                            <p className="mb-2">
                              <FaUsers className="me-1" style={{ color: '#ff0093', fontSize: '1.3em', verticalAlign: 'middle' }} /><strong>Total Entradas:</strong> {aforoTotal}
                            </p>
                          )}
                        </div>

                        {/* Barra horizontal */}
                        <div
                          className="d-flex w-100 mb-3"
                          style={{
                            height: "40px",
                            borderRadius: "8px",
                            overflow: "hidden",
                            border: "1px solid #ddd",
                          }}
                        >
                          {/* Vendidas - Verde */}
                          {pctVendidas > 0 && (
                            <div
                              style={{
                                width: `${pctVendidas}%`,
                                backgroundColor: "#8e24aa",
                                display: "flex",
                                alignItems: "center",
                                justifyContent: "center",
                                color: "white",
                                fontSize: "0.85rem",
                                fontWeight: "bold",
                              }}
                              title={`Vendidas: ${vendidas}`}
                            >
                              {pctVendidas > 8 && vendidas}
                            </div>
                          )}

                          {/* Invitacións - Rosa */}
                          {pctReservadas > 0 && (
                            <div
                              style={{
                                width: `${pctReservadas}%`,
                                backgroundColor: "#ff0093",
                                display: "flex",
                                alignItems: "center",
                                justifyContent: "center",
                                color: "white",
                                fontSize: "0.85rem",
                                fontWeight: "bold",
                              }}
                              title={`Invitacións: ${reservadas}`}
                            >
                              {pctReservadas > 8 && reservadas}
                            </div>
                          )}

                          {/* Disponibles - Lila */}
                          {pctDisponibles > 0 && (
                            <div
                              style={{
                                width: `${pctDisponibles}%`,
                                backgroundColor: "#60dd49",
                                display: "flex",
                                alignItems: "center",
                                justifyContent: "center",
                                color: "white",
                                fontSize: "0.85rem",
                                fontWeight: "bold",
                              }}
                              title={`Dispoñibles: ${disponibles}`}
                            >
                              {pctDisponibles > 8 && disponibles}
                            </div>
                          )}

                          {/* Inactivas - Gris claro (só para auditorios) */}
                          {isAuditorioOurenseOuVerin && pctInactivas > 0 && (
                            <div
                              style={{
                                width: `${pctInactivas}%`,
                                backgroundColor: "#ccc",
                                display: "flex",
                                alignItems: "center",
                                justifyContent: "center",
                                color: "#333",
                                fontSize: "0.85rem",
                                fontWeight: "bold",
                              }}
                              title={`Inactivas: ${inactivas}`}
                            >
                              {pctInactivas > 8 && inactivas}
                            </div>
                          )}
                        </div>

                        {/* Legenda con datos */}
                        <div className="row g-2">
                          <div className="col-6 col-md-3">
                            <div className="d-flex align-items-center">
                              <div
                                style={{
                                  width: "20px",
                                  height: "20px",
                                  backgroundColor: "#8e24aa",
                                  borderRadius: "4px",
                                  marginRight: "8px",
                                }}
                              />
                              <div>
                                <small className="text-muted d-block">Vendidas</small>
                                <strong>{vendidas}</strong>
                              </div>
                            </div>
                          </div>
                          <div className="col-6 col-md-3">
                            <div className="d-flex align-items-center">
                              <div
                                style={{
                                  width: "20px",
                                  height: "20px",
                                  backgroundColor: "#ff0093",
                                  borderRadius: "4px",
                                  marginRight: "8px",
                                }}
                              />
                              <div>
                                <small className="text-muted d-block">Invitacións</small>
                                <strong>{reservadas}</strong>
                              </div>
                            </div>
                          </div>
                          <div className="col-6 col-md-3">
                            <div className="d-flex align-items-center">
                              <div
                                style={{
                                  width: "20px",
                                  height: "20px",
                                  backgroundColor: "#60dd49",
                                  borderRadius: "4px",
                                  marginRight: "8px",
                                }}
                              />
                              <div>
                                <small className="text-muted d-block">Disponibles</small>
                                <strong>{disponibles}</strong>
                              </div>
                            </div>
                          </div>
                          {isAuditorioOurenseOuVerin && (
                            <div className="col-6 col-md-3">
                              <div className="d-flex align-items-center">
                                <div
                                  style={{
                                    width: "20px",
                                    height: "20px",
                                    backgroundColor: "#ccc",
                                    borderRadius: "4px",
                                    marginRight: "8px",
                                  }}
                                />
                                <div>
                                  <small className="text-muted d-block">Inactivas</small>
                                  <strong>{inactivas}</strong>
                                </div>
                              </div>
                            </div>
                          )}
                        </div>
                      </>
                    );
                  })()}
                </div>

                <GraficoVendasEvento eventoId={evento.id} />
                <button
                  className="reserva-entrada-btn mb-3"
                  style={{
                    background: '#ff0093',
                  }}
                  onMouseOver={e => (e.currentTarget.style.background = 'white')}
                  onMouseOut={e => (e.currentTarget.style.background = '#ff0093')}
                  onClick={() => navigate(`/panel-organizador/evento/${id}/entradas`)}
                >
                  Descargar listado de reservas
                </button>
                <hr style={{ width: '100%', border: 0, borderTop: '4px solid #bdbdbd', margin: '22px 0 24px 0' }} />

                {((evento.prezo_recibe_organizador ?? evento.prezo_evento ?? evento.prezo_venta) != null) && Number(evento.prezo_recibe_organizador ?? evento.prezo_evento ?? evento.prezo_venta) > 0 && (
                  <p>
                    <FaCoins className="me-1" style={{ color: '#ff0093', fontSize: '1.3em', verticalAlign: 'middle' }} />
                    <strong>Diñeiro recadado: </strong>{formatImporteEuro(Number(evento.prezo_recibe_organizador ?? evento.prezo_evento ?? evento.prezo_venta) * (evento.entradas_vendidas ?? 0))} €
                  </p>
                )}
                {evento.data_peche_taquilla && (
                  <p>
                    <FaTicketAlt className="me-1" style={{ color: '#ff0093', fontSize: '1.3em', verticalAlign: 'middle' }} />
                    <strong>{evento.taquilla_pechada ? "Taquilla pechada:" : "A taquilla pecha:"}</strong> {formatDataCompleta(evento.data_peche_taquilla)}
                  </p>
                )}
                {/* Táboa de prezo igual que no resumo de creación */}
                {(evento.prezo_recibe_organizador ?? evento.prezo_evento ?? evento.prezo_venta) === 0 || evento.tipo_gestion_entrada === 'gratis' ? (
                  <p>
                    <FaEuroSign className="me-1" style={{ color: '#ff0093', fontSize: '1.3em', verticalAlign: 'middle' }} />
                    <strong>Prezo: </strong>
                     Evento de Balde
                  </p>
                ) : (
                  evento.prezo_areas !== true && (evento.prezo_recibe_organizador ?? evento.prezo_evento ?? evento.prezo_venta) != null && (
                    evento.tipo_gestion_entrada === 'pagina' ? (
                      <>
                        <p>
                          <FaEuroSign className="me-1" style={{ color: '#ff0093', fontSize: '1.3em', verticalAlign: 'middle' }} />
                          <strong>Recibes por entrada: </strong>
                           {Number(evento.prezo_recibe_organizador ?? evento.prezo_evento ?? evento.prezo_venta).toFixed(2).replace('.', ',')} €
                        </p>
                        <p>
                          <FaEuroSign className="me-1" style={{ color: '#ff0093', fontSize: '1.3em', verticalAlign: 'middle' }} />
                          <strong>Prezo venta: </strong>
                           {Number(evento.prezo_venta ?? evento.prezo_recibe_organizador ?? evento.prezo_evento).toFixed(2).replace('.', ',')} €
                        </p>
                      </>
                    ) : (
                      <p>
                        <FaEuroSign className="me-1" style={{ color: '#ff0093', fontSize: '1.3em', verticalAlign: 'middle' }} />
                        <strong>Prezo: </strong>
                         {Number(evento.prezo_recibe_organizador ?? evento.prezo_evento ?? evento.prezo_venta).toFixed(2).replace('.', ',')} €
                      </p>
                    )
                  )
                )}
                {/* Táboa de prezos por zona cando prezo_areas é true */}
                {evento.prezo_areas === true && (
                  <TablaPrezosZonas eventoId={evento.id} mostrarPVP={evento.tipo_gestion_entrada !== 'manual'} />
                )}

                {textoXestionImporte && (
                  <p>
                    <FaTicketAlt className="me-1" style={{ color: '#ff0093', fontSize: '1.3em', verticalAlign: 'middle' }} />
                    <strong>Xestión do cobro:</strong> {textoXestionImporte}
                  </p>
                )}
                {evento.procedemento_cobro_manual && (
                  <p>
                    <FaCreditCard className="me-1" style={{ color: '#ff0093', fontSize: '1.3em', verticalAlign: 'middle' }} />
                    <strong>Forma de pago:</strong> {evento.procedemento_cobro_manual}
                  </p>
                )}

                {evento.nota_lugar && (
                  <p>
                    <FaMapMarkerAlt className="me-1" style={{ color: '#ff0093', fontSize: '1.3em', verticalAlign: 'middle' }} />
                    <strong>Nota sobre o lugar:</strong> {evento.nota_lugar}
                  </p>
                )}

                {/* Campo para descargar contrato en PDF, só se existe a propiedade evento.contrato_pdf_url */}
                {evento.contrato_pdf_url && (
                  <div style={{ margin: '16px 0' }}>
                    <p>
                      <FaRegFileAlt className="me-1" style={{ color: '#ff0093', fontSize: '1.3em', verticalAlign: 'middle' }} />
                      <strong>Contrato:</strong>
                      <a
                        href={evento.contrato_pdf_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        style={{ marginLeft: 8, fontWeight: 600, color: '#007bff', textDecoration: 'underline' }}
                      >
                        Descargar PDF
                      </a>
                    </p>
                  </div>
                )}

                {img && (
                  <div>
                    <p><FaImage className="me-1" style={{ color: '#ff0093', fontSize: '1.3em', verticalAlign: 'middle' }} /><strong>Imaxe:</strong> {evento.imaxe_evento?.split("/").pop()}</p>
                    <img
                      src={img}
                      alt={evento.nome_evento}
                      style={{ marginTop: 8, maxWidth: 160, borderRadius: 6 }}
                    />
                  </div>
                )}
                {evento.descripcion_evento && (
                  <div className="mt-3">
                    <p><FaRegFileAlt className="me-1" style={{ color: '#ff0093', fontSize: '1.3em', verticalAlign: 'middle' }} /><strong>Descripción:</strong></p>
                    <p style={{ whiteSpace: 'pre-line' }}><em>{evento.descripcion_evento}</em></p>
                  </div>
                )}
                <div className="d-flex flex-column align-items-start gap-2">
                  <button className="reserva-entrada-btn" onClick={startEdit}>Editar evento</button>
                  <hr style={{ width: "100%", borderColor: "#ccc", opacity: 0.8, margin: "8px 0" }} />
                  <button className="cancelar-evento-btn" onClick={deleteEvento}><FaExclamationTriangle className="me-1" />Cancelar evento</button>
                </div>
              </>
            ) : (
              <div>
                {!isAuditorioOurenseOuVerin && (
                  <div className="mb-3">
                    <label className="form-label fs-5"><FaTicketAlt aria-hidden="true" className="me-2" style={{ color: "#ff0093", fontSize: "1.2em" }} />Número de entradas á venda</label>
                    <input
                      type="number"
                      name="entradas_venta"
                      min={1}
                      step={1}
                      value={form.entradas_venta}
                      onChange={(e) => {
                        handleChange(e);
                        setEntradasError("");
                      }}
                      className="form-control"
                      style={{ maxWidth: 180 }}
                    />
                    <small className="text-muted">
                      Mínimo {(evento.entradas_vendidas ?? 0) + (evento.entradas_reservadas ?? 0)} (entradas xa vendidas e invitacións).
                    </small>
                    {entradasError && (
                      <div className="alert alert-danger mt-2" style={{ background: "#ffe6f3", color: "#000" }}>
                        <FaExclamationTriangle style={{ color: '#ff0093', marginRight: 8 }} />
                        {entradasError}
                      </div>
                    )}
                  </div>
                )}
                <div className="mb-3">
                  <label className="form-label fs-5"><FaCashRegister aria-hidden="true" className="me-2" style={{ color: "#ff0093", fontSize: "1.2em" }} />Peche da taquilla</label>
                  <div className="d-flex flex-wrap gap-2 align-items-center">
                    <DatePicker
                      selected={pecheData}
                      onChange={(d: Date | null) => { setPecheData(d); setPecheError(""); }}
                      maxDate={new Date(evento.data_evento_fin || evento.data_evento)}
                      dateFormat="dd/MM/yyyy"
                      locale="gl"
                      placeholderText="Data"
                      className="form-control"
                      showPopperArrow={false}
                      onFocus={(e) => ((e.target as HTMLInputElement).readOnly = true)}
                    />
                    <select
                      className="form-select"
                      style={{ width: 90 }}
                      value={pecheHora.split(":")[0] || ""}
                      onChange={(e) => { setPecheHora(`${e.target.value}:${pecheHora.split(":")[1] || "00"}`); setPecheError(""); }}
                    >
                      <option value="" disabled>HH</option>
                      {HORAS.map((h) => <option key={h} value={h}>{h}</option>)}
                    </select>
                    <select
                      className="form-select"
                      style={{ width: 90 }}
                      value={pecheHora.split(":")[1] || ""}
                      onChange={(e) => { setPecheHora(`${pecheHora.split(":")[0] || "00"}:${e.target.value}`); setPecheError(""); }}
                    >
                      <option value="" disabled>MM</option>
                      {MINUTOS.map((m) => <option key={m} value={m}>{m}</option>)}
                    </select>
                  </div>
                  {pecheError && (
                    <div className="alert alert-danger mt-2" style={{ background: "#ffe6f3", color: "#000" }}>
                      <FaExclamationTriangle style={{ color: '#ff0093', marginRight: 8 }} />
                      {pecheError}
                    </div>
                  )}
                </div>
                <div className="mb-3">
                  <label className="form-label fs-5"><FaInfoCircle aria-hidden="true" className="me-2" style={{ color: "#ff0093", fontSize: "1.2em" }} />Información sobre o lugar</label>
                  <input
                    type="text"
                    name="nota_lugar"
                    value={form.nota_lugar || ""}
                    onChange={handleChange}
                    className="form-control"
                    placeholder="Nota adicional sobre o lugar (opcional)"
                  />
                </div>
                {(evento?.tipo_gestion_entrada === "manual" && Number(evento?.prezo_evento) > 0) && (
                  <div className="mb-3">
                    <label className="form-label">Forma de pago:</label>
                    <input
                      type="text"
                      name="procedemento_cobro_manual"
                      value={form.procedemento_cobro_manual || ""}
                      onChange={handleChange}
                      className="form-control"
                      placeholder="Procedemento de cobro manual (opcional)"
                    />
                  </div>
                )}
                <div className="mb-3">
                  <label className="form-label fs-5"><FaRegFileAlt aria-hidden="true" className="me-2" style={{ color: "#ff0093", fontSize: "1.2em" }} />Descripción</label>
                  <textarea name="descripcion_evento" value={form.descripcion_evento} onChange={handleChange} className="form-control" />
                </div>
                <div className="mb-3">
                  <h5><IconoPreguntas />Preguntas para os asistentes</h5>
                  <p className="text-muted">Os cambios só se aplican ás novas reservas; as respostas anteriores consérvanse.</p>
                  <CamposPreguntas evento={preguntas} setEvento={setPreguntas} onRemoveQuestion={() => setPreguntasError("")} />
                  {preguntasError && <div role="alert" className="alert alert-danger">{preguntasError}</div>}
                </div>
                <div className="mb-3">
                  <label className="form-label fs-5"><FaImage aria-hidden="true" className="me-2" style={{ color: "#ff0093", fontSize: "1.2em" }} />Imaxe</label>
                  <div className="input-group">
                    <input
                      type="text"
                      className="form-control"
                      value={imageFileName}
                      readOnly
                    />
                    <button
                      type="button"
                      className="btn btn-outline-secondary"
                      onClick={() => fileInputRef.current?.click()}
                    >
                      Buscar
                    </button>
                  </div>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    onChange={handleImagePick}
                    style={{ display: "none" }}
                  />
                  {(imagePreviewUrl || editImg) && (
                    <img
                      src={imagePreviewUrl || editImg || ""}
                      alt={form.nome_evento}
                      style={{ marginTop: 8, maxWidth: 160, borderRadius: 6 }}
                    />
                  )}
                </div>
                <div className="d-flex gap-2">
                  <button className="reserva-entrada-btn me-2" onClick={saveEdit}>Gardar Cambios</button>
                  <button className="volver-btn" onClick={() => setIsEditing(false)}>Cancelar</button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Modal de cancelación de evento */}
      {showCancelModal && (
        <div className="modal d-block" style={{ backgroundColor: "rgba(0,0,0,0.5)" }} tabIndex={-1}>
          <div className="modal-dialog modal-dialog-centered">
            <div className="modal-content">
              <div className="modal-header">
                <h5 className="modal-title d-flex align-items-center mb-0">
                  <FaExclamationTriangle className="me-2" style={{ color: "#ff0093" }} />
                  Cancelar evento
                </h5>
                <button
                  type="button"
                  className="btn-close"
                  onClick={() => setShowCancelModal(false)}
                />
              </div>
              <div className="modal-body">
                <div className="mb-3" style={{ color: "#ff0093", fontWeight: 700 }}>
                  No caso de que o importe das entradas se xestione a través da páxina,
                  éste será devolto aos asistentes.
                </div>

                <div className="mb-3">
                  <label className="form-label">Razón de cancelación</label>
                  <select
                    className="form-select"
                    value={cancelReason}
                    onChange={(e) => setCancelReason(e.target.value)}
                  >
                    <option value="">Selecciona una razón</option>
                    <option value="Falta de asistentes">Falta de asistentes</option>
                    <option value="Falta de recursos económicos">Falta de recursos económicos</option>
                    <option value="Problema de saúde">Problema de saúde</option>
                    <option value="Problemas técnicos">Problemas técnicos</option>
                    <option value="Falta de artista">Falta de artista</option>
                    <option value="Cambio de data">Cambio de data</option>
                    <option value="Imposibilidade do local">Local non dispoñible</option>
                    <option value="Imposibilidade do local">Asuntos personales</option>
                    <option value="Outra">Outros</option>
                  </select>
                </div>

                <div className="mb-3">
                  <label className="form-label">
                    Escribe <strong>"Cancelar evento"</strong> para confirmar
                  </label>
                  <input
                    type="text"
                    className="form-control"
                    placeholder="Cancelar evento"
                    value={cancelConfirmText}
                    onChange={(e) => setCancelConfirmText(e.target.value)}
                  />
                </div>
              </div>
              <div className="modal-footer" style={{ justifyContent: "space-between" }}>
                <button
                  type="button"
                  className="cancelar-evento-btn"
                  onClick={confirmCancelEvento}
                  disabled={cancelConfirmText.toLowerCase() !== "cancelar evento"}
                >
                  <FaExclamationTriangle /> Cancelar evento
                </button>
                <button
                  type="button"
                  className="reserva-entrada-btn"
                  onClick={() => setShowCancelModal(false)}
                >
                  Volver
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {showErrorModal && (
        <div className="modal d-block" style={{ backgroundColor: "rgba(0,0,0,0.5)" }} tabIndex={-1}>
          <div className="modal-dialog modal-dialog-centered">
            <div className="modal-content">
              <div className="modal-header text-white" style={{ backgroundColor: "#ff0093" }}>
                <h5 className="modal-title">Erro</h5>
                <button
                  type="button"
                  className="btn-close"
                  style={{ filter: "invert(1)" }}
                  onClick={() => setShowErrorModal(false)}
                />
              </div>
              <div className="modal-body">
                <div
                  style={{
                    color: "#ff0093",
                    fontWeight: 500,
                    padding: "12px",
                    backgroundColor: "#fff5fa",
                    borderRadius: "6px",
                    border: "1px solid #ffccdd",
                  }}
                >
                  {errorModalMessage}
                </div>
              </div>
              <div className="modal-footer" style={{ justifyContent: "flex-end" }}>
                <button
                  type="button"
                  className="reserva-entrada-btn"
                  onClick={() => setShowErrorModal(false)}
                >
                  Pechar
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}

