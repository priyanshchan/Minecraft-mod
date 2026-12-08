// Overlord: Tomb of Nazarick - the highest magic of v11.3.
//
// Two spells of an unknown tier, beyond even god-tier magic, and two more each of god-tier and super-tier
// (spells.js holds their entries and the rules for learning them):
//
// - The Last Day of Yggdrasil (unknown tier): the world's own end. A ten-second shutdown counts down in the sky;
//   at zero every lesser foe within 64 blocks is erased, bosses lose seven tenths of their health and are left
//   reeling, and the caster's side is restored in full and untouchable for twenty seconds as the world reboots.
// - Ascension of the Supreme Being (unknown tier): for 45 seconds the caster becomes the Overlord - untouchable,
//   every spell free, ready at once and cast at its utmost (spells.js asks `ascended`), and an aura of death that
//   drinks the life of every foe within 10 blocks each second.
// - Grand Catastrophe (unknown tier, v11.4): the last magic of the World Disaster. Seven rifts tear open round the
//   place the caster points at and draw every foe within 24 blocks in; seven calamities fall on them, one of each
//   element, each leaving its mark; then the catastrophe collapses - lesser foes are destroyed and bosses lose half
//   their life.
// - Eclipse (god-tier): a black sun swallows the light over the place the caster points at; for twelve seconds it
//   burns every foe within 30 blocks and drags them in, then collapses on them.
// - Tempest of the Nine Worlds (god-tier): a storm out to 36 blocks; lightning falls on the caster's foes every half
//   second for ten seconds, leaping between them, and ends in one bolt on all of them at once.
// - Sacred Ground (super-tier): 14 blocks round the caster are consecrated for 20 seconds - allies inside are healed
//   and shielded each second, foes inside burn (the undead and demons twice as hard).
// - Great Tsunami (super-tier): a wall of water 12 blocks wide rolls 30 blocks ahead, striking and sweeping away every
//   foe in its path and leaving them slowed.
import { system } from "@minecraft/server";
import { healPlayer, notify, restoreMana } from "./rpg.js";
import * as fx from "./vfx.js";
import { aimed, cinematic, foesNear, invocation, isBoss, playersNear, proclaim, smite, sound, up } from "./godspells.js";

const NS = "overlord";
const id = (/** @type {string} */ name) => `${NS}:${name}`;
const TICKS = 20;

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */

/** @param {Entity} e @param {string} name @param {number} seconds @param {number} amplifier */
function effect(e, name, seconds, amplifier) {
  try {
    e.addEffect(name, Math.round(seconds * TICKS), { amplifier, showParticles: false });
  } catch {
    // immune, or gone
  }
}

/** Restores a creature or player to full health. @param {Entity} e */
function restore(e) {
  try {
    const health = e.getComponent("minecraft:health");
    if (!health || health.currentValue <= 0) return;
    if (e.typeId === "minecraft:player") healPlayer(/** @type {Player} */ (e), health.effectiveMax);
    else health.setCurrentValue(health.effectiveMax);
  } catch {
    // gone
  }
}

/** Heals a creature or player a little. @param {Entity} e @param {number} amount */
function mend(e, amount) {
  try {
    const health = e.getComponent("minecraft:health");
    if (!health || health.currentValue <= 0) return;
    if (e.typeId === "minecraft:player") healPlayer(/** @type {Player} */ (e), amount);
    else health.setCurrentValue(Math.min(health.effectiveMax, health.currentValue + amount));
  } catch {
    // gone
  }
}

/** The caster's side near a point: players, and the caster's companions and summons. @param {Player} caster @param {Vector3} at @param {number} radius */
function alliesNear(caster, at, radius) {
  /** @type {Entity[]} */
  const out = [...playersNear(caster.dimension, at, radius)];
  /** @type {Entity[]} */
  let near = [];
  try {
    near = caster.dimension.getEntities({ location: at, maxDistance: radius });
  } catch {
    // unloaded
  }
  for (const e of near) {
    try {
      if (e.typeId === "minecraft:player") continue;
      const ours = e.hasTag(`overlord_ally_${caster.id}`) || (e.typeId === id("retainer") && e.getDynamicProperty("overlord:owner") === caster.id);
      if (ours) out.push(e);
    } catch {
      // this one is unloading
    }
  }
  return out;
}

