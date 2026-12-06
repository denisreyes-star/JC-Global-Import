import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { BotonWhatsapp } from "../components/BotonWhatsapp";
import { Brand } from "../components/Brand";
import { Cotizador } from "../components/Cotizador";
import { RastreoPaquete } from "../components/RastreoPaquete";
import { RouteGraphic } from "../components/RouteGraphic";
import { NEGOCIO } from "../config";
import { formatUsd } from "../cotizador";
import { api } from "../services/api";
import { LeadFormData } from "../types";

type Errors = Partial<Record<keyof LeadFormData, string>>;

const EMPTY: LeadFormData = {
  nombre: "",
  correo: "",
  telefono: "",
  interes: "",
  mensaje: "",
  fuente: "landing",
};

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

// Mismas reglas que el backend (LeadPublicoSerializer) para que el visitante
// vea el error antes de enviar, y el servidor las vuelva a comprobar.
function validar(form: LeadFormData): Errors {
  const errors: Errors = {};
  if (!form.nombre.trim()) errors.nombre = "Escribe tu nombre.";
  if (!form.correo.trim()) errors.correo = "Escribe tu correo.";
  else if (!EMAIL_RE.test(form.correo.trim()))
    errors.correo = "Escribe un correo válido, por ejemplo nombre@correo.com.";
  const tel = form.telefono.trim();
  const digitos = tel.replace(/\D/g, "").length;
  if (!tel) errors.telefono = "Escribe tu teléfono.";
  else if (digitos < 8 || digitos > 15 || /[^\d\s+()-]/.test(tel))
    errors.telefono = "Escribe un teléfono válido de 8 a 15 dígitos.";
  if (!form.interes.trim()) errors.interes = "Cuéntanos qué quieres importar.";
  return errors;
}

const modalidad = (id: string) => NEGOCIO.modalidades.find((m) => m.id === id)!;

const SERVICIOS = [
  {
    titulo: "Casillero en Miami",
    texto: "Compra en tiendas de Estados Unidos y recibe todo en una dirección en Miami.",
    precio: "",
    detalle: "",
  },
  {
    titulo: "Envío aéreo",
    texto: "Para paquetes pequeños y compras que quieres tener pronto.",
    precio: `${formatUsd(modalidad("aereo").usdPorLibra)} por libra`,
    detalle: `${modalidad("aereo").tiempo} · ${modalidad("aereo").frecuencia}`,
  },
  {
    titulo: "Carga marítima",
    texto: "Para volúmenes grandes, repuestos y mercadería de tu negocio.",
    precio: `${formatUsd(modalidad("maritimo").usdPorLibra)} por libra`,
    detalle: `${modalidad("maritimo").tiempo} · ${modalidad("maritimo").frecuencia}`,
  },
];

const PASOS = [
  { titulo: "Obtén tu casillero", texto: "Te asignamos una dirección en Miami para tus compras en tiendas de EE. UU." },
  { titulo: "Compra y recibimos", texto: "Tu paquete llega a nuestra bodega en EE. UU., donde lo registramos y pesamos." },
  { titulo: "Viaja a Nicaragua", texto: "Tu envío sale por aire o por mar, pasa por aduana y llega a nuestra sucursal." },
  { titulo: "Retíralo en León", texto: "Te avisamos cuando está listo y lo retiras en nuestra sucursal en León." },
];

