// Shared by every page. Needs art.js first.
const ICON_PERSON = glyph('person');

function note(msg) {
  const t = document.getElementById('toast') || document.body.appendChild(Object.assign(document.createElement('div'), { id: 'toast', className: 'toast' }));
  t.setAttribute('role', 'status');
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(note.timer);
  note.timer = setTimeout(() => t.classList.remove('show'), 4000);
}

// Avatar is an image URL, an emoji, or missing (falls back to the initial).
function avatarInto(el, avatar, name) {
  if (avatar && /^(data:image|http)/.test(avatar)) {
    const img = new Image();
    img.src = avatar;
    img.alt = '';
    img.style.cssText = 'width:100%;height:100%;object-fit:cover;border-radius:50%';
    el.replaceChildren(img);
  } else {
    el.textContent = avatar || (name || 'F').charAt(0).toUpperCase();
  }
}

document.addEventListener('keydown', e => {
  if ((e.key === 'Enter' || e.key === ' ') && e.target.matches('[role=button]')) { e.preventDefault(); e.target.click(); }
});
