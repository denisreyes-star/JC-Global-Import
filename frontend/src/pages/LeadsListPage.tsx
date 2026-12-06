import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AvisoError } from "../components/AvisoError";
import { api, esErrorReintentable } from "../services/api";
import { FUENTE_LABEL } from "../labels";
import { Lead } from "../types";

export function LeadsListPage() {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [q, setQ] = useState("");
  const [estado, setEstado] = useState("");
  const [fuente, setFuente] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reintentable, setReintentable] = useState(false);
  const [intento, setIntento] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    api
      .getLeads({ q, estado, fuente })
      .then((data) => {
        if (active) setLeads(data);
      })
      .catch((err) => {
        if (active) {
          setLeads([]);
          setError(err instanceof Error ? err.message : "No se pudieron cargar los leads.");
          setReintentable(esErrorReintentable(err));
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [q, estado, fuente, intento]);

  const formatDate = (iso: string) =>
    new Date(iso).toLocaleString("es-NI", {
      day: "2-digit",
      month: "short",
      year: "numeric",
      hour: "numeric",
      minute: "2-digit",
    });

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Leads</h1>
          <p className="subtitle">
            Mostrando {leads.length} prospecto{leads.length === 1 ? "" : "s"}
          </p>
        </div>
        <Link to="/leads/nuevo" className="btn btn-primary">
          Registrar lead
        </Link>
      </div>

      <div className="card">
        <div className="filters-bar">
          <input
            type="text"
            placeholder="Buscar por nombre, correo o interés..."
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
          <select value={estado} onChange={(e) => setEstado(e.target.value)}>
            <option value="">Todos los estados</option>
            <option value="nuevo">Nuevo</option>
            <option value="contactado">Contactado</option>
            <option value="cotizado">Cotizado</option>
            <option value="ganado">Ganado</option>
            <option value="perdido">Perdido</option>
          </select>
          <select value={fuente} onChange={(e) => setFuente(e.target.value)}>
            <option value="">Todas las fuentes</option>
            <option value="landing">Landing</option>
            <option value="instagram">Instagram</option>
            <option value="facebook">Facebook</option>
            <option value="whatsapp">WhatsApp</option>
            <option value="referido">Referido</option>
            <option value="otro">Otro</option>
          </select>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => {
              setQ("");
              setEstado("");
              setFuente("");
            }}
          >
            Limpiar
          </button>
        </div>

        {loading ? (
          <p className="subtitle" role="status">Cargando leads...</p>
        ) : error ? (
          <AvisoError mensaje={error} onReintentar={reintentable ? () => setIntento((n) => n + 1) : undefined} />
        ) : leads.length === 0 ? (
          <p className="subtitle">No se encontraron leads con los filtros aplicados.</p>
        ) : (
          <>
            <div className="table-wrap desktop-table">
              <table>
                <thead>
                  <tr>
                    <th>Nombre</th>
                    <th>Interés</th>
                    <th>Fuente</th>
                    <th>Estado</th>
                    <th>Responsable</th>
                    <th>Fecha</th>
                    <th>Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {leads.map((lead) => (
                    <tr key={lead.id}>
                      <td>
                        <strong>{lead.nombre}</strong>
                        <div className="subtitle" style={{ fontSize: "0.78rem" }}>
                          {lead.correo}
                        </div>
                      </td>
                      <td>{lead.interes}</td>
                      <td>
                        <span className="badge badge-source">{FUENTE_LABEL[lead.fuente]}</span>
                      </td>
                      <td>
                        <span className={`badge badge-${lead.estado}`}>{lead.estado}</span>
                      </td>
                      <td>{lead.asignado_a || <span className="subtitle">Sin asignar</span>}</td>
                      <td className="nowrap">{formatDate(lead.creado_en)}</td>
                      <td>
                        <div className="actions-cell">
                          <Link to={`/leads/${lead.id}`} className="btn btn-soft btn-sm">
                            Detalle
                          </Link>
                          <Link to={`/leads/${lead.id}/editar`} className="btn btn-secondary btn-sm">
                            Editar
                          </Link>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="mobile-cards">
              {leads.map((lead) => (
                <div key={lead.id} className="lead-mobile-card">
                  <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem" }}>
                    <strong>{lead.nombre}</strong>
                    <span className={`badge badge-${lead.estado}`}>{lead.estado}</span>
                  </div>
                  <p className="subtitle" style={{ margin: "0.25rem 0 0.5rem" }}>
                    {lead.interes}
                  </p>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", fontSize: "0.8rem", marginBottom: "0.65rem" }}>
                    <span className="badge badge-source">{FUENTE_LABEL[lead.fuente]}</span>
                    <span className="subtitle">{formatDate(lead.creado_en)}</span>
                  </div>
                  <div className="actions-cell">
                    <Link to={`/leads/${lead.id}`} className="btn btn-soft btn-sm" style={{ flex: 1 }}>
                      Ver detalle
                    </Link>
                    <Link to={`/leads/${lead.id}/editar`} className="btn btn-secondary btn-sm" style={{ flex: 1 }}>
                      Editar
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
