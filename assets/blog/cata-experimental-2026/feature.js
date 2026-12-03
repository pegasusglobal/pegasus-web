/* Feature post: cata experimental — hero pause, reveals, sensory map morph. */
(function () {
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const io = (cb, opts) => new IntersectionObserver(cb, opts);

  /* ---- Hero: a slow dolly down the barrel aisle. The aisle repeats every barrel (DZ),
     so moving the camera one module in 5 s and starting over loops with no visible cut. ---- */
  const hero = document.querySelector('.cx-hero');
  const btn = hero && hero.querySelector('.cx-motion');
  const art = hero && hero.querySelector('.cx-hero-art');
  if (hero && art) {
    const d = art.dataset;
    const VX = +d.vx, VY = +d.vy, FOC = +d.foc, WALL = +d.wall, R = +d.r, FLOOR = +d.floor, CEIL = +d.ceil, DZ = +d.dz, ZFAR = +d.zfar;
    const ROWS = d.rows.split(',').map(Number);
    const sx = (X, z) => VX + X * FOC / z;
    const sy = (Y, z) => VY + Y * FOC / z;
    const fade = (z) => Math.min(1, Math.max(0, (ZFAR - z) / DZ));
    const fog = (z) => Math.pow(Math.min(1, Math.max(0, (z - 900) / (ZFAR - 900))), 1.25) * 0.9;
    const n = (v) => v.toFixed(1);
    const heads = Array.from(art.querySelectorAll('g.h')).map((g) => ({
      g, fogEl: g.querySelector('.fog'), side: +g.dataset.side, Y: ROWS[+g.dataset.row], z0: +g.dataset.z }));
    const beams = Array.from(art.querySelectorAll('.beams polygon')).map((el) => ({ el, z0: +el.dataset.z }));
    const joints = Array.from(art.querySelectorAll('.xj line')).map((el) => ({ el, z0: +el.dataset.z }));
    const LOOP = 5000;
    const render = (t) => {   // t in [0, 1): fraction of one module travelled
      const off = t * DZ;
      heads.forEach((h) => {
        const z = h.z0 - off;
        const x0 = sx(h.side * WALL, z - R), x1 = sx(h.side * WALL, z + R);
        const rx = Math.abs(x1 - x0) / 2, ry = R * FOC / z;
        h.g.setAttribute('transform', `translate(${n((x0 + x1) / 2)} ${n(sy(h.Y, z))}) scale(${((h.side < 0 ? -1 : 1) * rx / 100).toFixed(4)} ${(ry / 100).toFixed(4)})`);
        h.g.setAttribute('opacity', fade(z).toFixed(3));
        h.fogEl.setAttribute('opacity', fog(z).toFixed(3));
      });
      beams.forEach((b) => {
        const z = b.z0 - off, t2 = 50;
        b.el.setAttribute('points', `${n(sx(-WALL - 120, z))},${n(sy(CEIL, z))} ${n(sx(WALL + 120, z))},${n(sy(CEIL, z))} ${n(sx(WALL + 120, z))},${n(sy(CEIL + t2, z))} ${n(sx(-WALL - 120, z))},${n(sy(CEIL + t2, z))}`);
        b.el.setAttribute('opacity', fade(z).toFixed(3));
      });
      joints.forEach((j) => {
        const z = j.z0 - off;
        j.el.setAttribute('x1', n(sx(-WALL - 200, z))); j.el.setAttribute('x2', n(sx(WALL + 200, z)));
        j.el.setAttribute('y1', n(sy(FLOOR, z))); j.el.setAttribute('y2', n(sy(FLOOR, z)));
        j.el.setAttribute('opacity', fade(z).toFixed(3));
      });
    };
    let userPaused = reduce, visible = true, raf = 0, elapsed = 0, last = 0;
    const tick = (now) => {
      elapsed += Math.min(100, now - last); last = now;
      render((elapsed % LOOP) / LOOP);
      raf = requestAnimationFrame(tick);
    };
    const apply = () => {
      const paused = userPaused || !visible;
      hero.classList.toggle('is-paused', paused);
      cancelAnimationFrame(raf);
      if (!paused) { last = performance.now(); raf = requestAnimationFrame(tick); }
      if (btn) {
        btn.textContent = userPaused ? btn.dataset.play : btn.dataset.pause;
        btn.setAttribute('aria-pressed', String(userPaused));
      }
    };
    if (btn) {
      if (reduce) btn.hidden = true;
      btn.addEventListener('click', () => { userPaused = !userPaused; apply(); });
    }
    io(([e]) => { visible = e.isIntersecting; apply(); }).observe(hero);
    apply();
  }

  /* ---- Floating WhatsApp: hidden over the hero and the closing card ---- */
  const float = document.querySelector('.wa-float');
  const guards = [hero, document.querySelector('.cx-explorer'), document.querySelector('.cx-inline-cta'), document.querySelector('.cx-cta')].filter(Boolean);
  if (float && guards.length) {
    const seen = new Set();
    const g = io((entries) => {
      entries.forEach((e) => { if (e.isIntersecting) seen.add(e.target); else seen.delete(e.target); });
      float.classList.toggle('is-hidden', seen.size > 0);
    });
    guards.forEach((el) => g.observe(el));
  }

  /* ---- Reveal on scroll ---- */
  const revealer = io((entries) => entries.forEach((e) => {
    if (e.isIntersecting) { e.target.classList.add('in'); revealer.unobserve(e.target); }
  }), { rootMargin: '0px 0px -8% 0px' });
  document.querySelectorAll('.cx-reveal').forEach((el) => revealer.observe(el));

  /* ---- Sensory map: the shape morphs between samples ---- */
  const explorer = document.querySelector('.cx-explorer');
  if (!explorer) return;
  const page = document.querySelector('.cx-page') || document.documentElement;
  const svg = explorer.querySelector('.cx-radar');
  const shape = svg.querySelector('.shape');
  const dots = Array.from(svg.querySelectorAll('.dot'));
  const ghosts = svg.querySelector('.ghosts');
  const buttons = Array.from(explorer.querySelectorAll('.cx-switch button'));
  const panels = Array.from(explorer.querySelectorAll('.cx-sample-panel'));
  const rows = Array.from(explorer.querySelectorAll('.cx-values > div'));
  const RMAX = 170, SCALE = 15;
  const parse = (b) => b.dataset.values.split(',').map(Number);
  const point = (i, v) => {
    const a = (-90 + 60 * i) * Math.PI / 180;
    const r = RMAX * v / SCALE;
    return [r * Math.cos(a), r * Math.sin(a)];
  };
  const pts = (vals) => vals.map((v, i) => point(i, v).map((n) => n.toFixed(1)).join(',')).join(' ');
  const decimal = document.documentElement.lang === 'es' ? ',' : '.';
  const fmt = (v) => (Math.round(v * 2) / 2).toString().replace('.', decimal);
  const ease = (t) => (t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

  let current = parse(buttons[0]);
  let raf = 0;
  const draw = (vals) => {
    shape.setAttribute('points', pts(vals));
    vals.forEach((v, i) => { const [x, y] = point(i, v); dots[i].setAttribute('cx', x.toFixed(1)); dots[i].setAttribute('cy', y.toFixed(1)); });
  };
  const morph = (to) => {
    cancelAnimationFrame(raf);
    const from = current.slice();
    if (reduce) { current = to; draw(to); return; }
    const t0 = performance.now(), dur = 900;
    const step = (now) => {
      const k = ease(Math.min(1, (now - t0) / dur));
      current = from.map((v, i) => v + (to[i] - v) * k);
      draw(current);
      if (k < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
  };
  const select = (b) => {
    const idx = buttons.indexOf(b);
    const vals = parse(b);
    buttons.forEach((o) => o.setAttribute('aria-pressed', String(o === b)));
    panels.forEach((p) => { p.hidden = p.dataset.sample !== b.dataset.sample; });
    explorer.querySelector('.cx-switch').style.setProperty('--i', idx);
    page.style.setProperty('--cx-accent', b.dataset.accent);
    ghosts.innerHTML = buttons.filter((o) => o !== b).map((o) => `<polygon points="${pts(parse(o))}"/>`).join('');
    rows.forEach((row, i) => {
      row.querySelector('.bar i').style.setProperty('--v', (vals[i] / SCALE).toFixed(4));
      row.querySelector('b').textContent = fmt(vals[i]);
    });
    morph(vals);
  };
  buttons.forEach((b) => b.addEventListener('click', () => select(b)));
  explorer.querySelector('.cx-switch').addEventListener('keydown', (e) => {
    if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
    const i = buttons.indexOf(document.activeElement);
    if (i < 0) return;
    const next = buttons[(i + (e.key === 'ArrowRight' ? 1 : buttons.length - 1)) % buttons.length];
    next.focus(); select(next); e.preventDefault();
  });
  select(buttons[0]);
})();
