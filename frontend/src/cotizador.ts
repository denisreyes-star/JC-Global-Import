import { ModalidadId, NEGOCIO } from "./config";

export type Resultado =
  | { estado: "vacio" }
  | { estado: "invalido"; mensaje: string }
  | { estado: "ok"; peso: number; pesoCobrado: number; minimoAplicado: boolean; tarifa: number; total: number };

export function formatUsd(valor: number): string {
  return `$${valor.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

/**
 * HU-11 · Cotizador: costo estimado = peso (lb) × tarifa por libra de la modalidad.
 * RN-04: el peso mínimo cobrable es de 1 lb; si el paquete pesa menos, se cobra como 1 lb.
 */
export function cotizar(pesoTexto: string, modalidadId: ModalidadId): Resultado {
  const texto = pesoTexto.trim().replace(",", ".");
  if (texto === "") return { estado: "vacio" };

  const peso = Number(texto);
  if (!Number.isFinite(peso) || peso <= 0 || peso > 100000) {
    return { estado: "invalido", mensaje: "Escribe un peso mayor a 0 libras, por ejemplo 12.5." };
  }
  const minimoAplicado = peso < NEGOCIO.pesoMinimoLb;
  const pesoCobrado = minimoAplicado ? NEGOCIO.pesoMinimoLb : peso;

  const modalidad = NEGOCIO.modalidades.find((m) => m.id === modalidadId);
  if (!modalidad) return { estado: "invalido", mensaje: "Elige una modalidad de envío." };

  const total = Math.round(pesoCobrado * modalidad.usdPorLibra * 100) / 100;
  return { estado: "ok", peso, pesoCobrado, minimoAplicado, tarifa: modalidad.usdPorLibra, total };
}
