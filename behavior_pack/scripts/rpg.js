// Overlord: Tomb of Nazarick - RPG layer.
// Levels and XP, stat points, mana, classes, guild quests with adventurer ranks,
// an action-bar HUD, party XP sharing and a level tag under player names.
// Uses only stable @minecraft/server 2.0.0 and @minecraft/server-ui 2.0.0 APIs.
import { world, system, DisplaySlotId, EntityDamageCause, EquipmentSlot, ItemStack, ItemTypes } from "@minecraft/server";
import { ActionFormData, ModalFormData } from "@minecraft/server-ui";
import { EGGS } from "./icondata.js";
import * as skills from "./skills.js";
import { hudMode } from "./hudmode.js";
import { SOULBOUND } from "./soulbound.js";

const NS = "overlord";
const id = (/** @type {string} */ name) => `${NS}:${name}`;
const TICKS = 20;
const SAVE_KEY = "overlord:rpg";
const LEVEL_OBJECTIVE = "overlord_level";

export const MAX_LEVEL = 100;
const POINTS_PER_LEVEL = 3;
const STAT_CAP = 50;
const PARTY_RANGE = 24;
const PARTY_SHARE = 0.5;

/**
 * @typedef {"str" | "vit" | "int" | "agi"} StatKey
 * @typedef {"none" | "warrior" | "caster" | "assassin" | "cleric"} ClassKey
 * @typedef {{ quest: string, progress: number }} ActiveQuest
 * @typedef {{
 *   level: number, xp: number, points: number,
 *   str: number, vit: number, int: number, agi: number,
 *   cls: ClassKey, mana: number, done: number, hud: boolean,
 *   quest: ActiveQuest | null,
 *   spells: string[], slots: string[], slot: number, casts: Record<string, number>, loadouts: string[][],
 *   party: any[], stance: string, kills: Record<string, number>, rep: Record<string, number>,
 *   daily: object, title: string, titles: string[], sites: string[], supply: boolean, bank: number,
 *   skills: Record<string, number>, codex: number, bosses: string[], story: string[], realm: Record<string, any>,
 *   race: string, raceLv: number, raceXp: number, reborn: number, army: any[], raisedTotal: number, events: string[], medalsEarned: number,
 *   sagas: Record<string, any>, capitalRuns: number, familiars: Record<string, any>, wallRuns: number,
 *   records: Record<string, number>, barShare: boolean, plate: { pins: string[], sound: boolean },
 * }} Profile
 */

/** @type {Record<StatKey, { name: string, color: string, help: string }>} */
const STATS = {
  str: { name: "Strength", color: "§c", help: "+2% melee damage per point" },
  vit: { name: "Vitality", color: "§a", help: "+2 hearts per 5 points" },
  int: { name: "Intelligence", color: "§b", help: "+2% spell power, +5 mana per point" },
  agi: { name: "Agility", color: "§e", help: "Speed I at 10 points, Speed II at 25, Speed III at 45" },
};
const STAT_KEYS = /** @type {StatKey[]} */ (Object.keys(STATS));

/** @type {Record<ClassKey, { name: string, help: string, skill: string }>} */
const CLASSES = {
  none: { name: "Adventurer", help: "No class chosen yet.", skill: "" },
  warrior: { name: "Warrior", help: "+20% melee damage and +2 hearts, but 30% less mana.", skill: "Fortress: Resistance II for 8 seconds" },
  caster: { name: "Magic Caster", help: "+30% spell power, +50% mana and faster mana recovery.", skill: "Mana Surge: refills your mana" },
  assassin: { name: "Assassin", help: "25% chance of a critical hit (+50% damage) and one extra tier of Speed.", skill: "Shadow Step: invisible and very fast for 6 seconds" },
  cleric: { name: "Cleric", help: "Slowly regenerates health and deals +30% melee damage to the undead.", skill: "Sanctuary: heals you and players within 8 blocks" },
};
const SKILL_COOLDOWN = 45;
export const ADVANCE_LEVEL = 40; // from this level a class becomes its advanced form
/** Advanced form of each class: a stronger passive, a better skill and a shorter skill cooldown. */
const ADVANCED = {
  none: { name: "Adventurer", help: "" },
  warrior: { name: "Sword Saint", help: "+30% melee damage and +4 hearts. Fortress also grants Strength." },
  caster: { name: "High Wizard", help: "+45% spell power. Mana Surge also grants Regeneration." },
  assassin: { name: "Master Assassin", help: "35% critical hits. Shadow Step lasts 10 seconds." },
  cleric: { name: "High Priest", help: "Regenerates twice as fast, +45% against undead. Sanctuary reaches 12 blocks and heals your companions." },
};
const ADVANCED_COOLDOWN = 30;
const CLASS_KEYS = /** @type {ClassKey[]} */ (["warrior", "caster", "assassin", "cleric"]);

/** Whether the player's class has reached its advanced form. @param {Profile} p */
export function advanced(p) {
  return p.cls !== "none" && p.level >= ADVANCE_LEVEL;
}

/** Name of the player's class, in its advanced form once earned. @param {Profile} p */
export function className(p) {
  return p.cls !== "none" && advanced(p) ? ADVANCED[p.cls].name : CLASSES[p.cls].name;
}

/** Adventurer ranks, unlocked by the number of completed guild quests. */
const RANKS = [
  { quests: 0, name: "Copper", color: "§6" },
  { quests: 2, name: "Iron", color: "§7" },
  { quests: 4, name: "Silver", color: "§f" },
  { quests: 7, name: "Gold", color: "§e" },
  { quests: 10, name: "Platinum", color: "§b" },
  { quests: 14, name: "Mithril", color: "§3" },
  { quests: 18, name: "Orichalcum", color: "§d" },
  { quests: 24, name: "Adamantite", color: "§5" },
];

/** Guild quests: kill `count` of `target`; `rank` is the index into RANKS needed to accept. */
const QUESTS = [
  { key: "zombies", title: "Restless Dead", target: "minecraft:zombie", what: "Zombies", count: 10, coins: 6, xp: 60, rank: 0 },
  { key: "skeletons", title: "Bone Collectors", target: "minecraft:skeleton", what: "Skeletons", count: 10, coins: 6, xp: 60, rank: 0 },
  { key: "old_guarders", title: "Guards of the Tomb", target: id("old_guarder"), what: "Nazarick Old Guarders", count: 8, coins: 10, xp: 120, rank: 0 },
  { key: "bandits", title: "Clear the Roads", target: id("bandit"), what: "Bandits", count: 8, coins: 10, xp: 110, rank: 0 },
  { key: "goblins", title: "Goblin Raiders", target: id("goblin"), what: "Goblins", count: 12, coins: 8, xp: 90, rank: 0 },
  { key: "ogres", title: "Ogre Trouble", target: id("ogre"), what: "Ogres", count: 5, coins: 12, xp: 160, rank: 1 },
  { key: "quagoa", title: "Claws in the Dark", target: id("quagoa"), what: "Quagoa", count: 8, coins: 12, xp: 160, rank: 1 },
  { key: "skeleton_mages", title: "Arcane Bones", target: id("skeleton_mage"), what: "Skeleton Mages", count: 6, coins: 12, xp: 160, rank: 1 },
  { key: "elder_liches", title: "Silence the Liches", target: id("elder_lich"), what: "Elder Liches", count: 5, coins: 14, xp: 200, rank: 1 },
  { key: "death_knights", title: "Knights of Death", target: id("death_knight"), what: "Death Knights", count: 5, coins: 20, xp: 350, rank: 2 },
  { key: "soul_eaters", title: "Devourers of Souls", target: id("soul_eater"), what: "Soul Eaters", count: 5, coins: 22, xp: 400, rank: 2 },
  { key: "ev_sites", title: "Chart the Wilds", target: "event:site", what: "sites discovered", count: 3, coins: 14, xp: 250, rank: 1 },
  { key: "bafolk", title: "Horns in the Hills", target: id("bafolk"), what: "Bafolk Raiders", count: 8, coins: 16, xp: 280, rank: 1 },
  { key: "beastmen", title: "Raiders from the East", target: id("beastman"), what: "Beastman Warriors", count: 8, coins: 16, xp: 260, rank: 1 },
  { key: "shadow_demons", title: "Things in the Dark", target: id("shadow_demon"), what: "Shadow Demons", count: 8, coins: 16, xp: 260, rank: 1 },
  { key: "hellhounds", title: "Hounds of the Pit", target: id("hellhound"), what: "Hellhounds", count: 6, coins: 22, xp: 380, rank: 2 },
  { key: "priests", title: "The Sunlight Scripture", target: id("theocracy_priest"), what: "Sunlight Scripture Priests", count: 6, coins: 22, xp: 380, rank: 2 },
  { key: "ev_arena", title: "Blood and Sand", target: "event:arena", what: "arena victory", count: 1, coins: 26, xp: 500, rank: 2 },
  { key: "ev_camps", title: "Clear the Roads", target: "event:camp", what: "hostile camps cleared", count: 2, coins: 24, xp: 450, rank: 2 },
  { key: "ev_bounty", title: "Guild Regular", target: "event:bounty", what: "daily bounties completed", count: 3, coins: 26, xp: 500, rank: 2 },
  { key: "frost_giants", title: "Giants of the North", target: id("frost_giant"), what: "Frost Giants", count: 4, coins: 24, xp: 420, rank: 2 },
  { key: "vampire_brides", title: "Brides of the Night", target: id("vampire_bride"), what: "Vampire Brides", count: 5, coins: 24, xp: 420, rank: 2 },
  { key: "clementine", title: "The Fallen Scripture", target: id("clementine"), what: "Clementine", count: 1, coins: 24, xp: 400, rank: 2 },
  { key: "narberal", title: "Storm Maid", target: id("narberal"), what: "Narberal Gamma", count: 1, coins: 32, xp: 700, rank: 3 },
  { key: "cz_delta", title: "Silent Sniper", target: id("cz_delta"), what: "CZ2128 Delta", count: 1, coins: 32, xp: 700, rank: 3 },
  { key: "lupusregina", title: "The Laughing Wolf", target: id("lupusregina"), what: "Lupusregina Beta", count: 1, coins: 32, xp: 700, rank: 3 },
  { key: "entoma", title: "Spider's Whisper", target: id("entoma"), what: "Entoma Vasilissa Zeta", count: 1, coins: 32, xp: 700, rank: 3 },
  { key: "solution", title: "The Hungry Slime", target: id("solution"), what: "Solution Epsilon", count: 1, coins: 32, xp: 700, rank: 3 },
  { key: "yuri", title: "Captain of the Pleiades", target: id("yuri"), what: "Yuri Alpha", count: 1, coins: 36, xp: 800, rank: 4 },
  { key: "war_trolls", title: "Troll Hunt", target: id("war_troll"), what: "War Trolls", count: 3, coins: 36, xp: 800, rank: 3 },
  { key: "ev_raid", title: "Into the Tomb", target: "event:raid", what: "Tomb Raid cleared", count: 1, coins: 34, xp: 800, rank: 3 },
  { key: "assassins", title: "Eight Blades in the Dark", target: id("eight_edge_assassin"), what: "Eight-Edge Assassins", count: 3, coins: 34, xp: 760, rank: 3 },
  { key: "ev_elite", title: "Cull the Strong", target: "event:elite", what: "elite monsters slain", count: 5, coins: 30, xp: 700, rank: 3 },
  { key: "basilisks", title: "The Stone Gaze", target: id("gigant_basilisk"), what: "Gigant Basilisks", count: 2, coins: 32, xp: 700, rank: 3 },
  { key: "khajiit", title: "The Orb of Death", target: id("khajiit"), what: "Khajiit Dale Badantel", count: 1, coins: 36, xp: 800, rank: 3 },
  { key: "zero", title: "The Six Arms", target: id("zero"), what: "Zero of the Six Arms", count: 1, coins: 38, xp: 900, rank: 3 },
  { key: "nigun", title: "Captain of the Scripture", target: id("nigun"), what: "Nigun Grid Luin", count: 1, coins: 36, xp: 800, rank: 3 },
  { key: "fluder", title: "The Triad Caster", target: id("fluder"), what: "Fluder Paradyne", count: 1, coins: 36, xp: 800, rank: 3 },
  { key: "gargantua", title: "The Stone Colossus", target: id("gargantua"), what: "Gargantua", count: 1, coins: 56, xp: 1500, rank: 5 },
  { key: "go_gin", title: "The Martial Lord", target: id("go_gin"), what: "Go Gin (in the arena)", count: 1, coins: 50, xp: 1400, rank: 4 },
  { key: "ev_worldboss", title: "Shield of the Realm", target: "event:world_boss", what: "world boss defeated", count: 1, coins: 50, xp: 1500, rank: 4 },
  { key: "skeletal_dragon", title: "Bones over E-Rantel", target: id("skeletal_dragon"), what: "Skeletal Dragon", count: 1, coins: 54, xp: 1500, rank: 4 },
  { key: "dominion", title: "The Highest Angel", target: id("dominion_authority"), what: "Dominion Authority", count: 1, coins: 52, xp: 1400, rank: 4 },
  { key: "evil_lord", title: "Lord of Wrath", target: id("evil_lord_wrath"), what: "Evil Lord Wrath", count: 1, coins: 60, xp: 1800, rank: 5 },
  { key: "decem", title: "The Elf King", target: id("decem"), what: "Decem Hougan", count: 1, coins: 60, xp: 1900, rank: 5 },
  { key: "platinum", title: "The Platinum Dragon Lord", target: id("platinum_dragon_lord"), what: "Platinum Dragon Lord", count: 1, coins: 80, xp: 3000, rank: 6 },
  { key: "rubedo", title: "The Strongest of Nazarick", target: id("rubedo"), what: "Rubedo", count: 1, coins: 90, xp: 3600, rank: 7 },
  { key: "dark_young", title: "The Black Goat's Young", target: id("dark_young"), what: "Dark Young", count: 1, coins: 62, xp: 2000, rank: 5 },
  { key: "jaldabaoth", title: "The Demon Emperor", target: id("jaldabaoth"), what: "Jaldabaoth", count: 1, coins: 70, xp: 2600, rank: 6 },
  { key: "zesshi", title: "Certain Death", target: id("zesshi"), what: "Zesshi Zetsumei", count: 1, coins: 64, xp: 2400, rank: 6 },
  { key: "frost_dragon", title: "Lord of the White Peaks", target: id("frost_dragon"), what: "the Frost Dragon", count: 1, coins: 60, xp: 1800, rank: 5 },
  { key: "cocytus", title: "Ruler of the Frozen Glacier", target: id("cocytus"), what: "Cocytus", count: 1, coins: 48, xp: 1200, rank: 4 },
  { key: "shalltear", title: "The Bloody Valkyrie", target: id("shalltear"), what: "Shalltear Bloodfallen", count: 1, coins: 48, xp: 1200, rank: 4 },
  { key: "demiurge", title: "Jaldabaoth", target: id("demiurge"), what: "Demiurge", count: 1, coins: 48, xp: 1200, rank: 5 },
  { key: "albedo", title: "Guardian Overseer", target: id("albedo"), what: "Albedo", count: 1, coins: 56, xp: 1500, rank: 5 },
  { key: "ainz", title: "The Sorcerer King", target: id("ainz"), what: "Ainz Ooal Gown", count: 1, coins: 64, xp: 4000, rank: 6 },
];

