"""v11.12 boss: the Dominion Authority, the high angel of the Slane Theocracy, rebuilt in full (all art is original).

Built on the same frame as `monsters.angel("dominion_authority", ...)` (the same `Rig` call: the same bones, parents
and pivots, with the wing bones `rightWing` and `leftWing`), so its animations (idle, walk, attack, cast, wings) and
the boss moves drive it.

A faceless angel of white and gold plate: a smooth mask under a crested helm with swept cheek wings, a gold gorget
with spikes, a cuirass of layered plates edged in gold with a glowing sun on the breast and rows of glowing holy
runes, a belt with a radiant buckle, tassets, a violet tabard (front and back) hemmed in gold and runed, great
pauldrons of three lames with a spike, vambraces with couters, gauntlets with finger plates, cuisses, winged knee
cops, greaves and sabatons - rune lines glowing along every limb. Above and behind the head a radiant halo: a small
ring floating over the helm and a great ring with twelve rays behind it. On the wing bones, four layers of white
feathers on each side, fanned from a gold wing arm, every tip glowing gold. In its right hand a great sceptre: a
white haft banded in gold, a gold socket and crescent cradle holding a glowing holy sun ringed with rays and orbiting
sparks; in its left palm a small floating orb of light.
"""
from __future__ import annotations

import math

import numpy as np

from modelkit import shade, mix
from companions import GOLD, GOLD_L, GOLD_D, paint, toon, toon_metal, toon_hair, pixel_shade, hollow, sides, grip, _rot
from monsters import Rig, RUNE_GLYPHS

KEY = "dominion_authority"

ARMOUR = "#e8e4ec"   # the plate (the old model's colour)
CLOTH = "#5a3a8a"    # the tabard (the old model's colour)
GLOW = "#ffe48a"     # the holy light (the old model's glow)
GLOW_H = "#fff6c8"   # its white-hot core
GLOW_D = "#e0a830"   # its deeper halo
WHITE = "#fbfaf6"
PLATE_D = "#b9b2c4"  # shaded plate between layers
CLOTH_L = "#7a58b0"
CLEAR = (0, 0, 0, 0)


def square(*cubes):
    for c in cubes:
        if not c.rotation:
            c.rotation, c.pivot = (0, 0, 0), tuple(c.origin)
    return cubes[0] if len(cubes) == 1 else cubes


# ------------------------------------------------------------------------------------------ materials
def rune(p, x, y, k=0, cell=0.4, color=GLOW):
    """One small glowing glyph with its top-left at (x, y) units."""
    g = RUNE_GLYPHS[k % len(RUNE_GLYPHS)]
    for j, row in enumerate(g):
        for i, ch in enumerate(row):
            if ch == "X":
                p.rect(x + i * cell, y + j * cell, x + (i + 1) * cell, y + (j + 1) * cell, color)


def runes_row(p, y, k0=0, color=GLOW, x0=0.3, x1=None, step=1.6):
    x1 = p.w if x1 is None else x1
    x, k = x0, k0
    while x + 1.2 <= x1:
        rune(p, x, y, k, 0.4, color)
        x += step
        k += 1


def plate(c, base=ARMOUR, edge=GOLD, rim=0.3, seed=0):
    """Polished plate: lit metal, a gold edge along the top and sides, a dark gold line under."""
    toon_metal(c, base)
    for f in sides(c):
        with paint(f) as p:
            if p.h >= 1 and p.w >= 1:
                p.rect(0, 0, p.w, rim, mix(edge, "#ffffff", 0.3)).rect(0, p.h - rim, p.w, p.h, shade(edge, 0.72))
                p.rect(0, 0, rim * 0.7, p.h, edge).rect(p.w - rim * 0.7, 0, p.w, p.h, shade(edge, 0.85))
    return c


def gold(c):
    toon_metal(c, GOLD)
    return c


def glow(c, core=GLOW_H, halo=GLOW):
    """Light: a white-hot heart fading to gold at the edges."""
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, core, light=1.0, span=0.8, base=0.6, edge=1.2, dither=False)
            W, H = p.img.width, p.img.height
            for x in range(W):
                for y in (0, H - 1):
                    p.px(x, y, halo)
            for y in range(H):
                for x in (0, W - 1):
                    p.px(x, y, halo)
    return c


