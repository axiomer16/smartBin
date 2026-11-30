(() => {
  const AUTH_KEYS = ['sw_token', 'sw_username', 'sw_role', 'sw_truck_id'];

  function redirectToLogin() {
    window.location.replace('index.html');
  }

  function requireRole(role) {
    const token = localStorage.getItem('sw_token');
    const userRole = localStorage.getItem('sw_role');
    if (!token || userRole !== role) {
      redirectToLogin();
      return false;
    }
    return true;
  }

  function logout() {
    AUTH_KEYS.forEach((key) => localStorage.removeItem(key));
    redirectToLogin();
  }

  async function authFetch(path, options = {}) {
    const token = localStorage.getItem('sw_token');
    if (!token) {
      redirectToLogin();
      return null;
    }
    const headers = new Headers(options.headers || {});
    headers.set('Authorization', `Bearer ${token}`);
    const response = await fetch(path, { ...options, headers });
    if (response.status === 401) {
      logout();
    }
    return response;
  }

  window.requireRole = requireRole;
  window.logout = logout;
  window.authFetch = authFetch;
})();
