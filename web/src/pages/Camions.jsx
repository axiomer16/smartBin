import { camions } from "../data/mockData";

export default function Camions() {
  return (
    <div>
      <h2>Camions</h2>
      <table className="tableau">
        <thead>
          <tr>
            <th>Nom</th>
            <th>Statut</th>
          </tr>
        </thead>
        <tbody>
          {/* Une ligne par camion */}
          {camions.map((c) => (
            <tr key={c.id}>
              <td>{c.nom}</td>
              <td>{c.statut}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}