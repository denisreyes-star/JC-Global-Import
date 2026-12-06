import { FormEvent, useState } from "react";
import { ESTADOS_PAQUETE } from "../config";
import { api } from "../services/api";
import { Rastreo } from "../types";

// HU-05 · Rastreo público: el cliente escribe su guía y ve en qué punto del trayecto está su paquete.
export function RastreoPaquete() {
  const [guia, setGuia] = useState("");
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState("");
  const [resultado, setResultado] = useState<Rastreo | null>(null);

  const consultar = async (e: FormEvent) => {
    e.preventDefault();
    setResultado(null);
    if (!guia.trim()) {
      setError("Escribe el número de guía de tu paquete.");
      return;
    }
    setError("");
    setCargando(true);
    try {
      setResultado(await api.rastrear(guia));
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo consultar el paquete.");
    } finally {
      setCargando(false);
    }
  };

  const actual = resultado ? ESTADOS_PAQUETE.findIndex((e) => e.id === resultado.estado) : -1;

  return (
    <div className="card rastreo">
      <form onSubmit={consultar} noValidate className="rastreo-form">
        <div className="form-group">
          <label htmlFor="rastreo-guia">Número de guía</label>
          <input
            id="rastreo-guia"
            type="text"
            autoComplete="off"
            placeholder="Ej. JCG-100001"
            value={guia}
            onChange={(e) => setGuia(e.target.value)}
          />
        </div>
        <button type="submit" className="btn btn-primary" disabled={cargando}>
          {cargando ? "Consultando..." : "Consultar paquete"}
        </button>
      </form>

      <div aria-live="polite">
        {error && <div className="alert-error">{error}</div>}
        {resultado && (
          <div className="rastreo-resultado">
            <ol className="tracker" aria-label="Estado del paquete">
              {ESTADOS_PAQUETE.map((paso, i) => (
                <li
                  key={paso.id}
                  className={i < actual ? "done" : i === actual ? "current" : ""}
                  aria-current={i === actual ? "step" : undefined}
                  style={{ "--i": i } as React.CSSProperties}
                >
                  <span className="tracker-dot" />
                  {paso.etiqueta}
                </li>
              ))}
            </ol>
            <p className="rastreo-estado">
              Guía {resultado.guia}: <strong>{resultado.estado_display}</strong>
            </p>
            <p className="cotizador-ayuda">
              {resultado.modalidad_display} · {resultado.peso_lb} lb · US${resultado.costo_usd} ·
              actualizado el{" "}
              {new Date(resultado.actualizado_en).toLocaleString("es-NI", {
                day: "2-digit",
                month: "short",
                year: "numeric",
                hour: "numeric",
                minute: "2-digit",
              })}
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