def ray(bone, centre, length, angle_deg, width=1, depth=1, plane="xy", base=None):
    """A thin spike of light starting `base` from the centre and running out `length`, turned by `angle` (0 = up)."""
    cx, cy, cz = centre
    a = math.radians(angle_deg)
    off = base or 0
    # the spike's own centre, along the direction (sin a, cos a)
    mid = off + length / 2
    px, py = cx - math.sin(a) * mid, cy + math.cos(a) * mid  # z-rotation turns +y towards -x for positive angles
    c = bone.cube((px - width / 2, py - length / 2, cz - depth / 2), (width, length, depth), 0.0, (0, 0, angle_deg), (px, py, cz))
    for f in c.faces:
        with paint(f) as p:
            p.vgrad(GLOW_H, GLOW)
            if f in sides(c):
                p.rect(0, p.h * 0.6, p.w, p.h, GLOW_D)
    return c


# ------------------------------------------------------------------------------------------ the head
def head(rig):
    sk = rig.skull
    toon_metal(sk, ARMOUR)
    with paint(sk.front) as p:  # a smooth faceless mask: only a gold brow, a glowing sun at its heart and fine lines
        cx = p.w / 2
        p.vgrad(shade(ARMOUR, 1.08), shade(ARMOUR, 0.9))
        p.rect(0, 0, p.w, 0.5, GOLD).rect(0, 0.5, p.w, 0.7, GOLD_D)
        p.ellipse(1.0, 2.2, p.w - 1.0, p.h - 0.4, shade(ARMOUR, 0.84), outline=GOLD_D)  # a smooth blank mask
        p.line([(cx, 0.7), (cx, 2.4)], GOLD_D)
        p.line([(1.6, 3.4), (cx - 0.6, 4.0), (cx, 4.2), (cx + 0.6, 4.0), (p.w - 1.6, 3.4)], PLATE_D)
        p.poly([(cx, 1.0), (cx + 0.55, 1.6), (cx, 2.2), (cx - 0.55, 1.6)], GLOW)
        p.px(p.p(cx) - 1, p.p(1.6) - 1, GLOW_H)
        p.rect(0.3, p.h - 1.2, p.w - 0.3, p.h - 0.7, GOLD)
        p.rect(0.3, p.h - 0.7, p.w - 0.3, p.h, GOLD_D)
    for f in (sk.right, sk.left, sk.back):
        with paint(f) as p:
            p.rect(0, 0, p.w, 0.5, GOLD).rect(0, p.h - 1.0, p.w, p.h, GOLD)
    with paint(sk.back) as p:
        runes_row(p, 2.6, 0, GLOW, 1.0, p.w - 0.5, 1.6)

    top = sk.origin[1] + sk.size[1]
    # the helm: a crown band round the brow and a tall crest from front to back
    band = rig.head.cube((-3.5, top - 2.4, -3.5), (7, 2, 7), 0.45)
    plate(band, ARMOUR, GOLD)
    hollow(band)
    with paint(band.front) as p:
        p.clear(p.w * 0.3, 0.5, p.w * 0.7, p.h)  # leaves the brow sun showing
    crest = rig.head.cube((-0.5, top + 0.1, -3.6), (1, 3, 7), 0.15)
    plate(crest, ARMOUR, GOLD, 0.4)
    for f in (crest.right, crest.left):
        with paint(f) as p:
            p.rect(0, p.h * 0.45, p.w, p.h * 0.6, GLOW)
    sw = rig.head.cube((-0.5, top + 1.4, 1.8), (1, 4, 2), 0.1, (-30, 0, 0), (0, top + 1.4, 2.5))  # the crest sweeps back
    plate(sw, ARMOUR, GOLD, 0.4)
    sw2 = rig.head.cube((-0.5, top + 3.4, 3.3), (1, 3, 1), 0.1, (-55, 0, 0), (0, top + 3.4, 3.8))
    glow(sw2)
    # cheek wings: three swept gold-edged feathers on each side of the helm
    for sx in (-1, 1):
        for k in range(3):
            c = rig.head.cube((sx * 3.9 - 0.5, top - 3.4 + k * 0.2, -1.4 - k * 0.2 + 1.2), (1, 2, 3 - (k > 1)), 0.0,
                              (0, sx * (18 + k * 12), sx * (-8 - k * 6)), (sx * 3.8, top - 2, 0.5))
            plate(c, ARMOUR if k < 2 else WHITE, GOLD, 0.25)
        pl = rig.head.cube((sx * 3.5 - 0.5, 27.0, -2.2), (1, 3, 5), 0.3)  # a cheek plate and its jaw guard
        square(pl)
        plate(pl, ARMOUR, GOLD)
        rn = rig.head.cube((sx * 3.5 - 0.5, 27.0, -2.2), (1, 1, 1), 0.0)
        square(rn)
    gorget = rig.head.cube((-3, 26.4, -2.4), (6, 2, 5), 0.55)  # the gorget round the neck
    plate(gorget, ARMOUR, GOLD)
    hollow(gorget)
    for sx in (-1, 1):
        sp = rig.head.cube((sx * 3.2 - 0.5, 26.4, -2.0), (1, 3, 1), 0.0, (0, 0, sx * -28), (sx * 3.2, 27.0, -1.5))
        gold(sp)
    gem = rig.head.cube((-0.5, 26.4, -3.0), (1, 1, 1), 0.15)
    glow(gem)
    halo(rig)


