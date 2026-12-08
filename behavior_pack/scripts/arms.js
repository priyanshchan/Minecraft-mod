// Overlord: Tomb of Nazarick - weapons and armour in play.
//
// Weapons: every weapon of the add-on belongs to a kind (blade, greatsword, heavy, dagger, polearm,
// fist, staff, whip) and an element. Melee blows leave a crescent in the weapon's colour; every
// third blow in a quick chain is a finisher of the weapon's kind; dealing damage fills an Awakening
// gauge, and a full gauge awakens the weapon (sneak + use) for twelve seconds of stronger, burning
// blows. Weapons that had no active art now have one.
//
// Armour: two pieces of a set give a small bonus and four the full one (main.js keeps the old
// full-set effects); a full set surrounds its wearer with its own particles and grants an Armour Art,
// used by tapping sneak twice.
import { world, system, EntityDamageCause, EquipmentSlot } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { healPlayer, notify, profileOf, registerMenu, restoreMana } from "./rpg.js";
import * as fx from "./vfx.js";
import * as motions from "./motions.js"; // v11.5: every moment of a fight has its motion
import * as impacts from "./impacts.js"; // v11.7: every blow lands on the foe with an impact, and it recoils

const NS = "overlord";
const id = (/** @type {string} */ name) => `${NS}:${name}`;
const TICKS = 20;

/** @typedef {import("@minecraft/server").Player} Player */
/** @typedef {import("@minecraft/server").Entity} Entity */
/** @typedef {import("@minecraft/server").Vector3} Vector3 */
/** @typedef {"blade" | "greatsword" | "heavy" | "dagger" | "polearm" | "fist" | "staff" | "whip"} Kind */

// ------------------------------------------------------------------ tables

/** What each kind of weapon does as the third blow of a chain. */
/** @type {Record<Kind, { name: string, help: string }>} */
export const FINISHERS = {
  blade: { name: "Crescent Cut", help: "a wide cut that strikes every foe in front of you for 70% of the blow" },
  greatsword: { name: "Cleaving Arc", help: "a full spin that strikes every foe within 3.5 blocks for 80% of the blow" },
  heavy: { name: "Earthbreaker", help: "a shockwave that strikes and lifts every foe within 4 blocks for 70% of the blow" },
  dagger: { name: "Thousand Cuts", help: "four more cuts on the target, each for 30% of the blow, and it withers" },
  polearm: { name: "Piercing Thrust", help: "a thrust that runs through everything in a 6-block line for 90% of the blow" },
  fist: { name: "Rising Dragon", help: "an uppercut for the full blow again that throws the target into the air" },
  staff: { name: "Arcane Burst", help: "a burst of magic around the target for 60% of the blow, and 6 mana back" },
  whip: { name: "Chain Lash", help: "the lash leaps to three more foes within 5 blocks for 60% of the blow" },
};

/**
 * Every weapon of the add-on: its kind, its element (the colour of its effects) and its arts.
 * `trait` is what each blow does (most of it in main.js); `art` is what using it does.
 * @type {Record<string, { kind: Kind, element: string, trait: string, art: string }>}
 */
export const WEAPONS = {
  // v11.4: the legendary arms - god-tier (level 80) and of the unknown tier (level 100)
  thanatos_scythe: { kind: "polearm", element: "dark", trait: "withers the target and draws 2 mana from every blow", art: "Harvest of Souls: a sweeping cut through every foe within 8 blocks; each one it slays gives you 4 health and 10 mana" },
  dragon_emperor_gauntlets: { kind: "fist", element: "fire", trait: "one blow in three bursts in dragonfire round the foe", art: "Dragon Emperor's Roar: a torrent of dragonfire 12 blocks long, burning and hurling back everything before you" },
  world_tree_staff: { kind: "staff", element: "holy", trait: "+50% spell power and spells cost a quarter less mana while held", art: "Roots of All Worlds: roots burst up across 14 blocks, binding and crushing every foe for three seconds while you and your allies are healed" },
  ragnarok_blade: { kind: "greatsword", element: "arcane", trait: "every blow cuts again for half its harm, and one in ten erases a lesser foe outright", art: "End of Days: a 24-block cleave through the world - lesser foes in its path are erased, great ones lose a fifth of their life" },
  genesis_hammer: { kind: "heavy", element: "lightning", trait: "lightning falls on every foe it strikes for a third of the blow, and one blow in five shakes the earth for 6 blocks round", art: "Genesis: the hammer forges the world anew - the ground breaks open for 16 blocks round, hurling every foe skyward, then the storm strikes each of them three times while you are shielded" },
  gungnir: { kind: "polearm", element: "fire", trait: "every blow runs on through the foes behind the target for half its harm and sets them burning, and one blow in four calls the spear's fire down on the target", art: "Never-Missing Throw: Gungnir is hurled at up to eight foes within 32 blocks, one after another - it never misses, piercing each for 60 (a great foe loses a tenth of its life) and setting it ablaze - then returns to your hand in a blaze that shields you" },
  polaris_staff: { kind: "staff", element: "arcane", trait: "+35% spell power while held, and one blow in four calls a falling star down on the foe", art: "Seven Stars Fall: seven stars fall one after another on the foes within 16 blocks, each bursting for 35 round where it lands, and you regain 30 mana" },
  raiju_fang: { kind: "dagger", element: "lightning", trait: "every blow jolts the foe for a quarter more and leaps to another foe within 6 blocks for a third", art: "Thunder Beast's Pounce: you lunge 10 blocks forward in a flash of lightning, striking every foe in your path for 40, and the lightning leaps among them twice more" },
  tsukuyomi_blade: { kind: "blade", element: "ice", trait: "every blow chills the foe, and a blow on a chilled foe shatters the frost for a third more", art: "Void Moon: a crescent of moonlight sweeps 14 blocks before you, cutting and freezing every foe in it - by night it cuts twice" },
  echidna_lash: { kind: "whip", element: "acid", trait: "every lash poisons the foe, and a poisoned foe takes a fifth more", art: "Brood of Echidna: the lash splits into nine serpents that bite up to nine foes within 12 blocks, poisoning, withering and weakening each one; every bite closes your wounds" },
  seraphim_judgement: { kind: "heavy", element: "holy", trait: "undead and demons take a third more, and one blow in five calls down holy light that heals you", art: "Judgement of the Seraphim: six pillars of holy fire fall round you and every foe within 10 blocks is smitten (undead and demons twice as hard) while you and your allies are healed and warded" },
  // v11.8: two common arms for the road, and two legendary ones (level 50) forged from Garmr's Ember Heart
  adventurer_longsword: { kind: "blade", element: "none", trait: "-", art: "-" },
  kingdom_spear: { kind: "polearm", element: "none", trait: "-", art: "-" },
  wyrmsbane: { kind: "greatsword", element: "lightning", trait: "dragons, beasts and demons take half again as much, and one blow in four calls down a thunderbolt", art: "Dragonfall: a leaping two-handed cleave that brings lightning down along a 10-block line before you, hurling foes back" },
  seven_flames_staff: { kind: "staff", element: "fire", trait: "+20% spell power while held, and every blow sets the foe ablaze", art: "Seven Flames: seven pillars of fire rise round you one after another, each burning every foe within 3 blocks of it" },
  // v11.9: five more common arms, and five legendary ones (level 50) forged on Garmr's Ember Heart from them
  hunters_knife: { kind: "dagger", element: "none", trait: "-", art: "-" },
  footman_mace: { kind: "heavy", element: "none", trait: "-", art: "-" },
  brawler_knuckles: { kind: "fist", element: "none", trait: "-", art: "-" },
  apprentice_staff: { kind: "staff", element: "none", trait: "-", art: "-" },
  mercenary_greatsword: { kind: "greatsword", element: "none", trait: "-", art: "-" },
  frostfang: { kind: "dagger", element: "ice", trait: "every blow chills the foe, and one blow in three leaves a frost wound that bites again a second later", art: "Winter Pack: three wolves of frost leap at up to three foes within 10 blocks, each bite freezing its foe in place" },
  starlit_rapier: { kind: "blade", element: "arcane", trait: "one blow in three is a mirror thrust that strikes again for half and gives back mana", art: "Starfall Flurry: you lunge at the foe you look at and strike it six times in a flurry of starlight, each thrust giving back mana" },
  venomclaw_gauntlets: { kind: "fist", element: "acid", trait: "every blow poisons the foe, and one blow in four sprays venom on the foes round it", art: "Venom Rush: eight swift jabs at the foe before you, the last bursting in a cloud of venom that poisons every foe within 4 blocks" },
  dawnhammer: { kind: "heavy", element: "holy", trait: "undead and demons take a quarter more and catch fire, and one blow in five heals you", art: "Sunrise: you slam the ground and the dawn breaks, burning every foe within 7 blocks (undead and demons twice as hard) and hurling them back while you and your allies are healed" },
  ebon_crescent: { kind: "polearm", element: "dark", trait: "every blow withers the foe and heals you for a tenth of the blow", art: "Reaping Crescent: one great sweep all round you cuts and withers every foe within 5 blocks, and each one you reap heals you" },
  // v11.10: two more common arms, and two legendary ones forged from the trophies of the side bosses (sidebosses.js)
  drover_whip: { kind: "whip", element: "none", trait: "-", art: "-" },
  militia_falchion: { kind: "blade", element: "none", trait: "-", art: "-" },
  dune_queen_lash: { kind: "whip", element: "acid", trait: "every lash poisons the foe, and one lash in three drags it towards you", art: "Queen's Sting: the lash stings up to five foes within 10 blocks one after another, poisoning and slowing each - a foe already poisoned is stung twice as hard" },
  wildheart_falchion: { kind: "blade", element: "ice", trait: "every blow heals you a little (a troll's heart beats in it), and one blow in four freezes the foe", art: "Call of the Wilds: a roar of the wild strikes and freezes every foe within 6 blocks, and the troll's blood mends you for eight seconds" },
  // v10: Neia's bow, the gift of the Sorcerer King
  shooting_star_bow: { kind: "staff", element: "holy", trait: "a fifth of blows loose a star at another foe", art: "Shooting Star: a volley of five stars, each falling on a foe within 24 blocks" },
  // v9.7: the divine arms - super-tier (level 70) and god-tier (level 80); see DIVINE below
  twilight_greatsword: { kind: "greatsword", element: "dark", trait: "withers the target", art: "Twilight Cross: two vast crossing cuts through everything in a 7-block arc before you, withering it" },
  thunderlord_glaive: { kind: "polearm", element: "lightning", trait: "one blow in four calls down lightning", art: "Wrath of the Thunder Lord: lightning falls on up to six foes within 14 blocks" },
  eight_elements_staff: { kind: "staff", element: "arcane", trait: "+30% spell power while held", art: "Elemental Convergence: six elements gather where you aim and burst through everything within 5 blocks" },
  longinus_reforged: { kind: "polearm", element: "holy", trait: "undead and demons take a quarter more", art: "Erasure: the foe you look at is erased from the world - a great foe loses a quarter of its life instead" },
  world_breaker: { kind: "greatsword", element: "arcane", trait: "a fifth of every blow cuts again, through anything", art: "World Severance: a 16-block cut through the world itself, and the rift it leaves cuts twice more" },
  nidhogg_fang: { kind: "dagger", element: "dark", trait: "drinks a fifth of every blow", art: "World-Eater's Bite: devours the life of every foe within 7 blocks, healing you and shielding you" },
  staff_of_ainz_ooal_gown: { kind: "staff", element: "dark", trait: "-", art: "Fireball; sneak: Grasp Heart" },
  spuit_lance: { kind: "polearm", element: "dark", trait: "drinks a quarter of every blow", art: "Blood Lance: an 8-block thrust of blood that heals you for half the harm" },
  ginnungagap: { kind: "heavy", element: "arcane", trait: "-", art: "Shockwave" },
  god_slaying_emperor_blade: { kind: "blade", element: "ice", trait: "blue flame slows the target", art: "Azure Draw: a lunging draw-cut through everything in 6 blocks" },
  death_knight_sword: { kind: "greatsword", element: "dark", trait: "-", art: "Undead Wrath: a cursed slam that withers everything within 4 blocks" },
  dark_warrior_greatsword: { kind: "greatsword", element: "dark", trait: "-", art: "Twin Blade Storm: two whirling turns that cut everything within 4 blocks" },
  razor_edge: { kind: "blade", element: "none", trait: "a second cut ignores armour", art: "Fourfold Slash: four instant cuts on the foe before you" },
  stiletto: { kind: "dagger", element: "fire", trait: "sets the target alight", art: "Stored Spell: releases a burst of fire on the foe you look at" },
  shadow_of_yggdrasil: { kind: "staff", element: "acid", trait: "-", art: "Earth Surge" },
  aura_whip: { kind: "whip", element: "acid", trait: "-", art: "Lash" },
  frost_pain: { kind: "blade", element: "ice", trait: "slows the target", art: "Icy Burst" },
  brain_katana: { kind: "blade", element: "none", trait: "-", art: "God Flash" },
  iron_gauntlets: { kind: "fist", element: "none", trait: "throws the target back", art: "Dragon Fist: a wave of force down a 6-block line that hurls foes away" },
  magic_rifle: { kind: "heavy", element: "lightning", trait: "-", art: "Fires a magic bullet" },
  runic_hammer: { kind: "heavy", element: "lightning", trait: "-", art: "Rune Burst" },
  fang_dagger: { kind: "dagger", element: "dark", trait: "drinks part of every blow", art: "Feral Pounce: leap at the foe you look at and bite deep" },
  charons_guidance: { kind: "polearm", element: "dark", trait: "-", art: "Reap" },
  angel_mace: { kind: "heavy", element: "holy", trait: "burns the undead with holy fire", art: "Judgement: holy light falls on every foe within 4 blocks, twice as hard on the undead" },
  hellfire_blade: { kind: "blade", element: "fire", trait: "sets the target alight", art: "Hellfire Wall" },
  kilineyram: { kind: "blade", element: "dark", trait: "withers the target", art: "Dark Blade" },
  safarlisia: { kind: "blade", element: "holy", trait: "cuts the undead twice", art: "Holy Strike" },
  takemikazuchi: { kind: "blade", element: "lightning", trait: "-", art: "Five Kings" },
  fell_iron: { kind: "heavy", element: "none", trait: "staggers the target", art: "Fracture" },
  fluder_staff: { kind: "staff", element: "fire", trait: "-", art: "Triple Fireball" },
  golem_fist: { kind: "fist", element: "none", trait: "-", art: "Ground Slam" },
  holy_staff: { kind: "staff", element: "holy", trait: "-", art: "Holy Light" },
  blade_bug: { kind: "dagger", element: "acid", trait: "poisons the target", art: "Swarm: a cloud of blade bugs poisons everything within 4 blocks" },
  martial_lord_club: { kind: "heavy", element: "none", trait: "-", art: "Roar" },
  elf_kings_staff: { kind: "staff", element: "acid", trait: "-", art: "Call Elemental" },
  giants_maul: { kind: "heavy", element: "ice", trait: "-", art: "Quake" },
  dragonbone_blade: { kind: "greatsword", element: "none", trait: "the sweep carries half the blow to foes beside the target", art: "Dragon's Cleave: a great cut through everything in a 5-block cone" },
  six_arms_knuckles: { kind: "fist", element: "none", trait: "-", art: "Flurry" },
  cavalier_lance: { kind: "polearm", element: "dark", trait: "-", art: "Death Charge: you ride down everything in a 9-block line, withering it" },
  ghoulfang_sickle: { kind: "blade", element: "acid", trait: "-", art: "Paralysing Rend: three quick cuts at the foe ahead; it can barely move afterwards" },
  heartwood_staff: { kind: "staff", element: "acid", trait: "-", art: "Grasping Roots: roots burst from the ground where you look, binding and crushing every foe within 4 blocks" },
  demonbane_halberd: { kind: "polearm", element: "holy", trait: "demons take a third more from every blow", art: "Judgement of the Great Wall: a wall of holy light rises along the ground ahead, burning everything in it and hurling demons back" },
  runeblade: { kind: "greatsword", element: "lightning", trait: "the sweep carries half the blow to foes beside the target", art: "Rune Sovereign's Decree: three runes blaze out along the ground ahead - frost, storm, then fire - and a fourth wards you" },
};

