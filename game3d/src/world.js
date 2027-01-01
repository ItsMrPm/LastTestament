// Procedural low-poly continent built with Three.js (no external assets).
import * as THREE from "three";
import { ZONES, OMID_CASTLE } from "./data.js";

export function hashSeed(text) {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) { h ^= text.charCodeAt(i); h = Math.imul(h, 16777619); }
  return () => {
    h = Math.imul(h ^ (h >>> 15), 2246822519);
    h ^= h >>> 13;
    return ((h >>> 0) % 100000) / 100000;
  };
}

function rawHeight(x, z) {
  const d = Math.hypot(x, z + 10);
  const island = THREE.MathUtils.smoothstep(215 - d, 0, 70); // 1 inside, 0 at sea edge
  let h = -3 + island * 4.2;
  h += island * (Math.sin(x * 0.045) * Math.cos(z * 0.05) * 1.6 + Math.sin(x * 0.011 + z * 0.017) * 2.4);
  // northern mountains
  const north = THREE.MathUtils.clamp((-z - 110) / 60, 0, 1);
  h += north * north * 7 * (0.6 + 0.4 * Math.sin(x * 0.08));
  // japan rise
  const jd = Math.hypot(x - ZONES.japan.x, z - ZONES.japan.z);
  h += Math.exp(-(jd * jd) / (2 * 26 * 26)) * 3.5;
  return h;
}

const FLATTEN = [];
for (const [id, z] of Object.entries(ZONES)) FLATTEN.push({ x: z.x, z: z.z, r: z.r * 0.52, y: rawHeight(z.x, z.z) });
FLATTEN.push({ x: OMID_CASTLE.x, z: OMID_CASTLE.z, r: 26, y: rawHeight(OMID_CASTLE.x, OMID_CASTLE.z) });

export function terrainHeight(x, z) {
  let h = rawHeight(x, z);
  for (const f of FLATTEN) {
    const d = Math.hypot(x - f.x, z - f.z);
    if (d < f.r) {
      const t = THREE.MathUtils.smoothstep(f.r - d, 0, f.r * 0.45);
      h = THREE.MathUtils.lerp(h, f.y, t);
    }
  }
  return h;
}

const mat = (color, opts = {}) => new THREE.MeshStandardMaterial({ color, flatShading: true, roughness: 0.9, metalness: 0.05, ...opts });

export function makeLabel(text, accent = "#ffd98a") {
  const cv = document.createElement("canvas");
  cv.width = 512; cv.height = 112;
  const g = cv.getContext("2d");
  g.fillStyle = "rgba(10,8,20,0.72)";
  g.beginPath(); if (g.roundRect) g.roundRect(6, 18, 500, 72, 18); else g.rect(6, 18, 500, 72); g.fill();
  g.strokeStyle = accent; g.lineWidth = 4; g.stroke();
  g.font = "bold 40px Tahoma, sans-serif";
  g.textAlign = "center"; g.textBaseline = "middle";
  g.fillStyle = "#ffffff";
  g.fillText(text, 256, 56);
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace;
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false }));
  sprite.scale.set(7.5, 1.65, 1);
  return sprite;
}

function box(w, h, d, color, x = 0, y = 0, z = 0, opts = {}) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), opts.material || mat(color, opts));
  m.position.set(x, y, z);
  m.castShadow = true; m.receiveShadow = true;
  return m;
}
function cone(r, h, seg, color, x = 0, y = 0, z = 0, opts = {}) {
  const m = new THREE.Mesh(new THREE.ConeGeometry(r, h, seg), opts.material || mat(color, opts));
  m.position.set(x, y, z);
  m.castShadow = true; m.receiveShadow = true;
  return m;
}
function cyl(rt, rb, h, seg, color, x = 0, y = 0, z = 0, opts = {}) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), opts.material || mat(color, opts));
  m.position.set(x, y, z);
  m.castShadow = true;
  return m;
}