def halo(rig):
    """A great radiant ring behind the head: sixteen overlapping arcs of light with a ring of short rays about it,
    and four pinnacles of light floating over the helm."""
    top = rig.skull.origin[1] + rig.skull.size[1]
    cx, cy, cz = 0.0, top - 1.0, 4.2
    r = 5.6
    n = 16
    for k in range(n):
        a = 2 * math.pi * k / n
        mx, my = cx + r * math.cos(a), cy + r * math.sin(a)
        c = rig.head.cube((mx - 0.5, my - 1.5, cz - 0.5), (1, 3, 1), 0.0, (0, 0, math.degrees(a)), (mx, my, cz))
        glow(c, GLOW_H, GLOW)
    for k in range(n):  # short rays between and beyond the arcs
        a = 2 * math.pi * (k + 0.5) / n
        mid = r + 1.0 + (0.6 if k % 2 else 0.0)
        ln = 2 if k % 2 else 1
        mx, my = cx + mid * math.cos(a), cy + mid * math.sin(a)
        c = rig.head.cube((mx - 0.5, my - ln / 2, cz - 0.5), (1, ln, 1), 0.0, (0, 0, math.degrees(a) - 90), (mx, my, cz))
        for fc in c.faces:
            with paint(fc) as p:
                p.vgrad(GLOW_H, GLOW_D)
    for sx in (-1, 1):  # pinnacles of light over the helm
        glow(rig.head.cube((sx * 2.4 - 0.5, top + 4.2, -0.5), (1, 1, 1), -0.15, (0, 0, 45), (sx * 2.4, top + 4.5, 0)))