/** The new weapon arts: weapon -> [cooldown category, seconds]. */
/** @type {Record<string, [string, number]>} */
export const NEW_ARTS = {
  thanatos_scythe: ["overlord_harvest_of_souls", 20],
  dragon_emperor_gauntlets: ["overlord_dragon_roar", 22],
  world_tree_staff: ["overlord_roots_of_all_worlds", 30],
  ragnarok_blade: ["overlord_end_of_days", 45],
  genesis_hammer: ["overlord_genesis", 40],
  gungnir: ["overlord_never_missing", 30],
  wyrmsbane: ["overlord_dragonfall", 16],
  seven_flames_staff: ["overlord_seven_flames", 18],
  frostfang: ["overlord_winter_pack", 14],
  starlit_rapier: ["overlord_starfall_flurry", 14],
  venomclaw_gauntlets: ["overlord_venom_rush", 12],
  dawnhammer: ["overlord_sunrise", 18],
  ebon_crescent: ["overlord_reaping_crescent", 16],
  dune_queen_lash: ["overlord_queens_sting", 14],
  wildheart_falchion: ["overlord_call_of_the_wilds", 18],
  polaris_staff: ["overlord_seven_stars", 22],
  raiju_fang: ["overlord_thunder_pounce", 14],
  tsukuyomi_blade: ["overlord_void_moon", 18],
  echidna_lash: ["overlord_brood_of_echidna", 20],
  seraphim_judgement: ["overlord_seraph_judgement", 25],
  spuit_lance: ["overlord_blood_lance", 8],
  god_slaying_emperor_blade: ["overlord_azure_draw", 8],
  death_knight_sword: ["overlord_undead_wrath", 10],
  dark_warrior_greatsword: ["overlord_blade_storm", 9],
  razor_edge: ["overlord_fourfold", 7],
  stiletto: ["overlord_stored_spell", 8],
  iron_gauntlets: ["overlord_dragon_fist", 8],
  fang_dagger: ["overlord_pounce", 7],
  angel_mace: ["overlord_judgement", 10],
  blade_bug: ["overlord_swarm", 9],
  dragonbone_blade: ["overlord_dragon_cleave", 9],
  cavalier_lance: ["overlord_death_charge", 9],
  ghoulfang_sickle: ["overlord_rend", 7],
  heartwood_staff: ["overlord_roots", 8],
  runeblade: ["overlord_rune_sovereign", 10],
  demonbane_halberd: ["overlord_wall_judgement", 10],
  shooting_star_bow: ["overlord_shooting_star", 9],
  twilight_greatsword: ["overlord_twilight_cross", 12],
  thunderlord_glaive: ["overlord_thunder_lord", 14],
  eight_elements_staff: ["overlord_convergence", 16],
  longinus_reforged: ["overlord_erasure", 90],
  world_breaker: ["overlord_severance", 25],
  nidhogg_fang: ["overlord_world_eater", 20],
};

/**
 * Armour sets: two pieces give `two`, a full set its old bonus (main.js), its aura and its art.
 * @type {Record<string, { name: string, element: string, particle: string, two: string, full: string, art: string, cooldown: number }>}
 */
export const SETS = {
  // v11.4: the legendary sets
  dragon_emperor: { name: "Dragon Emperor's Plate", element: "fire", particle: "ember", two: "Fire Resistance", full: "Strength II, Resistance II, Fire Resistance and Regeneration I; attackers burn", art: "Draconic Ascension: wings of dragonfire lift you up, every foe within 9 blocks is engulfed, and you are shielded", cooldown: 45 },
  world_end: { name: "Vestments of the World's End", element: "arcane", particle: "glyph", two: "Resistance I", full: "Resistance III, Strength II, Regeneration II, Speed I, Fire Resistance, +50% spell power; poison, wither, slowness and weakness cannot take hold; Last Stand every two and a half minutes", art: "Absolute Domain: time stops for every foe within 12 blocks for 8 seconds, and the domain cuts each of them every second", cooldown: 60 },
  forty_one: { name: "Regalia of the Forty-One", element: "dark", particle: "orbit", two: "Strength I", full: "Strength III, Resistance II, Regeneration I, Haste II, Night Vision, Fire Resistance, +40% spell power and 2 mana a second; poison, wither and weakness cannot take hold; foes that strike you are weakened; the Forty-One answer at the edge of death every three minutes", art: "Call of the Forty-One: the guild's sigil blazes beneath you and blades fall across 14 blocks - every foe is struck twice for 41, and you are shielded and empowered", cooldown: 60 },
  frost_sovereign: { name: "Frost Sovereign's Plate", element: "ice", particle: "shard", two: "Resistance I", full: "Resistance II, Strength I, Regeneration I and Speed I; slowness cannot take hold; attackers are frozen and bitten by frost", art: "Eternal Winter: a blizzard freezes every foe within 11 blocks solid for six seconds, striking each for 30 - and again for 20 when the ice shatters", cooldown: 45 },
  maid: { name: "Pleiades Battle Maid", element: "arcane", particle: "glyph", two: "Speed I", full: "Speed II and Haste I", art: "Pleiades Formation: knives fly at up to six foes within 10 blocks, and you and your allies are quickened", cooldown: 30 }, // v10
  seraph: { name: "Seraph's Holy Plate", element: "holy", particle: "ray", two: "Regeneration I", full: "Resistance II, Regeneration I and Fire Resistance; sneak in the air to glide", art: "Seraphic Ascension: you rise on wings of light, smiting every foe within 7 blocks and healing yourself", cooldown: 45 },
  supreme: { name: "Raiment of the Supreme Beings", element: "dark", particle: "orbit", two: "Strength I", full: "Strength II, Resistance II, Regeneration I, Fire Resistance, +25% spell power, no poison or wither, and Last Stand", art: "Presence of the Supreme Being: every foe within 12 blocks is struck down, weakened and slowed while you are shielded", cooldown: 60 },
  dark_warrior: { name: "Dark Warrior", element: "dark", particle: "wisp", two: "Resistance I", full: "Strength I and Resistance I", art: "Dark Charge: you hurl yourself forward, striking everything in your path", cooldown: 30 },
  world_champion: { name: "World Champion", element: "holy", particle: "glyph", two: "Speed I", full: "Strength II, Resistance I and Speed I", art: "Dimensional Cut: a cut through space along a 12-block line", cooldown: 45 },
  regalia: { name: "Overlord's Regalia", element: "dark", particle: "orbit", two: "a mana a second", full: "+50% mana recovery and +25% spell power", art: "Despair Aura: every foe within 10 blocks is weakened and slowed, and you regain 40 mana", cooldown: 40 },
  dragonscale: { name: "Dragonscale", element: "ice", particle: "shard", two: "Fire Resistance", full: "Fire Resistance, Resistance I; attackers are chilled", art: "Frost Breath: a cone of freezing breath 7 blocks long", cooldown: 30 },
  infernal: { name: "Infernal", element: "fire", particle: "ember", two: "Fire Resistance", full: "Fire Resistance and Strength I; attackers burn", art: "Hellfire Nova: a ring of fire bursts out 5 blocks around you", cooldown: 30 },
  vestment: { name: "Scripture Vestment", element: "holy", particle: "ray", two: "a mana a second", full: "Regeneration I", art: "Sanctuary: you and your allies within 8 blocks are healed and regenerate", cooldown: 40 },
  ranger: { name: "Ranger", element: "acid", particle: "dust", two: "Jump Boost I", full: "Speed I and Jump Boost I", art: "Arrow Rain: arrows fall around the spot you look at", cooldown: 30 },
  crimson: { name: "Crimson Valkyrie", element: "fire", particle: "droplet", two: "your blows drink 4% of their harm", full: "your blows drink 10% of their harm", art: "Blood Frenzy: Strength II and blows that drink 30% for 10 seconds", cooldown: 40 },
  platinum: { name: "Platinum", element: "holy", particle: "mote", two: "Resistance I", full: "Resistance II and Regeneration I", art: "Platinum Bulwark: Absorption III, Resistance III, and half of every blow thrown back for 8 seconds", cooldown: 45 },
  bonedragon: { name: "Bone Dragon", element: "dark", particle: "wisp", two: "15% of magical harm turned aside", full: "35% of magical harm turned aside", art: "Bone Prison: bones bind every foe within 6 blocks", cooldown: 35 },
  cavalier: { name: "Death Cavalier", element: "dark", particle: "wisp", two: "Speed I", full: "Strength I and Resistance I", art: "Spectral Charge: a ghostly steed carries you 8 blocks, trampling and withering everything in its path", cooldown: 30 },
  beasthide: { name: "Beast Hide", element: "acid", particle: "dust", two: "Haste I", full: "Haste I and Saturation", art: "Hunter's Howl: Speed II, Strength I and Jump Boost II for 12 seconds; foes nearby falter", cooldown: 35 },
};

const AWAKEN_FULL = 120; // damage dealt to fill the gauge
const AWAKEN_TICKS = 12 * TICKS;
const CHAIN_TICKS = 30; // a blow within this long of the last one keeps a chain going

// ------------------------------------------------------------------ helpers

/** The add-on weapon key the player holds, if any. @param {Player} player */
export function heldWeapon(player) {
  try {
    const item = player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId;
    if (!item || !item.startsWith(`${NS}:`)) return undefined;
    const key = item.slice(NS.length + 1);
    return key in WEAPONS ? key : undefined;
  } catch {
    return undefined;
  }
}

/** How many pieces of each set the player wears. @param {Player} player */
export function wornSets(player) {
  /** @type {Record<string, number>} */
  const count = {};
  try {
    const gear = player.getComponent("minecraft:equippable");
    if (!gear) return count;
    /** @type {[EquipmentSlot, string][]} */
    const slots = [[EquipmentSlot.Head, "helmet"], [EquipmentSlot.Chest, "chestplate"], [EquipmentSlot.Legs, "leggings"], [EquipmentSlot.Feet, "boots"]];
    for (const [slot, piece] of slots) {
      const item = gear.getEquipment(slot)?.typeId;
      if (!item || !item.startsWith(`${NS}:`) || !item.endsWith(`_${piece}`)) continue;
      const set = item.slice(NS.length + 1, -(piece.length + 1));
      if (set in SETS) count[set] = (count[set] ?? 0) + 1;
    }
  } catch {
    // the player is leaving
  }
  return count;
}

/** The set the player wears in full, if any. @param {Player} player */
export function fullSet(player) {
  return Object.entries(wornSets(player)).find(([, n]) => n >= 4)?.[0];
}

/** @param {Vector3} a @param {Vector3} b @param {number} [scale] */
function add(a, b, scale = 1) {
  return { x: a.x + b.x * scale, y: a.y + b.y * scale, z: a.z + b.z * scale };
}

/** @param {Entity} entity @param {number} [dy] */
function above(entity, dy = 1) {
  return { x: entity.location.x, y: entity.location.y + dy, z: entity.location.z };
}

/** Where a skull or sign looms over a player's foes: three blocks ahead and above, not over their head (10.0.2). @param {Player} player */
function loom(player) {
  const p = fx.frontOf(player, 3);
  return { x: p.x, y: p.y + 1.2, z: p.z };
}

/** Flat facing of a player. @param {Player} player */
function facing(player) {
  let view = { x: 0, y: 0, z: 1 };
  try {
    view = player.getViewDirection();
  } catch {
    // keep the default
  }
  const length = Math.hypot(view.x, view.z) || 1;
  return { x: view.x / length, y: 0, z: view.z / length };
}

/** @param {Entity} entity @param {number} amount */
function heal(entity, amount) {
  try {
    if (entity.typeId === "minecraft:player") {
      healPlayer(/** @type {import("@minecraft/server").Player} */ (entity), amount);
      return;
    }
    const health = entity.getComponent("minecraft:health");
    if (!health || health.currentValue <= 0 || amount <= 0) return;
    health.setCurrentValue(Math.min(health.effectiveMax, health.currentValue + amount));
  } catch {
    // unloading
  }
}

/** @param {Entity} entity @param {Player} player */
function isFriend(entity, player) {
  try {
    if (entity.id === player.id || entity.typeId === "minecraft:player" || entity.typeId === id("retainer")) return true;
    if (entity.hasTag("overlord_summoned") || entity.hasTag(`overlord_ally_${player.id}`)) return true;
    return entity.getComponent("minecraft:tameable")?.isTamed === true;
  } catch {
    return true;
  }
}

