import { FaChartBar } from "react-icons/fa";

interface PreguntasEvento {
  pregunta1: string;
  resposta1: string[];
  pregunta2: string;
  resposta2: string[];
}

interface ReservaRespostas extends PreguntasEvento {
  estado: string;
}

export default function GraficoRespostas({ evento, reservas }: {
  evento: PreguntasEvento;
  reservas: ReservaRespostas[];
}) {
  const preguntas = ([1, 2] as const).flatMap(numero => {
    const pregunta = evento[`pregunta${numero}`];
    const opcions = evento[`resposta${numero}`];
    if (!pregunta || !Array.isArray(opcions) || opcions.length === 0) return [];

    const cantidades = opcions.map(opcion => ({
      opcion,
      cantidade: reservas.filter(reserva =>
        reserva.estado === "confirmado" &&
        reserva[`pregunta${numero}`] === pregunta &&
        Array.isArray(reserva[`resposta${numero}`]) &&
        reserva[`resposta${numero}`].includes(opcion)
      ).length,
    }));
    return [{ numero, pregunta, cantidades }];
  });

  if (preguntas.length === 0) return null;

  return (
    <section className="mb-3" aria-label="Respostas ás preguntas">
      <h6 className="mb-1">
        <FaChartBar aria-hidden="true" className="me-1" style={{ color: "#ff0093" }} />
        <strong>Respostas ás preguntas</strong>
      </h6>
      <p className="text-muted small mb-3">
        Reservas confirmadas. Móstranse as respostas que coinciden coas preguntas e opcións actuais.
      </p>
      {preguntas.map(({ numero, pregunta, cantidades }) => {
        const maximo = Math.max(1, ...cantidades.map(item => item.cantidade));
        const resumo = cantidades.map(item => `${item.opcion}: ${item.cantidade}`).join(", ");
        return (
          <div key={numero} className="mb-4">
            <h6>{pregunta}</h6>
            <div style={{ overflowX: "auto" }}>
              <div role="img" aria-label={`${pregunta}. ${resumo}`} style={{ minWidth: `${Math.max(300, cantidades.length * 120 + 40)}px` }}>
                <div style={{ display: "flex", height: 174 }}>
                  <div aria-hidden="true" style={{ width: 40, display: "flex", flexDirection: "column", justifyContent: "space-between", alignItems: "end", padding: "24px 8px 0 0", color: "#7a6a73", fontSize: 12 }}>
                    <span>{maximo}</span><span>0</span>
                  </div>
                  <div style={{ flex: 1, paddingTop: 24 }}>
                    <div style={{ display: "flex", height: 150, borderLeft: "1px solid #d7c6ce", borderBottom: "1px solid #d7c6ce" }}>
                      {cantidades.map(({ opcion, cantidade }) => (
                        <div key={opcion} style={{ flex: 1, height: "100%", position: "relative", display: "flex", justifyContent: "center", alignItems: "end" }}>
                          <strong style={{ position: "absolute", bottom: `calc(${cantidade / maximo * 100}% + 2px)`, fontSize: 12 }}>{cantidade}</strong>
                          <div style={{ width: "50%", maxWidth: 64, height: `${cantidade / maximo * 100}%`, background: "#adb5bd", borderRadius: "4px 4px 0 0" }} />
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
                <div aria-hidden="true" style={{ display: "flex", paddingLeft: 40 }}>
                  {cantidades.map(({ opcion }) => (
                    <div key={opcion} style={{ flex: 1, textAlign: "center", padding: "6px 8px", overflowWrap: "anywhere", fontSize: 12 }}>
                      {opcion}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        );
      })}
    </section>
  );
}
