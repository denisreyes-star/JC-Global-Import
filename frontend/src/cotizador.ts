import { ModalidadId, NEGOCIO } from "./config";

export type Resultado =
  | { estado: "vacio" }
  | { estado: "invalido"; mensaje: string }
  | { estado: "minimo"; mensaje: string }
  | { estado: "ok"; peso: number; tarifa: number; total: number };

export function formatUsd(valor: number): string {
  return `$${valor.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

/**
 * HU-11 · Cotizador: costo estimado = peso (lb) × tarifa por libra de la modalidad.
 * RN-04: el peso mínimo cotizable es de 1 lb; por debajo se muestra un mensaje y no se calcula.
 */
export function cotizar(pesoTexto: string, modalidadId: ModalidadId): Resultado {
  const texto = pesoTexto.trim().replace(",", ".");
  if (texto === "") return { estado: "vacio" };

  const peso = Number(texto);
  if (!Number.isFinite(peso) || peso < 0 || peso > 100000) {
    return { estado: "invalido", mensaje: "Escribe un peso válido en libras, por ejemplo 12.5." };
  }
  if (peso < NEGOCIO.pesoMinimoLb) {
    return {
      estado: "minimo",
      mensaje: `El peso mínimo para cotizar es ${NEGOCIO.pesoMinimoLb} lb.`,
    };
  }

  const modalidad = NEGOCIO.modalidades.find((m) => m.id === modalidadId);
  if (!modalidad) return { estado: "invalido", mensaje: "Elige una modalidad de envío." };

  const total = Math.round(peso * modalidad.usdPorLibra * 100) / 100;
  return { estado: "ok", peso, tarifa: modalidad.usdPorLibra, total };
}
