// Overlord: Tomb of Nazarick - tier magic.
// The Grimoire teaches spells from the 1st to the 10th tier plus super-tier magic;
// up to four are assigned to slots and cast with the Magic Wand. Spells cost mana,
// scale with spell power and mastery (repeated use), and carry an element that
// some creatures are weak or resistant to.
import { world, system, EntityDamageCause, Direction } from "@minecraft/server";
import { ActionFormData, ModalFormData } from "@minecraft/server-ui";
import { giveItem, hasAllies, healPlayer, maxMana, notify, profileOf, restoreMana, setHudExtra, spellPower, spendMana, touch } from "./rpg.js";
import * as skills from "./skills.js";
import { heldWeapon, worthy } from "./arms.js";
import { absoluteZero, cataclysm, creation, goalOfAllLife, ouroboros, pantheon, requiemOfFortyOne, summonBehemoth } from "./godspells.js";
import { ascended, eclipse, grandCatastrophe, greatTsunami, lastDayOfYggdrasil, sacredGround, supremeAscension, tempestOfNineWorlds } from "./worldspells.js";
import * as fx from "./vfx.js";

const NS = "overlord";
const id = (/** @type {string} */ name) => `${NS}:${name}`;
const TICKS = 20;
const SLOTS = 4;
const CRYSTAL = id("data_crystal");

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {"arcane" | "fire" | "ice" | "lightning" | "holy" | "acid" | "dark" | "none"} Element */
/**
 * @typedef {{
 *   key: string, name: string, tier: number, mana: number, cooldown: number, element: Element,
 *   help: string, cast: (player: Player, power: number) => boolean,
 * }} Spell
 */

// ------------------------------------------------------------------ helpers

/** @param {Vector3} a @param {Vector3} b @param {number} [scale] */
function add(a, b, scale = 1) {
  return { x: a.x + b.x * scale, y: a.y + b.y * scale, z: a.z + b.z * scale };
}

/** @param {import("@minecraft/server").Dimension} dimension @param {string} effect @param {Vector3} location */
function particle(dimension, effect, location) {
  try {
    dimension.spawnParticle(effect, location);
  } catch {
    // unloaded chunk
  }
}

/** @param {import("@minecraft/server").Dimension} dimension @param {string} sound @param {Vector3} location @param {number} [pitch] */
function playSound(dimension, sound, location, pitch = 1) {
  try {
    dimension.playSound(sound, location, { volume: 1, pitch });
  } catch {
    // unloaded chunk
  }
}

/** Living mobs a spell may hurt around a point (no players, allies or pets). */
/** @param {import("@minecraft/server").Dimension} dimension @param {Vector3} location @param {number} radius */
function foesNear(dimension, location, radius) {
  /** @type {Entity[]} */
  const found = [];
  try {
    for (const entity of dimension.getEntities({
      location,
      maxDistance: radius,
      excludeTypes: ["minecraft:player"],
      excludeFamilies: ["nazarick_ally", "inanimate"],
    })) {
      try {
        if (entity.getComponent("minecraft:health") && !entity.getComponent("minecraft:is_tamed")) found.push(entity);
      } catch {
        // entity left the world
      }
    }
  } catch {
    // unloaded chunk
  }
  return found;
}

/** The mob the player is looking at. @param {Player} player @param {number} reach */
function aimedMob(player, reach) {
  return player
    .getEntitiesFromViewDirection({ maxDistance: reach })
    .map((h) => h.entity)
    .find((e) => e.isValid && e.typeId !== "minecraft:player" && e.getComponent("minecraft:health"));
}

/** Where the player is aiming: a mob, else a block top, else undefined. @param {Player} player @param {number} reach */
function aimPoint(player, reach) {
  const mob = aimedMob(player, reach);
  if (mob) return mob.location;
  const hit = player.getBlockFromViewDirection({ maxDistance: reach });
  if (!hit) return undefined;
  const b = hit.block.location;
  return { x: b.x + 0.5, y: b.y + 1, z: b.z + 0.5 };
}

/** Creatures with an unusual reaction to an element: multiplier on the damage they take. */
/** @type {Record<string, Partial<Record<Element, number>>>} */
export const AFFINITY = {
  [id("cocytus")]: { ice: 0.25, fire: 1.5 },
  [id("demiurge")]: { fire: 0.25, ice: 1.5 },
  [id("fluder")]: { fire: 0.5 },
  [id("gargantua")]: { lightning: 0.5, arcane: 0.75 },
  [id("soul_eater")]: { fire: 1.25 },
  [id("narberal")]: { lightning: 0.25 },
  [id("solution")]: { fire: 1.5 },
  [id("frost_dragon")]: { ice: 0.1, fire: 1.5 },
  [id("hellhound")]: { fire: 0.1, ice: 1.5, holy: 1.25 },
  [id("shadow_demon")]: { fire: 0.5, holy: 1.5, dark: 0.5 },
  [id("evil_lord_wrath")]: { fire: 0.1, ice: 1.5, holy: 1.25 },
  [id("archangel_flame")]: { holy: 0.25, fire: 0.5, dark: 1.5 },
  [id("dominion_authority")]: { holy: 0.1, lightning: 0.5, dark: 1.5 },
  [id("skeletal_dragon")]: { ice: 0.5, holy: 1.5 },
  [id("gigant_basilisk")]: { acid: 0.25, ice: 1.5 },
  [id("frost_giant")]: { ice: 0.1, fire: 1.5 },
  [id("ghoul")]: { holy: 1.5, fire: 1.25 },
  [id("wraith")]: { holy: 1.5, dark: 0.25 },
  [id("death_cavalier")]: { holy: 1.5, dark: 0.5 },
  [id("treant_sapling")]: { fire: 1.75, acid: 0.25 },
  [id("zytl_qae")]: { fire: 1.5, acid: 0.1, ice: 0.75 },
  [id("rune_golem")]: { lightning: 0.25, fire: 0.5, acid: 1.5 },
  [id("evil_lord_envy")]: { acid: 0.25, holy: 1.75 },
  [id("brain_eater")]: { arcane: 0.25, holy: 1.75 },
  [id("kharzul")]: { holy: 1.25, fire: 0.75 }, // v11.4
  [id("garmr")]: { fire: 0.1, ice: 1.5, holy: 1.4 }, // v11.8
  [id("grakhul")]: { fire: 1.6, acid: 0.3, ice: 0.9 }, // v11.10: the side bosses of the wilds
  [id("ixtapha")]: { ice: 1.5, acid: 0.2, fire: 0.7 },
  [id("frostmane")]: { fire: 1.6, ice: 0.1, lightning: 1.2 },
  [id("nyxara")]: { ice: 0.25, fire: 1.5, holy: 1.5 },
  [id("vorghast")]: { fire: 0.1, dark: 0.5, holy: 1.5, ice: 1.25 },
  [id("evil_lord_greed")]: { fire: 0.25, holy: 1.75, ice: 1.25 },
  [id("dark_young")]: { dark: 0.25, fire: 1.5, holy: 1.25 },
  [id("jaldabaoth")]: { fire: 0.1, ice: 1.5, holy: 1.25 },
  [id("go_gin")]: { fire: 1.5 },
  [id("behemoth")]: { lightning: 0.25, acid: 1.5 },
  [id("eight_edge_assassin")]: { holy: 1.5, dark: 0.5 },
  [id("platinum_dragon_lord")]: { lightning: 0.25, ice: 0.5, dark: 1.25 },
  [id("war_troll")]: { fire: 1.5, acid: 1.5 },
  [id("vampire_bride")]: { fire: 1.25 },
  "minecraft:blaze": { fire: 0.25, ice: 1.5 },
  "minecraft:magma_cube": { fire: 0.25, ice: 1.5 },
  "minecraft:stray": { ice: 0.25, fire: 1.5 },
  "minecraft:snow_golem": { ice: 0.25, fire: 2 },
};

/**
 * Deals spell damage with elemental modifiers and side effects.
 * @param {Player} player @param {Entity} target @param {number} amount @param {Element} element
 */
function hurt(player, target, amount, element) {
  try {
    if (!target.isValid) return;
    let factor = AFFINITY[target.typeId]?.[element] ?? 1;
    if (element === "holy" && target.matches({ families: ["undead"] })) factor *= 1.5;
    if (element === "dark" && target.matches({ families: ["undead"] })) factor *= 0.25; // negative energy barely harms the dead
    const where = { x: target.location.x, y: target.location.y + 1.4, z: target.location.z };
    const dimension = target.dimension;
    target.applyDamage(Math.max(1, Math.round(amount * factor)), {
      cause: element === "fire" ? EntityDamageCause.fire : EntityDamageCause.magic,
      damagingEntity: player,
    });
    if (!target.isValid) {
      if (element === "dark" && dimension) fx.skull(dimension, where); // death magic leaves its mark over the slain
      return;
    }
    if (element === "fire") target.setOnFire(4, true);
    else if (element === "ice") target.addEffect("slowness", 4 * TICKS, { amplifier: 2 });
    else if (element === "lightning") target.addEffect("slowness", 1 * TICKS, { amplifier: 6 });
    else if (element === "acid") target.addEffect("poison", 5 * TICKS, { amplifier: 1 });
    else if (element === "dark") target.addEffect("wither", 4 * TICKS, { amplifier: 1 });
  } catch {
    // target died or left mid-spell
  }
}

/** Where a spell leaves the caster: the hand, low and to the right, never in front of the eyes (10.0.2). @param {Player} player */
function hand(player) {
  return fx.handOf(player);
}

/** Beam plus impact burst on a target point. @param {Player} player @param {Vector3} from @param {Vector3} at @param {Element} element @param {string} accent */
function strikeFx(player, from, at, element, accent) {
  fx.beam(player.dimension, from, at, element);
  fx.spark(player.dimension, at, element, 1.2);
  fx.ring(player.dimension, add(at, { x: 0, y: -0.9, z: 0 }), element, 1.4);
  particle(player.dimension, accent, at);
}

const SPARK = "minecraft:electric_spark_particle";
const CRIT = "minecraft:critical_hit_emitter";
const FLAME = "minecraft:basic_flame_particle";
const FROST = "minecraft:blue_flame_particle";
const TOTEM = "minecraft:totem_particle";
const SOUL = "minecraft:soul_particle";
const SPORE = "minecraft:villager_happy";

// --------------------------------------------------------------- spell kinds

