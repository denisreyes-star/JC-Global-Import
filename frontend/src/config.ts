// Datos del negocio que se muestran en la landing y alimentan el cotizador (HU-08, HU-09, HU-11).
// Para cambiar una tarifa, el número de WhatsApp o la dirección, se edita solo este archivo.

export type ModalidadId = "aereo" | "maritimo";

export interface Modalidad {
  id: ModalidadId;
  etiqueta: string;
  usdPorLibra: number;
}

export const NEGOCIO = {
  // RN-04: peso mínimo cotizable, en libras.
  pesoMinimoLb: 1,

  // Tarifas vigentes en USD por libra.
  // CONFIRMAR con JC Global Import antes de la defensa.
  modalidades: [
    { id: "aereo", etiqueta: "Aéreo", usdPorLibra: 6.5 },
    { id: "maritimo", etiqueta: "Marítimo", usdPorLibra: 3.5 },
  ] as Modalidad[],

  // Número oficial de WhatsApp con código de país y sin signos (ej. "50588887777").
  // Si queda vacío, el botón abre WhatsApp para elegir el contacto.
  whatsappNumero: "",
  whatsappSaludo: "Hola, quiero cotizar una importación desde Miami a León.",

  ubicacion: {
    ciudad: "León, Nicaragua",
    // Dirección física y horario: se muestran solo si tienen texto.
    direccion: "",
    horario: "",
  },
};

export function enlaceWhatsapp(): string {
  const texto = encodeURIComponent(NEGOCIO.whatsappSaludo);
  const numero = NEGOCIO.whatsappNumero.replace(/\D/g, "");
  return numero ? `https://wa.me/${numero}?text=${texto}` : `https://wa.me/?text=${texto}`;
}