/** XP for kills that should not simply follow the mob's health. */
const KILL_XP = {
  [id("ainz")]: 1500,
  [id("albedo")]: 500,
  [id("shalltear")]: 500,
  [id("cocytus")]: 500,
  [id("demiurge")]: 450,
  [id("sebas")]: 400,
  [id("aura")]: 400,
  [id("mare")]: 400,
  [id("pandoras_actor")]: 450,
  [id("narberal")]: 300,
  [id("cz_delta")]: 300,
  [id("gargantua")]: 700,
  [id("frost_dragon")]: 900,
  [id("evil_lord_wrath")]: 900,
  [id("zesshi")]: 1000,
  [id("dominion_authority")]: 700,
  [id("nigun")]: 250,
  [id("skeletal_dragon")]: 700,
  [id("khajiit")]: 300,
  [id("zero")]: 350,
  [id("dark_young")]: 1000,
  [id("jaldabaoth")]: 1200,
  [id("go_gin")]: 500,
  [id("decem")]: 900,
  [id("behemoth")]: 180,
  [id("platinum_dragon_lord")]: 1600,
  [id("rubedo")]: 2000,
  [id("war_troll")]: 90,
  [id("fluder")]: 250,
  [id("evileye")]: 250,
  [id("soul_eater")]: 40,
  [id("lupusregina")]: 300,
  [id("entoma")]: 300,
  [id("solution")]: 300,
  [id("yuri")]: 300,
  [id("death_knight")]: 60,
  [id("elder_lich")]: 30,
  [id("old_guarder")]: 15,
  [id("clementine")]: 120,
  "minecraft:ender_dragon": 1500,
  "minecraft:wither": 800,
  "minecraft:warden": 800,
};

/** What veterans know about each foe: shown in the Bestiary and called out by retainers. */
export const TIPS = {
  [id("goblin")]: "Goblins lose heart when wounded - press the attack and they flee.",
  [id("ogre")]: "Ogres are slow. Strike, step back, strike again.",
  [id("bandit")]: "Bandits fight as a gang; hit one and the rest come running.",
  [id("old_guarder")]: "Old Guarders fight as a pack and burn in sunlight.",
  [id("skeleton_mage")]: "Skeleton Mages back away from blades - rush them or answer with arrows.",
  [id("elder_lich")]: "An Elder Lich keeps its distance and hurls fire. Close the gap quickly.",
  [id("death_knight")]: "A Death Knight's shield turns arrows aside. Use magic or get in close.",
  [id("soul_eater")]: "Soul Eaters leap. Keep moving, and bring fire.",
  [id("quagoa")]: "Quagoa hunt in the dark in threes. Light is your friend.",
  [id("clementine")]: "Clementine is fast and her blade is poisoned. Do not trade blows.",
  [id("fluder")]: "Fluder shrugs off fire. Use ice or steel.",
  [id("narberal")]: "Narberal commands lightning and barely feels it herself.",
  [id("cz_delta")]: "CZ Delta shoots fast from afar. Break her line of sight.",
  [id("solution")]: "Solution halves arrow damage but burns well.",
  [id("entoma")]: "Entoma's strikes are poisonous.",
  [id("cocytus")]: "Cocytus ignores ice. Fire is his weakness.",
  [id("demiurge")]: "Demiurge is one with flame. Ice hurts him most.",
  [id("shalltear")]: "Shalltear drains life with every blow - end it quickly.",
  [id("albedo")]: "Albedo's armour swallows two fifths of every hit and she cannot be knocked back.",
  [id("gargantua")]: "Gargantua barely feels arrows or lightning. Stay out of its reach.",
  [id("war_troll")]: "War Trolls heal their wounds as you watch. Hit hard and do not let up.",
  [id("vampire_bride")]: "Vampire Brides drink back the blood they spill. Holy magic burns them.",
  [id("frost_dragon")]: "The Frost Dragon breathes ice from afar and shrugs off the cold. Fight it up close with fire.",
  [id("hellhound")]: "Hellhounds leap and set you alight. Ice and holy magic hurt them; fire does nothing.",
  [id("shadow_demon")]: "Shadow Demons are quick but frail. Holy magic tears them apart.",
  [id("evil_lord_wrath")]: "Evil Lord Wrath is wreathed in flame. Bring ice, and keep moving between his fireballs.",
  [id("theocracy_priest")]: "Scripture priests call angels to fight for them. Kill the priest first.",
  [id("archangel_flame")]: "Angels shrug off holy magic and fire. Darkness is what they fear.",
  [id("nigun")]: "Nigun hides behind his angels. Reach him and the rest falls apart.",
  [id("dominion_authority")]: "Dominion Authority smites from afar. Dark magic wounds it most.",
  [id("zesshi")]: "Zesshi turns aside nearly a third of every blow and never tires. There is no trick - only strength.",
  [id("skeletal_dragon")]: "A Skeletal Dragon's bones turn magic aside - spells do a quarter of their damage. Use steel.",
  [id("khajiit")]: "Khajiit keeps raising the dead. Cut through to him before the skeletons bury you.",
  [id("gigant_basilisk")]: "A Gigant Basilisk's bite is venom and its gaze slows you. Fight it with ranged help.",
  [id("frost_giant")]: "Frost Giants hit hard and chill you. Fire magic and quick feet serve best.",
  [id("skeleton_archer")]: "Skeleton Archers keep their distance and burn by day. Close in fast, or use a shield.",
  [id("ghoul")]: "Ghouls hunt in packs and their bite stiffens the limbs. Holy light and fire burn them.",
  [id("wraith")]: "Wraiths slip behind you and their touch withers. Dark magic barely harms them; holy light does.",
  [id("death_cavalier")]: "Death Cavaliers charge from afar. Sidestep the lance, then strike - holy light hurts them most.",
  [id("treant_sapling")]: "Treants are slow but their roots hold you fast. Fire eats through bark.",
  [id("zytl_qae")]: "The Destroyer Tree: watch the ground for its roots and seeds, keep moving, and burn it.",
  [id("quagoa_warlord")]: "The Quagoa Warlord: it burrows and charges - sidestep the line, then punish it. Its clan answers its call.",
  [id("garmr")]: "Garmr, Hound of the Abyss: its three heads lunge in three lines and its howl rings out in fire. Dodge the pounce, kill the pack it calls, and run far when it raises all three heads. Ice and holy light hurt it.",
  [id("grakhul")]: "Grakhul, the Bog Troll King: his wounds close as you watch unless fire has touched him in the last few seconds. Burn him, dodge the mire he hurls, and kill the trolls he calls.",
  [id("ixtapha")]: "Ixtapha, the Dune Scorpion Queen: her claws and sting poison you and she strikes from beneath the sand. Ice slows her venom; poison is nothing to her.",
  [id("frostmane")]: "Frostmane, the Yeti Chieftain: his breath chills all who stand close and his blows freeze you in place. Keep your distance, and bring fire.",
  [id("kharzul")]: "Kharzul, the Ruin Herald: his cleaver cuts long lines and his chains drag you in. Sidestep, strike his back, and run outward when the ground glows.",
  [id("nyxara")]: "Nyxara, the Sorrow Herald: her tears freeze the ground and her lantern pulls you close. Fire and holy light hurt her; her ice barely does.",
  [id("vorghast")]: "Vor'ghast, the Demon God: watch the ground - rings of embers, falling ash and his withering cleave. When the crown withers, get far away. Holy light and ice hurt him most.",
  [id("brain_eater")]: "The Brain Eater: its mind blasts ring outward and its tentacles drag you in. Break line of sight and strike between its spells.",
  [id("buser")]: "Buser, King of the Bafolk: his charges cut long lines - step aside, and cut down the bafolk he calls before they surround you.",
  [id("evil_lord_envy")]: "Evil Lord Envy: it drags you in and rains bile. Keep your distance from its halo and never stay in the green.",
  [id("evil_lord_greed")]: "Evil Lord Greed: gold falls where it points and molten rings spread from it. Run outward when it raises its arms.",
  [id("rune_golem")]: "The Rune Golem: slow but crushing. Stay out of its beams and rings, and never stand still when the runes glow.",
  [id("beastman")]: "Beastmen hunt in packs - strike one and the rest come running.",
  [id("zero")]: "Zero's fists are faster than most blades. Do not stand still in front of him.",
  [id("dark_young")]: "A Dark Young tramples everything in its path. Keep moving and never fight it alone.",
  [id("go_gin")]: "Go Gin shrugs off small wounds. Fire and heavy, steady blows wear the Martial Lord down.",
  [id("decem")]: "The Elf King calls a Primal Earth Elemental to his side. Kill the king and it has no master.",
  [id("behemoth")]: "A Primal Earth Elemental is slow. Stay out of reach and it can do nothing.",
  [id("bafolk")]: "Bafolk raid in bands - one cry brings the rest.",
  [id("eight_edge_assassin")]: "Eight-Edge Assassins strike from hiding. Holy magic hurts them most.",
  [id("platinum_dragon_lord")]: "The Platinum Dragon Lord hurls lightning from range and shrugs off lightning and ice. Darkness wounds it.",
  [id("rubedo")]: "Rubedo is the strongest being in Nazarick and takes a fifth less from everything. Bring everything you have.",
  [id("jaldabaoth")]: "Jaldabaoth rains fire from afar and tears with his claws up close. Ice wounds him; fire does nothing.",
  [id("ainz")]: "Ainz raises Death Knights and withers what he touches. Holy magic bites deepest.",
  "minecraft:zombie": "Zombies burn in daylight. Holy magic hurts all undead.",
  "minecraft:skeleton": "Skeletons keep their distance. A shield or a charge ends it.",
  "minecraft:creeper": "Creepers. Back off the moment they hiss.",
};

const KNOWLEDGE = [5, 15, 40]; // kills needed for knowledge ranks 1-3

/**
 * How well a player knows a kind of foe (0-3). Each rank adds 5% damage against it.
 * @param {Profile} p @param {string} typeId
 */
export function knowledgeOf(p, typeId) {
  const kills = p.kills[typeId] ?? 0;
  let rank = 0;
  for (let i = 0; i < KNOWLEDGE.length; i++) if (kills >= KNOWLEDGE[i]) rank = i + 1;
  return rank;
}

/** @param {string} typeId */
export function prettyName(typeId) {
  return typeId.split(":")[1].split("_").map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(" ");
}

/** @type {Record<string, string>} */
export const FACTIONS = { kingdom: "Re-Estize Kingdom", empire: "Baharuth Empire", adventurers: "Adventurers' Guild", lizardmen: "Lizardman Tribes" };

/**
 * A player's standing with a faction, from -100 (hated) to 100.
 * @param {Profile} p @param {string} faction
 */
export function standingOf(p, faction) {
  const value = p.rep[faction];
  return typeof value === "number" ? value : 0;
}

/**
 * Changes a player's standing with a faction.
 * @param {import("@minecraft/server").Player} player @param {string} faction @param {number} amount
 */
export function addRep(player, faction, amount) {
  const p = profileOf(player);
  p.rep[faction] = Math.max(-100, Math.min(100, standingOf(p, faction) + amount));
  touch(player);
}

/**
 * A page of the Adventurer's Plate: built in, or added by another module with registerMenu.
 * @typedef {{
 *   key: string, group: string, order: number, icon: string | undefined, urgent: boolean,
 *   label: (player: import("@minecraft/server").Player) => string,
 *   open: (player: import("@minecraft/server").Player) => void,
 *   alert: ((player: import("@minecraft/server").Player) => string) | undefined,
 * }} PlatePage
 */
/** @type {PlatePage[]} */
const extraMenus = [];

/**
 * Hooks other modules use to add to the character without this module importing them (races.js):
 * `melee` adds to the melee damage factor, `xpFactor` multiplies XP earned and `xp` hears about it; `heal` may take over
 * healing a player (returning true), for a health system of another add-on that keeps its own score.
 * @type {{
 *   melee: ((player: import("@minecraft/server").Player, p: Profile, victim: import("@minecraft/server").Entity) => number)[],
 *   xpFactor: ((p: Profile) => number)[],
 *   xp: ((player: import("@minecraft/server").Player, amount: number) => void)[],
 *   power: ((player: import("@minecraft/server").Player) => number)[],
 *   heal: ((player: import("@minecraft/server").Player, amount: number) => boolean)[],
 *   card: ((player: import("@minecraft/server").Player, p: Profile) => string)[],
 * }}
 * `card` adds a line to the plate itself (the race, the title worn, the realm).
 */
export const hooks = { melee: [], xpFactor: [], xp: [], power: [], heal: [], card: [] };

/**
 * Adds a page to the Adventurer's Plate. `meta.group` is the section it sits in (hero, guild, adventure, allies, craft,
 * realm), `meta.order` its place there, `meta.icon` its button icon; `meta.alert` may return a line for the home page's
 * "Next steps" (an empty string when there is nothing to do), and `meta.urgent` puts that line first.
 * @param {(player: import("@minecraft/server").Player) => string} label
 * @param {(player: import("@minecraft/server").Player) => void} open
 * @param {boolean} [first] ahead of the other pages of its section
 * @param {{ key?: string, group?: string, order?: number, icon?: string, urgent?: boolean, alert?: (player: import("@minecraft/server").Player) => string }} [meta]
 */
export function registerMenu(label, open, first = false, meta = {}) {
  const page = {
    key: meta.key ?? `page${extraMenus.length}`, group: meta.group ?? "more", order: meta.order ?? (first ? 0 : 50),
    icon: meta.icon, urgent: meta.urgent === true, label, open, alert: meta.alert,
  };
  if (first) extraMenus.unshift(page);
  else extraMenus.push(page);
}

/**
 * The player credited with something an entity did: the player itself, or the owner of a retainer.
 * @param {import("@minecraft/server").Entity | undefined} entity
 * @returns {import("@minecraft/server").Player | undefined}
 */
export function creditedPlayer(entity) {
  try {
    if (!entity || !entity.isValid) return undefined;
    if (entity.typeId === "minecraft:player") return /** @type {import("@minecraft/server").Player} */ (entity);
    if (entity.typeId !== id("retainer")) return undefined;
    const owner = entity.getDynamicProperty("overlord:owner");
    return world.getAllPlayers().find((p) => p.id === owner);
  } catch {
    return undefined;
  }
}

// ------------------------------------------------------------------ storage

/** @type {Map<string, Profile>} */
const profiles = new Map();
/** Players whose profile changed since the last save. */
const dirty = new Set();

/** @returns {Profile} */
function freshProfile() {
  return { level: 1, xp: 0, points: 0, str: 0, vit: 0, int: 0, agi: 0, cls: "none", mana: 50, done: 0, hud: true, quest: null, spells: [], slots: [], slot: 0, casts: {}, loadouts: [], party: [], stance: "come", kills: {}, rep: {}, daily: {}, title: "", titles: [], sites: [], supply: true, bank: 0, skills: {}, codex: 0, bosses: [], story: [], realm: {}, race: "none", raceLv: 1, raceXp: 0, reborn: 0, army: [], raisedTotal: 0, events: [], medalsEarned: 0, sagas: {}, capitalRuns: 0, familiars: { owned: {}, active: "" }, wallRuns: 0, records: {}, barShare: false, plate: { pins: [], sound: true } };
}

