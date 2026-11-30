export type LeadEstado = "nuevo" | "contactado" | "cotizado" | "ganado" | "perdido";
export type LeadFuente = "landing" | "instagram" | "facebook" | "whatsapp" | "referido" | "otro";
export type InteraccionTipo = "llamada" | "whatsapp" | "correo" | "reunion";

export interface UserInfo {
  id: number;
  username: string;
  rol: string;
}

export interface AuthResponse {
  access: string;
  refresh: string;
  user: UserInfo;
}

export interface Lead {
  id: number;
  nombre: string;
  correo: string;
  telefono: string;
  interes: string;
  mensaje: string;
  fuente: LeadFuente;
  estado: LeadEstado;
  asignado_a: string | null;
  creado_en: string;
  actualizado_en: string;
}

export interface LeadFormData {
  nombre: string;
  correo: string;
  telefono: string;
  interes: string;
  mensaje: string;
  fuente: LeadFuente;
}

export interface Interaccion {
  id: number;
  lead: number;
  tipo: InteraccionTipo;
  nota: string;
  fecha: string;
  registrado_por: string;
}

export interface Metricas {
  total_leads: number;
  por_estado: Record<LeadEstado, number>;
  por_fuente: Record<LeadFuente, number>;
  tasa_conversion: number;
}
