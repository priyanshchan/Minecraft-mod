#!/usr/bin/env python3
"""Static validation of the add-on: every cross-reference must resolve.

Checks JSON syntax, manifests, icons, textures, geometry/UV bounds, animations,
render controllers, loot tables, recipes, spawn rules, sounds, language keys and
the identifiers used by the gameplay script.  Exits non-zero on any error.

Usage:  python3 tools/validate.py
"""
from __future__ import annotations

import json
import re
import sys
import uuid
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BP, RP = ROOT / "behavior_pack", ROOT / "resource_pack"
NS = "overlord"

# Definitions shipped with the vanilla game that this add-on references.
VANILLA = {
    "geometry": {f"geometry.{kind}.armor.{p}" for kind in ("player", "humanoid")
                 for p in ("helmet", "chestplate", "leggings", "boots")},
    "animation": {f"animation.armor.{p}.offset" for p in ("helmet", "chestplate", "leggings", "boots")},
    "render_controller": {"controller.render.armor", "controller.render.item_default"},
    "material": {"entity_alphatest", "armor", "armor_enchanted", "entity_emissive_alpha", "entity_alphatest_glint"},
    "texture": {"textures/misc/enchanted_actor_glint", "textures/misc/enchanted_item_glint"},
    "entity": {"minecraft:small_fireball", "minecraft:player", "minecraft:lightning_bolt",
               "minecraft:arrow", "minecraft:evocation_fang", "minecraft:zombie",
               "minecraft:villager_v2"},
    "block_geometry": {"minecraft:geometry.full_block"},
    "quest_target": {"minecraft:zombie", "minecraft:skeleton", "minecraft:spider", "minecraft:creeper"},
    # verified against @minecraft/vanilla-data 1.26.60 (MinecraftBlockTypes)
    "script_block": {
        "air", "dirt", "coarse_dirt", "grass_block", "grass_path", "podzol", "sand", "red_sand", "stone", "gravel",
        "snow", "mycelium", "mud", "moss_block", "sandstone", "red_sandstone", "packed_mud", "hay_block",
        "oak_log", "oak_fence", "spruce_fence", "spruce_planks", "mangrove_log", "campfire", "soul_campfire",
        "chest", "barrel", "crafting_table", "target", "lantern", "bone_block", "stone_bricks",
        "cobblestone_wall", "white_wool", "blue_wool", "red_wool", "brown_wool", "green_wool", "black_wool",
        "furnace", "anvil", "gold_block", "blue_ice", "packed_ice", "cobblestone", "mossy_cobblestone",
        "deepslate_bricks", "iron_bars", "smooth_stone",
        "obsidian", "netherrack", "magma", "crying_obsidian", "yellow_wool", "soul_lantern",
        "oak_planks", "composter", "bell", "purple_wool", "orange_wool", "mossy_stone_bricks",
        "cracked_stone_bricks", "polished_blackstone", "acacia_log", "acacia_fence", "bookshelf",
        "chiseled_stone_bricks", "amethyst_block",
        # the Sorcerer Kingdom (v8.0), verified against @minecraft/vanilla-data
        "dark_oak_fence", "purple_carpet",
        # the districts (v8.5), verified against @minecraft/vanilla-data
        "pumpkin", "melon_block", "enchanting_table", "purple_stained_glass",
        # the new sites (v8.6), verified against @minecraft/vanilla-data
        "water", "flowering_azalea", "fern",
        # the Dwarven Royal Capital (v9.5), verified against @minecraft/vanilla-data
        "cobbled_deepslate", "polished_deepslate", "chiseled_deepslate", "deepslate_tiles", "rail", "deepslate_diamond_ore",
        "deepslate_gold_ore", "shroomlight", "smooth_basalt", "tuff", "calcite",
        # structure overhaul (v7.0), verified against @minecraft/vanilla-data
        "basalt", "blackstone", "blast_furnace", "brewing_stand", "brown_carpet", "cauldron", "chiseled_quartz_block", "coal_block",
        "dark_oak_log", "dark_oak_planks", "deepslate", "emerald_block", "glass_pane", "gray_wool", "grindstone", "lapis_block",
        "lectern", "lime_wool", "moss_carpet", "nether_brick", "oak_leaves", "oak_slab", "quartz_pillar", "raw_gold_block",
        "raw_iron_block", "red_carpet", "red_nether_brick", "scaffolding", "sea_lantern", "smithing_table", "smoker", "smooth_quartz",
        "spruce_log", "spruce_slab", "stone_brick_slab", "stone_brick_wall", "web", "white_carpet", "yellow_stained_glass",
        # Hardcore Survival (experimental): what warms a player, verified against @minecraft/vanilla-data 1.26.60
        "fire", "soul_fire", "lava", "flowing_lava", "flowing_water", "lit_furnace", "lit_blast_furnace", "lit_smoker",
        "torch", "soul_torch",
    },
    "script_entity": {"minecraft:villager_v2", "minecraft:zombie", "minecraft:lightning_bolt"},
    # verified against @minecraft/vanilla-data 1.26.60
    "item": {
        "minecraft:iron_ingot", "minecraft:diamond", "minecraft:redstone", "minecraft:glass_bottle",
        "minecraft:crying_obsidian", "minecraft:soul_sand", "minecraft:cooked_beef", "minecraft:nether_star",
        "minecraft:bone", "minecraft:book", "minecraft:obsidian", "minecraft:stone_bricks",
        "minecraft:diamond_block", "minecraft:redstone_block", "minecraft:packed_ice", "minecraft:magma",
        "minecraft:iron_block", "minecraft:wheat_seeds", "minecraft:pumpkin_seeds",
        "minecraft:melon_seeds", "minecraft:beetroot_seeds", "minecraft:wheat", "minecraft:apple",
        "minecraft:carrot", "minecraft:golden_carrot", "minecraft:blaze_rod", "minecraft:grass_block",
        # Pinison's trades and the treants' loot (v8.6), verified against @minecraft/vanilla-data
        "minecraft:oak_sapling", "minecraft:flowering_azalea", "minecraft:bone_meal",
        # the comforts of Nazarick (v8.8), verified against @minecraft/vanilla-data
        "minecraft:sugar", "minecraft:cocoa_beans", "minecraft:rabbit_foot", "minecraft:egg",
        "minecraft:paper", "minecraft:stick", "minecraft:copper_ingot", "minecraft:feather",
        "minecraft:copper_block", "minecraft:gold_block", "minecraft:glowstone",
        "minecraft:gold_ingot", "minecraft:fermented_spider_eye", "minecraft:ender_pearl",
        "minecraft:oak_log", "minecraft:moss_block", "minecraft:golden_apple",
        "minecraft:gunpowder", "minecraft:clock", "minecraft:glistering_melon_slice",
        "minecraft:amethyst_shard", "minecraft:nether_wart", "minecraft:lapis_lazuli",
        "minecraft:bone_block", "minecraft:string", "minecraft:slime_ball", "minecraft:leather",
        "minecraft:rotten_flesh", "minecraft:emerald", "minecraft:stone", "minecraft:raw_iron",
        "minecraft:cod", "minecraft:bread", "minecraft:arrow", "minecraft:red_wool", "minecraft:blue_ice",
        "minecraft:raw_gold", "minecraft:bowl",  # v10, verified against @minecraft/vanilla-data  # the Dwarven Royal Capital (v9.5), verified against @minecraft/vanilla-data
        "minecraft:coal", "minecraft:netherrack", "minecraft:quartz_block", "minecraft:blaze_powder",
        # Hardcore Survival (experimental): drinks and ingredients, verified against @minecraft/vanilla-data 1.26.60
        "minecraft:potion", "minecraft:milk_bucket", "minecraft:honey_bottle", "minecraft:melon_slice",
        "minecraft:sweet_berries", "minecraft:snowball", "minecraft:white_wool",
    },
    # verified against the vanilla sound_definitions.json (1.26.60)
    "sound": {
        "mob.wither.ambient", "mob.wither.death", "mob.wither.shoot", "mob.wither.hurt", "mob.wither.spawn",
        "mob.skeleton.hurt", "mob.skeleton.step", "mob.evocation_illager.cast_spell",
        "mob.evocation_illager.prepare_summon", "game.player.hurt", "game.player.die", "mob.zombie.step",
        "mob.spider.say", "mob.irongolem.hit", "mob.irongolem.death", "mob.irongolem.walk",
        "mob.blaze.shoot", "mob.husk.ambient", "mob.husk.hurt", "mob.husk.death", "mob.stray.ambient",
        "mob.stray.hurt", "mob.stray.death", "mob.stray.step", "mob.rabbit.idle", "mob.rabbit.hurt",
        "mob.rabbit.death", "mob.polarbear.step", "mob.ghast.fireball", "mob.endermen.portal",
        "random.explode", "random.orb", "mob.skeleton.say", "mob.skeleton.death", "mob.shulker.shoot",
        "ambient.weather.lightning.impact", "item.book.page_turn", "mob.bat.takeoff", "random.burp",
        "random.bow", "mob.evocation_illager.prepare_attack", "mob.villager.hit", "mob.villager.death",
        "mob.villager.haggle", "mob.villager.yes", "mob.villager.no", "mob.evocation_fangs.attack",
        "note.bell", "mob.irongolem.throw", "dig.grass", "random.fizz", "crossbow.shoot",
        "beacon.activate", "item.trident.riptide_1", "ambient.weather.thunder", "random.glass",
        "random.levelup", "mob.zombie.say", "mob.wither.shoot", "mob.ravager.ambient", "raid.horn",
        "mob.ravager.roar", "random.totem", "horn.call.0", "random.anvil_land", "random.anvil_use",
        "mob.enderdragon.growl", "mob.enderdragon.flap", "mob.enderdragon.hit", "mob.enderdragon.death",
        "random.drink", "bucket.fill_water",  # Hardcore Survival (experimental)
    },
    # verified against the vanilla particle definitions
    "particle": {
        "minecraft:critical_hit_emitter", "minecraft:soul_particle", "minecraft:totem_particle",
        "minecraft:knockback_roar_particle", "minecraft:heart_particle", "minecraft:blue_flame_particle",
        "minecraft:electric_spark_particle", "minecraft:villager_happy", "minecraft:basic_flame_particle",
    },
    "effect": {"slowness", "slow_falling", "instant_health", "regeneration", "strength", "resistance",
               "wither", "night_vision", "saturation", "levitation", "invisibility", "speed", "jump_boost",
               "fire_resistance", "poison", "weakness", "health_boost", "haste", "absorption",
               "mining_fatigue", "water_breathing"},  # v8.9, verified against @minecraft/vanilla-data
}