# ------------------------------------------------------------------------------------------ the body
def torso(rig):
    f = rig.front
    # the cuirass over the torso: white, edged in gold, a glowing sun on the breast and runes down the sides
    bp = rig.body.cube((-4.5, 18.0, -2.5), (9, 9, 5), 0.5)
    plate(bp, ARMOUR, GOLD, 0.35)
    with paint(bp.front) as p:
        cx = p.w / 2
        p.vgrad(shade(ARMOUR, 1.1), shade(ARMOUR, 0.88))
        p.rect(0, 0, p.w, 0.4, GOLD_L).rect(0, p.h - 0.4, p.w, p.h, GOLD_D)
        p.rect(0, 0, 0.35, p.h, GOLD).rect(p.w - 0.35, 0, p.w, p.h, GOLD)
        p.poly([(0.4, 0.4), (cx - 0.5, 0.4), (cx - 0.5, 2.0), (1.8, 2.6)], WHITE)  # the pectorals, ridged
        p.poly([(p.w - 0.4, 0.4), (cx + 0.5, 0.4), (cx + 0.5, 2.0), (p.w - 1.8, 2.6)], WHITE)
        p.line([(0.4, 2.6), (cx - 0.5, 2.0)], GOLD_D)
        p.line([(p.w - 0.4, 2.6), (cx + 0.5, 2.0)], GOLD_D)
        p.line([(cx, 3.6), (cx, p.h - 0.4)], GOLD)
        p.ellipse(cx - 1.6, 1.6, cx + 1.6, 4.4, GOLD_D)  # the sun's ring
        p.ellipse(cx - 1.25, 1.95, cx + 1.25, 4.05, GLOW)
        p.ellipse(cx - 0.6, 2.6, cx + 0.6, 3.4, GLOW_H)
        for a in range(8):  # its rays
            t = a * math.pi / 4
            p.line([(cx + 1.7 * math.cos(t), 3.0 + 1.7 * math.sin(t)), (cx + 2.2 * math.cos(t), 3.0 + 2.2 * math.sin(t))], GLOW)
        for sx in (-1, 1):  # glowing rune columns down each flank
            for k in range(2):
                rune(p, cx + sx * 3.0 - 0.4, 4.9 + k * 1.7, k + (sx > 0) * 2, 0.4, GLOW)
    with paint(bp.back) as p:
        cx = p.w / 2
        p.vgrad(shade(ARMOUR, 1.05), shade(ARMOUR, 0.85))
        p.rect(0, 0, p.w, 0.4, GOLD_L).rect(0, p.h - 0.4, p.w, p.h, GOLD_D)
        p.rect(cx - 0.3, 0, cx + 0.3, p.h, GOLD)
        for k in range(4):
            rune(p, cx - 2.8, 0.8 + k * 2.0, k, 0.4, GLOW)
            rune(p, cx + 1.6, 0.8 + k * 2.0, k + 2, 0.4, GLOW)
    for fc in (bp.right, bp.left):
        with paint(fc) as p:
            p.rect(0, p.h * 0.45, p.w, p.h * 0.45 + 0.3, GLOW_D)
    # layered lames under the breastplate: three bands round the waist, a gold-edged tassetted belt
    for i, (y, inf) in enumerate(((16.2, 0.42), (14.8, 0.5), (13.8, 0.38))):
        wl = rig.body.cube((-4.5, y, -2.5), (9, 2 if i == 0 else 1 + (i == 1), 5), inf)
        plate(wl, ARMOUR if i != 1 else PLATE_D, GOLD, 0.25)
    belt = rig.body.cube((-4.5, 15.5, -2.5), (9, 1, 5), 0.62)
    gold(belt)
    with paint(belt.front) as p:
        runes_row(p, 0.2, 0, "#7a4a00", 0.4, p.w - 0.4, 1.3)
    buckle = rig.body.cube((-1.0, 14.8, -3.5), (2, 3, 1), 0.2, (0, 0, 45), (0, 16.3, -3.0))
    gold(buckle)
    glow(rig.body.cube((-0.5, 15.8, -3.9), (1, 1, 1), 0.1, (0, 0, 45), (0, 16.3, -3.4)))
    # tassets: three hanging lames at each side of the front, overlapping, and a hip guard
    for sx in (-1, 1):
        for i, (ln, dx, rz) in enumerate(((7, 2.6, -6), (6, 1.0, -3), (5, 3.8, -12))):
            t = rig.body.cube((sx * dx - 1 - (0.5 if dx > 3 else 0), 14.8 - ln, -3.2 - i * 0.12), (2 if dx < 3 else 1 + 1, ln, 1), 0.0,
                              (-5 - i * 3, 0, sx * rz), (sx * dx, 14.8, -2.9))
            plate(t, ARMOUR if i != 1 else PLATE_D, GOLD, 0.25)
            with paint(t.front) as p:
                p.line([(p.w / 2, 0.8), (p.w / 2, p.h - 0.8)], GLOW)
        hg = rig.body.cube((sx * 5.2 - 0.5, 13.0, -2.0), (1, 4, 4), 0.1, (0, 0, sx * 8), (sx * 5, 17, 0))
        plate(hg, ARMOUR, GOLD)
    # the tabard: violet cloth hanging at front and back from the belt, hemmed in gold, a glowing rune on it
    for z, ln, w_, name in ((-3.1, 11, 4, "front"), (2.9, 9, 5, "back")):
        t = rig.body.cube((-w_ / 2, 16 - ln, z - 0.5), (w_, ln, 1), 0.1, (-4 if z < 0 else 4, 0, 0), (0, 16, z))
        toon(t, CLOTH)
        for fc in (t.front, t.back):
            with paint(fc) as p:
                p.rect(0, 0, 0.3, p.h, GOLD).rect(p.w - 0.3, 0, p.w, p.h, GOLD)
                p.rect(0, p.h - 1.2, p.w, p.h - 0.9, GOLD_D).rect(0, p.h - 0.9, p.w, p.h, GOLD)
                for x in range(0, p.img.width, 2):
                    p.px(x, p.img.height - 1, GOLD_D)
                for k in range(1, int(p.w)):
                    p.line([(k, 0.4), (k, p.h - 1.4)], shade(CLOTH, 0.88))
                p.ellipse(p.w / 2 - 0.9, 1.6, p.w / 2 + 0.9, 3.4, GOLD)
                p.ellipse(p.w / 2 - 0.5, 2.0, p.w / 2 + 0.5, 3.0, GLOW)
                for k in range(3):
                    rune(p, p.w / 2 - 0.4, 3.9 + k * 1.5, k, 0.4, GLOW_D if k else GLOW)
    # the inner cloth skirt of the old model, kept: hemmed in gold now
    for c in rig.body.cubes:
        if c.size == (9, 7, 5) and abs(c.inflate - 0.4) < 1e-6:
            with paint(c.front) as p:
                p.rect(0, p.h - 0.6, p.w, p.h, GOLD)
            for fc in (c.right, c.left, c.back):
                with paint(fc) as p:
                    p.rect(0, p.h - 0.6, p.w, p.h, GOLD)
    # the rune glow along the old torso's sides
    with paint(rig.torso.front) as p:
        p.rect(0, 0, p.w, 0.3, GOLD)


