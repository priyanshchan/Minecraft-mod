// Overlord: Tomb of Nazarick - the divine arms (v9.7): what super-tier and god-tier armour does when worn in full,
// and the spell power of the Staff of the Eight Elements.
//
// The weapons' arts and traits, the sets' two-piece bonuses and arts, and the rule that each piece answers only to
// a bearer of level 70 (super-tier) or 80 (god-tier), live with the other arms in arms.js.
//
// - Seraph's Holy Plate, in full: Resistance II, Regeneration I and Fire Resistance; sneaking in the air glides.
// - Dragon Emperor's Plate (god-tier, v11.4), in full: Strength II, Resistance II, Fire Resistance, Regeneration I.
// - Vestments of the World's End (unknown tier, v11.4), in full: Resistance III, Strength II, Regeneration II, Speed I,
//   Fire Resistance; poison, wither, slowness and weakness cannot take hold; +50% spell power; Last Stand every 150 s.
// - Frost Sovereign's Plate (god-tier, v11.4), in full: Resistance II, Strength I, Regeneration I, Speed I; slowness
//   cannot take hold (its attackers freeze: arms.js).
// - Regalia of the Forty-One (unknown tier, v11.4), in full: Strength III, Resistance II, Regeneration I, Haste II,
//   Night Vision, Fire Resistance; poison, wither and weakness cannot take hold; +40% spell power; 2 mana a second;
//   every 180 s the Forty-One answer at the edge of death - all health back, and every foe within 10 blocks struck.
// - Raiment of the Supreme Beings, in full: Strength II, Resistance II, Regeneration I and Fire Resistance; poison
//   and wither cannot take hold; +25% spell power; and Last Stand - once every five minutes, falling below a fifth
//   of your health restores all of it and shields you.
import { world, system } from "@minecraft/server";
import { healPlayer, hooks, notify, restoreMana } from "./rpg.js";
import { foesNear, heldWeapon, strike, wornSets, worthy } from "./arms.js";
import * as fx from "./vfx.js";

const TICKS = 20;
export const LAST_STAND_EVERY = 300; // seconds
export const LAST_STAND_AT = 0.2; // share of health
export const WORLD_END_STAND_EVERY = 150; // seconds: the Vestments of the World's End stand twice as often
export const FORTY_ONE_STAND_EVERY = 180; // seconds

/** @typedef {import("@minecraft/server").Player} Player */

/** Tick at which each player's Last Stand is ready again. @type {Map<string, number>} */
export const lastStand = new Map();

/** Whether a player wears a whole divine set and is worthy of it. @param {Player} player @param {string} set */
export function wearsDivine(player, set) {
  return (wornSets(player)[set] ?? 0) >= 4 && worthy(player, set);
}

/**
 * Last Stand: falling below a fifth of one's health restores all of it and shields the wearer, once every `every` seconds.
 * @param {Player} player @param {number} now @param {number} every @param {string[]} did
 * @param {string} [message] @param {() => void} [also] what else happens as the wearer stands
 */
function standLast(player, now, every, did, message = "§6Last Stand! §fThe Supreme Beings will not let you fall.", also) {
  const health = player.getComponent("minecraft:health");
  if (health && health.currentValue > 0 && health.currentValue <= health.effectiveMax * LAST_STAND_AT && now >= (lastStand.get(player.id) ?? 0)) {
    lastStand.set(player.id, now + every * TICKS);
    healPlayer(player, health.effectiveMax);
    player.addEffect("absorption", 15 * TICKS, { amplifier: 3, showParticles: false });
    player.addEffect("resistance", 5 * TICKS, { amplifier: 3, showParticles: false });
    try {
      fx.crown(player.dimension, player.location, "dark", 8, 1.6);
      fx.nova(player.dimension, player.location, "holy", 5);
    } catch {
      // cosmetic only
    }
    notify(player, message);
    if (also) also();
    did.push("last_stand");
  }
}

/**
 * One look at a player's divine armour. Returns what it did.
 * @param {Player} player @param {number} now
 */
