"""v11.4: bosses modelled in modules of their own. Each module exports KEY and build() -> an unpacked Model named KEY."""
from __future__ import annotations

import importlib

BOSS_MODULES = ("boss_kharzul", "boss_nyxara")  # boss_vorghast: his own model is still being made


def _maker(name):
    def make():
        return importlib.import_module(name).build()
    make.__name__ = name.removeprefix("boss_")
    return make


MODELS = [_maker(name) for name in BOSS_MODULES]