def arms(rig):
    for limb, sx in zip(rig.arm_l, (-1, 1)):
        b = limb.bone
        cx = limb.x0 + limb.w / 2
        # pauldron: three lames fanning down over the arm, a ridged crown, a gold spike and a glowing rune
        for i in range(3):
            y = limb.y1 - 2.4 - i * 1.3
            c = b.cube((limb.x0 - 1.0, y, limb.z0 - 1.0), (5, 2 if i == 0 else 1, 5), 0.3 - 0.04 * i, (0, 0, sx * (12 + 8 * i)), (cx, y + 2, 0))
            plate(c, ARMOUR if i != 1 else PLATE_D, GOLD, 0.3)
            if i == 0:
                with paint(c.top) as p:
                    p.rect(p.w / 2 - 0.4, 0, p.w / 2 + 0.4, p.h, GOLD)
        dome = b.cube((limb.x0 - 0.5, limb.y1 - 1.2, limb.z0 - 0.5), (4, 2, 4), 0.1, (0, 0, sx * 10), (cx, limb.y1 - 0.5, 0))
        plate(dome, ARMOUR, GOLD, 0.35)
        spike = b.cube((cx + sx * 1.2 - 0.5, limb.y1 + 0.4, -0.5), (1, 3, 1), 0.0, (0, 0, sx * 28), (cx + sx * 1.2, limb.y1 + 0.4, 0))
        gold(spike)
        with paint(spike.front) as p:
            p.rect(0, p.h * 0.4, p.w, p.h, GOLD_L)
        g = b.cube((cx + sx * 2.8 - 0.5, limb.y1 - 3.8, -0.5), (1, 1, 1), 0.0, (0, 0, sx * 22), (cx + sx * 2.5, limb.y1 - 2, 0))
        glow(g)
        # rerebrace and couter: a band at the upper arm, a winged elbow cop
        rer = b.cube((limb.x0, limb.y1 - 8.2, limb.z0), (3, 4, 3), 0.35)
        square(rer)
        plate(rer, ARMOUR, GOLD, 0.3)
        for fc in sides(rer):
            with paint(fc) as p:
                p.line([(p.w / 2, 0.8), (p.w / 2, p.h - 0.8)], GLOW)
        cop = b.cube((limb.x0 - 0.5, limb.y1 - 9.8, limb.z0 - 0.5), (4, 2, 4), 0.15, (0, 45, 0), (cx, limb.y1 - 9, 0))
        gold(cop)
        wing_ = b.cube((cx + sx * 1.6 - 0.5, limb.y1 - 10.4, 0.3), (1, 3, 2), 0.0, (-20, 0, sx * 12), (cx + sx * 1.6, limb.y1 - 8.6, 1.0))
        plate(wing_, WHITE, GOLD, 0.25)
        # vambrace with a flared gold cuff, glowing runes; gauntlet: knuckle plate, finger plates, thumb
        vam = b.cube((limb.x0, limb.y0 + 0.2, limb.z0), (3, 4, 3), 0.4)
        square(vam)
        plate(vam, ARMOUR, GOLD, 0.3)
        for fc in sides(vam):
            with paint(fc) as p:
                p.line([(p.w / 2, 0.9), (p.w / 2, p.h - 0.9)], GLOW)
                p.px(p.p(p.w / 2) - 1, p.p(1.4), GLOW_H)
        cuff = b.cube((limb.x0 - 0.3, limb.y0 + 4.0, limb.z0 - 0.3), (4, 1, 4), 0.35)
        square(cuff)
        gold(cuff)
        hollow(cuff)
        fing = b.cube((limb.x0 + 0.2, limb.y0 - 1.0, limb.z0 - 0.2), (3, 1, 3), 0.12)
        square(fing)
        plate(fing, WHITE, GOLD, 0.25)
        for k in range(3):
            fp = b.cube((limb.x0 + 0.1 + k, limb.y0 - 2.0, limb.z0 - 0.6), (1, 1, 1), 0.0)
            square(fp)
            plate(fp, ARMOUR, GOLD, 0.2)
        thumb = b.cube((cx + sx * 1.2 - 0.5, limb.y0 - 0.5, limb.z0 + 1.2), (1, 1, 1), 0.0, (0, 0, 0), (cx, limb.y0, 0))
        plate(thumb, ARMOUR, GOLD, 0.2)
    # the left hand holds a small orb of light that floats above the palm
    ob = rig.offhand
    orb = ob.cube((rig.ox - 1, rig.hy + 1.4, rig.arm_l[1].z0 - 3.5), (2, 2, 2), 0.1)
    glow(orb)
    for k in range(4):
        a = k * math.pi / 2
        sp = ob.cube((rig.ox + 2.2 * math.cos(a) - 0.5, rig.hy + 2.4 + (k % 2) * 0.8, rig.arm_l[1].z0 - 2.5 + 2.2 * math.sin(a) - 0.5), (1, 1, 1), -0.25)
        glow(sp)
    ring = ob.cube((rig.ox - 2, rig.hy + 2.0, rig.arm_l[1].z0 - 4.5), (4, 1, 4), -0.2)
    for fc in ring.faces:
        with paint(fc) as p:
            p.fill(GLOW)
    with paint(ring.top) as p:
        p.clear(0.5, 0.5, p.w - 0.5, p.h - 0.5)
    with paint(ring.bottom) as p:
        p.clear(0.5, 0.5, p.w - 0.5, p.h - 0.5)


