/* Black Rock City data browser.
 *
 * Draws the city from the same layout the rest of the pipeline uses, in the same frame:
 * local ENU metres, origin on the Golden Spike, +X east, +Y north. The projection here is
 * a deliberate line-for-line port of Layout.polar() in tools/brc_geo.py — if the two ever
 * disagree, the map silently lies, so keep them identical rather than equivalent.
 */

const FT = 0.3048;
const YEAR = 2026;

let D = null;             // the exported city
let L = null;             // layout
const layers = { streets: true, camps: true, art: true, marks: true, network: false };
const kinds = { camp: true, art: true, event: false };

// ---------------------------------------------------------------- projection

function polar(hour, minute, distFt) {
  const deg = L.bearing + (hour + minute / 60) * 30;
  const rad = (deg * Math.PI) / 180;
  const r = distFt * FT;
  return { x: r * Math.sin(rad), y: r * Math.cos(rad) };
}

function clockToHM(tok) {
  const m = /(\d{1,2}):(\d{2})/.exec(String(tok));
  return m ? [Number(m[1]), Number(m[2])] : null;
}

function ringFt(ref) {
  const k = String(ref).toLowerCase();
  for (const c of L.cStreets) {
    if (String(c.ref).toLowerCase() === k || String(c.name || '').toLowerCase() === k) {
      return c.distance;
    }
  }
  return null;
}

// ---------------------------------------------------------------- viewport

const cv = document.getElementById('map');
const ctx = cv.getContext('2d');
const view = { cx: 0, cy: 0, scale: 0.09 };   // scale = screen px per world metre

function resize() {
  const r = cv.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  cv.width = Math.round(r.width * dpr);
  cv.height = Math.round(r.height * dpr);
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  view.w = r.width;
  view.h = r.height;
  draw();
}

function toScreen(p) {
  return {
    x: view.w / 2 + (p.x - view.cx) * view.scale,
    y: view.h / 2 - (p.y - view.cy) * view.scale,
  };
}
function toWorld(sx, sy) {
  return {
    x: (sx - view.w / 2) / view.scale + view.cx,
    y: -(sy - view.h / 2) / view.scale + view.cy,
  };
}

// ---------------------------------------------------------------- drawing

function strokePolar(pts, color, width) {
  if (pts.length < 2) return;
  ctx.beginPath();
  const a = toScreen(pts[0]);
  ctx.moveTo(a.x, a.y);
  for (let i = 1; i < pts.length; i++) {
    const s = toScreen(pts[i]);
    ctx.lineTo(s.x, s.y);
  }
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.stroke();
}

function arcPts(distFt, t1, t2) {
  const [h1, m1] = clockToHM(t1), [h2, m2] = clockToHM(t2);
  const a = h1 + m1 / 60, b = h2 + m2 / 60;
  const out = [];
  const step = 1 / 60;
  for (let t = a; t < b; t += step) out.push(polar(t, 0, distFt));
  out.push(polar(b, 0, distFt));
  return out;
}