/**
 * @param {import("@minecraft/server").Player} player
 * @returns {Profile}
 */
export function profileOf(player) {
  const cached = profiles.get(player.id);
  if (cached) return cached;
  const profile = freshProfile();
  try {
    const raw = player.getDynamicProperty(SAVE_KEY);
    if (typeof raw === "string") {
      const saved = JSON.parse(raw);
      for (const key of /** @type {(keyof Profile)[]} */ (Object.keys(profile))) {
        if (saved[key] !== undefined && saved[key] !== null && typeof saved[key] === typeof profile[key] &&
            Array.isArray(saved[key]) === Array.isArray(profile[key])) {
          /** @type {any} */ (profile)[key] = saved[key];
        }
      }
      if (saved.quest && QUESTS.some((q) => q.key === saved.quest.quest)) {
        profile.quest = { quest: String(saved.quest.quest), progress: Number(saved.quest.progress) || 0 };
      }
      if (!(profile.cls in CLASSES)) profile.cls = "none";
      profile.level = Math.min(MAX_LEVEL, Math.max(1, Math.floor(profile.level)));
    }
  } catch {
    // corrupt save: start over rather than break the player
  }
  profiles.set(player.id, profile);
  return profile;
}

/** @param {import("@minecraft/server").Player} player */
function save(player) {
  try {
    player.setDynamicProperty(SAVE_KEY, JSON.stringify(profileOf(player)));
    dirty.delete(player.id);
  } catch {
    // player left the world
  }
}

/**
 * Marks the profile as changed so it is saved soon.
 * @param {import("@minecraft/server").Player} player
 */
export function touch(player) {
  dirty.add(player.id);
}

// ------------------------------------------------------------------ formulas

/** XP needed to go from `level` to the next one. @param {number} level */
export function xpForNext(level) {
  return 40 + level * level * 6;
}

/** @param {Profile} p */
export function maxMana(p) {
  const base = 50 + p.level * 2 + p.int * 5 + skills.manaBonus(p);
  const factor = p.cls === "caster" ? 1.5 : p.cls === "warrior" ? 0.7 : 1;
  return Math.round(base * factor);
}

/** Players currently wearing the full Overlord's Regalia (set by main.js). */
const regalia = new Set();

/**
 * @param {import("@minecraft/server").Player} player
 * @param {boolean} wearing
 */
export function setRegalia(player, wearing) {
  if (wearing) regalia.add(player.id);
  else regalia.delete(player.id);
}

/** Players standing on a Block of Data Crystal. */
const fonts = new Set();

/**
 * Mana recovered per second.
 * @param {Profile} p
 * @param {string} playerId
 */
function manaRegen(p, playerId) {
  // Standing on a Block of Data Crystal triples mana recovery.
  return (1 + p.int * 0.1) * (p.cls === "caster" ? 1.5 : 1) * (regalia.has(playerId) ? 1.5 : 1) * (fonts.has(playerId) ? 3 : 1) * skills.regenFactor(p);
}

/**
 * Multiplier for spell damage.
 * @param {import("@minecraft/server").Player} player
 */
export function spellPower(player) {
  const p = profileOf(player);
  let extra = 0;
  for (const hook of hooks.power) {
    try {
      extra += hook(player);
    } catch {
      // that bonus is unavailable
    }
  }
  return 1 + p.int * 0.02 + (p.cls === "caster" ? (advanced(p) ? 0.45 : 0.3) : 0) + (regalia.has(player.id) ? 0.25 : 0) + skills.spellBonus(p) + extra;
}

/** @param {Profile} p */
function rankOf(p) {
  let rank = 0;
  for (let i = 0; i < RANKS.length; i++) if (p.done >= RANKS[i].quests) rank = i;
  return rank;
}

// ---------------------------------------------------------------------- HUD

/** Tick until which the HUD stays out of the way of a message. */
const hudHold = new Map();

/**
 * Add-ons whose screen layout draws their own HUD through the action bar, each recognised by an item only it
 * has. RSCraft draws its water and temperature icons that way, many times a second: anything else written to the
 * action bar is cut into pieces by its layout and wipes its icons, so Overlord leaves the bar to it.
 */
export const ACTION_BAR_OWNERS = [{ name: "RSCraft", marker: "zc:noob_heart" }];
/** @type {string | undefined} */
let barOwner;

/** The add-on that draws its HUD through the action bar in this world, or "" when there is none. */
export function actionBarOwner() {
  if (barOwner) return barOwner;
  let found = "";
  for (const o of ACTION_BAR_OWNERS) {
    try {
      if (ItemTypes.get(o.marker) !== undefined) found = o.name;
    } catch {
      // not ready yet: look again next time
    }
  }
  if (found || system.currentTick > 100) barOwner = found; // early on, before the world has loaded, ask again later
  return found;
}

/** Forgets which add-on owns the action bar, so it is looked up afresh. */
export function forgetActionBarOwner() {
  barOwner = undefined;
}

/** Whether Overlord may write to this player's action bar. @param {import("@minecraft/server").Player} player */
export function mayUseActionBar(player) {
  return !actionBarOwner() || profileOf(player).barShare;
}

/** The last message each player was sent in chat instead, so the same one is not repeated at once. */
const lastNote = new Map();

// ------------------------------------------------------------ the title HUD (Overcraft)

/** RSCraft's tag on a player while one of its titles is on screen: leave the titles alone then. */
const TITLE_BUSY_TAG = "zc_title_busy";
/** The tag that marks Overlord's status titles; the Overcraft screen layout hides them and shows them top-left. */
export const TITLE_HUD_MARK = "ovl:";
/** Tick until which a real title Overlord showed is still on screen, per player. */
const titleHold = new Map();
/** The last status title sent to each player, and when. */
const titleSent = new Map();
/** A short message shown under the status for a moment, per player. */
const hudNote = new Map();

/** Whether this player's status goes out as hidden titles (an Overcraft build beside RSCraft). @param {import("@minecraft/server").Player} player */
export function titleMode(player) {
  return hudMode.title && !mayUseActionBar(player);
}

/**
 * Shows a title, and keeps the status titles from replacing it while it is on screen. Every title Overlord shows goes
 * through here.
 * @param {import("@minecraft/server").Player} player @param {string} title
 * @param {{ subtitle?: string, fadeInDuration?: number, stayDuration?: number, fadeOutDuration?: number }} [options]
 */
export function showTitle(player, title, options = {}) {
  const ticks = (options.fadeInDuration ?? 10) + (options.stayDuration ?? 70) + (options.fadeOutDuration ?? 20);
  titleHold.set(player.id, system.currentTick + ticks);
  player.onScreenDisplay.setTitle(title, /** @type {any} */ (options));
}

/** The status as lines for the top-left panel. @param {import("@minecraft/server").Player} player */
export function statusLines(player) {
  const p = profileOf(player);
  if (!p.hud) return [];
  const parts = statusText(player).split(" §7| ").filter(Boolean);
  const lines = [parts[0], parts.slice(1, 3).join(" §7| "), ...parts.slice(3)].filter(Boolean);
  const note = hudNote.get(player.id);
  if (note && system.currentTick < note.until) lines.push(`§r${note.text}`);
  return lines;
}

/**
 * Sends the status as a hidden title, when it has changed (or every ten seconds to be safe), at most twice a second,
 * and never over a title that is on screen. Returns whether it sent one.
 * @param {import("@minecraft/server").Player} player @param {boolean} [urgent] a new message: skip the twice-a-second limit
 */
export function sendTitleHud(player, urgent = false) {
  const now = system.currentTick;
  if (now < (titleHold.get(player.id) ?? 0)) return false;
  try {
    if (player.hasTag(TITLE_BUSY_TAG)) return false;
  } catch {
    return false;
  }
  const text = TITLE_HUD_MARK + statusLines(player).join("\n");
  const last = titleSent.get(player.id);
  if (last && last.text === text && now - last.at < 200) return false;
  if (last && now - last.at < 10 && !urgent) return false;
  try {
    player.onScreenDisplay.setTitle(text, { fadeInDuration: 0, stayDuration: 2, fadeOutDuration: 0 });
  } catch {
    return false;
  }
  titleSent.set(player.id, { text, at: now });
  return true;
}

/**
 * Shows a short message on the action bar (and pauses the HUD so it stays readable). When another add-on draws its
 * HUD there, the message goes to chat instead, and the same message is not repeated within three seconds.
 * @param {import("@minecraft/server").Player} player
 * @param {string} text
 */
export function notify(player, text) {
  try {
    if (titleMode(player) && profileOf(player).hud) {
      hudNote.set(player.id, { text, until: system.currentTick + 3 * TICKS });
      sendTitleHud(player, true);
      return;
    }
    if (!mayUseActionBar(player)) {
      const last = lastNote.get(player.id);
      if (last && last.text === text && system.currentTick - last.at < 3 * TICKS) return;
      lastNote.set(player.id, { text, at: system.currentTick });
      player.sendMessage(text);
      return;
    }
    hudHold.set(player.id, system.currentTick + 2 * TICKS);
    player.onScreenDisplay.setActionBar(text);
  } catch {
    // player left mid-tick
  }
}

/** Extra status-bar text per player (the selected spell, set by spells.js). */
const hudExtra = new Map();

/**
 * @param {import("@minecraft/server").Player} player
 * @param {string} text
 */
export function setHudExtra(player, text) {
  hudExtra.set(player.id, text);
}

/** The status bar's text for a player. @param {import("@minecraft/server").Player} player */
export function statusText(player) {
  const p = profileOf(player);
  const percent = p.level >= MAX_LEVEL ? "MAX" : `${Math.floor((p.xp / xpForNext(p.level)) * 100)}%`;
  const quest = p.quest ? QUESTS.find((q) => q.key === p.quest?.quest) : undefined;
  const questText = quest && p.quest ? ` §7| §e${quest.what} ${p.quest.progress}/${quest.count}` : "";
  const free = skills.available(p);
  const points = (p.points > 0 ? ` §7| §d+${p.points} pts` : "") + (free > 0 ? ` §7| §a+${free} SP` : "");
  return `§6Lv.${p.level} §f${className(p)} §7| §bMP ${Math.floor(p.mana)}/${maxMana(p)} §7| §aXP ${percent}${hudExtra.get(player.id) ?? ""}${questText}${points}`;
}

/** @param {import("@minecraft/server").Player} player */
function drawHud(player) {
  const p = profileOf(player);
  if (titleMode(player)) {
    sendTitleHud(player); // when the status is hidden, this sends an empty one once, which clears the panel
    return;
  }
  if (!p.hud || !mayUseActionBar(player) || system.currentTick < (hudHold.get(player.id) ?? 0)) return;
  try {
    player.onScreenDisplay.setActionBar(statusText(player));
  } catch {
    // player left mid-tick
  }
}

// --------------------------------------------------------------------- mana

/**
 * Takes mana for a spell. Returns false (and tells the player) when there is not enough.
 * @param {import("@minecraft/server").Player} player
 * @param {number} cost
 */
export function spendMana(player, cost) {
  if (cost <= 0) return true;
  const p = profileOf(player);
  if (p.mana < cost) {
    notify(player, `§9Not enough mana §7(${Math.floor(p.mana)}/${cost})`);
    return false;
  }
  p.mana -= cost;
  return true;
}

/**
 * @param {import("@minecraft/server").Player} player
 * @param {number} amount
 */
export function restoreMana(player, amount) {
  const p = profileOf(player);
  p.mana = Math.min(maxMana(p), p.mana + amount);
}

// ------------------------------------------------------------- levels and XP

/** @param {import("@minecraft/server").Player} player */
function updateLevelTag(player) {
  try {
    const objective =
      world.scoreboard.getObjective(LEVEL_OBJECTIVE) ?? world.scoreboard.addObjective(LEVEL_OBJECTIVE, "§6Level");
    objective.setScore(player, profileOf(player).level);
  } catch {
    // scoreboard not ready yet; the next refresh will set it
  }
}

/**
 * @param {import("@minecraft/server").Player} player
 * @param {number} amount
 * @param {string} [reason]
 */
export function grantXp(player, amount, reason) {
  const p = profileOf(player);
  if (amount <= 0) return;
  amount *= skills.xpFactor(p); // Quick Study
  for (const factor of hooks.xpFactor) amount *= factor(p);
  for (const hear of hooks.xp) {
    try {
      hear(player, amount);
    } catch {
      // a listener's fault never stops the XP
    }
  }
  if (p.level >= MAX_LEVEL) {
    p.xp = 0;
    return;
  }
  p.xp += Math.round(amount);
  const wasAdvanced = advanced(p);
  let gained = 0;
  while (p.level < MAX_LEVEL && p.xp >= xpForNext(p.level)) {
    p.xp -= xpForNext(p.level);
    p.level += 1;
    p.points += POINTS_PER_LEVEL;
    gained += 1;
  }
  touch(player);
  if (gained > 0) {
    p.mana = maxMana(p);
    updateLevelTag(player);
    try {
      player.sendMessage(
        `§6[Overlord] §eLevel up! §fYou are now level §6${p.level}§f. §d+${gained * POINTS_PER_LEVEL} stat points§f, §a+${skills.pointsForLevel(p.level) - skills.pointsForLevel(p.level - gained)} skill point(s) §7(open your Adventurer's Plate)`
      );
      player.playSound("random.levelup", { volume: 1, pitch: 1 });
      player.dimension.spawnParticle("minecraft:totem_particle", {
        x: player.location.x,
        y: player.location.y + 1,
        z: player.location.z,
      });
      player.addEffect("instant_health", 1, { amplifier: 3, showParticles: false });
      if (!wasAdvanced && advanced(p) && p.cls !== "none") {
        player.sendMessage(`§6[Class] §fYour ${CLASSES[p.cls].name} training is complete: you are now a §e${ADVANCED[p.cls].name}§f. ${ADVANCED[p.cls].help}`);
      }
    } catch {
      // cosmetic only
    }
    save(player);
  } else {
    notify(player, `§a+${Math.round(amount)} XP${reason ? ` §7(${reason})` : ""}`);
  }
}

/**
 * Takes levels from the player (the price of Longinus). Stat points already spent are kept.
 * @param {import("@minecraft/server").Player} player
 * @param {number} count
 */
export function loseLevels(player, count) {
  const p = profileOf(player);
  p.level = Math.max(1, p.level - count);
  p.xp = 0;
  touch(player);
  updateLevelTag(player);
}

/**
 * Raises the player by exactly one level (Shooting Star). Returns false at the level cap.
 * @param {import("@minecraft/server").Player} player
 */
export function grantLevel(player) {
  const p = profileOf(player);
  if (p.level >= MAX_LEVEL) return false;
  grantXp(player, Math.ceil((xpForNext(p.level) - p.xp) / skills.xpFactor(p)));
  return true;
}

/**
 * Sets the player's level outright (the Creative Tome of Ascension). Going up grants the stat points of
 * every level passed, as levelling would; going back to a lower level refunds the spent stat points and
 * leaves only that level's worth. Skill points follow the level by themselves.
 * @param {import("@minecraft/server").Player} player @param {number} level
 */
