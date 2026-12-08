// Overlord: Tomb of Nazarick - hit effects on enemies (v11.7).
//
// Every melee blow lands on the foe with an impact of its weapon's kind, in the weapon's element, and the foe
// recoils from it:
//   blade      a slash across the foe and a spray of sparks
//   greatsword a great cleave, sparks and dust thrown up round its feet
//   heavy      a shock wave rolling out from its feet, a flash and a cloud of dust
//   dagger     two quick cuts
//   polearm    a streak driven clean through it
//   fist       a burst of force where the blow lands
//   staff      a burst of the staff's magic
//   whip       the crack of the lash
// The foe twists away from cuts (to one side, then the other, as a chain goes on), rocks back from thrusts and
// punches, reels from crushing blows and finishers, and a boss only braces. Finishers and awakened weapons hit
// harder and look it. Vanilla weapons and bare fists have impacts too (a sword cuts, an axe or a mace crushes, a
// trident pierces, a fist punches), and so do the party's blows.
import * as fx from "./vfx.js";

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */

/** How a foe recoils: the animation for each. */
export const RECOIL = {
  twist_l: "animation.overlord.hit_twist_l",
  twist_r: "animation.overlord.hit_twist_r",
  light: "animation.overlord.hit_light",
  heavy: "animation.overlord.hit_heavy",
  brace: "animation.overlord.hit_brace",
};
const CONTROLLER = "overlord.hit";

/** The kind of a vanilla item, for its impact (an empty hand punches). @param {string | undefined} item */
export function kindOfItem(item) {
  if (!item) return "fist";
  if (/sword$/.test(item)) return "blade";
  if (/_axe$|mace$/.test(item)) return "heavy";
  if (/trident$/.test(item)) return "polearm";
  return "none";
}

/** Whether a foe is too great to be rocked by a blow. @param {Entity} e */
export function unmoved(e) {
  try {
    if (e.hasTag("overlord_worldboss")) return true;
    return (e.getComponent("minecraft:health")?.effectiveMax ?? 0) > 300;
  } catch {
    return false;
  }
}

/** Where a blow meets a creature: a little below its head. @param {Entity} e */
export function chest(e) {
  try {
    const head = e.getHeadLocation();
    return { x: (e.location.x + head.x) / 2, y: head.y - Math.max(0.3, (head.y - e.location.y) * 0.35), z: (e.location.z + head.z) / 2 };
  } catch {
    return { x: e.location.x, y: e.location.y + 1, z: e.location.z };
  }
}

/** @param {Vector3} v @param {Vector3} d @param {number} n */
function along(v, d, n) {
  return { x: v.x + d.x * n, y: v.y + d.y * n, z: v.z + d.z * n };
}

/**
 * The recoil for a blow of a kind. @param {string} kind @param {{ step?: number, power?: number }} how @param {boolean} boss
 * @returns {keyof typeof RECOIL}
 */
export function recoilFor(kind, how, boss) {
  if (boss) return "brace";
  if ((how.power ?? 1) >= 1.4 || kind === "heavy" || kind === "greatsword") return "heavy";
  if (kind === "blade" || kind === "dagger" || kind === "whip") return (how.step ?? 0) % 2 === 0 ? "twist_l" : "twist_r";
  return "light";
}

/**
 * A blow landing on a foe: its impact and the foe's recoil. Returns the recoil played (for tests).
 * @param {Entity} attacker @param {Entity} victim @param {string} kind @param {string} element
 * @param {{ step?: number, power?: number }} [how] the blow's place in a chain; power 1 for a blow, more for a finisher
 */
export function impact(attacker, victim, kind, element, how = {}) {
  const power = how.power ?? 1;
  const d = attacker.dimension;
  let at;
  let feet;
  try {
    if (!victim.isValid) return undefined;
    at = chest(victim);
    feet = { ...victim.location };
  } catch {
    return undefined; // already gone
  }
  const dx = at.x - attacker.location.x;
  const dz = at.z - attacker.location.z;
  const length = Math.hypot(dx, dz) || 1;
  const dir = { x: dx / length, y: 0, z: dz / length };
  const side = { x: -dir.z, y: 0, z: dir.x };
  try {
    if (kind === "blade") {
      fx.slash(d, at, element, 1.05 * power);
      fx.spark(d, along(at, dir, 0.2), element, 0.7 * power);
    } else if (kind === "greatsword") {
      fx.slash(d, at, element, 1.5 * power);
      fx.spark(d, at, element, 1.0 * power);
      fx.ring(d, feet, element, 1.4 * power);
    } else if (kind === "heavy") {
      fx.ring(d, feet, element, 1.8 * power);
      fx.flash(d, at, element, 1.2 * power);
      fx.puff(d, "dust", { x: feet.x, y: feet.y + 0.2, z: feet.z }, element, 1.2 * power);
      fx.spark(d, at, element, 0.9 * power);
      if (power >= 1.4) fx.shake(d, feet, 8, 0.25, 0.25);
    } else if (kind === "dagger") {
      fx.slash(d, along(at, side, 0.18), element, 0.7 * power);
      fx.slash(d, along(at, side, -0.18), element, 0.6 * power);
      fx.spark(d, at, element, 0.5 * power);
    } else if (kind === "polearm") {
      fx.beam(d, along(at, dir, -0.6), along(at, dir, 1.0), element, 0.5 * power);
      fx.spark(d, along(at, dir, 0.9), element, 0.8 * power);
    } else if (kind === "fist") {
      fx.flash(d, at, element, 1.3 * power);
      fx.puff(d, "shockwave", at, element, 0.6 * power);
      fx.spark(d, at, element, 0.7 * power);
    } else if (kind === "staff") {
      fx.implode(d, at, element, 0.9 * power);
      fx.puff(d, "glyph", at, element, 0.8 * power);
      fx.spark(d, at, element, 0.7 * power);
    } else if (kind === "whip") {
      fx.spark(d, at, element, 0.8 * power);
      fx.puff(d, "crackle", at, element, 0.8 * power);
      fx.puff(d, "streak", at, element, 0.6 * power);
    } else {
      fx.spark(d, at, element, 0.7 * power);
    }
  } catch {
    // effects are cosmetic
  }
  const recoil = recoilFor(kind, how, unmoved(victim));
  try {
    victim.playAnimation(RECOIL[recoil], { controller: CONTROLLER, blendOutTime: 0.1 });
  } catch {
    // creatures without the bones (or the call) just take the blow
  }
  return recoil;
}
