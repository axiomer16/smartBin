// Outils de base de React
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

// BrowserRouter permet de naviguer entre les pages sans recharger le site
import { BrowserRouter } from "react-router-dom";

// Le CSS de la carte Leaflet (obligatoire, sinon la carte s'affiche mal)
import "leaflet/dist/leaflet.css";

// Notre CSS global
import "./index.css";

// Le composant principal de l'application
import App from "./App.jsx";

// On "accroche" React dans la div id="root" du fichier index.html
createRoot(document.getElementById("root")).render(
  <StrictMode>
    {/* BrowserRouter entoure toute l'app pour activer la navigation */}
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </StrictMode>
);