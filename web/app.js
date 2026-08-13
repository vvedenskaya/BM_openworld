/* Black Rock City in WebGL.
 *
 * Same frame as the rest of the pipeline: local ENU metres, origin on the Golden
 * Spike, +X east, +Y north. In Three.js that becomes X east, Y up, Z = −north.
 * The polar() here is a line-for-line port of Layout.polar() in tools/brc_geo.py.
 *
 * Camps are instanced boxes from real frontage×depth. Art is instanced from
 * heights parsed out of the descriptions. Streets are instanced ribbons from
 * the GIS layout. Nothing here needs a network once the page and city JSON are
 * on disk.
 */

import * as THREE from 'three';
import { OrbitControls } from './vendor/OrbitControls.js';

const FT = 0.3048;
const YEAR = 2026;
const CAMP_PAL = [
  [0.74, 0.68, 0.54],
  [0.84, 0.80, 0.70],
  [0.48, 0.44, 0.38],
  [0.58, 0.50, 0.40],
  [0.40, 0.54, 0.58],
  [0.64, 0.40, 0.34],
  [0.30, 0.30, 0.28],
  [0.78, 0.62, 0.42],
];

let D = null;
let L = null;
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

function to3(p, y = 0) {
  return new THREE.Vector3(p.x, y, -p.y);
}

