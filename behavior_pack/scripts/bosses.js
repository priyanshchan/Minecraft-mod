// Overlord: Tomb of Nazarick - boss fights.
//
// Every boss of the add-on (the Floor Guardians and Ainz, the great demons and angels, the world
// bosses, the arena champions; the three dragons keep their own staged fights in dragons.js) now
// fights in phases. Its moves are telegraphed: a warning on the screen of everyone near and glowing
// circles or lines on the ground, then - after a second or two - the blow lands on whoever is still
// standing there. At two-thirds and one-third of its health a boss changes phase: it throws back
// those close to it, may call allies, adds harder moves, and in its last phase it is enraged. Some
// moves leave burning, freezing or poisoned ground behind. A fallen boss pays out gear materials to
// everyone who fought it, and the first time you defeat each boss a Codex of the Supreme Beings.
import { world, system, EntityDamageCause } from "@minecraft/server";
import { giveItem, notify, profileOf, touch } from "./rpg.js";
import * as fx from "./vfx.js";

const NS = "overlord";
const id = (/** @type {string} */ name) => `${NS}:${name}`;
const TICKS = 20;

/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */

/**
 * A move. Shapes: `slam` (a circle round the boss), `ring` (a band from `inner` to `radius`, safe close
 * in), `line` (`lines` lines from the boss towards its target, fanned or crossed), `barrage` (a circle
 * under every player near and a few more about), `pull` (drags players in, then a slam), `blink` (the
 * boss appears behind its target and strikes round itself), `summon` (calls `count` of `type`), `waves` (v11.11:
 * `count` bands rolling out from the boss one after another to `radius` - step through between them).
 * `hazard` makes the struck ground linger for that many seconds; `effects` ([effect, seconds, amplifier]) befall
 * whoever is struck.
 * @typedef {{
 *   name: string, shape: "slam" | "ring" | "line" | "barrage" | "pull" | "blink" | "summon" | "waves",
 *   power: number, radius?: number, inner?: number, length?: number, lines?: number, count?: number,
 *   type?: string, delay?: number, hazard?: number, element?: string, effects?: [string, number, number][],
 * }} Move
 * @typedef {{
 *   name: string, element: string, damage: number, moves: Move[][], adds?: [string, number][], first?: boolean,
 *   phases?: number[], cadence?: number[], style?: "warrior" | "caster", title?: string,
 * }} Boss
 * `moves[n]` are the moves added in phase n; `adds` are called at each change of phase. `phases` (default PHASES)
 * are the shares of health at which the phases change, `cadence` the seconds between moves in each phase, `style`
 * the poses its body takes as it winds up a move (v11.11: the great bosses take the poses of the other fighters),
 * and `title` is shown when it first joins battle.
 */

