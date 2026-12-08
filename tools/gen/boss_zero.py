"""v11.12 boss: Zero, the leader of the Six Arms, rebuilt in full (all art is original).

Built on the same frame as his person in npcs.py (`npcs.build_person("zero", look, dress, bones)` with the same look
and bones), so every bone, parent and pivot is the one his animations already move. Only the dress is new: a bald
monk-warrior built to be imposing, bare to the waist and bulging with muscle:

  * a thick neck, trapezius slopes, a sculpted chest plate with pecs and a ridged stomach, great deltoids, heavy
    upper arms and forearms, and lats flaring on his back;
  * glowing gold tattoos of five beasts, painted over the muscle: a lion's mane on the chest, a falcon with spread
    wings on the back, a panther on the right arm and a rhino on its front, a buffalo on the left arm; gold bands
    round the shoulders and across the brow;
  * baggy martial-arts trousers gathered at the shin, a wide knotted sash with long tails, wrapped forearms and
    shins (cream bandages, criss-crossed, with studded knuckles) and a heavy strand of prayer beads with a gold
    pendant; gold hoops in his ears.

Boxes the cloth hides, and small trims, are kept square (turned by zero degrees) so the rounded style does not spend
the budget on them.
"""
from __future__ import annotations

import math

import numpy as np

import companions as _cmp
import npcs
from modelkit import shade, mix, rgba
from companions import (GOLD, GOLD_L, GOLD_D, paint, toon, toon_metal, toon_leather, hollow, sides, clothe, hair_style)

KEY = "zero"

SKIN = "#b9835a"
TROUSER = "#3a3a44"
TROUSER_D = "#26262e"
SASH = "#22222a"
SASH_R = "#7a2222"
WRAP = "#e9e3cf"
WRAP_D = "#b8b098"
BEAD = "#4a2a1a"
BEAD_L = "#8a5a36"
INK = "#ffe38a"        # the tattoos: a glowing gold core ...
INK_MID = "#ffc83a"
INK_HALO = "#e09a1c"   # ... with a dimmer halo


# ------------------------------------------------------------------------------------------ helpers
def square(*cubes):
    """Keeps boxes square: a turn of zero degrees, so the rounded style does not spend the budget on them."""
    for c in cubes:
        if not c.rotation:
            c.rotation, c.pivot = (0, 0, 0), tuple(c.origin)
    return cubes[0] if len(cubes) == 1 else cubes


def beam(bone, p0, p1, w=1, d=1, inflate=0.0):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    v = p1 - p0
    n = float(np.linalg.norm(v))
    dx, dy, dz = v / n
    a = math.asin(max(-1.0, min(1.0, dz)))
    b = math.atan2(-dx, dy)
    return bone.cube((p0[0] - w / 2, p0[1], p0[2] - d / 2), (w, max(1, int(round(n))), d), inflate=inflate,
                     rotation=(-math.degrees(a), 0.0, -math.degrees(b)), pivot=tuple(p0))


# ---- glowing tattoo glyphs, drawn texel by texel ------------------------------------------------
def seg(a, b):
    (x0, y0), (x1, y1) = a, b
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    return {(int(round(x0 + (x1 - x0) * k / n)), int(round(y0 + (y1 - y0) * k / n))) for k in range(n + 1)}


def path(pts, closed=False, mirror=False):
    out = set()
    pts = list(pts)
    if closed:
        pts = pts + [pts[0]]
    for a, b in zip(pts, pts[1:]):
        out |= seg(a, b)
        if mirror:
            out |= seg((-a[0], a[1]), (-b[0], b[1]))
    return out


def arc(cx, cy, rx, ry, a0, a1, n=24):
    return {(int(round(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)))),
             int(round(cy + ry * math.sin(math.radians(a0 + (a1 - a0) * k / n))))) for k in range(n + 1)}


def dots(pts, mirror=True):
    out = set(pts)
    if mirror:
        out |= {(-x, y) for x, y in pts}
    return out


def stamp(p, glyph, ox, oy, glow=1.0):
    """Draws a glyph (a set of texels about its own centre) at texel (ox, oy): a gold core with a dim halo."""
    pts = {(ox + x, oy + y) for x, y in glyph}
    for x, y in pts:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in pts:
                p.blend(x + dx, y + dy, INK_HALO, 0.45 * glow)
    for x, y in pts:
        p.px(x, y, INK)
    for x, y in pts:  # the warmer inner colour where the strokes are thick
        if sum((x + dx, y + dy) in pts for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) >= 3:
            p.px(x, y, INK_MID)


