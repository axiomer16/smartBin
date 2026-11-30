import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { login } from "../Api";

export default function Login() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const data = await login(username, password);
      console.log("Réponse API :", data);
      localStorage.setItem("user", JSON.stringify(data));

      // Affichage différent selon le rôle
      if (data.role === "admin") navigate("/admin");
      else if (data.role === "driver") navigate("/driver");
    } catch (err) {
      setError(err.message || "Impossible de joindre le serveur");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ maxWidth: 360, margin: "100px auto", fontFamily: "sans-serif" }}>
      <h2>Connexion</h2>
      <form onSubmit={handleSubmit}>
        <input
          placeholder="Nom d'utilisateur"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          style={{ display: "block", width: "100%", marginBottom: 10, padding: 8 }}
          required
        />
        <input
          type="password"
          placeholder="Mot de passe"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          style={{ display: "block", width: "100%", marginBottom: 10, padding: 8 }}
          required
        />
        <button type="submit" disabled={loading} style={{ padding: "8px 16px" }}>
          {loading ? "Connexion..." : "Se connecter"}
        </button>
        {error && <p style={{ color: "red" }}>{error}</p>}
      </form>
    </div>
  );
}