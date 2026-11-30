import { NavLink, Outlet, useNavigate } from "react-router-dom";

export default function DriverLayout() {
  const navigate = useNavigate();
  const user = JSON.parse(localStorage.getItem("user") || "{}");

  const logout = () => {
    localStorage.removeItem("user");
    navigate("/login");
  };

  return (
    <div className="driver-layout">
      <aside className="driver-sidebar">
        <div className="driver-sidebar-brand">SMART WASTE</div>
        <nav>
          <NavLink to="/driver" end className="driver-sidebar-link">
            Accueil
          </NavLink>
          <NavLink to="/driver/tournees" className="driver-sidebar-link">
            Mes tournées
          </NavLink>
          <NavLink to="/driver/carte" className="driver-sidebar-link">
            Carte
          </NavLink>
        </nav>
      </aside>

      <div className="driver-main">
        <header className="driver-header">
          <span className="driver-header-title">SMART WASTE</span>
          <span className="driver-header-user">👤 {user.username}</span>
          <button className="driver-logout" onClick={logout}>
            Déconnexion
          </button>
        </header>

        <main className="driver-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}