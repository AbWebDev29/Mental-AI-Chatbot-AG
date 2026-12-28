// Four pictures cut into layers and put on one stage. Every layer keeps its place from the original picture,
// so a scene can be moved, scaled or shared between pages without coming apart.
{
  const page = document.body.dataset.page, still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const clamp = t => Math.max(0, Math.min(1, t)), lerp = (a, b, t) => a + (b - a) * t, ease = t => t * t * (3 - 2 * t);

  /* gears */
  const gear = (n, R, r, rim, hub, spokes) => {
    const P = (a, d) => `${(Math.cos(a) * d).toFixed(1)} ${(Math.sin(a) * d).toFixed(1)}`, s = 2 * Math.PI / n; let d = '';
    for (let i = 0; i < n; i++) { const a = i * s; d += `${i ? 'L' : 'M'}${P(a - s * .3, r)}L${P(a - s * .19, R)}Q${P(a, R + 1.5)} ${P(a + s * .19, R)}L${P(a + s * .3, r)}`; }
    d += 'Z';
    if (spokes) for (let k = 0; k < spokes; k++) { const w = 2 * Math.PI / spokes, a = k * w, g1 = 9 / rim, g2 = 9 / hub; d += `M${P(a + g1, rim)}A${rim} ${rim} 0 0 1 ${P(a + w - g1, rim)}L${P(a + w - g2, hub)}A${hub} ${hub} 0 0 0 ${P(a + g2, hub)}Z`; }
    else if (rim) for (let k = 0; k < hub; k++) { const a = k * 2 * Math.PI / hub, x = Math.cos(a) * rim, y = Math.sin(a) * rim; d += `M${(x - 13).toFixed(1)} ${y.toFixed(1)}a13 13 0 1 0 26 0a13 13 0 1 0 -26 0Z`; }
    return d;
  };
  const GEARS = [ // x, y, teeth, outer, root, inner rim (or hole ring), hub (or hole count), spokes, face, side, start angle
    [187, 113, 24, 111, 97, 80, 24, 6, '#929bc6', '#474d74', 0],
    [354, 203, 20, 95, 81, 44, 5, 0, '#6bafbe', '#38788d', .1],
    [576, 148, 30, 142, 127, 109, 30, 5, '#7da39b', '#3d5f5b', .05],
    [184, 373, 31, 147, 132, 112, 32, 5, '#bfbdad', '#77756b', .08],
    [459, 394, 27, 128, 114, 0, 0, 0, '#a3cfb5', '#6b9c84', 0],
  ];
  const DIR = [1, -1, 1, -1, 1];
  const gearSvg = (list, box) => `<svg class="gears" viewBox="${box.join(' ')}" aria-hidden="true">${list.map(([x, y, n, R, r, a, b, s, face, side, st], i) => {
    const d = gear(n, R, r, a, b, s); return `<g transform="translate(${x} ${y})" data-n="${n}" data-dir="${DIR[i % 5]}" data-a="${st}">${[4, 2.7, 1.4].map(o => `<g transform="translate(${-o} ${o})"><path class="cogw" fill="${side}" fill-rule="evenodd" d="${d}"/></g>`).join('')}<path class="cogw" fill="${face}" fill-rule="evenodd" d="${d}"/>${s || a ? '' : `<circle r="${r - 9}" fill="#b0d8c0"/>`}</g>`; }).join('')}</svg>`;
  const cogUri = (n, face, side) => { const d = gear(n, 94, 80, 0, 0, 0); return `url("data:image/svg+xml,${encodeURIComponent(`<svg xmlns='http://www.w3.org/2000/svg' viewBox='-98 -98 196 196'><path fill='${face}' stroke='${side}' stroke-width='3' d='${d}'/><circle r='64' fill='#fff8ea'/></svg>`)}")`; };
  [['#ee4a24', '#a82a0a'], ['#3f9b8b', '#1f685d'], ['#e0a13c', '#a2620f'], ['#929bc6', '#474d74']].forEach(([a, b], i) => document.documentElement.style.setProperty(`--cog${i + 1}`, cogUri(18, a, b)));

  /* scenes: each layer is a picture name, or a group that moves together: [origin x, origin y, motion, layers] */
  const LADDER = `<svg class="full" viewBox="0 0 600 943" aria-hidden="true">${[['#0d3b3a', .22, -11, 4], ['#14110d', 1, 0, 0]].map(([c, o, dx, dy]) => `<g stroke="${c}" stroke-opacity="${o}" stroke-width="5" fill="none" transform="translate(${dx} ${dy})"><path d="M227 405L123 943M361 405L258 943${[470, 538.5, 607, 676, 745, 813.5, 882].map(y => `M${227 - (y - 405) * .1933} ${y}H${361 - (y - 405) * .1914}`).join('')}"/></g>`).join('')}</svg>`;
  const HILL = '<svg class="full" viewBox="0 0 600 943" aria-hidden="true"><path fill="#a24c00" d="M-400 238H82L150 262 262 640 262 868H620V943H-400Z"/></svg>';
  const TWIG = '<svg class="full" viewBox="0 0 600 943" aria-hidden="true"><g fill="#e6c4a8"><path d="M38 741C60 716 105 722 118 747 96 780 55 778 38 741Z"/><path d="M98 717C130 708 165 722 166 768 136 762 112 744 98 717Z"/><path d="M114 800C150 788 188 800 200 822 172 850 128 846 114 800Z"/></g><path fill="none" stroke="#7d1c0b" stroke-width="3.5" stroke-linecap="round" d="M58 739C130 744 200 790 262 862M106 721C130 738 152 758 166 776M118 802C150 818 190 816 222 826"/></svg>';
  const HEART = `<svg class="piece" viewBox="230 105 300 245" aria-hidden="true"><path class="p-shade" d="${PIECE}"/><path fill="#f5eed6" d="${PIECE}"/><path fill="#b32a14" d="M376 305C352 286 336 270 336 248 336 224 364 218 376 238 388 218 416 224 416 248 416 270 400 286 376 305Z"/><path fill="#cf4a31" d="M376 238C388 218 416 224 416 248 416 254 414 260 411 265L337 254C334 224 364 218 376 238Z"/></svg>`;
  const TICKS = '<svg class="full ticks" viewBox="444 150 291 793" aria-hidden="true"><path stroke="#fbf3cf" stroke-width="6" d="M634 238L650 258M675 218L680 248M719 216L715 250"/></svg>';
  const BRAIN = 'M157 330C159 300 172 262 197 233 232 197 280 163 322 149 352 140 388 138 408 146 440 160 453 192 451 224 449 252 432 272 409 283 382 292 352 304 334 322 312 345 312 368 292 384 270 400 240 404 216 400 180 394 154 364 157 330Z';
  const SPROUTS = [['f5', 205, 335, 88], ['f3', 262, 262, 62], ['f6', 322, 205, 78], ['f1', 222, 268, 52], ['f2', 392, 208, 74], ['f4', 345, 268, 58], ['f7', 288, 318, 40], ['f1', 372, 160, 40], ['f3', 425, 250, 44], ['f6', 268, 365, 54], ['f2', 285, 192, 44]];
  const SCENES = {
    bloom: { box: [22, 12, 616, 888], layers: [[120, 560, 'sway s2', ['c4b']], [430, 640, 'sway s3', ['c5']], 'head', 'sprouts', [190, 130, 'sway', ['c1', 'f1']], [118, 300, 'sway s3', ['c3', 'f2']], [510, 150, 'sway s2', ['c2', 'f3']], [350, 112, 'sway s2', ['c8', 'f7']], [480, 830, 'sway s3', ['c6', 'f6']], [190, 900, 'sway', ['c7']], [130, 640, 'sway s2', ['c4', 'f4', 'f5']], [335, 600, 'lean', ['man', [306, 372, 'wipe', ['arm']]]]] },
    puzzle: { box: [0, 0, 600, 943], layers: [HILL, [100, 340, 'sway', ['l1']], [0, 560, 'sway s2', ['l3']], [40, 520, 'sway s3', ['l2']], [250, 850, 'sway s2', [TWIG]], [40, 640, 'sway s3', ['l4']], 'phead', LADDER, HEART, 'woman'] },
    yellow: { box: [444, 150, 291, 793], layers: [[530, 385, 'lid', ['ylid']], [650, 392, 'throb', ['ybrain']], TICKS, 'ylow', [708, 776, 'peer', ['sci']]] },
    gears: { box: [30, 0, 690, 530], layers: ['foliage', gearSvg(GEARS, [30, 0, 690, 530]), [150, 130, 'tilt', ['py', 'w1']], [184, 420, 'tilt s2', ['pr', 'w2']], [610, 40, 'tilt s3', ['man3']]] },
    paper: { box: [55, 85, 625, 630], layers: [...[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13].map(i => `q${i}`), [400, 640, 'throb', ['pbrain']], 'bub:b1:Anxious', 'bub:b2:Overwhelmed', 'bub:b3:Happy', 'bub:b4:Tired', 'bub:b5:Stressed'] },
  };
  const SPIN = /^f\d$/;
  const build = (name, live = true) => {
    const { box: [X, Y, W, H], layers } = SCENES[name], at = (x, y, w, h) => `left:${((x - X) / W * 100).toFixed(3)}%;top:${((y - Y) / H * 100).toFixed(3)}%;width:${(w / W * 100).toFixed(3)}%`;
    const one = l => {
      if (Array.isArray(l)) return `<div class="grp ${l[2]}" style="transform-origin:${((l[0] - X) / W * 100).toFixed(2)}% ${((l[1] - Y) / H * 100).toFixed(2)}%">${l[3].map(one).join('')}</div>`;
      if (l[0] === '<') return l === HEART ? HEART.replace('class="piece"', `class="piece" style="${at(230, 105, 300)}"`) : l;
      if (l === 'sprouts') return `<svg class="full tidy" viewBox="${X} ${Y} ${W} ${H}" aria-hidden="true"><path fill="#ff8a70" stroke="#ff8a70" stroke-width="7" d="${BRAIN}"/><path fill="#ff9d86" d="M157 330C159 300 172 262 197 233 260 240 262 320 216 400 180 394 154 364 157 330Z"/></svg>` + SPROUTS.map(([f, x, y, d], i) => `<img class="sprout" style="${at(x - d / 2, y - d / 2, d)};transition-delay:${i * 60}ms" src="assets/theme/${f}.webp" alt="">`).join('');
      if (l.startsWith('bub:')) { const [, k, mood] = l.split(':'), b = BOX[k]; return `<a class="bub ${k}" style="${at(...b)};aspect-ratio:${b[2]}/${b[3]}" href="chat.html?initialMood=${mood}"><img src="assets/theme/${k}.webp" alt=""><span>${mood}</span></a>`; }
      return `<img class="${SPIN.test(l) ? 'spin' : l[0] === 'q' ? 'bit' : ''}" style="${at(...BOX[l])}${l[0] === 'q' ? `;--d:${(+l.slice(1) * 1.7 % 5).toFixed(1)}s` : ''}" src="assets/theme/${l}.webp" alt="">`;
    };
    return layers.map(one).join('');
  };
  $$('.tree-slot').forEach(e => { const k = page === 'about' ? 'puzzle' : 'bloom'; e.classList.add('scene'); e.dataset.scene = k; if (k === 'bloom') e.classList.add('flip'); });

  /* art behind the other pages: a jigsaw field across the whole page, with pieces of all four pictures around it */
  const bg = $('.gradient-bg');
  if (page !== 'home') {
    const J = 150, k = (x, y, a, s) => { // one jigsaw edge, tab on side s
      const t = [[52, 0], [61, 0, 55, -8, 55, -17], [55, -43, 95, -43, 95, -17], [95, -8, 89, 0, 98, 0], [150, 0]], q = c => c.map((_, i) => i % 2 ? null : a ? `${x - c[i + 1] * s} ${y + c[i]}` : `${x + c[i]} ${y + c[i + 1] * s}`).filter(Boolean).join(' ');
      return `M${x} ${y}L${q(t[0])}C${q(t[1])}C${q(t[2])}C${q(t[3])}L${q(t[4])}`; };
    const field = `<svg class="field" aria-hidden="true"><defs><pattern id="jig" width="300" height="300" patternUnits="userSpaceOnUse"><path fill="none" stroke="currentColor" stroke-width="3" d="${k(0, 0, 0, 1)}${k(J, 0, 0, -1)}${k(0, J, 0, -1)}${k(J, J, 0, 1)}${k(0, 0, 1, 1)}${k(0, J, 1, -1)}${k(J, 0, 1, -1)}${k(J, J, 1, 1)}"/></pattern></defs><rect width="100%" height="100%" fill="url(#jig)"/></svg>`;
    const s = (n, css, m = 'sway') => `<img class="deco ${m}" src="assets/theme/${n}.webp" alt="" style="${css}">`;
    const cogs = (css, i) => `<div class="deco" style="${css}">${gearSvg([[0, 0, ...GEARS[i].slice(2)]], [-150, -150, 300, 300])}</div>`;
    const garland = s('c3', 'left:-1vw;top:16vh;width:10vw') + s('c6', 'scale:-1 1;left:-1vw;bottom:5vh;width:14vw', 'sway s2') + s('c2', 'right:-3vw;top:9vh;width:16vw', 'sway s3') + s('c5', 'scale:-1 1;right:-4.5vw;bottom:9vh;width:13vw', 'sway s2');
    const cogset = cogs('left:-17vw;top:12vh;width:24vw', 0) + cogs('left:-20vw;bottom:-4vh;width:28vw', 3) + cogs('right:-22vw;top:16vh;width:29vw', 2) + cogs('right:-13vw;bottom:2vh;width:20vw', 1);
    const bits = [[0, 6, 30], [3, 2, 62], [5, 13, 9], [6, 5, 91], [8, 90, 40], [9, 80, 12], [11, 15, 64], [13, 95, 78]].map(([q, x, y], i) => s(`q${q}`, `left:${x}vw;top:${y}vh;width:${38 + i % 3 * 10}px;--d:${i * .6}s`, 'bit')).join('');
    const ART = {
      signin: s('c5', 'left:-5vw;top:28vh;width:14vw', 'sway s2') + s('c6', 'right:-1vw;bottom:-2vh;width:16vw') + bits,
      about: s('c2', 'right:-3vw;top:58vh;width:16vw', 'sway s3') + bits, chat: s('c2', 'right:-3vw;top:7vh;width:16vw', 'sway s3') + s('c5', 'scale:-1 1;right:-4.5vw;bottom:15vh;width:13vw', 'sway s2') + bits,
      games: cogset + s('c6', 'scale:-1 1;left:-2vw;bottom:-3vh;width:11vw', 'sway s2') + s('c6', 'right:-1vw;bottom:-3vh;width:10vw', 'sway s3'), support: bits + s('pbrain', 'right:-28vw;bottom:-10vh;width:38vw', 'throb') + s('c6', 'scale:-1 1;left:-1vw;bottom:2vh;width:12vw', 'sway s2') + s('c3', 'left:-1vw;top:14vh;width:8vw'),
      profile: garland + bits, game: cogs('left:-9vw;top:10vh;width:26vw', 0) + cogs('right:-8vw;bottom:-10vh;width:32vw', 4) + s('c5', 'scale:-1 1;right:-4.5vw;top:12vh;width:13vw', 'sway s2') + s('c6', 'scale:-1 1;left:-1vw;bottom:3vh;width:14vw', 'sway s3') + bits,
    };
    bg.innerHTML = field + (ART[page.startsWith('game-') ? 'game' : page] || bits);
  } else bg.innerHTML = '';
  $$('[data-scene]').forEach(e => { e.innerHTML = build(e.dataset.scene); const [, , w, h] = SCENES[e.dataset.scene].box; e.style.aspectRatio = `${w}/${h}`; });

  /* jigsaw seams: the next section's colour clicks into the one above it */
  const seams = () => $$('.seam').forEach(s => { const W = s.clientWidth, n = Math.max(3, Math.round(W / 190)), w = W / n; let d = `M0 62`, dn = ''; for (let i = 0; i < n; i++) { const c = (i + .5) * w, u = i % 2 ? 1 : -1, y = v => 62 + u * v; const t = `C${c - 8} 62 ${c - 14} ${y(12)} ${c - 21} ${y(20)}C${c - 34} ${y(56)} ${c + 34} ${y(56)} ${c + 21} ${y(20)}C${c + 14} ${y(12)} ${c + 8} 62 ${c + 14} 62`; if (u < 0) d += `H${c - 14}${t}`; else dn += `M${c - 14} 61${t}Z`; } s.innerHTML = `<path d="${d}H${W}V${126}H0Z"/><path class="dn" d="${dn}"/>`; s.setAttribute('viewBox', `0 0 ${W} 126`); }); // tabs point up and sockets point down
  seams(); addEventListener('resize', seams);

  /* mood picked: the clutter clears and the mind blooms */
  window.treeMood = () => document.body.classList.add('bloomed');

  /* motion */
  const wheels = $$('.gears > g'), piece = $('.piece'), slot = piece && piece.closest('.scene'), jigs = $$('.jig'), cogs = $$('.cog-art > i'), bubs = $$('.bub'), copy = $('.gear-copy');
  let turn = 0, last = 0, ly = scrollY, vel = 0, set = false, mx = 0, my = 0, px = 0, py = 0;
  addEventListener('pointermove', e => { mx = e.clientX / innerWidth - .5; my = e.clientY / innerHeight - .5; }, { passive: true });
  const burst = () => { slot.classList.add('click'); for (let i = 0; i < 14; i++) { const s = document.createElement('i'); s.className = 'spark'; s.style.cssText = `left:62.7%;top:26.6%;--a:${i / 14 * 360}deg;--r:${90 + i % 3 * 34}px;background:${['#f5eed6', '#ee4a24', '#3f9b8b', '#ffb9a8'][i % 4]}`; slot.append(s); setTimeout(() => s.remove(), 1000); } };
  const frame = ms => {
    const T = ms / 1000, dt = Math.min(.05, T - last || 0), H = innerHeight; last = T;
    vel = lerp(vel, scrollY - ly, .15); ly = scrollY; turn += still ? 0 : dt * .16 + vel * .0016;
    wheels.forEach(g => { const a = (+g.dataset.a + g.dataset.dir * turn * 24 / g.dataset.n) * 57.2958; g.querySelectorAll('.cogw').forEach(p => p.setAttribute('transform', `rotate(${a.toFixed(2)})`)); });
    cogs.forEach((c, i) => { c.style.transform = `rotate(${((i % 2 ? -1 : 1) * turn * 76 + (i % 2) * 10).toFixed(2)}deg)`; });
    if (piece) {
      const r = slot.getBoundingClientRect(), u = r.width / 600, src = $('[data-scene=bloom] .arm-spot') || $('[data-scene=bloom] img[src*="arm"]');
      const mid = r.top + 250 * u, go = page === 'home' ? clamp((H * 1.15 - mid) / (H * .5)) : 1, fit = still ? 1 : page === 'home' ? ease(clamp((H * .56 - mid) / (H * .13))) : ease(clamp((T % 9 - 1.5) / .8)) * (1 - ease(clamp((T % 9 - 8) / .8)));
      let x = lerp(-34, 0, fit), y = lerp(48, 0, fit), a = lerp(-17, 0, fit), k = 1;
      if (go < 1 && src && !still) { // in flight from the brain being tidied to the hands on the ladder
        const s = src.getBoundingClientRect(), sx = (s.left + s.width * .55 - r.left) / u - 376, sy = (s.top + s.height * .12 - r.top) / u - 250, e = ease(go); k = lerp(.3, 1, e); a = lerp(24, -17, e) + Math.sin(e * Math.PI) * -200 + (1 - go) * Math.sin(T * 1.4) * 7;
        x = lerp(sx, x, e) + Math.sin(e * Math.PI) * 120; y = lerp(sy, y, e) - Math.sin(e * Math.PI) * 60 + (1 - go) * Math.sin(T * 1.7) * 6;
      } else if (fit < 1) { y += Math.sin(T * 1.6) * 3 * (1 - fit); a += Math.sin(T * 1.2) * 2 * (1 - fit); }
      piece.style.transform = `translate(${x * u}px,${y * u}px) rotate(${a}deg) scale(${k})`;
      piece.style.setProperty('--lift', (1 - fit).toFixed(2)); if (fit >= 1 && !set) { set = true; if (!still) burst(); } else if (fit < .5) { set = false; slot.classList.remove('click'); }
    }
    if (!still) {
      jigs.forEach((j, i) => { const t = 1 - ease(clamp((H * 1.02 - (j.parentElement.getBoundingClientRect().top + j.offsetTop)) / (H * .3))); j.style.transform = `translate(${(i % 2 ? 1 : -1) * t * 70}px,${t * 46}px) rotate(${(i % 2 ? 1 : -1) * t * 9}deg)`; });
      px = lerp(px, mx, .06); py = lerp(py, my, .06); document.body.style.setProperty('--px', px.toFixed(3)); document.body.style.setProperty('--py', py.toFixed(3));
      requestAnimationFrame(frame);
    }
  };
  bubs.forEach(b => b.classList.add('in'));
  if (!still && bubs.length) { bubs.forEach(b => b.classList.remove('in')); new IntersectionObserver((e, o) => { if (e[0].isIntersecting) { bubs.forEach((b, i) => setTimeout(() => b.classList.add('in'), i * 170)); o.disconnect(); } }, { threshold: .3 }).observe($('[data-scene=paper]')); }
  addEventListener('load', () => { seams(); requestAnimationFrame(frame); if (still) { addEventListener('resize', () => requestAnimationFrame(frame)); } });
}