/** Monsters near a spot. @param {Player} player @param {Vector3} at @param {number} radius */
export function foesNear(player, at, radius) {
  try {
    return player.dimension.getEntities({ location: at, maxDistance: radius, families: ["monster"] }).filter((e) => e.isValid && !isFriend(e, player));
  } catch {
    return [];
  }
}

/** Monsters in a cone in front of the player. @param {Player} player @param {number} reach @param {number} cos half-angle's cosine */
function foesAhead(player, reach, cos) {
  const dir = facing(player);
  return foesNear(player, player.location, reach).filter((foe) => {
    const dx = foe.location.x - player.location.x;
    const dz = foe.location.z - player.location.z;
    const length = Math.hypot(dx, dz);
    return length < 1 || (dx * dir.x + dz * dir.z) / length >= cos;
  });
}

/** Monsters along a line from the player. @param {Player} player @param {number} length */
function foesInLine(player, length) {
  const dir = facing(player);
  /** @type {Map<string, Entity>} */
  const found = new Map();
  for (let step = 1; step <= length; step += 1) {
    for (const foe of foesNear(player, add(player.location, dir, step), 1.6)) found.set(foe.id, foe);
  }
  return [...found.values()];
}

let striking = false;

/**
 * Deals harm straight off a foe's health (so it is not lost to the moment of invulnerability after a
 * blow), killing it outright when little would be left, credited to the player.
 * @param {Player} player @param {Entity} foe @param {number} amount
 */
export function strike(player, foe, amount) {
  try {
    if (!foe.isValid || amount <= 0) return;
    const health = foe.getComponent("minecraft:health");
    if (!health || health.currentValue <= 0) return;
    if (health.currentValue - amount > 0.5) health.setCurrentValue(health.currentValue - amount);
    else {
      striking = true;
      try {
        foe.applyDamage(health.effectiveMax * 4, { cause: EntityDamageCause.magic, damagingEntity: player });
      } finally {
        striking = false;
      }
    }
  } catch {
    // the foe vanished
  }
}

/** @param {Entity} foe @param {number} up @param {Vector3} [from] */
function lift(foe, up, from) {
  try {
    if (from) {
      const dx = foe.location.x - from.x;
      const dz = foe.location.z - from.z;
      const length = Math.hypot(dx, dz) || 1;
      foe.applyKnockback({ x: (dx / length) * 1.2, z: (dz / length) * 1.2 }, up);
    } else foe.applyKnockback({ x: 0, z: 0 }, up);
  } catch {
    // some creatures cannot be moved
  }
}

/** @param {Player} player @param {string} sound @param {number} [pitch] */
function sound(player, sound, pitch = 1) {
  try {
    player.dimension.playSound(sound, player.location, { volume: 1, pitch });
  } catch {
    // cosmetic only
  }
}

/** Per-player cooldowns of the new arts and the armour arts. */
/** @type {Map<string, number>} */
const cooldowns = new Map();

/** @param {Player} player @param {string} category @param {number} seconds */
function ready(player, category, seconds) {
  const key = `${player.id}|${category}`;
  const left = Math.ceil(((cooldowns.get(key) ?? 0) - system.currentTick) / TICKS);
  if (left > 0) {
    notify(player, `§7Recharging... §f${left}s`);
    return false;
  }
  cooldowns.set(key, system.currentTick + seconds * TICKS);
  try {
    player.startItemCooldown(category, seconds * TICKS);
  } catch {
    // purely visual
  }
  return true;
}

/** Seconds until an armour art is ready again. @param {Player} player @param {string} set */
export function armourArtLeft(player, set) {
  return Math.max(0, Math.ceil(((cooldowns.get(`${player.id}|armour_${set}`) ?? 0) - system.currentTick) / TICKS));
}

// ------------------------------------------------------------------ blows

/** @type {Map<string, { count: number, tick: number }>} */
const chains = new Map();
/** Awakening gauge per player (0..AWAKEN_FULL). */
/** @type {Map<string, number>} */
export const gauges = new Map();
/** Tick until which each player's weapon is awake. */
/** @type {Map<string, number>} */
const awake = new Map();
/** Tick until which a Crimson set's Blood Frenzy lasts, and a Platinum Bulwark. */
/** @type {Map<string, number>} */
const frenzy = new Map();
/** @type {Map<string, number>} */
const bulwark = new Map();

/** Whether the player's weapon is awake. @param {Player} player */
export function isAwake(player) {
  return system.currentTick < (awake.get(player.id) ?? 0);
}

world.afterEvents.entityHurt.subscribe((event) => {
  if (striking) return;
  try {
    const attacker = event.damageSource.damagingEntity;
    const victim = event.hurtEntity;
    if (!attacker || attacker.typeId !== "minecraft:player" || event.damageSource.cause !== EntityDamageCause.entityAttack) return;
    if (!victim.isValid || victim.typeId === "minecraft:player") return;
    const player = /** @type {Player} */ (attacker);
    // A finishing blow dealt by another system (several times the foe's health) is not a swing of the weapon.
    const health = victim.getComponent("minecraft:health");
    if (health && event.damage >= health.effectiveMax * 3) return;
    onBlow(player, victim, event.damage);
  } catch {
    // the foe vanished mid-hit
  }
});

/** Blows struck by the bearer of a divine weapon. @type {Map<string, number>} */
const divineBlows = new Map();

/** What each blow of a divine weapon does. @param {Player} player @param {Entity} victim @param {number} damage @param {string} key */
export function divineTrait(player, victim, damage, key) {
  const d = player.dimension;
  if (key === "twilight_greatsword") victim.addEffect("wither", 3 * TICKS, { amplifier: 1 });
  else if (key === "thunderlord_glaive") {
    const n = (divineBlows.get(player.id) ?? 0) + 1;
    divineBlows.set(player.id, n % 4);
    if (n % 4 === 0) {
      strike(player, victim, 8 + damage * 0.5);
      fx.pillar(d, victim.location, "lightning", 6, 1);
      sound(player, "ambient.weather.lightning.impact", 1.2);
    }
  } else if (key === "longinus_reforged") {
    if (isUnholy(victim)) strike(player, victim, damage / 4);
  } else if (key === "world_breaker") strike(player, victim, damage / 5);
  else if (key === "nidhogg_fang") heal(player, damage / 5);
  else if (key === "thanatos_scythe") {
    victim.addEffect("wither", 3 * TICKS, { amplifier: 1 });
    restoreMana(player, 2);
  } else if (key === "dragon_emperor_gauntlets") {
    const n = (divineBlows.get(player.id) ?? 0) + 1;
    divineBlows.set(player.id, n % 3);
    if (n % 3 === 0) {
      for (const foe of foesNear(player, victim.location, 3)) {
        strike(player, foe, 6 + damage * 0.3);
        foe.setOnFire(3, true);
      }
      fx.nova(d, above(victim, 0.5), "fire", 3);
      sound(player, "mob.ghast.fireball", 1.1);
    }
  } else if (key === "genesis_hammer") {
    strike(player, victim, damage / 3);
    fx.pillar(d, victim.location, "lightning", 5, 0.9);
    const n = (divineBlows.get(player.id) ?? 0) + 1;
    divineBlows.set(player.id, n % 5);
    if (n % 5 === 0) {
      for (const foe of foesNear(player, victim.location, 6)) {
        if (foe.id !== victim.id) strike(player, foe, 8 + damage * 0.4);
        try {
          foe.applyKnockback({ x: 0, z: 0 }, 0.6);
        } catch {
          // too heavy to lift
        }
      }
      fx.nova(d, victim.location, "lightning", 6);
      fx.shake(d, victim.location, 10, 0.5, 0.4);
      sound(player, "ambient.weather.thunder", 1.1);
    }
  } else if (key === "gungnir") {
    for (const foe of foesInLine(player, 8)) {
      if (foe.id === victim.id) continue;
      strike(player, foe, damage / 2); // the spear runs on through
      foe.setOnFire(3, true);
    }
    const n = (divineBlows.get(player.id) ?? 0) + 1;
    divineBlows.set(player.id, n % 4);
    if (n % 4 === 0) {
      strike(player, victim, 10 + damage * 0.5);
      victim.setOnFire(5, true);
      fx.pillar(d, victim.location, "fire", 6, 1.2);
      sound(player, "mob.blaze.shoot", 0.8);
    }
  } else if (key === "wyrmsbane") {
    if (isGreatBeast(victim)) strike(player, victim, damage / 2); // forged to slay dragons
    const n = (divineBlows.get(player.id) ?? 0) + 1;
    divineBlows.set(player.id, n % 4);
    if (n % 4 === 0) {
      strike(player, victim, 8 + damage * 0.4);
      fx.pillar(d, victim.location, "lightning", 6, 1);
      sound(player, "ambient.weather.lightning.impact", 1.3);
    }
  } else if (key === "seven_flames_staff") {
    victim.setOnFire(4, true);
  } else if (key === "frostfang") {
    victim.addEffect("slowness", 2 * TICKS, { amplifier: 1 });
    const n = (divineBlows.get(player.id) ?? 0) + 1;
    divineBlows.set(player.id, n % 3);
    if (n % 3 === 0) {
      system.runTimeout(() => {
        try {
          if (!victim.isValid) return;
          strike(player, victim, damage / 3); // the frost wound bites again
          fx.implode(d, above(victim, 1), "ice", 0.9);
        } catch {
          // the foe or the wielder left
        }
      }, TICKS);
    }
  } else if (key === "starlit_rapier") {
    const n = (divineBlows.get(player.id) ?? 0) + 1;
    divineBlows.set(player.id, n % 3);
    if (n % 3 === 0) {
      strike(player, victim, damage / 2); // the mirror thrust
      restoreMana(player, 3);
      fx.flash(d, above(victim, 1), "arcane", 0.9);
      sound(player, "random.orb", 1.6);
    }
  } else if (key === "venomclaw_gauntlets") {
    victim.addEffect("poison", 3 * TICKS, { amplifier: 0 });
    const n = (divineBlows.get(player.id) ?? 0) + 1;
    divineBlows.set(player.id, n % 4);
    if (n % 4 === 0) {
      for (const foe of foesNear(player, victim.location, 3)) {
        if (foe.id === victim.id) continue;
        strike(player, foe, damage / 3); // the venom sprays
        foe.addEffect("poison", 3 * TICKS, { amplifier: 0 });
      }
      fx.nova(d, above(victim, 0.6), "acid", 3);
      sound(player, "mob.spider.say", 1.4);
    }
  } else if (key === "dawnhammer") {
    if (isUnholy(victim)) {
      strike(player, victim, damage / 4);
      victim.setOnFire(3, true);
    }
    const n = (divineBlows.get(player.id) ?? 0) + 1;
    divineBlows.set(player.id, n % 5);
    if (n % 5 === 0) {
      heal(player, 4);
      fx.rise(d, player.location, "holy", 0.8);
      sound(player, "beacon.activate", 1.8);
    }
  } else if (key === "ebon_crescent") {
    victim.addEffect("wither", 2 * TICKS, { amplifier: 0 });
    heal(player, damage / 10);
  } else if (key === "dune_queen_lash") {
    victim.addEffect("poison", 3 * TICKS, { amplifier: 0 });
    const n = (divineBlows.get(player.id) ?? 0) + 1;
    divineBlows.set(player.id, n % 3);
    if (n % 3 === 0) {
      try {
        const back = { x: player.location.x - victim.location.x, z: player.location.z - victim.location.z };
        const far = Math.max(0.5, Math.hypot(back.x, back.z));
        victim.applyKnockback({ x: (back.x / far) * 1.1, z: (back.z / far) * 1.1 }, 0.25); // the lash drags it in
      } catch {
        // too heavy to move
      }
      fx.beam(d, fx.handOf(player), above(victim, 1), "acid", 0.6);
    }
  } else if (key === "wildheart_falchion") {
    heal(player, 2);
    const n = (divineBlows.get(player.id) ?? 0) + 1;
    divineBlows.set(player.id, n % 4);
    if (n % 4 === 0) {
      victim.addEffect("slowness", 2 * TICKS, { amplifier: 4 });
      fx.implode(d, above(victim, 1), "ice", 0.9);
      sound(player, "random.glass", 1.4);
    }
  } else if (key === "polaris_staff") {
    const n = (divineBlows.get(player.id) ?? 0) + 1;
    divineBlows.set(player.id, n % 4);
    if (n % 4 === 0) {
      strike(player, victim, 12 + damage * 0.5); // a falling star
      fx.fall(d, victim.location, "arcane", 6, 2);
      fx.nova(d, above(victim, 0.3), "arcane", 2);
      sound(player, "random.explode", 1.6);
    }
  } else if (key === "raiju_fang") {
    strike(player, victim, damage / 4);
    const next = foesNear(player, victim.location, 6).find((foe) => foe.id !== victim.id);
    if (next) {
      strike(player, next, damage / 3); // the jolt leaps
      fx.beam(d, above(victim, 1), above(next, 1), "lightning", 0.7);
    }
  } else if (key === "tsukuyomi_blade") {
    if (victim.getEffect("slowness")) {
      strike(player, victim, damage / 3); // the frost shatters
      fx.implode(d, above(victim, 1), "ice", 1);
    }
    victim.addEffect("slowness", 3 * TICKS, { amplifier: 1 });
  } else if (key === "echidna_lash") {
    if (victim.getEffect("poison")) strike(player, victim, damage / 5);
    victim.addEffect("poison", 4 * TICKS, { amplifier: 1 });
  } else if (key === "seraphim_judgement") {
    if (isUnholy(victim)) strike(player, victim, damage / 3);
    const n = (divineBlows.get(player.id) ?? 0) + 1;
    divineBlows.set(player.id, n % 5);
    if (n % 5 === 0) {
      strike(player, victim, 10);
      heal(player, 3);
      fx.pillar(d, victim.location, "holy", 6, 1.2);
      sound(player, "beacon.activate", 1.6);
    }
  } else if (key === "ragnarok_blade") {
    strike(player, victim, damage / 2);
    const health = victim.getComponent("minecraft:health");
    if (health && health.currentValue > 0 && health.effectiveMax < 250 && Math.random() < 0.1) {
      strike(player, victim, health.effectiveMax * 4);
      fx.implode(d, above(victim, 1), "arcane", 1.6);
      notify(player, "§dErased");
    }
  }
}

