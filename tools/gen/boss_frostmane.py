"""v11.4 side boss: Frostmane, the Yeti Chieftain - the great white ape-beast of the snowy mountains (all art is original).

Built on the frost giant's frame (`monsters.brute`) so its animations drive it: the same bones, parents and pivots.
But no man: a huge shaggy white-and-pale-blue yeti with a broad blue-grey ape face (heavy brows, jutting lower fangs,
glowing icy eyes), a hunched hump of fur, arms to the ground ending in knuckle-walking fists with dark claws, icicles
hanging from the fur and a mantle of frost crystals on the shoulders and back. He wears a chieftain's regalia: a
necklace of huge teeth and a skull-and-antler headdress. In the weapon bone: a jagged club of solid blue ice with
a mammoth tusk frozen into it, glowing faintly. Scaled about 2.5x in game.

Painting is done in model units wherever it can be, so it holds at any of the art styles' resolutions.
"""
from __future__ import annotations

import random

import numpy as np

import companions
from modelkit import shade, mix
from companions import paint, toon, toon_metal, toon_leather, pixel_shade, hollow, sides, Hand, grip, _rot
from monsters import Rig, glow_eyes

KEY = "frostmane"

FUR = "#e8eef4"
FUR_B = "#b8c8d8"
FUR_D = "#7a8aa0"
SKIN = "#5a6a80"
SKIN_D = shade(SKIN, 0.7)
EYE = "#7fe0ff"
ICE = "#8fd0f0"
ICE_L = "#d8f4ff"
ICE_D = "#3a78b0"
CLAW = "#1c2230"
BONE = "#e0d8c0"
BONE_D = shade(BONE, 0.7)
HIDE = "#5a4636"
DARK = "#0e1420"
CLEAR = (0, 0, 0, 0)


def _r():
    return companions.R


# ------------------------------------------------------------------------------------------ materials
def tufts(c, color=FUR, seed=0, alt=FUR_B):
    """White fur in rows of pointed tufts, pale blue where each row overlaps the next, grey-blue in the shadows."""
    toon(c, color)
    rnd = random.Random(seed * 7 + int(c.origin[0] * 5 + c.origin[1] * 3 + c.origin[2]))
    for f in sides(c) + [c.top]:
        with paint(f) as p:
            y = 0.3
            while y < p.h:
                x = -rnd.uniform(0.0, 0.8)
                while x < p.w:
                    w, l = rnd.uniform(0.7, 1.5), rnd.uniform(0.9, 2.0)
                    xx, yy = x, y + rnd.uniform(-0.3, 0.3)
                    r = rnd.random()
                    col = FUR_D if r < 0.08 else (alt if r < 0.3 else shade(color, 0.95))
                    p.poly([(xx, yy), (xx + w, yy), (xx + w * rnd.uniform(0.3, 0.7), yy + l)], col)
                    if rnd.random() < 0.2:
                        p.line([(xx + w * 0.3, yy - 0.4), (xx + w * 0.5, yy + l * 0.45)], "#ffffff")
                    x += w * rnd.uniform(0.8, 1.1)
                y += rnd.uniform(1.0, 1.7)
    return c


def ragged(c, depth=1.5, seed=0):
    """Tears the bottom of the side faces into dangling points (fur hems)."""
    rnd = random.Random(seed)
    s = max(1, _r() // 2)
    for f in sides(c):
        with paint(f) as p:
            W, H = p.img.width, p.img.height
            for x0 in range(0, W, s):
                d = int(rnd.uniform(0, depth) * _r())
                for x in range(x0, min(W, x0 + s)):
                    for k in range(d):
                        p.px(x, H - 1 - k, CLEAR)
    return c


def skin(c, seed=0):
    """Blue-grey leathery skin, mottled."""
    toon(c, SKIN)
    rnd = random.Random(seed * 13 + int(c.origin[0] * 7 + c.origin[2]))
    for f in sides(c):
        with paint(f) as p:
            for _ in range(max(1, int(p.w * p.h / 3))):
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                p.rect(x, y, x + 0.5, y + 0.5, shade(SKIN, 0.85 if rnd.random() < 0.7 else 1.15))
    return c


def ice(c, color=ICE, seed=0, cracks=True):
    """Solid ice: bright pale blue facets, a milky glow in the heart, dark blue cracks."""
    rnd = random.Random(seed * 17 + int(c.origin[0] * 5 + c.origin[1] * 3 + c.origin[2]))
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, color, light=0.5, tip=ICE_L, grad=(0.55, 0.0), span=1.4, base=1.3, edge=0.5)
            if f in sides(c) and p.w >= 2 and p.h >= 2 and cracks:
                for _ in range(max(1, int(p.w * p.h / 6))):
                    x, y = rnd.uniform(0, p.w - 1), rnd.uniform(0, p.h - 1)
                    p.line([(x, y), (x + rnd.uniform(0.5, 1.5), y + rnd.uniform(0.5, 1.5))], ICE_D)
                    p.rect(x + 0.5, y, x + 0.75, y + 0.25, "#ffffff")
    return c


