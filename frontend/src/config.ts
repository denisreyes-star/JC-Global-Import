// Datos del negocio que se muestran en la landing y alimentan el cotizador (HU-08, HU-09, HU-11).
// Para cambiar una tarifa, el número de WhatsApp o la dirección, se edita solo este archivo.

export type ModalidadId = "aereo" | "maritimo";

// RN-03: estados logísticos oficiales de un paquete, en orden de recorrido (brief de Marketing).
// Para cambiarlos, también deben cambiarse en backend/crm/models.py (Paquete.ESTADOS).
export const ESTADOS_PAQUETE = [
  { id: "bodega_eeuu", etiqueta: "Bodega EE. UU." },
  { id: "en_transito", etiqueta: "En tránsito" },
  { id: "aduana", etiqueta: "Aduana" },
  { id: "en_sucursal", etiqueta: "En sucursal León" },
] as const;

export interface Modalidad {
  id: ModalidadId;
  etiqueta: string;
  usdPorLibra: number;
  tiempo: string;
  frecuencia: string;
}

export const NEGOCIO = {
  // RN-04: peso mínimo cobrable, en libras. Si el paquete pesa menos, se cobra como 1 lb.
  pesoMinimoLb: 1,

  // Tarifas vigentes en USD por libra (aduana incluida).
  modalidades: [
    {
      id: "aereo",
      etiqueta: "Aéreo",
      usdPorLibra: 7,
      tiempo: "3 días hábiles",
      frecuencia: "Salidas diarias desde Miami",
    },
    {
      id: "maritimo",
      etiqueta: "Marítimo",
      usdPorLibra: 3,
      tiempo: "15 días hábiles",
      frecuencia: "Salidas semanales, los viernes desde Miami",
    },
  ] as Modalidad[],

  incluye: "Trámites de aduana",
  entrega: "Entrega en tienda o a domicilio (con costo adicional).",
  notaElectronicos: "Los electrónicos no aplican estas tarifas y requieren cotización previa.",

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