function drawStreets() {
  const dim = '#2e2721';

  // Trash fence: a pentagon with one corner at 12:00.
  const fence = [];
  for (let i = 0; i <= 5; i++) fence.push(polar((i * 12) / 5, 0, L.fence_distance));
  strokePolar(fence, '#4a3f31', 1.5);

  for (const c of L.cStreets) {
    for (const [t1, t2] of c.segments) {
      strokePolar(arcPts(c.distance, t1, t2), c.ref === 'esplanade' ? '#463a2c' : dim,
                  c.ref === 'esplanade' ? 1.4 : 1);
    }
  }

  for (const grp of L.tStreets) {
    for (const ref of grp.refs) {
      const hm = clockToHM(ref);
      if (!hm) continue;
      for (const [r1, r2] of grp.segments) {
        const f1 = ringFt(r1), f2 = ringFt(r2);
        if (f1 == null || f2 == null) continue;
        strokePolar([polar(hm[0], hm[1], f1), polar(hm[0], hm[1], f2)], dim, 1);
      }
    }
  }

  ctx.strokeStyle = '#54462f';
  for (const pz of L.plazas) {
    const hm = clockToHM(pz.time);
    const ft = typeof pz.distance === 'number' ? pz.distance : ringFt(pz.distance);
    if (!hm || ft == null) continue;
    const c = toScreen(polar(hm[0], hm[1], ft));
    const rad = ((pz.diameter || 200) / 2) * FT * view.scale;
    ctx.beginPath();
    ctx.arc(c.x, c.y, rad, 0, Math.PI * 2);
    ctx.stroke();
  }

  if (L.center_camp) {
    const c = toScreen(polar(6, 0, L.center_camp.distance));
    ctx.beginPath();
    ctx.arc(c.x, c.y, L.center_camp.cafe_plaza_radius * FT * view.scale, 0, Math.PI * 2);
    ctx.stroke();
  }
}

function drawDots(list, color, r) {
  ctx.fillStyle = color;
  for (const o of list) {
    const s = toScreen(o);
    if (s.x < -8 || s.y < -8 || s.x > view.w + 8 || s.y > view.h + 8) continue;
    ctx.beginPath();
    ctx.arc(s.x, s.y, r, 0, Math.PI * 2);
    ctx.fill();
  }
}

function drawLandmarks() {
  ctx.fillStyle = '#8d7f6b';
  ctx.font = '10px ui-monospace, Menlo, monospace';
  ctx.textAlign = 'center';
  for (const lm of L.landmarks) {
    const hm = clockToHM(lm.time);
    if (!hm) continue;
    const s = toScreen(polar(hm[0], hm[1], lm.distance));
    if (s.x < 0 || s.y < 0 || s.x > view.w || s.y > view.h) continue;
    ctx.fillRect(s.x - 1.5, s.y - 1.5, 3, 3);
    if (view.scale > 0.06) ctx.fillText(lm.name, s.x, s.y - 6);
  }
  // The Man, at the origin, which is the whole point of the frame.
  const o = toScreen({ x: 0, y: 0 });
  ctx.strokeStyle = '#e0a03c';
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.arc(o.x, o.y, 5, 0, Math.PI * 2);
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(o.x, o.y - 9); ctx.lineTo(o.x, o.y + 9);
  ctx.moveTo(o.x - 9, o.y); ctx.lineTo(o.x + 9, o.y);
  ctx.stroke();
}

function realSites() {
  if (!D.network) return [];
  return D.network.sites.filter((s) => !s.site_id.startsWith('EXAMPLE-'));
}

function drawNetwork() {
  const sites = realSites();
  if (!sites.length) return;
  const by = Object.fromEntries(sites.map((s) => [s.site_id, s]));
  for (const lk of D.network.links) {
    const a = by[lk.a], b = by[lk.b];
    if (!a || !b) continue;
    strokePolar([a, b], lk.healthy ? '#6fbf7399' : '#d4635c', 1);
  }
  for (const s of sites) {
    const p = toScreen(s);
    const big = s.tier === 'core' || s.tier === 'primary_tower';
    ctx.fillStyle = s.criticality === 'life_safety' ? '#d4635c' : '#6fbf73';
    ctx.beginPath();
    ctx.arc(p.x, p.y, big ? 5 : 3, 0, Math.PI * 2);
    ctx.fill();
  }
}

function activeAt(ms) {
  if (ms == null) return null;
  const on = [];
  for (const e of D.events) {
    if (e.x == null) continue;
    for (const o of e.occ) {
      const s = Date.parse(o.s);
      const t = o.e ? Date.parse(o.e) : s + 3600e3;
      if (ms >= s && ms <= t) { on.push(e); break; }
    }
  }
  return on;
}

let liveEvents = [];

