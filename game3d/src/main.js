// The Last Testament 3D — main game: exploration, quests, combat, UI.
import * as THREE from "three";
import { ZONES, OMID_CASTLE, CHARACTERS, ENEMIES, ITEMS, QUESTS, SKILLS, getEnemy, enemiesInZone, getQuestById } from "./data.js";
import { buildWorld, terrainHeight, makeHumanoid, makeCreature, makeDog, makeLabel, makeThrone, makeChair } from "./world.js";
import { createCombat, resolveAction, describeIntent } from "./combat.js";

const $ = (s) => document.querySelector(s);
const clamp = THREE.MathUtils.clamp;
const lerp = THREE.MathUtils.lerp;
function angleLerp(a, b, t) {
  let d = (b - a) % (Math.PI * 2);
  if (d > Math.PI) d -= Math.PI * 2;
  if (d < -Math.PI) d += Math.PI * 2;
  return a + d * t;
}
const SAVE_KEY = "last-testament-3d-save-v1";
const EUROPE_ZONES = ["poland", "austria", "france", "italy", "spain", "portugal"];
const TRAINERS = { strength: "tesla", defense: "newton", faith: "zoroaster", intellect: "einstein", charisma: "imam_ali" };
const TRAINER_ZONE = { strength: "persia", defense: "persia", faith: "persia", intellect: "austria", charisma: "arabia" };

function defaultPlayer() {
  return {
    name: "وارث وصیت‌نامه", level: 1, xp: 0, currency: 50,
    hp: 82, strength: 5, defense: 5, intellect: 5, faith: 5, charisma: 5,
    skills: ["power_strike", "rally"],
    inventory: { bread_meal: 2 },
    pos: { x: ZONES.persia.x + 2, z: ZONES.persia.z + 16 },
    bonfireZone: "persia",
    questProgress: { main_prologue: { stage: 0, choices: {} } },
    completedQuests: [], defeatedBosses: [], faction: null,
    droppedSouls: 0, droppedPos: null,
    counters: { mojtabaSites: {}, badDecisions: 0, rests: 0 },
    achievements: [],
  };
}

let player = defaultPlayer();
let world = { warStage: 0, europe: 0, japan: 0, peace: 0, neutral: 0 };
let mode = "title"; // title | explore | dialogue | combat
let currentZone = "persia";
let muted = false;
let victoryShown = false;

function maxHpFor(p = player) { return 60 + p.level * 12 + p.strength * 2; }
function maxStaminaFor(p = player) { return 50 + p.level * 6 + p.defense * 2; }
function xpNextFor(level = player.level) { return Math.floor(80 * Math.pow(level, 1.35)) + 40; }
function refreshDerived() {
  player.maxHp = maxHpFor(); player.maxStamina = maxStaminaFor();
  player.hp = clamp(player.hp, 0, player.maxHp);
}

// ---------- audio (tiny synth, no assets) ----------
let audioCtx = null;
function tone(freq, dur = 0.12, type = "square", gain = 0.05, slideTo = null) {
  if (muted) return;
  try {
    audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
    const o = audioCtx.createOscillator(), g = audioCtx.createGain();
    o.type = type; o.frequency.setValueAtTime(freq, audioCtx.currentTime);
    if (slideTo) o.frequency.exponentialRampToValueAtTime(Math.max(30, slideTo), audioCtx.currentTime + dur);
    g.gain.setValueAtTime(gain, audioCtx.currentTime);
    g.gain.exponentialRampToValueAtTime(0.001, audioCtx.currentTime + dur);
    o.connect(g).connect(audioCtx.destination);
    o.start(); o.stop(audioCtx.currentTime + dur);
  } catch { /* audio unavailable */ }
}
const sfx = {
  hit: () => tone(220, 0.14, "square", 0.07, 70),
  hurt: () => tone(140, 0.2, "sawtooth", 0.07, 60),
  heal: () => { tone(520, 0.16, "sine", 0.06); setTimeout(() => tone(780, 0.2, "sine", 0.06), 110); },
  win: () => [392, 523, 659, 784].forEach((f, i) => setTimeout(() => tone(f, 0.22, "triangle", 0.07), i * 120)),
  quest: () => { tone(440, 0.14, "triangle", 0.06); setTimeout(() => tone(660, 0.22, "triangle", 0.06), 130); },
  lose: () => tone(200, 0.5, "sawtooth", 0.07, 45),
  talk: () => tone(600, 0.05, "sine", 0.025),
};

// ---------- three setup ----------
const wrap = $("#game-wrap");
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.08;
wrap.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.fog = new THREE.Fog(0x2a1545, 95, 330);
const camera = new THREE.PerspectiveCamera(62, innerWidth / innerHeight, 0.1, 1500);

scene.add(new THREE.HemisphereLight(0x9a86d9, 0x3a2a1a, 0.85));
scene.add(new THREE.AmbientLight(0x554466, 0.35));
const moonLight = new THREE.DirectionalLight(0xffd9a0, 1.6);
moonLight.castShadow = true;
moonLight.shadow.mapSize.set(2048, 2048);
moonLight.shadow.camera.left = -70; moonLight.shadow.camera.right = 70;
moonLight.shadow.camera.top = 70; moonLight.shadow.camera.bottom = -70;
moonLight.shadow.camera.far = 320;
moonLight.shadow.bias = -0.0004;
scene.add(moonLight, moonLight.target);

const built = buildWorld(scene);
const bonfirePos = {};
for (const [id, b] of Object.entries(built.bonfires)) bonfirePos[id] = { x: b.x, z: b.z };

// ---------- toast / floaters ----------
let toastTimer = null;
function toast(msg, ms = 4200) {
  const el = $("#toast");
  el.innerHTML = msg;
  el.classList.remove("hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add("hidden"), ms);
}
const _v = new THREE.Vector3();
function floater(text, cls, worldPos) {
  _v.copy(worldPos).project(camera);
  if (_v.z > 1) return;
  const el = document.createElement("div");
  el.className = `floater ${cls}`;
  el.textContent = text;
  el.style.left = `${(_v.x * 0.5 + 0.5) * innerWidth + (Math.random() * 40 - 20)}px`;
  el.style.top = `${(-_v.y * 0.5 + 0.5) * innerHeight - 30}px`;
  $("#floaters").appendChild(el);
  setTimeout(() => el.remove(), 1200);
}
function bossBanner(text) {
  const el = $("#boss-banner");
  el.textContent = text;
  el.classList.remove("hidden");
  setTimeout(() => el.classList.add("hidden"), 2600);
}

// ---------- player mesh ----------
const playerMesh = makeHumanoid({ color: 0x7a2e3d, sword: true, shield: true, scale: 1.05 });
const playerLabel = makeLabel("تو", "#9ad97a");
playerLabel.position.y = 3.6; playerLabel.scale.set(3.2, 0.72, 1);
playerMesh.group.add(playerLabel);
scene.add(playerMesh.group);

// dropped souls marker
const soulsMarker = new THREE.Group();
const soulsBall = new THREE.Mesh(new THREE.SphereGeometry(0.8, 12, 10),
  new THREE.MeshStandardMaterial({ color: 0xaef27a, emissive: 0x7aff33, emissiveIntensity: 1.6 }));
soulsBall.position.y = 1.6;
soulsMarker.add(soulsBall);
soulsMarker.visible = false;
scene.add(soulsMarker);

// ---------- NPCs & interactables ----------
const interactables = [];
const npcById = {};
const questMarkers = {};

function zonePos(char) {
  if (char.castle) return { x: OMID_CASTLE.x, z: OMID_CASTLE.z - 25 };
  const zn = ZONES[char.zone];
  return { x: zn.x + char.dx, z: zn.z + char.dz };
}

function addQuestMarker(group, y = 4.1) {
  const cv = document.createElement("canvas"); cv.width = cv.height = 128;
  const g = cv.getContext("2d");
  g.fillStyle = "#ffd24d"; g.font = "bold 96px Tahoma"; g.textAlign = "center"; g.textBaseline = "middle";
  g.shadowColor = "#000"; g.shadowBlur = 10;
  g.fillText("!", 64, 68);
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false }));
  sp.scale.set(1.5, 1.5, 1); sp.position.y = y;
  group.add(sp);
  return sp;
}

