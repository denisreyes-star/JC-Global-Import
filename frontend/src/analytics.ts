// Medición de visitas con Google Analytics 4 (práctica de Diseño y Gestión Web II).
// Solo se carga si la persona acepta el aviso de la landing y únicamente mide la
// landing pública ("/"): las pantallas internas del CRM nunca se miden.

export const GA_ID = "G-RCMYTQ7ZJ6";

const CLAVE = "jc_consentimiento_analytics";

export type Consentimiento = "aceptado" | "rechazado" | null;

type Gtag = (...args: unknown[]) => void;

let gtag: Gtag | null = null;

export function leerConsentimiento(): Consentimiento {
  try {
    const valor = localStorage.getItem(CLAVE);
    return valor === "aceptado" || valor === "rechazado" ? valor : null;
  } catch {
    return null;
  }
}

export function guardarConsentimiento(valor: "aceptado" | "rechazado"): void {
  try {
    localStorage.setItem(CLAVE, valor);
  } catch {
    // Sin almacenamiento disponible: la decisión solo vale para esta visita.
  }
}

// Interruptor oficial de Google para detener la medición de una propiedad.
function bloquear(bloqueado: boolean): void {
  (window as unknown as Record<string, unknown>)[`ga-disable-${GA_ID}`] = bloqueado;
}

function cargar(): void {
  const w = window as unknown as { dataLayer?: unknown[] };
  w.dataLayer = w.dataLayer || [];
  const capa = w.dataLayer;
  gtag = function () {
    // gtag.js exige empujar el objeto `arguments`, no un arreglo.
    // eslint-disable-next-line prefer-rest-params
    capa.push(arguments);
  } as Gtag;

  const script = document.createElement("script");
  script.async = true;
  script.src = `https://www.googletagmanager.com/gtag/js?id=${GA_ID}`;
  document.head.appendChild(script);

  gtag("js", new Date());
  gtag("config", GA_ID); // registra la primera vista de página
}

function registrarVista(ruta: string): void {
  if (!gtag) return;
  gtag("event", "page_view", {
    page_path: ruta,
    page_location: window.location.origin + ruta,
    page_title: document.title,
  });
}

/** Aplica la decisión de la persona y la ruta actual: mide solo "/" y solo con consentimiento. */
export function sincronizar(ruta: string): void {
  const permitido = leerConsentimiento() === "aceptado" && ruta === "/";
  if (!permitido) {
    bloquear(true);
    return;
  }
  bloquear(false);
  if (gtag) registrarVista(ruta);
  else cargar();
}
