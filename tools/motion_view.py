#!/usr/bin/env python3
"""Draws motions of the universal weapon animation system (tools/gen/motions.py) as filmstrips: the player with a
weapon in hand at moments through the motion, seen from the side and from the front, and the first-person arm.
The frame where the blow lands (the motion's `impact`) is outlined in red.

Usage:
  python3 tools/motion_view.py <motion> [weapon_key] [out.png]          one motion
  python3 tools/motion_view.py --moveset <kind|weapon_key> [out.png]     every motion of a moveset, one strip each
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "gen"))
sys.path.insert(0, str(ROOT / "tools"))

import weapon_view as wv  # noqa: E402
import motions as mo  # noqa: E402

# The player with a root bone, so crouches and lunges move the whole figure.
_PLAYER = {"root": (None, (0, 0, 0), [])}
for _name, (_parent, _pivot, _cubes) in wv.PLAYER.items():
    _PLAYER[_name] = (_parent or "root", _pivot, _cubes)
wv.PLAYER = _PLAYER

KIND_SAMPLE = {"blade": "takemikazuchi", "greatsword": "world_breaker", "heavy": "giants_maul", "dagger": "fang_dagger",
               "polearm": "spuit_lance", "fist": "iron_gauntlets", "staff": "eight_elements_staff", "whip": "aura_whip"}
_cache = {}


def weapon(key):
    """(model, kind) of a weapon, finished."""
    if key not in _cache:
        import weapons3d
        import legend
        makers = {**weapons3d.ALL, **legend.weapons()}
        w = makers[key]()
        w.finish()
        _cache[key] = (w.model, w.kind)
    return _cache[key]


def _combine(base, extra, scale=1.0):
    out = dict(base)
    for bone, (rot, pos) in extra.items():
        r0, p0 = out.get(bone, ((0, 0, 0), (0, 0, 0)))
        out[bone] = (tuple(a + b * scale for a, b in zip(r0, rot)), tuple(a + b * scale for a, b in zip(p0, pos)))
    return out


def third(model, hold, anim, yaw, size=(230, 300), scale=5.2):
    canvas = wv.Canvas(*size)
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(10)), math.sin(math.radians(10))
    cam = np.array([[1, 0, 0], [0, cp, sp], [0, -sp, cp]]) @ np.array([[cy, 0, -sy], [0, 1, 0], [sy, 0, cy]])

    def project(pts):
        q = pts @ cam.T
        return np.stack([q[:, 0] * scale + size[0] / 2, size[1] - 70 - q[:, 1] * scale], axis=1), q[:, 2]
    wv.draw(canvas, project, model, hold, _combine(wv.THIRD_PERSON_ARM, anim))
    return canvas.image()


def first(model, hold, anim, fp, size=(230, 150)):
    canvas = wv.Canvas(*size, bg=(118, 168, 220))
    eye = np.array([0.0, 24.0, 0.0])
    f = (size[1] / 2) / math.tan(math.radians(35))

    def project(pts):
        q = pts - eye
        if np.any(q[:, 2] < 0.5):
            return None, None
        return np.stack([size[0] / 2 + q[:, 0] / q[:, 2] * f, size[1] / 2 - q[:, 1] / q[:, 2] * f], axis=1), q[:, 2]
    arm_only = {b: v for b, v in anim.items() if b in ("rightArm", "rightItem", "body")}
    wv.draw(canvas, project, model, hold, _combine(wv.FIRST_PERSON_ARM, arm_only, fp), show_body=False)
    return canvas.image()


def strip(motion, key, frames=8):
    model, kind = weapon(key)
    tp, fp_hold = __import__("weapons3d").HOLDS[kind]
    times = sorted(set([round(motion.length * i / (frames - 1), 3) for i in range(frames)] + [round(motion.impact, 3)]))
    cols = []
    for t in times:
        anim = motion.sample(t)
        side = third(model, {"weapon": tp}, anim, -70)
        front = third(model, {"weapon": tp}, anim, 25)
        fpv = first(model, {"weapon": fp_hold}, motion.sample(t, "fp"), motion.fp)
        col = Image.new("RGB", (230, 300 + 300 + 150 + 18), (20, 20, 26))
        col.paste(side, (0, 18))
        col.paste(front, (0, 318))
        col.paste(fpv, (0, 618))
        d = ImageDraw.Draw(col)
        d.text((4, 3), f"t={t:.2f}" + ("  IMPACT" if abs(t - motion.impact) < 1e-6 else ""), fill=(255, 210, 90))
        if abs(t - motion.impact) < 1e-6:
            d.rectangle([0, 0, 229, col.height - 1], outline=(230, 40, 40), width=3)
        cols.append(col)
    head = 22
    out = Image.new("RGB", (230 * len(cols), cols[0].height + head), (12, 12, 16))
    ImageDraw.Draw(out).text((6, 5), f"{motion.name}  ({motion.length:.2f}s, impact {motion.impact:.2f}s, fp {motion.fp})"
                             f"  with {key}  -  {motion.note}", fill=(255, 255, 255))
    for i, c in enumerate(cols):
        out.paste(c, (i * 230, head))
    return out


def moveset_sheet(owner, key=None):
    motions, kinds, weapons = mo._load()  # previews work while sets are still being written
    mo.bind(motions, kinds, weapons, mo.arms_kinds(ROOT))  # each motion turns the wrist from its kind's carry
    moves = dict(kinds.get(owner, {}))
    if owner not in mo.KINDS:
        kind = weapon(owner)[1]
        moves = {**kinds.get(kind, {}), **weapons.get(owner, {})}
        key = key or owner
    key = key or KIND_SAMPLE[owner]
    names = []
    for phase in mo.PHASES:
        v = moves.get(phase)
        for n in ([v] if isinstance(v, str) else (v or [])):
            names.append(n)
    strips = [strip(motions[n], key) for n in names]
    out = Image.new("RGB", (max(s.width for s in strips), sum(s.height for s in strips)), (12, 12, 16))
    y = 0
    for s in strips:
        out.paste(s, (0, y))
        y += s.height
    return out


def main(argv):
    if argv and argv[0] == "--moveset":
        owner = argv[1]
        out = Path(argv[2] if len(argv) > 2 else f"moveset_{owner}.png")
        moveset_sheet(owner).save(out)
    else:
        motions, _k, _w = mo._load()
        mo.bind(motions, _k, _w, mo.arms_kinds(ROOT))
        m = motions[argv[0]]
        key = argv[1] if len(argv) > 1 else "takemikazuchi"
        out = Path(argv[2] if len(argv) > 2 else f"motion_{m.name}.png")
        strip(m, key).save(out)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1:])
