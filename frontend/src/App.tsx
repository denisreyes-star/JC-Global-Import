import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ConsentimientoAnalytics } from "./components/ConsentimientoAnalytics";
import { Layout } from "./components/Layout";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { LeadDetailPage } from "./pages/LeadDetailPage";
import { LeadFormPage } from "./pages/LeadFormPage";
import { LeadsListPage } from "./pages/LeadsListPage";
import { PaquetesPage } from "./pages/PaquetesPage";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { MetricsPage } from "./pages/MetricsPage";

export function App() {
  return (
    <BrowserRouter>
      <ConsentimientoAnalytics />
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/leads"
          element={
            <ProtectedRoute>
              <Layout>
                <LeadsListPage />
              </Layout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/leads/nuevo"
          element={
            <ProtectedRoute>
              <Layout>
                <LeadFormPage />
              </Layout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/leads/:id"
          element={
            <ProtectedRoute>
              <Layout>
                <LeadDetailPage />
              </Layout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/leads/:id/editar"
          element={
            <ProtectedRoute>
              <Layout>
                <LeadFormPage />
              </Layout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/paquetes"
          element={
            <ProtectedRoute>
              <Layout>
                <PaquetesPage />
              </Layout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/metricas"
          element={
            <ProtectedRoute>
              <Layout>
                <MetricsPage />
              </Layout>
            </ProtectedRoute>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