for (const char of CHARACTERS) {
  const pos = zonePos(char);
  const y = terrainHeight(pos.x, pos.z);
  let group;
  const isBoss = !!char.bossId;
  const scale = isBoss ? 1.85 : 1;
  if (char.emptyChair) {
    group = makeChair();
    const note = makeLabel("صندلی خالی مجتبی", "#cccccc"); note.position.y = 3.2; group.add(note);
  } else if (char.sleeping && char.id === "genghis_khan") {
    group = new THREE.Group();
    const throne = makeThrone(); group.add(throne);
    const body = makeHumanoid({ color: char.color, scale: 1 });
    body.group.position.set(0, 1.1, 0.2); body.group.rotation.x = -Math.PI / 2.15;
    group.add(body.group);
    const zz = makeLabel("Z z z", "#aaccff"); zz.position.y = 4; group.add(zz);
  } else if (char.sleeping) {
    group = makeHumanoid({ color: char.color, scale: 1 }).group;
    group.children.forEach(c => { if (c.isMesh) c.rotation.z = 0.25; });
  } else if (char.statue) {
    group = new THREE.Group();
    group.add(new THREE.Mesh(new THREE.BoxGeometry(2.2, 1.2, 2.2), new THREE.MeshStandardMaterial({ color: 0x8a8a92, flatShading: true })));
    const st = makeHumanoid({ color: 0x9a9aa2, scale: 1.5 });
    st.group.position.y = 1.1;
    group.add(st.group);
    group.children[0].position.y = 0.6;
  } else {
    const h = makeHumanoid({
      color: char.color, scale, crown: /king|شاه|امپراطور|پادشاه|امپراطور/.test(char.role) || isBoss,
      hood: !!char.hooded, halo: !!char.symbolic, book: !!char.symbolic, sword: isBoss,
      dress: char.id === "sandy",
    });
    group = h.group;
    if (char.symbolic) {
      const light = new THREE.PointLight(0xffe9a3, 18, 22);
      light.position.y = 3.4; group.add(light);
    }
  }
  group.position.set(pos.x, y, pos.z);
  group.rotation.y = Math.atan2(-pos.x, -pos.z) + Math.PI / 2;
  if (char.dog) {
    const dog = makeDog(0xd8b98a);
    dog.position.set(pos.x + 1.6, terrainHeight(pos.x + 1.6, pos.z + 1), pos.z + 1);
    scene.add(dog);
  }
  if (char.caged) {
    const cage = new THREE.Group();
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2;
      const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 3.4, 6), new THREE.MeshStandardMaterial({ color: 0x555560, metalness: 0.6 }));
      bar.position.set(Math.cos(a) * 1.5, 1.7, Math.sin(a) * 1.5);
      cage.add(bar);
    }
    const top = new THREE.Mesh(new THREE.TorusGeometry(1.5, 0.12, 6, 18), new THREE.MeshStandardMaterial({ color: 0x555560, metalness: 0.6 }));
    top.rotation.x = Math.PI / 2; top.position.y = 3.3; cage.add(top);
    cage.position.set(pos.x, y, pos.z);
    scene.add(cage);
  }
  const label = makeLabel(char.name, isBoss ? "#ff7080" : "#ffd98a");
  label.position.y = isBoss ? 6.4 : 3.7;
  group.add(label);
  const marker = addQuestMarker(group, isBoss ? 7.6 : 4.6);
  marker.visible = false;
  questMarkers[char.id] = marker;
  scene.add(group);
  const entry = { kind: "npc", char, group, x: pos.x, z: pos.z, radius: isBoss ? 6 : 4.2 };
  npcById[char.id] = entry;
  interactables.push(entry);
}

// bonfire interactables
for (const [zoneId, b] of Object.entries(built.bonfires)) {
  interactables.push({ kind: "bonfire", zoneId, x: b.x, z: b.z, radius: 4.5 });
}

// ---------- roaming enemies ----------
const roamers = [];
const respawns = [];
function spawnRoamer(enemyId, zoneId, dx, dz, scale = 1) {
  const def = getEnemy(enemyId);
  const zn = ZONES[zoneId];
  const x = zn.x + dx, z = zn.z + dz;
  const group = makeCreature(enemyId, [0x8c5a3c, 0x6e7a4a, 0x7a4a6e, 0x4a6a8c][Math.floor(Math.random() * 4)]);
  group.scale.multiplyScalar(scale * (def.kind === "enemy" ? 1.08 : 1.5));
  group.position.set(x, terrainHeight(x, z), z);
  const label = makeLabel(def.name, def.kind === "enemy" ? "#ffb0a0" : "#ff7080");
  label.position.y = def.kind === "enemy" ? 3.6 : 5.2;
  label.scale.set(5.4, 1.2, 1);
  group.add(label);
  scene.add(group);
  const r = { def, group, home: { x, z }, target: null, waitT: Math.random() * 2, name: def.name };
  roamers.push(r);
  return r;
}
for (const [zoneId, zone] of Object.entries(ZONES)) {
  const spawns = enemiesInZone(zoneId);
  spawns.slice(0, 2).forEach((e, i) => {
    const a = (i * 2.3 + zoneId.length) % (Math.PI * 2);
    spawnRoamer(e.id, zoneId, Math.cos(a) * (zone.r * 0.55), Math.sin(a) * (zone.r * 0.55));
  });
}
// special roaming miniboss: river serpent in Egypt
spawnRoamer("river_serpent", "egypt", 12, 10, 1.15);

// ---------- ward rings for locked zones ----------
const wardGroups = {};
function buildWard(zoneId) {
  const zn = ZONES[zoneId];
  const g = new THREE.Group();
  const ringMat = new THREE.MeshStandardMaterial({ color: 0xff3355, emissive: 0xff2244, emissiveIntensity: 1.2, transparent: true, opacity: 0.85 });
  for (let i = 0; i < 36; i++) {
    const a = (i / 36) * Math.PI * 2;
    const x = zn.x + Math.cos(a) * zn.r, z = zn.z + Math.sin(a) * zn.r;
    const post = new THREE.Mesh(new THREE.ConeGeometry(0.55, 3.2, 6), ringMat);
    post.position.set(x, terrainHeight(x, z) + 1.6, z);
    g.add(post);
  }
  scene.add(g);
  wardGroups[zoneId] = g;
}
[...EUROPE_ZONES, "scandinavia", "usa", "cuba"].forEach(buildWard);

function isZoneLocked(zoneId) {
  if (EUROPE_ZONES.includes(zoneId)) return !player.completedQuests.includes("main_sea_passage");
  if (zoneId === "scandinavia") return !player.defeatedBosses.includes("bach");
  if (zoneId === "usa") return player.level < 8;
  if (zoneId === "cuba") return player.level < 5;
  return false;
}
function lockReason(zoneId) {
  if (EUROPE_ZONES.includes(zoneId)) return "🔒 مُهر دریا: اول نامهٔ عبور موسی را بگیر (مصر) تا پل اروپا باز شود.";
  if (zoneId === "scandinavia") return "🔒 کولاکِ بوش راه را بسته؛ اول باخ را در اتریش شکست بده.";
  if (zoneId === "usa") return "🔒 کشتی آمریکا هنوز راه نیفتاده؛ سطح ۸ لازم است.";
  if (zoneId === "cuba") return "🔒 مسیر کوبا برای سطح تو خطرناک است؛ سطح ۵ لازم است.";
  return "";
}
function refreshWards() {
  for (const [zoneId, g] of Object.entries(wardGroups)) g.visible = isZoneLocked(zoneId);
}

// ---------- persistence ----------
function saveGame() {
  try {
    localStorage.setItem(SAVE_KEY, JSON.stringify({ player, world, victoryShown }));
  } catch { /* storage unavailable */ }
}
function loadGame() {
  try {
    const raw = localStorage.getItem(SAVE_KEY);
    if (!raw) return false;
    const data = JSON.parse(raw);
    player = { ...defaultPlayer(), ...data.player };
    world = data.world || world;
    victoryShown = !!data.victoryShown;
    refreshDerived();
    return true;
  } catch { return false; }
}
function hasSave() { try { return !!localStorage.getItem(SAVE_KEY); } catch { return false; } }

// ---------- progression helpers ----------
function applyXp(gained) {
  player.xp += gained;
  let ups = 0;
  while (player.xp >= xpNextFor(player.level)) {
    player.xp -= xpNextFor(player.level);
    player.level += 1; ups++;
  }
  refreshDerived();
  if (ups > 0) {
    player.hp = Math.min(player.maxHp, player.hp + Math.floor(player.maxHp / 2));
    toast(`⬆️ سطح بالا رفتی! حالا سطح ${player.level}`);
    sfx.win();
  }
  return ups;
}
function addItem(itemId, qty = 1) {
  if (!ITEMS[itemId]) return;
  player.inventory[itemId] = (player.inventory[itemId] || 0) + qty;
}
function itemCount(id) { return player.inventory[id] || 0; }
function removeItem(id, qty = 1) {
  if (itemCount(id) < qty) return false;
  player.inventory[id] -= qty;
  if (!player.inventory[id]) delete player.inventory[id];
  return true;
}
function grantAchievement(name) {
  if (!player.achievements.includes(name)) {
    player.achievements.push(name);
    toast(`🏆 دستاورد: ${name}`);
  }
}
function recordDecision(quality) {
  if (quality === "bad") {
    player.counters.badDecisions = (player.counters.badDecisions || 0) + 1;
    if (player.counters.badDecisions >= 3) {
      grantAchievement("کوروش ناامید شد");
      toast("👑 کوروش کبیر ظاهر شد و ابراز ناامیدی کرد: «با این تصمیم‌ها تاریخ گریه می‌کند...»", 6000);
    }
  }
}