/** v11.11: Ainz and the Floor Guardians fight in four phases. */
export const GREAT_PHASES = [0.75, 0.5, 0.25];
/** @type {Record<string, Boss>} */
export const BOSSES = {
  // v11.11: Ainz and the Floor Guardians - four phases, many more moves, the poses of the other fighters, and a final
  // blow each. Their health and blows were raised to match (content.py).
  ainz: {
    name: "Ainz Ooal Gown", title: "The Sorcerer King, Supreme Being of Nazarick", element: "dark", damage: 22, style: "caster",
    phases: GREAT_PHASES, adds: [[id("death_knight"), 2]],
    moves: [
      [{ name: "Reality Slash", shape: "line", power: 1.4, length: 18, element: "arcane" }, { name: "Negative Burst", shape: "slam", power: 1.1, radius: 6 },
        { name: "Grasp Heart", shape: "blink", power: 1.3, radius: 3.5, effects: [["slowness", 2, 3]] }],
      [{ name: "Triplet Maximize Magic: Chain Dragon Lightning", shape: "line", power: 1.2, length: 18, lines: 3, element: "lightning" },
        { name: "Explode Mine", shape: "barrage", power: 1.0, radius: 2.5, count: 5, element: "fire", hazard: 4 },
        { name: "Black Hole", shape: "pull", power: 1.2, radius: 10, element: "arcane" }],
      [{ name: "Fallen Down", shape: "barrage", power: 1.3, radius: 4, count: 7, element: "holy", hazard: 5, delay: 45 },
        { name: "Time Stop", shape: "pull", power: 0.8, radius: 14, element: "arcane", effects: [["slowness", 3, 6], ["mining_fatigue", 3, 2]] },
        { name: "Create Greater Undead", shape: "summon", power: 1, radius: 6, type: id("death_knight"), count: 2 }],
      [{ name: "The Goal of All Life Is Death", shape: "slam", power: 2.4, radius: 12, delay: 60, effects: [["wither", 6, 1]] },
        { name: "Wave of Despair", shape: "waves", power: 1.3, radius: 15, count: 4, element: "dark", effects: [["weakness", 6, 1]] },
        { name: "Cross of Reality Slash", shape: "line", power: 1.6, length: 22, lines: 4, element: "arcane" }],
    ],
  },
  albedo: {
    name: "Albedo", title: "Overseer of the Floor Guardians", element: "dark", damage: 20, style: "warrior", phases: GREAT_PHASES,
    moves: [
      [{ name: "Bardiche Charge", shape: "line", power: 1.3, length: 14 }, { name: "Hermes Trismegistus", shape: "slam", power: 1.0, radius: 5 },
        { name: "Three-Fold Cleave", shape: "line", power: 1.2, length: 12, lines: 3 }],
      [{ name: "Walls of Jericho", shape: "ring", power: 1.3, inner: 3, radius: 9 }, { name: "Avenger's Leap", shape: "blink", power: 1.5, radius: 4 },
        { name: "Gloom of the Overseer", shape: "barrage", power: 1.0, radius: 3, count: 5, hazard: 5 }],
      [{ name: "Ginnungagap: Shockwave", shape: "waves", power: 1.3, radius: 13, count: 3 }, { name: "Wings of the Fallen", shape: "pull", power: 1.2, radius: 12 },
        { name: "Black Knight's Wrath", shape: "slam", power: 1.5, radius: 7, effects: [["weakness", 5, 1]] }],
      [{ name: "Bardiche Storm", shape: "line", power: 1.5, length: 16, lines: 4 }, { name: "Overseer's Devotion", shape: "blink", power: 1.7, radius: 5 },
        { name: "Ginnungagap: Abyss Breaker", shape: "slam", power: 2.3, radius: 11, delay: 55, hazard: 6 }],
    ],
  },
  shalltear: {
    name: "Shalltear Bloodfallen", title: "Guardian of the First, Second and Third Floors", element: "dark", damage: 19, style: "warrior",
    phases: GREAT_PHASES, adds: [[id("vampire_bride"), 2]],
    moves: [
      [{ name: "Spuit Lance Charge", shape: "line", power: 1.3, length: 16 }, { name: "Blood Pool", shape: "slam", power: 1.0, radius: 5, hazard: 6 },
        { name: "Crimson Thrust", shape: "line", power: 1.2, length: 12, lines: 3 }],
      [{ name: "Vampiric Blink", shape: "blink", power: 1.3, radius: 3.5 }, { name: "Blood Drain", shape: "pull", power: 1.1, radius: 10, effects: [["wither", 4, 1]] },
        { name: "Swarm of Bats", shape: "barrage", power: 0.9, radius: 3, count: 6 }],
      [{ name: "Purification Javelin", shape: "barrage", power: 1.4, radius: 2.5, count: 5, element: "holy" }, { name: "Einherjar", shape: "line", power: 1.1, length: 14, lines: 4 },
        { name: "Crimson Moon", shape: "waves", power: 1.2, radius: 12, count: 3 }],
      [{ name: "Blood Frenzy", shape: "slam", power: 2.1, radius: 9, delay: 50, hazard: 6, effects: [["wither", 6, 1]] },
        { name: "True Vampire's Hunt", shape: "blink", power: 1.7, radius: 4.5 }, { name: "Einherjar's Charge", shape: "line", power: 1.5, length: 18, lines: 3 }],
    ],
  },
  cocytus: {
    name: "Cocytus", title: "Guardian of the Fifth Floor", element: "ice", damage: 20, style: "warrior", phases: GREAT_PHASES,
    moves: [
      [{ name: "Frozen Heaven", shape: "slam", power: 1.1, radius: 6, element: "ice" }, { name: "Frost Aura", shape: "ring", power: 1.0, inner: 2, radius: 7, element: "ice" },
        { name: "Halberd Sweep", shape: "line", power: 1.1, length: 10, lines: 3 }],
      [{ name: "Field of Frost", shape: "barrage", power: 0.8, radius: 3, count: 4, hazard: 8, element: "ice" }, { name: "Four-Armed Fury", shape: "line", power: 1.3, length: 12, lines: 4 },
        { name: "Glacial Lunge", shape: "blink", power: 1.3, radius: 3.5, effects: [["slowness", 3, 2]] }],
      [{ name: "Absolute Zero", shape: "ring", power: 1.6, inner: 2.5, radius: 10, element: "ice" }, { name: "Frozen Prison", shape: "pull", power: 1.0, radius: 12, effects: [["slowness", 4, 4]] },
        { name: "Blizzard Waves", shape: "waves", power: 1.2, radius: 13, count: 3, element: "ice" }],
      [{ name: "Thousand Blades of the Fifth Floor", shape: "line", power: 1.5, length: 14, lines: 4 },
        { name: "Cocytus: Eternal Winter", shape: "slam", power: 2.2, radius: 11, delay: 50, hazard: 6, element: "ice", effects: [["slowness", 5, 3]] },
        { name: "Warrior's Challenge", shape: "blink", power: 1.6, radius: 4 }],
    ],
  },
  demiurge: {
    name: "Demiurge", title: "Guardian of the Seventh Floor", element: "fire", damage: 17, style: "caster", phases: GREAT_PHASES,
    adds: [[id("shadow_demon"), 2]],
    moves: [
      [{ name: "Hellfire Rain", shape: "barrage", power: 1.0, radius: 2.5, count: 4, element: "fire" }, { name: "Commanding Voice: Kneel", shape: "pull", power: 0.8, radius: 9, effects: [["slowness", 3, 4]] },
        { name: "Hellflame Wall", shape: "line", power: 1.2, length: 14, lines: 3, hazard: 6, element: "fire" }],
      [{ name: "Gehenna Flame", shape: "ring", power: 1.5, inner: 3, radius: 11, hazard: 6, element: "fire" }, { name: "Jaldabaoth's Mask", shape: "blink", power: 1.3, radius: 3.5 },
        { name: "Call the Evil Lords", shape: "summon", power: 1, radius: 6, type: id("shadow_demon"), count: 3 }],
      [{ name: "Demonic Claws", shape: "line", power: 1.4, length: 12, lines: 3, element: "dark" }, { name: "Hellfire Waves", shape: "waves", power: 1.2, radius: 13, count: 3, element: "fire" },
        { name: "Commanding Voice: Despair", shape: "slam", power: 1.1, radius: 8, effects: [["weakness", 6, 1], ["slowness", 3, 1]] }],
      [{ name: "Meteor of Gehenna", shape: "barrage", power: 1.4, radius: 4, count: 8, element: "fire", hazard: 6, delay: 45 },
        { name: "Gehenna: The Burning Capital", shape: "slam", power: 2.2, radius: 11, delay: 55, hazard: 8, element: "fire" }],
    ],
  },
  aura: {
    name: "Aura Bella Fiora", title: "Guardian of the Sixth Floor", element: "acid", damage: 16, style: "warrior", phases: GREAT_PHASES,
    adds: [[id("gigant_basilisk"), 1]],
    moves: [
      [{ name: "Whip Lash", shape: "line", power: 1.1, length: 10 }, { name: "Volley", shape: "barrage", power: 0.9, radius: 2.5, count: 4 },
        { name: "Tamer's Snap", shape: "pull", power: 0.9, radius: 9 }],
      [{ name: "Beast Stampede", shape: "line", power: 1.2, length: 16, lines: 3 }, { name: "Arrow Rain", shape: "barrage", power: 1.0, radius: 3, count: 6 },
        { name: "Call of the Sixth Floor", shape: "summon", power: 1, radius: 6, type: id("gigant_basilisk"), count: 1 }],
      [{ name: "Breath of Fear", shape: "slam", power: 1.3, radius: 8, hazard: 6, effects: [["weakness", 5, 1], ["slowness", 3, 1]] },
        { name: "Hunter's Pounce", shape: "blink", power: 1.4, radius: 3.5 }, { name: "Roar of the Beast King", shape: "waves", power: 1.1, radius: 12, count: 3 }],
      [{ name: "Beast King's Volley", shape: "barrage", power: 1.3, radius: 3, count: 9, delay: 45 }, { name: "Stampede of the Sixth Floor", shape: "line", power: 1.6, length: 20, lines: 4 },
        { name: "Dragon Breath of the Sixth Floor", shape: "slam", power: 2.1, radius: 11, delay: 50, hazard: 6, effects: [["weakness", 5, 1], ["slowness", 4, 2]] }],
    ],
  },
  mare: {
    name: "Mare Bello Fiore", title: "Guardian of the Sixth Floor", element: "acid", damage: 16, style: "caster", phases: GREAT_PHASES,
    moves: [
      [{ name: "Earth Surge", shape: "ring", power: 1.1, inner: 2.5, radius: 8 }, { name: "Fissure", shape: "line", power: 1.2, length: 14 },
        { name: "Thorn Garden", shape: "barrage", power: 0.9, radius: 3, count: 4, hazard: 8 }],
      [{ name: "Vine Snare", shape: "pull", power: 1.0, radius: 11, effects: [["slowness", 4, 3]] }, { name: "Earthquake", shape: "waves", power: 1.1, radius: 12, count: 3 },
        { name: "Root Spears", shape: "line", power: 1.2, length: 14, lines: 3 }],
      [{ name: "Great Upheaval", shape: "slam", power: 1.6, radius: 9 }, { name: "Wrath of Nature", shape: "barrage", power: 1.2, radius: 3.5, count: 6, hazard: 6 },
        { name: "Druid's Step", shape: "blink", power: 1.2, radius: 3.5 }],
      [{ name: "Fissure of the World", shape: "line", power: 1.6, length: 18, lines: 4 },
        { name: "Shadow of Yggdrasil", shape: "slam", power: 2.2, radius: 12, delay: 55, hazard: 8, effects: [["poison", 5, 1]] }],
    ],
  },
  pandoras_actor: {
    name: "Pandora's Actor", title: "Guardian of the Treasury", element: "arcane", damage: 17, style: "caster", phases: GREAT_PHASES,
    moves: [
      [{ name: "Borrowed Burst", shape: "slam", power: 1.0, radius: 6, element: "dark" }, { name: "Borrowed Lance", shape: "line", power: 1.2, length: 14, element: "dark" },
        { name: "Shapeshift Ambush", shape: "blink", power: 1.3, radius: 3.5 }],
      // Pandora's Actor wears the forms of the Supreme Beings and of the other bosses of the world
      [{ name: "Form of Ulbert: Grand Catastrophe", shape: "barrage", power: 1.2, radius: 3.5, count: 6, element: "fire", hazard: 5 },
        { name: "Form of Touch Me: World Break", shape: "line", power: 1.4, length: 16, lines: 4, element: "arcane" },
        { name: "Form of Garmr: Three-Headed Lunge", shape: "line", power: 1.3, length: 14, lines: 3, element: "fire" }],
      [{ name: "Form of Ainz: Black Hole", shape: "pull", power: 1.2, radius: 11 }, { name: "Form of Cocytus: Absolute Zero", shape: "ring", power: 1.4, inner: 2.5, radius: 10, element: "ice" },
        { name: "Form of Vor'ghast: Crown of Embers", shape: "waves", power: 1.2, radius: 12, count: 3, element: "fire" }],
      [{ name: "Grand Performance", shape: "barrage", power: 1.3, radius: 3, count: 8 },
        { name: "Encore: The Goal of All Life Is Death", shape: "slam", power: 2.1, radius: 11, delay: 55, effects: [["wither", 5, 1]] }],
    ],
  },
  gargantua: { // v11.12: the older bosses reworked - three moves a phase, a final blow, poses and a title
    name: "Gargantua", title: "Siege Golem of the Fourth Floor", element: "none", damage: 18, style: "warrior",
    moves: [
      [{ name: "Titan Stomp", shape: "slam", power: 1.0, radius: 7 }, { name: "Boulder Charge", shape: "line", power: 1.2, length: 14 },
        { name: "Rampart Toss", shape: "barrage", power: 1.0, radius: 3, count: 3 }],
      [{ name: "Quake Wave", shape: "ring", power: 1.2, inner: 3, radius: 10 }, { name: "Siege Tremors", shape: "waves", power: 1.1, radius: 13, count: 3 },
        { name: "Wrecking Fists", shape: "line", power: 1.3, length: 12, lines: 3 }],
      [{ name: "Rockfall", shape: "barrage", power: 1.0, radius: 3, count: 7, hazard: 5 }, { name: "Castle Crusher", shape: "slam", power: 2.1, radius: 10, delay: 50, effects: [["slowness", 3, 2]] },
        { name: "Bastion Pull", shape: "pull", power: 1.1, radius: 12 }],
    ],
  },
  rubedo: {
    name: "Rubedo", title: "The Strongest of Nazarick", element: "arcane", damage: 18, style: "caster", adds: [[id("death_knight"), 2]],
    moves: [
      [{ name: "Annihilation Ray", shape: "line", power: 1.3, length: 20, lines: 1 }, { name: "Shatter", shape: "slam", power: 1.1, radius: 6 },
        { name: "Phase Step", shape: "blink", power: 1.4, radius: 4 }],
      [{ name: "Starfall", shape: "barrage", power: 1.1, radius: 3, count: 6 }, { name: "Collapse", shape: "pull", power: 1.2, radius: 10 },
        { name: "Arcane Tides", shape: "waves", power: 1.2, radius: 13, count: 4 }],
      [{ name: "World's End", shape: "ring", power: 1.8, inner: 3, radius: 12, hazard: 6 }, { name: "Cross of Ruin", shape: "line", power: 1.3, length: 16, lines: 4 },
        { name: "Absolute Annihilation", shape: "slam", power: 2.4, radius: 12, delay: 60, effects: [["weakness", 6, 1]] }],
    ],
  },
  jaldabaoth: {
    name: "Jaldabaoth", title: "The Demon Emperor", element: "fire", damage: 16, style: "caster", adds: [[id("shadow_demon"), 2]],
    moves: [
      [{ name: "Meteor Fall", shape: "barrage", power: 1.0, radius: 3, count: 4 }, { name: "Infernal Claw", shape: "line", power: 1.2, length: 12, lines: 3 },
        { name: "Mask of the Emperor", shape: "blink", power: 1.3, radius: 3.5 }],
      [{ name: "Gehenna", shape: "ring", power: 1.4, inner: 3, radius: 11, hazard: 6 }, { name: "Hellfire Tides", shape: "waves", power: 1.2, radius: 13, count: 3 },
        { name: "Chains of the Inferno", shape: "pull", power: 1.1, radius: 11, effects: [["slowness", 3, 2]] }],
      [{ name: "Demon Emperor's Wrath", shape: "slam", power: 2.0, radius: 9, delay: 50, hazard: 8 }, { name: "Cross of Flames", shape: "line", power: 1.3, length: 16, lines: 4 },
        { name: "Burning Capital", shape: "barrage", power: 1.3, radius: 4, count: 8, hazard: 6, delay: 45 }],
    ],
  },
  evil_lord_wrath: {
    name: "Evil Lord Wrath", title: "Fury Made Flesh", element: "fire", damage: 15, style: "warrior",
    moves: [
      [{ name: "Wrathful Slam", shape: "slam", power: 1.1, radius: 6 }, { name: "Burning Charge", shape: "line", power: 1.2, length: 14 },
        { name: "Cleaver of Rage", shape: "line", power: 1.2, length: 10, lines: 3 }],
      [{ name: "Brimstone", shape: "barrage", power: 1.0, radius: 3, count: 4, hazard: 6 }, { name: "Furious Leap", shape: "blink", power: 1.4, radius: 4 },
        { name: "Rage Tides", shape: "waves", power: 1.1, radius: 12, count: 3 }],
      [{ name: "Inferno", shape: "ring", power: 1.5, inner: 3, radius: 10 }, { name: "Wrath Unending", shape: "slam", power: 2.1, radius: 10, delay: 50, hazard: 6, effects: [["weakness", 4, 1]] },
        { name: "Berserk Cleaves", shape: "line", power: 1.4, length: 12, lines: 4 }],
    ],
  },
  zytl_qae: {
    name: "Zy'tl Q'ae, the Destroyer Tree", title: "The Devourer of Forests", element: "acid", damage: 20, adds: [[id("treant_sapling"), 2]],
    moves: [
      [{ name: "Root Eruption", shape: "ring", power: 1.1, inner: 2, radius: 9 }, { name: "Vine Lash", shape: "line", power: 1.2, length: 16 },
        { name: "Thorned Tendrils", shape: "line", power: 1.1, length: 12, lines: 3 }],
      [{ name: "Seed Barrage", shape: "barrage", power: 1.0, radius: 3, count: 6, hazard: 8 }, { name: "Uprooting Grasp", shape: "pull", power: 1.1, radius: 12 },
        { name: "Spreading Roots", shape: "waves", power: 1.1, radius: 14, count: 4, effects: [["slowness", 3, 2]] }],
      [{ name: "Fall of the World Tree", shape: "slam", power: 2.0, radius: 11, delay: 50 }, { name: "Saplings Awaken", shape: "summon", power: 1.0, radius: 6, type: id("treant_sapling"), count: 3 },
        { name: "Devouring Maw", shape: "pull", power: 1.4, radius: 14, effects: [["poison", 5, 1]] }],
    ],
  },
  sebas: { // v10: so that he may be sworn to the court
    name: "Sebas Tian", title: "Butler of Nazarick, the Dragon's Fist", element: "holy", damage: 14, style: "warrior",
    moves: [
      [{ name: "Dragon's Fist", shape: "line", power: 1.2, length: 10 }, { name: "Iron Sweep", shape: "slam", power: 1.0, radius: 4 },
        { name: "Step of the Dragon", shape: "blink", power: 1.2, radius: 3 }],
      [{ name: "Thousand Blows", shape: "barrage", power: 1.0, radius: 2.5, count: 5 }, { name: "Dragon Breath Palm", shape: "line", power: 1.3, length: 14, lines: 3 },
        { name: "Ki Shockwave", shape: "waves", power: 1.1, radius: 11, count: 3 }],
      [{ name: "Perfect Warrior's Strike", shape: "slam", power: 1.7, radius: 7, delay: 40 }, { name: "Dragon Lord's Descent", shape: "blink", power: 1.6, radius: 4.5 },
        { name: "True Dragon's Fist", shape: "slam", power: 2.1, radius: 9, delay: 50, effects: [["weakness", 4, 1]] }],
    ],
  },
  garmr: { // v11.8: the three-headed hound of the abyss, a world boss
    name: "Garmr, Hound of the Abyss", element: "fire", damage: 20, adds: [[id("hellhound"), 3]],
    moves: [
      [{ name: "Three-Headed Lunge", shape: "line", power: 1.3, length: 14, lines: 3 }, { name: "Hellfire Howl", shape: "ring", power: 1.1, inner: 2, radius: 9, hazard: 5, element: "fire" }],
      [{ name: "Abyssal Pounce", shape: "blink", power: 1.4, radius: 4.5 }, { name: "Breath of the Three", shape: "barrage", power: 1.0, radius: 3, count: 6, hazard: 6, element: "fire" },
        { name: "Call of the Pack", shape: "summon", power: 1, radius: 6, type: id("hellhound"), count: 3 }],
      [{ name: "Maw of the Abyss", shape: "pull", power: 1.3, radius: 13 }, { name: "The Last Howl", shape: "slam", power: 2.1, radius: 11, delay: 50, hazard: 6, element: "fire" }],
    ],
  },
  grakhul: { // v11.10: the side bosses of the wilds (sidebosses.js)
    name: "Grakhul, the Bog Troll King", element: "acid", damage: 15, adds: [[id("war_troll"), 1]],
    moves: [
      [{ name: "Bog-Club Smash", shape: "slam", power: 1.1, radius: 5 }, { name: "Mire Hurl", shape: "barrage", power: 1.0, radius: 3, count: 4, hazard: 5, element: "acid" }],
      [{ name: "Swamp Grasp", shape: "pull", power: 1.1, radius: 11 }, { name: "Rotting Charge", shape: "line", power: 1.2, length: 12 }],
      [{ name: "Troll King's Fury", shape: "slam", power: 1.8, radius: 8, delay: 45, element: "acid" },
        { name: "Call of the Bog", shape: "summon", power: 1, radius: 6, type: id("war_troll"), count: 2 }],
    ],
  },
  ixtapha: {
    name: "Ixtapha, the Dune Scorpion Queen", element: "acid", damage: 14,
    moves: [
      [{ name: "Stinger Lash", shape: "line", power: 1.3, length: 10, element: "acid" }, { name: "Pincer Sweep", shape: "slam", power: 1.0, radius: 5 }],
      [{ name: "Burrowing Ambush", shape: "blink", power: 1.4, radius: 4 }, { name: "Venom Spray", shape: "barrage", power: 1.0, radius: 3, count: 5, hazard: 6, element: "acid" }],
      [{ name: "Quicksand Maw", shape: "pull", power: 1.2, radius: 12 }, { name: "The Queen's Last Sting", shape: "ring", power: 1.7, inner: 2, radius: 9, hazard: 6, element: "acid" }],
    ],
  },
  frostmane: {
    name: "Frostmane, the Yeti Chieftain", element: "ice", damage: 16,
    moves: [
      [{ name: "Avalanche Slam", shape: "slam", power: 1.1, radius: 6, element: "ice" }, { name: "Hurled Ice Boulder", shape: "barrage", power: 1.1, radius: 3, count: 3, element: "ice" }],
      [{ name: "Glacial Roar", shape: "ring", power: 1.2, inner: 2, radius: 9, hazard: 5, element: "ice" }, { name: "Mountain Charge", shape: "line", power: 1.3, length: 14 }],
      [{ name: "Blizzard", shape: "barrage", power: 1.0, radius: 3, count: 7, hazard: 6, element: "ice" }, { name: "Chieftain's Wrath", shape: "slam", power: 1.9, radius: 9, delay: 45, element: "ice" }],
    ],
  },
  vorghast: { // v11.4: the Demon God of the Withered Crown (heralds.js)
    name: "Vor'ghast, the Demon God", element: "fire", damage: 22, adds: [[id("shadow_demon"), 2]],
    moves: [
      [{ name: "Withering Cleave", shape: "line", power: 1.4, length: 16, lines: 3 }, { name: "Crown of Embers", shape: "ring", power: 1.2, inner: 3, radius: 10, hazard: 6, element: "fire" }],
      [{ name: "Wings of Ash", shape: "blink", power: 1.4, radius: 4.5 }, { name: "Rain of the Withered Sky", shape: "barrage", power: 1.1, radius: 3, count: 7, hazard: 6, element: "fire" },
        { name: "Shades of the Heralds", shape: "summon", power: 1, radius: 6, type: id("shadow_demon"), count: 3 }],
      [{ name: "The Crown Withers", shape: "slam", power: 2.4, radius: 12, delay: 55, element: "dark" }, { name: "Chains of the Seal", shape: "pull", power: 1.3, radius: 14 }],
    ],
  },
  kharzul: { // v11.4: the Ruin Herald
    name: "Kharzul, the Ruin Herald", element: "none", damage: 18, adds: [[id("ogre"), 2]],
    moves: [
      [{ name: "Ruin Cleaver", shape: "line", power: 1.3, length: 12 }, { name: "Twin-Headed Roar", shape: "slam", power: 1.0, radius: 6 }],
      [{ name: "Chain Hook", shape: "pull", power: 1.1, radius: 12 }, { name: "Earth-Splitter", shape: "line", power: 1.2, length: 14, lines: 3 }],
      [{ name: "Ruinous Leap", shape: "blink", power: 1.5, radius: 4.5 }, { name: "Ember Quake", shape: "ring", power: 1.4, inner: 3, radius: 10, hazard: 5, element: "fire" }],
    ],
  },
  nyxara: { // v11.4: the Sorrow Herald
    name: "Nyxara, the Sorrow Herald", element: "ice", damage: 15, adds: [[id("wraith"), 2]],
    moves: [
      [{ name: "Weeping Lance", shape: "line", power: 1.2, length: 16, element: "ice" }, { name: "Lament", shape: "ring", power: 1.1, inner: 2, radius: 8 }],
      [{ name: "Rain of Tears", shape: "barrage", power: 1.0, radius: 3, count: 6, hazard: 6, element: "ice" }, { name: "The Lantern Calls", shape: "pull", power: 1.1, radius: 12 }],
      [{ name: "Sorrow Unending", shape: "slam", power: 1.9, radius: 9, delay: 45, element: "ice" }, { name: "Grief Step", shape: "blink", power: 1.3, radius: 3.5 }],
    ],
  },
  brain_eater: { // v10
    name: "Brain Eater", title: "Devourer of Minds", element: "arcane", damage: 14, style: "caster", adds: [[id("shadow_demon"), 2]],
    moves: [
      [{ name: "Mind Blast", shape: "ring", power: 1.1, inner: 2, radius: 8 }, { name: "Psychic Lance", shape: "line", power: 1.2, length: 16 },
        { name: "Dominate", shape: "pull", power: 0.9, radius: 10, effects: [["slowness", 3, 3]] }],
      [{ name: "Tentacle Grasp", shape: "pull", power: 1.1, radius: 12 }, { name: "Thought Storm", shape: "barrage", power: 1.0, radius: 3, count: 5 },
        { name: "Psychic Waves", shape: "waves", power: 1.1, radius: 12, count: 4, effects: [["nausea", 4, 0]] }],
      [{ name: "Devour the Mind", shape: "slam", power: 2.0, radius: 9, delay: 50, effects: [["weakness", 6, 1]] }, { name: "Phase Step", shape: "blink", power: 1.3, radius: 3.5 },
        { name: "Shattered Thoughts", shape: "line", power: 1.3, length: 14, lines: 4 }],
    ],
  },
  buser: {
    name: "Buser, King of the Bafolk", title: "Lord of the Hill Tribes", element: "none", damage: 15, style: "warrior", adds: [[id("bafolk"), 2]],
    moves: [
      [{ name: "Cleaving Charge", shape: "line", power: 1.2, length: 12 }, { name: "Axe Whirl", shape: "slam", power: 1.1, radius: 5 },
        { name: "Horned Rush", shape: "blink", power: 1.2, radius: 3.5 }],
      [{ name: "War Horn of the Hills", shape: "summon", power: 1, radius: 5, type: id("bafolk"), count: 3 }, { name: "Stampede", shape: "line", power: 1.2, length: 14, lines: 3 },
        { name: "Hoofquake", shape: "waves", power: 1.1, radius: 11, count: 3 }],
      [{ name: "Skull-Splitter", shape: "slam", power: 2.0, radius: 8, delay: 45, effects: [["slowness", 3, 1]] }, { name: "Hurled Axes", shape: "barrage", power: 1.0, radius: 2.5, count: 6 },
        { name: "King's Cleave", shape: "line", power: 1.4, length: 12, lines: 4 }],
    ],
  },
  evil_lord_envy: {
    name: "Evil Lord Envy", title: "The Green-Eyed Covetous", element: "acid", damage: 16, style: "caster",
    moves: [
      [{ name: "Covetous Grasp", shape: "pull", power: 1.0, radius: 10 }, { name: "Bile Spray", shape: "line", power: 1.2, length: 12, lines: 3, hazard: 5 },
        { name: "Thousand Eyes", shape: "ring", power: 1.0, inner: 2, radius: 8, effects: [["blindness", 2, 0]] }],
      [{ name: "Green-Eyed Rain", shape: "barrage", power: 1.0, radius: 3, count: 6, hazard: 6 }, { name: "Envy's Shadow", shape: "blink", power: 1.3, radius: 3.5 },
        { name: "Tides of Bile", shape: "waves", power: 1.1, radius: 12, count: 3, effects: [["poison", 4, 1]] }],
      [{ name: "Poisoned Halo", shape: "ring", power: 1.5, inner: 3, radius: 11, hazard: 6 }, { name: "Covet All", shape: "slam", power: 2.0, radius: 10, delay: 50, effects: [["poison", 6, 1], ["weakness", 5, 1]] },
        { name: "Venom Lances", shape: "line", power: 1.3, length: 14, lines: 4 }],
    ],
  },
  evil_lord_greed: {
    name: "Evil Lord Greed", title: "The Gilded Hoarder", element: "fire", damage: 16, style: "caster",
    moves: [
      [{ name: "Golden Hail", shape: "barrage", power: 1.0, radius: 3, count: 5 }, { name: "Grasping Chains", shape: "pull", power: 1.1, radius: 11, effects: [["slowness", 3, 2]] },
        { name: "Tithe of Fire", shape: "line", power: 1.2, length: 14, lines: 3 }],
      [{ name: "Molten Hoard", shape: "ring", power: 1.3, inner: 3, radius: 10, hazard: 6 }, { name: "Coin Storm", shape: "waves", power: 1.1, radius: 12, count: 3 },
        { name: "Padlock Snare", shape: "blink", power: 1.2, radius: 3.5, effects: [["slowness", 3, 4]] }],
      [{ name: "Avarice Unbound", shape: "slam", power: 2.0, radius: 10, delay: 50, hazard: 6 }, { name: "Rain of Molten Gold", shape: "barrage", power: 1.3, radius: 3.5, count: 8, hazard: 6, delay: 45 },
        { name: "All Is Mine", shape: "pull", power: 1.4, radius: 14 }],
    ],
  },
  quagoa_warlord: {
    name: "Quagoa Warlord", title: "Lord of the Burrowing Clans", element: "none", damage: 15, style: "warrior", adds: [[id("quagoa"), 2]],
    moves: [
      [{ name: "Burrowing Charge", shape: "line", power: 1.2, length: 12 }, { name: "Pick Slam", shape: "slam", power: 1.1, radius: 5 },
        { name: "Claw Rake", shape: "line", power: 1.1, length: 9, lines: 3 }],
      [{ name: "Cave-In", shape: "barrage", power: 1.0, radius: 3, count: 5 }, { name: "Clan Muster", shape: "summon", power: 1, radius: 5, type: id("quagoa"), count: 3 },
        { name: "Tunnel Collapse", shape: "waves", power: 1.1, radius: 11, count: 3 }],
      [{ name: "Tremor of the Deep", shape: "ring", power: 1.4, inner: 2.5, radius: 10 }, { name: "Ambush from Below", shape: "blink", power: 1.4, radius: 4 },
        { name: "Mountain-Breaker Pick", shape: "slam", power: 2.0, radius: 9, delay: 50, effects: [["slowness", 4, 2]] }],
    ],
  },
  rune_golem: {
    name: "Rune Golem of the Royal Forge", title: "Guardian of the Dwarven Forge", element: "lightning", damage: 18, style: "warrior",
    moves: [
      [{ name: "Anvil Fall", shape: "slam", power: 1.1, radius: 6 }, { name: "Rune Beam", shape: "line", power: 1.2, length: 16 },
        { name: "Spark Shower", shape: "barrage", power: 1.0, radius: 3, count: 4 }],
      [{ name: "Runic Lattice", shape: "line", power: 1.2, length: 14, lines: 4 }, { name: "Forge Magnet", shape: "pull", power: 1.1, radius: 11 },
        { name: "Thunder Tides", shape: "waves", power: 1.1, radius: 12, count: 3 }],
      [{ name: "Overcharged Core", shape: "ring", power: 1.5, inner: 3, radius: 10 }, { name: "Storm of Runes", shape: "barrage", power: 1.2, radius: 3, count: 7 },
        { name: "Forge Heart Detonation", shape: "slam", power: 2.1, radius: 11, delay: 55, hazard: 6 }],
    ],
  },
  dark_young: {
    name: "Dark Young", title: "Spawn of the Black Goat", element: "acid", damage: 15,
    moves: [
      [{ name: "Grasping Tendrils", shape: "pull", power: 1.0, radius: 10 }, { name: "Trample", shape: "line", power: 1.2, length: 14 },
        { name: "Hoof Stomp", shape: "slam", power: 1.1, radius: 6 }],
      [{ name: "Spore Bloom", shape: "barrage", power: 1.0, radius: 3, count: 6, hazard: 6 }, { name: "Writhing Tides", shape: "waves", power: 1.1, radius: 12, count: 3 },
        { name: "Thousand Mouths", shape: "ring", power: 1.2, inner: 2, radius: 9, effects: [["poison", 4, 1]] }],
      [{ name: "Black Goat's Feast", shape: "slam", power: 2.0, radius: 10, delay: 50, effects: [["wither", 5, 1]] }, { name: "Tendril Lances", shape: "line", power: 1.3, length: 14, lines: 4 },
        { name: "Call of the Thousand Young", shape: "pull", power: 1.4, radius: 14 }],
    ],
  },
  decem: {
    name: "Decem Hougan", title: "The Elf King", element: "acid", damage: 13, style: "caster", adds: [[id("behemoth"), 1]],
    moves: [
      [{ name: "Elemental Rain", shape: "barrage", power: 1.0, radius: 3, count: 4 }, { name: "Root Spear", shape: "line", power: 1.2, length: 14 },
        { name: "Royal Disdain", shape: "pull", power: 0.9, radius: 9 }],
      [{ name: "Wild Growth", shape: "ring", power: 1.2, inner: 2.5, radius: 9, hazard: 6 }, { name: "King's Command", shape: "line", power: 1.2, length: 16, lines: 3 },
        { name: "Spirit Gale", shape: "waves", power: 1.1, radius: 12, count: 3 }],
      [{ name: "Wrath of the Elf King", shape: "slam", power: 2.0, radius: 10, delay: 50, effects: [["slowness", 3, 2]] }, { name: "Elemental Storm", shape: "barrage", power: 1.3, radius: 3.5, count: 7 },
        { name: "Sylvan Step", shape: "blink", power: 1.3, radius: 3.5 }],
    ],
  },
  zesshi: {
    name: "Zesshi Zetsumei", title: "Trump Card of the Slane Theocracy", element: "dark", damage: 17, style: "warrior",
    moves: [
      [{ name: "Scythe Reap", shape: "slam", power: 1.1, radius: 5 }, { name: "Godspeed", shape: "blink", power: 1.3, radius: 3.5 },
        { name: "Moonlit Arc", shape: "line", power: 1.2, length: 12, lines: 3 }],
      [{ name: "Scythe Cross", shape: "line", power: 1.3, length: 14, lines: 4 }, { name: "Antilife Cocoon", shape: "ring", power: 1.3, inner: 2.5, radius: 9 },
        { name: "Reaper's Tide", shape: "waves", power: 1.1, radius: 12, count: 3, effects: [["wither", 3, 0]] }],
      [{ name: "Final Judgement", shape: "barrage", power: 1.3, radius: 3, count: 7 }, { name: "Divine Kin's Rush", shape: "blink", power: 1.6, radius: 4.5 },
        { name: "Moon of Ending", shape: "slam", power: 2.2, radius: 11, delay: 55, effects: [["wither", 6, 1]] }],
    ],
  },
  dominion_authority: {
    name: "Dominion Authority", title: "Highest of the Summoned Angels", element: "holy", damage: 13, style: "caster", adds: [[id("archangel_flame"), 2]],
    moves: [
      [{ name: "Holy Smite", shape: "barrage", power: 1.0, radius: 3, count: 4 }, { name: "Scepter Beam", shape: "line", power: 1.2, length: 16 },
        { name: "Halo Flare", shape: "ring", power: 1.0, inner: 2, radius: 8 }],
      [{ name: "Sacred Ring", shape: "ring", power: 1.3, inner: 3, radius: 10 }, { name: "Choir of Light", shape: "waves", power: 1.1, radius: 12, count: 3 },
        { name: "Call the Host", shape: "summon", power: 1, radius: 6, type: id("archangel_flame"), count: 2 }],
      [{ name: "Judgement Day", shape: "slam", power: 2.0, radius: 10, delay: 50, hazard: 6 }, { name: "Cross of Heaven", shape: "line", power: 1.3, length: 16, lines: 4 },
        { name: "Seraph's Descent", shape: "blink", power: 1.4, radius: 4 }],
    ],
  },
  go_gin: {
    name: "Go Gin", title: "Champion of the Imperial Arena", element: "none", damage: 15, style: "warrior",
    moves: [
      [{ name: "Club Slam", shape: "slam", power: 1.1, radius: 5 }, { name: "Bull Rush", shape: "line", power: 1.2, length: 12 },
        { name: "Chain Lash", shape: "pull", power: 1.0, radius: 9 }],
      [{ name: "Ground Pound", shape: "ring", power: 1.2, inner: 2, radius: 9 }, { name: "Arena Rocks", shape: "barrage", power: 1.0, radius: 3, count: 5 },
        { name: "Roar of the Crowd", shape: "waves", power: 1.1, radius: 11, count: 3, effects: [["weakness", 3, 0]] }],
      [{ name: "Champion's Smash", shape: "slam", power: 2.0, radius: 9, delay: 50 }, { name: "Gladiator's Leap", shape: "blink", power: 1.5, radius: 4 },
        { name: "Spiked Sweep", shape: "line", power: 1.3, length: 10, lines: 4 }],
    ],
  },
  zero: {
    name: "Zero", title: "Leader of the Six Arms", element: "none", damage: 13, style: "warrior",
    moves: [
      [{ name: "Leopard Rush", shape: "line", power: 1.2, length: 12 }, { name: "Phoenix Palm", shape: "blink", power: 1.2, radius: 3 },
        { name: "Falcon Kick", shape: "line", power: 1.1, length: 9, lines: 3 }],
      [{ name: "Spirit Burst", shape: "slam", power: 1.2, radius: 6 }, { name: "Rhino Charge", shape: "line", power: 1.3, length: 14 },
        { name: "Beast Spirit Waves", shape: "waves", power: 1.1, radius: 11, count: 3 }],
      [{ name: "Six Arms Fury", shape: "line", power: 1.3, length: 10, lines: 4 }, { name: "Lion King's Strike", shape: "slam", power: 2.0, radius: 9, delay: 45, effects: [["weakness", 4, 1]] },
        { name: "Buffalo Barrage", shape: "barrage", power: 1.1, radius: 2.5, count: 6 }],
    ],
  },
};

