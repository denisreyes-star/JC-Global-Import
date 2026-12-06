import { useCallback, useEffect, useState } from "react";
import { AvisoError } from "../components/AvisoError";
import { api, esErrorReintentable } from "../services/api";
import { FUENTE_LABEL } from "../labels";
import { LeadEstado, LeadFuente, Metricas } from "../types";

// Los mismos colores que las etiquetas de estado del listado.
const ESTADO_COLORS: Record<LeadEstado, string> = {
  nuevo: "#2f7fd0",
  contactado: "#e39a00",
  cotizado: "#6f63e0",
  ganado: "#1e9e5e",
  perdido: "#d2493f",
};

// Las fuentes se comparan por cantidad, no por categoría: un solo color.
const FUENTE_COLOR = "#1558a8";

export function MetricsPage() {
  const [metricas, setMetricas] = useState<Metricas | null>(null);
  const [error, setError] = useState("");
  const [reintentable, setReintentable] = useState(false);

  const cargar = useCallback(() => {
    setError("");
    api
      .getMetricas()
      .then(setMetricas)
      .catch((err) => {
        setError(err instanceof Error ? err.message : "No se pudieron cargar las métricas.");
        setReintentable(esErrorReintentable(err));
      });
  }, []);

  useEffect(() => {
    cargar();
  }, [cargar]);

  if (error) {
    return <AvisoError mensaje={error} onReintentar={reintentable ? cargar : undefined} />;
  }

  if (!metricas) {
    return (
      <p className="subtitle" role="status">
        Cargando métricas...
      </p>
    );
  }

  const estadosEntries = Object.entries(metricas.por_estado) as [LeadEstado, number][];
  const fuentesEntries = (Object.entries(metricas.por_fuente) as [LeadFuente, number][]).sort(
    (a, b) => b[1] - a[1]
  );
  const maxEstado = Math.max(...estadosEntries.map(([, v]) => v), 1);
  const maxFuente = Math.max(...fuentesEntries.map(([, v]) => v), 1);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Métricas</h1>
          <p className="subtitle">
            {api.isAdmin()
              ? "Resumen del embudo comercial de todo el negocio y rendimiento por canal"
              : "Resumen de tus leads asignados y su rendimiento por canal"}
          </p>
        </div>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <div className="kpi-label">Total de leads</div>
          <div className="kpi-value">{metricas.total_leads}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Leads ganados</div>
          <div className="kpi-value kpi-won">{metricas.por_estado.ganado}</div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">En negociación</div>
          <div className="kpi-value">
            {metricas.por_estado.contactado + metricas.por_estado.cotizado}
          </div>
        </div>
        <div className="kpi-card">
          <div className="kpi-label">Tasa de conversión</div>
          <div className="kpi-value kpi-rate">{metricas.tasa_conversion}%</div>
        </div>
      </div>

      <div className="charts-grid">
        <div className="card">
          <h2 className="card-title" style={{ marginBottom: "1.2rem" }}>
            Leads por estado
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
          <h2 className="card-title" style={{ marginBottom: "1.2rem" }}>
            Leads por fuente de captación
          </h2>
          {fuentesEntries.map(([fuente, count]) => (
            <div key={fuente} className="bar-row">
              <div className="bar-header">
                <strong>{FUENTE_LABEL[fuente]}</strong>
                <span>
                  {count} {count === 1 ? "lead" : "leads"}
                </span>
              </div>
              <div className="bar-track">
                <div
                  className="bar-fill"
                  style={{
                    width: `${(count / maxFuente) * 100}%`,
                    background: FUENTE_COLOR,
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