/** Throws an entity along a direction. @param {Entity} e @param {number} dx @param {number} dz @param {number} strength @param {number} lift */
function shove(e, dx, dz, strength, lift) {
  try {
    const length = Math.hypot(dx, dz) || 1;
    e.applyKnockback({ x: (dx / length) * strength, z: (dz / length) * strength }, lift);
  } catch {
    // immovable
  }
}

/** Whether holy light burns a creature twice as hard. @param {Entity} e */
function holyBane(e) {
  try {
    return e.matches({ families: ["undead"] }) || e.matches({ families: ["demon"] });
  } catch {
    return false;
  }
}

// ======================================================================= unknown tier

// --------------------------------------------------------------- The Last Day of Yggdrasil

const SHUTDOWN = 10; // seconds of countdown
const END_RADIUS = 64;

/**
 * The Last Day of Yggdrasil.
 * @param {Player} caster @param {number} power
 */
export function lastDayOfYggdrasil(caster, power) {
  const d = caster.dimension;
  const centre = { ...caster.location };
  invocation(caster, "arcane");
  invocation(caster, "dark");
  proclaim(caster, "§4§lThe Last Day of Yggdrasil", "§7The world's servers are shutting down", "Unknown tier");
  cinematic(caster, centre, SHUTDOWN + 5, 20, 16);
  effect(caster, "resistance", SHUTDOWN + 2, 4); // the caster cannot be stopped while the world ends
  // Everything that will be erased is held in place.
  for (const foe of foesNear(caster, centre, END_RADIUS)) {
    effect(foe, "slowness", SHUTDOWN + 2, 4);
    effect(foe, "weakness", SHUTDOWN + 2, 3);
  }
  // The countdown: the number in the sky for everyone near, the world greying a little more each second.
  for (let i = 0; i < SHUTDOWN; i++) {
    const left = SHUTDOWN - i;
    system.runTimeout(() => {
      if (!caster.isValid) return;
      for (const p of playersNear(d, centre, END_RADIUS + 32)) {
        try {
          p.onScreenDisplay.setTitle(`§4§l${left}`, { subtitle: "§7SERVER SHUTDOWN", fadeInDuration: 0, stayDuration: 16, fadeOutDuration: 4 });
        } catch {
          // the player left
        }
        fx.wash(p, { red: 0.3 - i * 0.02, green: 0.3 - i * 0.02, blue: 0.32 - i * 0.02 }, 0.9);
      }
      sound(d, "note.bell", centre, 0.5 + i * 0.05, 6);
      sound(d, "ambient.weather.thunder", centre, 1.6 - i * 0.05, 2);
      // The world comes apart: rings grow out across the land, pillars of static stand up and the sky cracks.
      fx.ring(d, centre, i % 2 ? "arcane" : "dark", 6 + i * 5.8);
      fx.circle(d, up(centre, 26), "arcane", 6 + i * 2);
      for (let k = 0; k < 4; k++) {
        const a = Math.random() * Math.PI * 2;
        const r = 6 + Math.random() * (END_RADIUS - 10);
        const spot = { x: centre.x + Math.cos(a) * r, y: centre.y, z: centre.z + Math.sin(a) * r };
        fx.pillar(d, spot, k % 2 ? "arcane" : "dark", 18 + i, 1.6);
        fx.beam(d, up(spot, 30), up(spot, 0.5), "arcane", 0.8);
      }
      fx.shake(d, centre, END_RADIUS, 0.2 + i * 0.08, 0.9);
    }, i * TICKS);
  }
  // Zero.
  system.runTimeout(() => {
    if (!caster.isValid) return;
    for (const p of playersNear(d, centre, END_RADIUS + 32)) {
      try {
        p.onScreenDisplay.setTitle("§4§l0", { subtitle: "§cThe world ends", fadeInDuration: 0, stayDuration: 30, fadeOutDuration: 10 });
      } catch {
        // the player left
      }
      fx.wash(p, { red: 0, green: 0, blue: 0 }, 1.6);
    }
    sound(d, "mob.wither.death", centre, 0.4, 8);
    sound(d, "random.explode", centre, 0.3, 8);
    fx.dome(d, centre, "dark");
    fx.dome(d, centre, "arcane");
    for (let r = 4; r <= END_RADIUS; r += 6) system.runTimeout(() => fx.ring(d, centre, "dark", r), r / 3);
    fx.shake(d, centre, END_RADIUS + 16, 2, 1.6);
    let erased = 0;
    for (const foe of foesNear(caster, centre, END_RADIUS)) {
      const at = up(foe.location, 1);
      if (isBoss(foe)) {
        const health = foe.getComponent("minecraft:health");
        smite(caster, foe, (health?.effectiveMax ?? 0) * 0.7 * Math.min(1.4, Math.max(1, power)));
        effect(foe, "slowness", 12, 3);
        effect(foe, "weakness", 12, 3);
        fx.pillar(d, foe.location, "dark", 30, 3);
      } else {
        smite(caster, foe, 1e6);
        erased += 1;
      }
      fx.skull(d, up(at, 1.2), 1.2);
      fx.puff(d, "wisp", at, "arcane", 1.4);
    }
    // The reboot: the caster's side is restored and cannot be touched while the world finds itself again.
    system.runTimeout(() => {
      if (!caster.isValid) return;
      for (const ally of alliesNear(caster, centre, 40)) {
        restore(ally);
        effect(ally, "resistance", 20, 4);
        effect(ally, "absorption", 30, 4);
        fx.rise(d, ally.location, "holy", 1.2);
      }
      restoreMana(caster, 100000);
      for (const p of playersNear(d, centre, END_RADIUS + 32)) {
        fx.wash(p, { red: 1, green: 1, blue: 1 }, 0.8);
        try {
          p.onScreenDisplay.setTitle("§f§lREBOOT", { subtitle: "§7The world begins again", fadeInDuration: 4, stayDuration: 30, fadeOutDuration: 16 });
        } catch {
          // the player left
        }
      }
      fx.dome(d, centre, "holy");
      sound(d, "beacon.activate", centre, 1.4, 6);
      notify(caster, `§5${erased} foe${erased === 1 ? "" : "s"} erased with the world`);
    }, 30);
  }, SHUTDOWN * TICKS);
  return true;
}

