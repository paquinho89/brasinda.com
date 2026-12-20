import { getAccessToken } from "../../../utils/authSession";
import { useEffect, useMemo, useState } from "react";
import { FaChartLine } from "react-icons/fa";
import GraficoRespostas from "./GraficoRespostas";
import PreguntasReserva, { respostasIniciais } from "../../reservarEntrada/PreguntasReserva";
import type { PreguntasEvento } from "../../reservarEntrada/PreguntasReserva";

interface ReservaSinPlanoProps {
  eventoId: number;
  evento: PreguntasEvento;
  entradasVenta: number;
  entradasVendidas: number;
  entradasReservadas: number;
  onEntradasUpdate?: () => void;
  botaoEstilo?: string;
  botaoTexto?: string;
  checkboxVerde?: boolean;
  procedimientoCobro?: string | null;
}

import API_BASE_URL from "../../../utils/api";

interface ReservaGrafico {
  tipo_reserva: string;
  estado: string;
  data_creacion: string | null;
  pregunta1: string;
  resposta1: string[];
  pregunta2: string;
  resposta2: string[];
}

interface EventoGrafico {
  data_creacion: string;
  data_peche_taquilla?: string | null;
  taquilla_pechada?: boolean;
  pregunta1: string;
  resposta1: string[];
  pregunta2: string;
  resposta2: string[];
}

interface VendaDiaria {
  data: Date;
  cantidade: number;
}

const claveData = (data: Date) =>
  `${data.getFullYear()}-${String(data.getMonth() + 1).padStart(2, "0")}-${String(data.getDate()).padStart(2, "0")}`;

const mesesAbreviados = ["Xan", "Feb", "Mar", "Abr", "Mai", "Xuñ", "Xul", "Ago", "Set", "Out", "Nov", "Dec"];
const coresMes = ["#ff0093", "#8e24aa", "#d81b60", "#6a1b9a", "#c2185b", "#7b1fa2", "#ad1457", "#9c27b0", "#e91e63", "#5e35b1", "#f50057", "#4a148c"];
const formatoDataTooltip = new Intl.DateTimeFormat("gl-ES", { day: "numeric", month: "short" });