// ---------- quest engine ----------
function currentStep(qid) {
  const prog = player.questProgress[qid];
  if (!prog) return null;
  const q = getQuestById(qid);
  return q.steps[prog.stage] || null;
}
function startQuest(qid, silent = false) {
  if (player.completedQuests.includes(qid) || player.questProgress[qid]) return false;
  player.questProgress[qid] = { stage: 0, choices: {} };
  if (!silent) { const q = getQuestById(qid); toast(`📜 مأموریت جدید: ${q.title}<br/><span style="font-size:12px">${q.steps[0]?.text || ""}</span>`); sfx.quest(); }
  return true;
}
function advanceQuest(qid) {
  const prog = player.questProgress[qid];
  if (!prog) return;
  const q = getQuestById(qid);
  prog.stage += 1;
  if (prog.stage >= q.steps.length) {
    delete player.questProgress[qid];
    if (!player.completedQuests.includes(qid)) player.completedQuests.push(qid);
    if (q.xp) applyXp(q.xp);
    player.currency += q.currency || 0;
    for (const it of q.items || []) addItem(it);
    if (q.achievement) grantAchievement(q.achievement);
    toast(`✅ مأموریت کامل شد: ${q.title}${q.xp ? ` (+${q.xp} XP)` : ""}${q.currency ? ` (+${q.currency} سکه)` : ""}`, 5200);
    sfx.win();
    if (qid === "main_sea_passage") toast("🌉 مُهر دریا شکست! پل‌های اروپا باز شدند.", 6000);
    if (qid === "main_rescue_prince" && !victoryShown) {
      victoryShown = true;
      setTimeout(showVictory, 900);
    }
  } else {
    toast(`▶️ ${q.title}: ${q.steps[prog.stage].text}`, 3600);
  }
}
function progressEvent(type, payload = {}) {
  for (const qid of Object.keys(player.questProgress)) {
    const step = currentStep(qid);
    if (!step) continue;
    let match = false;
    if (type === "talk" && step.kind === "talk" && step.target === payload.characterId) match = true;
    if (type === "battle" && step.kind === "battle" && step.target === payload.enemyId) match = true;
    if (type === "train" && step.kind === "train" && step.target === payload.stat) match = true;
    if (type === "rest" && step.kind === "rest") match = true;
    if (type === "collect" && step.kind === "collect" && itemCount(step.target) >= (step.qty || 1)) {
      removeItem(step.target, step.qty || 1);
      match = true;
    }
    if (match) advanceQuest(qid);
  }
}
function questTargetZone() {
  const ids = Object.keys(player.questProgress);
  const ordered = [...ids.filter(i => getQuestById(i)?.kind === "main"), ...ids.filter(i => getQuestById(i)?.kind !== "main")];
  for (const qid of ordered) {
    const step = currentStep(qid);
    if (!step) continue;
    if (step.kind === "talk") return CHARACTERS.find(c => c.id === step.target)?.zone;
    if (step.kind === "battle") return getEnemy(step.target)?.zone;
    if (step.kind === "train") return TRAINER_ZONE[step.target];
    if (step.kind === "collect") return step.target === "unsweetened_cookie" ? "france" : null;
    if (step.kind === "choice") { const ch = CHARACTERS.find(c => c.id === getQuestById(qid).giver); return ch?.zone; }
  }
  return null;
}
function relevantMarkerIds() {
  const s = new Set();
  for (const q of QUESTS) {
    if (player.completedQuests.includes(q.id)) continue;
    if (!player.questProgress[q.id]) { s.add(q.giver); continue; }
    const step = currentStep(q.id);
    if (step?.kind === "talk") s.add(step.target);
    if (step?.kind === "choice") s.add(q.giver);
    if (step?.kind === "train") s.add(TRAINERS[step.target]);
  }
  return s;
}
function refreshQuestMarkers() {
  const rel = relevantMarkerIds();
  for (const [id, m] of Object.entries(questMarkers)) {
    if (npcById[id]?.char?.emptyChair) { m.visible = rel.has(id); continue; }
    m.visible = rel.has(id);
  }
}

// ---------- UI refresh ----------
function refreshUI() {
  refreshDerived();
  $("#hp-fill").style.width = `${clamp((player.hp / player.maxHp) * 100, 0, 100)}%`;
  $("#hp-text").textContent = `${Math.ceil(player.hp)} / ${player.maxHp}`;
  $("#st-fill").style.width = `${clamp(((combat?.stamina ?? player.maxStamina) / player.maxStamina) * 100, 0, 100)}%`;
  $("#xp-fill").style.width = `${clamp((player.xp / xpNextFor()) * 100, 0, 100)}%`;
  $("#hud-level").textContent = `سطح ${player.level}`;
  $("#hud-currency").textContent = player.currency;
  $("#hud-location").textContent = `📍 ${ZONES[currentZone]?.name || ""}`;
  $("#hud-stats").textContent = `💪 ${player.strength} 🛡️ ${player.defense} 🧠 ${player.intellect} 🌅 ${player.faith}`;
  // tracker
  const ids = Object.keys(player.questProgress);
  const ordered = [...ids.filter(i => getQuestById(i)?.kind === "main"), ...ids.filter(i => getQuestById(i)?.kind !== "main")];
  if (ordered.length) {
    const main = ordered.slice(0, 2).map(qid => {
      const q = getQuestById(qid); const st = currentStep(qid);
      return `<b>${q.title}</b><br/><span style="color:#ffd98a">${st?.text || "—"}</span>`;
    }).join("<hr style='border-color:rgba(255,255,255,.12);margin:6px 0'/>");
    $("#quest-tracker-body").innerHTML = main;
  } else {
    $("#quest-tracker-body").textContent = "مأموریتی فعال نیست؛ به دنبال علامت ! طلایی بگرد.";
  }
  soulsMarker.visible = player.droppedSouls > 0 && !!player.droppedPos;
  if (player.droppedPos) soulsMarker.position.set(player.droppedPos.x, terrainHeight(player.droppedPos.x, player.droppedPos.z), player.droppedPos.z);
  refreshQuestMarkers();
  refreshWards();
}

// ---------- dialogue ----------
let dialogueOpen = false;
function openDialogue(speaker, textLines, actions = []) {
  mode = "dialogue"; dialogueOpen = true;
  $("#dlg-speaker").textContent = speaker;
  const textEl = $("#dlg-text");
  const full = Array.isArray(textLines) ? textLines.join("\n\n") : textLines;
  textEl.textContent = "";
  let i = 0;
  const typer = setInterval(() => {
    i += 3;
    textEl.textContent = full.slice(0, i);
    if (i >= full.length) clearInterval(typer);
  }, 12);
  const ch = $("#dlg-choices"); ch.innerHTML = "";
  const ac = $("#dlg-actions"); ac.innerHTML = "";
  for (const a of actions) {
    const b = document.createElement("button");
    b.textContent = a.label;
    if (a.cls) b.className = a.cls;
    b.onclick = () => { sfx.talk(); a.fn && a.fn(); };
    (a.choice ? ch : ac).appendChild(b);
  }
  $("#dialogue").classList.remove("hidden");
}
function closeDialogue() {
  dialogueOpen = false;
  $("#dialogue").classList.add("hidden");
  if (mode === "dialogue") mode = "explore";
}

const BOSS_REQUIREMENTS = {
  jesus_first: () => !!player.questProgress["main_first_boss"] || player.completedQuests.includes("main_first_boss"),
  hawking: () => !!player.questProgress["side_reza_shah_city"],
  ebi: () => !!player.questProgress["side_yaghmaei_guitar"],
  bach: () => true,
  omid_dana: () => (player.questProgress["main_rescue_prince"]?.stage ?? 0) >= 2 || player.completedQuests.includes("main_rescue_prince"),
  river_serpent: () => true,
};
const BOSS_HINTS = {
  jesus_first: "اول با دیو صحبت کن (کنار آتش‌بانی دهکده) تا در مبارزه کنارت باشد.",
  hawking: "اول با رضا شاه صحبت کن تا نقشهٔ شهر را بگیری.",
  ebi: "اول با کوروش یغمایی صحبت کن.",
  omid_dana: "دروازهٔ قلعه قفل است: اول با آرمین نوابی (ایران) و محسن نامجو (ژاپن) صحبت کن.",
};

function trainCost(stat) { return 40 + player[stat] * 25; }
function doTrain(stat) {
  const cost = trainCost(stat);
  if (player.currency < cost) { toast(`هزینهٔ آموزش ${cost} سکهٔ خاطره است.`); return; }
  if (player[stat] >= 20) { toast("این مهارت به سقف رسیده."); return; }
  player.currency -= cost;
  player[stat] += 1;
  const milestones = { "strength:8": "tesla_overcharge", "defense:12": "shield_wall", "intellect:12": "mind_bolt", "faith:12": "prayer_of_dawn" };
  const sk = milestones[`${stat}:${player[stat]}`];
  if (sk && !player.skills.includes(sk)) { player.skills.push(sk); toast(`✨ مهارت جدید: ${SKILLS[sk].name}`); }
  progressEvent("train", { stat });
  sfx.heal();
  toast("🏋️ آموزش کامل شد.");
  refreshUI(); saveGame();
}