def bone_(c, color=BONE, seed=0):
    toon(c, color)
    for f in sides(c):
        with paint(f) as p:
            rnd = random.Random(p.face.x * 3 + p.face.y + seed)
            for _ in range(max(1, int(p.w * p.h / 3))):
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                p.rect(x, y, x + 0.25, y + 0.25, shade(color, 0.72))
    return c


def taper(c, face_names=("front", "back", "left", "right"), at_bottom=True, amount=0.4):
    """Clears the lower corners of side faces so a hanging box reads as a point (icicles, teeth, claws)."""
    for n in face_names:
        with paint(getattr(c, n)) as p:
            if at_bottom:
                p.clear(0, p.h * (1 - amount), p.w * 0.3, p.h).clear(p.w * 0.7, p.h * (1 - amount), p.w, p.h)
            else:
                p.clear(0, 0, p.w * 0.3, p.h * amount).clear(p.w * 0.7, 0, p.w, p.h * amount)
    return c


def icicle(bone, x, y, z, length, w=1):
    """An icicle hanging from (x, y, z): white at its root, deep blue at its tip."""
    c = bone.cube((x - w / 2, y - length, z - w / 2), (w, length, w), -0.05)
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, ICE_L, tip=ICE, grad=(0.0, 1.0), span=1.2, base=1.3, edge=0.6)
    taper(c, amount=0.5)
    return c


def crystal(bone, base, length, rot, w=2, d=None, color=ICE):
    """A frost crystal growing from `base` along +y, turned by `rot` about its foot: dark at the root, glowing at its tip."""
    d = d or w
    x, y, z = base
    c = bone.cube((x - w / 2, y, z - d / 2), (w, length, d), 0.0, rot, (x, y, z))
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, ICE_D, tip=ICE_L, grad=(1.0, 0.0), span=1.2, base=1.3, edge=0.5)
            if f in sides(c):
                p.clear(0, 0, p.w * 0.3, p.h * 0.3).clear(p.w * 0.7, 0, p.w, p.h * 0.3)
                p.rect(p.w * 0.45, p.h * 0.3, p.w * 0.55, p.h * 0.8, "#ffffff")
    with paint(c.top) as p:
        p.clear().rect(p.w * 0.25, p.h * 0.25, p.w * 0.75, p.h * 0.75, "#ffffff")
    return c


def up_chain(bone, base, segs, paint_fn):
    """Segments end to end growing up from `base`: (w, length, d, rot) each, rotations about each segment's foot."""
    pt = np.array(base, float)
    out = []
    for i, (w, length, d, rot) in enumerate(segs):
        c = bone.cube((pt[0] - w / 2, pt[1], pt[2] - d / 2), (w, length, d), 0.0, rot, tuple(pt))
        paint_fn(c, i)
        out.append(c)
        pt = pt + _rot(*rot) @ np.array([0, length - 0.3, 0])
    return out


