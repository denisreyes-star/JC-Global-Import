import { FormEvent, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../services/api";
import { FUENTE_LABEL } from "../labels";
import { Interaccion, InteraccionTipo, Lead, LeadEstado } from "../types";

// El input datetime-local trabaja en hora LOCAL; toISOString() devuelve UTC,
// por eso se compensa el desfase para no registrar la hora corrida (p. ej. +6 h en Nicaragua).
function nowForDatetimeLocal(): string {
  const d = new Date();
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 16);
}

const RUTA: { estado: LeadEstado; etiqueta: string }[] = [
  { estado: "nuevo", etiqueta: "Nuevo" },
  { estado: "contactado", etiqueta: "Contactado" },
  { estado: "cotizado", etiqueta: "Cotizado" },
  { estado: "ganado", etiqueta: "Ganado" },
];

// La ruta del lead: de la primera consulta al cierre. «Perdido» queda fuera de la ruta.
function Tracker({ estado }: { estado: LeadEstado }) {
  const actual = RUTA.findIndex((paso) => paso.estado === estado);
  return (
    <div className="card tracker-card">
      <ol className="tracker" aria-label="Avance del lead en el pipeline">
        {RUTA.map((paso, i) => (
          <li
            key={paso.estado}
            className={i < actual ? "done" : i === actual ? "current" : ""}
            aria-current={i === actual ? "step" : undefined}
            style={{ "--i": i } as React.CSSProperties}
          >
            <span className="tracker-dot" />
            {paso.etiqueta}
          </li>
        ))}
      </ol>
      {estado === "perdido" && (
        <p className="tracker-note">Seguimiento detenido: este lead está perdido.</p>
      )}
    </div>
  );
}