export function makeHumanoid({ color = 0x8c6a4a, skin = 0xe8c39a, crown = false, hood = false, halo = false, sword = false, shield = false, book = false, scale = 1, dress = false } = {}) {
  const g = new THREE.Group();
  const legL = new THREE.Group(); legL.position.set(-0.22, 0.95, 0);
  const legR = new THREE.Group(); legR.position.set(0.22, 0.95, 0);
  const l1 = box(0.3, 0.95, 0.34, 0x3a3230, 0, -0.48, 0); legL.add(l1);
  const l2 = box(0.3, 0.95, 0.34, 0x3a3230, 0, -0.48, 0); legR.add(l2);
  g.add(legL, legR);
  const bodyMat = mat(color);
  const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.46, 0.75, 4, 10), bodyMat);
  body.position.y = 1.55; body.castShadow = true;
  g.add(body);
  if (dress) { const skirt = cone(0.72, 1.0, 10, color, 0, 1.0, 0); g.add(skirt); }
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.34, 12, 10), mat(skin));
  head.position.y = 2.42; head.castShadow = true;
  g.add(head);
  const armL = new THREE.Group(); armL.position.set(-0.58, 1.95, 0);
  const armR = new THREE.Group(); armR.position.set(0.58, 1.95, 0);
  armL.add(box(0.24, 0.85, 0.26, color, 0, -0.4, 0));
  armR.add(box(0.24, 0.85, 0.26, color, 0, -0.4, 0));
  g.add(armL, armR);
  if (crown) g.add(cyl(0.36, 0.4, 0.3, 8, 0xd4af37, 0, 2.78, 0, { metalness: 0.6, roughness: 0.35 }));
  if (hood) { const hd = cone(0.46, 0.8, 10, color, 0, 2.62, 0); g.add(hd); }
  if (halo) {
    const haloMesh = new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.06, 8, 24),
      new THREE.MeshStandardMaterial({ color: 0xffe9a3, emissive: 0xffd24d, emissiveIntensity: 0.9 }));
    haloMesh.rotation.x = Math.PI / 2.4; haloMesh.position.y = 2.95;
    g.add(haloMesh);
  }
  if (sword) {
    const sw = new THREE.Group();
    sw.add(box(0.1, 1.25, 0.16, 0xd8dee8, 0, 0.62, 0, { metalness: 0.7, roughness: 0.3 }));
    sw.add(box(0.42, 0.1, 0.2, 0xd4af37, 0, 0, 0));
    sw.position.set(0, -0.8, 0.1); sw.rotation.z = -0.5;
    armR.add(sw);
  }
  if (shield) armL.add(box(0.62, 0.85, 0.12, 0x8c8c9c, 0, -0.5, -0.25, { metalness: 0.55, roughness: 0.4 }));
  if (book) armL.add(box(0.5, 0.65, 0.16, 0xf5efdd, -0.1, -0.45, 0.3));
  g.scale.setScalar(scale);
  g.traverse(o => { if (o.isMesh) { o.castShadow = true; } });
  return { group: g, legL, legR, armL, armR, body, head };
}

export function makeDog(color = 0x9c7a52) {
  const g = new THREE.Group();
  g.add(box(0.9, 0.5, 0.45, color, 0, 0.55, 0));
  g.add(box(0.42, 0.4, 0.4, color, 0.62, 0.72, 0));
  g.add(cone(0.1, 0.28, 6, color, 0.55, 1.0, 0.14));
  g.add(cone(0.1, 0.28, 6, color, 0.55, 1.0, -0.14));
  const tail = box(0.5, 0.12, 0.12, color, -0.6, 0.8, 0); tail.rotation.z = 0.7; g.add(tail);
  for (const [x, z] of [[0.3, 0.15], [0.3, -0.15], [-0.3, 0.15], [-0.3, -0.15]]) g.add(box(0.14, 0.55, 0.14, color, x, 0.05, z));
  return g;
}