export function setLevel(player, level) {
  const p = profileOf(player);
  const target = Math.max(1, Math.min(MAX_LEVEL, Math.floor(level)));
  const wasAdvanced = advanced(p);
  if (target >= p.level) {
    p.points += (target - p.level) * POINTS_PER_LEVEL;
  } else {
    p.str = p.vit = p.int = p.agi = 0;
    p.points = (target - 1) * POINTS_PER_LEVEL;
  }
  p.level = target;
  p.xp = 0;
  p.mana = maxMana(p);
  updateLevelTag(player);
  save(player);
  applyPassives(player);
  if (!wasAdvanced && advanced(p) && p.cls !== "none") {
    try {
      player.sendMessage(`§6[Class] §fYou are now a §e${ADVANCED[p.cls].name}§f. ${ADVANCED[p.cls].help}`);
    } catch {
      // cosmetic only
    }
  }
  return target;
}

/**
 * Refunds every spent stat point (Scroll: Rebirth). Returns how many were refunded.
 * @param {import("@minecraft/server").Player} player
 */
export function resetStats(player) {
  const p = profileOf(player);
  const spent = p.str + p.vit + p.int + p.agi;
  if (spent === 0) return 0;
  p.points += spent;
  p.str = p.vit = p.int = p.agi = 0;
  p.mana = Math.min(p.mana, maxMana(p));
  save(player);
  applyPassives(player);
  return spent;
}

/** Tick at which each player's class skill is ready again. */
const skillReady = new Map();

/**
 * Uses the active skill of the player's class (sneak + use the Adventurer's Plate).
 * @param {import("@minecraft/server").Player} player
 */
export function useClassSkill(player) {
  const p = profileOf(player);
  if (p.cls === "none") {
    notify(player, "§7Choose a class first to gain a class skill");
    return;
  }
  const left = Math.ceil(((skillReady.get(player.id) ?? 0) - system.currentTick) / TICKS);
  if (left > 0) {
    notify(player, `§7Class skill ready in §f${left}s`);
    return;
  }
  const master = advanced(p);
  skillReady.set(player.id, system.currentTick + (master ? ADVANCED_COOLDOWN : SKILL_COOLDOWN) * TICKS);
  if (p.cls === "warrior") {
    player.addEffect("resistance", 8 * TICKS, { amplifier: 1 });
    if (master) player.addEffect("strength", 8 * TICKS, { amplifier: 0 });
    notify(player, "§cFortress!");
  } else if (p.cls === "caster") {
    p.mana = maxMana(p);
    if (master) player.addEffect("regeneration", 6 * TICKS, { amplifier: 1 });
    notify(player, "§bMana Surge!");
  } else if (p.cls === "assassin") {
    const seconds = master ? 10 : 6;
    player.addEffect("invisibility", seconds * TICKS, { showParticles: false });
    player.addEffect("speed", seconds * TICKS, { amplifier: 3, showParticles: false });
    notify(player, "§8Shadow Step!");
  } else {
    const range = master ? 12 : 8;
    for (const ally of player.dimension.getPlayers({ location: player.location, maxDistance: range })) {
      ally.addEffect("instant_health", 1, { amplifier: 1 });
      ally.addEffect("regeneration", 6 * TICKS, { amplifier: 1 });
    }
    if (master) {
      // A High Priest's Sanctuary reaches the party as well.
      for (const companion of player.dimension.getEntities({ type: id("retainer"), location: player.location, maxDistance: range })) {
        try {
          const health = companion.getComponent("minecraft:health");
          if (health && health.currentValue > 0) health.setCurrentValue(Math.min(health.effectiveMax, health.currentValue + 12));
        } catch {
          // that companion is unloading
        }
      }
    }
    notify(player, "§aSanctuary!");
  }
  try {
    player.playSound("random.orb", { volume: 1, pitch: 1.4 });
  } catch {
    // cosmetic only
  }
}

/**
 * Level the world director gave a mob (0 when it has none).
 * @param {import("@minecraft/server").Entity} mob
 */
export function mobLevel(mob) {
  try {
    const level = mob.getDynamicProperty("overlord:lvl");
    return typeof level === "number" ? level : 0;
  } catch {
    return 0;
  }
}

/**
 * Reinforcement level (+0 to +5) of the weapon a player is holding.
 * @param {import("@minecraft/server").Player} player
 */
export function heldPlus(player) {
  try {
    const held = player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
    const plus = held?.getDynamicProperty("overlord:plus");
    return typeof plus === "number" ? plus : 0;
  } catch {
    return 0;
  }
}

/**
 * Quality the held weapon has been refined to (0 Common .. 5 Divine); each step adds 4% melee damage.
 * @param {import("@minecraft/server").Player} player
 */
export function heldQuality(player) {
  try {
    const held = player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
    if (!held || /_(helmet|chestplate|leggings|boots)$/.test(held.typeId)) return 0;
    const q = held.getDynamicProperty("overlord:quality");
    return typeof q === "number" ? Math.max(0, Math.min(5, Math.floor(q))) : 0;
  } catch {
    return 0;
  }
}

/**
 * Whether the world director made this mob an elite.
 * @param {import("@minecraft/server").Entity} mob
 */
export function isElite(mob) {
  try {
    return mob.getDynamicProperty("overlord:elite") === true;
  } catch {
    return false;
  }
}

/** XP a kill is worth. @param {import("@minecraft/server").Entity} dead */
export function killXp(dead) {
  const bonus = (1 + mobLevel(dead) * 0.03) * (isElite(dead) ? 3 : 1); // levelled mobs are worth more, elites triple
  const fixed = KILL_XP[dead.typeId];
  if (fixed !== undefined) return Math.round(fixed * bonus);
  try {
    const health = dead.getComponent("minecraft:health");
    // health boosts from levelling are not counted twice: use the base value
    if (health) return Math.max(1, Math.round((health.defaultValue / 2) * bonus));
  } catch {
    // entity data is gone
  }
  return Math.round(5 * bonus);
}

/**
 * @param {import("@minecraft/server").Player} player
 * @param {string} typeId
 */
function advanceQuest(player, typeId) {
  const p = profileOf(player);
  if (!p.quest) return;
  const quest = QUESTS.find((q) => q.key === p.quest?.quest);
  if (!quest || quest.target !== typeId) return;
  p.quest.progress += 1;
  touch(player);
  if (p.quest.progress < quest.count) return;

  const before = rankOf(p);
  p.quest = null;
  p.done += 1;
  addRep(player, "adventurers", 3); // the guild remembers finished work
  giveItem(player, id("yggdrasil_gold_coin"), quest.coins);
  try {
    player.sendMessage(`§6[Guild] §fQuest complete: §e${quest.title}§f. Reward: §6${quest.coins} Gold Coins§f, §a${quest.xp} XP§f.`);
    player.playSound("random.orb", { volume: 1, pitch: 0.8 });
  } catch {
    // cosmetic only
  }
  grantXp(player, quest.xp, "quest");
  const after = rankOf(p);
  if (after > before) promote(player, after);
  save(player);
}

/**
 * A promotion: the new plate on screen, a fanfare, sparks, and word to the players nearby (v11.9).
 * @param {import("@minecraft/server").Player} player @param {number} rank
 */
function promote(player, rank) {
  const r = RANKS[rank];
  try {
    player.sendMessage(`§6[Guild] §fYou have been promoted to ${r.color}${r.name}§f rank! Your plate is now ${r.color}${r.name}§f.`);
    player.onScreenDisplay.setTitle(`${r.color}${r.name} Plate`, { subtitle: "§fPromoted by the Adventurers' Guild", fadeInDuration: 10, stayDuration: 60, fadeOutDuration: 20 });
    player.playSound("random.levelup", { volume: 1, pitch: 0.9 });
    player.playSound("random.totem", { volume: 0.5, pitch: 1.4 });
    const { x, y, z } = player.location;
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2;
      player.dimension.spawnParticle("minecraft:villager_happy", { x: x + Math.cos(a) * 1.2, y: y + 0.4 + (i % 4) * 0.45, z: z + Math.sin(a) * 1.2 });
    }
    for (const other of player.dimension.getPlayers({ location: player.location, maxDistance: 32 })) {
      if (other.id !== player.id) other.sendMessage(`§6[Guild] §f${player.name} has been promoted to ${r.color}${r.name}§f rank.`);
    }
  } catch {
    // cosmetic only
  }
}

/**
 * Counts a deed other than a kill towards the player's guild quest: "site" (discovered), "camp" (cleared),
 * "bounty" (finished), "raid" (won), "elite" (slain) or "world_boss" (defeated).
 * @param {import("@minecraft/server").Player} player
 * @param {string} deed
 */
export function questEvent(player, deed) {
  advanceQuest(player, `event:${deed}`);
}

// ---------------------------------------------- healing beside RSCraft's First Aid

/**
 * RSCraft's First Aid keeps health per body part: on its default setting about two and a half times the health bar
 * (25 hearts against 10). It counts a rise of the bar as that many part points and then draws the bar again from the
 * parts, so a heal written straight onto the bar shows at two fifths of its size. Beside it, Overlord's heals on a
 * player are paid in part points instead, a little each tick (the bar can only rise as far as its top at once), so
 * they show in full. What cannot be paid within three seconds is let go.
 */
export const FIRST_AID_SCALE = 2.5;
/** Part points still owed to each player, and the tick by which to let them go. */
const owedHeal = new Map();

hooks.heal.push((player, amount) => {
  if (actionBarOwner() !== "RSCraft") return false;
  const owed = owedHeal.get(player.id);
  owedHeal.set(player.id, { left: (owed?.left ?? 0) + amount * FIRST_AID_SCALE, until: system.currentTick + 3 * TICKS });
  return true;
});

system.runInterval(() => {
  if (owedHeal.size === 0) return;
  for (const player of world.getAllPlayers()) {
    const owed = owedHeal.get(player.id);
    if (!owed) continue;
    try {
      const health = player.getComponent("minecraft:health");
      if (!health || health.currentValue <= 0 || system.currentTick > owed.until) {
        owedHeal.delete(player.id);
        continue;
      }
      const give = Math.min(owed.left, health.effectiveMax - health.currentValue, 4);
      if (give > 0) {
        health.setCurrentValue(health.currentValue + give);
        owed.left -= give;
      }
      if (owed.left <= 0.01) owedHeal.delete(player.id);
    } catch {
      owedHeal.delete(player.id);
    }
  }
}, 1);

/**
 * Heals a player by an amount of health (two to a heart), up to their maximum. Companions' and spells' heals go through
 * here, so another add-on's health system can take them over (hooks.heal). Returns whether anything was healed.
 * @param {import("@minecraft/server").Player} player @param {number} amount
 */
export function healPlayer(player, amount) {
  if (!(amount > 0)) return false;
  for (const hook of hooks.heal) {
    try {
      if (hook(player, amount)) return true;
    } catch {
      // fall back to healing directly
    }
  }
  const health = player.getComponent("minecraft:health");
  if (!health || health.currentValue <= 0 || health.currentValue >= health.effectiveMax) return false;
  health.setCurrentValue(Math.min(health.effectiveMax, health.currentValue + amount));
  return true;
}

/**
 * @param {import("@minecraft/server").Player} player
 * @param {string} itemId
 * @param {number} amount
 */
export function giveItem(player, itemId, amount) {
  try {
    let left = amount;
    const container = player.getComponent("minecraft:inventory")?.container;
    while (left > 0) {
      const stack = new ItemStack(itemId, Math.min(64, left));
      if (SOULBOUND.has(itemId)) stack.keepOnDeath = true; // the starting tools stay with you through death
      left -= stack.amount;
      const overflow = container ? container.addItem(stack) : stack;
      if (overflow) player.dimension.spawnItem(overflow, player.location);
    }
  } catch (error) {
    console.warn(`[Overlord] could not give ${itemId}: ${error}`);
  }
}

/** Data Crystals from ordinary monsters: a chance on every kill, better against stronger (levelled) foes. */
export const CRYSTAL_CHANCE = 0.1;
export const CRYSTAL_PER_LEVEL = 0.002;
export const CRYSTAL_MAX = 0.3;
/** Mobs that never drop a crystal this way: summoned allies and arena waves (bosses carry their own). */
const NO_CRYSTAL_TAGS = ["overlord_summoned", "overlord_arena"];

/** The chance a slain mob drops a Data Crystal: 0 for anything but an ordinary monster. @param {import("@minecraft/server").Entity} dead */
export function crystalChance(dead) {
  try {
    if (!dead.matches({ families: ["monster"] }) || NO_CRYSTAL_TAGS.some((tag) => dead.hasTag(tag))) return 0;
    const health = dead.getComponent("minecraft:health");
    if (health && health.effectiveMax >= 200) return 0; // a boss: its own loot
  } catch {
    return 0;
  }
  return Math.min(CRYSTAL_MAX, CRYSTAL_CHANCE + mobLevel(dead) * CRYSTAL_PER_LEVEL);
}

world.afterEvents.entityDie.subscribe((event) => {
  try {
    // Kills by a retainer count for its master.
    const player = creditedPlayer(event.damageSource.damagingEntity);
    if (!player) return;
    const dead = event.deadEntity;
    if (dead.typeId === "minecraft:player" || dead.typeId === id("retainer")) return;
    // Any monster may drop a Data Crystal where it falls, the stronger the likelier.
    const chance = crystalChance(dead);
    if (chance > 0 && Math.random() < chance) {
      try {
        dead.dimension.spawnItem(new ItemStack(id("data_crystal"), 1), dead.location);
      } catch {
        giveItem(player, id("data_crystal"), 1); // nowhere to drop it: straight to the killer
      }
    }
    const typeId = dead.typeId;
    const xp = killXp(dead);
    const p = profileOf(player);
    const before = knowledgeOf(p, typeId);
    p.kills[typeId] = (p.kills[typeId] ?? 0) + 1;
    const after = knowledgeOf(p, typeId);
    if (isElite(dead)) {
      // Elites carry a purse and are counted on their own line of the bestiary.
      p.kills[id("elite_foes")] = (p.kills[id("elite_foes")] ?? 0) + 1;
      giveItem(player, id("yggdrasil_gold_coin"), 3 + Math.floor(Math.random() * 4));
      giveItem(player, id("data_crystal"), 1);
      player.sendMessage(`§6[Overlord] §fElite §e${prettyName(typeId)}§f slain! Triple XP, Gold Coins and a Data Crystal.`);
      questEvent(player, "elite");
    }
    if (after > before) {
      player.sendMessage(`§6[Bestiary] §fYou now know the §e${prettyName(typeId)}§f better (rank ${after}): §a+${after * 5}% damage§f against it.`);
    }
    grantXp(player, xp);
    advanceQuest(player, typeId);
    // Party play: nearby adventurers share in the kill.
    for (const mate of player.dimension.getPlayers({ location: player.location, maxDistance: PARTY_RANGE })) {
      if (mate.id === player.id) continue;
      grantXp(mate, xp * PARTY_SHARE, "party");
      advanceQuest(mate, typeId);
    }
  } catch {
    // killer or victim vanished between the kill and this callback
  }
});

// ------------------------------------------------------------ combat bonuses