# ------------------------------------------------------------------------------------------ the head
def head(rig):
    top, hd = rig.top, rig.head
    # the skull: broad and low, thrust forward like an ape's, fur on top and at the sides, the face skin below
    sk = rig.skull
    sk.__init__((-5.0, top, -5.5), (10, 6, 7), 0.0, None, None, sk.res)
    sk.bone = "head"
    tufts(sk, FUR, 1)
    with paint(sk.front) as p:
        w, h = p.w, p.h
        p.rect(0.8, 1.6, w - 0.8, h, SKIN)
        p.rect(0.8, 1.6, w - 0.8, 2.1, SKIN_D)
        p.poly([(0, 1.0), (0.9, 1.0), (0.9, 3.0), (0, 2.4)], FUR)
        p.poly([(w, 1.0), (w - 0.9, 1.0), (w - 0.9, 3.0), (w, 2.4)], FUR)
        p.rect(0, 0, w, 1.7, FUR)
        for x in (0.8, 2.2, 3.6, 5.0, 6.4, 7.8):  # the fur of the brow hanging in points
            p.poly([(x, 1.5), (x + 1.0, 1.5), (x + 0.5, 2.3)], FUR_B)
    glow_eyes(sk, EYE, 3.3, 0.9, 2.3, 1.4)
    with paint(sk.front) as p:
        cx = p.w / 2
        for sx in (-1, 1):
            p.rect(cx + sx * 2.3 - 0.3, 3.5, cx + sx * 2.3 + 0.3, 3.9, "#ffffff")
    # the heavy brow ridge, a great shaggy shelf over the eyes
    brow = hd.cube((-5.0, top + 3.1, -6.6), (10, 1, 2), 0.3)
    tufts(brow, FUR_B, 2)
    with paint(brow.front) as p:
        p.rect(0, p.h - 0.4, p.w, p.h, FUR_D)
        p.poly([(p.w / 2 - 1.0, 0), (p.w / 2 + 1.0, 0), (p.w / 2, p.h)], FUR_D)
    # the muzzle: a broad flat ape snout with wide nostrils
    mz = hd.cube((-3.0, top - 1.6, -8.2), (6, 3, 3), 0.1)
    skin(mz, 2)
    with paint(mz.front) as p:
        cx = p.w / 2
        p.rect(0, 0, p.w, 0.6, shade(SKIN, 0.85))
        p.rect(cx - 1.3, 1.6, cx - 0.6, 2.2, DARK).rect(cx + 0.6, 1.6, cx + 1.3, 2.2, DARK)  # nostrils
        p.rect(cx - 0.5, 0.2, cx + 0.5, 1.5, shade(SKIN, 1.18))  # the bridge of the nose
        
        p.rect(0.3, p.h - 0.7, p.w - 0.3, p.h - 0.45, DARK)  # the mouth's line
    # the underbite: a jutting lower jaw with huge fangs
    jaw = hd.cube((-3.5, top - 3.6, -8.6), (7, 2, 4), 0.15)
    skin(jaw, 3)
    with paint(jaw.front) as p:
        x = 0.3
        while x < p.w - 0.4:
            p.poly([(x, 0.2), (x + 0.8, 0.2), (x + 0.4, 1.0)], BONE)  # small teeth
            x += 0.95
        p.rect(0, p.h - 0.4, p.w, p.h, SKIN_D)
    with paint(jaw.top) as p:
        p.rect(0.3, 0, p.w - 0.3, p.h * 0.5, "#2a1620")
    for sx, x in ((-1, -3.4), (1, 2.4)):  # the great lower fangs curving up past the lip
        t = hd.cube((x, top - 3.2, -8.9), (1, 3, 1), 0.05, (-8, 0, sx * -8), (x + 0.5, top - 3.2, -8.4))
        for f in t.faces:
            with paint(f) as p:
                pixel_shade(p, BONE, tip=shade(BONE, 0.9), grad=(1.0, 0.0), span=1.4)
        taper(t, at_bottom=False, amount=0.5)
        with paint(t.top) as p:
            p.fill("#fffbee")
    # cheek ruffs and side whiskers of long fur, ears of dark skin
    for sx in (-1, 1):
        ruff = hd.cube((4.6 if sx > 0 else -5.6, top - 0.5, -5.5), (1, 5, 6), 0.35)
        tufts(ruff, FUR, 4 + sx)
        ragged(ruff, 1.6, 4 + sx)
        ear = hd.cube((5.6 if sx > 0 else -6.6, top + 3.0, -2.3), (1, 2, 2), 0.0, (0, 0, sx * -20), (sx * 5.2, top + 3.0, -1.5))
        skin(ear, 6)
    # the mane behind the head, falling over the neck
    mane = hd.cube((-6.0, top - 4.0, -1.5), (12, 10, 4), 0.3)
    tufts(mane, FUR, 7)
    ragged(mane, 2.0, 7)
    # a shaggy crest of fur standing up on the crown
    for k, x in enumerate((-3.0, -1.0, 1.0)):
        t = hd.cube((x, top + 6.0, -3.0), (2, 3, 2), 0.0, (-10 + k * 8, 0, (x + 1) * -8), (x + 1, top + 6.0, -2.0))
        tufts(t, FUR_B if k == 1 else FUR, 10 + k)
    # ------------------------------------------------ the headdress: a skull with antlers, tied on with leather
    band = hd.cube((-5.0, top + 5.6, -5.5), (10, 1, 7), 0.45)
    toon_leather(band, HIDE)
    hollow(band)
    with paint(band.front) as p:
        for x in (0.8, p.w - 1.6):
            p.rect(x, 0.2, x + 0.8, p.h - 0.2, BONE_D)
    skl = hd.cube((-2.5, top + 5.8, -7.4), (5, 3, 4), 0.1, (-12, 0, 0), (0, top + 5.8, -5.0))
    bone_(skl, BONE, 1)
    with paint(skl.front) as p:
        w, h = p.w, p.h
        for ex in (w * 0.1, w * 0.58):
            p.rect(ex, h * 0.25, ex + w * 0.32, h * 0.25 + h * 0.34, DARK)
            p.rect(ex + w * 0.08, h * 0.25 + h * 0.08, ex + w * 0.24, h * 0.25 + h * 0.26, EYE)
        p.rect(w * 0.44, h * 0.62, w * 0.56, h * 0.75, DARK)
        k = w * 0.12
        while k < w * 0.85:
            p.rect(k, h * 0.84, k + w * 0.07, h, DARK)
            k += w * 0.145
    for sx in (-1, 1):
        # a great branching antler, with tines
        def antler(c, i):
            toon(c, BONE)
            for f in sides(c):
                with paint(f) as p:
                    p.rect(0, 0, p.w, 0.3, BONE_D)
                    p.rect(p.w * 0.6, 0, p.w, p.h, shade(BONE, 0.82))
        base = (sx * 3.6, top + 6.8, -3.0)
        segs = [(2, 3, 2, (0, 0, sx * 18)), (2, 3, 2, (-8, 0, sx * 32)), (1, 3, 1, (0, 0, sx * 44)), (1, 3, 1, (8, 0, sx * 34))]
        up_chain(hd, base, segs, antler)
        pt = np.array(base, float)
        for i, (w, ln, d, rot) in enumerate(segs[:3]):
            pt = pt + _rot(*rot) @ np.array([0, ln - 0.3, 0])  # the joint at the segment's end
            if i >= 1:
                for j, trot in enumerate(((-26, 0, sx * 8), (24, 0, sx * -4))):
                    if i == 1 or j == 0:
                        tn = up_chain(hd, tuple(pt - np.array([0, 0.4, 0])), [(1, 3, 1, trot)], antler)[0]
                        taper(tn, at_bottom=False, amount=0.4)
    # icicles hanging from the mane and the jaw
    for x, l in ((-4.5, 3), (-1.0, 2), (3.5, 3)):
        icicle(hd, x, top - 3.5, 1.0, l)
    for x in (-2.5, 0.5, 2.0):
        icicle(hd, x, top - 3.6, -8.4, 1)


