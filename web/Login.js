const API_BASE_URL = 'http://localhost:8081';

const form = document.getElementById('login-form');
const errorBox = document.getElementById('error');
const submitBtn = document.getElementById('submit');

function redirectByRole(role) {
  window.location.href = role === 'admin' ? 'admin.html' : 'driver.html';
}

// Déjà connecté : redirection directe
const existing = localStorage.getItem('user');
if (localStorage.getItem('token') && existing) {
  redirectByRole(JSON.parse(existing).role);
}

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  errorBox.textContent = '';
  submitBtn.disabled = true;

  const username = document.getElementById('username').value.trim();
  const password = document.getElementById('password').value;

  try {
    const res = await fetch(`${API_BASE_URL}/api/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    });

    if (res.status === 401) {
      errorBox.textContent = 'Identifiants invalides.';
    } else if (!res.ok) {
      errorBox.textContent = `Erreur serveur (${res.status}).`;
    } else {
      const data = await res.json();
      localStorage.setItem('token', data.token);
      localStorage.setItem('user', JSON.stringify(data.user));
      redirectByRole(data.user.role);
    }
  } catch (err) {
    errorBox.textContent = "Impossible de joindre le serveur. Vérifiez que l'API est lancée.";
  } finally {
    submitBtn.disabled = false;
  }
});