/**
 * Target frame: shows the name and remaining health of the mob the player just hit.
 * @param {import("@minecraft/server").Player} player
 * @param {import("@minecraft/server").Entity} victim
 * @param {number} health
 * @param {number} max
 */
export function showTarget(player, victim, health, max) {
  let name = victim.nameTag;
  if (!name) {
    name = victim.typeId.split(":")[1].split("_").map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(" ");
  }
  const level = mobLevel(victim);
  if (level > 0) name = `§7Lv.${level} §f${name}`;
  if (isElite(victim)) name = `§6* Elite §f${name}`;
  const ratio = max > 0 ? health / max : 0;
  const color = ratio > 0.5 ? "§a" : ratio > 0.2 ? "§e" : "§c";
  notify(player, `§f${name} ${color}${Math.ceil(health)}§7/${Math.round(max)} HP`);
}

// Death penalty: lose a tenth of the XP gathered towards the next level.
world.afterEvents.entityDie.subscribe((event) => {
  try {
    if (event.deadEntity.typeId !== "minecraft:player") return;
    const player = /** @type {import("@minecraft/server").Player} */ (event.deadEntity);
    const p = profileOf(player);
    if (skills.rank(p, "deaths_bargain") > 0) return; // Death's Bargain
    const lost = Math.floor(p.xp * 0.1);
    if (lost <= 0) return;
    p.xp -= lost;
    touch(player);
    player.sendMessage(`§6[Overlord] §7You lost §c${lost} XP§7 on death.`);
  } catch {
    // player data unavailable during the death tick
  }
});

let applyingBonus = false;

/** The last melee blow each player landed, with its bonus, for the skill tree's procs. */
/** @type {Map<string, { damage: number, crit: boolean }>} */
export const lastBlow = new Map();

/** The player's health as a share of its maximum. @param {import("@minecraft/server").Entity} entity */
export function healthShare(entity) {
  try {
    const health = entity.getComponent("minecraft:health");
    return health && health.effectiveMax > 0 ? health.currentValue / health.effectiveMax : 1;
  } catch {
    return 1;
  }
}

/**
 * Whether a foe is looking away from the one attacking it (Backstab).
 * @param {import("@minecraft/server").Entity} foe @param {import("@minecraft/server").Entity} attacker
 */
export function lookingAway(foe, attacker) {
  try {
    const view = foe.getViewDirection();
    const dx = attacker.location.x - foe.location.x;
    const dz = attacker.location.z - foe.location.z;
    const length = Math.hypot(dx, dz) || 1;
    return (view.x * dx + view.z * dz) / length < -0.2;
  } catch {
    return false;
  }
}

/**
 * Whether one of the player's companions or summons is within 12 blocks (Overlord's Presence).
 * @param {import("@minecraft/server").Player} player
 */
export function hasAllies(player) {
  try {
    if (player.dimension.getEntities({ tags: [`overlord_ally_${player.id}`], location: player.location, maxDistance: 12 }).length > 0) return true;
    return player.dimension
      .getEntities({ type: id("retainer"), location: player.location, maxDistance: 12 })
      .some((e) => e.getDynamicProperty("overlord:owner") === player.id);
  } catch {
    return false;
  }
}

world.afterEvents.entityHurt.subscribe((event) => {
  if (applyingBonus) return;
  try {
    const attacker = event.damageSource.damagingEntity;
    const victim = event.hurtEntity;
    if (!attacker || !attacker.isValid || attacker.typeId !== "minecraft:player") return;
    if (event.damageSource.cause !== EntityDamageCause.entityAttack || !victim.isValid) return;
    const player = /** @type {import("@minecraft/server").Player} */ (attacker);
    const p = profileOf(player);

    const master = advanced(p);
    const health = victim.getComponent("minecraft:health");
    if (!health || health.currentValue <= 0) return;
    const undead = victim.matches({ families: ["undead"] });
    let factor = p.str * 0.02 + (p.cls === "warrior" ? (master ? 0.3 : 0.2) : 0) + knowledgeOf(p, victim.typeId) * 0.05 + heldPlus(player) * 0.06 + heldQuality(player) * 0.04;
    if (p.cls === "cleric" && undead) factor += master ? 0.45 : 0.3;
    factor += skills.meleeBonus(p, {
      undead,
      foeHealth: health.effectiveMax > 0 ? health.currentValue / health.effectiveMax : 1,
      ownHealth: healthShare(player),
      behind: lookingAway(victim, player),
      allies: skills.rank(p, "presence") > 0 && hasAllies(player),
    });
    for (const add of hooks.melee) factor += add(player, p, victim);
    let crit = false;
    // Agility gives everyone a small critical chance; assassins add 25% on top, and the Path of Shadow more.
    if (Math.random() < p.agi * 0.004 + (p.cls === "assassin" ? (master ? 0.35 : 0.25) : 0) + skills.critChance(p)) {
      factor += 0.5 + skills.critBonus(p);
      crit = true;
    }
    const bonus = event.damage * factor;
    lastBlow.set(player.id, { damage: event.damage + bonus, crit });
    if (bonus < 0.5) {
      showTarget(player, victim, health.currentValue, health.effectiveMax);
      return;
    }
    showTarget(player, victim, Math.max(0, health.currentValue - bonus), health.effectiveMax);
    if (health.currentValue - bonus > 0.5) {
      // The hit has already landed, so the extra damage is taken straight off the target's health.
      health.setCurrentValue(health.currentValue - bonus);
    } else {
      applyingBonus = true;
      try {
        victim.applyDamage(health.effectiveMax * 4, { cause: EntityDamageCause.entityAttack, damagingEntity: player });
      } finally {
        applyingBonus = false;
      }
    }
    if (crit) {
      player.dimension.spawnParticle("minecraft:critical_hit_emitter", {
        x: victim.location.x,
        y: victim.location.y + 1,
        z: victim.location.z,
      });
      notify(player, "§eCritical hit!");
    }
  } catch {
    // entity vanished between the hit and this callback
  }
});

// ---------------------------------------------------------- passive effects

const LONG = 20000000;

/**
 * Keeps a permanent effect at the wanted tier (or removes it when tier is 0).
 * @param {import("@minecraft/server").Player} player
 * @param {string} effect
 * @param {number} tier
 */
function holdEffect(player, effect, tier) {
  const current = player.getEffect(effect);
  if (tier <= 0) {
    // Only clear effects this system created (they are the only ones that last this long).
    if (current && current.duration > LONG / 2) player.removeEffect(effect);
    return;
  }
  const ours = current !== undefined && current.duration > LONG / 2;
  if (ours && current.amplifier === tier - 1) return;
  if (current && !ours && current.amplifier > tier - 1) return; // a stronger outside source is active
  if (ours) player.removeEffect(effect); // our own tier changed (e.g. stats were reset)
  player.addEffect(effect, LONG, { amplifier: tier - 1, showParticles: false });
}

/** @param {import("@minecraft/server").Player} player */
export function applyPassives(player) {
  const p = profileOf(player);
  const hearts = Math.floor(p.vit / 5) + (p.cls === "warrior" ? (advanced(p) ? 2 : 1) : 0) + skills.heartTiers(p);
  holdEffect(player, "health_boost", hearts);
  const speed = (p.agi >= 45 ? 3 : p.agi >= 25 ? 2 : p.agi >= 10 ? 1 : 0) + (p.cls === "assassin" ? 1 : 0) + skills.speedTiers(p);
  holdEffect(player, "speed", speed);
  holdEffect(player, "night_vision", skills.rank(p, "night_eyes"));
  holdEffect(player, "jump_boost", skills.rank(p, "fleet_foot") >= 2 ? 1 : 0);
}

// --------------------------------------------------------------------- menu
// v11.9: the Adventurer's Plate is laid out like a small app.
// The home page shows the plate itself: rank, level, class, experience and mana bars, and stats. Below it come what
// to do next, the pinned pages and the sections. Every page another module adds sits in a section.
// Stat points can be spent one at a time, several at once with sliders, or as the class suggests. Each class has its
// own page. The quest board has a page per request and the bestiary a page per foe. The record of deeds can be shown
// to the players nearby. The plate can be searched, and the help is a list of topics.

const tex = (/** @type {string} */ name) => `textures/items/overlord/${name}`;
const ICON = {
  str: tex("gem_ruby"), vit: tex("gem_jade"), int: tex("gem_moonstone"), agi: tex("gem_topaz"),
  warrior: tex("dark_warrior_greatsword"), caster: tex("fluder_staff"), assassin: tex("stiletto"), cleric: tex("holy_staff"), none: tex("adventurer_plate"),
  quests: tex("yggdrasil_gold_coin"), bestiary: tex("basilisk_eye"), search: tex("gem_sapphire"), settings: tex("rune_key"),
  help: tex("codex_of_skills"), back: tex("scroll_of_teleportation"), suggest: tex("refining_stone"), sliders: tex("royal_rune"),
  show: tex("adventurer_plate"), pin: tex("shooting_star"), sound: tex("familiar_bell"), hud: tex("data_crystal"), next: tex("sealing_crystal"),
  vanilla: tex("codex_of_skills"),
};
/** The plate of a rank, in that rank's metal. @param {number} rank */
const plateIcon = (rank) => `textures/ui/overlord/plate_${RANKS[rank].name.toLowerCase()}`;

/** The sections of the plate, in the order the home page shows them. */
const GROUPS = [
  { key: "hero", name: "Character", colour: "§6", icon: "", about: "Stats, class, skills, race, titles, arts" },
  { key: "guild", name: "Guild Hall", colour: "§3", icon: tex("yggdrasil_gold_coin"), about: "Requests, bounty, bestiary, standing, travel" },
  { key: "adventure", name: "Adventures", colour: "§4", icon: tex("tomb_key"), about: "Chronicle, sagas, world events" },
  { key: "allies", name: "Companions", colour: "§2", icon: tex("command_banner"), about: "Party, familiars, the undead" },
  { key: "craft", name: "Forge & Workshop", colour: "§8", icon: tex("runic_hammer"), about: "Reinforce, runes, refine, gems" },
  { key: "realm", name: "Realm", colour: "§5", icon: tex("royal_seal"), about: "Your kingdom" },
  { key: "more", name: "More", colour: "§0", icon: tex("data_crystal"), about: "Everything else" },
];
const MAX_PINS = 4;
const SHOW_RANGE = 16;

/** The section each player last opened a page from, so that "Back" from that page returns there. */
const cameFrom = new Map();
/** When each player last showed their plate (it can be shown once every few seconds). */
const shownAt = new Map();

/** The plate's own settings in a profile, repaired if an old save lacks them. @param {Profile} p */
function plateOf(p) {
  if (typeof p.plate !== "object" || p.plate === null) p.plate = { pins: [], sound: true };
  if (!Array.isArray(p.plate.pins)) p.plate.pins = [];
  if (typeof p.plate.sound !== "boolean") p.plate.sound = true;
  return p.plate;
}

/**
 * A bar of `width` strokes, `fraction` of them lit.
 * @param {number} fraction @param {number} width @param {string} colour
 */
export function bar(fraction, width, colour, unlit = "§8") {
  const lit = Math.max(0, Math.min(width, Math.round((Number.isFinite(fraction) ? fraction : 0) * width)));
  return `${colour}${"|".repeat(lit)}${unlit}${"|".repeat(width - lit)}§r`;
}

/** The darker shade of a bright colour code, for text on the game's light grey buttons. @param {string} code */
function onButton(code) {
  return { "§a": "§2", "§b": "§3", "§c": "§4", "§d": "§5", "§e": "§6", "§f": "§0", "§7": "§8" }[code] ?? code;
}

/** "a" or "an" before a name. @param {string} name */
function withArticle(name) {
  return `${/^[AEIOU]/.test(name) ? "an" : "a"} ${name}`;
}

/** Text without its colour codes. @param {string} text */
function plain(text) {
  return text.replace(/§./g, "");
}

/**
 * A sound for the player alone, if they keep the plate's sounds on.
 * @param {import("@minecraft/server").Player} player @param {string} sound @param {number} [pitch]
 */
function chime(player, sound, pitch = 1) {
  try {
    if (plateOf(profileOf(player)).sound) player.playSound(sound, { volume: 0.7, pitch });
  } catch {
    // cosmetic only
  }
}

/** Pages of a section, in their order. @param {string} group */
function pagesOf(group) {
  return extraMenus.filter((page) => page.group === group).sort((a, b) => a.order - b.order);
}

/** A page by its key. @param {string} key */
function pageByKey(key) {
  return extraMenus.find((page) => page.key === key);
}

/** A page's label, safe against a module that fails. @param {PlatePage} page @param {import("@minecraft/server").Player} player */
function labelOf(page, player) {
  try {
    return page.label(player);
  } catch {
    return page.key;
  }
}

/** A page's alert ("" when there is nothing to do). @param {PlatePage} page @param {import("@minecraft/server").Player} player */
function alertOf(page, player) {
  try {
    return page.alert ? page.alert(player) : "";
  } catch {
    return "";
  }
}

/** Every page with something to do, urgent ones first. @param {import("@minecraft/server").Player} player */
function alertsOf(player) {
  const order = (/** @type {PlatePage} */ page) => GROUPS.findIndex((g) => g.key === page.group) * 100 + page.order;
  return extraMenus
    .map((page) => ({ page, text: alertOf(page, player) }))
    .filter((entry) => entry.text !== "")
    .sort((a, b) => Number(b.page.urgent) - Number(a.page.urgent) || order(a.page) - order(b.page));
}

/**
 * Opens a page, remembering the section it was opened from.
 * @param {import("@minecraft/server").Player} player @param {PlatePage} page @param {string} [from]
 */
function openPage(player, page, from) {
  if (from) cameFrom.set(player.id, from);
  else cameFrom.delete(player.id);
  try {
    page.open(player);
  } catch (error) {
    console.warn(`[Overlord] plate page ${page.key} failed: ${error}`);
  }
}

/**
 * Back to where the player came from: the section they opened the page from, or the home page.
 * @param {import("@minecraft/server").Player} player
 */
export function backToPlate(player) {
  const group = cameFrom.get(player.id);
  if (group) openGroup(player, group);
  else openMenu(player);
}

/**
 * The plate itself: name, rank, level and class, then experience and mana bars and the stats.
 * @param {import("@minecraft/server").Player} player @param {Profile} p
 */
function plateText(player, p) {
  const rank = rankOf(p);
  const next = RANKS[rank + 1];
  const xpPart = p.level >= MAX_LEVEL ? 1 : p.xp / xpForNext(p.level);
  const extra = [];
  for (const line of hooks.card) {
    try {
      const text = line(player, p);
      if (text) extra.push(text);
    } catch {
      // that line is unavailable
    }
  }
  return (
    `§l${player.name}§r\n` +
    `${RANKS[rank].color}${RANKS[rank].name} Plate§r §7- ${p.done} request${p.done === 1 ? "" : "s"} done` +
    (next ? `, ${next.quests - p.done} more to ${next.name}` : ", the highest rank") +
    `\n§6Level ${p.level}§r §f${className(p)}§r` +
    (extra.length > 0 ? `\n${extra.join("§8  ")}` : "") +
    `\n§aXP ${bar(xpPart, 24, "§a")} §7${p.level >= MAX_LEVEL ? "MAX" : `${Math.floor(xpPart * 100)}%`}` +
    `\n§bMP ${bar(p.mana / Math.max(1, maxMana(p)), 24, "§b")} §7${Math.floor(p.mana)}/${maxMana(p)}` +
    `\n${STAT_KEYS.map((k) => `${STATS[k].color}${k.toUpperCase()} ${p[k]}`).join("  ")}${p.points > 0 ? `  §d+${p.points}` : ""}`
  );
}

