// Overlord: Tomb of Nazarick - the Demon God of the Withered Crown and his heralds (v11.4).
//
// Two heralds of a demon god sealed away two hundred years ago now walk the world as world bosses for adventurers
// of level 50 and more (director.js): Kharzul, the Ruin Herald, and Nyxara, the Sorrow Herald. Each carries a Mark.
// The two Marks and a Nether Star make the Seal of the Withered Crown; breaking it (using it) under the open sky at
// level 60 or more calls up Vor'ghast, the Demon God himself, after a short rite. He fights in phases like every
// boss (bosses.js) and pays out as a world boss when he falls.
import { world, system } from "@minecraft/server";
import { notify, profileOf } from "./rpg.js";
import { countItem, takeItem } from "./spells.js";
import * as fx from "./vfx.js";

const NS = "overlord";
const id = (/** @type {string} */ name) => `${NS}:${name}`;
const TICKS = 20;

/** @typedef {import("@minecraft/server").Player} Player */

export const SEAL = id("withered_seal");
export const DEMON_GOD = id("vorghast");
export const HERALDS = [id("kharzul"), id("nyxara")];
export const SEAL_LEVEL = 60;
export const RITE = 5; // seconds from breaking the seal to the Demon God's rising

/** player id -> tick their rite ends */
const rites = new Map();

/** Whether the Demon God already walks near a player. @param {Player} player */
function awake(player) {
  try {
    return player.dimension.getEntities({ type: DEMON_GOD, location: player.location, maxDistance: 128 }).some((e) => e.typeId === DEMON_GOD);
  } catch {
    return false;
  }
}

/**
 * Breaks the Seal of the Withered Crown: after a five-second rite the Demon God rises ten blocks before the player.
 * Returns whether the rite began.
 * @param {Player} player
 */
export function breakSeal(player) {
  if (player.dimension.id !== "minecraft:overworld" && player.dimension.id !== "overworld") {
    notify(player, "§7The seal can only be broken under the open sky of the overworld");
    return false;
  }
  if (profileOf(player).level < SEAL_LEVEL) {
    notify(player, `§7The seal will not yield to you (level ${SEAL_LEVEL})`);
    return false;
  }
  if ((rites.get(player.id) ?? 0) > system.currentTick) return false;
  if (awake(player)) {
    notify(player, "§cVor'ghast already walks here");
    return false;
  }
  if (countItem(player, SEAL) < 1) return false;
  takeItem(player, SEAL, 1);
  const d = player.dimension;
  let view = { x: 0, y: 0, z: 1 };
  try {
    view = player.getViewDirection();
  } catch {
    // facing nowhere in particular
  }
  const length = Math.hypot(view.x, view.z) || 1;
  const x = player.location.x + (view.x / length) * 10;
  const z = player.location.z + (view.z / length) * 10;
  let y = player.location.y;
  try {
    const ground = d.getTopmostBlock({ x, z });
    if (ground) y = ground.location.y + 1;
  } catch {
    // keep the player's height
  }
  const at = { x, y, z };
  rites.set(player.id, system.currentTick + (RITE + 2) * TICKS);
  try {
    world.sendMessage(`§4[Demon God] §e${player.name}§f breaks the Seal of the Withered Crown. Something ancient stirs...`);
  } catch {
    // no chat
  }
  for (let s = 0; s < RITE; s++) {
    system.runTimeout(() => {
      try {
        fx.ring(d, at, s % 2 ? "dark" : "fire", 2 + s * 1.6);
        fx.pillar(d, at, "dark", 6 + s * 2, 1.6);
        fx.shake(d, at, 32, 0.2 + s * 0.1, 0.8);
        for (const p of d.getPlayers({ location: at, maxDistance: 64 })) {
          try {
            p.onScreenDisplay.setTitle(`§4${RITE - s}`, { subtitle: "§7The seal is breaking", fadeInDuration: 0, stayDuration: 16, fadeOutDuration: 4 });
          } catch {
            // the player left
          }
        }
      } catch {
        // the place unloaded
      }
    }, s * TICKS);
  }
  system.runTimeout(() => {
    try {
      const god = d.spawnEntity(DEMON_GOD, at);
      god.addTag("overlord_worldboss"); // pays out as a world boss (director.js)
      fx.dome(d, at, "fire");
      fx.dome(d, at, "dark");
      fx.shake(d, at, 64, 1.6, 1.4);
      for (const p of d.getPlayers({ location: at, maxDistance: 64 })) {
        try {
          p.onScreenDisplay.setTitle("§4§lVor'ghast", { subtitle: "§cThe Demon God of the Withered Crown has risen", fadeInDuration: 4, stayDuration: 50, fadeOutDuration: 20 });
        } catch {
          // the player left
        }
      }
      world.sendMessage("§4[Demon God] §cVor'ghast, the Demon God of the Withered Crown, has risen!");
    } catch (error) {
      console.warn(`[Overlord] the Demon God could not rise: ${error}`);
    }
  }, RITE * TICKS);
  return true;
}

world.afterEvents.itemUse.subscribe((event) => {
  try {
    if (event.itemStack?.typeId === SEAL) breakSeal(event.source);
  } catch {
    // the player left
  }
});

// A herald's fall: those near are told what its Mark is for.
world.afterEvents.entityDie.subscribe((event) => {
  try {
    const dead = event.deadEntity;
    if (!HERALDS.includes(dead.typeId)) return;
    const mark = dead.typeId === id("kharzul") ? "Mark of Ruin" : "Mark of Sorrow";
    for (const p of dead.dimension.getPlayers({ location: dead.location, maxDistance: 64 })) {
      p.sendMessage(`§6[Herald] §fThe herald falls and its §d${mark}§f remains. Bring both Marks and a Nether Star together to forge the §4Seal of the Withered Crown§f - and break it at level ${SEAL_LEVEL} to face the Demon God.`);
    }
  } catch {
    // already unloaded
  }
});

world.afterEvents.playerLeave.subscribe((event) => rites.delete(event.playerId));
