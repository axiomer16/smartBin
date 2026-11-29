import { tournees } from "../data/mockData";
import MapView from "../components/MapView";

export default function Tournees() {
  return (
    <div>
      <h2>Tournées</h2>

      {/* Deux colonnes : tableau à gauche, carte à droite (comme ta maquette) */}
      <div className="deux-colonnes">
        {/* ----- Tableau des tournées ----- */}
        <table className="tableau">
          <thead>
            <tr>
              <th>Nom</th>
              <th>État de la tournée</th>
              <th>Date début - fin</th>
            </tr>
          </thead>
          <tbody>
            {/* Une ligne par tournée du fichier de données */}
            {tournees.map((t) => (
              <tr key={t.id}>
                <td>{t.nom}</td>
                <td>{t.etat}</td>
                <td>
                  {t.debut} → {t.fin}
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {/* ----- Carte à droite ----- */}
        <div className="carte-box">
          <h3>Map</h3>
          <MapView hauteur="350px" />
        </div>
      </div>
    </div>
  );
}