/** A short line about a section, for its button on the home page. @param {import("@minecraft/server").Player} player @param {Profile} p @param {typeof GROUPS[number]} group */
function groupLine(player, p, group) {
  const todo = pagesOf(group.key).filter((page) => alertOf(page, player) !== "").length;
  const about = group.key === "hero" ? `Level ${p.level} ${className(p)}` : group.key === "guild" ? `${RANKS[rankOf(p)].name} rank, ${p.done} requests` : group.about;
  return todo > 0 ? `§2${todo} to do§8 - ${about}` : `§8${about}`;
}

/**
 * Opens the Adventurer's Plate: the plate itself, what to do next, pinned pages and the sections.
 * @param {import("@minecraft/server").Player} player
 */
export function openMenu(player) {
  cameFrom.delete(player.id);
  const p = profileOf(player);
  const prefs = plateOf(p);
  const rank = rankOf(p);
  const owner = actionBarOwner();
  const shared = owner && !p.barShare && !hudMode.title ? `\n\n§7${owner} draws its HUD where Overlord's status bar goes, so it is shown here:§r\n${statusText(player)}§r` : "";
  const form = new ActionFormData().title(`${RANKS[rank].color}Adventurer's Plate`).body(plateText(player, p) + shared);
  /** @type {(() => void)[]} */
  const actions = [];
  const add = (/** @type {string} */ text, /** @type {string | undefined} */ icon, /** @type {() => void} */ run) => {
    if (icon) form.button(text, icon);
    else form.button(text);
    actions.push(run);
  };
  const alerts = alertsOf(player).slice(0, 4);
  if (alerts.length > 0) {
    form.header("Next steps");
    for (const { page, text } of alerts) add(`${text}\n§8Open ${plain(labelOf(page, player).split("\n")[0]).split(" (")[0]}`, page.icon ?? ICON.next, () => openPage(player, page));
  }
  const pins = prefs.pins.map(pageByKey).filter((page) => page !== undefined);
  if (pins.length > 0) {
    form.header("Pinned");
    for (const page of /** @type {PlatePage[]} */ (pins)) add(labelOf(page, player), page.icon, () => openPage(player, page));
  }
  form.header("Sections");
  add(`§lYour ${RANKS[rank].name} Plate§r\n§8Ranks, deeds, show it to others`, plateIcon(rank), () => openCard(player));
  for (const group of GROUPS) {
    if (pagesOf(group.key).length === 0) continue;
    add(`${group.colour}${group.name}§r\n${groupLine(player, p, group)}`, group.icon || plateIcon(rank), () => openGroup(player, group.key));
  }
  form.divider();
  add("§9Find a page\n§8Search the plate by name", ICON.search, () => openFind(player));
  add("Settings and help\n§8Status bar, sounds, pins, how it works", ICON.settings, () => openSettings(player));
  chime(player, "item.book.page_turn");
  show(form, player, (choice) => actions[choice]?.());
}

/**
 * One section of the plate: its pages, with what each has to do.
 * @param {import("@minecraft/server").Player} player @param {string} key
 */
function openGroup(player, key) {
  const group = GROUPS.find((g) => g.key === key);
  if (!group) return openMenu(player);
  const p = profileOf(player);
  const pages = pagesOf(key);
  const pins = plateOf(p).pins;
  const form = new ActionFormData().title(`${group.colour}${group.name}`).body(`§f${group.about}.\n§7Pin the pages you use most in Settings to see them on the home page.`);
  for (const page of pages) {
    const alert = alertOf(page, player);
    const label = labelOf(page, player);
    const text = alert && !label.includes("\n") ? `${label}\n${alert}` : label;
    if (page.icon) form.button(`${pins.includes(page.key) ? "§6* §r" : ""}${text}`, page.icon);
    else form.button(`${pins.includes(page.key) ? "§6* §r" : ""}${text}`);
  }
  form.button("Back", ICON.back);
  chime(player, "item.book.page_turn", 1.3);
  show(form, player, (choice) => {
    if (choice >= pages.length) return openMenu(player);
    openPage(player, pages[choice], key);
  });
}

// ---- the plate and its deeds

/**
 * The plate up close: the ranks climbed and still to climb, and a record of the player's deeds.
 * @param {import("@minecraft/server").Player} player
 */
function openCard(player) {
  const p = profileOf(player);
  const rank = rankOf(p);
  const next = RANKS[rank + 1];
  const ladder = RANKS.map((r, i) => (i < rank ? `${r.color}${r.name}` : i === rank ? `§l${r.color}[${r.name}]§r` : `§7${r.name}`)).join("§8 > ");
  const slain = Object.values(p.kills).reduce((sum, n) => sum + n, 0);
  const body =
    plateText(player, p) +
    `\n\n§fRanks: ${ladder}` +
    (next ? `\n§7Next: ${next.color}${next.name}§7 ${bar((p.done - RANKS[rank].quests) / (next.quests - RANKS[rank].quests), 16, next.color)} §7${p.done}/${next.quests}` : "\n§5The highest rank of the guild.") +
    "\n\n§6Deeds§r" +
    `\n§7Foes slain: §f${slain}§7 of §f${Object.keys(p.kills).length}§7 kinds` +
    `\n§7Great foes defeated: §f${p.bosses.length}` +
    `\n§7Sites discovered: §f${p.sites.length}` +
    `\n§7Titles earned: §f${p.titles.length}` +
    `\n§7Chronicle chapters: §f${p.story.length}` +
    (p.medalsEarned > 0 ? `\n§7Event medals earned: §f${p.medalsEarned}` : "") +
    (p.raisedTotal > 0 ? `\n§7Undead raised: §f${p.raisedTotal}` : "") +
    (p.reborn > 0 ? `\n§7Rebirths: §f${p.reborn}` : "");
  const form = new ActionFormData().title(`${RANKS[rank].color}${RANKS[rank].name} Plate`).body(body);
  /** @type {(() => void)[]} */
  const actions = [];
  form.button("Show my plate\n§8To the players near you", ICON.show);
  actions.push(() => showPlate(player));
  const titles = pageByKey("titles");
  if (titles) {
    form.button(labelOf(titles, player), titles.icon);
    actions.push(() => openPage(player, titles));
  }
  form.button("Back", ICON.back);
  actions.push(() => openMenu(player));
  chime(player, "item.book.page_turn", 1.3);
  show(form, player, (choice) => actions[choice]?.());
}

/**
 * Shows the player's plate to everyone within a few blocks, as adventurers do: a card in their chat and a chime.
 * Returns how many players saw it.
 * @param {import("@minecraft/server").Player} player
 */
export function showPlate(player) {
  const last = shownAt.get(player.id) ?? -Infinity;
  if (system.currentTick - last < 10 * TICKS) {
    notify(player, "§7You have just shown your plate");
    return 0;
  }
  const p = profileOf(player);
  const rank = rankOf(p);
  const near = player.dimension.getPlayers({ location: player.location, maxDistance: SHOW_RANGE }).filter((other) => other.id !== player.id);
  if (near.length === 0) {
    notify(player, "§7No one is near enough to see your plate");
    return 0;
  }
  shownAt.set(player.id, system.currentTick);
  const extra = [];
  for (const line of hooks.card) {
    try {
      const text = line(player, p);
      if (text) extra.push(text);
    } catch {
      // that line is unavailable
    }
  }
  const card =
    `§6[Plate] §f${player.name} shows you their plate:\n` +
    ` ${RANKS[rank].color}${RANKS[rank].name} Plate§r  §6Level ${p.level} §f${className(p)}` +
    (extra.length > 0 ? `\n ${extra.join("§8  ")}` : "") +
    `\n §7${p.done} requests, ${p.bosses.length} great foes, ${Object.values(p.kills).reduce((sum, n) => sum + n, 0)} foes slain`;
  for (const other of near) {
    try {
      other.sendMessage(card);
      other.playSound("random.orb", { volume: 0.6, pitch: 1.4 });
    } catch {
      // that player left
    }
  }
  notify(player, `§eYou show your plate to ${near.length} player${near.length === 1 ? "" : "s"}`);
  chime(player, "random.orb", 1.2);
  return near.length;
}

// ---- stats

/** Melee damage bonus in percent from strength and class. @param {Profile} p */
function meleePercent(p) {
  return Math.round(p.str * 2 + (p.cls === "warrior" ? (advanced(p) ? 30 : 20) : 0));
}

/** Extra hearts from vitality, class and skills. @param {Profile} p */
function extraHearts(p) {
  return (Math.floor(p.vit / 5) + (p.cls === "warrior" ? (advanced(p) ? 2 : 1) : 0) + skills.heartTiers(p)) * 2;
}

/** Speed tier from agility, class and skills. @param {Profile} p */
function speedTier(p) {
  return (p.agi >= 45 ? 3 : p.agi >= 25 ? 2 : p.agi >= 10 ? 1 : 0) + (p.cls === "assassin" ? 1 : 0) + skills.speedTiers(p);
}

/** Critical chance in percent. @param {Profile} p */
function critPercent(p) {
  return Math.round((p.agi * 0.004 + (p.cls === "assassin" ? (advanced(p) ? 0.35 : 0.25) : 0) + skills.critChance(p)) * 100);
}

/** What the stats give, in three lines. @param {Profile} p */
function statSheet(p) {
  const speed = speedTier(p);
  return (
    `§cMelee damage +${meleePercent(p)}%§r   §eCritical hits ${critPercent(p)}%§r\n` +
    `§aExtra hearts +${extraHearts(p)}§r   §eSpeed ${speed > 0 ? ["I", "II", "III", "IV", "V", "VI"][Math.min(speed, 6) - 1] : "none"}§r\n` +
    `§bSpell power +${Math.round(p.int * 2)}% from Intelligence§r   §bMana ${maxMana(p)}§r`
  );
}

/** @param {import("@minecraft/server").Player} player */
function openStats(player) {
  const p = profileOf(player);
  const form = new ActionFormData()
    .title("§dStat points")
    .body(`Unspent points: §d${p.points}§r  §7(each stat up to ${STAT_CAP}; tap a stat to raise it by one)\n\n${statSheet(p)}`);
  /** @type {(() => void)[]} */
  const actions = [];
  for (const key of STAT_KEYS) {
    const value = p[key];
    form.button(`${onButton(STATS[key].color)}${STATS[key].name} ${value}/${STAT_CAP}§r ${bar(value / STAT_CAP, 12, onButton(STATS[key].color), "§7")}\n§8${STATS[key].help}`, ICON[key]);
    actions.push(() => {
      if (p.points <= 0) notify(player, "§7No stat points to spend - level up first");
      else if (p[key] >= STAT_CAP) notify(player, `§7${STATS[key].name} is already at its limit`);
      else {
        p[key] += 1;
        p.points -= 1;
        save(player);
        applyPassives(player);
        chime(player, "random.orb", 0.8 + value / STAT_CAP);
      }
      openStats(player);
    });
  }
  if (p.points > 1) {
    form.button(`Spend several at once\n§8Sliders for all four stats`, ICON.sliders);
    actions.push(() => openStatSliders(player));
    form.button(`Suggested for ${p.cls === "none" ? "a beginner" : withArticle(className(p))}\n§8Spend all ${p.points} the way your class fights`, ICON.suggest);
    actions.push(() => confirmStats(player, suggestStats(p), "Suggested"));
  }
  form.button("Back", ICON.back);
  actions.push(() => backToPlate(player));
  show(form, player, (choice) => actions[choice]?.());
}

/** @param {import("@minecraft/server").Player} player */
function openStatSliders(player) {
  const p = profileOf(player);
  const form = new ModalFormData().title("§dSpend several points");
  for (const key of STAT_KEYS) {
    const room = Math.max(1, Math.min(p.points, STAT_CAP - p[key]));
    form.slider(`${STATS[key].color}${STATS[key].name}§r (now ${p[key]}) §8- ${STATS[key].help}`, 0, room, { valueStep: 1, defaultValue: 0 });
  }
  form.submitButton("Preview");
  form
    .show(player)
    .then((response) => {
      if (response.canceled || !response.formValues || !player.isValid) return openStats(player);
      /** @type {Record<StatKey, number>} */
      const add = { str: 0, vit: 0, int: 0, agi: 0 };
      STAT_KEYS.forEach((key, i) => (add[key] = Math.max(0, Math.min(STAT_CAP - p[key], Math.floor(Number(response.formValues?.[i]) || 0)))));
      confirmStats(player, add, "Your choice");
    })
    .catch((error) => console.warn(`[Overlord] plate sliders failed: ${error}`));
}

/** How much of each stat a class wants, for the suggested build. */
const STAT_WEIGHTS = {
  none: { str: 1, vit: 1, int: 1, agi: 1 },
  warrior: { str: 3, vit: 3, int: 0, agi: 1 },
  caster: { str: 0, vit: 1, int: 4, agi: 1 },
  assassin: { str: 3, vit: 1, int: 0, agi: 3 },
  cleric: { str: 2, vit: 3, int: 2, agi: 0 },
};

/**
 * Spends all the unspent points as the class would: one at a time on the stat furthest behind its share.
 * @param {Profile} p
 */
export function suggestStats(p) {
  const weights = STAT_WEIGHTS[p.cls] ?? STAT_WEIGHTS.none;
  /** @type {Record<StatKey, number>} */
  const add = { str: 0, vit: 0, int: 0, agi: 0 };
  for (let n = 0; n < p.points; n++) {
    let best = /** @type {StatKey | undefined} */ (undefined);
    let bestScore = Infinity;
    for (const key of STAT_KEYS) {
      if (weights[key] <= 0 || p[key] + add[key] >= STAT_CAP) continue;
      const score = (p[key] + add[key] + 1) / weights[key];
      if (score < bestScore) {
        bestScore = score;
        best = key;
      }
    }
    if (!best) break;
    add[best] += 1;
  }
  return add;
}

/**
 * Shows what a set of points would change, and spends them if the player agrees.
 * @param {import("@minecraft/server").Player} player @param {Record<StatKey, number>} add @param {string} what
 */