/** Single-target bolt at the mob in view. */
/** @param {number} range @param {number} damage @param {Element} element @param {string} effect @param {string} sound */
function bolt(range, damage, element, effect, sound) {
  return (/** @type {Player} */ player, /** @type {number} */ power) => {
    const target = aimedMob(player, range);
    if (!target) return false;
    const at = add(target.location, { x: 0, y: 1, z: 0 });
    strikeFx(player, hand(player), at, element, effect);
    playSound(player.dimension, sound, at, 1.3);
    hurt(player, target, damage * power, element);
    return true;
  };
}

/** Piercing line through everything ahead. */
/** @param {number} length @param {number} damage @param {Element} element @param {string} effect @param {string} sound */
function line(length, damage, element, effect, sound) {
  return (/** @type {Player} */ player, /** @type {number} */ power) => {
    const origin = hand(player);
    const dir = player.getViewDirection();
    const struck = new Set();
    fx.beam(player.dimension, origin, add(origin, dir, length), element, 1.6);
    for (let step = 1; step <= length; step += 1.5) {
      const point = add(origin, dir, step);
      if (Math.round(step / 1.5) % 2 === 0) fx.spark(player.dimension, point, element, 0.8);
      for (const foe of foesNear(player.dimension, point, 1.8)) {
        if (struck.has(foe.id)) continue;
        struck.add(foe.id);
        particle(player.dimension, effect, add(foe.location, { x: 0, y: 1, z: 0 }));
        hurt(player, foe, damage * power, element);
      }
    }
    fx.ring(player.dimension, add(origin, dir, length), element, 2);
    playSound(player.dimension, sound, player.location, 1.4);
    return true;
  };
}

/** Lightning that jumps between nearby foes. */
/** @param {number} jumps @param {number} damage */
function chain(jumps, damage) {
  return (/** @type {Player} */ player, /** @type {number} */ power) => {
    /** @type {Entity | undefined} */
    let target = aimedMob(player, 24);
    if (!target) return false;
    const struck = new Set();
    let from = hand(player);
    for (let i = 0; i < jumps && target; i++) {
      struck.add(target.id);
      const at = add(target.location, { x: 0, y: 1, z: 0 });
      strikeFx(player, from, at, "lightning", SPARK);
      /** @type {Entity | undefined} */
      const next = foesNear(player.dimension, target.location, 7).find((f) => !struck.has(f.id));
      hurt(player, target, damage * power * Math.pow(0.85, i), "lightning");
      from = at;
      target = next;
    }
    playSound(player.dimension, "ambient.weather.lightning.impact", from, 1.5);
    return true;
  };
}

/** Area burst where the player aims, optionally after a delay and with a pull towards the centre. */
/** @param {number} radius @param {number} damage @param {Element} element @param {{ delay?: number, pull?: boolean, effect?: string, sound?: string, debuff?: [string, number, number][] }} [options] */
function burst(radius, damage, element, options = {}) {
  return (/** @type {Player} */ player, /** @type {number} */ power) => {
    const center = aimPoint(player, 40);
    if (!center) return false;
    const dimension = player.dimension;
    const accent = options.effect ?? CRIT;
    const strike = () => {
      fx.pillar(dimension, center, element, Math.min(12, 4 + radius), 1 + radius * 0.12);
      fx.nova(dimension, add(center, { x: 0, y: 0.8, z: 0 }), element, radius);
      if (radius >= 5) fx.shake(dimension, center, radius * 3, Math.min(1.2, radius * 0.1), 0.5);
      fx.ring(dimension, center, element, radius);
      fx.ring(dimension, add(center, { x: 0, y: 0.6, z: 0 }), element, radius * 0.6);
      for (let i = 0; i < 6; i++) {
        const angle = (i / 6) * Math.PI * 2;
        const rim = { x: center.x + Math.cos(angle) * radius * 0.7, y: center.y + 0.5, z: center.z + Math.sin(angle) * radius * 0.7 };
        fx.spark(dimension, rim, element, 1.3);
        particle(dimension, accent, rim);
      }
      playSound(dimension, options.sound ?? "random.explode", center, 0.7);
      if (!player.isValid) return;
      for (const foe of foesNear(dimension, center, radius)) {
        hurt(player, foe, damage * power, element);
        try {
          if (foe.isValid) for (const [effect, seconds, amplifier] of options.debuff ?? []) foe.addEffect(effect, seconds * TICKS, { amplifier });
        } catch {
          // immune
        }
        if (options.pull && foe.isValid) {
          try {
            const dx = center.x - foe.location.x;
            const dz = center.z - foe.location.z;
            const len = Math.hypot(dx, dz) || 1;
            foe.applyKnockback({ x: (dx / len) * 1.5, z: (dz / len) * 1.5 }, 0.3);
          } catch {
            // immovable
          }
        }
      }
    };
    fx.circle(dimension, center, element, radius);
    if (options.delay) {
      // Telegraph: the target circle pulses while the spell gathers, then something falls from the sky.
      const ticks = options.delay * TICKS;
      for (let t = 0; t < ticks; t += 20) {
        system.runTimeout(() => {
          fx.circle(dimension, center, element, radius);
          fx.rise(dimension, center, element, radius * 0.8);
          fx.implode(dimension, add(center, { x: 0, y: 3, z: 0 }), element, Math.min(8, radius)); // power gathering overhead
        }, t);
      }
      system.runTimeout(() => fx.fall(dimension, center, element, 10), Math.max(0, ticks - 10));
      playSound(dimension, "beacon.activate", center, 1.2);
      system.runTimeout(strike, ticks);
    } else strike();
    return true;
  };
}

/** Cone of force in front of the caster. */
/** @param {number} radius @param {number} damage @param {Element} element @param {number} push */
function cone(radius, damage, element, push) {
  return (/** @type {Player} */ player, /** @type {number} */ power) => {
    const view = player.getViewDirection();
    for (const foe of foesNear(player.dimension, player.location, radius)) {
      const dx = foe.location.x - player.location.x;
      const dz = foe.location.z - player.location.z;
      const len = Math.hypot(dx, dz) || 1;
      if ((dx / len) * view.x + (dz / len) * view.z < 0.3) continue;
      hurt(player, foe, damage * power, element);
      fx.spark(player.dimension, add(foe.location, { x: 0, y: 1, z: 0 }), element);
      try {
        if (foe.isValid) foe.applyKnockback({ x: (dx / len) * push, z: (dz / len) * push }, 0.4);
      } catch {
        // immovable
      }
    }
    for (let d = 1; d <= radius; d += 1.5) {
      system.runTimeout(() => fx.ring(player.dimension, add(player.location, { x: view.x * d, y: 0.6, z: view.z * d }), element, 0.8 + d * 0.5), Math.round(d));
    }
    playSound(player.dimension, "mob.irongolem.throw", player.location, 0.8);
    return true;
  };
}

/** Heals the caster and players within `radius`. */
/** @param {number} amount @param {number} radius */
function healing(amount, radius) {
  return (/** @type {Player} */ player, /** @type {number} */ power) => {
    const targets = radius > 0 ? player.dimension.getPlayers({ location: player.location, maxDistance: radius }) : [player];
    for (const ally of targets) {
      healPlayer(ally, amount * power);
      fx.rise(player.dimension, ally.location, "holy", 0.8);
      fx.circle(player.dimension, ally.location, "holy", 1.0);
      fx.spiral(player.dimension, () => (ally.isValid ? ally.location : undefined), "holy", 0.8, 2);
      particle(player.dimension, "minecraft:heart_particle", add(ally.location, { x: 0, y: 2.7, z: 0 }));
    }
    if (radius > 0) fx.ring(player.dimension, player.location, "holy", radius);
    playSound(player.dimension, "random.orb", player.location, 0.9);
    return true;
  };
}

/** Curse on the mob in view: effects only, no damage. */
/** @param {number} range @param {[string, number, number][]} effects [effect, seconds, amplifier] @param {string} sound */
function curse(range, effects, sound) {
  return (/** @type {Player} */ player) => {
    const target = aimedMob(player, range);
    if (!target) return false;
    for (const [effect, seconds, amplifier] of effects) target.addEffect(effect, seconds * TICKS, { amplifier });
    strikeFx(player, hand(player), add(target.location, { x: 0, y: 1, z: 0 }), "dark", SOUL);
    fx.circle(player.dimension, target.location, "dark", 1.2);
    fx.rise(player.dimension, target.location, "dark", 0.8);
    fx.beam(player.dimension, hand(player), add(target.location, { x: 0, y: 1, z: 0 }), "dark", 0.7);
    playSound(player.dimension, sound, target.location, 1.2);
    return true;
  };
}

/** Negative energy that also restores the caster. */
/** @param {number} damage @param {number} healShare @param {number} mana */
function drain(damage, healShare, mana) {
  return (/** @type {Player} */ player, /** @type {number} */ power) => {
    const target = aimedMob(player, 24);
    if (!target) return false;
    const at = add(target.location, { x: 0, y: 1, z: 0 });
    fx.spark(player.dimension, at, "dark", 1.2);
    fx.beam(player.dimension, at, hand(player), "dark");
    fx.rise(player.dimension, player.location, "dark", 0.7);
    fx.implode(player.dimension, add(player.location, { x: 0, y: 0.4, z: 0 }), "dark", 1.4);
    particle(player.dimension, SOUL, at);
    hurt(player, target, damage * power, "dark");
    const health = player.getComponent("minecraft:health");
    if (health && health.currentValue > 0) {
      health.setCurrentValue(Math.min(health.effectiveMax, health.currentValue + damage * power * healShare));
    }
    restoreMana(player, mana);
    playSound(player.dimension, "mob.wither.hurt", player.location, 1.4);
    return true;
  };
}

/** Most creatures a player may command through summoning spells and Sealing Crystals at one time. */
export const MAX_ALLIES = 4;

/** How many summoned creatures a player may command: four, and more with Legion. @param {Player} player */
export function allyLimit(player) {
  return MAX_ALLIES + skills.extraAllies(profileOf(player));
}

/**
 * Summons allied creatures that follow and fight for the player until their time runs out.
 * Returns how many appeared (0 when the player already commands as many as allowed).
 * @param {Player} player @param {string} type @param {number} count
 */
export function summonAlly(player, type, count) {
  const tag = `overlord_ally_${player.id}`;
  let present = 0;
  try {
    present = player.dimension.getEntities({ tags: [tag] }).length;
  } catch {
    // dimension unloading
  }
  const room = Math.min(count, allyLimit(player) - present);
  /** @type {Entity[]} */
  const allies = [];
  for (let i = 0; i < room; i++) {
    const angle = ((present + i) / MAX_ALLIES) * Math.PI * 2;
    const spot = { x: player.location.x + Math.cos(angle) * 2, y: player.location.y, z: player.location.z + Math.sin(angle) * 2 };
    const ally = player.dimension.spawnEntity(type, spot, { spawnEvent: `${NS}:become_summoned` });
    ally.addTag("overlord_summoned");
    ally.addTag(tag);
    fx.circle(player.dimension, spot, "arcane", 1.1);
    fx.rise(player.dimension, spot, "arcane", 0.7);
    fx.pillar(player.dimension, spot, "arcane", 2.6, 0.8);
    allies.push(ally);
  }
  // Ownership can only be set once the summoned form has been applied.
  system.runTimeout(() => {
    for (const ally of allies) {
      try {
        if (ally.isValid && player.isValid) ally.getComponent("minecraft:tameable")?.tame(player);
      } catch {
        // it still fights monsters even if it could not be bound
      }
    }
  }, 2);
  return allies.length;
}

