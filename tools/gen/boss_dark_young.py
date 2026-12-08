"""v11.12 older boss, rebuilt: the Dark Young - a towering black mass on goat's hooves (all art is original).

Built on the same frame as `monsters.quadruped(..., kind="goat")` (the same bones, parents and pivots: root, body, head,
the four legs leg0-leg3 and the tail), so its animations (walk, idle, attack, tail) and the boss moves drive it.

A vast barrel of a body in black bark-like hide, split and ridged, with fissures that leak green light, a heaped hump at
the shoulders and a swollen belly; many mouths gape across it, flanks, belly, chest, hump and rump, each lipped and
toothed with a glowing green throat. A crown of long tapering tentacles writhes up from the hump and curls over, more
sweep down the flanks to the ground, and ropey tendrils hang from the belly and chin, their tips glowing. The legs are a
goat's: a heavy thigh, a bent hock, a thin cannon and cloven hooves with dewclaws. The head is a goat's too, long in
the muzzle with a lolling glowing maw, six green eyes, ragged ears and a great pair of ridged horns curling forward.
"""
from __future__ import annotations

import math
import random

import numpy as np

import companions
from modelkit import Model, shade, mix
from companions import paint, toon, toon_metal, pixel_shade, hollow, sides, _rot

KEY = "dark_young"

BLACK = "#0c0b10"      # the old body colour
BLACK_L = "#1f1c28"    # the old tentacle colour
BARK = "#2a2433"
BARK_L = "#3a3346"
PURPLE = "#2a0a2a"     # the old maw colour
LIP = "#4a2a5a"
GLOW = "#7dff4a"       # glowing green maws and eyes
GLOW_L = "#d8ffb0"
GLOW_D = "#2a8a1a"
TOOTH = "#cfd6c0"
HOOF = "#07060a"
CLEAR = (0, 0, 0, 0)


def _r():
    return companions.R


# ------------------------------------------------------------------------------------------ geometry helpers
def ang(v):
    x, y, z = v
    return (math.degrees(math.atan2(-z, math.hypot(x, y))), 0, math.degrees(math.atan2(x, y)))


def beam(bone, start, v, length, w=1, d=1, inflate=0.0):
    """A box growing from `start` along the direction `v`; returns it and its far end."""
    v = np.array(v, float)
    v = v / np.linalg.norm(v)
    x, y, z = start
    rot = ang(v)
    c = bone.cube((x - w / 2, y, z - d / 2), (w, length, d), inflate, rot, (x, y, z))
    return c, np.array(start, float) + v * (length - 0.25)


# ------------------------------------------------------------------------------------------ materials
def hide(c, color=BLACK, seed=0, cracks=True):
    """Bark-like hide: black, ridged in long dark and lighter streaks, split by fissures that leak green light."""
    toon(c, color)
    rnd = random.Random(seed * 29 + int(c.origin[0] * 7 + c.origin[1] * 5 + c.origin[2] * 3))
    for f in sides(c) + [c.top]:
        with paint(f) as p:
            x = rnd.uniform(0.2, 0.8)
            while x < p.w:
                ln = rnd.uniform(1.5, max(2.0, p.h * 0.8))
                y = rnd.uniform(0, max(0.1, p.h - ln))
                p.line([(x, y), (x + rnd.uniform(-0.2, 0.2), y + ln)], BARK if rnd.random() < 0.6 else shade(color, 0.7))
                if rnd.random() < 0.3:
                    p.line([(x + 0.3, y + 0.4), (x + 0.3, y + ln * 0.6)], BARK_L)
                x += rnd.uniform(0.7, 1.4)
            if cracks and p.w >= 2 and p.h >= 2:
                for _ in range(max(1, int(p.w * p.h / 24))):
                    x, y = rnd.uniform(0.3, p.w - 0.6), rnd.uniform(0.3, p.h - 1.4)
                    p.line([(x, y), (x + rnd.uniform(-0.3, 0.3), y + 0.5), (x + rnd.uniform(-0.4, 0.4), y + 1.1)], GLOW_D)
                    p.px(p.p(x), p.p(y), GLOW)
    return c