/** Whether a creature is a dragon, a beast or a demon (Wyrmsbane's prey). @param {Entity} e */
export function isGreatBeast(e) {
  if (isDemon(e)) return true;
  try {
    return e.matches({ families: ["dragon"] }) || e.matches({ families: ["beast"] });
  } catch {
    return false;
  }
}

/** Whether a creature is undead or a demon (prey of the holy arms). @param {Entity} e */
export function isUnholy(e) {
  if (isDemon(e)) return true;
  try {
    return e.matches({ families: ["undead"] });
  } catch {
    return false;
  }
}

/** Whether a creature is a demon (the Demonbane Halberd's prey). @param {Entity} e */
export function isDemon(e) {
  try {
    return e.matches({ families: ["demon"] });
  } catch {
    return false;
  }
}

/**
 * A melee blow by a player: armour that drinks, then (with an add-on weapon) the crescent, the chain
 * and its finisher, the awakened burst and the gauge.
 * @param {Player} player @param {Entity} victim @param {number} damage
 */
export function onBlow(player, victim, damage) {
  const sets = wornSets(player);
  const drink = (system.currentTick < (frenzy.get(player.id) ?? 0) ? 0.3 : 0) + ((sets.crimson ?? 0) >= 2 && (sets.crimson ?? 0) < 4 ? 0.04 : 0);
  if (drink > 0) heal(player, damage * drink);

  const key = heldWeapon(player);
  if (!key) {
    // a vanilla weapon or a bare fist still lands with an impact of its own
    let item;
    try {
      item = player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId;
    } catch {
      // nothing in hand
    }
    impacts.impact(player, victim, impacts.kindOfItem(item), "none");
    return;
  }
  const weapon = WEAPONS[key];
  const d = player.dimension;
  if (key === "demonbane_halberd" && isDemon(victim)) strike(player, victim, damage / 3);
  if (key === "shooting_star_bow" && Math.random() < 0.2) {
    const other = foesNear(player, victim.location, 10).find((f) => f.id !== victim.id);
    if (other) {
      strike(player, other, 6);
      fx.beam(d, above(victim, 1.2), above(other, 1), "holy", 0.8);
    }
  }
  if (DIVINE[key] !== undefined && worthy(player, key)) divineTrait(player, victim, damage, key);
  techniques(player, victim, damage, weapon.element);

  // An awakened weapon hits harder and bursts in its element around the target.
  if (isAwake(player)) {
    strike(player, victim, damage * 0.35);
    fx.spark(d, above(victim), weapon.element, 1.1);
    for (const other of foesNear(player, victim.location, 2)) if (other.id !== victim.id) strike(player, other, damage * 0.3);
  }

  // The chain: every third blow in quick succession is the kind's finisher.
  const now = system.currentTick;
  const last = chains.get(player.id);
  const count = last && now - last.tick <= CHAIN_TICKS ? last.count + 1 : 1;
  chains.set(player.id, { count: count >= 3 ? 0 : count, tick: now });
  // the blow lands: its kind's impact on the foe, harder for a finisher or an awakened weapon, and the foe recoils
  impacts.impact(player, victim, weapon.kind, weapon.element, { step: count - 1, power: (count >= 3 ? 1.45 : 1) * (isAwake(player) ? 1.2 : 1) });
  if (count >= 3) {
    const motion = motions.cue(player, key, weapon.kind, "finisher");
    const wait = motion && motions.timing.sync ? motions.impactTicks(motion) : 0;
    if (wait > 0) {
      system.runTimeout(() => {
        try {
          if (player.isValid && victim.isValid) finisher(player, victim, damage, weapon.kind, weapon.element);
        } catch {
          // the foe fell or left
        }
      }, wait);
    } else finisher(player, victim, damage, weapon.kind, weapon.element);
  } else {
    notify(player, `§7Combo ${"§f>".repeat(count)}${"§8>".repeat(3 - count)}`);
    motions.cue(player, key, weapon.kind, "combo", count - 1);
  }

  // The gauge fills with the harm dealt; full, it waits for sneak + use.
  if (!isAwake(player)) {
    const before = gauges.get(player.id) ?? 0;
    const after = Math.min(AWAKEN_FULL, before + damage);
    gauges.set(player.id, after);
    if (before < AWAKEN_FULL && after >= AWAKEN_FULL) {
      notify(player, "§6Your weapon is ready to awaken §7(sneak + use)");
      fx.flash(d, fx.handOf(player), weapon.element, 1);
      sound(player, "beacon.activate", 1.6);
    }
  }
}

/**
 * The third blow of a chain.
 * @param {Player} player @param {Entity} victim @param {number} damage @param {Kind} kind @param {string} element
 */
export function finisher(player, victim, damage, kind, element) {
  const d = player.dimension;
  notify(player, `§6${FINISHERS[kind].name}!`);
  if (kind === "blade") {
    for (const foe of foesAhead(player, 3.5, 0.5)) {
      strike(player, foe, damage * 0.7);
      fx.slash(d, above(foe), element, 1.3);
    }
    for (let i = 0; i < 3; i++) system.runTimeout(() => fx.slash(d, fx.frontOf(player, 2.4), element, 1.6 - i * 0.2), i * 2);
  } else if (kind === "greatsword") {
    for (const foe of foesNear(player, player.location, 3.5)) strike(player, foe, damage * 0.8);
    fx.ring(d, player.location, element, 3.5);
    for (let i = 0; i < 4; i++) {
      const a = (i / 4) * Math.PI * 2;
      fx.slash(d, { x: player.location.x + Math.cos(a) * 2, y: player.location.y + 1, z: player.location.z + Math.sin(a) * 2 }, element, 1.4);
    }
  } else if (kind === "heavy") {
    for (const foe of foesNear(player, victim.location, 4)) {
      strike(player, foe, damage * 0.7);
      lift(foe, 0.45, victim.location);
    }
    fx.nova(d, victim.location, element, 4);
    fx.shake(d, victim.location, 10, 0.35, 0.35);
    sound(player, "random.anvil_land", 0.6);
  } else if (kind === "dagger") {
    for (let i = 0; i < 4; i++) {
      system.runTimeout(() => {
        if (!victim.isValid) return;
        strike(player, victim, damage * 0.3);
        fx.slash(d, above(victim, 0.7 + i * 0.25), element, 0.8);
      }, 2 + i * 2);
    }
    try {
      victim.addEffect("wither", 3 * TICKS, { amplifier: 0 });
    } catch {
      // the target is gone
    }
  } else if (kind === "polearm") {
    for (const foe of foesInLine(player, 6)) strike(player, foe, damage * 0.9);
    fx.beam(d, fx.handOf(player), add(above(player, 1.1), facing(player), 6), element, 1.3);
  } else if (kind === "fist") {
    strike(player, victim, damage);
    lift(victim, 0.9);
    fx.spark(d, above(victim), element, 1.5);
    fx.rise(d, victim.location, element, 1);
    sound(player, "mob.irongolem.hit", 0.8);
  } else if (kind === "staff") {
    for (const foe of foesNear(player, victim.location, 3)) strike(player, foe, damage * 0.6);
    fx.nova(d, above(victim), element === "none" ? "arcane" : element, 3);
    restoreMana(player, 6);
  } else {
    let from = victim;
    const struck = new Set([victim.id]);
    for (let hop = 0; hop < 3; hop++) {
      const next = foesNear(player, from.location, 5).find((f) => !struck.has(f.id));
      if (!next) break;
      struck.add(next.id);
      strike(player, next, damage * 0.6);
      fx.beam(d, above(from), above(next), element, 0.8);
      from = next;
    }
  }
  fx.light(d, above(victim), 12, 6);
}

/**
 * Awakens the held weapon if its gauge is full. Returns whether it did.
 * @param {Player} player
 */
export function tryAwaken(player) {
  const key = heldWeapon(player);
  if (!key || (gauges.get(player.id) ?? 0) < AWAKEN_FULL || isAwake(player)) return false;
  const element = WEAPONS[key].element;
  gauges.set(player.id, 0);
  awake.set(player.id, system.currentTick + AWAKEN_TICKS);
  const d = player.dimension;
  fx.circle(d, player.location, element, 2.5); // round the feet, not up through the head (10.0.2)
  fx.nova(d, player.location, element, 3);
  fx.spiral(d, () => (player.isValid ? player.location : undefined), element, 1.8, 2.6);
  fx.shake(d, player.location, 8, 0.3, 0.4);
  motions.cue(player, key, WEAPONS[key].kind, "awaken");
  sound(player, "beacon.activate", 0.7);
  notify(player, "§6§lWeapon Awakened! §r§7(12 s: +35% harm, bursts on every blow)");
  return true;
}

// ------------------------------------------------------------------ new weapon arts

/**
 * Uses the art of a weapon that had none before. Returns whether the item was one of them.
 * @param {Player} player @param {string} item full item id
 */
export function useWeaponArt(player, item) {
  const key = item.startsWith(`${NS}:`) ? item.slice(NS.length + 1) : item;
  const art = NEW_ARTS[key];
  if (!art) return false;
  if (!worthy(player, key)) {
    notify(player, `§7${rankName(key)} arms answer only to level ${DIVINE[key]}`);
    return true;
  }
  if (!ready(player, art[0], art[1])) return true;
  // v11.5: the weapon's own motion plays at once, and the art lands as its blow does
  const motion = motions.cue(player, key, WEAPONS[key].kind, "art");
  const wait = motion && motions.timing.sync ? motions.impactTicks(motion) : 0;
  if (wait > 0) {
    system.runTimeout(() => {
      try {
        if (player.isValid) performArt(player, key);
      } catch {
        // the wielder left
      }
    }, wait);
  } else performArt(player, key);
  return true;
}

/**
 * What a weapon's art does (useWeaponArt plays its motion first, and this as the motion's blow lands).
 * @param {Player} player @param {string} key
 */
