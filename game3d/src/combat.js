// Turn-based souls-like combat (browser port of the design rules).
// The enemy's telegraphed intent is shown BEFORE the player acts.
// Patterns cycle deterministically (learnable); heavy -> dodge,
// fast -> defend, feints -> inspect first. Bosses change phase below
// an HP threshold, with new patterns and sometimes feints.

import { ENEMIES, SKILLS } from "./data.js";

let counter = 1;

export function patternsFor(enemy, phaseIndex) {
  if (phaseIndex >= 1 && enemy.phases && enemy.phases[phaseIndex - 1]?.patterns?.length) {
    return enemy.phases[phaseIndex - 1].patterns;
  }
  return enemy.patterns;
}

function phaseFor(enemy, hpFrac) {
  if (!enemy.phases?.length) return [0, null];
  for (let i = 0; i < enemy.phases.length; i++) {
    if (hpFrac <= enemy.phases[i].threshold) return [i + 1, enemy.phases[i]];
  }
  return [0, null];
}

function pickIntent(state, enemy, rng) {
  const pats = patternsFor(enemy, state.phaseIndex);
  const actual = pats[state.cursor % pats.length];
  state.cursor += 1;
  let shown = actual;
  const [, phase] = phaseFor(enemy, state.enemyHp / Math.max(1, enemy.maxHp));
  const feintChance = phase?.feintChance || 0;
  if (actual.kind !== "feint" && feintChance && rng() < feintChance && pats.length > 1) {
    const others = pats.filter(p => p.id !== actual.id);
    shown = others[Math.floor(rng() * others.length)];
  }
  state.shownId = shown.id;
  state.actualId = actual.id;
  state.isFeint = shown.id !== actual.id;
}

export function createCombat(player, enemyId, rng) {
  const enemy = ENEMIES[enemyId];
  if (!enemy) throw new Error(`unknown enemy ${enemyId}`);
  const state = {
    id: `c${Date.now()}_${counter++}`,
    enemyId,
    enemy,
    playerHp: player.hp,
    playerMaxHp: player.maxHp,
    enemyHp: enemy.maxHp,
    stamina: player.maxStamina,
    maxStamina: player.maxStamina,
    turn: 0, cursor: 0, phaseIndex: 0,
    shownId: null, actualId: null, isFeint: false, inspected: false,
    playerStatus: {}, enemyStatus: {},
    allyId: enemy.allyId || (enemyId === "jesus_first" ? "dio" : null),
    status: "active", reward: null, rng,
  };
  pickIntent(state, enemy, rng);
  return state;
}

export function currentIntent(state) {
  const pats = patternsFor(state.enemy, state.phaseIndex);
  const id = state.inspected ? state.actualId : state.shownId;
  return pats.find(p => p.id === id) || pats[0];
}

function playerDamage(player, mult, rng) {
  const base = player.level * 3 + player.stats.strength * 2 + 3;
  let dmg = base * mult * (0.85 + rng() * 0.3);
  if (rng() < 0.08 + player.stats.intellect * 0.004) dmg *= 1.6;
  return Math.max(1, Math.round(dmg));
}

function tickStatus(status, lines, who) {
  let total = 0;
  for (const k of Object.keys(status)) {
    total += status[k].dps | 0;
    status[k].turns -= 1;
    if (status[k].turns <= 0) delete status[k];
  }
  if (total) lines.push(`🧪 ${who} از اثرات مداوم آسیب دید (−${total}).`);
  return total;
}

function rollReward(enemy, rng) {
  const items = [];
  for (const it of enemy.drops || []) if (rng() < 0.85) items.push(it);
  return { xp: enemy.xp, currency: enemy.currency, items, enemyId: enemy.id };
}

/**
 * Resolve one round. Returns {lines, playerDamage, enemyDamage, dodged, guarded, skillUsed}
 */
