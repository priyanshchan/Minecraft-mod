// Overlord: Tomb of Nazarick - the side bosses of the wilds (v11.10).
//
// Three great beasts rule corners of the world of their own: Grakhul, the Bog Troll King, in the swamps; Ixtapha, the
// Dune Scorpion Queen, in the deserts; and Frostmane, the Yeti Chieftain, in the snows. One may rise at night near an
// adventurer of level 20 or more who walks its land (spawn rules), and a Beast-Caller's Horn blown there calls it up
// at once. They fight in phases like every boss (bosses.js), and each has a way of its own:
//   * Grakhul's wounds close as you watch - unless fire has touched him in the last few seconds;
//   * Ixtapha's claws and sting poison whoever they strike, and her venom cannot touch her;
//   * Frostmane's breath chills everyone close to him, and his blows freeze them in place.
// Each drops a trophy (its heart, its stinger, its pelt) that forges legendary arms (arms.js).
import { world, system } from "@minecraft/server";
import { notify, profileOf } from "./rpg.js";
import { countItem, takeItem } from "./spells.js";
import * as fx from "./vfx.js";

const NS = "overlord";
const id = (/** @type {string} */ name) => `${NS}:${name}`;
const TICKS = 20;

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {"swamp" | "desert" | "snow"} Land */

/** @type {Record<string, { name: string, land: Land, where: string, trophy: string, colour: string, element: string }>} */
export const SIDE_BOSSES = {
  [id("grakhul")]: { name: "Grakhul, the Bog Troll King", land: "swamp", where: "the swamp", trophy: "Heart of the Troll King", colour: "§2", element: "acid" },
  [id("ixtapha")]: { name: "Ixtapha, the Dune Scorpion Queen", land: "desert", where: "the sands", trophy: "Stinger of the Dune Queen", colour: "§6", element: "acid" },
  [id("frostmane")]: { name: "Frostmane, the Yeti Chieftain", land: "snow", where: "the snows", trophy: "Pelt of Frostmane", colour: "§b", element: "ice" },
};
export const HORN = id("beast_caller_horn");
export const SIDE_BOSS_LEVEL = 20;
export const CALL = 4; // seconds from the horn to the beast's coming
export const REGEN = 6; // the troll king's health back each second
export const BURN_MEMORY = 5; // seconds a burn keeps his wounds open
const NATURAL_REST = 24000; // ticks after one falls (or is sent back) before the same beast rises by itself again
const TAG = "overlord_sideboss";

/** Blocks that tell which land a player stands in. @type {Record<Land, string[]>} */
const GROUND = {
  swamp: ["minecraft:mud", "minecraft:mangrove_roots", "minecraft:muddy_mangrove_roots", "minecraft:clay", "minecraft:water",
    "minecraft:waterlily", "minecraft:mangrove_log", "minecraft:vine", "minecraft:seagrass"],
  desert: ["minecraft:sand", "minecraft:red_sand", "minecraft:sandstone", "minecraft:red_sandstone", "minecraft:deadbush",
    "minecraft:cactus", "minecraft:terracotta"],
  snow: ["minecraft:snow", "minecraft:snow_layer", "minecraft:powder_snow", "minecraft:ice", "minecraft:packed_ice",
    "minecraft:blue_ice", "minecraft:frosted_ice"],
};

/** player id -> tick their call ends */
const calls = new Map();
/** troll king id -> tick of his last burn */
const burns = new Map();
/** boss type -> tick before which it will not rise by itself */
const resting = new Map();

/**
 * Which land a player stands in, from the blocks under and around their feet; "" when none is clear.
 * @param {Player} player
 * @returns {Land | ""}
 */
export function landOf(player) {
  /** @type {Record<Land, number>} */
  const count = { swamp: 0, desert: 0, snow: 0 };
  const base = { x: Math.floor(player.location.x), y: Math.floor(player.location.y), z: Math.floor(player.location.z) };
  for (let dx = -2; dx <= 2; dx++) {
    for (let dz = -2; dz <= 2; dz++) {
      for (const dy of [-1, 0]) {
        let type = "";
        try {
          type = player.dimension.getBlock({ x: base.x + dx, y: base.y + dy, z: base.z + dz })?.typeId ?? "";
        } catch {
          // unloaded
        }
        for (const land of /** @type {Land[]} */ (["swamp", "desert", "snow"])) if (GROUND[land].includes(type)) count[land] += 1;
      }
    }
  }
  const best = /** @type {Land[]} */ (["swamp", "desert", "snow"]).sort((a, b) => count[b] - count[a])[0];
  return count[best] >= 6 ? best : "";
}

