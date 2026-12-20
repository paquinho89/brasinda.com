import { test } from "node:test";
import assert from "node:assert/strict";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { createServer } from "vite";
import { calcularPrezo } from "../src/utils/prezos.ts";

test("calcula os gastos sobre o prezo coa taxa de IVE seleccionada", () => {
  for (const [ive, subtotal, gastos, pvp] of [
    [0, 100, 6.05, 106.05],
    [0.10, 110, 6.655, 116.655],
    [0.21, 121, 7.3205, 128.3205],
  ]) {
    for (const asumeOrganizador of [false, true]) {
      const resultado = calcularPrezo(100, ive, asumeOrganizador);
      assert.ok(Math.abs(resultado.gastosTotais - gastos) < 1e-9);
      assert.ok(Math.abs(resultado.prezoVenta - (asumeOrganizador ? subtotal : pvp)) < 1e-9);
      assert.ok(Math.abs(resultado.recibe - (asumeOrganizador ? subtotal - gastos : subtotal)) < 1e-9);
    }
  }
});

test("a axuda do IVE aparece inicialmente pechada e contén os dous grupos de actividades", async () => {
  const server = await createServer({
    server: { middlewareMode: true, hmr: false }, optimizeDeps: { noDiscovery: true }, appType: "custom",
  });
  try {
    const { AxudaIve } = await server.ssrLoadModule("/src/pages/crearEvento/8Prezo.tsx");
    const html = renderToStaticMarkup(createElement(AxudaIve));
    assert.match(html, /<details(?:\s[^>]*)?>/);
    assert.doesNotMatch(html, /<details[^>]*\sopen(?:[=\s>])/);
    assert.match(html, /<summary[^>]*><svg[^>]*aria-hidden="true"[^>]*>.*<\/svg>Tes dúbidas sobre que IVE aplicar\?<\/summary>/);
    assert.match(html, /<button[^>]*type="button"[^>]*aria-label="Pechar información do IVE"/);
    assert.match(html, /IVE reducido \(10%\)/);
    assert.match(html, /IVE normal \(21%\)/);
    assert.equal((html.match(/<li>/g) ?? []).length, 9);
  } finally {
    await server.close();
  }
});