/** At what share of its health a boss moves to its second and third phase. */
export const PHASES = [0.66, 0.33];
const GREAT_CADENCE = [6, 5, 4, 3.2];
/** The phase thresholds of a boss. @param {Boss} info */
export function phasesOf(info) {
  return info.phases ?? PHASES;
}
const POSE = (/** @type {string} */ name) => `animation.overlord.${name}`;
/** The pose a boss takes as it winds up each shape of move, by its style. */
const POSES = {
  warrior: { slam: POSE("weapon_slam"), ring: POSE("weapon_spin"), line: POSE("weapon_thrust"), barrage: POSE("weapon_uppercut"), pull: POSE("party_taunt"),
    blink: POSE("weapon_slash"), summon: POSE("party_summon"), waves: POSE("weapon_awaken") },
  caster: { slam: POSE("cast_slam"), ring: POSE("cast_sweep"), line: POSE("cast_point"), barrage: POSE("cast_raise"), pull: POSE("cast_channel"),
    blink: POSE("cast_point"), summon: POSE("cast_summon"), waves: POSE("cast_super") },
};
/** The pose for a move, if the boss has a style. @param {Boss} info @param {Move} move */
export function poseFor(info, move) {
  if (!info.style) return undefined;
  if (move.power >= 2) return info.style === "caster" ? POSE("cast_god") : POSE("weapon_awaken"); // a final blow
  return POSES[info.style][move.shape];
}
/** Seconds between moves in each phase. */
const CADENCE = [7, 5.5, 4];
const RANGE = 28; // a boss acts only with a player this close
const WARN = 34; // ticks between the warning and the blow, unless a move says otherwise