function performArt(player, key) {
  const art = NEW_ARTS[key];
  const d = player.dimension;
  const element = WEAPONS[key].element;
  const dir = facing(player);
  const ahead = (/** @type {number} */ n) => add(above(player, 0.95), dir, n); // chest height, so nothing forms in the face (10.0.2)
  if (key === "cavalier_lance") {
    for (const foe of foesInLine(player, 9)) {
      strike(player, foe, 13);
      foe.addEffect("wither", 4 * TICKS, { amplifier: 1 });
      fx.slash(d, above(foe), "dark", 1.4);
    }
    try {
      player.applyKnockback({ x: dir.x * 3, z: dir.z * 3 }, 0.15);
    } catch {
      // cannot be moved
    }
    fx.beam(d, fx.handOf(player), ahead(9), "dark", 1.4);
    sound(player, "mob.wither.shoot", 0.8);
  } else if (key === "ghoulfang_sickle") {
    const foe = foesAhead(player, 4, 0.6)[0];
    if (!foe) {
      cooldowns.delete(`${player.id}|${art[0]}`);
      notify(player, "§7No foe before you");
      return true;
    }
    for (let i = 0; i < 3; i++) {
      system.runTimeout(() => {
        strike(player, foe, 6);
        if (foe.isValid) fx.slash(d, above(foe, 0.7 + i * 0.3), "acid", 1.2);
      }, i * 4);
    }
    foe.addEffect("slowness", 5 * TICKS, { amplifier: 4 });
    foe.addEffect("weakness", 5 * TICKS, { amplifier: 1 });
    sound(player, "mob.spider.say", 0.8);
  } else if (key === "heartwood_staff") {
    const foe = aimed(player, 20);
    const at = foe ? foe.location : ahead(8);
    for (const other of foesNear(player, at, 4)) {
      strike(player, other, 10);
      other.addEffect("slowness", 4 * TICKS, { amplifier: 5 });
      fx.rise(d, other.location, "acid", 0.9);
    }
    fx.ring(d, at, "acid", 4);
    fx.shake(d, at, 8, 0.25, 0.3);
    sound(player, "block.composter.ready", 0.6);
  } else if (key === "shooting_star_bow") {
    const foes = foesNear(player, player.location, 24).slice(0, 5);
    if (foes.length === 0) {
      cooldowns.delete(`${player.id}|${art[0]}`);
      notify(player, "§7No foe in sight");
      return true;
    }
    for (let i = 0; i < 5; i++) {
      const foe = foes[i % foes.length];
      system.runTimeout(() => {
        try {
          if (!foe.isValid) return;
          strike(player, foe, 12);
          fx.beam(d, fx.towards(player, foe.location), above(foe, 1), "holy", 1);
          fx.flash(d, above(foe, 1), "holy", 0.8);
        } catch {
          // gone
        }
      }, i * 3);
    }
    sound(player, "random.bow", 1.4);
  } else if (key === "twilight_greatsword") {
    for (const foe of foesAhead(player, 7, 0.4)) {
      strike(player, foe, 24);
      foe.addEffect("wither", 4 * TICKS, { amplifier: 1 });
    }
    fx.slash(d, ahead(3), "dark", 2.4);
    system.runTimeout(() => {
      try {
        fx.slash(d, ahead(3), "dark", 2.4);
      } catch {
        // the wielder left
      }
    }, 4);
    sound(player, "mob.wither.shoot", 0.6);
  } else if (key === "thunderlord_glaive") {
    const foes = foesNear(player, player.location, 14).slice(0, 6);
    if (foes.length === 0) {
      cooldowns.delete(`${player.id}|${art[0]}`);
      notify(player, "§7No foe within reach of the storm");
      return true;
    }
    foes.forEach((foe, i) => {
      system.runTimeout(() => {
        try {
          strike(player, foe, 22);
          if (foe.isValid) fx.pillar(d, foe.location, "lightning", 12, 1.4);
        } catch {
          // gone
        }
      }, i * 3);
    });
    sound(player, "ambient.weather.thunder", 1);
  } else if (key === "eight_elements_staff") {
    const foe = aimed(player, 24);
    const at = foe ? { ...foe.location } : ahead(10);
    const ring = ["fire", "ice", "lightning", "acid", "holy", "dark"];
    ring.forEach((e, i) => fx.pillar(d, { x: at.x + Math.cos((i / 6) * Math.PI * 2) * 4, y: at.y, z: at.z + Math.sin((i / 6) * Math.PI * 2) * 4 }, e, 5, 1));
    system.runTimeout(() => {
      try {
        for (const other of foesNear(player, at, 5)) {
          strike(player, other, 30);
          other.setOnFire(3, true);
          other.addEffect("slowness", 3 * TICKS, { amplifier: 2 });
        }
        fx.nova(d, at, "arcane", 5);
        fx.shake(d, at, 10, 0.4, 0.4);
      } catch {
        // the wielder left
      }
    }, 20);
    sound(player, "beacon.activate", 0.8);
  } else if (key === "longinus_reforged") {
    const foe = aimed(player, 24);
    if (!foe) {
      cooldowns.delete(`${player.id}|${art[0]}`);
      notify(player, "§7Look at the foe you would erase");
      return true;
    }
    const health = foe.getComponent("minecraft:health");
    const max = health?.effectiveMax ?? 20;
    const great = max >= 250;
    strike(player, foe, great ? Math.max(60, max * 0.25) : max * 4);
    fx.beam(d, fx.handOf(player), above(foe, 1), "holy", 2);
    fx.implode(d, above(foe, 1), "holy", 2);
    sound(player, "random.totem", 0.6);
    notify(player, great ? "§eErasure: §fthe great foe reels" : "§eErasure: §fit is gone");
  } else if (key === "world_breaker") {
    const cut = () => foesInLine(player, 16);
    for (const foe of cut()) strike(player, foe, 45);
    const from = fx.handOf(player);
    const to = ahead(16);
    fx.beam(d, from, to, "arcane", 2.2);
    fx.shake(d, player.location, 16, 0.6, 0.5);
    for (const delay of [10, 20]) {
      system.runTimeout(() => {
        try {
          for (const foe of foesNear(player, player.location, 18).filter((f) => cut().includes(f))) strike(player, foe, 10);
          fx.beam(d, from, to, "arcane", 1.2);
        } catch {
          // the wielder left
        }
      }, delay);
    }
    sound(player, "item.trident.riptide_1", 0.5);
  } else if (key === "nidhogg_fang") {
    let drawn = 0;
    for (const foe of foesNear(player, player.location, 7)) {
      strike(player, foe, 18);
      drawn += 18;
      fx.beam(d, above(foe, 1), fx.towards(player, foe.location), "dark", 0.8);
    }
    heal(player, drawn / 2);
    player.addEffect("absorption", 10 * TICKS, { amplifier: 1, showParticles: false });
    fx.implode(d, above(player, 0.4), "dark", 7);
    sound(player, "mob.wither.ambient", 0.7);
  } else if (key === "thanatos_scythe") {
    let reaped = 0;
    for (const foe of foesNear(player, player.location, 8)) {
      strike(player, foe, 40);
      fx.slash(d, above(foe), "dark", 1.6);
      const health = foe.getComponent("minecraft:health");
      if (!foe.isValid || !health || health.currentValue <= 0) {
        reaped += 1;
        fx.beam(d, above(foe, 1), fx.towards(player, foe.location), "dark", 0.8);
      }
    }
    if (reaped > 0) {
      heal(player, reaped * 4);
      restoreMana(player, reaped * 10);
    }
    fx.ring(d, player.location, "dark", 8);
    fx.implode(d, above(player, 0.5), "dark", 4);
    sound(player, "mob.wither.shoot", 0.6);
    if (reaped > 0) notify(player, `§5${reaped} soul${reaped === 1 ? "" : "s"} harvested`);
  } else if (key === "dragon_emperor_gauntlets") {
    const struck = new Set();
    for (const foe of [...foesInLine(player, 12), ...foesNear(player, ahead(2), 3)]) {
      if (struck.has(foe.id)) continue;
      struck.add(foe.id);
      strike(player, foe, 45);
      foe.setOnFire(6, true);
      try {
        foe.applyKnockback({ x: dir.x * 2.2, z: dir.z * 2.2 }, 0.5);
      } catch {
        // immovable
      }
    }
    for (let n = 2; n <= 12; n += 2) fx.nova(d, ahead(n), "fire", 1 + n * 0.12);
    fx.beam(d, fx.handOf(player), ahead(12), "fire", 2.2);
    fx.shake(d, player.location, 12, 0.5, 0.5);
    sound(player, "mob.enderdragon.growl", 1.1);
  } else if (key === "world_tree_staff") {
    for (let i = 0; i < 3; i++) {
      system.runTimeout(() => {
        try {
          for (const foe of foesNear(player, player.location, 14)) {
            strike(player, foe, 20);
            foe.addEffect("slowness", 3 * TICKS, { amplifier: 4 });
            fx.pillar(d, foe.location, "acid", 3, 0.8);
          }
          fx.ring(d, player.location, "holy", 14);
        } catch {
          // the wielder left
        }
      }, i * TICKS);
    }
    try {
      for (const ally of player.dimension.getPlayers({ location: player.location, maxDistance: 14 })) {
        heal(ally, 8);
        ally.addEffect("regeneration", 6 * TICKS, { amplifier: 1, showParticles: false });
        fx.rise(d, ally.location, "holy", 1);
      }
    } catch {
      // alone
    }
    fx.dome(d, player.location, "holy");
    sound(player, "beacon.activate", 0.7);
  } else if (key === "ragnarok_blade") {
    let erased = 0;
    for (const foe of foesInLine(player, 24)) {
      const health = foe.getComponent("minecraft:health");
      const max = health?.effectiveMax ?? 20;
      if (max >= 250) strike(player, foe, Math.max(80, max * 0.2));
      else {
        strike(player, foe, max * 4);
        erased += 1;
      }
      fx.implode(d, above(foe, 1), "arcane", 1.4);
    }
    const from = fx.handOf(player);
    fx.beam(d, from, ahead(24), "arcane", 3);
    fx.beam(d, from, ahead(24), "dark", 1.6);
    for (let n = 3; n <= 24; n += 3) fx.slash(d, ahead(n), "arcane", 2.2);
    fx.shake(d, player.location, 24, 1, 0.8);
    sound(player, "mob.wither.death", 0.6);
    notify(player, `§dEnd of Days${erased > 0 ? `: ${erased} erased` : ""}`);
  } else if (key === "genesis_hammer") {
    const caught = foesNear(player, player.location, 16);
    for (const foe of caught) {
      const health = foe.getComponent("minecraft:health");
      strike(player, foe, Math.max(35, (health?.effectiveMax ?? 20) * 0.1));
      try {
        foe.applyKnockback({ x: 0, z: 0 }, 1.1);
      } catch {
        // too heavy to lift
      }
      fx.pillar(d, foe.location, "lightning", 4, 1);
    }
    for (let s = 1; s <= 3; s++) {
      system.runTimeout(() => {
        try {
          for (const foe of caught) {
            if (!foe.isValid) continue;
            strike(player, foe, 25);
            fx.pillar(d, foe.location, "lightning", 8, 1.2);
          }
          sound(player, "ambient.weather.lightning.impact", 0.9);
        } catch {
          // the wielder left
        }
      }, s * 15);
    }
    player.addEffect("absorption", 15 * TICKS, { amplifier: 4, showParticles: false });
    player.addEffect("resistance", 6 * TICKS, { amplifier: 2, showParticles: false });
    fx.nova(d, player.location, "lightning", 16);
    fx.ring(d, player.location, "lightning", 16);
    fx.circle(d, player.location, "holy", 4);
    fx.shake(d, player.location, 20, 1, 0.8);
    sound(player, "ambient.weather.thunder", 0.6);
    notify(player, `§bGenesis${caught.length > 0 ? `: ${caught.length} struck` : ""}`);
  } else if (key === "gungnir") {
    const marked = foesNear(player, player.location, 32).slice(0, 8);
    let from = fx.handOf(player);
    marked.forEach((foe, i) => {
      system.runTimeout(() => {
        try {
          if (!foe.isValid) return;
          const at = above(foe, 1);
          const max = foe.getComponent("minecraft:health")?.effectiveMax ?? 20;
          strike(player, foe, Math.max(60, max * 0.1));
          foe.setOnFire(6, true);
          fx.beam(d, from, at, "fire", 1.4);
          fx.implode(d, at, "fire", 1.2);
          sound(player, "item.trident.riptide_1", 1.2 + i * 0.05);
          from = at;
        } catch {
          // the foe or the wielder left
        }
      }, 4 + i * 4);
    });
    system.runTimeout(() => {
      try {
        player.addEffect("absorption", 10 * TICKS, { amplifier: 3, showParticles: false });
        fx.circle(d, player.location, "fire", 3);
        fx.ring(d, player.location, "fire", 6);
        sound(player, "mob.blaze.shoot", 0.6);
      } catch {
        // the wielder left
      }
    }, 4 + marked.length * 4 + 4);
    sound(player, "random.bow", 0.6);
    notify(player, `§6Gungnir${marked.length > 0 ? `§7: ${marked.length} marked - it never misses` : ""}`);
  } else if (key === "wyrmsbane") {
    for (const foe of foesInLine(player, 10)) {
      strike(player, foe, 22 * (isGreatBeast(foe) ? 1.5 : 1));
      try {
        foe.applyKnockback({ x: dir.x * 1.4, z: dir.z * 1.4 }, 0.35);
      } catch {
        // too heavy to move
      }
      fx.pillar(d, foe.location, "lightning", 6, 1.1);
    }
    for (let n = 2; n <= 10; n += 2) fx.pillar(d, add({ x: player.location.x, y: player.location.y, z: player.location.z }, dir, n), "lightning", 5, 0.9);
    fx.slash(d, ahead(3), "lightning", 2);
    fx.shake(d, player.location, 10, 0.4, 0.35);
    sound(player, "ambient.weather.lightning.impact", 1.0);
  } else if (key === "seven_flames_staff") {
    for (let i = 0; i < 7; i++) {
      system.runTimeout(() => {
        try {
          const a = (i / 7) * Math.PI * 2;
          const at = { x: player.location.x + Math.cos(a) * 4, y: player.location.y, z: player.location.z + Math.sin(a) * 4 };
          for (const foe of foesNear(player, at, 3)) {
            strike(player, foe, 9);
            foe.setOnFire(4, true);
          }
          fx.pillar(d, at, "fire", 5, 1.1);
          sound(player, "mob.blaze.shoot", 0.9 + i * 0.05);
        } catch {
          // the wielder left
        }
      }, i * 4);
    }
    fx.circle(d, player.location, "fire", 4);
  } else if (key === "frostfang") {
    const prey = foesNear(player, player.location, 10).slice(0, 3);
    if (prey.length === 0) {
      cooldowns.delete(`${player.id}|${art[0]}`);
      notify(player, "§7No foe in reach");
      return true;
    }
    prey.forEach((foe, i) => {
      system.runTimeout(() => {
        try {
          if (!foe.isValid) return;
          strike(player, foe, 20);
          foe.addEffect("slowness", 3 * TICKS, { amplifier: 5 });
          fx.beam(d, fx.towards(player, foe.location), above(foe, 0.8), "ice", 0.9); // the wolf's leap
          fx.implode(d, above(foe, 0.8), "ice", 1.1);
          sound(player, "random.glass", 1.3);
        } catch {
          // the foe or the wielder left
        }
      }, i * 5);
    });
    fx.ring(d, player.location, "ice", 4);
    sound(player, "mob.stray.ambient", 0.7);
  } else if (key === "starlit_rapier") {
    const foe = aimed(player, 10);
    if (!foe) {
      cooldowns.delete(`${player.id}|${art[0]}`);
      notify(player, "§7Look at a foe within 10 blocks");
      return true;
    }
    try {
      const to = { x: foe.location.x - player.location.x, z: foe.location.z - player.location.z };
      const far = Math.hypot(to.x, to.z);
      if (far > 2) player.applyKnockback({ x: (to.x / far) * Math.min(3, far * 0.35), z: (to.z / far) * Math.min(3, far * 0.35) }, 0.1);
    } catch {
      // cannot be moved
    }
    for (let i = 0; i < 6; i++) {
      system.runTimeout(() => {
        try {
          if (!foe.isValid) return;
          strike(player, foe, 7);
          restoreMana(player, 2);
          fx.flash(d, above(foe, 0.6 + (i % 3) * 0.3), "arcane", 0.8);
          sound(player, "random.orb", 1.2 + i * 0.1);
        } catch {
          // the foe or the wielder left
        }
      }, 4 + i * 3);
    }
    fx.beam(d, fx.handOf(player), above(foe, 1), "arcane", 1.2);
  } else if (key === "venomclaw_gauntlets") {
    const foe = foesAhead(player, 4, 0.6)[0];
    if (!foe) {
      cooldowns.delete(`${player.id}|${art[0]}`);
      notify(player, "§7No foe before you");
      return true;
    }
    for (let i = 0; i < 8; i++) {
      system.runTimeout(() => {
        try {
          if (!foe.isValid) return;
          strike(player, foe, 5);
          fx.slash(d, above(foe, 0.6 + (i % 4) * 0.2), "acid", 0.9);
          if (i < 7) return;
          for (const other of foesNear(player, foe.location, 4)) {
            strike(player, other, 12); // the venom bursts
            other.addEffect("poison", 6 * TICKS, { amplifier: 1 });
          }
          fx.nova(d, above(foe, 0.8), "acid", 4);
          sound(player, "random.fizz", 0.8);
        } catch {
          // the foe or the wielder left
        }
      }, i * 2);
    }
    sound(player, "mob.spider.say", 1.2);
  } else if (key === "dawnhammer") {
    for (const foe of foesNear(player, player.location, 7)) {
      strike(player, foe, isUnholy(foe) ? 52 : 26);
      try {
        const away = { x: foe.location.x - player.location.x, z: foe.location.z - player.location.z };
        const far = Math.max(0.5, Math.hypot(away.x, away.z));
        foe.applyKnockback({ x: (away.x / far) * 1.4, z: (away.z / far) * 1.4 }, 0.4);
      } catch {
        // too heavy to move
      }
      fx.rise(d, foe.location, "holy", 1);
    }
    try {
      for (const ally of player.dimension.getPlayers({ location: player.location, maxDistance: 7 })) {
        heal(ally, 6);
        fx.rise(d, ally.location, "holy", 0.8);
      }
    } catch {
      // alone
    }
    fx.nova(d, player.location, "holy", 7);
    fx.shake(d, player.location, 8, 0.35, 0.35);
    sound(player, "beacon.activate", 1.0);
  } else if (key === "ebon_crescent") {
    const reaped = foesNear(player, player.location, 5);
    for (const foe of reaped) {
      strike(player, foe, 20);
      foe.addEffect("wither", 4 * TICKS, { amplifier: 1 });
      fx.slash(d, above(foe, 0.9), "dark", 1.3);
    }
    heal(player, reaped.length * 2);
    fx.circle(d, player.location, "dark", 5);
    fx.ring(d, player.location, "dark", 5);
    sound(player, "mob.wither.shoot", 1.1);
  } else if (key === "dune_queen_lash") {
    const stung = foesNear(player, player.location, 10).slice(0, 5);
    if (stung.length === 0) {
      cooldowns.delete(`${player.id}|${art[0]}`);
      notify(player, "§7No foe in reach");
      return true;
    }
    stung.forEach((foe, i) => {
      system.runTimeout(() => {
        try {
          if (!foe.isValid) return;
          strike(player, foe, foe.getEffect("poison") ? 32 : 16);
          foe.addEffect("poison", 6 * TICKS, { amplifier: 1 });
          foe.addEffect("slowness", 4 * TICKS, { amplifier: 1 });
          fx.beam(d, fx.towards(player, foe.location), above(foe, 1), "acid", 0.7);
          fx.implode(d, above(foe, 1), "acid", 0.9);
          sound(player, "mob.spider.say", 1.3 + i * 0.05);
        } catch {
          // the foe or the wielder left
        }
      }, i * 4);
    });
    fx.ring(d, player.location, "acid", 5);
  } else if (key === "wildheart_falchion") {
    for (const foe of foesNear(player, player.location, 6)) {
      strike(player, foe, 22);
      foe.addEffect("slowness", 3 * TICKS, { amplifier: 5 });
      fx.implode(d, above(foe, 1), "ice", 1.1);
    }
    player.addEffect("regeneration", 8 * TICKS, { amplifier: 1, showParticles: false });
    fx.nova(d, player.location, "ice", 6);
    fx.rise(d, player.location, "acid", 1);
    fx.shake(d, player.location, 8, 0.3, 0.3);
    sound(player, "mob.ravager.roar", 1.2);
  } else if (key === "polaris_staff") {
    const foes = foesNear(player, player.location, 16);
    for (let i = 0; i < 7; i++) {
      system.runTimeout(() => {
        try {
          const living = foes.filter((foe) => foe.isValid);
          const at = living.length > 0 ? { ...living[i % living.length].location } : add(player.location, { x: Math.cos(i), y: 0, z: Math.sin(i) }, 5);
          for (const foe of foesNear(player, at, 3)) strike(player, foe, 35);
          fx.fall(d, at, "arcane", 6, 3);
          fx.nova(d, { x: at.x, y: at.y + 0.3, z: at.z }, "arcane", 3);
          sound(player, "random.explode", 1.4 + i * 0.05);
        } catch {
          // the wielder left
        }
      }, 4 + i * 5);
    }
    restoreMana(player, 30);
    fx.circle(d, player.location, "arcane", 4);
    fx.ring(d, player.location, "arcane", 16);
    sound(player, "beacon.activate", 1.8);
    notify(player, "§dSeven Stars Fall");
  } else if (key === "raiju_fang") {
    const line = foesInLine(player, 10);
    for (const foe of line) {
      strike(player, foe, 40);
      foe.addEffect("slowness", 1 * TICKS, { amplifier: 5 });
      fx.flash(d, above(foe, 1), "lightning", 1.2);
    }
    try {
      player.applyKnockback({ x: dir.x * 3.5, z: dir.z * 3.5 }, 0.1);
    } catch {
      // cannot be moved
    }
    player.addEffect("speed", 4 * TICKS, { amplifier: 2, showParticles: false });
    for (let k = 1; k <= 2; k++) {
      system.runTimeout(() => {
        try {
          let from = undefined;
          for (const foe of line) {
            if (!foe.isValid) continue;
            strike(player, foe, 15);
            const at = above(foe, 1);
            if (from) fx.beam(d, from, at, "lightning", 0.8);
            from = at;
          }
          sound(player, "ambient.weather.lightning.impact", 1.3);
        } catch {
          // the wielder left
        }
      }, k * 10);
    }
    fx.beam(d, fx.handOf(player), ahead(10), "lightning", 1.6);
    sound(player, "ambient.weather.thunder", 1.4);
  } else if (key === "tsukuyomi_blade") {
    let night = false;
    try {
      const time = world.getTimeOfDay();
      night = time >= 13000 && time < 23000;
    } catch {
      // no sky here
    }
    for (const foe of foesAhead(player, 14, 0.35)) {
      strike(player, foe, 32);
      if (night) strike(player, foe, 32);
      foe.addEffect("slowness", 4 * TICKS, { amplifier: 6 });
      foe.addEffect("mining_fatigue", 4 * TICKS, { amplifier: 2 });
      fx.slash(d, above(foe), "ice", 1.6);
    }
    for (let n = 2; n <= 14; n += 3) fx.slash(d, ahead(n), "ice", 1 + n * 0.12);
    fx.beam(d, fx.handOf(player), ahead(14), "ice", 1.6);
    sound(player, "item.trident.riptide_1", 1.4);
    notify(player, night ? "§bVoid Moon §7- the moon cuts twice" : "§bVoid Moon");
  } else if (key === "echidna_lash") {
    const bitten = foesNear(player, player.location, 12).slice(0, 9);
    for (const foe of bitten) {
      strike(player, foe, 28);
      foe.addEffect("poison", 8 * TICKS, { amplifier: 2 });
      foe.addEffect("wither", 6 * TICKS, { amplifier: 1 });
      foe.addEffect("weakness", 8 * TICKS, { amplifier: 1 });
      fx.beam(d, fx.towards(player, foe.location), above(foe, 1), "acid", 0.8);
      fx.implode(d, above(foe, 1), "acid", 1);
    }
    heal(player, bitten.length * 3);
    fx.ring(d, player.location, "acid", 6);
    sound(player, "mob.spider.say", 0.6);
  } else if (key === "seraphim_judgement") {
    for (const foe of foesNear(player, player.location, 10)) {
      strike(player, foe, isUnholy(foe) ? 60 : 30);
      fx.pillar(d, foe.location, "holy", 8, 1.4);
    }
    for (let i = 0; i < 6; i++) {
      const a = (i * Math.PI) / 3;
      fx.pillar(d, { x: player.location.x + Math.cos(a) * 6, y: player.location.y, z: player.location.z + Math.sin(a) * 6 }, "holy", 10, 1.4);
    }
    try {
      for (const ally of player.dimension.getPlayers({ location: player.location, maxDistance: 10 })) {
        heal(ally, 10);
        ally.addEffect("resistance", 8 * TICKS, { amplifier: 1, showParticles: false });
        fx.rise(d, ally.location, "holy", 1);
      }
    } catch {
      // alone
    }
    fx.nova(d, player.location, "holy", 10);
    sound(player, "beacon.activate", 1.2);
  } else if (key === "demonbane_halberd") {
    const line = foesInLine(player, 10);
    for (const foe of line) {
      const demon = isDemon(foe);
      strike(player, foe, demon ? 20 : 12);
      if (demon) {
        try {
          foe.applyKnockback({ x: dir.x * 1.6, z: dir.z * 1.6 }, 0.4);
        } catch {
          // too heavy to move
        }
      }
      fx.pillar(d, foe.location, "holy", 3, 1);
    }
    for (let n = 2; n <= 10; n += 2) fx.pillar(d, add({ x: player.location.x, y: player.location.y, z: player.location.z }, dir, n), "holy", 4, 1.2);
    sound(player, "beacon.activate", 1.4);
  } else if (key === "runeblade") {
    /** @type {[string, number][]} */
    const runes = [["ice", 3], ["lightning", 6], ["fire", 9]];
    runes.forEach(([element, n], i) => {
      const at = add({ x: player.location.x, y: player.location.y, z: player.location.z }, dir, n);
      fx.circle(d, at, element, 2);
      system.runTimeout(() => {
        try {
          for (const foe of foesNear(player, at, 2.5)) {
            strike(player, foe, 11);
            if (element === "ice") foe.addEffect("slowness", 4 * TICKS, { amplifier: 2 });
            else if (element === "fire") foe.setOnFire(4, true);
            else strike(player, foe, 4);
          }
          fx.pillar(d, at, element, 4, 1.2);
          fx.nova(d, at, element, 2.5);
        } catch {
          // the wielder left
        }
      }, 6 + i * 6);
    });
    player.addEffect("resistance", 5 * TICKS, { amplifier: 0, showParticles: false });
    fx.ring(d, player.location, "lightning", 1.5);
    sound(player, "random.anvil_land", 0.7);
  } else if (key === "spuit_lance") {
    let drawn = 0;
    for (const foe of foesInLine(player, 8)) {
      strike(player, foe, 10);
      drawn += 10;
      fx.spark(d, above(foe), "dark", 1);
    }
    heal(player, drawn * 0.5);
    fx.beam(d, fx.handOf(player), ahead(8), "dark", 1.5);
    sound(player, "item.trident.riptide_1", 0.8);
  } else if (key === "god_slaying_emperor_blade") {
    for (const foe of foesInLine(player, 6)) {
      strike(player, foe, 12);
      foe.addEffect("slowness", 4 * TICKS, { amplifier: 2 });
      fx.slash(d, above(foe), "ice", 1.4);
    }
    try {
      player.applyKnockback({ x: dir.x * 2.2, z: dir.z * 2.2 }, 0.15);
    } catch {
      // cannot be moved
    }
    fx.beam(d, fx.handOf(player), ahead(6), "ice", 1.2);
    sound(player, "item.trident.riptide_1", 1.3);
  } else if (key === "death_knight_sword") {
    for (const foe of foesNear(player, player.location, 4)) {
      strike(player, foe, 10);
      foe.addEffect("wither", 4 * TICKS, { amplifier: 1 });
    }
    fx.nova(d, player.location, "dark", 4);
    fx.skull(d, loom(player), 1.2);
    fx.shake(d, player.location, 8, 0.3, 0.3);
    sound(player, "mob.wither.shoot", 0.7);
  } else if (key === "dark_warrior_greatsword") {
    for (let turn = 0; turn < 2; turn++) {
      system.runTimeout(() => {
        if (!player.isValid) return;
        for (const foe of foesNear(player, player.location, 4)) strike(player, foe, 7);
        fx.ring(d, player.location, "dark", 4);
        for (let i = 0; i < 6; i++) {
          const a = (i / 6) * Math.PI * 2;
          fx.slash(d, { x: player.location.x + Math.cos(a) * 2.5, y: player.location.y + 1, z: player.location.z + Math.sin(a) * 2.5 }, "dark", 1.4);
        }
      }, turn * 8);
    }
    sound(player, "mob.irongolem.throw", 0.7);
  } else if (key === "razor_edge") {
    const foe = foesAhead(player, 5, 0.6)[0];
    if (!foe) {
      cooldowns.delete(`${player.id}|${art[0]}`);
      notify(player, "§7No foe before you");
      return true;
    }
    for (let i = 0; i < 4; i++) {
      system.runTimeout(() => {
        strike(player, foe, 6);
        if (foe.isValid) fx.slash(d, above(foe, 0.6 + i * 0.3), "none", 1.3);
      }, i * 3);
    }
    sound(player, "item.trident.riptide_1", 1.6);
  } else if (key === "stiletto") {
    const foe = aimed(player, 16);
    const at = foe ? foe.location : ahead(5);
    for (const other of foesNear(player, at, 2.5)) {
      strike(player, other, 12);
      other.setOnFire(5, true);
    }
    fx.beam(d, fx.handOf(player), foe ? above(foe) : at, "fire", 1);
    fx.nova(d, foe ? above(foe) : at, "fire", 2.5);
    sound(player, "mob.blaze.shoot", 1);
  } else if (key === "iron_gauntlets") {
    for (const foe of foesInLine(player, 6)) {
      strike(player, foe, 12);
      lift(foe, 0.5, player.location);
    }
    fx.beam(d, fx.handOf(player), ahead(6), "none", 1.6);
    fx.spark(d, ahead(3), "none", 1.6);
    fx.shake(d, player.location, 6, 0.25, 0.25);
    sound(player, "mob.irongolem.hit", 0.7);
  } else if (key === "fang_dagger") {
    const foe = aimed(player, 12);
    if (!foe) {
      cooldowns.delete(`${player.id}|${art[0]}`);
      notify(player, "§7Look at a foe to pounce on it");
      return true;
    }
    const dx = foe.location.x - player.location.x;
    const dz = foe.location.z - player.location.z;
    const length = Math.hypot(dx, dz) || 1;
    try {
      player.applyKnockback({ x: (dx / length) * Math.min(3, length * 0.35), z: (dz / length) * Math.min(3, length * 0.35) }, 0.35);
    } catch {
      // cannot be moved
    }
    system.runTimeout(() => {
      strike(player, foe, 10);
      heal(player, 5);
      if (foe.isValid) fx.slash(d, above(foe), "dark", 1.5);
    }, 6);
    sound(player, "mob.ravager.ambient", 1.4);
  } else if (key === "angel_mace") {
    for (const foe of foesNear(player, player.location, 4)) {
      const undead = foe.matches({ families: ["undead"] });
      strike(player, foe, undead ? 20 : 10);
      fx.pillar(d, foe.location, "holy", 3);
    }
    fx.nova(d, player.location, "holy", 4);
    sound(player, "beacon.activate", 1.2);
  } else if (key === "blade_bug") {
    for (const foe of foesNear(player, player.location, 4)) {
      strike(player, foe, 4);
      foe.addEffect("poison", 6 * TICKS, { amplifier: 1 });
    }
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2;
      fx.puff(d, "droplet", { x: player.location.x + Math.cos(a) * 2.5, y: player.location.y + 1, z: player.location.z + Math.sin(a) * 2.5 }, "acid", 1);
    }
    fx.ring(d, player.location, "acid", 4);
    sound(player, "mob.spider.say", 1.4);
  } else if (key === "dragonbone_blade") {
    for (const foe of foesAhead(player, 5, 0.5)) {
      strike(player, foe, 14);
      lift(foe, 0.3, player.location);
      fx.slash(d, above(foe), "none", 1.5);
    }
    fx.slash(d, ahead(3), "none", 2.2);
    fx.shake(d, player.location, 8, 0.3, 0.3);
    sound(player, "mob.enderdragon.hit", 0.8);
  }
  fx.light(d, above(player, 1.2), 12, 6);
}

