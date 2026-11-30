import { equipe } from "../data/mockData";
import { Link } from "react-router-dom";

export default function Equipe() {
  return (
    <div>
      <h2>Équipe</h2>

      {/* Ce bouton ne fait rien pour l'instant : on le reliera à la base de données */}
      <button className="bouton">+ Créer un compte</button>

      <table className="tableau">
        <thead>
          <tr>
            <th>Nom</th>
            <th>Email</th>
            <th>Rôle</th>
            <th>Camion</th>
          </tr>
        </thead>
        <tbody>
          {/* Une ligne par membre de l'équipe */}
          {equipe.map((e) => (
            <tr key={e.id}>
              <td>{e.nom}</td>
              <td>{e.email}</td>
              <td>{e.role}</td>
              <td>
                {/* Ouvre l'onglet "Camions" su rla ligne du camion concerner*/}
                <Link to={`/admin/camions?id=${e.id_camion}`}>
                  {e.id_camion} 
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}