// ---------------------------------------------------------- Ascension of the Supreme Being

const ASCENSION = 45; // seconds
const AURA = 10; // blocks

/** player id -> tick the ascension ends */
const ascensions = new Map();

/** Whether a player is ascended (spells.js makes their spells free, ready at once and at their utmost). @param {Player} player */
export function ascended(player) {
  return (ascensions.get(player.id) ?? 0) > system.currentTick;
}

/**
 * Ascension of the Supreme Being.
 * @param {Player} caster @param {number} power
 */
export function supremeAscension(caster, power) {
  const d = caster.dimension;
  invocation(caster, "dark");
  proclaim(caster, "§5§lAscension of the Supreme Being", "§dThe Overlord walks among them", "Unknown tier");
  ascensions.set(caster.id, system.currentTick + ASCENSION * TICKS);
  for (const [name, amplifier] of /** @type {[string, number][]} */ ([
    ["resistance", 4], ["regeneration", 2], ["strength", 2], ["speed", 1], ["fire_resistance", 0], ["night_vision", 0], ["jump_boost", 1], ["slow_falling", 0],
  ])) effect(caster, name, ASCENSION, amplifier);
  restoreMana(caster, 100000);
  for (const p of playersNear(d, caster.location, 48)) fx.wash(p, { red: 0.35, green: 0, blue: 0.5 }, 1.4);
  sound(d, "mob.wither.spawn", caster.location, 0.6, 6);
  // The aura: each second it drinks from every foe near, and the crown of the Overlord burns over the caster.
  for (let s = 1; s <= ASCENSION; s++) {
    system.runTimeout(() => {
      if (!caster.isValid || !ascended(caster)) return;
      const at = caster.location;
      fx.crown(d, at, "dark", 3.2, 1.6);
      if (s % 2 === 0) fx.circle(d, at, "dark", AURA);
      if (s % 5 === 0) fx.spiral(d, () => (caster.isValid ? caster.location : undefined), "dark", 1.2, 3);
      let drunk = 0;
      for (const foe of foesNear(caster, at, AURA)) {
        smite(caster, foe, 14 * power);
        fx.beam(d, up(foe.location, 1), up(at, 1.4), "dark", 0.6);
        drunk += 1;
      }
      if (drunk > 0) mend(caster, drunk * 2);
    }, s * TICKS);
  }
  system.runTimeout(() => {
    if (!caster.isValid) return;
    ascensions.delete(caster.id);
    fx.implode(d, up(caster.location, 1), "dark", 2.5);
    notify(caster, "§7Your ascension fades");
  }, ASCENSION * TICKS + 2);
  notify(caster, `§5For ${ASCENSION} seconds your spells are free, ready at once and at their utmost`);
  return true;
}