function confirmStats(player, add, what) {
  const p = profileOf(player);
  const total = STAT_KEYS.reduce((sum, key) => sum + add[key], 0);
  if (total === 0) {
    notify(player, "§7No points chosen");
    return openStats(player);
  }
  if (total > p.points) {
    notify(player, `§cThat is ${total} points - you have ${p.points}`);
    return openStatSliders(player);
  }
  const after = { ...p };
  for (const key of STAT_KEYS) after[key] = p[key] + add[key];
  const lines = STAT_KEYS.filter((key) => add[key] > 0).map((key) => `${STATS[key].color}${STATS[key].name}§r ${p[key]} §7>§r ${after[key]} §a(+${add[key]})`);
  const form = new ActionFormData()
    .title(`§d${what}`)
    .body(`Spend §d${total}§r of your ${p.points} points:\n${lines.join("\n")}\n\n§7Before:§r\n${statSheet(p)}\n\n§7After:§r\n${statSheet(after)}`)
    .button("§2Spend them", ICON.suggest)
    .button("Change", ICON.sliders)
    .button("Back", ICON.back);
  show(form, player, (choice) => {
    if (choice === 1) return openStatSliders(player);
    if (choice !== 0) return openStats(player);
    const now = profileOf(player);
    const sum = STAT_KEYS.reduce((n, key) => n + add[key], 0);
    if (sum > now.points) return openStats(player);
    for (const key of STAT_KEYS) now[key] = Math.min(STAT_CAP, now[key] + add[key]);
    now.points -= sum;
    save(player);
    applyPassives(player);
    chime(player, "random.levelup", 1.3);
    notify(player, `§dSpent ${sum} stat point${sum === 1 ? "" : "s"}`);
    openStats(player);
  });
}

// ---- classes

/** @param {import("@minecraft/server").Player} player */
function openClasses(player) {
  const p = profileOf(player);
  const form = new ActionFormData()
    .title("§6Classes")
    .body(
      `Your class: §f${className(p)}§r\n` +
        `§7Each class gives a lasting bonus and a skill (sneak and use the plate). At level ${ADVANCE_LEVEL} it takes its advanced form. You can change class at any time.`
    );
  for (const key of CLASS_KEYS) {
    const mine = p.cls === key;
    form.button(`${mine ? "§2> " : ""}${CLASSES[key].name}§r §8/ ${ADVANCED[key].name}\n§8${CLASSES[key].help}`, ICON[key]);
  }
  form.button("Back", ICON.back);
  chime(player, "item.book.page_turn", 1.3);
  show(form, player, (choice) => {
    if (choice >= CLASS_KEYS.length) return backToPlate(player);
    openClass(player, CLASS_KEYS[choice]);
  });
}

/**
 * One class up close: its bonus, its skill and its advanced form, with a button to take it.
 * @param {import("@minecraft/server").Player} player @param {ClassKey} key
 */
function openClass(player, key) {
  const p = profileOf(player);
  const mine = p.cls === key;
  const reach = p.level >= ADVANCE_LEVEL ? "§a(you have reached it)" : `§7(at level ${ADVANCE_LEVEL}, ${ADVANCE_LEVEL - p.level} to go)`;
  const form = new ActionFormData()
    .title(`§6${CLASSES[key].name}`)
    .body(
      `§eBonus§r\n${CLASSES[key].help}\n\n` +
        `§eSkill§r (sneak and use the plate, every ${SKILL_COOLDOWN} s)\n${CLASSES[key].skill}\n\n` +
        `§eAdvanced form: ${ADVANCED[key].name}§r ${reach}\n${ADVANCED[key].help} The skill recharges in ${ADVANCED_COOLDOWN} s.` +
        (mine ? "\n\n§2This is your class." : "")
    );
  if (!mine) form.button(`§2Become ${withArticle(CLASSES[key].name)}`, ICON[key]);
  form.button("Back", ICON.back);
  show(form, player, (choice) => {
    if (mine || choice !== 0) return openClasses(player);
    p.cls = key;
    p.mana = Math.min(p.mana, maxMana(p));
    save(player);
    applyPassives(player);
    player.sendMessage(`§6[Overlord] §fYou are now a §e${className(p)}§f. §7${(advanced(p) ? ADVANCED : CLASSES)[key].help}`);
    chime(player, "random.levelup", 1);
    try {
      const { x, y, z } = player.location;
      for (let i = 0; i < 8; i++) player.dimension.spawnParticle("minecraft:villager_happy", { x: x + Math.cos(i * 0.8) * 0.8, y: y + 1 + (i % 3) * 0.4, z: z + Math.sin(i * 0.8) * 0.8 });
    } catch {
      // cosmetic only
    }
  });
}

// ---- guild requests

const EVENT_ICONS = {
  site: tex("tomb_key"), arena: tex("medal_of_valor"), camp: tex("warrior_captains_sigil"), bounty: tex("yggdrasil_gold_coin"),
  raid: tex("raid_horn"), elite: tex("soul_fragment"), world_boss: tex("orb_of_death"),
};

/** The icon of a foe: its spawn egg, or something that stands for it. @param {string} typeId */
function foeIcon(typeId) {
  if (typeId === "minecraft:zombie") return "textures/items/rotten_flesh";
  if (typeId === "minecraft:skeleton") return "textures/items/bone";
  if (typeId.startsWith("event:")) return EVENT_ICONS[/** @type {keyof typeof EVENT_ICONS} */ (typeId.slice(6))] ?? ICON.quests;
  const name = typeId.startsWith(`${NS}:`) ? typeId.slice(NS.length + 1) : "";
  return name && EGGS.has(name) ? tex(`egg_${name}`) : ICON.vanilla;
}

/** @param {import("@minecraft/server").Player} player */
function openQuests(player) {
  const p = profileOf(player);
  const rank = rankOf(p);
  const next = RANKS[rank + 1];
  const active = p.quest ? QUESTS.find((q) => q.key === p.quest?.quest) : undefined;
  const open = QUESTS.filter((q) => q.rank <= rank);
  const best = open.reduce((top, q) => (q.xp > (top?.xp ?? -1) && q.key !== active?.key ? q : top), /** @type {typeof QUESTS[number] | undefined} */ (undefined));
  const soon = QUESTS.filter((q) => q.rank === rank + 1); // the next rank's requests are shown, locked; the rest wait
  const later = QUESTS.filter((q) => q.rank > rank + 1).length;
  const list = [...open, ...soon];
  const form = new ActionFormData()
    .title("§eGuild Requests")
    .body(
      `Your rank: ${RANKS[rank].color}${RANKS[rank].name}§r §7(${p.done} requests done)` +
        (next ? `\n§7To ${next.color}${next.name}§7: ${bar((p.done - RANKS[rank].quests) / (next.quests - RANKS[rank].quests), 16, next.color)} §7${p.done}/${next.quests}` : "") +
        (active && p.quest ? `\n\n§eCurrent:§r ${active.title}\n${bar(p.quest.progress / active.count, 20, "§e")} §7${p.quest.progress}/${active.count} ${active.what}` : "\n\n§7You hold no request. Pick one; you can hold one at a time.") +
        (later > 0 ? `\n§7${later} more requests open at higher ranks.` : "")
    );
  /** @type {(() => void)[]} */
  const actions = [];
  if (active && p.quest) {
    form.button(`§6Current: ${active.title}§r ${p.quest.progress}/${active.count}\n§8Tap to see it or give it up`, foeIcon(active.target));
    actions.push(() => openRequest(player, active));
  }
  for (const quest of list) {
    if (quest.key === active?.key) continue;
    const locked = quest.rank > rank;
    form.button(
      locked
        ? `§8${quest.title}\n§8Needs ${RANKS[quest.rank].name} rank`
        : `${quest.title}${quest === best ? " §2(best pay)" : ""}\n§8${quest.count} x ${quest.what} - §6${quest.coins}§8 coins, §2${quest.xp}§8 XP`,
      foeIcon(quest.target)
    );
    actions.push(() => {
      if (locked) {
        notify(player, `§7That request needs ${RANKS[quest.rank].name} rank`);
        return openQuests(player);
      }
      openRequest(player, quest);
    });
  }
  form.button("Back", ICON.back);
  actions.push(() => backToPlate(player));
  chime(player, "item.book.page_turn", 1.3);
  show(form, player, (choice) => actions[choice]?.());
}

/**
 * One request: what it asks and pays, and a button to take it (or, for the current one, to give it up).
 * @param {import("@minecraft/server").Player} player @param {typeof QUESTS[number]} quest
 */
function openRequest(player, quest) {
  const p = profileOf(player);
  const current = p.quest?.quest === quest.key ? p.quest : null;
  const held = p.quest && !current ? QUESTS.find((q) => q.key === p.quest?.quest) : undefined;
  const form = new ActionFormData()
    .title(`§e${quest.title}`)
    .body(
      `§7Defeat §f${quest.count} x ${quest.what}§7.\n` +
        `§7Reward: §6${quest.coins} Gold Coins§7 and §a${quest.xp} XP§7.\n` +
        `§7Rank: ${RANKS[quest.rank].color}${RANKS[quest.rank].name}§7 or higher.` +
        (current ? `\n\n§eProgress:§r ${bar(current.progress / quest.count, 20, "§e")} §7${current.progress}/${quest.count}` : "") +
        (held && p.quest ? `\n\n§cTaking it gives up "${held.title}" (${p.quest.progress}/${held.count}).` : "")
    );
  if (current) form.button("Keep going", ICON.quests).button("§4Give it up", ICON.back);
  else form.button("§2Take this request", foeIcon(quest.target)).button("Back", ICON.back);
  show(form, player, (choice) => {
    if (current) {
      if (choice === 1) {
        p.quest = null;
        save(player);
        notify(player, "§7Request given up");
        return openQuests(player);
      }
      return;
    }
    if (choice !== 0) return openQuests(player);
    p.quest = { quest: quest.key, progress: 0 };
    save(player);
    chime(player, "random.orb", 1);
    player.sendMessage(`§6[Guild] §fRequest taken: §e${quest.title}§f - defeat ${quest.count} x ${quest.what}.`);
  });
}

// ---- bestiary

const BESTIARY_PAGE = 10;

/** @param {import("@minecraft/server").Player} player @param {number} [pageNo] */
function openBestiary(player, pageNo = 0) {
  const p = profileOf(player);
  const entries = Object.entries(p.kills).sort((a, b) => b[1] - a[1]);
  const pages = Math.max(1, Math.ceil(entries.length / BESTIARY_PAGE));
  const at = Math.max(0, Math.min(pages - 1, pageNo));
  const slice = entries.slice(at * BESTIARY_PAGE, (at + 1) * BESTIARY_PAGE);
  const mastered = entries.filter(([typeId]) => knowledgeOf(p, typeId) >= 3).length;
  const form = new ActionFormData()
    .title("§eBestiary")
    .body(
      `§7Every kind of foe you slay is written here. At 5, 15 and 40 kills of a kind you know it better: +5% damage against it each time, and the first rank tells you what veterans know.\n\n` +
        (entries.length > 0 ? `§f${entries.length}§7 kinds recorded, §f${mastered}§7 fully known.${pages > 1 ? ` Page ${at + 1} of ${pages}.` : ""}` : "§7Nothing recorded yet.")
    );
  /** @type {(() => void)[]} */
  const actions = [];
  for (const [typeId, kills] of slice) {
    const rank = knowledgeOf(p, typeId);
    const next = KNOWLEDGE[rank];
    const from = rank > 0 ? KNOWLEDGE[rank - 1] : 0;
    form.button(`${rank >= 3 ? "§6" : ""}${prettyName(typeId)}§r §8- ${kills} slain\n${next ? `${bar((kills - from) / (next - from), 12, "§2", "§7")} §8rank ${rank}/3` : "§6Fully known (+15%)"}`, foeIcon(typeId));
    actions.push(() => openFoe(player, typeId, at));
  }
  if (at + 1 < pages) {
    form.button("Next page", ICON.next);
    actions.push(() => openBestiary(player, at + 1));
  }
  if (at > 0) {
    form.button("Previous page", ICON.next);
    actions.push(() => openBestiary(player, at - 1));
  }
  form.button("Back", ICON.back);
  actions.push(() => backToPlate(player));
  chime(player, "item.book.page_turn", 1.3);
  show(form, player, (choice) => actions[choice]?.());
}

/**
 * One foe of the bestiary: how many have fallen, what the player knows and the next rank.
 * @param {import("@minecraft/server").Player} player @param {string} typeId @param {number} pageNo
 */
function openFoe(player, typeId, pageNo) {
  const p = profileOf(player);
  const kills = p.kills[typeId] ?? 0;
  const rank = knowledgeOf(p, typeId);
  const next = KNOWLEDGE[rank];
  const from = rank > 0 ? KNOWLEDGE[rank - 1] : 0;
  const form = new ActionFormData()
    .title(`§e${prettyName(typeId)}`)
    .body(
      `§7Slain: §f${kills}\n§7Knowledge: §f${rank}/3§7 (§a+${rank * 5}%§7 damage against it)` +
        (next ? `\n§7Next rank at ${next}: ${bar((kills - from) / (next - from), 16, "§a")} §7${kills}/${next}` : "\n§6You know this foe as well as anyone can.") +
        (rank >= 1 && TIPS[typeId] ? `\n\n§eWhat veterans know§r\n${TIPS[typeId]}` : TIPS[typeId] ? "\n\n§7Slay 5 to learn what veterans know of it." : "")
    )
    .button("Back", ICON.back);
  show(form, player, () => openBestiary(player, pageNo));
}

// ---- find, settings and help

/** Pages whose name (or section) holds every word of the text. @param {string} text @param {import("@minecraft/server").Player} player */
function findPages(text, player) {
  const words = text.toLowerCase().split(/\s+/).filter((w) => w.length > 0);
  if (words.length === 0) return [];
  return extraMenus.filter((page) => {
    const group = GROUPS.find((g) => g.key === page.group);
    const hay = `${plain(labelOf(page, player))} ${page.key} ${group?.name ?? ""}`.toLowerCase();
    return words.every((w) => hay.includes(w));
  });
}

/** @param {import("@minecraft/server").Player} player */
function openFind(player) {
  new ModalFormData()
    .title("§9Find a page")
    .textField("What are you looking for? (for example: forge, party, quests, race)", "forge")
    .show(player)
    .then((response) => {
      if (response.canceled || !response.formValues || !player.isValid) return openMenu(player);
      const found = findPages(String(response.formValues[0] ?? ""), player);
      if (found.length === 1) return openPage(player, found[0]);
      const form = new ActionFormData().title("§9Found").body(found.length > 0 ? `§7${found.length} pages:` : "§7No page by that name.");
      for (const page of found) {
        if (page.icon) form.button(labelOf(page, player), page.icon);
        else form.button(labelOf(page, player));
      }
      form.button("Search again", ICON.search);
      form.button("Back", ICON.back);
      show(form, player, (choice) => {
        if (choice < found.length) return openPage(player, found[choice]);
        if (choice === found.length) return openFind(player);
        openMenu(player);
      });
    })
    .catch((error) => console.warn(`[Overlord] plate search failed: ${error}`));
}

/** @param {import("@minecraft/server").Player} player */
function openSettings(player) {
  const p = profileOf(player);
  const prefs = plateOf(p);
  const form = new ActionFormData()
    .title("Settings and help")
    .body("§7How the plate looks and sounds, which pages it pins, and how the world works.")
    .button(statusButton(p), ICON.hud)
    .button(`Plate sounds: ${prefs.sound ? "§2on" : "§4off"}\n§8Page turns and chimes`, ICON.sound)
    .button(`Pinned pages (${prefs.pins.length}/${MAX_PINS})\n§8Shown on the home page`, ICON.pin)
    .button("How it works\n§8Topics, one at a time", ICON.help)
    .button("Back", ICON.back);
  show(form, player, (choice) => {
    if (choice === 0) {
      toggleStatus(player, p);
      return openSettings(player);
    }
    if (choice === 1) {
      prefs.sound = !prefs.sound;
      save(player);
      chime(player, "item.book.page_turn", 1.3);
      return openSettings(player);
    }
    if (choice === 2) return openPins(player);
    if (choice === 3) return openHelp(player);
    openMenu(player);
  });
}

