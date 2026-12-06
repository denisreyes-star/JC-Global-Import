import { INITIAL_INTERACCIONES, INITIAL_LEADS } from "../data/mockData";
import {
  AuthResponse,
  Interaccion,
  InteraccionTipo,
  Lead,
  LeadEstado,
  LeadFormData,
  LeadFuente,
  Metricas,
  Paquete,
  PaqueteEstado,
  PaqueteFormData,
  Rastreo,
  UserInfo,
} from "../types";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";
const USE_MOCKS = import.meta.env.VITE_USE_MOCKS !== "false";

const MENSAJE_SIN_BACKEND =
  "Esta función necesita el backend real. Configura VITE_USE_MOCKS=false y levanta el API.";

const TOKEN_KEY = "jc_crm_token";
const USER_KEY = "jc_crm_user";
const LEADS_KEY = "jc_crm_mock_leads";
const INTERACCIONES_KEY = "jc_crm_mock_interacciones";

function loadMockLeads(): Lead[] {
  const raw = localStorage.getItem(LEADS_KEY);
  if (!raw) {
    localStorage.setItem(LEADS_KEY, JSON.stringify(INITIAL_LEADS));
    return [...INITIAL_LEADS];
  }
  return JSON.parse(raw) as Lead[];
}

function saveMockLeads(leads: Lead[]): void {
  localStorage.setItem(LEADS_KEY, JSON.stringify(leads));
}

function loadMockInteracciones(): Interaccion[] {
  const raw = localStorage.getItem(INTERACCIONES_KEY);
  if (!raw) {
    localStorage.setItem(INTERACCIONES_KEY, JSON.stringify(INITIAL_INTERACCIONES));
    return [...INITIAL_INTERACCIONES];
  }
  return JSON.parse(raw) as Interaccion[];
}

function saveMockInteracciones(items: Interaccion[]): void {
  localStorage.setItem(INTERACCIONES_KEY, JSON.stringify(items));
}

async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem(TOKEN_KEY);
  // Rutas sin sesión: el login y el formulario público de la landing.
  const isAuthRoute = path.startsWith("/auth/") || path.startsWith("/leads/publico/") || path.startsWith("/rastreo/");
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token && !isAuthRoute) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, { ...options, headers });
  } catch {
    throw new Error(
      "No se pudo conectar con el servidor. Verifica que el backend esté en línea."
    );
  }

  // Sesión vencida o token inválido: limpiar credenciales y volver al login.
  if (response.status === 401 && token && !isAuthRoute) {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    window.location.assign("/login");
    throw new Error("Tu sesión expiró. Inicia sesión de nuevo.");
  }

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    const message =
      errorData.detail ||
      Object.values(errorData).flat().join(" ") ||
      `Error HTTP ${response.status}`;
    throw new Error(message);
  }
  return (await response.json()) as T;
}

