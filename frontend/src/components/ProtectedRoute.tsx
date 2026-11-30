import { Navigate } from "react-router-dom";
import { api } from "../services/api";

interface Props {
  children: React.ReactNode;
}

export function ProtectedRoute({ children }: Props) {
  if (!api.isAuthenticated()) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
}
