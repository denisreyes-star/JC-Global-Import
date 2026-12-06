import { FormEvent, useCallback, useEffect, useState } from "react";
import { ESTADOS_PAQUETE, NEGOCIO } from "../config";
import { cotizar, formatUsd } from "../cotizador";
import { api } from "../services/api";
import { Paquete, PaqueteEstado, PaqueteFormData } from "../types";

const VACIO: PaqueteFormData = {
  cliente_nombre: "",
  cliente_correo: "",
  descripcion: "",
  peso_lb: "",
  modalidad: "aereo",
};

const fecha = (iso: string) =>
  new Date(iso).toLocaleString("es-NI", {
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });

// HU-06 y HU-07 · Panel del personal: registrar paquetes recibidos y actualizar su trayecto.
export function PaquetesPage() {
  const [paquetes, setPaquetes] = useState<Paquete[]>([]);
  const [q, setQ] = useState("");
  const [estado, setEstado] = useState("");
  const [cargando, setCargando] = useState(true);
  const [errorLista, setErrorLista] = useState("");
  const [avisoEstado, setAvisoEstado] = useState("");
  const [errorEstado, setErrorEstado] = useState("");

  const [form, setForm] = useState<PaqueteFormData>(VACIO);
  const [errores, setErrores] = useState<Record<string, string>>({});
  const [errorEnvio, setErrorEnvio] = useState("");
  const [registrado, setRegistrado] = useState("");
  const [enviando, setEnviando] = useState(false);

  const cargar = useCallback(() => {
    setCargando(true);
    api
      .getPaquetes({ q, estado })
      .then((data) => {
        setPaquetes(data);
        setErrorLista("");
      })
      .catch((err) => setErrorLista(err instanceof Error ? err.message : "No se pudieron cargar los paquetes."))
      .finally(() => setCargando(false));
  }, [q, estado]);

  useEffect(() => {
    const t = setTimeout(cargar, 250);
    return () => clearTimeout(t);
  }, [cargar]);

  // Costo en vivo con la misma regla RN-04 que usa el servidor.
  const vista = cotizar(form.peso_lb, form.modalidad);

  const registrar = async (e: FormEvent) => {
    e.preventDefault();
    setRegistrado("");
    setErrorEnvio("");
    const nuevos: Record<string, string> = {};
    if (!form.cliente_nombre.trim()) nuevos.cliente_nombre = "Escribe el nombre del cliente.";
    if (!form.descripcion.trim()) nuevos.descripcion = "Describe el contenido del paquete.";
    if (vista.estado === "vacio") nuevos.peso_lb = "Escribe el peso en libras.";
    else if (vista.estado === "invalido") nuevos.peso_lb = vista.mensaje;
    setErrores(nuevos);
    if (Object.keys(nuevos).length > 0) return;

    setEnviando(true);
    try {
      const creado = await api.createPaquete({
        ...form,
        cliente_nombre: form.cliente_nombre.trim(),
        cliente_correo: form.cliente_correo.trim(),
        descripcion: form.descripcion.trim(),
        peso_lb: form.peso_lb.trim().replace(",", "."),
      });
      setRegistrado(`Paquete registrado. Guía ${creado.guia} · costo US$${creado.costo_usd}.`);
      setForm(VACIO);
      cargar();
    } catch (err) {
      setErrorEnvio(err instanceof Error ? err.message : "No se pudo registrar el paquete.");
    } finally {
      setEnviando(false);
    }
  };

  const cambiarEstado = async (p: Paquete, nuevo: PaqueteEstado) => {
    setRegistrado("");
    setAvisoEstado("");
    setErrorEstado("");
    try {
      const actualizado = await api.updatePaqueteEstado(p.id, nuevo);
      setPaquetes((prev) => prev.map((x) => (x.id === p.id ? actualizado : x)));
      setAvisoEstado(`Guía ${p.guia}: ahora está en ${actualizado.estado_display}.`);
    } catch (err) {
      setErrorEstado(err instanceof Error ? err.message : "No se pudo actualizar el estado.");
    }
  };

  const selectorEstado = (p: Paquete) => (
    <select
      aria-label={`Estado de la guía ${p.guia}`}
      value={p.estado}
      onChange={(e) => cambiarEstado(p, e.target.value as PaqueteEstado)}
    >
      {ESTADOS_PAQUETE.map((e) => (
        <option key={e.id} value={e.id}>
          {e.etiqueta}
        </option>
      ))}
    </select>
  );

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Paquetes</h1>
          <p className="subtitle">Registra los paquetes que llegan a bodega y actualiza su trayecto.</p>
        </div>
      </div>

      <div className="card paquete-form-card">
        <h2 className="card-title">Registrar paquete</h2>
        {errorEnvio && <div className="alert-error">{errorEnvio}</div>}
        {registrado && (
          <div className="alert-success" role="status">
            {registrado}
          </div>
        )}
        <form onSubmit={registrar} noValidate className="form-grid">
          <div className="form-group">
            <label htmlFor="pq-cliente">Cliente *</label>
            <input
              id="pq-cliente"
              type="text"
              value={form.cliente_nombre}
              onChange={(e) => setForm({ ...form, cliente_nombre: e.target.value })}
            />
            {errores.cliente_nombre && <span className="error-text">{errores.cliente_nombre}</span>}
          </div>
          <div className="form-group">
            <label htmlFor="pq-correo">Correo del cliente</label>
            <input
              id="pq-correo"
              type="email"
              value={form.cliente_correo}
              onChange={(e) => setForm({ ...form, cliente_correo: e.target.value })}
            />
          </div>
          <div className="form-group">
            <label htmlFor="pq-desc">Contenido *</label>
            <input
              id="pq-desc"
              type="text"
              placeholder="Ej. Ropa de SHEIN"
              value={form.descripcion}
              onChange={(e) => setForm({ ...form, descripcion: e.target.value })}
            />
            {errores.descripcion && <span className="error-text">{errores.descripcion}</span>}
          </div>
          <div className="field-pair">
            <div className="form-group">
              <label htmlFor="pq-peso">Peso (lb) *</label>
              <input
                id="pq-peso"
                type="text"
                inputMode="decimal"
                placeholder="Ej. 12.5"
                value={form.peso_lb}
                onChange={(e) => setForm({ ...form, peso_lb: e.target.value })}
              />
              {errores.peso_lb && <span className="error-text">{errores.peso_lb}</span>}
            </div>
            <div className="form-group">
              <label htmlFor="pq-modalidad">Modalidad *</label>
              <select
                id="pq-modalidad"
                value={form.modalidad}
                onChange={(e) =>
                  setForm({ ...form, modalidad: e.target.value as PaqueteFormData["modalidad"] })
                }
              >
                {NEGOCIO.modalidades.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.etiqueta} ({formatUsd(m.usdPorLibra)}/lb)
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className="form-group full paquete-costo" aria-live="polite">
            {vista.estado === "ok" ? (
              <>
                Costo calculado: <strong>{formatUsd(vista.total)}</strong>
                {vista.minimoAplicado && ` (se cobra el mínimo de ${NEGOCIO.pesoMinimoLb} lb)`}
              </>
            ) : (
              "El costo se calcula al escribir el peso."
            )}
          </div>
          <div className="form-group full">
            <button type="submit" className="btn btn-primary" disabled={enviando}>
              {enviando ? "Registrando..." : "Registrar paquete"}
            </button>
          </div>
        </form>
      </div>

      <div className="card">
        <div className="filters-bar">
          <input
            type="text"
            placeholder="Buscar por guía, cliente o contenido..."
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
          <select value={estado} onChange={(e) => setEstado(e.target.value)}>
            <option value="">Todos los estados</option>
            {ESTADOS_PAQUETE.map((e) => (
              <option key={e.id} value={e.id}>
                {e.etiqueta}
              </option>
            ))}
          </select>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => {
              setQ("");
              setEstado("");
            }}
          >
            Limpiar
          </button>
        </div>

        {avisoEstado && (
          <div className="alert-success" role="status">
            {avisoEstado}
          </div>
        )}
        {errorEstado && <div className="alert-error">{errorEstado}</div>}

        {cargando ? (
          <p className="subtitle">Cargando paquetes...</p>
        ) : errorLista ? (
          <div className="alert-error">{errorLista}</div>
        ) : paquetes.length === 0 ? (
          <p className="subtitle">No hay paquetes con los filtros aplicados.</p>
        ) : (
          <>
            <div className="table-wrap desktop-table">
              <table>
                <thead>
                  <tr>
                    <th>Guía</th>
                    <th>Cliente</th>
                    <th>Peso y costo</th>
                    <th>Estado</th>
                    <th>Actualizado</th>
                  </tr>
                </thead>
                <tbody>
                  {paquetes.map((p) => (
                    <tr key={p.id}>
                      <td>
                        <strong>{p.guia}</strong>
                      </td>
                      <td>
                        <strong>{p.cliente_nombre}</strong>
                        <div className="subtitle" style={{ fontSize: "0.78rem" }}>
                          {p.descripcion}
                        </div>
                      </td>
                      <td className="nowrap">
                        {p.peso_lb} lb · US${p.costo_usd}
                        <div className="subtitle" style={{ fontSize: "0.78rem" }}>
                          {p.modalidad === "aereo" ? "Aéreo" : "Marítimo"}
                        </div>
                      </td>
                      <td>{selectorEstado(p)}</td>
                      <td className="nowrap">{fecha(p.actualizado_en)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="mobile-cards">
              {paquetes.map((p) => (
                <div key={p.id} className="lead-mobile-card">
                  <strong>{p.guia}</strong>
                  <p className="subtitle" style={{ margin: "0.25rem 0 0.5rem" }}>
                    {p.cliente_nombre} · {p.descripcion}
                  </p>
                  <p style={{ margin: "0 0 0.6rem", fontSize: "0.9rem" }}>
                    {p.peso_lb} lb · US${p.costo_usd} · {p.modalidad === "aereo" ? "Aéreo" : "Marítimo"}
                  </p>
                  {selectorEstado(p)}
                </div>
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
