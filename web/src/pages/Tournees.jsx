import { tournees } from "../data/mockData";
import MapView from "../components/MapView";

export default function Tournees() {
  return (
    <div>
      <h2>Tournées</h2>

      {/* Deux colonnes : tableau à gauche, carte à droite (comme ta maquette) 
      <div className="deux-colonnes">*/}
        {/* ----- Tableau des tournées ----- */}
        <table className="tableau">
          <thead>
            <tr>
              <th>Nom_tournee</th>
              <th>État de la tournée</th>
              <th>Nom_chauffeur</th>
              <rh>Camion mis en service</rh>
              <th>Date début - fin</th>
              <th>Trajet</th>
            </tr>
          </thead>
          <tbody>
            {/* Une ligne par tournée du fichier de données */}
            {tournees.map((t) => (
              <tr key={t.id}>
                <td>{t.nom}</td>
                <td>{t.etat}</td>
                <td>{t.eboueur}</td>
                <td>{t.id_camion}</td>
                <td>
                  {t.debut} → {t.fin}
                </td>
                <td> Mettre un lien permettant d'afficher le trajet parcouru/a parcourir </td>
              </tr>
            ))}
          </tbody>
        </table>

        {/* ----- Carte à droite ----- 
        <div className="carte-box">
          <h3>Map</h3>
          <MapView hauteur="350px" />
        </div>
      </div>*/}
    </div>
  );
}