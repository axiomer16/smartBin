// Outlet = l'endroit où la page choisie (Dashboard, Tournées...) va s'afficher
import { Outlet } from "react-router-dom";
import Sidebar from "./Sidebar";
import Header from "./Header";

export default function Layout() {
  return (
    <div className="app">
      {/* Menu à gauche */}
      <Sidebar />

      {/* Partie de droite : en-tête en haut + contenu en dessous */}
      <div className="main">
        <Header />
        <div className="content">
          {/* La page change ici selon l'adresse */}
          <Outlet />
        </div>
      </div>
    </div>
  );
}