export function resolveAction(state, player, action, opts = {}) {
  const { skillId = null, itemHeal = 0 } = opts;
  const rng = state.rng;
  const enemy = state.enemy;
  if (state.status !== "active") throw new Error("combat finished");
  const lines = [];
  const result = { lines, playerDamage: 0, enemyDamage: 0, dodged: false, guarded: false, skillUsed: null };
  state.inspectedSnapshot = state.inspected;
  const actual = currentIntent(state);
  state.inspected = false;

  // damage over time
  const eDot = tickStatus(state.enemyStatus, lines, enemy.name);
  state.enemyHp = Math.max(0, state.enemyHp - eDot);
  const pDot = tickStatus(state.playerStatus, lines, "تو");
  state.playerHp = Math.max(0, state.playerHp - pDot);
  if (state.playerHp <= 0) { state.status = "lost"; lines.push("💀 شکست خوردی..."); return result; }
  if (state.enemyHp <= 0) {
    state.status = "won"; state.reward = rollReward(enemy, rng);
    lines.push(`🏆 ${enemy.name} شکست خورد!`); return result;
  }

  let skipped = false, guarded = false, dodged = false, guardBroken = false;
  if (action === "attack") {
    const dmg = Math.max(1, playerDamage(player, 1, rng) - Math.floor(enemy.defense / 2));
    state.enemyHp = Math.max(0, state.enemyHp - dmg);
    result.playerDamage = dmg;
    lines.push(`🗡️ حمله کردی (−${dmg}).`);
  } else if (action === "inspect") {
    state.inspected = true;
    const truth = currentIntent(state);
    lines.push(`🔍 الگوی واقعی: «${truth.name}» — ${truth.hint}${state.isFeint ? " (فریب بود! حالا می‌دانی)" : ""}`);
    skipped = true;
  } else if (action === "defend") {
    guarded = true;
    const cost = 18 + (actual.kind === "heavy" ? 14 : 0);
    if (state.stamina < cost) { guardBroken = true; lines.push("🛡️ سپرت شکست! استقامت کافی نداری."); }
    else { state.stamina -= cost; lines.push("🛡️ دفاع کردی؛ آسیب بعدی بسیار کمتر می‌شود."); }
  } else if (action === "dodge") {
    let chance = 0.52 + player.stats.intellect * 0.008;
    if (actual.kind === "heavy") chance += 0.28; else if (actual.kind === "fast") chance -= 0.18; else if (actual.kind === "feint") chance -= 0.05;
    dodged = rng() < Math.min(0.95, Math.max(0.05, chance));
    state.stamina = Math.max(0, state.stamina - 15);
    lines.push(dodged ? "💨 جاخالی موفق! ضربه به خالی خورد." : "💨 جاخالی دادی اما دیر بود...");
  } else if (action === "skill") {
    const def = SKILLS[skillId];
    if (!def) throw new Error("مهارت را انتخاب کن");
    if (!(player.skills || []).includes(skillId)) throw new Error("این مهارت را یاد نگرفته‌ای");
    if (state.stamina < def.cost) throw new Error("استقامت کافی نداری");
    state.stamina -= def.cost;
    result.skillUsed = skillId;
    let dmg = 0;
    if (skillId === "power_strike") dmg = Math.max(1, playerDamage(player, 1.6, rng) - Math.floor(enemy.defense / 2));
    else if (skillId === "tesla_overcharge") { dmg = Math.max(1, playerDamage(player, 1.45, rng) - Math.floor(enemy.defense / 3)); state.enemyStatus.shock = { dps: 3 + Math.floor(player.stats.strength / 3), turns: 2 }; }
    else if (skillId === "mind_bolt") dmg = Math.max(1, Math.round((player.stats.intellect * 2.2 + player.level * 2) * (0.9 + rng() * 0.2)));
    else if (skillId === "prayer_of_dawn") { const h = Math.min(state.playerMaxHp - state.playerHp, 15 + player.stats.faith * 4); state.playerHp += Math.max(0, h); lines.push(`🌅 دعای سحر (+${Math.max(0, h)} سلامت).`); }
    else if (skillId === "shield_wall") { const h = Math.min(state.playerMaxHp - state.playerHp, 10 + player.stats.defense * 2); state.playerHp += Math.max(0, h); state.playerStatus.walled = { dps: 0, turns: 1 }; lines.push(`🛡️ دیوار سپر (+${Math.max(0, h)}).`); }
    else if (skillId === "rally") { dmg = Math.max(1, playerDamage(player, 0.8, rng) - Math.floor(enemy.defense / 2)); state.enemyStatus.shaken = { dps: 2, turns: 2 }; }
    state.enemyHp = Math.max(0, state.enemyHp - dmg);
    result.playerDamage = dmg;
    if (dmg) lines.push(`${def.name} (−${dmg}).`);
  } else if (action === "item") {
    if (!itemHeal) throw new Error("آیتم ترمیمی انتخاب کن");
    const h = Math.min(state.playerMaxHp - state.playerHp, itemHeal);
    state.playerHp += Math.max(0, h);
    lines.push(h > 0 ? `🧃 آیتم مصرف شد (+${h} سلامت).` : "🧃 سلامتی کامل است.");
  } else if (action === "flee") {
    const chance = (enemy.fleeChance ?? 0.7) + (actual.kind === "fast" ? 0.1 : 0);
    if (rng() < chance) { state.status = "fled"; lines.push("🏃 فرار کردی! گاهی عقب‌نشینی پیروزی است."); return result; }
    lines.push("🏃 تلاش برای فرار شکست خورد!");
  } else {
    throw new Error(`حرکت نامعتبر: ${action}`);
  }
  result.dodged = dodged; result.guarded = guarded;

  // Dio ally (first boss)
  if (state.allyId === "dio" && state.enemyHp > 0 && rng() < 0.45) {
    const ad = Math.max(1, Math.round(playerDamage(player, 0.6, rng)));
    state.enemyHp = Math.max(0, state.enemyHp - ad);
    result.playerDamage += ad;
    lines.push(`🎸 دیو با هورن‌هایش ضربه زد (−${ad}).`);
  }

  if (state.enemyHp <= 0) {
    state.status = "won"; state.reward = rollReward(enemy, rng);
    lines.push(`🏆 ${enemy.name} شکست خورد!`);
    return result;
  }

  // phase transition
  const frac = state.enemyHp / Math.max(1, enemy.maxHp);
  const [newPhase, phaseDef] = phaseFor(enemy, frac);
  if (phaseDef && newPhase !== state.phaseIndex) {
    state.phaseIndex = newPhase; state.cursor = 0;
    lines.push(`🌑 فاز جدید: ${phaseDef.name}`);
    if (phaseDef.dialogue) lines.push(`💬 ${phaseDef.dialogue}`);
    pickIntent(state, enemy, rng);
  }

  // enemy action
  const enemyPattern = patternsFor(enemy, state.phaseIndex).find(p => p.id === state.actualId) || currentIntent(state);
  if (!skipped) {
    let dmg = 0;
    if (!dodged) {
      let base = enemy.attack * enemyPattern.damageMult * (0.85 + rng() * 0.3);
      base -= (2 + player.stats.defense * 0.6);
      if (guarded && !guardBroken) base *= (state.playerStatus.walled ? 0.1 : 0.25);
      else if (guarded && guardBroken) base *= 0.7;
      dmg = Math.max(0, Math.round(base));
    }
    result.enemyDamage = dmg;
    if (dmg > 0) { state.playerHp = Math.max(0, state.playerHp - dmg); lines.push(`💥 ${enemy.name}: ${enemyPattern.name} (−${dmg}).`); }
    else if (dodged) lines.push(`💨 ${enemy.name} به خالی زد!`);
  } else {
    lines.push(`⏳ ${enemy.name} مکث کرد تا الگویش را ببینی.`);
  }

  state.stamina = Math.min(state.maxStamina, state.stamina + 25);
  state.turn += 1;
  state.inspected = false;

  if (state.playerHp <= 0) { state.status = "lost"; lines.push("💀 شکست خوردی..."); return result; }

  pickIntent(state, enemy, rng);
  state.inspected = false;
  return result;
}

export function describeIntent(state) {
  const p = currentIntent(state);
  return {
    name: p.name, telegraph: p.telegraph, kind: p.kind,
    hint: state.inspected ? p.hint : null, inspected: state.inspected,
  };
}