def lion():
    g = set()
    for k in range(16):  # a mane of flame-shaped spikes round the face
        a = k * 22.5
        r0, r1 = 5.0, 7.6 if k % 2 == 0 else 6.4
        x0, y0 = r0 * math.cos(math.radians(a)), r0 * 1.0 * math.sin(math.radians(a))
        x1, y1 = r1 * math.cos(math.radians(a + 11)), r1 * math.sin(math.radians(a + 11))
        x2, y2 = r0 * math.cos(math.radians(a + 22.5)), r0 * math.sin(math.radians(a + 22.5))
        g |= seg((round(x0), round(y0)), (round(x1), round(y1))) | seg((round(x1), round(y1)), (round(x2), round(y2)))
    g |= path([(-3, -2), (-3, 1), (-2, 4), (0, 5), (2, 4), (3, 1), (3, -2), (1, -3), (-1, -3)], True)  # the face
    g |= path([(-3, -2), (-4, -4)]) | path([(3, -2), (4, -4)])                                         # ears
    g |= dots([(-2, -1), (-1, -1)]) | dots([(0, 1)], False) | path([(0, 1), (0, 3)]) | path([(-2, 3), (0, 3), (2, 3)])
    g |= path([(-1, 4), (-1, 5)]) | path([(1, 4), (1, 5)])
    return g


def panther():
    g = path([(0, -4), (-2, -5), (-4, -8), (-5, -4), (-5, 0), (-4, 3), (-2, 6), (0, 7)], mirror=True)
    g |= path([(-4, -2), (-2, -1)], mirror=True) | dots([(-3, -1)])
    g |= dots([(0, 2)], False) | path([(0, 2), (0, 4)]) | path([(-2, 5), (0, 4), (2, 5)])
    g |= path([(-2, 6), (-2, 8)]) | path([(2, 6), (2, 8)])  # fangs
    g |= path([(-5, 1), (-8, 0)]) | path([(5, 1), (8, 0)]) | path([(-5, 3), (-8, 4)]) | path([(5, 3), (8, 4)])
    return g


def rhino():
    g = path([(0, -9), (-2, -3), (-1, -3), (0, -3)], mirror=True)                     # the great horn
    g |= path([(0, -3), (0, -2)])
    g |= path([(-5, -2), (-5, 2), (-3, 6), (3, 6), (5, 2), (5, -2), (3, -3), (-3, -3)], True)
    g |= path([(-5, -2), (-6, -4), (-4, -3)], mirror=True)                            # ears
    g |= dots([(-3, 0)]) | dots([(-2, 4)]) | path([(-1, 1), (-1, 2)], mirror=True)
    g |= path([(-4, 2), (-2, 3)], mirror=True)
    return g


def buffalo():
    g = arc(-4, -2, 4, 5, 90, 180, 10) | arc(4, -2, 4, 5, 0, 90, 10)                 # horns out and up
    g |= path([(-8, -2), (-9, -6), (-8, -9)]) | path([(8, -2), (9, -6), (8, -9)])
    g |= path([(-3, -3), (-4, 1), (-3, 5), (-1, 7), (1, 7), (3, 5), (4, 1), (3, -3)], False)
    g |= path([(-3, -3), (0, -4), (3, -3)])
    g |= dots([(-3, 0)]) | dots([(-2, 5)]) | path([(-1, 3), (-1, 4)], mirror=True)
    g |= arc(0, -5, 2, 1.5, 200, 340, 8)                                                # a curl on the brow
    return g


def falcon():
    """A falcon with its wings spread, seen from behind: a hooked head, swept wings of five long feathers, a fanned tail."""
    g = arc(0, -7, 1.6, 1.6, 0, 360, 10) | dots([(0, -7)], False) | path([(0, -5), (0, -1)]) | path([(-1, -4), (-1, 3), (0, 5)], mirror=True)
    lead = [(0, -4), (-4, -8), (-9, -9), (-13, -6)]
    tips = [(-13, -3), (-11.5, -1), (-12, 2), (-9.5, 3), (-8, 6), (-5, 6), (-3, 8)]
    g |= path(lead, mirror=True) | path([lead[-1]] + tips, mirror=True)
    for tx, ty in tips[:-1]:  # the quills run from the shoulder to every feather tip
        g |= path([(-1, -3), (tx + 1, ty)], mirror=True)
    g |= path([(0, 5), (-3, 10), (-1, 11), (0, 10), (1, 11), (3, 10), (0, 5)])
    g |= path([(0, 6), (0, 10)])
    return g