// ------------------------------------------------------------------------ Grand Catastrophe (v11.4)

const CATASTROPHE_RADIUS = 24;
/** The seven calamities, in the order they fall. */
const CALAMITIES = ["fire", "ice", "lightning", "acid", "holy", "dark", "arcane"];
const CALAMITY_EVERY = 12; // ticks
const CALAMITY_HARM = 40;
const CATASTROPHE_AT = 30 + CALAMITIES.length * CALAMITY_EVERY + 10; // ticks until the collapse

/** What each calamity leaves on a foe it strikes. @param {Entity} foe @param {string} element */
function scar(foe, element) {
  if (element === "fire") {
    try {
      foe.setOnFire(4, true);
    } catch {
      // fireproof
    }
  } else if (element === "ice") effect(foe, "slowness", 4, 4);
  else if (element === "lightning") effect(foe, "slowness", 1, 6);
  else if (element === "acid") effect(foe, "poison", 6, 2);
  else if (element === "dark") effect(foe, "wither", 6, 1);
  else if (element === "arcane") effect(foe, "weakness", 8, 2);
}

/**
 * Grand Catastrophe.
 * @param {Player} caster @param {number} power
 */
export function grandCatastrophe(caster, power) {
  const d = caster.dimension;
  const target = aimed(caster);
  invocation(caster, "fire");
  invocation(caster, "arcane");
  proclaim(caster, "§c§lGrand Catastrophe", "§6The last magic of the World Disaster", "Unknown tier");
  cinematic(caster, target, Math.ceil(CATASTROPHE_AT / TICKS) + 4, 22, 16);
  effect(caster, "resistance", 10, 3);
  for (const p of playersNear(d, target, 64)) fx.wash(p, { red: 0.4, green: 0.1, blue: 0.05 }, 1.2);
  sound(d, "mob.wither.spawn", target, 0.5, 6);
  // The rifts: a pillar of each element round the place, and every foe within is drawn in and bound.
  CALAMITIES.forEach((element, i) => {
    const a = (i * Math.PI * 2) / CALAMITIES.length;
    fx.pillar(d, { x: target.x + Math.cos(a) * 14, y: target.y, z: target.z + Math.sin(a) * 14 }, element, 26, 2);
  });
  fx.ring(d, target, "fire", CATASTROPHE_RADIUS);
  fx.circle(d, up(target, 24), "arcane", 10);
  for (const foe of foesNear(caster, target, CATASTROPHE_RADIUS)) {
    effect(foe, "slowness", CATASTROPHE_AT / TICKS + 1, 3);
    shove(foe, target.x - foe.location.x, target.z - foe.location.z, 1.2, 0.2);
  }
  // The seven calamities.
  CALAMITIES.forEach((element, i) => {
    system.runTimeout(() => {
      if (!caster.isValid) return;
      for (const foe of foesNear(caster, target, CATASTROPHE_RADIUS)) {
        smite(caster, foe, CALAMITY_HARM * power * (element === "holy" && holyBane(foe) ? 2 : 1));
        scar(foe, element);
        fx.pillar(d, foe.location, element, 10, 1.4);
      }
      fx.nova(d, up(target, 0.5), element, CATASTROPHE_RADIUS * 0.6);
      fx.ring(d, target, element, CATASTROPHE_RADIUS);
      fx.fall(d, up(target, 0.5), element, 8, 3);
      fx.shake(d, target, 48, 0.4 + i * 0.1, 0.5);
      sound(d, element === "lightning" ? "ambient.weather.lightning.impact" : element === "ice" ? "random.glass" : "random.explode", target, 0.6 + i * 0.08, 6);
    }, 30 + i * CALAMITY_EVERY);
  });
  // The collapse.
  system.runTimeout(() => {
    if (!caster.isValid) return;
    let destroyed = 0;
    for (const foe of foesNear(caster, target, CATASTROPHE_RADIUS)) {
      const max = foe.getComponent("minecraft:health")?.effectiveMax ?? 20;
      smite(caster, foe, max * 0.5 + 150 * power);
      if (!foe.isValid || (foe.getComponent("minecraft:health")?.currentValue ?? 0) <= 0) destroyed += 1;
      fx.skull(d, up(foe.location, 2), 1.1);
    }
    fx.dome(d, target, "fire");
    fx.dome(d, target, "arcane");
    for (let r = 4; r <= CATASTROPHE_RADIUS + 8; r += 4) system.runTimeout(() => fx.ring(d, target, r % 8 ? "fire" : "arcane", r), r / 2);
    fx.shake(d, target, 72, 2, 1.4);
    for (const p of playersNear(d, target, 64)) fx.wash(p, { red: 1, green: 0.75, blue: 0.5 }, 1);
    sound(d, "random.explode", target, 0.3, 8);
    sound(d, "mob.enderdragon.growl", target, 0.4, 6);
    notify(caster, `§cGrand Catastrophe§7: ${destroyed} destroyed`);
  }, CATASTROPHE_AT);
  return true;
}

