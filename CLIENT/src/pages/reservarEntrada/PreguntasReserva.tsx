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

export function faltanRespostas(evento: PreguntasEvento, respostas: RespostasReserva, cantidade: number): boolean {
  return ([1, 2] as const).some(numero => {
    const key = `resposta${numero}` as const;
    if (!evento[`pregunta${numero}`]) return false;
    if (evento[key].length === 0) return !respostas[key][0]?.trim();
    return Array.from({ length: cantidade }, (_, i) => respostas[key][i])
      .some(resposta => !resposta?.trim());
  });
}

export default function PreguntasReserva({ evento, respostas, cantidade, onChange }: {
  evento: PreguntasEvento;
  respostas: RespostasReserva;
  cantidade: number;
  onChange: (respostas: RespostasReserva) => void;
}) {
  return (
    <>
      {([1, 2] as const).map(numero => {
        const pregunta = evento[`pregunta${numero}`];
        const key = `resposta${numero}` as const;
        if (!pregunta) return null;
        if (evento[key].length === 0) return (
          <fieldset key={numero} className="mb-3">
            <legend className="fs-6 fw-bold">
              <IconoPreguntas />
              {pregunta}
            </legend>
            <textarea
              className="form-control"
              aria-label={pregunta}
              value={respostas[key][0] ?? ""}
              onChange={e => onChange({ ...respostas, [key]: [e.target.value] })}
            />
          </fieldset>
        );
        return Array.from({ length: cantidade }, (_, entrada) => (
          <fieldset key={`${numero}-${entrada}`} className="mb-3">
            <legend className="fs-6 fw-bold">
              <IconoPreguntas />
              {pregunta}{cantidade > 1 ? ` (entrada ${entrada + 1})` : ""}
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
      })}
    </>
  );
}

