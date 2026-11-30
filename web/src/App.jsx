import { Routes, Route, Navigate } from "react-router-dom";

import Layout from "./components/Layout";
import Login from "./pages/Login";

import Dashboard from "./pages/Dashboard";
import Tournees from "./pages/Tournees";
import CartePage from "./pages/CartePage";
import Conteneurs from "./pages/Conteneurs";
import Equipe from "./pages/Equipe";
import Camions from "./pages/Camions";

// Page chauffeur provisoire (on fera la vraie version plus tard)
function DriverPage() {
  return <h1>Espace chauffeur</h1>;
}

// Garde : vérifie qu'un utilisateur est connecté et qu'il a le bon rôle
function Protected({ role, children }) {
  const user = JSON.parse(localStorage.getItem("user") || "null");
  if (!user) return <Navigate to="/login" replace />;
  if (role && user.role !== role) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  return (
    <Routes>
      {/* Page publique */}
      <Route path="/login" element={<Login />} />

      {/* Espace chauffeur */}
      <Route
        path="/driver"
        element={
          <Protected role="driver">
            <DriverPage />
          </Protected>
        }
      />

      {/* Espace admin : ton Layout actuel, protégé */}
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

      {/* Toute adresse inconnue renvoie vers la connexion */}
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  );
}