// ------------------------------------------------------------------ state

/**
 * @typedef {{ entity: Entity, key: string, phase: number, next: number, pending: Pending | undefined, seen: Set<string> }} Fight
 * @typedef {{ move: Move, at: number, spots: Vector3[], lines: { from: Vector3, dir: Vector3 }[] }} Pending
 * @typedef {{ dimension: import("@minecraft/server").Dimension, at: Vector3, radius: number, until: number, damage: number, element: string, boss: Entity }} Hazard
 */
/** @type {Map<string, Fight>} */
export const fights = new Map();
/** @type {Hazard[]} */
export const hazards = [];

/** The boss entry of an entity, if it is one. @param {Entity} entity */
export function bossOf(entity) {
  if (!entity.typeId.startsWith(`${NS}:`)) return undefined;
  const key = entity.typeId.slice(NS.length + 1);
  return BOSSES[key] ? key : undefined;
}

/** @param {Entity} entity */
function share(entity) {
  try {
    const health = entity.getComponent("minecraft:health");
    return health && health.effectiveMax > 0 ? health.currentValue / health.effectiveMax : 1;
  } catch {
    return 1;
  }
}

/** Players near a spot. @param {Entity} boss @param {number} radius */
function playersNear(boss, radius, at = boss.location) {
  try {
    return boss.dimension.getPlayers({ location: at, maxDistance: radius }).filter((p) => p.isValid);
  } catch {
    return [];
  }
}