/** The monster the player looks at, if any. @param {Player} player @param {number} reach */
function aimed(player, reach) {
  try {
    return player
      .getEntitiesFromViewDirection({ maxDistance: reach })
      .map((hit) => hit.entity)
      .find((e) => e.isValid && e.getComponent("minecraft:health") && !isFriend(e, player));
  } catch {
    return undefined;
  }
}

// ------------------------------------------------------------------ armour

/** Armour Art of a full set. Returns a message. @param {Player} player @param {string} set */
export function armourArt(player, set) {
  const info = SETS[set];
  if (!info) return "";
  if (!worthy(player, set)) return `§7The ${info.name} answers only to level ${DIVINE[set]}`;
  const key = `${player.id}|armour_${set}`;
  const left = armourArtLeft(player, set);
  if (left > 0) return `§7${info.name} art ready in ${left}s`;
  cooldowns.set(key, system.currentTick + info.cooldown * TICKS);
  const d = player.dimension;
  const dir = facing(player);
  const element = info.element;
  const ahead = (/** @type {number} */ n) => add(above(player, 0.95), dir, n); // chest height, so nothing forms in the face (10.0.2)
  if (set === "dark_warrior") {
    for (const foe of foesInLine(player, 6)) strike(player, foe, 10);
    try {
      player.applyKnockback({ x: dir.x * 3, z: dir.z * 3 }, 0.2);
    } catch {
      // cannot be moved
    }
    player.addEffect("resistance", 3 * TICKS, { amplifier: 1, showParticles: false });
    fx.beam(d, fx.handOf(player), ahead(6), "dark", 1.5);
    fx.pose(player, "thrust");
    sound(player, "mob.enderdragon.flap", 0.8);
  } else if (set === "world_champion") {
    for (const foe of foesInLine(player, 12)) strike(player, foe, 20);
    for (let n = 2; n <= 12; n += 2.5) fx.slash(d, ahead(n), "holy", 1.8);
    fx.beam(d, fx.handOf(player), ahead(12), "arcane", 2);
    fx.shake(d, player.location, 12, 0.4, 0.4);
    fx.pose(player, "slash");
    sound(player, "ambient.weather.thunder", 1.4);
  } else if (set === "regalia") {
    for (const foe of foesNear(player, player.location, 10)) {
      foe.addEffect("weakness", 8 * TICKS, { amplifier: 1 });
      foe.addEffect("slowness", 8 * TICKS, { amplifier: 0 });
    }
    restoreMana(player, 40);
    fx.dome(d, player.location, "dark");
    fx.pose(player, "raise");
    sound(player, "mob.wither.ambient", 0.6);
  } else if (set === "dragonscale") {
    for (const foe of foesAhead(player, 7, 0.7)) {
      strike(player, foe, 12);
      foe.addEffect("slowness", 5 * TICKS, { amplifier: 2 });
    }
    for (const spread of [-0.35, 0, 0.35]) {
      const turn = { x: dir.x * Math.cos(spread) - dir.z * Math.sin(spread), y: 0, z: dir.x * Math.sin(spread) + dir.z * Math.cos(spread) };
      fx.beam(d, fx.handOf(player), add(above(player, 1.1), turn, 7), "ice", 1.4);
    }
    fx.pose(player, "point");
    sound(player, "random.glass", 0.6);
  } else if (set === "infernal") {
    for (const foe of foesNear(player, player.location, 5)) {
      strike(player, foe, 12);
      foe.setOnFire(6, true);
    }
    fx.nova(d, player.location, "fire", 5);
    fx.shake(d, player.location, 8, 0.3, 0.3);
    fx.pose(player, "smash");
    sound(player, "random.explode", 1.2);
  } else if (set === "vestment") {
    for (const ally of [player, ...d.getPlayers({ location: player.location, maxDistance: 8 }).filter((o) => o.id !== player.id)]) {
      heal(ally, 8);
      ally.addEffect("regeneration", 6 * TICKS, { amplifier: 1, showParticles: false });
    }
    try {
      for (const e of d.getEntities({ type: id("retainer"), location: player.location, maxDistance: 8 })) heal(e, 8);
    } catch {
      // nothing near
    }
    fx.dome(d, player.location, "holy");
    fx.pose(player, "self");
    sound(player, "beacon.activate", 1.4);
  } else if (set === "ranger") {
    const target = aimed(player, 24)?.location ?? add(player.location, dir, 10);
    for (let wave = 0; wave < 5; wave++) {
      system.runTimeout(() => {
        for (const foe of foesNear(player, target, 4)) strike(player, foe, 4);
        for (let i = 0; i < 4; i++) {
          const a = Math.random() * Math.PI * 2;
          const r = Math.random() * 3.5;
          const spot = { x: target.x + Math.cos(a) * r, y: target.y, z: target.z + Math.sin(a) * r };
          if (Math.hypot(spot.x - player.location.x, spot.z - player.location.z) < 2.5) continue; // no arrow falls through the archer (10.0.2)
          fx.fall(d, spot, "acid", 6, 2);
        }
        sound(player, "random.bow", 0.8 + wave * 0.1);
      }, wave * 6);
    }
    fx.pose(player, "raise");
  } else if (set === "crimson") {
    frenzy.set(player.id, system.currentTick + 10 * TICKS);
    player.addEffect("strength", 10 * TICKS, { amplifier: 1, showParticles: false });
    fx.spiral(d, () => (player.isValid ? player.location : undefined), "fire", 1, 2.4);
    fx.pose(player, "self");
    sound(player, "mob.ravager.roar", 1.3);
  } else if (set === "platinum") {
    bulwark.set(player.id, system.currentTick + 8 * TICKS);
    player.addEffect("absorption", 10 * TICKS, { amplifier: 2, showParticles: false });
    player.addEffect("resistance", 4 * TICKS, { amplifier: 2, showParticles: false });
    fx.dome(d, player.location, "holy");
    fx.pose(player, "self");
    sound(player, "random.anvil_use", 0.8);
  } else if (set === "bonedragon") {
    for (const foe of foesNear(player, player.location, 6)) {
      strike(player, foe, 6);
      foe.addEffect("slowness", 4 * TICKS, { amplifier: 5 });
      foe.addEffect("weakness", 4 * TICKS, { amplifier: 1 });
      fx.rise(d, foe.location, "dark", 0.9);
    }
    fx.ring(d, player.location, "dark", 6);
    fx.skull(d, loom(player), 1.3);
    fx.pose(player, "summon");
    sound(player, "mob.skeleton.death", 0.6);
  } else if (set === "maid") {
    for (const foe of foesNear(player, player.location, 10).slice(0, 6)) {
      strike(player, foe, 10);
      fx.beam(d, fx.towards(player, foe.location), above(foe, 1), "arcane", 0.6);
    }
    for (const ally of player.dimension.getPlayers({ location: player.location, maxDistance: 8 })) {
      ally.addEffect("speed", 8 * TICKS, { amplifier: 1, showParticles: false });
      ally.addEffect("haste", 8 * TICKS, { amplifier: 1, showParticles: false });
    }
    fx.ring(d, player.location, "arcane", 4);
    fx.pose(player, "sweep");
    sound(player, "random.bow", 1.6);
  } else if (set === "seraph") {
    player.addEffect("levitation", 1 * TICKS, { amplifier: 3, showParticles: false });
    player.addEffect("slow_falling", 8 * TICKS, { amplifier: 0, showParticles: false });
    for (const foe of foesNear(player, player.location, 7)) {
      strike(player, foe, 20);
      fx.pillar(d, foe.location, "holy", 5, 1);
    }
    heal(player, 8);
    fx.nova(d, player.location, "holy", 7);
    fx.pose(player, "raise");
    sound(player, "beacon.activate", 1.5);
  } else if (set === "dragon_emperor") {
    player.addEffect("levitation", 1 * TICKS, { amplifier: 3, showParticles: false });
    player.addEffect("slow_falling", 6 * TICKS, { amplifier: 0, showParticles: false });
    player.addEffect("absorption", 15 * TICKS, { amplifier: 3, showParticles: false });
    for (const foe of foesNear(player, player.location, 9)) {
      strike(player, foe, 45);
      foe.setOnFire(6, true);
      fx.pillar(d, foe.location, "fire", 6, 1.2);
    }
    fx.nova(d, player.location, "fire", 9);
    fx.ring(d, player.location, "fire", 9); // at the feet: nothing forms in the wearer's face
    fx.circle(d, player.location, "fire", 3);
    fx.pose(player, "raise");
    sound(player, "mob.enderdragon.flap", 0.7);
  } else if (set === "world_end") {
    const held = foesNear(player, player.location, 12);
    for (const foe of held) {
      foe.addEffect("slowness", 8 * TICKS, { amplifier: 10 });
      foe.addEffect("weakness", 8 * TICKS, { amplifier: 3 });
    }
    for (let s = 1; s <= 8; s++) {
      system.runTimeout(() => {
        try {
          for (const foe of held) {
            if (!foe.isValid) continue;
            strike(player, foe, 20);
            fx.slash(d, above(foe), "arcane", 1.2);
          }
          fx.ring(d, player.location, "arcane", 12);
        } catch {
          // the wearer left
        }
      }, s * TICKS);
    }
    fx.dome(d, player.location, "arcane");
    fx.circle(d, player.location, "dark", 12);
    fx.pose(player, "raise");
    sound(player, "beacon.activate", 0.5);
  } else if (set === "forty_one") {
    const foes = foesNear(player, player.location, 14);
    for (const foe of foes) {
      strike(player, foe, 41);
      fx.slash(d, above(foe), "dark", 1.4);
      fx.pillar(d, foe.location, "dark", 6, 1);
    }
    system.runTimeout(() => {
      try {
        for (const foe of foes) {
          if (!foe.isValid) continue;
          strike(player, foe, 41);
          fx.slash(d, above(foe), "fire", 1.4);
        }
        fx.ring(d, player.location, "dark", 14);
      } catch {
        // the wearer left
      }
    }, 2 * TICKS);
    player.addEffect("absorption", 20 * TICKS, { amplifier: 4, showParticles: false });
    player.addEffect("strength", 15 * TICKS, { amplifier: 2, showParticles: false });
    fx.circle(d, player.location, "dark", 3);
    fx.circle(d, player.location, "fire", 6);
    fx.ring(d, player.location, "dark", 14);
    fx.dome(d, player.location, "dark");
    fx.pose(player, "god");
    sound(player, "mob.wither.spawn", 0.6);
  } else if (set === "frost_sovereign") {
    const frozen = foesNear(player, player.location, 11);
    for (const foe of frozen) {
      strike(player, foe, 30);
      foe.addEffect("slowness", 6 * TICKS, { amplifier: 10 });
      foe.addEffect("mining_fatigue", 6 * TICKS, { amplifier: 4 });
      foe.addEffect("weakness", 6 * TICKS, { amplifier: 2 });
      fx.pillar(d, foe.location, "ice", 3, 1.2);
    }
    system.runTimeout(() => {
      try {
        for (const foe of frozen) {
          if (!foe.isValid) continue;
          strike(player, foe, 20); // the ice shatters
          fx.implode(d, above(foe, 1), "ice", 1.4);
        }
        sound(player, "random.glass", 0.8);
      } catch {
        // the wearer left
      }
    }, 6 * TICKS);
    fx.nova(d, player.location, "ice", 11);
    fx.ring(d, player.location, "ice", 11);
    fx.circle(d, player.location, "ice", 3);
    fx.pose(player, "raise");
    sound(player, "item.trident.riptide_1", 0.5);
  } else if (set === "supreme") {
    for (const foe of foesNear(player, player.location, 12)) {
      strike(player, foe, 25);
      foe.addEffect("weakness", 6 * TICKS, { amplifier: 1 });
      foe.addEffect("slowness", 6 * TICKS, { amplifier: 1 });
    }
    player.addEffect("absorption", 20 * TICKS, { amplifier: 3, showParticles: false });
    player.addEffect("strength", 10 * TICKS, { amplifier: 1, showParticles: false });
    fx.dome(d, player.location, "dark");
    fx.ring(d, player.location, "dark", 12);
    fx.skull(d, loom(player), 1.6);
    fx.pose(player, "raise");
    sound(player, "mob.wither.spawn", 0.8);
  } else if (set === "cavalier") {
    for (const foe of foesInLine(player, 8)) {
      strike(player, foe, 11);
      foe.addEffect("wither", 3 * TICKS, { amplifier: 1 });
      fx.slash(d, above(foe), "dark", 1.3);
    }
    try {
      player.applyKnockback({ x: dir.x * 3.4, z: dir.z * 3.4 }, 0.2);
    } catch {
      // cannot be moved
    }
    player.addEffect("speed", 4 * TICKS, { amplifier: 1, showParticles: false });
    fx.beam(d, fx.handOf(player), ahead(8), "dark", 1.2);
    fx.pose(player, "thrust");
    sound(player, "item.trident.riptide_1", 0.7);
  } else if (set === "beasthide") {
    player.addEffect("speed", 12 * TICKS, { amplifier: 1, showParticles: false });
    player.addEffect("strength", 12 * TICKS, { amplifier: 0, showParticles: false });
    player.addEffect("jump_boost", 12 * TICKS, { amplifier: 1, showParticles: false });
    for (const foe of foesNear(player, player.location, 8)) foe.addEffect("slowness", 4 * TICKS, { amplifier: 1 });
    fx.ring(d, player.location, "acid", 8);
    fx.pose(player, "raise");
    sound(player, "mob.ravager.roar", 0.9);
  }
  fx.light(d, above(player, 1.2), 14, 8);
  return `§6${info.art.split(":")[0]}!`;
}

