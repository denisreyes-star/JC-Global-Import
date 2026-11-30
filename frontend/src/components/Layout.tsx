import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api } from "../services/api";

interface Props {
  children: React.ReactNode;
}

export function Layout({ children }: Props) {
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const user = api.getCurrentUser();

  const handleLogout = () => {
    api.logout();
    navigate("/login");
  };

  const isActive = (path: string) =>
    location.pathname === path ? "nav-link active" : "nav-link";

  return (
    <div>
      <header className={`navbar ${menuOpen ? "open" : ""}`}>
        <div className="navbar-inner">
          <Link to="/leads" className="brand" onClick={() => setMenuOpen(false)}>
            <span>JC Global Import</span>
            <span className="brand-tag">CRM</span>
          </Link>

          <button
            type="button"
            className="menu-toggle"
            onClick={() => setMenuOpen((prev) => !prev)}
            aria-label="Abrir menú"
          >
            {menuOpen ? "Cerrar" : "Menú"}
          </button>

          <nav className="nav-links">
            <Link to="/leads" className={isActive("/leads")} onClick={() => setMenuOpen(false)}>
              Leads
            </Link>
            <Link
              to="/leads/nuevo"
              className={isActive("/leads/nuevo")}
              onClick={() => setMenuOpen(false)}
            >
              Nuevo Lead
            </Link>
            <Link
              to="/metricas"
              className={isActive("/metricas")}
              onClick={() => setMenuOpen(false)}
            >
              Métricas
            </Link>
          </nav>

          <div className="nav-user">
            <span>
              {user?.username || "usuario"}{" "}
              <span className="role-pill">{user?.rol || "Vendedor"}</span>
            </span>
            <button type="button" className="btn btn-danger-outline" onClick={handleLogout}>
              Cerrar sesión
            </button>
          </div>
        </div>
      </header>

      <main className="container">{children}</main>
    </div>
  );
}
