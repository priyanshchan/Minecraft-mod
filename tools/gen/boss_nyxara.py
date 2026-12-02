"""v11.4 boss: Nyxara, the Sorrow Herald - a weeping witch-wraith, one of the two heralds of a sealed demon god.

Built on the elder lich's frame (`robed_dead` in monsters.py: the same Rig, the same bones and pivots, the "robe"
bone included) so the lich's animations drive her. A gaunt spectral witch: long tattered robes of midnight violet
and grey fading to ragged wisps (no feet), a tall crooked witch's hat crowned with black thorns over a veil, a pale
porcelain mask of a face with hollow ice-blue eyes and glowing tear streaks, long clawed fingers, a cage-lantern
holding a trapped soul-flame in her off hand, a crooked black staff topped with a silver crescent and a weeping
crystal, and tear-drop crystals floating about her. All art is original.
"""
from __future__ import annotations

import math
import random

import numpy as np

from modelkit import shade, mix
from companions import R, paint, toon, toon_metal, toon_hair, pixel_shade, hollow, sides, _rot
from monsters import Rig, bark, flame

KEY = "nyxara"

ROBE_D, ROBE, GREY, PALE, SOUL, SILVER_N = "#1e1830", "#3a3450", "#6a6a7a", "#e4e0ea", "#7fd8ff", "#b8bcc8"
SOUL_L, SOUL_D, IRON, THORN, HAIR, SKIN = "#d8f6ff", "#3a8ab8", "#2a2632", "#141018", "#2a2438", "#c8c2d6"
WISP = "#8a90a8"  # the robe's ragged ends, fading to a ghostly grey-blue
CLEAR = (0, 0, 0, 0)


# ------------------------------------------------------------------------------------------ helpers
def chain_up(bone, start, parts, paint_fn):
    """Segments rising end to end from `start` (the hat's cone, the staff's crooked head)."""
    point = np.array(start, float)
    for i, (w, length, d, rot, inf) in enumerate(parts):
        c = bone.cube((point[0] - w / 2, point[1], point[2] - d / 2), (w, length, d), inf, rot, tuple(point))
        paint_fn(c, i)
        point = point + _rot(*rot) @ np.array([0, length - 0.35, 0])
    return point


def wisps(p, seed, depth=2.5, glow=True):
    """Tears the bottom of a face into ragged wisps: uneven cuts, long tendrils, stray motes below."""
    rnd = random.Random(seed)
    W, H = p.img.width, p.img.height
    maxd = int(depth * R)
    x = 0
    while x < W:
        run = rnd.randint(1, 3)
        cut = rnd.randint(1, maxd) if rnd.random() < 0.85 else rnd.randint(0, 2)
        for xx in range(x, min(W, x + run)):
            c = min(H - 1, cut + (xx - x) % 2)
            for k in range(c):
                p.px(xx, H - 1 - k, CLEAR)
            if glow:  # the ragged edge glows faintly, as if the cloth dissolves into spirit
                py = H - 1 - c
                col = p.img.getpixel((xx, py))
                if col[3]:
                    p.img.putpixel((xx, py), mix(col, "#a8c8e8", 0.45))
            if c > 3 and rnd.random() < 0.3:  # a stray mote drifting below the hem
                p.px(xx, H - 1 - rnd.randint(0, c - 2), mix(WISP, "#c8e8ff", 0.4))
        x += run