/** Summoning spell. */
/** @param {string} type @param {number} count @param {string} sound */
function summoning(type, count, sound) {
  return (/** @type {Player} */ player) => {
    if (summonAlly(player, type, count) === 0) {
      notify(player, `§7You already command ${allyLimit(player)} summoned creatures`);
      return false;
    }
    playSound(player.dimension, sound, player.location, 1.2);
    return true;
  };
}

/** Self buff. */
/** @param {[string, number, number][]} effects [effect, seconds, amplifier] @param {Element} [color] */
function buff(effects, color = "none") {
  return (/** @type {Player} */ player) => {
    for (const [effect, seconds, amplifier] of effects) {
      player.addEffect(effect, seconds * TICKS, { amplifier, showParticles: false });
    }
    fx.spiral(player.dimension, () => (player.isValid ? player.location : undefined), color);
    fx.rise(player.dimension, player.location, color, 0.8);
    playSound(player.dimension, "random.orb", player.location, 1.3);
    return true;
  };
}

/** @param {Player} player */
function castFireball(player) {
  const dir = player.getViewDirection();
  const origin = add(fx.handOf(player), dir, 0.6);
  const ball = player.dimension.spawnEntity(id("fireball"), origin);
  const projectile = ball.getComponent("minecraft:projectile");
  const velocity = { x: dir.x * 1.8, y: dir.y * 1.8, z: dir.z * 1.8 };
  if (projectile) {
    projectile.owner = player;
    projectile.shoot(velocity, { uncertainty: 0 });
  } else ball.applyImpulse(velocity);
  fx.spark(player.dimension, origin, "fire", 1.2);
  fx.ring(player.dimension, add(origin, { x: 0, y: -0.2, z: 0 }), "fire", 0.9);
  playSound(player.dimension, "mob.ghast.fireball", origin, 1.1);
  return true;
}

const FACE = {
  [Direction.Up]: { x: 0, y: 1, z: 0 },
  [Direction.Down]: { x: 0, y: -2, z: 0 },
  [Direction.North]: { x: 0, y: 0, z: -1 },
  [Direction.South]: { x: 0, y: 0, z: 1 },
  [Direction.West]: { x: -1, y: 0, z: 0 },
  [Direction.East]: { x: 1, y: 0, z: 0 },
};

/** @param {Player} player */
function castDimensionalMove(player) {
  const hit = player.getBlockFromViewDirection({ maxDistance: 32 });
  if (!hit) return false;
  const face = FACE[hit.face] ?? FACE[Direction.Up];
  const b = hit.block.location;
  const to = { x: b.x + 0.5 + face.x, y: b.y + face.y, z: b.z + 0.5 + face.z };
  const from = player.location;
  if (!player.tryTeleport(to, { checkForBlocks: true }) && !player.tryTeleport(add(to, { x: 0, y: 1, z: 0 }), { checkForBlocks: true })) {
    return false;
  }
  // Gone from one place in a rush of gathered light, there in the next in a shaft of it.
  fx.circle(player.dimension, from, "arcane", 1.3);
  fx.blink(player.dimension, from, to, "arcane");
  fx.wash(player, { red: 0.08, green: 0.02, blue: 0.14 }, 0.3);
  playSound(player.dimension, "mob.endermen.portal", to, 1);
  return true;
}

/** @param {Player} player @param {number} power */
function castGraspHeart(player, power) {
  const target = aimedMob(player, 24);
  if (!target) return false;
  const at = add(target.location, { x: 0, y: 1, z: 0 });
  strikeFx(player, hand(player), at, "dark", SOUL);
  fx.circle(player.dimension, target.location, "dark", 1.4);
  fx.spark(player.dimension, at, "fire", 0.8); // the crushed heart
  fx.skull(player.dimension, add(at, { x: 0, y: 0.8, z: 0 }), 1.2);
  fx.beam(player.dimension, hand(player), at, "dark", 0.8);
  playSound(player.dimension, "mob.wither.hurt", at, 0.6);
  hurt(player, target, 75 * power, "dark");
  try {
    if (target.isValid) target.addEffect("slowness", 3 * TICKS, { amplifier: 6 }); // survivors are stunned
  } catch {
    // immune
  }
  return true;
}

/** @param {Player} player */
function castTimeStop(player) {
  const dimension = player.dimension;
  const center = player.location;
  for (const foe of foesNear(dimension, center, 14)) {
    try {
      foe.addEffect("slowness", 8 * TICKS, { amplifier: 6 });
      foe.addEffect("weakness", 8 * TICKS, { amplifier: 5 });
      fx.circle(dimension, foe.location, "none", 1.0);
    } catch {
      // immune
    }
  }
  for (let i = 0; i < 4; i++) {
    system.runTimeout(() => fx.ring(dimension, center, "none", 4 + i * 3.4), i * 3);
  }
  fx.circle(dimension, center, "none", 6);
  fx.wash(player, { red: 0.85, green: 0.85, blue: 0.95 }, 0.35);
  playSound(dimension, "beacon.activate", center, 0.5);
  return true;
}

/** Casting pose per spell; anything not listed points at its target. */
/** @type {Record<string, fx.Pose>} */
const POSE = {};
for (const key of ["light_healing", "heal", "reinforce_armor", "lesser_strength", "haste", "fly", "regenerate", "full_potential", "dimensional_move"]) POSE[key] = "self";
for (const key of ["summon_undead_3", "summon_angel_4", "summon_undead_5", "summon_undead_6"]) POSE[key] = "summon";
for (const key of ["bone_lance", "ice_lance", "reality_slash", "wall_of_hell"]) POSE[key] = "sweep";
for (const key of ["energy_drain", "sleep", "grasp_heart", "death"]) POSE[key] = "channel";
for (const key of ["fire_rain", "ice_pillar", "napalm", "holy_smite", "gravity_maelstrom", "sand_field_all", "meteor_fall", "nuclear_blast", "time_stop"]) POSE[key] = "raise";
POSE.shock_wave = "slam";

// -------------------------------------------------------------------- spells

/** Tier 11 is super-tier magic; tier 12 god-tier, taught only to those who have conquered the Great Tomb; tier 13 is an
 * unknown tier beyond it, taught only to those who have also mastered god-tier magic (v11.3). */
export const SUPER = 11;
export const GOD = 12;
export const UNKNOWN = 13;
/** God-tier spells one must know before an unknown tier opens. */
export const GODS_FOR_UNKNOWN = 3;

