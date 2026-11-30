// Link crée un lien interne sans recharger la page
import { Link } from "react-router-dom";
import { conteneurs } from "../data/mockData";

export default function Conteneurs() {
  return (
    <div>
      <h2>Conteneurs</h2>
      <table className="tableau">
        {/* En-tête du tableau */}
        <thead>
          <tr>
            <th>ID</th>
            <th>Quartier</th>
            <th>Adresse</th>
            <th>Remplissage</th>
            <th>Emplacement</th>
          </tr>
        </thead>
        <tbody>
          {/* Une ligne par conteneur */}
          {conteneurs.map((c) => (
            <tr key={c.id}>
              <td>{c.id}</td>
              <td>{c.quartier}</td>
              <td>{c.adresse}</td>
              <td>{c.remplissage}%</td>
              <td>
                {/* Ouvre la carte, zoome sur ce conteneur et affiche sa bulle */}
                <Link to={`/admin/carte?conteneur=${c.id}`}>
                  📍 {c.quartier} 
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}