function talkTo(entry) {
  const char = entry.char;
  sfx.talk();
  // start quests offered here
  for (const q of QUESTS) {
    if (player.completedQuests.includes(q.id) || player.questProgress[q.id]) continue;
    const first = q.steps[0];
    if (q.giver === char.id || (first?.kind === "talk" && first.target === char.id)) startQuest(q.id, true);
  }
  let extraNote = "";
  if (char.id === "mojtaba_khamenei") {
    const sites = player.counters.mojtabaSites || (player.counters.mojtabaSites = {});
    if (!sites[currentZone]) { sites[currentZone] = true; extraNote = `\n\n(صندلی خالی شمارهٔ ${Object.keys(sites).length} در ${ZONES[currentZone].name}... باز هم مجتبی نیست.)`; }
    else extraNote = "\n\n(باز هم صندلی خالی. مجتبی هیچ‌وقت این‌جا نیست.)";
  }
  const wasChoiceQuest = Object.keys(player.questProgress).find(qid => {
    const st = currentStep(qid);
    return st?.kind === "choice" && (getQuestById(qid).giver === char.id || char.id === "genghis_khan");
  });
  progressEvent("talk", { characterId: char.id });
  progressEvent("collect");

  const actions = [];
  // trainer
  if (char.trainer && TRAINER_ZONE[char.trainer] === currentZone) {
    const statNames = { strength: "قدرت (تسلا)", defense: "دفاع (نیوتن)", intellect: "هوش (انیشتین)", faith: "ایمان (زرتشت)", charisma: "کاریزما (امام علی)" };
    actions.push({ label: `🏋️ آموزش ${statNames[char.trainer]} — ${trainCost(char.trainer)} سکه`, cls: "train-btn", fn: () => doTrain(char.trainer) });
  }
  // genghis wake choice
  if (char.id === "genghis_khan") {
    actions.push({
      label: "😴 بگذار بخوابد", fn: () => { closeDialogue(); toast("چنگیز خواب ماند؛ تاریخ نفس کشید."); }
    });
    actions.push({
      label: "⚔️ بیدارش کن", cls: "boss-btn", fn: () => {
        if (world.warStage < 1) world.warStage = 1;
        recordDecision("bad");
        openDialogue("چنگیز خان", "چنگیز بیدار شد، گیج به تخت خالی‌اش نگاه کرد و در داستانِ Convergence شکست‌خورده از خواب درآمد. نیما از قبل برکنارش کرده بود؛ تاریخ مسیر دیگری رفت.", [{ label: "ادامه", fn: closeDialogue }]);
        saveGame(); refreshUI();
      }
    });
  }
  // boss
  if (char.bossId && !player.defeatedBosses.includes(char.bossId)) {
    const req = BOSS_REQUIREMENTS[char.bossId] ? BOSS_REQUIREMENTS[char.bossId]() : true;
    if (req) {
      const enemy = getEnemy(char.bossId);
      actions.push({ label: `⚔️ رویارویی با ${enemy.name}`, cls: "boss-btn", fn: () => { closeDialogue(); startCombat(char.bossId, entry); } });
    } else if (BOSS_HINTS[char.bossId]) {
      actions.push({ label: "🔒 چرا نمی‌شود؟", fn: () => toast(BOSS_HINTS[char.bossId], 5500) });
    }
  }
  if (char.id === "ali_daei") {
    actions.push({ label: "🛒 بازار علی دایی", fn: () => openModal("shop") });
  }

  // choice quests take over the dialogue
  const choiceQid = wasChoiceQuest || Object.keys(player.questProgress).find(qid => {
    const st = currentStep(qid);
    return st?.kind === "choice" && (getQuestById(qid).giver === char.id || char.id === "genghis_khan");
  });
  if (choiceQid) {
    const step = currentStep(choiceQid);
    const q = getQuestById(choiceQid);
    const speaker = choiceQid === "main_europe_war" ? "نیما شیرپور" : char.name;
    const choiceActions = (step.options || []).map(([oid, label]) => ({
      label, choice: true, fn: () => chooseOption(choiceQid, oid),
    }));
    openDialogue(speaker, `${q.id === "main_europe_war" ? "نیما: جنگ را شروع می‌کنم تا صلح را امضا کنم. تو چه موضعی می‌گیری؟\n\n" : ""}${step.text}${extraNote}`, choiceActions);
    refreshUI(); saveGame();
    return;
  }

  const defeatedLine = char.bossId && player.defeatedBosses.includes(char.bossId)
    ? `\n\n(${getEnemy(char.bossId).name} شکست خورده؛ این‌جا دیگر امن است.)` : "";
  const lines = [...char.dialogue];
  if (char.id === "genghis_khan") lines.push("(اگر بیدارش کنی در داستان می‌میرد؛ انتخاب با توست.)");
  openDialogue(char.name, lines.join("\n\n") + extraNote + defeatedLine, actions);
  refreshUI(); saveGame();
}

function chooseOption(qid, oid) {
  const prog = player.questProgress[qid];
  const step = currentStep(qid);
  if (!prog || !step || step.kind !== "choice") { closeDialogue(); return; }
  prog.choices[prog.stage] = oid;
  const q = getQuestById(qid);
  let resultText = "";
  if (qid === "main_europe_war") {
    const map = { support_europe: "europe", support_japan: "japan", work_for_peace: "peace", stay_neutral: "neutral" };
    player.faction = map[oid];
    world[map[oid]] = (world[map[oid]] || 0) + 2;
    if (map[oid] === "peace") { world.peace += 1; if (world.warStage === 4 || world.warStage === 5) world.warStage = 6; }
    if (map[oid] === "japan" && world.warStage < 2) world.warStage = 2;
    if (map[oid] === "europe") recordDecision("normal");
    resultText = `موضعت ثبت شد: ${{ europe: "اروپا", japan: "ژاپن", peace: "صلح", neutral: "بی‌طرفی" }[map[oid]]}. جهان بازی جوابش را می‌دهد.`;
    if (world.warStage >= 6) resultText += "\n\n🕊️ طرفین به مذاکره رسیدند؛ پیشنهاد قرارداد ممنوعیت سلاح هسته‌ای روی میز است.";
  } else if (qid === "side_trump_bet") {
    if (oid === "q_wall" || oid === "q_bigly") { player.currency += 60; resultText = "🎉 درست گفتی! +۶۰ سکهٔ خاطره (شرط‌بندی خیالی، بدون پول واقعی)."; }
    else { player.currency = Math.max(0, player.currency - 20); recordDecision("bad"); resultText = "😅 اشتباه بود! −۲۰ سکهٔ خاطره (فقط خیالی). ترامپ: «من بهترین حدس‌زنم، گفتم که!»"; }
  } else if (qid === "side_davinci_potions") {
    const r = Math.random();
    if (r < 0.5) { const h = Math.min(player.maxHp - player.hp, 50); player.hp += Math.max(0, h); resultText = `🧪 معجون اثر کرد: +${Math.max(0, h)} سلامت.`; }
    else if (r < 0.8) { player.currency += 40; resultText = "🧪 معجون به سکه تبدیل شد: +۴۰ سکه."; }
    else resultText = "🧪 معجون فقط بوی توت‌فرنگی می‌داد. داوینچی خندید.";
  } else if (qid === "side_make_him_laugh") {
    if (["joke_cat", "joke_dio", "joke_self"].includes(oid)) { grantAchievement("تقریباً خندید"); resultText = "گوشهٔ لبش لرزید... نزدیک بود! 😏"; }
    else resultText = "هنوز اخموست. شوخی بعدی را امتحان کن.";
  } else if (qid === "side_praise_contest") {
    const scores = { praise_poor: 1, praise_rhyme: 2, praise_poem: 3 };
    const sc = scores[oid] || 1;
    resultText = sc >= 2 ? "امام علی سر تکان داد: «ادب، برندهٔ اصلی است.» آفرین!" : "تلاشت زیبا بود؛ مدح را بیشتر تمرین کن. (کوروش متوجه شد...)" ;
    if (sc === 1) recordDecision("bad");
  } else if (qid === "side_zuckerberg_trust") {
    resultText = oid === "trust_him" ? "زاکربرگ سرنخ قلعه را داد... بعداً معلوم می‌شود اعتماد درست بوده یا نه." : "خودت بررسی کردی. گاهی بهترین اعتماد، اعتماد نکردن است.";
  }
  advanceQuest(qid);
  openDialogue(getQuestById("x")?.name || "—", resultText || "انتخاب ثبت شد.", [{ label: "ادامه", fn: closeDialogue }]);
  // fix speaker label for result
  $("#dlg-speaker").textContent = q.giver === "nima_shirpour" ? "نیما شیرپور" : (CHARACTERS.find(c => c.id === q.giver)?.name || "—");
  refreshUI(); saveGame();
}

// ---------- combat ----------
let combat = null;
let combatSource = null; // {enemyId, group, entry?, roamer?}
let savedCam = null;
let combatBusy = false;
let lungeAnim = null;
let enemyShakeT = 0;

function snapPlayer() {
  refreshDerived();
  return {
    level: player.level,
    stats: { strength: player.strength, defense: player.defense, intellect: player.intellect, faith: player.faith, charisma: player.charisma },
    skills: [...player.skills], hp: player.hp, maxHp: player.maxHp, maxStamina: player.maxStamina,
  };
}

function startCombat(enemyId, sourceEntry) {
  const def = getEnemy(enemyId);
  if (!def) return;
  // find mesh: roamer, npc entry group, or spawn a temporary boss mesh in front
  let group = null, roamer = null;
  if (sourceEntry && sourceEntry.def) { roamer = sourceEntry; group = sourceEntry.group; }
  else if (sourceEntry && sourceEntry.group) group = sourceEntry.group;
  else {
    const r = roamers.find(x => x.def.id === enemyId);
    if (r) { roamer = r; group = r.group; }
  }
  if (!group) {
    group = makeCreature(enemyId, 0x8c2f39);
    group.scale.multiplyScalar(def.kind === "enemy" ? 1.1 : 1.9);
    const px = player.pos.x, pz = player.pos.z;
    group.position.set(px + 6, terrainHeight(px + 6, pz - 4), pz - 4);
    scene.add(group);
  }
  combat = createCombat(snapPlayer(), enemyId, Math.random);
  originalPlayerHp = player.hp;
  combatSource = { enemyId, group, roamer: roamer || null, entry: sourceEntry && sourceEntry.char ? sourceEntry : null, tempMesh: !roamer && !(sourceEntry && sourceEntry.group) };
  savedCam = { yaw: camYaw, pitch: camPitch, dist: camDist };
  // face enemy
  const dx = group.position.x - player.pos.x, dz = group.position.z - player.pos.z;
  playerYaw = Math.atan2(dx, dz);
  camYaw = Math.atan2(-dx, -dz);
  camPitch = 0.32; camDist = def.kind === "enemy" ? 11 : 15;
  mode = "combat";
  $("#combat-ui").classList.remove("hidden");
  $("#dialogue").classList.add("hidden"); dialogueOpen = false;
  $("#combat-log").innerHTML = "";
  combatLog(`⚔️ مبارزه: ${def.name} — ${def.desc}`);
  if (combat.allyId === "dio") combatLog("🎸 دیو کنارت است و هورن می‌زند!");
  bossBanner(def.kind === "enemy" ? def.name : `⚔️ ${def.name}`);
  sfx.hit();
  updateCombatUI();
}
let originalPlayerHp = 0;

