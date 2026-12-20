import { after, test } from "node:test";
import assert from "node:assert/strict";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer } from "vite";

const server = await createServer({ server: { middlewareMode: true }, appType: "custom" });
after(() => server.close());
const { default: PreguntasReserva, faltanRespostas } = await server.ssrLoadModule(
  "/src/pages/reservarEntrada/PreguntasReserva.tsx"
);
const evento = {
  pregunta1: "Que talla precisas?",
  resposta1: ["S", "M"],
  pregunta2: "Algo máis?",
  resposta2: [],
};

test("amosa unha pregunta pechada por entrada e unha soa pregunta libre", () => {
  const respostas = { resposta1: ["S", "M", "S", "M", "S"], resposta2: ["Nota"] };
  const html = renderToStaticMarkup(createElement(PreguntasReserva, {
    evento, respostas, cantidade: 5, onChange() {},
  }));
  assert.equal((html.match(/<fieldset/g) ?? []).length, 6);
  assert.equal((html.match(/type="radio"/g) ?? []).length, 10);
  assert.equal((html.match(/<textarea/g) ?? []).length, 1);
  for (let i = 1; i <= 5; i++) {
    assert.match(html, new RegExp(`entrada ${i}\\)`));
    assert.equal((html.match(new RegExp(`name="pregunta-1-entrada-${i - 1}"`, "g")) ?? []).length, 2);
  }
  assert.equal(faltanRespostas(evento, respostas, 5), false);
  assert.equal(faltanRespostas(evento, { ...respostas, resposta1: ["S", "M", "", "M", "S"] }, 5), true);
  assert.equal(faltanRespostas(evento, { ...respostas, resposta2: [" "] }, 5), true);
});

test("unha entrada non leva número e cada grupo permite unha soa opción", () => {
  let actualizadas;
  const respostas = { resposta1: ["S"], resposta2: ["Nota"] };
  const props = { evento, respostas, cantidade: 1, onChange: value => { actualizadas = value; } };
  const html = renderToStaticMarkup(createElement(PreguntasReserva, props));
  assert.doesNotMatch(html, /\(entrada 1\)/);
  const fieldset = PreguntasReserva(props).props.children[0][0];
  const opcions = fieldset.props.children[1];
  const radio = opcions[1].props.children[0];
  assert.equal(radio.props.type, "radio");
  assert.equal(opcions[0].props.children[0].props.name, radio.props.name);
  radio.props.onChange();
  assert.deepEqual(actualizadas, { resposta1: ["M"], resposta2: ["Nota"] });
});