/** Shows a title to every player near a boss. @param {Entity} boss @param {string} title @param {string} subtitle */
function announce(boss, title, subtitle) {
  for (const player of playersNear(boss, 48)) {
    try {
      player.onScreenDisplay.setTitle(title, { subtitle, fadeInDuration: 4, stayDuration: 40, fadeOutDuration: 10 });
    } catch {
      // the player left
    }
  }
}

/** @param {Vector3} a @param {Vector3} b @param {number} [scale] */
function add(a, b, scale = 1) {
  return { x: a.x + b.x * scale, y: a.y + b.y * scale, z: a.z + b.z * scale };
}

/** @param {Entity} boss @param {Player} player @param {number} amount @param {Move} [move] */
function hurt(boss, player, amount, move) {
  try {
    player.applyDamage(amount, { cause: EntityDamageCause.magic, damagingEntity: boss });
  } catch {
    // the player left or is in creative mode
  }
  for (const [effect, seconds, amplifier] of move?.effects ?? []) {
    try {
      player.addEffect(effect, seconds * TICKS, { amplifier });
    } catch {
      // the player left
    }
  }
}

/** Distance from a point to a segment on the ground. @param {Vector3} p @param {Vector3} from @param {Vector3} dir @param {number} length */
function offLine(p, from, dir, length) {
  const t = Math.max(0, Math.min(length, (p.x - from.x) * dir.x + (p.z - from.z) * dir.z));
  return Math.hypot(p.x - (from.x + dir.x * t), p.z - (from.z + dir.z * t));
}