errors: list[str] = []
checks = 0


def check(cond, message):
    global checks
    checks += 1
    if not cond:
        errors.append(message)
    return bool(cond)


def load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"{path.relative_to(ROOT)}: invalid JSON ({exc})")
        return None


def walk(node, visit, path=()):
    if isinstance(node, dict):
        for k, v in node.items():
            visit(k, v, path)
            walk(v, visit, path + (k,))
    elif isinstance(node, list):
        for v in node:
            walk(v, visit, path)


def rel(p: Path):
    return str(p.relative_to(ROOT))


def png(texture_path: str):
    return RP / f"{texture_path}.png"


def duplicate_keys():
    """Keys written twice in one of the generator's dict literals: Python silently keeps only the last (v10.0.1)."""
    import ast
    found = []
    for f in sorted((ROOT / "tools" / "gen").glob("*.py")):
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Dict):
                continue
            seen = {}
            for k in node.keys:
                if isinstance(k, ast.Constant) and isinstance(k.value, str):
                    if k.value in seen:
                        found.append(f"tools/gen/{f.name}:{k.lineno}: {k.value!r} is defined twice (also at line {seen[k.value]})")
                    seen.setdefault(k.value, k.lineno)
    return found


def main():
    for problem in duplicate_keys():
        check(False, problem)

    # ------------------------------------------------------------- JSON + names
    for base in (BP, RP):
        for f in base.rglob("*"):
            if f.is_file():
                check(re.fullmatch(r"[a-z0-9_./\-]+|.*en_US\.lang", rel(f)) is not None,
                      f"{rel(f)}: file names must be lower-case without spaces")
            if f.suffix == ".json":
                load(f)

    # ---------------------------------------------------------------- manifests
    bpm, rpm = load(BP / "manifest.json"), load(RP / "manifest.json")
    uuids = []
    for name, m, kinds in (("behavior", bpm, {"data", "script"}), ("resource", rpm, {"resources"})):
        check(m["format_version"] == 2, f"{name} manifest: format_version must be 2")
        uuids.append(m["header"]["uuid"])
        check({mod["type"] for mod in m["modules"]} == kinds, f"{name} manifest: unexpected module types")
        for mod in m["modules"]:
            uuids.append(mod["uuid"])
        check(len(m["header"]["version"]) == 3 and len(m["header"]["min_engine_version"]) == 3,
              f"{name} manifest: bad version triple")
        check((BP if name == "behavior" else RP).joinpath("pack_icon.png").is_file(),
              f"{name} pack: pack_icon.png missing")
    for u in uuids:
        try:
            check(str(uuid.UUID(u)) == u, f"manifest uuid not canonical: {u}")
        except ValueError:
            check(False, f"manifest uuid invalid: {u}")
    check(len(set(uuids)) == len(uuids), "manifest uuids must all be unique")
    check(any(d.get("uuid") == rpm["header"]["uuid"] and d.get("version") == rpm["header"]["version"]
              for d in bpm["dependencies"]), "behavior pack must depend on the resource pack (uuid+version)")
    check(any(d.get("uuid") == bpm["header"]["uuid"] for d in rpm["dependencies"]),
          "resource pack must depend on the behavior pack")
    script_mod = next(mod for mod in bpm["modules"] if mod["type"] == "script")
    check((BP / script_mod["entry"]).is_file(), f"script entry missing: {script_mod['entry']}")
    check(any(d.get("module_name") == "@minecraft/server" for d in bpm["dependencies"]),
          "behavior pack must declare the @minecraft/server dependency")

    # --------------------------------------------------------------------- lang
    lang = {}
    for line in (RP / "texts/en_US.lang").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("##"):
            continue
        key, _, value = line.partition("=")
        check(key not in lang, f"en_US.lang: duplicate key {key}")
        check(value.strip() != "", f"en_US.lang: empty value for {key}")
        lang[key] = value
    for base in (BP, RP):
        check(load(base / "texts/languages.json") == ["en_US"], f"{rel(base)}/texts/languages.json")

    # ------------------------------------------------------------ texture atlases
    item_tex = load(RP / "textures/item_texture.json")["texture_data"]
    terrain_tex = load(RP / "textures/terrain_texture.json")["texture_data"]
    used_textures = set()
    for atlas, data in (("item_texture", item_tex), ("terrain_texture", terrain_tex)):
        for key, entry in data.items():
            path = entry["textures"]
            used_textures.add(path)
            if check(png(path).is_file(), f"{atlas}.json: {key} -> missing file {path}.png"):
                img = Image.open(png(path))
                # 16x16, or 32x32 for the finer weapon and armour icons
                check(img.size in ((16, 16), (32, 32)) and (atlas == "item_texture" or img.size == (16, 16)),
                      f"{path}.png: expected 16x16 (or 32x32 for an item), got {img.size}")
                check(img.convert("RGBA").getbbox() is not None, f"{path}.png: image is fully transparent")

    # -------------------------------------------------------------------- items
    items, blocks, entities = set(), set(), {}
    for f in sorted((BP / "items").glob("*.json")):
        d = load(f)["minecraft:item"]
        ident = d["description"]["identifier"]
        check(ident == f"{NS}:{f.stem}", f"{rel(f)}: identifier {ident} does not match file name")
        check(ident not in items, f"duplicate item {ident}")
        items.add(ident)
        comps = d["components"]
        icon = comps.get("minecraft:icon", {}).get("textures", {}).get("default")
        check(icon in item_tex, f"{rel(f)}: icon '{icon}' is not defined in item_texture.json")
        name_key = comps.get("minecraft:display_name", {}).get("value")
        check(name_key in lang, f"{rel(f)}: display name key '{name_key}' missing from en_US.lang")
        for entry in comps.get("minecraft:repairable", {}).get("repair_items", []):
            for it in entry["items"]:
                check(it in items or it in VANILLA["item"] or (BP / f"items/{it.split(':')[1]}.json").is_file(),
                      f"{rel(f)}: unknown repair item {it}")
        convert = comps.get("minecraft:food", {}).get("using_converts_to")
        check(convert is None or convert in VANILLA["item"] or (convert.startswith(f"{NS}:") and (BP / f"items/{convert.split(':')[1]}.json").is_file()),
              f"{rel(f)}: unknown using_converts_to {convert}")
        if "minecraft:wearable" in comps:
            piece = f.stem.rsplit("_", 1)[1]
            for suffix in ("", ".player"):
                check((RP / f"attachables/{f.stem}{suffix}.json").is_file(),
                      f"{rel(f)}: wearable has no attachable {f.stem}{suffix}.json ({piece})")

    # ------------------------------------------------------------------- blocks
    blocks_json = load(RP / "blocks.json")
    for f in sorted((BP / "blocks").glob("*.json")):
        d = load(f)["minecraft:block"]
        ident = d["description"]["identifier"]
        check(ident == f"{NS}:{f.stem}", f"{rel(f)}: identifier does not match file name")
        blocks.add(ident)
        comps = d["components"]
        check(comps.get("minecraft:geometry") in VANILLA["block_geometry"], f"{rel(f)}: unknown geometry")
        for face, inst in comps.get("minecraft:material_instances", {}).items():
            check(inst["texture"] in terrain_tex, f"{rel(f)}: texture '{inst['texture']}' not in terrain_texture.json")
        check("minecraft:material_instances" in comps, f"{rel(f)}: missing material_instances")
        check(ident in blocks_json, f"{rel(f)}: no entry in blocks.json (sound)")
        check(f"tile.{ident}.name" in lang, f"{rel(f)}: tile.{ident}.name missing from en_US.lang")
    known_items = items | blocks | VANILLA["item"]

    # ----------------------------------------------------------- RP definitions
    geometries = {}
    for f in sorted((RP / "models").rglob("*.json")):
        for g in load(f)["minecraft:geometry"]:
            desc = g["description"]
            geometries[desc["identifier"]] = g
            tw, th = desc["texture_width"], desc["texture_height"]
            names = [b["name"] for b in g["bones"]]
            check(len(names) == len(set(names)), f"{rel(f)}: duplicate bone names")
            for b in g["bones"]:
                check(b.get("parent") is None or b["parent"] in names, f"{rel(f)}: bone {b['name']} has unknown parent")
                for c in b.get("cubes", []):
                    w, h, dep = c["size"]
                    u, v = c["uv"]
                    check(0 <= u and u + 2 * (w + dep) <= tw and 0 <= v and v + dep + h <= th,
                          f"{rel(f)}: cube UV of bone {b['name']} leaves the {tw}x{th} texture")
    animations = {}
    for f in sorted((RP / "animations").glob("*.json")):
        for name, anim in load(f)["animations"].items():
            animations[name] = anim
            for bone, channels in anim.get("bones", {}).items():
                for values in channels.values():
                    for v in values if isinstance(values, list) else [values]:
                        if isinstance(v, str):
                            check(v.count("(") == v.count(")"), f"{name}: unbalanced parentheses in '{v}'")
    # every pose the scripts play by name (v11) must be defined in the resource pack
    import re as _re
    for script in sorted((BP / "scripts").glob("*.js")):
        text = script.read_text()
        names = set(_re.findall(r'"(animation\.overlord\.[a-z0-9_]+)"', text))
        names |= {f"animation.overlord.{n}" for n in _re.findall(r'\bP\("([a-z0-9_]+)"\)', text)}
        for name in sorted(names):
            check(name in animations, f"{rel(script)}: plays {name}, which is not defined")
    render_controllers = set()
    for f in sorted((RP / "render_controllers").glob("*.json")):
        render_controllers |= set(load(f)["render_controllers"])

    client = {}
    for f in sorted((RP / "entity").glob("*.json")):
        d = load(f)["minecraft:client_entity"]["description"]
        ident = d["identifier"]
        check(ident not in client, f"duplicate client entity {ident}")
        client[ident] = d
        for mat in d["materials"].values():
            check(mat in VANILLA["material"], f"{rel(f)}: unknown material {mat}")
        geo = None
        for gid in d["geometry"].values():
            check(gid in geometries, f"{rel(f)}: geometry {gid} is not defined")
            geo = geometries.get(gid)
        check(set(d["textures"]) == set(d["geometry"]), f"{rel(f)}: texture and geometry keys differ")
        for key, tex in d["textures"].items():
            used_textures.add(tex)
            geo = geometries.get(d["geometry"].get(key, ""), geo)  # each skin is checked against its own model
            if check(png(tex).is_file(), f"{rel(f)}: missing texture {tex}.png") and geo:
                size = Image.open(png(tex)).size
                want = (geo["description"]["texture_width"], geo["description"]["texture_height"])
                # The image may be a whole multiple of the size the geometry names: UVs are proportional,
                # so a finer image shows more detail on the same model.
                factor = size[0] // want[0] if want[0] else 0
                check(factor >= 1 and size == (want[0] * factor, want[1] * factor),
                      f"{rel(f)}: texture is {size}, not a whole multiple of the geometry's {want}")
        for rc in d["render_controllers"]:
            check(rc in render_controllers, f"{rel(f)}: render controller {rc} is not defined")
        # an animated bone must exist in every model the entity can use
        bones = set.intersection(*[{b["name"] for b in geometries[g]["bones"]} for g in d["geometry"].values()
                                   if g in geometries]) if geo else set()
        for short in d["scripts"]["animate"]:
            check(short in d["animations"], f"{rel(f)}: animate entry '{short}' has no animation mapping")
        for short, anim_id in d["animations"].items():
            if check(anim_id in animations, f"{rel(f)}: animation {anim_id} is not defined"):
                for bone in animations[anim_id]["bones"]:
                    check(bone in bones, f"{rel(f)}: animation {anim_id} moves bone '{bone}' missing from the model")
        egg = d.get("spawn_egg")
        if egg:
            check(egg["texture"] in item_tex, f"{rel(f)}: spawn egg texture '{egg['texture']}' not in item_texture.json")

    # ----------------------------------------------------------------- entities
    for f in sorted((BP / "entities").glob("*.json")):
        d = load(f)["minecraft:entity"]
        ident = d["description"]["identifier"]
        check(ident == f"{NS}:{f.stem}", f"{rel(f)}: identifier does not match file name")
        entities[ident] = d
    known_entities = set(entities) | VANILLA["entity"]
    check(set(entities) == set(client), f"behavior/client entity mismatch: {set(entities) ^ set(client)}")
    # v11: each companion look fights in the vocation classes.js gives it, and has a model of its own
    import re as _re
    looks_js = _re.findall(r'\{ name: "[^"]+", voc: (\d+), sex: "[mf]" \}', (BP / "scripts/classes.js").read_text())
    keeper = entities.get(f"{NS}:retainer")
    if check(len(looks_js) > 0 and keeper is not None, "classes.js looks or the retainer entity are missing"):
        vocs = _re.findall(r'^    key: "([a-z]+)", name: "[^"]+", role:', (BP / "scripts/classes.js").read_text(), _re.M)
        for n, voc in enumerate(looks_js):
            event = keeper["events"].get(f"{NS}:look_{n}", {})
            want = f"{NS}:voc_{vocs[int(voc)]}" if int(voc) < len(vocs) else "?"
            check(want in event.get("add", {}).get("component_groups", []), f"retainer look {n}: entity does not fight as {want}")
            check(f"v{n}" in client.get(f"{NS}:retainer", {}).get("geometry", {}), f"retainer look {n} has no model")
    for ident, d in entities.items():
        where = f"entities/{ident.split(':')[1]}.json"
        check(f"entity.{ident}.name" in lang, f"{where}: entity.{ident}.name missing from en_US.lang")
        if d["description"]["is_spawnable"]:
            check("spawn_egg" in client.get(ident, {}), f"{where}: spawnable entity has no spawn egg icon")
            check(f"item.spawn_egg.entity.{ident}.name" in lang, f"{where}: spawn egg name missing from en_US.lang")
        groups, events = d.get("component_groups", {}), d.get("events", {})

        def visit(key, value, path, where=where, groups=groups, events=events):
            if key == "table":
                check((BP / value).is_file(), f"{where}: loot table {value} does not exist")
            elif key == "event" and isinstance(value, str) and path and path[-1] != "events":
                check(value in events, f"{where}: event '{value}' is triggered but not defined")
            elif key == "component_groups" and isinstance(value, list):
                for g in value:
                    check(g in groups, f"{where}: component group '{g}' is not defined")
            elif key in ("def", "entity_type"):
                check(value in known_entities, f"{where}: unknown entity {value}")
            elif key in ("tame_items", "items") and isinstance(value, list):
                for it in value:
                    name = it["item"] if isinstance(it, dict) else it
                    check(name in known_items, f"{where}: unknown item {name}")

        walk(d, visit)

    # ------------------------------------------------------------- attachables
    for f in sorted((RP / "attachables").glob("*.json")):
        d = load(f)["minecraft:attachable"]["description"]
        item_ids = list(d.get("item", {d["identifier"]: ""}))
        for it in item_ids:
            check(it in items, f"{rel(f)}: attachable for unknown item {it}")
        for mat in d["materials"].values():
            check(mat in VANILLA["material"], f"{rel(f)}: unknown material {mat}")
        held = f.stem.startswith("weapon_")  # a 3D weapon (v7.7) rather than a piece of armour
        if held:
            # only an attachable named after the item replaces the flat item in the hand (v8.6.1)
            check(d["identifier"] == f"{NS}:{f.stem[len('weapon_'):]}" and "item" not in d,
                  f"{rel(f)}: a held weapon's attachable must be named after its item, or the flat item shows too")
            # and the item must be held like a tool, or the game turns the model to another angle (v10.0.1)
            item_file = BP / "items" / f"{f.stem[len('weapon_'):]}.json"
            comps = load(item_file)["minecraft:item"]["components"] if item_file.is_file() else {}
            check(comps.get("minecraft:hand_equipped") is True,
                  f"{rel(f)}: its item is not hand_equipped, so it would be held at a different angle from the other weapons")
        modeled = any("/armor3d/" in t for t in d["textures"].values())  # 3D armour on players (v8.1)
        for tex in d["textures"].values():
            used_textures.add(tex)
            check(tex in VANILLA["texture"] or png(tex).is_file(), f"{rel(f)}: missing texture {tex}.png")
            if png(tex).is_file() and not held and not modeled:
                check(Image.open(png(tex)).size in ((64, 32), (128, 64)), f"{rel(f)}: armour texture must be 64x32 or 128x64")
        for gid in d["geometry"].values():
            check(gid in VANILLA["geometry"] or gid in geometries, f"{rel(f)}: unknown geometry {gid}")
            if modeled and gid in geometries:
                g = geometries[gid]
                bones = {b["name"]: b.get("parent") for b in g["bones"]}
                worn = [n for n in bones if n.startswith("armor_")]
                check(len(worn) > 0, f"{rel(f)}: the 3D armour has no parts")
                for n in worn:
                    check(bones[n] in {"head", "body", "rightArm", "leftArm", "rightLeg", "leftLeg"}, f"{rel(f)}: {n} must hang from one of the player's bones")
                for n, parent in bones.items():
                    check(parent is None or parent in bones, f"{rel(f)}: bone {n} has an unknown parent {parent}")
                tex = d["textures"]["default"]
                if png(tex).is_file():
                    size = Image.open(png(tex)).size
                    want = (g["description"]["texture_width"], g["description"]["texture_height"])
                    check(size[0] % want[0] == 0 and size[0] // want[0] == size[1] / want[1], f"{rel(f)}: texture {size} does not fit {want}")
            if held and gid in geometries:
                g = geometries[gid]
                names = {b["name"] for b in g["bones"]}
                check({"rightArm", "rightItem", "weapon"} <= names, f"{rel(f)}: the weapon must hang from the player's rightItem bone")
                tex = d["textures"]["default"]
                if png(tex).is_file():
                    size = Image.open(png(tex)).size
                    want = (g["description"]["texture_width"], g["description"]["texture_height"])
                    check(size[0] % want[0] == 0 and size[0] // want[0] == size[1] / want[1], f"{rel(f)}: texture {size} does not fit {want}")
        for anim in d.get("animations", {}).values():
            check(anim in VANILLA["animation"] or anim in animations, f"{rel(f)}: unknown animation {anim}")
        for effect in d.get("particle_effects", {}).values():
            check((RP / "particles" / f"{effect.split(':')[1]}.json").is_file(), f"{rel(f)}: unknown particle {effect}")
        for rc in d["render_controllers"]:
            check(rc in VANILLA["render_controller"], f"{rel(f)}: unknown render controller {rc}")

    # ------------------------------------------------- recipes, loot, spawn rules
    recipe_ids = set()
    for f in sorted((BP / "recipes").glob("*.json")):
        d = load(f)
        cooked = d.get("minecraft:recipe_furnace")
        if cooked is not None:  # boiled, smelted or cooked over a campfire
            rid = cooked["description"]["identifier"]
            check(rid not in recipe_ids, f"duplicate recipe {rid}")
            recipe_ids.add(rid)
            check(cooked.get("tags") and set(cooked["tags"]) <= {"furnace", "smoker", "blast_furnace", "campfire", "soul_campfire"},
                  f"{rel(f)}: unknown cooking tags {cooked.get('tags')}")
            for it in (cooked["input"], cooked["output"]):
                check(isinstance(it, str) and it in known_items, f"{rel(f)}: unknown item {it}")
            continue
        body = d.get("minecraft:recipe_shaped") or d.get("minecraft:recipe_shapeless")
        if not check(body is not None, f"{rel(f)}: unknown recipe type"):
            continue
        rid = body["description"]["identifier"]
        check(rid not in recipe_ids, f"duplicate recipe {rid}")
        recipe_ids.add(rid)
        refs = [body["result"]["item"]] + [u["item"] for u in body.get("unlock", [])]
        if "pattern" in body:
            used = set("".join(body["pattern"])) - {" "}
            check(used == set(body["key"]), f"{rel(f)}: pattern symbols {used} do not match keys {set(body['key'])}")
            check(len({len(r) for r in body["pattern"]}) == 1, f"{rel(f)}: ragged pattern")
            refs += [v["item"] for v in body["key"].values()]
        else:
            refs += [i["item"] for i in body["ingredients"]]
        check("unlock" in body, f"{rel(f)}: missing unlock")
        for it in refs:
            check(it in known_items, f"{rel(f)}: unknown item {it}")
    for f in sorted((BP / "loot_tables").rglob("*.json")):
        for pool in load(f)["pools"]:
            for entry in pool["entries"]:
                check(entry["name"] in known_items, f"{rel(f)}: unknown item {entry['name']}")
    for f in sorted((BP / "trading").rglob("*.json")):
        for tier in load(f)["tiers"]:
            for group in tier["groups"]:
                check(0 < group["num_to_select"] <= len(group["trades"]), f"{rel(f)}: bad num_to_select")
                for trade in group["trades"]:
                    for side in trade["wants"] + trade["gives"]:
                        check(side["item"] in known_items, f"{rel(f)}: unknown item {side['item']}")
                        check(1 <= side["quantity"] <= 64, f"{rel(f)}: quantity out of range")
    for f in sorted((BP / "spawn_rules").glob("*.json")):
        ident = load(f)["minecraft:spawn_rules"]["description"]["identifier"]
        check(ident in entities and entities[ident]["description"]["is_spawnable"],
              f"{rel(f)}: spawn rule for unknown entity {ident}")

    # ------------------------------------------------------------------- sounds
    for ident, entry in load(RP / "sounds.json")["entity_sounds"]["entities"].items():
        check(ident in entities, f"sounds.json: unknown entity {ident}")
        for event, sound in entry["events"].items():
            check(sound in VANILLA["sound"], f"sounds.json: {ident}.{event} uses unknown sound {sound}")

    # ------------------------------------------------------------------- script
    script_dir = (BP / script_mod["entry"]).parent
    script_files = sorted(script_dir.glob("*.js"))
    script = "\n".join(f.read_text(encoding="utf-8") for f in script_files)
    declared_modules = {d["module_name"] for d in bpm["dependencies"] if "module_name" in d}
    for f in script_files:
        for module in re.findall(r'from "([^"]+)"', f.read_text(encoding="utf-8")):
            if module.startswith("."):
                check((f.parent / module).is_file(), f"{rel(f)}: import {module} does not exist")
            else:
                check(module in declared_modules, f"{rel(f)}: module {module} is not declared in the manifest")
    for target in re.findall(r'target: "(minecraft:[a-z_]+)"', script):
        check(target in VANILLA["quest_target"], f"scripts: unknown quest target {target}")
    for name in sorted(set(re.findall(r'\bid\("([a-z0-9_]+)"\)', script))):
        ident = f"{NS}:{name}"
        events = {e for d in entities.values() for e in d.get("events", {})}
        check(ident in items or ident in entities or ident in events or ident in blocks or name in ("elite_foes", "world_bosses"),
              f"scripts: unknown identifier {ident}")
    for name in sorted(set(re.findall(r'\bmc\("([a-z_]+)"\)', script))):
        check(name in VANILLA["script_block"] or f"minecraft:{name}" in VANILLA["item"],
              f"scripts: unverified vanilla block or item minecraft:{name}")
    for armor_set in re.findall(r'wearsFullSet\(gear, "([a-z_]+)"\)', script):
        for piece in ("helmet", "chestplate", "leggings", "boots"):
            check(f"{NS}:{armor_set}_{piece}" in items, f"main.js: unknown armour piece {armor_set}_{piece}")
    for ident in re.findall(r'const [A-Z]+ = "(minecraft:[a-z_0-9]+)";', script):
        check(ident in VANILLA["script_entity"] or ident in VANILLA["particle"], f"scripts: unknown vanilla id {ident}")
    for ident in re.findall(r'spawnEntity\("([^"]+)"', script):
        check(ident in known_entities, f"main.js: unknown entity {ident}")
    for sound in re.findall(r'playSound\([^,]+,\s*"([^"]+)"', script):
        check(sound in VANILLA["sound"], f"main.js: unknown sound {sound}")
    for p in re.findall(r'const [A-Z]+ = "(minecraft:[a-z_]+)";', script):
        check(p in VANILLA["particle"], f"scripts: unknown particle {p}")
    for sound in re.findall(r'"((?:random|mob|ambient|item|beacon)\.[a-z_.0-9]+)"', script):
        check(sound in VANILLA["sound"], f"scripts: unknown sound {sound}")
    for p in re.findall(r'particle\([^,]+,\s*"([^"]+)"', script):
        check(p in VANILLA["particle"], f"main.js: unknown particle {p}")
    for effect in re.findall(r'addEffect\("([^"]+)"', script):
        check(effect in VANILLA["effect"], f"main.js: unknown effect {effect}")
    for category in set(re.findall(r'"(overlord_[a-z]+)",\s*\d', script)) - {"overlord_sigil"}:
        declared = {load(f)["minecraft:item"]["components"].get("minecraft:cooldown", {}).get("category")
                    for f in (BP / "items").glob("*.json")}
        check(category in declared, f"main.js: cooldown category {category} is not declared by any item")

    # ------------------------------------------------- weapons and armour (arms.js)
    arms = (BP / "scripts/arms.js").read_text()
    weapon_keys = re.findall(r'^  ([a-z_]+): \{ kind: "([a-z]+)", element: "([a-z]+)"', arms, re.M)
    check(len(weapon_keys) >= 30, "arms.js: weapon table not found")
    for key, kind, element in weapon_keys:
        check(f"{NS}:{key}" in items, f"arms.js: unknown weapon {key}")
        check(element in ("fire", "ice", "lightning", "holy", "dark", "arcane", "acid", "none"), f"arms.js: {key} has unknown element {element}")
    hand_weapons = {f.stem for f in (BP / "items").glob("*.json") if load(f)["minecraft:item"]["components"].get("minecraft:hand_equipped")}
    not_melee = {"magic_wand", "command_banner", "bow_of_houyi"}  # a casting focus, a banner and a bow
    for key, _kind, _element in weapon_keys:  # v7.7: every weapon is held as a 3D model
        check((RP / f"attachables/weapon_{key}.json").is_file(), f"weapon {key} has no 3D attachable")
    for key in hand_weapons - {k for k, _, _ in weapon_keys} - not_melee:
        check(False, f"arms.js: weapon {key} has no kind or element")
    art_block = arms[arms.index("export const NEW_ARTS"):arms.index("};", arms.index("export const NEW_ARTS"))]
    for key, category in re.findall(r'([a-z_]+): \["([a-z_]+)", \d+\]', art_block):
        comps = load(BP / f"items/{key}.json")["minecraft:item"]["components"] if (BP / f"items/{key}.json").is_file() else {}
        check(comps.get("minecraft:cooldown", {}).get("category") == category, f"arms.js: {key} art needs cooldown category {category}")
    set_block = arms[arms.index("export const SETS"):arms.index("};", arms.index("export const SETS"))]
    for key in re.findall(r'^  ([a-z_]+): \{ name:', set_block, re.M):
        for piece in ("helmet", "chestplate", "leggings", "boots"):
            check(f"{NS}:{key}_{piece}" in items, f"arms.js: set {key} has no {piece}")

    # ------------------------------------------------- boss fights and gear (bosses.js, gear.js)
    boss_src = (BP / "scripts/bosses.js").read_text()
    table = boss_src[boss_src.index("export const BOSSES"):boss_src.index("export const PHASES")]
    boss_keys = re.findall(r'^  ([a-z_]+): \{\s*name:', table, re.M)
    check(len(boss_keys) >= 18, "bosses.js: boss table not found")
    for key in boss_keys:
        check(f"{NS}:{key}" in known_entities, f"bosses.js: unknown boss {key}")
    for ally in re.findall(r'id\("([a-z_]+)"\)', table):
        check(f"{NS}:{ally}" in known_entities, f"bosses.js: unknown ally {ally}")
    gear_src = (BP / "scripts/gear.js").read_text()
    gem_block = gear_src[gear_src.index("export const GEMS"):gear_src.index("};", gear_src.index("export const GEMS"))]
    for gem in re.findall(r'^  ([a-z]+): \{ name:', gem_block, re.M):
        check(f"{NS}:gem_{gem}" in items, f"gear.js: no item for gem {gem}")
    check(f"{NS}:refining_stone" in items, "gear.js: no Refining Stone item")

    # ------------------------------------------------- the Great Tomb (dungeon.js)
    tomb_src = (BP / "scripts/dungeon.js").read_text()
    own_blocks = {f"{NS}:{f.stem}" for f in (BP / "blocks").glob("*.json")}
    for name in set(re.findall(r'id\("([a-z_]+)"\)', tomb_src)):
        check(f"{NS}:{name}" in known_entities or f"{NS}:{name}" in items or f"{NS}:{name}" in own_blocks,
              f"dungeon.js: unknown id {name}")

    # ------------------------------------------------- particles and player poses
    own_particles = set()
    for f in sorted((RP / "particles").glob("*.json")):
        d = load(f)["particle_effect"]
        ident = d["description"]["identifier"]
        check(ident == f"{NS}:{f.stem}", f"{rel(f)}: identifier does not match file name")
        own_particles.add(ident)
        params = d["description"]["basic_render_parameters"]
        check(params["material"] in {"particles_blend", "particles_alpha", "particles_add"}, f"{rel(f)}: unknown material")
        tex = params["texture"]
        used_textures.add(tex)
        if check(png(tex).is_file(), f"{rel(f)}: missing texture {tex}.png"):
            uv = d["components"]["minecraft:particle_appearance_billboard"]["uv"]
            size = Image.open(png(tex)).size
            check(size == (uv["texture_width"], uv["texture_height"]), f"{rel(f)}: texture is {size}, uv expects otherwise")
        text = json.dumps(d)
        check(text.count("(") == text.count(")"), f"{rel(f)}: unbalanced parentheses in an expression")
        for var in set(re.findall(r"variable\.([a-z_]+)", text)):
            # set by the script (color, scale, height, length, direction) or built in to every particle
            check(var in {"color", "scale", "height", "length", "direction", "particle_age", "particle_lifetime",
                          "particle_random_"}, f"{rel(f)}: unexpected variable.{var}")
        billboard = d["components"]["minecraft:particle_appearance_billboard"]
        check(billboard["facing_camera_mode"] in {
            "rotate_xyz", "rotate_y", "lookat_xyz", "lookat_y", "lookat_direction", "direction_x", "direction_y",
            "direction_z", "emitter_transform_xy", "emitter_transform_xz", "emitter_transform_yz"},
            f"{rel(f)}: unknown facing mode")
        book = billboard["uv"].get("flipbook")
        if book and png(tex).is_file():
            width = Image.open(png(tex)).size[0]
            check(book["base_UV"][0] + book["step_UV"][0] * (book["max_frame"] - 1) + book["size_UV"][0] <= width,
                  f"{rel(f)}: flipbook runs past the edge of its texture")
        shapes = [c for c in d["components"] if c.startswith("minecraft:emitter_shape_")]
        check(len(shapes) == 1, f"{rel(f)}: needs exactly one emitter shape, has {shapes}")
        speed = d["components"].get("minecraft:particle_initial_speed", 0.0)
        check(speed in (0, 0.0) or "minecraft:particle_motion_dynamic" in d["components"],
              f"{rel(f)}: has a starting speed but no motion component, so it would not move")
        rates = [c for c in d["components"] if c.startswith("minecraft:emitter_rate_")]
        check(len(rates) == 1, f"{rel(f)}: needs exactly one emitter rate, has {rates}")
    for ident in set(re.findall(r'"(overlord:[a-z_]+)"', script)) & {f"{NS}:{p.stem}" for p in (RP / "particles").glob("*.json")} | \
            set(re.findall(r'(?:emit|adorn)\([^,]+, "([a-z_]+)"', script)) | \
            {name for line in re.findall(r'const (?:ACCENT|RISING|TRAIL) = \{([^}]*)\}', script)
             for name in re.findall(r'[:\[] ?"([a-z_]+)"', line)}:
        name = ident.split(":")[-1]
        check(f"{NS}:{name}" in own_particles, f"scripts: unknown particle {ident}")
    player_bones = {"head", "body", "rightArm", "leftArm", "rightLeg", "leftLeg"}
    # v11.5: the weapon motions (motions.js plays them by name from motiondata.js) must all be defined, and move only
    # the player's bones - with the root (crouches, lunges) and the right hand's item bone (the wrist)
    motion_data = (BP / "scripts/motiondata.js").read_text() if (BP / "scripts/motiondata.js").exists() else ""
    motion_names = set(re.findall(r'^  "([a-z0-9_]+)": \[', motion_data, re.M))
    check(len(motion_names) > 0, "scripts: motiondata.js lists no motions")
    for name in sorted(motion_names):
        anim_id = f"animation.overlord.motion.{name}"
        if check(anim_id in animations, f"motiondata.js: motion {name} is not defined"):
            check(set(animations[anim_id]["bones"]) <= player_bones | {"root", "rightItem"},
                  f"{anim_id}: uses bones the player model does not have")
    for name in set(re.findall(r'"([a-z0-9_]+)"', motion_data.split("export const KIND_MOVES", 1)[-1])):
        if name not in {"combo", "finisher", "art", "awaken", "parry", "draw"} and not re.fullmatch(r"[a-z_]+", name) is None:
            if name in motion_names or name in {"blade", "greatsword", "heavy", "dagger", "polearm", "fist", "staff", "whip"}:
                continue
            check(re.search(rf'^  {name}: \{{ kind:', script, re.M) is not None, f"motiondata.js: {name} is no motion, kind or weapon")
    for anim_id in set(re.findall(r'"(animation\.overlord\.[a-z_]+)"', script)):
        if check(anim_id in animations, f"scripts: animation {anim_id} is not defined"):
            anim = animations[anim_id]
            # the party's own poses (v11) may also move the companions' "root" - except the high five, which the
            # player shares
            allowed = player_bones | ({"root"} if anim_id.startswith("animation.overlord.party_") and not anim_id.endswith("highfive") else set())
            check(set(anim["bones"]) <= allowed, f"{anim_id}: uses bones the player model does not have")
            for bone, channels in anim.get("bones", {}).items():
                for frames in channels.values():
                    times = [float(t) for t in frames]
                    check(times == sorted(times) and times[-1] <= anim["animation_length"] + 1e-6,
                          f"{anim_id}: keyframes of {bone} are out of order or past the end")

    # ---------------------------------------------------------- orphan textures
    for f in sorted((RP / "textures").rglob("*.png")):
        tex = str(f.relative_to(RP).with_suffix("")).replace("\\", "/")
        check(tex in used_textures, f"{rel(f)}: texture is never referenced")

    if errors:
        print(f"FAILED - {len(errors)} problem(s) in {checks} checks:")
        for e in errors:
            print("  -", e)
        return 1
    print(f"OK - {checks} checks passed "
          f"({len(items)} items, {len(blocks)} blocks, {len(entities)} entities, {len(recipe_ids)} recipes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
