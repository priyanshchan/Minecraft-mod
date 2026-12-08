"""v11.4: the legendary arms - god-tier and of the unknown tier - each modelled and drawn in a module of its own.

A weapon module exports WEAPONS = {key: fn} (fn() -> an unfinished weapons3d.Weapon) and ICONS = {key: fn} (fn() -> a
16x16 image). An armour module exports SET_KEY, build() -> {piece: armour3d.Piece}, ICONS for its four pieces and
PALETTE (plate, light, dark, glow) for the flat armour layer worn by mobs and armour stands.
"""
from __future__ import annotations

import importlib

WEAPON_MODULES = ("legend_weapons_god", "legend_weapons_god2", "legend_weapons_god3", "legend_weapons_god4", "legend_weapons_god5",
                  "legend_weapons_unknown", "legend_weapons_unknown2", "legend_weapons_unknown3",
                  "weapons_common2", "weapons_legendary",  # v11.8: common and legendary arms, modelled the same way
                  "weapons_common3", "weapons_common4", "weapons_legendary2", "weapons_legendary3",  # v11.9: ten more
                  "weapons_common5", "weapons_legendary4")  # v11.10
ARMOUR_MODULES = ("legend_armour_dragon_emperor", "legend_armour_frost_sovereign",
                  "legend_armour_world_end", "legend_armour_forty_one")


def _load(names):
    return [importlib.import_module(name) for name in names]


def weapons():
    """{key: fn} for every legendary weapon."""
    out = {}
    for module in _load(WEAPON_MODULES):
        out.update(module.WEAPONS)
    return out


def armour_sets():
    """The legendary armour modules."""
    return _load(ARMOUR_MODULES)


def icons():
    """{key: 16x16 image} for every legendary weapon and armour piece."""
    out = {}
    for module in _load(WEAPON_MODULES + ARMOUR_MODULES):
        out.update({key: fn() for key, fn in module.ICONS.items()})
    return out