// ------------------------------------------------------------------ the fight

/** Registers a boss the first time it is seen. @param {Entity} entity */
export function engage(entity) {
  const key = bossOf(entity);
  if (!key || fights.has(entity.id)) return fights.get(entity.id);
  /** @type {Fight} */
  const fight = { entity, key, phase: 0, next: system.currentTick + 4 * TICKS, pending: undefined, seen: new Set() };
  fights.set(entity.id, fight);
  const info = BOSSES[key];
  if (info.title) announce(entity, `§4§l${info.name}`, `§c${info.title}`);
  return fight;
}

/** The moves a boss can use in its current phase. @param {Fight} fight */
export function movesOf(fight) {
  return BOSSES[fight.key].moves.slice(0, fight.phase + 1).flat();
}

/**
 * One step of a fight: a change of phase, a blow that is due, or a new move.
 * @param {Fight} fight @param {number} now @param {() => number} [random]
 */
export function step(fight, now, random = Math.random) {
  const boss = fight.entity;
  const info = BOSSES[fight.key];
  const near = playersNear(boss, RANGE);
  for (const p of near) fight.seen.add(p.id);
  const health = share(boss);
  const phases = phasesOf(info);
  while (fight.phase < phases.length && health <= phases[fight.phase]) changePhase(fight);
  if (fight.phase >= 2 && now % (2 * TICKS) === 0) fx.puff(boss.dimension, "flame_linger", add(boss.location, { x: 0, y: 1.2, z: 0 }), info.element, 1.2);
  if (fight.pending) {
    const pending = fight.pending;
    if (now >= pending.at) {
      fight.pending = undefined;
      resolve(fight, pending);
    } else if ((pending.at - now) % 8 === 0) warn(boss, pending, info);
    return;
  }
  if (near.length === 0 || now < fight.next) return;
  const moves = movesOf(fight);
  const move = moves[Math.floor(random() * moves.length)];
  const target = near[Math.floor(random() * near.length)];
  begin(fight, move, target, now, random);
  const cadence = info.cadence ?? (info.phases ? GREAT_CADENCE : CADENCE);
  fight.next = now + Math.round(cadence[Math.min(fight.phase, cadence.length - 1)] * TICKS) + (move.delay ?? WARN);
}