# ------------------------------------------------------------------------------------------ torso and regalia
def torso(rig):
    body, top, lt = rig.body, rig.top, rig.leg_top
    tufts(rig.torso, FUR, 20)
    # the great hunched hump of the shoulders, a mass of fur that sweeps up behind the head
    hmp = body.cube((-7.0, top - 4.0, -1.0), (14, 6, 7), 0.3)
    tufts(hmp, FUR_B, 22)
    ragged(hmp, 0.8, 22)
    hmp2 = body.cube((-5.0, top + 0.5, 0.0), (10, 3, 5), 0.2)
    tufts(hmp2, FUR, 23)
    # the pale chest, tiers of shaggy fur over it
    for k, (y, col, rx) in enumerate(((top - 5.5, FUR, -4), (top - 9.5, FUR_B, -6), (top - 13.0, FUR, -5))):
        t = body.cube((-6.0, y - 4, -4.6 - k * 0.1), (12, 5, 1), 0.3, (rx, 0, 0), (0, y + 1, -3.6))
        tufts(t, col, 30 + k)
        ragged(t, 1.8, 30 + k)
    with paint(rig.torso.front) as p:
        p.rect(p.w / 2 - 0.2, 3.0, p.w / 2 + 0.2, p.h - 0.5, FUR_B)
    # the belt: a thick hide belt with a skull-ring buckle and a fur skirt hanging in front and behind
    belt = body.cube((-6.0, lt, -3.5), (12, 2, 7), 0.8)
    toon_leather(belt, HIDE)
    hollow(belt)
    with paint(belt.front) as p:
        for x in (0.6, 3.0, p.w - 4.0, p.w - 1.6):
            p.rect(x, 0.2, x + 1.0, p.h - 0.2, "#7a5a40")
    buckle = body.cube((-1.5, lt - 0.5, -4.8), (3, 3, 1), 0.2)
    bone_(buckle, BONE, 2)
    with paint(buckle.front) as p:
        p.rect(0.4, 0.8, 1.0, 1.5, DARK).rect(p.w - 1.0, 0.8, p.w - 0.4, 1.5, DARK)
        p.rect(0.55, 1.0, 0.85, 1.3, EYE).rect(p.w - 0.85, 1.0, p.w - 0.55, 1.3, EYE)
        p.rect(p.w / 2 - 0.25, 1.8, p.w / 2 + 0.25, 2.4, DARK)
    for sx in (-1, 1):
        sk = body.cube((sx * 5.6 - 1, lt - 3.0, -4.2), (2, 3, 2), 0.0, (0, sx * -20, sx * 8), (sx * 5.6, lt, -3.5))
        bone_(sk, BONE, 3 + sx)
    skirt_f = body.cube((-5.0, lt - 5.5, -4.6), (10, 6, 1), 0.2, (-6, 0, 0), (0, lt, -3.6))
    tufts(skirt_f, FUR, 40)
    ragged(skirt_f, 2.2, 40)
    skirt_b = body.cube((-5.5, lt - 7.0, 3.6), (11, 8, 1), 0.2, (7, 0, 0), (0, lt, 3.6))
    tufts(skirt_b, FUR_B, 41)
    ragged(skirt_b, 2.5, 41)
    for sx in (-1, 1):
        sd = body.cube((sx * 6.3 - 0.5, lt - 4.5, -3.0), (1, 5, 6), 0.2, (0, 0, sx * 8), (sx * 6.3, lt, 0))
        tufts(sd, FUR, 42 + sx)
        ragged(sd, 2.0, 42 + sx)
    for x, l in ((-4.5, 3), (-2.0, 2), (1.5, 4), (4.0, 2)):
        icicle(body, x, lt - 5.0, -5.0, l)
    # ---- the necklace of huge teeth, on a leather cord slung across the chest in a deep U
    xs = [-5.0, -3.4, -1.7, 0.0, 1.7, 3.4, 5.0]
    for i, x in enumerate(xs):
        y = top - 4.5 - 2.6 * (1 - (x / 5.6) ** 2)
        cord = body.cube((x - 1.0, y, -5.3), (2, 1, 1), 0.0)
        toon_leather(cord, HIDE, stitch=False)
        mid = abs(x) < 0.5
        big = abs(x) < 2.2
        ln = 5 if mid else (4 if big else 3)
        wd = 2 if mid else 1
        t = body.cube((x - wd / 2, y - ln + 0.4, -5.55), (wd, ln, 1), 0.05, (0, 0, -x * 1.5), (x, y + 0.4, -5.0))
        toon(t, BONE)
        for f in sides(t):
            with paint(f) as p:
                p.vgrad("#fffbee", shade(BONE, 0.82), 0, 0, p.w, p.h)
                p.rect(0, 0, p.w, 0.3, BONE_D)
        taper(t, amount=0.5)
    # ---- the mantle of frost crystals along the back, taller in the middle, glowing
    for x, y, l, rx, rz in ((0, top - 1.0, 8, 30, 0), (-3, top - 2.5, 6, 32, 12), (3, top - 2.5, 6, 32, -12),
                            (-1.5, top - 6.5, 6, 38, 5), (1.5, top - 6.5, 6, 38, -5), (0, top - 10.5, 5, 44, 0),
                            (-4.5, top - 7.5, 4, 38, 20), (4.5, top - 7.5, 4, 38, -20)):
        crystal(body, (x, y, 6.8), l, (rx, 0, rz), 2 if l >= 5 else 1, 2)
    # a heavy fur cloak over the back, hung with icicles
    drape = body.cube((-6.5, lt - 1, 4.2), (13, 12, 1), 0.2, (5, 0, 0), (0, top - 2, 4.2))
    tufts(drape, FUR, 50)
    ragged(drape, 2.4, 50)
    for k, x in enumerate((-5.5, -1.5, 3.0)):
        pelt = body.cube((x, lt + 2, 5.0), (3, 9, 1), 0.0, (7, 0, 0), (x + 1.5, top - 1, 5.0))
        tufts(pelt, FUR_B if k % 2 == 0 else FUR, 51 + k)
        ragged(pelt, 1.8, 51 + k)
    for x, l in ((-5.0, 3), (-1.5, 4), (2.0, 2), (5.0, 3)):
        icicle(body, x, lt + 1.0, 5.6, l)


