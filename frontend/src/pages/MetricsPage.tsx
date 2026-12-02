import { useEffect, useState } from "react";
import { api } from "../services/api";
import { LeadEstado, LeadFuente, Metricas } from "../types";

const ESTADO_COLORS: Record<LeadEstado, string> = {
  nuevo: "#2563eb",
  contactado: "#d97706",
  cotizado: "#4f46e5",
  ganado: "#16a34a",
  perdido: "#dc2626",
};

const FUENTE_COLORS: Record<LeadFuente, string> = {
  landing: "#0f2a4a",
  instagram: "#db2777",
  facebook: "#2563eb",
  whatsapp: "#16a34a",
  referido: "#7c3aed",
  otro: "#64748b",
};

export function MetricsPage() {
  const [metricas, setMetricas] = useState<Metricas | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .getMetricas()
      .then(setMetricas)
      .catch((err) => {
        setError(err instanceof Error ? err.message : "No se pudieron cargar las métricas.");
      });
  }, []);

  if (error) {
    return <div className="alert-error">{error}</div>;
  }

  if (!metricas) {
    return <p className="subtitle">Cargando métricas...</p>;
  }

  const estadosEntries = Object.entries(metricas.por_estado) as [LeadEstado, number][];
  const fuentesEntries = Object.entries(metricas.por_fuente) as [LeadFuente, number][];
  const maxEstado = Math.max(...estadosEntries.map(([, v]) => v), 1);
  const maxFuente = Math.max(...fuentesEntries.map(([, v]) => v), 1);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Panel de Métricas</h1>
          <p className="subtitle">Resumen del embudo comercial y rendimiento por canal</p>
        </div>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Total de Leads</div>
          <div className="kpi-value">{metricas.total_leads}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Leads Ganados</div>
          <div className="kpi-value" style={{ color: "#15803d" }}>
            {metricas.por_estado.ganado}
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">En Negociación</div>
          <div className="kpi-value" style={{ color: "#4338ca" }}>
            {metricas.por_estado.contactado + metricas.por_estado.cotizado}
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Tasa de Conversión</div>
          <div className="kpi-value" style={{ color: "#1d76db" }}>
            {metricas.tasa_conversion}%
          </div>
        </div>
      </div>

      <div className="charts-grid">
        <div className="card">
          <h2 style={{ fontSize: "1.05rem", color: "var(--navy)", marginBottom: "1rem" }}>
            Leads por Estado (Pipeline)
          </h2>
          {estadosEntries.map(([estado, count]) => (
            <div key={estado} className="bar-row">
              <div className="bar-header">
                <strong>{estado}</strong>
                <span>
                  {count} ({metricas.total_leads ? Math.round((count / metricas.total_leads) * 100) : 0}%)
                </span>
              </div>
              <div className="bar-track">
                <div
                  className="bar-fill"
                  style={{
                    width: `${(count / maxEstado) * 100}%`,
                    background: ESTADO_COLORS[estado],
                  }}
                />
              </div>
            </div>
          ))}
        </div>

        <div className="card">
          <h2 style={{ fontSize: "1.05rem", color: "var(--navy)", marginBottom: "1rem" }}>
            Leads por Fuente de Captación
          </h2>
          {fuentesEntries.map(([fuente, count]) => (
            <div key={fuente} className="bar-row">
              <div className="bar-header">
                <strong>{fuente}</strong>
                <span>{count} leads</span>
              </div>
              <div className="bar-track">
                <div
                  className="bar-fill"
                  style={{
                    width: `${(count / maxFuente) * 100}%`,
                    background: FUENTE_COLORS[fuente],
                  }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