export function grace(player, now) {
  /** @type {string[]} */
  const did = [];
  const lend = (/** @type {string} */ effect, amplifier = 0) => player.addEffect(effect, 3 * TICKS, { amplifier, showParticles: false });
  if (wearsDivine(player, "seraph")) {
    lend("resistance", 1);
    lend("regeneration");
    lend("fire_resistance");
    let aloft = false;
    try {
      aloft = player.isOnGround === false;
    } catch {
      // assume on the ground
    }
    if (aloft && player.isSneaking) {
      lend("slow_falling");
      did.push("glide");
    }
    did.push("seraph");
  }
  if (wearsDivine(player, "dragon_emperor")) {
    lend("strength", 1);
    lend("resistance", 1);
    lend("fire_resistance");
    lend("regeneration");
    did.push("dragon_emperor");
  }
  if (wearsDivine(player, "world_end")) {
    lend("resistance", 2);
    lend("strength", 1);
    lend("regeneration", 1);
    lend("speed");
    lend("fire_resistance");
    for (const e of ["poison", "wither", "slowness", "weakness"]) {
      try {
        if (player.getEffect(e)) player.removeEffect(e);
      } catch {
        // no such effect
      }
    }
    did.push("world_end");
    standLast(player, now, WORLD_END_STAND_EVERY, did);
  }
  if (wearsDivine(player, "frost_sovereign")) {
    lend("resistance", 1);
    lend("strength");
    lend("regeneration");
    lend("speed");
    try {
      if (player.getEffect("slowness")) player.removeEffect("slowness");
    } catch {
      // no such effect
    }
    did.push("frost_sovereign");
  }
  if (wearsDivine(player, "forty_one")) {
    lend("strength", 2);
    lend("resistance", 1);
    lend("regeneration");
    lend("haste", 1);
    lend("fire_resistance");
    player.addEffect("night_vision", 15 * TICKS, { amplifier: 0, showParticles: false }); // long enough not to flicker
    for (const e of ["poison", "wither", "weakness"]) {
      try {
        if (player.getEffect(e)) player.removeEffect(e);
      } catch {
        // no such effect
      }
    }
    restoreMana(player, 1); // twice a second
    did.push("forty_one");
    standLast(player, now, FORTY_ONE_STAND_EVERY, did, "§4Last Stand! §fThe Forty-One answer your call.", () => {
      for (const foe of foesNear(player, player.location, 10)) strike(player, foe, 41);
      try {
        fx.ring(player.dimension, player.location, "dark", 10);
      } catch {
        // cosmetic only
      }
    });
  }
  if (wearsDivine(player, "supreme")) {
    lend("strength", 1);
    lend("resistance", 1);
    lend("regeneration");
    lend("fire_resistance");
    for (const e of ["poison", "wither"]) {
      try {
        if (player.getEffect(e)) player.removeEffect(e);
      } catch {
        // no such effect
      }
    }
    did.push("supreme");
    standLast(player, now, LAST_STAND_EVERY, did);
  }
  return did;
}

// The Staff of the Eight Elements, and the Raiment worn in full, strengthen every spell.
hooks.power.push((player) => {
  let bonus = 0;
  if (heldWeapon(player) === "eight_elements_staff" && worthy(player, "eight_elements_staff")) bonus += 0.3;
  if (wearsDivine(player, "supreme")) bonus += 0.25;
  if (heldWeapon(player) === "world_tree_staff" && worthy(player, "world_tree_staff")) bonus += 0.5; // v11.4
  if (wearsDivine(player, "world_end")) bonus += 0.5;
  if (wearsDivine(player, "forty_one")) bonus += 0.4;
  if (heldWeapon(player) === "polaris_staff" && worthy(player, "polaris_staff")) bonus += 0.35;
  if (heldWeapon(player) === "seven_flames_staff" && worthy(player, "seven_flames_staff")) bonus += 0.2; // v11.8
  return bonus;
});

system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    try {
      grace(player, system.currentTick);
    } catch {
      // the player is leaving
    }
  }
}, 10);

world.afterEvents.playerLeave.subscribe((event) => lastStand.delete(event.playerId));
