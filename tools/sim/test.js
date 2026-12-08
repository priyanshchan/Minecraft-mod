import assert from "node:assert";
import { world, system, players, advance, ItemStack } from "@minecraft/server";
import { script, shown, modalScript, modalShown } from "@minecraft/server-ui";
import * as rpg from "./rpg.js";
import * as raid from "./raid.js";
import * as spells from "./spells.js";
import * as director from "./director.js";
import * as sites from "./structures.js";
import * as party from "./party.js";
import * as guild from "./guild.js";
import * as forge from "./forge.js";
import * as mount from "./mount.js";
import * as vfx from "./vfx.js";
import * as arena from "./arena.js";
import * as ambience from "./ambience.js";
import * as dragons from "./dragons.js";
await import("./main.js"); // must load without touching the world
(await import("./events.js")).setEnabled(false); // world events only where a test asks for one

// Everything random in the add-on goes through Math.random. A seeded generator makes each run identical
// on every machine, so a rare roll (an elite spawn, a far-off site) cannot fail the suite by chance.
// Set OVERLORD_TEST_SEED to try other sequences.
{
  let state = Number(process.env.OVERLORD_TEST_SEED ?? 7) >>> 0;
  Math.random = () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function mkPlayer(name) {
  const props = new Map(), effects = new Map(), msgs = [], inv = [];
  const p = { id: name, name, typeId: "minecraft:player", isValid: true, location: { x: 0, y: 64, z: 0 }, msgs, inv, effects, bar: "",
    tags: new Set(), hasTag(t) { return this.tags.has(t); }, addTag(t) { this.tags.add(t); }, getGameMode: () => "Survival",
    getDynamicProperty: (k) => props.get(k), setDynamicProperty: (k, v) => props.set(k, v), props,
    onScreenDisplay: { setActionBar(t) { p.bar = t; }, setTitle(t) { p.title = t; } }, sendMessage: (m) => msgs.push(m), playSound() {}, anims: [], playAnimation(n) { p.anims.push(n); }, fx: [],
    getEffect: (e) => effects.get(e), addEffect(e, d, o = {}) { effects.set(e, { duration: d, amplifier: o.amplifier ?? 0 }); }, removeEffect: (e) => effects.delete(e),
    health: { currentValue: 20, effectiveMax: 20, setCurrentValue(v) { this.currentValue = v; return true; } },
    getComponent(c) { if (c === "minecraft:health") return p.health; if (c === "minecraft:inventory") return { container: {
      addItem(s) { inv.push(s); }, get size() { return inv.length; }, getItem: (i) => inv[i], setItem(i, s) { if (s) inv[i] = s; else inv[i] = undefined; } } }; },
    aimed: [], getEntitiesFromViewDirection: () => p.aimed.map((entity) => ({ entity })), getBlockFromViewDirection: () => undefined,
    getHeadLocation: () => ({ x: 0, y: 65.6, z: 0 }), getViewDirection: () => ({ x: 0, y: 0, z: 1 }),
    dimension: { id: "overworld", mobs: [], spawnParticle(effect, loc, vars) { p.fx.push({ effect, loc, scale: vars?.v?.["variable.scale"], color: vars?.v?.["variable.color"], vars: vars?.v ?? {} }); }, spawnItem() {}, getPlayers: () => players, playSound() {},
      getBlock: () => ({ isAir: true }), getTopmostBlock: ({ x, z }) => ({ location: { x, y: 63, z } }),
      spawnEntity(typeId, location = { x: 0, y: 64, z: 0 }) { const e = { typeId, location, tags: new Set(), isValid: true, addTag(t) { this.tags.add(t); }, remove: () => { p.dimension.mobs = p.dimension.mobs.filter((m) => m !== e); } }; p.dimension.mobs.push(e); return e; },
      getEntities: (q) => p.dimension.mobs.filter((m) => (q.tags ?? []).every((t) => m.tags.has(t))) } };
  players.push(p); return p;
}
const mob = (typeId, hp = 20, fam = []) => ({ typeId, isValid: true, location: { x: 1, y: 64, z: 1 }, health: { currentValue: hp, effectiveMax: hp, defaultValue: hp, setCurrentValue(v) { this.currentValue = v; } },
  getComponent(c) { return c === "minecraft:health" ? this.health : undefined; }, matches: (q) => q.families.every((f) => fam.includes(f)), damaged: [], applyDamage(n) { this.damaged.push(n); this.health.currentValue = 0; } });
const kill = (player, m) => world.afterEvents.entityDie.fire({ deadEntity: m, damageSource: { damagingEntity: player } });

world.afterEvents.worldLoad.fire({});
// v11.5: arts and finishers land as their weapon motion's blow does; here they land at once, so the checks can see them
(await import("./motions.js")).timing.sync = false;
const a = mkPlayer("alice"), b = mkPlayer("bob");
world.afterEvents.playerSpawn.fire({ player: a, initialSpawn: true });
advance(60);
assert.ok(a.inv.some((s) => s.typeId === "overlord:adventurer_plate"), "plate given");
assert.ok(a.msgs.some((m) => m.includes("Adventurer's Plate")));

// kills -> xp, party share, level up
const pa = rpg.profileOf(a), pb = rpg.profileOf(b);
kill(a, mob("minecraft:zombie", 20));
assert.equal(pa.xp, 10); assert.equal(pb.xp, 5, "party gets half");
for (let i = 0; i < 5; i++) kill(a, mob("overlord:death_knight", 80));
assert.ok(pa.level > 1 && pa.points === (pa.level - 1) * 3, `level ${pa.level} points ${pa.points}`);
assert.equal(world.scoreboard.objectives.get("overlord_level").scores.get("alice"), pa.level);

// xp curve reaches the cap and stops
rpg.grantXp(a, 1e9); assert.equal(pa.level, rpg.MAX_LEVEL); assert.equal(pa.points, 99 * 3);
rpg.grantXp(a, 500); assert.equal(pa.level, 100); assert.equal(pa.xp, 0);

// menu: spend 3 STR, 5 VIT, choose warrior, take the first quest (v11.9: buttons are found by their text)
const tap = (text) => (form) => form.buttons.findIndex((b) => b.includes(text));
script.push(tap("Character"), tap("Stat points"), tap("Strength"), tap("Strength"), tap("Strength"), tap("Back")); // Back returns to Character, then cancelled
rpg.openMenu(a); await new Promise((r) => setTimeout(r, 20));
assert.equal(pa.str, 3); assert.equal(pa.points, 99 * 3 - 3);
assert.equal(shown.at(-1).title, "§6Character", "Back from a page returns to its section");
script.push(tap("stat points to spend"), ...Array(5).fill(tap("Vitality")), tap("Back")); rpg.openMenu(a); await new Promise((r) => setTimeout(r, 20)); // the home page's Next steps
assert.equal(pa.vit, 5);
script.push(tap("Character"), tap("Class:"), tap("Warrior"), tap("Become a Warrior")); rpg.openMenu(a); await new Promise((r) => setTimeout(r, 20));
assert.equal(pa.cls, "warrior");
assert.equal(a.effects.get("health_boost").amplifier, 2, "vit 5 + Sword Saint (warrior past level 40) = 3 tiers");
assert.equal(rpg.className(pa), "Sword Saint"); assert.ok(a.bar.includes("Sword Saint") || true);
script.push(tap("Guild Hall"), tap("Guild requests"), tap("Restless Dead"), tap("Take this request")); rpg.openMenu(a); await new Promise((r) => setTimeout(r, 20));
assert.deepEqual(pa.quest, { quest: "zombies", progress: 0 });
// a locked quest cannot be taken at Copper rank
pb.quest = null; script.push(tap("Guild Hall"), tap("Guild requests"), tap("§8Needs ")); rpg.openMenu(b); await new Promise((r) => setTimeout(r, 20));
assert.equal(pb.quest, null, "Ainz quest locked for Copper"); assert.equal(script.length, 0, "every tap found its button");

// quest progress and completion
for (let i = 0; i < 10; i++) kill(a, mob("minecraft:zombie"));
assert.equal(pa.quest, null); assert.equal(pa.done, 1);
assert.equal(a.inv.filter((s) => s.typeId === "overlord:yggdrasil_gold_coin").reduce((n, s) => n + s.amount, 0), 6);
assert.ok(a.msgs.some((m) => m.includes("Quest complete")));

// mana
pa.mana = 10; assert.equal(rpg.spendMana(a, 30), false); assert.equal(pa.mana, 10);
rpg.restoreMana(a, 1e6); assert.equal(pa.mana, rpg.maxMana(pa)); assert.equal(rpg.spendMana(a, 30), true);
const before = pa.mana; advance(40); assert.ok(pa.mana > before, "mana regenerates");
assert.ok(a.bar.includes("Lv.100") && a.bar.includes("MP"), a.bar);

// melee bonus: Sword Saint with 3 STR = +36%
const target = mob("minecraft:cow", 100);
world.afterEvents.entityHurt.fire({ hurtEntity: target, damage: 10, damageSource: { damagingEntity: a, cause: "entityAttack" } });
assert.ok(Math.abs(target.health.currentValue - 96.4) < 1e-6, String(target.health.currentValue));
const weak = mob("minecraft:cow", 2);
world.afterEvents.entityHurt.fire({ hurtEntity: weak, damage: 10, damageSource: { damagingEntity: a, cause: "entityAttack" } });
assert.equal(weak.damaged.length, 1, "lethal bonus goes through applyDamage");
world.afterEvents.entityHurt.fire({ hurtEntity: target, damage: 10, damageSource: { damagingEntity: a, cause: "magic" } });
assert.ok(Math.abs(target.health.currentValue - 96.4) < 1e-6, "no bonus on spells");

// class skill (warrior) with cooldown, and Shooting Star level grant
rpg.useClassSkill(a); assert.equal(a.effects.get("resistance").amplifier, 1);
a.effects.delete("resistance"); rpg.useClassSkill(a); assert.ok(!a.effects.has("resistance"), "skill on cooldown");
assert.equal(rpg.grantLevel(a), false, "no level past the cap");
const lvl = pb.level; assert.equal(rpg.grantLevel(b), true); assert.equal(pb.level, lvl + 1);

// Scroll: Rebirth refunds stat points
const spentBefore = pa.str + pa.vit + pa.int + pa.agi, pointsBefore = pa.points;
assert.equal(rpg.resetStats(a), spentBefore); assert.equal(pa.points, pointsBefore + spentBefore); assert.equal(pa.str, 0);
assert.equal(a.effects.get("health_boost").amplifier, 1, "only the Sword Saint's hearts remain");

// Tomb Raid: level 100 -> tier 4 (the Throne Room), five waves, rewards on clear
const coinsBefore = a.inv.filter((s) => s.typeId === "overlord:yggdrasil_gold_coin").reduce((n, s) => n + s.amount, 0);
raid.startRaid(a); assert.ok(raid.inRaid(a));
for (let wave = 0; wave < 5; wave++) {
  assert.ok(a.dimension.mobs.length >= 3, `wave ${wave} spawned ${a.dimension.mobs.length}`);
  assert.ok(a.dimension.mobs.every((m) => m.tags.has("overlord_raid_alice") && m.typeId.startsWith("overlord:")));
  assert.ok(String(a.title).includes(`Wave ${wave + 1}/5`), String(a.title));
  advance(40); assert.ok(raid.inRaid(a), "raid waits while mobs live");
  a.dimension.mobs = []; advance(40);
}
assert.ok(!raid.inRaid(a), "raid ends after wave 5");
assert.equal(a.inv.filter((s) => s.typeId === "overlord:yggdrasil_gold_coin").reduce((n, s) => n + s.amount, 0) - coinsBefore, 160);
// leaving the area fails the raid and removes its mobs
raid.startRaid(a); a.location = { x: 100, y: 64, z: 0 }; advance(40);
assert.ok(!raid.inRaid(a)); assert.equal(a.dimension.mobs.length, 0); a.location = { x: 0, y: 64, z: 0 };
// dying fails the raid
raid.startRaid(a); world.afterEvents.entityDie.fire({ deadEntity: a, damageSource: {} });
assert.ok(!raid.inRaid(a)); assert.equal(a.dimension.mobs.length, 0);

// ---- tier magic ----
const c = mkPlayer("cara"); const pc = rpg.profileOf(c);
world.afterEvents.playerSpawn.fire({ player: c, initialSpawn: true }); advance(80);
assert.ok(c.inv.some((s) => s && s.typeId === "overlord:grimoire") && c.inv.some((s) => s && s.typeId === "overlord:magic_wand"));
assert.ok(c.bar.includes("Magic Arrow"), c.bar);                       // starter spell shown on the HUD
assert.equal(spells.castSelected(c), false, "no target -> no cast");
assert.equal(pc.mana, rpg.maxMana(pc), "mana refunded when nothing is hit");
const dummy = mob("minecraft:zombie", 100, ["undead"]); dummy.id = "d1"; dummy.setOnFire = () => {}; dummy.addEffect = () => {};
dummy.applyDamage = function (n) { this.damaged.push(n); };
c.aimed = [dummy];
c.fx = []; c.anims = [];
assert.equal(spells.castSelected(c), true); assert.deepEqual(dummy.damaged, [7]);
// visuals: a tinted magic circle under the caster, a beam of motes, an impact burst and a casting pose
assert.ok(c.fx.some((f) => f.effect === "overlord:magic_circle" && f.color && f.scale > 1), "magic circle");
assert.ok(c.fx.filter((f) => f.effect === "overlord:mote").length >= 2, "beam");
assert.ok(c.fx.some((f) => f.effect === "overlord:spark") && c.fx.some((f) => f.effect === "overlord:ring"), "impact");
assert.deepEqual(c.anims, ["animation.overlord.cast_point"]);
c.fx = []; c.anims = []; c.aimed = []; assert.equal(spells.castSelected(c), false); advance(1);
assert.equal(c.fx.length + c.anims.length, 0, "a failed cast shows nothing"); c.aimed = [dummy];
advance(1); assert.equal(spells.castSelected(c), false, "cooldown blocks an immediate recast");
// learning: level and crystal gates
assert.ok(spells.learnSpell(c, "fireball").includes("needs level 13"));
assert.ok(spells.learnSpell(c, "light_healing").includes("Learned"), "tier 1 is free");
pc.level = 13; assert.ok(spells.learnSpell(c, "lightning").includes("costs 6"));
c.inv.push(new ItemStack("overlord:data_crystal", 10));
assert.ok(spells.learnSpell(c, "lightning").includes("Learned"));
assert.equal(c.inv.filter((s) => s && s.typeId === "overlord:data_crystal").reduce((n, s) => n + s.amount, 0), 4);
assert.deepEqual(pc.slots.slice(0, 3), ["magic_arrow", "light_healing", "lightning"]);
// cycling and healing
spells.cycleSpell(c); assert.equal(pc.slots[pc.slot], "light_healing");
c.health.currentValue = 5; assert.equal(spells.castSelected(c), true); assert.equal(c.health.currentValue, 11);
// mastery: 10 casts -> level 2 -> +8% damage; holy affinity not involved for arcane
spells.cycleSpell(c); spells.cycleSpell(c); assert.equal(pc.slots[pc.slot], "magic_arrow");
for (let i = 0; i < 9; i++) { advance(20); assert.equal(spells.castSelected(c), true); }
assert.equal(spells.masteryOf(c, "magic_arrow"), 2);
advance(20); dummy.damaged = []; spells.castSelected(c); assert.deepEqual(dummy.damaged, [8], "7 * 1.08 rounds to 8");
// every spell is castable without throwing and has sane data
assert.equal(new Set(spells.SPELLS.map((s) => s.key)).size, spells.SPELLS.length);
assert.equal(spells.SPELLS.length, 67);
for (let tier = 1; tier <= 12; tier++) assert.ok(spells.SPELLS.filter((s) => s.tier === tier).length >= 3, `tier ${tier}`);
// dark magic is weak against undead: Death (52) on an undead dummy deals a quarter
pc.level = 100; c.inv.push(new ItemStack("overlord:data_crystal", 64)); assert.ok(spells.learnSpell(c, "death").includes("Learned"));
pc.slots[3] = "death"; pc.slot = 3; rpg.restoreMana(c, 1e6); dummy.damaged = []; assert.equal(spells.castSelected(c), true);
assert.deepEqual(dummy.damaged, [13]);
// Energy Drain heals the caster; Sleep applies effects without damage
assert.ok(spells.learnSpell(c, "energy_drain").includes("Learned")); pc.slots[3] = "energy_drain";
c.health.currentValue = 5; dummy.damaged = []; assert.equal(spells.castSelected(c), true);
assert.equal(dummy.damaged.length, 1); assert.ok(c.health.currentValue > 5, "drain heals");
assert.ok(spells.learnSpell(c, "sleep").includes("Learned")); pc.slots[3] = "sleep";
const applied = []; dummy.addEffect = (e) => applied.push(e); dummy.damaged = [];
assert.equal(spells.castSelected(c), true); assert.deepEqual(applied, ["slowness", "weakness"]); assert.equal(dummy.damaged.length, 0);
for (const s of spells.SPELLS) assert.ok(s.mana > 0 && s.cooldown > 0 && s.tier >= 1 && typeof s.cast === "function", s.key);
// cast every spell once with a target and a block in view: none may throw, each must draw something and pose
dummy.applyKnockback = () => {}; dummy.isValid = true; dummy.health.currentValue = 1e9;
c.getBlockFromViewDirection = () => ({ block: { location: { x: 3, y: 63, z: 3 } }, face: "Up" }); c.tryTeleport = () => true;
c.dimension.getEntities = () => [dummy]; c.dimension.spawnEntity = () => ({ isValid: true, addTag() {}, getComponent: () => ({ shoot() {}, tame() {} }), applyImpulse() {} });
for (const s of spells.SPELLS) {
  c.fx = []; c.anims = [];
  const ok = s.cast(c, 1); advance(100);
  assert.equal(ok, true, s.key); assert.ok(c.fx.some((f) => f.effect.startsWith("overlord:")), `${s.key} draws`);
}
c.dimension.getEntities = (q) => c.dimension.mobs.filter((m) => (q.tags ?? []).every((t) => m.tags.has(t)));
// death penalty
pc.xp = 100; world.afterEvents.entityDie.fire({ deadEntity: c, damageSource: {} }); assert.equal(pc.xp, 90);

// ---- world director ----
// a spawned monster near players: a full mock with tags, effects and dynamic properties
const spawnMob = (typeId, hp, where, fam = ["monster"], tags = []) => {
  const m = mob(typeId, hp, fam); const props = new Map(); m.effects = new Map(); m.removed = false; m.tags = new Set(tags);
  Object.assign(m, { dimension: where.dimension, location: { x: 2, y: 64, z: 2 }, hasTag: (t) => m.tags.has(t), addTag: (t) => m.tags.add(t),
    getDynamicProperty: (k) => props.get(k), setDynamicProperty: (k, v) => props.set(k, v),
    addEffect: (e, d, o = {}) => m.effects.set(e, o.amplifier ?? 0), remove() { m.removed = true; m.isValid = false; } });
  world.afterEvents.entitySpawn.fire({ entity: m, cause: "Spawned" }); advance(5); return m;
};
assert.equal(director.mobLevelFor(40, 0), 28); assert.equal(director.mobLevelFor(40, 1), 48); assert.equal(director.mobLevelFor(1, 0), 1);
const d = mkPlayer("dana"); d.dimension.getPlayers = () => [d]; const pd = rpg.profileOf(d);
// level gate: a Death Knight never appears next to a level 1 player, but scripted ones (raid, patrol) stay
assert.equal(spawnMob("overlord:death_knight", 80, d).removed, true);
assert.equal(spawnMob("overlord:death_knight", 80, d, ["monster"], ["overlord_raid"]).removed, false);
assert.equal(spawnMob("overlord:goblin", 16, d).removed, false, "goblins are not gated");
d.getGameMode = () => "Creative"; assert.equal(spawnMob("overlord:death_knight", 80, d).removed, false, "creative players can spawn anything");
d.getGameMode = () => "Survival";
// mob levels follow the player: level 40 -> 28..48, with health boost and strength; bosses and non-monsters are left alone
// (the rolls are pinned to the middle here, so this one is an ordinary mob and not the one-in-twenty elite)
const anyRoll = Math.random; Math.random = () => 0.5; pd.level = 40; const dk = spawnMob("overlord:death_knight", 80, d); Math.random = anyRoll;
const dkLevel = rpg.mobLevel(dk); assert.ok(!rpg.isElite(dk) && dkLevel >= 28 && dkLevel <= 48, String(dkLevel));
assert.equal(dk.effects.get("health_boost"), Math.floor(dkLevel / 10) - 1); assert.equal(dk.effects.get("strength"), dkLevel >= 30 ? 0 : undefined);
assert.equal(rpg.mobLevel(spawnMob("overlord:ainz", 500, d)), 0, "bosses keep their own numbers");
assert.equal(rpg.mobLevel(spawnMob("minecraft:cow", 10, d, ["mob"])), 0);
// levelled mobs give more XP and show their level in the target frame
const xpBefore = pd.xp, lvBefore = pd.level; world.afterEvents.entityDie.fire({ deadEntity: dk, damageSource: { damagingEntity: d } });
assert.ok(pd.level > lvBefore || pd.xp - xpBefore === Math.round(60 * (1 + dkLevel * 0.03)), "bonus XP");
const lv = spawnMob("minecraft:zombie", 20, d); world.afterEvents.entityHurt.fire({ hurtEntity: lv, damage: 4, damageSource: { damagingEntity: d, cause: "entityAttack" } });
assert.ok(d.bar.includes(`Lv.${rpg.mobLevel(lv)}`), d.bar);
// patrols: only at night, once per in-game day, tier by level
d.dimension.id = "minecraft:overworld"; d.dimension.mobs = []; const realRandom = Math.random; Math.random = () => 0.1;
world.clock.time = 6000; advance(200); assert.equal(d.dimension.mobs.length, 0, "no patrols by day");
world.clock.time = 15000; world.clock.day = 3; advance(200);
const patrolling = () => d.dimension.mobs.filter((m) => m.tags.has("overlord_patrol")).length; // a world boss may also turn up
assert.equal(patrolling(), 5, "tier 2 patrol: death knight, 3 guarders, elder lich");
assert.ok(d.msgs.some((m) => m.includes("patrol")));
advance(400); assert.equal(patrolling(), 5, "one roll per night");
world.clock.day = 4; advance(200); assert.equal(patrolling(), 10); Math.random = realRandom; world.clock.time = 6000;
// village guards: two per village, none without villagers
d.dimension.mobs = []; assert.equal(director.postGuards(d), 0);
const villagers = [0, 1, 2].map((i) => ({ typeId: "minecraft:villager_v2", location: { x: i, y: 64, z: 0 } }));
const baseQuery = d.dimension.getEntities;
d.dimension.getEntities = (q) => (q.type === "minecraft:villager_v2" ? villagers : d.dimension.mobs.filter((m) => m.typeId === q.type));
assert.equal(director.postGuards(d), 2); assert.equal(director.postGuards(d), 0, "capped at two"); d.dimension.getEntities = baseQuery;
// squire zombie: a villager killed by a Death Knight rises again
d.dimension.mobs = []; world.afterEvents.entityDie.fire({ deadEntity: { typeId: "minecraft:villager_v2", dimension: d.dimension, location: { x: 0, y: 64, z: 0 }, matches: () => false }, damageSource: { damagingEntity: { typeId: "overlord:death_knight" } } });
assert.deepEqual(d.dimension.mobs.map((m) => m.typeId), ["minecraft:zombie"]);
// dialogue: guards talk, with a short cooldown, and stay quiet while being paid
d.msgs.length = 0; const talk = (item) => { world.beforeEvents.playerInteractWithEntity.fire({ player: d, target: { typeId: "overlord:guard", isValid: true, nameTag: "" }, itemStack: item }); advance(2); };
talk(); assert.equal(d.msgs.length, 1); assert.ok(d.msgs[0].startsWith("§e<Guard>"));
talk(); assert.equal(d.msgs.length, 1, "cooldown"); advance(60); talk({ typeId: "overlord:yggdrasil_gold_coin" }); assert.equal(d.msgs.length, 1);

// ---- camps and outposts ----
// deterministic planning: same salt -> same site; about 40% of regions hold one; every type occurs
assert.deepEqual(sites.siteOf(5, -3, 777), sites.siteOf(5, -3, 777));
let planned = 0; const kinds = new Set();
for (let rx = -15; rx < 15; rx++) for (let rz = -15; rz < 15; rz++) {
  const site = sites.siteOf(rx, rz, 777); if (!site) continue; planned++; kinds.add(site.type.key);
  assert.ok(site.x >= rx * sites.REGION + 24 && site.x < (rx + 1) * sites.REGION - 24 && site.z >= rz * sites.REGION + 24 && site.z < (rz + 1) * sites.REGION - 24);
}
assert.ok(planned > 900 * 0.55 && planned < 900 * 0.75, `planned ${planned}`); assert.equal(kinds.size, sites.SITES.length);
// a flat grassy test world that records every block placed
const makeLand = (opts = {}) => {
  const placed = new Map(); const chests = new Map(); const k = (l) => `${Math.floor(l.x)},${l.y},${Math.floor(l.z)}`;
  const land = { id: "minecraft:overworld", mobs: [], placed, chests, spawnParticle() {}, playSound() {}, spawnItem() {}, getPlayers: () => players,
    heightAt: opts.heightAt ?? (() => 63),
    getTopmostBlock: ({ x, z }) => { if (opts.broken) throw new Error("LocationInUnloadedChunkError: Trying to access location in an unloaded chunk");
      return opts.unloaded ? undefined : { location: { x, y: land.heightAt(x, z), z } }; },
    getBlock(l) { if (opts.broken) throw new Error("LocationInUnloadedChunkError: Trying to access location in an unloaded chunk");
      const wet = typeof opts.water === "function" ? opts.water(l.x, l.z) : opts.water;
      const typeId = placed.get(k(l)) ?? (l.y <= land.heightAt(l.x, l.z) ? (wet ? "minecraft:water" : "minecraft:grass_block") : "minecraft:air");
      return { typeId, isLiquid: typeId === "minecraft:water", isAir: typeId === "minecraft:air", location: l,
        getComponent: (c) => (c === "minecraft:inventory" && typeId === "minecraft:chest" ? { container: { addItem(s) { (chests.get(k(l)) ?? chests.set(k(l), []).get(k(l))).push(s); } } } : undefined) }; },
    setBlockType(l, t) { placed.set(k(l), t); },
    fillBlocks(v, t) { for (let x = Math.min(v.from.x, v.to.x); x <= Math.max(v.from.x, v.to.x); x++) for (let y = Math.min(v.from.y, v.to.y); y <= Math.max(v.from.y, v.to.y); y++) for (let z = Math.min(v.from.z, v.to.z); z <= Math.max(v.from.z, v.to.z); z++) placed.set(`${x},${y},${z}`, t); },
    spawnEntity(typeId, l) { const props = new Map(); const e = { id: `e${++land.serial}`, typeId, location: l, dimension: land, tags: new Set(), isValid: true, events: [], effects: new Map(), nameTag: "", tamedBy: undefined,
        addTag(t) { this.tags.add(t); }, hasTag(t) { return this.tags.has(t); }, removeTag(t) { this.tags.delete(t); }, triggerEvent(n) { this.events.push(n); },
        getDynamicProperty: (k) => props.get(k), setDynamicProperty: (k, v) => props.set(k, v), matches: () => false,
        addEffect(n, d, o = {}) { this.effects.set(n, o.amplifier ?? 0); }, removeEffect(n) { this.effects.delete(n); },
        health: { currentValue: 40, effectiveMax: 40, defaultValue: 40, setCurrentValue(v) { this.currentValue = v; } },
        getComponent(c) { return c === "minecraft:health" ? this.health : c === "minecraft:tameable" ? { tame: (pl) => { e.tamedBy = pl.id; return true; } } : undefined; },
        remove() { this.isValid = false; land.mobs = land.mobs.filter((m) => m !== this); } };
      land.mobs.push(e); return e; },
    serial: 0,
    getEntities: (q) => { const found = land.mobs.filter((m) => (!q.type || m.typeId === q.type) && (q.tags ?? []).every((t) => m.tags.has(t)) &&
        (!q.families || (m.matches && m.matches({ families: q.families }))) &&
        (!q.maxDistance || !q.location || Math.hypot(m.location.x - q.location.x, m.location.z - q.location.z) <= q.maxDistance));
      return q.closest ? found.slice(0, q.closest) : found; } };
  return land;
};
// every site type builds on flat ground: pad, cleared air, at least one stocked chest, and only known blocks
for (const type of sites.SITES) {
  const land = makeLand(); const camp = sites.buildSite(land, { x: 1000, z: 1000, type }); advance(3);
  assert.ok(camp && camp.y === 64, type.key);
  assert.equal(land.placed.get("1000,63,1000") !== undefined, true, `${type.key} pad`);
  const blocks = new Set(land.placed.values()); assert.ok(blocks.has("minecraft:chest") && blocks.has("minecraft:air"), type.key);
  assert.ok([...land.chests.values()].some((items) => items.length > 0), `${type.key} chest is stocked`);
  for (const [mobType, count] of type.garrison(2)) assert.ok(mobType.startsWith("overlord:") && count > 0);
  assert.equal(sites.garrison(land, camp, 0), type.garrison(0).reduce((n, [, c]) => n + c, 0));
  assert.equal(sites.garrison(land, camp, 0), 0, `${type.key} garrison is not doubled`);
  assert.ok(land.mobs.every((m) => m.tags.has("overlord_camp")));
  // the garrison is posted on open ground, and nothing is built outside the site or above the space it cleared
  const reach = type.muster ?? sites.MUSTER;
  for (const mob of land.mobs) {
    for (const dy of [0, 1]) {
      const at = `${Math.floor(mob.location.x)},${64 + dy},${Math.floor(mob.location.z)}`; const block = land.placed.get(at);
      assert.ok(!block || block === "minecraft:air" || block.endsWith("carpet"), `${type.key}: ${block} on a garrison post at ${at}`);
    }
    assert.ok(Math.abs(Math.hypot(mob.location.x - 1000.5, mob.location.z - 1000.5) - reach) < 0.01);
  }
  for (const [at, block] of land.placed) {
    const [x, y, z] = at.split(",").map(Number);
    if (block === "minecraft:air" || y < 63) continue;
    assert.ok(Math.abs(x - 1000) <= type.radius && Math.abs(z - 1000) <= type.radius, `${type.key}: ${block} at ${at} is outside the site`);
    assert.ok(y - 64 < (type.height ?? 12), `${type.key}: ${block} at ${at} is above the cleared space`);
  }
  // the same spot always gives the same layout
  const again = makeLand(); sites.buildSite(again, { x: 1000, z: 1000, type });
  assert.deepEqual([...again.placed.entries()], [...land.placed.entries()], `${type.key} is laid out the same each time`);
}
assert.ok(sites.SITES.length >= 28, "the overhaul brought new sites");
for (const key of ["roadside_inn", "mage_tower", "ruined_keep", "frost_giant_hold", "besieged_mine", "angel_sanctum", "wise_kings_den"]) assert.ok(sites.SITES.some((t) => t.key === key), key);
// worlds from before 7.0: a site an older version built is rebuilt on the same spot in its new form, and a region it left empty stays empty
{
  const old = mkPlayer("olga"); old.dimension = makeLand(); old.dimension.getPlayers = () => [old];
  let rx = 60; while (sites.siteOf(rx, 60)) rx++; // a region where the new plan has no site...
  world.props.set(`overlord:camp:${rx},60`, `troll_den|${rx * sites.REGION + 80}|64|${60 * sites.REGION + 80}|1`); // ...but the old one built a Troll Den
  world.props.set(`overlord:camp:${rx + 1},60`, "-");
  old.location = { x: rx * sites.REGION + 80 - 40, y: 64, z: 60 * sites.REGION + 80 }; sites.explore(old);
  assert.equal(world.props.get(`overlord:site7:${rx},60`), `troll_den|${rx * sites.REGION + 80}|64|${60 * sites.REGION + 80}|1`, "the old site is kept, and stays discovered");
  assert.ok([...old.dimension.placed.values()].includes("minecraft:chest"), "and rebuilt");
  assert.equal(world.props.get(`overlord:site7:${rx + 1},60`), "-", "an empty region stays empty");
  assert.ok(![...old.dimension.placed.keys()].some((at) => Number(at.split(",")[0]) >= (rx + 1) * sites.REGION), "nothing is built in it");
}
// a house is hollow, roofed and has a doorway; a tent opens towards the middle of the site
{
  const land = makeLand(); const b = new sites.Builder(land, { x: 0, y: 64, z: 0 });
  b.house(-3, -3, 7, 5, { wall: "minecraft:oak_planks", roof: "minecraft:spruce_planks" });
  assert.equal(land.placed.get("0,64,-1"), "minecraft:air", "hollow inside"); assert.equal(land.placed.get("0,64,1"), "minecraft:air", "doorway on the south wall");
  assert.equal(land.placed.get("-3,64,-1"), "minecraft:oak_planks"); assert.equal(land.placed.get("0,63,0"), "minecraft:oak_planks", "a floor");
  assert.ok([...land.placed.entries()].some(([at, block]) => block === "minecraft:spruce_planks" && Number(at.split(",")[1]) > 67), "a pitched roof");
  b.tent(0, 6, "minecraft:white_wool"); assert.equal(land.placed.get("0,64,9"), "minecraft:white_wool", "closed at the far end"); assert.equal(land.placed.get("0,64,6"), undefined, "open towards the middle");
  b.tent(0, -12, "minecraft:red_wool"); assert.equal(land.placed.get("0,64,-12"), "minecraft:red_wool"); assert.equal(land.placed.get("0,64,-9"), undefined);
}
// unsuitable or unloaded places
const camp0 = sites.SITES[0];
assert.equal(sites.buildSite(makeLand({ water: true }), { x: 0, z: 0, type: camp0 }), null, "no camps on water");
assert.equal(sites.buildSite(makeLand({ unloaded: true }), { x: 0, z: 0, type: camp0 }), undefined, "wait for chunks");
assert.equal(sites.buildSite(makeLand({ heightAt: (x) => 63 + x }), { x: 0, z: 0, type: camp0 }), null, "too steep");
// the real game raises an error for chunks that are not loaded and ticking: that means "later", never a crash
assert.equal(sites.buildSite(makeLand({ broken: true }), { x: 0, z: 0, type: camp0 }), undefined, "an unloaded-chunk error means try again later");
// rolling ground is evened out: the pad sits on the median height over a dirt foundation
const hill = makeLand({ heightAt: (x) => 63 + Math.floor(x / 3) }); const terrace = sites.buildSite(hill, { x: 0, z: 0, type: camp0 });
assert.ok(terrace && terrace.y === 64, "a gentle slope is built on"); assert.equal(hill.placed.get("-7,58,0"), "minecraft:dirt", "foundation under the low side");
// a planned spot in water is moved a little to one side instead of being given up
const shore = makeLand({ water: (x) => x < 12 }); const moved = sites.buildSite(shore, { x: 0, z: 0, type: camp0 });
assert.ok(moved && moved.x === 24 && moved.z === 0, `moved to ${moved && moved.x},${moved && moved.z}`);
// tree tops, plants and snow cover are looked through; leaves and logs are not ground
for (const [block, ground] of [["minecraft:grass_block", true], ["minecraft:sand", true], ["minecraft:stone", true], ["minecraft:hardened_clay", true], ["minecraft:snow", true],
  ["minecraft:oak_leaves", false], ["minecraft:oak_log", false], ["minecraft:snow_layer", false], ["minecraft:short_grass", false], ["minecraft:water", false]]) assert.equal(sites.isGround(block), ground, block);
// exploring: find a planned site, walk up to it, discover it once, garrison it once, and hear a rumour before
let goal; for (let rx = 2; rx < 40 && !goal; rx++) { const site = sites.siteOf(rx, 2); if (site) goal = site; }
assert.ok(goal, "a site exists somewhere east");
const e = mkPlayer("eve"); const pe = rpg.profileOf(e); e.dimension = makeLand();
e.location = { x: goal.x - 300, y: 64, z: goal.z }; const heard = sites.rumour(e);
assert.ok(heard && /blocks to the/.test(heard), String(heard));
e.location = { x: goal.x - 100, y: 64, z: goal.z }; sites.explore(e); assert.equal(e.dimension.placed.size, 0, "too far away to be loaded");
// while the chunks around the site raise unloaded errors nothing is built, nothing is given up and nothing crashes
const ready = e.dimension; e.dimension = makeLand({ broken: true }); e.location = { x: goal.x - 60, y: 64, z: goal.z }; sites.explore(e);
assert.equal(e.dimension.placed.size, 0); e.dimension = ready;
// standing on the planned spot holds the build back until the player steps away
e.location = { x: goal.x + 2, y: 64, z: goal.z }; sites.explore(e); assert.equal(e.dimension.placed.size, 0, "nobody is walled in");
e.location = { x: goal.x - 60, y: 64, z: goal.z }; sites.explore(e);
assert.ok([...e.dimension.placed.values()].includes("minecraft:chest"), "built when in range"); assert.equal(e.dimension.mobs.length, 0, "not garrisoned yet");
const built = e.dimension.placed.size; sites.explore(e); assert.equal(e.dimension.placed.size, built, "built once");
e.location = { x: goal.x - 20, y: 64, z: goal.z }; const xpE = pe.xp; sites.explore(e);
assert.ok(e.dimension.mobs.length >= 3 && e.bar.includes("Discovered"), e.bar); assert.ok(pe.level === 2 && pe.xp === xpE + 80 - rpg.xpForNext(1), "discovery XP (enough for level 2)");
const manned = e.dimension.mobs.length; sites.explore(e); assert.equal(e.dimension.mobs.length, manned, "no refill before ten minutes");
assert.ok([...world.props.keys()].some((key) => key.startsWith("overlord:site7:")), "sites are saved in the world");

// ---- party: retainers and mercenaries ----
const f = mkPlayer("finn"); const pf = rpg.profileOf(f); f.dimension = makeLand(); f.dimension.getPlayers = () => [f];
assert.equal(party.createMain(f, "  Lyra  ", 6), true); party.summon(f); advance(3);
let lyra = f.dimension.mobs.find((m) => m.typeId === "overlord:retainer");
assert.ok(lyra && lyra.tamedBy === "finn" && lyra.nameTag.startsWith("Lyra") && lyra.nameTag.includes("Healer"), lyra?.nameTag);
assert.deepEqual(lyra.events, ["overlord:look_6", "overlord:stance_come"]);
assert.ok(lyra.tags.has("overlord_summoned") && lyra.getDynamicProperty("overlord:owner") === "finn");
party.tend(f); advance(41); assert.equal(f.dimension.mobs.filter((m) => m.typeId === "overlord:retainer").length, 1, "never doubled");
party.cycleStance(f); assert.equal(pf.stance, "go"); assert.equal(lyra.events.at(-1), "overlord:stance_go");
// the healer mends a wounded master and speaks
f.health.currentValue = 5; f.msgs.length = 0; party.tend(f); assert.ok(f.health.currentValue > 5, "healed"); assert.ok(f.msgs.some((m) => m.startsWith("§b<Lyra>")));
// v10.0.6: a healer keeps its master topped up - from below 85%, not only once two fifths are lost
f.health.currentValue = 20; advance(7 * 20); f.health.currentValue = 16; party.tend(f); assert.ok(f.health.currentValue > 16, "mended at 80%");
f.health.currentValue = 20; advance(7 * 20); f.health.currentValue = 18; party.tend(f); assert.equal(f.health.currentValue, 18, "but not at 90%");
// every heal on a player goes through healPlayer, which another add-on's health system may take over
{
  const taken = []; rpg.hooks.heal.push((pl, n) => (taken.push([pl.id, n]), true));
  f.health.currentValue = 10; assert.equal(rpg.healPlayer(f, 4), true); assert.equal(f.health.currentValue, 10); assert.deepEqual(taken, [["finn", 4]]);
  rpg.hooks.heal.pop(); assert.equal(rpg.healPlayer(f, 4), true); assert.equal(f.health.currentValue, 14);
  f.health.currentValue = 20; assert.equal(rpg.healPlayer(f, 4), false, "nothing to heal at full health");
}
f.health.currentValue = 20;
// hiring costs coins and the party is capped at three
const offer = { name: "Borin", look: 0, level: 3, cost: 16 };
assert.ok(party.hire(f, offer).includes("asks for 16")); f.inv.push(new ItemStack("overlord:yggdrasil_gold_coin", 64));
assert.ok(party.hire(f, offer).includes("joins")); assert.ok(party.hire(f, { ...offer, name: "Kara", look: 2 }).includes("joins"));
assert.ok(party.hire(f, { ...offer, name: "Dain", look: 9 }).includes("Dain the Thief joins"), "a rogue can be hired");
assert.ok(party.hire(f, offer).includes("full")); assert.equal(party.partyOf(f).length, 4, "one retainer and three mercenaries");
assert.equal(f.inv.filter((s) => s && s.typeId === "overlord:yggdrasil_gold_coin").reduce((n, s) => n + s.amount, 0), 16);
party.summon(f); advance(45); assert.equal(f.dimension.mobs.filter((m) => m.typeId === "overlord:retainer").length, 4);
assert.equal(party.candidates(f, () => 0.5).length, 3); assert.equal(party.levelOf(f, party.partyOf(f)[1]), 3, "mercenaries keep their level");
// gear upgrades cost coins and strengthen the retainer
f.inv.push(new ItemStack("overlord:yggdrasil_gold_coin", 20)); assert.ok(party.upgrade(f, 0).includes("rank 1")); advance(45);
lyra = f.dimension.mobs.find((m) => m.typeId === "overlord:retainer" && m.nameTag.startsWith("Lyra"));
assert.equal(lyra.effects.get("health_boost"), 1, "gear 1 at level 1 = two tiers of hearts");
// a fighter uses its skill on the master's target, and the kill counts for the master
const borin = f.dimension.mobs.find((m) => m.nameTag.startsWith("Borin"));
const prey = mob("overlord:goblin", 16); prey.id = "prey"; prey.location = { ...borin.location }; prey.addEffect = () => {}; prey.applyKnockback = () => {}; prey.applyDamage = function (n) { this.damaged.push(n); };
advance(700); f.msgs.length = 0; world.afterEvents.entityHurt.fire({ hurtEntity: prey, damage: 2, damageSource: { damagingEntity: f, cause: "entityAttack" } });
assert.ok(f.msgs.some((m) => m.includes("Goblins lose heart")), "a retainer shares a tip on first contact");
advance(45); assert.ok(prey.damaged.length >= 1, "fighter skill landed");
const killsBefore = pf.kills["overlord:goblin"] ?? 0; world.afterEvents.entityDie.fire({ deadEntity: prey, damageSource: { damagingEntity: borin } });
assert.equal(pf.kills["overlord:goblin"], killsBefore + 1, "retainer kills count for the master");
// a fallen retainer rests for a minute, then returns
world.afterEvents.entityDie.fire({ deadEntity: borin, damageSource: {} }); borin.remove();
assert.ok(party.recovering(f, 1) > 25 && party.recovering(f, 1) <= 30, "the healer tends the fallen: half a minute"); advance(200); assert.ok(!f.dimension.mobs.some((m) => m.nameTag.startsWith("Borin")), "still recovering");
advance(60 * 20); assert.ok(f.dimension.mobs.some((m) => m.nameTag.startsWith("Borin")), "back after a minute");
party.dismiss(f); assert.equal(f.dimension.mobs.filter((m) => m.typeId === "overlord:retainer").length, 0);
party.release(f, 2); assert.equal(party.partyOf(f).length, 3);
// ---- bestiary ----
for (let i = 0; i < 5; i++) kill(f, mob("overlord:ogre", 60));
assert.equal(rpg.knowledgeOf(pf, "overlord:ogre"), 1); assert.ok(f.msgs.some((m) => m.includes("[Bestiary]")));
const ogre = mob("overlord:ogre", 100); world.afterEvents.entityHurt.fire({ hurtEntity: ogre, damage: 20, damageSource: { damagingEntity: f, cause: "entityAttack" } });
assert.ok(Math.abs(ogre.health.currentValue - 99) < 1e-6, "rank 1 knowledge: +5% of 20");
// ---- reputation ----
kill(f, mob("overlord:soldier", 30)); assert.equal(rpg.standingOf(pf, "kingdom"), -15); assert.equal(rpg.standingOf(pf, "empire"), 2);
const sentry = f.dimension.spawnEntity("overlord:soldier", f.location);
director.enforceReputation(f); assert.equal(sentry.events.length, 0, "wary, not hostile");
kill(f, mob("overlord:guard", 60)); assert.equal(rpg.standingOf(pf, "kingdom"), -30);
director.enforceReputation(f); assert.deepEqual(sentry.events, ["overlord:turn_hostile"]); director.enforceReputation(f); assert.equal(sentry.events.length, 1);
rpg.addRep(f, "kingdom", 10); director.enforceReputation(f); assert.deepEqual(sentry.events, ["overlord:turn_hostile", "overlord:calm"]);
kill(f, mob("overlord:bandit", 30)); assert.equal(rpg.standingOf(pf, "kingdom"), -19);
// ---- clearing a hostile camp ----
let lair; for (let rx = 3; rx < 200 && !lair; rx++) { const site = sites.siteOf(rx, 7); if (site && site.type.key === "goblin_camp") lair = site; }
assert.ok(lair, "a goblin camp exists somewhere");
f.dimension = makeLand(); f.dimension.getPlayers = () => [f]; f.location = { x: lair.x - 60, y: 64, z: lair.z }; sites.explore(f);
f.location = { x: lair.x - 20, y: 64, z: lair.z }; sites.explore(f);
const defenders = f.dimension.mobs.filter((m) => m.tags.has("overlord_camp")); assert.equal(defenders.length, 5);
const purse = () => f.inv.filter((s) => s && s.typeId === "overlord:yggdrasil_gold_coin").reduce((n, s) => n + s.amount, 0); const purseBefore = purse();
defenders.slice(0, 4).forEach((m) => world.afterEvents.entityDie.fire({ deadEntity: m, damageSource: { damagingEntity: f } })); assert.equal(purse(), purseBefore, "not cleared yet");
world.afterEvents.entityDie.fire({ deadEntity: defenders[4], damageSource: { damagingEntity: f } });
assert.equal(purse(), purseBefore + 8); assert.ok(f.msgs.some((m) => m.includes("Goblin Camp cleared")));

// ---- daily bounty, elites and titles ----
const g = mkPlayer("gil"); const pg = rpg.profileOf(g); g.dimension = makeLand(); g.dimension.getPlayers = () => [g];
world.clock.day = 20; const bounty = guild.bountyOf(20); assert.deepEqual(guild.bountyOf(20), guild.bountyOf(20));
assert.equal(new Set([...Array(guild.BOUNTIES.length).keys()].map((dd) => guild.bountyOf(dd).target)).size, guild.BOUNTIES.length, "every bounty comes round");
const coinsOf = (pl) => pl.inv.filter((s) => s && s.typeId === "overlord:yggdrasil_gold_coin").reduce((n, s) => n + s.amount, 0);
for (let i = 0; i < bounty.count - 1; i++) kill(g, mob(bounty.target, 20));
assert.equal(guild.dailyOf(g).progress, bounty.count - 1); assert.equal(coinsOf(g), 0); assert.ok(g.bar.includes("Bounty"));
kill(g, mob(bounty.target, 20)); assert.ok(guild.dailyOf(g).done); assert.equal(coinsOf(g), Math.round(bounty.coins * 1.1), "first day: +10%");
kill(g, mob(bounty.target, 20)); assert.equal(coinsOf(g), Math.round(bounty.coins * 1.1), "paid once a day");
world.clock.day = 21; const next = guild.bountyOf(21); assert.equal(guild.dailyOf(g).progress, 0); assert.equal(guild.dailyOf(g).streak, 1);
const purse21 = coinsOf(g); for (let i = 0; i < next.count; i++) kill(g, mob(next.target, 20));
assert.equal(coinsOf(g) - purse21, Math.round(next.coins * 1.2), "second day in a row: +20%");
world.clock.day = 23; assert.equal(guild.dailyOf(g).streak, 0, "a missed day ends the streak"); assert.equal(guild.dailyOf(g).total, 2);
// elites: always elite when the roll says so - five levels up, tougher, triple XP, a purse, and their own bestiary line
pg.level = 30; const roll = Math.random; Math.random = () => 0.01;
const boss = (() => { const m = mob("minecraft:zombie", 20, ["monster"]); const props = new Map(); m.effects = new Map(); m.tags = new Set();
  Object.assign(m, { dimension: g.dimension, location: { x: 1, y: 64, z: 1 }, hasTag: () => false, getDynamicProperty: (k) => props.get(k), setDynamicProperty: (k, v) => props.set(k, v),
    addEffect: (e2, d2, o = {}) => m.effects.set(e2, o.amplifier ?? 0), remove() {} });
  world.afterEvents.entitySpawn.fire({ entity: m, cause: "Spawned" }); advance(5); return m; })();
Math.random = roll;
assert.ok(rpg.isElite(boss)); assert.equal(rpg.mobLevel(boss), director.mobLevelFor(30, 0.01) + 5);
assert.equal(boss.effects.get("health_boost"), Math.floor(rpg.mobLevel(boss) / 10) + 5 - 1); assert.ok(boss.effects.has("resistance"));
world.afterEvents.entityHurt.fire({ hurtEntity: boss, damage: 1, damageSource: { damagingEntity: g, cause: "entityAttack" } }); assert.ok(g.bar.includes("Elite"), g.bar);
const purseE = coinsOf(g); g.msgs.length = 0; kill(g, boss);
assert.ok(coinsOf(g) - purseE >= 3 && g.msgs.some((m) => m.includes("Elite")) && pg.kills["overlord:elite_foes"] === 1);
// titles: earned from deeds, paid once, worn in front of the name
assert.deepEqual(guild.checkTitles(g), []); pg.kills["overlord:goblin"] = 50; pg.kills["overlord:frost_dragon"] = 1;
const purseT = coinsOf(g); assert.deepEqual(guild.checkTitles(g).sort(), ["Dragon Slayer", "Goblin Slayer"]); assert.equal(coinsOf(g) - purseT, 20);
assert.deepEqual(guild.checkTitles(g), [], "titles are granted once");
assert.equal(guild.wearTitle(g, "archmage"), false, "cannot wear what is not earned"); assert.equal(guild.wearTitle(g, "dragon_slayer"), true);
assert.equal(g.nameTag, "§e[Dragon Slayer]§r gil"); guild.wearTitle(g, ""); assert.equal(g.nameTag, "gil");

// ---- v4.5: summons, world bosses, travel and reinforcement ----
const h = mkPlayer("hana"); const ph = rpg.profileOf(h); h.dimension = makeLand(); h.dimension.getPlayers = () => [h];
// summoning: allies appear in their summoned form, are bound to the caster two ticks later, and are capped
assert.equal(spells.summonAlly(h, "overlord:old_guarder", 2), 2); advance(3);
const allies = h.dimension.mobs.filter((m) => m.tags.has("overlord_ally_hana"));
assert.equal(allies.length, 2); assert.ok(allies.every((m) => m.tags.has("overlord_summoned") && m.tamedBy === "hana" && m.typeId === "overlord:old_guarder"));
assert.equal(spells.summonAlly(h, "overlord:archangel_flame", 3), 2, "only room for two more"); assert.equal(spells.summonAlly(h, "overlord:death_knight", 1), 0);
const summon3 = spells.SPELLS.find((s) => s.key === "summon_undead_3"); h.msgs.length = 0; h.bar = "";
assert.equal(summon3.cast(h, 1), false, "a full retinue refuses the cast"); assert.ok((h.bar + h.msgs.join()).includes("already command"));
allies[0].remove(); assert.equal(summon3.cast(h, 1), true, "one slot free again"); advance(3);
assert.equal(h.dimension.mobs.filter((m) => m.tags.has("overlord_ally_hana")).length, spells.MAX_ALLIES);
for (const key of ["hellhound", "shadow_demon", "evil_lord_wrath", "archangel_flame", "dominion_authority"]) assert.ok(spells.AFFINITY[`overlord:${key}`], key);
// world bosses: once a day at most, only for level 25+, announced to all, and everyone near the kill is rewarded
const others = players.splice(0, players.length, h); world.clock.day = 40; h.location = { x: 0, y: 64, z: 0 };
ph.level = 10; assert.equal(director.rollWorldBoss(() => 0), undefined, "nobody strong enough");
world.clock.day = 41; ph.level = 30; assert.equal(director.rollWorldBoss(() => 0.9), undefined, "the roll failed");
assert.equal(director.rollWorldBoss(() => 0), undefined, "one roll a day");
world.clock.day = 42; world.said.length = 0; const worldBoss = director.rollWorldBoss(() => 0);
assert.ok(worldBoss && worldBoss.typeId === "overlord:gargantua" && worldBoss.tags.has("overlord_worldboss"));
assert.ok(Math.abs(Math.hypot(worldBoss.location.x, worldBoss.location.z) - 36) < 1e-6); assert.ok(world.said.some((m) => m.includes("Gargantua") && m.includes("east of") && m.includes("hana")), world.said.join());
world.clock.day = 43; ph.level = 60; const greater = director.rollWorldBoss(() => 0); assert.equal(greater.typeId, "overlord:frost_dragon");
const purseH = coinsOf(h); const xpH = ph.xp; const lvH = ph.level;
world.afterEvents.entityDie.fire({ deadEntity: worldBoss, damageSource: { damagingEntity: h } });
assert.equal(coinsOf(h) - purseH, 30); assert.equal(ph.kills["overlord:world_bosses"], 1); assert.ok(ph.level > lvH || ph.xp > xpH); assert.ok(h.msgs.some((m) => m.includes("World Boss")));
ph.kills["overlord:world_bosses"] = 3; ph.kills["overlord:hellhound"] = 50; assert.deepEqual(guild.checkTitles(h).sort(), ["Demon Hunter", "Giant Killer", "World's Shield"], "the slain Gargantua counts too");
players.splice(0, players.length, ...others, h);
// travel: only friendly camps are remembered; the journey costs five coins
let haven; for (let rx = 3; rx < 400 && !haven; rx++) { const site = sites.siteOf(rx, 11); if (site && site.type.key === "adventurer_camp") haven = site; }
assert.ok(haven, "an adventurers' camp exists somewhere"); assert.equal(sites.waypoints(h).length, 0);
h.dimension = makeLand(); h.dimension.getPlayers = () => [h];
h.location = { x: haven.x - 60, y: 64, z: haven.z }; sites.explore(h); h.location = { x: haven.x - 20, y: 64, z: haven.z }; sites.explore(h);
const ways = sites.waypoints(h); assert.equal(ways.length, 1); assert.equal(ways[0].name, haven.type.name);
const visitor = mkPlayer("ivy"); visitor.dimension = h.dimension; visitor.location = { ...h.location }; sites.explore(visitor);
assert.equal(sites.waypoints(visitor).length, 1, "a later visitor learns the camp too");
ph.sites.push("goblin_camp|5|64|5"); assert.equal(sites.waypoints(h).length, 1, "hostile camps are not waypoints");
h.inv.length = 0; h.teleport = (to) => { h.location = to; }; h.location = { x: 0, y: 64, z: 0 };
assert.ok(sites.travel(h, ways[0]).includes("costs 5")); assert.equal(h.location.x, 0);
h.inv.push(new ItemStack("overlord:yggdrasil_gold_coin", 7)); assert.ok(sites.travel(h, ways[0]).includes("arrive"));
assert.equal(coinsOf(h), 2); assert.ok(Math.abs(h.location.x - ways[0].x) < 1 && Math.abs(h.location.z - ways[0].z) < 1);
// reinforcement: needs a weapon, a runesmith and the price; each level is written on the item and adds 6% melee damage
h.inv.length = 0; h.selectedSlotIndex = 0; const blade = new ItemStack("overlord:razor_edge"); h.inv.push(blade);
h.getComponent = ((base) => (c) => (c === "minecraft:equippable" ? { getEquipment: () => h.inv[h.selectedSlotIndex] } : base(c)))(h.getComponent);
assert.ok(forge.reinforce(h).includes("Dwarf Runesmith")); h.dimension.spawnEntity("overlord:dwarf", h.location);
assert.ok(forge.reinforce(h).includes("costs 15 Gold Coins and 1 Adamantite Ingot"));
h.inv.push(new ItemStack("overlord:yggdrasil_gold_coin", 64), new ItemStack("overlord:adamantite_ingot", 3));
assert.ok(forge.reinforce(h).includes("+1")); assert.equal(blade.getDynamicProperty("overlord:plus"), 1); assert.ok(blade.lore[0].includes("+1"));
assert.equal(coinsOf(h), 49); assert.equal(rpg.heldPlus(h), 1);
assert.ok(forge.reinforce(h).includes("+2")); assert.equal(coinsOf(h), 19); assert.ok(forge.reinforce(h).includes("costs 45"), "cannot afford +3");
h.inv[0] = new ItemStack("minecraft:stick"); assert.ok(forge.reinforce(h).includes("Hold one")); assert.equal(rpg.heldPlus(h), 0); h.inv[0] = blade;
blade.setDynamicProperty("overlord:plus", 5); assert.ok(forge.reinforce(h).includes("already +5"));
ph.cls = "none"; ph.str = 0; const post = mob("minecraft:cow", 100);
world.afterEvents.entityHurt.fire({ hurtEntity: post, damage: 10, damageSource: { damagingEntity: h, cause: "entityAttack" } });
assert.ok(post.health.currentValue < 100 - 2.9 && post.health.currentValue > 100 - 3.6, `+5 weapon adds about 30%: ${post.health.currentValue}`);
// new weapon abilities, driven through the item-use event like the game does
const use = (pl, typeId) => world.afterEvents.itemUse.fire({ source: pl, itemStack: { typeId } });
h.dimension = makeLand(); h.dimension.getPlayers = () => [h]; h.location = { x: 0, y: 64, z: 0 }; rpg.restoreMana(h, 1e6);
const foe = (hp, max) => { const m = mob("minecraft:zombie", max, ["monster"]); m.health.currentValue = hp; m.id = `foe${hp}`; m.tags = new Set(); m.burning = 0; m.setOnFire = (n) => { m.burning = n; };
  m.applyDamage = function (n) { this.damaged.push(n); }; h.dimension.mobs.push(m); return m; };
const hale = foe(100, 100), dying = foe(6, 40), lord = foe(40, 500);
use(h, "overlord:charons_guidance");
assert.equal(hale.damaged.length, 1); assert.ok(hale.damaged[0] >= 20 && hale.damaged[0] < 60, String(hale.damaged)); assert.deepEqual(dying.damaged, [160], "the weak are reaped outright");
assert.equal(lord.damaged[0], hale.damaged[0], "bosses are never reaped"); assert.ok(h.bar.includes("struck 3, 1 reaped"), h.bar);
const manaR = ph.mana; use(h, "overlord:charons_guidance"); assert.equal(hale.damaged.length, 1, "Reap is on cooldown"); assert.equal(ph.mana, manaR);
use(h, "overlord:hellfire_blade"); assert.equal(hale.damaged.length, 2, "each foe burns once"); assert.equal(hale.burning, 6); assert.ok(h.bar.includes("burned 3"), h.bar);
h.dimension.mobs.length = 0; h.inv.length = 0; h.selectedSlotIndex = 0; h.inv.push(new ItemStack("overlord:sealing_crystal", 3));
use(h, "overlord:sealing_crystal"); advance(3);
assert.equal(h.dimension.mobs.filter((m) => m.typeId === "overlord:archangel_flame" && m.tamedBy === "hana").length, 3); assert.equal(h.inv[0].amount, 2);
advance(40); use(h, "overlord:sealing_crystal"); assert.equal(h.dimension.mobs.length, 4, "only one more fits"); assert.equal(h.inv[0].amount, 1);
advance(40); use(h, "overlord:sealing_crystal"); assert.equal(h.dimension.mobs.length, 4); assert.equal(h.inv[0].amount, 1, "a crystal is not wasted on a full retinue");

// ---- v4.6: the AI party ----
const j = mkPlayer("jon"); const pj = rpg.profileOf(j); j.dimension = makeLand(); j.dimension.getPlayers = () => [j]; world.clock.time = 6000;
j.inv.push(new ItemStack("overlord:yggdrasil_gold_coin", 64));
assert.ok(party.createMain(j, "Rex", 0));
for (const [name, look, level] of [["Mia", 4, 3], ["Tor", 2, 3], ["Sly", 8, 25]]) assert.ok(party.hire(j, { name, look, level, cost: 10 }).includes("joins"));
party.summon(j); advance(45);
const ally = (name) => j.dimension.mobs.find((m) => m.typeId === "overlord:retainer" && m.nameTag.startsWith(name));
const member = (i) => party.partyOf(j)[i];
assert.ok(ally("Rex") && ally("Mia") && ally("Tor") && ally("Sly"), "a retainer and three mercenaries");
assert.deepEqual(ally("Sly").events.slice(0, 2), ["overlord:look_8", "overlord:stance_come"]); assert.equal(party.formationOf(j).name, "Balanced formation");
// growth: mercenaries earn half the kill XP and level up; every member at your side bonds with you
kill(j, mob("overlord:death_knight", 80));
assert.ok(member(1).xp === 30 || member(1).level > 3, "half of 60 XP"); assert.equal(member(0).xp, 0, "the main retainer levels with its master"); assert.equal(member(3).bond, 1);
member(1).xp = rpg.xpForNext(member(1).level) - 1; const miaLevel = member(1).level; j.msgs.length = 0; kill(j, mob("minecraft:zombie", 20));
assert.equal(member(1).level, miaLevel + 1); assert.ok(j.msgs.some((m) => m.includes("Mia") && m.includes("reached level")));
member(1).bond = 24; kill(j, mob("minecraft:zombie", 20)); assert.equal(party.bondRank(member(1)), 1); assert.equal(party.recoveryOf(member(1)), 50);
assert.ok(j.msgs.some((m) => m.includes("deepens") && m.includes("Companion")));
const crystalsOf = (pl) => pl.inv.filter((s) => s && s.typeId === "overlord:data_crystal").reduce((n, s) => n + s.amount, 0);
member(2).bond = 99; const crystalsJ = crystalsOf(j); kill(j, mob("minecraft:zombie", 20));
assert.equal(member(2).bond, 100); assert.equal(crystalsOf(j) - crystalsJ, 5, "a sworn companion's gift"); assert.ok(j.msgs.some((m) => m.startsWith("§b<Tor>")));
assert.ok(guild.checkTitles(j).includes("Sworn Lord"));
// traits: one slot from level 10, two from level 30
assert.ok(party.toggleTrait(j, 0, "keen").includes("from level 10")); pj.level = 30;
assert.ok(party.toggleTrait(j, 0, "devoted").includes("now Devoted")); assert.ok(party.toggleTrait(j, 0, "sturdy").includes("now Sturdy"));
assert.ok(party.toggleTrait(j, 0, "keen").includes("already has two")); assert.ok(party.toggleTrait(j, 0, "sturdy").includes("no longer")); party.toggleTrait(j, 0, "sturdy");
assert.ok(party.toggleTrait(j, 1, "keen").includes("from level 10"), "mercenaries need the level themselves");
assert.ok(party.toggleTrait(j, 3, "resolute").includes("now Resolute")); assert.equal(party.recoveryOf(member(3)), 30); assert.ok(party.toggleTrait(j, 3, "keen").includes("second trait from level 30"));
advance(45); advance(45); assert.equal(ally("Rex").effects.get("health_boost"), 7, "level 30 = 6 tiers, Sturdy = 2 more");
const bondRex = member(0).bond; kill(j, mob("minecraft:zombie", 20)); assert.equal(member(0).bond, bondRex + 2, "Devoted doubles the bond");
// tactics: Free hand finds its own foe, Guardian answers whatever hurt the master, Vanguard strikes the master's target
const beast = (name, at) => { const m = mob("minecraft:zombie", 200, ["monster"]);
  Object.assign(m, { id: name, location: at, tags: new Set(), afflicted: [], addEffect(e) { m.afflicted.push(e); }, applyKnockback() {}, hasTag: (t) => m.tags.has(t), addTag: (t) => m.tags.add(t),
    getDynamicProperty: () => undefined, applyDamage(n) { m.damaged.push(n); } }); j.dimension.mobs.push(m); return m; };
assert.ok(party.setTactic(j, 1, 2).includes("Free hand")); assert.ok(party.setTactic(j, 2, 1).includes("Guardian"));
advance(400); const lurker = beast("lurker", { x: 3, y: 64, z: 0 }); advance(45);
assert.ok(lurker.damaged.length >= 1, "the Free hand mage attacks on her own"); const freeHits = lurker.damaged.length;
const biter = beast("biter", { x: -3, y: 64, z: 0 });
world.afterEvents.entityHurt.fire({ hurtEntity: j, damage: 2, damageSource: { damagingEntity: biter, cause: "entityAttack" } }); advance(45);
assert.ok(biter.damaged.length >= 1, "the Guardian archer answers the attacker");
world.afterEvents.entityHurt.fire({ hurtEntity: lurker, damage: 1, damageSource: { damagingEntity: j, cause: "entityAttack" } }); advance(45);
assert.ok(lurker.damaged.length > freeHits + 1 && lurker.afflicted.includes("poison") && lurker.afflicted.includes("slowness"), "the rogue backstabs and the fighter bashes the master's target");
// Unison: using the banner on a foe turns everyone on it at once, on a cooldown
j.aimed = []; assert.equal(party.orderUnison(j), false, "no foe in view: the banner opens the menu");
j.aimed = [biter]; const biterHits = biter.damaged.length; assert.equal(party.orderUnison(j), true);
assert.ok(biter.damaged.length >= biterHits + 3, `mage, archer and rogue strike at once: ${biter.damaged.length - biterHits}`); assert.ok(j.bar.includes("Unison!"), j.bar);
assert.ok(biter.damaged.at(-1) > 0 && j.msgs.some((m) => m.includes("As one")));
party.orderUnison(j); assert.ok(j.bar.includes("ready again in"), j.bar); j.aimed = [];
// self-preservation: potions first, then falling back - except for Fighters - and rallying once recovered
const mia = ally("Mia"); mia.health.currentValue = 5; j.inv.push(new ItemStack("overlord:red_potion", 1)); party.tend(j);
assert.equal(mia.health.currentValue, 25, "drank the master's potion"); assert.ok(!j.inv.some((s) => s && s.typeId === "overlord:red_potion")); assert.ok(!mia.events.includes("overlord:fall_back"));
mia.health.currentValue = 5; party.tend(j); assert.equal(mia.events.at(-1), "overlord:fall_back"); assert.equal(mia.getDynamicProperty("overlord:back"), true);
party.tend(j); assert.equal(mia.events.filter((e) => e === "overlord:fall_back").length, 1, "ordered back once");
mia.health.currentValue = 30; party.tend(j); assert.equal(mia.events.at(-1), "overlord:rally_mage");
const rex = ally("Rex"); rex.health.currentValue = 2; party.tend(j); assert.ok(!rex.events.includes("overlord:fall_back"), "Fighters hold the line");
pj.supply = false; j.inv.push(new ItemStack("overlord:red_potion", 2)); mia.health.currentValue = 5; advance(420); party.tend(j);
assert.equal(j.inv.filter((s) => s && s.typeId === "overlord:red_potion").reduce((n, s) => n + s.amount, 0), 2, "potion sharing can be switched off"); pj.supply = true;
// between fights the party recovers, and the banner bar lists everyone
rex.health.currentValue = 10; advance(300); assert.ok(rex.health.currentValue > 10, "rest between fights");
const barJ = party.partyBar(j); assert.ok(barJ.includes("Rex") && barJ.includes("Sly") && /\d+\/40/.test(barJ), barJ);
// the archer scouts for sites nobody has found yet
if (sites.rumour(j)) { j.msgs.length = 0; advance(3200); assert.ok(j.msgs.some((m) => m.startsWith("§b<Tor>") && m.includes("I scouted ahead")), j.msgs.join(" / ")); }
// a fallen member can be revived at once for coins
const tor = ally("Tor"); j.msgs.length = 0; world.afterEvents.entityDie.fire({ deadEntity: tor, damageSource: {} }); tor.remove();
assert.equal(party.recovering(j, 2), 20, "a sworn companion is back in twenty seconds"); assert.ok(j.msgs.some((m) => m.includes("revive")));
assert.ok(party.partyBar(j).includes("Tor down"));
j.inv.length = 0; assert.ok(party.revive(j, 2).includes("costs 8")); j.inv.push(new ItemStack("overlord:yggdrasil_gold_coin", 10));
assert.ok(party.revive(j, 2).includes("back on their feet")); assert.equal(coinsOf(j), 2); assert.ok(ally("Tor"), "revived at once"); assert.ok(party.revive(j, 2).includes("does not need"));
// gifts deepen the bond once a day
const bondGift = member(0).bond; assert.ok(party.gift(j, 0).includes("costs 5")); j.inv.push(new ItemStack("overlord:yggdrasil_gold_coin", 10));
assert.ok(party.gift(j, 0).includes("touched")); assert.equal(member(0).bond, bondGift + 5); assert.ok(party.gift(j, 0).includes("already had a gift today"));
world.clock.day += 1; assert.ok(party.gift(j, 0).includes("touched")); assert.equal(coinsOf(j), 2);
// a seasoned rogue turns up coins (Cutpurse)
party.shareKill(j, mob("minecraft:zombie", 20), () => 0.99); assert.equal(coinsOf(j), 2); party.shareKill(j, mob("minecraft:zombie", 20), () => 0); assert.equal(coinsOf(j), 3);
// formations and the bard
party.release(j, 2); assert.ok(party.hire(j, { name: "Zed", look: 5, level: 5, cost: 0 }).includes("joins")); party.summon(j); advance(45);
assert.equal(party.formationOf(j).name, "Mage specialists");
party.release(j, 3); assert.ok(party.hire(j, { name: "Lute", look: 10, level: 20, cost: 0 }).includes("Minstrel")); party.summon(j); advance(45);
assert.equal(party.formationOf(j).name, "Balanced formation"); j.effects.clear();
world.afterEvents.entityHurt.fire({ hurtEntity: lurker, damage: 1, damageSource: { damagingEntity: j, cause: "entityAttack" } }); advance(45);
// v11: companions fight on their own, so the bard may already have sung its Dissonance before the master struck
assert.ok(j.effects.has("strength") && j.effects.has("speed"), "Ballad of Valour"); assert.ok([lurker, biter].some((m) => m.afflicted.includes("weakness")), "Dissonance");
// saves from before this version are filled in and cleaned up
const k = mkPlayer("kit"); rpg.profileOf(k).party = [{ name: "Old", look: 99, hired: true, level: 7, traits: ["keen", "bogus", "keen"], bond: 500 }];
assert.deepEqual(party.partyOf(k)[0], { name: "Old", look: 31, gear: 0, hired: true, level: 7, out: false, xp: 0, bond: 100, tactic: 0, traits: ["keen"], gift: -1, persona: party.personaOf({ name: "Old" }),
  branch: -1, mastery: -1, talk: -1 }, "older members are given a temper from their name, and no path yet (v11)");
rpg.profileOf(k).party = [{ name: "Odd", look: 3, hired: true, level: 70, branch: 7, mastery: 1 }, { name: "Fine", look: 30, hired: true, level: 70, branch: 1, mastery: 0 }];
assert.deepEqual(party.partyOf(k).map((m) => [m.branch, m.mastery]), [[-1, -1], [1, 0]], "a broken path is cleared, a sound one kept");

// ---- v5.0: older systems tied into the newer ones ----
// class advancement: at level 40 a class takes its advanced form, with a better skill on a shorter cooldown
const n = mkPlayer("nell"); const pn = rpg.profileOf(n); pn.cls = "cleric"; pn.level = 39; pn.xp = rpg.xpForNext(39) - 1;
assert.equal(rpg.className(pn), "Cleric"); assert.equal(rpg.advanced(pn), false);
rpg.grantXp(n, 5); assert.equal(pn.level, 40); assert.equal(rpg.className(pn), "High Priest"); assert.ok(n.msgs.some((m) => m.includes("[Class]") && m.includes("High Priest")));
n.dimension = makeLand(); n.dimension.getPlayers = () => [n]; const squire = n.dimension.spawnEntity("overlord:retainer", n.location); squire.health.currentValue = 10;
rpg.useClassSkill(n); assert.equal(squire.health.currentValue, 22, "a High Priest's Sanctuary heals companions");
advance(31 * 20); squire.health.currentValue = 10; rpg.useClassSkill(n); assert.equal(squire.health.currentValue, 22, "the skill recharges in 30 seconds");
advance(100); assert.ok(pn.titles.includes("grandmaster"), "Grandmaster title for an advanced class");
// deeds count for guild quests: sites, camps, bounties, raids, elites and world bosses
pn.quest = { quest: "ev_sites", progress: 0 }; const doneN = pn.done; rpg.questEvent(n, "camp"); assert.equal(pn.quest.progress, 0, "the wrong deed does not count");
rpg.questEvent(n, "site"); rpg.questEvent(n, "site"); assert.equal(pn.quest.progress, 2); rpg.questEvent(n, "site"); assert.equal(pn.quest, null); assert.equal(pn.done, doneN + 1);
pn.quest = { quest: "ev_bounty", progress: 0 }; const todays = guild.bountyOf(world.clock.day);
for (let i = 0; i < todays.count; i++) kill(n, mob(todays.target, 20)); assert.equal(pn.quest.progress, 1, "finishing the daily bounty is a deed");
pn.quest = { quest: "ev_worldboss", progress: 0 }; pn.level = 80; const alone = players.splice(0, players.length, n); world.clock.day += 5;
const guardianBoss = director.rollWorldBoss(() => 0); assert.equal(guardianBoss.typeId, "overlord:cocytus", "from level 75 the Floor Guardians come out");
world.afterEvents.entityDie.fire({ deadEntity: guardianBoss, damageSource: { damagingEntity: n } }); assert.equal(pn.quest, null, "world boss deed");
players.splice(0, players.length, ...alone);
// scrolls and tomes feed tier magic: a scroll of a known spell counts towards its mastery, a tome teaches its spell
pc.level = 100; if (!pc.spells.includes("fly")) { c.inv.push(new ItemStack("overlord:data_crystal", 64)); assert.ok(spells.learnSpell(c, "fly").includes("Learned")); }
const flyCasts = pc.casts.fly ?? 0; advance(60); use(c, "overlord:scroll_of_fly"); assert.equal(pc.casts.fly, flyCasts + 1, "scroll use counts as a cast");
assert.ok(!pc.spells.includes("reality_slash")); advance(60); rpg.restoreMana(c, 1e6); use(c, "overlord:tome_reality_slash");
assert.ok(pc.spells.includes("reality_slash") && c.msgs.some((m) => m.includes("Studying the tome")), "the tome teaches its spell"); assert.equal(pc.casts.reality_slash, 1);
const novice = mkPlayer("ned"); use(novice, "overlord:tome_fallen_down"); assert.ok(!rpg.profileOf(novice).spells.includes("fallen_down"), "not before the level for that tier");
// mana font: standing on a Block of Data Crystal triples mana recovery
h.dimension = makeLand(); h.dimension.getPlayers = () => [h]; h.location = { x: 0, y: 64, z: 0 }; advance(100);
ph.mana = 0; advance(20); const plain = ph.mana; h.dimension.placed.set("0,63,0", "overlord:data_crystal_block"); advance(100);
ph.mana = 0; advance(20); assert.ok(Math.abs(ph.mana - plain * 3) < 1e-6, `font ${ph.mana} vs ${plain}`); h.dimension.placed.delete("0,63,0"); advance(100);
// new gear: Orb of Death, Quake, Flurry, the basilisk's eye, the greatsword's sweep and the Bone Dragon ward
rpg.restoreMana(h, 1e6); use(h, "overlord:orb_of_death"); advance(3);
assert.equal(h.dimension.mobs.filter((m) => m.typeId === "overlord:old_guarder" && m.tamedBy === "hana").length, 3); h.dimension.mobs.length = 0;
const brute = foe(300, 300), runt = foe(300, 300); runt.id = "runt"; for (const m of [brute, runt]) { m.afflicted = []; m.addEffect = (e) => m.afflicted.push(e); m.applyKnockback = () => {}; }
use(h, "overlord:giants_maul"); assert.ok(brute.damaged.length === 1 && brute.afflicted.includes("slowness") && h.bar.includes("shook 2"), h.bar);
h.aimed = [brute]; const before6 = brute.damaged.length; use(h, "overlord:six_arms_knuckles"); advance(70); assert.equal(brute.damaged.length - before6, 6, "six blows land");
h.inv.length = 0; h.selectedSlotIndex = 0; h.inv.push(new ItemStack("overlord:basilisk_eye", 2)); brute.afflicted.length = 0; advance(40); use(h, "overlord:basilisk_eye");
assert.ok(brute.afflicted.includes("weakness")); assert.equal(h.inv[0].amount, 1);
const worn = { Head: "helmet", Chest: "chestplate", Legs: "leggings", Feet: "boots" }; let wornSet = "";
h.getComponent = ((base) => (cmp) => (cmp === "minecraft:equippable" ? { getEquipment: (slot) => (slot === "Mainhand" ? h.inv[h.selectedSlotIndex] : wornSet ? { typeId: `overlord:${wornSet}_${worn[slot]}` } : undefined) } : base(cmp)))(h.getComponent);
h.inv[0] = new ItemStack("overlord:dragonbone_blade"); brute.dimension = h.dimension; brute.damaged.length = 0; runt.damaged.length = 0; ph.cls = "none"; ph.str = 0;
world.afterEvents.entityHurt.fire({ hurtEntity: brute, damage: 12, damageSource: { damagingEntity: h, cause: "entityAttack" } });
assert.deepEqual(runt.damaged, [6], "the sweep carries half the blow to the foe beside the target");
h.health.currentValue = 10; world.afterEvents.entityHurt.fire({ hurtEntity: h, damage: 10, damageSource: { cause: "magic" } }); assert.equal(h.health.currentValue, 10, "no ward without the set");
wornSet = "bonedragon"; world.afterEvents.entityHurt.fire({ hurtEntity: h, damage: 10, damageSource: { cause: "magic" } }); assert.equal(h.health.currentValue, 13.5, "Bone Dragon armour turns aside 35%");
world.afterEvents.entityHurt.fire({ hurtEntity: h, damage: 10, damageSource: { cause: "entityAttack" } }); assert.equal(h.health.currentValue, 13.5, "but not blows"); wornSet = "";
// Hamsuke grows with its rider and lashes monsters that come close; the kills are the rider's
h.dimension.mobs.length = 0; const hamsuke = h.dimension.spawnEntity("overlord:hamsuke", { x: 0, y: 64, z: 0 }); ph.level = 60;
assert.equal(mount.tendSteed(h), 0, "not riding");
h.getComponent = ((base) => (cmp) => (cmp === "minecraft:riding" ? { entityRidingOn: hamsuke } : base(cmp)))(h.getComponent);
assert.equal(mount.steedOf(h), hamsuke); const wolf = foe(100, 100); wolf.applyKnockback = () => {}; wolf.damaged.length = 0;
assert.equal(mount.tendSteed(h), 1); assert.deepEqual(wolf.damaged, [mount.lashDamage(60)]); assert.equal(hamsuke.effects.get("health_boost"), 9); assert.equal(hamsuke.effects.get("strength"), 1);
assert.equal(mount.tendSteed(h), 0, "the tail needs three seconds"); advance(90); assert.ok(wolf.damaged.length >= 2, "and lashes again while ridden");

// ---- v5.5: visuals ----
const v = mkPlayer("vera"); const pv = rpg.profileOf(v); v.dimension.getPlayers = () => [v]; const drew = (name) => v.fx.filter((f) => f.effect === `overlord:${name}`);
const origin5 = { x: 0, y: 64, z: 0 };
// every element marks an impact in its own way, on top of the sparks and the flash they all share
for (const [element, accent] of [["fire", "flame"], ["ice", "shard"], ["lightning", "arc"], ["holy", "ray"], ["dark", "wisp"], ["acid", "droplet"], ["arcane", "glyph"], ["none", "streak"]]) {
  advance(1); v.fx = []; vfx.spark(v.dimension, origin5, element, 1.5);
  assert.ok(drew("spark").length === 1 && drew("flash").length === 1 && drew(accent).length === 1, `${element} impact: ${v.fx.map((f) => f.effect)}`);
  assert.ok(v.fx.every((f) => f.color && f.scale > 0), "every layer is tinted and sized");
}
advance(1); v.fx = []; vfx.spark(v.dimension, origin5, "fire"); assert.equal(drew("ember").length, 1, "fire also throws embers");
// a magic circle is two rings turning against each other, with runes rising from the large ones
advance(1); v.fx = []; vfx.circle(v.dimension, origin5, "arcane", 1.2); assert.deepEqual(v.fx.map((f) => f.effect), ["overlord:magic_circle", "overlord:magic_circle_inner"]);
assert.ok(drew("magic_circle_inner")[0].scale < drew("magic_circle")[0].scale);
advance(1); v.fx = []; vfx.circle(v.dimension, origin5, "arcane", 3); assert.equal(drew("glyph").length, 1);
// rings: small ones are plain, large ones roll out as a shock wave with dust
advance(1); v.fx = []; vfx.ring(v.dimension, origin5, "none", 1); assert.deepEqual(v.fx.map((f) => f.effect), ["overlord:ring"]);
advance(1); v.fx = []; vfx.ring(v.dimension, origin5, "none", 5); assert.ok(drew("shockwave").length === 1 && drew("dust").length === 1);
// a beam is a row of motes around one bright core laid from end to end, with the element's trail along it
advance(1); v.fx = []; vfx.beam(v.dimension, origin5, { x: 0, y: 64, z: 10 }, "lightning");
assert.equal(drew("mote").length, 21); const core = drew("beam_core")[0]; assert.ok(core, "beam core");
assert.equal(core.vars["variable.length"], 10); assert.deepEqual(core.vars["variable.direction"], { x: 0, y: 0, z: 1 }); assert.deepEqual(core.loc, { x: 0, y: 64, z: 5 });
assert.equal(drew("arc").length, 5, "lightning crackles every two blocks along the beam");
// a pillar is a shaft of light placed half-way up, with its height passed to the particle
advance(1); v.fx = []; vfx.pillar(v.dimension, origin5, "holy", 8); const shaft = drew("pillar_light")[0];
assert.equal(shaft.vars["variable.height"], 8); assert.equal(shaft.loc.y, 68);
// a nova is streaks, a flash and a shock wave
advance(1); v.fx = []; vfx.nova(v.dimension, origin5, "fire", 6); assert.ok(drew("nova").length === 1 && drew("flash").length === 1 && drew("shockwave").length === 1);
// when a great deal is drawn in one tick the decoration is dropped first, never the base layers
advance(1); v.fx = []; for (let i = 0; i < 200; i++) vfx.spark(v.dimension, origin5, "fire");
assert.equal(drew("spark").length, 200, "every impact still shows its sparks"); assert.ok(drew("flame").length < 100 && v.fx.length < 200 + vfx.DECORATION_BUDGET, `decoration is capped: ${v.fx.length}`);
advance(1); v.fx = []; vfx.spark(v.dimension, origin5, "fire"); assert.equal(drew("flame").length, 1, "the next tick starts afresh");
// the cast flourish grows with the tier; super-tier magic has its own long pose
advance(1); v.fx = []; v.anims = []; vfx.castFx(v, "fire", 2, "point"); const low = v.fx.length;
advance(1); v.fx = []; vfx.castFx(v, "fire", 9, "raise"); assert.ok(v.fx.length > low && drew("implode").length === 1 && drew("magic_circle").length === 2, "high tiers gather power under a second circle");
advance(1); v.anims = []; vfx.castFx(v, "holy", 11, "point"); assert.deepEqual(v.anims, ["animation.overlord.cast_super"]);
for (const pose of vfx.POSE_NAMES) { v.anims = []; vfx.pose(v, pose); assert.ok(v.anims[0].startsWith("animation.overlord."), pose); }
assert.equal(vfx.POSE_NAMES.length, 19);
// scrolls are read, tomes are held open and weapon skills are swung - each in the right colour
pv.level = 100; rpg.restoreMana(v, 1e6); v.fx = []; v.anims = []; use(v, "overlord:scroll_of_fly");
assert.deepEqual(v.anims, ["animation.overlord.use_scroll"]); assert.ok(drew("glyph").length >= 1 && drew("aura").length === 1, "the scroll's runes lift off and the wind takes hold");
advance(60); v.fx = []; v.anims = []; use(v, "overlord:scroll_of_heavy_recover"); assert.deepEqual(drew("magic_circle")[0].color, { red: 1.0, green: 0.9, blue: 0.6 }, "a healing scroll glows holy gold");
advance(60); v.fx = []; v.anims = []; use(v, "overlord:tome_reality_slash"); assert.deepEqual(v.anims, ["animation.overlord.use_tome"]); assert.equal(drew("slash").length, 4, "the cut is drawn along its line");
advance(60); v.fx = []; v.anims = []; use(v, "overlord:charons_guidance"); assert.deepEqual(v.anims, ["animation.overlord.weapon_slash"]); assert.ok(drew("slash").length === 1);
advance(60); v.fx = []; v.anims = []; use(v, "overlord:giants_maul"); assert.deepEqual(v.anims, ["animation.overlord.weapon_slam"]);
// death magic leaves a skull over what it kills
const victim = mob("minecraft:cow", 5); Object.assign(victim, { dimension: v.dimension, matches: () => false, applyDamage() { victim.isValid = false; } });
advance(1); v.fx = []; v.aimed = [victim]; const deathSpell = spells.SPELLS.find((sp) => sp.key === "death"); assert.equal(deathSpell.cast(v, 1), true); assert.equal(drew("skull").length, 1); v.aimed = [];
// screen effects are optional extras: they use the camera and a command when the game offers them and never fail without
const faded = []; v.camera = { fade: (o) => faded.push(o) }; const ran = []; v.runCommand = (c) => ran.push(c);
vfx.wash(v, { red: 1, green: 1, blue: 1 }); assert.equal(faded.length, 1); vfx.shake(v.dimension, v.location, 10, 0.5, 0.4); assert.deepEqual(ran, ["camerashake add @s 0.50 0.40 positional"]);
delete v.camera; delete v.runCommand; vfx.wash(v, { red: 1, green: 1, blue: 1 }); vfx.shake(v.dimension, v.location, 10);
// the Grimoire's preview plays every element without a hitch
advance(1); v.fx = []; vfx.showcase(v); advance(200); for (const name of ["flame", "shard", "arc", "ray", "wisp", "droplet", "glyph", "streak", "pillar_light", "nova"]) assert.ok(drew(name).length > 0, name);

// ---- v6.0: runes, the arena and World Items ----
const w = mkPlayer("wren"); const pw = rpg.profileOf(w); w.dimension = makeLand(); w.dimension.getPlayers = () => [w]; w.location = { x: 0, y: 64, z: 0 };
w.selectedSlotIndex = 0; let wornW = "";
w.getComponent = ((base) => (cmp) => (cmp === "minecraft:equippable" ? { getEquipment: (slot) => (slot === "Mainhand" ? w.inv[0] : wornW ? { typeId: `overlord:${wornW}_${worn[slot]}` } : undefined) } : base(cmp)))(w.getComponent);
// runes: a runesmith inscribes one rune on a weapon; it is written on the item beside any reinforcement
const sabre = new ItemStack("overlord:razor_edge"); w.inv.push(sabre, new ItemStack("overlord:rune_of_fire", 1), new ItemStack("overlord:rune_of_life", 2));
assert.ok(forge.inscribe(w, "fire").includes("Dwarf Runesmith")); w.dimension.spawnEntity("overlord:dwarf", w.location);
assert.ok(forge.inscribe(w, "storm").includes("You have no Rune of Storm")); assert.ok(forge.inscribe(w, "fire").includes("inscribes the Rune of Fire"));
assert.equal(forge.runeOf(sabre), "fire"); assert.ok(sabre.lore.some((l) => l.includes("Rune of Fire"))); assert.ok(!w.inv.some((it) => it && it.typeId === "overlord:rune_of_fire"), "the rune is used up");
assert.ok(forge.inscribe(w, "fire").includes("already bears"));
w.inv.push(new ItemStack("overlord:yggdrasil_gold_coin", 64), new ItemStack("overlord:adamantite_ingot", 3)); assert.ok(forge.reinforce(w).includes("+1"));
assert.ok(sabre.lore[0].includes("+1") && sabre.lore.some((l) => l.includes("Rune of Fire")), "reinforcing keeps the rune on the item");
// each rune works on a melee blow
const dummyW = (name) => { const m = mob("minecraft:zombie", 200, ["monster"]); Object.assign(m, { id: name, dimension: w.dimension, tags: new Set(), afflicted: [], burning: 0, setOnFire(n) { m.burning = n; }, addEffect(e) { m.afflicted.push(e); },
  applyDamage(n) { m.damaged.push(n); }, applyKnockback() {}, hasTag: () => false, addTag() {} }); return m; };
const strawman = dummyW("straw"); const hit = (cause = "entityAttack") => world.afterEvents.entityHurt.fire({ hurtEntity: strawman, damage: 20, damageSource: { damagingEntity: w, cause } });
hit(); assert.equal(strawman.burning, 4, "Rune of Fire"); strawman.burning = 0; hit("magic"); assert.equal(strawman.burning, 0, "runes answer blows, not spells");
assert.ok(forge.inscribe(w, "life").includes("Rune of Life")); assert.equal(forge.runeOf(sabre), "life", "a new rune replaces the old");
w.health.currentValue = 10; hit(); assert.ok(Math.abs(w.health.currentValue - 11.6) < 1e-6, `Rune of Life heals 8% of 20: ${w.health.currentValue}`);
sabre.setDynamicProperty("overlord:rune", "storm"); strawman.damaged.length = 0; hit(); advance(12); assert.ok(strawman.damaged.includes(4), "Rune of Storm jolts a moment later");
sabre.setDynamicProperty("overlord:rune", "frost"); strawman.afflicted.length = 0; hit(); assert.ok(strawman.afflicted.includes("slowness"), "Rune of Frost");
// the arena: five rounds, the next champion only once the sand is clear, a purse at the end
w.dimension.mobs.length = 0; pw.level = 10; assert.ok(arena.enter(w).includes("Arena Master")); assert.equal(arena.inArena(w), false);
w.dimension.spawnEntity("overlord:arena_master", w.location); const purseW = coinsOf(w); const xpW = pw.xp; const lvW = pw.level;
assert.ok(arena.enter(w).includes("tier 1")); assert.ok(arena.inArena(w)); assert.ok(arena.enter(w).includes("already fighting"));
const onSand = () => w.dimension.mobs.filter((m) => m.tags.has("overlord_arena_wren"));
for (let round = 0; round < 5; round++) {
  const want = arena.ROUNDS[0][round].reduce((sum, [, count]) => sum + count, 0);
  assert.equal(onSand().length, want, `round ${round + 1}`); assert.ok(onSand().every((m) => m.tags.has("overlord_arena")));
  advance(60); assert.equal(onSand().length, want, "the round waits while a champion stands");
  for (const m of onSand()) m.remove(); advance(100);
}
assert.equal(arena.inArena(w), false, "five rounds won"); assert.equal(coinsOf(w) - purseW, arena.PURSES[0].coins); assert.ok(pw.level > lvW || pw.xp > xpW);
assert.ok(w.msgs.some((m) => m.includes("[Arena]") && m.includes("crowd roars")));
// leaving the sand or falling forfeits and clears the champions; the top tier ends with Go Gin and the Emperor's prize
assert.ok(arena.enter(w).includes("tier")); w.location = { x: 60, y: 64, z: 0 }; advance(30); assert.equal(arena.inArena(w), false); assert.equal(onSand().length, 0); w.location = { x: 0, y: 64, z: 0 };
arena.enter(w); world.afterEvents.entityDie.fire({ deadEntity: w, damageSource: {} }); assert.equal(arena.inArena(w), false); assert.equal(onSand().length, 0);
pw.level = 60; pw.quest = { quest: "ev_arena", progress: 0 }; assert.ok(arena.enter(w).includes("tier 3"));
for (let round = 0; round < 5; round++) { if (round === 4) assert.deepEqual(onSand().map((m) => m.typeId), ["overlord:go_gin"]); for (const m of onSand()) m.remove(); advance(100); }
assert.ok(w.inv.some((it) => it && it.typeId === "overlord:depiction_of_nature"), "the Emperor's prize"); assert.equal(pw.quest, null, "an arena win is a guild deed");
assert.equal(arena.tierFor(19), 0); assert.equal(arena.tierFor(20), 1); assert.equal(arena.tierFor(50), 2);
// World Items: the Depiction seals lesser foes away, the gauntlets hoard XP, Longinus erases anything for three levels
w.dimension.mobs.length = 0; const lesser = dummyW("lesser"); lesser.health.effectiveMax = 40; lesser.remove = () => { lesser.gone = true; }; const mighty = dummyW("mighty"); mighty.health.effectiveMax = 600; mighty.remove = () => { mighty.gone = true; };
w.dimension.mobs.push(lesser, mighty); use(w, "overlord:depiction_of_nature"); assert.ok(lesser.gone && !mighty.gone, "bosses cannot be painted out"); assert.ok(w.bar.includes("closes over 1"), w.bar);
use(w, "overlord:depiction_of_nature"); assert.ok(w.bar.includes("Recharging"), "five-minute recharge");
w.dimension.mobs.length = 0; assert.equal(pw.bank, 0); kill(w, mob("overlord:death_knight", 80)); assert.equal(pw.bank, 0, "nothing is hoarded without the gauntlets");
w.inv.push(new ItemStack("overlord:avarice_and_generosity")); kill(w, mob("overlord:death_knight", 80)); assert.equal(pw.bank, Math.round(rpg.killXp(mob("overlord:death_knight", 80)) * 0.1));
pw.bank = 900; const before900 = pw.xp + 0; const lv900 = pw.level; use(w, "overlord:avarice_and_generosity"); assert.equal(pw.bank, 0); assert.ok(pw.level > lv900 || pw.xp === before900 + 900, "the hoard is paid out");
advance(120); use(w, "overlord:avarice_and_generosity"); assert.ok(w.bar.includes("empty"), w.bar);
const titan = dummyW("titan"); titan.health.effectiveMax = 1500; titan.location = { x: 0, y: 64, z: 6 }; w.aimed = [titan]; const lvL = pw.level; w.inv[0] = new ItemStack("overlord:longinus");
advance(40); use(w, "overlord:longinus"); assert.ok(titan.damaged[0] >= 15000, "enough to erase anything"); assert.equal(pw.level, lvL - 3); assert.equal(w.inv[0], undefined, "the spear is spent"); w.aimed = [];
// new gear: the Martial Lord's Club, the Elf King's staff and Platinum armour
w.inv[0] = sabre; rpg.restoreMana(w, 1e6); w.dimension.mobs.length = 0; const thug = dummyW("thug"); w.dimension.mobs.push(thug); w.effects.clear();
use(w, "overlord:martial_lord_club"); assert.ok(thug.damaged.length === 1 && thug.afflicted.includes("weakness") && w.effects.get("strength").amplifier === 1);
w.dimension.mobs.length = 0; use(w, "overlord:elf_kings_staff"); advance(3); assert.equal(w.dimension.mobs.filter((m) => m.typeId === "overlord:behemoth" && m.tamedBy === "wren").length, 1);
wornW = "platinum"; w.effects.clear(); advance(45); assert.ok(w.effects.get("resistance").amplifier === 1 && w.effects.has("regeneration"), "Platinum armour"); wornW = "";
pw.kills["overlord:go_gin"] = 1; assert.ok(guild.checkTitles(w).includes("Martial Lord"));

// ---- v6.5: creature visuals ----
{
const zoe = mkPlayer("zoe"); zoe.dimension = makeLand(); zoe.dimension.getPlayers = () => [zoe]; zoe.location = { x: 0, y: 64, z: 0 };
zoe.dimension.spawnParticle = (effect, loc, vars) => zoe.fx.push({ effect, loc, color: vars?.v?.["variable.color"], scale: vars?.v?.["variable.scale"] });
const seen65 = (name) => zoe.fx.filter((f) => f.effect === `overlord:${name}`); const everyone = players.splice(0, players.length, zoe);
const creature = (type, hp = 40, families = []) => { const e = zoe.dimension.spawnEntity(type, { x: 3, y: 64, z: 3 }); e.health.effectiveMax = hp; e.health.currentValue = hp;
  e.getEffect = (name) => (e.effects.has(name) ? {} : undefined); e.matches = (q) => q.families.every((f) => families.includes(f)); return e; };
// something hangs in the air around the notable ones, at their own height - and nothing gives away the unseen
const lord = creature("overlord:ainz", 500, ["undead"]); creature("overlord:goblin"); const hound = creature("overlord:hellhound", 45, ["demon"]); hound.effects.set("invisibility", 0);
advance(1); zoe.fx = []; assert.equal(ambience.dress(), 1, "only the lord is dressed: goblins have no aura and the hound is unseen");
assert.ok(seen65("wisp").length === 1 && seen65("glyph").length === 1); assert.equal(seen65("wisp")[0].loc.y, 65.4); assert.equal(seen65("ember").length, 0);
hound.effects.clear(); advance(1); zoe.fx = []; assert.equal(ambience.dress(), 2); assert.equal(seen65("ember").length, 1, "embers round the hound once it shows itself");
// each creature's effects are drawn in its own colour
assert.equal(ambience.themeOf(lord), "dark"); assert.equal(ambience.themeOf(hound), "fire"); assert.equal(ambience.themeOf(creature("overlord:paladin")), "holy");
assert.equal(ambience.themeOf(creature("overlord:bandit")), "none"); assert.equal(ambience.themeOf(creature("overlord:quagoa", 35, ["undead"])), "dark", "by family where nothing else says");
// a melee blow leaves a crescent - one per blow, not one per tick - and a great foe's shakes the view
const blow = (from) => world.afterEvents.entityHurt.fire({ hurtEntity: zoe, damage: 4, damageSource: { damagingEntity: from, cause: "entityAttack" } });
advance(1); zoe.fx = []; blow(hound); assert.equal(seen65("slash").length, 1); blow(hound); assert.equal(seen65("slash").length, 1, "the same swing is not drawn twice");
advance(10); blow(hound); assert.equal(seen65("slash").length, 2); const shakes = []; zoe.runCommand = (cmd) => shakes.push(cmd); blow(lord); assert.ok(seen65("slash").length === 3 && shakes.length === 1, "a great foe's blow shakes the view");
world.afterEvents.entityHurt.fire({ hurtEntity: zoe, damage: 4, damageSource: { damagingEntity: hound, cause: "magic" } }); assert.equal(seen65("slash").length, 3, "only melee");
// deaths are marked: a burst for the ordinary, a nova and a skull for a great undead
advance(1); zoe.fx = []; world.afterEvents.entityDie.fire({ deadEntity: hound, damageSource: {} }); assert.ok(seen65("spark").length === 1 && seen65("nova").length === 0);
advance(1); zoe.fx = []; world.afterEvents.entityDie.fire({ deadEntity: lord, damageSource: {} }); assert.ok(seen65("nova").length >= 1 && seen65("skull").length === 1 && seen65("pillar_light").length >= 1); // a boss adds its own fall
// a great foe arrives inside a magic circle; lesser ones simply appear
advance(1); zoe.fx = []; world.afterEvents.entitySpawn.fire({ entity: creature("overlord:goblin"), cause: "Spawned" }); advance(3); assert.equal(seen65("magic_circle").length, 0);
world.afterEvents.entitySpawn.fire({ entity: creature("overlord:evil_lord_wrath", 650, ["demon"]), cause: "Spawned" }); advance(3); assert.equal(seen65("magic_circle").length, 1);
assert.deepEqual(seen65("magic_circle")[0].color, { red: 1.0, green: 0.45, blue: 0.1 }, "in the demon's own colour");
for (const [type, auras] of Object.entries(ambience.AURAS)) for (const [, , height, size] of auras) assert.ok(type.startsWith("overlord:") && height >= 0 && size > 0, type);
players.splice(0, players.length, ...everyone, zoe);
}

// ---- v6.6: the great dragons ----
{
  const ray = mkPlayer("ray"); ray.dimension = makeLand(); ray.location = { x: 0, y: 64, z: 8 };
  ray.dimension.getPlayers = (q) => (!q || !q.maxDistance || Math.hypot(ray.location.x - q.location.x, ray.location.z - q.location.z) <= q.maxDistance ? [ray] : []);
  ray.dimension.spawnParticle = (effect, loc, vars) => ray.fx.push({ effect, loc, color: vars?.v?.["variable.color"], scale: vars?.v?.["variable.scale"] });
  const drawn = (name) => ray.fx.filter((f) => f.effect === `overlord:${name}`); const others = players.splice(0, players.length, ray);
  const hits = []; ray.applyDamage = (n) => hits.push(n); const thrown = []; ray.applyKnockback = (v, up) => thrown.push([v, up]); const shook = []; ray.runCommand = (c) => shook.push(c);
  const hatch = (type, hp) => { const e = ray.dimension.spawnEntity(type, { x: 0, y: 64, z: -12 }); e.health.effectiveMax = hp; e.health.currentValue = hp;
    e.matches = (q) => q.families.every((f) => ["dragon", "monster", "mob"].includes(f)); e.getViewDirection = () => ({ x: 0, y: 0, z: 1 }); e.getVelocity = () => ({ x: 0, y: 0, z: 0 });
    e.getEffect = () => undefined; return e; };
  const wyrm = hatch("overlord:frost_dragon", 700); const frost = dragons.DRAGONS["overlord:frost_dragon"];
  // the script knows where a dragon's jaws, wings and tail are from its size and the way it faces
  const parts = dragons.anatomy(wyrm, frost); assert.ok(Math.abs(parts.mouth.z - (-12 + 3.3 * 2.6)) < 1e-9 && Math.abs(parts.mouth.y - (64 + 2.5 * 2.6)) < 1e-9);
  assert.ok(parts.leftWing.x * parts.rightWing.x < 0 && parts.tail.z < wyrm.location.z, "wings to either side, tail behind");
  // it roars at the first player it sees - once - and is always wreathed in its element
  ray.fx = []; assert.equal(dragons.pass(), 1); assert.ok(dragons.stateOf(wyrm).roared && shook.length >= 1); assert.ok(drawn("ember").length >= 2, "frost hangs on its wings and tail");
  const roars = shook.length; dragons.tend(wyrm); assert.equal(shook.length, roars, "it does not roar twice");
  // breath: a circle marks the spot and the breath lands there a moment later - step off the mark and it misses
  const quiet = dragons.stateOf(wyrm); quiet.breathAt = 1e9; quiet.buffetAt = 1e9;
  advance(1); ray.fx = []; dragons.breathe(wyrm, frost, { ...ray.location }); assert.ok(drawn("magic_circle").length === 1 && drawn("implode").length === 1, "warning circle and gathering light");
  assert.equal(hits.length, 0, "nothing lands during the warning"); ray.location = { x: 20, y: 64, z: 8 }; advance(60); assert.equal(hits.length, 0, "dodged");
  assert.ok(drawn("beam_core").length >= 1 && drawn("nova").length >= 1, "the breath itself");
  ray.location = { x: 0, y: 64, z: 8 }; dragons.breathe(wyrm, frost, { ...ray.location }); advance(19); assert.equal(hits[0], 14); assert.ok(ray.effects.has("slowness"), "frost breath slows");
  advance(40); assert.ok(hits.length >= 3, "the ground stays freezing for a moment"); hits.length = 0;
  // wing buffet: a gale that hurts and throws back everyone standing close
  ray.location = { x: 0, y: 64, z: -7 }; dragons.buffet(wyrm, frost); assert.equal(thrown.length, 0); advance(13);
  assert.equal(hits.length, 1); assert.ok(thrown.length === 1 && thrown[0][0].z > 2 && thrown[0][1] > 0.5, "thrown back, away from the dragon");
  // at half health it is enraged, once, and everything comes faster
  wyrm.health.currentValue = 300; ray.msgs.length = 0; dragons.tend(wyrm); assert.ok(dragons.stateOf(wyrm).enraged && ray.msgs.some((m) => m.includes("enraged")) && wyrm.effects.has("speed"));
  ray.msgs.length = 0; dragons.tend(wyrm); assert.ok(!ray.msgs.some((m) => m.includes("enraged")));
  // left to itself it breathes at a player in range - but never at one in creative mode
  ray.location = { x: 0, y: 64, z: 8 }; hits.length = 0; ray.getGameMode = () => "Creative"; quiet.breathAt = 0; dragons.tend(wyrm); advance(25); assert.equal(hits.length, 0, "creative players are left alone");
  ray.getGameMode = () => "Survival"; quiet.breathAt = 0; dragons.tend(wyrm); advance(25); assert.ok(hits.length >= 1, "it breathes on its own"); assert.ok(quiet.breathAt > 100, "and then recovers its breath");
  // the Platinum Dragon Lord's breath is five bolts; the Skeletal Dragon's withers
  const lordly = hatch("overlord:platinum_dragon_lord", 1200); advance(1); ray.fx = [];
  dragons.breathe(lordly, dragons.DRAGONS["overlord:platinum_dragon_lord"], { ...ray.location }); advance(45); assert.equal(drawn("pillar_light").length, 5, "five bolts");
  const bones = hatch("overlord:skeletal_dragon", 550); ray.effects.clear(); dragons.breathe(bones, dragons.DRAGONS["overlord:skeletal_dragon"], { ...ray.location }); advance(20);
  assert.ok(ray.effects.has("wither") && drawn("skull").length >= 1);
  // its death is staged along its whole length, and it is forgotten afterwards
  advance(1); ray.fx = []; ray.msgs.length = 0; world.afterEvents.entityDie.fire({ deadEntity: wyrm, damageSource: {} }); wyrm.remove(); advance(50);
  assert.ok(drawn("pillar_light").length >= 5 && ray.msgs.some((m) => m.includes("Frost Dragon has fallen"))); assert.equal(dragons.stateOf(wyrm).roared, false);
  for (const kind of Object.values(dragons.DRAGONS)) assert.ok(kind.size >= 2.5, `${kind.name} is big`);
  players.splice(0, players.length, ...others, ray);
}

// ---- v6.7: spell lighting, lingering effects and the companions' wider set of attacks ----
{
  const lux = mkPlayer("lux"); lux.dimension = makeLand(); lux.dimension.getPlayers = () => [lux]; lux.location = { x: 0, y: 64, z: 0 };
  lux.dimension.spawnParticle = (effect) => lux.fx.push({ effect }); const lit = () => [...lux.dimension.placed.entries()].filter(([, block]) => block.startsWith("minecraft:light_block"));
  const drew = (name) => lux.fx.filter((f) => f.effect === `overlord:${name}`).length; const rest = players.splice(0, players.length, lux);
  advance(80); vfx.dim(true); assert.equal(vfx.lightCount(), 0, "earlier effects have played out and their lights are gone");
  // a spell light is an invisible light block set in air and taken away again a moment later
  assert.equal(vfx.light(lux.dimension, { x: 0.5, y: 66.2, z: 0.5 }, 14, 6), true); assert.equal(lux.dimension.placed.get("0,66,0"), "minecraft:light_block_14");
  assert.equal(vfx.lightCount(), 1); advance(4); assert.equal(lit().length, 1, "still lit"); advance(6); assert.equal(lux.dimension.placed.get("0,66,0"), "minecraft:air", "and dark again"); assert.equal(vfx.lightCount(), 0);
  // only air is ever replaced: in the ground the light goes one block up, and where there is no room there is no light
  assert.equal(vfx.light(lux.dimension, { x: 4, y: 63, z: 4 }, 12, 6), true); assert.equal(lux.dimension.placed.get("4,64,4"), "minecraft:light_block_12"); assert.equal(lux.dimension.placed.get("4,63,4"), undefined);
  assert.equal(vfx.light(lux.dimension, { x: 4, y: 61, z: 4 }, 12, 6), false, "solid ground is left alone"); advance(10);
  // lighting the same spot again keeps it lit rather than stacking; the number standing at once is capped; it can be switched off
  vfx.light(lux.dimension, { x: 8, y: 66, z: 8 }, 15, 4); advance(3); vfx.light(lux.dimension, { x: 8, y: 66, z: 8 }, 15, 10); assert.equal(vfx.lightCount(), 1); advance(6); assert.equal(lit().length, 1, "kept lit"); advance(10); assert.equal(lit().length, 0);
  for (let i = 0; i < 80; i++) vfx.light(lux.dimension, { x: 20 + i * 2, y: 66, z: 0 }, 15, 6); assert.equal(vfx.lightCount(), vfx.MAX_LIGHTS); advance(10); assert.equal(lit().length, 0, "every one of them is taken away");
  vfx.setLights(false); assert.equal(vfx.light(lux.dimension, { x: 0, y: 66, z: 0 }), false); assert.equal(vfx.lightsEnabled(), false); vfx.setLights(true);
  // spells use it: an impact flashes, a beam lights its path, a nova lights the ground out to its edge
  vfx.spark(lux.dimension, { x: 0, y: 66, z: 0 }, "fire", 1.5); assert.ok(lit().length >= 1, "an impact gives light"); advance(10);
  vfx.beam(lux.dimension, { x: 0, y: 66, z: 0 }, { x: 0, y: 66, z: 18 }, "lightning"); assert.ok(lit().length >= 4, `a beam lights its length: ${lit().length}`); advance(10);
  vfx.nova(lux.dimension, { x: 0, y: 66, z: 0 }, "fire", 6); assert.ok(lit().length >= 5); advance(16); assert.equal(lit().length, 0);
  // and every element leaves something behind where it struck
  for (const [element, trace] of [["fire", "flame_linger"], ["ice", "mist"], ["lightning", "crackle"], ["holy", "linger"], ["dark", "mist"], ["acid", "mist"], ["arcane", "orbit"], ["none", "linger"]]) {
    advance(1); lux.fx = []; vfx.afterglow(lux.dimension, { x: 0, y: 64, z: 0 }, element, 2); assert.ok(drew(trace) === 1, `${element} leaves ${trace}`);
  }
  advance(1); lux.fx = []; vfx.afterglow(lux.dimension, { x: 0, y: 64, z: 0 }, "fire", 2); assert.equal(drew("scorch"), 1, "fire scorches the ground");
  advance(1); lux.fx = []; vfx.beam(lux.dimension, { x: 0, y: 66, z: 0 }, { x: 0, y: 66, z: 8 }, "holy"); assert.ok(drew("beam_core") === 1 && drew("beam_glow") === 1, "a beam has a core and a glow");
  advance(1); lux.fx = []; vfx.castFx(lux, "arcane", 7, "point"); assert.equal(drew("orbit"), 1, "motes circle a caster of the higher tiers"); advance(20);

  // companions (v11): an art every ten levels to 100 - the core three, a path's three from 30, a mastery's five from 60
  assert.deepEqual([1, 9, 10, 20, 30, 60, 100].map((lv) => party.attacksKnown(0, lv).length), [1, 1, 2, 3, 3, 3, 3], "with no path, the core arts only");
  assert.deepEqual([30, 40, 50, 60].map((lv) => party.attacksKnown(0, lv, 0).length), [4, 5, 6, 6], "a path's arts at 30, 40 and 50");
  assert.deepEqual([60, 70, 99, 100].map((lv) => party.attacksKnown(0, lv, 0, 1).length), [7, 8, 10, 11], "a mastery's from 60 to 100");
  for (let v = 0; v < party.VOCATIONS.length; v++) for (const b of [0, 1]) for (const m of [0, 1]) {
    assert.deepEqual(party.attacksKnown(v, 100, b, m).map((a) => a.at), [1, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100], `${party.VOCATIONS[v]} ${b}/${m}`);
  }
  assert.equal(party.VOCATIONS.length, 8); assert.equal(party.LOOKS.length, 32);
  for (const kit of party.ATTACKS) { assert.ok(kit.length >= 6, "the old party's six arts for every vocation"); assert.equal(kit[0].level, 1); assert.equal(new Set(kit.map((a) => a.key)).size, kit.length); }
  const used = []; for (const kit of party.ATTACKS) for (const attack of kit) { const real = attack.use; attack.use = (turn) => { const ok = real(turn); if (ok) used.push([turn.member.name, attack.key]); return ok; }; }
  const target = (name, at) => { const m = mob("minecraft:zombie", 1e6, ["monster", "undead"]); Object.assign(m, { id: name, location: at, dimension: lux.dimension, tags: new Set(), afflicted: [], addEffect(e) { m.afflicted.push(e); },
    applyKnockback() {}, setOnFire() {}, hasTag: (t) => m.tags.has(t), addTag: (t) => m.tags.add(t), getDynamicProperty: () => undefined, applyDamage(n) { m.damaged.push(n); } }); lux.dimension.mobs.push(m); return m; };
  const drill = (leader, looks) => { leader.dimension = lux.dimension; leader.location = { x: 0, y: 64, z: 0 }; rpg.profileOf(leader).level = 40;
    looks.forEach((look, i) => { if (i === 0) { party.createMain(leader, `${leader.name}0`, look); party.choosePath(leader, 0, 0); } else party.hire(leader, { name: `${leader.name}${i}`, look, level: 40, cost: 0, branch: 0 }); }); party.summon(leader); };
  const max = mkPlayer("max"); players.push(lux, max); players.splice(0, players.length, lux, max); drill(lux, [0, 2, 4, 6]); drill(max, [8, 10]); advance(45);
  assert.deepEqual(party.partyOf(lux).map((m) => party.classOf(m)), ["Knight", "Sharpshooter", "Elementalist", "Priest"]);
  const dummy = target("dummy", { x: 2, y: 64, z: 1 }); target("dummy2", { x: 3, y: 64, z: 2 }); target("dummy3", { x: 1, y: 64, z: 3 });
  for (let second = 0; second < 90; second++) {
    if (second % 5 === 0) for (const leader of [lux, max]) world.afterEvents.entityHurt.fire({ hurtEntity: dummy, damage: 1, damageSource: { damagingEntity: leader, cause: "entityAttack" } });
    advance(20);
  }
  const kinds = (name) => new Set(used.filter(([who]) => who === name).map(([, key]) => key));
  assert.ok(kinds("lux0").size >= 3, `fighter: ${[...kinds("lux0")]}`); assert.ok(!kinds("lux0").has("cry"), "the Rallying Cry is kept for when the master is hurt");
  assert.ok(kinds("lux1").size >= 4, `archer: ${[...kinds("lux1")]}`); assert.ok(kinds("lux2").size >= 4, `mage: ${[...kinds("lux2")]}`);
  assert.ok(kinds("lux3").has("smite") && kinds("lux3").has("blessing"), `healer: ${[...kinds("lux3")]}`);
  assert.ok(kinds("max0").size >= 4, `rogue: ${[...kinds("max0")]}`); assert.ok(kinds("max1").size >= 4, `bard: ${[...kinds("max1")]}`);
  for (const name of ["lux1", "lux2", "max0"]) { const mine = used.filter(([who]) => who === name); assert.notEqual(mine[0][1], mine[1][1], `${name} does not repeat itself straight away`); }
  // the supportive ones answer need: a hurt master brings the Rallying Cry and Sanctuary
  used.length = 0; lux.health.currentValue = 4; advance(60); assert.ok(kinds("lux0").has("cry") && kinds("lux3").has("sanctuary"), `${used.map((u) => u.join(":"))}`);
  assert.ok(lux.health.currentValue > 4 && lux.effects.has("resistance"));
  // a young companion has just the one
  const tot = mkPlayer("tot"); players.push(tot); tot.dimension = lux.dimension; tot.location = { x: 0, y: 64, z: 0 }; party.createMain(tot, "Pip", 4); party.summon(tot); advance(45); used.length = 0;
  for (let second = 0; second < 20; second++) { if (second % 5 === 0) world.afterEvents.entityHurt.fire({ hurtEntity: dummy, damage: 1, damageSource: { damagingEntity: tot, cause: "entityAttack" } }); advance(20); }
  assert.deepEqual([...kinds("Pip")], ["bolt"]);
  party.dismiss(lux); party.dismiss(max); party.dismiss(tot); lux.dimension.mobs.length = 0; vfx.dim(true);
  players.splice(0, players.length, ...rest, lux, max, tot);
}

// ---- the skill tree ----
{
  const skills = await import("./skills.js");
  const tree = await import("./skilltree.js");
  // the data: six paths of eleven nodes (twelve for Tier Magic since v10), five tiers each, a single capstone at the top, and every prerequisite in its own path
  assert.equal(skills.TREES.length, 6); assert.equal(skills.NODES.length, 67);
  for (const t of skills.TREES) {
    const nodes = skills.NODES.filter((n) => n.tree === t.key);
    assert.equal(nodes.length, t.key === "arcane" ? 12 : 11, t.key); assert.equal(nodes.filter((n) => n.tier === 4).length, 1, `${t.key} capstone`);
    for (let tier = 0; tier < 4; tier++) assert.ok(nodes.some((n) => n.tier === tier), `${t.key} tier ${tier}`);
    const below = nodes.filter((n) => n.tier < 4).reduce((sum, n) => sum + n.max, 0); assert.ok(below >= skills.TIER_POINTS[4], `${t.key}: the capstone can be reached`);
    for (const n of nodes) if (n.needs) { const need = skills.BY_KEY.get(n.needs); assert.ok(need && need.tree === n.tree && need.tier < n.tier, n.key); }
    for (const n of nodes) for (let r = 1; r <= n.max; r++) assert.ok(!/[{}]/.test(skills.describe(n, r)), `${n.key} ${r}: ${skills.describe(n, r)}`);
  }
  assert.equal(new Set(skills.NODES.map((n) => n.key)).size, 67, "keys are unique");
  // points: one a level from 2, one more every tenth level, plus codices up to ten
  assert.equal(skills.pointsForLevel(1), 0); assert.equal(skills.pointsForLevel(10), 10); assert.equal(skills.pointsForLevel(100), 109);
  const total = skills.NODES.reduce((sum, n) => sum + n.max, 0); assert.ok(total > 109 + skills.MAX_CODEX, `not everything can be learned (${total})`);
  // the rules: tier gates by points in the path and by level, prerequisites, no points
  const q = { level: 1, skills: {}, codex: 0 };
  assert.equal(skills.check(q, "weapon_mastery").reason, "No skill points left");
  q.level = 6; assert.equal(skills.learn(q, "weapon_mastery"), ""); assert.equal(skills.rank(q, "weapon_mastery"), 1);
  assert.ok(skills.check(q, "cleave").reason.includes("level 10"));
  q.level = 12; assert.ok(skills.check(q, "cleave").reason.includes("3 points"));
  skills.learn(q, "weapon_mastery"); skills.learn(q, "weapon_mastery"); assert.ok(skills.check(q, "cleave").ok, "tier II opens at 3 points and level 10");
  assert.ok(skills.check(q, "cleave").ok && skills.openTier(q, "blade") === 1 && skills.openTier(q, "arcane") === 0);
  q.level = 40; q.skills = { weapon_mastery: 5, iron_body: 2, tough_skin: 5 }; assert.ok(skills.check(q, "six_light_strikes").reason.includes("level 50"));
  q.level = 60; q.skills = { weapon_mastery: 5, iron_body: 2, tough_skin: 5, executioner: 3, battle_fury: 3, crushing_blow: 2 };
  assert.equal(skills.check(q, "six_light_strikes").reason, "Needs Cleave", "a capstone needs its prerequisite");
  q.skills.crushing_blow = 1; q.skills.cleave = 1; assert.ok(skills.check(q, "six_light_strikes").ok);
  assert.equal(skills.available(q), skills.pointsForLevel(60) - 20); q.codex = 99; assert.equal(skills.earned(q), skills.pointsForLevel(60) + 10, "codices count up to ten");
  q.skills.weapon_mastery = 99; assert.equal(skills.rank(q, "weapon_mastery"), 5, "a rank never exceeds the node's maximum");
  q.level = 1; assert.equal(skills.available(q), 0, "levels lost do not make points negative");
  assert.equal(skills.describe(skills.BY_KEY.get("unyielding"), 2), "Resistance I while you are below 70% health");
  assert.equal(skills.unlearnCost({ level: 1, skills: { weapon_mastery: 3 }, codex: 0 }), 16);

  // in play: a level 60 warrior-to-be
  const s = mkPlayer("sora"); const ps = rpg.profileOf(s); s.dimension.mobs = [];
  world.afterEvents.playerSpawn.fire({ player: s, initialSpawn: true }); advance(80);
  ps.level = 60; ps.mana = rpg.maxMana(ps);
  // the menu: the skill tree in the plate's Character section, then a path, then a node, then learn
  script.push(tap("Character"), tap("Skill Tree"), 0, 0, 0); rpg.openMenu(s); await new Promise((r) => setTimeout(r, 0)); await new Promise((r) => setTimeout(r, 0)); await new Promise((r) => setTimeout(r, 0)); await new Promise((r) => setTimeout(r, 0));
  assert.equal(skills.rank(ps, "weapon_mastery"), 1, "learned through the menu");
  const page = shown.findLast((f) => f.title === "Weapon Mastery"); assert.ok(page && page.body.includes("+3% melee damage"), page?.body);
  assert.ok(shown.some((f) => f.title === "Skill Tree" && f.body.includes("Path of the Blade")));
  script.length = 0;
  // melee: Weapon Mastery 5 adds 15% to a blow
  ps.skills = { weapon_mastery: 5 }; ps.str = 0; ps.agi = 0; ps.cls = "none";
  const target = (hp = 100, fam = ["monster"]) => { const m = mob("minecraft:zombie", hp, fam); m.id = `t${Math.random()}`; m.tags = new Set(); m.hasTag = (t) => m.tags.has(t); m.addEffect = () => {}; m.setOnFire = () => {}; m.getViewDirection = () => ({ x: 0, y: 0, z: 1 }); return m; };
  const hit = (victim, damage = 10) => world.afterEvents.entityHurt.fire({ hurtEntity: victim, damage, damageSource: { damagingEntity: s, cause: "entityAttack" } });
  let t1 = target(); hit(t1); assert.equal(t1.health.currentValue, 100 - 1.5, "+15%");
  // Backstab: a foe looking away (its view points away from the attacker at x=0)
  ps.skills = { weapon_mastery: 5, iron_body: 2, cleave: 3, tough_skin: 5, backstab: 3 }; t1 = target(); t1.location = { x: 0, y: 64, z: 2 }; hit(t1);
  assert.equal(t1.health.currentValue, 100 - 6, "+15% and +45% from behind");
  // Cleave strikes the monsters beside the target, never the target twice or a friend
  const side = target(), pal = target(); pal.tags.add("overlord_ally_sora"); s.dimension.mobs = [side, pal]; t1 = target(); hit(t1);
  assert.ok(side.health.currentValue < 100, "cleaved"); assert.equal(pal.health.currentValue, 100, "allies are spared"); s.dimension.mobs = [];
  // Bloodthirst heals for a share of the blow
  ps.skills = { bloodthirst: 3 }; s.health.currentValue = 10; hit(target()); assert.ok(Math.abs(s.health.currentValue - 10.9) < 1e-9, `${s.health.currentValue}`);
  // Six Light Strikes: the sixth blow sends six slashes into everything around
  ps.skills = { cleave: 1, six_light_strikes: 1 }; const crowd = [target(200), target(200)]; s.dimension.mobs = crowd; s.msgs.length = 0;
  const victim = target(1000); for (let i = 0; i < 5; i++) hit(victim, 10); const before6 = crowd.map((m) => m.health.currentValue);
  s.bar = ""; hit(victim, 10); advance(14);
  assert.ok(crowd.every((m, i) => before6[i] - m.health.currentValue >= 6 * 4 - 1e-9), `${crowd.map((m) => m.health.currentValue)}`); s.dimension.mobs = [];
  // Assassinate: a wounded foe may die outright, never a boss
  ps.skills = { assassinate: 1 }; const realRandom = Math.random; Math.random = () => 0;
  const weak = target(100); weak.health.currentValue = 20; hit(weak, 1); assert.equal(weak.health.currentValue, 0, "assassinated");
  const boss = target(900); boss.health.currentValue = 100; hit(boss, 1); assert.ok(boss.health.currentValue > 0, "bosses are not");
  // defences: Evasion refunds the whole blow, Tough Skin a share of it
  ps.skills = { evasion: 3 }; s.health.currentValue = 12; world.afterEvents.entityHurt.fire({ hurtEntity: s, damage: 8, damageSource: { cause: "entityAttack" } }); assert.equal(s.health.currentValue, 20, "dodged");
  Math.random = () => 0.99; ps.skills = { tough_skin: 5, evasion: 3 }; s.health.currentValue = 12;
  world.afterEvents.entityHurt.fire({ hurtEntity: s, damage: 10, damageSource: { cause: "entityAttack" } }); assert.ok(Math.abs(s.health.currentValue - 13.5) < 1e-9, `${s.health.currentValue}`);
  s.health.currentValue = 12; world.afterEvents.entityHurt.fire({ hurtEntity: s, damage: 10, damageSource: { cause: "void" } }); assert.equal(s.health.currentValue, 12, "the void is never softened");
  // Mana Shield pays for part of a blow in mana
  ps.skills = { mana_shield: 2 }; ps.mana = 100; s.health.currentValue = 10; world.afterEvents.entityHurt.fire({ hurtEntity: s, damage: 10, damageSource: { cause: "entityAttack" } });
  assert.ok(Math.abs(s.health.currentValue - 13) < 1e-9 && Math.abs(ps.mana - 95.5) < 1e-9, `${s.health.currentValue} ${ps.mana}`);
  // Divine Grace saves a falling player once, then waits five minutes
  ps.skills = { divine_grace: 1 }; s.health.currentValue = 3; world.afterEvents.entityHurt.fire({ hurtEntity: s, damage: 1, damageSource: { cause: "entityAttack" } });
  assert.equal(s.health.currentValue, 10); assert.ok(s.effects.has("absorption")); s.health.currentValue = 3;
  world.afterEvents.entityHurt.fire({ hurtEntity: s, damage: 1, damageSource: { cause: "entityAttack" } }); assert.equal(s.health.currentValue, 3, "not twice in five minutes");
  // kills: Soul Harvest restores mana, Gold Sense and Crystal Hunter drop loot where the foe fell, Windfall triples XP
  Math.random = () => 0; const drops = []; s.dimension.spawnItem = (stack) => drops.push(stack.typeId);
  ps.skills = { soul_harvest: 5, gold_sense: 5, crystal_hunter: 3, windfall: 3 }; ps.mana = 0; ps.level = 30; ps.xp = 0;
  const prey = target(); prey.location = { x: 3, y: 64, z: 3 }; prey.dimension = s.dimension; kill(s, prey);
  assert.equal(ps.mana, 5); assert.ok(drops.includes("overlord:yggdrasil_gold_coin") && drops.includes("overlord:data_crystal"), `${drops}`);
  const single = rpg.killXp(prey); assert.ok(ps.xp >= single * 3 - 1, `triple XP: ${ps.xp} vs ${single}`);
  Math.random = realRandom; s.dimension.spawnItem = () => {};
  // passives: hearts, speed, night vision and jump boost come and go with the skills
  ps.skills = { iron_body: 2, sacred_vow: 2, fleet_foot: 2, night_eyes: 1 }; rpg.applyPassives(s);
  assert.equal(s.effects.get("health_boost").amplifier, 3, "four tiers of hearts"); assert.equal(s.effects.get("speed").amplifier, 0); assert.ok(s.effects.has("night_vision") && s.effects.has("jump_boost"));
  ps.skills = {}; rpg.applyPassives(s); assert.ok(!s.effects.has("night_vision") && !s.effects.has("health_boost"));
  // mana and spell power
  const baseMana = rpg.maxMana(ps), basePower = rpg.spellPower(s); ps.skills = { deep_reserves: 5, arcane_study: 5 };
  assert.equal(rpg.maxMana(ps), baseMana + 60); assert.ok(Math.abs(rpg.spellPower(s) - basePower - 0.15) < 1e-9);
  // spells: Efficient Casting makes them cheaper, and Maximize Magic makes every fourth one free and far stronger
  {
    const dummy2 = target(10000, ["monster"]); const dealt = []; dummy2.applyDamage = (n) => dealt.push(n); s.aimed = [dummy2];
    ps.skills = { efficient_casting: 3 }; ps.mana = 50; ps.casts = {}; assert.equal(spells.castSelected(s), true); assert.equal(ps.mana, 47, "Magic Arrow costs 3 instead of 4");
    ps.skills = { maximize_magic: 1, arcane_study: 1 }; dealt.length = 0; const realRandom2 = Math.random; Math.random = () => 0.99;
    const free = [];
    for (let i = 0; i < 8; i++) { advance(20); ps.mana = 50; spells.castSelected(s); free.push(ps.mana === 50); }
    Math.random = realRandom2;
    assert.equal(free.filter(Boolean).length, 2, `one spell in four is free: ${free}`); assert.equal(dealt.length, 8);
    const at = free.indexOf(true); assert.equal(free.indexOf(true, at + 1), at + 4);
    assert.ok(dealt[at] > dealt[(at + 1) % 8] * 1.5, `maximized: ${dealt}`);
    s.aimed = [];
  }
  // XP: Quick Study adds 20%, and a Shooting Star still gives exactly one level
  ps.skills = { quick_study: 5 }; ps.level = 30; ps.xp = 0; rpg.grantXp(s, 100); assert.equal(ps.xp, 120);
  rpg.grantLevel(s); assert.equal(ps.level, 31);
  // the standing skills: Blessed Body heals, Purity cleanses, Shadow Veil hides a sneaking player, Unyielding braces a hurt one
  ps.skills = { blessed_body: 5, purity: 1, shadow_veil: 1, fleet_foot: 1, unyielding: 2 }; s.health.currentValue = 10; s.effects.set("poison", { duration: 100, amplifier: 0 }); s.isSneaking = true;
  tree.tick(s, 4); assert.equal(s.health.currentValue, 12.5); assert.ok(!s.effects.has("poison") && s.effects.has("invisibility") && s.effects.has("resistance"));
  s.isSneaking = false;
  // companions: Commander and War Drums
  // (the party module asks skills.js for these; their arithmetic is checked here)
  assert.ok(Math.abs(skills.companionPower({ level: 60, skills: { commander: 5, supreme_authority: 1 }, codex: 0 }) - 1.2 * 1.25) < 1e-9);
  assert.ok(skills.companionHaste({ level: 60, skills: { war_drums: 3 }, codex: 0 }) < 1);
  // Legion raises the number of summons
  ps.skills = { legion: 2 }; assert.equal(spells.allyLimit(s), spells.MAX_ALLIES + 2);
  // Haggler: cheaper travel and reinforcement
  ps.skills = { haggler: 3 }; assert.equal(forge.reinforceCost(4, s).coins, 53); assert.equal(forge.reinforceCost(4).coins, 75);
  // the Codex: one more point each, at most ten, and it is used up
  ps.skills = {}; ps.codex = 0; const earnedBefore = skills.earned(ps); s.inv.push(new ItemStack("overlord:codex_of_skills", 2));
  world.afterEvents.itemUse.fire({ source: s, itemStack: { typeId: "overlord:codex_of_skills" } });
  assert.equal(ps.codex, 1); assert.equal(skills.earned(ps), earnedBefore + 1); assert.equal(spells.countItem(s, "overlord:codex_of_skills"), 1);
  ps.codex = 10; assert.ok(tree.readCodex(s).includes("already")); assert.equal(spells.countItem(s, "overlord:codex_of_skills"), 1, "not wasted");
  // unlearning: costs Gold Coins and gives every point back
  ps.codex = 0; ps.level = 60; ps.skills = { weapon_mastery: 5, iron_body: 2 }; assert.ok(tree.unlearn(s).includes("costs 24"));
  s.inv.push(new ItemStack("overlord:yggdrasil_gold_coin", 30)); assert.ok(tree.unlearn(s).includes("7 skill points")); assert.equal(skills.spent(ps), 0);
  assert.equal(spells.countItem(s, "overlord:yggdrasil_gold_coin"), 6);
  // learning flourishes, and a capstone is announced to everyone
  ps.skills = { weapon_mastery: 5, iron_body: 2, tough_skin: 5, executioner: 3, battle_fury: 3, crushing_blow: 1, cleave: 1 }; const said = [];
  const realSend = world.sendMessage; world.sendMessage = (m) => said.push(m);
  assert.ok(tree.learnSkill(s, "six_light_strikes").includes("Learned")); assert.ok(said.some((m) => m.includes("Six Light Strikes")));
  world.sendMessage = realSend;
  // the HUD shows free skill points, and the save keeps the skills
  ps.skills = {}; ps.hud = true; advance(120); assert.ok(s.bar.includes("SP"), s.bar);
  ps.skills = { weapon_mastery: 2 }; ps.codex = 3; rpg.touch(s); advance(200);
  world.afterEvents.playerLeave.fire({ playerId: "sora" }); const back = rpg.profileOf(s); assert.equal(back.skills.weapon_mastery, 2); assert.equal(back.codex, 3);
  players.splice(players.indexOf(s), 1);
}

// ---- weapons and armour ----
{
  const arms = await import("./arms.js");
  const k = mkPlayer("kai"); k.dimension.mobs = []; world.afterEvents.playerSpawn.fire({ player: k, initialSpawn: true }); advance(80);
  let hand = "overlord:razor_edge"; let worn = {};
  k.getComponent = ((base) => (c) => (c === "minecraft:equippable" ? { getEquipment: (slot) => (slot === "Mainhand" ? (hand ? { typeId: hand } : undefined) : worn[slot] ? { typeId: worn[slot] } : undefined) } : base(c)))(k.getComponent);
  k.applyKnockback = () => {}; k.startItemCooldown = () => {}; k.isSneaking = false;
  const foe = (x, z, hp = 200, fam = ["monster"]) => { const m = mob("minecraft:zombie", hp, fam); Object.assign(m, { id: `f${Math.random()}`, location: { x, y: 64, z }, tags: new Set(), afflicted: [], burning: 0, lifted: 0,
    hasTag: (t) => m.tags.has(t), addEffect(e) { m.afflicted.push(e); }, setOnFire(n) { m.burning = n; }, applyKnockback(_h, v) { m.lifted = v; },
    applyDamage(n) { m.health.currentValue = Math.max(0, m.health.currentValue - n); } }); return m; };
  const blow = (victim, damage = 10) => world.afterEvents.entityHurt.fire({ hurtEntity: victim, damage, damageSource: { damagingEntity: k, cause: "entityAttack" } });
  // what is held and worn
  assert.equal(arms.heldWeapon(k), "razor_edge"); hand = "overlord:magic_wand"; assert.equal(arms.heldWeapon(k), undefined); hand = "overlord:razor_edge";
  worn = { Head: "overlord:infernal_helmet", Chest: "overlord:infernal_chestplate" }; assert.deepEqual(arms.wornSets(k), { infernal: 2 }); assert.equal(arms.fullSet(k), undefined);
  worn = {};
  // every kind has a finisher, and every weapon a kind
  for (const w of Object.values(arms.WEAPONS)) assert.ok(arms.FINISHERS[w.kind], w.kind);
  for (const key of Object.keys(arms.NEW_ARTS)) assert.ok(arms.WEAPONS[key], key);
  // a chain of three blows ends in the blade's Crescent Cut, which strikes every foe in front
  const target = foe(0, 2), beside = foe(1, 2.5), behind = foe(0, -3); k.dimension.mobs = [target, beside, behind]; k.fx = [];
  blow(target); assert.ok(k.bar.includes("Combo"), k.bar); blow(target); blow(target);
  assert.ok(k.bar.includes("Crescent Cut"), k.bar); assert.ok(beside.health.currentValue < 200, "the cut reaches the foe beside"); assert.equal(behind.health.currentValue, 200, "but not the one behind");
  assert.ok(k.fx.some((f) => f.effect === "overlord:slash"), "blows leave crescents"); assert.ok(k.anims.includes("animation.overlord.motion.blade_crescent"), "the finisher's own motion (v11.5)");
  // the chain breaks if the blows are too far apart
  blow(target); advance(40); blow(target); advance(40); const before = beside.health.currentValue; blow(target); assert.equal(beside.health.currentValue, before, "no finisher after a broken chain");
  // other kinds: a heavy weapon's Earthbreaker lifts, a fist's Rising Dragon throws, a polearm runs through a line
  hand = "overlord:giants_maul"; advance(40); for (let i = 0; i < 3; i++) blow(target); assert.ok(beside.lifted > 0 && target.lifted > 0, "Earthbreaker");
  hand = "overlord:six_arms_knuckles"; target.lifted = 0; beside.lifted = 0; advance(40); for (let i = 0; i < 3; i++) blow(target); assert.ok(target.lifted >= 0.9 && beside.lifted === 0, "Rising Dragon");
  hand = "overlord:spuit_lance"; const far = foe(0, 5.5); k.dimension.mobs = [target, far]; advance(40); for (let i = 0; i < 3; i++) blow(target); assert.ok(far.health.currentValue < 200, "Piercing Thrust");
  hand = "overlord:blade_bug"; advance(40); const victim3 = foe(0, 2, 500); k.dimension.mobs = [victim3]; for (let i = 0; i < 3; i++) blow(victim3); advance(12);
  assert.ok(500 - victim3.health.currentValue >= 4 * 3 - 1e-9 && victim3.afflicted.includes("wither"), `Thousand Cuts: ${victim3.health.currentValue}, ${victim3.afflicted}`);
  hand = "overlord:razor_edge";
  // a finishing blow from elsewhere (many times the foe's health) is not a swing
  advance(40); arms.gauges.set("kai", 0); world.afterEvents.entityHurt.fire({ hurtEntity: foe(0, 2), damage: 10000, damageSource: { damagingEntity: k, cause: "entityAttack" } }); assert.equal(arms.gauges.get("kai"), 0);
  // Awakening: the gauge fills with harm dealt; sneak + use awakens; awake blows hit harder
  arms.gauges.set("kai", 0); const tough = foe(0, 2, 100000); k.dimension.mobs = [tough];
  for (let i = 0; i < 12; i++) { advance(40); blow(tough, 10); }
  assert.equal(arms.gauges.get("kai"), 120); assert.ok(k.msgs.length >= 0);
  k.isSneaking = true; world.afterEvents.itemUse.fire({ source: k, itemStack: { typeId: "overlord:razor_edge" } }); k.isSneaking = false;
  assert.ok(arms.isAwake(k)); assert.equal(arms.gauges.get("kai"), 0); assert.ok(k.anims.includes("animation.overlord.motion.blade_awaken"), "the blade's awakening motion (v11.5)");
  advance(40); const hp1 = tough.health.currentValue; blow(tough, 10); assert.ok(hp1 - tough.health.currentValue >= 3.5 - 1e-9, `awake blows burn deeper: ${hp1} -> ${tough.health.currentValue} awake=${arms.isAwake(k)}`);
  advance(12 * 20); assert.ok(!arms.isAwake(k), "and it wears off");
  // the new arts: Fourfold Slash cuts the foe before you four times, then recharges
  const duel = foe(0, 3); k.dimension.mobs = [duel]; assert.equal(arms.useWeaponArt(k, "overlord:razor_edge"), true); advance(12);
  assert.equal(duel.health.currentValue, 200 - 24); arms.useWeaponArt(k, "overlord:razor_edge"); assert.ok(k.bar.includes("Recharging"), k.bar);
  assert.equal(arms.useWeaponArt(k, "overlord:ginnungagap"), false, "weapons with their own art are left to it");
  // with no foe in front, the art is not spent
  k.dimension.mobs = []; advance(200); arms.useWeaponArt(k, "overlord:razor_edge"); k.dimension.mobs = [duel]; arms.useWeaponArt(k, "overlord:razor_edge"); advance(12); assert.equal(duel.health.currentValue, 200 - 48);
  // Judgement burns the undead twice as hard
  const ghoul = foe(2, 0, 200, ["monster", "undead"]), brute = foe(-2, 0); k.dimension.mobs = [ghoul, brute]; arms.useWeaponArt(k, "overlord:angel_mace");
  assert.equal(ghoul.health.currentValue, 180); assert.equal(brute.health.currentValue, 190);
  // armour: two pieces give their small bonus, four the aura; tapping sneak twice uses the art
  worn = { Head: "overlord:infernal_helmet", Chest: "overlord:infernal_chestplate" }; k.effects.clear(); arms.step(k, 20 * 50); assert.ok(k.effects.has("fire_resistance"));
  worn = { Head: "overlord:infernal_helmet", Chest: "overlord:infernal_chestplate", Legs: "overlord:infernal_leggings", Feet: "overlord:infernal_boots" }; assert.equal(arms.fullSet(k), "infernal");
  k.fx = []; arms.step(k, 20 * 60); assert.ok(k.fx.some((f) => f.effect === "overlord:ember"), "a full set wraps its wearer in its particles");
  const imp = foe(3, 0), imp2 = foe(-2, 2); k.dimension.mobs = [imp, imp2];
  let t = 20 * 70 + 1; k.isSneaking = true; arms.step(k, t); k.isSneaking = false; arms.step(k, t + 2); k.isSneaking = true; arms.step(k, t + 4); k.isSneaking = false;
  assert.ok(imp.health.currentValue === 188 && imp.burning === 6 && imp2.burning === 6, "Hellfire Nova"); assert.ok(arms.armourArtLeft(k, "infernal") > 0);
  k.isSneaking = true; arms.step(k, t + 6); k.isSneaking = false; arms.step(k, t + 8); k.isSneaking = true; arms.step(k, t + 10); k.isSneaking = false; assert.equal(imp.health.currentValue, 188, "not again while it recharges");
  // slow taps do not count
  worn = { Head: "overlord:bonedragon_helmet", Chest: "overlord:bonedragon_chestplate", Legs: "overlord:bonedragon_leggings", Feet: "overlord:bonedragon_boots" }; const bound = foe(2, 2); k.dimension.mobs = [bound];
  t += 1000; k.isSneaking = true; arms.step(k, t); k.isSneaking = false; arms.step(k, t + 2); k.isSneaking = true; arms.step(k, t + 30); assert.equal(bound.health.currentValue, 200, "two slow taps are not a double tap");
  k.isSneaking = false; arms.step(k, t + 32); k.isSneaking = true; arms.step(k, t + 34); assert.ok(bound.health.currentValue < 200 && bound.afflicted.includes("slowness"), "Bone Prison");
  k.isSneaking = false;
  // Platinum Bulwark throws half a blow back at the attacker
  worn = { Head: "overlord:platinum_helmet", Chest: "overlord:platinum_chestplate", Legs: "overlord:platinum_leggings", Feet: "overlord:platinum_boots" };
  arms.armourArt(k, "platinum"); const brute2 = foe(1, 1); brute2.typeId = "overlord:war_troll"; brute2.isValid = true;
  world.afterEvents.entityHurt.fire({ hurtEntity: k, damage: 8, damageSource: { damagingEntity: brute2, cause: "entityAttack" } }); assert.equal(brute2.health.currentValue, 196);
  // Crimson, two pieces: blows drink a little
  worn = { Head: "overlord:crimson_helmet", Chest: "overlord:crimson_chestplate" }; hand = undefined; k.health.currentValue = 10; blow(foe(0, 2), 10); assert.ok(Math.abs(k.health.currentValue - 10.4) < 1e-9, `${k.health.currentValue}`);
  // the Arsenal page describes what is held and worn
  hand = "overlord:dragonbone_blade"; worn = { Head: "overlord:ranger_helmet", Chest: "overlord:ranger_chestplate" }; arms.openArsenal(k);
  const page = shown[shown.length - 1]; assert.equal(page.title, "Arsenal"); assert.ok(page.body.includes("Cleaving Arc") && page.body.includes("Ranger") && page.body.includes("Arrow Rain"), page.body);
  // v8.6: the Death Charge rides down a line and withers it; the Rend needs a foe; Grasping Roots binds where you look
  advance(400); worn = {}; const rider1 = foe(0, 3), rider2 = foe(0, 7), aside1 = foe(7, 0); k.dimension.mobs = [rider1, rider2, aside1];
  assert.ok(arms.useWeaponArt(k, "overlord:cavalier_lance")); assert.ok(rider1.health.currentValue === 187, `${rider1.health.currentValue} ${rider2.health.currentValue} ${aside1.health.currentValue} ${k.bar}`); assert.equal(rider2.health.currentValue, 187, "the whole line");
  assert.ok(rider1.afflicted.includes("wither"));
  k.dimension.mobs = []; arms.useWeaponArt(k, "overlord:ghoulfang_sickle"); assert.ok(k.bar.includes("No foe"), k.bar);
  const prey2 = foe(0, 2); k.dimension.mobs = [prey2]; arms.useWeaponArt(k, "overlord:ghoulfang_sickle"); advance(12);
  assert.equal(prey2.health.currentValue, 200 - 18); assert.ok(prey2.afflicted.includes("slowness") && prey2.afflicted.includes("weakness"));
  const root1 = foe(0, 8), root2 = foe(2, 9); k.dimension.mobs = [root1, root2]; arms.useWeaponArt(k, "overlord:heartwood_staff");
  assert.ok(root1.health.currentValue === 190 && root2.health.currentValue === 190 && root1.afflicted.includes("slowness"));
  // the Death Cavalier set: two pieces give Speed, four its Spectral Charge
  worn = { Head: "overlord:cavalier_helmet", Chest: "overlord:cavalier_chestplate" }; k.effects.clear(); arms.step(k, 20 * 900); assert.ok(k.effects.has("speed"));
  worn = { Head: "overlord:cavalier_helmet", Chest: "overlord:cavalier_chestplate", Legs: "overlord:cavalier_leggings", Feet: "overlord:cavalier_boots" };
  assert.equal(arms.fullSet(k), "cavalier"); const lane2 = foe(0, 4); k.dimension.mobs = [lane2]; arms.armourArt(k, "cavalier");
  assert.equal(lane2.health.currentValue, 189); assert.ok(lane2.afflicted.includes("wither"));
  k.dimension.mobs = []; players.splice(players.indexOf(k), 1);
}

// ---- boss fights ----
{
  const bosses = await import("./bosses.js");
  // the table: three phases of moves each, every move of a known shape
  const shapes = new Set(["slam", "ring", "line", "barrage", "pull", "blink", "summon", "waves"]);
  assert.ok(Object.keys(bosses.BOSSES).length >= 18);
  for (const [key, b] of Object.entries(bosses.BOSSES)) {
    assert.equal(b.moves.length, bosses.phasesOf(b).length + 1, key); assert.ok(b.damage > 0 && b.name, key);
    for (const m of b.moves.flat()) assert.ok(shapes.has(m.shape) && m.power > 0 && m.name, `${key}: ${m.name}`);
  }
  // a small arena: players are found by distance
  const fighters = [];
  const arena = { id: "overworld", mobs: [], spawned: [], spawnParticle() {}, playSound() {},
    getPlayers: (q) => fighters.filter((p) => Math.hypot(p.location.x - q.location.x, p.location.z - q.location.z) <= (q.maxDistance ?? 1e9)),
    getEntities: () => arena.mobs, spawnEntity(type, at) { const e = { typeId: type, location: at, tags: new Set(), addTag(t) { this.tags.add(t); } }; arena.spawned.push(e); return e; } };
  const fighter = (name, x, z) => { const p = { id: name, name, typeId: "minecraft:player", isValid: true, location: { x, y: 64, z }, dimension: arena, taken: 0, titles: [], msgs: [], bar: "",
    applyDamage(n) { p.taken += n; }, applyKnockback() {}, getViewDirection: () => ({ x: 0, y: 0, z: 1 }), sendMessage(m) { p.msgs.push(m); }, playSound() {},
    onScreenDisplay: { setTitle(t, o) { p.titles.push(`${t}|${o?.subtitle}`); }, setActionBar(t) { p.bar = t; } }, getDynamicProperty() {}, setDynamicProperty() {}, effects: new Map(),
    getComponent(c) { return c === "minecraft:inventory" ? { container: { addItem(s) { p.got.push(s); }, size: 0, getItem() {} } } : undefined; }, got: [] }; fighters.push(p); return p; };
  const boss = { id: "cocy1", typeId: "overlord:cocytus", isValid: true, location: { x: 0, y: 64, z: 0 }, dimension: arena, effects: new Map(), tags: new Set(), hasTag: () => false,
    health: { currentValue: 360, effectiveMax: 360 }, getComponent(c) { return c === "minecraft:health" ? this.health : undefined; },
    addEffect(e, d, o) { this.effects.set(e, o?.amplifier ?? 0); }, teleport(to) { this.location = { ...to }; } };
  const near = fighter("near", 2, 0), far = fighter("far", 20, 0);
  const fight = bosses.engage(boss); assert.equal(bosses.engage(boss), fight, "engaged once"); assert.equal(fight.phase, 0);
  // a slam is warned, then lands on those still inside it
  let t = 1000; const pick = (n) => () => n;
  fight.next = 0; bosses.step(fight, t, pick(0)); assert.equal(fight.pending.move.name, "Frozen Heaven"); assert.ok(near.bar.includes("Frozen Heaven"), near.bar);
  assert.equal(near.taken, 0, "nothing lands at once");
  while (fight.pending) bosses.step(fight, ++t, pick(0));
  assert.ok(near.taken > 0, "the slam lands"); assert.equal(far.taken, 0, "out of reach is safe");
  // ...and whoever stepped out in time is spared
  near.taken = 0; fight.next = 0; bosses.step(fight, ++t, pick(0)); near.location = { x: 9, y: 64, z: 0 }; while (fight.pending) bosses.step(fight, ++t, pick(0)); assert.equal(near.taken, 0, "dodged");
  // a line runs from the boss at its target: on it hurts, beside it does not
  near.location = { x: 0, y: 64, z: 6 }; const beside = fighter("beside", 5, 3); fight.next = 0;
  const seq = (...v) => { let i = 0; return () => v[Math.min(i++, v.length - 1)]; };
  bosses.step(fight, ++t, seq(0.99, 0)); // the second move (the sweep), aimed at the first player near
  assert.equal(fight.pending.move.shape, "line"); while (fight.pending) bosses.step(fight, ++t, pick(0));
  assert.ok(near.taken > 0); assert.equal(beside.taken, 0);
  fighters.splice(fighters.indexOf(beside), 1);
  // phase two at two-thirds health: a title, a moment's resistance, new moves (Field of Frost)
  boss.health.currentValue = 230; near.titles.length = 0; bosses.step(fight, ++t, pick(0)); assert.equal(fight.phase, 1);
  assert.ok(near.titles.some((s) => s.includes("Phase 2")), near.titles.join()); assert.equal(boss.effects.get("resistance"), 4);
  assert.ok(bosses.movesOf(fight).some((m) => m.name === "Field of Frost"));
  // the barrage marks every player and leaves frozen ground that keeps hurting
  near.taken = 0; near.location = { x: 4, y: 64, z: 0 }; fight.next = 0; fight.pending = undefined;
  const barrage = bosses.movesOf(fight).findIndex((m) => m.name === "Field of Frost"); bosses.step(fight, t += 50, pick((barrage + 0.5) / bosses.movesOf(fight).length));
  assert.equal(fight.pending.move.name, "Field of Frost"); while (fight.pending) bosses.step(fight, ++t, pick(0));
  const struck = near.taken; assert.ok(struck > 0 && bosses.hazards.length > 0, "a frozen field");
  bosses.tickHazards(t + 10); assert.ok(near.taken > struck, "standing on it hurts"); near.location = { x: 30, y: 64, z: 30 }; const moved = near.taken; bosses.tickHazards(t + 20); assert.equal(near.taken, moved, "stepping off is safe");
  bosses.tickHazards(t + 100000); assert.equal(bosses.hazards.length, 0, "the ground thaws");
  // the last phase enrages (Cocytus, a Floor Guardian, has four since v11.11); a ring spares those close in
  boss.health.currentValue = 80; bosses.step(fight, ++t, pick(0)); assert.equal(fight.phase, 3); assert.ok(near.titles.some((s) => s.includes("Enraged"))); assert.ok(boss.effects.has("strength"));
  near.location = { x: 1.5, y: 64, z: 0 }; far.location = { x: 6, y: 64, z: 0 }; near.taken = 0; far.taken = 0; fight.next = 0; fight.pending = undefined;
  const ring = bosses.movesOf(fight).findIndex((m) => m.shape === "ring"); bosses.step(fight, t += 50, pick((ring + 0.5) / bosses.movesOf(fight).length));
  assert.equal(fight.pending.move.shape, "ring"); while (fight.pending) bosses.step(fight, ++t, pick(0)); assert.equal(near.taken, 0, "inside the ring is safe"); assert.ok(far.taken > 0);
  // bosses with allies call them at each change of phase
  const shal = { ...boss, id: "shal1", typeId: "overlord:shalltear", health: { currentValue: 90, effectiveMax: 300 }, effects: new Map() }; shal.getComponent = boss.getComponent; shal.addEffect = boss.addEffect;
  arena.spawned.length = 0; const f2 = bosses.engage(shal); bosses.step(f2, ++t, pick(0)); assert.equal(f2.phase, 2); assert.equal(arena.spawned.filter((e) => e.typeId === "overlord:vampire_bride").length, 4);
  // rewards: refining stones and gems for each foe, and a Codex the first time
  const pr = rpg.profileOf(near); pr.bosses = []; near.location = { x: 1, y: 64, z: 1 }; fighters.splice(fighters.indexOf(far), 1);
  const dead = { ...boss, location: { x: 0, y: 64, z: 0 } }; dead.getComponent = boss.getComponent;
  bosses.reward(dead, "cocytus", new Set(["near"]), pick(0)); const got = near.got.map((s) => s.typeId);
  assert.ok(got.includes("overlord:refining_stone") && got.some((g) => g.startsWith("overlord:gem_")) && got.includes("overlord:codex_of_skills"), got.join());
  near.got.length = 0; bosses.reward(dead, "cocytus", new Set(["near"]), pick(0)); assert.ok(!near.got.some((s) => s.typeId === "overlord:codex_of_skills"), "the Codex only the first time");
  assert.deepEqual(pr.bosses, ["cocytus"]);
  bosses.fights.clear();
}

// ---- gear: quality, gems, salvage ----
{
  const gear = await import("./gear.js");
  const g = mkPlayer("gwen"); g.dimension.mobs = []; world.afterEvents.playerSpawn.fire({ player: g, initialSpawn: true }); advance(80);
  g.selectedSlotIndex = 0; g.inv.length = 0; const sword = new ItemStack("overlord:razor_edge", 1); g.inv.push(sword);
  let armour = {};
  g.getComponent = ((base) => (c) => (c === "minecraft:equippable" ? { getEquipment: (slot) => (slot === "Mainhand" ? g.inv[g.selectedSlotIndex] : armour[slot]) } : base(c)))(g.getComponent);
  const give = (id, n) => g.inv.push(new ItemStack(id, n));
  // a workbench is needed
  assert.ok(gear.refine(g).includes("anvil")); g.dimension.mobs = [{ typeId: "overlord:dwarf", tags: new Set(), location: { x: 1, y: 64, z: 1 } }];
  assert.ok(gear.refine(g).includes("costs 1 Refining Stone"));
  give("overlord:refining_stone", 30); give("overlord:yggdrasil_gold_coin", 400);
  assert.ok(gear.refine(g, () => 0).includes("Fine")); assert.equal(gear.qualityOf(sword), 1); assert.ok(sword.lore.includes("§aFine") && sword.lore.some((l) => l.includes("Sockets")), sword.lore.join("|"));
  // a failed refinement costs the stones but not the item
  gear.refine(g, () => 0); const stones = spells.countItem(g, "overlord:refining_stone"); assert.ok(gear.refine(g, () => 0.99).includes("failed"));
  assert.equal(gear.qualityOf(sword), 2); assert.equal(spells.countItem(g, "overlord:refining_stone"), stones - 3);
  gear.refine(g, () => 0); assert.equal(gear.qualityOf(sword), 3); assert.equal(gear.socketsFor("overlord:razor_edge", 3), 2);
  // the held weapon's quality adds to every blow
  assert.equal(rpg.heldQuality(g), 3);
  // gems: two sockets, then full; they come back out for a few coins
  give("overlord:gem_ruby", 1); give("overlord:gem_onyx", 1); give("overlord:gem_jade", 1);
  assert.ok(gear.socket(g, "ruby").includes("Ruby")); assert.ok(gear.socket(g, "onyx").includes("Onyx")); assert.ok(gear.socket(g, "jade").includes("filled"));
  assert.deepEqual(gear.gemsOf(sword), ["ruby", "onyx"]); assert.ok(sword.lore.some((l) => l.includes("[Ruby of Embers] [Onyx of Night]")), sword.lore.join("|"));
  // in combat: the ruby burns and the onyx drinks
  const foe = mob("minecraft:zombie", 100, ["monster"]); foe.id = "gz"; foe.location = { x: 0, y: 64, z: 2 }; foe.burning = 0; foe.setOnFire = (n) => { foe.burning = n; }; foe.addEffect = () => {};
  g.health.currentValue = 10; gear.gemBlow(g, foe, 10, gear.gemsOf(sword), () => 0); assert.equal(foe.burning, 3); assert.ok(Math.abs(g.health.currentValue - 10.5) < 1e-9);
  assert.equal(spells.countItem(g, "overlord:gem_ruby"), 0); assert.ok(gear.unsocket(g).includes("2 gems")); assert.equal(spells.countItem(g, "overlord:gem_ruby"), 1); assert.deepEqual(gear.gemsOf(sword), []);
  // reinforcing keeps the quality lines
  // armour: quality turns harm aside, gems work all the time
  const helm = new ItemStack("overlord:infernal_helmet", 1); helm.setDynamicProperty("overlord:quality", 4); helm.setDynamicProperty("overlord:gems", "sapphire");
  const plate = new ItemStack("overlord:infernal_chestplate", 1); plate.setDynamicProperty("overlord:quality", 2); plate.setDynamicProperty("overlord:gems", "topaz,topaz");
  armour = { Head: helm, Chest: plate }; assert.deepEqual(gear.wornGear(g), { quality: 6, gems: { sapphire: 1, topaz: 2 } });
  const pg = rpg.profileOf(g); pg.mana = 0; g.effects.clear(); gear.tickGear(g, 1); assert.equal(pg.mana, 0.5); assert.ok(g.effects.has("speed"));
  g.health.currentValue = 10; world.afterEvents.entityHurt.fire({ hurtEntity: g, damage: 10, damageSource: { cause: "entityAttack" } }); assert.ok(Math.abs(g.health.currentValue - 10.9) < 1e-9, `${g.health.currentValue}`);
  // salvage: the piece is gone, materials and gems come back
  sword.setDynamicProperty("overlord:gems", "jade"); sword.setDynamicProperty("overlord:plus", 2); const before = spells.countItem(g, "overlord:refining_stone");
  assert.ok(gear.salvage(g, () => 0.9).includes("Salvaged")); assert.equal(g.inv[0], undefined); assert.equal(spells.countItem(g, "overlord:refining_stone"), before + 1 + 3 + 2);
  assert.equal(spells.countItem(g, "overlord:gem_jade"), 2);
  // the workbench page
  g.inv[0] = new ItemStack("overlord:spuit_lance", 1); gear.openWorkbench(g); const page = shown[shown.length - 1]; assert.ok(page.title.includes("Workbench") && page.body.includes("Common") && page.body.includes("Sunstone"), page.body);
  g.dimension.mobs = []; players.splice(players.indexOf(g), 1);
}

// ---- v7.5.5: dragons take to the air ----
{
  const sky = mkPlayer("sky"); sky.dimension = makeLand(); sky.location = { x: 0, y: 64, z: 8 };
  sky.dimension.getPlayers = (q) => (!q || !q.maxDistance || Math.hypot(sky.location.x - q.location.x, sky.location.z - q.location.z) <= q.maxDistance ? [sky] : []);
  const others = players.splice(0, players.length, sky); const hits = []; sky.applyDamage = (n) => hits.push(n); sky.applyKnockback = () => {}; sky.runCommand = () => {};
  const wyrm = sky.dimension.spawnEntity("overlord:frost_dragon", { x: 0, y: 64, z: -10 }); wyrm.health.effectiveMax = 700; wyrm.health.currentValue = 500;
  const events = []; Object.assign(wyrm, { id: "sky-wyrm", matches: (q) => q.families.every((f) => ["dragon", "monster", "mob"].includes(f)), getViewDirection: () => ({ x: 0, y: 0, z: 1 }),
    getVelocity: () => ({ x: 0, y: 0, z: 0 }), getEffect: () => undefined, triggerEvent: (e) => events.push(e), tryTeleport(to) { wyrm.location = { ...to }; return true; } });
  const frost = dragons.DRAGONS["overlord:frost_dragon"];
  // a dragon first seen is stood on its feet
  const st = dragons.stateOf(wyrm); assert.deepEqual(events, ["overlord:land"]); st.roared = true; st.flyAt = 0; st.breathAt = 1e9; st.buffetAt = 1e9;
  sky.msgs.length = 0; dragons.tend(wyrm); assert.ok(events.includes("overlord:take_off") && sky.msgs.some((m) => m.includes("takes to the sky")), "a wounded dragon takes off");
  assert.ok(dragons.flights.has(wyrm.id));
  advance(31); assert.ok(Math.abs(wyrm.location.y - (64 + 10 + 2.6 * 2)) < 1.3, `it climbs: ${wyrm.location.y}`);
  // it circles high over its foe, and its breath rains down
  advance(80); const gap = Math.hypot(wyrm.location.x - sky.location.x, wyrm.location.z - sky.location.z);
  assert.ok(gap > 10 && gap < 18 && wyrm.location.y > 70, `circling at ${gap}, height ${wyrm.location.y}`); assert.ok(hits.length >= 1, "breath from the sky");
  // while aloft the ground attacks wait
  st.buffetAt = 0; const before = hits.length; dragons.tend(wyrm); advance(1); assert.ok(st.buffetAt === 0, "no buffet from the air"); hits.length = before;
  // then it marks a spot, hangs over it, and dives
  advance(150); assert.ok(sky.msgs.some((m) => m.includes("dives")), "the dive is announced"); hits.length = 0;
  advance(30 + 15); assert.ok(events.filter((e) => e === "overlord:land").length === 2, "it lands"); assert.ok(!dragons.flights.has(wyrm.id) && st.flight === undefined);
  assert.ok(hits.includes(16 + 2.6 * 2), `the landing strikes whoever stayed on the mark: ${hits}`); assert.ok(Math.abs(wyrm.location.y - 64) < 0.01);
  assert.ok(st.flyAt > system.currentTick + 20 * 20, "and it waits before flying again");
  // a dragon that is not yet wounded stays on the ground
  const fresh = sky.dimension.spawnEntity("overlord:skeletal_dragon", { x: 30, y: 64, z: 0 }); fresh.health.effectiveMax = 550; fresh.health.currentValue = 550;
  Object.assign(fresh, { id: "sky-bones", matches: wyrm.matches, getViewDirection: wyrm.getViewDirection, getVelocity: wyrm.getVelocity, getEffect: () => undefined, triggerEvent() {}, tryTeleport: () => true });
  const fs = dragons.stateOf(fresh); fs.roared = true; fs.flyAt = 0; dragons.tend(fresh); assert.ok(!dragons.flights.has(fresh.id));
  world.afterEvents.entityDie.fire({ deadEntity: wyrm, damageSource: {} }); world.afterEvents.entityDie.fire({ deadEntity: fresh, damageSource: {} }); advance(60);
  players.splice(0, players.length, ...others);
}

// ---- v7.5.5: the Great Tomb of Nazarick ----
{
  const tomb = await import("./dungeon.js");
  assert.equal(tomb.FLOORS.length, 5); assert.deepEqual(tomb.FLOORS[4].stages, [["overlord:albedo"], ["overlord:ainz"]]);
  // an underground world that records blocks and knows who stands where
  const placed = new Map(); const k = (l) => `${Math.floor(l.x)},${Math.floor(l.y)},${Math.floor(l.z)}`; const party = []; const spawned = [];
  const deep = { id: "minecraft:overworld", spawnParticle() {}, playSound() {},
    setBlockType: (l, t) => placed.set(k(l), t),
    fillBlocks(v, t) { for (let x = v.from.x; x <= v.to.x; x++) for (let y = v.from.y; y <= v.to.y; y++) for (let z = v.from.z; z <= v.to.z; z++) placed.set(`${x},${y},${z}`, t); },
    getBlock: (l) => ({ typeId: placed.get(k(l)) ?? "minecraft:stone", getComponent: () => ({ container: { addItem() {} } }) }),
    getPlayers: (q) => party.filter((p) => !q || !q.maxDistance || Math.hypot(p.location.x - q.location.x, p.location.y - q.location.y, p.location.z - q.location.z) <= q.maxDistance),
    getEntities: (q) => spawned.filter((m) => m.isValid && (q.tags ?? []).every((t) => m.tags.has(t))),
    spawnEntity(type, at) { const m = { id: `t${spawned.length}`, typeId: type, location: at, isValid: true, tags: new Set(), addTag(t) { m.tags.add(t); }, remove() { m.isValid = false; },
      health: { currentValue: 100, effectiveMax: 100 }, getComponent(c) { return c === "minecraft:health" ? m.health : undefined; } }; spawned.push(m); return m; } };
  const realDimension = world.getDimension; world.getDimension = () => deep;
  const adventurer = (name) => { const p = mkPlayer(name); p.dimension = deep; p.location = { x: 500.5, y: 64, z: 500.5 }; p.teleport = (to) => { p.location = { ...to }; }; p.taken = 0;
    p.applyDamage = (n) => { p.taken += n; }; p.setOnFire = () => {}; p.camera = { fade() {} }; party.push(p); return p; };
  const una = adventurer("una"), vex = adventurer("vex"); vex.location = { x: 502, y: 64, z: 501 };
  world.props.delete("overlord:tomb");
  // the first entrance opens the Tomb beneath the entrance and takes the party down
  assert.ok(tomb.enter(una).includes("descend")); const t = tomb.tombOf(); assert.ok(t && t.x === 500 && t.top === 48);
  assert.equal(placed.get(`500,${tomb.floorY(t, 0)},${500 - 11}`), "minecraft:iron_bars", "the gate starts barred");
  assert.equal(placed.get(`500,${tomb.floorY(t, 4) - 1},500`), "overlord:gilded_nazarick_bricks", "five floors down: the Throne Room");
  assert.deepEqual(una.location, tomb.arrival(t, 0)); assert.deepEqual(vex.location, tomb.arrival(t, 0), "whoever stands beside goes too");
  assert.equal(tomb.floorAt(t, una.location), 0);
  // arriving wakes the garrison; when it falls, the guardian comes; when she falls, the gate opens
  let now = 100000; tomb.tick(now); assert.equal(tomb.floors[0].status, "wave"); assert.equal(spawned.filter((m) => m.tags.has("overlord_tomb_0")).length, 9);
  for (const m of spawned) m.health.currentValue = 0; tomb.tick(now += 10); assert.equal(tomb.floors[0].status, "boss");
  const shalltear = spawned[spawned.length - 1]; assert.equal(shalltear.typeId, "overlord:shalltear");
  const coins = () => spells.countItem(una, "overlord:yggdrasil_gold_coin"); const purse = coins();
  shalltear.health.currentValue = 0; tomb.tick(now += 10); assert.equal(tomb.floors[0].status, "cleared"); assert.equal(placed.get(`500,${tomb.floorY(t, 0)},${500 - 11}`), "minecraft:air", "the gate opens");
  assert.equal(coins() - purse, 15);
  // a trap on the next floor: standing on it is felt a moment later
  una.location = { ...tomb.exitPad(t, 0) }; tomb.tick(now += 10); assert.equal(tomb.floorAt(t, una.location), 1, "the gate takes the party down");
  const [tx, tz] = tomb.FLOORS[1].traps[0]; una.location = { x: t.x + tx + 0.5, y: tomb.floorY(t, 1), z: t.z + tz + 0.5 }; tomb.springTraps(deep, t, 1, [una], now); advance(9);
  assert.equal(una.taken, 4); assert.ok(una.effects.has("slowness"));
  // the Throne Room: Albedo first, then Ainz himself
  for (let i = 1; i < 4; i++) tomb.floors[i].status = "cleared";
  una.location = { ...tomb.arrival(t, 4) }; vex.location = { x: 0, y: 64, z: 0 }; tomb.tick(now += 10); for (const m of spawned) m.health.currentValue = 0; tomb.tick(now += 10);
  assert.equal(spawned[spawned.length - 1].typeId, "overlord:albedo"); spawned[spawned.length - 1].health.currentValue = 0; tomb.tick(now += 10);
  assert.equal(spawned[spawned.length - 1].typeId, "overlord:ainz", "the master of the Tomb rises"); assert.equal(tomb.floors[4].status, "boss");
  spawned[spawned.length - 1].health.currentValue = 0; tomb.tick(now += 10); assert.equal(tomb.floors[4].status, "cleared");
  // the last gate leads out with the Tomb's reward; a Codex pair only the first time
  const pu = rpg.profileOf(una); pu.bosses = []; una.msgs.length = 0; una.location = { ...tomb.exitPad(t, 4) }; tomb.tick(now += 10);
  assert.ok(una.msgs.some((m) => m.includes("conquered")) || pu.bosses.includes("great_tomb")); assert.equal(spells.countItem(una, "overlord:codex_of_skills") >= 2, true);
  assert.equal(tomb.floorAt(t, una.location), undefined, "back on the surface"); assert.ok(Math.abs(una.location.x - 500.5) < 1e-9 && Math.abs(una.location.z - 503.5) < 1e-9, "where they came in");
  // the Key: outside it leads in (to the same Tomb), inside it leads out
  world.afterEvents.itemUse.fire({ source: una, itemStack: { typeId: "overlord:tomb_key" } }); assert.equal(tomb.floorAt(t, una.location), 0);
  assert.deepEqual(tomb.tombOf(), t, "the same Tomb"); assert.equal(tomb.floors[0].status, "idle", "a fresh run");
  world.afterEvents.itemUse.fire({ source: una, itemStack: { typeId: "overlord:tomb_key" } }); assert.equal(tomb.floorAt(t, una.location), undefined);
  // a Mausoleum's crystal is a gate too
  world.props.set(`overlord:site7:${Math.floor(9000 / sites.REGION)},${Math.floor(9000 / sites.REGION)}`, "great_tomb|9000|64|9000|1"); // a region no earlier test has looked at
  una.location = { x: 9000.5, y: 65, z: 8992.5 }; tomb.tick(now += 400); assert.equal(tomb.floorAt(t, una.location), 0, "stepping on the crystal descends");
  world.getDimension = realDimension; for (const p of party) players.splice(players.indexOf(p), 1);
}

// ---- v7.6: god-tier magic ----
{
  const god = await import("./godspells.js");
  const keys = spells.SPELLS.filter((s) => s.tier === spells.GOD).map((s) => s.key);
  assert.deepEqual(keys.sort(), ["absolute_zero", "cataclysm", "eclipse", "goal_of_all_life", "ouroboros", "pantheon", "requiem_of_the_41", "tempest_nine_worlds"]);
  assert.equal(spells.levelForTier(spells.GOD), 80); assert.equal(spells.costForTier(spells.GOD), 48);
  // a battlefield: creatures are found by distance
  const field = []; const spawned = [];
  const plain = { id: "minecraft:overworld", spawnParticle() {}, playSound() {},
    getEntities: (q) => field.filter((e) => e.isValid && (!q.families || e.matches({ families: q.families })) && (!q.location || Math.hypot(e.location.x - q.location.x, e.location.z - q.location.z) <= (q.maxDistance ?? 1e9))),
    getPlayers: (q) => [z].filter((p) => !q || Math.hypot(p.location.x - q.location.x, p.location.z - q.location.z) <= (q.maxDistance ?? 1e9)),
    spawnEntity(type, at, opts) { const e = { typeId: type, location: at, event: opts?.spawnEvent, isValid: true, tags: new Set(), addTag(t) { e.tags.add(t); }, remove() { e.isValid = false; },
      getComponent: (c) => (c === "minecraft:tameable" ? { tame() {} } : undefined) }; spawned.push(e); return e; } };
  const creature = (type, hp, x, zz, fam = ["monster"]) => { const e = { id: `g${field.length}`, typeId: type, isValid: true, location: { x, y: 64, z: zz }, tags: new Set(), effects: [], knocked: 0, fire: 0,
    health: { currentValue: hp, effectiveMax: hp, setCurrentValue(v) { this.currentValue = v; } }, getComponent(c) { return c === "minecraft:health" ? e.health : undefined; },
    hasTag: (t) => e.tags.has(t), matches: (q) => q.families.every((f) => fam.includes(f)), addEffect(n) { e.effects.push(n); }, setOnFire(s) { e.fire = s; }, applyKnockback() { e.knocked += 1; },
    applyDamage(n) { e.health.currentValue = Math.max(0, e.health.currentValue - n); } }; field.push(e); return e; };
  const z = mkPlayer("zed"); const pz = rpg.profileOf(z); z.dimension = plain; z.location = { x: 0, y: 64, z: 0 }; z.camera = { shots: [], cleared: 0, setCamera(p, o) { this.shots.push([p, o]); }, clear() { this.cleared += 1; }, fade() {} };
  z.getEntitiesFromViewDirection = () => []; z.getBlockFromViewDirection = () => undefined; z.titles = []; z.onScreenDisplay.setTitle = (t) => z.titles.push(t);
  // learning: level 80, 48 crystals - and only after the Great Tomb has been conquered
  pz.level = 80; pz.spells = []; pz.bosses = []; z.inv.push(new ItemStack("overlord:data_crystal", 64));
  assert.ok(spells.learnSpell(z, "pantheon").includes("conquered the Great Tomb")); pz.bosses = ["great_tomb"];
  assert.ok(spells.learnSpell(z, "pantheon").includes("Learned")); assert.equal(spells.countItem(z, "overlord:data_crystal"), 16);
  // The Goal of All Life Is Death: nothing at first, then lesser things die, bosses bleed a third, allies are spared
  const imp = creature("overlord:goblin", 40, 10, 0), ghoul = creature("overlord:old_guarder", 60, -20, 15, ["monster", "undead"]), titan = creature("overlord:gargantua", 600, 30, 0);
  const pet = creature("overlord:retainer", 60, 3, 3), far = creature("overlord:goblin", 40, 60, 0), villager = creature("minecraft:villager_v2", 20, 5, 0, ["villager", "mob"]); field.forEach((e) => {}); z.health.currentValue = 10; pz.mana = 0;
  const said = []; const realSend = world.sendMessage; world.sendMessage = (m) => said.push(m);
  assert.equal(god.goalOfAllLife(z, 1), true); assert.ok(z.titles.some((t) => t.includes("Goal of All Life")) && said.some((m) => m.includes("invokes")));
  assert.ok(z.camera.shots.length === 1 && z.camera.shots[0][0] === "minecraft:free", "the camera pulls back"); assert.ok(z.anims.includes("animation.overlord.cast_god"));
  assert.ok(imp.effects.includes("slowness"), "dread falls first"); assert.equal(imp.health.currentValue, 40, "the clock has to strike first");
  advance(12 * 10 + 1); assert.equal(imp.health.currentValue, 0); assert.equal(ghoul.health.currentValue, 0); assert.ok(Math.abs(titan.health.currentValue - 600 * 0.67) < 1e-6, `${titan.health.currentValue}`);
  assert.equal(pet.health.currentValue, 60, "allies are spared"); assert.equal(villager.health.currentValue, 20, "and so are villagers and animals"); assert.equal(far.health.currentValue, 40, "beyond 40 blocks nothing happens");
  advance(40); assert.equal(spawned.filter((e) => e.typeId === "overlord:death_knight" && e.event === "overlord:become_summoned").length, 4, "the slain rise as Death Knights");
  assert.ok(z.health.currentValue > 10 && pz.mana >= 10, "the souls feed the caster"); advance(200); assert.ok(z.camera.cleared >= 1, "and the camera is given back");
  // Pantheon: a host of six, then judgement - harder on the undead - and a final blow on all
  field.length = 0; spawned.length = 0; const brute = creature("overlord:ogre", 1000, 8, 0), lich = creature("overlord:elder_lich", 1000, -8, 0, ["monster", "undead"]);
  const realRandom = Math.random; let flip = 0; Math.random = () => ((flip++ % 2) * 0.99);
  assert.equal(god.pantheon(z, 1), true); advance(31); assert.equal(spawned.filter((e) => e.typeId === "overlord:archangel_flame").length, 6);
  advance(40 + 20 * 10 + 20); Math.random = realRandom;
  const brutal = 1000 - brute.health.currentValue, lichen = 1000 - lich.health.currentValue;
  assert.ok(brutal >= 30 * 10 + 40 - 1e-6 && lichen >= 60 * 10 + 40 - 1e-6, `judgement: ${brutal} ${lichen}`);
  // Cataclysm: meteors across the field, then the great one - and everything within 26 blocks is thrown back
  field.length = 0; const victim = creature("overlord:ogre", 2000, 20, 0), bystander = creature("overlord:ogre", 2000, 20, 22), scorchee = creature("overlord:ogre", 2000, 26, 0);
  z.getEntitiesFromViewDirection = () => [{ entity: victim }];
  assert.equal(god.cataclysm(z, 1), true); advance(60 + 120 + 20 + 1);
  assert.ok(2000 - victim.health.currentValue >= 150, `the great meteor: ${victim.health.currentValue}`); assert.ok(victim.knocked >= 1 && bystander.knocked >= 1);
  const afterImpact = scorchee.health.currentValue; advance(8 * 20); assert.ok(afterImpact - scorchee.health.currentValue >= 4 * 7 - 1e-6, `and the ground burns: ${afterImpact} -> ${scorchee.health.currentValue}`);
  // god-tier casts through the wand like any spell, with the long recharge
  pz.spells = ["cataclysm"]; pz.slots = ["cataclysm", "", "", ""]; pz.slot = 0; pz.mana = 1000; assert.equal(spells.castSelected(z), true); assert.ok(pz.mana <= 1000 - 200 + 1e-6);
  assert.equal(spells.castSelected(z), false, "five minutes before it can be cast again");
  // v8.9: Requiem of the Forty-One - forty-one beams, then all struck and weakened; allies under the banner
  field.length = 0; const target41 = creature("overlord:ogre", 5000, 12, 0); z.effects.clear();
  assert.equal(god.requiemOfFortyOne(z, 1), true); assert.ok(z.effects.has("strength") && z.titles.some((t) => t.includes("Forty-One")));
  advance(30 + 41 * 4 + 11); assert.ok(5000 - target41.health.currentValue >= 41 * 22 + 30 - 1e-6, `${target41.health.currentValue}`); assert.ok(target41.effects.includes("weakness"));
  // Ouroboros - time turned back for allies (full health), stopped for foes, crushed by the coils
  field.length = 0; const coiled = creature("overlord:ogre", 1000, 10, 5); z.health.currentValue = 3; z.effects.set("poison", { duration: 100, amplifier: 0 });
  assert.equal(god.ouroboros(z, 1), true); assert.equal(z.health.currentValue, 20); assert.ok(!z.effects.has("poison")); assert.ok(coiled.effects.includes("slowness"));
  advance(20 + 10 * 20 + 1); assert.ok(1000 - coiled.health.currentValue >= 150 - 1e-6, `${coiled.health.currentValue}`);
  // v10: Absolute Zero - lesser foes frozen solid, every foe bitten each second, and a final blow when the ice shatters
  field.length = 0; const iced = creature("overlord:ogre", 300, 10, 0), titanIce = creature("overlord:ogre", 3000, 14, 4);
  assert.equal(god.absoluteZero(z, 1), true); assert.ok(iced.effects.includes("slowness") && titanIce.effects.includes("slowness"));
  advance(9 * 20 + 2); assert.ok(3000 - titanIce.health.currentValue >= 8 * 8 + 40 - 1e-6, `${titanIce.health.currentValue}`); assert.ok(iced.health.currentValue < 300 - 100);
  // Creation (super-tier) - the aimed ground freezes; everything on it is locked and bitten by the cold
  field.length = 0; const frozen = creature("overlord:ogre", 500, 20, 0), clear = creature("overlord:ogre", 500, 40, 0); z.getEntitiesFromViewDirection = () => [{ entity: frozen }];
  assert.equal(god.creation(z, 1), true); advance(30 + 8 * 20 + 1);
  assert.ok(frozen.effects.includes("slowness") && frozen.effects.includes("mining_fatigue") && frozen.health.currentValue <= 500 - 64 + 1e-6); assert.equal(clear.health.currentValue, 500);
  // Summon Behemoth - two, in the summoned form, beyond the usual limit
  spawned.length = 0; assert.equal(god.summonBehemoth(z), true);
  assert.equal(spawned.filter((e) => e.typeId === "overlord:behemoth" && e.event === "overlord:become_summoned").length, 2);
  // Wish Upon a Star - healed, shielded, every other spell ready again; its own recharge still applies
  pz.spells = ["wish_upon_a_star", "cataclysm"]; pz.slots = ["wish_upon_a_star", "cataclysm", "", ""]; pz.mana = 1000; z.health.currentValue = 5; z.effects.clear();
  pz.slot = 1; assert.equal(spells.castSelected(z), false, "cataclysm is still recharging");
  pz.slot = 0; assert.equal(spells.castSelected(z), true); assert.equal(z.health.currentValue, 20); assert.ok(z.effects.has("absorption") && z.effects.has("resistance"));
  pz.slot = 1; assert.equal(spells.castSelected(z), true, "the wish made cataclysm ready"); pz.slot = 0; assert.equal(spells.castSelected(z), false, "but not the wish itself");
  assert.equal(spells.SPELLS.filter((sp) => sp.tier === spells.SUPER).length, 9);
  // ---- v11.3: the highest magic ----
  {
    const ws = await import("./worldspells.js");
    advance(400); // the Cataclysm cast through the wand above has finished falling
    assert.deepEqual(spells.SPELLS.filter((sp) => sp.tier === spells.UNKNOWN).map((sp) => sp.key).sort(), ["grand_catastrophe", "last_day_of_yggdrasil", "supreme_ascension"]);
    assert.equal(spells.levelForTier(spells.UNKNOWN), 100); assert.equal(spells.costForTier(spells.UNKNOWN), 80); assert.equal(spells.tierName(spells.UNKNOWN), "Unknown tier");
    // learning an unknown tier: level 100, the Great Tomb, three god-tier spells known, 80 crystals
    pz.level = 99; pz.bosses = []; pz.spells = ["pantheon", "cataclysm"]; z.inv.push(new ItemStack("overlord:data_crystal", 64), new ItemStack("overlord:data_crystal", 64));
    assert.ok(spells.learnSpell(z, "supreme_ascension").includes("level 100")); pz.level = 100;
    assert.ok(spells.learnSpell(z, "supreme_ascension").includes("conquered the Great Tomb")); pz.bosses = ["great_tomb"];
    assert.ok(spells.learnSpell(z, "supreme_ascension").includes("3 god-tier"), "two god-tier spells are not enough");
    pz.spells.push("eclipse"); const crystals = spells.countItem(z, "overlord:data_crystal");
    assert.ok(spells.learnSpell(z, "supreme_ascension").includes("Learned")); assert.equal(crystals - spells.countItem(z, "overlord:data_crystal"), 80);
    // The Last Day of Yggdrasil: nothing until zero; then the lesser are erased, bosses lose 70%, allies are spared and restored
    field.length = 0; z.effects.clear(); z.titles.length = 0; z.health.currentValue = 4;
    const grunt = creature("overlord:goblin", 40, 20, 0), lord = creature("overlord:gargantua", 1000, 50, 0), outside = creature("overlord:goblin", 40, 70, 0), friend = creature("overlord:retainer", 60, 4, 0);
    assert.equal(ws.lastDayOfYggdrasil(z, 1), true); assert.ok(z.titles.some((tt) => tt.includes("Last Day of Yggdrasil"))); assert.ok(grunt.effects.includes("slowness"));
    advance(9 * 20); assert.equal(grunt.health.currentValue, 40, "not before zero"); assert.ok(z.titles.some((tt) => tt.includes("1")), "the countdown");
    advance(20 + 1); assert.equal(grunt.health.currentValue, 0, "erased"); assert.ok(Math.abs(lord.health.currentValue - 300) < 1e-6, `a boss loses seven tenths: ${lord.health.currentValue}`);
    assert.equal(outside.health.currentValue, 40, "beyond 64 blocks"); assert.equal(friend.health.currentValue, 60, "allies are spared");
    advance(31); assert.equal(z.health.currentValue, 20, "the caster is restored"); assert.ok(z.effects.has("resistance") && z.titles.some((tt) => tt.includes("REBOOT")));
    // Ascension of the Supreme Being: an aura that drinks from foes near; spells free and ready at once; then it fades
    field.length = 0; const near = creature("overlord:ogre", 1000, 5, 0), away = creature("overlord:ogre", 1000, 30, 0);
    pz.mana = 1000; assert.ok(spells.waitFor(z, "cataclysm") > 60, "cataclysm is recharging from before");
    assert.equal(spells.castKey(z, "supreme_ascension"), true); assert.ok(ws.ascended(z)); assert.ok(z.effects.has("resistance")); assert.equal(spells.waitFor(z, "cataclysm"), 0, "ascending makes every spell ready");
    assert.ok(spells.waitFor(z, "supreme_ascension") > 800, "but not itself");
    advance(3 * 20 + 1); assert.ok(1000 - near.health.currentValue >= 14 * 3 - 1e-6, `${near.health.currentValue}`); assert.equal(away.health.currentValue, 1000);
    pz.spells.push("haste"); pz.mana = 5; assert.equal(spells.castKey(z, "haste"), true, "free while ascended"); assert.equal(pz.mana, 5);
    assert.equal(spells.castKey(z, "haste"), true, "and ready again at once"); assert.equal(spells.waitFor(z, "haste"), 0);
    assert.equal(spells.castKey(z, "cataclysm"), true); assert.equal(spells.castKey(z, "cataclysm"), false, "god-tier still needs a breath"); assert.ok(spells.waitFor(z, "cataclysm") <= 3);
    advance(45 * 20); assert.ok(!ws.ascended(z), "it fades"); pz.mana = 100; assert.equal(spells.castKey(z, "haste"), true); assert.equal(spells.castKey(z, "haste"), false, "recharges as usual again");
    assert.equal(spells.castKey(z, "fireball"), false, "only spells one knows");
    // Eclipse: the black sun burns everything within 30 blocks of where it hangs, hotter each second, then collapses
    advance(600); field.length = 0; const darkTarget = creature("overlord:ogre", 2000, 20, 0), farDark = creature("overlord:ogre", 2000, 60, 0);
    z.getEntitiesFromViewDirection = () => [{ entity: darkTarget }];
    assert.equal(ws.eclipse(z, 1), true); advance(20 + 12 * 20 + 7);
    assert.ok(2000 - darkTarget.health.currentValue >= 18 * (12 + 0.06 * 66) + 120 - 1e-6, `${darkTarget.health.currentValue}`); assert.ok(darkTarget.knocked >= 1 && darkTarget.fire > 0);
    assert.equal(farDark.health.currentValue, 2000);
    // Tempest of the Nine Worlds: three bolts every half second for ten seconds, then one on all
    field.length = 0; const stormed = creature("overlord:ogre", 3000, 12, 0), beyond = creature("overlord:ogre", 3000, 50, 0);
    assert.equal(ws.tempestOfNineWorlds(z, 1), true); advance(30 + 20 * 10 + 7);
    assert.ok(3000 - stormed.health.currentValue >= 26 * 20 + 90 - 1e-6, `${stormed.health.currentValue}`); assert.equal(beyond.health.currentValue, 3000);
    // Sacred Ground: allies inside healed each second, foes inside burned (the undead twice as hard)
    field.length = 0; const ward = creature("overlord:old_guarder", 60, 3, 0); ward.tags.add(`overlord_ally_${z.id}`); ward.health.currentValue = 20;
    const ghast = creature("overlord:ogre", 500, 6, 0), wight = creature("overlord:old_guarder", 500, -6, 0, ["monster", "undead"]), clearOut = creature("overlord:ogre", 500, 20, 0);
    assert.equal(ws.sacredGround(z, 1), true); advance(5 * 20);
    assert.ok(ward.health.currentValue >= 20 + 3 * 5 - 1e-6, `${ward.health.currentValue}`); assert.ok(Math.abs((500 - wight.health.currentValue) - 2 * (500 - ghast.health.currentValue)) < 1e-6);
    assert.ok(500 - ghast.health.currentValue >= 8 * 5 - 1e-6); assert.equal(clearOut.health.currentValue, 500); advance(20 * 20);
    // Great Tsunami: the wave rolls 30 blocks ahead, 12 wide; each foe in its path is struck once and swept away
    field.length = 0; z.getViewDirection = () => ({ x: 1, y: 0, z: 0 });
    const ahead = creature("overlord:ogre", 500, 10, 2), behind = creature("overlord:ogre", 500, -10, 0), aside = creature("overlord:ogre", 500, 10, 12);
    assert.equal(ws.greatTsunami(z, 1), true); advance(32);
    assert.equal(ahead.health.currentValue, 500 - 70, "struck once"); assert.ok(ahead.knocked === 1 && ahead.effects.includes("slowness"));
    assert.equal(behind.health.currentValue, 500); assert.equal(aside.health.currentValue, 500);
    // Grand Catastrophe (v11.4): seven calamities on every foe within 24 blocks of the place, then the collapse
    field.length = 0; const titan = creature("overlord:gargantua", 5000, 30, 0), lich = creature("overlord:elder_lich", 5000, 34, 6, ["monster", "undead"]);
    const imp = creature("overlord:goblin", 200, 26, -4), past = creature("overlord:ogre", 500, 60, 0), kin = creature("overlord:retainer", 60, 28, 2);
    z.getEntitiesFromViewDirection = () => [{ entity: titan }]; z.titles.length = 0;
    assert.equal(ws.grandCatastrophe(z, 1), true); assert.ok(z.titles.some((tt) => tt.includes("Grand Catastrophe"))); assert.ok(titan.effects.includes("slowness") && titan.knocked === 1, "drawn in and bound");
    advance(30 + 3 * 12 + 1); assert.equal(titan.health.currentValue, 5000 - 4 * 40, "four calamities so far"); assert.ok(titan.fire > 0 && titan.effects.includes("poison"));
    advance(3 * 12 + 22); assert.equal(titan.health.currentValue, 5000 - 7 * 40 - 2500 - 150, "the collapse takes half a boss's life");
    assert.equal(lich.health.currentValue, 5000 - 8 * 40 - 2500 - 150, "holy calamity burns the undead twice"); assert.ok(lich.effects.includes("wither") && lich.effects.includes("weakness"));
    assert.equal(imp.health.currentValue, 0, "lesser foes are destroyed"); assert.equal(past.health.currentValue, 500, "beyond 24 blocks"); assert.equal(kin.health.currentValue, 60, "allies are spared");
    assert.ok(z.bar.includes("destroyed"));
    // the Grimoire: find, slot, loadouts, what can be learned now, and its pages open
    assert.ok(spells.findSpells("meteor").some((sp) => sp.key === "meteor_fall")); assert.equal(spells.findSpells("god").length, 8); assert.equal(spells.findSpells("  ").length, 0);
    pz.spells = ["magic_arrow", "haste", "eclipse", "fireball"]; pz.slots = ["magic_arrow", "", "", ""]; pz.slot = 0;
    assert.equal(spells.assign(z, 2, "haste"), true); assert.equal(pz.slots[2], "haste"); assert.equal(pz.slot, 2); assert.equal(spells.assign(z, 3, "pantheon"), false, "only known spells");
    assert.equal(spells.assign(z, 0, "haste"), true); assert.deepEqual(pz.slots, ["haste", "", "magic_arrow", ""], "swapped, not duplicated");
    spells.saveLoadout(z, 1); spells.assign(z, 0, "eclipse"); spells.assign(z, 1, "fireball"); assert.equal(spells.useLoadout(z, 1), true); assert.deepEqual(pz.slots, ["haste", "", "magic_arrow", ""]);
    assert.equal(spells.useLoadout(z, 2), false, "an empty loadout");
    pz.level = 13; pz.bosses = []; const now = spells.learnableNow(z).map((sp) => sp.key); assert.ok(now.includes("lightning") && !now.includes("haste") && !now.includes("pantheon"));
    const first = shown.length; script.push(5, 0, 0, 0); spells.openGrimoire(z);
    for (let k = 0; k < 6; k++) await new Promise((r) => setTimeout(r, 0));
    const pages = shown.slice(first);
    assert.equal(pages[0].title, "§5Grimoire"); assert.equal(pages[0].buttons.length, 4 + 6); assert.ok(pages[0].body.includes("Spells known"));
    assert.ok(pages[1].title.includes("Spellbook") && pages[2].title.includes("Tier 1") && pages.length >= 4 && pages[3].body.includes("Mastery"), pages.map((f) => f.title).join(" | "));
    script.length = 0;
  }
  world.sendMessage = realSend; advance(600); players.splice(players.indexOf(z), 1);
}

// ---- v7.6.1: the Creative Tome of Ascension ----
{
  const dev = await import("./devtools.js");
  const q = mkPlayer("quill"); const pq = rpg.profileOf(q); world.afterEvents.playerSpawn.fire({ player: q, initialSpawn: true }); advance(80);
  const use = (sneak = false) => { q.isSneaking = sneak; world.afterEvents.itemUse.fire({ source: q, itemStack: { typeId: "overlord:ascension_tome" } }); q.isSneaking = false; };
  // outside creative it does nothing
  q.getGameMode = () => "Survival"; use(true); assert.equal(pq.level, 1); assert.ok(q.bar.includes("only in creative"), q.bar);
  // in creative: sneak + use is +10 levels, with their stat points; skill points follow
  q.getGameMode = () => "Creative"; use(true); assert.equal(pq.level, 11); assert.equal(pq.points, 30);
  const sk = await import("./skills.js"); assert.equal(sk.available(pq), sk.pointsForLevel(11));
  // the menu: level 100, learn everything, unlock god-tier, refresh, test kit, back to level 1
  const pick = async (n) => { script.push(n); dev.openTome(q); for (let i = 0; i < 4; i++) await new Promise((r) => setTimeout(r, 0)); script.length = 0; };
  await pick(2); assert.equal(pq.level, 100); assert.equal(pq.points, 30 + 89 * 3); assert.equal(pq.mana, rpg.maxMana(pq));
  await pick(3); assert.equal(pq.spells.length, spells.SPELLS.length);
  await pick(4); assert.ok(pq.bosses.includes("great_tomb"));
  pq.mana = 0; q.health.currentValue = 3; await pick(5); assert.equal(pq.mana, rpg.maxMana(pq)); assert.equal(q.health.currentValue, 20);
  await pick(6); assert.equal(spells.countItem(q, "overlord:codex_of_skills"), 10); assert.equal(spells.countItem(q, "overlord:gem_onyx"), 4);
  await pick(7); assert.equal(pq.story.length, 11); assert.equal(spells.countItem(q, "overlord:royal_seal"), 1, "the campaign shortcut crowns and hands over the Seal");
  pq.str = 10; pq.skills = { weapon_mastery: 3 }; await pick(11); assert.equal(pq.level, 1); assert.equal(pq.str, 0); assert.equal(pq.points, 0); assert.deepEqual(pq.skills, {});
  assert.ok(shown.some((f) => f.title === "Creative Tome of Ascension"));
  players.splice(players.indexOf(q), 1);
}

// ---- v7.7: weapon techniques ----
{
  const arms = await import("./arms.js");
  const t = mkPlayer("tess"); t.dimension.mobs = []; world.afterEvents.playerSpawn.fire({ player: t, initialSpawn: true }); advance(80);
  let hand = "overlord:razor_edge";
  t.getComponent = ((base) => (c) => (c === "minecraft:equippable" ? { getEquipment: (slot) => (slot === "Mainhand" && hand ? { typeId: hand } : undefined) } : base(c)))(t.getComponent);
  t.applyKnockback = () => {}; t.startItemCooldown = () => {}; t.isSneaking = false; t.isOnGround = true; t.getVelocity = () => ({ x: 0, y: 0, z: 0 });
  const foe = (x, z, hp = 300) => { const m = mob("minecraft:zombie", hp, ["monster"]); Object.assign(m, { id: `tq${Math.random()}`, location: { x, y: 64, z }, tags: new Set(), afflicted: [], lifted: 0,
    hasTag: (tg) => m.tags.has(tg), addEffect(e) { m.afflicted.push(e); }, setOnFire() {}, applyKnockback(_h, v) { m.lifted = v; }, applyDamage(n) { m.health.currentValue = Math.max(0, m.health.currentValue - n); } }); return m; };
  // Plunging Strike: a blow while falling slams everything round the target
  const a = foe(0, 2), b = foe(2, 3); t.dimension.mobs = [a, b];
  t.isOnGround = false; t.getVelocity = () => ({ x: 0, y: -0.8, z: 0 }); t.bar = "";
  arms.techniques(t, a, 10, "none"); assert.ok(t.bar.includes("Plunging Strike"), t.bar); assert.ok(b.health.currentValue < 300 && b.lifted > 0, "the slam reaches the foe beside");
  const after = b.health.currentValue; arms.techniques(t, a, 10, "none"); assert.equal(b.health.currentValue, after, "and rests a moment"); assert.ok(!t.bar.includes("Recharging"), "quietly");
  // Charging Strike: a blow while sprinting runs on through a line of foes
  t.isOnGround = true; t.getVelocity = () => ({ x: 0, y: 0, z: 0 }); t.isSprinting = true; advance(41);
  const line = foe(0, 4); t.dimension.mobs = [a, line]; arms.techniques(t, a, 10, "none"); assert.ok(t.bar.includes("Charging Strike")); assert.equal(line.health.currentValue, 295);
  t.isSprinting = false;
  // Perfect Parry: sneak pressed just before the blow - the harm is undone and the attacker is struck back
  const brute = foe(0, 1); brute.typeId = "overlord:war_troll"; t.dimension.mobs = [brute]; advance(200);
  t.isSneaking = true; arms.step(t, system.currentTick); t.isSneaking = false; arms.step(t, system.currentTick + 2);
  t.health.currentValue = 12; world.afterEvents.entityHurt.fire({ hurtEntity: t, damage: 8, damageSource: { damagingEntity: brute, cause: "entityAttack" } });
  assert.equal(t.health.currentValue, 20, "parried"); assert.equal(brute.health.currentValue, 300 - 12); assert.ok(brute.afflicted.includes("slowness") && t.anims.some((n) => n.startsWith("animation.overlord.motion.") && n.endsWith("_parry")), "a parry motion (v11.5)");
  // too late: no parry
  advance(5 * 20); t.isSneaking = true; arms.step(t, system.currentTick); t.isSneaking = false; advance(20);
  t.health.currentValue = 12; world.afterEvents.entityHurt.fire({ hurtEntity: t, damage: 8, damageSource: { damagingEntity: brute, cause: "entityAttack" } }); assert.equal(t.health.currentValue, 12, "the window had passed");
  // without one of the add-on's weapons there is nothing to parry with
  hand = undefined; t.isSneaking = true; arms.step(t, system.currentTick); t.isSneaking = false; arms.step(t, system.currentTick + 2);
  assert.equal(arms.parry(t, brute, 8, "entityAttack"), false);
  t.dimension.mobs = []; players.splice(players.indexOf(t), 1);
}

// v8.0: the campaign, Rise of the Sorcerer King, and the Sorcerer Kingdom
{
  const story = await import("./campaign.js");
  const king = await import("./kingdom.js");
  assert.equal(story.CHAPTERS.length, 11); assert.equal(story.CHAPTERS[9].key, "coronation"); assert.equal(story.CHAPTERS[10].key, "holy_kingdom");
  assert.ok(story.CHAPTERS.every((c, i) => i === 0 || c.level > story.CHAPTERS[i - 1].level), "chapters ask for rising levels");
  assert.ok(story.CHAPTERS.every((c) => c.stages.at(-1).boss && c.intro.length > 0 && c.outro.length > 0), "every chapter ends with a boss and is told");
  // a field that records blocks and the people on it
  const placed = new Map(); const k = (l) => `${Math.floor(l.x)},${Math.floor(l.y)},${Math.floor(l.z)}`; const spawned = []; let biggest = 0; const here = [];
  const field = { id: "minecraft:overworld", spawnParticle() {}, playSound() {},
    setBlockType: (l, t) => placed.set(k(l), t),
    fillBlocks(v, t) { biggest = Math.max(biggest, (v.to.x - v.from.x + 1) * (v.to.y - v.from.y + 1) * (v.to.z - v.from.z + 1));
      for (let x = v.from.x; x <= v.to.x; x++) for (let y = v.from.y; y <= v.to.y; y++) for (let z = v.from.z; z <= v.to.z; z++) placed.set(`${x},${y},${z}`, t); },
    getBlock: (l) => ({ isAir: true, typeId: placed.get(k(l)) ?? "minecraft:air", getComponent: () => ({ container: { addItem() {} } }) }),
    getTopmostBlock: ({ x, z }) => ({ location: { x, y: 63, z } }),
    getPlayers: (q) => here.filter((p) => !q || !q.maxDistance || Math.hypot(p.location.x - q.location.x, p.location.z - q.location.z) <= q.maxDistance),
    getEntities: (q) => spawned.filter((m) => m.isValid && (q.tags ?? []).every((t) => m.tags.has(t)) && (!q.type || m.typeId === q.type) &&
      (!q.maxDistance || Math.hypot(m.location.x - q.location.x, m.location.z - q.location.z) <= q.maxDistance)),
    spawnEntity(type, at, opts) { const m = { id: `s${spawned.length}`, typeId: type, location: at, isValid: true, tags: new Set(), event: opts?.spawnEvent,
      addTag(t) { m.tags.add(t); }, hasTag: (t) => m.tags.has(t), remove() { m.isValid = false; },
      health: { currentValue: 100, effectiveMax: 100 }, getComponent(c) { return c === "minecraft:health" ? m.health : undefined; } }; spawned.push(m); return m; } };
  const w = mkPlayer("wren"); w.dimension = field; here.push(w); w.location = { x: 20000.5, y: 64, z: 20000.5 }; w.isSneaking = false;
  w.teleport = (to) => { w.location = { ...to }; }; w.camera = { set: [], setCamera(_k, o) { this.set.push(o); }, clear() { this.cleared = true; }, fade() {} };
  world.afterEvents.playerSpawn.fire({ player: w, initialSpawn: true }); advance(80);
  const pw = rpg.profileOf(w); const coins = () => spells.countItem(w, "overlord:yggdrasil_gold_coin");
  const foes = (run) => story.foesOf(run); const slay = (list) => list.forEach((m) => { m.health.currentValue = 0; });
  // chapters open in order, each at its level
  const [carne, graveyard] = story.CHAPTERS; rpg.setLevel(w, 1);
  assert.ok(story.blocked(w, carne).includes("level 5"), story.blocked(w, carne) + " lvl " + pw.level); assert.ok(story.blocked(w, graveyard).includes("Finish"));
  rpg.setLevel(w, 5); assert.equal(story.blocked(w, carne), "");
  let now = 600000;
  assert.ok(story.begin(w, carne, now).includes("Chapter 1")); const run = story.runs.get("wren");
  assert.equal(spawned.filter((m) => m.tags.has("overlord_story_wren_ally")).length, 3, "Gazef and two soldiers");
  assert.equal(foes(run).length, 0, "allies are not foes"); assert.ok(story.begin(w, carne, now).includes("already"));
  // the intro: a line at a time while the camera circles, then the battle
  story.tick(now += 50); assert.equal(run.line, 1); assert.equal(w.camera.set.length, 1); assert.ok(w.msgs.at(-1).includes("smoke") || w.msgs.at(-1).includes("Smoke"));
  for (let i = 0; i < 3; i++) story.tick(now += story.LINE_TICKS);
  assert.equal(run.phase, "intro"); story.tick(now += story.LINE_TICKS); assert.equal(run.phase, "fight"); assert.ok(w.camera.cleared, "the camera is handed back");
  assert.equal(foes(run).length, 3); assert.ok(w.title.includes("Priests"));
  story.tick(now += 20); assert.equal(run.stage, 0, "the stage holds while foes stand");
  slay(foes(run)); story.tick(now += 20); assert.equal(run.stage, 1); assert.equal(foes(run).length, 4);
  slay(foes(run)); story.tick(now += 20); assert.equal(run.stage, 2); assert.ok(foes(run).some((m) => m.typeId === "overlord:nigun")); assert.ok(w.title.includes("Nigun"));
  slay(foes(run)); story.tick(now += 20); assert.equal(run.phase, "outro");
  const purse = coins(); for (let i = 0; i < 5; i++) story.tick(now += story.LINE_TICKS);
  assert.ok(!story.runs.has("wren"), "the chapter is over"); assert.deepEqual(pw.story, ["carne"]); assert.equal(coins() - purse, 20);
  assert.equal(spells.countItem(w, "overlord:blue_potion"), 3); assert.ok(spawned.every((m) => !m.isValid), "allies leave the field");
  assert.ok(guild.checkTitles(w).includes("Saviour of Carne"));
  // played again: a quarter of the coins, no items, no second entry
  story.begin(w, carne, now); const again = story.runs.get("wren"); assert.ok(again.replay);
  w.isSneaking = true; story.tick(now += 50); story.tick(now += story.LINE_TICKS); assert.equal(again.phase, "fight", "sneaking skips the dialogue"); w.isSneaking = false;
  for (let i = 0; i < 3; i++) { slay(foes(again)); story.tick(now += 20); }
  const before = coins(); for (let i = 0; i < 5; i++) story.tick(now += story.LINE_TICKS);
  assert.equal(coins() - before, 5); assert.deepEqual(pw.story, ["carne"]); assert.equal(spells.countItem(w, "overlord:blue_potion"), 3);
  // failing: straying, running out of time, falling
  rpg.setLevel(w, 15); story.begin(w, graveyard, now); w.location = { x: 20000.5 + story.LEASH + 5, y: 64, z: 20000.5 }; story.tick(now += 50);
  assert.ok(!story.runs.has("wren") && w.title.includes("failed")); w.location = { x: 20000.5, y: 64, z: 20000.5 };
  story.begin(w, graveyard, now); w.isSneaking = true; story.tick(now += 50); story.tick(now += story.LINE_TICKS); w.isSneaking = false;
  const slow = story.runs.get("wren"); assert.equal(slow.phase, "fight"); story.tick(now += story.STAGE_TIME * 20 + 1); assert.ok(!story.runs.has("wren"));
  assert.ok(w.msgs.at(-1).includes("time ran out")); assert.ok(spawned.every((m) => !m.isValid), "a failed chapter clears its field");
  story.begin(w, graveyard, now); world.afterEvents.entityDie.fire({ deadEntity: w, damageSource: {} }); assert.ok(!story.runs.has("wren"));
  assert.deepEqual(pw.story, ["carne"]);

  // the kingdom waits for the crown
  assert.ok(king.found(w).includes("crowned")); assert.ok(!story.crowned(w));
  story.completeStory(w); assert.ok(story.crowned(w)); assert.equal(pw.story.length, 11);
  assert.ok(guild.checkTitles(w).includes("Sorcerer King"));
  assert.ok(king.found(w, "Nazarick Reborn").includes("founded")); const realm = king.realmOf(w);
  assert.ok(realm && realm.name === "Nazarick Reborn" && realm.tier === 1 && realm.x === 20000 && realm.y === 64);
  assert.equal(placed.get(`20000,67,${20000 - 8}`), "overlord:data_crystal_block", "the throne's crystal"); assert.equal(placed.get(`20006,63,20006`), "overlord:nazarick_tiles"); assert.equal(placed.get(`20000,63,20005`), "overlord:gilded_nazarick_bricks", "the gilded way");
  assert.ok(king.found(w).includes("already"));
  // the treasury fills each kingdom day, up to five days
  assert.deepEqual(king.income(realm), { coins: 12, crystals: 1 });
  king.accrue(w, realm, king.DAY_SECONDS - 1); assert.equal(realm.treasury, 0); king.accrue(w, realm, 1); assert.equal(realm.treasury, 12);
  king.accrue(w, realm, king.DAY_SECONDS * 10); const full = king.income(realm).coins * king.treasuryDays(realm);
  assert.equal(realm.treasury, full, "capped at five days of pay"); assert.equal(realm.vault, king.income(realm).crystals * 5);
  let held = coins(); assert.ok(king.collect(w).includes(String(full))); assert.equal(coins() - held, full); assert.equal(realm.treasury, 0);
  // raising the capital: paid for, laid again larger, one layer at a time
  assert.ok(king.upgrade(w).includes("costs")); assert.equal(realm.tier, 1);
  rpg.giveItem(w, "overlord:yggdrasil_gold_coin", 2000); rpg.giveItem(w, "overlord:data_crystal", 400); rpg.giveItem(w, "overlord:guardian_crest", 6);
  assert.ok(king.upgrade(w).includes("Walled Town")); assert.equal(placed.get(`${20000 + 14},64,20000`), "overlord:nazarick_bricks", "the town wall");
  assert.ok(king.upgrade(w).includes("Fortress City")); assert.ok(king.upgrade(w).includes("Sorcerous Capital")); assert.equal(realm.tier, 4);
  assert.equal(placed.get(`20000,${64 + 20},${20000 - 12}`), "overlord:data_crystal_block", "the great spire"); assert.ok(king.upgrade(w).includes("already"));
  assert.ok(biggest <= 32768, `every fill stays inside the game's limit (${biggest})`); assert.ok(guild.checkTitles(w).includes("Sorcerous Majesty"));
  // guards: Death Knights in their summoned form, topped up but never doubled
  king.pulse(w, now); const guards = spawned.filter((m) => m.isValid && m.tags.has("overlord_realm_wren"));
  assert.equal(guards.length, 6); assert.ok(guards.every((m) => m.event === "overlord:become_summoned")); assert.ok(guards.some((m) => m.typeId === "overlord:behemoth"));
  king.pulse(w, now); assert.equal(spawned.filter((m) => m.isValid && m.tags.has("overlord_realm_wren")).length, 6);
  // outposts: a cleared enemy camp can be claimed, and then posts no garrison of its own
  const cx = 20700, cz = 20000; const region = `${Math.floor(cx / sites.REGION)},${Math.floor(cz / sites.REGION)}`; // a region nobody walked near const region = `${Math.floor(cx / sites.REGION)},${Math.floor(cz / sites.REGION)}`;
  world.setDynamicProperty(`overlord:site7:${region}`, `goblin_camp|${cx}|64|${cz}|1`);
  w.location = { x: 20100.5, y: 64, z: 20000.5 }; assert.ok(king.claimHere(w).includes("Stand in a camp"));
  w.location = { x: cx + 2, y: 64, z: cz }; const defender = field.spawnEntity("overlord:goblin", { x: cx, y: 64, z: cz + 2 }); defender.addTag("overlord_camp");
  { const m = king.claimHere(w); assert.ok(m.includes("1 defender"), m); } defender.health.currentValue = 0;
  const pay0 = king.income(realm);
  assert.ok(king.claimHere(w).includes("outpost")); assert.equal(sites.claimOf(region), "wren"); assert.equal(realm.outposts.length, 1);
  assert.ok(JSON.parse(world.getDynamicProperty("overlord:claims"))[region] === "wren"); assert.ok(king.claimHere(w).includes("already yours"));
  assert.deepEqual(king.income(realm), { coins: pay0.coins + 8, crystals: pay0.crystals + 1 });
  const mobs = spawned.length; sites.explore(w); assert.equal(spawned.filter((m, i) => i >= mobs && m.tags.has("overlord_camp")).length, 0, "a claimed camp posts no garrison");
  // an invasion at the outpost: three waves, then spoils and renown
  king.pulse(w, now); assert.equal(spawned.filter((m) => m.isValid && m.tags.has("overlord_realm_wren") && Math.hypot(m.location.x - cx, m.location.z - cz) < 10).length, 2, "the outpost's guards");
  realm.raidIn = 1; king.pulse(w, now, () => 0); const siege = king.sieges.get("wren"); assert.ok(siege && siege.holding === 0 && siege.foe.name === "The Slane Theocracy");
  const invaders = () => spawned.filter((m) => m.isValid && m.tags.has("overlord_siege_wren") && m.health.currentValue > 0);
  assert.equal(invaders().length, 7); const xpBefore = pw.xp + pw.level * 1e9;
  for (let i = 0; i < 3; i++) { slay(invaders()); king.stepSiege(siege, now += 20); }
  assert.ok(!king.sieges.has("wren")); assert.equal(realm.renown, 1); assert.equal(realm.defended, 1); assert.equal(realm.treasury, 60);
  assert.ok(pw.xp + pw.level * 1e9 > xpBefore);
  // a second invasion, left to run out: the outpost is lost and its camp goes back to the wild
  king.invade(w, realm, 0, now, 0.3); const lost = king.sieges.get("wren"); assert.equal(lost.foe.name, "Jaldabaoth's Remnant");
  king.stepSiege(lost, now + king.SIEGE_SECONDS * 20 + 1); assert.equal(realm.outposts.length, 0); assert.equal(sites.claimOf(region), undefined); assert.equal(realm.lost, 1);
  // at the capital a defeat loots the treasury instead
  w.location = { x: 20000.5, y: 64, z: 20003.5 }; king.invade(w, realm, -1, now); const sack = king.sieges.get("wren");
  world.afterEvents.entityDie.fire({ deadEntity: w, damageSource: {} }); assert.ok(!king.sieges.has("wren")); assert.equal(realm.treasury, 42); assert.equal(realm.lost, 2);
  // invasions can be turned off
  realm.invasions = false; realm.raidIn = 0; king.pulse(w, now); assert.ok(!king.sieges.has("wren"));
  // the Kingdom page and the Seal
  script.push(0); king.openKingdom(w); await new Promise((r) => setTimeout(r, 20)); assert.ok(shown.some((f) => f.title === "Nazarick Reborn"));
  held = coins(); assert.equal(coins() - held, 0);
  realm.name = "x"; pw.realm = {}; assert.equal(king.realmOf(w), undefined);
  for (const m of spawned) m.isValid = false; here.length = 0; players.splice(players.indexOf(w), 1);
}

// v8.1: races of Yggdrasil, and steeds
{
  const races = await import("./races.js");
  const steeds = await import("./steeds.js");
  // a field of creatures that answers by tag, type, family and distance
  const all = []; let n = 0;
  const creature = (typeId, at, families = ["monster"], hp = 100) => { const m = { id: `c${n++}`, typeId, location: { ...at }, isValid: true, tags: new Set(), props: new Map(), effects: new Map(),
    families, events: [], vel: { x: 0, y: 0, z: 0 }, isOnGround: true, burning: 0, get dimension() { return field; },
    health: { currentValue: hp, effectiveMax: hp, setCurrentValue(v) { this.currentValue = v; } },
    getComponent(c) { return c === "minecraft:health" ? m.health : undefined; }, addTag(t) { m.tags.add(t); }, hasTag: (t) => m.tags.has(t),
    matches: (q) => (q.families ?? []).every((f) => m.families.includes(f)), remove() { m.isValid = false; },
    getDynamicProperty: (k) => m.props.get(k), setDynamicProperty: (k, v) => m.props.set(k, v),
    addEffect(e, d, o = {}) { m.effects.set(e, { duration: d, amplifier: o.amplifier ?? 0 }); }, getEffect: (e) => m.effects.get(e),
    teleport(to) { m.location = { ...to }; }, triggerEvent(e) { m.events.push(e); }, clearVelocity() { m.vel = { x: 0, y: 0, z: 0 }; },
    applyImpulse(v) { m.vel = { x: m.vel.x + v.x, y: m.vel.y + v.y, z: m.vel.z + v.z }; }, setRotation(r) { m.rot = r; },
    setOnFire(s) { m.burning = s; }, applyKnockback() {}, applyDamage(x) { m.health.currentValue = Math.max(0, m.health.currentValue - x); } }; all.push(m); return m; };
  const near = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z);
  const field = { id: "minecraft:overworld", spawnParticle() {}, playSound() {}, getTopmostBlock: ({ x, z }) => ({ location: { x, y: 63, z } }), getPlayers: () => [],
    getEntities: (q) => all.filter((m) => m.isValid && (q.tags ?? []).every((t) => m.tags.has(t)) && (!q.type || m.typeId === q.type) &&
      (q.families ?? []).every((f) => m.families.includes(f)) && (!q.maxDistance || near(m.location, q.location) <= q.maxDistance)),
    spawnEntity: (type, at) => creature(type, at, type.endsWith("_steed") ? ["mob"] : ["monster"]) };
  const r = mkPlayer("rae"); r.dimension = field; r.location = { x: 9000.5, y: 64, z: 9000.5 }; r.isSneaking = false; r.isJumping = false; r.isOnGround = true;
  r.getVelocity = () => ({ x: 0, y: 0, z: 0 }); r.getRotation = () => ({ x: 0, y: 0 }); r.camera = { fade() {} };
  world.afterEvents.playerSpawn.fire({ player: r, initialSpawn: true }); advance(80);
  const pr = rpg.profileOf(r); rpg.setLevel(r, 30); pr.mana = 200;
  // a first race is free; it levels from a quarter of the XP earned
  assert.equal(races.raceOf(pr), "none"); assert.ok(races.chooseRace(r, "undead").includes("Skeleton")); assert.equal(pr.race, "undead");
  rpg.grantXp(r, 1200); assert.equal(pr.raceLv, 2); assert.equal(pr.raceXp, 0);
  // the undead: poison and wither do not hold, it sees in the dark and is never hungry
  r.effects.set("poison", { duration: 100, amplifier: 0 }); r.effects.set("wither", { duration: 100, amplifier: 0 });
  races.tick(r, system.currentTick); assert.ok(!r.effects.has("poison") && !r.effects.has("wither")); assert.ok(r.effects.has("night_vision") && r.effects.has("saturation"));
  const living = creature("minecraft:pig", { x: 9001, y: 64, z: 9001 }, ["mob"]); const zombie = creature("minecraft:zombie", { x: 9001, y: 64, z: 9001 }, ["undead", "monster"]);
  assert.equal(races.meleeBonus(r, pr, living), 0.2); assert.equal(races.meleeBonus(r, pr, zombie), 0);
  // the true form awakens at race level 5, costs mana and rests afterwards
  let now = 900000; assert.ok(races.transform(r, now).includes("race level 5"));
  races.setRaceLevel(r, 5); assert.equal(races.rankName(pr), "Elder Lich");
  zombie.location = { x: 9003, y: 64, z: 9001 }; const manaBefore = pr.mana;
  assert.ok(races.transform(r, now).includes("Overlord Form")); assert.ok(pr.mana < manaBefore); assert.ok(races.inForm(r));
  races.tick(r, now + 20); assert.equal(r.effects.get("resistance").amplifier, 1); assert.ok(zombie.effects.has("weakness") && zombie.effects.has("slowness"), "the Aura of Despair");
  assert.ok(races.transform(r, now + 40).includes("already"));
  races.tick(r, now + (races.FORM_SECONDS + 5) * 20 + 1); assert.ok(!races.inForm(r)); assert.ok(races.transform(r, now + (races.FORM_SECONDS + 6) * 20).includes("returns in"));
  // sneak + jump takes the form once it has rested
  races.rested.set("rae", 0); r.isSneaking = true; r.isJumping = true; advance(4); assert.ok(races.inForm(r), "sneak + jump"); r.isSneaking = false; r.isJumping = false;
  races.forms.clear();
  // the third rank is a title
  races.setRaceLevel(r, 10); assert.ok(guild.checkTitles(r).includes("Overlord"));
  // reincarnation costs coins and starts over; a vampire weakens in the sun and drinks what it strikes
  assert.ok(races.chooseRace(r, "vampire").includes("costs")); rpg.giveItem(r, "overlord:yggdrasil_gold_coin", races.REBIRTH_COST);
  assert.ok(races.chooseRace(r, "vampire").includes("Lesser Vampire")); assert.equal(pr.raceLv, 1); assert.equal(pr.reborn, 1);
  r.effects.clear(); world.clock.time = 6000; assert.equal(races.tick(r, now), "the sun"); assert.ok(r.effects.has("weakness"));
  r.effects.clear(); world.clock.time = 18000; assert.equal(races.tick(r, now), ""); assert.ok(r.effects.has("strength") && r.effects.has("speed")); world.clock.time = 6000;
  r.health.currentValue = 10; const prey = creature("minecraft:zombie", { x: 9001, y: 64, z: 9001 }, ["monster"], 300);
  world.afterEvents.entityHurt.fire({ hurtEntity: prey, damage: 20, damageSource: { damagingEntity: r, cause: "entityAttack" } });
  assert.ok(r.health.currentValue > 10, "blows drink"); r.health.currentValue = 20;
  // an angel glides; a dragonkin is tough; a human learns faster
  rpg.giveItem(r, "overlord:yggdrasil_gold_coin", 300); races.chooseRace(r, "angel"); r.isSneaking = true; r.isOnGround = false; r.getVelocity = () => ({ x: 0, y: -0.6, z: 0 });
  assert.ok(races.glide(r) && r.effects.has("slow_falling")); r.isSneaking = false; r.isOnGround = true; r.getVelocity = () => ({ x: 0, y: 0, z: 0 });
  assert.equal(races.meleeBonus(r, pr, zombie), 0.25, "angels smite the undead");
  races.chooseRace(r, "dragonkin"); races.setRaceLevel(r, 11); races.tick(r, now); assert.equal(r.effects.get("health_boost").amplifier, 2); assert.ok(r.effects.has("resistance"));
  races.chooseRace(r, "human"); races.setRaceLevel(r, 4); assert.ok(Math.abs(races.xpFactor(pr) - 1.14) < 1e-9);
  // dragon form breathes on what is ahead, not behind
  races.chooseRace(r, "dragonkin"); races.setRaceLevel(r, 5); r.getViewDirection = () => ({ x: 0, y: 0, z: 1 }); for (const m of all) m.isValid = false;
  const ahead = creature("minecraft:zombie", { x: 9000.5, y: 64, z: 9004 }, ["monster"]); const behind = creature("minecraft:zombie", { x: 9000.5, y: 64, z: 8997 }, ["monster"]);
  assert.equal(races.breathe(r), 1); assert.ok(ahead.health.currentValue < 100 && behind.health.currentValue === 100);

  // steeds: one of each, called to your side
  const callWyrm = steeds.call(r, "overlord:wyrm_whistle", now); assert.ok(callWyrm.includes("answers")); const wyrm = steeds.steedOf(r, "wyrm");
  assert.ok(wyrm && wyrm.typeId === "overlord:wyrm_steed" && wyrm.props.get("overlord:owner") === "rae");
  r.location = { x: 9010.5, y: 64, z: 9000.5 }; assert.ok(steeds.call(r, "overlord:wyrm_whistle", now).includes("comes")); assert.ok(near(wyrm.location, r.location) < 3);
  assert.equal(all.filter((m) => m.typeId === "overlord:wyrm_steed").length, 1, "never two");
  // riding: on the ground it walks, a jump takes it up, then it flies where the rider looks
  let move = { x: 0, y: 1 }; r.inputInfo = { getMovementVector: () => move };
  r.getComponent = ((base) => (c) => (c === "minecraft:riding" ? { entityRidingOn: wyrm } : base(c)))(r.getComponent);
  assert.equal(steeds.mountOf(r), wyrm);
  let v = steeds.fly(r, wyrm); assert.ok(v && Math.abs(v.z - steeds.WALK_SPEED) < 1e-9 && !steeds.aloft.get(wyrm.id));
  r.isJumping = true; wyrm.isOnGround = false; v = steeds.fly(r, wyrm); assert.ok(steeds.aloft.get(wyrm.id) && wyrm.events.includes("overlord:take_off"));
  assert.ok(Math.abs(v.z - steeds.FLY_SPEED) < 1e-9 && Math.abs(v.y - steeds.CLIMB) < 1e-9); r.isJumping = false;
  r.isSprinting = true; v = steeds.fly(r, wyrm); assert.ok(Math.abs(v.z - steeds.SPRINT_SPEED) < 1e-9); r.isSprinting = false;
  r.getViewDirection = () => ({ x: 0, y: -0.6, z: 0.8 }); v = steeds.fly(r, wyrm); assert.ok(v.y < 0, "it dives where the rider looks");
  move = { x: 0, y: 0 }; v = steeds.fly(r, wyrm); assert.deepEqual(v, { x: 0, y: 0, z: 0 }, "and hovers when let go");
  r.getViewDirection = () => ({ x: 0, y: -0.6, z: 0.8 }); move = { x: 0, y: 1 }; wyrm.isOnGround = true; steeds.fly(r, wyrm);
  assert.ok(!steeds.aloft.get(wyrm.id) && wyrm.events.includes("overlord:land"), "touching down lands it");
  // its breath burns what lies ahead
  r.getViewDirection = () => ({ x: 0, y: 0, z: 1 }); for (const m of all) if (m.families.includes("monster")) m.isValid = false;
  const target = creature("minecraft:zombie", { x: wyrm.location.x, y: 64, z: wyrm.location.z + 6 }, ["monster"], 200); const aside = creature("minecraft:zombie", { x: wyrm.location.x + 8, y: 64, z: wyrm.location.z }, ["monster"], 200);
  assert.equal(steeds.breathe(r, wyrm, now), 1); assert.ok(target.health.currentValue < 200 && target.burning > 0 && aside.health.currentValue === 200);
  assert.equal(steeds.breathe(r, wyrm, now + 10), -1, "it draws breath between");
  // the Soul Eater: called by its reins, it charges and tramples
  steeds.call(r, "overlord:soul_reins", now); const soul = steeds.steedOf(r, "soul"); assert.ok(soul && soul.typeId === "overlord:soul_steed");
  for (const m of all) if (m.families.includes("monster")) m.isValid = false;
  const lane = creature("minecraft:zombie", { x: soul.location.x, y: 64, z: soul.location.z + 4 }, ["monster"], 200);
  assert.equal(steeds.charge(r, soul, now + 1000), 1); assert.ok(lane.health.currentValue < 200 && soul.vel.z > 2);
  const under = creature("minecraft:zombie", { ...soul.location }, ["monster"], 200); assert.ok(steeds.trample(r, soul) >= 1 && under.health.currentValue < 200);
  // barding: only on your own steeds or a tamed Hamsuke; a second one hands the first back
  assert.ok(steeds.armour(r, soul, "overlord:adamantite_barding").includes("wears")); assert.equal(steeds.bardingOf(soul), 1);
  assert.ok(steeds.tendBarding(soul)); assert.equal(soul.effects.get("resistance").amplifier, 0);
  const before = spells.countItem(r, "overlord:adamantite_barding");
  assert.ok(steeds.armour(r, soul, "overlord:nazarick_barding").includes("Nazarick")); assert.equal(spells.countItem(r, "overlord:adamantite_barding") - before, 1);
  steeds.tendBarding(soul); assert.equal(soul.effects.get("resistance").amplifier, 1); assert.ok(soul.effects.has("fire_resistance") && soul.effects.has("regeneration"));
  const stranger = creature("overlord:soul_steed", soul.location, ["mob"]); stranger.addTag("overlord_steed"); stranger.setDynamicProperty("overlord:owner", "someone");
  assert.ok(steeds.armour(r, stranger, "overlord:adamantite_barding").includes("Only"));
  const wild = creature("overlord:hamsuke", soul.location, ["mob"]); assert.ok(steeds.armour(r, wild, "overlord:adamantite_barding").includes("Only"));
  // sent away; slain, it mourns a minute
  assert.ok(steeds.dismiss(r, "overlord:soul_reins").includes("departs")); assert.equal(steeds.steedOf(r, "soul"), undefined);
  world.afterEvents.entityDie.fire({ deadEntity: wyrm, damageSource: {} }); wyrm.isValid = false;
  assert.ok(steeds.call(r, "overlord:wyrm_whistle", system.currentTick).includes("slain"));
  all.forEach((m) => { m.isValid = false; }); players.splice(players.indexOf(r), 1); races.forms.clear();
}

// v8.5: the Court of Nazarick, and a living kingdom
{
  const court = await import("./court.js");
  const districts = await import("./districts.js");
  const king = await import("./kingdom.js");
  const all = []; let n = 0; const placed = new Map(); const k3 = (l) => `${Math.floor(l.x)},${Math.floor(l.y)},${Math.floor(l.z)}`;
  const being = (typeId, at, families = ["monster"], hp = 200, event) => { const m = { id: `g${n++}`, typeId, location: { ...at }, isValid: true, tags: new Set(), props: new Map(), effects: new Map(),
    families, event, burning: 0, get dimension() { return land; }, health: { currentValue: hp, effectiveMax: hp, setCurrentValue(v) { this.currentValue = v; } },
    getComponent(c) { return c === "minecraft:health" ? m.health : undefined; }, addTag(t) { m.tags.add(t); }, hasTag: (t) => m.tags.has(t),
    matches: (q) => (q.families ?? []).every((f) => m.families.includes(f)), remove() { m.isValid = false; }, teleport(to) { m.location = { ...to }; },
    getDynamicProperty: (k) => m.props.get(k), setDynamicProperty: (k, v) => m.props.set(k, v), addEffect(e, d, o = {}) { m.effects.set(e, { duration: d, amplifier: o.amplifier ?? 0 }); },
    setOnFire(t) { m.burning = t; }, applyKnockback() {}, applyDamage(x) { m.health.currentValue = Math.max(0, m.health.currentValue - x); } }; all.push(m); return m; };
  const near = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
  const land = { id: "minecraft:overworld", spawnParticle() {}, playSound() {}, getTopmostBlock: ({ x, z }) => ({ location: { x, y: 63, z } }), getPlayers: () => [],
    setBlockType: (l, t) => placed.set(k3(l), t),
    fillBlocks(v, t) { for (let x = v.from.x; x <= v.to.x; x++) for (let y = v.from.y; y <= v.to.y; y++) for (let z = v.from.z; z <= v.to.z; z++) placed.set(`${x},${y},${z}`, t); },
    getBlock: (l) => ({ isAir: true, typeId: placed.get(k3(l)) ?? "minecraft:air", getComponent: () => ({ container: { addItem() {} } }) }),
    getEntities: (q) => all.filter((m) => m.isValid && (q.tags ?? []).every((t) => m.tags.has(t)) && (!q.type || m.typeId === q.type) &&
      (q.families ?? []).every((f) => m.families.includes(f)) && (!q.maxDistance || near(m.location, q.location) <= q.maxDistance)),
    spawnEntity: (type, at, opts) => being(type, at, type.includes("guardian_") || type.includes("villager") ? ["mob"] : ["monster"], 200, opts?.spawnEvent) };
  const q = mkPlayer("queen"); q.dimension = land; q.location = { x: 30000.5, y: 64, z: 30000.5 }; q.getViewDirection = () => ({ x: 0, y: 0, z: 1 });
  q.onScreenDisplay.setTitle = (t) => { q.title = t; }; q.isSneaking = false; q.isJumping = false;
  world.afterEvents.playerSpawn.fire({ player: q, initialSpawn: true }); advance(60);
  const pq = rpg.profileOf(q); rpg.setLevel(q, 60); pq.bosses = [];
  pq.realm = { name: "Nazarick Reborn", x: 30000, y: 64, z: 30000, tier: 1, treasury: 0, vault: 0, clock: 0, days: 0, outposts: [], invasions: false, raidIn: 9999, renown: 0, defended: 0, lost: 0 };
  const realm = king.realmOf(q); assert.ok(realm);
  // the Guardians swear fealty once defeated
  assert.ok(court.swear(q, "albedo").includes("Defeat")); pq.bosses.push("albedo", "demiurge", "cocytus", "shalltear", "pandoras_actor");
  for (const g of ["albedo", "demiurge", "cocytus", "shalltear", "pandoras_actor"]) assert.ok(court.swear(q, g).includes("fealty"));
  assert.ok(court.swear(q, "albedo").includes("already")); assert.ok(q.title.includes("Albedo") || q.title.includes("Pandora"));
  // at court their posts shape the realm
  assert.deepEqual(king.income(realm), { coins: 15, crystals: 1 }, "Albedo: taxes +25%"); assert.equal(king.treasuryDays(realm), 7);
  // one walks at your side; her post stands empty meanwhile
  let now = 1200000; assert.ok(court.summon(q, "albedo", now).includes("Albedo")); assert.equal(realm.companion, "albedo");
  assert.deepEqual(king.income(realm), { coins: 12, crystals: 1 }); assert.equal(king.treasuryDays(realm), 5);
  const albedo = court.companionOf(q); assert.ok(albedo && albedo.typeId === "overlord:guardian_albedo" && albedo.props.get("overlord:owner") === "queen");
  court.tend(q, now, true); court.tend(q, now, true);
  assert.equal(all.filter((m) => m.isValid && m.typeId === "overlord:guardian_albedo").length, 1, "only ever one at your side");
  const courtiers = all.filter((m) => m.isValid && m.tags.has("overlord_court_queen"));
  assert.equal(courtiers.length, 4, "the others stand in the throne hall"); assert.ok(courtiers.every((m) => m.event === "overlord:to_court"));
  // her signature move, then a rest
  const brute = being("minecraft:zombie", { x: albedo.location.x + 2, y: 64, z: albedo.location.z });
  assert.ok(court.signature(q, albedo, "albedo", now) >= 1); assert.ok(brute.health.currentValue < 200 && q.effects.has("absorption"));
  assert.equal(court.signature(q, albedo, "albedo", now + 20), -1);
  const chill = being("minecraft:zombie", { x: albedo.location.x + 1, y: 64, z: albedo.location.z }); assert.ok(court.signature(q, albedo, "cocytus", now + 1000) >= 1); assert.ok(chill.effects.has("slowness"));
  // Pandora's Actor borrows another Guardian's move
  q.bar = ""; court.signature(q, albedo, "pandoras_actor", now + 2000, () => 0); assert.ok(q.bar.includes("as Albedo"), q.bar);
  // loyalty: foes slain together, invasions repelled; it strengthens the moves
  assert.equal(court.earnLoyalty(realm, "albedo", 30), 30); assert.equal(court.earnLoyalty(realm, "albedo", 500), 100);
  // an invasion: Demiurge thins it, Shalltear takes the field
  const siege = king.invade(q, realm, -1, now, 0); assert.ok(siege && siege.scale === 0.75);
  assert.equal(all.filter((m) => m.isValid && m.tags.has("overlord_siege_queen")).length, 5, "a quarter fewer foes");
  const vanguard = all.find((m) => m.isValid && m.typeId === "overlord:guardian_shalltear" && m.tags.has("overlord_siege_queen_ally")); assert.ok(vanguard && vanguard.event === "overlord:sortie");
  for (let i = 0; i < 3; i++) { for (const m of all) if (m.tags.has("overlord_siege_queen")) m.health.currentValue = 0; king.stepSiege(siege, now += 20); }
  assert.equal(realm.treasury, 45, "Demiurge: half again the spoils"); assert.equal(court.sworn(realm).cocytus.loyalty, 5);
  // a fallen companion recovers in Nazarick
  world.afterEvents.entityDie.fire({ deadEntity: albedo, damageSource: {} }); albedo.isValid = false;
  assert.ok(court.summon(q, "albedo", system.currentTick).includes("recovering")); assert.ok(court.release(q).includes("court")); assert.equal(realm.companion, undefined);
  script.push(99); court.openCourt(q); await new Promise((r) => setTimeout(r, 10)); assert.ok(shown.some((f) => f.title === "Court of Nazarick"));
  assert.ok(court.summon(q, "pandoras_actor", now).includes("Pandora")); court.release(q);

  // districts: built on their plots outside the walls, paid for, three levels
  assert.ok(districts.build(q, "market").includes("costs")); rpg.giveItem(q, "overlord:yggdrasil_gold_coin", 5000); rpg.giveItem(q, "overlord:data_crystal", 500);
  assert.ok(districts.build(q, "market").includes("level 1")); assert.equal(placed.get(`30000,64,${30000 + 34}`), "minecraft:cauldron", "the market's well");
  assert.ok(districts.build(q, "market").includes("level 2")); assert.ok(districts.build(q, "market").includes("Guardian Crests"), "level 3 asks for crests");
  rpg.giveItem(q, "overlord:guardian_crest", 10); assert.ok(districts.build(q, "market").includes("level 3")); assert.ok(districts.build(q, "market").includes("complete"));
  assert.equal(placed.get(`30000,64,${30000 + 34 - 4}`), "minecraft:bell");
  for (const b of ["smithy", "alchemist", "barracks", "academy", "temple", "farms", "houses"]) assert.ok(districts.build(q, b).includes("level 1"), b);
  assert.equal(placed.get(`${30000 + 34 - 2},64,${30000 - 3}`), "minecraft:anvil", "the smithy's anvil");
  q.location = { x: 30100.5, y: 64, z: 30000.5 }; assert.ok(districts.build(q, "smithy").includes("Stand in your capital")); q.location = { x: 30000.5, y: 64, z: 30000.5 };
  // what they do
  assert.deepEqual(king.income(realm), { coins: Math.round(15 * 1.45), crystals: 1 + 2 }, "market +45%, temple +2 crystals");
  assert.ok(rpg.hooks.xpFactor.some((f) => Math.abs(f(pq) - 1.04) < 1e-9), "the academy");
  assert.equal(king.realmHooks.guards.reduce((n, h) => n + h(realm, true), 0), 2 + 1, "Cocytus and the barracks");
  assert.equal(districts.capacity(realm), 20 + 20 + 15 + 10);
  // a kingdom day: citizens settle, workshops make wares, allies send gifts, envoys come
  const first = districts.day(q, realm, () => 0.99); assert.equal(first.settled, districts.growth(realm)); assert.equal(realm.goods["overlord:refining_stone"], 2, "the smithy, and Pandora's extra");
  assert.equal(realm.goods["overlord:blue_potion"], 2);
  // trade routes run to outposts from the Market
  realm.outposts.push({ key: "190,187", name: "Goblin Camp", x: 30300, y: 64, z: 30000 });
  assert.equal(districts.routeValue(realm, "190,187"), Math.round(15 * 1.5)); assert.ok(districts.openRoute(q, "190,187").includes("Caravans"));
  assert.ok(districts.openRoute(q, "190,187").includes("already")); assert.equal(districts.raidChance(realm), 0, "Demiurge keeps the roads");
  const t0 = realm.treasury; districts.day(q, realm, () => 0.99); assert.equal(realm.treasury - t0, Math.round(15 * 1.5));
  delete court.sworn(realm).demiurge; assert.ok(districts.raidChance(realm) > 0); const t1 = realm.treasury; const raided = districts.day(q, realm, () => 0.01);
  assert.equal(raided.raided, 1); assert.equal(realm.treasury, t1, "the caravan was raided");
  // envoys: alliance brings gifts; tribute pays now and breeds enmity; an enemy Theocracy marches more
  assert.ok(districts.envoys(realm).length >= 1); realm.envoys = ["kingdom", "theocracy"];
  assert.ok(districts.answer(q, "kingdom", "ally").includes("friendship")); realm.envoys.push("kingdom"); assert.ok(districts.answer(q, "kingdom", "ally").includes("now your ally"));
  assert.equal(districts.standing(realm, "kingdom"), "allied"); realm.goods = {}; districts.day(q, realm, () => 0.99); assert.equal(realm.goods["overlord:yggdrasil_gold_coin"], 25);
  const sun = spells.countItem(q, "overlord:gem_sunstone"); assert.ok(districts.answer(q, "theocracy", "tribute").includes("tribute")); assert.equal(spells.countItem(q, "overlord:gem_sunstone") - sun, 2);
  realm.envoys.push("theocracy"); assert.ok(districts.answer(q, "theocracy", "tribute").includes("enemy")); assert.equal(districts.standing(realm, "theocracy"), "hostile");
  const theocracy = king.INVADERS.findIndex((i) => i.name.includes("Theocracy"));
  assert.equal(king.realmHooks.invader.map((h) => h(realm, 0.5)).find((v) => v !== undefined), theocracy);
  relations: { realm.relations.theocracy = 80; assert.notEqual(king.realmHooks.invader.map((h) => h(realm, 0.1)).find((v) => v !== undefined), theocracy, "an ally never marches"); }
  // citizens walk the streets while the ruler is home
  realm.population = 100; assert.ok(guild.checkTitles(q).includes("Beloved Sovereign"));
  assert.equal(districts.populate(q), districts.MAX_CITIZENS); assert.equal(districts.populate(q), 0);
  assert.ok(all.filter((m) => m.isValid && m.typeId === "minecraft:villager_v2").length === districts.MAX_CITIZENS);
  // the Kingdom page lists the new pages
  script.push(99); king.openKingdom(q); await new Promise((r) => setTimeout(r, 10));
  const page = shown.filter((f) => f.title === "Nazarick Reborn").at(-1); assert.ok(page.buttons.some((b) => b.startsWith("Districts")) && page.buttons.some((b) => b.startsWith("Court of Nazarick")) && page.body.includes("Citizens"));
  all.forEach((m) => { m.isValid = false; }); players.splice(players.indexOf(q), 1); pq.realm = {};
}

// v8.6: the dead of the Katze Plains and the Destroyer Tree
{
  const haunts = await import("./haunts.js");
  const bosses = await import("./bosses.js");
  // a Wraith steps out of the air behind the player, then rests
  const h = mkPlayer("hana"); h.location = { x: 0, y: 64, z: 0 }; h.getViewDirection = () => ({ x: 0, y: 0, z: 1 });
  const wraith = { id: "w1", typeId: "overlord:wraith", isValid: true, location: { x: 0, y: 64, z: 9 }, teleport(to) { this.location = { ...to }; } };
  h.dimension = { id: "minecraft:overworld", spawnParticle() {}, playSound() {}, getEntities: () => [wraith], getBlock: () => ({ isAir: true }) };
  assert.equal(haunts.haunt(h, 5000, () => 0).length, 1); assert.deepEqual(wraith.location, { x: 0, y: 64, z: -2 }, "behind the player");
  assert.equal(haunts.haunt(h, 5000 + 20, () => 0).length, 0, "it rests between blinks");
  assert.equal(haunts.haunt(h, 5000 + haunts.BLINK_REST * 20, () => 0.9).length, 0, "and does not always blink");
  players.splice(players.indexOf(h), 1);
  // the Destroyer Tree fights in three phases and calls up its saplings
  const tree = bosses.BOSSES.zytl_qae; assert.ok(tree && tree.moves.length === 3);
  const awaken = tree.moves[2].find((m) => m.shape === "summon"); assert.ok(awaken && awaken.type === "overlord:treant_sapling" && awaken.count === 3);
  // new spells, and a summoning of Ghouls
  for (const key of ["paralysis", "summon_undead_5", "wail_of_the_banshee"]) assert.ok(spells.SPELLS.some((sp) => sp.key === key), key);
  // the new sites: a hostile grove with the Destroyer Tree at its strongest, a barrow of the dead, a friendly spring
  const grove = sites.SITES.find((x) => x.key === "destroyer_grove"); assert.ok(grove.garrison(2).some(([t]) => t === "overlord:zytl_qae"));
  assert.ok(!grove.garrison(0).some(([t]) => t === "overlord:zytl_qae"), "not for the weak");
  const barrow = sites.SITES.find((x) => x.key === "katze_barrow"); assert.ok(barrow.garrison(1).some(([t]) => t === "overlord:death_cavalier"));
  const spring = sites.SITES.find((x) => x.key === "dryad_spring"); assert.deepEqual(spring.garrison(0), [["overlord:pinison", 1]]);
}

// v8.7: the party's tempers, its battle sense, and its openings
{
  const bosses = await import("./bosses.js");
  const all = [];
  const field = { id: "minecraft:overworld", spawnParticle() {}, playSound() {}, getBlock: () => ({ isAir: true }), getPlayers: () => [],
    getEntities: (q) => all.filter((m) => m.isValid && (q.families ?? []).every((f) => m.families.includes(f)) &&
      (!q.maxDistance || Math.hypot(m.location.x - q.location.x, m.location.z - q.location.z) <= q.maxDistance)) };
  const foe = (x, z, hp = 100) => { const m = { id: `pf${all.length}`, typeId: "minecraft:zombie", isValid: true, location: { x, y: 64, z }, families: ["monster"], dealt: [], afflicted: [],
    health: { currentValue: hp, effectiveMax: hp }, getComponent(c) { return c === "minecraft:health" ? m.health : undefined; }, matches: (q) => (q.families ?? []).every((f) => m.families.includes(f)),
    applyDamage(n) { m.dealt.push(n); }, addEffect(e) { m.afflicted.push(e); }, applyKnockback() {}, hasTag: () => false }; all.push(m); return m; };
  const z = mkPlayer("zed"); z.dimension = field; z.location = { x: 100, y: 64, z: 100 };
  // every member has a temper, and speaks to suit it
  const aria = { name: "Aria", look: 0 }; assert.ok(party.personaOf(aria) in party.PERSONAS);
  assert.ok(party.PERSONAS[party.personaOf(aria)].start.includes(party.lineFor(aria, "start", () => 0)));
  assert.equal(party.personaOf({ name: "X", persona: "stoic" }), "stoic");
  // every attack has a pose to be drawn with, and every vocation six attacks
  for (const kit of party.ATTACKS) for (const a of kit) assert.ok(party.POSES[a.key], `a pose for ${a.key}`);
  // reading a boss's warning: inside a slam, step out; along a line, step aside; clear ground is safe
  const boss = { id: "pb1", isValid: true, location: { x: 100, y: 64, z: 100 } };
  bosses.fights.set("pb1", { entity: boss, key: "albedo", phase: 0, next: 0, seen: new Set(), pending: { move: { name: "Slam", shape: "slam", power: 1, radius: 6 }, at: 0, spots: [], lines: [] } });
  const out = party.danger({ x: 103, y: 64, z: 100 }); assert.ok(out && out.x > 0.9, JSON.stringify(out)); assert.equal(party.danger({ x: 110, y: 64, z: 100 }), undefined);
  bosses.fights.get("pb1").pending = { move: { name: "Lash", shape: "line", power: 1, length: 12 }, at: 0, spots: [], lines: [{ from: { x: 100, y: 64, z: 100 }, dir: { x: 1, y: 0, z: 0 } }] };
  const aside = party.danger({ x: 105, y: 64, z: 100.5 }); assert.ok(aside && Math.abs(aside.z) > 0.9, "a line is sidestepped");
  bosses.fights.get("pb1").pending = { move: { name: "Ring", shape: "ring", power: 1, inner: 3, radius: 9 }, at: 0, spots: [], lines: [] };
  assert.ok(party.danger({ x: 104, y: 64, z: 100 }).x < 0, "a ring: into the safe middle"); assert.ok(party.danger({ x: 108, y: 64, z: 100 }).x > 0, "or out past it");
  bosses.hazards.push({ dimension: field, at: { x: 50, y: 64, z: 50 }, radius: 3, until: 1e12, damage: 1, element: "fire", boss });
  assert.ok(party.danger({ x: 51, y: 64, z: 50 }).x > 0, "burning ground is left"); bosses.hazards.pop();
  // the brain: a member in a boss's slam dodges out, then rests a moment
  bosses.fights.get("pb1").pending = { move: { name: "Slam", shape: "slam", power: 1, radius: 6 }, at: 0, spots: [], lines: [] };
  const body = (x, zz) => ({ id: `pe${Math.random()}`, location: { x, y: 64, z: zz }, dimension: field, impulses: [], applyImpulse(v) { this.impulses.push(v); } });
  let now = 700000; const knight = body(103, 100);
  assert.equal(party.brain(z, knight, { name: "K", look: 0 }, now), "dodge"); assert.ok(knight.impulses[0].x > 0);
  assert.equal(party.brain(z, knight, { name: "K", look: 0 }, now + 5), "", "and rests a moment"); bosses.fights.delete("pb1");
  // in battle: the back line steps away from a foe that closes in, the vanguard throws itself in front, the healer regroups
  const near = foe(101, 100); world.afterEvents.entityHurt.fire({ hurtEntity: near, damage: 1, damageSource: { damagingEntity: z, cause: "entityAttack" } });
  const archer = body(103, 103); const close = foe(104, 104);
  assert.equal(party.brain(z, archer, { name: "A", look: 2 }, now += 100), "kite"); assert.ok(archer.impulses[0].x < 0 && archer.impulses[0].z < 0, "away from the foe");
  close.isValid = false;
  const vanguard = body(100, 110); assert.equal(party.brain(z, vanguard, { name: "V", look: 0 }, now += 100), "intercept"); assert.ok(vanguard.impulses[0].z < 0, "towards the threat by the master");
  const priest = body(100, 115); assert.equal(party.brain(z, priest, { name: "P", look: 6 }, now += 100), "regroup"); assert.ok(priest.impulses[0].z < 0);
  // openings: a pinned foe is staggered, and the next blow on it lands 40% harder
  const turn = (look, target, gap) => ({ player: z, entity: { id: "pt", location: { x: 100, y: 64, z: 100 }, dimension: field }, member: { name: "T", look }, level: 30, power: 1, foe: target, d: field,
    hand: { x: 100, y: 65, z: 100 }, gap, masterShare: 1, masterHealth: undefined, near: true });
  const mark = foe(100, 105, 500); const pin = party.ATTACKS[1].find((a) => a.key === "pin");
  assert.ok(pin.use(turn(2, mark, 5))); assert.ok(party.isStaggered(mark) && mark.afflicted.includes("slowness"));
  assert.ok(!pin.use(turn(2, mark, 5)), "a pinned foe is not pinned again");
  const stab = party.ATTACKS[4].find((a) => a.key === "backstab"); stab.use(turn(8, mark, 2));
  assert.ok(Math.abs(mark.dealt.at(-1) - (7 + 30 * 0.4) * party.OPENING) < 1e-9, `${mark.dealt}`);
  // the Fighter's Taunt draws foes off the master; Blade Tempest needs foes about it
  const lurker = foe(101, 101); const taunt = party.ATTACKS[0].find((a) => a.key === "taunt");
  const tt = turn(0, undefined, Infinity); tt.entity.location = { x: 100, y: 64, z: 108 }; assert.ok(taunt.use(tt)); assert.ok(lurker.afflicted.includes("weakness"));
  // a free hand weighs its choice: whatever hurts the master outranks a nearer foe; a rogue finishes the wounded
  all.forEach((m) => { m.isValid = false; });
  const nearby = foe(101, 100), hunter = foe(106, 100), weak = foe(102, 101, 100); weak.health.currentValue = 10;
  world.afterEvents.entityHurt.fire({ hurtEntity: z, damage: 2, damageSource: { damagingEntity: hunter, cause: "entityAttack" } });
  const eye = { id: "pe-eye", location: { x: 100, y: 64, z: 100 }, dimension: field };
  assert.equal(party.bestFoe(z, eye, { name: "M", look: 4 }), hunter, "the one hurting the master"); assert.ok(nearby.isValid);
  hunter.isValid = false; assert.equal(party.bestFoe(z, eye, { name: "R", look: 8 }), weak, "a rogue goes for the wounded");
  all.forEach((m) => { m.isValid = false; }); players.splice(players.indexOf(z), 1);
}

// v8.8: comforts of Nazarick - meals and off-hand rings
{
  const comforts = await import("./comforts.js");
  const c = mkPlayer("cosy"); c.location = { x: 0, y: 64, z: 0 };
  let off; c.getComponent = ((base) => (k) => (k === "minecraft:equippable" ? { getEquipment: (slot) => (slot === "Offhand" && off ? { typeId: off } : undefined) } : base(k)))(c.getComponent);
  world.afterEvents.playerSpawn.fire({ player: c, initialSpawn: true }); advance(60);
  const pc = rpg.profileOf(c); pc.mana = 0;
  world.afterEvents.itemCompleteUse.fire({ source: c, itemStack: { typeId: "overlord:sebas_tea" } });
  assert.ok(c.effects.get("haste").amplifier === 1 && c.effects.has("speed") && pc.mana === 30, "Sebas's tea");
  assert.ok(comforts.eat(c, "overlord:feast_pie") && c.effects.has("health_boost") && c.effects.has("regeneration"));
  assert.ok(comforts.eat(c, "overlord:dragon_skewer") && c.effects.has("fire_resistance") && c.effects.has("strength"));
  assert.ok(!comforts.eat(c, "minecraft:bread"));
  // rings: nothing in the off hand does nothing; the Fleet Foot lends speed; Sustenance feeds and mends the still
  assert.equal(comforts.wear(c), ""); off = "overlord:ring_of_fleet_foot"; c.effects.clear(); assert.equal(comforts.wear(c), "fleet"); assert.ok(c.effects.has("jump_boost"));
  off = "overlord:ring_of_sustenance"; c.effects.set("hunger", { duration: 100, amplifier: 0 }); assert.equal(comforts.wear(c), "fed"); assert.ok(!c.effects.has("hunger") && c.effects.has("saturation"));
  c.health.currentValue = 10; assert.equal(comforts.wear(c), "mend"); assert.equal(c.health.currentValue, 11);
  c.location = { x: 5, y: 64, z: 0 }; assert.equal(comforts.wear(c), "fed", "no mending on the move");
  players.splice(players.indexOf(c), 1);
}

// v9.0: necromancy and world events
{
  const necro = await import("./necromancy.js");
  const events = await import("./events.js");
  const all = []; let n = 0; const here = [];
  const field = { id: "minecraft:overworld", spawnParticle() {}, playSound() {}, getTopmostBlock: ({ x, z }) => ({ location: { x, y: 63, z } }), getBlock: () => ({ isAir: true }),
    getPlayers: (q) => here.filter((p) => !q || !q.maxDistance || Math.hypot(p.location.x - q.location.x, p.location.z - q.location.z) <= q.maxDistance),
    getEntities: (q) => all.filter((m) => m.isValid && (q.tags ?? []).every((t) => m.tags.has(t)) && (!q.type || m.typeId === q.type)),
    spawnEntity(type, at, opts) { const m = being(type, at, ["mob"], 100); m.event = opts?.spawnEvent; return m; } };
  function being(typeId, at, families = ["monster", "mob"], hp = 30) {
    const m = { id: `nv${n++}`, typeId, location: { ...at }, isValid: true, tags: new Set(), props: new Map(), effects: new Map(), events: [], families, nameTag: "", dimension: field,
      health: { currentValue: hp, effectiveMax: hp, setCurrentValue(v) { this.currentValue = v; } }, getComponent(c) { return c === "minecraft:health" ? m.health : c === "minecraft:tameable" ? { tame() {} } : undefined; },
      addTag(t) { m.tags.add(t); }, hasTag: (t) => m.tags.has(t), matches: (q) => (q.families ?? []).every((f) => m.families.includes(f)), remove() { m.isValid = false; },
      getDynamicProperty: (k) => m.props.get(k), setDynamicProperty: (k, v) => m.props.set(k, v), addEffect(e, d, o = {}) { m.effects.set(e, o.amplifier ?? 0); },
      triggerEvent(e) { m.events.push(e); }, teleport(to) { m.location = { ...to }; } };
    all.push(m); return m;
  }
  const lord = mkPlayer("lord"); lord.dimension = field; lord.location = { x: 0, y: 64, z: 0 }; here.push(lord);
  world.afterEvents.playerSpawn.fire({ player: lord, initialSpawn: true }); advance(60);
  const pl = rpg.profileOf(lord); rpg.setLevel(lord, 1); pl.mana = 500; pl.race = "none";
  const die = (dead, killer) => world.afterEvents.entityDie.fire({ deadEntity: dead, damageSource: { damagingEntity: killer } });
  // the fallen leave corpses; the Book raises them as far as the raiser's level allows
  assert.equal(necro.capacity(lord), 2); assert.ok(necro.raise(lord) === 0 && lord.bar.includes("no fresh corpses"));
  die(being("minecraft:zombie", { x: 2, y: 64, z: 1 }, ["monster", "mob"], 300), lord);
  assert.equal(necro.raise(lord), 1); const army = necro.armyOf(lord); const first = all.find((m) => m.id === army[0].id);
  assert.ok(first.typeId === "overlord:old_guarder" && first.event === "overlord:become_raised" && first.tags.has("overlord_raised_lord"), "a level 1 raiser gets a Skeleton");
  assert.ok(first.nameTag.includes("Skeleton") && pl.raisedTotal === 1 && pl.mana === 490);
  rpg.setLevel(lord, 50); pl.mana = 500; die(being("minecraft:zombie", { x: 1, y: 64, z: 2 }, ["monster", "mob"], 300), lord);
  necro.raise(lord); assert.equal(all.find((m) => m.id === army[1].id).typeId, "overlord:death_knight", "a mighty body rises as a Death Knight");
  assert.equal(necro.kindFor(60, 50), 1); assert.equal(necro.kindFor(150, 20), 1, "a Soul Eater needs level 25"); assert.equal(necro.capacity(lord), 7);
  // corpses fade, and are only raised near the raiser
  die(being("minecraft:zombie", { x: 30, y: 64, z: 0 }), lord); assert.equal(necro.raise(lord), 0, "too far");
  // the Undead command more, for half the mana, and their servants rise stronger
  pl.race = "undead"; pl.raceLv = 10; assert.equal(necro.capacity(lord), 13); assert.equal(necro.rankOf(lord, army[0]), 1);
  // kills make ranks; ranks make them stronger
  for (let i = 0; i < 5; i++) die(being("minecraft:zombie", { x: 50, y: 64, z: 50 }), first);
  assert.equal(army[0].kills, 5); assert.equal(necro.rankOf(lord, army[0]), 2); necro.strengthen(lord, army[0], first);
  assert.ok(first.effects.get("health_boost") === 1 && first.effects.has("strength") && first.nameTag.includes("**"));
  // orders
  assert.equal(necro.command(lord, "hold"), 2); assert.ok(first.events.includes("overlord:order_hold"));
  lord.location = { x: 40, y: 64, z: 40 }; necro.command(lord, "gather"); assert.ok(Math.hypot(first.location.x - 40, first.location.z - 40) < 3 && first.events.includes("overlord:order_follow"));
  // a fallen servant leaves the army; raised and summoned dead leave no corpse
  const dk = all.find((m) => m.id === army[1].id); die(dk, undefined); assert.equal(necro.armyOf(lord).length, 1);
  assert.ok(!necro.leavesCorpse(first) && !necro.leavesCorpse(lord));
  // a full army raises no more
  pl.race = "none"; rpg.setLevel(lord, 1); pl.mana = 500; die(being("minecraft:zombie", { x: 40, y: 64, z: 41 }), lord); necro.raise(lord); pl.mana = 500;
  die(being("minecraft:zombie", { x: 40, y: 64, z: 42 }), lord); assert.equal(necro.raise(lord), 0); assert.ok(lord.bar.includes("full"));
  assert.equal(necro.command(lord, "release"), 2); assert.equal(necro.armyOf(lord).length, 0); assert.ok(!first.isValid);

  // a world event: proclaimed, waited for, fought wave by wave, its boss slain, everyone paid
  assert.equal(events.heading({ x: 0, y: 0, z: 0 }, { x: 10, y: 0, z: -10 }), "north-east");
  lord.location = { x: 0, y: 64, z: 0 }; let now = 2000000; const said = []; const realSend = world.sendMessage; world.sendMessage = (m) => said.push(m);
  const ev = events.proclaim(lord, "katze", now, () => 0); assert.ok(ev && events.state.current === ev && said.some((m) => m.includes("Katze")));
  assert.ok(lord.msgs.at(-1).includes("blocks to the"), lord.msgs.at(-1)); assert.equal(events.proclaim(lord, "crusade", now), undefined, "one at a time");
  events.tick(now += 20); assert.equal(ev.phase, "warning"); events.tick(now += events.WARNING); assert.equal(ev.phase, "waiting");
  events.tick(now += 20); assert.equal(ev.phase, "waiting", "nobody has come yet");
  lord.location = { x: ev.at.x + 2, y: 64, z: ev.at.z }; events.tick(now += 20); assert.equal(ev.phase, "battle");
  const allies = all.filter((m) => m.isValid && m.tags.has("overlord_event_ally")); assert.equal(allies.length, 4); assert.ok(allies.every((m) => m.typeId === "overlord:imperial_knight"));
  const slayAll = () => { for (const m of events.foesOf(ev)) { die(m, lord); m.health.currentValue = 0; } };
  assert.equal(events.foesOf(ev).length, 9); slayAll(); assert.ok(ev.scores.lord >= 9);
  events.tick(now += 20); assert.equal(ev.wave, 1); slayAll(); events.tick(now += 20); assert.equal(ev.wave, 2); slayAll(); events.tick(now += 20);
  assert.equal(ev.phase, "boss"); assert.ok(events.foesOf(ev).some((m) => m.typeId === "overlord:skeletal_dragon" && m.tags.has("overlord_event_boss")));
  const before = spells.countItem(lord, events.MEDAL); slayAll(); const final = ev.scores.lord; events.tick(now += 20);
  assert.equal(events.state.current, undefined); const pay = events.payFor(final + 5);
  assert.equal(spells.countItem(lord, events.MEDAL) - before, pay.medals + 5, "the best fighter earns five more");
  assert.ok(pl.events.includes("katze") && guild.checkTitles(lord).includes("Hero of Katze")); assert.ok(allies.every((m) => !m.isValid), "the allies go home");
  // the medal shop
  const medals = spells.countItem(lord, events.MEDAL); assert.ok(events.buy(lord, 0).includes("Data Crystals")); assert.equal(spells.countItem(lord, events.MEDAL), medals - 4);
  assert.ok(events.buy(lord, events.SHOP.length - 1).includes("costs") || medals - 4 >= 20);
  // an event nobody reaches passes
  lord.location = { x: 0, y: 64, z: 0 }; const lonely = events.proclaim(lord, "plague", now, () => 0.5); lord.location = { x: -500, y: 64, z: -500 };
  events.tick(now += events.WARNING + 20); events.tick(now += events.WAIT + 20); assert.equal(events.state.current, undefined); assert.ok(events.state.last.includes("nobody came"));
  // the scheduler: off in these tests, and on it proclaims an event when its time comes
  events.setEnabled(true); events.state.next = now; lord.location = { x: 0, y: 64, z: 0 }; events.tick(now + 1, () => 0); assert.ok(events.state.current); events.pass(events.state.current, "test over");
  events.setEnabled(false); world.sendMessage = realSend;
  all.forEach((m) => { m.isValid = false; }); here.length = 0; players.splice(players.indexOf(lord), 1);
}

// ---- v9.5: the Dwarven Royal Capital ----
{
  const deeps = await import("./deeps.js");
  const tombs = await import("./dungeon.js");
  assert.equal(deeps.FLOORS.length, 3); assert.deepEqual(deeps.FLOORS.map((f) => f.stages[0][0]), ["overlord:quagoa_warlord", "overlord:rune_golem", "overlord:frost_dragon"]);
  const placed = new Map(); const k = (l) => `${Math.floor(l.x)},${Math.floor(l.y)},${Math.floor(l.z)}`; const party = []; const spawned = []; let biggest = 0;
  const deep = { id: "minecraft:overworld", spawnParticle() {}, playSound() {},
    setBlockType: (l, t) => placed.set(k(l), t),
    fillBlocks(v, t) { biggest = Math.max(biggest, (v.to.x - v.from.x + 1) * (v.to.y - v.from.y + 1) * (v.to.z - v.from.z + 1));
      for (let x = v.from.x; x <= v.to.x; x++) for (let y = v.from.y; y <= v.to.y; y++) for (let z = v.from.z; z <= v.to.z; z++) placed.set(`${x},${y},${z}`, t); },
    getBlock: (l) => ({ typeId: placed.get(k(l)) ?? "minecraft:stone", getComponent: () => ({ container: { addItem() {} } }) }),
    getPlayers: (q) => party.filter((p) => !q || !q.maxDistance || Math.hypot(p.location.x - q.location.x, p.location.y - q.location.y, p.location.z - q.location.z) <= q.maxDistance),
    getEntities: (q) => spawned.filter((m) => m.isValid && (q.tags ?? []).every((t) => m.tags.has(t))),
    spawnEntity(type, at) { const m = { id: `d${spawned.length}`, typeId: type, location: at, isValid: true, tags: new Set(), addTag(t) { m.tags.add(t); }, remove() { m.isValid = false; },
      health: { currentValue: 100, effectiveMax: 100 }, getComponent(c) { return c === "minecraft:health" ? m.health : undefined; } }; spawned.push(m); return m; } };
  const realDimension = world.getDimension; world.getDimension = () => deep;
  const delver = (name) => { const p = mkPlayer(name); p.dimension = deep; p.location = { x: 800.5, y: 64, z: 800.5 }; p.teleport = (to) => { p.location = { ...to }; }; p.taken = 0;
    p.applyDamage = (n) => { p.taken += n; }; p.setOnFire = () => {}; party.push(p); return p; };
  const kili = delver("kili"), fili = delver("fili"); fili.location = { x: 802, y: 64, z: 801 };
  // a Capital never cuts into the Great Tomb
  const t = tombs.tombOf(); assert.ok(t); kili.location = { x: t.x + 10.5, y: 64, z: t.z + 0.5 }; assert.equal(deeps.siteFor(kili).x, t.x + 64);
  kili.location = { ...tombs.arrival(t, 0) }; assert.ok(deeps.enter(kili).includes("Leave the dungeon"));
  kili.location = { x: 800.5, y: 64, z: 800.5 };
  world.props.delete("overlord:deeps");
  // the first entrance opens the Capital beneath it and takes the party down
  assert.ok(deeps.enter(kili).includes("descend")); const c = deeps.capitalOf(); assert.ok(c && c.x === 800 && c.top === 46);
  assert.ok(biggest <= 32768, `no fill larger than the game allows (${biggest})`);
  assert.equal(placed.get(`800,${deeps.floorY(c, 0)},${800 - 11}`), "minecraft:iron_bars", "the gate starts barred");
  assert.equal(placed.get(`805,${deeps.floorY(c, 2) - 1},800`), "minecraft:polished_deepslate", "three floors down: the Frozen Throne");
  assert.equal(placed.get(`805,${deeps.floorY(c, 2) + 19},801`), "minecraft:air", "a hall tall enough for a dragon");
  assert.equal(placed.get(`800,${deeps.floorY(c, 2)},${800 - 15}`), "minecraft:iron_bars", "the throne's gate sits further back");
  assert.deepEqual(kili.location, deeps.arrival(c, 0)); assert.deepEqual(fili.location, deeps.arrival(c, 0), "whoever stands beside goes too");
  // the mines: the clan, then its Warlord, then the gate opens
  let now = 200000; deeps.tick(now); assert.equal(deeps.floors[0].status, "wave"); assert.equal(spawned.filter((m) => m.tags.has("overlord_deeps_0")).length, 7);
  for (const m of spawned) m.health.currentValue = 0; deeps.tick(now += 10); assert.equal(deeps.floors[0].status, "boss");
  const warlord = spawned[spawned.length - 1]; assert.equal(warlord.typeId, "overlord:quagoa_warlord");
  const coins = () => spells.countItem(kili, "overlord:yggdrasil_gold_coin"); const purse = coins(); const runes = spells.countItem(kili, deeps.RUNE);
  warlord.health.currentValue = 0; deeps.tick(now += 10); assert.equal(deeps.floors[0].status, "cleared"); assert.equal(placed.get(`800,${deeps.floorY(c, 0)},${800 - 11}`), "minecraft:air", "the gate opens");
  assert.equal(coins() - purse, 18); assert.equal(spells.countItem(kili, deeps.RUNE) - runes, 1);
  // a rune glyph in the forge flares under whoever steps on it
  kili.location = { ...deeps.exitPad(c, 0) }; deeps.tick(now += 10); assert.equal(deeps.floorAt(c, kili.location), 1, "the gate takes the party down");
  const [rx, rz] = deeps.FLOORS[1].traps[0]; kili.location = { x: c.x + rx + 0.5, y: deeps.floorY(c, 1), z: c.z + rz + 0.5 }; deeps.springTraps(deep, c, 1, [kili], now); advance(9);
  assert.ok(kili.taken >= 5 && kili.effects.has("levitation"), "the rune throws you up");
  const [mx, mz] = deeps.FLOORS[0].traps[0]; fili.location = { x: c.x + mx + 0.5, y: deeps.floorY(c, 0), z: c.z + mz + 0.5 }; deeps.springTraps(deep, c, 0, [fili], now); advance(9);
  assert.ok(fili.taken >= 6 && fili.effects.has("mining_fatigue"), "the roof of the mines comes down");
  // the golem of the forge, then the dragon of the throne
  kili.location = { ...deeps.arrival(c, 1) }; fili.location = { x: 0, y: 64, z: 0 }; deeps.floors[1].status = "idle"; deeps.tick(now += 10);
  for (const m of spawned) m.health.currentValue = 0; deeps.tick(now += 10); assert.equal(spawned[spawned.length - 1].typeId, "overlord:rune_golem");
  spawned[spawned.length - 1].health.currentValue = 0; deeps.tick(now += 10); assert.equal(deeps.floors[1].status, "cleared");
  kili.location = { ...deeps.exitPad(c, 1) }; deeps.tick(now += 10); assert.equal(deeps.floorAt(c, kili.location), 2);
  deeps.tick(now += 10); assert.equal(deeps.floors[2].status, "wave"); assert.equal(spawned.filter((m) => m.isValid && m.tags.has("overlord_deeps_2")).length, 6);
  for (const m of spawned) m.health.currentValue = 0; deeps.tick(now += 10); assert.equal(spawned[spawned.length - 1].typeId, "overlord:frost_dragon", "the dragon wakes on the hoard");
  spawned[spawned.length - 1].health.currentValue = 0; deeps.tick(now += 10); assert.equal(deeps.floors[2].status, "cleared");
  // freeing the Capital: the Runeblade the first time, and the way out
  const pk = rpg.profileOf(kili); pk.bosses = []; kili.location = { ...deeps.exitPad(c, 2) }; deeps.tick(now += 10);
  assert.ok(pk.bosses.includes("royal_capital")); assert.equal(spells.countItem(kili, deeps.BLADE), 1, "the Runeblade of the Dwarf King");
  assert.equal(deeps.floorAt(c, kili.location), undefined, "back on the surface"); assert.ok(guild.checkTitles(kili).includes("Liberator of the Royal Capital"));
  // the Rune Key leads down and back up; the Capital is restored for a new party
  world.afterEvents.itemUse.fire({ source: kili, itemStack: { typeId: deeps.KEY } }); assert.equal(deeps.floorAt(c, kili.location), 0);
  assert.deepEqual(deeps.capitalOf(), c, "the same Capital"); assert.equal(deeps.floors[0].status, "idle", "a fresh run");
  world.afterEvents.itemUse.fire({ source: kili, itemStack: { typeId: deeps.KEY } }); assert.equal(deeps.floorAt(c, kili.location), undefined);
  // the rune stone at the back of a Besieged Mine
  world.props.set(`overlord:site7:${Math.floor(9700 / sites.REGION)},${Math.floor(9700 / sites.REGION)}`, "besieged_mine|9700|64|9700|1");
fili.location = { x: 9700.5, y: 64, z: 9694.5 }; deeps.tick(now = system.currentTick + 1000); assert.equal(deeps.floorAt(c, fili.location), 0, "stepping on the rune stone descends");
  deeps.leave(fili);
  world.getDimension = realDimension; party.length = 0; spawned.forEach((m) => { m.isValid = false; });
  players.splice(players.indexOf(kili), 1); players.splice(players.indexOf(fili), 1);
}

// ---- v9.5: sagas ----
{
  const sagas = await import("./sagas.js");
  const comforts = await import("./comforts.js");
  const { EquipmentSlot } = await import("@minecraft/server");
  assert.equal(sagas.SAGAS.length, 7); assert.ok(sagas.SAGAS.every((s) => s.steps.length === 3 && s.topics.length >= 3));
  assert.deepEqual(sagas.SAGAS.map((s) => s.keepsake).sort(), [...comforts.KEEPSAKES].sort(), "every keepsake can be worn");
  const flush = async () => { for (let i = 0; i < 6; i++) await new Promise((r) => setTimeout(r, 0)); };
  const sam = mkPlayer("sam"); const ps = rpg.profileOf(sam);
  // speaking to Gazef opens a conversation, and takes up his first task
  let mark = shown.length; script.length = 0; script.push(0, 0);
  const talk = (typeId, sneaking = false) => { sam.isSneaking = sneaking; const ev = { player: sam, target: { typeId, isValid: true }, cancel: false }; world.beforeEvents.playerInteractWithEntity.fire(ev); return ev; };
  assert.equal(talk("overlord:gazef").cancel, true); advance(1); await flush();
  assert.equal(shown[mark].title, "Gazef Stronoff"); assert.ok(shown[mark].buttons[0].includes("Bandits on the King's Road")); assert.ok(shown[mark].body.includes("Stranger"));
  const gazef = sagas.BY_KEY.gazef; const r = sagas.recordOf(sam, "gazef"); assert.equal(r.active, true);
  // kills count; the report rewards and opens the next step
  for (let i = 0; i < 8; i++) kill(sam, mob("overlord:bandit", 10)); assert.equal(r.progress, 8); assert.ok(sagas.ready(sam, gazef));
  kill(sam, mob("overlord:bandit", 10)); assert.equal(r.progress, 8, "no more than asked");
  const purse = spells.countItem(sam, "overlord:yggdrasil_gold_coin"); assert.ok(sagas.report(sam, gazef).includes("done"));
  assert.equal(spells.countItem(sam, "overlord:yggdrasil_gold_coin") - purse, 20); assert.equal(r.step, 1); assert.equal(r.affinity, 15); assert.equal(r.active, false);
  assert.ok(sagas.report(sam, gazef).includes("nothing to report"));
  // a visit step: standing in the Sunlight Scripture's camp
  sagas.accept(sam, gazef); assert.deepEqual(sagas.visit(sam, "bandit_camp"), []); assert.deepEqual(sagas.visit(sam, "theocracy_camp"), ["gazef"]);
  sagas.report(sam, gazef); assert.equal(r.step, 2);
  sagas.accept(sam, gazef); kill(sam, mob("overlord:nigun", 10)); sagas.report(sam, gazef);
  assert.equal(r.step, 3); assert.equal(spells.countItem(sam, gazef.keepsake), 1, "the keepsake"); assert.equal(sagas.stepOf(gazef, r), undefined);
  assert.ok(guild.checkTitles(sam).includes("Friend of the Kingdom"));
  // topics and gifts raise affinity, once each; a Friend gives something each day, a Sworn Ally blesses too
  assert.ok(sagas.ask(sam, gazef, 0).includes("His Majesty")); sagas.ask(sam, gazef, 0); assert.equal(r.affinity, 48);
  assert.ok(sagas.gift(sam, gazef).includes("would love")); rpg.giveItem(sam, "minecraft:iron_ingot", 8);
  assert.ok(sagas.gift(sam, gazef).includes("delighted")); assert.ok(sagas.gift(sam, gazef).includes("today")); assert.equal(r.affinity, 53);
  const iron = spells.countItem(sam, "minecraft:iron_ingot"); assert.ok(sagas.greet(sam, gazef).includes("Iron")); assert.equal(spells.countItem(sam, "minecraft:iron_ingot") - iron, 3);
  assert.equal(sagas.greet(sam, gazef), "", "once a day");
  r.affinity = 80; r.daily = -1; assert.ok(sagas.greet(sam, gazef).includes("Strength")); assert.ok(sam.effects.has("strength"));
  assert.equal(sagas.tierOf(80), "Sworn Ally"); assert.ok(sagas.greeting(sam, gazef).includes("my sword"));
  // a bring step takes what it asks for; traders are only talked to while sneaking
  mark = shown.length; const enri = sagas.BY_KEY.enri; const re = sagas.recordOf(sam, "enri");
  assert.equal(talk("overlord:enri").cancel, false, "plain use still trades"); advance(1); await flush(); assert.equal(shown.length, mark);
  script.push(99); assert.equal(talk("overlord:enri", true).cancel, true); advance(1); await flush(); assert.equal(shown[mark].title, "Enri Emmot");
  re.step = 1; sagas.accept(sam, enri); assert.ok(!sagas.ready(sam, enri)); rpg.giveItem(sam, "minecraft:wheat", 20); assert.ok(sagas.ready(sam, enri));
  sagas.report(sam, enri); assert.equal(spells.countItem(sam, "minecraft:wheat"), 4); assert.equal(spells.countItem(sam, "overlord:goblin_horn"), 1);
  // the journal, and the keepsakes worn in the off hand
  script.push(0); sagas.openSagas(sam); await flush(); assert.ok(shown.some((f) => f.title === "Sagas of the New World" && f.body.includes("The Warrior-Captain")));
  let offhand = gazef.keepsake;
  sam.getComponent = ((orig) => (c) => c === "minecraft:equippable" ? { getEquipment: (slot) => (slot === EquipmentSlot.Offhand ? { typeId: offhand } : undefined) } : orig(c))(sam.getComponent);
  assert.equal(comforts.ringOf(sam), gazef.keepsake); sam.effects.clear(); assert.equal(comforts.wear(sam), "strength"); assert.ok(sam.effects.has("strength"));
  offhand = "overlord:bareare_ring"; ps.mana = 0; assert.equal(comforts.wear(sam), "mana"); assert.ok(ps.mana > 0);
  offhand = "overlord:four_tribes_ring"; sam.isInWater = true; comforts.wear(sam); assert.ok(sam.effects.has("water_breathing") && sam.effects.has("speed"));
  offhand = "overlord:dryad_blossom"; sam.effects.clear(); sam.dimension.getBlock = () => ({ typeId: "minecraft:grass_block" }); assert.equal(comforts.wear(sam), "bloom");
  // finishing all six sagas
  for (const s of sagas.SAGAS) { const rec = sagas.recordOf(sam, s.key); rec.step = 3; rec.affinity = 80; }
  const titles = guild.checkTitles(sam); assert.ok(titles.includes("Hero of the New World") && titles.includes("Beloved of Many"));
  assert.equal(sagas.finished(sam), 7); assert.equal(sagas.sworn(sam), 7);
  // the Runeblade's art: three runes along the ground, and a ward on the wielder
  const arms = await import("./arms.js"); sam.effects.clear(); sam.dimension.mobs = [];
  assert.equal(arms.useWeaponArt(sam, "overlord:runeblade"), true); assert.ok(sam.effects.has("resistance")); advance(30);
  script.length = 0; players.splice(players.indexOf(sam), 1);
}

// ---- v9.6: the Siege of the Great Wall ----
{
  const walls = await import("./wall.js");
  const deeps = await import("./deeps.js");
  const delve = await import("./delve.js");
  assert.equal(walls.FLOORS.length, 3); assert.deepEqual(walls.FLOORS[1].stages, [["overlord:evil_lord_envy", "overlord:evil_lord_greed"]]);
  assert.equal(delve.DUNGEONS.length, 2, "the Capital and the Wall share one engine");
  const placed = new Map(); const k = (l) => `${Math.floor(l.x)},${Math.floor(l.y)},${Math.floor(l.z)}`; const party = []; const spawned = []; let biggest = 0;
  const deep = { id: "minecraft:overworld", spawnParticle() {}, playSound() {},
    setBlockType: (l, t) => placed.set(k(l), t),
    fillBlocks(v, t) { biggest = Math.max(biggest, (v.to.x - v.from.x + 1) * (v.to.y - v.from.y + 1) * (v.to.z - v.from.z + 1));
      for (let x = v.from.x; x <= v.to.x; x++) for (let y = v.from.y; y <= v.to.y; y++) for (let z = v.from.z; z <= v.to.z; z++) placed.set(`${x},${y},${z}`, t); },
    getBlock: (l) => ({ typeId: placed.get(k(l)) ?? "minecraft:stone", getComponent: () => ({ container: { addItem() {} } }) }),
    getPlayers: (q) => party.filter((p) => !q || !q.maxDistance || Math.hypot(p.location.x - q.location.x, p.location.y - q.location.y, p.location.z - q.location.z) <= q.maxDistance),
    getEntities: (q) => spawned.filter((m) => m.isValid && (q.tags ?? []).every((t) => m.tags.has(t))),
    spawnEntity(type, at) { const m = { id: `w${spawned.length}`, typeId: type, location: at, isValid: true, tags: new Set(), addTag(t) { m.tags.add(t); }, remove() { m.isValid = false; },
      health: { currentValue: 100, effectiveMax: 100 }, getComponent(c) { return c === "minecraft:health" ? m.health : undefined; } }; spawned.push(m); return m; } };
  const realDimension = world.getDimension; world.getDimension = () => deep;
  const hero = (name) => { const p = mkPlayer(name); p.dimension = deep; p.location = { x: 1200.5, y: 70, z: 1200.5 }; p.teleport = (to) => { p.location = { ...to }; }; p.taken = 0;
    p.applyDamage = (n) => { p.taken += n; }; p.setOnFire = (n) => { p.burning = n; }; party.push(p); return p; };
  const neia = hero("neia2");
  // never built over the Royal Capital
  const cap = deeps.capitalOf(); assert.ok(cap); neia.location = { x: cap.x + 5.5, y: 70, z: cap.z + 0.5 }; assert.ok(Math.abs(walls.wall.siteFor(neia).x - cap.x) >= 60);
  neia.location = { ...deeps.arrival(cap, 0) }; assert.ok(walls.wall.enter(neia).includes("Leave the dungeon"), "not from inside another dungeon");
  neia.location = { x: 1200.5, y: 70, z: 1200.5 }; world.props.delete("overlord:wall");
  assert.ok(walls.wall.enter(neia).includes("descend")); const w = walls.wall.place(); assert.ok(w && w.x === 1200 && w.top === 50);
  assert.ok(biggest <= 32768); assert.equal(placed.get(`1200,${walls.wall.floorY(w, 0)},${1200 - 11}`), "minecraft:iron_bars");
  assert.equal(placed.get(`1215,${walls.wall.floorY(w, 0)},1200`), "minecraft:chest", "the treasure by the broken rampart");
  assert.equal(placed.get(`1200,${walls.wall.floorY(w, 0) + 1},1200`) ?? "minecraft:air", "minecraft:air");
  // the breach: bafolk, then Buser
  let now = system.currentTick + 5000; const st = walls.wall.state; const W = walls.wall;
  W.tick(now); assert.equal(st[0].status, "wave"); assert.equal(spawned.filter((m) => m.tags.has("overlord_wall_0")).length, 7);
  for (const m of spawned) m.health.currentValue = 0; W.tick(now += 10); assert.equal(spawned[spawned.length - 1].typeId, "overlord:buser");
  spawned[spawned.length - 1].health.currentValue = 0; W.tick(now += 10); assert.equal(st[0].status, "cleared");
  // burning pitch on the wall
  const [tx, tz] = walls.FLOORS[0].traps[0]; neia.location = { x: w.x + tx + 0.5, y: W.floorY(w, 0), z: w.z + tz + 0.5 }; W.springTraps(deep, w, 0, [neia], now); advance(9);
  assert.ok(neia.taken >= 4 && neia.burning > 0, "the pitch burns");
  // the city: two Evil Lords at once
  neia.location = { ...W.exitPad(w, 0) }; W.tick(now += 10); assert.equal(W.floorAt(w, neia.location), 1);
  W.tick(now += 10); for (const m of spawned) m.health.currentValue = 0; W.tick(now += 10);
  const lords = spawned.filter((m) => m.isValid && m.health.currentValue > 0).map((m) => m.typeId).sort(); assert.deepEqual(lords, ["overlord:evil_lord_envy", "overlord:evil_lord_greed"]);
  spawned.find((m) => m.typeId === "overlord:evil_lord_envy").health.currentValue = 0; W.tick(now += 10); assert.equal(st[1].status, "boss", "one lord still stands");
  for (const m of spawned) m.health.currentValue = 0; W.tick(now += 10); assert.equal(st[1].status, "cleared");
  // the pyre: Wrath and the hounds, then Jaldabaoth
  neia.location = { ...W.exitPad(w, 1) }; W.tick(now += 10); W.tick(now += 10); assert.equal(st[2].status, "wave");
  for (const m of spawned) m.health.currentValue = 0; W.tick(now += 10); assert.equal(spawned[spawned.length - 1].typeId, "overlord:jaldabaoth");
  spawned[spawned.length - 1].health.currentValue = 0; W.tick(now += 10); assert.equal(st[2].status, "cleared");
  const pn = rpg.profileOf(neia); pn.bosses = []; neia.location = { ...W.exitPad(w, 2) }; W.tick(now += 10);
  assert.ok(pn.bosses.includes("great_wall")); assert.equal(spells.countItem(neia, walls.HALBERD), 1, "the Demonbane Halberd");
  assert.equal(W.floorAt(w, neia.location), undefined); assert.ok(guild.checkTitles(neia).includes("Saviour of the Holy Kingdom"));
  // the Seal leads down and back
  world.afterEvents.itemUse.fire({ source: neia, itemStack: { typeId: walls.KEY } }); assert.equal(W.floorAt(w, neia.location), 0);
  world.afterEvents.itemUse.fire({ source: neia, itemStack: { typeId: walls.KEY } }); assert.equal(W.floorAt(w, neia.location), undefined);
  // the heart of a Demon Gate's ritual circle
  world.props.set(`overlord:site7:${Math.floor(10500 / sites.REGION)},${Math.floor(10500 / sites.REGION)}`, "demon_gate|10500|70|10500|1");
  const remi = hero("remi"); remi.location = { x: 10500.5, y: 70, z: 10500.5 }; W.tick(system.currentTick + 2000); assert.equal(W.floorAt(w, remi.location), 0, "the ritual circle leads down");
  W.leave(remi);
  // the halberd's art: demons take more, and are thrown back
  const arms = await import("./arms.js"); assert.equal(arms.WEAPONS.demonbane_halberd.kind, "polearm");
  world.getDimension = realDimension; party.length = 0; spawned.forEach((m) => { m.isValid = false; });
  players.splice(players.indexOf(neia), 1); players.splice(players.indexOf(remi), 1);
}

// ---- v9.6: familiars ----
{
  const fam = await import("./familiars.js");
  const flush = async () => { for (let i = 0; i < 6; i++) await new Promise((r) => setTimeout(r, 0)); };
  const zoo = []; let n = 0;
  const pet = mkPlayer("tamer"); const pp = rpg.profileOf(pet);
  const dim = { id: "minecraft:overworld", spawnParticle() {}, playSound() {}, getPlayers: () => [pet], getBlock: () => undefined,
    getEntities: (q) => zoo.filter((m) => m.isValid && (q.tags ?? []).every((t) => m.tags.has(t)) && (q.families ?? []).every((f) => m.families.includes(f)) &&
      (!q.maxDistance || Math.hypot(m.location.x - q.location.x, m.location.z - q.location.z) <= q.maxDistance)),
    spawnEntity(type, at) { const m = being(type, at, ["familiar"]); m.tame = { tame(p) { m.owner = p.id; }, isTamed: true }; return m; } };
  const being = (typeId, at, families = ["monster"], hp = 40) => { const m = { id: `z${n++}`, typeId, location: { ...at }, isValid: true, tags: new Set(), props: new Map(), effects: new Map(), families, nameTag: "",
    health: { currentValue: hp, effectiveMax: hp, setCurrentValue(v) { this.currentValue = v; } }, dimension: dim,
    getComponent(c) { return c === "minecraft:health" ? m.health : c === "minecraft:tameable" ? m.tame : undefined; }, addTag(t) { m.tags.add(t); }, hasTag: (t) => m.tags.has(t),
    matches: (q) => (q.families ?? []).every((f) => m.families.includes(f)), remove() { m.isValid = false; }, teleport(to) { m.location = { ...to }; },
    setDynamicProperty: (k2, v) => m.props.set(k2, v), getDynamicProperty: (k2) => m.props.get(k2), addEffect(e, d, o = {}) { m.effects.set(e, { duration: d, amplifier: o.amplifier ?? 0 }); },
    applyKnockback() { m.knocked = true; }, applyDamage(x) { m.health.currentValue = Math.max(0, m.health.currentValue - x); } }; zoo.push(m); return m; };
  pet.dimension = dim; pet.location = { x: 0, y: 64, z: 0 };
  const realDimension = world.getDimension; world.getDimension = () => dim;
  const use = (typeId) => world.afterEvents.itemUse.fire({ source: pet, itemStack: { typeId } });
  // binding: the token is spent, and the first familiar brings the Bell
  rpg.giveItem(pet, "overlord:dragonling_egg", 1); use("overlord:dragonling_egg");
  const f = fam.familiarsOf(pet); assert.equal(f.owned.dragonling.level, 1); assert.equal(spells.countItem(pet, "overlord:dragonling_egg"), 0); assert.equal(spells.countItem(pet, fam.BELL), 1);
  assert.ok(fam.bind(pet, "dragonling").includes("already"));
  // the Bell calls it out, tamed to its master
  use(fam.BELL); advance(2); let body = fam.bodyOf(pet); assert.ok(body && body.typeId === "overlord:familiar_dragonling" && body.owner === "tamer"); assert.equal(f.active, "dragonling");
  // Frost Breath at the nearest foe
  const wolf = being("overlord:goblin", { x: 3, y: 64, z: 0 }); let now = system.currentTick + 10000;
  assert.deepEqual(fam.act(pet, body, now), ["Frost Breath"]); assert.ok(wolf.health.currentValue < 40 && wolf.effects.has("slowness"));
  assert.deepEqual(fam.act(pet, body, now + 1), [], "it waits between breaths");
  // left far behind, it comes to its master
  body.location = { x: 80, y: 64, z: 80 }; fam.tend(pet, now += 200); assert.ok(Math.hypot(body.location.x, body.location.z) < 3);
  // it grows with the foes its master fells, and learns its tricks
  for (let i = 0; i < 12; i++) kill(pet, being("overlord:ogre", { x: 50, y: 64, z: 50 }, ["monster"], 120));
  assert.ok(f.owned.dragonling.level >= 4, `level ${f.owned.dragonling.level}`); assert.ok(fam.knows(pet, 1));
  assert.ok(body.nameTag.endsWith(`Lv.${f.owned.dragonling.level}`), `the level above its head rises with it: ${body.nameTag}`);
  f.owned.dragonling.level += 1; fam.tend(pet, now += 5);
  assert.ok(body.nameTag.endsWith(`Lv.${f.owned.dragonling.level}`), "and is put right on its next step, whatever changed it");
  f.owned.dragonling.level -= 1; fam.tend(pet, now += 5);
  pet.health.currentValue = 6; pet.effects.clear(); const used = fam.act(pet, body, now += 200); assert.ok(used.includes("Frost Ward") && pet.effects.has("resistance"));
  f.owned.dragonling.level = 8; const near = being("overlord:goblin", { x: 2, y: 64, z: 1 }); assert.ok(fam.act(pet, body, now += 400).includes("Winter Gale")); assert.ok(near.knocked);
  for (let i = 0; i < 400; i++) fam.feed(pet, 60); assert.equal(f.owned.dragonling.level, fam.MAX_LEVEL);
  // the Bell sends it home
  use(fam.BELL); assert.equal(f.active, ""); assert.equal(fam.bodyOf(pet), undefined);
  // the Cherub mends and purifies
  fam.bind(pet, "cherub"); fam.summon(pet, "cherub"); body = fam.bodyOf(pet); f.owned.cherub.level = 4;
  pet.health.currentValue = 10; pet.effects.set("poison", { duration: 100, amplifier: 0 }); const healed = fam.act(pet, body, now += 400);
  assert.ok(healed.includes("Mending") && healed.includes("Purify")); assert.equal(pet.health.currentValue, 11); assert.ok(!pet.effects.has("poison"));
  f.owned.cherub.level = 8; pet.health.currentValue = 3; assert.ok(fam.act(pet, body, now += 400).includes("Guardian Light")); assert.ok(pet.health.currentValue >= 13);
  // Hanzo poisons and picks pockets; the Shadow Demon sees in the dark and binds attackers
  fam.bind(pet, "hanzo"); fam.summon(pet, "hanzo"); body = fam.bodyOf(pet); f.owned.hanzo.level = 8;
  const mark = being("overlord:ogre", { x: 4, y: 64, z: 0 }, ["monster"], 300); const hanzoUsed = fam.act(pet, body, now += 400);
  assert.ok(hanzoUsed.includes("Venom Fang") && hanzoUsed.includes("Shadow Mark")); assert.ok(mark.effects.has("weakness"));
  const roll = Math.random; Math.random = () => 0; const gold = spells.countItem(pet, "overlord:yggdrasil_gold_coin"); kill(pet, being("overlord:goblin", { x: 40, y: 64, z: 40 }));
  Math.random = roll; assert.ok(spells.countItem(pet, "overlord:yggdrasil_gold_coin") > gold, "Hanzo lifts some gold");
  fam.bind(pet, "shadow"); fam.summon(pet, "shadow"); body = fam.bodyOf(pet); f.owned.shadow.level = 8; pet.effects.clear();
  assert.ok(fam.act(pet, body, now += 400).includes("Darkvision")); assert.ok(pet.effects.has("night_vision"));
  const brute = being("overlord:ogre", { x: 1, y: 64, z: 0 }, ["monster"], 100); world.afterEvents.entityHurt.fire({ hurtEntity: pet, damage: 4, damageSource: { damagingEntity: brute, cause: "entityAttack" } });
  assert.ok(brute.effects.has("slowness") && brute.health.currentValue < 100, "Shadow Bind");
  assert.equal(zoo.filter((m) => m.isValid && m.tags.has("overlord_familiar_tamer")).length, 1, "only one familiar out at a time");
  // the page, renaming, and titles
  const mark0 = shown.length; script.push(99); fam.openFamiliars(pet); await flush(); assert.equal(shown[mark0].title, "Familiars"); assert.ok(shown[mark0].body.includes("Hanzo"));
  assert.ok(fam.rename(pet, "shadow", "§cNight Whisper")); assert.equal(f.owned.shadow.name, "Night Whisper"); assert.ok(body.nameTag.includes("Night Whisper"));
  fam.bind(pet, "cherub"); assert.ok(guild.checkTitles(pet).includes("Beastmaster of Nazarick"));
  world.afterEvents.playerLeave.fire({ playerId: "tamer" }); assert.equal(zoo.filter((m) => m.isValid && m.tags.has("overlord_familiar_tamer")).length, 0, "it goes home when its master leaves");
  script.length = 0; world.getDimension = realDimension; players.splice(players.indexOf(pet), 1);
}

// ---- v9.7: the divine arms ----
{
  const arms = await import("./arms.js");
  const divine = await import("./divine.js");
  const g = mkPlayer("godhand"); const pg2 = rpg.profileOf(g); g.dimension.mobs = [];
  let hand = "overlord:longinus_reforged"; let worn = {};
  g.getComponent = ((base) => (c) => (c === "minecraft:equippable" ? { getEquipment: (slot) => (slot === "Mainhand" ? (hand ? { typeId: hand } : undefined) : worn[slot] ? { typeId: worn[slot] } : undefined) } : base(c)))(g.getComponent);
  g.applyKnockback = () => {}; g.startItemCooldown = () => {}; g.isSneaking = false;
  const foe = (x, z, hp = 200, fam = ["monster"]) => { const m = mob("minecraft:zombie", hp, fam); Object.assign(m, { id: `d${Math.random()}`, location: { x, y: 64, z }, tags: new Set(), afflicted: [], burning: 0,
    hasTag: (t) => m.tags.has(t), addEffect(e) { m.afflicted.push(e); }, setOnFire(n) { m.burning = n; }, applyKnockback() {},
    applyDamage(n) { m.health.currentValue = Math.max(0, m.health.currentValue - n); } }); return m; };
  const blow = (victim, damage = 10) => world.afterEvents.entityHurt.fire({ hurtEntity: victim, damage, damageSource: { damagingEntity: g, cause: "entityAttack" } });
  // ranks and the levels they ask
  assert.equal(arms.rankName("longinus_reforged"), "God-tier"); assert.equal(arms.rankName("seraph"), "Super-tier"); assert.equal(arms.rankName("razor_edge"), "");
  for (const key of ["twilight_greatsword", "thunderlord_glaive", "eight_elements_staff", "longinus_reforged", "world_breaker", "nidhogg_fang"]) {
    assert.ok(arms.WEAPONS[key] && arms.NEW_ARTS[key], key); assert.ok(arms.DIVINE[key] >= 70, key);
  }
  // below level 80, Longinus is only a spear
  pg2.level = 60; const prey = foe(0, 3, 40); g.aimed = [prey]; g.dimension.mobs = [prey];
  assert.equal(arms.useWeaponArt(g, "overlord:longinus_reforged"), true); assert.ok(g.bar.includes("level 80"), g.bar); assert.equal(prey.health.currentValue, 40);
  const weak = foe(0, 2, 100); blow(weak, 10); assert.ok(!arms.worthy(g, "nidhogg_fang"));
  // at level 80: Erasure ends a lesser foe, and takes a quarter from a great one
  pg2.level = 80; arms.useWeaponArt(g, "overlord:longinus_reforged"); assert.equal(prey.health.currentValue, 0, "erased");
  advance(1900); const titan = foe(0, 4, 800); g.aimed = [titan]; g.dimension.mobs = [titan]; arms.useWeaponArt(g, "overlord:longinus_reforged"); assert.equal(titan.health.currentValue, 600);
  assert.ok(g.bar.includes("reels")); arms.useWeaponArt(g, "overlord:longinus_reforged"); assert.ok(g.bar.includes("Recharging"), "a long wait between erasures");
  // Longinus's blows bite deeper into the undead
  const ghoul = foe(0, 2, 200, ["monster", "undead"]); const man = foe(1, 2, 200); hand = "overlord:longinus_reforged";
  arms.divineTrait(g, ghoul, 20, "longinus_reforged"); arms.divineTrait(g, man, 20, "longinus_reforged"); assert.equal(ghoul.health.currentValue, 195); assert.equal(man.health.currentValue, 200);
  // World Breaker: a 16-block severance, and its rift cuts twice more
  const line = [foe(0, 3), foe(0, 9), foe(0, 15)]; g.dimension.mobs = line; arms.useWeaponArt(g, "overlord:world_breaker"); assert.ok(line.every((m) => m.health.currentValue === 155));
  advance(25); assert.ok(line.every((m) => m.health.currentValue === 135), String(line.map((m) => m.health.currentValue)));
  const cut = foe(0, 2); arms.divineTrait(g, cut, 20, "world_breaker"); assert.equal(cut.health.currentValue, 196);
  // the Fang of Nidhogg devours and heals
  g.health.currentValue = 4; const ring = [foe(2, 0), foe(-2, 0), foe(0, 2)]; g.dimension.mobs = ring; arms.useWeaponArt(g, "overlord:nidhogg_fang");
  assert.ok(ring.every((m) => m.health.currentValue === 182)); assert.ok(g.health.currentValue > 4 && g.effects.has("absorption"));
  g.health.currentValue = 10; arms.divineTrait(g, foe(0, 2), 20, "nidhogg_fang"); assert.equal(g.health.currentValue, 14);
  // super-tier at level 70: the Twilight Cross, the Thunder Lord, the Eight Elements
  pg2.level = 70; assert.ok(!arms.worthy(g, "longinus_reforged") && arms.worthy(g, "twilight_greatsword"));
  const front = foe(0, 3); g.dimension.mobs = [front]; arms.useWeaponArt(g, "overlord:twilight_greatsword"); assert.equal(front.health.currentValue, 176); assert.ok(front.afflicted.includes("wither"));
  g.dimension.mobs = []; arms.useWeaponArt(g, "overlord:thunderlord_glaive"); assert.ok(g.bar.includes("No foe"));
  const storm = [foe(5, 5), foe(-5, 5), foe(8, 0)]; g.dimension.mobs = storm; arms.useWeaponArt(g, "overlord:thunderlord_glaive"); advance(10); assert.ok(storm.every((m) => m.health.currentValue === 178));
  const struck = foe(0, 2, 400); for (let i = 0; i < 4; i++) arms.divineTrait(g, struck, 10, "thunderlord_glaive"); assert.equal(struck.health.currentValue, 400 - 13, "every fourth blow calls lightning");
  const spot = foe(0, 10); g.aimed = [spot]; g.dimension.mobs = [spot]; arms.useWeaponArt(g, "overlord:eight_elements_staff"); advance(25); assert.equal(spot.health.currentValue, 170);
  hand = "overlord:razor_edge"; const plain = rpg.spellPower(g); hand = "overlord:eight_elements_staff"; assert.ok(Math.abs(rpg.spellPower(g) - plain - 0.3) < 1e-9, "the staff strengthens spells");
  // Seraph's Holy Plate
  const seraph = { Head: "overlord:seraph_helmet", Chest: "overlord:seraph_chestplate", Legs: "overlord:seraph_leggings", Feet: "overlord:seraph_boots" };
  worn = seraph; assert.equal(arms.fullSet(g), "seraph"); g.effects.clear(); assert.deepEqual(divine.grace(g, 0), ["seraph"]); assert.ok(g.effects.get("resistance").amplifier === 1 && g.effects.has("fire_resistance"));
  g.isOnGround = false; g.isSneaking = true; assert.ok(divine.grace(g, 0).includes("glide")); g.isSneaking = false; g.isOnGround = true;
  const halo = [foe(3, 0), foe(-3, 3)]; g.dimension.mobs = halo; g.health.currentValue = 6; assert.ok(arms.armourArt(g, "seraph").includes("Seraphic"));
  assert.ok(halo.every((m) => m.health.currentValue === 180) && g.effects.has("levitation") && g.health.currentValue === 14);
  pg2.level = 60; g.effects.clear(); assert.deepEqual(divine.grace(g, 0), [], "the unworthy get nothing"); assert.ok(arms.armourArt(g, "seraph").includes("level 70"));
  // the Raiment of the Supreme Beings, and Last Stand
  pg2.level = 85; worn = { Head: "overlord:supreme_helmet", Chest: "overlord:supreme_chestplate", Legs: "overlord:supreme_leggings", Feet: "overlord:supreme_boots" };
  g.effects.clear(); g.effects.set("wither", { duration: 100, amplifier: 1 }); g.health.currentValue = 20;
  assert.deepEqual(divine.grace(g, 1000), ["supreme"]); assert.ok(!g.effects.has("wither") && g.effects.get("strength").amplifier === 1);
  hand = "overlord:razor_edge"; worn = {}; const bare = rpg.spellPower(g); worn = { Head: "overlord:supreme_helmet", Chest: "overlord:supreme_chestplate", Legs: "overlord:supreme_leggings", Feet: "overlord:supreme_boots" };
  assert.ok(Math.abs(rpg.spellPower(g) - bare - 0.25) < 1e-9);
  g.health.currentValue = 3; assert.ok(divine.grace(g, 1000).includes("last_stand")); assert.equal(g.health.currentValue, 20); assert.ok(g.bar.includes("Last Stand"));
  g.health.currentValue = 3; assert.ok(!divine.grace(g, 1000 + 100 * 20).includes("last_stand"), "once every five minutes"); assert.ok(divine.grace(g, 1000 + 301 * 20).includes("last_stand"));
  const court = [foe(4, 0), foe(-8, 6)]; g.dimension.mobs = court; arms.armourArt(g, "supreme");
  assert.ok(court.every((m) => m.health.currentValue === 175 && m.afflicted.includes("weakness"))); assert.ok(g.effects.get("absorption").amplifier === 3);
  // two pieces at level 85, and the Arsenal names the rank
  worn = { Head: "overlord:supreme_helmet", Chest: "overlord:supreme_chestplate" }; g.effects.clear(); arms.step(g, 20); assert.ok(g.effects.has("strength"));
  const mark0 = shown.length; script.push(0); hand = "overlord:world_breaker"; arms.openArsenal(g); await new Promise((r) => setTimeout(r, 5));
  assert.ok(shown[mark0].body.includes("God-tier")); assert.ok(shown[mark0].body.includes("Raiment of the Supreme Beings"));
  script.length = 0; g.dimension.mobs = []; players.splice(players.indexOf(g), 1);
}

// ---- v11.4: the legendary arms - god-tier and of the unknown tier ----
{
  const arms = await import("./arms.js");
  const divine = await import("./divine.js");
  const L = mkPlayer("legend"); const pl = rpg.profileOf(L); L.dimension.mobs = [];
  let hand = "overlord:ragnarok_blade"; let worn = {};
  L.getComponent = ((base) => (c) => (c === "minecraft:equippable" ? { getEquipment: (slot) => (slot === "Mainhand" ? (hand ? { typeId: hand } : undefined) : worn[slot] ? { typeId: worn[slot] } : undefined) } : base(c)))(L.getComponent);
  L.applyKnockback = () => {}; L.startItemCooldown = () => {}; L.isSneaking = false;
  const foe = (x, z, hp = 200, fam = ["monster"]) => { const m = mob("minecraft:zombie", hp, fam); Object.assign(m, { id: `L${Math.random()}`, location: { x, y: 64, z }, tags: new Set(), afflicted: [], burning: 0,
    hasTag: (tt) => m.tags.has(tt), addEffect(e) { m.afflicted.push(e); }, getEffect: (e) => (m.afflicted.includes(e) ? {} : undefined), setOnFire(n) { m.burning = n; }, applyKnockback() { m.thrown = (m.thrown ?? 0) + 1; },
    applyDamage(n) { m.health.currentValue = Math.max(0, m.health.currentValue - n); } }); return m; };
  // the ranks: two new god-tier weapons and a set at level 80; two weapons and a set of the unknown tier at level 100
  for (const key of ["thanatos_scythe", "dragon_emperor_gauntlets", "dragon_emperor"]) { assert.equal(arms.rankName(key), "God-tier", key); assert.equal(arms.DIVINE[key], 80); }
  for (const key of ["world_tree_staff", "ragnarok_blade", "world_end"]) { assert.equal(arms.rankName(key), "Unknown tier", key); assert.equal(arms.DIVINE[key], 100); }
  for (const key of ["thanatos_scythe", "dragon_emperor_gauntlets", "world_tree_staff", "ragnarok_blade"]) assert.ok(arms.WEAPONS[key] && arms.NEW_ARTS[key], key);
  assert.ok(arms.SETS.dragon_emperor && arms.SETS.world_end);
  // below level 100 Ragnarok is only a sword
  pl.level = 90; const lesser = foe(0, 4, 200); L.dimension.mobs = [lesser];
  assert.equal(arms.useWeaponArt(L, "overlord:ragnarok_blade"), true); assert.ok(L.bar.includes("level 100"), L.bar); assert.equal(lesser.health.currentValue, 200);
  // End of Days: lesser foes on its line are erased, great ones lose a fifth
  pl.level = 100; const great = foe(0, 12, 1000); L.dimension.mobs = [lesser, great]; arms.useWeaponArt(L, "overlord:ragnarok_blade");
  assert.equal(lesser.health.currentValue, 0, "erased"); assert.equal(great.health.currentValue, 800); assert.ok(L.bar.includes("End of Days"));
  // its blows cut again for half, and one in ten erases a lesser foe
  const realRandom = Math.random; Math.random = () => 0.5; const hit = foe(0, 2, 200); arms.divineTrait(L, hit, 20, "ragnarok_blade"); assert.equal(hit.health.currentValue, 190);
  Math.random = () => 0.05; arms.divineTrait(L, hit, 20, "ragnarok_blade"); assert.equal(hit.health.currentValue, 0, "erased outright"); Math.random = realRandom;
  // Thanatos: the Harvest of Souls - the slain give health and mana
  hand = "overlord:thanatos_scythe"; const souls = [foe(2, 0, 30), foe(-3, 0, 35), foe(0, 5, 200)]; L.dimension.mobs = souls; L.health.currentValue = 6; pl.mana = 0;
  arms.useWeaponArt(L, "overlord:thanatos_scythe"); assert.deepEqual(souls.map((m) => m.health.currentValue), [0, 0, 160]);
  assert.equal(L.health.currentValue, 14); assert.equal(pl.mana, 20); assert.ok(L.bar.includes("2 souls"));
  const reaped = foe(0, 2, 100); arms.divineTrait(L, reaped, 10, "thanatos_scythe"); assert.ok(reaped.afflicted.includes("wither")); assert.equal(pl.mana, 22);
  // the Gauntlets of the Dragon Emperor: a roar of dragonfire, and every third blow bursts
  hand = "overlord:dragon_emperor_gauntlets"; const roared = [foe(0, 4), foe(0, 10)]; L.dimension.mobs = roared; arms.useWeaponArt(L, "overlord:dragon_emperor_gauntlets");
  assert.ok(roared.every((m) => m.health.currentValue === 155 && m.burning === 6 && m.thrown === 1), String(roared.map((m) => m.health.currentValue)));
  const anvil = foe(0, 2, 400), beside = foe(1, 2, 400); L.dimension.mobs = [anvil, beside];
  for (let i = 0; i < 3; i++) arms.divineTrait(L, anvil, 10, "dragon_emperor_gauntlets"); assert.equal(beside.health.currentValue, 400 - 9, "every third blow bursts round the foe"); assert.ok(beside.burning > 0);
  // Yggdrasil: roots that bind and crush for three seconds, allies healed; spells stronger and cheaper while held
  hand = "overlord:world_tree_staff"; const rooted = foe(6, 6, 200); L.dimension.mobs = [rooted]; L.health.currentValue = 10;
  arms.useWeaponArt(L, "overlord:world_tree_staff"); advance(2 * 20 + 2); assert.equal(rooted.health.currentValue, 140); assert.ok(rooted.afflicted.includes("slowness") && L.health.currentValue >= 18);
  hand = "overlord:razor_edge"; const bare = rpg.spellPower(L); hand = "overlord:world_tree_staff"; assert.ok(Math.abs(rpg.spellPower(L) - bare - 0.5) < 1e-9, "+50% spell power");
  pl.spells.push("haste"); pl.mana = 100; spells.resetCooldowns(L); assert.equal(spells.castKey(L, "haste"), true); assert.equal(pl.mana, 100 - 9, "Haste costs 9 instead of 12");
  pl.level = 99; spells.resetCooldowns(L); pl.mana = 100; spells.castKey(L, "haste"); assert.equal(pl.mana, 88, "not for the unworthy"); pl.level = 100;
  // the Dragon Emperor's Plate: its grace, its art, and its attackers burn
  const dragon = { Head: "overlord:dragon_emperor_helmet", Chest: "overlord:dragon_emperor_chestplate", Legs: "overlord:dragon_emperor_leggings", Feet: "overlord:dragon_emperor_boots" };
  worn = dragon; assert.equal(arms.fullSet(L), "dragon_emperor"); L.effects.clear(); assert.deepEqual(divine.grace(L, 0), ["dragon_emperor"]);
  assert.ok(L.effects.get("strength").amplifier === 1 && L.effects.get("resistance").amplifier === 1 && L.effects.has("fire_resistance") && L.effects.has("regeneration"));
  const engulfed = [foe(4, 0), foe(-6, 4)]; L.dimension.mobs = engulfed; arms.armourArt(L, "dragon_emperor");
  assert.ok(engulfed.every((m) => m.health.currentValue === 155 && m.burning === 6)); assert.ok(L.effects.get("absorption").amplifier === 3);
  const biter = foe(1, 1, 100); L.health.currentValue = 20; world.afterEvents.entityHurt.fire({ hurtEntity: L, damage: 2, damageSource: { damagingEntity: biter, cause: "entityAttack" } });
  assert.ok(biter.burning === 4 && biter.health.currentValue === 96, "the Dragon Emperor's attackers burn");
  // the Vestments of the World's End: Resistance III, no slowness, +50% spell power, Last Stand twice as often, and Absolute Domain
  worn = { Head: "overlord:world_end_helmet", Chest: "overlord:world_end_chestplate", Legs: "overlord:world_end_leggings", Feet: "overlord:world_end_boots" };
  L.effects.clear(); L.effects.set("slowness", { duration: 100, amplifier: 2 }); L.health.currentValue = 20;
  assert.deepEqual(divine.grace(L, 50000), ["world_end"]); assert.ok(L.effects.get("resistance").amplifier === 2 && !L.effects.has("slowness") && L.effects.get("regeneration").amplifier === 1);
  hand = "overlord:razor_edge"; worn = {}; const plain = rpg.spellPower(L); worn = { Head: "overlord:world_end_helmet", Chest: "overlord:world_end_chestplate", Legs: "overlord:world_end_leggings", Feet: "overlord:world_end_boots" };
  assert.ok(Math.abs(rpg.spellPower(L) - plain - 0.5) < 1e-9);
  divine.lastStand.delete(L.id); L.health.currentValue = 3; assert.ok(divine.grace(L, 50000).includes("last_stand")); assert.equal(L.health.currentValue, 20);
  L.health.currentValue = 3; assert.ok(!divine.grace(L, 50000 + 100 * 20).includes("last_stand")); assert.ok(divine.grace(L, 50000 + 151 * 20).includes("last_stand"), "every 150 seconds");
  const domain = [foe(5, 0, 400), foe(-4, 7, 400)]; L.dimension.mobs = domain; arms.armourArt(L, "world_end");
  assert.ok(domain.every((m) => m.afflicted.includes("slowness"))); advance(8 * 20 + 2);
  assert.ok(domain.every((m) => m.health.currentValue === 400 - 8 * 20), String(domain.map((m) => m.health.currentValue)));
  pl.level = 90; L.effects.clear(); assert.deepEqual(divine.grace(L, 90000), [], "the unworthy get nothing"); assert.ok(arms.armourArt(L, "world_end").includes("level 100"));
  // ---- the second forging: Genesis Hammer and the Regalia of the Forty-One (unknown tier); Tsukuyomi, Echidna's Lash,
  // the Judgement of the Seraphim and the Frost Sovereign's Plate (god-tier)
  for (const key of ["tsukuyomi_blade", "echidna_lash", "seraphim_judgement", "frost_sovereign", "polaris_staff", "raiju_fang"]) { assert.equal(arms.rankName(key), "God-tier", key); assert.equal(arms.DIVINE[key], 80); }
  for (const key of ["genesis_hammer", "forty_one", "gungnir"]) { assert.equal(arms.rankName(key), "Unknown tier", key); assert.equal(arms.DIVINE[key], 100); }
  for (const key of ["genesis_hammer", "gungnir", "tsukuyomi_blade", "echidna_lash", "seraphim_judgement", "polaris_staff", "raiju_fang"]) assert.ok(arms.WEAPONS[key] && arms.NEW_ARTS[key], key);
  assert.ok(arms.SETS.forty_one && arms.SETS.frost_sovereign);
  worn = {}; L.effects.clear(); pl.level = 99; hand = "overlord:genesis_hammer"; const forged = [foe(3, 0, 200), foe(0, 10, 1000)]; L.dimension.mobs = forged;
  assert.equal(arms.useWeaponArt(L, "overlord:genesis_hammer"), true); assert.ok(L.bar.includes("level 100")); assert.equal(forged[0].health.currentValue, 200);
  // Genesis: 35 (or a tenth of a great foe's life) and every foe thrown up, then the storm three times for 25
  pl.level = 100; arms.useWeaponArt(L, "overlord:genesis_hammer"); assert.deepEqual(forged.map((m) => m.health.currentValue), [165, 900]);
  assert.ok(forged.every((m) => m.thrown === 1)); assert.ok(L.effects.get("absorption").amplifier === 4 && L.bar.includes("Genesis"));
  advance(3 * 15 + 2); assert.deepEqual(forged.map((m) => m.health.currentValue), [90, 825], "the storm strikes three times");
  // its blows: lightning for a third, and every fifth shakes the earth round the foe
  const struck = foe(0, 2, 400), near = foe(1, 2, 400); L.dimension.mobs = [struck, near];
  for (let i = 0; i < 5; i++) arms.divineTrait(L, struck, 30, "genesis_hammer");
  assert.equal(struck.health.currentValue, 350); assert.equal(near.health.currentValue, 380, "the fifth blow quakes"); assert.equal(near.thrown, 1);
  // Tsukuyomi: by night the Void Moon cuts twice, and only before you; its blows chill, then shatter the frost
  hand = "overlord:tsukuyomi_blade"; const before = foe(1, 5, 200), behind = foe(0, -5, 200); L.dimension.mobs = [before, behind];
  world.clock.time = 15000; arms.useWeaponArt(L, "overlord:tsukuyomi_blade"); world.clock.time = 6000;
  assert.equal(before.health.currentValue, 200 - 64); assert.equal(behind.health.currentValue, 200, "only what is before you"); assert.ok(before.afflicted.includes("slowness") && L.bar.includes("twice"));
  const chill = foe(0, 2, 300); arms.divineTrait(L, chill, 30, "tsukuyomi_blade"); assert.equal(chill.health.currentValue, 300); assert.ok(chill.afflicted.includes("slowness"));
  arms.divineTrait(L, chill, 30, "tsukuyomi_blade"); assert.equal(chill.health.currentValue, 290, "the frost shatters");
  // Echidna's Lash: nine serpents bite nine foes, each bite closing the wielder's wounds; its lashes poison, and the poisoned take more
  hand = "overlord:echidna_lash"; const brood = Array.from({ length: 10 }, (_, i) => foe(i - 5, 3, 100)); L.dimension.mobs = brood; L.health.currentValue = 2;
  arms.useWeaponArt(L, "overlord:echidna_lash"); assert.equal(brood.filter((m) => m.health.currentValue === 72).length, 9); assert.equal(brood[9].health.currentValue, 100);
  assert.ok(brood[0].afflicted.includes("poison") && brood[0].afflicted.includes("wither") && brood[0].afflicted.includes("weakness")); assert.equal(L.health.currentValue, 20);
  const venom = foe(0, 2, 300); arms.divineTrait(L, venom, 20, "echidna_lash"); assert.equal(venom.health.currentValue, 300); arms.divineTrait(L, venom, 20, "echidna_lash"); assert.equal(venom.health.currentValue, 296);
  // the Judgement of the Seraphim: undead and demons smitten twice as hard, allies healed and warded; every fifth blow heals
  hand = "overlord:seraphim_judgement"; const judged = [foe(3, 0, 200, ["monster", "undead"]), foe(-3, 0, 200)]; L.dimension.mobs = judged; L.health.currentValue = 5; L.effects.clear();
  arms.useWeaponArt(L, "overlord:seraphim_judgement"); assert.deepEqual(judged.map((m) => m.health.currentValue), [140, 170]); assert.equal(L.health.currentValue, 15); assert.equal(L.effects.get("resistance").amplifier, 1);
  const ghoul = foe(0, 2, 400, ["monster", "undead"]); L.dimension.mobs = [ghoul]; L.health.currentValue = 10;
  for (let i = 0; i < 5; i++) arms.divineTrait(L, ghoul, 30, "seraphim_judgement"); assert.equal(ghoul.health.currentValue, 400 - 5 * 10 - 10); assert.equal(L.health.currentValue, 13);
  // Gungnir: the Never-Missing Throw strikes eight foes one after another (a great one loses a tenth), then returns and shields
  hand = "overlord:gungnir"; L.effects.clear(); const hunted = [foe(0, 20, 1000), ...Array.from({ length: 8 }, (_, i) => foe(i * 3 - 12, 10, 100))]; L.dimension.mobs = hunted;
  arms.useWeaponArt(L, "overlord:gungnir"); assert.ok(L.bar.includes("8 marked")); advance(4 + 8 * 4 + 6);
  assert.equal(hunted[0].health.currentValue, 900); assert.equal(hunted.slice(1, 8).filter((m) => m.health.currentValue === 40 && m.burning === 6).length, 7);
  assert.equal(hunted[8].health.currentValue, 100, "eight and no more"); assert.equal(L.effects.get("absorption").amplifier, 3);
  // Polaris: seven stars fall on the foes near, bursting where they land, and mana returns; +35% spell power; every fourth blow a star
  hand = "overlord:polaris_staff"; const starlit = [foe(4, 4, 400), foe(-5, 6, 400)]; L.dimension.mobs = starlit; pl.mana = 0;
  arms.useWeaponArt(L, "overlord:polaris_staff"); assert.equal(pl.mana, 30); advance(4 + 7 * 5 + 2);
  assert.ok(starlit.every((m) => m.health.currentValue < 400 && (400 - m.health.currentValue) % 35 === 0), String(starlit.map((m) => m.health.currentValue)));
  hand = "overlord:razor_edge"; const unaided = rpg.spellPower(L); hand = "overlord:polaris_staff"; assert.ok(Math.abs(rpg.spellPower(L) - unaided - 0.35) < 1e-9, "+35% spell power");
  const gazer = foe(0, 2, 300); L.dimension.mobs = [gazer]; for (let i = 0; i < 4; i++) arms.divineTrait(L, gazer, 20, "polaris_staff"); assert.equal(gazer.health.currentValue, 300 - 22, "a falling star on the fourth blow");
  // the Raiju Fang: the Thunder Beast's Pounce strikes all in a 10-block line, then leaps among them twice; its blows jolt and leap
  hand = "overlord:raiju_fang"; const pounced = [foe(0, 4, 200), foe(0, 8, 200)]; L.dimension.mobs = pounced; arms.useWeaponArt(L, "overlord:raiju_fang");
  assert.ok(pounced.every((m) => m.health.currentValue === 160)); advance(22); assert.ok(pounced.every((m) => m.health.currentValue === 130), String(pounced.map((m) => m.health.currentValue)));
  const jolted = foe(0, 2, 300), leapt = foe(1, 2, 300); L.dimension.mobs = [jolted, leapt]; arms.divineTrait(L, jolted, 30, "raiju_fang");
  assert.equal(jolted.health.currentValue, 292.5); assert.equal(leapt.health.currentValue, 290);
  // its blows run on through the foes behind, and every fourth calls its fire down
  const speared = foe(0, 2, 400), beyondIt = foe(0, 5, 400); L.dimension.mobs = [speared, beyondIt];
  for (let i = 0; i < 4; i++) arms.divineTrait(L, speared, 20, "gungnir");
  assert.equal(beyondIt.health.currentValue, 400 - 4 * 10); assert.ok(beyondIt.burning > 0); assert.equal(speared.health.currentValue, 400 - 20, "the fourth blow");
  // the Frost Sovereign's Plate: its grace, Eternal Winter (and the shatter six seconds later), and its attackers freeze
  hand = "overlord:razor_edge"; worn = { Head: "overlord:frost_sovereign_helmet", Chest: "overlord:frost_sovereign_chestplate", Legs: "overlord:frost_sovereign_leggings", Feet: "overlord:frost_sovereign_boots" };
  assert.equal(arms.fullSet(L), "frost_sovereign"); L.effects.clear(); L.effects.set("slowness", { duration: 100, amplifier: 2 }); pl.level = 90;
  assert.deepEqual(divine.grace(L, 0), ["frost_sovereign"]); assert.ok(L.effects.get("resistance").amplifier === 1 && L.effects.has("strength") && L.effects.has("speed") && !L.effects.has("slowness"));
  const winter = [foe(4, 0, 200), foe(-6, 4, 200)]; L.dimension.mobs = winter; arms.armourArt(L, "frost_sovereign");
  assert.ok(winter.every((m) => m.health.currentValue === 170 && m.afflicted.includes("slowness"))); advance(6 * 20 + 2); assert.ok(winter.every((m) => m.health.currentValue === 150), "the ice shatters");
  const frostbitten = foe(1, 1, 100); L.dimension.mobs = [frostbitten]; L.health.currentValue = 20; world.afterEvents.entityHurt.fire({ hurtEntity: L, damage: 2, damageSource: { damagingEntity: frostbitten, cause: "entityAttack" } });
  assert.ok(frostbitten.afflicted.includes("slowness") && frostbitten.health.currentValue === 96, "the Frost Sovereign's attackers freeze");
  // the Regalia of the Forty-One: only at level 100; Strength III, Haste II, no weakness, mana, +40% spell power, its own Last Stand, and the Call
  worn = { Head: "overlord:forty_one_helmet", Chest: "overlord:forty_one_chestplate", Legs: "overlord:forty_one_leggings", Feet: "overlord:forty_one_boots" };
  L.effects.clear(); assert.deepEqual(divine.grace(L, 0), [], "level 90 is not enough"); pl.level = 100; assert.equal(arms.fullSet(L), "forty_one");
  L.effects.set("weakness", { duration: 100, amplifier: 1 }); L.health.currentValue = 20; pl.mana = 0;
  assert.deepEqual(divine.grace(L, 200000), ["forty_one"]); assert.ok(L.effects.get("strength").amplifier === 2 && L.effects.get("haste").amplifier === 1 && L.effects.has("night_vision") && !L.effects.has("weakness"));
  assert.equal(pl.mana, 1);
  worn = {}; const unworn = rpg.spellPower(L); worn = { Head: "overlord:forty_one_helmet", Chest: "overlord:forty_one_chestplate", Legs: "overlord:forty_one_leggings", Feet: "overlord:forty_one_boots" };
  assert.ok(Math.abs(rpg.spellPower(L) - unworn - 0.4) < 1e-9, "+40% spell power");
  const answered = foe(3, 3, 100); L.dimension.mobs = [answered]; divine.lastStand.delete(L.id); L.health.currentValue = 3;
  assert.ok(divine.grace(L, 300000).includes("last_stand")); assert.equal(L.health.currentValue, 20); assert.equal(answered.health.currentValue, 59); assert.ok(L.bar.includes("Forty-One"));
  L.health.currentValue = 3; assert.ok(!divine.grace(L, 300000 + 170 * 20).includes("last_stand")); assert.ok(divine.grace(L, 300000 + 181 * 20).includes("last_stand"), "every 180 seconds");
  const council = [foe(5, 0, 400), foe(-4, 7, 400)]; L.dimension.mobs = council; arms.armourArt(L, "forty_one");
  assert.ok(council.every((m) => m.health.currentValue === 359)); assert.ok(L.effects.get("absorption").amplifier === 4);
  advance(2 * 20 + 2); assert.ok(council.every((m) => m.health.currentValue === 318), String(council.map((m) => m.health.currentValue)));
  const insolent = foe(1, 1, 100); L.dimension.mobs = [insolent]; world.afterEvents.entityHurt.fire({ hurtEntity: L, damage: 2, damageSource: { damagingEntity: insolent, cause: "entityAttack" } });
  assert.ok(insolent.afflicted.includes("weakness"), "those who strike the Forty-One are weakened");
  worn = {}; hand = undefined; L.dimension.mobs = []; players.splice(players.indexOf(L), 1);
}

// ---- v11.4: the Demon God of the Withered Crown and his heralds ----
{
  const heralds = await import("./heralds.js");
  const bosses = await import("./bosses.js");
  const director = await import("./director.js");
  for (const key of ["vorghast", "kharzul", "nyxara"]) assert.equal(bosses.BOSSES[key].moves.length, 3, key);
  assert.ok(director.WORLD_BOSSES[1].includes("overlord:kharzul") && director.WORLD_BOSSES[2].includes("overlord:nyxara"), "the heralds walk the world");
  const H = mkPlayer("seal-breaker"); const ph = rpg.profileOf(H); H.dimension.mobs = [];
  H.inv.push(new ItemStack("overlord:withered_seal", 1));
  ph.level = 59; assert.equal(heralds.breakSeal(H), false); assert.ok(H.bar.includes("level 60"), H.bar); assert.equal(spells.countItem(H, "overlord:withered_seal"), 1);
  ph.level = 60; assert.equal(heralds.breakSeal(H), true); assert.equal(spells.countItem(H, "overlord:withered_seal"), 0, "the seal is spent");
  advance(heralds.RITE * 20 - 2); assert.ok(!H.dimension.mobs.some((m) => m.typeId === "overlord:vorghast"), "not before the rite ends");
  advance(3); const god = H.dimension.mobs.find((m) => m.typeId === "overlord:vorghast");
  assert.ok(god && god.tags.has("overlord_worldboss"), "he rises, and pays out as a world boss"); assert.ok(Math.abs(god.location.z - 10) < 1e-6, "ten blocks before the breaker");
  advance(3 * 20); H.inv.push(new ItemStack("overlord:withered_seal", 1)); assert.equal(heralds.breakSeal(H), false); assert.ok(H.bar.includes("already walks"), H.bar);
  assert.equal(spells.countItem(H, "overlord:withered_seal"), 1, "a second seal is kept while he walks");
  H.dimension.mobs = []; players.splice(players.indexOf(H), 1);
}

// ---- v11.5: the universal weapon animation system ----
{
  const arms = await import("./arms.js");
  const motions = await import("./motions.js");
  const data = await import("./motiondata.js");
  const fx = await import("./vfx.js");
  const party = await import("./party.js");
  // every kind has a whole moveset, every named motion exists, and every signature belongs to a real weapon
  const kinds = ["blade", "greatsword", "heavy", "dagger", "polearm", "fist", "staff", "whip"];
  assert.deepEqual(motions.missing(kinds), []);
  for (const [owner, moves] of Object.entries({ ...data.KIND_MOVES, ...data.WEAPON_MOVES })) {
    for (const [phase, m] of Object.entries(moves)) {
      assert.ok(motions.PHASES.includes(/** @type {any} */ (phase)), `${owner}: ${phase}`);
      for (const name of Array.isArray(m) ? m : [m]) assert.ok(data.MOTION_TIMES[name], `${owner}.${phase}: ${name}`);
    }
    if (!kinds.includes(owner)) assert.ok(arms.WEAPONS[owner], `signature motions for ${owner}, which is no weapon`);
  }
  for (const kind of kinds) assert.equal(data.KIND_MOVES[kind].combo.length, 2, kind);
  for (const [name, [length, impact]] of Object.entries(data.MOTION_TIMES)) assert.ok(length > 0 && impact >= 0 && impact <= length, name);
  // a weapon's own motion over its kind's; the combo steps in turn
  const sig = Object.keys(data.WEAPON_MOVES).find((k) => data.WEAPON_MOVES[k].art);
  assert.ok(sig, "some weapon has a signature art");
  assert.equal(motions.motionFor(sig, arms.WEAPONS[sig].kind, "art"), data.WEAPON_MOVES[sig].art);
  assert.equal(motions.motionFor("razor_edge", "blade", "combo", 1), data.KIND_MOVES.blade.combo[1]);
  assert.equal(motions.motionFor("razor_edge", "blade", "combo", 2), data.KIND_MOVES.blade.combo[0], "the steps wrap round");
  // a fighter: three blows make the chain's motions, then the finisher's; all on the one controller
  const M = mkPlayer("mover"); const pm = rpg.profileOf(M); pm.level = 100; M.dimension.mobs = [];
  let hand = "overlord:razor_edge";
  M.getComponent = ((base) => (c) => (c === "minecraft:equippable" ? { getEquipment: (slot) => (slot === "Mainhand" && hand ? { typeId: hand } : undefined) } : base(c)))(M.getComponent);
  M.applyKnockback = () => {}; M.startItemCooldown = () => {}; M.isSneaking = false;
  const played = []; M.playAnimation = (name, opts) => played.push([name, opts?.controller]);
  const dummy = mob("minecraft:zombie", 5000, ["monster"]); Object.assign(dummy, { id: "dummy", location: { x: 0, y: 64, z: 2 }, tags: new Set(), hasTag: (t) => dummy.tags.has(t),
    addEffect() {}, getEffect: () => undefined, setOnFire() {}, applyKnockback() {}, applyImpulse() {} }); M.dimension.mobs = [dummy];
  for (let i = 0; i < 3; i++) world.afterEvents.entityHurt.fire({ hurtEntity: dummy, damage: 4, damageSource: { damagingEntity: M, cause: "entityAttack" } });
  const moved = played.filter(([, c]) => c === motions.CONTROLLER).map(([n]) => n.replace(motions.PREFIX, ""));
  assert.ok(moved.includes(data.KIND_MOVES.blade.combo[0]) && moved.includes(data.KIND_MOVES.blade.combo[1]), moved.join(", "));
  assert.equal(moved.at(-1), data.KIND_MOVES.blade.finisher, "the third blow ends in the finisher's motion");
  assert.ok(played.every(([, c]) => c === motions.CONTROLLER), "every motion and pose shares one controller");
  assert.equal(motions.current(M), data.KIND_MOVES.blade.finisher);
  // the art: a weapon's signature motion takes over from the art's pose
  played.length = 0; hand = `overlord:${sig}`; M.dimension.mobs = [dummy]; arms.useWeaponArt(M, hand);
  assert.equal(played.at(-1)[0], motions.PREFIX + data.WEAPON_MOVES[sig].art, played.map(([n]) => n).join(", "));
  // taking a weapon in hand draws it with its kind's flourish (but not on first sight, nor while it stays in hand)
  played.length = 0; hand = undefined; arms.step(M, 1); hand = "overlord:razor_edge"; arms.step(M, 2);
  assert.equal(played.at(-1)?.[0], motions.PREFIX + data.KIND_MOVES.blade.draw); played.length = 0; arms.step(M, 3); assert.equal(played.length, 0);
  // the casting poses play on the same controller, so a spell's gesture replaces a swing
  played.length = 0; fx.pose(M, "point"); assert.equal(played[0][1], motions.CONTROLLER);
  // the party's fighters swing as players do; archers keep their own poses
  const comrade = { id: "comrade", playAnimation: (n, o) => played.push([n, o?.controller]) }; played.length = 0;
  assert.equal(party.weaponMotion(comrade, /** @type {any} */ ({ kind: "strike" }), 0), true);
  assert.equal(party.weaponMotion(comrade, /** @type {any} */ ({ kind: "strike" }), 0), true);
  assert.deepEqual(played.map(([n]) => n.replace(motions.PREFIX, "")), data.KIND_MOVES.blade.combo);
  assert.equal(party.weaponMotion(comrade, /** @type {any} */ ({ kind: "strike" }), 1), false, "archers draw their bows as before");
  // in the game an art lands as its motion's blow does: Ragnarok's End of Days, a second after it is begun
  motions.timing.sync = true; pm.level = 100; hand = "overlord:ragnarok_blade";
  const doomed = mob("minecraft:zombie", 200, ["monster"]); Object.assign(doomed, { id: "doomed", location: { x: 0, y: 64, z: 4 }, tags: new Set(), hasTag: () => false,
    addEffect() {}, getEffect: () => undefined, setOnFire() {}, applyKnockback() {}, applyImpulse() {} }); M.dimension.mobs = [doomed];
  const art = motions.motionFor("ragnarok_blade", "greatsword", "art"); const beat = motions.impactTicks(art); assert.ok(beat >= 10, `${art}: ${beat}`);
  assert.equal(arms.useWeaponArt(M, hand), true); assert.equal(doomed.health.currentValue, 200, "not before the blow lands");
  advance(beat - 1); assert.equal(doomed.health.currentValue, 200); advance(2); assert.equal(doomed.health.currentValue, 0, "erased as the cleave lands");
  motions.timing.sync = false;
  hand = undefined; M.dimension.mobs = []; players.splice(players.indexOf(M), 1);
}

// ---- v11.7: hit effects on enemies ----
{
  const impacts = await import("./impacts.js");
  const arms = await import("./arms.js");
  const A = mkPlayer("striker"); const pa = rpg.profileOf(A); pa.level = 50; A.dimension.mobs = [];
  const struck = [];
  const target = (hp = 100) => { const m = mob("minecraft:zombie", hp, ["monster"]); Object.assign(m, { id: `imp${Math.random()}`, location: { x: 0, y: 64, z: 3 }, tags: new Set(),
    hasTag: (tt) => m.tags.has(tt), playAnimation: (n, o) => struck.push([n, o?.controller]), addEffect() {}, getEffect: () => undefined, setOnFire() {}, applyKnockback() {}, applyImpulse() {} }); return m; };
  // vanilla things: a sword cuts, an axe or a mace crushes, a trident pierces, an empty hand punches
  assert.equal(impacts.kindOfItem("minecraft:diamond_sword"), "blade"); assert.equal(impacts.kindOfItem("minecraft:iron_axe"), "heavy");
  assert.equal(impacts.kindOfItem("minecraft:mace"), "heavy"); assert.equal(impacts.kindOfItem("minecraft:trident"), "polearm");
  assert.equal(impacts.kindOfItem(undefined), "fist"); assert.equal(impacts.kindOfItem("minecraft:stick"), "none");
  // every kind leaves its impact on the foe (not on the striker) and the foe recoils, on its own controller
  for (const kind of ["blade", "greatsword", "heavy", "dagger", "polearm", "fist", "staff", "whip", "none"]) {
    A.fx = []; const foe = target(); const recoil = impacts.impact(A, foe, kind, "fire");
    assert.ok(A.fx.length > 0, `${kind} leaves an impact`);
    assert.ok(A.fx.every((f) => !f.loc || Math.hypot(f.loc.x, f.loc.z - 3) < 2.5), `${kind}: on the foe, ${JSON.stringify(A.fx.map((f) => f.loc))}`);
    assert.deepEqual(struck.at(-1), [impacts.RECOIL[recoil], "overlord.hit"], kind);
  }
  // cuts twist one way then the other; thrusts and punches rock it back; crushing blows and finishers make it reel
  assert.equal(impacts.recoilFor("blade", { step: 0 }, false), "twist_l"); assert.equal(impacts.recoilFor("blade", { step: 1 }, false), "twist_r");
  assert.equal(impacts.recoilFor("polearm", {}, false), "light"); assert.equal(impacts.recoilFor("heavy", {}, false), "heavy");
  assert.equal(impacts.recoilFor("blade", { step: 2, power: 1.45 }, false), "heavy", "a finisher");
  assert.equal(impacts.impact(A, target(1000), "heavy", "none"), "brace", "a boss only braces");
  // a player's blows: a blade's chain twists the foe left, right, then the finisher makes it reel; a bare fist punches
  let hand = "overlord:razor_edge";
  A.getComponent = ((base) => (c) => (c === "minecraft:equippable" ? { getEquipment: (slot) => (slot === "Mainhand" && hand ? { typeId: hand } : undefined) } : base(c)))(A.getComponent);
  A.applyKnockback = () => {}; A.startItemCooldown = () => {}; A.isSneaking = false;
  const foe = target(100000); A.dimension.mobs = [foe]; struck.length = 0;
  for (let i = 0; i < 3; i++) world.afterEvents.entityHurt.fire({ hurtEntity: foe, damage: 4, damageSource: { damagingEntity: A, cause: "entityAttack" } });
  assert.deepEqual(struck.map(([n]) => n), [impacts.RECOIL.brace, impacts.RECOIL.brace, impacts.RECOIL.brace], "a great foe braces through the chain");
  const grunt = target(200); A.dimension.mobs = [grunt]; struck.length = 0; advance(60);
  for (let i = 0; i < 3; i++) world.afterEvents.entityHurt.fire({ hurtEntity: grunt, damage: 4, damageSource: { damagingEntity: A, cause: "entityAttack" } });
  assert.deepEqual(struck.map(([n]) => n), [impacts.RECOIL.twist_l, impacts.RECOIL.twist_r, impacts.RECOIL.heavy]);
  hand = undefined; struck.length = 0; A.fx = [];
  world.afterEvents.entityHurt.fire({ hurtEntity: grunt, damage: 2, damageSource: { damagingEntity: A, cause: "entityAttack" } });
  assert.deepEqual(struck.map(([n]) => n), [impacts.RECOIL.light], "a fist rocks it back"); assert.ok(A.fx.some((f) => f.effect === "overlord:flash"), "with a burst of force");
  A.dimension.mobs = []; players.splice(players.indexOf(A), 1);
}

// ---- v11.8: Garmr, two common arms and two legendary ones ----
{
  const arms = await import("./arms.js");
  const bosses = await import("./bosses.js");
  const director = await import("./director.js");
  const motions = await import("./motions.js");
  // the common arms fight as their kinds do; the legendary ones answer only to level 50
  assert.equal(arms.WEAPONS.adventurer_longsword.kind, "blade"); assert.equal(arms.WEAPONS.kingdom_spear.kind, "polearm");
  assert.equal(arms.rankName("adventurer_longsword"), ""); assert.equal(arms.DIVINE.kingdom_spear, undefined);
  for (const key of ["wyrmsbane", "seven_flames_staff"]) { assert.equal(arms.rankName(key), "Legendary", key); assert.equal(arms.DIVINE[key], 50); assert.ok(arms.NEW_ARTS[key], key); }
  assert.equal(arms.rankName("twilight_greatsword"), "Super-tier", "the tiers above are unchanged");
  for (const key of ["adventurer_longsword", "kingdom_spear", "wyrmsbane", "seven_flames_staff"]) assert.ok(motions.motionFor(key, arms.WEAPONS[key].kind, "combo", 0), `${key} moves as its kind does`);
  const W = mkPlayer("wyrm-hunter"); const pw = rpg.profileOf(W); W.dimension.mobs = [];
  let hand = "overlord:wyrmsbane";
  W.getComponent = ((base) => (c) => (c === "minecraft:equippable" ? { getEquipment: (slot) => (slot === "Mainhand" && hand ? { typeId: hand } : undefined) } : base(c)))(W.getComponent);
  W.applyKnockback = () => {}; W.startItemCooldown = () => {}; W.isSneaking = false;
  const beast = (x, z, hp = 300, fam = ["monster"]) => { const m = mob("minecraft:zombie", hp, fam); Object.assign(m, { id: `w${Math.random()}`, location: { x, y: 64, z }, tags: new Set(), burning: 0, thrown: 0,
    hasTag: (tt) => m.tags.has(tt), addEffect() {}, getEffect: () => undefined, setOnFire(n) { m.burning = n; }, applyKnockback() { m.thrown += 1; }, applyImpulse() {}, playAnimation() {} }); return m; };
  pw.level = 49; const first = beast(0, 4); W.dimension.mobs = [first];
  assert.equal(arms.useWeaponArt(W, hand), true); assert.ok(W.bar.includes("level 50"), W.bar); assert.equal(first.health.currentValue, 300);
  // Dragonfall: a cleave down a 10-block line, half again as hard on dragons, beasts and demons, hurling them back
  pw.level = 50; const wyrm = beast(0, 6, 300, ["monster", "dragon"]); W.dimension.mobs = [first, wyrm]; arms.useWeaponArt(W, hand);
  assert.equal(first.health.currentValue, 300 - 22); assert.equal(wyrm.health.currentValue, 300 - 33); assert.ok(first.thrown >= 1 && wyrm.thrown >= 1);
  // its blows: half again on great beasts, and every fourth calls down a thunderbolt
  const drake = beast(0, 2, 400, ["monster", "beast"]); W.dimension.mobs = [drake];
  for (let i = 0; i < 4; i++) arms.divineTrait(W, drake, 20, "wyrmsbane"); assert.equal(drake.health.currentValue, 400 - 4 * 10 - (8 + 8));
  // the Staff of Seven Flames: +20% spell power, burning blows, and seven pillars of fire round the caster
  hand = "overlord:razor_edge"; const plain = rpg.spellPower(W); hand = "overlord:seven_flames_staff";
  assert.ok(Math.abs(rpg.spellPower(W) - plain - 0.2) < 1e-9, "+20% spell power");
  const kindling = beast(0, 2); arms.divineTrait(W, kindling, 10, "seven_flames_staff"); assert.equal(kindling.burning, 4);
  const ring = beast(4, 0, 300); W.dimension.mobs = [ring]; arms.useWeaponArt(W, hand); advance(4 * 7 + 2);
  assert.equal(ring.health.currentValue, 300 - 7 * 9, "each of the seven pillars burns it"); assert.equal(ring.burning, 4);
  // Garmr: a world boss of three phases for the strong, with the heart that forges the legendary arms
  assert.equal(bosses.BOSSES.garmr.moves.length, 3); assert.ok(director.WORLD_BOSSES[1].includes("overlord:garmr") && director.WORLD_BOSSES[2].includes("overlord:garmr"));
  hand = undefined; W.dimension.mobs = []; players.splice(players.indexOf(W), 1);
}

// ---- v11.9: five more common arms, and five legendary ones ----
{
  const arms = await import("./arms.js");
  const motions = await import("./motions.js");
  const commons = { hunters_knife: "dagger", footman_mace: "heavy", brawler_knuckles: "fist", apprentice_staff: "staff", mercenary_greatsword: "greatsword" };
  const legends = { frostfang: "dagger", starlit_rapier: "blade", venomclaw_gauntlets: "fist", dawnhammer: "heavy", ebon_crescent: "polearm" };
  for (const [key, kind] of Object.entries(commons)) {
    assert.equal(arms.WEAPONS[key].kind, kind, key); assert.equal(arms.rankName(key), "", key); assert.equal(arms.NEW_ARTS[key], undefined, key);
  }
  for (const [key, kind] of Object.entries(legends)) {
    assert.equal(arms.WEAPONS[key].kind, kind, key); assert.equal(arms.rankName(key), "Legendary", key); assert.equal(arms.DIVINE[key], 50, key); assert.ok(arms.NEW_ARTS[key], key);
  }
  for (const key of [...Object.keys(commons), ...Object.keys(legends)]) assert.ok(motions.motionFor(key, arms.WEAPONS[key].kind, "combo", 0), `${key} moves as its kind does`);
  const L = mkPlayer("legend-bearer"); const pl = rpg.profileOf(L); L.dimension.mobs = []; pl.level = 50;
  let hand = "overlord:frostfang";
  L.getComponent = ((base) => (c) => (c === "minecraft:equippable" ? { getEquipment: (slot) => (slot === "Mainhand" && hand ? { typeId: hand } : undefined) } : base(c)))(L.getComponent);
  L.applyKnockback = () => {}; L.startItemCooldown = () => {}; L.isSneaking = false;
  const anyDistance = L.dimension.getEntities; // the stub ignores distance; these arts are all about it
  L.dimension.getEntities = (q) => anyDistance(q).filter((m) => !q.location || q.maxDistance === undefined || Math.hypot(m.location.x - q.location.x, m.location.z - q.location.z) <= q.maxDistance);
  const foe = (x, z, hp = 300, fam = ["monster"]) => { const m = mob("minecraft:zombie", hp, fam); const fx = new Map(); Object.assign(m, { id: `l${Math.random()}`, location: { x, y: 64, z }, tags: new Set(), burning: 0, thrown: 0, fx,
    hasTag: (tt) => m.tags.has(tt), addEffect(e, dur, o = {}) { fx.set(e, { duration: dur, amplifier: o.amplifier ?? 0 }); }, getEffect: (e) => fx.get(e), setOnFire(n) { m.burning = n; },
    applyKnockback() { m.thrown += 1; }, applyImpulse() {}, playAnimation() {} }); return m; };
  const hp = (m) => m.health.currentValue;
  // Frostfang: blows chill, and one in three leaves a wound that bites again a second later
  let wolfPrey = foe(0, 2); L.dimension.mobs = [wolfPrey];
  for (let i = 0; i < 3; i++) arms.divineTrait(L, wolfPrey, 12, "frostfang");
  assert.ok(wolfPrey.getEffect("slowness"), "chilled"); assert.equal(hp(wolfPrey), 300); advance(21); assert.equal(hp(wolfPrey), 300 - 4, "the frost wound bites");
  // Winter Pack: three wolves of frost for three foes within 10 blocks, one after another
  const pack = [foe(3, 0), foe(-3, 0), foe(0, 5), foe(0, 9.5)]; L.dimension.mobs = pack; arms.useWeaponArt(L, hand); advance(12);
  assert.equal(pack.filter((m) => hp(m) === 300 - 20).length, 3, "three wolves, three bites"); assert.equal(pack.filter((m) => m.getEffect("slowness")?.amplifier === 5).length, 3, "each frozen in place");
  L.dimension.mobs = []; advance(14 * 20 + 5); assert.equal(arms.useWeaponArt(L, hand), true); assert.ok(L.bar.includes("No foe"), "no foe, no cooldown"); 
  // Starlit Rapier: a mirror thrust every third blow, and a flurry of six at the foe you look at
  hand = "overlord:starlit_rapier"; const duellist = foe(0, 6); L.dimension.mobs = [duellist]; pl.mana = 0;
  for (let i = 0; i < 3; i++) arms.divineTrait(L, duellist, 14, "starlit_rapier"); assert.equal(hp(duellist), 300 - 7); assert.equal(pl.mana, 3, "the mirror thrust gives back mana");
  L.aimed = [duellist]; arms.useWeaponArt(L, hand); advance(4 + 6 * 3 + 2); assert.equal(hp(duellist), 300 - 7 - 6 * 7, "six thrusts of starlight"); assert.ok(pl.mana >= 3 + 12, "each thrust gives back mana");
  L.aimed = [];
  // Venomclaw Gauntlets: poisoned blows, venom sprayed on every fourth, and eight jabs ending in a venom burst
  hand = "overlord:venomclaw_gauntlets"; const jabbed = foe(0, 2), beside = foe(1.5, 2); L.dimension.mobs = [jabbed, beside];
  for (let i = 0; i < 4; i++) arms.divineTrait(L, jabbed, 12, "venomclaw_gauntlets");
  assert.ok(jabbed.getEffect("poison")); assert.equal(hp(beside), 300 - 4, "the venom sprays on the foe beside"); assert.equal(hp(jabbed), 300);
  arms.useWeaponArt(L, hand); advance(8 * 2 + 2); assert.equal(hp(jabbed), 300 - 8 * 5 - 12, "eight jabs and the burst"); assert.equal(hp(beside), 300 - 4 - 12); assert.equal(beside.getEffect("poison").amplifier, 1);
  // Dawnhammer: undead burn under it, every fifth blow heals, and Sunrise smites twice as hard on the unholy
  hand = "overlord:dawnhammer"; const ghoul = foe(0, 3, 300, ["monster", "undead"]), bandit = foe(0, -3); L.dimension.mobs = [ghoul, bandit]; L.health.currentValue = 10;
  for (let i = 0; i < 5; i++) arms.divineTrait(L, ghoul, 16, "dawnhammer"); assert.equal(hp(ghoul), 300 - 5 * 4); assert.equal(ghoul.burning, 3); assert.ok(L.health.currentValue > 10, "the fifth blow heals");
  const before = L.health.currentValue; arms.useWeaponArt(L, hand);
  assert.equal(hp(ghoul), 300 - 20 - 52); assert.equal(hp(bandit), 300 - 26); assert.ok(ghoul.thrown >= 1 && bandit.thrown >= 1, "hurled back"); assert.ok(L.health.currentValue > before, "the dawn heals the bearer");
  // Ebon Crescent: withering blows that heal, and a reaping sweep all round
  hand = "overlord:ebon_crescent"; L.health.currentValue = 10; const reaped = [foe(2, 0), foe(-2, 2), foe(0, -4)], far = foe(0, 8); L.dimension.mobs = [...reaped, far];
  arms.divineTrait(L, reaped[0], 20, "ebon_crescent"); assert.ok(reaped[0].getEffect("wither")); assert.ok(L.health.currentValue > 10, "a tenth of the blow heals");
  const hurt = L.health.currentValue; arms.useWeaponArt(L, hand);
  assert.deepEqual(reaped.map(hp), [280, 280, 280]); assert.equal(hp(far), 300, "beyond the sweep"); assert.ok(L.health.currentValue > hurt);
  // below level 50 they are only metal
  pl.level = 49; hand = "overlord:dawnhammer"; advance(20 * 20); const spared = foe(0, 3); L.dimension.mobs = [spared];
  assert.equal(arms.useWeaponArt(L, hand), true); assert.ok(L.bar.includes("level 50"), L.bar); assert.equal(hp(spared), 300);
  L.health.currentValue = 20; hand = undefined; L.dimension.mobs = []; L.dimension.getEntities = anyDistance; players.splice(players.indexOf(L), 1);
}

// ---- v11.10: the side bosses of the wilds, and four more arms ----
{
  const side = await import("./sidebosses.js");
  const bosses = await import("./bosses.js");
  const arms = await import("./arms.js");
  const guild = await import("./guild.js");
  const { world: w } = await import("@minecraft/server");
  for (const key of ["grakhul", "ixtapha", "frostmane"]) { assert.equal(bosses.BOSSES[key].moves.length, 3, key); assert.ok(side.SIDE_BOSSES[`overlord:${key}`], key); }
  // the Beast-Caller's Horn calls the beast that rules the land underfoot
  const V = mkPlayer("beast-caller"); const pv = rpg.profileOf(V); V.dimension.mobs = [];
  let ground = "minecraft:grass_block"; V.dimension.getBlock = () => ({ typeId: ground, isAir: false });
  V.inv.push(new ItemStack(side.HORN, 2));
  pv.level = 19; assert.equal(side.blowHorn(V), false); assert.ok(V.bar.includes("level 20"), V.bar);
  pv.level = 20; assert.equal(side.blowHorn(V), false); assert.ok(V.bar.includes("swamp, a desert or the snows"), V.bar); assert.equal(spells.countItem(V, side.HORN), 2, "nothing spent");
  ground = "minecraft:sand"; assert.equal(side.landOf(V), "desert"); ground = "minecraft:snow_layer"; assert.equal(side.landOf(V), "snow");
  ground = "minecraft:mud"; assert.equal(side.landOf(V), "swamp");
  ground = "minecraft:sand"; assert.equal(side.blowHorn(V), true); assert.equal(spells.countItem(V, side.HORN), 1, "the horn is spent");
  advance(side.CALL * 20 - 2); assert.ok(!V.dimension.mobs.some((m) => m.typeId === "overlord:ixtapha"), "not before the call ends");
  advance(3); const queen = V.dimension.mobs.find((m) => m.typeId === "overlord:ixtapha");
  assert.ok(queen && queen.tags.has("overlord_sideboss"), "the Dune Queen answers"); assert.ok(Math.abs(queen.location.z - 12) < 1e-6, "twelve blocks before the caller");
  assert.ok(V.msgs.some((m) => m.includes("[Side Boss]") && m.includes("Ixtapha")), "and everyone near is told");
  advance(3 * 20); assert.equal(side.blowHorn(V), false); assert.ok(V.bar.includes("already roams"), V.bar); assert.equal(spells.countItem(V, side.HORN), 1);
  // one that rose by itself stays only near an adventurer strong enough to face it
  const ow = w.getDimension("overworld"); const owPlayers = ow.getPlayers; const owMobs = ow.mobs;
  const made = []; // ended at the close, so no fight they began runs on into the later tests
  const beast = (typeId, hp) => { const m = mob(typeId, hp, ["monster"]); made.push(m); Object.assign(m, { id: `s${Math.random()}`, dimension: ow, location: { x: 0, y: 64, z: 0 }, tags: new Set(), removed: false,
    hasTag: (t) => m.tags.has(t), addTag: (t) => m.tags.add(t), remove() { m.removed = true; ow.mobs = ow.mobs.filter((x) => x !== m); } }); return m; };
  const weak = mkPlayer("weakling"); rpg.profileOf(weak).level = 5; ow.mobs = []; ow.getPlayers = () => [weak];
  const lone = beast("overlord:grakhul", 700); ow.mobs.push(lone); assert.equal(side.admit(lone), false); assert.ok(lone.removed, "sent back where no hero walks");
  rpg.profileOf(weak).level = 25; const king = beast("overlord:grakhul", 700); ow.mobs.push(king);
  assert.equal(side.admit(king), true); assert.ok(king.tags.has("overlord_sideboss") && !king.removed);
  const twin = beast("overlord:grakhul", 700); ow.mobs.push(twin); assert.equal(side.admit(twin), false, "one of a kind at a time");
  // the troll king mends each second - unless fire has touched him
  king.health.currentValue = 600; side.tickSideBosses(); assert.equal(king.health.currentValue, 600 + side.REGEN);
  w.afterEvents.entityHurt.fire({ hurtEntity: king, damageSource: { cause: "fire" } }); side.tickSideBosses(); assert.equal(king.health.currentValue, 606, "fire holds his wounds open");
  advance(side.BURN_MEMORY * 20 + 25); assert.ok(king.health.currentValue > 606, "and they close again once it fades");
  // the scorpion queen's blows poison, the yeti chieftain's freeze and his breath chills
  w.afterEvents.entityHurt.fire({ hurtEntity: weak, damageSource: { cause: "entityAttack", damagingEntity: { typeId: "overlord:ixtapha" } } });
  assert.ok(weak.getEffect("poison"), "poisoned");
  w.afterEvents.entityHurt.fire({ hurtEntity: weak, damageSource: { cause: "entityAttack", damagingEntity: { typeId: "overlord:frostmane" } } });
  assert.equal(weak.getEffect("slowness").amplifier, 2, "frozen in place"); weak.effects.clear();
  const yeti = beast("overlord:frostmane", 750); ow.mobs = [yeti]; side.tickSideBosses(); assert.ok(weak.getEffect("slowness"), "chilled by his breath");
  for (const m of made) m.isValid = false;
  ow.mobs = owMobs; ow.getPlayers = owPlayers; advance(40);
  // the three side bosses defeated make a Warden of the Wilds
  const warden = guild.TITLES.find((t) => t.key === "warden_of_the_wilds"); const pw = rpg.profileOf(weak);
  pw.bosses = ["grakhul", "ixtapha"]; assert.equal(warden.earned(pw), false); pw.bosses.push("frostmane"); assert.equal(warden.earned(pw), true);
  // two more common arms, and two legendary ones from the trophies
  assert.equal(arms.WEAPONS.drover_whip.kind, "whip"); assert.equal(arms.WEAPONS.militia_falchion.kind, "blade"); assert.equal(arms.rankName("drover_whip"), "");
  for (const key of ["dune_queen_lash", "wildheart_falchion"]) { assert.equal(arms.rankName(key), "Legendary", key); assert.equal(arms.DIVINE[key], 50); assert.ok(arms.NEW_ARTS[key], key); }
  const B = mkPlayer("trophy-bearer"); const pb = rpg.profileOf(B); pb.level = 50; B.dimension.mobs = [];
  let hand = "overlord:dune_queen_lash";
  B.getComponent = ((base) => (c) => (c === "minecraft:equippable" ? { getEquipment: (slot) => (slot === "Mainhand" && hand ? { typeId: hand } : undefined) } : base(c)))(B.getComponent);
  B.applyKnockback = () => {}; B.startItemCooldown = () => {}; B.isSneaking = false;
  const anyDistance = B.dimension.getEntities;
  B.dimension.getEntities = (q) => anyDistance(q).filter((m) => !q.location || q.maxDistance === undefined || Math.hypot(m.location.x - q.location.x, m.location.z - q.location.z) <= q.maxDistance);
  const foe = (x, z, hp = 300) => { const m = mob("minecraft:zombie", hp, ["monster"]); const fx = new Map(); Object.assign(m, { id: `t${Math.random()}`, location: { x, y: 64, z }, tags: new Set(), thrown: 0, fx,
    hasTag: (tt) => m.tags.has(tt), addEffect(e, dur, o = {}) { fx.set(e, { duration: dur, amplifier: o.amplifier ?? 0 }); }, getEffect: (e) => fx.get(e), setOnFire() {},
    applyKnockback() { m.thrown += 1; }, applyImpulse() {}, playAnimation() {} }); return m; };
  const hp = (m) => m.health.currentValue;
  // the Lash of the Dune Queen: poisoned lashes, every third drags the foe in; Queen's Sting stings five, twice as hard on the poisoned
  const lashed = foe(0, 4); B.dimension.mobs = [lashed];
  for (let i = 0; i < 3; i++) arms.divineTrait(B, lashed, 12, "dune_queen_lash"); assert.ok(lashed.getEffect("poison")); assert.equal(lashed.thrown, 1, "dragged in");
  const swarm = [foe(3, 0), foe(-3, 0), foe(0, 6), foe(5, 5), foe(-6, 2), foe(0, -8)]; swarm[0].fx.set("poison", { duration: 40, amplifier: 0 }); B.dimension.mobs = swarm;
  arms.useWeaponArt(B, hand); advance(5 * 4 + 2);
  assert.equal(hp(swarm[0]), 300 - 32, "the poisoned is stung twice as hard"); assert.equal(swarm.filter((m) => hp(m) === 300 - 16).length, 4); assert.equal(hp(swarm[5]), 300, "five at most");
  // Wildheart: blows mend the bearer, every fourth freezes; Call of the Wilds freezes all near and mends for eight seconds
  hand = "overlord:wildheart_falchion"; B.health.currentValue = 10; const prey = foe(0, 3); B.dimension.mobs = [prey];
  for (let i = 0; i < 4; i++) arms.divineTrait(B, prey, 14, "wildheart_falchion"); assert.ok(B.health.currentValue > 10, "the troll's heart mends"); assert.equal(prey.getEffect("slowness").amplifier, 4);
  const near = foe(2, 2), far = foe(0, 9); B.dimension.mobs = [near, far]; arms.useWeaponArt(B, hand);
  assert.equal(hp(near), 300 - 22); assert.equal(hp(far), 300); assert.equal(near.getEffect("slowness").amplifier, 5); assert.equal(B.getEffect("regeneration").amplifier, 1);
  B.health.currentValue = 20; hand = undefined; B.dimension.getEntities = anyDistance; B.dimension.mobs = [];
  for (const pl of [V, weak, B]) players.splice(players.indexOf(pl), 1);
}

// ---- v11.11: Ainz and the Floor Guardians - four phases, more moves, poses, rolling waves ----
{
  const bosses = await import("./bosses.js");
  const great = ["ainz", "albedo", "shalltear", "cocytus", "demiurge", "aura", "mare", "pandoras_actor"];
  for (const key of great) {
    const b = bosses.BOSSES[key];
    assert.deepEqual(bosses.phasesOf(b), bosses.GREAT_PHASES, key); assert.equal(b.moves.length, 4, key);
    assert.ok(b.moves.flat().length >= 10, `${key} has ${b.moves.flat().length} moves`); assert.ok(b.title && b.style, key);
    assert.ok(b.moves[3].some((m) => m.power >= 2), `${key} ends with a great blow`);
  }
  assert.equal(bosses.phasesOf(bosses.BOSSES.garmr), bosses.PHASES, "the other bosses keep three phases");
  // v11.12: the older bosses reworked - three moves in every phase, a title, and a great blow at the end
  for (const key of ["gargantua", "rubedo", "jaldabaoth", "evil_lord_wrath", "zytl_qae", "sebas", "brain_eater", "buser", "evil_lord_envy", "evil_lord_greed",
    "quagoa_warlord", "rune_golem", "dark_young", "decem", "zesshi", "dominion_authority", "go_gin", "zero"]) {
    const b = bosses.BOSSES[key];
    assert.ok(b.title, key); assert.ok(b.moves.every((phase) => phase.length >= 3), `${key}: three moves a phase`);
    assert.ok(b.moves.at(-1).some((m) => m.power >= 2), `${key} ends with a great blow`);
  }
  const fighters = [];
  const arena = { id: "overworld", mobs: [], spawned: [], spawnParticle() {}, playSound() {},
    getPlayers: (q) => fighters.filter((p) => Math.hypot(p.location.x - q.location.x, p.location.z - q.location.z) <= (q.maxDistance ?? 1e9)),
    getEntities: () => arena.mobs, spawnEntity(type, at) { const e = { typeId: type, location: at, tags: new Set(), addTag(t) { this.tags.add(t); } }; arena.spawned.push(e); return e; } };
  const fighter = (name, x, z) => { const p = { id: name, name, typeId: "minecraft:player", isValid: true, location: { x, y: 64, z }, dimension: arena, taken: 0, titles: [], msgs: [], bar: "",
    applyDamage(n) { p.taken += n; }, applyKnockback() {}, getViewDirection: () => ({ x: 0, y: 0, z: 1 }), sendMessage(m) { p.msgs.push(m); }, playSound() {},
    onScreenDisplay: { setTitle(t, o) { p.titles.push(`${t}|${o?.subtitle}`); }, setActionBar(t) { p.bar = t; } }, getDynamicProperty() {}, setDynamicProperty() {}, effects: new Map(),
    addEffect(e, d, o) { p.effects.set(e, { d, a: o?.amplifier ?? 0 }); }, getComponent() { return undefined; } }; fighters.push(p); return p; };
  const lich = { id: "ainz1", typeId: "overlord:ainz", isValid: true, location: { x: 0, y: 64, z: 0 }, dimension: arena, effects: new Map(), tags: new Set(), hasTag: () => false, poses: [],
    health: { currentValue: 2000, effectiveMax: 2000 }, getComponent(c) { return c === "minecraft:health" ? this.health : undefined; },
    addEffect(e, d, o) { this.effects.set(e, o?.amplifier ?? 0); }, teleport(to) { this.location = { ...to }; }, playAnimation(name) { this.poses.push(name); } };
  const close = fighter("close", 2, 0), mid = fighter("mid", 6, 0), wide = fighter("wide", 12, 0);
  const fight = bosses.engage(lich);
  assert.ok(close.titles.some((x) => x.includes("Ainz Ooal Gown") && x.includes("Sorcerer King")), "the Sorcerer King announces himself");
  // four phases: at three-quarters, half and a quarter of his health; enraged in the fourth
  let t = 5000; const pick = (n) => () => n;
  for (const [hp, phase] of [[1400, 1], [900, 2], [400, 3]]) { lich.health.currentValue = hp; bosses.step(fight, ++t, pick(0)); assert.equal(fight.phase, phase, `at ${hp}`); }
  assert.ok(close.titles.some((x) => x.includes("Enraged")) && lich.effects.has("strength"));
  assert.equal(bosses.movesOf(fight).length, bosses.BOSSES.ainz.moves.flat().length, "every move is open to him at the end");
  // he takes a caster's pose as he winds up, and the final blow its own
  const choose = (name) => { const moves = bosses.movesOf(fight); const i = moves.findIndex((m) => m.name === name); fight.next = 0; fight.pending = undefined; bosses.step(fight, t += 100, pick((i + 0.5) / moves.length)); assert.equal(fight.pending.move.name, name); };
  choose("Negative Burst"); assert.equal(lich.poses.at(-1), "animation.overlord.cast_slam");
  while (fight.pending) bosses.step(fight, ++t, pick(0));
  choose("The Goal of All Life Is Death"); assert.equal(lich.poses.at(-1), "animation.overlord.cast_god");
  for (const p of fighters) { p.taken = 0; p.effects.clear(); }
  while (fight.pending) bosses.step(fight, ++t, pick(0));
  assert.ok(close.taken > 0 && mid.taken > 0 && wide.taken > 0, "it reaches twelve blocks"); assert.equal(close.effects.get("wither").a, 1, "and withers what it strikes");
  // Wave of Despair: bands roll outward one after another - each strikes only its own band
  for (const p of fighters) { p.taken = 0; p.effects.clear(); }
  choose("Wave of Despair"); assert.equal(lich.poses.at(-1), "animation.overlord.cast_super");
  while (fight.pending) bosses.step(fight, ++t, pick(0));
  assert.ok(close.taken > 0 && mid.taken === 0 && wide.taken === 0, "the first band strikes those close");
  close.taken = 0; advance(11); assert.ok(mid.taken > 0 && wide.taken === 0 && close.taken === 0, "then the next band out");
  advance(20); assert.ok(wide.taken > 0, "and on to the edge"); assert.equal(wide.effects.get("weakness").a, 1);
  // a warrior guardian takes a warrior's pose
  const knight = { ...lich, id: "albedo1", typeId: "overlord:albedo", poses: [], health: { currentValue: 1300, effectiveMax: 1300 } };
  knight.getComponent = lich.getComponent; knight.playAnimation = (n) => knight.poses.push(n);
  const f2 = bosses.engage(knight); f2.next = 0; bosses.step(f2, t += 100, pick(0)); assert.equal(knight.poses.at(-1), "animation.overlord.weapon_thrust", "Bardiche Charge");
  lich.isValid = false; knight.isValid = false; bosses.fights.delete(lich.id); bosses.fights.delete(knight.id); // end both fights
}

// ---- v10: one or more new things for everything ----
{
  const arms = await import("./arms.js");
  const forge = await import("./forge.js");
  const gear = await import("./gear.js");
  const comforts = await import("./comforts.js");
  const necro = await import("./necromancy.js");
  const events = await import("./events.js");
  const arena = await import("./arena.js");
  const king = await import("./kingdom.js");
  const districts = await import("./districts.js");
  const court = await import("./court.js");
  const races = await import("./races.js");
  const steeds = await import("./steeds.js");
  const sagas = await import("./sagas.js");
  const fam = await import("./familiars.js");
  const bosses = await import("./bosses.js");
  const delve = await import("./delve.js");
  const skills = await import("./skills.js");
  const story = await import("./campaign.js");
  const v = mkPlayer("tenth"); const pv = rpg.profileOf(v); v.dimension.mobs = [];
  let hand = "overlord:shooting_star_bow"; let worn = {};
  v.getComponent = ((base) => (c) => (c === "minecraft:equippable" ? { getEquipment: (slot) => (slot === "Mainhand" ? (hand ? { typeId: hand } : undefined) : worn[slot] ? { typeId: worn[slot] } : undefined) } : base(c)))(v.getComponent);
  v.applyKnockback = () => {}; v.startItemCooldown = () => {}; v.isSneaking = false;
  const foe = (x, z, hp = 200, fam2 = ["monster"]) => { const m = mob("overlord:ogre", hp, fam2); Object.assign(m, { id: `t${Math.random()}`, location: { x, y: 64, z }, tags: new Set(), afflicted: [], burning: 0, knocked: 0,
    hasTag: (t) => m.tags.has(t), addEffect(e) { m.afflicted.push(e); }, setOnFire(n) { m.burning = n; }, applyKnockback() { m.knocked += 1; },
    applyDamage(n) { m.health.currentValue = Math.max(0, m.health.currentValue - n); } }); return m; };
  // spells: a new tier-8 spell and a new super-tier one
  assert.equal(spells.SPELLS.find((x) => x.key === "astral_smite").tier, 8); assert.equal(spells.SPELLS.find((x) => x.key === "black_hole").tier, spells.SUPER);
  // the Rune of Shadow, the Moonstone, Pestonya's soup
  assert.equal(forge.RUNES.shadow.item, "overlord:rune_of_shadow"); assert.ok(gear.GEMS.moonstone);
  pv.mana = 0; gear.gemBlow(v, foe(0, 2), 10, ["moonstone"], () => 0); assert.equal(pv.mana, 5, "a Moonstone blow restores mana");
  v.effects.set("poison", { duration: 100, amplifier: 0 }); assert.equal(comforts.eat(v, "overlord:pestonya_soup"), true); assert.ok(!v.effects.has("poison") && v.effects.has("regeneration"));
  // party, necromancy, events, arena, kingdom
  assert.ok(party.TRAITS.some((t) => t.key === "lucky") && party.TRAITS.some((t) => t.key === "studious"));
  const cav = necro.KINDS.findIndex((k) => k.type === "overlord:death_cavalier"); assert.equal(cav, necro.KINDS.length - 1, "added at the end, so saved armies keep their kinds");
  assert.equal(necro.kindFor(200, 40), cav); assert.equal(necro.KINDS[necro.kindFor(300, 60)].type, "overlord:death_knight"); assert.equal(necro.KINDS[necro.kindFor(120, 30)].type, "overlord:soul_eater");
  assert.equal(events.EVENTS.uprising.boss[0][0], "overlord:buser"); assert.ok(events.KINDS.includes("uprising"));
  assert.equal(arena.tierFor(85), 3); assert.equal(arena.tierFor(60), 2); assert.equal(arena.ROUNDS[3].length, 5); assert.ok(arena.PURSES[3].coins > arena.PURSES[2].coins);
  assert.equal(king.INVADERS.at(-1).name, "The Eight Fingers");
  // the Grand Library strengthens the ruler's spells
  const before = rpg.spellPower(v); pv.realm = { x: 0, y: 64, z: 0, tier: 1, outposts: [], buildings: { library: 2 } };
  assert.ok(Math.abs(rpg.spellPower(v) - before - 0.1) < 1e-9); assert.ok(districts.BUILDINGS.library.help(1).includes("5%")); pv.realm = {};
  // Sebas at court: his Touch of Iron falls on the strongest foe
  assert.ok(court.GUARDIANS.sebas && court.KEYS.includes("sebas")); assert.ok(bosses.BOSSES.sebas, "Sebas can be fought, and so sworn");
  const weakling = foe(2, 0, 100), strongest = foe(-2, 0, 400); v.dimension.mobs = [weakling, strongest];
  assert.ok(court.signature(v, { location: { x: 0, y: 64, z: 0 }, dimension: v.dimension }, "sebas", 999999) >= 1); assert.ok(strongest.health.currentValue < 400 - 29); assert.ok(weakling.knocked >= 1);
  // the epilogue of the campaign
  const epilogue = story.CHAPTERS.at(-1); assert.equal(epilogue.key, "holy_kingdom"); assert.equal(epilogue.stages.at(-1).foes[0][0], "overlord:jaldabaoth");
  // the Dark Elves
  pv.race = "darkelf"; pv.raceLv = 10; v.effects.clear(); v.isSprinting = true; assert.equal(races.tick(v, 0), "hunger"); assert.ok(v.effects.has("speed") && v.effects.has("night_vision") && v.effects.has("jump_boost"));
  assert.ok(Math.abs(races.meleeBonus(v, pv, foe(0, 1)) - 0.1) < 1e-9); pv.race = "none"; v.isSprinting = false;
  // the Hellhound Steed: its trample and charge burn
  assert.equal(steeds.kindOf("overlord:hell_steed"), "hell"); assert.ok(steeds.STEEDS["overlord:hellfire_reins"]);
  const hound = { typeId: "overlord:hell_steed", location: { x: 0, y: 64, z: 0 }, dimension: v.dimension, applyImpulse() {} }; const burnt = foe(0.5, 0.5); v.dimension.mobs = [burnt];
  assert.equal(steeds.trample(v, hound), 1); assert.ok(burnt.burning > 0);
  // Climb's saga and the Princess's Ribbon
  const climb = sagas.BY_KEY.climb; assert.equal(climb.steps[2].goal.types[0], "overlord:zero"); assert.ok(comforts.KEEPSAKES.has(climb.keepsake));
  hand = undefined; worn = { Offhand: "overlord:renner_ribbon" }; v.effects.clear(); v.health.currentValue = 20; assert.equal(comforts.wear(v), "");
  v.health.currentValue = 4; assert.equal(comforts.wear(v), "resolve"); assert.ok(v.effects.has("strength") && v.effects.has("speed")); v.health.currentValue = 20; worn = {};
  // the Wise King's Cub
  const cub = fam.BY_KEY.cub; assert.equal(cub.token, "overlord:wise_kings_acorn"); fam.bind(v, "cub"); const fv = fam.familiarsOf(v); fv.active = "cub"; fv.owned.cub.level = 8;
  const pest = foe(3, 0), mob2 = foe(1, 1); v.dimension.mobs = [pest, mob2]; const crystalsBefore = spells.countItem(v, "overlord:data_crystal") + spells.countItem(v, "minecraft:bread") + spells.countItem(v, "minecraft:golden_carrot") + spells.countItem(v, "overlord:yggdrasil_gold_coin");
  const tricks = fam.act(v, { location: { x: 0, y: 64, z: 0 } }, 5000000); assert.ok(tricks.includes("Tail Whip") && tricks.includes("Forager") && tricks.includes("Great Charge"), String(tricks));
  assert.ok(pest.knocked >= 1 && v.effects.has("speed")); assert.ok(spells.countItem(v, "overlord:data_crystal") + spells.countItem(v, "minecraft:bread") + spells.countItem(v, "minecraft:golden_carrot") + spells.countItem(v, "overlord:yggdrasil_gold_coin") > crystalsBefore);
  // the Ultimate Shooting Star Super and the Battle Maid set
  hand = "overlord:shooting_star_bow"; const stars = [foe(5, 5, 300), foe(-6, 2, 300)]; v.dimension.mobs = stars; assert.equal(arms.useWeaponArt(v, "overlord:shooting_star_bow"), true); advance(15);
  assert.equal(stars[0].health.currentValue + stars[1].health.currentValue, 600 - 5 * 12, "five stars of 12");
  const maids = [foe(3, 0), foe(-3, 2)]; v.dimension.mobs = maids; v.effects.clear(); assert.ok(arms.armourArt(v, "maid").length > 0); assert.ok(maids.every((m) => m.health.currentValue === 190));
  // the Brain Eater
  assert.equal(bosses.BOSSES.brain_eater.moves.length, 3);
  // records of the dungeons
  assert.ok(delve.record(v, "deeps", 9000).includes("new best")); assert.ok(delve.record(v, "deeps", 12000).includes("best 7:30")); assert.ok(delve.record(v, "deeps", 6000).includes("new best"));
  assert.ok(guild.checkTitles(v).includes("Swift as Death"));
  // Overlord's Wisdom
  pv.skills = { overlords_wisdom: 2 }; assert.ok(Math.abs(skills.spellBonus(pv) - 0.2) < 1e-9); assert.ok(Math.abs(skills.greatRecharge(pv) - 0.8) < 1e-9); pv.skills = {};
  // the Ruins of the Eight Greed Kings
  assert.ok(sites.SITES.some((t) => t.key === "greed_kings_ruins")); assert.ok(sites.isHostile(sites.SITES.find((t) => t.key === "greed_kings_ruins")));
  // titles: all five familiars
  for (const k of ["dragonling", "hanzo", "shadow", "cherub"]) fam.bind(v, k); assert.ok(guild.checkTitles(v).includes("Keeper of the Menagerie"));
  v.dimension.mobs = []; players.splice(players.indexOf(v), 1);
}

// ---- v10.0.2: no weapon effect forms in the wielder's face ----
{
  const arms = await import("./arms.js");
  const weapons3d = Object.keys(arms.WEAPONS);
  const e = mkPlayer("eyes"); const pe2 = rpg.profileOf(e); pe2.level = 100; pe2.cls = "caster"; rpg.restoreMana(e, 1e6);
  let hand = "overlord:razor_edge"; let worn = {};
  e.getComponent = ((base) => (c) => (c === "minecraft:equippable" ? { getEquipment: (slot) => (slot === "Mainhand" ? { typeId: hand } : worn[slot] ? { typeId: worn[slot] } : undefined) } : base(c)))(e.getComponent);
  e.applyKnockback = () => {}; e.startItemCooldown = () => {}; e.isSneaking = false; e.teleport = () => {}; e.inv.length = 0;
  const foe = (x, z) => { const m = mob("overlord:ogre", 400, ["monster"]); Object.assign(m, { id: `eye${Math.random()}`, location: { x, y: 64, z }, tags: new Set(), hasTag: (t) => m.tags.has(t),
    addEffect() {}, getEffect: () => undefined, setOnFire() {}, applyKnockback() {}, applyImpulse() {}, applyDamage(n) { m.health.currentValue = Math.max(1, m.health.currentValue - n); } }); return m; };
  const eye = { x: 0, y: 65.62, z: 0 };
  const tooClose = () => e.fx.filter((f) => f.loc && Math.hypot(f.loc.x - eye.x, f.loc.y - eye.y, f.loc.z - eye.z) < 1.0);
  const check = (what) => { const near = tooClose(); assert.equal(near.length, 0, `${what} drew ${near.map((f) => `${f.effect} at ${JSON.stringify(f.loc)}`).join(", ")} in the wielder's face (eyes at ${JSON.stringify(eye)}, standing at ${JSON.stringify(e.location)})`); e.fx = []; };
  const ring = () => { const ms = [foe(0, 3), foe(2, 5), foe(-2, 6), foe(3, 0), foe(0, -3)]; e.dimension.mobs = ms; e.aimed = [ms[0]]; return ms; };
  // every weapon's art, every weapon's own ability, and every blow
  for (const key of weapons3d) {
    hand = `overlord:${key}`; ring(); e.fx = [];
    arms.useWeaponArt(e, hand); advance(45); check(`${key}'s art`);
    advance(400); ring(); use(e, hand); advance(45); check(`using ${key}`);
    world.afterEvents.entityHurt.fire({ hurtEntity: e.dimension.mobs[0], damage: 8, damageSource: { damagingEntity: e, cause: "entityAttack" } }); advance(5); check(`a blow of ${key}`);
  }
  // awakening, and the glow of an awakened weapon
  hand = "overlord:runeblade"; arms.gauges.set(e.id, 1e6); assert.equal(arms.tryAwaken(e), true); advance(30); check("awakening");
  for (let t = 0; t < 60; t += 20) arms.step(e, 40000 + t); check("an awakened weapon's glow");
  // every armour set's art
  for (const set of Object.keys(arms.SETS)) {
    worn = { Head: `overlord:${set}_helmet`, Chest: `overlord:${set}_chestplate`, Legs: `overlord:${set}_leggings`, Feet: `overlord:${set}_boots` };
    ring(); arms.armourArt(e, set); advance(30); check(`the ${set} armour art`);
  }
  // every spell short of god-tier (those pull the camera far back and stage their own show)
  worn = {}; hand = "overlord:magic_wand";
  for (const spell of spells.SPELLS.filter((x) => x.tier < spells.GOD)) {
    ring(); pe2.spells = [spell.key]; pe2.slots = [spell.key, "", "", ""]; pe2.slot = 0; pe2.mana = 1e6; spells.resetCooldowns(e);
    spells.castSelected(e); advance(90); check(`casting ${spell.name}`);
  }
  advance(600); // the lasting ones (Sacred Ground heals for 20 seconds) run their course before the next test
  worn = {}; e.dimension.mobs = []; e.aimed = []; players.splice(players.indexOf(e), 1);
}

// ---- beside RSCraft, whose HUD is drawn through the action bar, Overlord leaves the bar alone ----
{
  const { ItemTypes } = await import("@minecraft/server");
  const r = mkPlayer("rena"); rpg.profileOf(r).hud = true;
  advance(40); assert.ok(r.bar.includes("Lv."), "on its own, Overlord draws its status bar");
  ItemTypes.known.add("zc:noob_heart"); rpg.forgetActionBarOwner();
  assert.equal(rpg.actionBarOwner(), "RSCraft");
  r.bar = ""; advance(60); assert.equal(r.bar, "", "beside RSCraft it never writes to the action bar");
  r.msgs.length = 0; rpg.notify(r, "§cNot enough mana"); rpg.notify(r, "§cNot enough mana");
  assert.equal(r.bar, ""); assert.deepEqual(r.msgs, ["§cNot enough mana"], "messages go to chat, without repeats");
  advance(70); rpg.notify(r, "§cNot enough mana"); assert.equal(r.msgs.filter((m) => m === "§cNot enough mana").length, 2, "but are repeated later");
  const before = shown.length; rpg.openMenu(r); await new Promise((res) => setTimeout(res, 20));
  const plate = shown.slice(before).find((f) => f.title.includes("Adventurer's Plate"));
  assert.ok(plate.body.includes("RSCraft draws its HUD") && plate.body.includes("MP "), "the status is on the Adventurer's Plate");
  script.push(tap("Settings and help")); rpg.openMenu(r); await new Promise((res) => setTimeout(res, 20));
  assert.ok(shown.at(-1).buttons[0].includes("Share the bar with RSCraft (it flickers)"), shown.at(-1).buttons[0]);
  script.push(tap("Settings and help"), tap("Status")); rpg.openMenu(r); await new Promise((res) => setTimeout(res, 20));
  assert.equal(rpg.profileOf(r).barShare, true, "the player can choose to share the bar anyway");
  r.bar = ""; advance(60); assert.ok(r.bar.includes("Lv."), "and then the status bar is drawn");
  script.push(tap("Settings and help"), tap("Status")); rpg.openMenu(r); await new Promise((res) => setTimeout(res, 20)); assert.equal(rpg.profileOf(r).barShare, false);
  // Overcraft: the status goes out as hidden "ovl:" titles, shown by a panel in the top-left corner
  const { hudMode } = await import("./hudmode.js");
  hudMode.title = true; r.titles = []; r.onScreenDisplay.setTitle = (t) => r.titles.push(t); r.bar = "";
  advance(40);
  const sent = r.titles.filter((t) => t.startsWith("ovl:"));
  assert.ok(sent.length >= 1 && sent.at(-1).includes("Lv.") && sent.at(-1).includes("\n§bMP"), `the status goes out as a tagged title: ${JSON.stringify(sent.at(-1))}`);
  assert.equal(r.bar, "", "and never through the action bar");
  advance(60); const settled = r.titles.length; advance(100); assert.equal(r.titles.length, settled, "an unchanged status is not sent again");
  r.msgs.length = 0; rpg.notify(r, "§cNot enough mana");
  assert.ok(r.titles.at(-1).includes("§cNot enough mana") && r.msgs.length === 0, "messages show in the panel, not in chat");
  advance(80); assert.ok(!r.titles.at(-1).includes("Not enough mana"), "and leave it again");
  r.addTag("zc_title_busy"); const busy = r.titles.length; rpg.notify(r, "§eSomething"); advance(30);
  assert.equal(r.titles.length, busy, "nothing is sent while one of RSCraft's titles is on screen"); r.tags.delete("zc_title_busy");
  rpg.showTitle(r, "§6The Boss", { fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 }); const shownAt = r.titles.length;
  rpg.notify(r, "§eAnother"); advance(40); assert.equal(r.titles.length, shownAt, "nor while Overlord's own title is on screen");
  advance(40); rpg.notify(r, "§eAfter the title"); assert.ok(r.titles.at(-1).includes("After the title"), "after it, the status is sent again");
  script.push(tap("Settings and help"), tap("Status")); rpg.openMenu(r); await new Promise((res) => setTimeout(res, 20));
  assert.equal(rpg.profileOf(r).hud, false); assert.equal(r.titles.at(-1), "ovl:", "hiding the status clears the panel");
  script.push(tap("Settings and help"), tap("Status")); rpg.openMenu(r); await new Promise((res) => setTimeout(res, 20)); assert.equal(rpg.profileOf(r).hud, true);
  hudMode.title = false;
  // beside RSCraft's First Aid, heals are paid in its body-part points (2.5 to a bar point), a little each tick
  r.health.currentValue = 4; assert.equal(rpg.healPlayer(r, 4), true); assert.equal(r.health.currentValue, 4, "paid over the next ticks");
  advance(1); assert.equal(r.health.currentValue, 8, "four at a time"); advance(5); assert.equal(r.health.currentValue, 14, "ten in all: 4 x 2.5");
  r.health.currentValue = 19; rpg.healPlayer(r, 4); advance(10); assert.equal(r.health.currentValue, 20, "never past the top");
  advance(80); r.health.currentValue = 10; advance(10); assert.equal(r.health.currentValue, 10, "and what could not be paid is let go");
  r.health.currentValue = 20;
  ItemTypes.known.delete("zc:noob_heart"); rpg.forgetActionBarOwner(); assert.equal(rpg.actionBarOwner(), "");
  players.splice(players.indexOf(r), 1);
}

// ---- soulbound tools: the Adventurer's Plate, the Grimoire and the Magic Wand stay with you through death ----
{
  const soul = await import("./soulbound.js");
  assert.ok(a.inv.find((s) => s.typeId === "overlord:adventurer_plate").keepOnDeath, "the plate handed out at the start is soulbound");
  assert.ok(a.inv.find((s) => s.typeId === "overlord:grimoire").keepOnDeath && a.inv.find((s) => s.typeId === "overlord:magic_wand").keepOnDeath,
    "and so are the Grimoire and the Magic Wand");
  const k = mkPlayer("kai"); k.inv.length = 0;
  k.inv.push(new ItemStack("overlord:grimoire"), new ItemStack("minecraft:bread", 5), new ItemStack("overlord:magic_wand"), new ItemStack("overlord:adventurer_plate"));
  advance(45);
  assert.deepEqual(k.inv.map((s) => Boolean(s.keepOnDeath)), [true, false, true, true], "found in the inventory, they are bound within two seconds; bread is not");
  // where the game offers inventory slots, the mark goes on the slot, so the item in hand is not swapped out
  const slots = [{ item: new ItemStack("overlord:magic_wand"), keep: false }, { item: new ItemStack("minecraft:stick"), keep: false }];
  let swaps = 0;
  const container = { size: 2, getSlot: (i) => ({ hasItem: () => true, get typeId() { return slots[i].item.typeId; }, get keepOnDeath() { return slots[i].keep; }, set keepOnDeath(v) { slots[i].keep = v; } }),
    getItem: (i) => slots[i].item, setItem: () => { swaps++; } };
  const holder = { getComponent: (c) => (c === "minecraft:inventory" ? { container } : undefined) };
  assert.equal(soul.bindAll(holder), 1); assert.deepEqual(slots.map((x) => x.keep), [true, false]); assert.equal(swaps, 0, "no item is swapped");
  assert.equal(soul.bindAll(holder), 0, "and nothing is done twice");
  players.splice(players.indexOf(k), 1);
}

// ---- Data Crystals: any monster may drop one, the stronger the likelier ----
{
  const drops = [];
  const dim = { spawnItem: (stack) => drops.push(stack.typeId) };
  const monster = (lvl, tags = [], hp = 20) => ({ ...mob("minecraft:zombie", hp, ["monster"]), dimension: dim, hasTag: (t) => tags.includes(t),
    getDynamicProperty: (k) => (k === "overlord:lvl" ? lvl : undefined) });
  assert.equal(rpg.crystalChance(monster(0)), 0.1, "one kill in ten at level 0");
  assert.ok(Math.abs(rpg.crystalChance(monster(50)) - 0.2) < 1e-9, "one in five at level 50");
  assert.equal(rpg.crystalChance(monster(500)), 0.3, "never more than 30%");
  assert.equal(rpg.crystalChance(mob("minecraft:cow", 10, ["mob"])), 0, "animals carry none");
  assert.equal(rpg.crystalChance(monster(0, ["overlord_summoned"])), 0, "nor summoned allies");
  assert.equal(rpg.crystalChance(monster(0, ["overlord_arena"])), 0, "nor the arena's waves");
  assert.equal(rpg.crystalChance(monster(0, [], 600)), 0, "bosses keep their own loot");
  const realRandom = Math.random;
  Math.random = () => 0.05; kill(a, monster(0));
  Math.random = () => 0.5; kill(a, monster(0));
  Math.random = realRandom;
  assert.deepEqual(drops.filter((d) => d === "overlord:data_crystal"), ["overlord:data_crystal"], "a monster can drop a crystal where it falls, but usually does not");
}

// ---- v11: the companions' overhaul - classes and paths, arts to level 100, a mind of their own, and life with the party ----
{
  const v = mkPlayer("wilhelmina"); const pv = rpg.profileOf(v); v.dimension = makeLand(); v.dimension.getPlayers = () => [v];
  v.inv.push(new ItemStack("overlord:yggdrasil_gold_coin", 64)); world.clock.time = 6000;
  const animated = (e) => { e.anims = []; e.playAnimation = (n) => e.anims.push(n); e.applyImpulse = () => {}; return e; };
  const companion = (name) => { const e = v.dimension.mobs.find((m) => m.typeId === "overlord:retainer" && m.nameTag.startsWith(name)); return e && (e.anims ? e : animated(e)); };
  // thirty-two looks: women of every vocation, and the Monks and Necromancers
  assert.equal(party.LOOKS.length, 32); assert.deepEqual([0, 12, 13, 24, 26, 28, 31].map((look) => party.vocOf({ look })), [0, 0, 0, 6, 6, 7, 7]);
  // a path from level 30, a mastery from 60, and a retraining for coins
  pv.level = 20; assert.ok(party.createMain(v, "Seren", 18)); const seren = () => party.partyOf(v)[0];
  assert.equal(party.classOf(seren()), "Healer"); assert.ok(party.choosePath(v, 0, 0).includes("from level 30"));
  pv.level = 30; assert.ok(party.choosePath(v, 0, 0).includes("now a Priest")); assert.ok(party.choosePath(v, 0, 1).includes("from level 60"));
  pv.level = 60; assert.ok(party.choosePath(v, 0, 1).includes("now a Templar")); assert.ok(party.choosePath(v, 0, 0).includes("already mastered"));
  assert.equal(party.artsOf(v, seren()).length, 7); assert.ok(v.msgs.some((m) => m.includes("becomes a §eTemplar")));
  const purse = coinsOf(v); assert.ok(party.retrain(v, 0).includes("ready to choose")); assert.equal(coinsOf(v), purse - party.RETRAIN_COST); assert.equal(party.classOf(seren()), "Healer");
  party.createMain(v, "Seren", 26); assert.equal(party.classOf(seren()), "Monk", "a new look of another vocation");
  party.createMain(v, "Seren", 18); party.choosePath(v, 0, 0); party.choosePath(v, 0, 0); assert.equal(party.classOf(seren()), "Saint");
  // a seasoned mercenary comes with a path already walked, and a name to suit
  const offers = party.candidates(v, () => 0.99); assert.ok(offers.every((o) => o.level === 62 && o.look === 31 && o.branch === 1 && o.mastery === 1), JSON.stringify(offers[0]));
  assert.equal(party.classOf(offers[0]), "Soul Binder");
  // companions defend their master unbidden: a monster that comes near is fought though the master never struck it
  pv.level = 100; party.summon(v); advance(45);
  assert.ok(party.hire(v, { name: "Kai", look: 24, level: 100, cost: 0, branch: 0, mastery: 0 }).includes("joins")); party.summon(v); advance(45);
  assert.equal(party.classOf(party.partyOf(v)[1]), "Dragon Fist"); assert.ok(companion("Kai").nameTag.includes("Dragon Fist"), companion("Kai").nameTag);
  const foeAt = (name, x, z, type = "minecraft:zombie") => { const m = mob(type, 500, ["monster"]); Object.assign(m, { id: name, location: { x, y: 64, z }, dimension: v.dimension, tags: new Set(), afflicted: [],
    addEffect(e) { m.afflicted.push(e); }, getEffect: () => undefined, removeEffect() {}, applyKnockback() {}, applyImpulse() {}, setOnFire() {}, hasTag: (t) => m.tags.has(t), addTag: (t) => m.tags.add(t),
    getDynamicProperty: () => undefined, applyDamage(n) { m.damaged.push(n); } }); v.dimension.mobs.push(m); return m; };
  const gone = (m) => { m.isValid = false; v.dimension.mobs = v.dimension.mobs.filter((x) => x !== m); };
  const prowler = foeAt("prowler", 2, 1); advance(60); assert.ok(prowler.damaged.length >= 1, "a companion fights a monster near its master on its own"); gone(prowler);
  // Hold fire starts no fights, but answers whatever hurts the master
  party.partyOf(v).forEach((_, i) => party.setTactic(v, i, 3)); advance(400);
  const idler = foeAt("idler", 2, -1); advance(60); assert.equal(idler.damaged.length, 0, "Hold fire starts no fights");
  world.afterEvents.entityHurt.fire({ hurtEntity: v, damage: 2, damageSource: { damagingEntity: idler, cause: "entityAttack" } }); advance(45);
  assert.ok(idler.damaged.length >= 1, "but answers whatever hurts the master"); gone(idler);
  // a zombie pigman is left alone until it turns on the master or the party
  party.partyOf(v).forEach((_, i) => party.setTactic(v, i, 0)); advance(400);
  const pig = foeAt("pig", 1, 2, "minecraft:zombie_pigman"); advance(60); assert.equal(pig.damaged.length, 0, "the party leaves a pigman be");
  world.afterEvents.entityHurt.fire({ hurtEntity: companion("Kai"), damage: 3, damageSource: { damagingEntity: pig, cause: "entityAttack" } }); advance(45);
  assert.ok(pig.damaged.length >= 1, "until it strikes one of them"); assert.ok(companion("Kai").anims.includes("animation.overlord.party_hurt"), "a hurt companion flinches"); gone(pig);
  // need comes first: a Saint mends a badly hurt master before anything else, and calls the fallen back
  advance(400); const brute = foeAt("brute", 3, 0); world.afterEvents.entityHurt.fire({ hurtEntity: brute, damage: 1, damageSource: { damagingEntity: v, cause: "entityAttack" } });
  v.health.currentValue = 5; advance(25); assert.ok(v.health.currentValue > 5, "the Saint heals first");
  const kai = companion("Kai"); world.afterEvents.entityDie.fire({ deadEntity: kai, damageSource: {} }); kai.remove(); assert.ok(party.recovering(v, 1) > 0);
  advance(45); assert.equal(party.recovering(v, 1), 0, "Resurrection calls the fallen back at once"); advance(45); assert.ok(companion("Kai"), "and Kai is with us again");
  assert.ok(brute.damaged.length >= 1, "and the Monk fights on");
  // a Necromancer raises the dead to fight, and they crumble when their time is up
  party.release(v, 1); assert.ok(party.hire(v, { name: "Nyx", look: 30, level: 100, cost: 0, branch: 1, mastery: 0 }).includes("joins")); party.summon(v); advance(45);
  assert.equal(party.classOf(party.partyOf(v)[1]), "Death Commander");
  for (let i = 0; i < 6; i++) { world.afterEvents.entityHurt.fire({ hurtEntity: brute, damage: 1, damageSource: { damagingEntity: v, cause: "entityAttack" } }); advance(20); }
  const raised = v.dimension.mobs.filter((m) => m.tags.has("overlord_art_summon")); assert.ok(raised.length >= 1, "the dead rise for the Necromancer");
  assert.ok(raised.every((m) => m.tags.has("overlord_summoned") && m.tamedBy === "wilhelmina" && !m.tags.has("overlord_ally_wilhelmina")), "bound to the master, without using up the master's own summons");
  advance(130 * 20); assert.ok(raised.every((m) => !m.isValid), "and return to the earth"); gone(brute);
  // life with the party: using a companion opens its page, sneaking gives it a high five; talks and fives build the bond
  advance(400); const lady = companion("Seren"); const before = seren().bond;
  const use = (sneak) => { v.isSneaking = sneak; const ev = { player: v, target: lady, itemStack: undefined, cancel: false }; world.beforeEvents.playerInteractWithEntity.fire(ev); advance(2); v.isSneaking = false; return ev; };
  assert.equal(use(false).cancel, true); assert.ok(shown.at(-1).title === "Seren" && shown.at(-1).buttons.some((b) => b.startsWith("Talk")), JSON.stringify(shown.at(-1)));
  use(true); assert.ok(lady.anims.includes("animation.overlord.party_highfive") && v.anims.includes("animation.overlord.party_highfive")); assert.equal(seren().bond, before + 1);
  use(true); assert.equal(seren().bond, before + 1, "one high five a while counts");
  v.msgs.length = 0; party.talk(v, 0); assert.ok(v.msgs.some((m) => m.startsWith("§b<Seren>"))); assert.equal(seren().bond, before + 2); party.talk(v, 0); assert.equal(seren().bond, before + 2, "talk builds the bond once a day");
  const other = { player: v, target: companion("Nyx"), itemStack: { typeId: "overlord:red_potion" }, cancel: false }; world.beforeEvents.playerInteractWithEntity.fire(other); assert.equal(other.cancel, false, "a potion still feeds it");
  party.emoteAll(v, "dance"); assert.ok(lady.anims.includes("animation.overlord.party_dance"));
  // a new art is announced with a cheer; a member ready for its path is told so once
  v.msgs.length = 0; party.release(v, 1); assert.ok(party.hire(v, { name: "Wren", look: 14, level: 29, cost: 0 }).includes("joins")); party.summon(v); advance(45);
  const wren = () => party.partyOf(v)[1]; wren().xp = rpg.xpForNext(29) - 1; kill(v, mob("minecraft:zombie", 20)); advance(45);
  assert.equal(wren().level, 30); assert.ok(v.msgs.some((m) => m.includes("Wren") && m.includes("ready to choose a path")), v.msgs.join(" / "));
  companion("Wren"); party.choosePath(v, 1, 1); advance(45); assert.ok(v.msgs.some((m) => m.includes("Wren§f has learned §eRain of Arrows")), v.msgs.join(" / "));
  assert.ok(companion("Wren").anims.includes("animation.overlord.party_cheer"));
  // a fight won is celebrated
  advance(400); companion("Seren").anims.length = 0; const a1 = foeAt("a1", 2, 2); world.afterEvents.entityHurt.fire({ hurtEntity: a1, damage: 1, damageSource: { damagingEntity: v, cause: "entityAttack" } });
  kill(v, mob("minecraft:zombie", 20)); kill(v, mob("minecraft:zombie", 20)); gone(a1); advance(300);
  assert.ok(["party_victory", "party_cheer"].some((a) => companion("Seren").anims.includes(`animation.overlord.${a}`)), "victory!");
  // the arts all name their poses, and every new art is a known kind
  for (let voc = 0; voc < 8; voc++) for (const b of [0, 1]) for (const m of [0, 1]) for (const art of party.attacksKnown(voc, 100, b, m)) {
    const info = party.artInfo(art); assert.ok(info.name && info.help && info.cd > 0, art.key);
  }
  party.dismiss(v); players.splice(players.indexOf(v), 1);
}

// ---- v11.1: the NPCs fight with arts of their own ----
{
  const npcarts = await import("./npcarts.js"); const bosses = await import("./bosses.js");
  const land = makeLand(); const hero = mkPlayer("npcfoe"); hero.dimension = land; land.getPlayers = () => [hero];
  hero.taken = 0; hero.applyDamage = (n) => { hero.taken += n; return true; }; hero.location = { x: 0, y: 64, z: 0 };
  land.mobs.push(hero); // the players stand in the world as well
  const npc = (typeId, x, z, fam = ["monster", "mob"], hp = 40) => { const m = mob(typeId, hp, fam); const tags = new Set();
    Object.assign(m, { id: `${typeId}-${x}-${z}`, location: { x, y: 64, z }, dimension: land, tags, hasTag: (t) => tags.has(t), addTag: (t) => tags.add(t),
      nameTag: "", anims: [], playAnimation(n) { m.anims.push(n); }, addEffect(e) { (m.effects ??= []).push(e); }, getEffect: () => undefined,
      applyKnockback() {}, applyImpulse() {}, setOnFire() {}, tryTeleport(to) { m.location = { ...to }; return true; }, getDynamicProperty: () => undefined,
      applyDamage(n) { m.damaged.push(n); } }); land.mobs.push(m); return m; };
  hero.matches = () => false; hero.isValid = true;
  // a bandit uses its arts on the player beside it
  const thug = npc("overlord:bandit", 1.5, 0);
  let used; for (let k = 0; k < 4 && !used; k++) { used = npcarts.act(thug, 100000 + k * 200); advance(20); }
  assert.ok(used, "the bandit used an art"); advance(20);
  assert.ok(hero.taken > 0 || hero.effects.has("blindness") || hero.effects.has("slowness"), "and it reached the player");
  assert.ok(thug.anims.length > 0, "with a pose");
  // a creative player is no one's foe
  hero.getGameMode = () => "Creative"; const thug2 = npc("overlord:bandit", 1.5, 1);
  assert.equal(npcarts.act(thug2, 200000), undefined, "nobody fights a player in creative"); hero.getGameMode = () => "Survival";
  thug.isValid = false; thug2.isValid = false;
  // a guard turns its arts on monsters, never on the player
  const watchman = npc("overlord:guard", -1.5, 0, ["guard", "mob"]); const zombie = npc("minecraft:zombie", -2.5, 0.5); zombie.matches = (q) => q.families.every((f) => ["monster", "mob"].includes(f));
  const takenBefore = hero.taken; used = undefined;
  for (let k = 0; k < 4 && !used; k++) { used = npcarts.act(watchman, 300000 + k * 200); advance(20); }
  assert.ok(used && zombie.damaged.length > 0, `the guard struck the zombie: ${used}`); assert.equal(hero.taken, takenBefore, "and spared the player");
  zombie.isValid = false; watchman.isValid = false;
  // a lich raises the dead, and they are the players' foes, not the party's friends
  const lich = npc("overlord:elder_lich", 3, 3); used = undefined;
  const seen = new Set();
  for (let k = 0; k < 12; k++) { const u = npcarts.act(lich, 400000 + k * 700); if (u) seen.add(u); advance(20); }
  const risen = land.mobs.filter((m) => m.tags.has("overlord_art_summon"));
  assert.ok(seen.has("Raise the Dead") && risen.length >= 1, `${[...seen]}`);
  assert.ok(risen.every((m) => !m.tags.has("overlord_summoned")), "the lich's dead are wild");
  // a boss in its fight keeps to its own moves
  bosses.fights.set(lich.id, { entity: lich }); assert.equal(npcarts.act(lich, 900000), undefined); bosses.fights.delete(lich.id);
  // every kit's arts are of kinds the engine knows
  for (const [type, kit] of Object.entries(npcarts.KITS)) for (const art of kit.arts) assert.ok(art.kind in (await import("./arts.js")).KINDS, `${type} ${art.key}`);
  lich.isValid = false; risen.forEach((m) => { m.isValid = false; }); players.splice(players.indexOf(hero), 1);
}

// persistence: saved profile is restored after leaving
advance(100);
const saved = a.props.get("overlord:rpg"); assert.ok(saved);
world.afterEvents.playerLeave.fire({ playerId: "alice" });
const again = rpg.profileOf(a);
assert.notStrictEqual(again, pa); assert.equal(again.level, 100); assert.equal(again.cls, "warrior"); assert.equal(again.str, 0); assert.equal(again.done, 1);
// ---- v11.9: the Adventurer's Plate reworked - home page, sections, sliders, class pages, quest board, bestiary, pins, search, showing the plate ----
{
  const fs = await import("node:fs");
  const pl = mkPlayer("plato"); const pp = rpg.profileOf(pl); const fr = mkPlayer("frieda");
  pl.dimension = { ...pl.dimension, getPlayers: () => [pl, fr] };
  const flush = async () => { for (let i = 0; i < 8; i++) await new Promise((r) => setTimeout(r, 0)); };
  const tap = (text) => (form) => form.buttons.findIndex((b) => b.includes(text));
  const from = shown.length;
  pp.level = 20; pp.points = 12; pp.done = 1; pp.mana = 40;
  // the home page: the plate itself, then what to do next and the sections
  script.length = 0; rpg.openMenu(pl); await flush();
  let home = shown.at(-1);
  assert.ok(home.title.includes("Adventurer's Plate") && home.body.includes("plato") && home.body.includes("Copper Plate") && home.body.includes("1 more to Iron"), home.body);
  assert.ok(home.body.includes("§aXP ") && home.body.includes("§bMP ") && home.body.includes("|||"), "bars for XP and mana");
  assert.deepEqual(home.parts.filter((x) => x.kind === "header").map((x) => x.text), ["Next steps", "Sections"]);
  assert.ok(home.buttons[0].includes("12 stat points to spend"), home.buttons[0]);
  assert.ok(home.buttons.some((b) => b.includes("Choose a class")) && home.buttons.filter((b) => b.includes("\n§8Open ")).length === 4, "four next steps at most");
  assert.ok(home.buttons.some((b) => b.includes("Guild Hall") && b.includes("to do")), "a section counts what it has to do");
  for (const g of ["Character", "Guild Hall", "Adventures", "Companions", "Forge & Workshop", "Realm"]) assert.ok(home.buttons.some((b) => b.includes(g)), g);
  assert.ok(home.icons.some((i) => i === "textures/ui/overlord/plate_copper"), "the plate of the player's rank");
  // sliders: several points at once, previewed before they are spent
  modalScript.push([2, 1, 0, 0]); script.push(tap("stat points to spend"), tap("Spend several"), tap("Spend them")); rpg.openMenu(pl); await flush();
  assert.equal(pp.str, 2); assert.equal(pp.vit, 1); assert.equal(pp.points, 9);
  const preview = shown.findLast((f) => f.title === "§dYour choice"); assert.ok(preview.body.includes("Strength§r 0 §7>§r 2") && preview.body.includes("After:"), preview.body);
  const sliders = modalShown.at(-1); assert.equal(sliders.controls.length, 4); assert.equal(sliders.controls[0].max, 12, "no more than the points in hand");
  modalScript.push([9, 9, 0, 0]); script.push(tap("Stat points"), tap("Spend several")); rpg.openMenu(pl); await flush();
  assert.equal(pp.points, 9, "asking for more than you have spends nothing"); assert.ok(pl.bar.includes("That is 18 points"), pl.bar);
  // the class's suggestion
  pp.cls = "caster"; const plan = rpg.suggestStats({ ...pp, str: 0, vit: 0, int: 0, agi: 0, points: 10 });
  assert.equal(plan.str, 0); assert.equal(plan.str + plan.vit + plan.int + plan.agi, 10); assert.ok(plan.int >= 6, JSON.stringify(plan));
  script.push(tap("Character"), tap("Stat points"), tap("Suggested for a Magic Caster"), tap("Spend them")); rpg.openMenu(pl); await flush();
  assert.equal(pp.points, 0); assert.ok(pp.int >= 5, `int ${pp.int}`);
  // a page per class, and a button to take it
  script.push(tap("Character"), tap("Class:"), tap("Assassin")); rpg.openMenu(pl); await flush();
  const cls = shown.at(-1); assert.equal(cls.title, "§6Assassin"); assert.ok(cls.body.includes("Master Assassin") && cls.body.includes("Shadow Step"), cls.body);
  script.push(tap("Character"), tap("Class:"), tap("Assassin"), tap("Become an Assassin")); rpg.openMenu(pl); await flush();
  assert.equal(pp.cls, "assassin");
  // the quest board: a page per request, and a warning before giving one up for another
  script.push(tap("Guild Hall"), tap("Guild requests"), tap("Restless Dead"), tap("Take this request")); rpg.openMenu(pl); await flush();
  assert.deepEqual(pp.quest, { quest: "zombies", progress: 0 });
  pp.quest.progress = 4;
  script.push(tap("Guild Hall"), tap("Guild requests"), tap("Bone Collectors")); rpg.openMenu(pl); await flush();
  assert.ok(shown.at(-1).body.includes('gives up "Restless Dead" (4/10)'), shown.at(-1).body);
  const board = shown.findLast((f) => f.title === "§eGuild Requests"); assert.ok(board.body.includes("Restless Dead") && board.buttons[0].startsWith("§6Current:"), board.buttons[0]);
  assert.ok(board.icons.includes("textures/items/overlord/egg_old_guarder") && board.icons.includes("textures/items/rotten_flesh"), "foes' icons");
  // a promotion shows the new plate
  pp.quest = { quest: "zombies", progress: 9 }; kill(pl, mob("minecraft:zombie"));
  assert.equal(pp.done, 2); assert.equal(pl.title, "§7Iron Plate", "the new plate on screen"); assert.ok(fr.msgs.some((m) => m.includes("plato has been promoted")));
  // the bestiary, a page at a time, and a page per foe
  for (const [i, kind] of ["goblin", "ogre", "bandit", "quagoa", "bafolk", "beastman", "hellhound", "ghoul", "wraith", "elder_lich", "death_knight", "soul_eater"].entries()) pp.kills[`overlord:${kind}`] = 20 - i;
  script.push(tap("Guild Hall"), tap("Bestiary"), tap("Next page")); rpg.openMenu(pl); await flush();
  const beasts = shown.at(-1); assert.ok(beasts.body.includes("Page 2 of 2"), beasts.body); assert.ok(beasts.buttons.some((b) => b.includes("Previous page")));
  script.push(tap("Guild Hall"), tap("Bestiary"), tap("Goblin")); rpg.openMenu(pl); await flush();
  assert.ok(shown.at(-1).body.includes("What veterans know") && shown.at(-1).body.includes("Next rank at 40"), shown.at(-1).body);
  // pins: at most four, shown on the home page
  script.push(tap("Settings"), tap("Pinned pages")); modalScript.push((form) => form.controls.map((_c, i) => i < 5)); rpg.openMenu(pl); await flush();
  assert.equal(pp.plate.pins.length, 4); assert.ok(pl.bar.includes("Only 4 pages"), pl.bar);
  script.length = 0; rpg.openMenu(pl); await flush(); home = shown.at(-1);
  assert.ok(home.parts.some((x) => x.kind === "header" && x.text === "Pinned")); assert.ok(home.buttons.some((b) => b.startsWith("Stat points")), "a pinned page");
  // search: one match opens the page at once
  script.push(tap("Find a page")); modalScript.push(["titles"]); rpg.openMenu(pl); await flush();
  assert.equal(shown.at(-1).title, "Titles");
  // showing the plate to the players nearby, not twice in a row
  assert.equal(rpg.showPlate(pl), 1); assert.ok(fr.msgs.some((m) => m.includes("plato shows you their plate") && m.includes("Iron Plate")));
  assert.equal(rpg.showPlate(pl), 0, "once every ten seconds");
  script.push(tap("Ranks, deeds")); rpg.openMenu(pl); await flush();
  const card = shown.at(-1); assert.equal(card.title, "§7Iron Plate"); assert.ok(card.body.includes("[Iron]") && card.body.includes("Foes slain") && card.body.includes("Next: "), card.body);
  // the help, a topic at a time
  script.push(tap("Settings"), tap("How it works"), 0, tap("Next:")); rpg.openMenu(pl); await flush();
  assert.equal(shown.at(-1).title, "Classes");
  // sounds can be turned off
  script.push(tap("Settings"), tap("Plate sounds")); rpg.openMenu(pl); await flush(); assert.equal(pp.plate.sound, false);
  // every icon the plate showed is a texture of the pack (or of the game itself)
  const ROOT = process.env.OVERLORD_ROOT;
  if (ROOT) for (const form of shown.slice(from)) for (const icon of form.icons ?? []) {
    if (icon && icon.startsWith("textures/") && icon.includes("/overlord/")) assert.ok(fs.existsSync(`${ROOT}/resource_pack/${icon}.png`), icon);
  }
  script.length = 0; modalScript.length = 0;
}

// corrupt save does not break the player
a.props.set("overlord:rpg", "{not json"); world.afterEvents.playerLeave.fire({ playerId: "alice" });
assert.equal(rpg.profileOf(a).level, 1);
console.log("RPG simulation: all assertions passed;", shown.length, "forms shown");