/** @type {Spell[]} */
export const SPELLS = [
  { key: "magic_arrow", name: "Magic Arrow", tier: 1, mana: 4, cooldown: 0.8, element: "arcane", help: "Bolt of force at the mob you look at.", cast: bolt(24, 7, "arcane", CRIT, "random.orb") },
  { key: "light_healing", name: "Light Healing", tier: 1, mana: 8, cooldown: 4, element: "holy", help: "Restores 3 hearts.", cast: healing(6, 0) },
  { key: "sleep", name: "Sleep", tier: 1, mana: 6, cooldown: 6, element: "none", help: "Makes one mob drowsy: it can barely move or fight for 6 seconds.", cast: curse(20, [["slowness", 6, 6], ["weakness", 6, 5]], "random.orb") },
  { key: "acid_arrow", name: "Acid Arrow", tier: 2, mana: 5, cooldown: 1.2, element: "acid", help: "Bolt of acid that poisons.", cast: bolt(24, 5, "acid", SPORE, "random.fizz") },
  { key: "shock_wave", name: "Shock Wave", tier: 2, mana: 8, cooldown: 3, element: "arcane", help: "Cone of force that throws mobs back.", cast: cone(6, 6, "arcane", 2.2) },
  { key: "reinforce_armor", name: "Reinforce Armor", tier: 2, mana: 12, cooldown: 20, element: "none", help: "Resistance I for 60 seconds.", cast: buff([["resistance", 60, 0]], "arcane") },
  { key: "lesser_strength", name: "Lesser Strength", tier: 2, mana: 12, cooldown: 20, element: "none", help: "Strength I for 60 seconds.", cast: buff([["strength", 60, 0]], "fire") },
  { key: "thunderlance", name: "Thunderlance", tier: 2, mana: 7, cooldown: 1.5, element: "lightning", help: "Lance of lightning at one mob.", cast: bolt(26, 9, "lightning", SPARK, "ambient.weather.lightning.impact") },
  { key: "fireball", name: "Fireball", tier: 3, mana: 8, cooldown: 1.5, element: "fire", help: "Explosive ball of fire.", cast: castFireball },
  { key: "lightning", name: "Lightning", tier: 3, mana: 9, cooldown: 1.5, element: "lightning", help: "Bolt that stuns for a moment.", cast: bolt(28, 13, "lightning", SPARK, "ambient.weather.lightning.impact") },
  { key: "freezing_bullet", name: "Freezing Bullet", tier: 3, mana: 9, cooldown: 1.5, element: "ice", help: "Bolt of ice that slows.", cast: bolt(28, 11, "ice", FROST, "random.glass") },
  { key: "haste", name: "Haste", tier: 3, mana: 12, cooldown: 20, element: "none", help: "Speed II for 30 seconds.", cast: buff([["speed", 30, 1]], "lightning") },
  { key: "summon_undead_3", name: "Summon Undead 3rd Tier", tier: 3, mana: 20, cooldown: 30, element: "dark", help: "Two Old Guarders fight for you for 2 minutes.", cast: summoning(id("old_guarder"), 2, "mob.wither.spawn") },
  { key: "fly", name: "Fly", tier: 3, mana: 15, cooldown: 12, element: "none", help: "Lifts you up, then lets you glide.", cast: buff([["levitation", 6, 2], ["slow_falling", 25, 0]]) },
  { key: "ice_lance", name: "Ice Lance", tier: 4, mana: 11, cooldown: 2, element: "ice", help: "Piercing lance of ice that slows.", cast: line(16, 14, "ice", FROST, "random.glass") },
  { key: "regenerate", name: "Regenerate", tier: 4, mana: 16, cooldown: 15, element: "none", help: "Regeneration II for 12 seconds.", cast: buff([["regeneration", 12, 1]], "holy") },
  { key: "holy_ray", name: "Holy Ray", tier: 4, mana: 12, cooldown: 2, element: "holy", help: "Ray of holy light; strong against undead.", cast: bolt(28, 17, "holy", TOTEM, "random.orb") },
  { key: "summon_angel_4", name: "Summon Angel 4th Tier", tier: 4, mana: 28, cooldown: 40, element: "holy", help: "An Archangel Flame fights for you for 2 minutes.", cast: summoning(id("archangel_flame"), 1, "beacon.activate") },
  { key: "paralysis", name: "Paralysis", tier: 4, mana: 10, cooldown: 6, element: "none", help: "Holds one mob almost still for 6 seconds.", cast: curse(20, [["slowness", 6, 6], ["weakness", 6, 2], ["mining_fatigue", 6, 2]], "random.orb") },
  { key: "summon_undead_5", name: "Summon Undead 5th Tier", tier: 5, mana: 30, cooldown: 45, element: "dark", help: "Two Ghouls fight for you for 2 minutes.", cast: summoning(id("ghoul"), 2, "mob.wither.spawn") },
  { key: "dragon_lightning", name: "Dragon Lightning", tier: 5, mana: 16, cooldown: 3, element: "lightning", help: "Lightning that jumps to 4 mobs.", cast: chain(4, 16) },
  { key: "dimensional_move", name: "Dimensional Move", tier: 5, mana: 14, cooldown: 3, element: "none", help: "Teleport to the block you look at (32 blocks).", cast: castDimensionalMove },
  { key: "fire_rain", name: "Fire Rain", tier: 5, mana: 18, cooldown: 4, element: "fire", help: "Burning rain where you aim (4 blocks).", cast: burst(4, 16, "fire", { effect: FLAME, sound: "mob.ghast.fireball" }) },
  { key: "sand_field_all", name: "Sand Field: All", tier: 5, mana: 18, cooldown: 8, element: "arcane", help: "Sandstorm where you aim (6 blocks): slows and weakens.", cast: burst(6, 8, "arcane", { effect: CRIT, sound: "dig.grass", debuff: [["slowness", 8, 3], ["weakness", 8, 1]] }) },
  { key: "heal", name: "Heal", tier: 6, mana: 22, cooldown: 8, element: "holy", help: "Restores 10 hearts to you and players within 8 blocks.", cast: healing(20, 8) },
  { key: "bone_lance", name: "Thousand Bone Lance", tier: 6, mana: 18, cooldown: 3, element: "arcane", help: "Volley of lances through everything ahead.", cast: line(20, 24, "arcane", CRIT, "item.trident.riptide_1") },
  { key: "ice_pillar", name: "Ice Pillar", tier: 6, mana: 20, cooldown: 4, element: "ice", help: "Pillar of ice where you aim (4 blocks).", cast: burst(4, 22, "ice", { effect: FROST, sound: "random.glass" }) },
  { key: "wall_of_hell", name: "Wall of Hell", tier: 6, mana: 20, cooldown: 4, element: "fire", help: "Wall of hellfire through everything ahead (14 blocks).", cast: line(14, 24, "fire", FLAME, "mob.ghast.fireball") },
  { key: "summon_undead_6", name: "Summon Undead 6th Tier", tier: 6, mana: 45, cooldown: 60, element: "dark", help: "A Death Knight fights for you for 5 minutes.", cast: summoning(id("death_knight"), 1, "mob.wither.spawn") },
  { key: "chain_dragon_lightning", name: "Chain Dragon Lightning", tier: 7, mana: 26, cooldown: 4, element: "lightning", help: "Lightning that jumps to 8 mobs.", cast: chain(8, 24) },
  { key: "wail_of_the_banshee", name: "Wail of the Banshee", tier: 7, mana: 26, cooldown: 6, element: "dark", help: "A shriek of the dead ahead of you (8 blocks): harms every mob and throws it back.", cast: cone(8, 18, "dark", 1.6) },
  { key: "napalm", name: "Napalm", tier: 7, mana: 24, cooldown: 4, element: "fire", help: "Pillar of fire where you aim (4 blocks).", cast: burst(4, 22, "fire", { effect: FLAME }) },
  { key: "hell_flame", name: "Hell Flame", tier: 7, mana: 28, cooldown: 5, element: "fire", help: "A small black flame that consumes one mob.", cast: bolt(30, 42, "fire", FLAME, "mob.ghast.fireball") },
  { key: "holy_smite", name: "Holy Smite", tier: 7, mana: 28, cooldown: 5, element: "holy", help: "Pillar of holy light where you aim (4 blocks).", cast: burst(4, 30, "holy", { effect: TOTEM, sound: "beacon.activate" }) },
  { key: "gravity_maelstrom", name: "Gravity Maelstrom", tier: 8, mana: 32, cooldown: 6, element: "arcane", help: "Crushing sphere that drags mobs in (5 blocks).", cast: burst(5, 32, "arcane", { pull: true }) },
  { key: "full_potential", name: "Greater Full Potential", tier: 8, mana: 30, cooldown: 45, element: "none", help: "Strength II and Speed II for 30 seconds.", cast: buff([["strength", 30, 1], ["speed", 30, 1]], "holy") },
  { key: "death", name: "Death", tier: 8, mana: 36, cooldown: 8, element: "dark", help: "Negative energy that withers one mob (weak against undead).", cast: bolt(28, 52, "dark", SOUL, "mob.wither.hurt") },
  { key: "energy_drain", name: "Energy Drain", tier: 8, mana: 30, cooldown: 6, element: "dark", help: "Drains one mob: heals you and returns some mana.", cast: drain(38, 0.3, 10) },
  { key: "vermilion_nova", name: "Vermilion Nova", tier: 9, mana: 40, cooldown: 6, element: "fire", help: "Column of flame on a single mob.", cast: bolt(32, 60, "fire", FLAME, "mob.ghast.fireball") },
  { key: "call_greater_thunder", name: "Call Greater Thunder", tier: 9, mana: 42, cooldown: 6, element: "lightning", help: "Heavy lightning that jumps to 3 mobs.", cast: chain(3, 46) },
  { key: "grasp_heart", name: "Grasp Heart", tier: 9, mana: 45, cooldown: 10, element: "dark", help: "Crushes the heart of one mob; survivors are stunned.", cast: castGraspHeart },
  { key: "reality_slash", name: "Reality Slash", tier: 10, mana: 45, cooldown: 8, element: "arcane", help: "Cuts space itself along 24 blocks.", cast: line(24, 48, "arcane", CRIT, "item.trident.riptide_1") },
  { key: "time_stop", name: "Time Stop", tier: 10, mana: 50, cooldown: 40, element: "none", help: "Freezes mobs within 14 blocks for 8 seconds.", cast: castTimeStop },
  { key: "meteor_fall", name: "Meteor Fall", tier: 10, mana: 60, cooldown: 15, element: "fire", help: "A meteor lands where you aim after 2 seconds (7 blocks).", cast: burst(7, 60, "fire", { delay: 2, effect: FLAME }) },
  { key: "nuclear_blast", name: "Nuclear Blast", tier: 10, mana: 65, cooldown: 15, element: "fire", help: "Vast explosion where you aim (8 blocks).", cast: burst(8, 55, "fire", { effect: FLAME }) },
  { key: "implosion", name: "Implosion", tier: 10, mana: 60, cooldown: 12, element: "arcane", help: "Collapses one mob from within.", cast: bolt(30, 95, "arcane", CRIT, "random.explode") },
  { key: "fallen_down", name: "Fallen Down", tier: SUPER, mana: 120, cooldown: 120, element: "holy", help: "Super-tier: a pillar of light after 3 seconds (9 blocks).", cast: burst(9, 120, "holy", { delay: 3, sound: "ambient.weather.thunder" }) },
  { key: "ia_shub_niggurath", name: "Ia Shub-Niggurath", tier: SUPER, mana: 140, cooldown: 150, element: "dark", help: "Super-tier: a black wind of death after 4 seconds (10 blocks).", cast: burst(10, 140, "dark", { delay: 4, effect: SOUL, sound: "mob.wither.spawn" }) },
  { key: "goal_of_all_life", name: "The Goal of All Life Is Death", tier: GOD, mana: 200, cooldown: 300, element: "dark", help: "God-tier (for those who have conquered the Great Tomb): a clock of twelve marks counts down for six seconds; then every lesser creature within 40 blocks dies, bosses lose a third of their health, the souls heal you and four Death Knights rise to serve you.", cast: goalOfAllLife },
  { key: "pantheon", name: "Pantheon", tier: GOD, mana: 180, cooldown: 300, element: "holy", help: "God-tier (for those who have conquered the Great Tomb): the heavens open, six Archangel Flames descend to fight for you, and for ten seconds pillars of judgement fall on your foes within 32 blocks (twice as hard on the undead and demons) while your allies are healed; then all of them are struck at once.", cast: pantheon },
  { key: "cataclysm", name: "Cataclysm", tier: GOD, mana: 200, cooldown: 300, element: "fire", help: "God-tier (for those who have conquered the Great Tomb): the sky darkens over the place you point at; thirty meteors rain down across 20 blocks, then a colossal meteor strikes its heart, leaving burning ground and a shockwave out to 26 blocks.", cast: cataclysm },
  { key: "wish_upon_a_star", name: "Wish Upon a Star", tier: SUPER, mana: 150, cooldown: 240, element: "holy", help: "Super-tier: a wish on a falling star - you and every player within 16 blocks are fully healed and shielded (Absorption IV, Resistance II for 30 s), and all your other spells are ready at once.", cast: wishUponAStar },
  { key: "creation", name: "Creation", tier: SUPER, mana: 140, cooldown: 180, element: "ice", help: "Super-tier: remakes the land where you aim - 12 blocks freeze over and everything on them is locked in ice for 8 seconds, the cold biting each second.", cast: creation },
  { key: "summon_behemoth", name: "Summon Behemoth", tier: SUPER, mana: 120, cooldown: 180, element: "fire", help: "Super-tier: two Behemoths rise from pillars of fire to fight for you for a minute, beyond your usual summons.", cast: summonBehemoth },
  { key: "requiem_of_the_41", name: "Requiem of the Forty-One", tier: GOD, mana: 220, cooldown: 300, element: "dark", help: "God-tier (for those who have conquered the Great Tomb): the banners of Ainz Ooal Gown fill the sky and forty-one beams, one for each Supreme Being, fall on your foes within 36 blocks; then all of them are struck and weakened together. Allies near fight with Strength II and Resistance for 20 seconds.", cast: requiemOfFortyOne },
  { key: "ouroboros", name: "Ouroboros", tier: GOD, mana: 200, cooldown: 300, element: "arcane", help: "God-tier (for those who have conquered the Great Tomb): the world serpent coils round 32 blocks and turns time back for your side - every ally is fully healed and cleansed - while time all but stops for your foes, crushed by the tightening coils for ten seconds.", cast: ouroboros },
  // v10.0
  { key: "astral_smite", name: "Astral Smite", tier: 8, mana: 40, cooldown: 7, element: "holy", help: "A spear of starlight on a single mob.", cast: bolt(32, 70, "holy", CRIT, "beacon.activate") },
  { key: "black_hole", name: "Black Hole", tier: SUPER, mana: 130, cooldown: 150, element: "dark", help: "Super-tier: a black hole opens where you aim, drags in everything within 9 blocks and crushes it after 3 seconds.", cast: burst(9, 150, "dark", { delay: 3, pull: true, effect: SOUL, sound: "mob.wither.spawn" }) },
  { key: "absolute_zero", name: "Absolute Zero", tier: GOD, mana: 210, cooldown: 300, element: "ice", help: "God-tier (for those who have conquered the Great Tomb): the cold of Cocytus's own floor falls over 28 blocks - every foe is frozen solid for eight seconds, the ice biting each second, and when it shatters each takes a final blow; bosses are only slowed, but still take every bite.", cast: absoluteZero },
  { key: "sword_of_damocles", name: "Sword of Damocles", tier: SUPER, mana: 130, cooldown: 150, element: "arcane", help: "Super-tier: a colossal blade falls after 4 seconds (6 blocks).", cast: burst(6, 200, "arcane", { delay: 4, sound: "random.anvil_land" }) },
  // v11.3: the highest magic (worldspells.js)
  { key: "sacred_ground", name: "Sacred Ground", tier: SUPER, mana: 130, cooldown: 150, element: "holy", help: "Super-tier: consecrates 14 blocks round you for 20 seconds - you and your allies inside are healed and shielded every second, and your foes inside burn (the undead and demons twice as hard).", cast: sacredGround },
  { key: "great_tsunami", name: "Great Tsunami", tier: SUPER, mana: 135, cooldown: 150, element: "ice", help: "Super-tier: a wall of water 12 blocks wide rolls 30 blocks ahead of you, striking every foe in its path, sweeping it away and leaving it slowed.", cast: greatTsunami },
  { key: "eclipse", name: "Eclipse", tier: GOD, mana: 210, cooldown: 300, element: "dark", help: "God-tier (for those who have conquered the Great Tomb): a black sun swallows the light over the place you point at; for twelve seconds it burns every foe within 30 blocks, hotter each second, and drags them in, then collapses on them. Your allies fight with Strength II.", cast: eclipse },
  { key: "tempest_nine_worlds", name: "Tempest of the Nine Worlds", tier: GOD, mana: 200, cooldown: 300, element: "lightning", help: "God-tier (for those who have conquered the Great Tomb): the storm of every world at once, out to 36 blocks - lightning falls on three of your foes every half second for ten seconds, leaping on to the next, and ends in one great bolt on all of them.", cast: tempestOfNineWorlds },
  { key: "last_day_of_yggdrasil", name: "The Last Day of Yggdrasil", tier: UNKNOWN, mana: 320, cooldown: 900, element: "arcane", help: "Unknown tier (beyond god-tier): the world's servers shut down. A ten-second countdown fills the sky; at zero every lesser foe within 64 blocks is erased, bosses lose seven tenths of their health, and you and your allies are fully restored and untouchable for 20 seconds as the world reboots.", cast: lastDayOfYggdrasil },
  { key: "grand_catastrophe", name: "Grand Catastrophe", tier: UNKNOWN, mana: 280, cooldown: 600, element: "fire", help: "Unknown tier (beyond god-tier), the last magic of the World Disaster: seven rifts tear open where you point and draw every foe within 24 blocks in; seven calamities fall on them - fire, ice, lightning, acid, holy, dark and arcane - each leaving its mark; then the catastrophe collapses, destroying lesser foes and taking half the life of bosses.", cast: grandCatastrophe },
  { key: "supreme_ascension", name: "Ascension of the Supreme Being", tier: UNKNOWN, mana: 300, cooldown: 900, element: "dark", help: "Unknown tier (beyond god-tier): for 45 seconds you are the Overlord - untouchable, every spell free, ready again at once and cast at its utmost (god-tier spells after 3 seconds), and an aura of death drinks the life of every foe within 10 blocks each second.", cast: supremeAscension },
];

