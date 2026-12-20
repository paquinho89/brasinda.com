import IconoPreguntas from "../componentes/IconoPreguntas";

export interface PreguntasEvento {
  pregunta1: string;
  resposta1: string[];
  pregunta2: string;
  resposta2: string[];
}

export interface RespostasReserva {
  resposta1: string[];
  resposta2: string[];
}

export const respostasIniciais = (): RespostasReserva => ({ resposta1: [], resposta2: [] });

export function faltanRespostas(
  evento: PreguntasEvento, respostas: RespostasReserva, cantidade: number, textoLibrePorEntrada = false,
): boolean {
  return ([1, 2] as const).some(numero => {
    const key = `resposta${numero}` as const;
    if (!evento[`pregunta${numero}`]) return false;
    if (evento[key].length === 0 && !textoLibrePorEntrada) return !respostas[key][0]?.trim();
    return Array.from({ length: cantidade }, (_, i) => respostas[key][i])
      .some(resposta => !resposta?.trim());
  });
}

export default function PreguntasReserva({
  evento, respostas, cantidade, onChange, textoLibrePorEntrada = false, etiquetaEntrada = "entrada", agruparPorEntrada = false,
}: {
  evento: PreguntasEvento;
  respostas: RespostasReserva;
  cantidade: number;
  onChange: (respostas: RespostasReserva) => void;
  textoLibrePorEntrada?: boolean;
  etiquetaEntrada?: string;
  agruparPorEntrada?: boolean;
}) {
  const campos = ([1, 2] as const).map(numero => {
    const pregunta = evento[`pregunta${numero}`];
    const key = `resposta${numero}` as const;
    if (!pregunta) return null;
    if (evento[key].length === 0) return Array.from({ length: textoLibrePorEntrada ? cantidade : 1 }, (_, entrada) => (
      <fieldset key={`${numero}-${entrada}`} className="mb-3">
        <legend className="fs-6 fw-bold">
          <IconoPreguntas />
          {pregunta}{textoLibrePorEntrada && cantidade > 1 ? ` (${etiquetaEntrada} ${entrada + 1})` : ""}
        </legend>
        <textarea
          className="form-control"
          aria-label={`${pregunta}${textoLibrePorEntrada && cantidade > 1 ? ` (${etiquetaEntrada} ${entrada + 1})` : ""}`}
          value={respostas[key][entrada] ?? ""}
          onChange={e => {
            const seleccion = Array.from({ length: textoLibrePorEntrada ? cantidade : 1 }, (_, i) => respostas[key][i] ?? "");
            seleccion[entrada] = e.target.value;
            onChange({ ...respostas, [key]: seleccion });
          }}
        />
      </fieldset>
    ));
    return Array.from({ length: cantidade }, (_, entrada) => (
      <fieldset key={`${numero}-${entrada}`} className="mb-3">
        <legend className="fs-6 fw-bold">
          <IconoPreguntas />
          {pregunta}{cantidade > 1 ? ` (${etiquetaEntrada} ${entrada + 1})` : ""}
        </legend>
        {evento[key].map((opcion, indice) => (
          <div className="form-check" key={indice}>
            <input
              className="form-check-input"
              type="radio"
              name={`pregunta-${numero}-entrada-${entrada}`}
              id={`pregunta-${numero}-entrada-${entrada}-opcion-${indice}`}
              checked={respostas[key][entrada] === opcion}
              onChange={() => {
                const seleccion = Array.from({ length: cantidade }, (_, i) => respostas[key][i] ?? "");
                seleccion[entrada] = opcion;
                onChange({ ...respostas, [key]: seleccion });
              }}
            />
            <label className="form-check-label" htmlFor={`pregunta-${numero}-entrada-${entrada}-opcion-${indice}`}>{opcion}</label>
          </div>
        ))}
      </fieldset>
    ));
  });

  return <>{agruparPorEntrada
    ? Array.from({ length: cantidade }, (_, entrada) => campos.map(pregunta => pregunta?.[entrada] ?? null)).flat()
    : campos}</>;
}