def rope(c, i=0, n=1, tip_glow=True, base=BLACK_L, tipcol=GLOW):
    """A ropey tendril: dark strands twisting round it in diagonals, a faint glow at its end."""
    t0, t1 = i / n, (i + 1) / n
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, base, tip=mix(base, tipcol, 0.35) if tip_glow else None, grad=(t0, t1), span=1.2, base=1.1)
            W, H = p.img.width, p.img.height
            if f in sides(c):
                for y in range(0, H, 3):
                    for x in range(W):
                        p.px(x, y + (x % 2), shade(base, 0.55))
                if p.w >= 1.5:
                    for y in range(1, H, 6):
                        p.px(W // 2, y, shade(base, 1.5))
        if tip_glow and i == n - 1:
            with paint(f) as p:
                p.rect(0, p.h * 0.5, p.w, p.h, tipcol)
                p.rect(p.w * 0.25, p.h * 0.75, p.w * 0.75, p.h, GLOW_L)
    return c


def sucker(c, color=BARK_L, dots=GLOW_D):
    """Suckers: pale-green dots in pairs up the front of a tentacle's segment."""
    for f in (c.front, c.right, c.left):
        with paint(f) as p:
            if p.w >= 1.5 and p.h >= 1.5:
                y = 0.6
                while y < p.h - 0.3:
                    for sx in (0.35, p.w - 0.6):
                        p.rect(sx, y, sx + 0.25, y + 0.25, dots)
                    y += 0.9
    return c


def maw_face(p, rim=LIP, glow=GLOW, vertical=False):
    """A gaping mouth on a face: a swollen lip, a black throat, a glowing green depth and rows of teeth top and bottom."""
    w, h = p.w, p.h
    p.fill(rim)
    p.rect(0, 0, w, 0.3, shade(rim, 1.3))
    p.ellipse(0.2, 0.2, w - 0.2, h - 0.2, shade(rim, 0.8))
    mx, my = min(0.55, w * 0.18), min(0.55, h * 0.18)
    p.ellipse(mx, my, w - mx, h - my, "#0a0010")
    mx, my = min(1.0, w * 0.28), min(1.0, h * 0.28)
    p.ellipse(mx, my, w - mx, h - my, GLOW_D)
    mx, my = min(1.4, w * 0.36), min(1.4, h * 0.36)
    p.ellipse(mx, my, w - mx, h - my, glow)
    if w >= 3 and h >= 3:
        p.ellipse(w / 2 - 0.4, h / 2 - 0.4, w / 2 + 0.4, h / 2 + 0.4, GLOW_L)
    if not vertical:
        n = max(2, int(w / 0.8))
        for k in range(n):  # teeth: triangles from the top and bottom lips
            x = 0.9 + k * (w - 1.8) / max(1, n - 1)
            p.poly([(x - 0.3, 0.6), (x + 0.3, 0.6), (x, 0.6 + min(1.2, h * 0.28))], TOOTH)
            p.poly([(x - 0.3, h - 0.6), (x + 0.3, h - 0.6), (x, h - 0.6 - min(1.2, h * 0.28))], TOOTH)
    else:
        n = max(2, int(h / 0.8))
        for k in range(n):
            y = 0.9 + k * (h - 1.8) / max(1, n - 1)
            p.poly([(0.6, y - 0.3), (0.6, y + 0.3), (0.6 + min(1.2, w * 0.28), y)], TOOTH)
            p.poly([(w - 0.6, y - 0.3), (w - 0.6, y + 0.3), (w - 0.6 - min(1.2, w * 0.28), y)], TOOTH)


def maw(bone, origin, size, face, rot=None, pivot=None, seed=0):
    """A mouth set into the hide: a lip block whose outer `face` is the open maw (`size` is the cube's size)."""
    c = bone.cube(origin, size, 0.1, rot, pivot)
    hide(c, BLACK_L, seed, False)
    for f in c.faces:
        if f is getattr(c, face):
            with paint(f) as p:
                maw_face(p, LIP, GLOW, vertical=(face in ("left", "right") and p.h > p.w * 1.3))
    return c


def glow(c, core=GLOW, halo=GLOW_D):
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, core, light=1.0, span=0.8, base=0.5, edge=1.0, dither=False)
            W, H = p.img.width, p.img.height
            for x in range(W):
                for y in (0, H - 1):
                    p.img.putpixel((x, y), companions.rgba(halo))
            for y in range(H):
                for x in (0, W - 1):
                    p.img.putpixel((x, y), companions.rgba(halo))
            if W >= 3 and H >= 3:
                p.img.putpixel((1, 1), companions.rgba(GLOW_L))
    return c


