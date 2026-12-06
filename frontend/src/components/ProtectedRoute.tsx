import { Navigate } from "react-router-dom";
import { api } from "../services/api";

interface Props {
  children: React.ReactNode;
  /** RN-05: true para pantallas exclusivas del rol Administrador. */
  soloAdmin?: boolean;
}

export function ProtectedRoute({ children, soloAdmin = false }: Props) {
  if (!api.isAuthenticated()) {
    return <Navigate to="/login" replace />;
  }
  if (soloAdmin && !api.isAdmin()) {
    return <Navigate to="/leads" replace />;
  }
  return <>{children}</>;
}