// =========================================================================== god-tier

// --------------------------------------------------------------------------- Eclipse

const ECLIPSE = 12; // seconds the black sun burns
const ECLIPSE_RADIUS = 30;

/**
 * Eclipse.
 * @param {Player} caster @param {number} power
 */
export function eclipse(caster, power) {
  const d = caster.dimension;
  const target = aimed(caster);
  const sun = up(target, 18);
  invocation(caster, "dark");
  proclaim(caster, "§0§lEclipse", "§8The sun goes out");
  cinematic(caster, target, ECLIPSE + 4, 18, 14);
  for (const ally of alliesNear(caster, caster.location, 32)) {
    effect(ally, "strength", ECLIPSE + 5, 1);
    effect(ally, "night_vision", ECLIPSE + 5, 0);
  }
  for (const p of playersNear(d, target, 64)) fx.wash(p, { red: 0.05, green: 0, blue: 0.1 }, 2.5);
  sound(d, "mob.enderdragon.growl", target, 0.3, 6);
  for (let s = 0; s < ECLIPSE; s++) {
    system.runTimeout(() => {
      if (!caster.isValid) return;
      // The black sun, its corona of flame, and its shadow over the land.
      fx.implode(d, sun, "dark", 4 + s * 0.2);
      fx.circle(d, sun, "fire", 6 + (s % 3));
      fx.ring(d, sun, "dark", 8);
      fx.circle(d, target, "dark", ECLIPSE_RADIUS);
      sound(d, "mob.wither.ambient", target, 0.4 + s * 0.03, 5);
      for (const foe of foesNear(caster, target, ECLIPSE_RADIUS)) {
        smite(caster, foe, 18 * power * (1 + s * 0.06)); // it burns hotter the longer it hangs
        fx.beam(d, sun, up(foe.location, 1), "dark", 0.7);
        shove(foe, target.x - foe.location.x, target.z - foe.location.z, 0.9, 0.25); // drawn towards the sun
        try {
          foe.setOnFire(2, true);
        } catch {
          // fireproof
        }
      }
    }, 20 + s * TICKS);
  }
  // The collapse.
  system.runTimeout(() => {
    if (!caster.isValid) return;
    for (let k = 0; k < 6; k++) system.runTimeout(() => fx.fall(d, up(target, 0.5), "dark", 10 - k, 2), k * 2);
    fx.dome(d, target, "dark");
    fx.dome(d, target, "fire");
    for (let r = 4; r <= ECLIPSE_RADIUS; r += 5) system.runTimeout(() => fx.ring(d, target, "dark", r), r / 3);
    fx.shake(d, target, 64, 1.6, 1.2);
    for (const p of playersNear(d, target, 64)) fx.wash(p, { red: 1, green: 0.6, blue: 0.2 }, 1);
    sound(d, "random.explode", target, 0.4, 8);
    for (const foe of foesNear(caster, target, ECLIPSE_RADIUS)) {
      smite(caster, foe, 120 * power);
      fx.skull(d, up(foe.location, 2), 1);
    }
  }, 20 + ECLIPSE * TICKS + 6);
  return true;
}