/** Level needed to learn a tier. @param {number} tier */
export function levelForTier(tier) {
  return tier >= UNKNOWN ? 100 : tier >= GOD ? 80 : tier >= SUPER ? 70 : (tier - 1) * 6 + 1;
}

/** Data Crystals needed to learn a tier. @param {number} tier */
export function costForTier(tier) {
  return tier >= UNKNOWN ? 80 : tier >= GOD ? 48 : tier >= SUPER ? 30 : tier === 1 ? 0 : tier * 2;
}

/** @param {number} tier */
export function tierName(tier) {
  return tier >= UNKNOWN ? "Unknown tier" : tier >= GOD ? "God-tier" : tier >= SUPER ? "Super-tier" : `Tier ${tier}`;
}

const MASTERY = [0, 10, 30, 70, 150]; // casts needed for mastery levels 1-5

/** Mastery level (1-5) of a spell. @param {Player} player @param {string} key */
export function masteryOf(player, key) {
  const casts = profileOf(player).casts[key] ?? 0;
  let level = 1;
  for (let i = 0; i < MASTERY.length; i++) if (casts >= MASTERY[i]) level = i + 1;
  return level;
}

/** Ensures the spell lists are sane and the starter spell is known. @param {Player} player */
function book(player) {
  const p = profileOf(player);
  const known = new Set(SPELLS.map((s) => s.key));
  p.spells = p.spells.filter((k) => known.has(k));
  if (!p.spells.includes("magic_arrow")) p.spells.push("magic_arrow");
  while (p.slots.length < SLOTS) p.slots.push("");
  p.slots = p.slots.slice(0, SLOTS).map((k) => (p.spells.includes(k) ? k : ""));
  if (!p.slots.some((k) => k !== "")) p.slots[0] = "magic_arrow";
  if (!(p.slot >= 0 && p.slot < SLOTS) || p.slots[p.slot] === "") p.slot = Math.max(0, p.slots.findIndex((k) => k !== ""));
  return p;
}

/** @param {string} key */
function spellByKey(key) {
  return SPELLS.find((s) => s.key === key);
}

/** @param {Player} player */
function refreshHud(player) {
  const p = book(player);
  const spell = spellByKey(p.slots[p.slot]);
  setHudExtra(player, spell ? ` §7| §d${spell.name}` : "");
}

// ------------------------------------------------------------------- casting

/** `${playerId}|${spell}` -> tick when castable again. */
const ready = new Map();

/** Clears every spell's recharge for a player (the Creative Tome of Ascension). @param {Player} player */
export function resetCooldowns(player) {
  for (const key of [...ready.keys()]) if (key.startsWith(`${player.id}|`)) ready.delete(key);
}

/**
 * Wish Upon a Star: everyone near is healed and shielded, and the caster's other spells are made ready (its own
 * recharge is set as usual once the cast is done).
 * @param {Player} player
 */
function wishUponAStar(player) {
  const d = player.dimension;
  fx.pose(player, "super");
  fx.fall(d, { x: player.location.x + 2, y: player.location.y, z: player.location.z + 1 }, "holy", 12); // lands beside the caster, not through them
  fx.crown(d, player.location, "holy", 16, 2);
  fx.dome(d, player.location, "holy");
  let allies = [player];
  try {
    allies = d.getPlayers({ location: player.location, maxDistance: 16 });
  } catch {
    // alone
  }
  for (const ally of allies) {
    try {
      const health = ally.getComponent("minecraft:health");
      if (health && health.currentValue > 0) {
        if (ally.typeId === "minecraft:player") healPlayer(/** @type {Player} */ (ally), health.effectiveMax);
        else health.setCurrentValue(health.effectiveMax);
      }
      ally.addEffect("absorption", 30 * TICKS, { amplifier: 3, showParticles: false });
      ally.addEffect("resistance", 30 * TICKS, { amplifier: 1, showParticles: false });
      fx.rise(d, ally.location, "holy", 1);
    } catch {
      // gone
    }
  }
  resetCooldowns(player);
  playSound(d, "random.levelup", player.location, 0.8);
  notify(player, "§eYour wish is granted");
  return true;
}

/** Teaches every spell, god-tier included, filling free slots. Returns how many were new. @param {Player} player */
export function learnAll(player) {
  const p = book(player);
  let added = 0;
  for (const spell of SPELLS) {
    if (p.spells.includes(spell.key)) continue;
    p.spells.push(spell.key);
    added += 1;
  }
  touch(player);
  refreshHud(player);
  return added;
}

/** How many god-tier spells a player knows (an unknown tier opens at three). @param {ReturnType<typeof profileOf>} p */
function godsKnown(p) {
  return p.spells.filter((k) => spellByKey(k)?.tier === GOD).length;
}

/** Seconds until a player can cast a spell again (0 when it is ready). @param {Player} player @param {string} key */
export function waitFor(player, key) {
  return Math.max(0, Math.ceil(((ready.get(`${player.id}|${key}`) ?? 0) - system.currentTick) / TICKS));
}

/**
 * Casts the spell in the selected slot (Magic Wand).
 * @param {Player} player
 */
export function castSelected(player) {
  const p = book(player);
  const spell = spellByKey(p.slots[p.slot]);
  if (!spell) {
    notify(player, "§7No spell in this slot - open your Grimoire");
    return false;
  }
  return castSpell(player, spell);
}

/**
 * Casts any spell the player knows, slotted or not (the Grimoire's quick cast).
 * @param {Player} player @param {string} key
 */
export function castKey(player, key) {
  const p = book(player);
  const spell = spellByKey(key);
  if (!spell || !p.spells.includes(key)) return false;
  return castSpell(player, spell);
}