def tentacle(bone, start, v0, segs, bends, w0=3, taper=0.5, tip=True, mouth=False, wobble=0.0, seed=0):
    """A tapering tentacle: `segs` lengths, each segment's direction turned by `bends` (a vector added to the heading
    after it), widths falling from w0 to 1, suckered, the last glowing (and, with `mouth`, a tiny toothed maw)."""
    pt = np.array(start, float)
    v = np.array(v0, float)
    v /= np.linalg.norm(v)
    n = len(segs)
    out = []
    for i, ln in enumerate(segs):
        w = max(1, int(round(w0 - (w0 - 1) * i / max(1, n - 1))))
        c, pt = beam(bone, tuple(pt), v, ln, w, w, 0.0)
        rope(c, i, n, tip, BLACK_L if i < n - 1 else BLACK_L)
        sucker(c)
        out.append(c)
        v = v + np.array(bends[i % len(bends)], float)
        v /= np.linalg.norm(v)
    if tip:
        hk, _ = beam(bone, tuple(pt), v, 2, 1, 1, -0.1)
        glow(hk, GLOW, GLOW_D)
    return out, pt


# ------------------------------------------------------------------------------------------ the legs
def legs(m, root_legs):
    """Goat legs: a heavy thigh, a bent hock, a thin cannon, a fetlock and cloven hooves with dewclaws."""
    for bone, x, z in root_legs:
        cx, cz = x + 1.5, z + 1.5
        hind = z > 0
        # the upper leg
        v1 = (0, -1.0, -0.38 if hind else 0.08)
        up, pt = beam(bone, (cx, 8.6, cz), v1, 4.4, 3, 3, 0.35)
        hide(up, BLACK, 1)
        # a bark plate over the thigh and the knobbled joint
        plate = bone.cube((cx - 1.6, 5.8, cz - (2.0 if hind else 1.8)), (3, 2, 1), 0.1, (0, 0, 0), None)
        hide(plate, BARK, 2, False)
        knee = bone.cube((cx - 1.0, pt[1] - 0.8, pt[2] - 1.0 + (0.6 if hind else -0.6)), (2, 2, 2), 0.45)
        hide(knee, BARK, 3)
        # the cannon: thin, and angled back for the hock on a hind leg
        v2 = (0, -1.0, 0.55 if hind else -0.12)
        can, pt2 = beam(bone, tuple(pt + np.array([0, 0.2, 0])), v2, 3.6, 2, 2, 0.1)
        hide(can, BLACK_L, 4, False)
        for f in sides(can):
            with paint(f) as p:
                for k in range(1, int(p.h), 1):
                    p.px(0, p.p(k), shade(BLACK_L, 1.6))
        # a tuft of bark at the hock and a spur
        if hind:
            sp, _ = beam(bone, (cx, pt[1] + 0.4, pt[2] + 1.2), (0, -0.4, 1.0), 2, 1, 1, 0.0)
            hide(sp, BARK_L, 5, False)
        # the fetlock and the hooves
        v3 = (0, -1.0, -0.3 if hind else 0.05)
        fet, pt3 = beam(bone, tuple(pt2 + np.array([0, 0.3, 0])), v3, 1.8, 2, 2, 0.2)
        hide(fet, BARK, 6, False)
        for k, dx in enumerate((-0.75, 0.75)):
            ho = bone.cube((cx + dx - 0.5, 0.0, pt3[2] - 1.6), (1, 2, 3), 0.15)
            toon_metal(ho, HOOF)
            for f in sides(ho):
                with paint(f) as p:
                    p.rect(0, p.h - 0.4, p.w, p.h, "#2a2433")
        dew = bone.cube((cx - 0.5, 1.4, pt3[2] + 0.8), (1, 1, 1), 0.0)
        toon_metal(dew, HOOF)