// ---------------------------------------------------------------- Tempest of the Nine Worlds

const STRIKES = 20; // every half second
const TEMPEST_RADIUS = 36;

/**
 * Tempest of the Nine Worlds.
 * @param {Player} caster @param {number} power
 */
export function tempestOfNineWorlds(caster, power) {
  const d = caster.dimension;
  const centre = { ...caster.location };
  invocation(caster, "lightning");
  proclaim(caster, "§b§lTempest of the Nine Worlds", "§3The storm of every world at once");
  cinematic(caster, centre, STRIKES / 2 + 5, 16, 14);
  effect(caster, "speed", 25, 1);
  for (let i = 0; i < 5; i++) {
    system.runTimeout(() => {
      fx.circle(d, up(centre, 28), "lightning", 24 - i * 3);
      fx.ring(d, centre, "lightning", TEMPEST_RADIUS);
      sound(d, "ambient.weather.thunder", centre, 0.5 + i * 0.1, 6);
    }, i * 8);
  }
  for (let i = 0; i < STRIKES; i++) {
    system.runTimeout(() => {
      if (!caster.isValid) return;
      const foes = foesNear(caster, centre, TEMPEST_RADIUS);
      // three bolts at random foes, each leaping on to the nearest other one
      for (let k = 0; k < 3 && foes.length > 0; k++) {
        const foe = foes.splice(Math.floor(Math.random() * foes.length), 1)[0];
        fx.beam(d, up(foe.location, 30), up(foe.location, 0.5), "lightning", 1.4);
        fx.flash(d, up(foe.location, 1), "lightning", 1.4);
        fx.light(d, up(foe.location, 1), 15, 6);
        smite(caster, foe, 26 * power);
        effect(foe, "slowness", 2, 2);
        sound(d, "ambient.weather.lightning.impact", foe.location, 0.9 + Math.random() * 0.4, 5);
        const next = foes.slice().sort((a, b) => Math.hypot(a.location.x - foe.location.x, a.location.z - foe.location.z) - Math.hypot(b.location.x - foe.location.x, b.location.z - foe.location.z))[0];
        if (next && Math.hypot(next.location.x - foe.location.x, next.location.z - foe.location.z) < 10) {
          fx.beam(d, up(foe.location, 1), up(next.location, 1), "lightning", 0.9);
          smite(caster, next, 12 * power);
        }
      }
    }, 30 + i * 10);
  }
  // The last bolt, on all of them.
  system.runTimeout(() => {
    if (!caster.isValid) return;
    for (const foe of foesNear(caster, centre, TEMPEST_RADIUS)) {
      fx.pillar(d, foe.location, "lightning", 28, 2.4);
      fx.nova(d, up(foe.location, 0.5), "lightning", 3);
      smite(caster, foe, 90 * power);
      effect(foe, "slowness", 6, 3);
    }
    fx.dome(d, centre, "lightning");
    for (const p of playersNear(d, centre, 64)) fx.wash(p, { red: 0.85, green: 0.95, blue: 1 }, 0.8);
    fx.shake(d, centre, 64, 1.4, 1);
    sound(d, "ambient.weather.thunder", centre, 0.4, 8);
  }, 30 + STRIKES * 10 + 6);
  return true;
}

