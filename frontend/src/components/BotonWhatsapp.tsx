import { enlaceWhatsapp } from "../config";

// HU-09 · Botón flotante de WhatsApp (esquina inferior derecha, visible en las vistas públicas).
export function BotonWhatsapp() {
  return (
    <a
      className="whatsapp-fab"
      href={enlaceWhatsapp()}
      target="_blank"
      rel="noopener noreferrer"
      aria-label="Escribir por WhatsApp"
    >
      <svg viewBox="0 0 32 32" width="28" height="28" aria-hidden="true">
        <path
          fill="currentColor"
          d="M16 4C9.4 4 4 8.9 4 15c0 2.4.8 4.6 2.2 6.4L5 28l6.8-2.1c1.3.5 2.7.7 4.2.7 6.6 0 12-4.9 12-11S22.6 4 16 4Zm-5 8.5h10v1.8H11v-1.8Zm0 4h7v1.8h-7v-1.8Z"
        />
      </svg>
    </a>
  );
}