# ------------------------------------------------------------------------------------------ the body
def body(m, body_bone, core):
    b = body_bone
    hide(core, BLACK, 10)
    # the heaped hump over the shoulders, the broad rump, and the swollen belly
    hump = b.cube((-5, 15.0, -9.5), (10, 4, 8), 0.3)
    hide(hump, BLACK, 11)
    rump = b.cube((-4.5, 14.5, 0.5), (9, 3, 8), 0.25)
    hide(rump, BLACK, 12)
    belly = b.cube((-4, 6.8, -6), (8, 2, 12), 0.25)
    hide(belly, BARK, 13)
    chest = b.cube((-4, 8.0, -9.5), (8, 6, 2), 0.3)
    hide(chest, BLACK, 14)
    # bark plates down the flanks, overlapping like scales
    for sx in (-1, 1):
        for k in range(4):
            z = -7.2 + k * 3.6
            pl = b.cube((sx * 4.0 - (0.5 if sx > 0 else 0.5), 9.4 + (k % 2) * 1.2, z), (1, 4, 3), 0.3, (0, 0, sx * 6), (sx * 4.0, 9.4, z))
            hide(pl, BARK if k % 2 else BLACK_L, 20 + k + sx)
    # spines of bark along the back, tallest over the hump
    for k in range(7):
        z = -8.0 + k * 2.4
        h = (4, 5, 4, 3, 3, 3, 2)[k]
        sp, _ = beam(b, (0, 18.2 - (0.0 if k < 3 else 0.3), z), (0, 1.0, -0.25), h, 1, 2, 0.1)
        hide(sp, BARK_L if k % 2 else BARK, 30 + k, False)
    # the mouths across the body
    maw(b, (-5.5, 9.6, -6.4), (1, 5, 4), "right", seed=40)
    maw(b, (4.5, 10.4, -5.6), (1, 4, 4), "left", seed=41)
    maw(b, (-5.5, 10.0, 0.4), (1, 4, 3), "right", seed=42)
    maw(b, (4.5, 9.2, 1.0), (1, 5, 4), "left", seed=43)
    maw(b, (-3.0, 7.4, -3.6), (3, 1, 4), "bottom", seed=44)
    maw(b, (0.5, 7.2, 1.0), (3, 1, 3), "bottom", seed=45)
    maw(b, (-2.0, 9.0, -11.6), (4, 4, 1), "front", seed=46)
    maw(b, (-3.0, 19.0, -8.0), (4, 1, 4), "top", seed=47)
    maw(b, (-6.0, 15.8, -8.4), (1, 3, 3), "right", seed=48)
    maw(b, (5.0, 15.6, -7.8), (1, 3, 3), "left", seed=49)
    maw(b, (-2.0, 16.5, 7.8), (4, 3, 1), "back", seed=50)
    # tentacles: a crown of them writhing up from the hump and the back, curling over
    crown = [
        ((-3.2, 17.5, -4.5), (-0.5, 1.0, -0.1), (0.5, -0.2, 0.0), 0.9),
        ((3.2, 17.5, -4.5), (0.5, 1.0, -0.1), (-0.5, -0.2, 0.0), -0.9),
        ((-4.0, 17.0, 0.0), (-0.9, 1.0, 0.1), (-0.1, -0.55, 0.3), 0.3),
        ((4.0, 17.0, 0.0), (0.9, 1.0, 0.1), (0.1, -0.55, 0.3), -0.3),
        ((-1.5, 18.0, 3.0), (-0.3, 1.0, 0.5), (-0.1, -0.3, -0.4), 0.6),
        ((1.5, 18.0, 3.0), (0.3, 1.0, 0.5), (0.1, -0.3, -0.4), -0.6),
    ]
    for i, (st, v0, bend, sw) in enumerate(crown):
        bends = [np.array(bend) + np.array([sw * 0.15, 0, 0]) * (1 if j % 2 else -1) for j in range(2)]
        tentacle(b, st, v0, [2.6, 2.4, 2.2, 2.0, 1.8], bends, 3, tip=True, seed=i)
    # tentacles from the flanks, sweeping down and out to the ground
    for sx in (-1, 1):
        for k, (z, v0) in enumerate(((-5.5, (sx * 1.0, -0.2, -0.3)), (3.5, (sx * 1.0, -0.2, 0.3)))):
            tentacle(b, (sx * 4.3, 12.5, z), v0, [3.0, 2.8, 2.6, 2.2], [(0.0, -0.5, 0.0), (sx * 0.15, -0.35, 0.1)], 2, tip=True, seed=k)
    # ropey tendrils hanging from the belly, tips glowing (they hang between the legs)
    rnd = random.Random(5)
    for k in range(9):
        x = -2.8 + (k % 3) * 2.8 + rnd.uniform(-0.4, 0.4)
        z = -4.0 + (k // 3) * 3.6 + rnd.uniform(-0.4, 0.4)
        ln = rnd.choice((2.0, 2.4, 2.8))
        sway = np.array([rnd.uniform(-0.25, 0.25), 0.0, rnd.uniform(-0.2, 0.2)])
        tentacle(b, (x, 7.0, z), (0.0, -1.0, 0.0), [ln, ln, ln * 0.8], [sway, -sway], 1, taper=0.0, tip=True)


# ------------------------------------------------------------------------------------------ the head
def head(m, head_bone, shoulder_bone):
    hd = head_bone
    # the neck: a thick ridged column from the hump up to the skull
    neck = hd.cube((-3, 11.0, -10.0), (6, 6, 5), 0.2, (-18, 0, 0), (0, 13, -8))
    hide(neck, BLACK, 60)
    # the skull and the long goat's muzzle
    sk = hd.cube((-3, 12.0, -12.0), (6, 6, 6), 0.1)
    hide(sk, BLACK, 61)
    mz = hd.cube((-2, 11.8, -15.6), (4, 4, 4), 0.1)
    hide(mz, BLACK, 62)
    with paint(mz.front) as p:
        p.rect(0.6, 0.8, 1.2, 1.4, "#000000")
        p.rect(p.w - 1.2, 0.8, p.w - 0.6, 1.4, "#000000")
        p.rect(0.3, p.h - 0.7, p.w - 0.3, p.h - 0.4, shade(BLACK, 1.8))
    # the lower jaw hanging open: a glowing throat and rows of teeth
    jaw = hd.cube((-1.5, 10.0, -15.4), (3, 2, 4), 0.1, (14, 0, 0), (0, 11.2, -12))
    hide(jaw, BLACK_L, 63, False)
    with paint(jaw.top) as p:
        p.fill(GLOW_D)
        p.rect(0.5, 0.5, p.w - 0.5, p.h - 0.5, GLOW)
        for k in range(4):
            p.poly([(0.4, 0.4 + k * 0.9), (0.4, 1.0 + k * 0.9), (1.2, 0.7 + k * 0.9)], TOOTH)
            p.poly([(p.w - 0.4, 0.4 + k * 0.9), (p.w - 0.4, 1.0 + k * 0.9), (p.w - 1.2, 0.7 + k * 0.9)], TOOTH)
    with paint(mz.bottom) as p:
        p.fill(GLOW_D)
        p.rect(0.4, 0.4, p.w - 0.4, p.h - 0.4, GLOW)
    for sx in (-1, 1):  # upper tusks
        tk, _ = beam(hd, (sx * 1.4, 11.8, -14.8), (sx * 0.1, -1.0, -0.2), 2, 1, 1, -0.1)
        toon_metal(tk, TOOTH)
    # six glowing eyes: a great pair, a smaller pair above them and a tiny pair at the temples
    for sx in (-1, 1):
        for (ex, ey, ez, sz_) in ((2.2, 15.4, -12.1, 2), (1.2, 17.0, -12.1, 1), (3.1, 14.2, -9.0, 1)):
            e = hd.cube((sx * ex - sz_ / 2, ey, ez - 0.2), (sz_, 1, 1), 0.0) if sz_ == 1 else hd.cube((sx * ex - 1, ey, ez - 0.2), (2, 1, 1), 0.0)
            glow(e)
        sock = hd.cube((sx * 2.2 - 1.5, 15.0, -12.1), (3, 2, 1), 0.15)
        hide(sock, shade(BLACK, 0.6), 64, False)
    # ears, ragged, like torn leaves
    for sx in (-1, 1):
        ear, _ = beam(hd, (sx * 2.8, 16.4, -9.6), (sx * 1.0, 0.25, 0.1), 3, 1, 2, 0.0)
        hide(ear, BARK, 65, False)
        for f in (ear.left, ear.right):
            with paint(f) as p:
                p.line([(0.3, 0.4), (p.w - 0.3, p.h - 0.4)], GLOW_D)
                p.clear(p.w * 0.5, 0, p.w, p.h * 0.3)
    # the horns: a great ridged pair sweeping up, back and round to curl forward
    for sx in (-1, 1):
        pt = np.array([sx * 2.2, 17.6, -9.4])
        v = np.array([sx * 0.5, 1.0, 0.0])
        for k, (ln, w, bend) in enumerate(((3.0, 2, (sx * 0.5, -0.1, 0.0)), (3.0, 2, (sx * 0.2, -0.5, -0.1)), (2.6, 1, (-sx * 0.3, -0.7, -0.5)), (2.0, 1, (-sx * 0.5, -0.5, -0.9)))):
            c, pt = beam(hd, tuple(pt), v, ln, w, w, 0.0)
            for f in c.faces:
                with paint(f) as p:
                    pixel_shade(p, BARK, tip=GLOW_D, grad=(k / 4, (k + 1) / 4), span=1.2)
                    if f in sides(c):
                        for y in range(1, int(p.h * 2), 2):
                            p.rect(0, y / 2, p.w, y / 2 + 0.2, shade(BARK, 0.55))
            v = v + np.array(bend)
            v /= np.linalg.norm(v)
    # a bark crest of small spikes between the horns
    for k in range(3):
        sp, _ = beam(hd, (0, 18.0, -10.4 + k * 1.6), (0, 1.0, -0.3), 2 + (k == 1), 1, 1, 0.0)
        hide(sp, BARK_L, 66 + k, False)
    # the beard: ropey tendrils hanging from the chin, tips glowing
    for k, x in enumerate((-1.3, 0.0, 1.3, -0.7, 0.7)):
        tentacle(hd, (x, 10.0, -13.0 + (k % 2) * 0.8), (x * 0.1, -1.0, -0.25), [2.2, 2.2, 2.0], [(0.1 * (k % 3 - 1), 0, -0.2)], 1, tip=True)


# ------------------------------------------------------------------------------------------ the tail
def tail(m, tail_bone):
    """A thick whip of a tail: bark-ringed segments narrowing to a glowing barbed tip."""
    t = tail_bone
    pt = np.array([0.0, 13.0, 8.0])
    v = np.array([0.0, 0.0, 1.0])
    parts = [(3.5, 3), (3.5, 3), (3.0, 2), (3.0, 2), (2.5, 2)]
    for i, (ln, w) in enumerate(parts):
        c, pt = beam(t, tuple(pt), v, ln, w, w, 0.0)
        hide(c, BLACK if i % 2 == 0 else BARK, 80 + i)
        v = v + np.array([0.0, 0.2, 0.0])
        v /= np.linalg.norm(v)
    for sx in (-1, 1):
        bb, _ = beam(t, tuple(pt), (sx * 0.8, 0.5, 0.6), 2, 1, 1, 0.0)
        glow(bb)
    tip, _ = beam(t, tuple(pt), v, 3, 1, 1, 0.0)
    glow(tip, GLOW_L, GLOW)


def build():
    m = Model("dark_young", bounds=(3.5, 3, 0.9), res=companions.R)
    root = m.bone("root", (0, 0, 0))
    body_bone = m.bone("body", (0, 12, 0), parent="root")
    core = body_bone.cube((-4, 8, -8), (8, 8, 16))
    head_bone = m.bone("head", (0, 13, -8), parent="body")
    leg_defs = []
    for nm, x, z in (("leg0", -4, -7), ("leg1", 1, -7), ("leg2", -4, 4), ("leg3", 1, 4)):
        bone = m.bone(nm, (x + 1.5, 8, z + 1.5), parent="body")
        leg_defs.append((bone, x, z))
    legs(m, leg_defs)
    body(m, body_bone, core)
    head(m, head_bone, body_bone)
    tail_bone = m.bone("tail", (0, 13, 8), parent="body", rotation=(-25, 0, 0))
    tail(m, tail_bone)
    return m