def legs(rig):
    for limb, sx in zip(rig.leg_l, (-1, 1)):
        b = limb.bone
        cx = limb.x0 + limb.w / 2
        # cuisse: a long thigh plate, gold-edged, a glowing line; a flared lower edge
        cu = b.cube((limb.x0, 8.0, limb.z0), (4, 6, 4), 0.38)
        square(cu)
        plate(cu, ARMOUR, GOLD, 0.3)
        with paint(cu.front) as p:
            p.line([(p.w / 2, 0.9), (p.w / 2, p.h - 1.2)], GLOW)
            rune(p, p.w / 2 - 0.4, 1.2, sx + 1, 0.4)
        # the knee cop: a diamond gold plate with a spike and wings
        kn = b.cube((limb.x0 - 0.2, 5.6, limb.z0 - 0.7), (4, 3, 2), 0.3, (0, 0, 0), (cx, 7, 0))
        square(kn)
        plate(kn, ARMOUR, GOLD, 0.3)
        glow(b.cube((cx - 0.5, 6.3, limb.z0 - 1.5), (1, 1, 1), 0.0, (0, 0, 45), (cx, 6.8, limb.z0 - 1)))
        ksp = b.cube((cx - 0.5, 8.2, limb.z0 - 1.4), (1, 2, 1), -0.05, (-35, 0, 0), (cx, 8.2, limb.z0 - 0.6))
        gold(ksp)
        for s2 in (-1, 1):
            kw = b.cube((cx + s2 * 2.2 - 0.5, 5.9, -0.6), (1, 3, 2), 0.0, (0, 0, s2 * 22), (cx + s2 * 2.0, 8.2, 0))
            plate(kw, WHITE, GOLD, 0.25)
        # greave: a tapered plate down the shin, glowing runes up the front; ankle cuff
        gr = b.cube((limb.x0, 1.6, limb.z0), (4, 4, 4), 0.35)
        square(gr)
        plate(gr, ARMOUR, GOLD, 0.3)
        with paint(gr.front) as p:
            p.line([(p.w / 2, 0.6), (p.w / 2, p.h - 0.6)], GLOW)
            p.line([(p.w / 2 - 0.8, 1.2), (p.w / 2, 0.6), (p.w / 2 + 0.8, 1.2)], GLOW)
        for fc in (gr.right, gr.left):
            with paint(fc) as p:
                p.rect(0, p.h * 0.5, p.w, p.h * 0.5 + 0.3, GLOW_D)
        ank = b.cube((limb.x0 - 0.2, 1.2, limb.z0 - 0.2), (4, 1, 4), 0.4)
        square(ank)
        gold(ank)
        hollow(ank)
        # sabaton: a long pointed foot plate with gold toe and ridges
        sa = b.cube((limb.x0, 0, limb.z0 - 1.8), (4, 2, 4), 0.25)
        square(sa)
        plate(sa, ARMOUR, GOLD, 0.3)
        toe = b.cube((cx - 1, 0, limb.z0 - 2.8), (2, 1, 1), 0.1)
        square(toe)
        gold(toe)
        with paint(sa.front) as p:
            p.rect(0, p.h - 0.3, p.w, p.h, GOLD_D)
        heel = b.cube((limb.x0 + 0.5, 0, limb.z0 + 3.4), (3, 2, 1), 0.1)
        square(heel)
        plate(heel, ARMOUR, GOLD, 0.25)