function combatLog(line) {
  const el = $("#combat-log");
  const d = document.createElement("div");
  d.textContent = line;
  el.appendChild(d);
  while (el.children.length > 40) el.firstChild.remove();
  el.scrollTop = el.scrollHeight;
}
function updateCombatUI(extraHint) {
  if (!combat) return;
  const enemy = combat.enemy;
  $("#combat-enemy-name").textContent = `${enemy.name} • سطح ${enemy.level}`;
  $("#enemy-hp-fill").style.width = `${clamp((combat.enemyHp / enemy.maxHp) * 100, 0, 100)}%`;
  $("#enemy-hp-text").textContent = `${Math.ceil(combat.enemyHp)} / ${enemy.maxHp}`;
  const phase = combat.phaseIndex >= 1 ? enemy.phases?.[combat.phaseIndex - 1] : null;
  $("#combat-phase").textContent = phase ? `🌑 ${phase.name}` : "";
  const intent = describeIntent(combat);
  $("#combat-intent").innerHTML = `👀 حرکت بعدی: <b>${intent.telegraph}</b>` +
    (intent.hint ? `<br/><span class="hint">🔍 ${intent.name} — ${intent.hint}</span>` : "") +
    (extraHint ? `<br/>${extraHint}` : "");
  $("#combat-submenu").classList.add("hidden");
  refreshUI();
}
function flashEnemy() {
  const g = combatSource?.group;
  if (!g) return;
  g.traverse(o => { if (o.isMesh && o.material && o.material.emissive) { o.material.emissive.setHex(0xaa1122); } });
  setTimeout(() => g.traverse(o => { if (o.isMesh && o.material && o.material.emissive && o.material.emissive.getHex() === 0xaa1122) o.material.emissive.setHex(0x000000); }), 220);
}
function lungePlayer() {
  if (!combatSource) return;
  const g = combatSource.group;
  const from = new THREE.Vector3(player.pos.x, playerMesh.group.position.y, player.pos.z);
  const dir = new THREE.Vector3(g.position.x - from.x, 0, g.position.z - from.z).normalize();
  const to = from.clone().add(dir.multiplyScalar(1.6));
  lungeAnim = { from, to, t: 0 };
}

async function doCombatAction(action, opts = {}) {
  if (!combat || combatBusy || mode !== "combat") return;
  combatBusy = true;
  document.querySelectorAll("#combat-actions button").forEach(b => b.disabled = true);
  try {
    const snap = snapPlayer();
    snap.hp = combat.playerHp;
    const res = resolveAction(combat, snap, action, opts);
    for (const line of res.lines) combatLog(line);
    if (action === "item" && opts.itemId) removeItem(opts.itemId, 1);
    // animations + floaters + sfx
    const enemyPos = combatSource.group.position.clone(); enemyPos.y += 3.4;
    const playerPos = playerMesh.group.position.clone(); playerPos.y += 3.2;
    if (res.playerDamage > 0) { lungePlayer(); flashEnemy(); enemyShakeT = 0.35; floater(`−${res.playerDamage}`, "dmg", enemyPos); sfx.hit(); }
    if (res.enemyDamage > 0) { floater(`−${res.enemyDamage}`, "hurt", playerPos); sfx.hurt(); shakeT = 0.3; }
    if (action === "item") { floater("❤️+", "heal", playerPos); sfx.heal(); }
    if (action === "skill") sfx.heal();
    player.hp = combat.playerHp;
    updateCombatUI();
    await new Promise(r => setTimeout(r, res.playerDamage || res.enemyDamage ? 420 : 180));
    if (combat.status !== "active") {
      endCombat();
    }
  } catch (e) {
    toast(`⚠️ ${e.message}`, 3200);
  } finally {
    combatBusy = false;
    document.querySelectorAll("#combat-actions button").forEach(b => b.disabled = false);
    refreshUI();
  }
}

function endCombat() {
  const status = combat.status;
  const def = combat.enemy;
  const src = combatSource;
  $("#combat-ui").classList.add("hidden");
  if (savedCam) { camYaw = savedCam.yaw; camPitch = savedCam.pitch; camDist = savedCam.dist; savedCam = null; }
  mode = "explore";
  if (status === "won" && combat.reward) {
    const rw = combat.reward;
    const ups = applyXp(rw.xp);
    player.currency += rw.currency;
    const gotItems = [];
    for (const it of rw.items) { if (ITEMS[it]) { addItem(it); gotItems.push(ITEMS[it].name); } }
    if (def.kind !== "enemy" && !player.defeatedBosses.includes(def.id)) player.defeatedBosses.push(def.id);
    if (def.kind === "enemy" && !player.defeatedBosses.includes(def.id)) { /* regular kills not boss list */ }
    combatLog(`🎁 +${rw.xp} XP، +${rw.currency} سکه${gotItems.length ? "، آیتم: " + gotItems.join("، ") : ""}${ups ? `\n⬆️ سطح ${player.level}` : ""}`);
    toast(`🏆 ${def.name} شکست خورد!<br/>+${rw.xp} XP • +${rw.currency} سکه${gotItems.length ? `<br/>🎁 ${gotItems.join("، ")}` : ""}${ups ? `<br/>⬆️ سطح ${player.level}` : ""}`, 5600);
    sfx.win();
    if (def.kind !== "enemy") bossBanner("🏆 پیروزی!");
    progressEvent("battle", { enemyId: def.id });
    progressEvent("collect");
    // mailbox: letter from serpent also drops (already in rewards if rolled)
    if (src.roamer) {
      scene.remove(src.roamer.group);
      const idx = roamers.indexOf(src.roamer);
      if (idx >= 0) roamers.splice(idx, 1);
      respawns.push({ enemyId: def.id, zone: def.zone, at: performance.now() + 45000 });
    }
    if (src.tempMesh) scene.remove(src.group);
    if (src.entry) src.entry.char.defeatedLine = true;
    combat = null; combatSource = null;
  } else if (status === "lost") {
    player.droppedSouls = player.currency;
    player.droppedPos = { x: player.pos.x, z: player.pos.z };
    player.currency = 0;
    const bz = player.bonfireZone;
    const bp = bonfirePos[bz] || { x: ZONES.persia.x, z: ZONES.persia.z };
    player.pos = { x: bp.x + 3, z: bp.z + 3 };
    refreshDerived();
    player.hp = player.maxHp;
    syncPlayerMesh(0);
    toast(`💀 در آتش‌بانیِ ${ZONES[bz].name} بیدار شدی.<br/>${player.droppedSouls} سکهٔ خاطره در محل مرگ افتاده؛ برگرد و از نزدیک بردار (E).`, 6500);
    sfx.lose();
    if (src.tempMesh) scene.remove(src.group);
    if (src.roamer) { src.roamer.group.position.set(src.roamer.home.x, terrainHeight(src.roamer.home.x, src.roamer.home.z), src.roamer.home.z); }
    combat = null; combatSource = null;
  } else if (status === "fled") {
    player.hp = Math.max(1, combat.playerHp);
    toast("🏃 از مبارزه بیرون آمدی.", 2600);
    if (src.roamer) { src.roamer.group.position.set(src.roamer.home.x, terrainHeight(src.roamer.home.x, src.roamer.home.z), src.roamer.home.z); }
    if (src.tempMesh) scene.remove(src.group);
    combat = null; combatSource = null;
  }
  refreshUI(); saveGame();
}

function showVictory() {
  $("#victory-stats").textContent = `سطح ${player.level} • ماموریت‌های کامل: ${player.completedQuests.length} • سکه: ${player.currency} • باس‌های شکست‌خورده: ${player.defeatedBosses.length}`;
  $("#victory-screen").classList.remove("hidden");
  sfx.win();
}
$("#btn-continue-free").addEventListener("click", () => { $("#victory-screen").classList.add("hidden"); saveGame(); });

// combat action buttons
document.querySelectorAll("#combat-actions button").forEach(btn => {
  btn.addEventListener("click", () => {
    const a = btn.dataset.action;
    if (a === "skillmenu") { openSkillMenu(); return; }
    doCombatAction(a);
  });
});
function openSkillMenu() {
  const sub = $("#combat-submenu");
  sub.innerHTML = "";
  sub.classList.remove("hidden");
  for (const sid of player.skills) {
    const def = SKILLS[sid]; if (!def) continue;
    const b = document.createElement("button");
    b.textContent = `${def.name} (${def.cost} استقامت) — ${def.desc}`;
    b.onclick = () => doCombatAction("skill", { skillId: sid });
    sub.appendChild(b);
  }
  for (const [iid, qty] of Object.entries(player.inventory)) {
    const it = ITEMS[iid];
    if (it?.kind === "consumable") {
      const b = document.createElement("button");
      b.textContent = `🧃 ${it.name} ×${qty} (+${it.heal} سلامت)`;
      b.onclick = () => doCombatAction("item", { itemId: iid, itemHeal: it.heal });
      sub.appendChild(b);
    }
  }
  const back = document.createElement("button");
  back.textContent = "↩️ بازگشت";
  back.onclick = () => sub.classList.add("hidden");
  sub.appendChild(back);
}

