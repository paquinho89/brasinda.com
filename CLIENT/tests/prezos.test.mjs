import { test } from "node:test";
import assert from "node:assert/strict";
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
