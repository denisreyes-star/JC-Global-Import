import { FormEvent, useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { AvisoError } from "../components/AvisoError";
import { ApiError, api, esErrorReintentable } from "../services/api";
import { ESTADO_LABEL, FUENTE_LABEL, TIPO_LABEL, TRANSICIONES } from "../labels";
import { CanalManual, Interaccion, Lead, LeadEstado, Usuario } from "../types";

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
  const [usuarios, setUsuarios] = useState<Usuario[]>([]);
  const [asignar, setAsignar] = useState("");
  const [statusMsg, setStatusMsg] = useState("");
  const [statusError, setStatusError] = useState("");
  const [statusRetry, setStatusRetry] = useState<(() => void) | undefined>(undefined);
  const [actualizando, setActualizando] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [loadRetry, setLoadRetry] = useState(false);

  const [tipo, setTipo] = useState<CanalManual>("whatsapp");
  const [nota, setNota] = useState("");
  const [fecha, setFecha] = useState(nowForDatetimeLocal);
  const [interError, setInterError] = useState("");
  const [notaError, setNotaError] = useState("");
  const [guardando, setGuardando] = useState(false);

  const usuario = api.getCurrentUser();
  const esAdmin = api.isAdmin();
  // RN-06: el Vendedor gestiona solo los leads asignados a él; el Administrador, todos.
  const puedeGestionar = Boolean(lead) && (esAdmin || lead?.asignado_a === usuario?.username);
  const sinResponsable = Boolean(lead) && lead?.asignado_a === null;

  const cargar = useCallback(() => {
    setLoadError("");
    setLoadRetry(false);
    Promise.all([
      api.getLeadById(leadId),
      api.getInteracciones(leadId),
      api.isAdmin() ? api.getUsuarios() : Promise.resolve([] as Usuario[]),
    ])
      .then(([leadData, interData, users]) => {
        setLead(leadData);
        setInteracciones(interData);
        setUsuarios(users);
        setAsignar(leadData.asignado_a ?? "");
      })
      .catch((err) => {
        setLoadError(err instanceof Error ? err.message : "No se pudo cargar el lead.");
        setLoadRetry(esErrorReintentable(err));
      });
  }, [leadId]);

  useEffect(() => {
    cargar();
  }, [cargar]);

  const recargarHistorial = async () => {
    try {
      setInteracciones(await api.getInteracciones(leadId));
    } catch {
      /* el historial se actualizará en la próxima carga */
    }
  };

  const mostrarErrorAccion = (err: unknown, reintento: () => void, porDefecto: string) => {
    setStatusError(err instanceof Error ? err.message : porDefecto);
    setStatusRetry(esErrorReintentable(err) ? () => reintento : undefined);
  };

  const handleEstadoChange = async (destino: LeadEstado) => {
    if (!lead) return;
    setStatusError("");
    setStatusRetry(undefined);
    setActualizando(true);
    try {
      const updated = await api.updateLeadEstado(lead.id, destino);
      setLead(updated);
      setStatusMsg(`Estado actualizado a «${ESTADO_LABEL[updated.estado]}».`);
      setTimeout(() => setStatusMsg(""), 3000);
      await recargarHistorial();
    } catch (err) {
      mostrarErrorAccion(err, () => handleEstadoChange(destino), "No se pudo actualizar el estado.");
    } finally {
      setActualizando(false);
    }
  };

  const handleAsignar = async (username: string | null) => {
    if (!lead) return;
    setStatusError("");
    setStatusRetry(undefined);
    setActualizando(true);
    try {
      const updated = await api.asignarLead(lead.id, username);
      setLead(updated);
      setAsignar(updated.asignado_a ?? "");
      setStatusMsg(
        updated.asignado_a ? `Lead asignado a ${updated.asignado_a}.` : "Lead sin responsable."
      );
      setTimeout(() => setStatusMsg(""), 3000);
    } catch (err) {
      mostrarErrorAccion(err, () => handleAsignar(username), "No se pudo asignar el lead.");
    } finally {
      setActualizando(false);
    }
  };

  const handleAddInteraccion = async (e: FormEvent) => {
    e.preventDefault();
    setInterError("");
    setNotaError("");
    if (!nota.trim()) {
      setNotaError("Escribe una nota para registrar la interacción.");
      return;
    }
    setGuardando(true);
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
      if (err instanceof ApiError && err.fieldErrors.nota) {
        setNotaError(err.fieldErrors.nota);
      } else {
        setInterError(err instanceof Error ? err.message : "No se pudo registrar la interacción.");
      }
    } finally {
      setGuardando(false);
    }
  };

  if (loadError) {
    return (
      <div>
        <AvisoError mensaje={loadError} onReintentar={loadRetry ? cargar : undefined} />
        <Link to="/leads" className="btn btn-secondary">
          Volver al listado
        </Link>
      </div>
    );
  }

  if (!lead) {
    return (
      <p className="subtitle" role="status">
        Cargando detalle del lead...
      </p>
    );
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
      {statusError && <AvisoError mensaje={statusError} onReintentar={statusRetry} />}

      <Tracker estado={lead.estado} />

      <div className="detail-grid">
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <h2 className="card-title">Datos del lead</h2>
            <span className={`badge badge-${lead.estado}`}>{ESTADO_LABEL[lead.estado]}</span>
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

          {puedeGestionar ? (
            <div className="status-box">
              <label>Mover en el pipeline</label>
              {TRANSICIONES[lead.estado].length > 0 ? (
                <div className="status-actions">
                  {TRANSICIONES[lead.estado].map((destino) => (
                    <button
                      key={destino}
                      type="button"
                      className={`btn btn-sm ${destino === "perdido" ? "btn-lost" : "btn-primary"}`}
                      disabled={actualizando}
                      onClick={() => handleEstadoChange(destino)}
                    >
                      {actualizando ? "Actualizando..." : `Pasar a ${ESTADO_LABEL[destino]}`}
                    </button>
                  ))}
                </div>
              ) : (
                <p className="status-help">
                  Este lead está {ESTADO_LABEL[lead.estado].toLowerCase()}: es un estado final y ya no admite cambios.
                </p>
              )}
            </div>
          ) : sinResponsable ? (
            <div className="status-box">
              <p className="status-help">
                Este lead aún no tiene responsable. Asígnatelo para poder gestionarlo.
              </p>
              <button
                type="button"
                className="btn btn-primary btn-sm"
                disabled={actualizando}
                onClick={() => handleAsignar(usuario?.username ?? null)}
              >
                {actualizando ? "Asignando..." : "Asignarme este lead"}
              </button>
            </div>
          ) : (
            <p className="readonly-note">Solo lectura: este lead está asignado a otro usuario.</p>
          )}

          {esAdmin && (
            <div className="assign-box">
              <label htmlFor="asignar-select">Responsable</label>
              <select
                id="asignar-select"
                value={asignar}
                onChange={(e) => setAsignar(e.target.value)}
              >
                <option value="">Sin asignar</option>
                {usuarios.map((u) => (
                  <option key={u.id} value={u.username}>
                    {u.username} ({u.rol})
                  </option>
                ))}
              </select>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                disabled={actualizando || asignar === (lead.asignado_a ?? "")}
                onClick={() => handleAsignar(asignar || null)}
              >
                Asignar
              </button>
            </div>
          )}
        </div>

        <div className="card">
          <h2 className="card-title" style={{ marginBottom: "1rem" }}>
            Interacciones ({interacciones.length})
          </h2>

          {interError && <AvisoError mensaje={interError} />}

          {puedeGestionar ? (
          <form onSubmit={handleAddInteraccion} style={{ display: "flex", flexDirection: "column", gap: "0.7rem" }} noValidate>
            <div className="field-pair">
              <div className="form-group">
                <label htmlFor="tipo">Canal</label>
                <select
                  id="tipo"
                  value={tipo}
                  onChange={(e) => setTipo(e.target.value as CanalManual)}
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
                aria-invalid={Boolean(notaError)}
                aria-describedby={notaError ? "nota-error" : undefined}
              />
              {notaError && (
                <span id="nota-error" className="error-text">
                  {notaError}
                </span>
              )}
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              style={{ alignSelf: "flex-end" }}
              disabled={guardando}
            >
              {guardando ? "Registrando..." : "Registrar interacción"}
            </button>
          </form>
          ) : (
            <p className="readonly-note">
              Para registrar interacciones, el lead debe estar asignado a ti.
            </p>
          )}

          <div className="timeline">
            {interacciones.length === 0 ? (
              <p className="subtitle">Aún no hay interacciones registradas para este lead.</p>
            ) : (
              interacciones.map((item) => (
                <div
                  key={item.id}
                  className={`timeline-item${item.tipo === "cambio_estado" ? " auto" : ""}`}
                >
                  <div className="timeline-meta">
                    <strong>{TIPO_LABEL[item.tipo]}</strong>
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
