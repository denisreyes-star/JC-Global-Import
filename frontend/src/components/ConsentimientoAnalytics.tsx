import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { Consentimiento, guardarConsentimiento, leerConsentimiento, sincronizar } from "../analytics";

// Aviso de medición de visitas: solo aparece en la landing y Google Analytics
// no se carga hasta que la persona pulsa «Aceptar».
export function ConsentimientoAnalytics() {
  const { pathname } = useLocation();
  const [decision, setDecision] = useState<Consentimiento>(() => leerConsentimiento());

  useEffect(() => {
    sincronizar(pathname);
  }, [pathname, decision]);

  if (pathname !== "/" || decision !== null) return null;

  const decidir = (valor: "aceptado" | "rechazado") => {
    guardarConsentimiento(valor);
    setDecision(valor);
  };

  return (
    <section className="aviso-cookies" aria-label="Medición de visitas">
      <p>
        Usamos Google Analytics para contar cuántas personas visitan esta página y de dónde llegan. No
        recogemos tu nombre ni tus datos de contacto, y si rechazas, el sitio funciona igual.
      </p>
      <div className="aviso-cookies-acciones">
        <button type="button" className="btn btn-primary btn-sm" onClick={() => decidir("aceptado")}>
          Aceptar
        </button>
        <button type="button" className="btn btn-secondary btn-sm" onClick={() => decidir("rechazado")}>
          Rechazar
        </button>
      </div>
    </section>
  );
}
