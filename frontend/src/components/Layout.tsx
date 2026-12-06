import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api } from "../services/api";
import { Brand } from "./Brand";

interface Props {
  children: React.ReactNode;
}

const iconProps = {
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 2,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
  "aria-hidden": true,
  focusable: false,
};

function IconLeads() {
  return (
    <svg {...iconProps}>
      <path d="M8 6h12M8 12h12M8 18h12" />
      <circle cx="4" cy="6" r="1" />
      <circle cx="4" cy="12" r="1" />
      <circle cx="4" cy="18" r="1" />
    </svg>
  );
}

function IconPlus() {
  return (
    <svg {...iconProps}>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 8v8M8 12h8" />
    </svg>
  );
}

function IconChart() {
  return (
    <svg {...iconProps}>
      <path d="M4 20V10M10 20V4M16 20v-7M22 20H2" />
    </svg>
  );
}

function IconBox() {
  return (
    <svg {...iconProps}>
      <path d="M21 8 12 3 3 8v8l9 5 9-5V8Z" />
      <path d="M3 8l9 5 9-5M12 13v8" />
    </svg>
  );
}

export function Layout({ children }: Props) {
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const user = api.getCurrentUser();
  const username = user?.username || "usuario";

  const handleLogout = () => {
    api.logout();
    navigate("/");
  };

  const isActive = (path: string) =>
    location.pathname === path ? "nav-link active" : "nav-link";
  const closeMenu = () => setMenuOpen(false);

  return (
    <div className="app-shell">
      <aside className={`sidebar ${menuOpen ? "open" : ""}`}>
        <Link to="/leads" className="brand" onClick={closeMenu}>
          <Brand />
        </Link>

        <button
          type="button"
          className="menu-toggle"
          aria-expanded={menuOpen}
          aria-controls="menu-principal"
          onClick={() => setMenuOpen((prev) => !prev)}
        >
          {menuOpen ? "Cerrar" : "Menú"}
        </button>

        <nav id="menu-principal" className="side-nav" aria-label="Principal">
          <Link to="/leads" className={isActive("/leads")} onClick={closeMenu}>
            <IconLeads />
            Leads
          </Link>
          <Link to="/leads/nuevo" className={isActive("/leads/nuevo")} onClick={closeMenu}>
            <IconPlus />
            Nuevo lead
          </Link>
          <Link to="/paquetes" className={isActive("/paquetes")} onClick={closeMenu}>
            <IconBox />
            Paquetes
          </Link>
          {api.isAdmin() && (
            <Link to="/metricas" className={isActive("/metricas")} onClick={closeMenu}>
              <IconChart />
              Métricas
            </Link>
          )}
        </nav>

        <div className="side-user">
          <div className="user-row">
            <span className="avatar" aria-hidden="true">
              {username.charAt(0).toUpperCase()}
            </span>
            <span className="user-meta">
              <span className="user-name">{username}</span>
              <span className="role-pill">{user?.rol || "Vendedor"}</span>
            </span>
          </div>
          <button type="button" className="btn btn-on-dark" onClick={handleLogout}>
            Cerrar sesión
          </button>
        </div>
      </aside>

      <main className="main">
        <div className="container">{children}</div>
      </main>
    </div>
  );
}
