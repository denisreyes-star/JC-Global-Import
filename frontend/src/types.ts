export type LeadEstado = "nuevo" | "contactado" | "cotizado" | "ganado" | "perdido";
export type LeadFuente = "landing" | "instagram" | "facebook" | "whatsapp" | "referido" | "otro";
export type InteraccionTipo = "llamada" | "whatsapp" | "correo" | "reunion" | "cambio_estado";
/** Canales que el usuario puede registrar a mano ("cambio_estado" lo crea el sistema). */
export type CanalManual = Exclude<InteraccionTipo, "cambio_estado">;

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

export interface Usuario {
  id: number;
  username: string;
  rol: string;
}

export interface Metricas {
  total_leads: number;
  leads_ganados?: number;
  leads_en_negociacion?: number;
  por_estado: Record<LeadEstado, number>;
  por_fuente: Record<LeadFuente, number>;
  tasa_conversion: number;
}

export type PaqueteEstado = "bodega_eeuu" | "en_transito" | "aduana" | "en_sucursal";
export type PaqueteModalidad = "aereo" | "maritimo";

export interface Paquete {
  id: number;
  guia: string;
  cliente_nombre: string;
  cliente_correo: string;
  descripcion: string;
  peso_lb: string;
  modalidad: PaqueteModalidad;
  costo_usd: string;
  estado: PaqueteEstado;
  estado_display: string;
  registrado_por: string | null;
  creado_en: string;
  actualizado_en: string;
}

export interface PaqueteFormData {
  cliente_nombre: string;
  cliente_correo: string;
  descripcion: string;
  peso_lb: string;
  modalidad: PaqueteModalidad;
}

/** Respuesta pública de /rastreo/<guia>/: sin datos personales del cliente. */
export interface Rastreo {
  guia: string;
  estado: PaqueteEstado;
  estado_display: string;
  modalidad: PaqueteModalidad;
  modalidad_display: string;
  peso_lb: string;
  costo_usd: string;
  actualizado_en: string;
}