def band_pattern(p, y, color_halo=0.4):
    """A tribal band: a line either side of a zigzag."""
    W = p.img.width
    yy = int(y)
    for x in range(W):
        p.px(x, yy, INK_MID).px(x, yy + 4, INK_MID)
        z = abs((x % 6) - 3) // 1
        p.px(x, yy + 1 + int(z // 2), INK)


# ------------------------------------------------------------------------------------------ the body
def torso(f):
    skin = SKIN
    clothe(f, skin, TROUSER, TROUSER, sleeve=skin, neckline="none")
    sd = shade(skin, 0.8)
    sl = shade(skin, 1.14)
    # the stomach: eight ridged blocks and the oblique lines down to the hips
    waist = f.torso[1]
    with paint(waist.front) as p:
        W, Hh = p.img.width, p.img.height
        cx = W // 2
        for y in (Hh // 3, 2 * Hh // 3):
            p.rect(1 / p.r * 2, y / p.r, (W - 2) / p.r, (y + 1) / p.r, sd)
        p.rect((cx - 0.5) / p.r, 0, (cx + 0.5) / p.r, Hh / p.r, sd)
        for sx in (-1, 1):
            p.line([(cx / p.r + sx * 2.8, 0), (cx / p.r + sx * 2.2, Hh / p.r)], sd)
        for y in range(0, Hh, 2):
            p.blend(cx - 1, y, sl, 0.2).blend(cx + 1, y, sl, 0.2)
    hips = f.torso[2]
    with paint(hips.front) as p:  # the V of the hips running into the trousers
        W = p.img.width
        for sx in (-1, 1):
            p.line([(p.w / 2 + sx * 3.2, 0), (p.w / 2 + sx * 1.0, p.h)], sd)

    # the chest: a sculpted plate with two pecs, the great lion across it
    chest = f.body.cube((-3.5, 16.6, f.front - 1.2), (7, 7, 2), inflate=0.1)
    toon(chest, skin, light=1.1)
    for fc in chest.faces:
        with paint(fc) as p:
            p.vgrad(shade(skin, 1.1), shade(skin, 0.82))
    with paint(chest.front) as p:
        W, Hh = p.img.width, p.img.height
        cx = W // 2
        # the pecs (top 3.6 units) and the ridged stomach below them
        p.rect((cx - 0.5) / p.r, 0, (cx + 0.5) / p.r, 3.5, sd)                      # the sternum between the pecs
        for sx in (-1, 1):
            p.line([(p.w / 2 + sx * 0.4, 3.2), (p.w / 2 + sx * 2.0, 3.6), (p.w / 2 + sx * 3.4, 2.9)], sd)   # lower sweep of each pec
            p.line([(p.w / 2 + sx * 0.5, 0.4), (p.w / 2 + sx * 3.2, 0.4)], sd)                           # under the collarbone
            for k in range(3):  # three rows of abs, each block lit on top and shaded below
                y = 3.9 + k * 1.05
                p.rect(p.w / 2 + (0.2 if sx > 0 else -2.6), y, p.w / 2 + (2.6 if sx > 0 else -0.2), y + 0.25, sd)
                p.rect(p.w / 2 + (0.3 if sx > 0 else -2.5), y + 0.3, p.w / 2 + (2.5 if sx > 0 else -0.3), y + 0.5, sl)
            p.line([(p.w / 2 + sx * 2.9, 4.2), (p.w / 2 + sx * 2.5, p.h)], sd)                          # the obliques
        p.rect(p.w / 2 - 0.12, 3.6, p.w / 2 + 0.12, p.h, sd)                                              # the linea alba
        stamp(p, lion(), cx, 7)
    with paint(chest.back) as p:
        p.fill(skin)
    # the trapezius: slopes from the neck to each shoulder
    for sx in (-1, 1):
        tr = f.body.cube((sx * 2.6 - 1.2, 23.0, -1.6), (2, 1, 3), inflate=0.3, rotation=(0, 0, sx * -22), pivot=(sx * 1.4, 23.6, 0))
        toon(tr, skin, light=1.1)
    neck = f.body.cube((-2.0, 22.6, -2.0), (4, 2, 4), inflate=0.1)
    toon(neck, shade(skin, 0.95), light=1.05)
    # the back: a plate with the great falcon, lats flaring below
    back = f.body.cube((-3.5, 17.0, f.back - 0.05), (7, 7, 2), inflate=0.2)
    toon(back, skin, light=1.05)
    for fc in back.faces:
        with paint(fc) as p:
            p.vgrad(shade(skin, 1.1), shade(skin, 0.8))
    with paint(back.back) as p:
        W, Hh = p.img.width, p.img.height
        cx = W // 2
        p.line([(p.w / 2, 0), (p.w / 2, p.h)], sd)                           # the spine
        for sx in (-1, 1):  # shoulder blades
            p.line([(p.w / 2 + sx * 1.0, 0.9), (p.w / 2 + sx * 3.0, 1.6), (p.w / 2 + sx * 3.2, 3.6)], sd)
        stamp(p, falcon(), cx, Hh // 2 - 2)
    for sx in (-1, 1):
        lat = f.body.cube((sx * 2.5 - 1.0, 14.6, f.back - 0.3), (2, 4, 1), inflate=0.3, rotation=(4, 0, sx * -8), pivot=(sx * 2.6, 18.6, f.back))
        toon(lat, skin, light=1.0)
    # the bands across the brow of the shoulders are painted on the deltoids below


def arms(f):
    skin = SKIN
    sd = shade(skin, 0.8)
    beasts = {0: (panther, rhino), 1: (buffalo, None)}
    for i, (limb, sx) in enumerate(zip(f.arm_l, (-1, 1))):
        cx = limb.x0 + limb.w / 2
        # the deltoid: a great round shoulder
        delt = limb.bone.cube((cx - 2.1, 20.6, -2.1), (4, 3, 4), inflate=0.2)
        toon(delt, skin, light=1.1)
        for fc in sides(delt):
            with paint(fc) as p:
                p.vgrad(shade(skin, 1.12), shade(skin, 0.85))
                # a gold band round the shoulder, a zigzag between two lines
                W = p.img.width
                for x in range(W):
                    p.px(x, p.p(p.h - 1.1), INK_MID).px(x, p.p(p.h - 0.3), INK_MID)
                    p.px(x, p.p(p.h - 0.8) + (x % 4 > 1), INK)
        # the upper arm: a heavy bicep with the beast on it
        up = limb.bone.cube((limb.x0, 16.2, limb.z0), (3, 4, 3), inflate=0.5)
        toon(up, skin, light=1.1)
        for fc in sides(up):
            with paint(fc) as p:
                p.vgrad(shade(skin, 1.1), shade(skin, 0.82))
        outer = up.right if sx < 0 else up.left
        main, front_beast = beasts[i]
        with paint(outer) as p:
            W, Hh = p.img.width, p.img.height
            stamp(p, main(), W // 2, Hh // 2 - 1)
        with paint(up.front) as p:
            W, Hh = p.img.width, p.img.height
            if front_beast:
                stamp(p, front_beast(), W // 2, Hh // 2 - 1)
            else:  # tribal bars
                for y in (2, Hh - 4):
                    band_pattern(p, y)
        # the elbow, and the forearm: a thick wrapped fist
        elbow = square(limb.bone.cube((limb.x0, 15.6, limb.z0), (3, 1, 3), inflate=0.2))
        toon(elbow, shade(skin, 0.92))
        fore = limb.bone.cube((limb.x0, 12.6, limb.z0), (3, 3, 3), inflate=0.45)
        toon(fore, WRAP, light=1.08)
        for fc in sides(fore):
            with paint(fc) as p:
                W, Hh = p.img.width, p.img.height
                p.fill(WRAP)
                for y in range(Hh):   # bandage turns: slanted bands, a shadow under each
                    for x in range(W):
                        if (y + x // 3) % 4 == 0:
                            p.px(x, y, WRAP_D)
                        elif (y + x // 3) % 4 == 1:
                            p.px(x, y, shade(WRAP, 0.93))
                p.rect(0, 0, p.w, 0.3, WRAP_D).rect(0, p.h - 0.3, p.w, p.h, WRAP_D)
        for fc in (fore.top, fore.bottom):
            with paint(fc) as p:
                p.clear()
        # the hand: wrapped, with a plate of studs over the knuckles
        hand = square(limb.bone.cube((limb.x0, 11.9, limb.z0), (3, 1, 3), inflate=0.28))
        toon(hand, WRAP, light=1.08)
        knuck = square(limb.bone.cube((limb.x0, 11.6, limb.z0 - 0.45), (3, 1, 1), inflate=0.15))
        toon_metal(knuck, "#8a8a94", "#c9ced6")
        with paint(knuck.front) as p:
            for k in range(4):
                p.rivet(0.3 + k * 0.7, 0.3, "#f1f4f8")


def legs(f):
    skin = SKIN
    for limb, sx in zip(f.leg_l, (-1, 1)):
        # baggy martial-arts trousers: a full thigh, gathered at the shin
        baggy = limb.bone.cube((limb.x0, 6.0, limb.z0), (3, 7, 3), inflate=limb.inflate + 0.4)
        toon(baggy, TROUSER, top=0.0, bottom=0.2)
        hollow(baggy)
        for fc in sides(baggy):
            with paint(fc) as p:
                for k in range(1, int(p.w) * 2):
                    p.line([(k * 0.5, 0.4), (k * 0.5 + 0.4, p.h - 0.4)], shade(TROUSER, 0.82))
                p.rect(0, p.h - 0.5, p.w, p.h, shade(TROUSER, 0.7))   # the gathered hem
        calf = square(limb.bone.cube((limb.x0, 4.5, limb.z0), (3, 2, 3), inflate=limb.inflate + 0.38))
        toon(calf, TROUSER, top=0.0, bottom=0.2)
        hollow(calf)
        # wrapped shins down to the shoes: cream bandages criss-crossed
        shin = limb.bone.cube((limb.x0, 1.0, limb.z0), (3, 4, 3), inflate=limb.inflate + 0.3)
        toon(shin, WRAP, light=1.08)
        for fc in sides(shin):
            with paint(fc) as p:
                W, Hh = p.img.width, p.img.height
                p.fill(WRAP)
                for y in range(Hh):
                    for x in range(W):
                        if (y + x // 3) % 4 == 0:
                            p.px(x, y, WRAP_D)
                        elif (y + x // 3) % 4 == 1:
                            p.px(x, y, shade(WRAP, 0.93))
                p.rect(0, 0, p.w, 0.35, WRAP_D).rect(0, p.h - 0.3, p.w, p.h, WRAP_D)
        for fc in (shin.top, shin.bottom):
            with paint(fc) as p:
                p.clear()
        # plain black shoes
        shoe = square(limb.bone.cube((limb.x0, 0, limb.z0), (3, 1, 3), inflate=limb.inflate + 0.25))
        toon_leather(shoe, "#22222a", stitch=False)
        toe = square(limb.bone.cube((limb.x0, 0, limb.z0 - 0.8), (3, 1, 1), inflate=limb.inflate + 0.2))
        toon_leather(toe, "#22222a", stitch=False)


def sash_and_beads(f):
    # the wide sash: cloth wound round the waist and hips, a darker stripe and gold at the edges, a knot at the hip
    cubes = f.wrap(13.4, 16.5, 0.5)
    f.overlays += cubes
    square(*cubes)
    for c in cubes:
        toon(c, SASH)
        hollow(c)
        for fc in sides(c):
            with paint(fc) as p:
                p.vgrad(shade(SASH, 1.25), shade(SASH, 0.85))
                for k in range(-int(p.h * 4), int(p.w * 4), 6):  # diagonal folds of wound cloth
                    p.line([(k / 4, 0), (k / 4 + p.h * 0.8, p.h)], shade(SASH, 0.7))
                p.rect(0, 0, p.w, 0.25, GOLD_D).rect(0, p.h - 0.25, p.w, p.h, GOLD_D)
                p.rect(0, p.h / 2 - 0.15, p.w, p.h / 2 + 0.15, SASH_R)
    knot = f.body.cube((2.2, 14.6, f.front - 1.1), (2, 2, 1), inflate=0.15, rotation=(0, 0, 15), pivot=(3, 15.5, f.front - 0.6))
    toon(knot, shade(SASH, 1.2))
    ring = f.body.cube((2.9, 15.0, f.front - 1.7), (1, 1, 1), inflate=0.0, rotation=(0, 0, 45), pivot=(3.4, 15.5, f.front - 1.2))
    toon_metal(ring, GOLD, GOLD_L)
    # the long tails of the sash hang from the knot, swaying (on the cape bone with the back cloth)
    for k, (dx, rz, ln) in enumerate(((2.6, 6, 9), (3.8, -8, 7))):
        t = f.body.cube((dx - 0.8, 14.6 - ln, f.front - 0.95), (2 if k == 0 else 1, ln, 1), inflate=0.0, rotation=(-3, 0, rz),
                        pivot=(dx, 14.8, f.front - 0.7))
        toon(t, SASH)
        with paint(t.front) as p:
            p.rect(0, 0, p.w, p.h, SASH).rect(p.w / 2 - 0.15, 0, p.w / 2 + 0.15, p.h, SASH_R).rect(0, p.h - 0.3, p.w, p.h, GOLD_D)
    # the back cloth: a long tail of the sash behind, on the cape bone so that it moves
    bc = f.cape.cube((-2.0, 3.0, f.back + 0.2), (4, 12, 1), rotation=(5, 0, 0), pivot=(0, 15, f.back))
    toon(bc, SASH, top=0.08, bottom=0.2)
    with paint(bc.back) as p:
        p.vgrad(shade(SASH, 1.2), shade(SASH, 0.8))
        p.rect(p.w / 2 - 0.3, 0, p.w / 2 + 0.3, p.h, SASH_R)
        p.rect(0, 0, 0.3, p.h, GOLD_D).rect(p.w - 0.3, 0, p.w, p.h, GOLD_D).rect(0, p.h - 0.4, p.w, p.h, GOLD_D)
        p.poly([(0, p.h), (0, p.h - 1.0), (p.w * 0.3, p.h)], (0, 0, 0, 0)).poly([(p.w, p.h), (p.w, p.h - 1.0), (p.w * 0.7, p.h)], (0, 0, 0, 0))
    # heavy prayer beads: a long loop of dark wood beads, a gold bead every fourth, a large gold pendant
    n = 19
    for k in range(n):
        t = k / (n - 1)
        x = -3.7 + 7.4 * t
        y = 23.4 - 6.4 * (1 - (2 * t - 1) ** 2)
        c = f.body.cube((x - 0.5, y - 0.5, f.front - 2.15), (1, 1, 1), inflate=-0.2, rotation=(0, 0, 0), pivot=(x, y, f.front - 1.0))
        gold = k % 5 == 2
        for fc in c.faces:
            with paint(fc) as p:
                p.fill(GOLD if gold else BEAD)
                p.rect(0, 0, p.w, p.h * 0.45, mix(GOLD if gold else BEAD_L, "#ffffff", 0.2))
                p.outline(shade(GOLD_D if gold else BEAD, 0.6))
    for sx in (-1, 1):  # the strand over each shoulder to the back
        for k in range(3):
            c = f.body.cube((sx * 3.85 - 0.5, 23.2 - k * 1.2, f.front + 1.0 + k * 0.5), (1, 1, 1), inflate=0.0, rotation=(0, 0, 0),
                            pivot=(sx * 3.9, 23.2, f.front))
            toon_leather(c, BEAD, stitch=False)
    pend = f.body.cube((-1.0, 15.9, f.front - 2.5), (2, 2, 1), inflate=0.0, rotation=(0, 0, 45), pivot=(0, 16.9, f.front - 2.0))
    for fc in pend.faces:
        with paint(fc) as p:
            p.fill(GOLD).outline(GOLD_D)
            p.rect(p.w * 0.3, p.h * 0.3, p.w * 0.7, p.h * 0.7, "#8a2a1a")


def head(f):
    H = _cmp.Figure.HEAD
    skin = SKIN
    # the shaved head: a heavy brow, a gold third mark on the forehead, scars, gold hoops in the ears
    with paint(f.skull.front) as p:
        stamp(p, {(0, 0), (0, 1), (0, -1), (-1, 0), (1, 0)}, p.img.width // 2, int(p.img.height * 0.2))
        p.line([(p.w * 0.12, 4.1), (p.w * 0.42, 4.5)], shade(skin, 0.7))
    with paint(f.skull.front) as p:  # a heavy, slanting brow over each eye
        for sx in (-1, 1):
            cx = p.w / 2 + sx * 2.1
            p.poly([(cx + sx * 1.35, 3.35), (cx - sx * 1.3, 3.8), (cx - sx * 1.3, 4.15), (cx + sx * 1.35, 3.7)], "#2a1a10")
    for sx in (-1, 1):
        hoop = f.head.cube((sx * (H / 2 + 0.45) - 0.5, 25.4, -0.5), (1, 2, 1), inflate=-0.1, rotation=(0, 0, 0),
                           pivot=(sx * (H / 2 + 0.45), 26, 0))
        toon_metal(hoop, GOLD, GOLD_L)


def dress(f, L_):
    for c in f.legs_c:
        square(c)
    torso(f)
    arms(f)
    legs(f)
    sash_and_beads(f)
    hair_style(f)
    head(f)


def build():
    look, _old, bones = npcs.PEOPLE[KEY]
    return npcs.build_person(KEY, look, dress, bones)()