# ------------------------------------------------------------------------------------------ wings
def wings(rig):
    """Four layers of white feathers fanned from a gold wing arm, every tip glowing gold."""
    z0 = rig.back + 0.5
    tip = mix(GLOW, "#ffffff", 0.35)
    # (feathers, shortest, longest, first angle, last angle, depth behind, y-tilt)
    rows = (
        (5, 7, 9, 12, 66, 0.0),     # coverts
        (6, 10, 13, 8, 78, 0.6),    # secondaries
        (6, 13, 17, 6, 88, 1.2),    # primaries
        (5, 11, 15, 22, 96, 1.8),   # the long under-feathers
    )
    for sx in (-1, 1):
        wing = rig.rwing if sx < 0 else rig.lwing
        root = np.array([sx * 2.2, rig.top - 3.0, z0])
        arm_rot = (0, 0, sx * 52)
        arm = wing.cube((root[0] - 0.5, root[1], root[2] - 0.5), (1, 9, 2), 0.1, arm_rot, tuple(root))
        gold(arm)
        wrist = root + _rot(*arm_rot) @ np.array([0, 9.0, 0])
        glow(wing.cube((wrist[0] - 0.5, wrist[1] - 0.5, wrist[2] - 0.5), (1, 1, 1), 0.3))
        for row, (n, short, long_, a0, a1, dz) in enumerate(rows):
            for i in range(n):
                t = i / max(1, n - 1)
                ang = a0 + (a1 - a0) * t
                length = int(round(long_ - (long_ - short) * abs(t - 0.45) * 1.6))
                length = max(short, min(long_, length))
                f = wing.cube((root[0] - 1, root[1] - 0.5, root[2] - 0.5 + dz), (2, length, 1), 0.0,
                              (-6 - row * 2, sx * -14, sx * ang), (root[0], root[1], root[2] + dz))
                toon_hair(f, WHITE if row % 2 == 0 else ARMOUR, "point", False, row * 9 + i + (4 if sx > 0 else 0), tip, (0.25, 1.0))
                for fc in (f.front, f.back):
                    with paint(fc) as p:
                        p.line([(p.w / 2, 0.3), (p.w / 2, p.h - 1.0)], shade(ARMOUR, 0.82))
                        p.rect(0, p.h - 1.2, p.w, p.h - 0.7, GLOW)
        # a ridge of gold plates along the wing arm
        for k in range(3):
            pt = root + _rot(*arm_rot) @ np.array([0, 2.0 + k * 2.6, 0])
            wp = wing.cube((pt[0] - 1, pt[1] - 0.5, pt[2] - 1.4), (2, 2, 1), 0.0, (0, 0, sx * (52 + k * 4)), tuple(pt))
            plate(wp, GOLD, GOLD_L, 0.3)


