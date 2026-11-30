import { useMemo, useState } from "react";
//import { useAuth } from "../../context/AuthContext";
import { tournees, equipe } from "/home/loane/Documents/Obsidian/A26/MFSN/smartBin/web/src/data/mockData.js";

// Correspondance entre le champ "etat" du mock et les filtres
const FILTRES = {
  tout: "Toutes",
  "En cours": "En cours",
  "Prévue": "À venir",
  "Terminée": "Passées",
};

export default function DriverTournees() {
  //const { user } = useAuth();
  const user = JSON.parse(localStorage.getItem("user") || "{}");
  const [filtre, setFiltre] = useState("tout");

  // On retrouve la fiche de l'équipier connecté (pour avoir son id_camion)
  const moi = useMemo(
    () => equipe.find((e) => e.nom === user.nom),
    [user]
  );

  // Tournées qui le concernent : nom du chauffeur + id_camion
  const mesTournees = useMemo(() => {
    if (!moi) return [];
    return tournees
      .filter((t) => t.eboueur === moi.nom && t.id_camion === moi.id_camion)
      .sort((a, b) => new Date(b.debut) - new Date(a.debut));
  }, [moi]);

  const affichees =
    filtre === "tout"
      ? mesTournees
      : mesTournees.filter((t) => t.etat === filtre);

  return (
    <div className="driver-page">
      <h1>Mes tournées</h1>

      <div className="driver-filters">
        {Object.entries(FILTRES).map(([key, label]) => (
          <button
            key={key}
            className={filtre === key ? "active" : ""}
            onClick={() => setFiltre(key)}
          >
            {label}
          </button>
        ))}
      </div>

      {affichees.length === 0 ? (
        <p>Aucune tournée à afficher.</p>
      ) : (
        <table className="driver-table">
          <thead>
            <tr>
              <th>Tournée</th>
              <th>Camion</th>
              <th>Début</th>
              <th>Fin</th>
              <th>État</th>
              <th>Arrêts</th>
            </tr>
          </thead>
          <tbody>
            {affichees.map((t) => (
              <tr key={t.id}>
                <td>{t.nom}</td>
                <td>{t.id_camion}</td>
                <td>{t.debut}</td>
                <td>{t.fin}</td>
                <td>
                  <span className={`statut statut-${t.etat.replace(/\s/g, "-")}`}>
                    {t.etat}
                  </span>
                </td>
                <td>{t.arrets.length}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}