export function LeadDetailPage() {
  const { id } = useParams();
  const leadId = Number(id);

  const [lead, setLead] = useState<Lead | null>(null);
  const [interacciones, setInteracciones] = useState<Interaccion[]>([]);
  const [nuevoEstado, setNuevoEstado] = useState<LeadEstado>("nuevo");
  const [statusMsg, setStatusMsg] = useState("");
  const [statusError, setStatusError] = useState("");
  const [loadError, setLoadError] = useState("");

  const [tipo, setTipo] = useState<InteraccionTipo>("whatsapp");
  const [nota, setNota] = useState("");
  const [fecha, setFecha] = useState(nowForDatetimeLocal);
  const [interError, setInterError] = useState("");

  useEffect(() => {
    Promise.all([api.getLeadById(leadId), api.getInteracciones(leadId)])
      .then(([leadData, interData]) => {
        setLead(leadData);
        setNuevoEstado(leadData.estado);
        setInteracciones(interData);
      })
      .catch((err) => {
        setLoadError(err instanceof Error ? err.message : "No se pudo cargar el lead.");
      });
  }, [leadId]);

  const handleEstadoChange = async () => {
    if (!lead) return;
    setStatusError("");
    try {
      const updated = await api.updateLeadEstado(lead.id, nuevoEstado);
      setLead(updated);
      setStatusMsg(`Estado actualizado a "${updated.estado}".`);
      setTimeout(() => setStatusMsg(""), 3000);
    } catch (err) {
      setStatusError(err instanceof Error ? err.message : "No se pudo actualizar el estado.");
    }
  };

  const handleAddInteraccion = async (e: FormEvent) => {
    e.preventDefault();
    setInterError("");
    if (!nota.trim()) {
      setInterError("Escribe una nota para registrar la interacción.");
      return;
    }
    try {
      const created = await api.createInteraccion(leadId, {
        tipo,
        nota: nota.trim(),
        fecha: (fecha ? new Date(fecha) : new Date()).toISOString(),
      });
      setInteracciones((prev) => [created, ...prev]);
      setNota("");
      setFecha(nowForDatetimeLocal());
    } catch (err) {
      setInterError(err instanceof Error ? err.message : "No se pudo registrar la interacción.");
    }
  };

  if (loadError) {
    return (
      <div>
        <div className="alert-error">{loadError}</div>
        <Link to="/leads" className="btn btn-secondary">
          Volver al listado
        </Link>
      </div>
    );
  }

  if (!lead) {
    return <p className="subtitle">Cargando detalle del lead...</p>;
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>{lead.nombre}</h1>
          <p className="subtitle">Lead #{lead.id} — {lead.interes}</p>
        </div>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <Link to={`/leads/${lead.id}/editar`} className="btn btn-secondary">
            Editar datos
          </Link>
          <Link to="/leads" className="btn btn-secondary">
            Volver
          </Link>
        </div>
      </div>

      {statusMsg && <div className="alert-success">{statusMsg}</div>}
      {statusError && <div className="alert-error">{statusError}</div>}

      <Tracker estado={lead.estado} />

      <div className="detail-grid">
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <h2 className="card-title">Datos del lead</h2>
            <span className={`badge badge-${lead.estado}`}>{lead.estado}</span>
          </div>

          <div className="info-list">
            <div className="info-item">
              <span>Correo electrónico</span>
              <strong>{lead.correo}</strong>
            </div>
            <div className="info-item">
              <span>Teléfono / WhatsApp</span>
              <strong>{lead.telefono}</strong>
            </div>
            <div className="info-item">
              <span>Fuente</span>
              <strong>{FUENTE_LABEL[lead.fuente]}</strong>
            </div>
            <div className="info-item">
              <span>Asignado a</span>
              <strong>{lead.asignado_a || "Sin asignar"}</strong>
            </div>
            <div className="info-item" style={{ gridColumn: "1 / -1" }}>
              <span>Interés comercial</span>
              <strong>{lead.interes}</strong>
            </div>
            <div className="info-item" style={{ gridColumn: "1 / -1" }}>
              <span>Mensaje</span>
              <strong>{lead.mensaje || "Sin observaciones adicionales."}</strong>
            </div>
          </div>

          <div className="status-box">
            <label htmlFor="estado-select">Cambiar estado</label>
            <select
              id="estado-select"
              value={nuevoEstado}
              onChange={(e) => setNuevoEstado(e.target.value as LeadEstado)}
            >
              <option value="nuevo">Nuevo</option>
              <option value="contactado">Contactado</option>
              <option value="cotizado">Cotizado</option>
              <option value="ganado">Ganado</option>
              <option value="perdido">Perdido</option>
            </select>
            <button type="button" className="btn btn-primary" onClick={handleEstadoChange}>
              Actualizar estado
            </button>
          </div>
        </div>

        <div className="card">
          <h2 className="card-title" style={{ marginBottom: "1rem" }}>
            Interacciones ({interacciones.length})
          </h2>

          {interError && <div className="alert-error">{interError}</div>}

          <form onSubmit={handleAddInteraccion} style={{ display: "flex", flexDirection: "column", gap: "0.7rem" }}>
            <div className="field-pair">
              <div className="form-group">
                <label htmlFor="tipo">Canal</label>
                <select
                  id="tipo"
                  value={tipo}
                  onChange={(e) => setTipo(e.target.value as InteraccionTipo)}
                >
                  <option value="whatsapp">WhatsApp</option>
                  <option value="llamada">Llamada</option>
                  <option value="correo">Correo</option>
                  <option value="reunion">Reunión</option>
                </select>
              </div>
              <div className="form-group">
                <label htmlFor="fecha">Fecha y hora</label>
                <input
                  id="fecha"
                  type="datetime-local"
                  value={fecha}
                  onChange={(e) => setFecha(e.target.value)}
                />
              </div>
            </div>

            <div className="form-group">
              <label htmlFor="nota">Nota de seguimiento</label>
              <textarea
                id="nota"
                rows={2}
                placeholder="Ej. Se envió cotización de envío aéreo y dirección de bodega en Miami."
                value={nota}
                onChange={(e) => setNota(e.target.value)}
              />
            </div>

            <button type="submit" className="btn btn-primary" style={{ alignSelf: "flex-end" }}>
              Registrar interacción
            </button>
          </form>

          <div className="timeline">
            {interacciones.length === 0 ? (
              <p className="subtitle">Aún no hay interacciones registradas para este lead.</p>
            ) : (
              interacciones.map((item) => (
                <div key={item.id} className="timeline-item">
                  <div className="timeline-meta">
                    <strong>{item.tipo}</strong>
                    <span>{new Date(item.fecha).toLocaleString("es-NI")}</span>
                  </div>
                  <p className="timeline-note">{item.nota}</p>
                  <span className="timeline-by">Registrado por {item.registrado_por}</span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