# ------------------------------------------------------------------------------------------ the sceptre
def sceptre(rig):
    """A great sceptre: a white haft banded in gold, a gold socket and a cradle of prongs, a holy sun ringed with rays."""
    wb = rig.weapon
    x, zc = rig.hx, rig.hz - 1.0  # the haft's centre line, held in the right hand
    height = 30

    def cube(cx, y, cz, size, inflate=0.0, rotation=None, pivot=None):
        return wb.cube((cx - size[0] / 2, y, cz - size[2] / 2), size, inflate, rotation, pivot)

    haft = cube(x, 0, zc, (1, height, 1), 0.05)
    toon(haft, WHITE, top=0.0, bottom=0.0)
    for fc in sides(haft):
        with paint(fc) as p:
            for y in (3, 8, 15, 22, 28):
                p.rect(0, p.h - y - 0.5, p.w, p.h - y, GOLD).rect(0, p.h - y - 0.7, p.w, p.h - y - 0.5, GOLD_D)
            p.rect(0, p.h - 12.5, p.w, p.h - 7.5, GOLD_D)
            for yy in range(2, int(p.h), 3):
                p.px(p.p(0.5), p.p(yy), GOLD_L)
    gw = cube(x, rig.hy - 2.5, zc, (1, 5, 1), 0.3)
    square(gw)
    grip(gw, "#3a2a50", GOLD)
    cap = cube(x, -0.5, zc, (1, 1, 1), 0.45)
    square(cap)
    gold(cap)
    gold(cube(x, -2.5, zc, (1, 2, 1), 0.0, (0, 45, 0), (x, -0.5, zc)))
    top = height - 1
    for y, inf in ((top - 4, 0.38), (top - 2.6, 0.5), (top - 1.2, 0.3)):  # the socket: gold rings
        r = cube(x, y, zc, (1, 1, 1), inf)
        square(r)
        gold(r)
    cy = top + 4.6  # the sun's centre height
    for dx, dz in ((-1, 0), (1, 0), (0, -1), (0, 1)):  # the cradle: four prongs curving out and in again
        for j, (ln, off, rot, y0) in enumerate(((3, 0.9, 20, 0.5), (3, 1.9, -22, 2.9))):
            px, pz = x + dx * off, zc + dz * off
            gold(cube(px, top + y0, pz, (1, ln, 1), 0.0, (dz * rot, 0, -dx * rot), (px, top + y0, pz)))
    core = cube(x, cy - 1.5, zc, (3, 3, 3), 0.1)
    glow(core, GLOW_H, GLOW)
    for k in range(8):  # eight rays, long and short alternately (the one towards the helm is left out)
        if k == 6:
            continue
        a = k * 45
        ln = 4 if k % 2 == 0 else 3
        r = math.radians(a)
        mid = 2.3 + ln / 2
        px, py = x - math.sin(r) * mid, cy + math.cos(r) * mid
        c = cube(px, py - ln / 2, zc, (1, ln, 1), 0.0, (0, 0, a), (px, py, zc))
        for fc in c.faces:
            with paint(fc) as p:
                p.vgrad(GLOW_H, GLOW)
                if fc in sides(c):
                    p.rect(0, p.h * 0.55, p.w, p.h, GLOW_D)
    for k in range(8):  # a ring of gold about the core
        a = k * 45 + 22.5
        r = math.radians(a)
        px, py = x - math.sin(r) * 2.9, cy + math.cos(r) * 2.9
        gold(cube(px, py - 1.0, zc + 0.9, (1, 2, 1), -0.1, (0, 0, a + 90), (px, py, zc + 0.9)))
    for sxn, syn in ((-5.2, 4.2), (5.2, 4.2), (-5.2, -4.2), (5.2, -4.2)):  # sparks drifting round the sun
        glow(cube(x + sxn, cy + syn - 0.5, zc, (1, 1, 1), -0.2))
    gold(cube(x, cy + 5.8, zc, (1, 2, 1), 0.05, (0, 45, 0), (x, cy + 5.8, zc)))
    for sgn in (-1, 1):  # long violet pennants hanging from the socket
        pn = cube(x + sgn * 1.2, top - 8.5, zc, (1, 7, 1), 0.0, (0, 0, sgn * 6), (x + sgn * 1.0, top - 1.5, zc))
        toon(pn, CLOTH)
        for fc in (pn.front, pn.back):
            with paint(fc) as p:
                p.rect(0, p.h - 0.6, p.w, p.h, GOLD)


def build():
    rig = Rig("dominion_authority", head=(7, 7, 7), torso=(9, 13, 5), arm=(3, 14, 3), leg=(4, 14, 4), gap=0.6, bones=("wings",), arm_drop=2)
    for c in [rig.torso] + rig.arms_c + rig.legs_c:
        toon_metal(c, ARMOUR, GOLD)
    # the old model's inner cloth skirt
    skirt_ = rig.body.cube((-4.5, rig.leg_top - 6, -2.5), (9, 7, 5), 0.4)
    toon(skirt_, CLOTH)
    hollow(skirt_)
    torso(rig)
    head(rig)
    arms(rig)
    legs(rig)
    wings(rig)
    sceptre(rig)
    return rig.m