function hash(s) {
  let h = 2166136261;
  for (let i = 0; i < String(s).length; i++) {
    h ^= String(s).charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

// ---------------------------------------------------------------- scene

const cv = document.getElementById('map');
const renderer = new THREE.WebGLRenderer({ canvas: cv, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xc4b496);
scene.fog = new THREE.FogExp2(0xc4b496, 0.00022);

const camera = new THREE.PerspectiveCamera(60, 1, 0.8, 12000);
const controls = new OrbitControls(camera, cv);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.maxPolarAngle = Math.PI * 0.49;
controls.minDistance = 8;
controls.maxDistance = 6000;
controls.target.set(0, 6, 0);

const hemi = new THREE.HemisphereLight(0xe8dcc4, 0x6a5a44, 0.85);
scene.add(hemi);
const sun = new THREE.DirectionalLight(0xfff1d0, 1.4);
sun.position.set(800, 1200, 400);
scene.add(sun);

const groups = {
  streets: new THREE.Group(),
  camps: new THREE.Group(),
  art: new THREE.Group(),
  marks: new THREE.Group(),
  network: new THREE.Group(),
  live: new THREE.Group(),
};
for (const g of Object.values(groups)) scene.add(g);

let campsMesh = null;
let artMesh = null;
let liveMesh = null;
let selected = null;
let selectedKind = null;
let marker = null;
const dummy = new THREE.Object3D();
const keys = {};
const clock = new THREE.Clock();
let pointerDown = null;

function resize() {
  const r = cv.getBoundingClientRect();
  const w = Math.max(1, r.width);
  const h = Math.max(1, r.height);
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}

function applyLayers() {
  groups.streets.visible = layers.streets;
  groups.camps.visible = layers.camps;
  groups.art.visible = layers.art;
  groups.marks.visible = layers.marks;
  groups.network.visible = layers.network;
}

// ---------------------------------------------------------------- city geometry

function arcPts(distFt, t1, t2) {
  const [h1, m1] = clockToHM(t1), [h2, m2] = clockToHM(t2);
  const a = h1 + m1 / 60, b = h2 + m2 / 60;
  const out = [];
  const step = 1 / 30;
  for (let t = a; t < b; t += step) out.push(polar(t, 0, distFt));
  out.push(polar(b, 0, distFt));
  return out;
}

function stampSeg(mesh, i, a, b, width, y, thick) {
  const dx = b.x - a.x, dy = b.y - a.y;
  const len = Math.hypot(dx, dy);
  if (len < 0.4) return false;
  dummy.position.set((a.x + b.x) / 2, y, -(a.y + b.y) / 2);
  dummy.scale.set(width, thick, len);
  dummy.lookAt(b.x, y, -b.y);
  dummy.updateMatrix();
  mesh.setMatrixAt(i, dummy.matrix);
  return true;
}

function buildStreets() {
  const segs = [];
  for (const c of L.cStreets) {
    const w = (c.width || 30) * FT;
    for (const [t1, t2] of c.segments) {
      const pts = arcPts(c.distance, t1, t2);
      for (let i = 0; i < pts.length - 1; i++) segs.push({ a: pts[i], b: pts[i + 1], w });
    }
  }
  for (const grp of L.tStreets) {
    const w = (grp.width || 30) * FT;
    for (const ref of grp.refs) {
      const hm = clockToHM(ref);
      if (!hm) continue;
      for (const [r1, r2] of grp.segments) {
        const f1 = ringFt(r1), f2 = ringFt(r2);
        if (f1 == null || f2 == null) continue;
        segs.push({ a: polar(hm[0], hm[1], f1), b: polar(hm[0], hm[1], f2), w });
      }
    }
  }
  const fence = [];
  for (let i = 0; i <= 5; i++) fence.push(polar((i * 12) / 5, 0, L.fence_distance));
  for (let i = 0; i < 5; i++) segs.push({ a: fence[i], b: fence[i + 1], w: 4 });

  const mesh = new THREE.InstancedMesh(
    new THREE.BoxGeometry(1, 1, 1),
    new THREE.MeshLambertMaterial({ color: 0x6a6356 }),
    segs.length,
  );
  let n = 0;
  for (const s of segs) {
    if (stampSeg(mesh, n, s.a, s.b, s.w, 0.08, 0.16)) n += 1;
  }
  mesh.count = n;
  mesh.instanceMatrix.needsUpdate = true;
  groups.streets.add(mesh);

  const plazaMat = new THREE.MeshLambertMaterial({ color: 0x8a7d68 });
  for (const pz of L.plazas) {
    const hm = clockToHM(pz.time);
    const ft = typeof pz.distance === 'number' ? pz.distance : ringFt(pz.distance);
    if (!hm || ft == null) continue;
    const rad = ((pz.diameter || 200) / 2) * FT;
    const g = new THREE.Mesh(new THREE.CircleGeometry(rad, 32), plazaMat);
    g.rotation.x = -Math.PI / 2;
    g.position.copy(to3(polar(hm[0], hm[1], ft), 0.04));
    groups.streets.add(g);
  }
  if (L.center_camp) {
    const g = new THREE.Mesh(
      new THREE.CircleGeometry(L.center_camp.cafe_plaza_radius * FT, 48),
      new THREE.MeshLambertMaterial({ color: 0x9a8a70 }),
    );
    g.rotation.x = -Math.PI / 2;
    g.position.copy(to3(polar(6, 0, L.center_camp.distance), 0.05));
    groups.streets.add(g);
  }
}

function buildPlaya() {
  const r = L.fence_distance * FT * 1.35;
  const ground = new THREE.Mesh(
    new THREE.CircleGeometry(r, 72),
    new THREE.MeshLambertMaterial({ color: 0xd9cbb0 }),
  );
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = -0.02;
  scene.add(ground);
}

function buildMan() {
  const mat = new THREE.MeshLambertMaterial({ color: 0xe0a03c, emissive: 0x4a2a08, emissiveIntensity: 0.35 });
  const body = new THREE.Mesh(new THREE.BoxGeometry(1.6, 9, 1.2), mat);
  body.position.y = 5.2;
  const arms = new THREE.Mesh(new THREE.BoxGeometry(7.5, 1.1, 1.0), mat);
  arms.position.y = 8.2;
  const head = new THREE.Mesh(new THREE.SphereGeometry(1.15, 12, 10), mat);
  head.position.y = 10.6;
  const g = new THREE.Group();
  g.add(body, arms, head);
  groups.marks.add(g);
}

function buildCamps() {
  campsMesh = new THREE.InstancedMesh(
    new THREE.BoxGeometry(1, 1, 1),
    new THREE.MeshLambertMaterial({ vertexColors: false }),
    D.camps.length,
  );
  campsMesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(D.camps.length * 3), 3);
  for (let i = 0; i < D.camps.length; i++) {
    const c = D.camps[i];
    const w = c.w || 18;
    const d = c.d || 14;
    const h = 3.2 + (hash(c.uid) % 40) / 10;
    dummy.position.set(c.x, h / 2, -c.y);
    dummy.scale.set(c.radial ? d : w, h, c.radial ? w : d);
    dummy.rotation.set(0, 0, 0);
    dummy.lookAt(0, h / 2, 0);
    dummy.updateMatrix();
    campsMesh.setMatrixAt(i, dummy.matrix);
    const pal = CAMP_PAL[hash(c.uid) % CAMP_PAL.length];
    campsMesh.setColorAt(i, new THREE.Color(pal[0], pal[1], pal[2]));
  }
  campsMesh.instanceMatrix.needsUpdate = true;
  campsMesh.instanceColor.needsUpdate = true;
  groups.camps.add(campsMesh);
}

function buildArt() {
  artMesh = new THREE.InstancedMesh(
    new THREE.CylinderGeometry(0.6, 1.4, 1, 6),
    new THREE.MeshLambertMaterial({ color: 0x4fb3c4, emissive: 0x123038, emissiveIntensity: 0.4 }),
    D.art.length,
  );
  for (let i = 0; i < D.art.length; i++) {
    const a = D.art[i];
    const h = a.h || 8;
    dummy.position.set(a.x, h / 2, -a.y);
    dummy.scale.set(Math.max(2.2, h * 0.18), h, Math.max(2.2, h * 0.18));
    dummy.rotation.set(0, 0, 0);
    dummy.updateMatrix();
    artMesh.setMatrixAt(i, dummy.matrix);
  }
  artMesh.instanceMatrix.needsUpdate = true;
  groups.art.add(artMesh);
}

function buildLive() {
  const placed = D.events.filter((e) => e.x != null);
  liveMesh = new THREE.InstancedMesh(
    new THREE.SphereGeometry(1, 8, 6),
    new THREE.MeshLambertMaterial({ color: 0xe0a03c, emissive: 0xe0a03c, emissiveIntensity: 0.8 }),
    placed.length,
  );
  liveMesh.userData.events = placed;
  dummy.scale.set(0, 0, 0);
  dummy.position.set(0, -10, 0);
  dummy.updateMatrix();
  for (let i = 0; i < placed.length; i++) liveMesh.setMatrixAt(i, dummy.matrix);
  liveMesh.instanceMatrix.needsUpdate = true;
  groups.live.add(liveMesh);
}

function buildLandmarks() {
  const mat = new THREE.MeshLambertMaterial({ color: 0x8d7f6b });
  for (const lm of L.landmarks) {
    const hm = clockToHM(lm.time);
    if (!hm) continue;
    const p = polar(hm[0], hm[1], lm.distance);
    const m = new THREE.Mesh(new THREE.BoxGeometry(2.2, 4.5, 2.2), mat);
    m.position.copy(to3(p, 2.25));
    groups.marks.add(m);
  }
}

function realSites() {
  if (!D.network) return [];
  return D.network.sites.filter((s) => !s.site_id.startsWith('EXAMPLE-'));
}

function buildNetwork() {
  const sites = realSites();
  if (!sites.length) return;
  const by = Object.fromEntries(sites.map((s) => [s.site_id, s]));
  const linePos = [];
  for (const lk of D.network.links) {
    const a = by[lk.a], b = by[lk.b];
    if (!a || !b) continue;
    linePos.push(a.x, a.mast_height_m || 12, -a.y, b.x, b.mast_height_m || 12, -b.y);
  }
  if (linePos.length) {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(linePos, 3));
    groups.network.add(new THREE.LineSegments(geo, new THREE.LineBasicMaterial({ color: 0x6fbf73 })));
  }
  const mat = new THREE.MeshLambertMaterial({ color: 0x6fbf73 });
  for (const s of sites) {
    const h = s.mast_height_m || 12;
    const m = new THREE.Mesh(new THREE.CylinderGeometry(0.6, 1.4, h, 6), mat);
    m.position.set(s.x, h / 2, -s.y);
    groups.network.add(m);
  }
}

function buildSelectionMarker() {
  marker = new THREE.Mesh(
    new THREE.RingGeometry(8, 10, 24),
    new THREE.MeshBasicMaterial({ color: 0xe0a03c, side: THREE.DoubleSide }),
  );
  marker.rotation.x = -Math.PI / 2;
  marker.visible = false;
  scene.add(marker);
}

function buildCity() {
  buildPlaya();
  buildStreets();
  buildCamps();
  buildArt();
  buildLive();
  buildMan();
  buildLandmarks();
  buildNetwork();
  buildSelectionMarker();
}

function spawnCamera() {
  const p = polar(7, 30, 2900);
  camera.position.set(p.x, 22, -p.y);
  controls.target.set(0, 8, 0);
  controls.update();
}

function overhead() {
  camera.position.set(40, 2400, 40);
  controls.target.set(0, 0, 0);
  controls.update();
}

function flyTo(o) {
  if (o == null || o.x == null) return;
  const p = to3(o, 0);
  camera.position.set(p.x + 38, 22, p.z + 38);
  controls.target.set(p.x, 6, p.z);
  controls.update();
}

// ---------------------------------------------------------------- time / lighting

function setSun(date) {
  const hour = date.getHours() + date.getMinutes() / 60;
  const elev = Math.sin(((hour - 6) / 13) * Math.PI);
  const day = Math.max(0, elev);
  const az = ((hour / 24) * Math.PI * 2) - Math.PI / 2;
  sun.position.set(Math.cos(az) * 1800, Math.max(40, day * 1600), Math.sin(az) * 1800);
  sun.intensity = 0.15 + 1.35 * day;
  hemi.intensity = 0.25 + 0.7 * day;
  const fogCol = new THREE.Color().lerpColors(
    new THREE.Color(0x1a1614),
    new THREE.Color(0xc4b496),
    Math.min(1, day + 0.15),
  );
  scene.background.copy(fogCol);
  scene.fog.color.copy(fogCol);
  scene.fog.density = 0.00016 + (1 - day) * 0.00018;
  if (artMesh) artMesh.material.emissiveIntensity = 0.25 + (1 - day) * 1.4;
  if (liveMesh) liveMesh.material.emissiveIntensity = 0.4 + (1 - day) * 1.6;
}

function updateLive(list) {
  if (!liveMesh) return;
  const on = new Set(list);
  const placed = liveMesh.userData.events;
  for (let i = 0; i < placed.length; i++) {
    const e = placed[i];
    if (on.has(e)) {
      dummy.position.set(e.x, 14, -e.y);
      dummy.scale.set(3.2, 3.2, 3.2);
    } else {
      dummy.position.set(0, -20, 0);
      dummy.scale.set(0, 0, 0);
    }
    dummy.rotation.set(0, 0, 0);
    dummy.updateMatrix();
    liveMesh.setMatrixAt(i, dummy.matrix);
  }
  liveMesh.instanceMatrix.needsUpdate = true;
}

// ---------------------------------------------------------------- picking / UI

function eventsFor(uid) {
  return D.events.filter((e) => e.hosted_by_camp === uid || e.located_at_art === uid);
}

function fmtOcc(o) {
  const d = new Date(o.s);
  const day = d.toLocaleDateString(undefined, { weekday: 'short', day: 'numeric', month: 'short' });
  const t = d.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
  return `${day} ${t}`;
}

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const trim = (s, n) => (s.length > n ? s.slice(0, n).trimEnd() + '…' : s);

function select(o, kind) {
  selected = o;
  selectedKind = kind;
  const el = document.getElementById('detail');
  if (!o) {
    el.className = 'detail';
    if (marker) marker.visible = false;
    return;
  }
  if (marker && o.x != null) {
    marker.position.set(o.x, 0.2, -o.y);
    marker.visible = true;
  }
  const evs = kind === 'event' ? [] : eventsFor(o.uid);
  const addr = o.location_string || (o.host ?? '');
  const rd = o.x != null ? Math.round(Math.hypot(o.x, o.y)) : '';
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
      ${o.w ? `<dt>footprint</dt><dd>${o.w} × ${o.d} m</dd>` : ''}
      ${o.h ? `<dt>height</dt><dd>${o.h} m</dd>` : ''}
      ${o.x != null ? `<dt>position</dt><dd>${o.x.toFixed(0)}, ${o.y.toFixed(0)} m · ${rd} m out</dd>` : ''}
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
}

function pick(clientX, clientY) {
  const r = cv.getBoundingClientRect();
  const ndc = new THREE.Vector2(
    ((clientX - r.left) / r.width) * 2 - 1,
    -((clientY - r.top) / r.height) * 2 + 1,
  );
  const ray = new THREE.Raycaster();
  ray.setFromCamera(ndc, camera);
  const hits = ray.intersectObjects([campsMesh, artMesh].filter(Boolean), false);
  if (!hits.length) { select(null); return; }
  const h = hits[0];
  if (h.object === campsMesh) select(D.camps[h.instanceId], 'camp');
  else if (h.object === artMesh) select(D.art[h.instanceId], 'art');
}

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
      flyTo(r.o);
      select(r.o, r.kind);
      box.querySelectorAll('.row').forEach((n) => n.removeAttribute('aria-selected'));
      el.setAttribute('aria-selected', 'true');
    };
  });
}