function makeQuadruped(color) {
  const g = new THREE.Group();
  g.add(box(1.7, 0.85, 0.8, color, 0, 0.95, 0));
  g.add(box(0.8, 0.7, 0.7, color, 1.05, 1.2, 0));
  g.add(cone(0.2, 0.5, 6, color, 0.95, 1.7, 0.22));
  g.add(cone(0.2, 0.5, 6, color, 0.95, 1.7, -0.22));
  g.add(box(0.5, 0.65, 0.5, color, 1.45, 1.0, 0));
  for (const [x, z] of [[0.6, 0.25], [0.6, -0.25], [-0.6, 0.25], [-0.6, -0.25]]) g.add(box(0.22, 0.95, 0.22, color, x, 0.48, z));
  const tail = box(0.9, 0.18, 0.18, color, -1.1, 1.3, 0); tail.rotation.z = -0.5; g.add(tail);
  return g;
}

export function makeCreature(enemyId, colorHint = 0x8c5a3c) {
  const id = String(enemyId || "");
  if (/dog|wolf|hound/.test(id)) return makeQuadruped(colorHint);
  if (id === "sand_scorpion") {
    const g = new THREE.Group();
    const body = new THREE.Mesh(new THREE.SphereGeometry(0.8, 10, 8), mat(0xb08a4a));
    body.scale.set(1.3, 0.6, 0.9); body.position.y = 0.6; g.add(body);
    for (let i = 0; i < 5; i++) { const s = cone(0.22 - i * 0.02, 0.7, 6, 0x9c742f, -0.9 - i * 0.28, 0.9 + i * 0.28, 0); s.rotation.z = 0.8 - i * 0.25; g.add(s); }
    g.add(new THREE.Mesh(new THREE.SphereGeometry(0.4, 8, 8), mat(0xb08a4a)));
    const c1 = new THREE.Mesh(new THREE.SphereGeometry(0.42, 8, 6), mat(0x9c742f)); c1.position.set(1.2, 0.6, 0.6); g.add(c1);
    const c2 = c1.clone(); c2.position.z = -0.6; g.add(c2);
    return g;
  }
  if (id === "river_serpent") {
    const g = new THREE.Group();
    for (let i = 0; i < 6; i++) {
      const seg = new THREE.Mesh(new THREE.SphereGeometry(0.75 - i * 0.05, 10, 8), mat(i % 2 ? 0x2e7a6e : 0x3a9a8c));
      seg.position.set(-i * 0.9, 0.65 + (i > 3 ? (6 - i) * 0.35 : 0), Math.sin(i * 1.4) * 0.5);
      g.add(seg);
    }
    const head = box(0.9, 0.6, 0.6, 0x2e7a6e, 1.2, 1.6, 0); g.add(head);
    g.add(cone(0.18, 0.5, 6, 0xd4af37, 1.0, 2.0, 0.2));
    g.add(cone(0.18, 0.5, 6, 0xd4af37, 1.0, 2.0, -0.2));
    return g;
  }
  if (id === "opera_ghost" || id === "paper_shikigami") {
    const g = new THREE.Group();
    const cm = new THREE.MeshStandardMaterial({ color: id === "opera_ghost" ? 0xbcd8e8 : 0xf5f2e8, transparent: true, opacity: 0.75, flatShading: true });
    const body = cone(0.75, 2.2, 10, 0, 0, 1.1, 0, { material: cm }); g.add(body);
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.38, 12, 10), cm); head.position.y = 2.45; g.add(head);
    return g;
  }
  if (id === "roof_gargoyle") {
    const { group } = makeHumanoid({ color: 0x6a6a7a, scale: 1.15 });
    const w1 = box(2.2, 0.08, 0.9, 0x55556a, -1.3, 2.0, -0.3); w1.rotation.z = 0.35; group.add(w1);
    const w2 = box(2.2, 0.08, 0.9, 0x55556a, 1.3, 2.0, -0.3); w2.rotation.z = -0.35; group.add(w2);
    return group;
  }
  const human = makeHumanoid({ color: colorHint, sword: true, shield: /guard|knight|soldier|legionary|hoplite|duelist|sailor|bandit|raider|ronin|matador|thug|berserk|sentinel/i.test(id) });
  return human.group;
}