/** @param {Fight} fight */
function changePhase(fight) {
  fight.phase += 1;
  const boss = fight.entity;
  const info = BOSSES[fight.key];
  const last = fight.phase >= phasesOf(info).length;
  announce(boss, `§c${info.name}`, last ? "§4Enraged!" : `§6Phase ${fight.phase + 1}`);
  const d = boss.dimension;
  try {
    boss.addEffect("resistance", 2 * TICKS, { amplifier: 4, showParticles: false }); // a moment's respite while it changes
    if (last) {
      boss.addEffect("strength", 20000000, { amplifier: 0, showParticles: false });
      boss.addEffect("speed", 20000000, { amplifier: 0, showParticles: false });
    }
  } catch {
    // the boss is unloading
  }
  fx.pillar(d, boss.location, info.element, 6);
  fx.nova(d, add(boss.location, { x: 0, y: 1, z: 0 }), info.element, 5);
  fx.shake(d, boss.location, 16, 0.4, 0.5);
  for (const p of playersNear(boss, 5)) {
    try {
      const dx = p.location.x - boss.location.x;
      const dz = p.location.z - boss.location.z;
      const length = Math.hypot(dx, dz) || 1;
      p.applyKnockback({ x: (dx / length) * 1.6, z: (dz / length) * 1.6 }, 0.45);
    } catch {
      // cannot be moved
    }
  }
  for (const [type, count] of info.adds ?? []) {
    for (let i = 0; i < count; i++) {
      const a = (i / count) * Math.PI * 2;
      try {
        const add_ = d.spawnEntity(type, { x: boss.location.x + Math.cos(a) * 3, y: boss.location.y, z: boss.location.z + Math.sin(a) * 3 });
        add_.addTag("overlord_boss_add");
        fx.rise(d, add_.location, info.element, 0.9);
      } catch {
        // no room
      }
    }
  }
  fight.next = system.currentTick + 2 * TICKS;
  fight.pending = undefined;
}

/**
 * Starts a move: picks where it will land and warns everyone.
 * @param {Fight} fight @param {Move} move @param {Player} target @param {number} now @param {() => number} random
 */
function begin(fight, move, target, now, random) {
  const boss = fight.entity;
  const info = BOSSES[fight.key];
  /** @type {Pending} */
  const pending = { move, at: now + (move.delay ?? WARN), spots: [], lines: [] };
  if (move.shape === "summon") {
    pending.at = now;
  } else if (move.shape === "barrage") {
    for (const p of playersNear(boss, RANGE)) pending.spots.push({ ...p.location });
    for (let i = pending.spots.length; i < (move.count ?? 3); i++) {
      const a = random() * Math.PI * 2;
      const r = 3 + random() * 7;
      pending.spots.push({ x: boss.location.x + Math.cos(a) * r, y: boss.location.y, z: boss.location.z + Math.sin(a) * r });
    }
  } else if (move.shape === "line") {
    const dx = target.location.x - boss.location.x;
    const dz = target.location.z - boss.location.z;
    const base = Math.atan2(dz, dx);
    const count = move.lines ?? 1;
    for (let i = 0; i < count; i++) {
      const angle = count === 4 ? base + (i * Math.PI) / 2 : base + (i - (count - 1) / 2) * 0.45;
      pending.lines.push({ from: { ...boss.location }, dir: { x: Math.cos(angle), y: 0, z: Math.sin(angle) } });
    }
  } else if (move.shape === "blink") {
    // It will appear behind its target: the circle is drawn there.
    let view = { x: 0, y: 0, z: 1 };
    try {
      view = target.getViewDirection();
    } catch {
      // keep the default
    }
    const length = Math.hypot(view.x, view.z) || 1;
    pending.spots.push({ x: target.location.x - (view.x / length) * 2, y: target.location.y, z: target.location.z - (view.z / length) * 2 });
    pending.at = now + Math.min(move.delay ?? WARN, 22); // a blink gives less warning
  } else if (move.shape === "pull") {
    for (const p of playersNear(boss, move.radius ?? 8)) {
      try {
        const dx = boss.location.x - p.location.x;
        const dz = boss.location.z - p.location.z;
        const length = Math.hypot(dx, dz) || 1;
        p.applyKnockback({ x: (dx / length) * 1.3, z: (dz / length) * 1.3 }, 0.2);
      } catch {
        // cannot be moved
      }
    }
  }
  fight.pending = pending;
  const pose = poseFor(info, move);
  if (pose) {
    try {
      boss.playAnimation(pose, { blendOutTime: 0.25 });
    } catch {
      // poses are cosmetic
    }
  }
  for (const p of playersNear(boss, 40)) {
    try {
      notify(p, `§c${info.name}: §e${move.name}!`);
    } catch {
      // the player left
    }
  }
  try {
    boss.dimension.playSound("mob.evocation_illager.prepare_attack", boss.location, { volume: 1.2, pitch: 0.7 });
  } catch {
    // cosmetic only
  }
  warn(boss, pending, info);
}

/** Draws the warning of a move that is coming. @param {Entity} boss @param {Pending} pending @param {Boss} info */
function warn(boss, pending, info) {
  const d = boss.dimension;
  const move = pending.move;
  const element = move.element ?? info.element;
  if (move.shape === "slam" || move.shape === "pull") {
    fx.circle(d, boss.location, element, move.radius ?? 6);
  } else if (move.shape === "ring") {
    fx.ring(d, boss.location, element, move.radius ?? 8);
    fx.circle(d, boss.location, "none", move.inner ?? 2.5); // the safe ground stays pale
  } else if (move.shape === "barrage" || move.shape === "blink") {
    for (const spot of pending.spots) fx.circle(d, spot, element, move.radius ?? 3);
  } else if (move.shape === "line") {
    for (const line of pending.lines) {
      for (let s = 1.5; s <= (move.length ?? 12); s += 3) fx.circle(d, add(line.from, line.dir, s), element, 1.2);
    }
  } else if (move.shape === "waves") {
    const count = move.count ?? 3;
    for (let k = 1; k <= count; k++) fx.ring(d, boss.location, k % 2 ? element : "none", ((move.radius ?? 12) * k) / count);
  }
}

