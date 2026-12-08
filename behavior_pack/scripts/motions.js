// Overlord: Tomb of Nazarick - the universal weapon animation system (v11.5).
//
// Every weapon moves in its own way. Each kind of weapon has a full *moveset* - the motion for each moment of a
// fight - and the legendary arms add signature motions of their own over their kind's:
//
//   combo     the 1st and 2nd blows of a chain (one motion per step)
//   finisher  the 3rd blow, the kind's finisher
//   art       the weapon's art
//   awaken    awakening the weapon
//   parry     a perfect parry
//   draw      taking the weapon in hand
//
// The motions themselves (keyframed animations of the player's bones) and the movesets are written in Python
// (tools/gen/motions*.py) and reach this script as motiondata.js. Every motion - and every pose of vfx.js - plays
// on one animation controller, so each new motion takes over smoothly from the one before instead of piling on
// top of it. Anything built on the player's bone names can be moved the same way (`play` takes any entity).
import { world, system } from "@minecraft/server";
import { KIND_MOVES, MOTION_TIMES, WEAPON_MOVES } from "./motiondata.js";

export const PREFIX = "animation.overlord.motion.";
/** The one controller every motion and pose plays on (vfx.js uses it too). */
export const CONTROLLER = "overlord.motion";
export const PHASES = /** @type {const} */ (["combo", "finisher", "art", "awaken", "parry", "draw"]);
const TICKS = 20;

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {typeof PHASES[number]} Phase */

/**
 * Whether arts and finishers land as their motion's blow does (true in the game). The simulation turns it off so its
 * checks can see an art's effect at once.
 */
export const timing = { sync: true };

/** entity id -> the motion playing and the tick it ends */
const playing = new Map();

/**
 * Plays a motion on an entity, taking over from whatever motion or pose it was playing. Returns whether it did.
 * @param {Entity} entity @param {string} motion @param {number} [blendOutTime]
 */
export function play(entity, motion, blendOutTime = 0.12) {
  const times = MOTION_TIMES[motion];
  if (!times) return false;
  try {
    entity.playAnimation(PREFIX + motion, { controller: CONTROLLER, blendOutTime });
  } catch {
    return false; // animation is cosmetic
  }
  playing.set(entity.id, { motion, until: system.currentTick + Math.ceil(times[0] * TICKS) });
  return true;
}

/**
 * The motion for a moment of a fight with a weapon: the weapon's own if it has one, else its kind's.
 * @param {string} key weapon key @param {string} kind @param {Phase} phase @param {number} [step] combo step (0, 1, ...)
 * @returns {string | undefined}
 */
export function motionFor(key, kind, phase, step = 0) {
  const moves = WEAPON_MOVES[key]?.[phase] ?? KIND_MOVES[kind]?.[phase];
  if (Array.isArray(moves)) return moves.length > 0 ? moves[step % moves.length] : undefined;
  return moves;
}

/**
 * Plays the motion for a moment of a fight. Returns the motion played, if any.
 * @param {Entity} entity @param {string} key @param {string} kind @param {Phase} phase @param {number} [step]
 */
export function cue(entity, key, kind, phase, step = 0) {
  const motion = motionFor(key, kind, phase, step);
  return motion && play(entity, motion) ? motion : undefined;
}

/** The motion an entity is in the middle of, if any. @param {Entity} entity */
export function current(entity) {
  const now = playing.get(entity.id);
  return now && now.until > system.currentTick ? now.motion : undefined;
}

/** Ticks from the start of a motion to the moment its blow lands. @param {string} motion */
export function impactTicks(motion) {
  return Math.round((MOTION_TIMES[motion]?.[1] ?? 0) * TICKS);
}

/** Every moveset is whole: each kind has a motion for every phase (for tests). @param {string[]} kinds */
export function missing(kinds) {
  /** @type {string[]} */
  const out = [];
  for (const kind of kinds) for (const phase of PHASES) if (!motionFor("", kind, phase)) out.push(`${kind}.${phase}`);
  return out;
}

/** player id -> the weapon last held, so taking a new one in hand can be seen. */
const held = new Map();

/**
 * Called as the held weapon is looked at: when a weapon is newly taken in hand, it is drawn with a flourish.
 * Returns whether it was.
 * @param {Entity} entity @param {string | undefined} key @param {string | undefined} kind
 */
export function noticeHeld(entity, key, kind) {
  const seen = held.has(entity.id);
  const before = held.get(entity.id);
  held.set(entity.id, key);
  if (!seen || !key || !kind || key === before) return false; // first sight (joining with it in hand) is no draw
  return cue(entity, key, kind, "draw") !== undefined;
}

/** Forgets an entity (when a player leaves). @param {string} id */
export function forget(id) {
  playing.delete(id);
  held.delete(id);
}

world.afterEvents.playerLeave.subscribe((event) => forget(event.playerId));