export function makeThrone() {
  const g = new THREE.Group();
  g.add(box(1.8, 0.5, 1.6, 0x8c2f39, 0, 0.7, 0));
  g.add(box(1.8, 3.2, 0.4, 0x8c2f39, 0, 2.0, -0.7));
  g.add(box(2.0, 0.4, 0.5, 0xd4af37, 0, 3.7, -0.7));
  g.add(box(0.5, 0.7, 1.8, 0x6e2430, -1.0, 1.1, 0));
  g.add(box(0.5, 0.7, 1.8, 0x6e2430, 1.0, 1.1, 0));
  return g;
}

export function makeChair() {
  const g = new THREE.Group();
  g.add(box(1.1, 0.16, 1.0, 0x7a5a3a, 0, 0.85, 0));
  g.add(box(1.1, 1.5, 0.14, 0x7a5a3a, 0, 1.6, -0.45));
  for (const [x, z] of [[-0.45, 0.4], [0.45, 0.4], [-0.45, -0.4], [0.45, -0.4]]) g.add(box(0.14, 0.85, 0.14, 0x5e4630, x, 0.42, z));
  return g;
}

function house(rnd, wallColor, roofColor) {
  const g = new THREE.Group();
  const w = 2.4 + rnd() * 1.6, h = 2 + rnd() * 1.2, d = 2.4 + rnd() * 1.4;
  g.add(box(w, h, d, wallColor, 0, h / 2, 0));
  const roof = cone(Math.max(w, d) * 0.82, 1.4 + rnd(), 4, roofColor, 0, h + 0.8, 0);
  roof.rotation.y = Math.PI / 4;
  g.add(roof);
  g.add(box(0.9, 1.5, 0.12, 0x4a3220, 0, 0.75, d / 2 + 0.02));
  const win = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.55, 0.08),
    new THREE.MeshStandardMaterial({ color: 0xffd98a, emissive: 0xffbb33, emissiveIntensity: 0.7 }));
  win.position.set(w * 0.28, h * 0.62, d / 2 + 0.03);
  g.add(win);
  return g;
}

