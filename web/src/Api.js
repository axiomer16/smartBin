export const API_URL = "http://localhost:8081";

/*
export async function login(username, password) {
  const res = await fetch(`${API_URL}/api/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });

  if (!res.ok) {
    throw new Error("Identifiants invalides");
  }
  return res.json(); // ex: { token: "...", role: "admin", username: "..." }
}
  */

// Test temporaire
export async function login(username, password) {
  if (username === "admin" && password === "admin123")
    return { role: "admin", username };
  if (username === "chauffeur" && password === "driver123")
    return { role: "driver", username};
  throw new Error("Identifiants invalides");
}