/** @param {Player} player @param {Spell} spell */
function castSpell(player, spell) {
  const p = book(player);
  const key = `${player.id}|${spell.key}`;
  const wait = Math.ceil(((ready.get(key) ?? 0) - system.currentTick) / TICKS);
  if (wait > 0) {
    notify(player, `§7${spell.name} ready in §f${wait}s`);
    return false;
  }
  const prof = profileOf(player);
  // Path of Tier Magic: cheaper spells, now and then a free one, and every fourth spell maximized.
  const count = (castCount.get(player.id) ?? 0) + 1;
  const maximized = skills.rank(prof, "maximize_magic") > 0 && count % 4 === 0;
  // Ascension of the Supreme Being: every spell below the unknown tier is free, ready again at once and at its utmost.
  const ascend = ascended(player) && spell.tier < UNKNOWN;
  const free = ascend || maximized || Math.random() < skills.value(prof, "overcast") / 100;
  // Yggdrasil, Staff of the World Tree (v11.4): spells cost a quarter less while it is held by one worthy of it.
  const staff = heldWeapon(player) === "world_tree_staff" && worthy(player, "world_tree_staff") ? 0.75 : 1;
  const cost = free ? 0 : Math.max(1, Math.round(spell.mana * skills.manaCostFactor(prof) * staff));
  if (!spendMana(player, cost)) return false;
  const surge = !maximized && Math.random() < skills.value(prof, "spell_surge") / 100;
  const presence = skills.rank(prof, "presence") > 0 && hasAllies(player) ? skills.value(prof, "presence") / 100 : 0;
  const power =
    spellPower(player) *
    (1 + (masteryOf(player, spell.key) - 1) * 0.08) *
    (1 + skills.elementBonus(prof, spell.element) + presence) *
    (ascend || maximized ? 1.8 : surge ? 1.6 : 1);
  let done = false;
  try {
    done = spell.cast(player, power);
  } catch (error) {
    console.warn(`[Overlord] ${spell.key} failed: ${error}`);
  }
  if (!done) {
    restoreMana(player, cost);
    notify(player, `§7${spell.name}: no target`);
    return false;
  }
  castCount.set(player.id, count);
  if (spell.key === "supreme_ascension") resetCooldowns(player); // the Overlord's every spell is ready at once
  fx.castFx(player, spell.element, spell.tier, POSE[spell.key] ?? "point");
  if (maximized || surge) {
    // The spell visibly swells: a second, larger burst of its element at the caster's hand.
    fx.nova(player.dimension, player.location, spell.element, maximized ? 2.2 : 1.4); // at the feet, not in the face
  }
  if (spell.element === "holy") radiate(player, skills.value(prof, "radiance") * 2);
  const recharge = ascend
    ? (spell.tier >= GOD ? 3 * TICKS : 0) // god-tier magic still needs a breath between invocations
    : Math.round(spell.cooldown * skills.cooldownFactor(prof) * (spell.tier >= SUPER ? skills.greatRecharge(prof) : 1) * TICKS);
  ready.set(key, system.currentTick + recharge);
  const before = masteryOf(player, spell.key);
  // Scholar: now and then a cast counts twice towards mastery.
  const study = Math.random() < skills.value(prof, "scholar") / 100 ? 2 : 1;
  p.casts[spell.key] = (p.casts[spell.key] ?? 0) + study;
  touch(player);
  const after = masteryOf(player, spell.key);
  if (after > before) {
    player.sendMessage(`§6[Overlord] §d${spell.name}§f reached mastery §e${after}§f (+${(after - 1) * 8}% power).`);
  } else notify(player, maximized ? `§d§lMaximize Magic: §r§d${spell.name}!` : surge ? `§dSpell Surge: ${spell.name}!` : `§d${spell.name}!${free ? " §7(Overcast: no mana)" : ""}`);
  return true;
}

/** Spells each player has cast, for Maximize Magic. */
/** @type {Map<string, number>} */
const castCount = new Map();

/**
 * Radiance: a holy spell heals other players and the caster's companions and summons nearby.
 * @param {Player} player @param {number} amount health restored
 */
function radiate(player, amount) {
  if (amount <= 0) return;
  try {
    const near = player.dimension.getEntities({ location: player.location, maxDistance: 6 });
    for (const ally of near) {
      if (ally.id === player.id) continue;
      const ours =
        ally.typeId === "minecraft:player" ||
        ally.hasTag(`overlord_ally_${player.id}`) ||
        (ally.typeId === id("retainer") && ally.getDynamicProperty("overlord:owner") === player.id);
      if (!ours) continue;
      const health = ally.getComponent("minecraft:health");
      if (!health || health.currentValue <= 0) continue;
      if (ally.typeId === "minecraft:player") healPlayer(/** @type {Player} */ (ally), amount);
      else health.setCurrentValue(Math.min(health.effectiveMax, health.currentValue + amount));
      fx.rise(player.dimension, ally.location, "holy", 0.6);
    }
  } catch {
    // an ally is unloading
  }
}

/**
 * Switches to the next filled spell slot (sneak + use the Magic Wand).
 * @param {Player} player
 */
export function cycleSpell(player) {
  const p = book(player);
  for (let step = 1; step <= SLOTS; step++) {
    const next = (p.slot + step) % SLOTS;
    if (p.slots[next] !== "") {
      p.slot = next;
      break;
    }
  }
  touch(player);
  refreshHud(player);
  const spell = spellByKey(p.slots[p.slot]);
  notify(player, spell ? `§dSpell: §f${spell.name} §7(${spell.mana} mana)` : "§7No spells assigned");
}

// ------------------------------------------------------------------ learning

/** @param {Player} player @param {string} itemId */
export function countItem(player, itemId) {
  const container = player.getComponent("minecraft:inventory")?.container;
  if (!container) return 0;
  let total = 0;
  for (let i = 0; i < container.size; i++) {
    const stack = container.getItem(i);
    if (stack && stack.typeId === itemId) total += stack.amount;
  }
  return total;
}

/** @param {Player} player @param {string} itemId @param {number} amount */
export function takeItem(player, itemId, amount) {
  const container = player.getComponent("minecraft:inventory")?.container;
  if (!container) return;
  let left = amount;
  for (let i = 0; i < container.size && left > 0; i++) {
    const stack = container.getItem(i);
    if (!stack || stack.typeId !== itemId) continue;
    if (stack.amount > left) {
      stack.amount -= left;
      container.setItem(i, stack);
      left = 0;
    } else {
      left -= stack.amount;
      container.setItem(i, undefined);
    }
  }
}

/**
 * A scroll or tome of a spell was used: if the player knows the spell, it counts towards its mastery.
 * @param {Player} player @param {string} key
 */
export function creditCast(player, key) {
  const p = book(player);
  if (!p.spells.includes(key)) return false;
  const before = masteryOf(player, key);
  p.casts[key] = (p.casts[key] ?? 0) + 1;
  touch(player);
  const after = masteryOf(player, key);
  if (after > before) notify(player, `§d${spellByKey(key)?.name ?? key} mastery ${after}`);
  return true;
}

/**
 * Reading a tome teaches its spell for free, once the reader's level allows that tier.
 * @param {Player} player @param {string} key
 */
export function studyTome(player, key) {
  const p = book(player);
  const spell = spellByKey(key);
  if (!spell || p.spells.includes(key) || p.level < levelForTier(spell.tier)) return false;
  p.spells.push(key);
  const free = p.slots.indexOf("");
  if (free >= 0) p.slots[free] = key;
  touch(player);
  refreshHud(player);
  try {
    player.sendMessage(`§5[Grimoire] §fStudying the tome, you have learned §d${spell.name}§f. It can now be cast with the Magic Wand as well.`);
    player.playSound("random.levelup", { volume: 1, pitch: 1.5 });
  } catch {
    // cosmetic only
  }
  return true;
}

/**
 * Tries to learn a spell. Returns a message describing the outcome.
 * @param {Player} player @param {string} key
 */
export function learnSpell(player, key) {
  const p = book(player);
  const spell = spellByKey(key);
  if (!spell) return "§7Unknown spell";
  if (p.spells.includes(key)) return `§7You already know ${spell.name}`;
  if (p.level < levelForTier(spell.tier)) return `§7${spell.name} needs level ${levelForTier(spell.tier)}`;
  if (spell.tier >= GOD && !(Array.isArray(p.bosses) && p.bosses.includes("great_tomb"))) {
    return `§7${spell.tier >= UNKNOWN ? "Unknown-tier" : "God-tier"} magic is taught only to those who have conquered the Great Tomb of Nazarick`;
  }
  if (spell.tier >= UNKNOWN && godsKnown(p) < GODS_FOR_UNKNOWN) {
    return `§7An unknown tier opens only to one who knows ${GODS_FOR_UNKNOWN} god-tier spells (you know ${godsKnown(p)})`;
  }
  const cost = costForTier(spell.tier);
  if (countItem(player, CRYSTAL) < cost) return `§7${spell.name} costs ${cost} Data Crystals`;
  takeItem(player, CRYSTAL, cost);
  p.spells.push(key);
  const free = p.slots.indexOf("");
  if (free >= 0) p.slots[free] = key;
  touch(player);
  refreshHud(player);
  try {
    player.playSound("random.levelup", { volume: 1, pitch: 1.5 });
  } catch {
    // cosmetic only
  }
  return `§aLearned §d${spell.name}§a!`;
}

// ------------------------------------------------------------------ the Grimoire (v11.3)
// One home page shows where you stand (level, mana, crystals) and your four slots, each with its element, cost and
// whether it is ready. From there: cast any spell you know straight from the book, browse your spells by tier, learn
// new ones (those you can learn right now listed first), find a spell by name, keep three loadouts of four spells, and
// the settings. Every spell has a page of its own: what it does, its cost and recharge, your mastery, and what you can
// do with it (cast it, put it in a slot, learn it).

const LOADOUTS = 3;
/** Every tier, lowest first. */
const TIERS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, SUPER, GOD, UNKNOWN];
/** @type {Record<string, string>} */
const ELEMENT_ICON = {
  fire: "textures/items/overlord/rune_of_fire", ice: "textures/items/overlord/rune_of_frost", lightning: "textures/items/overlord/rune_of_storm",
  dark: "textures/items/overlord/rune_of_shadow", holy: "textures/items/overlord/rune_of_life", arcane: "textures/items/overlord/gem_moonstone",
  acid: "textures/items/overlord/gem_jade", none: "textures/items/overlord/grimoire",
};
/** @type {Record<string, string>} */
const ELEMENT_COLOUR = { fire: "§c", ice: "§b", lightning: "§e", dark: "§5", holy: "§6", arcane: "§d", acid: "§a", none: "§7" };
const ICON = {
  wand: "textures/items/overlord/magic_wand", book: "textures/items/overlord/grimoire", crystal: "textures/items/overlord/data_crystal",
  search: "textures/items/overlord/gem_sapphire", loadout: "textures/items/overlord/royal_rune", settings: "textures/items/overlord/rune_key",
  back: "textures/items/overlord/scroll_of_teleportation", empty: "textures/items/overlord/sealing_crystal", unknown: "textures/items/overlord/orb_of_death",
};

