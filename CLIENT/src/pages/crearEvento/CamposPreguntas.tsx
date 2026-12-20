import { Button, Form } from "react-bootstrap";
import type { Dispatch, SetStateAction } from "react";
import type { Evento } from "./0ElementoPadre";

export type PreguntasForm = Pick<Evento,
  "pregunta1" | "resposta1" | "tipoResposta1" |
  "pregunta2" | "resposta2" | "tipoResposta2" | "mostrarPregunta2"
>;

export function validarPreguntas(evento: PreguntasForm): string {
  for (const numero of [1, 2] as const) {
    const pregunta = evento[`pregunta${numero}`].trim();
    const opcions = evento[`resposta${numero}`].map(r => r.trim()).filter(Boolean);
    if (evento[`tipoResposta${numero}`] === "libre") continue;
    if (Boolean(pregunta) !== Boolean(opcions.length)) {
      return `Na pregunta ${numero}, introduce unha pregunta e polo menos unha opción, ou deixa todo baleiro.`;
    }
    if (new Set(opcions).size !== opcions.length) {
      return `As opcións da pregunta ${numero} non poden estar repetidas.`;
    }
  }
  return "";
}

export function serializarPreguntas(evento: PreguntasForm) {
  const opcions = (numero: 1 | 2) => evento[`tipoResposta${numero}`] === "opciones"
    ? evento[`resposta${numero}`].map(r => r.trim()).filter(Boolean)
    : [];
  return {
    pregunta1: evento.pregunta1.trim(),
    resposta1: opcions(1),
    pregunta2: evento.pregunta2.trim(),
    resposta2: opcions(2),
  };
}

export function inicializarPreguntas(evento: {
  pregunta1?: string;
  resposta1?: string[];
  pregunta2?: string;
  resposta2?: string[];
}): PreguntasForm {
  const respostas1 = evento.resposta1 ?? [];
  const respostas2 = evento.resposta2 ?? [];
  const completar = (respostas: string[]) => {
    const resultado = [...respostas];
    while (resultado.length < 2) resultado.push("");
    return resultado;
  };
  return {
    pregunta1: evento.pregunta1 ?? "",
    resposta1: completar(respostas1),
    tipoResposta1: respostas1.length ? "opciones" : "libre",
    pregunta2: evento.pregunta2 ?? "",
    resposta2: completar(respostas2),
    tipoResposta2: respostas2.length ? "opciones" : "libre",
    mostrarPregunta2: Boolean(evento.pregunta2 || respostas2.length),
  };
}

export default function CamposPreguntas<T extends PreguntasForm>({ evento, setEvento, onRemoveQuestion }: {
  evento: T;
  setEvento: Dispatch<SetStateAction<T>>;
  onRemoveQuestion?: () => void;
}) {
  return (
    <>
      {([1, 2] as const).map(numero => {
        if (numero === 2 && !evento.mostrarPregunta2) return null;
        const preguntaKey = `pregunta${numero}` as const;
        const respostaKey = `resposta${numero}` as const;
        const tipoKey = `tipoResposta${numero}` as const;
        return (
          <fieldset key={numero} className="mb-4">
            <Form.Label htmlFor={preguntaKey} className="fw-bold">Pregunta {numero}</Form.Label>
            <Form.Control id={preguntaKey} value={evento[preguntaKey]} onChange={e => setEvento(prev => ({ ...prev, [preguntaKey]: e.target.value }))} placeholder="Escriba a súa pregunta" />
            <Form.Check
              className="mt-2"
              type="radio"
              id={`${tipoKey}-libre`}
              name={tipoKey}
              label="Resposta libre"
              checked={evento[tipoKey] === "libre"}
              onChange={() => setEvento(prev => ({ ...prev, [tipoKey]: "libre" }))}
            />
            <Form.Check
              type="radio"
              id={`${tipoKey}-opciones`}
              name={tipoKey}
              label="Resposta pechada (selecciona as opcións)"
              checked={evento[tipoKey] === "opciones"}
              onChange={() => setEvento(prev => ({ ...prev, [tipoKey]: "opciones" }))}
            />
            {evento[tipoKey] === "opciones" && <>
              {evento[respostaKey].map((opcion, indice) => (
                <div className="d-flex align-items-center gap-2 mt-2" key={indice}>
                  <Form.Label htmlFor={`${respostaKey}-${indice}`} className="mb-0">
                  </Form.Label>
                  <Form.Control
                    id={`${respostaKey}-${indice}`}
                    aria-label={`Opción ${indice + 1} da pregunta ${numero}`}
                    placeholder={`Resposta ${indice + 1}`}
                    value={opcion}
                    onChange={e => setEvento(prev => ({
                      ...prev,
                      [respostaKey]: prev[respostaKey].map((r, i) => i === indice ? e.target.value : r),
                    }))}
                  />
                  {indice >= 2 && (
                    <Button variant="outline-secondary" type="button" aria-label={`Eliminar opción ${indice + 1} da pregunta ${numero}`}
                      onClick={() => setEvento(prev => ({ ...prev, [respostaKey]: prev[respostaKey].filter((_, i) => i !== indice) }))}>
                      Eliminar
                    </Button>
                  )}
                </div>
              ))}
              <Button variant="outline-secondary" type="button" className="boton-avance pregunta-btn-secundario mt-2 ms-2"
                onClick={() => setEvento(prev => ({ ...prev, [respostaKey]: [...prev[respostaKey], ""] }))}>
                + Engadir resposta
              </Button>
            </>}
            {numero === 2 && (
              <div className="mt-3">
                <Button variant="outline-secondary" type="button" className="boton-avance pregunta-btn-secundario" onClick={() => {
                  setEvento(prev => ({
                    ...prev,
                    mostrarPregunta2: false,
                    pregunta2: "",
                    resposta2: ["", ""],
                    tipoResposta2: "libre",
                  }));
                  onRemoveQuestion?.();
                }}>
                  Eliminar Pregunta 2
                </Button>
              </div>
            )}
          </fieldset>
        );
      })}
      {!evento.mostrarPregunta2 && (
        <Button variant="outline-secondary" type="button" className="boton-avance mb-4"
          onClick={() => setEvento(prev => ({ ...prev, mostrarPregunta2: true }))}>
          Engadir Pregunta 2
        </Button>
      )}
    </>
  );
}