// ---------- modals ----------
function openModal(kind) {
  const body = $("#modal-body");
  const title = $("#modal-title");
  if (kind === "journal") {
    title.textContent = "📜 دفتر ماموریت‌ها";
    let html = "";
    for (const q of QUESTS) {
      const done = player.completedQuests.includes(q.id);
      const active = !!player.questProgress[q.id];
      if (!done && !active) continue;
      const st = active ? currentStep(q.id) : null;
      html += `<div class="q-item ${done ? "q-done" : "q-active"}"><b>${q.title}</b> (${q.kind === "main" ? "اصلی" : "فرعی"})<br/><span style="color:#cfc4a8">${q.desc}</span>${st ? `<br/>▶️ ${st.text}` : ""}</div>`;
    }
    if (!html) html = "فعلاً ماموریتی نداری. با آدم‌های علامت‌دار (!) صحبت کن.";
    body.innerHTML = html + `<hr style="border-color:rgba(255,255,255,.15);margin:12px 0"/><div style="color:#9ad97a">✅ کامل شده: ${player.completedQuests.length}</div>`;
  } else if (kind === "inventory" || kind === "shop") {
    title.textContent = kind === "shop" ? "🛒 بازار — همه قیمت‌ها سکهٔ خاطره‌اند (خیالی)" : "🎒 کوله‌پشتی";
    let html = `<div>🪙 سکهٔ خاطره: <b>${player.currency}</b></div>`;
    if (kind === "inventory") {
      const entries = Object.entries(player.inventory);
      html += entries.length ? entries.map(([id, qty]) => {
        const it = ITEMS[id];
        return `<div class="inv-row"><span>${it.name} ×${qty}</span><span>${it.kind === "consumable" ? `<button data-use="${id}">استفاده (+${it.heal})</button>` : ""}${it.price ? `<button data-sell="${id}">فروش ${Math.floor(it.price / 2)}</button>` : ""}</span></div>`;
      }).join("") : "<p>کوله خالی است.</p>";
      if (player.droppedSouls > 0) html += `<p style="color:#aef27a">💸 ${player.droppedSouls} سکهٔ افتاده در نقشه منتظر است؛ نزدیک نشان سبز برو و E بزن.</p>`;
    }
    html += `<h3 style="margin:12px 0 6px;color:#ffd98a">خرید</h3>` + Object.entries(ITEMS).filter(([, it]) => it.price > 0).map(([id, it]) =>
      `<div class="inv-row"><span>${it.name} — ${it.price} سکه</span><button data-buy="${id}">خرید</button></div>`).join("");
    body.innerHTML = html;
    body.querySelectorAll("[data-use]").forEach(b => b.onclick = () => {
      const id = b.dataset.use;
      if (removeItem(id)) { player.hp = Math.min(player.maxHp, player.hp + ITEMS[id].heal); sfx.heal(); toast(`🧃 ${ITEMS[id].name} مصرف شد.`); openModal("inventory"); refreshUI(); saveGame(); }
    });
    body.querySelectorAll("[data-sell]").forEach(b => b.onclick = () => {
      const id = b.dataset.sell;
      if (removeItem(id)) { player.currency += Math.floor(ITEMS[id].price / 2); openModal(kind); refreshUI(); saveGame(); }
    });
    body.querySelectorAll("[data-buy]").forEach(b => b.onclick = () => {
      const id = b.dataset.buy; const it = ITEMS[id];
      if (player.currency < it.price) { toast("سکهٔ خاطره کافی نیست."); return; }
      player.currency -= it.price; addItem(id); toast(`خریدی: ${it.name}`); openModal(kind); refreshUI(); saveGame();
    });
  } else if (kind === "map") {
    title.textContent = "🗺️ نقشهٔ قارهٔ Convergence";
    body.innerHTML = `<canvas id="big-map" width="580" height="430" style="width:100%;border-radius:12px;border:1px solid #c9a227;background:#0a0e24"></canvas><div id="map-zone-list"></div>`;
    drawMap($("#big-map").getContext("2d"), 580, 430, true);
    const list = $("#map-zone-list");
    for (const [id, zn] of Object.entries(ZONES)) {
      const visited = id === player.bonfireZone || (player.visitedZones || []).includes(id);
      const row = document.createElement("div");
      row.className = "big-map-zone";
      row.innerHTML = `<span>${zn.name} <small style="color:#8a84a8">${zn.en}</small> — ${zn.desc}</span>`;
      if (visited && id !== currentZone) {
        const b = document.createElement("button");
        b.textContent = "🔥 سفر با آتش‌بانی";
        b.onclick = () => {
          const bp = bonfirePos[id];
          player.pos = { x: bp.x + 3, z: bp.z + 3 };
          player.bonfireZone = id;
          closeModal();
          toast(`🔥 به ${zn.name} سفر کردی. ${zn.music ? "🎵 " + zn.music : ""}`, 3800);
          syncPlayerMesh(0); refreshUI(); saveGame();
        };
        row.appendChild(b);
      }
      list.appendChild(row);
    }
  } else if (kind === "help") {
    title.textContent = "🎮 راهنمای بازی";
    body.innerHTML = `
      <p><b>حرکت:</b> WASD یا جوی‌استیک موبایل • <b>دوربین:</b> کشیدن موس/انگشت روی صفحه • <b>زوم:</b> چرخ موس</p>
      <p><b>دویدن:</b> Shift • <b>پریدن:</b> Space • <b>تعامل:</b> E (صحبت، آتش‌بانی، برداشتن سکه)</p>
      <p><b>مبارزه نوبتی:</b> حرکت بعدی دشمن را بخوان: ضربهٔ سنگین=جاخالی، تند=دفاع، فریب=اول «بررسی دشمن». استقامت را مدیریت کن. باس‌ها فاز دارند!</p>
      <p><b>مرگ:</b> سکه‌هایت همان‌جا می‌افتد؛ از آتش‌بانی زنده می‌شوی، برگرد و برشان دار.</p>
      <p><b>هدف اصلی:</b> ماموریت‌های خط اصلی را در دفتر (📜) دنبال کن: هیچکس ← باس اول ← موسی و دریای اروپا ← جنگ نیما ← نجات شاهزاده از امید دانا.</p>`;
  }
  $("#modal").classList.remove("hidden");
}
function closeModal() { $("#modal").classList.add("hidden"); }
$("#modal-close").addEventListener("click", closeModal);
$("#modal").addEventListener("click", (e) => { if (e.target.id === "modal") closeModal(); });
$("#btn-journal").addEventListener("click", () => openModal("journal"));
$("#btn-inventory").addEventListener("click", () => openModal("inventory"));
$("#btn-map").addEventListener("click", () => openModal("map"));
$("#btn-help").addEventListener("click", () => openModal("help"));
$("#btn-sound").addEventListener("click", (e) => { muted = !muted; e.currentTarget.textContent = muted ? "🔇" : "🔊"; });
$("#dlg-close").addEventListener("click", closeDialogue);

// ---------- map drawing ----------
function drawMap(g, W, H, big = false) {
  const toX = (x) => ((x + 215) / 430) * W;
  const toY = (z) => ((z + 215) / 430) * H;
  g.clearRect(0, 0, W, H);
  g.fillStyle = "#123a5e";
  g.fillRect(0, 0, W, H);
  g.beginPath(); g.arc(toX(0), toY(-10), W * 0.47, 0, Math.PI * 2);
  g.fillStyle = "#274a34"; g.fill(); g.strokeStyle = "#c9a227"; g.stroke();
  const targetZ = questTargetZone();
  const t = performance.now() / 300;
  for (const [id, zn] of Object.entries(ZONES)) {
    const x = toX(zn.x), y = toY(zn.z);
    const r = big ? zn.r * (W / 430) : 7;
    if (big) {
      g.beginPath(); g.arc(x, y, Math.max(14, r), 0, Math.PI * 2);
      g.fillStyle = "rgba(255,217,138,.16)"; g.fill();
      g.fillStyle = "#ffd98a"; g.font = "bold 13px Tahoma"; g.textAlign = "center";
      g.fillText(zn.name, x, y - 6);
    } else {
      g.beginPath(); g.arc(x, y, 4, 0, Math.PI * 2);
      g.fillStyle = isZoneLocked(id) ? "#777" : "#ffd98a"; g.fill();
    }
    if (targetZ === id) {
      g.beginPath(); g.arc(x, y, (big ? 18 : 9) + Math.sin(t) * 3, 0, Math.PI * 2);
      g.strokeStyle = "#ffdf5e"; g.lineWidth = 2.5; g.stroke();
    }
  }
  // player arrow
  const px = toX(player.pos.x), py = toY(player.pos.z);
  g.save(); g.translate(px, py); g.rotate(-camYaw);
  g.fillStyle = "#7aff8a";
  g.beginPath(); g.moveTo(0, -8); g.lineTo(5, 6); g.lineTo(-5, 6); g.closePath(); g.fill();
  g.restore();
  if (player.droppedSouls > 0 && player.droppedPos) {
    g.fillStyle = "#aef27a"; g.beginPath();
    g.arc(toX(player.droppedPos.x), toY(player.droppedPos.z), 5, 0, Math.PI * 2); g.fill();
  }
}

// ---------- movement / camera / input ----------
let camYaw = Math.PI, camPitch = 0.34, camDist = 11;
let playerYaw = Math.PI;
let jumpY = 0, jumpV = 0;
let walkPhase = 0;
let shakeT = 0;
const keys = new Set();
let joyVec = { x: 0, y: 0 };
let visitedSet = new Set();

function syncPlayerMesh(dt = 0) {
  const y = terrainHeight(player.pos.x, player.pos.z);
  playerMesh.group.position.set(player.pos.x, y + jumpY, player.pos.z);
  playerMesh.group.rotation.y = playerYaw;
}

let dragging = false, lastPX = 0, lastPY = 0;
renderer.domElement.addEventListener("pointerdown", (e) => { dragging = true; lastPX = e.clientX; lastPY = e.clientY; });
window.addEventListener("pointermove", (e) => {
  if (!dragging || mode === "combat") return;
  const dx = e.clientX - lastPX, dy = e.clientY - lastPY;
  lastPX = e.clientX; lastPY = e.clientY;
  camYaw -= dx * 0.005;
  camPitch = clamp(camPitch + dy * 0.003, 0.05, 1.25);
});
window.addEventListener("pointerup", () => dragging = false);
renderer.domElement.addEventListener("wheel", (e) => { if (mode !== "combat") camDist = clamp(camDist + e.deltaY * 0.02, 6, 24); }, { passive: true });
renderer.domElement.addEventListener("contextmenu", e => e.preventDefault());

window.addEventListener("keydown", (e) => {
  keys.add(e.code);
  if (e.code === "KeyE") tryInteract();
  if (e.code === "Space") e.preventDefault();
});
window.addEventListener("keyup", (e) => keys.delete(e.code));