/** The side boss of a land. @param {Land} land */
function bossOfLand(land) {
  return /** @type {string} */ (Object.keys(SIDE_BOSSES).find((type) => SIDE_BOSSES[type].land === land));
}

/** Whether a side boss of this type already roams near a place. @param {import("@minecraft/server").Dimension} d @param {import("@minecraft/server").Vector3} at @param {string} type @param {string} [except] */
function roaming(d, at, type, except) {
  try {
    return d.getEntities({ type, location: at, maxDistance: 160 }).some((e) => e.typeId === type && (except === undefined || e.id !== except) && e.isValid);
  } catch {
    return false;
  }
}

/**
 * Tells everyone near that a side boss has risen.
 * @param {import("@minecraft/server").Dimension} d @param {string} type @param {import("@minecraft/server").Vector3} at @param {string} how
 */
function announce(d, type, at, how) {
  const info = SIDE_BOSSES[type];
  for (const p of d.getPlayers({ location: at, maxDistance: 96 })) {
    try {
      p.sendMessage(`${info.colour}[Side Boss] §f${info.name} ${how}`);
      p.onScreenDisplay.setTitle(`${info.colour}§l${info.name.split(",")[0]}`, { subtitle: `§7${info.name.split(", ")[1] ?? ""}`, fadeInDuration: 4, stayDuration: 40, fadeOutDuration: 16 });
    } catch {
      // the player left
    }
  }
}

/**
 * Blows a Beast-Caller's Horn: the beast that rules the land the player stands in comes after a few seconds.
 * Returns whether the call began.
 * @param {Player} player
 */
export function blowHorn(player) {
  if (profileOf(player).level < SIDE_BOSS_LEVEL) {
    notify(player, `§7The beasts of the wild do not answer you yet (level ${SIDE_BOSS_LEVEL})`);
    return false;
  }
  if ((calls.get(player.id) ?? 0) > system.currentTick) return false;
  const land = landOf(player);
  if (!land) {
    notify(player, "§7Blow the horn in a swamp, a desert or the snows");
    return false;
  }
  const type = bossOfLand(land);
  const info = SIDE_BOSSES[type];
  const d = player.dimension;
  if (roaming(d, player.location, type)) {
    notify(player, `§c${info.name.split(",")[0]} already roams near`);
    return false;
  }
  if (countItem(player, HORN) < 1) return false;
  takeItem(player, HORN, 1);
  let view = { x: 0, y: 0, z: 1 };
  try {
    view = player.getViewDirection();
  } catch {
    // facing nowhere in particular
  }
  const length = Math.hypot(view.x, view.z) || 1;
  const x = player.location.x + (view.x / length) * 12;
  const z = player.location.z + (view.z / length) * 12;
  let y = player.location.y;
  try {
    const ground = d.getTopmostBlock({ x, z });
    if (ground) y = ground.location.y + 1;
  } catch {
    // keep the player's height
  }
  const at = { x, y, z };
  calls.set(player.id, system.currentTick + (CALL + 2) * TICKS);
  notify(player, `${info.colour}The horn echoes over ${info.where}...`);
  for (let s = 0; s < CALL; s++) {
    system.runTimeout(() => {
      try {
        fx.ring(d, at, info.element, 1.5 + s * 1.2);
        fx.shake(d, at, 24, 0.15 + s * 0.08, 0.6);
      } catch {
        // the place unloaded
      }
    }, s * TICKS);
  }
  system.runTimeout(() => {
    try {
      const boss = d.spawnEntity(type, at);
      boss.addTag(TAG);
      fx.dome(d, at, info.element);
      fx.shake(d, at, 48, 1.0, 1.0);
      announce(d, type, at, `answers the horn of §e${player.name}§f!`);
    } catch (error) {
      console.warn(`[Overlord] the beast could not come: ${error}`);
    }
  }, CALL * TICKS);
  return true;
}

/**
 * A side boss that rose by itself (spawn rules) stays only near an adventurer strong enough to face it, and only one
 * of a kind at a time. Returns whether it stays.
 * @param {Entity} boss
 */
