import { FormEvent, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { AvisoError } from "../components/AvisoError";
import { ApiError, api, esErrorReintentable } from "../services/api";
import { LeadFormData, LeadFuente } from "../types";

const EMPTY_FORM: LeadFormData = {
  nombre: "",
  correo: "",
  telefono: "",
  interes: "",
  mensaje: "",
  fuente: "instagram",
};

export function LeadFormPage() {
  const { id } = useParams();
  const isEdit = Boolean(id);
  const navigate = useNavigate();

  const [form, setForm] = useState<LeadFormData>(EMPTY_FORM);
  const [errors, setErrors] = useState<Partial<Record<keyof LeadFormData, string>>>({});
  const [submitError, setSubmitError] = useState("");
  const [saving, setSaving] = useState(false);
  const [reintentable, setReintentable] = useState(false);

  useEffect(() => {
    if (isEdit && id) {
      api
        .getLeadById(Number(id))
        .then((lead) => {
          setForm({
            nombre: lead.nombre,
            correo: lead.correo,
            telefono: lead.telefono,
            interes: lead.interes,
            mensaje: lead.mensaje,
            fuente: lead.fuente,
          });
        })
        .catch((err) =>
          setSubmitError(err instanceof Error ? err.message : "No se pudo cargar el lead solicitado.")
        );
    }
  }, [id, isEdit]);

  const validate = (): boolean => {
    const nextErrors: Partial<Record<keyof LeadFormData, string>> = {};
    if (!form.nombre.trim()) nextErrors.nombre = "El nombre es obligatorio.";
    if (!form.correo.trim()) {
      nextErrors.correo = "El correo electrónico es obligatorio.";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.correo.trim())) {
      nextErrors.correo = "Ingresa un correo electrónico válido.";
    }
    if (!form.telefono.trim()) nextErrors.telefono = "El teléfono es obligatorio.";
    if (!form.interes.trim()) nextErrors.interes = "El interés o servicio es obligatorio.";
    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSubmitError("");
    if (!validate()) return;
    await doSubmit();
  };

  const doSubmit = async () => {
    setSubmitError("");
    setSaving(true);
    try {
      if (isEdit && id) {
        await api.updateLead(Number(id), form);
        navigate(`/leads/${id}`);
      } else {
        const created = await api.createLead(form);
        navigate(`/leads/${created.id}`);
      }
    } catch (err) {
      // 400: el mensaje de cada campo se muestra junto a su campo.
      if (err instanceof ApiError && err.status === 400 && Object.keys(err.fieldErrors).length > 0) {
        const delServidor: Partial<Record<keyof LeadFormData, string>> = {};
        const generales: string[] = [];
        for (const [campo, mensaje] of Object.entries(err.fieldErrors)) {
          if (campo in EMPTY_FORM) delServidor[campo as keyof LeadFormData] = mensaje;
          else generales.push(mensaje);
        }
        setErrors(delServidor);
        setSubmitError(generales.join(" "));
        setReintentable(false);
      } else {
        setSubmitError(err instanceof Error ? err.message : "Error al guardar el lead.");
        setReintentable(esErrorReintentable(err));
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>{isEdit ? "Editar lead" : "Registrar lead"}</h1>
          <p className="subtitle">
            {isEdit
              ? "Actualiza la información de contacto o interés del prospecto."
              : "El nuevo lead se creará automáticamente con estado «nuevo»."}
          </p>
        </div>
        <Link to="/leads" className="btn btn-secondary">
          Volver al listado
        </Link>
      </div>

      <div className="card">
        {submitError && (
          <AvisoError
            mensaje={submitError}
            onReintentar={reintentable ? () => void doSubmit() : undefined}
          />
        )}

        <form onSubmit={handleSubmit} className="form-grid" noValidate>
          <div className="form-group">
            <label htmlFor="nombre">Nombre completo *</label>
            <input
              id="nombre"
              type="text"
              value={form.nombre}
              onChange={(e) => setForm({ ...form, nombre: e.target.value })}
              placeholder="Ej. María Fernanda Gómez"
            />
            {errors.nombre && <span className="error-text">{errors.nombre}</span>}
          </div>

          <div className="form-group">
            <label htmlFor="correo">Correo electrónico *</label>
            <input
              id="correo"
              type="email"
              value={form.correo}
              onChange={(e) => setForm({ ...form, correo: e.target.value })}
              placeholder="cliente@correo.com"
            />
            {errors.correo && <span className="error-text">{errors.correo}</span>}
          </div>

          <div className="form-group">
            <label htmlFor="telefono">Teléfono / WhatsApp *</label>
            <input
              id="telefono"
              type="text"
              value={form.telefono}
              onChange={(e) => setForm({ ...form, telefono: e.target.value })}
              placeholder="88887777"
            />
            {errors.telefono && <span className="error-text">{errors.telefono}</span>}
          </div>

          <div className="form-group">
            <label htmlFor="fuente">Fuente de captación *</label>
            <select
              id="fuente"
              value={form.fuente}
              onChange={(e) => setForm({ ...form, fuente: e.target.value as LeadFuente })}
            >
              <option value="landing">Landing Page</option>
              <option value="instagram">Instagram</option>
              <option value="facebook">Facebook</option>
              <option value="whatsapp">WhatsApp</option>
              <option value="referido">Referido</option>
              <option value="otro">Otro</option>
            </select>
          </div>

          <div className="form-group full">
            <label htmlFor="interes">Servicio o producto de interés *</label>
            <input
              id="interes"
              type="text"
              value={form.interes}
              onChange={(e) => setForm({ ...form, interes: e.target.value })}
              placeholder="Ej. Casillero aéreo para compras en Amazon y SHEIN"
            />
            {errors.interes && <span className="error-text">{errors.interes}</span>}
          </div>

          <div className="form-group full">
            <label htmlFor="mensaje">Mensaje o notas iniciales</label>
            <textarea
              id="mensaje"
              rows={3}
              value={form.mensaje}
              onChange={(e) => setForm({ ...form, mensaje: e.target.value })}
              placeholder="Detalles sobre peso estimado, tienda o ciudad de entrega..."
            />
          </div>

          <div className="form-group full" style={{ flexDirection: "row", justifyContent: "flex-end", gap: "0.75rem" }}>
            <Link to="/leads" className="btn btn-secondary">
              Cancelar
            </Link>
            <button type="submit" className="btn btn-primary" disabled={saving}>
              {saving ? "Guardando..." : isEdit ? "Guardar cambios" : "Registrar lead"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
