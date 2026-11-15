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

export function faltanRespostas(evento: PreguntasEvento, respostas: RespostasReserva): boolean {
  return ([1, 2] as const).some(numero =>
    Boolean(evento[`pregunta${numero}`]) && !respostas[`resposta${numero}`].some(r => r.trim())
  );
}

export default function PreguntasReserva({ evento, respostas, onChange }: {
  evento: PreguntasEvento;
  respostas: RespostasReserva;
  onChange: (respostas: RespostasReserva) => void;
}) {
  return (
    <>
      {([1, 2] as const).map(numero => {
        const pregunta = evento[`pregunta${numero}`];
        const key = `resposta${numero}` as const;
        if (!pregunta) return null;
        return (
          <fieldset key={numero} className="mb-3">
            <legend className="fs-6 fw-bold">
              <IconoPreguntas />
              {pregunta}
            </legend>
            {evento[key].length === 0 ? (
              <textarea
                className="form-control"
                aria-label={pregunta}
                value={respostas[key][0] ?? ""}
                onChange={e => onChange({ ...respostas, [key]: [e.target.value] })}
              />
            ) : <>
            {evento[key].map((opcion, indice) => (
              <div className="form-check" key={indice}>
                <input
                  className="form-check-input"
                  type="checkbox"
                  id={`pregunta-${numero}-opcion-${indice}`}
                  checked={respostas[key].includes(opcion)}
                  onChange={e => onChange({
                    ...respostas,
                    [key]: e.target.checked ? [...respostas[key], opcion] : respostas[key].filter(r => r !== opcion),
                  })}
                />
                <label className="form-check-label" htmlFor={`pregunta-${numero}-opcion-${indice}`}>{opcion}</label>
              </div>
            ))}
            </>}
          </fieldset>
        );
      })}
    </>
  );
}