# ------------------------------------------------------------------------------------------ arms
def arms(rig):
    for i, limb in enumerate(rig.arm_l):
        sx = -1 if i == 0 else 1
        b = limb.bone
        tufts(rig.arms_c[i], FUR, 60 + i)
        # shaggy fur sleeves: stacked tiers, each longer and rougher, alternating white and pale blue
        for k, (y, col, h) in enumerate(((limb.y1 - 5.5, FUR, 6), (limb.y1 - 10.5, FUR_B, 6), (limb.y1 - 15.0, FUR, 5))):
            s = b.cube((limb.x0 - 0.4, y, limb.z0 - 0.4), (int(limb.w + 1), h, int(limb.d + 1)), 0.45)
            tufts(s, col, 62 + i * 3 + k)
            ragged(s, 1.8, 62 + i * 3 + k)
            hollow(s)
        # long hair hanging from the back of the arm
        for z0, hh in ((limb.z0 + limb.d - 0.4, 12), (limb.z0 - 0.6, 7)):
            hair = b.cube((limb.x0 + (limb.w - 3) / 2, limb.y1 - hh - 3, z0), (3, hh, 1), 0.0, (4 if z0 > 0 else -3, 0, sx * -4), (limb.x0 + limb.w / 2, limb.y1 - 1, z0))
            tufts(hair, FUR_B, 70 + i)
            ragged(hair, 2.5, 70 + i)
        # the shoulder: a heavy fur pad and a cluster of frost crystals growing out of it
        pd = b.cube((limb.x0 - 1.0, limb.y1 - 3.5, limb.z0 - 1.0), (int(limb.w + 2), 5, int(limb.d + 2)), 0.35)
        tufts(pd, FUR, 74 + i)
        ragged(pd, 1.0, 74 + i)
        cx = limb.x0 + limb.w / 2
        crystal(b, (cx + sx * 1.8, limb.y1 + 1.0, 0.0), 8, (0, 0, sx * -26), 3, 3)
        crystal(b, (cx + sx * 0.2, limb.y1 + 1.2, -1.8), 6, (-18, 0, sx * -8), 2, 2)
        crystal(b, (cx + sx * 0.4, limb.y1 + 1.2, 1.8), 7, (18, 0, sx * -12), 2, 2)
        crystal(b, (cx + sx * 3.2, limb.y1 - 0.5, 0.5), 5, (0, 0, sx * -62), 2, 2)
        for x, z, l in ((cx - 1.5, -2.2, 3), (cx + 1.0, 2.2, 4), (cx + sx * 2.5, 0.0, 3), (cx - 0.5, 2.4, 2)):
            icicle(b, x, limb.y1 - 5.3, z, l)
        for x, z, l in ((cx - 1.0, -2.6, 3), (cx + 1.5, 2.6, 2)):
            icicle(b, x, limb.y1 - 10.4, z, l)
        for x, z, l in ((cx - 1.0, -2.8, 2), (cx + 1.3, 2.8, 3)):
            icicle(b, x, limb.y1 - 15.0, z, l)
        # a bone-and-leather armband: the chieftain's mark
        arm_band = b.cube((limb.x0, limb.y0 + 3.5, limb.z0), (int(limb.w), 1, int(limb.d)), 0.55)
        toon_leather(arm_band, HIDE, stitch=False)
        hollow(arm_band)
        with paint(arm_band.front) as p:
            for x in (0.8, p.w - 1.8):
                p.rect(x, 0.15, x + 1.0, p.h - 0.15, BONE)
        # the knuckle-walking fist: huge, blue-grey skin under a fur back, dark claws
        fist = b.cube((limb.x0 - 0.8, limb.y0 - 2.8, limb.z0 - 0.8), (int(limb.w + 2), 4, int(limb.d + 2)), 0.3)
        skin(fist, 80 + i)
        with paint(fist.top) as p:
            p.fill(FUR_B)
        for f in (fist.right, fist.left, fist.back):
            with paint(f) as p:
                p.rect(0, 0, p.w, 1.4, FUR)
                for x in range(0, int(p.w * 2)):
                    p.poly([(x * 0.5, 1.2), (x * 0.5 + 0.5, 1.2), (x * 0.5 + 0.25, 2.0)], FUR_B)
        with paint(fist.front) as p:
            for k in range(1, 4):
                p.rect(k * p.w / 4 - 0.1, 0.6, k * p.w / 4 + 0.1, p.h, SKIN_D)
            p.rect(0, 0, p.w, 0.9, FUR)
        kn = b.cube((limb.x0 - 0.5, limb.y0 - 2.0, limb.z0 - 1.9), (int(limb.w + 1), 2, 1), 0.15)  # the ridge of knuckles
        skin(kn, 82 + i)
        for k in range(4):
            x = limb.x0 - 0.4 + k * 1.6 + 0.4
            cl = b.cube((x, limb.y0 - 3.5, limb.z0 - 2.7), (1, 2, 1), 0.0, (-35, 0, 0), (x + 0.5, limb.y0 - 1.5, limb.z0 - 1.7))
            for f in cl.faces:
                with paint(f) as p:
                    pixel_shade(p, "#3a4660", tip=CLAW, grad=(0.0, 1.0), span=1.2)
            taper(cl, amount=0.5)