export function GraficoVendasEvento({ eventoId }: { eventoId: number }) {
  const [evento, setEvento] = useState<EventoGrafico | null>(null);
  const [reservas, setReservas] = useState<ReservaGrafico[]>([]);
  const [cargando, setCargando] = useState(true);
  const [erro, setErro] = useState<string | null>(null);
  const [puntoHover, setPuntoHover] = useState<number | null>(null);

  useEffect(() => {
    let cancelado = false;

    const cargarDatos = async () => {
      setCargando(true);
      setErro(null);
      try {
        const token = getAccessToken();
        const headers: HeadersInit = token ? { Authorization: `Bearer ${token}` } : {};
        const [respostaEvento, respostaReservas] = await Promise.all([
          fetch(`${API_BASE_URL}/crear-eventos/${eventoId}/`, { headers }),
          fetch(`${API_BASE_URL}/crear-eventos/${eventoId}/listado-invitacions/`, { headers }),
        ]);

        if (!respostaEvento.ok || !respostaReservas.ok) {
          throw new Error("Non se puideron cargar os datos das vendas.");
        }

        const [datosEvento, datosReservas] = await Promise.all([
          respostaEvento.json() as Promise<EventoGrafico>,
          respostaReservas.json() as Promise<{ invitacions?: ReservaGrafico[] }>,
        ]);

        if (!datosEvento.data_creacion || !Array.isArray(datosReservas.invitacions)) {
          throw new Error("Os datos recibidos para a gráfica non son válidos.");
        }

        if (cancelado) return;
        setEvento(datosEvento);
        setReservas(datosReservas.invitacions);
      } catch (e) {
        if (cancelado) return;
        setErro(e instanceof Error ? e.message : "Erro ao cargar os datos das vendas.");
      } finally {
        if (!cancelado) setCargando(false);
      }
    };

    cargarDatos();
    return () => {
      cancelado = true;
    };
  }, [eventoId]);

  const vendasDiarias = useMemo(() => {
    if (!evento?.data_creacion) return [];
    const dataInicio = new Date(evento.data_creacion);
    if (Number.isNaN(dataInicio.getTime())) return [];

    const inicio = new Date(dataInicio.getFullYear(), dataInicio.getMonth(), dataInicio.getDate());
    const dataFin = evento.taquilla_pechada && evento.data_peche_taquilla
      ? new Date(evento.data_peche_taquilla)
      : new Date();
    if (Number.isNaN(dataFin.getTime())) return [];
    const fin = new Date(dataFin.getFullYear(), dataFin.getMonth(), dataFin.getDate());
    if (fin < inicio) fin.setTime(inicio.getTime());

    const vendasPorData = new Map<string, number>();
    reservas.forEach((reserva) => {
      if (reserva.tipo_reserva !== "venta" || reserva.estado !== "confirmado" || !reserva.data_creacion) return;
      const dataVenda = new Date(reserva.data_creacion);
      if (Number.isNaN(dataVenda.getTime())) return;
      const chave = claveData(dataVenda);
      vendasPorData.set(chave, (vendasPorData.get(chave) || 0) + 1);
    });

    const resultado: VendaDiaria[] = [];
    for (const data = new Date(inicio); data <= fin; data.setDate(data.getDate() + 1)) {
      resultado.push({
        data: new Date(data),
        cantidade: vendasPorData.get(claveData(data)) || 0,
      });
    }
    return resultado;
  }, [evento, reservas]);

  const grafico = useMemo(() => {
    const height = 240;
    const left = 58;
    const right = 20;
    const width = Math.max(1050, vendasDiarias.length * 22 + left + right);
    const top = 16;
    const bottom = 54;
    const plotWidth = width - left - right;
    const plotHeight = height - top - bottom;
    const maxVendas = Math.max(1, ...vendasDiarias.map((venda) => venda.cantidade));
    const x = (index: number) =>
      left + (vendasDiarias.length > 1 ? index / (vendasDiarias.length - 1) : 0.5) * plotWidth;
    const y = (cantidade: number) => top + plotHeight - (cantidade / maxVendas) * plotHeight;
    const ticksY = [...new Set([0, Math.round(maxVendas / 2), maxVendas])].filter((tick) => tick !== 0);
    const meses: { ano: number; mes: number; inicio: number; fin: number }[] = [];

    vendasDiarias.forEach((venda, index) => {
      const ano = venda.data.getFullYear();
      const mes = venda.data.getMonth();
      const ultimo = meses[meses.length - 1];
      if (ultimo && ultimo.ano === ano && ultimo.mes === mes) {
        ultimo.fin = index;
      } else {
        meses.push({ ano, mes, inicio: index, fin: index });
      }
    });

    const segmentos = meses.map((mes, index) => {
      const inicio = mes.inicio > 0 ? mes.inicio - 1 : mes.inicio;
      const puntos = vendasDiarias
        .slice(inicio, mes.fin + 1)
        .map((venda, puntoIndex) => `${x(inicio + puntoIndex)} ${y(venda.cantidade)}`);
      const liña = `M ${puntos.join(" L ")}`;
      const area = `M ${x(inicio)} ${height - bottom} L ${puntos.join(" L ")} L ${x(mes.fin)} ${height - bottom} Z`;

      return {
        ...mes,
        cor: coresMes[index % coresMes.length],
        liña,
        area,
      };
    });

    const coresPorDia = vendasDiarias.map((_, index) =>
      segmentos.find((segmento) => index >= segmento.inicio && index <= segmento.fin)?.cor || coresMes[0]
    );

    return { width, height, left, right, top, bottom, plotWidth, plotHeight, x, y, ticksY, segmentos, coresPorDia };
  }, [vendasDiarias]);

  if (cargando) return <p className="text-muted mb-3">Cargando gráfica de vendas...</p>;
  if (erro) return <div className="alert alert-danger mb-3" role="alert">{erro}</div>;
  if (!evento) return null;
  if (vendasDiarias.length === 0) {
    return <>
      <p className="text-muted mb-3">Non hai datos dispoñibles para a gráfica de vendas.</p>
      <GraficoRespostas evento={evento} reservas={reservas} />
    </>;
  }

  const vendaHover = puntoHover === null ? null : vendasDiarias[puntoHover];
  const anchoTooltip = 176;
  const altoTooltip = 44;
  const tooltipX = vendaHover && puntoHover !== null
    ? Math.min(
      Math.max(grafico.x(puntoHover) - anchoTooltip / 2, grafico.left),
      grafico.width - grafico.right - anchoTooltip
    )
    : 0;
  const posicionYHover = vendaHover ? grafico.y(vendaHover.cantidade) : 0;
  const tooltipY = vendaHover
    ? posicionYHover - altoTooltip - 10 >= grafico.top
      ? posicionYHover - altoTooltip - 10
      : posicionYHover + 10
    : 0;

  return (
    <div className="mb-3">
      <h6 className="mb-1">
        <FaChartLine
          aria-hidden="true"
          className="me-1"
          style={{ color: "#ff0093", fontSize: "1.2em", verticalAlign: "middle" }}
        />
        <strong>Entradas vendidas por día</strong>
      </h6>
      <div style={{ width: "calc(100% + 32px)", marginLeft: "-16px", overflowX: "auto" }}>
        <svg
          viewBox={`0 0 ${grafico.width} ${grafico.height}`}
          preserveAspectRatio="none"
          role="img"
          aria-label="Gráfica diaria de entradas vendidas"
          style={{
            display: "block",
            width: "100%",
            minWidth: `${grafico.width}px`,
            height: `${grafico.height}px`,
            maxWidth: "none",
          }}
        >
        {grafico.ticksY.map((tick) => {
          const posicionY = grafico.y(tick);
          return (
            <g key={tick}>
              <line
                x1={grafico.left}
                y1={posicionY}
                x2={grafico.width - grafico.right}
                y2={posicionY}
                stroke="#f3e5ed"
              />
              <text x={grafico.left - 10} y={posicionY + 4} textAnchor="end" fontSize="11" fill="#7a6a73">{tick}</text>
            </g>
          );
        })}
        <line x1={grafico.left} y1={grafico.top} x2={grafico.left} y2={grafico.height - grafico.bottom} stroke="#d7c6ce" />
        <line x1={grafico.left} y1={grafico.height - grafico.bottom} x2={grafico.width - grafico.right} y2={grafico.height - grafico.bottom} stroke="#d7c6ce" />
        {grafico.segmentos.map((segmento) => (
          <path
            key={`area-${segmento.ano}-${segmento.mes}`}
            d={segmento.area}
            fill={segmento.cor}
            fillOpacity="0.16"
          />
        ))}
        {grafico.segmentos.map((segmento) => (
          <path
            key={`liña-${segmento.ano}-${segmento.mes}`}
            d={segmento.liña}
            fill="none"
            stroke={segmento.cor}
            strokeWidth="2.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        ))}
        {vendasDiarias.map((venda, index) => (
          <g key={`punto-${claveData(venda.data)}`}>
            <circle
              cx={grafico.x(index)}
              cy={grafico.y(venda.cantidade)}
              r="2.5"
              fill={grafico.coresPorDia[index]}
              pointerEvents="none"
            />
            <circle
              cx={grafico.x(index)}
              cy={grafico.y(venda.cantidade)}
              r="7"
              fill="transparent"
              style={{ cursor: "pointer" }}
              tabIndex={0}
              role="button"
              aria-label={`${formatoDataTooltip.format(venda.data)}: ${venda.cantidade} ${venda.cantidade === 1 ? "entrada vendida" : "entradas vendidas"}`}
              onMouseEnter={() => setPuntoHover(index)}
              onMouseLeave={() => setPuntoHover(null)}
              onFocus={() => setPuntoHover(index)}
              onBlur={() => setPuntoHover(null)}
            />
          </g>
        ))}
        {vendasDiarias.map((venda, index) => (
            <text
              key={`dia-${claveData(venda.data)}`}
              x={grafico.x(index)}
              y={grafico.height - grafico.bottom + 14}
              textAnchor="middle"
              fontSize="10"
              fill="#7a6a73"
            >
              {venda.data.getDate()}
            </text>
        ))}
        {grafico.segmentos.map((mes) => {
          const centro = grafico.x((mes.inicio + mes.fin) / 2);
          const etiquetaMes = mesesAbreviados[mes.mes];
          return (
            <text
              key={`${mes.ano}-${mes.mes}`}
              x={centro}
              y={grafico.height - 6}
              textAnchor="middle"
              fontSize="11"
              fontWeight="600"
              fill={mes.cor}
            >
              {etiquetaMes}
            </text>
          );
        })}
        {vendaHover && puntoHover !== null && (
          <g pointerEvents="none">
            <rect
              x={tooltipX}
              y={tooltipY}
              width={anchoTooltip}
              height={altoTooltip}
              rx="7"
              fill="#fff"
              stroke={grafico.coresPorDia[puntoHover]}
              strokeWidth="1.5"
            />
            <text x={tooltipX + 10} y={tooltipY + 17} fontSize="11" fill="#7a6a73">
              {formatoDataTooltip.format(vendaHover.data)}
            </text>
            <text x={tooltipX + 10} y={tooltipY + 34} fontSize="12" fontWeight="600" fill="#343a40">
              {vendaHover.cantidade} {vendaHover.cantidade === 1 ? "entrada vendida" : "entradas vendidas"}
            </text>
          </g>
        )}
        </svg>
      </div>
      <GraficoRespostas evento={evento} reservas={reservas} />
    </div>
  );
}

export default function ReservaSinPlano({
  eventoId,
  evento,
  onEntradasUpdate,
  botaoEstilo = "reserva-entrada-btn",
  botaoTexto = "Gardar Invitacións",
  checkboxVerde = false,
  procedimientoCobro = null,
}: ReservaSinPlanoProps) {
  const [cantidadeReservar, setCantidadeReservar] = useState<number>(0);
  const [nomearTodas, setNomearTodas] = useState(false);
  const [nomesInvitacions, setNomesInvitacions] = useState<string[]>([]);
  const [emailsInvitacions, setEmailsInvitacions] = useState<string[]>([]);
  const [respostas, setRespostas] = useState(respostasIniciais);
  const [gardando, setGardando] = useState(false);
  const [cargando, setCargando] = useState(true);
  const [erro, setErro] = useState<string | null>(null);
  const [mensaxeOk, setMensaxeOk] = useState<string | null>(null);

  useEffect(() => {
    const cargarInvitacions = async () => {
      setCargando(true);
      try {
        const token = getAccessToken();
        const resp = await fetch(`${API_BASE_URL}/crear-eventos/${eventoId}/invitacions-sen-plano/`, {
          headers: {
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
          },
        });

        if (!resp.ok) {
          throw new Error("Non se puideron cargar as invitacións");
        }

        await resp.json();
      } catch (e: any) {
        setErro(e.message || "Erro ao cargar invitacións");
      } finally {
        setCargando(false);
      }
    };

    cargarInvitacions();
  }, [eventoId]);

  useEffect(() => {
    if (!nomearTodas) return;
    setNomesInvitacions((prev) => {
      const trimmed = prev.slice(0, cantidadeReservar);
      while (trimmed.length < cantidadeReservar) {
        trimmed.push("");
      }
      return trimmed;
    });
    setEmailsInvitacions((prev) => {
      const trimmed = prev.slice(0, cantidadeReservar);
      while (trimmed.length < cantidadeReservar) {
        trimmed.push("");
      }
      return trimmed;
    });
  }, [cantidadeReservar, nomearTodas]);

  useEffect(() => {
    if (cantidadeReservar === 0 && nomearTodas) {
      setNomearTodas(false);
    }
  }, [cantidadeReservar, nomearTodas]);

  useEffect(() => {
    if (mensaxeOk) {
      const timer = setTimeout(() => {
        setMensaxeOk(null);
      }, 10000);
      return () => clearTimeout(timer);
    }
  }, [mensaxeOk]);

  useEffect(() => {
    if (erro) {
      const timer = setTimeout(() => {
        setErro(null);
      }, 6000);
      return () => clearTimeout(timer);
    }
  }, [erro]);

  const handleCantidadeChange = (value: string) => {
    const parsed = Number.parseInt(value, 10);
    const normalizada = Number.isNaN(parsed) ? 0 : Math.max(0, parsed);
    setCantidadeReservar(normalizada);
    setRespostas(prev => ({
      resposta1: prev.resposta1.slice(0, normalizada),
      resposta2: prev.resposta2.slice(0, normalizada),
    }));
  };

  const handleNomeInvitacionChange = (idx: number, value: string) => {
    setNomesInvitacions((prev) => {
      const next = [...prev];
      next[idx] = value;
      return next;
    });
  };

  const handleEmailInvitacionChange = (idx: number, value: string) => {
    setEmailsInvitacions((prev) => {
      const next = [...prev];
      next[idx] = value;
      return next;
    });
  };

  const limparFormulario = () => {
    setCantidadeReservar(0);
    setNomesInvitacions([]);
    setEmailsInvitacions([]);
    setNomearTodas(false);
    setRespostas(respostasIniciais());
  };

  const gardarReserva = async () => {
    setErro(null);
    setMensaxeOk(null);

    if (cantidadeReservar <= 0) {
      setErro("Indica cantas invitacións queres reservar.");
      return;
    }

    const emailsParaGardar = nomearTodas
      ? emailsInvitacions.slice(0, cantidadeReservar)
      : [];
    if (emailsParaGardar.some((email) => email.trim() && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim()))) {
      setErro("Introduce un email válido para cada invitado.");
      return;
    }

    setGardando(true);
    try {
      const token = getAccessToken();
      const nomesParaGardar = nomearTodas
        ? nomesInvitacions.slice(0, cantidadeReservar)
        : [];

      const resp = await fetch(`${API_BASE_URL}/crear-eventos/${eventoId}/invitacions-sen-plano/`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({
          cantidade: cantidadeReservar,
          nomes: nomesParaGardar,
          emails: emailsParaGardar,
          ...Object.fromEntries(([1, 2] as const).map(numero => {
            const key = `resposta${numero}` as const;
            return [key, evento[`pregunta${numero}`]
              ? Array.from({ length: cantidadeReservar }, (_, i) => respostas[key][i] ?? "")
              : []];
          })),
        }),
      });

      if (!resp.ok) {
        const data = await resp.json().catch(() => null);
        throw new Error(data?.detail || data?.error || "Non se puideron gardar as entradas reservadas.");
      }

      const data = await resp.json();
      const emailsFallidos: string[] = Array.isArray(data.emails_fallidos) ? data.emails_fallidos : [];
      const enviouEmails = emailsParaGardar.some((email) => email.trim());
      let mensaxe = emailsFallidos.length
        ? "Invitacións gardadas."
        : enviouEmails
          ? "Invitacións gardadas e enviadas por email."
          : "Invitacións gardadas.";
      if (procedimientoCobro) {
        mensaxe += ` ${procedimientoCobro}`;
      }
      setMensaxeOk(mensaxe);
      if (emailsFallidos.length) {
        setErro(`As invitacións gardáronse, pero non se puideron enviar a: ${emailsFallidos.join(", ")}.`);
      }
      limparFormulario();
      onEntradasUpdate?.();
    } catch (e: any) {
      setErro(e.message || "Produciuse un erro ao gardar as invitacións.");
    } finally {
      setGardando(false);
    }
  };

  return (
    <div className="border rounded p-3 mt-2 mb-2" style={{ backgroundColor: "#fff" }}>
      <h5 className="mb-3"><strong>Invitacións</strong></h5>

      {cargando && <p className="text-muted">Cargando invitacións...</p>}

      <div className="mb-3" style={{ maxWidth: "400px" }}>
        <label htmlFor="cantidade-reserva" className="form-label">
          Cantas invitacións queres reservar?
        </label>
        <input
          id="cantidade-reserva"
          type="number"
          min={0}
          value={cantidadeReservar > 0 ? cantidadeReservar : ""}
          onChange={(e) => handleCantidadeChange(e.target.value)}
          className="form-control"
          placeholder="Introduce o número de entradas a reservar"
        />
      </div>

      {cantidadeReservar > 0 && (
        <div className="form-check mb-3">
          <input
            id="nomear-todas"
            type="checkbox"
            className={checkboxVerde ? "form-check-input checkbox-verde" : "form-check-input"}
            checked={nomearTodas}
            onChange={(e) => setNomearTodas(e.target.checked)}
          />
          <label htmlFor="nomear-todas" className="form-check-label">
            Quero nomear e enviar as invitacións
          </label>
        </div>
      )}

      {nomearTodas && cantidadeReservar > 0 && (
        <div className="mb-3">
          <div className="d-grid" style={{ gap: "8px" }}>
            {Array.from({ length: cantidadeReservar }).map((_, idx) => (
              <div key={`invitacion-${idx}`} className="d-flex flex-column flex-md-row gap-2">
                <input
                  type="text"
                  className="form-control flex-fill"
                  placeholder={`Nome invitación ${idx + 1}`}
                  value={nomesInvitacions[idx] || ""}
                  onChange={(e) => handleNomeInvitacionChange(idx, e.target.value)}
                />
                <input
                  type="email"
                  className="form-control flex-fill"
                  placeholder={`Email invitado ${idx + 1}`}
                  value={emailsInvitacions[idx] || ""}
                  onChange={(e) => handleEmailInvitacionChange(idx, e.target.value)}
                />
              </div>
            ))}
          </div>
          <p className="text-muted mt-2 mb-0">*Se introduces o email enviaráselle a invitación ao correo.</p>
        </div>
      )}

      {cantidadeReservar > 0 && (evento.pregunta1 || evento.pregunta2) && (
        <PreguntasReserva
          evento={evento}
          respostas={respostas}
          cantidade={cantidadeReservar}
          onChange={setRespostas}
          textoLibrePorEntrada
          etiquetaEntrada="invitación"
          agruparPorEntrada
        />
      )}

      <div className="d-flex justify-content-start">
        <button
          type="button"
          className={botaoEstilo}
          onClick={gardarReserva}
          disabled={gardando}
        >
          {gardando ? "Gardando..." : botaoTexto}
        </button>
      </div>

      {erro && (
        <div style={{ color: "#ff0093", fontWeight: "bold", marginTop: "12px" }}>
          {erro}
        </div>
      )}

      {mensaxeOk && (
        <div className="mt-3 p-3" style={{
          borderLeft: "4px solid #28a745",
          borderRadius: "4px",
          color: "#155724"
        }}>
          <div style={{ fontWeight: "bold", marginBottom: procedimientoCobro ? "8px" : "0" }}>
            ✓ Invitacións gardadas e enviadas
          </div>
          {procedimientoCobro && (
            <div style={{ marginTop: "8px", paddingTop: "8px", color: "#ff0093", fontWeight: "bold" }}>
              <strong>Procedemento de cobro:</strong>
              <div style={{ marginTop: "4px" }}>{procedimientoCobro}</div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