def robe_panel(c, base, seed, tip=WISP, trim=SILVER_N, depth=2.5, motif=True, inner=None):
    """A robe panel: ramp shading fading to the wisp colour at the hem, a silver hem band with tear motifs."""
    toon(c, base, tip=tip, grad=(0.0, 1.0))
    for f in sides(c):
        with paint(f) as p:
            W, H = p.img.width, p.img.height
            if inner and f is c.back:
                pixel_shade(p, inner, tip=shade(tip, 0.6), grad=(0.0, 1.0))
            rnd = random.Random(seed * 13 + f.x)
            for _ in range(W * H // 30):  # a weave of faint threads
                x, y = rnd.randrange(W), rnd.randrange(H)
                col = p.img.getpixel((x, y))
                if col[3]:
                    p.img.putpixel((x, y), shade(col, 0.86 if rnd.random() < 0.6 else 1.12))
            if trim and p.w >= 1:
                p.rect(0, 0.4, p.w, 0.65, trim)
                if p.h > 6:
                    hy = p.h - depth - 1.6
                    p.rect(0, hy, p.w, hy + 0.25, shade(trim, 0.85))
                    if motif and p.w >= 2:  # a row of small embroidered tears just above the hem band
                        for k in range(int(p.w // 1.5)):
                            tx = 0.75 + k * 1.5
                            p.px(int(tx * R), int((hy - 0.9) * R), SOUL)
                            p.px(int(tx * R), int((hy - 0.65) * R), SOUL)
                            p.px(int(tx * R) - 1, int((hy - 0.4) * R), SOUL_D)
                            p.px(int(tx * R) + 1, int((hy - 0.4) * R), SOUL_D)
                            p.px(int(tx * R), int((hy - 0.4) * R), SOUL_L)
            wisps(p, seed * 7 + f.x, depth)
    return c


def crystal(bone, at, size=1.0, color=SOUL):
    """A floating tear-drop crystal: a round glowing bulb below, drawn to a point above."""
    x, y, z = at
    bulb = bone.cube((x - 0.5, y, z - 0.5), (1, 1, 1), 0.18 + 0.5 * (size - 1), (0, 45, 0), (x, y + 0.5, z))
    point = bone.cube((x - 0.5, y + 0.9 + (size - 1) * 0.6, z - 0.5), (1, 2, 1), -0.24 + 0.4 * (size - 1), (0, 45, 0), (x, y + 1.9, z))
    for c, light in ((bulb, 0.0), (point, 0.4)):
        for f in c.faces:
            with paint(f) as p:
                p.vgrad(mix(color, "#ffffff", 0.55 - light * 0.5), shade(color, 0.85))
                p.rect(p.w * 0.25, p.h * 0.15, p.w * 0.5, p.h * 0.6, "#ffffff")
    return bulb, point


def silver(c, trim=None):
    toon_metal(c, SILVER_N, trim)
    return c


# ------------------------------------------------------------------------------------------ the herald
def build():
    # the elder lich's frame, exactly: the same proportions, bones and pivots
    rig = Rig(KEY, head=(7, 7, 7), torso=(7, 12, 4), arm=(2, 12, 2), leg=(3, 14, 3), gap=0.5, bones=("robe",), arm_drop=1.5)
    m = rig.m
    m.bounds = (5.0, 5.5, 2.4)  # roomy enough for the 1.4x scale in game
    body, head, robe, top, lt = rig.body, rig.head, rig.robe, rig.top, rig.leg_top
    for c in rig.legs_c:  # no feet: under the robe there is only darkness
        for f in c.faces:
            with paint(f) as p:
                p.clear()

    # ---------------------------------------------------------------- the bodice
    toon(rig.torso, ROBE_D)
    with paint(rig.torso.front) as p:  # a deep neckline over a gaunt, pale breast; a soul-gem brooch
        cx = p.w / 2
        p.poly([(0.6, 0), (p.w - 0.6, 0), (cx, 5.2)], SKIN)
        p.poly([(1.6, 0), (p.w - 1.6, 0), (cx, 3.8)], shade(SKIN, 1.06))
        for k in range(3):  # the ribs and collarbones show through
            p.line([(cx - 2.2 + k * 0.5, 0.6 + k * 1.1), (cx - 0.3, 1.1 + k * 1.1)], shade(SKIN, 0.78))
            p.line([(cx + 0.3, 1.1 + k * 1.1), (cx + 2.2 - k * 0.5, 0.6 + k * 1.1)], shade(SKIN, 0.78))
        p.line([(cx, 0.4), (cx, 4.4)], shade(SKIN, 0.82))
        p.line([(0.6, 0), (cx, 5.2), (p.w - 0.6, 0)], SILVER_N)
        p.ellipse(cx - 0.9, 4.2, cx + 0.9, 6.2, shade(SILVER_N, 0.7))
        p.poly([(cx, 4.4), (cx + 0.6, 5.4), (cx, 6.0), (cx - 0.6, 5.4)], SOUL)
        p.rect(cx - 0.2, 4.9, cx + 0.1, 5.3, "#ffffff")
        p.line([(cx, 6.2), (cx, 7.0)], SOUL_D)  # the brooch weeps too
    with paint(rig.torso.back) as p:
        for y in range(1, 11, 1):
            p.line([(p.w / 2 - 0.8, y), (p.w / 2 + 0.8, y + 1)], SILVER_N)
    corset = body.cube((-3.5, lt, -2), (7, 6, 4), 0.3)
    toon(corset, ROBE)
    for f in sides(corset):
        with paint(f) as p:
            for x in np.arange(0.7, p.w, 1.4):  # the boning
                p.rect(x, 0, x + 0.15, p.h, shade(ROBE, 0.7))
            p.rect(0, 0, p.w, 0.3, SILVER_N).rect(0, p.h - 0.3, p.w, p.h, shade(SILVER_N, 0.7))
            if f is corset.front:  # silver lacing down the front
                cx = p.w / 2
                p.rect(cx - 0.6, 0.3, cx + 0.6, p.h - 0.3, ROBE_D)
                for y in np.arange(0.6, p.h - 0.4, 0.8):
                    p.line([(cx - 0.6, y), (cx + 0.6, y + 0.6)], SILVER_N).line([(cx + 0.6, y), (cx - 0.6, y + 0.6)], SILVER_N)
                for y in np.arange(0.6, p.h - 0.4, 1.6):
                    p.px(int((cx - 0.6) * R), int(y * R), "#ffffff").px(int((cx + 0.6) * R) - 1, int(y * R), "#ffffff")
    hollow(corset)
    # the girdle: a black sash with a silver crescent buckle and charms hanging from it
    sash = body.cube((-3.5, lt - 0.5, -2), (7, 2, 4), 0.55)
    toon(sash, IRON)
    for f in sides(sash):
        with paint(f) as p:
            p.rect(0, 0.15, p.w, 0.4, SILVER_N).rect(0, p.h - 0.4, p.w, p.h - 0.15, shade(SILVER_N, 0.75))
            for x in np.arange(0.5, p.w, 1.5):
                p.rect(x, 0.85, x + 0.35, 1.2, SILVER_N)
    hollow(sash)
    buckle = body.cube((-1, lt - 0.5, -2.9), (2, 2, 1), 0.05)
    silver(buckle)
    with paint(buckle.front) as p:
        p.ellipse(0.1, 0.1, 1.9, 1.9, shade(SILVER_N, 1.25)).ellipse(0.6, 0.0, 2.2, 1.6, IRON)
        p.rect(0.5, 0.9, 0.8, 1.2, SOUL)
    for k, (x, ln, kind) in enumerate(((-2.4, 3, "moon"), (2.2, 4, "tear"), (-1.4, 2, "tear"), (3.1, 2, "moon"))):
        thread = body.cube((x - 0.5, lt - ln, -3.2), (1, ln, 1), -0.42)
        toon(thread, SILVER_N)
        ch = body.cube((x - 0.5, lt - ln - 1.0, -3.2), (1, 1, 1), -0.12, (0, 0, 45) if kind == "moon" else (0, 45, 0), (x, lt - ln - 0.5, -2.7))
        if kind == "moon":
            silver(ch)
            for f in ch.faces:
                with paint(f) as p:
                    p.ellipse(0.35, -0.1, 1.2, 0.65, IRON)
        else:
            for f in ch.faces:
                with paint(f) as p:
                    p.fill(SOUL).rect(0.2, 0.2, 0.5, 0.5, "#ffffff")

    # ---------------------------------------------------------------- the mantle and collar
    mantle = body.cube((-4.5, top - 5, -2.5), (9, 5, 5), 0.3)
    toon(mantle, GREY, tip=shade(GREY, 0.7))
    for f in sides(mantle):
        with paint(f) as p:
            p.rect(0, 0.3, p.w, 0.6, SILVER_N)
            for x in np.arange(0.4, p.w, 1.2):
                p.line([(x, 0.8), (x + 0.3, p.h - 1)], shade(GREY, 0.8))
            wisps(p, f.x + 5, 2.0, glow=False)
    with paint(mantle.front) as p:
        p.poly([(1.6, -0.1), (p.w - 1.6, -0.1), (p.w / 2, 4.6)], CLEAR)
        p.line([(1.6, 0), (p.w / 2, 4.6), (p.w - 1.6, 0)], SILVER_N)
    with paint(mantle.top) as p:
        p.clear(1.2, 1.0, p.w - 1.2, p.h - 1.0)
    with paint(mantle.bottom) as p:
        p.clear()
    collar = body.cube((-4, top - 1, -2.5), (8, 3, 5), 0.35)
    toon(collar, ROBE_D)
    for f in sides(collar):
        with paint(f) as p:
            W, H = p.img.width, p.img.height
            for x in range(W):  # a high collar cut into points
                t = abs(((x + 0.5) / R) % 1.6 - 0.8) / 0.8
                for k in range(int(t * 1.6 * R)):
                    p.px(x, k, CLEAR)
            p.rect(0, p.h - 0.35, p.w, p.h, SILVER_N)
    with paint(collar.top) as p:
        p.clear()
    with paint(collar.bottom) as p:
        p.clear()
    # a silver chain of office across the breast, a pendant on it
    for sx in (-1, 1):
        ch = body.cube((sx * 1.6 - 1.5, top - 4.2, -2.75), (3, 1, 1), -0.38, (0, 0, sx * -30), (sx * 1.6, top - 3.7, -2.25))
        silver(ch)

    # ---------------------------------------------------------------- the robe (the robe bone sways as she glides)
    # an inner skirt of midnight, flaring to the ground
    for side, (ox, oz, w, d, rx, rz) in enumerate(((-3.8, -2.6, 8, 1, -8, 0), (-3.8, 1.6, 8, 1, 8, 0),
                                                   (-4.4, -2.2, 1, 4, 0, 8), (3.4, -2.2, 1, 4, 0, -8))):
        c = robe.cube((ox, 0, oz), (w, lt, d), 0.0, (rx, 0, rz), (ox + w / 2, lt, oz + d / 2))
        robe_panel(c, ROBE_D, side + 1, tip=shade(WISP, 0.75), depth=1.6, motif=False)
        if side == 0:  # a glowing seam of soul-light down the front, seen where the overskirt parts
            with paint(c.front) as p:
                cx = p.w / 2
                p.rect(cx - 0.3, 0, cx + 0.3, p.h - 2.2, SOUL_D).rect(cx - 0.12, 0, cx + 0.12, p.h - 2.4, SOUL)
                for y in range(1, int(p.h) - 3, 2):
                    p.rect(cx - 0.8, y, cx + 0.8, y + 0.25, SILVER_N)
    # the overskirt: parted at the front, longer behind, tattered into wisps
    over = [
        ((-4.6, -3.1, 4, 1), (-7, 0, 6), 11),
        ((0.6, -3.1, 4, 1), (-7, 0, -6), 12),
        ((-4.3, 2.2, 9, 1), (11, 0, 0), 13),
        ((-5.0, -2.3, 1, 5), (0, 0, 11), 14),
        ((4.0, -2.3, 1, 5), (0, 0, -11), 15),
    ]
    for (ox, oz, w, d), rot, seed in over:
        c = robe.cube((ox, 1.0, oz), (w, lt, d), 0.15, rot, (ox + w / 2, lt + 1, oz + d / 2))
        robe_panel(c, ROBE, seed, inner=GREY, depth=3.0)
        if seed in (11, 12):  # silver trim down the parted edges
            with paint(c.front) as p:
                ex = p.w - 0.5 if seed == 11 else 0
                p.rect(ex, 0.4, ex + 0.5, p.h - 3.2, SILVER_N).rect(ex + (0.1 if seed == 11 else 0.2), 0.4, ex + 0.3, p.h - 3.2, "#e8ecf4")
                for y in np.arange(2.0, p.h - 4, 2.5):  # little silver clasps
                    p.rect(ex - 0.2 if seed == 11 else ex, y, ex + 0.7, y + 0.5, shade(SILVER_N, 0.8))
    for sx, sz, ry in ((-1, -1, 45), (1, -1, -45), (-1, 1, -45), (1, 1, 45)):  # corner panels round the bell
        x, z = sx * 3.9, sz * 2.4
        c = robe.cube((x - 1.5, 1.2, z - 0.5), (3, lt - 1, 1), 0.1, (sz * 10, ry, 0), (x, lt, z))
        robe_panel(c, GREY if sz > 0 else ROBE, 20 + sx * 3 + sz, depth=2.6, motif=False)
    train = robe.cube((-3, 0.5, 2.6), (6, lt + 1, 1), 0.0, (19, 0, 0), (0, lt + 1, 3.1))
    robe_panel(train, ROBE, 31, tip=WISP, depth=3.4)
    for k, (x, ln, rx, rz) in enumerate(((-2.2, 8, 24, 6), (1.8, 7, 26, -5), (-4.4, 6, 14, 14), (4.4, 6, 14, -14))):
        st = robe.cube((x - 0.5, lt - ln - 3, 3.0), (1, ln, 1), -0.1, (rx, 0, rz), (x, lt - 3, 3.0))  # hanging tatters
        robe_panel(st, GREY, 40 + k, depth=2.0, trim=None, motif=False)

    # ---------------------------------------------------------------- the arms: bell sleeves, long claws
    for limb, c, sx in zip(rig.arm_l, rig.arms_c, (-1, 1)):
        toon(c, SKIN)
        x0, z0, y1 = limb.x0, limb.z0, limb.y1
        up = limb.bone.cube((x0, y1 - 7, z0), (2, 7, 2), 0.45)
        toon(up, ROBE)
        hollow(up)
        shawl = limb.bone.cube((x0 - 0.5, y1 - 4, z0 - 0.5), (3, 4, 3), 0.45)
        toon(shawl, GREY, tip=shade(GREY, 0.75))
        for f in sides(shawl):
            with paint(f) as p:
                p.rect(0, 0.2, p.w, 0.45, SILVER_N)
                wisps(p, 50 + f.x + sx, 1.6, glow=False)
        hollow(shawl)
        bell = limb.bone.cube((x0 - 1, y1 - 11, z0 - 1), (4, 5, 4), 0.2)
        robe_panel(bell, ROBE, 60 + sx, inner=GREY, depth=2.2, motif=False)
        with paint(bell.top) as p:
            p.clear()
        with paint(bell.bottom) as p:
            p.clear()
        cuff = limb.bone.cube((x0, limb.y0 + 0.6, z0), (2, 1, 2), 0.3)
        silver(cuff)
        hollow(cuff)
        palm = limb.bone.cube((x0, limb.y0 - 1.3, z0), (2, 2, 2), -0.1)
        toon(palm, SKIN)
        with paint(palm.front) as p:
            p.line([(0.5, 0.3), (0.5, 1.6)], shade(SKIN, 0.8)).line([(1.5, 0.3), (1.5, 1.6)], shade(SKIN, 0.8))
        for k in range(3):  # long, thin, clawed fingers, curled
            fx = x0 + 0.5 + k * 0.5
            f_ = limb.bone.cube((fx - 0.5, limb.y0 - 4.8, z0 + 0.1), (1, 4, 1), -0.32, (-55 - k * 5, 0, sx * (k - 1) * 4),
                                (fx, limb.y0 - 1.0, z0 + 0.6))
            toon(f_, SKIN, tip="#2a2030", grad=(0.0, 1.3))
            for ff in sides(f_):
                with paint(ff) as p:
                    p.rect(0, p.h * 0.45, p.w, p.h * 0.5, shade(SKIN, 0.75))
                    p.rect(0, p.h * 0.75, p.w, p.h, "#1a1420")
        th = limb.bone.cube((x0 + (1.6 if sx < 0 else -0.6), limb.y0 - 3.0, z0 + 0.4), (1, 3, 1), -0.32,
                            (-25, 0, sx * -25), (x0 + 1, limb.y0 - 0.6, z0 + 0.9))
        toon(th, SKIN, tip="#2a2030", grad=(0.0, 1.3))

    # ---------------------------------------------------------------- the head: a porcelain mask that weeps light
    sk = rig.skull
    toon(sk, HAIR)
    with paint(sk.front) as p:
        pixel_shade(p, PALE, span=1.2, base=1.0, edge=0.6)
        W = p.w
        p.rect(0, 0, W, 0.5, shade(PALE, 0.7)).rect(0, 0.5, W, 1.0, shade(PALE, 0.86))  # the brim's shadow
        p.line([(0, 0), (0, p.h)], shade(PALE, 0.65)).line([(W - 0.25, 0), (W - 0.25, p.h)], shade(PALE, 0.65))
        # brows lifted in sorrow
        p.line([(0.8, 2.2), (2.6, 1.6)], "#4a4058").line([(W - 0.8, 2.2), (W - 2.6, 1.6)], "#4a4058")
        for cx in (1.9, W - 1.9):  # hollow eyes with a cold light deep inside
            p.ellipse(cx - 1.15, 2.2, cx + 1.15, 4.2, "#0c0a14")
            p.ellipse(cx - 0.75, 2.6, cx + 0.75, 3.8, shade(SOUL, 0.45))
            p.ellipse(cx - 0.5, 2.75, cx + 0.5, 3.65, SOUL)
            p.rect(cx - 0.25, 2.9, cx + 0.25, 3.3, "#ffffff")
            # glowing tears streaming down the mask
            p.rect(cx - 0.25, 4.0, cx + 0.25, 7.0, SOUL)
            p.rect(cx - 0.12, 4.0, cx + 0.12, 6.6, SOUL_L)
            p.rect(cx + 0.25, 4.4, cx + 0.5, 6.0, shade(SOUL, 0.7))
            p.ellipse(cx - 0.5, 5.2, cx + 0.5, 6.2, SOUL)
        p.rect(W / 2 - 0.2, 3.9, W / 2 + 0.2, 4.6, shade(PALE, 0.8))  # the nose's shadow
        p.line([(W / 2 - 1.1, 5.9), (W / 2 - 0.4, 5.6), (W / 2 + 0.4, 5.6), (W / 2 + 1.1, 5.9)], "#3a2a48")  # a sorrowing mouth
        p.rect(W / 2 - 0.4, 5.75, W / 2 + 0.4, 6.0, "#6a4a7a")
        p.line([(W - 2.3, 1.1), (W - 2.7, 1.5), (W - 2.6, 1.9)], shade(PALE, 0.75))  # a hairline crack
    for f in (sk.right, sk.left, sk.back):
        with paint(f) as p:
            p.strands(HAIR, seed=f.x, density=0.5, dark=0.75, light=1.35)
    with paint(sk.bottom) as p:
        p.fill(shade(PALE, 0.55))
    # hair framing the mask, long at the sides
    for sx in (-1, 1):
        lk = head.cube((sx * 3.9 - 0.5, top - 3, -3.6), (1, 10, 3), 0.05, (0, 0, sx * -4), (sx * 3.9, top + 7, -2.1))
        toon_hair(lk, HAIR, "point", True, 70 + sx, "#5a5a7a", (0.0, 1.0))
    # the veil: grey-violet gauze hanging from under the brim, down the back, edged with silver beads
    veil = head.cube((-4.5, top - 7, 3.7), (9, 14, 1), 0.0, (8, 0, 0), (0, top + 7, 4.2))
    robe_panel(veil, "#4a4462", 80, tip=GREY, trim=None, depth=3.0, motif=False)
    with paint(veil.back) as p:
        for x in np.arange(0.5, p.w, 1.0):
            p.rect(x, 0.6, x + 0.3, 0.9, SILVER_N)
        cx, cy = p.w / 2, 5.0  # the herald's sigil: a crescent cradling a tear, stitched in silver
        p.ellipse(cx - 2.2, cy - 2.2, cx + 2.2, cy + 2.2, SILVER_N).ellipse(cx - 1.8, cy - 2.6, cx + 1.8, cy + 1.4, "#4a4462")
        p.poly([(cx, cy - 1.6), (cx + 0.7, cy), (cx, cy + 0.7), (cx - 0.7, cy)], SOUL)
        p.rect(cx - 0.15, cy - 0.8, cx + 0.1, cy - 0.3, "#ffffff")
        for x in (cx - 3.2, cx + 3.2):
            p.line([(x, 1.5), (x, 9.0)], shade(SILVER_N, 0.7))
    for sx in (-1, 1):
        sv = head.cube((sx * 4.9 - 0.5, top - 2, -0.8), (1, 9, 4), 0.0, (6, 0, sx * -10), (sx * 4.9, top + 7, 1.2))
        robe_panel(sv, "#3a3452", 81 + sx, tip=GREY, trim=None, depth=2.6, motif=False)

    # ---------------------------------------------------------------- the hat: tall, crooked, crowned with thorns
    hb = top + 7  # the top of the head
    brim = head.cube((-6.5, hb, -6.5), (13, 1, 13), 0.0, (-3, 0, 4), (0, hb, 0))
    toon(brim, ROBE_D)
    rnd = random.Random(7)
    for f in (brim.top, brim.bottom):
        with paint(f) as p:
            if f is brim.top:
                pixel_shade(p, ROBE, light=0.9, span=0.6, edge=0.9)
                for _ in range(3):  # a few stitched patches
                    px_, py_ = rnd.uniform(2, 9), rnd.uniform(2, 9)
                    p.rect(px_, py_, px_ + 1.6, py_ + 1.4, GREY)
                    p.dashes(py_ + 0.1, SILVER_N, px_, px_ + 1.6, 1, 1)
            else:
                p.fill(shade(ROBE_D, 0.8))
            W, H = p.img.width, p.img.height
            for y in range(H):
                for x in range(W):
                    dx, dy = (x + 0.5) / W * 2 - 1, (y + 0.5) / H * 2 - 1
                    rr = math.hypot(dx, dy)
                    ang = math.atan2(dy, dx)
                    edge = 0.97 - 0.06 * (abs(math.sin(ang * 7)) > 0.85)  # a notched, worn rim
                    if rr > edge:
                        p.img.putpixel((x, y), CLEAR)
                    elif rr > edge - 0.06:
                        p.img.putpixel((x, y), rgba_(SILVER_N if f is brim.top else shade(SILVER_N, 0.6)))
    for f in sides(brim):  # the square box's edges would show at the round brim's corners: keep only the middle
        with paint(f) as p:
            p.clear(0, 0, 4.2, p.h).clear(p.w - 4.2, 0, p.w, p.h)
            p.rect(4.2, 0, p.w - 4.2, p.h, SILVER_N)
    band = head.cube((-3.5, hb + 0.4, -3.5), (7, 2, 7), 0.25, (-3, 0, 4), (0, hb, 0))
    toon_metal(band, "#5a5a6a", SILVER_N)
    with paint(band.front) as p:
        p.ellipse(p.w / 2 - 0.8, 0.2, p.w / 2 + 0.8, 1.9, SILVER_N)
        p.poly([(p.w / 2, 0.35), (p.w / 2 + 0.5, 1.1), (p.w / 2, 1.75), (p.w / 2 - 0.5, 1.1)], SOUL)
        p.rect(p.w / 2 - 0.15, 0.7, p.w / 2 + 0.1, 1.0, "#ffffff")
    hollow(band)
    patch_rnd = random.Random(11)

    def paint_cone(c, i):
        toon(c, ROBE, tip=ROBE_D, grad=(i / 6, (i + 1) / 6))
        for f in sides(c):
            with paint(f) as p:
                if p.w >= 3 and patch_rnd.random() < 0.5:
                    x, y = patch_rnd.uniform(0.3, p.w - 2), patch_rnd.uniform(0.2, max(0.3, p.h - 1.6))
                    p.rect(x, y, x + 1.5, y + 1.3, GREY if patch_rnd.random() < 0.6 else "#4a3a5a")
                    p.dashes(y + 0.05, SILVER_N, x, x + 1.5, 1, 1)
                for y in range(0, p.img.height, 3):  # the folds of the felt
                    p.px((y * 3 + i) % max(1, p.img.width), y, shade(ROBE, 0.8))
            if i == 0:
                with paint(c.bottom) as p:
                    p.clear()
    tip = chain_up(head, (0.3, hb + 2.2, 0.3), [
        (6, 3, 6, (-4, 0, 4), 0.0), (5, 3, 5, (-12, 0, 8), 0.0), (4, 3, 4, (-24, 0, 12), 0.0),
        (3, 3, 3, (-40, 0, 18), 0.0), (2, 3, 2, (-62, 0, 24), 0.0), (1, 3, 1, (-88, 0, 34), 0.0)], paint_cone)
    star = head.cube((tip[0] - 0.5, tip[1] - 1.4, tip[2] - 0.5), (1, 1, 1), 0.05, (0, 45, 45), tuple(tip - np.array([0, 0.9, 0])))
    silver(star)  # a silver charm dangling from the hat's tip
    th_ = head.cube((tip[0] - 0.5, tip[1] - 0.5, tip[2] - 0.5), (1, 1, 1), -0.42)
    toon(th_, SILVER_N)
    # the circlet of black thorns round the band, a glowing tear set at its brow
    for k in range(12):
        a = 2 * math.pi * k / 12
        x, z = math.sin(a) * 4.0, -math.cos(a) * 4.0
        hgt = 4 if k % 3 == 0 else 3
        lean = 18 if k % 2 else 34
        x, z = x * 1.08, z * 1.08
        th = head.cube((x - 0.5, hb + 1.6, z - 0.5), (1, hgt, 1), -0.08, (math.cos(a) * -lean, 0, math.sin(a) * -lean), (x, hb + 1.6, z))
        toon(th, THORN, tip="#8a7aa0", grad=(0.0, 1.0))
        for f in sides(th):
            with paint(f) as p:
                W, H = p.img.width, p.img.height
                for y in range(H // 2):
                    for x_ in range(W):
                        if abs(x_ + 0.5 - W / 2) > (y + 1) * W / H:
                            p.px(x_, y, CLEAR)
    gem = head.cube((-0.5, hb + 1.6, -4.75), (1, 2, 1), 0.05, (0, 45, 0), (0, hb + 2.6, -4.25))
    for f in gem.faces:
        with paint(f) as p:
            p.vgrad(SOUL_L, SOUL).rect(0.2, 0.3, 0.45, 0.9, "#ffffff")
    # charms hanging from the brim on silver threads: tears and a little moon
    for k, (x, z, ln) in enumerate(((-5.6, -2.5, 3), (5.8, -1.5, 4), (-3.0, 5.2, 3), (3.5, 5.0, 2), (-6.2, 1.5, 2))):
        th = head.cube((x - 0.5, hb - ln, z - 0.5), (1, ln, 1), -0.42)
        toon(th, SILVER_N)
        if k == 4:
            mo = head.cube((x - 0.5, hb - ln - 1, z - 0.5), (1, 1, 1), -0.05, (0, 0, 45), (x, hb - ln - 0.5, z))
            silver(mo)
        else:
            crystal(head, (x, hb - ln - 1.3, z), 0.8)

    # ---------------------------------------------------------------- the staff: black wood, a crescent, a weeping crystal
    wb = rig.weapon
    sx_, sz_ = rig.hx, -4.6  # held out before her in curled claws
    shaft = wb.cube((sx_ - 0.5, 4.0, sz_ - 0.5), (1, 23, 1), 0.08)
    bark(shaft, "#1c1620", "#3a3050")
    ferrule = wb.cube((sx_ - 0.5, 3.0, sz_ - 0.5), (1, 1, 1), 0.22)
    silver(ferrule)
    spike = wb.cube((sx_ - 0.5, 1.2, sz_ - 0.5), (1, 2, 1), -0.3, (0, 45, 0), (sx_, 2, sz_))
    toon_metal(spike, SILVER_N)
    wrap = wb.cube((sx_ - 0.5, 11.0, sz_ - 0.5), (1, 5, 1), 0.2)
    toon(wrap, "#3a2a48")
    for f in sides(wrap):
        with paint(f) as p:
            for y in np.arange(0, p.h, 0.6):
                p.line([(0, y), (p.w, y + 0.4)], "#5a4a6a")
    for y, inf in ((7, 0.22), (10.5, 0.28), (16.0, 0.28), (22, 0.22)):
        rg = wb.cube((sx_ - 0.5, y, sz_ - 0.5), (1, 1, 1), inf)
        silver(rg)
        hollow(rg)
    for k, (y, dx, dz) in enumerate(((8.5, 0.5, 0), (19, -0.5, 0.2), (25, 0.4, -0.3))):  # gnarled knots
        kn = wb.cube((sx_ - 0.5 + dx, y, sz_ - 0.5 + dz), (1, 1, 1), -0.1)
        bark(kn, "#2a2030", "#3a3050")
    top_pt = chain_up(wb, (sx_, 26.8, sz_), [
        (1, 3, 1, (0, 0, -14), 0.08), (1, 3, 1, (0, 0, 9), 0.08), (1, 3, 1, (-5, 0, -12), 0.08)],
        lambda c, i: bark(c, "#1c1620", "#3a3050"))
    for sgn, y0 in ((1, 23.5), (-1, 26.0)):  # two thorny twigs branching off
        tw = wb.cube((sx_ - 0.5, y0, sz_ - 0.5), (1, 3, 1), -0.25, (0, 0, sgn * 45), (sx_, y0, sz_))
        toon(tw, "#1c1620", tip="#4a3a5a")
    collar_ = wb.cube((top_pt[0] - 1, top_pt[1] - 0.6, top_pt[2] - 1), (2, 1, 2), 0.05)
    silver(collar_)
    hollow(collar_)
    # the crescent: a silver moon, horns up, cradling the crystal
    cx, cy, cz = top_pt[0], top_pt[1] + 3.0, top_pt[2]
    r = 3.0
    for phi in range(-120, 121, 15):
        a = math.radians(phi)
        thick = 1.0 - abs(phi) / 120 * 0.55
        for rr, sz in ((r, 0.0), (r - 0.7, -0.15)):
            if rr < r and abs(phi) > 75:
                continue
            qx, qy = cx + rr * math.sin(a), cy - rr * math.cos(a)
            seg = wb.cube((qx - 0.75, qy - 0.5, cz - 0.5), (2, 1, 1), -0.5 * (1 - thick) + sz - 0.05, (0, 0, -phi), (qx, qy, cz))
            for f in seg.faces:
                with paint(f) as p:
                    p.vgrad(mix(SILVER_N, "#ffffff", 0.45), shade(SILVER_N, 0.7))
                    if f is seg.front or f is seg.back:
                        p.rect(0, 0, p.w, 0.25, "#ffffff")
            if rr == r and abs(phi) in (45, 90):
                dot = wb.cube((qx - 0.5, qy - 0.5, cz - 0.75), (1, 1, 1), -0.3)
                for f in dot.faces:
                    with paint(f) as p:
                        p.fill(SOUL).rect(0.3, 0.3, 0.5, 0.5, "#ffffff")
    for sgn in (-1, 1):  # the horns end in fine points
        a = math.radians(sgn * 128)
        qx, qy = cx + r * math.sin(a), cy - r * math.cos(a)
        pt = wb.cube((qx - 0.5, qy - 0.3, cz - 0.5), (1, 2, 1), -0.33, (0, 0, sgn * -38), (qx, qy, cz))
        toon_metal(pt, SILVER_N)
    # the weeping crystal, held in the bowl of the moon, tears falling from it
    cr = wb.cube((cx - 1, cy - 1.6, cz - 1), (2, 4, 2), -0.2, (0, 45, 0), (cx, cy, cz))
    for f in cr.faces:
        with paint(f) as p:
            p.vgrad(mix(SOUL, "#ffffff", 0.6), SOUL_D)
            p.line([(0.5, 0), (0.5, p.h)], "#ffffff").line([(1.4, 0.4), (1.4, p.h - 0.4)], mix(SOUL, "#ffffff", 0.35))
            p.rect(0.9, p.h - 1.0, 1.1, p.h, SOUL_L)
    cp = wb.cube((cx - 0.5, cy + 2.0, cz - 0.5), (1, 1, 1), -0.2, (0, 45, 0), (cx, cy + 2.5, cz))
    for f in cp.faces:
        with paint(f) as p:
            p.fill(mix(SOUL, "#ffffff", 0.5))
    crystal(wb, (cx + 0.1, cy - 4.3, cz - 0.9), 0.8)  # a falling tear

    # ---------------------------------------------------------------- the lantern: a soul caught in a silver cage
    ob = rig.offhand
    hx, hy, hz = rig.ox, rig.hy - 2.2, -1.2
    link = ob.cube((hx - 0.5, hy - 5, hz - 0.5), (1, 5, 1), -0.33, (-58, 0, 0), (hx, hy, hz))
    silver(link)
    for f in sides(link):
        with paint(f) as p:
            for y in np.arange(0, p.h, 0.8):
                p.rect(0, y, p.w, y + 0.2, IRON)
    a = math.radians(58)
    lx, ly, lz = hx, hy - 4.7 * math.cos(a), hz - 4.7 * math.sin(a)
    ring = ob.cube((lx - 0.5, ly - 0.8, lz - 0.5), (1, 1, 1), -0.15)
    silver(ring)
    for f in sides(ring):
        with paint(f) as p:
            p.clear(0.35, 0.35, 0.65, 0.65)
    t = ly - 0.8
    for (w, h, dy, inf) in ((1, 1, -1.0, 0.1), (3, 1, -2.0, 0.1)):
        cap = ob.cube((lx - w / 2, t + dy, lz - w / 2), (w, h, w), inf)
        toon_metal(cap, IRON, SILVER_N)
    with paint(cap.top) as p:
        p.rect(0.4, 0.4, p.w - 0.4, p.h - 0.4, shade(IRON, 1.3))
    for dx in (-1, 1):  # little silver crescents at the roof's corners
        for dz in (-1, 1):
            fin = ob.cube((lx + dx * 1.5 - 0.5, t - 1.6, lz + dz * 1.5 - 0.5), (1, 1, 1), -0.3)
            silver(fin)
    cage_bot = t - 5.6
    for dx in (-1, 1):
        for dz in (-1, 1):
            bar = ob.cube((lx + dx - 0.5, cage_bot, lz + dz - 0.5), (1, 4, 1), -0.3)
            toon_metal(bar, SILVER_N)
    hoop = ob.cube((lx - 1.5, cage_bot + 1.5, lz - 1.5), (3, 1, 3), -0.05)  # a hoop round the cage
    for f in hoop.faces:
        with paint(f) as p:
            p.clear()
            if f in sides(hoop):
                p.rect(0, 0.35, p.w, 0.65, SILVER_N)
                for x in (0.5, p.w / 2, p.w - 0.5):
                    p.rect(x - 0.12, 0.2, x + 0.12, 0.8, shade(SILVER_N, 0.75))
    soul = ob.cube((lx - 1, cage_bot + 0.3, lz - 1), (2, 3, 2), -0.1)
    flame(soul, SOUL, "#f0fcff")
    with paint(soul.front) as p:  # the trapped soul's face, mouth open in a soundless wail
        p.rect(0.4, 1.0, 0.75, 1.35, SOUL_D).rect(1.25, 1.0, 1.6, 1.35, SOUL_D).ellipse(0.75, 1.7, 1.25, 2.4, SOUL_D)
    wisp_ = ob.cube((lx - 0.5, cage_bot + 3.0, lz - 0.5), (1, 1, 1), -0.25)
    flame(wisp_, SOUL, "#ffffff")
    base_ = ob.cube((lx - 1.5, cage_bot - 1, lz - 1.5), (3, 1, 3), 0.1)
    toon_metal(base_, IRON, SILVER_N)
    drip = ob.cube((lx - 0.5, cage_bot - 2, lz - 0.5), (1, 1, 1), -0.25, (0, 45, 0), (lx, cage_bot - 1.5, lz))
    silver(drip)
    # ---------------------------------------------------------------- tear-drop crystals drifting about her
    for at, s in (((-9.0, 21.0, 1.0), 1.3), ((8.8, 25.0, 1.5), 1.2), ((7.2, 33.5, 3.5), 1.0),
                  ((-8.2, 12.0, 2.5), 1.0), ((-3.0, 37.0, 6.5), 0.9), ((2.0, 8.0, 7.5), 1.1)):
        crystal(body, at, s)
        x, y, z = at
        halo = body.cube((x - 0.5, y - 0.9, z - 0.5), (1, 1, 1), -0.35, (0, 45, 0), (x, y - 0.4, z))
        for f in halo.faces:
            with paint(f) as p:
                p.fill(mix(SOUL, "#ffffff", 0.3))
    return m


def rgba_(color):
    from modelkit import rgba
    return rgba(color)
