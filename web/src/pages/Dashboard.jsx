import { conteneurs, tournees, camions } from "../data/mockData";

export default function Dashboard() {
  // filter = garde seulement les éléments qui respectent la condition
  // .length = compte combien il y en a
  const urgents = conteneurs.filter((c) => c.remplissage >= 80).length;
  const enCours = tournees.filter((t) => t.etat === "En cours").length;
  const dispo = camions.filter((c) => c.statut === "Disponible").length;

  return (
    <div>
      <h2>Tableau de bord</h2>

      {/* Trois cartes de chiffres clés */}
      <div className="cartes">
        <div className="carte">
          <strong>{urgents}</strong>
          <span>Conteneurs urgents</span>
        </div>
        <div className="carte">
          <strong>{enCours}</strong>
          <span>Tournées en cours</span>
        </div>
        <div className="carte">
          <strong>{dispo}</strong>
          <span>Camions disponibles</span>
        </div>
      </div>
    </div>
  );
}