export function admit(boss) {
  if (!SIDE_BOSSES[boss.typeId] || boss.hasTag(TAG) || boss.hasTag("overlord_worldboss")) return true;
  const strong = boss.dimension.getPlayers({ location: boss.location, maxDistance: 64 }).some((p) => profileOf(p).level >= SIDE_BOSS_LEVEL);
  const rested = (resting.get(boss.typeId) ?? 0) <= system.currentTick;
  if (!strong || !rested || roaming(boss.dimension, boss.location, boss.typeId, boss.id)) {
    try {
      boss.remove();
    } catch {
      // already gone
    }
    return false;
  }
  boss.addTag(TAG);
  announce(boss.dimension, boss.typeId, boss.location, `rises from ${SIDE_BOSSES[boss.typeId].where} nearby!`);
  return true;
}

world.afterEvents.entitySpawn.subscribe((event) => {
  const boss = event.entity;
  try {
    if (!SIDE_BOSSES[boss.typeId]) return;
  } catch {
    return;
  }
  system.run(() => {
    try {
      if (boss.isValid) admit(boss);
    } catch {
      // it is already gone
    }
  });
});

world.afterEvents.itemUse.subscribe((event) => {
  try {
    if (event.itemStack?.typeId === HORN) blowHorn(event.source);
  } catch {
    // the player left
  }
});

const FIRE = ["fire", "fireTick", "lava", "campfire", "soulCampfire", "magma"];

/** Whether the troll king's wounds are held open by fire. @param {Entity} troll */
export function burning(troll) {
  if ((burns.get(troll.id) ?? -Infinity) + BURN_MEMORY * TICKS > system.currentTick) return true;
  try {
    const fire = /** @type {any} */ (troll.getComponent("minecraft:onfire"));
    return Boolean(fire && fire.onFireTicksRemaining > 0);
  } catch {
    return false;
  }
}

world.afterEvents.entityHurt.subscribe((event) => {
  try {
    const hurt = event.hurtEntity;
    const source = event.damageSource;
    if (hurt.typeId === id("grakhul") && FIRE.includes(String(source.cause))) burns.set(hurt.id, system.currentTick);
    const by = source.damagingEntity;
    if (!by || hurt.typeId !== "minecraft:player") return;
    if (by.typeId === id("ixtapha")) hurt.addEffect("poison", 4 * TICKS, { amplifier: 1 });
    else if (by.typeId === id("frostmane")) hurt.addEffect("slowness", 2 * TICKS, { amplifier: 2 });
  } catch {
    // gone
  }
});

/** One second of the beasts' own ways: the troll king mends, the yeti chieftain's breath chills. Exported for the tests. */
export function tickSideBosses() {
  let overworld;
  try {
    overworld = world.getDimension("overworld");
  } catch {
    return;
  }
  /** @type {Entity[]} */
  let trolls = [];
  /** @type {Entity[]} */
  let yetis = [];
  try {
    trolls = overworld.getEntities({ type: id("grakhul") }).filter((e) => e.typeId === id("grakhul"));
    yetis = overworld.getEntities({ type: id("frostmane") }).filter((e) => e.typeId === id("frostmane"));
  } catch {
    return;
  }
  for (const troll of trolls) {
    try {
      const health = troll.getComponent("minecraft:health");
      if (!health || health.currentValue <= 0 || health.currentValue >= health.effectiveMax || burning(troll)) continue;
      health.setCurrentValue(Math.min(health.effectiveMax, health.currentValue + REGEN));
      if (system.currentTick % (3 * TICKS) < TICKS) fx.rise(troll.dimension, troll.location, "acid", 0.8);
    } catch {
      // gone
    }
  }
  for (const yeti of yetis) {
    try {
      for (const p of yeti.dimension.getPlayers({ location: yeti.location, maxDistance: 8 })) p.addEffect("slowness", 2 * TICKS, { amplifier: 0, showParticles: false });
    } catch {
      // gone
    }
  }
}

system.runInterval(tickSideBosses, TICKS);

// A side boss's fall: its kind rests a day, and those near are told what its trophy forges.
world.afterEvents.entityDie.subscribe((event) => {
  try {
    const dead = event.deadEntity;
    const info = SIDE_BOSSES[dead.typeId];
    if (!info) return;
    resting.set(dead.typeId, system.currentTick + NATURAL_REST);
    burns.delete(dead.id);
    for (const p of dead.dimension.getPlayers({ location: dead.location, maxDistance: 64 })) {
      try {
        p.sendMessage(`${info.colour}[Side Boss] §f${info.name} falls! It leaves the §e${info.trophy}§f, which forges legendary arms.`);
      } catch {
        // the player left
      }
    }
  } catch {
    // gone
  }
});
