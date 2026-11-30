import { Routes, Route, Navigate } from "react-router-dom";

import Layout from "./components/Layout";
import DriverLayout from "./components/driver_comp/DriverLayout";
import Login from "./pages/Login";

import Dashboard from "./pages/Dashboard";
import Tournees from "./pages/Tournees";
import CartePage from "./pages/CartePage";
import Conteneurs from "./pages/Conteneurs";
import Equipe from "./pages/Equipe";
import Camions from "./pages/Camions";

import DriverHome from "./pages/driver_pages/DriverHome";
import DriverTours from "./pages/driver_pages/DriverTours";
import DriverMap from "./pages/driver_pages/DriverMap";

function Protected({ role, children }) {
  const user = JSON.parse(localStorage.getItem("user") || "null");
  if (!user) return <Navigate to="/login" replace />;
  if (role && user.role !== role) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />

      {/* Espace admin */}
      <Route
        path="/admin"
        element={
          <Protected role="admin">
            <Layout />
          </Protected>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="tournees" element={<Tournees />} />
        <Route path="carte" element={<CartePage />} />
        <Route path="conteneurs" element={<Conteneurs />} />
        <Route path="equipe" element={<Equipe />} />
        <Route path="camions" element={<Camions />} />
      </Route>

      {/* Espace chauffeur */}
      <Route
        path="/driver"
        element={
          <Protected role="driver">
            <DriverLayout />
          </Protected>
        }
      >
        <Route index element={<DriverHome />} />
        <Route path="tournees" element={<DriverTours />} />
        <Route path="carte" element={<DriverMap />} />
      </Route>

      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  );
}