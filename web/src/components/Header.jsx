export default function Header() {
  return (
    <header className="header">
      {/* Titre de l'application */}
      <h1>SMART WASTE</h1>

      {/* Profil en haut à droite (sera relié à la connexion plus tard) */}
      <div className="profil">👤 Admin</div>
    </header>
  );
}