function draw() {
  if (!D) return;
  ctx.fillStyle = '#100e0c';
  ctx.fillRect(0, 0, view.w, view.h);

  if (layers.streets) drawStreets();
  if (layers.camps) drawDots(D.camps, '#6d6252', 1.6);
  if (layers.art) drawDots(D.art, '#4fb3c4', 2.2);

  // Whatever is happening right now, drawn over everything so it reads as the answer to
  // "where should I go" rather than as another data layer.
  if (liveEvents.length) {
    ctx.fillStyle = '#e0a03c';
    for (const e of liveEvents) {
      const s = toScreen(e);
      ctx.beginPath();
      ctx.arc(s.x, s.y, 3, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  if (layers.marks) drawLandmarks();
  if (layers.network) drawNetwork();

  if (selected) {
    const s = toScreen(selected);
    ctx.strokeStyle = '#e0a03c';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(s.x, s.y, 9, 0, Math.PI * 2);
    ctx.stroke();
  }

  // Scale bar, because a map of a place this flat and this large is meaningless without one.
  const target = 120;
  const nice = [100, 200, 500, 1000, 2000];
  const m = nice.reduce((a, b) =>
    Math.abs(b * view.scale - target) < Math.abs(a * view.scale - target) ? b : a);
  const px = m * view.scale;
  const y = view.h - 22, x0 = view.w - px - 20;
  ctx.strokeStyle = '#6b6155';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(x0, y - 4); ctx.lineTo(x0, y); ctx.lineTo(x0 + px, y); ctx.lineTo(x0 + px, y - 4);
  ctx.stroke();
  ctx.fillStyle = '#9b8f7e';
  ctx.font = '10px ui-monospace, Menlo, monospace';
  ctx.textAlign = 'center';
  ctx.fillText(m >= 1000 ? `${m / 1000} km` : `${m} m`, x0 + px / 2, y - 7);
}

// ---------------------------------------------------------------- interaction

let selected = null;
let drag = null;

cv.addEventListener('mousedown', (e) => { drag = { x: e.clientX, y: e.clientY, moved: false }; });
window.addEventListener('mouseup', () => { drag = null; });
window.addEventListener('mousemove', (e) => {
  if (drag) {
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (Math.abs(dx) + Math.abs(dy) > 3) drag.moved = true;
    view.cx -= dx / view.scale;
    view.cy += dy / view.scale;
    drag.x = e.clientX; drag.y = e.clientY;
    draw();
    return;
  }
  const r = cv.getBoundingClientRect();
  if (e.clientX < r.left || e.clientX > r.right) return;
  const w = toWorld(e.clientX - r.left, e.clientY - r.top);
  const rd = Math.hypot(w.x, w.y);
  let bearing = (Math.atan2(w.x, w.y) * 180) / Math.PI - L.bearing;
  bearing = ((bearing % 360) + 360) % 360;
  const hh = bearing / 30;
  const h = Math.floor(hh) || 12;
  const mm = Math.round((hh - Math.floor(hh)) * 60);
  document.getElementById('readout').textContent =
    `${String(h).padStart(2, '0')}:${String(mm).padStart(2, '0')} · ${Math.round(rd)} m from the Man`;
});

cv.addEventListener('wheel', (e) => {
  e.preventDefault();
  const r = cv.getBoundingClientRect();
  const before = toWorld(e.clientX - r.left, e.clientY - r.top);
  view.scale *= Math.exp(-e.deltaY * 0.0015);
  view.scale = Math.min(4, Math.max(0.02, view.scale));
  const after = toWorld(e.clientX - r.left, e.clientY - r.top);
  view.cx += before.x - after.x;
  view.cy += before.y - after.y;
  draw();
}, { passive: false });

cv.addEventListener('click', (e) => {
  if (drag && drag.moved) return;
  const r = cv.getBoundingClientRect();
  const mx = e.clientX - r.left, my = e.clientY - r.top;
  let best = null, bestD = 12;
  const consider = (o, kind) => {
    const s = toScreen(o);
    const d = Math.hypot(s.x - mx, s.y - my);
    if (d < bestD) { bestD = d; best = { o, kind }; }
  };
  if (layers.art) for (const a of D.art) consider(a, 'art');
  if (layers.camps) for (const c of D.camps) consider(c, 'camp');
  select(best ? best.o : null, best ? best.kind : null);
});

// ---------------------------------------------------------------- detail panel

function eventsFor(uid) {
  return D.events.filter((e) => e.hosted_by_camp === uid || e.located_at_art === uid);
}

function fmtOcc(o) {
  const d = new Date(o.s);
  const day = d.toLocaleDateString(undefined, { weekday: 'short', day: 'numeric', month: 'short' });
  const t = d.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
  return `${day} ${t}`;
}

function select(o, kind) {
  selected = o;
  const el = document.getElementById('detail');
  if (!o) { el.className = 'detail'; draw(); return; }

  const evs = kind === 'event' ? [] : eventsFor(o.uid);
  const addr = o.location_string || (o.host ?? '');
  const rd = Math.round(Math.hypot(o.x, o.y));

  el.innerHTML = `
    <button class="close" aria-label="close">&times;</button>
    <h2>${esc(o.name || o.title)}</h2>
    <div class="addr">${esc(addr)}</div>
    ${o.description ? `<p>${esc(trim(o.description, 420))}</p>` : ''}
    <dl>
      ${o.artist ? `<dt>artist</dt><dd>${esc(o.artist)}</dd>` : ''}
      ${o.category ? `<dt>category</dt><dd>${esc(o.category)}</dd>` : ''}
      ${o.event_type ? `<dt>type</dt><dd>${esc(o.event_type)}</dd>` : ''}
      ${o.landmark ? `<dt>landmark</dt><dd>${esc(o.landmark)}</dd>` : ''}
      <dt>position</dt><dd>${o.x.toFixed(0)}, ${o.y.toFixed(0)} m · ${rd} m out</dd>
    </dl>
    ${o.occ ? `<div class="evlist">${o.occ.slice(0, 12).map((c) =>
        `<div class="ev"><span>${fmtOcc(c)}</span></div>`).join('')}</div>` : ''}
    ${evs.length ? `<div class="evlist"><span style="color:var(--ink-faint);font:10px var(--mono)">
        ${evs.length} event${evs.length > 1 ? 's' : ''} here</span>
      ${evs.slice(0, 10).map((e) => `<div class="ev"><b>${esc(e.title)}</b>
        <span>${e.occ.length} time${e.occ.length > 1 ? 's' : ''} · ${fmtOcc(e.occ[0])}</span></div>`).join('')}
      </div>` : ''}
  `;
  el.className = 'detail on';
  el.querySelector('.close').onclick = () => select(null);
  draw();
}

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const trim = (s, n) => (s.length > n ? s.slice(0, n).trimEnd() + '…' : s);

// ---------------------------------------------------------------- sidebar

function renderList() {
  const q = document.getElementById('q').value.trim().toLowerCase();
  const out = [];
  const match = (s) => !q || String(s ?? '').toLowerCase().includes(q);

  if (kinds.camp) for (const c of D.camps) {
    if (match(c.name) || match(c.location_string) || match(c.description)) {
      out.push({ o: c, kind: 'camp', label: c.name, sub: c.location_string || '' });
    }
  }
  if (kinds.art) for (const a of D.art) {
    if (match(a.name) || match(a.artist) || match(a.description)) {
      out.push({ o: a, kind: 'art', label: a.name, sub: a.artist || a.category || '' });
    }
  }
  if (kinds.event) for (const e of D.events) {
    if (match(e.title) || match(e.host) || match(e.description)) {
      out.push({ o: e, kind: 'event', label: e.title,
                 sub: `${e.event_type || ''}${e.host ? ' · ' + e.host : ''}` });
    }
  }

  const box = document.getElementById('results');
  const shown = out.slice(0, 250);
  box.innerHTML = shown.map((r, i) =>
    `<div class="row ${r.kind}" data-i="${i}"><span class="nm">${esc(r.label)}</span>
     <span class="sub">${esc(trim(r.sub, 52))}</span></div>`).join('')
    + (out.length > shown.length
        ? `<div class="more">showing ${shown.length} of ${out.length} — narrow the search</div>`
        : `<div class="more">${out.length} result${out.length === 1 ? '' : 's'}</div>`);

  box.querySelectorAll('.row').forEach((el) => {
    el.onclick = () => {
      const r = shown[Number(el.dataset.i)];
      if (r.o.x != null) { view.cx = r.o.x; view.cy = r.o.y; view.scale = Math.max(view.scale, 0.35); }
      select(r.o, r.kind);
      box.querySelectorAll('.row').forEach((n) => n.removeAttribute('aria-selected'));
      el.setAttribute('aria-selected', 'true');
    };
  });
}

// ---------------------------------------------------------------- time

let tMin = 0, tMax = 0, playing = null;

function setTime(frac) {
  const ms = tMin + (tMax - tMin) * frac;
  const d = new Date(ms);
  document.getElementById('clock').textContent =
    d.toLocaleString(undefined, { weekday: 'short', day: 'numeric', month: 'short',
                                  hour: '2-digit', minute: '2-digit' });
  liveEvents = activeAt(ms);
  document.getElementById('live').textContent = `${liveEvents.length} happening now`;
  draw();
}

// ---------------------------------------------------------------- boot

function wireToggles(id, state, after) {
  document.getElementById(id).querySelectorAll('button').forEach((b) => {
    const key = b.dataset.layer || b.dataset.kind;
    b.onclick = () => {
      state[key] = !state[key];
      b.setAttribute('aria-pressed', String(state[key]));
      after();
    };
  });
}

fetch(`data/city-${YEAR}.json`)
  .then((r) => {
    if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
    return r.json();
  })
  .then((json) => {
    D = json;
    L = D.layout;
    const s = D.stats;
    document.getElementById('stats').innerHTML =
      `<span><b>${s.camps}</b> camps</span><span><b>${s.art}</b> art</span>` +
      `<span><b>${s.events}</b> events / <b>${s.occurrences}</b> occurrences</span>` +
      `<span style="color:var(--ink-faint)">exported ${D.generated.slice(0, 10)}</span>`;

    const netBtn = document.querySelector('[data-layer="network"]');
    if (!realSites().length) {
      netBtn.disabled = true;
      netBtn.title = 'no real site data yet — data/network/*.csv still holds placeholders';
    }

    let lo = Infinity, hi = -Infinity;
    for (const e of D.events) for (const o of e.occ) {
      const t = Date.parse(o.s);
      if (t < lo) lo = t;
      if (t > hi) hi = t;
    }
    tMin = lo; tMax = hi;

    wireToggles('layers', layers, draw);
    wireToggles('kinds', kinds, renderList);
    document.getElementById('q').addEventListener('input', renderList);
    document.getElementById('time').addEventListener('input', (e) => setTime(e.target.value / 100));

    const play = document.getElementById('play');
    play.onclick = () => {
      if (playing) { clearInterval(playing); playing = null; play.setAttribute('aria-pressed', 'false'); return; }
      play.setAttribute('aria-pressed', 'true');
      const slider = document.getElementById('time');
      playing = setInterval(() => {
        slider.value = (Number(slider.value) + 0.25) % 100;
        setTime(slider.value / 100);
      }, 60);
    };

    window.addEventListener('resize', resize);
    window.addEventListener('keydown', (e) => { if (e.key === 'Escape') select(null); });

    resize();
    renderList();
    setTime(0);
  })
  .catch((err) => {
    document.getElementById('results').innerHTML =
      `<div class="loading">could not load data/city-${YEAR}.json<br><br>${esc(err.message)}
       <br><br>run:<br>python3 tools/export_web.py<br>then serve over http, not file://</div>`;
  });
