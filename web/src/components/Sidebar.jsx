// NavLink = un lien qui sait s'il est la page actuellement ouverte
import { NavLink } from "react-router-dom";

// Liste des liens du menu : facile d'en ajouter un plus tard
const liens = [
  { to: "/", label: "Tableau de bord" },
  { to: "/tournees", label: "Tournées" },
  { to: "/carte", label: "Carte" },
  { to: "/conteneurs", label: "Conteneurs" },
  { to: "/equipe", label: "Équipe" },
  { to: "/camions", label: "Camions" },
];

export default function Sidebar() {
  return (
    <nav className="sidebar">
      {/* map = on crée un lien pour chaque élément de la liste */}
      {liens.map((l) => (
        <NavLink
          key={l.to} // clé unique demandée par React dans une liste
          to={l.to} // adresse de destination
          end={l.to === "/"} // évite que "/" reste actif sur toutes les pages
          // isActive est vrai quand on est sur cette page : on change le style
          className={({ isActive }) => (isActive ? "lien actif" : "lien")}
        >
          {l.label}
        </NavLink>
      ))}
    </nav>
  );
}