function interactTarget() {
  // dropped souls first
  if (player.droppedSouls > 0 && player.droppedPos) {
    const d = Math.hypot(player.pos.x - player.droppedPos.x, player.pos.z - player.droppedPos.z);
    if (d < 4) return { kind: "souls" };
  }
  let best = null, bd = 1e9;
  for (const it of interactables) {
    const d = Math.hypot(player.pos.x - it.x, player.pos.z - it.z);
    if (d < it.radius && d < bd) { bd = d; best = it; }
  }
  // roaming enemy close by takes prompt priority for duel
  let enemyBest = null, ed = 3.6;
  for (const r of roamers) {
    const d = Math.hypot(player.pos.x - r.group.position.x, player.pos.z - r.group.position.z);
    if (d < ed) { ed = d; enemyBest = r; }
  }
  if (enemyBest && (!best || best.kind === "bonfire")) return { kind: "enemy", roamer: enemyBest };
  return best;
}
function promptText(it) {
  if (!it) return "";
  if (it.kind === "souls") return `برداشتن ${player.droppedSouls} سکهٔ خاطره`;
  if (it.kind === "enemy") return `مبارزه با ${it.roamer.def.name}`;
  if (it.kind === "bonfire") return `استراحت در آتش‌بانی ${ZONES[it.zoneId].name}`;
  if (it.kind === "npc") {
    const c = it.char;
    if (c.bossId && !player.defeatedBosses.includes(c.bossId)) return `رویارویی با ${c.name}`;
    if (c.trainer && TRAINER_ZONE[c.trainer] === currentZone) return `صحبت و آموزش با ${c.name}`;
    return `صحبت با ${c.name}`;
  }
  return "تعامل";
}
function tryInteract() {
  if (mode !== "explore") return;
  const it = interactTarget();
  if (!it) return;
  if (it.kind === "souls") {
    const amt = player.droppedSouls;
    player.currency += amt;
    player.droppedSouls = 0; player.droppedPos = null;
    toast(`💸 ${amt} سکهٔ خاطره را پس گرفتی!`, 3600);
    sfx.heal(); refreshUI(); saveGame();
    return;
  }
  if (it.kind === "enemy") { startCombat(it.roamer.def.id, it.roamer); return; }
  if (it.kind === "bonfire") { restAtBonfire(it.zoneId); return; }
  if (it.kind === "npc") { talkTo(it); return; }
}
$("#btn-touch-interact").addEventListener("click", tryInteract);
$("#btn-touch-jump").addEventListener("click", () => { if (jumpY === 0) jumpV = 8.5; });

// joystick
const joyBase = $("#joystick"), joyKnob = $("#joy-knob");
let joyActive = false;
function joyHandle(e) {
  const r = joyBase.getBoundingClientRect();
  const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
  let dx = (e.clientX - cx) / (r.width / 2), dy = (e.clientY - cy) / (r.height / 2);
  const len = Math.hypot(dx, dy);
  if (len > 1) { dx /= len; dy /= len; }
  joyVec = { x: dx, y: dy };
  joyKnob.style.transform = `translate(${-dx * 34}px, ${-dy * 34}px)`;
}
joyBase.addEventListener("pointerdown", (e) => { joyActive = true; joyBase.setPointerCapture(e.pointerId); joyHandle(e); });
joyBase.addEventListener("pointermove", (e) => { if (joyActive) joyHandle(e); });
joyBase.addEventListener("pointerup", () => { joyActive = false; joyVec = { x: 0, y: 0 }; joyKnob.style.transform = ""; });

function restAtBonfire(zoneId) {
  player.bonfireZone = zoneId;
  player.hp = player.maxHp;
  player.counters.rests = (player.counters.rests || 0) + 1;
  progressEvent("rest");
  sfx.heal();
  toast(`🔥 در آتش‌بانیِ ${ZONES[zoneId].name} استراحت کردی. سلامت کامل شد.<br/><span style="font-size:12px">🌍 جنگ اروپا/ژاپن — مرحلهٔ ${world.warStage}: جهان بی‌صدا جلو می‌رود...</span>`, 4500);
  // ambient history: every 25 rests worldwide, war creaks forward (never past stalemate alone)
  if (player.counters.rests % 5 === 0 && world.warStage < 4) {
    world.warStage += 1;
    toast(`🌍 تاریخ جلو رفت: جنگ اروپا/ژاپن به مرحلهٔ ${world.warStage} رسید.`, 5000);
  }
  refreshUI(); saveGame();
}

function updateMovement(dt) {
  if (mode !== "explore") return;
  let ix = 0, iz = 0;
  if (keys.has("KeyW") || keys.has("ArrowUp")) iz -= 1;
  if (keys.has("KeyS") || keys.has("ArrowDown")) iz += 1;
  if (keys.has("KeyA") || keys.has("ArrowLeft")) ix -= 1;
  if (keys.has("KeyD") || keys.has("ArrowRight")) ix += 1;
  ix += joyVec.x; iz += joyVec.y;
  const len = Math.hypot(ix, iz);
  const running = keys.has("ShiftLeft") || keys.has("ShiftRight");
  const speed = running ? 15 : 9;
  if (len > 0.05) {
    const nx = ix / Math.max(1, len), nz = iz / Math.max(1, len);
    // camera-relative: forward on screen is -Z of camera yaw
    const sin = Math.sin(camYaw), cos = Math.cos(camYaw);
    // camera offset dir = (sinYaw, cosYaw); forward (away from camera) = -(sinYaw, cosYaw)
    const fwdX = -sin, fwdZ = -cos;
    const rightX = cos, rightZ = -sin;
    const vx = rightX * nx + fwdX * (-nz);
    const vz = rightZ * nx + fwdZ * (-nz);
    const vl = Math.hypot(vx, vz) || 1;
    const prevX = player.pos.x, prevZ = player.pos.z;
    let newX = prevX + (vx / vl) * speed * dt * Math.min(1, len);
    let newZ = prevZ + (vz / vl) * speed * dt * Math.min(1, len);
    // island bounds + deep water
    const distC = Math.hypot(newX, newZ + 10);
    if (distC > 208) { newX = prevX; newZ = prevZ; }
    if (terrainHeight(newX, newZ) < -0.35) { newX = prevX; newZ = prevZ; }
    // locked zone circles
    for (const [zid, zn] of Object.entries(ZONES)) {
      if (!isZoneLocked(zid)) continue;
      const wasIn = Math.hypot(prevX - zn.x, prevZ - zn.z) < zn.r;
      const nowIn = Math.hypot(newX - zn.x, newZ - zn.z) < zn.r;
      if (nowIn && !wasIn) {
        newX = prevX; newZ = prevZ;
        throttledLockToast(zid);
        break;
      }
    }
    // Omid castle circle
    {
      const ready = (player.questProgress["main_rescue_prince"]?.stage ?? 0) >= 2 || player.completedQuests.includes("main_rescue_prince") || player.defeatedBosses.includes("omid_dana");
      if (!ready) {
        const wasIn = Math.hypot(prevX - OMID_CASTLE.x, prevZ - OMID_CASTLE.z) < 24;
        const nowIn = Math.hypot(newX - OMID_CASTLE.x, newZ - OMID_CASTLE.z) < 24;
        if (nowIn && !wasIn) {
          newX = prevX; newZ = prevZ;
          throttledLockToast("omid_castle");
        }
      }
    }
    player.pos.x = newX; player.pos.z = newZ;
    playerYaw = angleLerp(playerYaw, Math.atan2(vx, vz), Math.min(1, dt * 12));
    walkPhase += dt * (running ? 13 : 9);
    const swing = Math.sin(walkPhase) * 0.75;
    playerMesh.legL.rotation.x = swing;
    playerMesh.legR.rotation.x = -swing;
    playerMesh.armL.rotation.x = -swing * 0.8;
    playerMesh.armR.rotation.x = swing * 0.55;
    playerMesh.group.position.y = terrainHeight(newX, newZ) + jumpY + Math.abs(Math.sin(walkPhase)) * 0.08;
  } else {
    playerMesh.legL.rotation.x *= 0.8; playerMesh.legR.rotation.x *= 0.8;
    playerMesh.armL.rotation.x *= 0.8; playerMesh.armR.rotation.x *= 0.8;
  }
  // jump physics
  if (keys.has("Space") && jumpY === 0) jumpV = 8.5;
  if (jumpY > 0 || jumpV > 0) {
    jumpY += jumpV * dt;
    jumpV -= 26 * dt;
    if (jumpY <= 0) { jumpY = 0; jumpV = 0; }
  }
  const bobY = len > 0.05 ? Math.abs(Math.sin(walkPhase)) * 0.08 : 0;
  playerMesh.group.position.set(player.pos.x, terrainHeight(player.pos.x, player.pos.z) + jumpY + bobY, player.pos.z);
  playerMesh.group.rotation.y = playerYaw;
}
let lastLockToast = 0;
function throttledLockToast(zid) {
  const now = performance.now();
  if (now - lastLockToast < 3500) return;
  lastLockToast = now;
  if (zid === "omid_castle") toast("🔒 دروازهٔ قلعهٔ امید دانا قفل است: اول با آرمین (ایران) و نامجو (ژاپن) صحبت کن تا راز قلعه را بفهمی.", 5200);
  else toast(lockReason(zid), 5200);
  sfx.hurt();
}

function detectZone() {
  let best = currentZone, bd = 1e9;
  for (const [id, zn] of Object.entries(ZONES)) {
    const d = Math.hypot(player.pos.x - zn.x, player.pos.z - zn.z);
    if (d < bd) { bd = d; best = id; }
  }
  if (best !== currentZone) {
    currentZone = best;
    visitedSet.add(best);
    player.visitedZones = [...visitedSet];
    const zn = ZONES[best];
    toast(`📍 به ${zn.name} رسیدی<br/><span style="font-size:12px">${zn.desc}</span>${zn.music ? `<br/><span style="font-size:12px;color:#cfc4a8">🎵 ${zn.music}</span>` : ""}`, 4600);
    sfx.quest();
    refreshUI(); saveGame();
  }
}

