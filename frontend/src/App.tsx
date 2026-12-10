import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { LoadingState } from "./components/DataState";
import { AppLayout } from "./components/Layout";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ForgotPasswordPage, LoginPage, RegisterPage } from "./pages/AuthPages";
import { AutomationPage } from "./pages/AutomationPage";
import { BiWorkspacePage } from "./pages/BiWorkspacePage";
import { BusinessInsightsPage } from "./pages/BusinessInsightsPage";
import { CustomerAnalyticsPage } from "./pages/CustomerAnalyticsPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ForecastingPage } from "./pages/ForecastingPage";
import { InventoryPage, MarketingPage } from "./pages/InventoryAndMarketingPage";
import { LandingPage } from "./pages/LandingPage";
import { MlLabAndCohortsPage } from "./pages/MlLabAndCohortsPage";
import { OrdersFulfillmentPage } from "./pages/OrdersFulfillmentPage";
import { PricingAndCompetitorPage } from "./pages/PricingAndCompetitorPage";
import { ProductAndFunnelPage } from "./pages/ProductAndFunnelPage";
import { AdminPage, ProfilePage } from "./pages/ReportsAndAdminPages";
import { RecommendationsPage, TrendsPage } from "./pages/TrendsAndRecsPage";

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) return <LoadingState label="Verifying authenticated session..." />;
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

export const AppRoutes: React.FC = () => (
  <Routes>
    <Route path="/" element={<LandingPage />} />
    <Route path="/login" element={<LoginPage />} />
    <Route path="/register" element={<RegisterPage />} />
    <Route path="/forgot-password" element={<ForgotPasswordPage />} />
    <Route
      path="/app"
      element={
        <ProtectedRoute>
          <AppLayout />
        </ProtectedRoute>
      }
    >
      <Route index element={<Navigate to="/app/dashboard" replace />} />
      <Route path="dashboard" element={<DashboardPage />} />
      <Route path="insights" element={<BusinessInsightsPage />} />
      <Route path="customers" element={<CustomerAnalyticsPage />} />
      <Route path="products" element={<ProductAndFunnelPage />} />
      <Route path="pricing" element={<PricingAndCompetitorPage />} />
      <Route path="forecasting" element={<ForecastingPage />} />
      <Route path="trends" element={<TrendsPage />} />
      <Route path="recommendations" element={<RecommendationsPage />} />
      <Route path="ml-lab" element={<MlLabAndCohortsPage />} />
      <Route path="inventory" element={<InventoryPage />} />
      <Route path="orders" element={<OrdersFulfillmentPage />} />
      <Route path="marketing" element={<MarketingPage />} />
      <Route path="bi" element={<BiWorkspacePage />} />
      <Route path="automation" element={<AutomationPage />} />
      <Route path="reports" element={<BiWorkspacePage />} />
      <Route path="admin" element={<AdminPage />} />
      <Route path="profile" element={<ProfilePage />} />
    </Route>
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes>
);

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  );
}
