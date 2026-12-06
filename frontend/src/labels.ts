import { InteraccionTipo, LeadEstado, LeadFuente } from "./types";

// Nombres para mostrar de cada fuente (conserva mayúsculas propias, como WhatsApp).
export const FUENTE_LABEL: Record<LeadFuente, string> = {
  landing: "Landing",
  instagram: "Instagram",
  facebook: "Facebook",
  whatsapp: "WhatsApp",
  referido: "Referido",
  otro: "Otro",
};

export const ESTADO_LABEL: Record<LeadEstado, string> = {
  nuevo: "Nuevo",
  contactado: "Contactado",
  cotizado: "Cotizado",
  ganado: "Ganado",
  perdido: "Perdido",
};

// RN-11: transiciones válidas del pipeline (igual que Lead.TRANSICIONES en el backend).
export const TRANSICIONES: Record<LeadEstado, LeadEstado[]> = {
  nuevo: ["contactado", "perdido"],
  contactado: ["cotizado", "perdido"],
  cotizado: ["ganado", "perdido"],
  ganado: [],
  perdido: [],
};

export const TIPO_LABEL: Record<InteraccionTipo, string> = {
  llamada: "Llamada",
  whatsapp: "WhatsApp",
  correo: "Correo",
  reunion: "Reunión",
  cambio_estado: "Cambio de estado",
};