# ------------------------------------------------------------------------------------------ legs
def legs(rig):
    for i, limb in enumerate(rig.leg_l):
        b = limb.bone
        tufts(rig.legs_c[i], FUR, 90 + i)
        for k, (y, h, col) in enumerate(((7.0, 6, FUR), (3.5, 5, FUR_B))):
            w = b.cube((limb.x0 - 0.3, y, limb.z0 - 0.3), (int(limb.w + 1), h, int(limb.d + 1)), 0.5)
            tufts(w, col, 92 + i * 2 + k)
            ragged(w, 1.6, 92 + i * 2 + k)
            hollow(w)
        # a big bare foot: dark blue-grey skin and long claws
        foot = b.cube((limb.x0 - 0.4, 0, limb.z0 - 1.6), (int(limb.w + 1), 3, 8), 0.1)
        skin(foot, 96 + i)
        with paint(foot.top) as p:
            p.fill(SKIN_D)
        for f in (foot.right, foot.left, foot.back):
            with paint(f) as p:
                p.rect(0, 0, p.w, 1.0, FUR_B)
        toes = b.cube((limb.x0 - 0.4, 0, limb.z0 - 2.4), (int(limb.w + 1), 2, 1), 0.2)
        skin(toes, 98 + i)
        with paint(toes.front) as p:
            for k in range(1, 3):
                p.rect(k * p.w / 3 - 0.1, 0, k * p.w / 3 + 0.1, p.h, DARK)
        for k in range(3):
            x = limb.x0 + 0.1 + k * 2.0
            cl = b.cube((x, 0.0, limb.z0 - 3.6), (1, 1, 2), 0.0)
            for f in cl.faces:
                with paint(f) as p:
                    pixel_shade(p, "#3a4660", tip=CLAW, grad=(0.0, 1.0), span=1.2)
            taper(cl, ("left", "right", "top", "bottom")[:2], at_bottom=False, amount=0.4)
        icicle(b, limb.x0 + 1.0, 5.2, limb.z0 - 0.7, 2)
        icicle(b, limb.x0 + limb.w - 1.0, 5.2, limb.z0 + 1.0, 3)
        for z in (limb.z0 - 0.5, limb.z0 + limb.d + 0.5):  # knee fur tufts
            kt = b.cube((limb.x0 + 1, 8.5, z - 0.5), (3, 3, 1), 0.2)
            tufts(kt, FUR_B, 100 + i)
            ragged(kt, 1.2, 100 + i)