export const api = {
  isMockMode(): boolean {
    return USE_MOCKS;
  },

  isAuthenticated(): boolean {
    return Boolean(localStorage.getItem(TOKEN_KEY));
  },

  getCurrentUser(): UserInfo | null {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as UserInfo) : null;
  },

  logout(): void {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  },

  async login(username: string, password: string): Promise<AuthResponse> {
    if (USE_MOCKS) {
      const validUsers: Record<string, { pass: string; user: UserInfo }> = {
        vendedor1: {
          pass: "Vendedor123!",
          user: { id: 2, username: "vendedor1", rol: "Vendedor" },
        },
        admin: {
          pass: "Admin123!",
          user: { id: 1, username: "admin", rol: "Administrador" },
        },
      };
      const match = validUsers[username.trim()];
      if (!match || match.pass !== password) {
        throw new Error("Usuario o contraseña incorrectos.");
      }
      const res: AuthResponse = {
        access: "mock-jwt-access-token-jc-global-import",
        refresh: "mock-jwt-refresh-token-jc-global-import",
        user: match.user,
      };
      localStorage.setItem(TOKEN_KEY, res.access);
      localStorage.setItem(USER_KEY, JSON.stringify(res.user));
      return res;
    }

    const res = await apiRequest<AuthResponse>("/auth/token/", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
    localStorage.setItem(TOKEN_KEY, res.access);
    localStorage.setItem(USER_KEY, JSON.stringify(res.user));
    return res;
  },

  isAdmin(): boolean {
    return this.getCurrentUser()?.rol === "Administrador";
  },

  /** Formulario público de la landing: no requiere sesión (RN-04: entra como Landing/Nuevo). */
  async submitPublicLead(data: LeadFormData): Promise<{ detail: string }> {
    const mensaje = "Recibimos tu solicitud. Te contactaremos pronto.";
    if (USE_MOCKS) {
      const leads = loadMockLeads();
      const nextId = leads.length > 0 ? Math.max(...leads.map((l) => l.id)) + 1 : 1;
      const now = new Date().toISOString();
      leads.unshift({
        id: nextId,
        nombre: data.nombre,
        correo: data.correo,
        telefono: data.telefono,
        interes: data.interes,
        mensaje: data.mensaje,
        fuente: "landing",
        estado: "nuevo",
        asignado_a: null,
        creado_en: now,
        actualizado_en: now,
      });
      saveMockLeads(leads);
      return { detail: mensaje };
    }
    return apiRequest<{ detail: string }>("/leads/publico/", {
      method: "POST",
      body: JSON.stringify({
        nombre: data.nombre,
        correo: data.correo,
        telefono: data.telefono,
        interes: data.interes,
        mensaje: data.mensaje,
      }),
    });
  },

  async getLeads(filters?: { estado?: string; fuente?: string; q?: string }): Promise<Lead[]> {
    if (USE_MOCKS) {
      let leads = loadMockLeads();
      if (filters?.estado) {
        leads = leads.filter((l) => l.estado === filters.estado);
      }
      if (filters?.fuente) {
        leads = leads.filter((l) => l.fuente === filters.fuente);
      }
      if (filters?.q?.trim()) {
        const term = filters.q.trim().toLowerCase();
        leads = leads.filter(
          (l) =>
            l.nombre.toLowerCase().includes(term) ||
            l.correo.toLowerCase().includes(term) ||
            l.interes.toLowerCase().includes(term)
        );
      }
      return leads.sort((a, b) => b.creado_en.localeCompare(a.creado_en));
    }

    const params = new URLSearchParams();
    if (filters?.estado) params.set("estado", filters.estado);
    if (filters?.fuente) params.set("fuente", filters.fuente);
    if (filters?.q) params.set("q", filters.q);
    const qs = params.toString() ? `?${params.toString()}` : "";
    return apiRequest<Lead[]>(`/leads/${qs}`);
  },

  async getLeadById(id: number): Promise<Lead> {
    if (USE_MOCKS) {
      const lead = loadMockLeads().find((l) => l.id === id);
      if (!lead) throw new Error("Lead no encontrado.");
      return lead;
    }
    return apiRequest<Lead>(`/leads/${id}/`);
  },

  async createLead(data: LeadFormData): Promise<Lead> {
    if (USE_MOCKS) {
      const leads = loadMockLeads();
      const nextId = leads.length > 0 ? Math.max(...leads.map((l) => l.id)) + 1 : 1;
      const now = new Date().toISOString();
      const user = this.getCurrentUser();
      const newLead: Lead = {
        id: nextId,
        ...data,
        estado: "nuevo",
        asignado_a: user?.username || "vendedor1",
        creado_en: now,
        actualizado_en: now,
      };
      leads.unshift(newLead);
      saveMockLeads(leads);
      return newLead;
    }
    return apiRequest<Lead>("/leads/", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  async updateLead(id: number, data: LeadFormData): Promise<Lead> {
    if (USE_MOCKS) {
      const leads = loadMockLeads();
      const idx = leads.findIndex((l) => l.id === id);
      if (idx === -1) throw new Error("Lead no encontrado.");
      const updated: Lead = {
        ...leads[idx],
        ...data,
        actualizado_en: new Date().toISOString(),
      };
      leads[idx] = updated;
      saveMockLeads(leads);
      return updated;
    }
    return apiRequest<Lead>(`/leads/${id}/`, {
      method: "PUT",
      body: JSON.stringify(data),
    });
  },

  async updateLeadEstado(id: number, estado: LeadEstado): Promise<Lead> {
    if (USE_MOCKS) {
      const leads = loadMockLeads();
      const idx = leads.findIndex((l) => l.id === id);
      if (idx === -1) throw new Error("Lead no encontrado.");
      // RN-01: no se marca Ganado un lead sin seguimiento registrado.
      if (
        estado === "ganado" &&
        leads[idx].estado !== "ganado" &&
        !loadMockInteracciones().some((i) => i.lead === id)
      ) {
        throw new Error(
          "No se puede marcar como Ganado un lead sin seguimiento. Registra al menos una interacción primero."
        );
      }
      const updated: Lead = {
        ...leads[idx],
        estado,
        actualizado_en: new Date().toISOString(),
      };
      leads[idx] = updated;
      saveMockLeads(leads);
      return updated;
    }
    return apiRequest<Lead>(`/leads/${id}/estado/`, {
      method: "PATCH",
      body: JSON.stringify({ estado }),
    });
  },

  async getInteracciones(leadId: number): Promise<Interaccion[]> {
    if (USE_MOCKS) {
      return loadMockInteracciones()
        .filter((i) => i.lead === leadId)
        .sort((a, b) => b.fecha.localeCompare(a.fecha));
    }
    return apiRequest<Interaccion[]>(`/leads/${leadId}/interacciones/`);
  },

  async createInteraccion(
    leadId: number,
    payload: { tipo: InteraccionTipo; nota: string; fecha: string }
  ): Promise<Interaccion> {
    if (USE_MOCKS) {
      const list = loadMockInteracciones();
      const nextId = list.length > 0 ? Math.max(...list.map((i) => i.id)) + 1 : 1;
      const user = this.getCurrentUser();
      const created: Interaccion = {
        id: nextId,
        lead: leadId,
        tipo: payload.tipo,
        nota: payload.nota,
        fecha: payload.fecha,
        registrado_por: user?.username || "vendedor1",
      };
      list.unshift(created);
      saveMockInteracciones(list);
      return created;
    }
    return apiRequest<Interaccion>(`/leads/${leadId}/interacciones/`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  // ----- Paquetes y rastreo (HU-05, HU-06, HU-07): requieren el backend real -----

  async rastrear(guia: string): Promise<Rastreo> {
    if (USE_MOCKS) throw new Error(MENSAJE_SIN_BACKEND);
    return apiRequest<Rastreo>(`/rastreo/${encodeURIComponent(guia.trim())}/`);
  },

  async getPaquetes(filters: { q?: string; estado?: string } = {}): Promise<Paquete[]> {
    if (USE_MOCKS) throw new Error(MENSAJE_SIN_BACKEND);
    const params = new URLSearchParams();
    if (filters.q) params.set("q", filters.q);
    if (filters.estado) params.set("estado", filters.estado);
    const query = params.toString();
    return apiRequest<Paquete[]>(`/paquetes/${query ? `?${query}` : ""}`);
  },

  async createPaquete(data: PaqueteFormData): Promise<Paquete> {
    if (USE_MOCKS) throw new Error(MENSAJE_SIN_BACKEND);
    return apiRequest<Paquete>("/paquetes/", { method: "POST", body: JSON.stringify(data) });
  },

  async updatePaqueteEstado(id: number, estado: PaqueteEstado): Promise<Paquete> {
    if (USE_MOCKS) throw new Error(MENSAJE_SIN_BACKEND);
    return apiRequest<Paquete>(`/paquetes/${id}/estado/`, {
      method: "PATCH",
      body: JSON.stringify({ estado }),
    });
  },

  async getMetricas(): Promise<Metricas> {
    if (USE_MOCKS) {
      if (!this.isAdmin()) throw new Error("Solo el Administrador puede consultar las métricas.");
      const leads = loadMockLeads();
      const por_estado: Record<LeadEstado, number> = {
        nuevo: 0,
        contactado: 0,
        cotizado: 0,
        ganado: 0,
        perdido: 0,
      };
      const por_fuente: Record<LeadFuente, number> = {
        landing: 0,
        instagram: 0,
        facebook: 0,
        whatsapp: 0,
        referido: 0,
        otro: 0,
      };
      for (const l of leads) {
        por_estado[l.estado] = (por_estado[l.estado] || 0) + 1;
        por_fuente[l.fuente] = (por_fuente[l.fuente] || 0) + 1;
      }
      const total = leads.length;
      const tasa = total > 0 ? Number(((por_estado.ganado / total) * 100).toFixed(1)) : 0;
      return {
        total_leads: total,
        por_estado,
        por_fuente,
        tasa_conversion: tasa,
      };
    }
    return apiRequest<Metricas>("/metricas/");
  },
};