// ------------------------------------------------------------------ techniques (v7.7)

/** Ticks after pressing sneak in which a blow can be parried, and the rests between techniques. */
export const PARRY_WINDOW = 8;
const PARRY_REST = 4 * TICKS;
const TECHNIQUE_REST = 2 * TICKS;

/** A quiet rest between techniques: true (and starts it) when it has passed. @param {Player} player @param {string} what @param {number} ticks */
function rested(player, what, ticks) {
  const key = `${player.id}|technique_${what}`;
  if (system.currentTick < (cooldowns.get(key) ?? 0)) return false;
  cooldowns.set(key, system.currentTick + ticks);
  return true;
}

/**
 * Plunging Strike and Charging Strike: a blow struck while falling slams down on everything around
 * the target; one struck while sprinting runs on through a line of foes.
 * @param {Player} player @param {Entity} victim @param {number} damage @param {string} element
 */
export function techniques(player, victim, damage, element) {
  const d = player.dimension;
  let falling = 0;
  try {
    const v = player.getVelocity();
    if (!player.isOnGround && v.y < -0.3) falling = -v.y;
  } catch {
    // no velocity to read
  }
  if (falling > 0 && rested(player, "plunge", TECHNIQUE_REST)) {
    const bonus = damage * (0.6 + Math.min(1.5, falling));
    for (const foe of foesNear(player, victim.location, 3.5)) {
      strike(player, foe, bonus);
      lift(foe, 0.4, victim.location);
    }
    fx.nova(d, victim.location, element, 3.5);
    fx.ring(d, victim.location, element, 4.5);
    fx.puff(d, "dust", victim.location, "none", 1.4);
    fx.shake(d, victim.location, 10, 0.4, 0.35);
    fx.pose(player, "smash");
    sound(player, "random.anvil_land", 0.5);
    notify(player, "§6Plunging Strike!");
    return;
  }
  if (player.isSprinting && rested(player, "charge", TECHNIQUE_REST)) {
    const dir = facing(player);
    for (const foe of foesInLine(player, 5)) strike(player, foe, damage * 0.5);
    fx.beam(d, fx.handOf(player), add(above(player, 1), dir, 5), element, 1.2);
    for (let n = 2.5; n <= 5.5; n += 1.5) fx.slash(d, add(above(player, 0.95), dir, n), element, 1.1);
    fx.pose(player, "thrust");
    sound(player, "item.trident.riptide_1", 1.2);
    notify(player, "§6Charging Strike!");
  }
}