/** The colour of a tier's name. @param {number} tier */
function tierColour(tier) {
  return tier >= UNKNOWN ? "§4" : tier >= GOD ? "§c" : tier >= SUPER ? "§6" : tier >= 10 ? "§d" : tier >= 7 ? "§b" : tier >= 4 ? "§a" : "§f";
}

/** A tier's name in its colour. @param {number} tier */
function tierLabel(tier) {
  return `${tierColour(tier)}${tierName(tier)}§r`;
}

/** Why a player cannot learn a spell yet, or "" if they can right now. @param {Player} player @param {Spell} spell */
function learnBlock(player, spell) {
  const p = book(player);
  if (p.spells.includes(spell.key)) return "known";
  if (p.level < levelForTier(spell.tier)) return `needs level ${levelForTier(spell.tier)}`;
  if (spell.tier >= GOD && !(Array.isArray(p.bosses) && p.bosses.includes("great_tomb"))) return "conquer the Great Tomb first";
  if (spell.tier >= UNKNOWN && godsKnown(p) < GODS_FOR_UNKNOWN) return `know ${GODS_FOR_UNKNOWN} god-tier spells first`;
  if (countItem(player, CRYSTAL) < costForTier(spell.tier)) return `needs ${costForTier(spell.tier)} crystals`;
  return "";
}

/** Spells the player could learn this moment. @param {Player} player */
export function learnableNow(player) {
  return SPELLS.filter((s) => learnBlock(player, s) === "");
}

/** One line on a spell's readiness. @param {Player} player @param {Spell} spell */
function readiness(player, spell) {
  const wait = waitFor(player, spell.key);
  if (wait > 0) return `§c${wait}s`;
  return (profileOf(player).mana ?? 0) >= spell.mana || ascended(player) ? "§aready" : "§9low mana";
}

/**
 * @param {ActionFormData} form @param {Player} player @param {(choice: number) => void} onChoice
 */
function show(form, player, onChoice) {
  form
    .show(player)
    .then((response) => {
      if (response.canceled || response.selection === undefined || !player.isValid) return;
      try {
        onChoice(response.selection);
      } catch (error) {
        console.warn(`[Overlord] grimoire action failed: ${error}`);
      }
    })
    .catch((error) => console.warn(`[Overlord] grimoire failed: ${error}`));
}

/**
 * Opens the Grimoire.
 * @param {Player} player
 */
export function openGrimoire(player) {
  const p = book(player);
  const learnable = learnableNow(player).length;
  const form = new ActionFormData()
    .title("§5Grimoire")
    .body(
      `§6Level ${p.level}§r   §bMana ${Math.floor(p.mana)}/${maxMana(p)}§r   §3Data Crystals ${countItem(player, CRYSTAL)}§r\n` +
        `§7Spells known: §f${p.spells.length}/${SPELLS.length}` +
        (learnable > 0 ? `   §a${learnable} you can learn now` : "") +
        (ascended(player) ? "\n§5§lAscended:§r§d spells are free and ready at once" : "") +
        "\n§7Tap a slot to change it. Cast with the Magic Wand; sneak + use the wand to switch slot."
    );
  for (let i = 0; i < SLOTS; i++) {
    const spell = spellByKey(p.slots[i]);
    if (spell) {
      form.button(
        `${i === p.slot ? "§l> " : ""}${i + 1}. ${ELEMENT_COLOUR[spell.element] ?? ""}${spell.name}§r\n` +
          `${tierLabel(spell.tier)}§8 - §7${spell.mana} mana - ${readiness(player, spell)}`,
        ELEMENT_ICON[spell.element] ?? ICON.book
      );
    } else form.button(`${i + 1}. §8Empty slot\n§7Tap to choose a spell`, ICON.empty);
  }
  form.button("§2Cast a spell now\n§7Any spell you know, straight from the book", ICON.wand);
  form.button(`§5Spellbook\n§7Your ${p.spells.length} spells, by tier`, ICON.book);
  form.button(`§3Learn spells\n${learnable > 0 ? `§a${learnable} ready to learn` : "§7Every spell, and what it needs"}`, ICON.crystal);
  form.button("§9Find a spell\n§7Search by name", ICON.search);
  form.button("§6Loadouts\n§7Save and swap sets of four spells", ICON.loadout);
  form.button("§8Settings\n§7Spell lighting, element preview", ICON.settings);
  show(form, player, (choice) => {
    if (choice < SLOTS) return openSlotTiers(player, choice);
    const rest = [() => openQuickCast(player), () => openTiers(player, "book"), () => openLearn(player), () => openSearch(player), () => openLoadouts(player), () => openSettings(player)];
    rest[choice - SLOTS]?.();
  });
}

/** Back to the home page, a moment later (so the next form can open). @param {Player} player */
function home(player) {
  system.run(() => {
    if (player.isValid) openGrimoire(player);
  });
}

/** Spells of one tier, known or not, in the book's order. @param {number} tier */
function ofTier(tier) {
  return SPELLS.filter((s) => s.tier === tier);
}

/**
 * Chooses a tier: for the spellbook (spells you know) or for learning (every spell).
 * @param {Player} player @param {"book" | "learn"} mode
 */
function openTiers(player, mode) {
  const p = book(player);
  const tiers = TIERS.filter((t) => mode === "learn" || ofTier(t).some((s) => p.spells.includes(s.key)));
  const form = new ActionFormData()
    .title(mode === "book" ? "§5Spellbook" : "§3Learn spells")
    .body(mode === "book" ? "§7Choose a tier to see your spells." : `§7Level §6${p.level}§7 - Data Crystals §3${countItem(player, CRYSTAL)}§7. Choose a tier.`);
  for (const tier of tiers) {
    const all = ofTier(tier);
    const known = all.filter((s) => p.spells.includes(s.key)).length;
    const now = all.filter((s) => learnBlock(player, s) === "").length;
    const locked = p.level < levelForTier(tier);
    form.button(
      `${tierLabel(tier)}  §7${known}/${all.length} known\n` +
        (mode === "learn" ? (locked ? `§8from level ${levelForTier(tier)}` : now > 0 ? `§a${now} to learn now - ${costForTier(tier)} crystals each` : `§7${costForTier(tier)} crystals each`) : "§7Tap to open"),
      tier >= UNKNOWN ? ICON.unknown : ICON.book
    );
  }
  form.button("Back", ICON.back);
  show(form, player, (choice) => {
    if (choice >= tiers.length) return openGrimoire(player);
    openTierSpells(player, tiers[choice], mode);
  });
}

/**
 * The spells of a tier: in the spellbook only those you know, when learning all of them with what each needs.
 * @param {Player} player @param {number} tier @param {"book" | "learn"} mode
 */
function openTierSpells(player, tier, mode) {
  const p = book(player);
  const list = ofTier(tier).filter((s) => mode === "learn" || p.spells.includes(s.key));
  const form = new ActionFormData().title(tierLabel(tier)).body(mode === "learn" ? `§7Data Crystals: §3${countItem(player, CRYSTAL)}` : "§7Tap a spell to cast it, slot it or read it.");
  for (const spell of list) {
    const block = learnBlock(player, spell);
    const status = block === "known" ? `§a${readiness(player, spell)}§8 - mastery ${masteryOf(player, spell.key)}` : block === "" ? `§eLearn now - ${costForTier(spell.tier)} crystals` : `§8${block}`;
    form.button(`${ELEMENT_COLOUR[spell.element] ?? ""}${spell.name}§r\n${status}`, ELEMENT_ICON[spell.element] ?? ICON.book);
  }
  form.button("Back", ICON.back);
  show(form, player, (choice) => {
    if (choice >= list.length) return openTiers(player, mode);
    openSpell(player, list[choice].key, () => openTierSpells(player, tier, mode));
  });
}

/**
 * A spell's own page: what it does, its cost and recharge, the player's mastery, and what can be done with it.
 * @param {Player} player @param {string} key @param {() => void} back
 */
export function openSpell(player, key, back) {
  const p = book(player);
  const spell = spellByKey(key);
  if (!spell) return back();
  const known = p.spells.includes(key);
  const casts = p.casts[key] ?? 0;
  const mastery = masteryOf(player, key);
  const next = MASTERY[mastery];
  const body =
    `${tierLabel(spell.tier)}§r - ${ELEMENT_COLOUR[spell.element] ?? ""}${spell.element === "none" ? "no element" : spell.element}§r\n` +
    `§bMana ${spell.mana}§r   §7Recharge ${spell.cooldown}s\n` +
    (known
      ? `§eMastery ${mastery}/5§7 (+${(mastery - 1) * 8}% power) - ${next === undefined ? "mastered" : `${casts}/${next} casts to the next`}\n§7Now: ${readiness(player, spell)}\n`
      : `§7Learn: level ${levelForTier(spell.tier)}, ${costForTier(spell.tier)} Data Crystals${spell.tier >= GOD ? ", the Great Tomb conquered" : ""}${spell.tier >= UNKNOWN ? `, ${GODS_FOR_UNKNOWN} god-tier spells known` : ""}\n`) +
    `\n§f${spell.help}`;
  const form = new ActionFormData().title(`${ELEMENT_COLOUR[spell.element] ?? ""}${spell.name}`).body(body);
  /** @type {(() => void)[]} */
  const actions = [];
  if (known) {
    form.button(`§2Cast it now\n${readiness(player, spell)}`, ICON.wand);
    actions.push(() => {
      castKey(player, key);
    });
    for (let i = 0; i < SLOTS; i++) {
      const there = spellByKey(p.slots[i]);
      form.button(`Put in slot ${i + 1}\n§7${there ? (there.key === key ? "§aalready here" : `now: ${there.name}`) : "empty"}`, ELEMENT_ICON[spell.element] ?? ICON.book);
      actions.push(() => {
        assign(player, i, key);
        notify(player, `§d${spell.name}§f is in slot ${i + 1}`);
        home(player);
      });
    }
  } else {
    const block = learnBlock(player, spell);
    form.button(block === "" ? `§aLearn it\n§7${costForTier(spell.tier)} Data Crystals` : `§8Cannot learn yet\n§7${block}`, ICON.crystal);
    actions.push(() => {
      notify(player, learnSpell(player, key));
      openSpell(player, key, back);
    });
  }
  form.button("Back", ICON.back);
  actions.push(back);
  show(form, player, (choice) => actions[choice]?.());
}

