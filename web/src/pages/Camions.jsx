import { camions } from "../data/mockData";
import { useEffect } from "react";
import { useSearchParams } from "react-router-dom";



export default function Camions() {

  const [searchParams] = useSearchParams();
  const idSelectionne = searchParams.get("id");
  
  return (
    <div>
      <h2>Camions</h2>
      <table className="tableau">
        <thead>
          <tr>
            <th>Nom</th>
            <th>Statut</th>
            <th>ID</th>
          </tr>
        </thead>
        <tbody>
          {/* Une ligne par camion */}
          {camions.map((c) => (
            <tr 
              key={c.id}
              id={`camion-${c.id}`}
              style={
                String(c.id) === idSelectionne
                  ? { background: "#fff3b0", outline: "2px solid #f5b400" }
                  : undefined
              }
            >
              <td>{c.nom}</td>
              <td>{c.statut}</td>
              <td>{c.id}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}