/**
 * Perfect Parry: pressing sneak just before a melee blow lands, with one of the add-on's weapons in
 * hand, turns it aside entirely, staggers the attacker and strikes back. Returns whether it parried.
 * @param {Player} player @param {Entity | undefined} attacker @param {number} damage @param {string} cause
 */
export function parry(player, attacker, damage, cause) {
  if (cause !== "entityAttack" || !attacker || !attacker.isValid || attacker.typeId === "minecraft:player") return false;
  const key = heldWeapon(player);
  if (!key) return false;
  const pressed = taps.get(player.id)?.at ?? -1e9;
  if (system.currentTick - pressed > PARRY_WINDOW) return false;
  const restKey = `${player.id}|overlord_parry`;
  if (system.currentTick < (cooldowns.get(restKey) ?? 0)) return false;
  cooldowns.set(restKey, system.currentTick + PARRY_REST);
  heal(player, damage);
  const element = WEAPONS[key].element;
  try {
    attacker.addEffect("slowness", 2 * TICKS, { amplifier: 3 });
    attacker.addEffect("weakness", 2 * TICKS, { amplifier: 1 });
  } catch {
    // immune
  }
  strike(player, attacker, damage + 4);
  const d = player.dimension;
  const between = { x: (player.location.x + attacker.location.x) / 2, y: player.location.y + 1.2, z: (player.location.z + attacker.location.z) / 2 };
  fx.flash(d, between, "holy", 1.4);
  fx.spark(d, between, element, 1.2);
  fx.slash(d, above(attacker), element, 1.4);
  motions.cue(player, key, WEAPONS[key].kind, "parry");
  sound(player, "random.anvil_land", 1.6);
  notify(player, "§e§lPerfect Parry!");
  return true;
}

// Defences of the partial sets and the Platinum Bulwark.
world.afterEvents.entityHurt.subscribe((event) => {
  try {
    const victim = event.hurtEntity;
    if (victim.typeId !== "minecraft:player" || !victim.isValid) return;
    const player = /** @type {Player} */ (victim);
    const health = player.getComponent("minecraft:health");
    if (!health || health.currentValue <= 0) return;
    if (parry(player, event.damageSource.damagingEntity, event.damage, String(event.damageSource.cause))) return;
    const sets = wornSets(player);
    const cause = String(event.damageSource.cause);
    const magical = ["magic", "fire", "lightning", "entityExplosion", "wither", "fireTick"].includes(cause);
    const burner = event.damageSource.damagingEntity;
    if ((sets.dragon_emperor ?? 0) >= 4 && worthy(player, "dragon_emperor") && burner && burner.isValid && burner.typeId !== "minecraft:player") {
      burner.setOnFire(4, true); // the Dragon Emperor's attackers burn
      strike(player, burner, 4);
    }
    if (burner && burner.isValid && burner.typeId !== "minecraft:player") {
      if ((sets.frost_sovereign ?? 0) >= 4 && worthy(player, "frost_sovereign")) {
        burner.addEffect("slowness", 3 * TICKS, { amplifier: 2 }); // the Frost Sovereign's attackers freeze
        burner.addEffect("mining_fatigue", 3 * TICKS, { amplifier: 1 });
        strike(player, burner, 4);
      }
      if ((sets.forty_one ?? 0) >= 4 && worthy(player, "forty_one")) burner.addEffect("weakness", 5 * TICKS, { amplifier: 1 });
    }
    if (magical && (sets.bonedragon ?? 0) >= 2 && (sets.bonedragon ?? 0) < 4) heal(player, event.damage * 0.15);
    const attacker = event.damageSource.damagingEntity;
    if (attacker && attacker.isValid && attacker.typeId !== "minecraft:player" && system.currentTick < (bulwark.get(player.id) ?? 0)) {
      strike(player, attacker, event.damage * 0.5); // the Bulwark throws half of every blow back
      fx.flash(player.dimension, above(attacker), "holy", 0.8);
    }
  } catch {
    // the wearer left
  }
});

/** The effects two pieces of each set keep up. */
/** @type {Record<string, [string, number] | undefined>} */
const TWO_EFFECTS = {
  dragon_emperor: ["fire_resistance", 0],
  world_end: ["resistance", 0],
  forty_one: ["strength", 0],
  frost_sovereign: ["resistance", 0],
  dark_warrior: ["resistance", 0],
  world_champion: ["speed", 0],
  dragonscale: ["fire_resistance", 0],
  infernal: ["fire_resistance", 0],
  ranger: ["jump_boost", 0],
  platinum: ["resistance", 0],
  beasthide: ["haste", 0],
  cavalier: ["speed", 0],
  seraph: ["regeneration", 0],
  maid: ["speed", 0],
  supreme: ["strength", 0],
};

/**
 * The divine arms (v9.7): the level each super-tier (70) or god-tier (80) weapon or armour set asks of its
 * bearer. Below it, the arms are only metal: no art, no trait and no set bonus.
 * @type {Record<string, number>}
 */
export const DIVINE = {
  twilight_greatsword: 70, thunderlord_glaive: 70, eight_elements_staff: 70, seraph: 70,
  longinus_reforged: 80, world_breaker: 80, nidhogg_fang: 80, supreme: 80,
  thanatos_scythe: 80, dragon_emperor_gauntlets: 80, dragon_emperor: 80, // v11.4
  world_tree_staff: 100, ragnarok_blade: 100, world_end: 100, // v11.4: the unknown tier
  tsukuyomi_blade: 80, echidna_lash: 80, seraphim_judgement: 80, frost_sovereign: 80, // v11.4, the second forging
  polaris_staff: 80, raiju_fang: 80,
  genesis_hammer: 100, forty_one: 100, gungnir: 100,
  wyrmsbane: 50, seven_flames_staff: 50, // v11.8: legendary arms
  frostfang: 50, starlit_rapier: 50, venomclaw_gauntlets: 50, dawnhammer: 50, ebon_crescent: 50, // v11.9
  dune_queen_lash: 50, wildheart_falchion: 50, // v11.10
};

/** "Unknown tier", "God-tier", "Super-tier", "Legendary" or "" for a weapon or set key. @param {string} key */
export function rankName(key) {
  const need = DIVINE[key];
  return need === undefined ? "" : need >= 100 ? "Unknown tier" : need >= 80 ? "God-tier" : need >= 70 ? "Super-tier" : "Legendary";
}

/** Whether a player may wield a weapon or wear a set to the full. @param {Player} player @param {string} key */
export function worthy(player, key) {
  const need = DIVINE[key];
  if (need === undefined) return true;
  try {
    return profileOf(player).level >= need;
  } catch {
    return false;
  }
}

/** Armour Art input: sneak tapped twice within half a second; and when sneak was last pressed (Perfect Parry). */
/** @type {Map<string, { was: boolean, taps: number[], at: number }>} */
const taps = new Map();

/**
 * One step of a player's arms: double-tap detection every two ticks, and every second the partial-set
 * bonuses, the armour's aura and the glow of an awakened or ready weapon.
 * @param {Player} player @param {number} tick
 */
export function step(player, tick) {
  const state = taps.get(player.id) ?? { was: false, taps: [], at: -1e9 };
  taps.set(player.id, state);
  const sneaking = player.isSneaking === true;
  if (sneaking && !state.was) {
    state.at = tick; // for a Perfect Parry
    state.taps = state.taps.filter((t) => tick - t <= 10);
    state.taps.push(tick);
    if (state.taps.length >= 2) {
      state.taps = [];
      const set = fullSet(player);
      if (set) notify(player, armourArt(player, set));
    }
  }
  state.was = sneaking;
  const inHand = heldWeapon(player);
  motions.noticeHeld(player, inHand, inHand ? WEAPONS[inHand].kind : undefined); // a weapon taken in hand is drawn
  if (tick % TICKS !== 0) return;

  const d = player.dimension;
  const sets = wornSets(player);
  for (const [set, pieces] of Object.entries(sets)) {
    if (!worthy(player, set)) continue;
    if (pieces >= 2 && pieces < 4) {
      const effect = TWO_EFFECTS[set];
      if (effect) player.addEffect(effect[0], 3 * TICKS, { amplifier: effect[1], showParticles: false });
      if (set === "vestment" || set === "regalia") restoreMana(player, 1);
    }
    if (pieces >= 4 && tick % (2 * TICKS) === 0) {
      // A full set wraps its wearer in its own particles.
      const info = SETS[set];
      const a = (tick / TICKS) * 1.3;
      fx.puff(d, info.particle, { x: player.location.x + Math.cos(a) * 0.8, y: player.location.y + 0.3 + (tick % 3) * 0.3, z: player.location.z + Math.sin(a) * 0.8 }, info.element, 0.7);
    }
  }
  const key = heldWeapon(player);
  if (!key) return;
  const element = WEAPONS[key].element;
  if (isAwake(player)) {
    fx.puff(d, "flame_linger", above(player, 0.6), element, 0.8);
    fx.puff(d, "orbit", player.location, element, 0.9);
    fx.light(d, above(player, 1.2), 10, 22);
  } else if ((gauges.get(player.id) ?? 0) >= AWAKEN_FULL && tick % (2 * TICKS) === 0) {
    fx.puff(d, "spark", above(player, 0.6), element, 0.6);
  }
}

system.runInterval(() => {
  const tick = system.currentTick;
  for (const player of world.getAllPlayers()) {
    try {
      step(player, tick);
    } catch {
      // the player is leaving
    }
  }
}, 2);

// ------------------------------------------------------------------ menu

/** @param {Player} player */
export function openArsenal(player) {
  const key = heldWeapon(player);
  const lines = [];
  if (key) {
    const w = WEAPONS[key];
    const gauge = gauges.get(player.id) ?? 0;
    lines.push(
      `§e§lIn hand§r: ${rankName(key) ? `§d${rankName(key)}§r ` : ""}${w.kind} of ${w.element === "none" ? "steel" : w.element}${worthy(player, key) ? "" : ` §c(needs level ${DIVINE[key]})§r`}`,
      `Each blow: ${w.trait === "-" ? "a crescent of its colour" : w.trait}`,
      `Use: ${w.art}`,
      `Third blow of a chain: §6${FINISHERS[w.kind].name}§r - ${FINISHERS[w.kind].help}`,
      isAwake(player) ? "§6Awakened!§r" : `Awakening: ${Math.floor((gauge / AWAKEN_FULL) * 100)}%${gauge >= AWAKEN_FULL ? " §6- sneak + use to awaken§r" : ""}`,
      ""
    );
  } else lines.push("§7You hold none of the add-on's weapons.§r", "");
  const sets = Object.entries(wornSets(player));
  if (sets.length === 0) lines.push("§7You wear none of the add-on's armour sets.§r");
  for (const [set, pieces] of sets) {
    const info = SETS[set];
    lines.push(
      `§e§l${info.name}§r ${pieces}/4${rankName(set) ? ` §d${rankName(set)}§r` : ""}${worthy(player, set) ? "" : ` §c(needs level ${DIVINE[set]})§r`}`,
      ` 2 pieces: ${pieces >= 2 ? "§a" : "§8"}${info.two}§r`,
      ` 4 pieces: ${pieces >= 4 ? "§a" : "§8"}${info.full}§r`,
      ` Armour Art (tap sneak twice): ${pieces >= 4 ? "§a" : "§8"}${info.art}§r${pieces >= 4 && armourArtLeft(player, set) > 0 ? ` §7(${armourArtLeft(player, set)}s)` : ""}`
    );
  }
  lines.push(
    "",
    "§7Every weapon belongs to a kind, and every third blow of a quick chain is that kind's finisher. Dealing harm fills the Awakening gauge; " +
      "with it full, sneak and use the weapon to awaken it for 12 seconds."
  );
  new ActionFormData()
    .title("Arsenal")
    .body(lines.join("\n"))
    .button("Close")
    .show(player)
    .catch(() => {});
}

registerMenu(() => "Arsenal\n§8Weapon and armour arts", openArsenal, false, { key: "arsenal", group: "hero", order: 60, icon: "textures/items/overlord/dark_warrior_greatsword" });

/** Reset a player's state when they leave. */
world.afterEvents.playerLeave.subscribe((event) => {
  for (const map of [chains, gauges, awake, frenzy, bulwark, taps]) map.delete(event.playerId); // gauges are not saved
});
