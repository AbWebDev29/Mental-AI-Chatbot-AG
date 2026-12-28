// Looks for the variable injected by your environment, otherwise falls back to localhost
const API_BASE_URL = (typeof process !== 'undefined' && process.env.VITE_API_BASE_URL) 
  ? process.env.VITE_API_BASE_URL 
  : (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1" 
      ? "http://localhost:10000" 
      : "https://mental-ai-chatbot-ag.onrender.com");
// Long enough for a sleeping backend to wake up.
const API_TIMEOUT_MS = 75000;

// Public value. It must match GOOGLE_CLIENT_ID in backend/main.py.
const GOOGLE_CLIENT_ID = '892809143728-qr7s9vs642l137cspepi4s709gu67qbh.apps.googleusercontent.com';

function getUser() {
  return {
    id: localStorage.getItem('user_id'),
    name: localStorage.getItem('user_name') || 'Friend',
    email: localStorage.getItem('user_email') || ''
  };
}
function isLoggedIn() { return !!(localStorage.getItem('user_id') && localStorage.getItem('auth_token')); }

function saveSession(data) {
  localStorage.setItem('auth_token', data.token);
  localStorage.setItem('user_id', data.user_id);
  localStorage.setItem('user_name', data.full_name || 'Friend');
  localStorage.setItem('user_email', data.email);
  localStorage.setItem('user_avatar', localStorage.getItem('saved_avatar_' + data.email) || data.picture || '');
}

function clearSession() {
  // Save avatar before clearing so it restores on next login
  const email = localStorage.getItem('user_email');
  const avatar = localStorage.getItem('user_avatar');
  if (email && avatar) localStorage.setItem('saved_avatar_' + email, avatar);
  ['auth_token', 'user_id', 'user_name', 'user_email', 'user_avatar'].forEach(k => localStorage.removeItem(k));
}

function logout() {
  clearSession();
  window.google?.accounts?.id?.disableAutoSelect();
  window.location.href = 'index.html';
}

// Calls the backend with the login token. Returns the JSON, or throws an Error
// whose message can be shown to the user.
async function api(path, { method = 'GET', body } = {}) {
  const headers = {};
  const token = localStorage.getItem('auth_token');
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body) headers['Content-Type'] = 'application/json';

  let res;
  try {
    res = await fetch(API_BASE_URL + path, { method, headers, body: body && JSON.stringify(body), signal: AbortSignal.timeout(API_TIMEOUT_MS) });
  } catch (e) {
    if (e.name === 'TimeoutError') throw new Error('Mirra is taking too long to answer. Please try again.');
    throw new Error('Could not reach Mirra. Check your connection and try again.');
  }
  const data = await res.json().catch(() => null);
  if (res.ok) return data;

  if (res.status === 401 && token) {
    clearSession();
    window.location.href = 'signin.html?expired=1';
  }
  const detail = typeof data?.detail === 'string' ? data.detail : null;
  const fallback = res.status === 422 ? 'Please check what you entered and try again.' : 'Something went wrong. Please try again.';
  throw new Error(detail || fallback);
}
function getInitial(name) { return (name || 'F').charAt(0).toUpperCase(); }
function injectProfileDropdown() {
  document.getElementById('profileDropdown')?.remove();
  const user = getUser();
  const dropdown = document.createElement('div');
  dropdown.id = 'profileDropdown';
  dropdown.innerHTML = '<div class="pd-header"><div class="pd-name"></div><div class="pd-email"></div></div><a href="profile.html" class="pd-item">My Profile</a><a href="chat.html" class="pd-item">My Chats</a><button class="pd-item">Sign Out</button>';
  dropdown.querySelector('.pd-name').textContent = user.name;
  dropdown.querySelector('.pd-email').textContent = user.email || 'Mirra AI User';
  dropdown.querySelector('button').onclick = logout;
  document.body.appendChild(dropdown);
  setTimeout(() => {
    document.addEventListener('click', function closeDropdown(e) {
      if (!dropdown.contains(e.target)) {
        dropdown.remove();
        document.removeEventListener('click', closeDropdown);
      }
    });
  }, 10);
}
function updateNavbar() {
  const profileBtn = document.querySelector('.navbar-profile');
  const signinLink = document.querySelector('.navbar-links a[href="signin.html"]');
  if (!profileBtn) return;
  if (isLoggedIn()) {
    avatarInto(profileBtn, localStorage.getItem('user_avatar'), getUser().name);
    if (signinLink) {
      signinLink.href = 'chat.html';
      signinLink.textContent = 'Chat';
      signinLink.classList.toggle('active', document.body.dataset.page === 'chat');
    }
    profileBtn.onclick = (e) => { e.stopPropagation(); const ex = document.getElementById('profileDropdown'); if (ex) { ex.remove(); return; } injectProfileDropdown(); };
  } else {
    profileBtn.innerHTML = ICON_PERSON;
    profileBtn.onclick = () => window.location.href = 'signin.html';
  }
}

document.addEventListener('DOMContentLoaded', updateNavbar);

