import { useEffect, useState } from "react";

const API = "http://localhost:8081";

export default function DriverHome() {
  const user = JSON.parse(localStorage.getItem("user") || "{}");
  const [truck, setTruck] = useState(null);
  const [nextTour, setNextTour] = useState(null);
  const [containers, setContainers] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Route à créer côté Rust : renvoie camion + prochaine tournée + conteneurs
    fetch(`${API}/api/driver/home`, {
      headers: { Authorization: `Bearer ${user.token}` },
    })
      .then((r) => r.json())
      .then((data) => {
        setTruck(data.truck);
        setNextTour(data.next_tour);
        setContainers(data.containers || []);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="driver-loading">Chargement...</p>;

  return (
    <div className="driver-home">
      <h1 className="driver-title">Accueil</h1>

        {/* 1. Camion attribué */}
    <section className="driver-card">
        <h3 className="section-title">Camion attribué</h3>
        {truck ? (
            <>
            <strong className="driver-truck-id">{truck.id_camion}</strong>
            <span className="driver-truck-meta">
                {truck.modele} · capacité {truck.capacite_kg} kg
            </span>
            </>
        ) : (
            <span className="driver-empty">Aucun camion attribué</span>
        )}
    </section>

      {/* 2. Liste des choses à faire */}
      <section className="driver-card">
        <h3 className="section-title">À faire</h3>
        {nextTour ? (
          <ul className="driver-todo-list">
            <li>
              <span className="driver-todo-dot" />
              Tournée n°{nextTour.id} prévue le {nextTour.date}
              <span className="driver-badge">À venir</span>
            </li>
          </ul>
        ) : (
          <p className="driver-empty">Aucune tournée prévue.</p>
        )}
      </section>

      {/* 3. Tableau des conteneurs de la tournée */}
      <section className="driver-card">
        <h3 className="section-title">Conteneurs de la tournée</h3>
        {containers.length ? (
          <div className="driver-table-wrapper">
            <table className="driver-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Quartier</th>
                  <th>Priorité</th>
                  <th>Position</th>
                </tr>
              </thead>
              <tbody>
                {containers.map((c) => (
                  <tr key={c.id}>
                    <td>{c.id}</td>
                    <td>{c.district}</td>
                    <td>
                      <span className={`driver-priority p${c.priority}`}>
                        {c.priority}
                      </span>
                    </td>
                    <td>
                      {c.latitude.toFixed(4)}, {c.longitude.toFixed(4)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="driver-empty">Aucun conteneur à collecter.</p>
        )}
      </section>
    </div>
  );
}