/** The blow falls. @param {Fight} fight @param {Pending} pending */
function resolve(fight, pending) {
  const boss = fight.entity;
  if (!boss.isValid) return;
  const info = BOSSES[fight.key];
  const move = pending.move;
  const element = move.element ?? info.element;
  const damage = info.damage * move.power;
  const d = boss.dimension;
  /** @type {Vector3[]} */
  const leave = [];
  if (move.shape === "summon") {
    for (let i = 0; i < (move.count ?? 1); i++) {
      try {
        d.spawnEntity(move.type ?? id("old_guarder"), add(boss.location, { x: i - 1, y: 0, z: 1 })).addTag("overlord_boss_add");
      } catch {
        // no room
      }
    }
    return;
  }
  if (move.shape === "slam" || move.shape === "pull") {
    for (const p of playersNear(boss, move.radius ?? 6)) hurt(boss, p, damage, move);
    fx.nova(d, boss.location, element, move.radius ?? 6);
    fx.shake(d, boss.location, (move.radius ?? 6) + 8, 0.35, 0.4);
    leave.push({ ...boss.location });
  } else if (move.shape === "ring") {
    const inner = move.inner ?? 2.5;
    for (const p of playersNear(boss, move.radius ?? 8)) {
      if (Math.hypot(p.location.x - boss.location.x, p.location.z - boss.location.z) >= inner) hurt(boss, p, damage, move);
    }
    fx.ring(d, boss.location, element, move.radius ?? 8);
    fx.nova(d, boss.location, element, inner);
    fx.shake(d, boss.location, (move.radius ?? 8) + 6, 0.3, 0.4);
  } else if (move.shape === "barrage") {
    for (const spot of pending.spots) {
      for (const p of playersNear(boss, move.radius ?? 3, spot)) hurt(boss, p, damage, move);
      fx.fall(d, spot, element, 6);
      system.runTimeout(() => fx.nova(d, spot, element, move.radius ?? 3), 6);
      leave.push(spot);
    }
  } else if (move.shape === "line") {
    const length = move.length ?? 12;
    const hit = new Set();
    for (const line of pending.lines) {
      for (const p of playersNear(boss, length + 2, line.from)) {
        if (hit.has(p.id) || offLine(p.location, line.from, line.dir, length) > 1.6) continue;
        hit.add(p.id);
        hurt(boss, p, damage, move);
      }
      fx.beam(d, add(line.from, { x: 0, y: 1, z: 0 }), add(add(line.from, line.dir, length), { x: 0, y: 1, z: 0 }), element, 1.6);
      for (let s = 2; s <= length; s += 4) leave.push(add(line.from, line.dir, s));
    }
  } else if (move.shape === "blink") {
    const spot = pending.spots[0];
    try {
      boss.teleport(spot, { checkForBlocks: true });
    } catch {
      // no room behind the target: it strikes from where it stands
    }
    fx.blink(d, boss.location, spot, element);
    for (const p of playersNear(boss, move.radius ?? 3.5, spot)) hurt(boss, p, damage, move);
    fx.nova(d, spot, element, move.radius ?? 3.5);
  } else if (move.shape === "waves") {
    const count = move.count ?? 3;
    const reach = move.radius ?? 12;
    const centre = { ...boss.location };
    for (let k = 0; k < count; k++) {
      const inner = (reach * k) / count;
      const outer = (reach * (k + 1)) / count;
      const roll = () => {
        try {
          for (const p of playersNear(boss, outer, centre)) {
            const far = Math.hypot(p.location.x - centre.x, p.location.z - centre.z);
            if (far >= inner) hurt(boss, p, damage, move);
          }
          fx.ring(d, centre, element, outer);
          fx.shake(d, centre, outer + 4, 0.25, 0.3);
        } catch {
          // the boss is gone
        }
      };
      if (k === 0) roll();
      else system.runTimeout(roll, k * 10);
    }
  }
  if (move.hazard) {
    for (const at of leave) hazards.push({ dimension: d, at, radius: move.shape === "barrage" ? (move.radius ?? 3) : 2.5, until: system.currentTick + move.hazard * TICKS, damage: info.damage * 0.15, element, boss });
  }
  fx.light(d, add(boss.location, { x: 0, y: 1, z: 0 }), 14, 8);
}

/** Burning, freezing or poisoned ground hurts whoever stands on it. @param {number} now */
export function tickHazards(now) {
  for (let i = hazards.length - 1; i >= 0; i--) {
    const h = hazards[i];
    if (now >= h.until || !h.boss.isValid) {
      hazards.splice(i, 1);
      continue;
    }
    fx.afterglow(h.dimension, h.at, h.element, h.radius);
    try {
      for (const p of h.dimension.getPlayers({ location: h.at, maxDistance: h.radius })) hurt(h.boss, p, h.damage);
    } catch {
      // the ground is unloading
    }
  }
}

/** Finds bosses near players, every two seconds. */
function scan() {
  for (const player of world.getAllPlayers()) {
    try {
      for (const entity of player.dimension.getEntities({ location: player.location, maxDistance: 40, families: ["monster"] })) {
        if (bossOf(entity)) engage(entity);
      }
    } catch {
      // the player is changing dimension
    }
  }
}

system.runInterval(() => {
  const now = system.currentTick;
  if (now % (2 * TICKS) === 0) scan();
  for (const [key, fight] of fights) {
    if (!fight.entity.isValid) {
      fights.delete(key);
      continue;
    }
    try {
      step(fight, now);
    } catch {
      // the boss is unloading
    }
  }
  if (now % 10 === 0) tickHazards(now);
}, 2);

// ------------------------------------------------------------------ rewards

/** Gear materials a boss leaves to each of its foes. */
export const GEMS = ["ruby", "sapphire", "topaz", "jade", "onyx", "sunstone"].map((g) => id(`gem_${g}`));

/**
 * Pays a fallen boss's foes: refining stones and gems for everyone who fought it, and a Codex the first
 * time each of them defeats this boss. Returns the players paid.
 * @param {Entity} dead @param {string} key @param {Set<string>} seen @param {() => number} [random]
 */
export function reward(dead, key, seen, random = Math.random) {
  const info = BOSSES[key];
  /** @type {Player[]} */
  const paid = [];
  let health = 0;
  try {
    health = dead.getComponent("minecraft:health")?.effectiveMax ?? 0;
  } catch {
    // gone
  }
  for (const player of playersNear(dead, 48)) {
    if (seen.size > 0 && !seen.has(player.id)) continue;
    const stones = 2 + Math.floor(random() * 3);
    giveItem(player, id("refining_stone"), stones);
    const gems = health >= 700 ? 2 : 1;
    for (let i = 0; i < gems; i++) giveItem(player, GEMS[Math.floor(random() * GEMS.length)], 1);
    const p = profileOf(player);
    if (!Array.isArray(p.bosses)) p.bosses = [];
    let line = `§6[Boss] §f${info.name} is defeated! §b${stones} Refining Stones§f and §d${gems} gem${gems > 1 ? "s" : ""}§f.`;
    if (!p.bosses.includes(key)) {
      p.bosses.push(key);
      giveItem(player, id("codex_of_skills"), 1);
      line += ` §5First victory: a Codex of the Supreme Beings!`;
    }
    touch(player);
    try {
      player.sendMessage(line);
    } catch {
      // the player left
    }
    paid.push(player);
  }
  return paid;
}

world.afterEvents.entityDie.subscribe((event) => {
  try {
    const dead = event.deadEntity;
    const key = bossOf(dead);
    if (!key) return;
    const fight = fights.get(dead.id);
    fights.delete(dead.id);
    fx.pillar(dead.dimension, dead.location, BOSSES[key].element, 7);
    fx.nova(dead.dimension, { x: dead.location.x, y: dead.location.y + 1, z: dead.location.z }, BOSSES[key].element, 6);
    reward(dead, key, fight?.seen ?? new Set());
  } catch {
    // the boss is already unloaded
  }
});