// ======================================================================== super-tier

// ----------------------------------------------------------------------- Sacred Ground

const SACRED = 20; // seconds
const SACRED_RADIUS = 14;

/**
 * Sacred Ground.
 * @param {Player} caster @param {number} power
 */
export function sacredGround(caster, power) {
  const d = caster.dimension;
  const centre = { ...caster.location };
  proclaim(caster, "§e§lSacred Ground", "§fThis land is consecrated", "Super-tier");
  fx.crown(d, centre, "holy", 12, 2);
  sound(d, "beacon.activate", centre, 1.1, 5);
  for (let s = 0; s < SACRED; s++) {
    system.runTimeout(() => {
      if (!caster.isValid) return;
      fx.circle(d, centre, "holy", SACRED_RADIUS);
      if (s % 2 === 0) fx.ring(d, centre, "holy", SACRED_RADIUS - 0.5);
      for (let k = 0; k < 3; k++) {
        const a = Math.random() * Math.PI * 2;
        const r = Math.random() * SACRED_RADIUS;
        fx.rise(d, { x: centre.x + Math.cos(a) * r, y: centre.y, z: centre.z + Math.sin(a) * r }, "holy", 0.8);
      }
      for (const ally of alliesNear(caster, centre, SACRED_RADIUS)) {
        mend(ally, 3);
        effect(ally, "resistance", 2, 0);
      }
      for (const foe of foesNear(caster, centre, SACRED_RADIUS)) {
        smite(caster, foe, 8 * power * (holyBane(foe) ? 2 : 1));
        fx.flash(d, up(foe.location, 1), "holy", 0.7);
      }
    }, s * TICKS);
  }
  return true;
}

// ----------------------------------------------------------------------- Great Tsunami

const WAVE_LENGTH = 30; // blocks the wave rolls
const WAVE_WIDTH = 12;

/**
 * Great Tsunami.
 * @param {Player} caster @param {number} power
 */
export function greatTsunami(caster, power) {
  const d = caster.dimension;
  const start = { ...caster.location };
  const view = caster.getViewDirection();
  const length = Math.hypot(view.x, view.z) || 1;
  const dx = view.x / length;
  const dz = view.z / length;
  proclaim(caster, "§9§lGreat Tsunami", "§bThe sea rises", "Super-tier");
  sound(d, "item.trident.riptide_1", start, 0.5, 6);
  /** @type {Set<string>} */
  const struck = new Set();
  for (let step = 2; step <= WAVE_LENGTH; step++) {
    system.runTimeout(() => {
      if (!caster.isValid) return;
      const front = { x: start.x + dx * step, y: start.y, z: start.z + dz * step };
      // the crest: a line of water across the wave's width
      for (let w = -WAVE_WIDTH / 2; w <= WAVE_WIDTH / 2; w += 2) {
        const at = { x: front.x - dz * w, y: front.y, z: front.z + dx * w };
        fx.puff(d, "droplet", up(at, 1 + Math.random()), "ice", 1.4);
        if (step % 2 === 0) fx.puff(d, "mist", up(at, 0.6), "ice", 1.2);
        if (step % 3 === 0) fx.rise(d, at, "ice", 0.6);
      }
      if (step % 4 === 0) sound(d, "item.trident.riptide_1", front, 0.6 + step * 0.01, 4);
      for (const foe of foesNear(caster, front, WAVE_WIDTH / 2 + 1)) {
        if (struck.has(foe.id)) continue;
        const along = (foe.location.x - start.x) * dx + (foe.location.z - start.z) * dz;
        if (Math.abs(along - step) > 2) continue;
        struck.add(foe.id);
        smite(caster, foe, 70 * power);
        shove(foe, dx, dz, 2.4, 0.5);
        effect(foe, "slowness", 6, 2);
        try {
          foe.extinguishFire();
        } catch {
          // not burning
        }
      }
    }, step);
  }
  return true;
}