function landmark(zone, rnd) {
  const g = new THREE.Group();
  const accent = zone.accent;
  switch (zone.style) {
    case "castle": {
      g.add(box(10, 13, 10, 0x8a8a96, 0, 6.5, 0));
      for (const [x, z] of [[-6, -6], [6, -6], [-6, 6], [6, 6]])
        g.add(cyl(2.1, 2.5, 16, 10, 0x9a9aa8, x, 8, z));
      for (const [x, z] of [[-6, -6], [6, -6], [-6, 6], [6, 6]]) g.add(cone(2.7, 4.5, 10, accent, x, 18.2, z));
      g.add(cone(4.5, 6, 4, 0x5e3a6e, 0, 16, 0));
      g.add(box(3.2, 5, 0.4, 0x2a1c14, 0, 2.5, 5.1));
      break;
    }
    case "torii": {
      g.add(box(14, 1.1, 2.2, accent, 0, 8.5, 0));
      g.add(box(12, 0.9, 1.8, accent, 0, 6.8, 0));
      g.add(cyl(0.8, 1.0, 9, 10, accent, -5, 4.5, 0));
      g.add(cyl(0.8, 1.0, 9, 10, accent, 5, 4.5, 0));
      // pagoda
      let y = 0;
      for (let i = 0; i < 4; i++) {
        g.add(box(6 - i, 2.2, 6 - i, 0xf0e6d2, 12, y + 1.1, -8));
        g.add(cone(5.2 - i * 0.8, 1.8, 4, 0x8c2f39, 12, y + 2.9, -8));
        y += 3.4;
      }
      break;
    }
    case "church": {
      g.add(box(9, 8, 16, 0xd8cfc0, 0, 4, 0));
      const roof = cyl(0.1, 5.6, 15, 4, 0x7a4a6e, 0, 10.2, 0); roof.rotation.x = Math.PI / 2; roof.rotation.y = Math.PI / 4; roof.scale.set(1, 1, 0.4); g.add(roof);
      g.add(box(5, 16, 5, 0xe4dbc8, 0, 8, 7));
      g.add(cone(4.2, 8, 4, accent, 0, 20, 7));
      g.add(box(0.4, 2.6, 0.4, 0xffd98a, 0, 25.4, 7));
      g.add(box(1.8, 0.4, 0.4, 0xffd98a, 0, 25.8, 7));
      break;
    }
    case "pyramid": {
      const p = cone(17, 15, 4, 0xd9b26a, 0, 7.5, 0); p.rotation.y = Math.PI / 4; g.add(p);
      const p2 = cone(10, 9, 4, 0xc9a25c, 16, 4.5, 8); p2.rotation.y = Math.PI / 4; g.add(p2);
      g.add(box(1.2, 9, 1.2, 0x9a8a68, -13, 4.5, -6));
      break;
    }
    case "dome": {
      g.add(cyl(7, 7.6, 6, 14, 0xe8dcc0, 0, 3, 0));
      const dome = new THREE.Mesh(new THREE.SphereGeometry(6.4, 16, 10, 0, Math.PI * 2, 0, Math.PI / 2), mat(accent, { metalness: 0.35, roughness: 0.4 }));
      dome.position.y = 6; dome.castShadow = true; g.add(dome);
      g.add(cyl(0.25, 0.4, 3.4, 6, 0xffd98a, 0, 13.4, 0));
      for (const a of [0, 2.1, 4.2]) g.add(cyl(2.2, 2.6, 9, 10, 0xdccfb2, Math.cos(a) * 11, 4.5, Math.sin(a) * 11));
      break;
    }
    case "columns": {
      g.add(box(18, 1.6, 12, 0xd8cdb4, 0, 0.8, 0));
      for (let i = 0; i < 6; i++) g.add(cyl(0.75, 0.9, 8, 10, 0xe4dbc4, -7.5 + i * 3, 5.6, 3.6));
      g.add(box(18, 1.4, 12, 0xcbbfa2, 0, 10.2, 0));
      const ped = cone(10, 3.4, 4, 0xbfae8e, 0, 12.4, 0); ped.scale.set(1.9, 1, 1.2); ped.rotation.y = Math.PI / 4; g.add(ped);
      break;
    }
    case "ship": {
      const hull = box(4.5, 2.2, 13, 0x7a4a26, 0, 1.6, 0); g.add(hull);
      const bow = cone(2.2, 5, 4, 0x7a4a26, 0, 1.8, 8); bow.rotation.x = Math.PI / 2; g.add(bow);
      g.add(cyl(0.3, 0.4, 11, 8, 0x5e4630, 0, 7, 0));
      const sailShape = new THREE.Shape();
      sailShape.moveTo(0, 0); sailShape.lineTo(0, 8); sailShape.lineTo(5.5, 0.6); sailShape.lineTo(0, 0);
      const sail = new THREE.Mesh(new THREE.ShapeGeometry(sailShape), new THREE.MeshStandardMaterial({ color: 0xf5efdd, side: THREE.DoubleSide, flatShading: true }));
      sail.position.set(0.2, 4.2, 0); sail.rotation.y = Math.PI / 2; sail.castShadow = true; g.add(sail);
      break;
    }
    case "city": {
      for (let i = 0; i < 8; i++) {
        const h = 10 + rnd() * 20;
        const tw = box(3 + rnd() * 2, h, 3 + rnd() * 2, [0x3a4a6e, 0x4a3a6e, 0x2e3a5e][i % 3], -14 + (i % 4) * 9, h / 2, -8 + Math.floor(i / 4) * 12);
        g.add(tw);
        const sign = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.8, 0.2),
          new THREE.MeshStandardMaterial({ color: accent, emissive: accent, emissiveIntensity: 1.4 }));
        sign.position.set(tw.position.x, h * 0.72, tw.position.z + 2.2);
        g.add(sign);
      }
      break;
    }
    default: break;
  }
  return g;
}

