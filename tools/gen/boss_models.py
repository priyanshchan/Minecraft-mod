"""v11.4: bosses modelled in modules of their own. Each module exports KEY and build() -> an unpacked Model named KEY."""
from __future__ import annotations

import importlib

BOSS_MODULES = ("boss_vorghast", "boss_kharzul", "boss_nyxara", "boss_garmr", "boss_grakhul", "boss_ixtapha", "boss_frostmane",
                # v11.11: Ainz and the Floor Guardians rebuilt in far more detail (they replace their old models)
                "boss_ainz", "boss_albedo", "boss_shalltear", "boss_cocytus", "boss_demiurge", "boss_aura", "boss_mare",
                "boss_pandoras_actor",
                # v11.12: the older bosses rebuilt in far more detail (they replace their old models)
                "boss_sebas", "boss_zesshi", "boss_zero", "boss_rubedo", "boss_decem", "boss_dominion_authority",
                "boss_jaldabaoth", "boss_evil_lord_wrath", "boss_evil_lord_envy", "boss_evil_lord_greed", "boss_brain_eater",
                "boss_dark_young", "boss_gargantua", "boss_rune_golem", "boss_go_gin", "boss_buser", "boss_quagoa_warlord",
                "boss_zytl_qae")


def _fit_bounds(m):
    """Widens a model's visible bounds to hold all of it (long weapons, wings and tails), so it is never culled early."""
    reach, top = 0.0, 0.0
    for bone in m.bones:
        for c in bone.cubes:
            (x, y, z), (w, h, d) = c.origin, c.size
            reach = max(reach, abs(x), abs(x + w), abs(z), abs(z + d))
            top = max(top, y + h)
    w0, h0, off = m.bounds
    width = max(w0, 2 * reach / 16 + 0.5)
    height = max(h0, top / 16 + 0.5)
    m.bounds = (round(width, 2), round(height, 2), round(max(off, height / 2), 2))
    return m


def _maker(name):
    def make():
        return _fit_bounds(importlib.import_module(name).build())
    make.__name__ = name.removeprefix("boss_")
    return make


MODELS = [_maker(name) for name in BOSS_MODULES]