/**
 * The status button's text. When another add-on owns the action bar, the status goes to the top-left corner
 * or shares the bar with it.
 * @param {Profile} p
 */
function statusButton(p) {
  const owner = actionBarOwner();
  if (owner && hudMode.title) return `Status (top-left): ${p.hud ? "§2shown" : "§4hidden"}\n§8Level, mana and XP in the corner`;
  if (owner) return p.barShare ? `Status bar: §2shared§r\n§8Give it back to ${owner}` : `Status bar: §6on the plate§r\n§8Share the bar with ${owner} (it flickers)`;
  return `Status bar: ${p.hud ? "§2shown" : "§4hidden"}\n§8Level, mana and XP above the hotbar`;
}

/** @param {import("@minecraft/server").Player} player @param {Profile} p */
function toggleStatus(player, p) {
  const owner = actionBarOwner();
  if (owner && hudMode.title) {
    p.hud = !p.hud;
    save(player);
    notify(player, p.hud ? "§7Status shown in the top-left corner" : "§7Status hidden");
    if (!p.hud) sendTitleHud(player, true);
    return;
  }
  if (owner) {
    p.barShare = !p.barShare;
    p.hud = true;
    save(player);
    notify(player, p.barShare ? `§7Status bar shown. It will flicker with ${owner}'s HUD.` : `§7Status bar given back to ${owner}. Your status is on the Adventurer's Plate.`);
    return;
  }
  p.hud = !p.hud;
  save(player);
  notify(player, p.hud ? "§7Status bar shown" : "§7Status bar hidden");
}

/** Chooses the pinned pages with a toggle per page. @param {import("@minecraft/server").Player} player */
function openPins(player) {
  const p = profileOf(player);
  const prefs = plateOf(p);
  const pages = GROUPS.flatMap((g) => pagesOf(g.key));
  const form = new ModalFormData().title(`Pin up to ${MAX_PINS} pages`);
  for (const page of pages) {
    const group = GROUPS.find((g) => g.key === page.group);
    form.toggle(`${plain(labelOf(page, player).split("\n")[0])} §8(${group?.name ?? ""})`, { defaultValue: prefs.pins.includes(page.key) });
  }
  form.submitButton("Pin");
  form
    .show(player)
    .then((response) => {
      if (response.canceled || !response.formValues || !player.isValid) return openSettings(player);
      const chosen = pages.filter((_page, i) => response.formValues?.[i] === true).map((page) => page.key);
      // keep earlier pins first, so that a fifth choice drops the newest
      const ordered = [...prefs.pins.filter((key) => chosen.includes(key)), ...chosen.filter((key) => !prefs.pins.includes(key))];
      prefs.pins = ordered.slice(0, MAX_PINS);
      save(player);
      notify(player, chosen.length > MAX_PINS ? `§7Only ${MAX_PINS} pages can be pinned; the first ${MAX_PINS} were kept` : `§7${prefs.pins.length} page${prefs.pins.length === 1 ? "" : "s"} pinned`);
      openSettings(player);
    })
    .catch((error) => console.warn(`[Overlord] plate pins failed: ${error}`));
}

/** The topics of "How it works". */
function helpTopics() {
  return [
    { name: "Levels and stats", text: `Defeating mobs gives XP. Each level grants ${POINTS_PER_LEVEL} stat points (max level ${MAX_LEVEL}).\n\n` + STAT_KEYS.map((k) => `${STATS[k].color}${STATS[k].name}§r: ${STATS[k].help}`).join("\n") + `\n\nDying costs a tenth of the XP gathered towards your next level.` },
    { name: "Classes", text: `Each class gives a lasting bonus and an active skill: sneak and use the plate to trigger it (${SKILL_COOLDOWN} s cooldown). At level ${ADVANCE_LEVEL} your class takes its advanced form (Sword Saint, High Wizard, Master Assassin, High Priest) with a stronger bonus and a faster skill.` },
    { name: "Mana", text: "Staff, ring, tome and weapon abilities cost mana, which recovers over time. Scrolls and potions cost none; Healing Potions also restore mana. Stand on a Block of Data Crystal and your mana returns three times as fast." },
    { name: "Spells", text: "Open the Grimoire to learn tier magic with Data Crystals and assign up to four spells; cast them with the Magic Wand (sneak + use switches spell), or straight from the Grimoire. Each spell grows stronger with use. Using a scroll or tome of a spell you know counts towards its mastery, and reading a tome teaches you its spell for free once your level allows. Beyond god-tier lies an unknown tier, for those at level 100 who know three god-tier spells." },
    { name: "Data Crystals", text: "Every monster you slay has a chance to drop one (one in ten, more against stronger foes); bosses carry several; the Nazarick Maid and the Dwarf smith sell them for 6 Gold Coins. Spend them in the Grimoire to learn spells." },
    { name: "Guild requests and ranks", text: "Accept a request, defeat the targets and earn Gold Coins and XP. Completed requests raise your adventurer rank from Copper to Adamantite and unlock harder requests. Some requests ask for deeds instead of kills: discovering sites, clearing camps, finishing bounties, winning a Tomb Raid, slaying elites or a world boss." },
    { name: "Daily bounty", text: "Every in-game day the guild posts one bounty for everyone. Finish bounties on consecutive days to build a streak worth up to +50%." },
    { name: "Bestiary", text: "Every 5, 15 and 40 kills of a kind of foe add 5% damage against it; the first rank also tells you what veterans know of it." },
    { name: "Titles", text: "Great deeds earn titles; wear one in front of your name from the Character section." },
    { name: "Party and companions", text: `Create a retainer and hire up to two mercenaries from the Party page. Set their stance with the Command Banner (sneak + use switches Come / Go / Stay). Their kills count as yours. Players within ${PARTY_RANGE} blocks of a kill receive half its XP and quest credit.\n\nYour retainer levels with you and mercenaries earn XP from your kills. Fighting together builds a bond with each companion that strengthens its skills, and each can be given a tactic. Hurt companions fall back, drink your healing potions and recover between fights. Hold the Command Banner to see everyone's health.` },
    { name: "The world", text: "Monsters that spawn near you take a level close to yours (more health, harder hits, more XP). The most dangerous ones only appear once someone nearby is strong enough, and from level 5 Nazarick may send a patrol after you at night.\n\nAbout one monster in twenty spawns as an elite: tougher, five levels higher, worth triple XP and carrying coins and a Data Crystal." },
    { name: "Reputation", text: "Factions remember what you do. Kill their people and they turn on you until the grudge fades." },
    { name: "Camps and travel", text: "The wilds hold camps and outposts of the factions: Kingdom, Empire, goblins, bandits, adventurers, lizardmen and Nazarick. Finding one gives XP; adventurers, guards and soldiers may tell you where the nearest lies. Cleared camps are re-manned after ten minutes. Friendly camps you have discovered can be returned to from the Travel page for 5 Gold Coins." },
    { name: "Combat", text: "Hitting a mob shows its remaining health. Agility adds a 0.4% critical chance per point (+50% damage)." },
    { name: "Runes and reinforcing", text: "A Dwarf Runesmith can inscribe one rune on a weapon: Fire (burns), Frost (slows), Storm (a second jolt) or Life (heals you). Runes are crafted from Data Crystals or bought from the runesmith. Stand near a Dwarf Runesmith and choose Reinforce weapon to raise the weapon in your hand up to +5 (6% melee damage each) for Gold Coins and adamantite." },
    { name: "Arena", text: "Speak to the Arena Master at an Imperial Arena to fight five rounds for coins and XP. At level 50 the last round is Go Gin, the Martial Lord." },
    { name: "Tomb Raid", text: "Blow a Horn of the Tomb Raid to fight five waves. The raid tier follows your level (1-19, 20-49, 50+) and pays coins, crystals and XP." },
    { name: "World bosses", text: "Some mornings a great foe appears near a strong adventurer and the whole world is told. Everyone nearby when it falls is rewarded." },
    { name: "World Items", text: "Three relics dropped by the greatest foes: Avarice and Generosity banks a tenth of your kill XP, the Depiction of Nature and Society banishes lesser monsters, and Longinus erases one foe at the cost of three of your levels." },
    { name: "Showing your plate", text: `Adventurers show their plates to one another. "Show my plate" on the plate page sends your rank, level, class and deeds to every player within ${SHOW_RANGE} blocks.` },
  ];
}

/** @param {import("@minecraft/server").Player} player */
function openHelp(player) {
  const topics = helpTopics();
  const form = new ActionFormData().title("How it works").body("§7Choose a topic.");
  for (const topic of topics) form.button(topic.name, ICON.help);
  form.button("Back", ICON.back);
  show(form, player, (choice) => {
    if (choice >= topics.length) return openSettings(player);
    openTopic(player, choice);
  });
}

/** @param {import("@minecraft/server").Player} player @param {number} at */
function openTopic(player, at) {
  const topics = helpTopics();
  const topic = topics[at];
  if (!topic) return openHelp(player);
  const form = new ActionFormData().title(topic.name).body(topic.text);
  const next = topics[at + 1];
  if (next) form.button(`Next: ${next.name}`, ICON.next);
  form.button("All topics", ICON.help);
  chime(player, "item.book.page_turn", 1.1);
  show(form, player, (choice) => {
    if (next && choice === 0) return openTopic(player, at + 1);
    openHelp(player);
  });
}

/**
 * @param {ActionFormData} form
 * @param {import("@minecraft/server").Player} player
 * @param {(choice: number) => void} onChoice
 */
function show(form, player, onChoice) {
  form
    .show(player)
    .then((response) => {
      if (response.canceled || response.selection === undefined || !player.isValid) return;
      try {
        onChoice(response.selection);
      } catch (error) {
        console.warn(`[Overlord] menu action failed: ${error}`);
      }
    })
    .catch((error) => console.warn(`[Overlord] menu failed: ${error}`));
}

// The plate's own pages, in the sections other modules add to.
registerMenu(
  (player) => {
    const p = profileOf(player);
    return `Stat points${p.points > 0 ? ` §5(${p.points} to spend)` : ""}\n§8STR ${p.str}  VIT ${p.vit}  INT ${p.int}  AGI ${p.agi}`;
  },
  openStats,
  false,
  {
    key: "stats", group: "hero", order: 10, icon: ICON.str,
    alert: (player) => {
      const p = profileOf(player);
      return p.points > 0 ? `§5${p.points} stat point${p.points === 1 ? "" : "s"} to spend` : "";
    },
  }
);
registerMenu(
  (player) => {
    const p = profileOf(player);
    return `Class: ${className(p)}\n§8${p.cls === "none" ? "Choose how you fight" : CLASSES[p.cls].skill}`;
  },
  openClasses,
  false,
  { key: "class", group: "hero", order: 20, icon: ICON.warrior, alert: (player) => (profileOf(player).cls === "none" ? "§6Choose a class" : "") }
);
registerMenu(
  (player) => {
    const p = profileOf(player);
    const quest = p.quest ? QUESTS.find((q) => q.key === p.quest?.quest) : undefined;
    return quest && p.quest ? `Guild requests\n§8${quest.title} ${p.quest.progress}/${quest.count}` : "Guild requests\n§8Take a request for coins and rank";
  },
  openQuests,
  false,
  {
    key: "quests", group: "guild", order: 10, icon: ICON.quests,
    alert: (player) => {
      const p = profileOf(player);
      const quest = p.quest ? QUESTS.find((q) => q.key === p.quest?.quest) : undefined;
      return quest && p.quest ? `§6Request: ${quest.title} ${p.quest.progress}/${quest.count}` : "§6Take a guild request";
    },
  }
);
registerMenu(
  (player) => `Bestiary (${Object.keys(profileOf(player).kills).length} kinds)\n§8Foes you know and how well`,
  (player) => openBestiary(player),
  false,
  { key: "bestiary", group: "guild", order: 30, icon: ICON.bestiary }
);


// -------------------------------------------------------------------- loops

world.afterEvents.playerSpawn.subscribe((event) => {
  const player = event.player;
  system.runTimeout(() => {
    try {
      if (!player.isValid) return;
      const p = profileOf(player);
      updateLevelTag(player);
      applyPassives(player);
      if (event.initialSpawn && !player.hasTag("overlord_plate_given")) {
        player.addTag("overlord_plate_given");
        giveItem(player, id("adventurer_plate"), 1);
        player.sendMessage("§6[Overlord] §fYou received an §eAdventurer's Plate§f. Use it to see your level, spend stat points, pick a class and take guild quests.");
      }
      if (event.initialSpawn) p.mana = Math.min(p.mana, maxMana(p));
    } catch {
      // player left before setup
    }
  }, 2 * TICKS);
});

world.afterEvents.playerLeave.subscribe((event) => {
  profiles.delete(event.playerId);
  dirty.delete(event.playerId);
  for (const perPlayer of [lastNote, titleHold, titleSent, hudNote, owedHeal]) perPlayer.delete(event.playerId);
  hudHold.delete(event.playerId);
  hudExtra.delete(event.playerId);
  regalia.delete(event.playerId);
  skillReady.delete(event.playerId);
});

world.afterEvents.worldLoad.subscribe(() => {
  try {
    const objective =
      world.scoreboard.getObjective(LEVEL_OBJECTIVE) ?? world.scoreboard.addObjective(LEVEL_OBJECTIVE, "§6Level");
    world.scoreboard.setObjectiveAtDisplaySlot(DisplaySlotId.BelowName, { objective });
  } catch (error) {
    console.warn(`[Overlord] could not set up the level display: ${error}`);
  }
});

// HUD and mana recovery, twice a second.
system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    try {
      const p = profileOf(player);
      const cap = maxMana(p);
      if (p.mana < cap) p.mana = Math.min(cap, p.mana + manaRegen(p, player.id) / 2);
      drawHud(player);
    } catch {
      // player is leaving
    }
  }
}, TICKS / 2);

// Passive effects, cleric regeneration and saving, every 4 seconds.
system.runInterval(() => {
  for (const player of world.getAllPlayers()) {
    try {
      const p = profileOf(player);
      applyPassives(player);
      if (p.cls === "cleric") {
        const health = player.getComponent("minecraft:health");
        if (health && health.currentValue > 0 && health.currentValue < health.effectiveMax) healPlayer(player, advanced(p) ? 2 : 1);
      }
      // Mana font: is the player standing on a Block of Data Crystal?
      let onFont = false;
      try {
        const below = player.dimension.getBlock({ x: Math.floor(player.location.x), y: Math.floor(player.location.y) - 1, z: Math.floor(player.location.z) });
        onFont = below?.typeId === id("data_crystal_block");
      } catch {
        // unloaded chunk
      }
      if (onFont && !fonts.has(player.id) && p.mana < maxMana(p)) notify(player, "§bThe crystal beneath you hums - your mana returns three times as fast");
      if (onFont) fonts.add(player.id);
      else fonts.delete(player.id);
      if (dirty.has(player.id) || p.mana < maxMana(p)) save(player);
    } catch {
      // player is leaving
    }
  }
}, 4 * TICKS);
