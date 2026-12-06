import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { BotonWhatsapp } from "../components/BotonWhatsapp";
import { Brand } from "../components/Brand";
import { RouteGraphic } from "../components/RouteGraphic";
import { api } from "../services/api";

export function LoginPage() {
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    if (!username.trim() || !password.trim()) {
      setError("Ingresa tu usuario y contraseña.");
      return;
    }
    setLoading(true);
    try {
      await api.login(username, password);
      navigate("/leads");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al iniciar sesión.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-shell">
      <section className="login-brand">
        <div className="brand">
          <Brand />
        </div>
        <div>
          <h2>Del primer mensaje al envío entregado.</h2>
          <p>Registra leads, da seguimiento y mide qué canal vende más.</p>
        </div>
        <RouteGraphic />
      </section>

      <section className="login-panel">
        <div className="login-card">
          <Link to="/" className="back-link">
            ← Volver al sitio
          </Link>
          <h1>Acceso al equipo</h1>
          <p className="subtitle" style={{ marginBottom: "1.5rem" }}>
            Ingresa con tu usuario del CRM.
          </p>

          {error && <div className="alert-error">{error}</div>}

          <form
            onSubmit={handleSubmit}
            style={{ display: "flex", flexDirection: "column", gap: "1rem" }}
          >
            <div className="form-group">
              <label htmlFor="username">Usuario</label>
              <input
                id="username"
                type="text"
                autoComplete="username"
                placeholder="Ej. vendedor1"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label htmlFor="password">Contraseña</label>
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                placeholder="Ingresa tu contraseña"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={loading}
              style={{ width: "100%", marginTop: "0.25rem" }}
            >
              {loading ? "Ingresando..." : "Iniciar sesión"}
            </button>
          </form>

          <div className="demo-box">
            <strong>Credenciales de prueba</strong>
            <div>
              Vendedor: <code>vendedor1</code> / <code>Vendedor123!</code>
            </div>
            <div>
              Vendedor 2: <code>vendedor2</code> / <code>Vendedor123!</code>
            </div>
            <div>
              Administrador: <code>admin</code> / <code>Admin123!</code>
            </div>
          </div>
        </div>
      </section>
      <BotonWhatsapp />
    </div>
  );
}