# ------------------------------------------------------------------------------------------ the ice club
def ice_club(rig):
    """A jagged club of solid blue ice: a bound haft, a heavy head of fused shards, a mammoth tusk frozen inside."""
    h = Hand(rig, rig.weapon, rig.hx - 0.5)
    x = h.x
    grip(h.cube((x - 0.5, 12, -5), (2, 2, 5)), "#3a2a20", "#8a6a4a")  # the haft, wrapped in hide
    pm = h.cube((x - 0.5, 12, -0.5), (2, 2, 1), inflate=0.35)
    bone_(pm, BONE, 5)
    haft = h.cube((x - 0.5, 12, -11), (2, 2, 6))
    for f in haft.faces:
        with paint(f) as p:
            pixel_shade(p, "#4a3828", span=1.6)
            k = 0.5
            while k < p.w + p.h:
                p.rect(k, 0, k + 0.3, p.h, "#9aa8bc")
                k += 2.2
    rg = h.cube((x - 0.5, 12, -11.5), (2, 2, 1), inflate=0.4)
    ice(rg, ICE_D, 1, cracks=False)
    # the head: a core of ice, with jagged shards bursting from it
    core = h.cube((x - 1.5, 10.5, -22), (5, 5, 11), inflate=0.1)
    ice(core, ICE, 2)
    mid = h.cube((x - 1.0, 11.0, -25), (4, 4, 4), inflate=0.2)
    ice(mid, "#a8e0f8", 3)
    heavy = h.cube((x - 2.0, 10.0, -19), (6, 6, 5), inflate=0.0)
    ice(heavy, ICE, 4)
    shards = [  # (x offset, y, z, size, rotation): shards jutting in every direction
        (2.6, 12.5, -20, (2, 6, 2), (0, 0, -40)),
        (-2.4, 12.5, -18, (2, 6, 2), (0, 0, 42)),
        (0.5, 14.5, -22, (2, 6, 2), (18, 0, 0)),
        (0.5, 14.5, -15, (2, 5, 2), (-20, 0, 6)),
        (0.5, 10.5, -21, (2, 5, 2), (-165, 0, 0)),
        (2.8, 10.5, -17, (2, 5, 2), (0, 0, -138)),
        (-2.6, 10.5, -23, (2, 4, 2), (0, 0, 132)),
        (0.4, 12.0, -27.0, (3, 4, 3), (-95, 0, 0)),
        (-2.0, 14.5, -24, (1, 4, 1), (14, 0, 28)),
        (3.0, 14.0, -13, (1, 4, 1), (-10, 0, -34)),
    ]
    for k, (dx, y, z, size, rot) in enumerate(shards):
        sh = h.cube((x + dx - size[0] / 2 + 0.5, y, z), size, rot, (x + dx + 0.5, y, z + size[2] / 2))
        ice(sh, ICE if k % 2 else "#6cb8e8", 10 + k, cracks=False)
        taper(sh, ("front", "back", "left", "right"), at_bottom=False, amount=0.45)
        with paint(sh.top) as p:
            p.fill(ICE_L)
    # the mammoth tusk, frozen into the head: a long ivory curve, its tip jutting out the front
    def ivory(c, i):
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, BONE, tip=shade(BONE, 0.85), grad=(0.0, 1.0), span=1.6, base=1.1)
                if f in sides(c):
                    for yy in (1.0, 3.0, 5.0):
                        p.rect(0, yy, p.w, yy + 0.25, BONE_D)
    ty = x + 4.0
    t1 = h.cube((ty - 0.5, 10.5, -25), (2, 2, 12), (-4, 0, 0), (ty, 11.5, -19), 0.05)
    ivory(t1, 0)
    t2 = h.cube((ty - 0.3, 10.9, -31.5), (1, 2, 7), (-18, 12, 0), (ty, 11.7, -25))
    ivory(t2, 1)
    taper(t2, ("left", "right"), at_bottom=False, amount=0.5)
    with paint(t2.front) as p:
        p.fill(shade(BONE, 0.9))
    for yy, zz in ((14.0, -18.0), (14.0, -23.0)):  # icicles hanging off the head
        icicle(h.bone, x + 0.5, yy + h.dy - 4.0, zz + h.dz, 2)


# ------------------------------------------------------------------------------------------ the chieftain
def build():
    # The frost giant's frame exactly (monsters.brute): the same proportions, bones, parents and pivots.
    rig = Rig(KEY, head=(6, 6, 6), torso=(12, 13, 7), arm=(5, 17, 5), leg=(5, 13, 5), gap=1, arm_drop=2.5,
              head_fwd=1.5, head_lift=-0.5, bounds=(4.5, 4.0, 1.6))
    head(rig)
    torso(rig)
    arms(rig)
    legs(rig)
    ice_club(rig)
    return rig.m