export function makeBonfire() {
  const g = new THREE.Group();
  const rnd = hashSeed("bonfire");
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2;
    const s = new THREE.Mesh(new THREE.DodecahedronGeometry(0.42), mat(0x8a8a8a));
    s.position.set(Math.cos(a) * 1.7, 0.25, Math.sin(a) * 1.7);
    s.castShadow = true;
    g.add(s);
  }
  for (let i = 0; i < 3; i++) {
    const log = cyl(0.16, 0.16, 2.2, 6, 0x5e4630, 0, 0.3, 0);
    log.rotation.z = Math.PI / 2; log.rotation.y = i * Math.PI / 3;
    g.add(log);
  }
  const flameMat = new THREE.MeshStandardMaterial({ color: 0xff8c28, emissive: 0xff6a00, emissiveIntensity: 2.2, transparent: true, opacity: 0.92 });
  const flame = cone(0.75, 2.1, 8, 0, 0, 1.25, 0, { material: flameMat });
  flame.castShadow = false;
  g.add(flame);
  const inner = cone(0.4, 1.3, 8, 0, 0, 1.1, 0, { material: new THREE.MeshStandardMaterial({ color: 0xffd98a, emissive: 0xffbb33, emissiveIntensity: 2.4, transparent: true, opacity: 0.95 }) });
  inner.castShadow = false;
  g.add(inner);
  g.userData.flames = [flame, inner];
  return g;
}

export function makeOmidCastle() {
  const g = new THREE.Group();
  const dark = 0x2e2438, dark2 = 0x453354;
  g.add(box(22, 20, 18, dark, 0, 10, 0));
  for (const [x, z] of [[-12, -10], [12, -10], [-12, 10], [12, 10]]) {
    g.add(cyl(3.4, 4.2, 30, 10, dark2, x, 15, z));
    g.add(cone(4.6, 9, 10, 0x8c2f39, x, 34.5, z));
  }
  g.add(box(3.4, 3.4, 3.4, 0xd4af37, 0, 21.5, 0, { metalness: 0.5 }));
  const gate = box(7, 10, 1, 0x140f1e, 0, 5, 9.2); g.add(gate);
  const doorGlow = new THREE.Mesh(new THREE.BoxGeometry(7.4, 10.4, 0.5),
    new THREE.MeshStandardMaterial({ color: 0x8c2f39, emissive: 0xff2233, emissiveIntensity: 0.55, transparent: true, opacity: 0.5 }));
  doorGlow.position.set(0, 5, 9.5);
  g.add(doorGlow);
  g.userData.doorGlow = doorGlow;
  return g;
}

