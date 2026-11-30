import { useNavigate } from "react-router-dom";

export default function Header() {
  const navigate = useNavigate();

  function logout() {
    localStorage.removeItem("user");
    navigate("/login");
  }
  return (
    <header className="header">
      {/* Titre de l'application */}
      <h1>SMART WASTE</h1>
      
      {/* Profil en haut à droite (sera relié à la connexion plus tard) */}
      <div className="profil">👤 Admin</div>
      <button onClick={logout}>Déconnexion</button>
    </header>
  );
}