function updateReadout() {
  const look = new THREE.Vector3();
  camera.getWorldDirection(look);
  const hitY = camera.position.y / Math.max(0.001, -look.y);
  const gx = camera.position.x + look.x * hitY;
  const gz = camera.position.z + look.z * hitY;
  const enuX = gx, enuY = -gz;
  const rd = Math.hypot(enuX, enuY);
  let bearing = (Math.atan2(enuX, enuY) * 180) / Math.PI - L.bearing;
  bearing = ((bearing % 360) + 360) % 360;
  const hh = bearing / 30;
  const h = Math.floor(hh) || 12;
  const mm = Math.round((hh - Math.floor(hh)) * 60);
  document.getElementById('readout').textContent =
    `${String(h).padStart(2, '0')}:${String(mm).padStart(2, '0')} · ${Math.round(rd)} m from the Man · ${Math.round(camera.position.y)} m up`;
}

function walk(dt) {
  const speed = (keys.ShiftLeft || keys.ShiftRight ? 90 : 28) * dt;
  const forward = new THREE.Vector3();
  camera.getWorldDirection(forward);
  forward.y = 0;
  if (forward.lengthSq() < 1e-6) forward.set(0, 0, -1);
  else forward.normalize();
  const right = new THREE.Vector3().crossVectors(forward, new THREE.Vector3(0, 1, 0)).normalize();
  const move = new THREE.Vector3();
  if (keys.KeyW) move.add(forward);
  if (keys.KeyS) move.sub(forward);
  if (keys.KeyD) move.add(right);
  if (keys.KeyA) move.sub(right);
  if (keys.KeyE || keys.Space) move.y += 1;
  if (keys.KeyQ) move.y -= 1;
  if (move.lengthSq() === 0) return;
  move.normalize().multiplyScalar(speed);
  camera.position.add(move);
  controls.target.add(move);
}

