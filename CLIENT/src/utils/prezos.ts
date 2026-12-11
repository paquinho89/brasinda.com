export function calcularPrezo(base: number, iveRate: number, asumeOrganizador: boolean) {
  const ive = base * iveRate;
  const subtotal = base + ive;
  const gastosBase = subtotal * 0.05;
  const gastosIve = gastosBase * 0.21;
  const gastosTotais = gastosBase + gastosIve;

  return {
    ive,
    gastosBase,
    gastosIve,
    gastosTotais,
    prezoVenta: subtotal + (asumeOrganizador ? 0 : gastosTotais),
    recibe: subtotal - (asumeOrganizador ? gastosTotais : 0),
  };
}
