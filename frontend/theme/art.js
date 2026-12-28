// Line art. Each glyph is a little constellation: closed or open runs of points on a 100x100 grid.
const arcPts = (cx, cy, r, from, to, n) => Array.from({ length: n + 1 }, (_, i) => { const a = (from + (to - from) * i / n) * Math.PI / 180; return [cx + Math.cos(a) * r, cy + Math.sin(a) * r]; });
const flower = Array.from({ length: 15 }, (_, i) => { const a = (i * 24 - 102) * Math.PI / 180, r = i % 3 === 2 ? 14 : 32; return [50 + Math.cos(a) * r, 36 + Math.sin(a) * r]; });
const Z = 'z';
const JAR = [[36, 30], [24, 43], [24, 82], [34, 91], [66, 91], [76, 82], [76, 43], [64, 30], Z];
const GLYPHS = {
  breathe: [[...arcPts(46, 54, 34, 0, 330, 11), Z], [...arcPts(80, 20, 10, 0, 300, 5), Z], arcPts(46, 54, 23, 190, 260, 2)],
  doodle: [[...flower, Z], [...arcPts(50, 36, 7, 0, 300, 5), Z], [[50, 60], [48, 78], [50, 97]], [[48, 80], [64, 68], [76, 70], [66, 82], [49, 88]]],
  grounding: [[[32, 92], [26, 66], [10, 47], [16, 41], [30, 53], [27, 21], [35, 19], [42, 46], [45, 11], [53, 11], [54, 46], [63, 17], [71, 20], [66, 51], [80, 34], [87, 39], [75, 68], [68, 92], Z]],
  worry: [[[32, 16], [68, 16], [68, 28], [32, 28], Z], JAR, [[42, 66], [51, 57], [61, 66], [54, 79], [43, 77], Z]],
  mood: [[[18, 20], [82, 20], [90, 42], [82, 62], [54, 64], [36, 86], [38, 64], [16, 62], [10, 42], Z], [[36, 42], [50, 51], [64, 42]]],
  gratitude: [JAR, [[33, 27], [67, 27]], [[50, 82], [35, 66], [39, 55], [50, 61], [61, 55], [65, 66], Z], [[40, 8], [50, 16], [62, 5]]],
  affirmations: [[[30, 12], [82, 22], [70, 90], [18, 80], Z], [[47, 67], [35, 49], [42, 38], [51, 45], [62, 42], [65, 54], Z]],
  rain: [[[20, 52], [13, 40], [26, 30], [36, 16], [56, 14], [68, 28], [82, 30], [88, 44], [78, 54], Z], [[33, 64], [27, 80]], [[52, 64], [44, 90]], [[70, 64], [64, 80]]],
  reframe: [[[22, 22], [78, 22], [78, 78], [22, 78], Z], [[50, 8], [92, 50], [50, 92], [8, 50], Z]],
  colour: [arcPts(50, 74, 42, 180, 360, 8), arcPts(50, 74, 29, 180, 360, 6), arcPts(50, 74, 16, 180, 360, 4)],
  kindness: [[[50, 88], [17, 53], [14, 33], [30, 18], [50, 32], [70, 18], [86, 33], [83, 53], Z], [[28, 38], [34, 31]]],
  mindful: [[[24, 76], [20, 48], [44, 22], [84, 14], [80, 52], [56, 78], Z], [[12, 90], [42, 58], [84, 14]], [[42, 58], [40, 38]], [[42, 58], [64, 57]]],
  emotions: [[...arcPts(50, 50, 40, 22.5, 337.5, 7), Z], ...[0, 1, 2, 3].map(i => arcPts(50, 50, 40, 22.5 + i * 45, 202.5 + i * 45, 1)), [...arcPts(50, 50, 13, 0, 300, 5), Z]],
  crisis: [[[24, 14], [40, 12], [46, 34], [36, 42], [58, 66], [68, 56], [88, 64], [84, 80], [70, 88], [38, 68], [18, 38], Z]],
  selfcare: [[[50, 92], [50, 56]], [[50, 60], [26, 58], [14, 34], [38, 36], Z], [[50, 56], [56, 28], [84, 14], [80, 44], Z]],
  therapist: [[...arcPts(50, 28, 16, 0, 315, 7), Z], [[18, 88], [24, 62], [40, 52], [50, 62], [60, 52], [76, 62], [82, 88], Z]],
  community: [[...arcPts(50, 20, 11, 0, 300, 5), Z], [...arcPts(20, 74, 11, 0, 300, 5), Z], [...arcPts(80, 74, 11, 0, 300, 5), Z], [[43, 30], [26, 64]], [[57, 30], [74, 64]], [[32, 76], [68, 76]]],
  chat: [[[14, 20], [86, 20], [86, 66], [48, 66], [28, 86], [30, 66], [14, 66], Z]],
  memory: [arcPts(50, 50, 38, -60, 250, 9), [[50, 26], [50, 52], [68, 62]]],
  lock: [[[20, 46], [80, 46], [80, 90], [20, 90], Z], [[32, 46], [32, 26], [50, 12], [68, 26], [68, 46]], [[50, 62], [50, 74]]],
  mail: [[[10, 24], [90, 24], [90, 78], [10, 78], Z], [[10, 26], [50, 56], [90, 26]]],
  person: [[...arcPts(50, 30, 18, 0, 315, 7), Z], [[14, 90], [22, 64], [50, 56], [78, 64], [86, 90]]],
};
function glyph(name) {
  const runs = GLYPHS[name] || [];
  const lines = runs.map(r => `<path d="M${r.filter(p => p !== Z).map(p => p.map(v => +v.toFixed(1)).join(' ')).join('L')}${r.includes(Z) ? 'Z' : ''}"/>`).join('');
  const nodes = runs.flatMap((r, j) => r.filter(p => p !== Z).map(([x, y], i) => `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${(i * 7 + j * 3) % 5 === 0 ? 3.6 : 2.1}"/>`)).join('');
  return `<svg class="glyph" viewBox="-4 -4 108 108" aria-hidden="true"><g class="gl">${lines}</g><g class="gn">${nodes}</g></svg>`;
}
const FACES = {
  happy: '<path d="M13 17q2-3 4 0M23 17q2-3 4 0M13 23q7 8 14 0"/>',
  sad: '<path d="M13 17h3M24 17h3M14 27q6-6 12 0"/><path d="M27 21q2 3 0 4t0-4" fill="currentColor"/>',
  anxious: '<path d="M12 14l4-2M28 14l-4-2M13 26l3-2 3 2 3-2 3 2 2-1"/><circle cx="15" cy="18" r="1"/><circle cx="25" cy="18" r="1"/>',
  stressed: '<path d="M12 14l5 3-5 2M28 14l-5 3 5 2M14 26h12"/>',
  frustrated: '<path d="M12 14l5 3-5 2M28 14l-5 3 5 2M14 26h12"/>',
  numb: '<path d="M13 17h4M23 17h4"/>',
  grateful: '<path d="M12 18q3-4 6 0M22 18q3-4 6 0M12 24q8 10 16 0Z"/>',
  tired: '<path d="M12 18q2 2 4 0M24 18q2 2 4 0"/><ellipse cx="20" cy="26" rx="2.6" ry="2.2"/>',
  overwhelmed: '<path d="M20 20q2-2 3 1t-4 4-7-4 5-9 12 3-3 13-13 2"/>',
};
const face = n => `<svg class="face" viewBox="0 0 40 40" aria-hidden="true"><path class="fb" d="M20 3C31 2 38 10 37 20S30 38 19 37 2 30 3 19 10 4 20 3Z"/>${FACES[n]}</svg>`;
const MARK = `<svg viewBox="0 0 100 100" aria-hidden="true"><rect width="100" height="100" fill="#ee4a24"/><path d="M22 34H42C36 22 42 14 50 14S64 22 58 34H78V52C90 46 97 52 97 60S90 74 78 68V88H22V68C34 74 40 68 40 60S34 46 22 52Z" fill="#fff8ea"/></svg>`;
function fillArt(root = document) {
  root.querySelectorAll('[data-g]').forEach(e => { if (!e.firstChild) e.innerHTML = glyph(e.dataset.g); });
  root.querySelectorAll('[data-face]').forEach(e => { if (!e.querySelector('svg')) e.insertAdjacentHTML('afterbegin', face(e.dataset.face)); });
  root.querySelectorAll('.logo-circle,.chat-header-avatar').forEach(e => { e.innerHTML = MARK; });
}
fillArt();