function updateRoamers(dt, t) {
  for (const r of roamers) {
    const g = r.group;
    const dx = player.pos.x - g.position.x, dz = player.pos.z - g.position.z;
    const distP = Math.hypot(dx, dz);
    let moving = false;
    if (mode === "explore" && distP < 20 && distP > 2.4) {
      const vx = dx / distP, vz = dz / distP;
      g.position.x += vx * 3.4 * dt; g.position.z += vz * 3.4 * dt;
      g.rotation.y = Math.atan2(dx, dz);
      moving = true;
    } else {
      r.waitT -= dt;
      if (!r.target || r.waitT <= 0) {
        const a = Math.random() * Math.PI * 2, d = 3 + Math.random() * 7;
        r.target = { x: r.home.x + Math.cos(a) * d, z: r.home.z + Math.sin(a) * d };
        r.waitT = 2 + Math.random() * 3;
      }
      const tx = r.target.x - g.position.x, tz = r.target.z - g.position.z;
      const tl = Math.hypot(tx, tz);
      if (tl > 0.5 && mode === "explore") {
        g.position.x += (tx / tl) * 1.3 * dt; g.position.z += (tz / tl) * 1.3 * dt;
        g.rotation.y = Math.atan2(tx, tz);
        moving = true;
      }
    }
    g.position.y = terrainHeight(g.position.x, g.position.z) + (moving ? Math.abs(Math.sin(t * 7 + g.position.x)) * 0.12 : Math.sin(t * 2 + g.position.x) * 0.04);
  }
  // respawns
  const now = performance.now();
  for (let i = respawns.length - 1; i >= 0; i--) {
    if (now >= respawns[i].at) {
      const { enemyId, zone } = respawns[i];
      const zn = ZONES[zone];
      spawnRoamer(enemyId, zone, (Math.random() - 0.5) * 20, (Math.random() - 0.5) * 20);
      respawns.splice(i, 1);
    }
  }
}

function updateCamera(dt, t) {
  let targetPos;
  if (mode === "title") {
    const a = t * 0.08;
    const cx = ZONES.persia.x + Math.cos(a) * 34;
    const cz = ZONES.persia.z + Math.sin(a) * 34;
    camera.position.set(cx, terrainHeight(cx, cz) + 12, cz);
    camera.lookAt(ZONES.persia.x, terrainHeight(ZONES.persia.x, ZONES.persia.z) + 4, ZONES.persia.z);
    return;
  }
  const target = new THREE.Vector3(player.pos.x, terrainHeight(player.pos.x, player.pos.z) + jumpY + 2.2, player.pos.z);
  if (mode === "combat" && combatSource) {
    const ep = combatSource.group.position;
    const mid = new THREE.Vector3((player.pos.x + ep.x) / 2, target.y + 1, (player.pos.z + ep.z) / 2);
    const dir = new THREE.Vector3(ep.x - player.pos.x, 0, ep.z - player.pos.z).normalize();
    const side = new THREE.Vector3(-dir.z, 0, dir.x);
    const dist = combat.enemy.kind === "enemy" ? 13 : 19;
    const desired = mid.clone().add(dir.clone().multiplyScalar(-dist * 0.55)).add(side.multiplyScalar(dist * 0.55));
    desired.y = mid.y + 5;
    camera.position.lerp(desired, Math.min(1, dt * 3.2));
    camera.lookAt(mid.x, mid.y + 1.2, mid.z);
    return;
  }
  const cx = player.pos.x + Math.sin(camYaw) * Math.cos(camPitch) * camDist;
  const cz = player.pos.z + Math.cos(camYaw) * Math.cos(camPitch) * camDist;
  let cy = terrainHeight(player.pos.x, player.pos.z) + jumpY + 2.2 + Math.sin(camPitch) * camDist;
  cy = Math.max(cy, terrainHeight(cx, cz) + 1.6);
  camera.position.lerp(new THREE.Vector3(cx, cy, cz), Math.min(1, dt * 10));
  if (shakeT > 0) {
    shakeT -= dt;
    camera.position.x += (Math.random() - 0.5) * 0.5;
    camera.position.y += (Math.random() - 0.5) * 0.5;
  }
  camera.lookAt(target.x, target.y + 0.6, target.z);
}

// ---------- main loop ----------
const clock = new THREE.Clock();
let minimapT = 0;
let saveT = 0;
function animate() {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.05);
  const t = clock.elapsedTime;

  if (mode === "explore" || mode === "dialogue") {
    if (mode === "explore") updateMovement(dt);
    detectZone();
    // prompt
    const it = mode === "explore" ? interactTarget() : null;
    const prompt = $("#interact-prompt");
    if (it) { prompt.classList.remove("hidden"); $("#interact-text").textContent = promptText(it); }
    else prompt.classList.add("hidden");
    // lunge animation finish
    if (lungeAnim) {
      lungeAnim.t += dt * 3;
      const k = Math.sin(Math.min(1, lungeAnim.t) * Math.PI);
      playerMesh.group.position.lerpVectors(lungeAnim.from, lungeAnim.to, k);
      if (lungeAnim.t >= 1) { lungeAnim = null; syncPlayerMesh(0); }
    }
  }
  if (mode === "combat" && combatSource) {
    // face each other, idle menace bob
    const ep = combatSource.group.position;
    combatSource.group.rotation.y = Math.atan2(player.pos.x - ep.x, player.pos.z - ep.z);
    playerMesh.group.rotation.y = playerYaw;
    if (enemyShakeT > 0) {
      enemyShakeT -= dt;
      combatSource.group.position.x += (Math.random() - 0.5) * 0.18;
    }
    if (lungeAnim) {
      lungeAnim.t += dt * 3;
      const k = Math.sin(Math.min(1, lungeAnim.t) * Math.PI);
      playerMesh.group.position.lerpVectors(lungeAnim.from, lungeAnim.to, k);
      if (lungeAnim.t >= 1) { lungeAnim = null; syncPlayerMesh(0); }
    }
    // player idle breathing
    playerMesh.armR.rotation.x = Math.sin(t * 2) * 0.08;
  }

  updateRoamers(dt, t);
  // bonfire flames flicker
  for (const f of built.flickers) {
    if (f.emissiveIntensity !== undefined) f.emissiveIntensity = 1.6 + Math.sin(t * 11 + f.id) * 0.5 + Math.random() * 0.2;
  }
  for (const c of built.clouds) {
    c.position.x += dt * 1.2;
    if (c.position.x > 280) c.position.x = -280;
  }
  built.water.position.y = 0.12 + Math.sin(t * 0.7) * 0.05;
  for (const g of Object.values(wardGroups)) {
    if (g.visible) g.children.forEach((m, i) => { m.position.y += Math.sin(t * 2 + i) * 0.002; });
  }
  soulsBall.position.y = 1.5 + Math.sin(t * 3) * 0.3;
  // quest markers pulse
  for (const m of Object.values(questMarkers)) if (m.visible) m.position.y += Math.sin(t * 4) * 0.003;
  // NPC idle sway
  for (const e of Object.values(npcById)) {
    if (e.char.sleeping || e.char.emptyChair) continue;
    e.group.rotation.y += Math.sin(t * 0.7 + e.x) * 0.0006;
  }

  updateCamera(dt, t);

  // shadow light follows player
  const pp = playerMesh.group.position;
  moonLight.position.set(pp.x - 70, pp.y + 110, pp.z - 45);
  moonLight.target.position.set(pp.x, pp.y, pp.z);
  moonLight.target.updateMatrixWorld();

  minimapT -= dt;
  if (minimapT <= 0 && mode !== "title") {
    minimapT = 0.2;
    drawMap($("#minimap").getContext("2d"), 156, 156, false);
  }
  saveT -= dt;
  if (saveT <= 0 && mode === "explore") { saveT = 6; saveGame(); }

  renderer.render(scene, camera);
}

window.addEventListener("resize", () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
});
window.addEventListener("beforeunload", saveGame);

// ---------- start ----------
function applyLoadedPlayer() {
  refreshDerived();
  visitedSet = new Set(player.visitedZones || ["persia"]);
  currentZone = nearestZoneId(player.pos.x, player.pos.z);
  playerYaw = Math.PI;
  syncPlayerMesh(0);
  refreshUI();
}
function nearestZoneId(x, z) {
  let best = "persia", bd = 1e9;
  for (const [id, zn] of Object.entries(ZONES)) { const d = Math.hypot(x - zn.x, z - zn.z); if (d < bd) { bd = d; best = id; } }
  return best;
}

function startGame(fresh) {
  if (!fresh) loadGame();
  if (fresh) {
    try { localStorage.removeItem(SAVE_KEY); } catch {}
    player = defaultPlayer();
    world = { warStage: 0, europe: 0, japan: 0, peace: 0, neutral: 0 };
    victoryShown = false;
    // clear dead roamers are rebuilt next load; current scene roamers stay as-is
  }
  $("#title-screen").classList.add("hidden");
  $("#hud").classList.remove("hidden");
  if ("ontouchstart" in window) $("#touch-ui").classList.remove("hidden");
  mode = "explore";
  applyLoadedPlayer();
  if (fresh) {
    toast("🌑 به Convergence خوش آمدی، وارث وصیت‌نامه.<br/>با <b>هیچکس</b> صحبت کن (علامت ! در دهکده).", 6000);
    progressEvent("collect");
  } else {
    toast("🕯️ برگشتی؛ وصیت‌نامه منتظرت بود.", 3800);
  }
  refreshUI(); saveGame();
  tone(392, 0.2, "triangle", 0.06);
}

$("#btn-new-game").addEventListener("click", () => startGame(true));
$("#btn-continue").addEventListener("click", () => startGame(false));
if (hasSave()) $("#btn-continue").classList.remove("hidden");

// initial player placement for title backdrop (load save if present)
if (!loadGame()) player = defaultPlayer();
applyLoadedPlayer();
animate();
