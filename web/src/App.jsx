// Routes et Route servent à dire : "cette adresse => cette page"
import { Routes, Route } from "react-router-dom";

// Le Layout contient le menu et l'en-tête, communs à toutes les pages
import Layout from "./components/Layout";

// Toutes les pages de l'application
import Dashboard from "./pages/Dashboard";
import Tournees from "./pages/Tournees";
import CartePage from "./pages/CartePage";
import Conteneurs from "./pages/Conteneurs";
import Equipe from "./pages/Equipe";
import Camions from "./pages/Camions";

export default function App() {
  return (
    <Routes>
      {/* Toutes les routes à l'intérieur sont affichées dans le Layout */}
      <Route element={<Layout />}>
        {/* path = l'adresse dans le navigateur, element = la page affichée */}
        <Route path="/" element={<Dashboard />} />
        <Route path="/tournees" element={<Tournees />} />
        <Route path="/carte" element={<CartePage />} />
        <Route path="/conteneurs" element={<Conteneurs />} />
        <Route path="/equipe" element={<Equipe />} />
        <Route path="/camions" element={<Camions />} />
      </Route>
    </Routes>
  );
}