/** Puts a known spell in a slot (moving it if it was in another). @param {Player} player @param {number} slot @param {string} key */
export function assign(player, slot, key) {
  const p = book(player);
  if (key !== "" && !p.spells.includes(key)) return false;
  if (key !== "") {
    const other = p.slots.indexOf(key);
    if (other >= 0 && other !== slot) p.slots[other] = p.slots[slot]; // swap instead of duplicating
  }
  p.slots[slot] = key;
  if (key !== "") p.slot = slot;
  touch(player);
  refreshHud(player);
  return true;
}

/** Choosing a slot's spell: first its tier (only tiers with spells you know), then the spell. @param {Player} player @param {number} slot */
function openSlotTiers(player, slot) {
  const p = book(player);
  const tiers = TIERS.filter((t) => ofTier(t).some((s) => p.spells.includes(s.key))).reverse(); // the strongest first
  const current = spellByKey(p.slots[slot]);
  const form = new ActionFormData()
    .title(`§5Slot ${slot + 1}`)
    .body(`§7Now: ${current ? `§d${current.name}` : "§8empty"}\n§7Choose a tier, then a spell.`);
  for (const tier of tiers) form.button(`${tierLabel(tier)}\n§7${ofTier(tier).filter((s) => p.spells.includes(s.key)).length} known`, tier >= UNKNOWN ? ICON.unknown : ICON.book);
  form.button("§8Empty this slot", ICON.empty);
  form.button("Back", ICON.back);
  show(form, player, (choice) => {
    if (choice < tiers.length) return openSlotSpells(player, slot, tiers[choice]);
    if (choice === tiers.length) assign(player, slot, "");
    openGrimoire(player);
  });
}

/** @param {Player} player @param {number} slot @param {number} tier */
function openSlotSpells(player, slot, tier) {
  const p = book(player);
  const list = ofTier(tier).filter((s) => p.spells.includes(s.key));
  const form = new ActionFormData().title(`§5Slot ${slot + 1} - ${tierName(tier)}`).body("§7Choose the spell for this slot.");
  for (const spell of list) form.button(`${ELEMENT_COLOUR[spell.element] ?? ""}${spell.name}§r\n§7${spell.mana} mana - ${spell.cooldown}s - mastery ${masteryOf(player, spell.key)}`, ELEMENT_ICON[spell.element] ?? ICON.book);
  form.button("Back", ICON.back);
  show(form, player, (choice) => {
    if (choice >= list.length) return openSlotTiers(player, slot);
    assign(player, slot, list[choice].key);
    openGrimoire(player);
  });
}

/** Casting straight from the book: your slotted spells first, then any other you know, by tier. @param {Player} player */
function openQuickCast(player) {
  const p = book(player);
  const slotted = p.slots.map((k) => spellByKey(k)).filter((s) => s !== undefined);
  const form = new ActionFormData().title("§2Cast a spell now").body("§7The spell is cast where you are looking when the book closes.");
  for (const spell of slotted) form.button(`${ELEMENT_COLOUR[spell.element] ?? ""}${spell.name}§r\n${tierLabel(spell.tier)}§8 - ${readiness(player, spell)}`, ELEMENT_ICON[spell.element] ?? ICON.book);
  form.button("§5Another spell...\n§7Choose from all you know", ICON.book);
  form.button("Back", ICON.back);
  show(form, player, (choice) => {
    if (choice < slotted.length) return castKey(player, slotted[choice].key);
    if (choice === slotted.length) return openTiers(player, "book");
    openGrimoire(player);
  });
}

/** Learning: the spells you can learn right now first, then every tier. @param {Player} player */
function openLearn(player) {
  const p = book(player);
  const now = learnableNow(player);
  const form = new ActionFormData()
    .title("§3Learn spells")
    .body(`§6Level ${p.level}§r   §3Data Crystals ${countItem(player, CRYSTAL)}§r\n` + (now.length > 0 ? "§aYou can learn these right now:" : "§7Nothing you can learn this moment - see what each tier needs."));
  const shown = now.slice(0, 12);
  for (const spell of shown) form.button(`${ELEMENT_COLOUR[spell.element] ?? ""}${spell.name}§r\n${tierLabel(spell.tier)}§8 - §3${costForTier(spell.tier)} crystals`, ELEMENT_ICON[spell.element] ?? ICON.crystal);
  form.button("§3Browse every tier\n§7All spells and what they need", ICON.book);
  form.button("Back", ICON.back);
  show(form, player, (choice) => {
    if (choice < shown.length) return openSpell(player, shown[choice].key, () => openLearn(player));
    if (choice === shown.length) return openTiers(player, "learn");
    openGrimoire(player);
  });
}

/** Finds spells whose name holds the words typed. @param {string} text */
export function findSpells(text) {
  const words = text.toLowerCase().split(/\s+/).filter((w) => w.length > 0);
  if (words.length === 0) return [];
  return SPELLS.filter((s) => words.every((w) => s.name.toLowerCase().includes(w) || s.element.includes(w) || tierName(s.tier).toLowerCase().includes(w)));
}

/** @param {Player} player */
function openSearch(player) {
  new ModalFormData()
    .title("§9Find a spell")
    .textField("Name, element or tier (for example: meteor, holy, god)", "fireball")
    .show(player)
    .then((response) => {
      if (response.canceled || !response.formValues || !player.isValid) return;
      const found = findSpells(String(response.formValues[0] ?? "")).slice(0, 20);
      const form = new ActionFormData().title("§9Found").body(found.length > 0 ? `§7${found.length} spell${found.length === 1 ? "" : "s"}:` : "§7No spell by that name.");
      for (const spell of found) {
        const block = learnBlock(player, spell);
        form.button(`${ELEMENT_COLOUR[spell.element] ?? ""}${spell.name}§r\n${tierLabel(spell.tier)}§8 - ${block === "known" ? "§aknown" : block === "" ? "§elearn now" : `§8${block}`}`, ELEMENT_ICON[spell.element] ?? ICON.book);
      }
      form.button("Search again", ICON.search);
      form.button("Back", ICON.back);
      show(form, player, (choice) => {
        if (choice < found.length) return openSpell(player, found[choice].key, () => openSearch(player));
        if (choice === found.length) return openSearch(player);
        openGrimoire(player);
      });
    })
    .catch((error) => console.warn(`[Overlord] grimoire search failed: ${error}`));
}

/** A player's saved loadouts, made sane. @param {Player} player */
function loadoutsOf(player) {
  const p = book(player);
  if (!Array.isArray(p.loadouts)) p.loadouts = [];
  while (p.loadouts.length < LOADOUTS) p.loadouts.push([]);
  p.loadouts = p.loadouts.slice(0, LOADOUTS).map((l) => (Array.isArray(l) ? l.slice(0, SLOTS).map((k) => (p.spells.includes(k) ? k : "")) : []));
  return p.loadouts;
}

/** Saves the four slots as a loadout. @param {Player} player @param {number} n */
export function saveLoadout(player, n) {
  const p = book(player);
  loadoutsOf(player)[n] = p.slots.slice();
  touch(player);
}

/** Puts a saved loadout into the four slots. Returns false if it is empty. @param {Player} player @param {number} n */
export function useLoadout(player, n) {
  const p = book(player);
  const set = loadoutsOf(player)[n];
  if (!set || !set.some((k) => k !== "")) return false;
  p.slots = Array.from({ length: SLOTS }, (_, i) => set[i] ?? "");
  p.slot = Math.max(0, p.slots.findIndex((k) => k !== ""));
  touch(player);
  refreshHud(player);
  return true;
}

/** @param {Player} player */
function openLoadouts(player) {
  const sets = loadoutsOf(player);
  const form = new ActionFormData().title("§6Loadouts").body("§7Keep up to three sets of four spells - one for bosses, one for crowds, one for healing - and swap in a tap.");
  sets.forEach((set, n) => {
    const names = set.map((k) => spellByKey(k)?.name).filter((x) => x !== undefined);
    form.button(`§6Loadout ${n + 1}\n§7${names.length > 0 ? names.join(", ") : "empty"}`, ICON.loadout);
  });
  form.button("Back", ICON.back);
  show(form, player, (choice) => {
    if (choice >= sets.length) return openGrimoire(player);
    const n = choice;
    const filled = sets[n].some((k) => k !== "");
    const sub = new ActionFormData().title(`§6Loadout ${n + 1}`).body(filled ? `§7${sets[n].map((k) => spellByKey(k)?.name ?? "empty").join("\n")}` : "§7This loadout is empty.");
    if (filled) sub.button("§aUse this loadout\n§7Puts these spells in your slots", ICON.wand);
    sub.button("§6Save my slots here\n§7Keeps the four spells you have now", ICON.loadout);
    sub.button("Back", ICON.back);
    show(sub, player, (pick) => {
      const actions = [...(filled ? [() => notify(player, useLoadout(player, n) ? `§6Loadout ${n + 1} ready` : "§7That loadout is empty")] : []), () => {
        saveLoadout(player, n);
        notify(player, `§6Your slots are saved as loadout ${n + 1}`);
      }];
      if (pick < actions.length) actions[pick]();
      openLoadouts(player);
    });
  });
}

/** @param {Player} player */
function openSettings(player) {
  const form = new ActionFormData().title("§8Settings");
  form.button(`Spell lighting: ${fx.lightsEnabled() ? "§aon" : "§coff"}\n§7Spells light up their surroundings`, ICON.settings);
  form.button("Preview the eight elements\n§7Shows each element's effects around you", ICON.book);
  form.button("Back", ICON.back);
  show(form, player, (choice) => {
    if (choice === 0) {
      fx.setLights(!fx.lightsEnabled());
      if (!fx.lightsEnabled()) fx.dim(true);
      notify(player, fx.lightsEnabled() ? "§eSpells now light their surroundings" : "§7Spell lighting is off for this world");
      openSettings(player);
    } else if (choice === 1) fx.showcase(player);
    else openGrimoire(player);
  });
}

// -------------------------------------------------------------------- setup

world.afterEvents.playerSpawn.subscribe((event) => {
  const player = event.player;
  system.runTimeout(() => {
    try {
      if (!player.isValid) return;
      refreshHud(player);
      if (event.initialSpawn && !player.hasTag("overlord_grimoire_given")) {
        player.addTag("overlord_grimoire_given");
        giveItem(player, id("grimoire"), 1);
        giveItem(player, id("magic_wand"), 1);
        player.sendMessage("§6[Overlord] §fYou received a §dGrimoire§f and a §dMagic Wand§f. Learn tier magic in the Grimoire and cast it with the wand.");
      }
    } catch {
      // player left before setup
    }
  }, 3 * TICKS);
});

world.afterEvents.playerLeave.subscribe((event) => {
  for (const key of [...ready.keys()]) if (key.startsWith(`${event.playerId}|`)) ready.delete(key);
});