export function LandingPage() {
  const [form, setForm] = useState<LeadFormData>(EMPTY);
  const [errors, setErrors] = useState<Errors>({});
  const [serverError, setServerError] = useState("");
  const [sending, setSending] = useState(false);
  const [sentName, setSentName] = useState<string | null>(null);

  const setField = (campo: keyof LeadFormData, valor: string) => {
    setForm((prev) => ({ ...prev, [campo]: valor }));
    if (errors[campo]) setErrors((prev) => ({ ...prev, [campo]: undefined }));
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setServerError("");
    const found = validar(form);
    setErrors(found);
    if (Object.keys(found).length > 0) {
      const first = (["nombre", "correo", "telefono", "interes"] as const).find((c) => found[c]);
      if (first) document.getElementById(`lp-${first}`)?.focus();
      return;
    }
    setSending(true);
    try {
      await api.submitPublicLead({
        ...form,
        nombre: form.nombre.trim(),
        correo: form.correo.trim(),
        telefono: form.telefono.trim(),
        interes: form.interes.trim(),
        mensaje: form.mensaje.trim(),
      });
      setSentName(form.nombre.trim());
      setForm(EMPTY);
    } catch (err) {
      setServerError(
        err instanceof Error ? err.message : "No se pudo enviar tu solicitud. Inténtalo de nuevo."
      );
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="landing">
      <header className="landing-header">
        <a href="#inicio" className="brand" aria-label="JC Global Import, inicio">
          <Brand sub="Miami → León" />
        </a>
        <nav className="landing-nav" aria-label="Principal">
          <a href="#servicios">Servicios</a>
          <a href="#cotizador">Cotizador</a>
          <a href="#rastreo">Rastreo</a>
          <a href="#como-funciona">Cómo funciona</a>
          <a href="#contacto">Contacto</a>
          <Link to="/login" className="landing-login">
            Acceso al equipo
          </Link>
        </nav>
      </header>

      <main>
        <section id="inicio" className="landing-hero">
          <div className="landing-hero-text">
            <h1>De Miami a León, sin complicarte.</h1>
            <p>
              Compra en Estados Unidos y nosotros nos encargamos del envío hasta Nicaragua.
              Cuéntanos qué quieres traer y te respondemos con una cotización.
            </p>
            <a href="#contacto" className="btn btn-primary btn-lg">
              Pedir cotización
            </a>
          </div>
          <RouteGraphic />
        </section>

        <section id="servicios" className="landing-section">
          <h2>Qué puedes importar con nosotros</h2>
          <p className="landing-nota">
            {NEGOCIO.incluye} incluidos. {NEGOCIO.entrega} {NEGOCIO.notaElectronicos}
          </p>
          <div className="landing-services">
            {SERVICIOS.map((s) => (
              <article key={s.titulo} className="landing-service">
                <h3>{s.titulo}</h3>
                <p>{s.texto}</p>
                {s.precio && <p className="landing-precio">{s.precio}</p>}
                {s.detalle && <p className="landing-detalle">{s.detalle}</p>}
              </article>
            ))}
          </div>
        </section>

        <section id="cotizador" className="landing-section landing-cotizador">
          <div className="landing-contact-intro">
            <h2>Calcula el costo de tu envío</h2>
            <p>
              Escribe el peso de tu paquete en libras y elige aéreo o marítimo. El costo se
              actualiza al instante. Si tu paquete pesa menos de {NEGOCIO.pesoMinimoLb} lb, se cobra como {NEGOCIO.pesoMinimoLb} libra.
            </p>
          </div>
          <Cotizador />
        </section>

        <section id="rastreo" className="landing-section landing-cotizador">
          <div className="landing-contact-intro">
            <h2>Rastrea tu paquete</h2>
            <p>
              Escribe tu número de guía y mira en qué punto del trayecto está: bodega en EE. UU.,
              en tránsito, aduana o en nuestra sucursal en León.
            </p>
          </div>
          <RastreoPaquete />
        </section>

        <section id="como-funciona" className="landing-section landing-alt">
          <h2>Cómo funciona</h2>
          <ol className="landing-steps">
            {PASOS.map((p) => (
              <li key={p.titulo}>
                <h3>{p.titulo}</h3>
                <p>{p.texto}</p>
              </li>
            ))}
          </ol>
        </section>

        <section id="contacto" className="landing-section landing-contact">
          <div className="landing-contact-intro">
            <h2>Pide tu cotización</h2>
            <p>
              Completa el formulario y un asesor te contactará. Usaremos tus datos únicamente para
              responder esta solicitud, conforme a la Ley N.º 787 de Protección de Datos
              Personales.
            </p>
          </div>

          <div className="card landing-form-card">
            {sentName !== null ? (
              <div className="landing-success" role="status">
                <h3>Gracias, {sentName}.</h3>
                <p>Recibimos tu solicitud. Te contactaremos pronto.</p>
                <button type="button" className="btn btn-secondary" onClick={() => setSentName(null)}>
                  Enviar otra solicitud
                </button>
              </div>
            ) : (
              <form onSubmit={handleSubmit} noValidate>
                {serverError && (
                  <div className="alert-error" role="alert">
                    {serverError}
                  </div>
                )}
                <div className="form-grid">
                  <div className="form-group">
                    <label htmlFor="lp-nombre">Nombre completo *</label>
                    <input
                      id="lp-nombre"
                      type="text"
                      autoComplete="name"
                      value={form.nombre}
                      aria-invalid={Boolean(errors.nombre)}
                      onChange={(e) => setField("nombre", e.target.value)}
                    />
                    {errors.nombre && <span className="error-text">{errors.nombre}</span>}
                  </div>
                  <div className="form-group">
                    <label htmlFor="lp-correo">Correo *</label>
                    <input
                      id="lp-correo"
                      type="email"
                      autoComplete="email"
                      value={form.correo}
                      aria-invalid={Boolean(errors.correo)}
                      onChange={(e) => setField("correo", e.target.value)}
                    />
                    {errors.correo && <span className="error-text">{errors.correo}</span>}
                  </div>
                  <div className="form-group">
                    <label htmlFor="lp-telefono">Teléfono *</label>
                    <input
                      id="lp-telefono"
                      type="tel"
                      autoComplete="tel"
                      placeholder="Ej. 8888 7777"
                      value={form.telefono}
                      aria-invalid={Boolean(errors.telefono)}
                      onChange={(e) => setField("telefono", e.target.value)}
                    />
                    {errors.telefono && <span className="error-text">{errors.telefono}</span>}
                  </div>
                  <div className="form-group">
                    <label htmlFor="lp-interes">¿Qué quieres importar? *</label>
                    <input
                      id="lp-interes"
                      type="text"
                      placeholder="Ej. Ropa de SHEIN, repuestos"
                      value={form.interes}
                      aria-invalid={Boolean(errors.interes)}
                      onChange={(e) => setField("interes", e.target.value)}
                    />
                    {errors.interes && <span className="error-text">{errors.interes}</span>}
                  </div>
                  <div className="form-group full">
                    <label htmlFor="lp-mensaje">Mensaje (opcional)</label>
                    <textarea
                      id="lp-mensaje"
                      rows={3}
                      value={form.mensaje}
                      onChange={(e) => setField("mensaje", e.target.value)}
                    />
                  </div>
                </div>
                <button type="submit" className="btn btn-primary btn-lg" disabled={sending}>
                  {sending ? "Enviando..." : "Enviar solicitud"}
                </button>
              </form>
            )}
          </div>
        </section>
      </main>

      <footer className="landing-footer">
        <span>
          JC Global Import · {NEGOCIO.ubicacion.ciudad}
          {NEGOCIO.ubicacion.direccion && ` · ${NEGOCIO.ubicacion.direccion}`}
          {NEGOCIO.ubicacion.horario && ` · ${NEGOCIO.ubicacion.horario}`}
        </span>
        <Link to="/login">Acceso al equipo</Link>
      </footer>
      <BotonWhatsapp />
    </div>
  );
}