function activeAt(ms) {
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

let tMin = 0, tMax = 0, playing = null;

function setTime(frac) {
  const ms = tMin + (tMax - tMin) * frac;
  const d = new Date(ms);
  document.getElementById('clock').textContent =
    d.toLocaleString(undefined, { weekday: 'short', day: 'numeric', month: 'short',
                                  hour: '2-digit', minute: '2-digit' });
  const live = activeAt(ms);
  document.getElementById('live').textContent = `${live.length} happening now`;
  updateLive(live);
  setSun(d);
}

function wireToggles(id, state, after) {
  document.getElementById(id).querySelectorAll('button').forEach((b) => {
    const key = b.dataset.layer || b.dataset.kind;
    if (!key) return;
    b.onclick = () => {
      state[key] = !state[key];
      b.setAttribute('aria-pressed', String(state[key]));
      after();
    };
  });
}

function tick() {
  const dt = Math.min(0.05, clock.getDelta());
  walk(dt);
  controls.update();
  updateReadout();
  renderer.render(scene, camera);
  requestAnimationFrame(tick);
}

// ---------------------------------------------------------------- boot

cv.addEventListener('pointerdown', (e) => { pointerDown = { x: e.clientX, y: e.clientY }; });
cv.addEventListener('pointerup', (e) => {
  if (!pointerDown) return;
  const dx = e.clientX - pointerDown.x, dy = e.clientY - pointerDown.y;
  pointerDown = null;
  if (dx * dx + dy * dy < 25) pick(e.clientX, e.clientY);
});

window.addEventListener('keydown', (e) => {
  keys[e.code] = true;
  if (e.key === 'Escape') select(null);
  if (e.key === 'r' || e.key === 'R') overhead();
  const tag = e.target && e.target.tagName;
  if (tag === 'INPUT' || tag === 'TEXTAREA') return;
  if (['KeyW', 'KeyA', 'KeyS', 'KeyD', 'Space'].includes(e.code)) e.preventDefault();
});
window.addEventListener('keyup', (e) => { keys[e.code] = false; });
window.addEventListener('resize', resize);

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
      `<span style="color:var(--ink-faint)">3D · exported ${D.generated.slice(0, 10)}</span>`;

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

    buildCity();
    resize();
    spawnCamera();
    applyLayers();
    renderList();
    setTime(0);

    wireToggles('layers', layers, applyLayers);
    wireToggles('kinds', kinds, renderList);
    document.getElementById('q').addEventListener('input', renderList);
    document.getElementById('time').addEventListener('input', (e) => setTime(e.target.value / 100));
    document.getElementById('overhead').onclick = overhead;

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

    tick();
  })
  .catch((err) => {
    document.getElementById('results').innerHTML =
      `<div class="loading">could not load data/city-${YEAR}.json<br><br>${esc(err.message)}
       <br><br>run:<br>python3 tools/export_web.py<br>then serve over http, not file://</div>`;
  });
