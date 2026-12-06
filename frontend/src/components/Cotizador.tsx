import { useState } from "react";
import { ModalidadId, NEGOCIO } from "../config";
import { cotizar, formatUsd } from "../cotizador";

// HU-11 · Cotizador de envíos: el costo se recalcula en vivo al cambiar el peso o la modalidad.
export function Cotizador() {
  const [peso, setPeso] = useState("");
  const [modalidad, setModalidad] = useState<ModalidadId>(NEGOCIO.modalidades[0].id);
  const resultado = cotizar(peso, modalidad);
  const actual = NEGOCIO.modalidades.find((m) => m.id === modalidad)!;

  return (
    <div className="card cotizador">
      <div className="form-group">
        <label htmlFor="cot-peso">Peso del paquete (libras)</label>
        <input
          id="cot-peso"
          type="text"
          inputMode="decimal"
          autoComplete="off"
          placeholder="Ej. 12.5"
          value={peso}
          aria-invalid={resultado.estado === "invalido"}
          aria-describedby="cot-resultado"
          onChange={(e) => setPeso(e.target.value)}
        />
      </div>

      <fieldset className="cotizador-modalidades">
        <legend>Modalidad de envío</legend>
        {NEGOCIO.modalidades.map((m) => (
          <label key={m.id} className={m.id === modalidad ? "chip chip-on" : "chip"}>
            <input
              type="radio"
              name="modalidad"
              value={m.id}
              checked={m.id === modalidad}
              onChange={() => setModalidad(m.id)}
            />
            <span>{m.etiqueta}</span>
            <small>{formatUsd(m.usdPorLibra)} por libra</small>
          </label>
        ))}
      </fieldset>

      <div id="cot-resultado" className="cotizador-resultado" aria-live="polite">
        {resultado.estado === "vacio" && (
          <p className="cotizador-ayuda">Escribe el peso para ver el costo estimado.</p>
        )}
        {resultado.estado === "invalido" && (
          <p className="error-text">{resultado.mensaje}</p>
        )}
        {resultado.estado === "ok" && (
          <>
            <p className="cotizador-total">{formatUsd(resultado.total)}</p>
            {resultado.minimoAplicado && (
              <p className="cotizador-aviso" role="status">
                Tu paquete pesa menos de {NEGOCIO.pesoMinimoLb} lb, así que se cobra el mínimo de{" "}
                {NEGOCIO.pesoMinimoLb} libra.
              </p>
            )}
            <p className="cotizador-detalle">
              {resultado.pesoCobrado} lb × {formatUsd(resultado.tarifa)} por libra ({actual.etiqueta})
            </p>
            <p className="cotizador-ayuda">
              {actual.tiempo} · {actual.frecuencia}. {NEGOCIO.incluye} incluidos.
            </p>
            <p className="cotizador-ayuda">
              Costo estimado. El valor final se confirma cuando pesamos tu paquete.{" "}
              {NEGOCIO.notaElectronicos}
            </p>
            <a href="#contacto" className="btn btn-primary">
              Pedir esta cotización
            </a>
          </>
        )}
      </div>
    </div>
  );
}
