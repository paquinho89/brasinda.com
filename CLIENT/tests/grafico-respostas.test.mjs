import { after, test } from "node:test";
import assert from "node:assert/strict";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer } from "vite";

const server = await createServer({ server: { middlewareMode: true }, appType: "custom" });
after(() => server.close());
const { default: GraficoRespostas } = await server.ssrLoadModule(
  "/src/pages/panelOrganizador/componentes/GraficoRespostas.tsx"
);
const evento = {
  pregunta1: "Talla?",
  resposta1: ["S", "M", "L"],
  pregunta2: "Comentario?",
  resposta2: [],
};
const reserva = (estado, pregunta1, resposta1) => ({
  estado, pregunta1, resposta1, pregunta2: "Comentario?", resposta2: ["S"],
});

test("conta só respostas confirmadas coincidentes e inclúe opcións sen respostas", () => {
  const reservas = [
    reserva("confirmado", "Talla?", ["S"]),
    reserva("confirmado", "Talla?", ["S", "S"]),
    reserva("confirmado", "Talla?", ["M"]),
    reserva("temporal", "Talla?", ["L"]),
    reserva("cancelado", "Talla?", ["L"]),
    reserva("confirmado", "Pregunta anterior?", ["L"]),
    reserva("confirmado", "Talla?", ["Opción antiga"]),
  ];
  const html = renderToStaticMarkup(createElement(GraficoRespostas, { evento, reservas }));
  assert.match(html, /aria-label="Talla\?\. S: 2, M: 1, L: 0"/);
  assert.doesNotMatch(html, /Comentario\?/);
  assert.doesNotMatch(html, /Opción antiga/);
});

test("non amosa gráfico sen preguntas pechadas e debuxa unha gráfica por pregunta pechada", () => {
  const senPechadas = { ...evento, resposta1: [] };
  assert.equal(renderToStaticMarkup(createElement(GraficoRespostas, { evento: senPechadas, reservas: [] })), "");
  const duasPechadas = { ...evento, resposta2: ["Si", "Non"] };
  const html = renderToStaticMarkup(createElement(GraficoRespostas, { evento: duasPechadas, reservas: [] }));
  assert.match(html, /aria-label="Talla\?\. S: 0, M: 0, L: 0"/);
  assert.match(html, /aria-label="Comentario\?\. Si: 0, Non: 0"/);
});