export function buildWorld(scene) {
  const flickers = [], clouds = [];
  // sky dome
  const sky = new THREE.Mesh(
    new THREE.SphereGeometry(900, 24, 14),
    new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false, fog: false,
      uniforms: { top: { value: new THREE.Color(0x14082e) }, mid: { value: new THREE.Color(0x4a2a6b) }, bot: { value: new THREE.Color(0xd97b4a) } },
      vertexShader: "varying vec3 vP; void main(){ vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }",
      fragmentShader: "varying vec3 vP; uniform vec3 top; uniform vec3 mid; uniform vec3 bot; void main(){ float h = normalize(vP).y; vec3 c = h > 0.18 ? mix(mid, top, smoothstep(0.18, 0.85, h)) : mix(bot, mid, smoothstep(-0.08, 0.18, h)); gl_FragColor = vec4(c, 1.0); }",
    })
  );
  scene.add(sky);

  // terrain
  const SEG = 110, SIZE = 470;
  const geo = new THREE.PlaneGeometry(SIZE, SIZE, SEG, SEG);
  geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position;
  const colors = [];
  const cA = new THREE.Color(), cB = new THREE.Color();
  const zoneList = Object.values(ZONES);
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), z = pos.getZ(i);
    const h = terrainHeight(x, z);
    pos.setY(i, h);
    let nearest = zoneList[0], nd = 1e9;
    for (const zn of zoneList) { const d = Math.hypot(x - zn.x, z - zn.z); if (d < nd) { nd = d; nearest = zn; } }
    cA.setHex(nearest.ground);
    if (h > 10) cA.lerp(cB.setHex(0xf2f5fa), THREE.MathUtils.clamp((h - 10) / 6, 0, 1));
    else if (h < 0.55) cA.lerp(cB.setHex(0xe6cf8e), 0.75);
    const jitter = 0.92 + ((Math.sin(x * 12.9898 + z * 78.233) * 43758.5453) % 1 + 1) % 1 * 0.16;
    colors.push(cA.r * jitter, cA.g * jitter, cA.b * jitter);
  }
  geo.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
  geo.computeVertexNormals();
  const terrain = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 1 }));
  terrain.receiveShadow = true;
  scene.add(terrain);

  // water
  const water = new THREE.Mesh(new THREE.CircleGeometry(700, 48),
    new THREE.MeshStandardMaterial({ color: 0x155e86, transparent: true, opacity: 0.82, roughness: 0.35, metalness: 0.1 }));
  water.rotation.x = -Math.PI / 2;
  water.position.y = 0.12;
  scene.add(water);

  // settlements + bonfires
  const bonfires = {};
  for (const [id, zone] of Object.entries(ZONES)) {
    const rnd = hashSeed(id);
    const grp = new THREE.Group();
    grp.position.set(zone.x, terrainHeight(zone.x, zone.z), zone.z);
    const lm = landmark(zone, rnd);
    lm.position.set(0, 0, -13);
    grp.add(lm);
    const houses = 6 + Math.floor(rnd() * 3);
    for (let i = 0; i < houses; i++) {
      const a = rnd() * Math.PI * 2, d = 10 + rnd() * (zone.r * 0.42);
      const hx = Math.cos(a) * d, hz = Math.sin(a) * d;
      const house = house(rnd, [0xd8c9a8, 0xc9b48c, 0xe4dbc4, 0xb8a888][i % 4], zone.accent);
      house.position.set(hx, terrainHeight(zone.x + hx, zone.z + hz) - grp.position.y + 0.1, hz);
      house.rotation.y = rnd() * Math.PI * 2;
      grp.add(house);
    }
    // lamps
    for (let i = 0; i < 4; i++) {
      const a = i * Math.PI / 2 + 0.4;
      const lx = Math.cos(a) * 9, lz = Math.sin(a) * 9;
      grp.add(cyl(0.14, 0.2, 3.4, 6, 0x3a3230, lx, 1.7, lz));
      const lampBall = new THREE.Mesh(new THREE.SphereGeometry(0.42, 10, 8),
        new THREE.MeshStandardMaterial({ color: 0xffd98a, emissive: 0xffaa22, emissiveIntensity: 1.5 }));
      lampBall.position.set(lx, 3.7, lz);
      grp.add(lampBall);
      flickers.push(lampBall.material);
    }
    scene.add(grp);

    const bf = makeBonfire();
    const bx = zone.x + 5, bz = zone.z + 7;
    bf.position.set(bx, terrainHeight(bx, bz), bz);
    scene.add(bf);
    bonfires[id] = { group: bf, x: bx, z: bz, flames: bf.userData.flames };
    flickers.push(...bf.userData.flames.map(f => f.material));

    const label = makeLabel(`${zone.name} • ${zone.en}`, "#ffd98a");
    label.position.set(zone.x, terrainHeight(zone.x, zone.z) + 26, zone.z);
    scene.add(label);
  }

  // Omid castle
  const castle = makeOmidCastle();
  castle.position.set(OMID_CASTLE.x, terrainHeight(OMID_CASTLE.x, OMID_CASTLE.z), OMID_CASTLE.z);
  castle.rotation.y = Math.PI; // gate faces the road south
  scene.add(castle);
  const castleLabel = makeLabel("قلعهٔ امید دانا", "#ff7080");
  castleLabel.position.set(OMID_CASTLE.x, terrainHeight(OMID_CASTLE.x, OMID_CASTLE.z) + 44, OMID_CASTLE.z);
  scene.add(castleLabel);

  // trees / rocks / grass (instanced)
  const scatter = hashSeed("continent");
  const treePos = [];
  for (let i = 0; i < 900 && treePos.length < 240; i++) {
    const x = (scatter() - 0.5) * 420, z = (scatter() - 0.5) * 420;
    const h = terrainHeight(x, z);
    if (h < 0.7) continue;
    let ok = true;
    for (const zn of zoneList) if (Math.hypot(x - zn.x, z - zn.z) < zn.r * 0.5) { ok = false; break; }
    if (ok) treePos.push([x, h, z, scatter()]);
  }
  const foliage = new THREE.InstancedMesh(new THREE.ConeGeometry(1.6, 4.6, 7), mat(0x2e6e46), treePos.length);
  const trunks = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.28, 0.4, 1.8, 6), mat(0x5e4630), treePos.length);
  const dummy = new THREE.Object3D();
  treePos.forEach(([x, y, z, s], i) => {
    const sc = 0.8 + s * 0.9;
    dummy.position.set(x, y + 1.7 * sc + 1.8 * sc * 0.9, z); dummy.scale.setScalar(sc); dummy.rotation.set(0, s * 6, 0); dummy.updateMatrix();
    foliage.setMatrixAt(i, dummy.matrix);
    dummy.position.set(x, y + 0.9 * sc, z); dummy.scale.setScalar(sc); dummy.updateMatrix();
    trunks.setMatrixAt(i, dummy.matrix);
  });
  foliage.castShadow = trunks.castShadow = true;
  scene.add(foliage, trunks);

  const rocks = new THREE.InstancedMesh(new THREE.DodecahedronGeometry(1, 0), mat(0x8a8a92), 130);
  let ri = 0;
  for (let i = 0; i < 500 && ri < 130; i++) {
    const x = (scatter() - 0.5) * 430, z = (scatter() - 0.5) * 430;
    const h = terrainHeight(x, z);
    if (h < 0.4) continue;
    dummy.position.set(x, h + 0.3, z);
    dummy.scale.set(0.5 + scatter() * 1.8, 0.4 + scatter() * 1.1, 0.5 + scatter() * 1.8);
    dummy.rotation.set(scatter(), scatter() * 3, scatter());
    dummy.updateMatrix();
    rocks.setMatrixAt(ri++, dummy.matrix);
  }
  rocks.count = ri; rocks.castShadow = true;
  scene.add(rocks);

  // clouds
  for (let i = 0; i < 14; i++) {
    const cg = new THREE.Group();
    const cm = new THREE.MeshStandardMaterial({ color: 0xffffff, transparent: true, opacity: 0.75, flatShading: true });
    for (let j = 0; j < 4; j++) {
      const s = new THREE.Mesh(new THREE.SphereGeometry(3 + scatter() * 3.5, 8, 6), cm);
      s.position.set(j * 4 - 6, scatter() * 1.5, (scatter() - 0.5) * 4);
      s.scale.y = 0.45;
      cg.add(s);
    }
    cg.position.set((scatter() - 0.5) * 500, 52 + scatter() * 22, (scatter() - 0.5) * 500);
    scene.add(cg);
    clouds.push(cg);
  }

  // moon + sun glow sprites are simple emissive spheres
  const moon = new THREE.Mesh(new THREE.SphereGeometry(14, 16, 12),
    new THREE.MeshBasicMaterial({ color: 0xf5ead0, fog: false }));
  moon.position.set(-260, 190, -420);
  scene.add(moon);

  return { bonfires, flickers, clouds, water, castle, terrain };
}
