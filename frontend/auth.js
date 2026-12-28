// Looks for the variable injected by your environment, otherwise falls back to localhost
const API_BASE_URL = (typeof process !== 'undefined' && process.env.VITE_API_BASE_URL) 
  ? process.env.VITE_API_BASE_URL 
  : (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1" 
      ? "http://localhost:10000" 
      : "https://mental-ai-chatbot-ag.onrender.com");
function getUser() {
  return {
    id: localStorage.getItem('user_id'),
    name: localStorage.getItem('user_name') || 'Friend',
    email: localStorage.getItem('user_email') || ''
  };
}
function isLoggedIn() { return !!localStorage.getItem('user_id'); }
function logout() {
  // Save avatar before clearing so it restores on next login
  const email = localStorage.getItem('user_email');
  const avatar = localStorage.getItem('user_avatar');
  if (email && avatar) localStorage.setItem('saved_avatar_' + email, avatar);
  localStorage.removeItem('user_id');
  localStorage.removeItem('user_name');
  localStorage.removeItem('user_email');
  window.location.href = 'index.html';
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

async function handleSignIn(email, password) {
  const response = await fetch(`${API_BASE_URL}/auth/signin`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password })
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || 'Sign in failed');
  localStorage.setItem('user_id', data.user_id);
  localStorage.setItem('user_name', data.full_name || 'Friend');
  localStorage.setItem('user_email', email);
  return data;
}

async function handleSignUp(email, password, full_name) {
  const response = await fetch(`${API_BASE_URL}/auth/signup`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password, full_name })
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || 'Sign up failed');
  localStorage.setItem('user_id', data.user_id);
  localStorage.setItem('user_name', full_name || 'Friend');
  localStorage.setItem('user_email', email);
  return data;
}

window.handleSignIn = handleSignIn;
window.handleSignUp = handleSignUp;

document.addEventListener('DOMContentLoaded', updateNavbar);

