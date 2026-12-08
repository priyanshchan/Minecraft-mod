"""v11.11: Mare Bello Fiore, Guardian of the Sixth Floor, the druid - rebuilt far more detailed.

The same rig as npcs.PEOPLE["mare"] (npcs.build_person with the same look and bones); only the dress is richer: a
white-and-green druid's dress with leaf embroidery and gold trim over a white underskirt, puffed sleeves, a short
green cape on a gold-clasped capelet, white stockings and leaf-tooled boots, long dark-elf ears, and the great staff
Shadow of Yggdrasil rebuilt grander: dark twisted wood, a crown of branches round a glowing green gem, leaves and
vines. All art is original.
"""
from __future__ import annotations

import math

import numpy as np

from modelkit import shade, mix, round_off
import npcs
from companions import (
    Figure, GOLD, GOLD_L, GOLD_D, LEATHER, LEATHER_D, LEATHER_L,
    paint, toon, toon_metal, toon_leather, hollow, sides, clothe, hair_style, flared_skirt, Hand, _rot,
)

KEY = "mare"
H = Figure.HEAD

GREEN, GREEN_D, GREEN_L = "#3a6a3a", "#244a26", "#5a9a52"
WHITE = "#f4f1ea"
LEAF, LEAF_D, LEAF_L = "#4caa3c", "#2a6a24", "#8ad86a"
GLOW, GLOW_L = "#63ff6b", "#d8ffd0"
WOOD_DK, WOOD_DD = "#3a2618", "#24160e"
BOOT = "#6b4a36"


# ------------------------------------------------------------------------------------------ helpers
def keep(c):
    """Exempts a box from the rounding pass (a zero turn), so a small part costs one box, not fifteen."""
    if not c.rotation:
        c.rotation, c.pivot = (0, 0, 0), c.pivot or (0, 0, 0)
    return c


def soft(bone, c, r=0.5, ends=False):
    """Rounds a box now, on its upright edges only (six boxes), and keeps the rounding pass off it."""
    for n in round_off(bone, c, r, ends):
        keep(n)


def seg(bone, start, rot, w, length, d, inflate=0.0):
    """A box rising `length` from `start` along `rot`; returns it and the point at its far end."""
    x, y, z = start
    c = bone.cube((x - w / 2, y, z - d / 2), (w, length, d), inflate, rot, (x, y, z))
    end = np.array(start, float) + _rot(*rot) @ np.array([0, length, 0])
    return c, tuple(end)


def leaf_mark(p, x, y, s=1.0, color=GOLD, vein=None):
    """A small leaf, point up, painted at (x, y) (its stem), `s` units long."""
    p.poly([(x, y), (x - 0.38 * s, y - 0.45 * s), (x, y - s), (x + 0.38 * s, y - 0.45 * s)], color)
    p.line([(x, y), (x, y - s * 0.8)], vein or shade(color, 0.7))


def vine(p, y, color=GOLD, x0=0.2, x1=None, step=1.4, s=0.8):
    """A running vine of leaves along a line."""
    x1 = p.w - 0.2 if x1 is None else x1
    p.rect(x0, y, x1, y + 0.2, shade(color, 0.85))
    k = 0
    x = x0 + 0.4
    while x < x1 - 0.3:
        if k % 2:
            leaf_mark(p, x, y + 0.1, s, color)
        else:
            p.poly([(x, y + 0.2), (x - 0.3 * s, y + 0.65 * s), (x, y + 1.0 * s), (x + 0.3 * s, y + 0.65 * s)], color)
        x += step / 2
        k += 1


def glow_gem(c, color=GLOW):
    for f in c.faces:
        with paint(f) as p:
            p.fill(shade(color, 0.7))
            p.rect(0.15, 0.15, p.w - 0.15, p.h - 0.15, color)
            p.rect(0.3, 0.3, p.w * 0.6, p.h * 0.45, mix(color, "#ffffff", 0.55))
            p.rect(0.4, 0.4, 0.7, 0.7, "#ffffff")
    return c


def leaf_cube(c, color=LEAF):
    """A flat leaf: painted on its broad faces, the rest left clear."""
    for f in c.faces:
        with paint(f) as p:
            p.clear()
    for f in (c.front, c.back):
        with paint(f) as p:
            w, h = p.w, p.h
            p.poly([(w / 2, h), (0.05, h * 0.55), (w / 2, 0), (w - 0.05, h * 0.55)], shade(color, 0.75))
            p.poly([(w / 2, h - 0.2), (0.3, h * 0.55), (w / 2, 0.25), (w - 0.3, h * 0.55)], color)
            p.line([(w / 2, h - 0.1), (w / 2, 0.4)], mix(color, "#ffffff", 0.35))
    return c


# ------------------------------------------------------------------------------------------ the dress
def bodice(f):
    """The green bodice over the white shirt: a white panel down the front laced in gold, gold leaf vines."""
    cubes = npcs.wrap(f, 15, 24, GREEN, "cloth", 0.3)
    for i, c in enumerate(cubes):
        top_y = c.origin[1] + c.size[1]
        with paint(c.front) as p:
            cx = p.w / 2
            half = 1.2 if top_y >= 24 else 0.8
            p.rect(cx - half, 0, cx + half, p.h, WHITE)
            for sx in (-1, 1):
                p.rect(min(cx + sx * half, cx + sx * (half + 0.35)), 0, max(cx + sx * half, cx + sx * (half + 0.35)), p.h, GOLD)
            for yy in np.arange(0.5, p.h - 0.3, 0.8):  # the lacing
                p.line([(cx - half + 0.2, yy), (cx + half - 0.2, yy + 0.4)], GOLD_D)
                p.line([(cx + half - 0.2, yy), (cx - half + 0.2, yy + 0.4)], GOLD_D)
            if top_y >= 24:
                p.rect(0, 0, p.w, 0.3, GOLD)
                for sx in (-1, 1):  # a leaf spray each side of the breast
                    bx = cx + sx * 2.1
                    leaf_mark(p, bx, 3.6, 1.2, GOLD_L)
                    leaf_mark(p, bx - sx * 0.5, 4.2, 0.9, GOLD)
                    leaf_mark(p, bx + sx * 0.5, 4.4, 0.9, GOLD)
            if i == 2:
                p.rect(0, p.h - 0.4, p.w, p.h, GOLD)
        with paint(c.back) as p:
            if top_y >= 24:
                cx = p.w / 2  # a great leaf of gold between the shoulders
                leaf_mark(p, cx, 4.6, 3.2, GOLD)
                leaf_mark(p, cx - 1.3, 4.8, 1.6, GOLD_D)
                leaf_mark(p, cx + 1.3, 4.8, 1.6, GOLD_D)
            elif i == 2:
                p.rect(0, p.h - 0.4, p.w, p.h, GOLD)
            else:
                vine(p, 0.5, GOLD)
        for face in (c.right, c.left):
            with paint(face) as p:
                p.rect(p.w / 2 - 0.15, 0, p.w / 2 + 0.15, p.h, GOLD_D)
    # a gold sash-belt at the waist with a leaf clasp set with a green stone
    y = f.segs[2][4] + 1
    b = f.wrap(y, y + 1, 0.42)[0]
    toon(b, GOLD)
    hollow(b)
    for face in sides(b):
        with paint(face) as p:
            p.rect(0, 0, p.w, 0.2, GOLD_L).rect(0, p.h - 0.2, p.w, p.h, GOLD_D)
            for x in np.arange(0.3, p.w, 1.0):
                leaf_mark(p, x + 0.2, 0.9, 0.7, GOLD_D)
    soft(f.body, b)
    clasp = keep(f.body.cube((-1, y - 0.5, f.front - 0.95), (2, 2, 1), inflate=0.05))
    toon_metal(clasp, GOLD)
    with paint(clasp.front) as p:
        leaf_mark(p, 1.0, 2.0, 2.0, GOLD_D)
        p.ellipse(0.55, 0.6, 1.45, 1.5, GREEN_D).ellipse(0.7, 0.75, 1.3, 1.35, GLOW).px(3, 3, "#ffffff")
    return cubes


def skirts(f):
    """A white underskirt with a scalloped leaf hem, and over it the green skirt with gold trim and leaf vines."""
    under = flared_skirt(f, WHITE, 8, None, 9, pleats=False)
    for c in under:
        for face in sides(c):
            with paint(face) as p:
                for x in np.arange(0, p.w, 1.0):  # a hem of leaf scallops
                    p.ellipse(x, p.h - 1.1, x + 1.0, p.h + 0.2, shade(WHITE, 0.82))
                    p.ellipse(x + 0.12, p.h - 0.95, x + 0.88, p.h + 0.05, WHITE)
                p.rect(0, p.h - 1.6, p.w, p.h - 1.4, GOLD)
    over = flared_skirt(f, GREEN, 6, GOLD, 22, pleats=True, second=WHITE)
    for c in over:
        for face in (c.front, c.back):
            with paint(face) as p:
                vine(p, p.h - 2.4, GOLD_L, step=1.6, s=0.7)
                for k in range(1, int(p.w)):  # deeper folds between the leaves
                    p.rect(k - 0.08, 0.4, k + 0.08, p.h - 2.6, GREEN_D)


def sleeves_(f):
    """White shirt sleeves with green cuffs and gold bracelets, under puffed white shoulder sleeves edged in green."""
    for c in f.arms_c:
        for face in sides(c):
            with paint(face) as p:
                for y in (3.0, 6.0):
                    p.line([(0.2, y), (p.w - 0.2, y + 0.4)], shade(WHITE, 0.85))
                cut = p.h - 1.5
                p.rect(0, cut - 1.4, p.w, cut, GREEN).rect(0, cut - 1.4, p.w, cut - 1.2, GOLD).rect(0, cut - 0.2, p.w, cut, GOLD)
                leaf_mark(p, p.w / 2, cut - 0.25, 0.9, GOLD_L)
    for limb in f.arm_l:
        c = limb.bone.cube((limb.x0, limb.y1 - 4, limb.z0), (limb.w, 4, limb.d), inflate=0.55)
        toon(c, WHITE)
        hollow(c)
        for face in sides(c):
            with paint(face) as p:
                for x in np.arange(0.5, p.w, 1.0):
                    p.line([(x, 0.3), (x, p.h - 0.6)], shade(WHITE, 0.82))  # gathered puffs
                p.rect(0, p.h - 0.6, p.w, p.h, GREEN).rect(0, p.h - 0.75, p.w, p.h - 0.6, GOLD)
        soft(limb.bone, c)


def capelet(f):
    """A short green cape: a capelet over the shoulders, gold-clasped with a leaf brooch, and a cape behind it that
    reaches the hem of her skirt, lined in white, edged in gold, a great leaf embroidered on it."""
    x0, w, z0, d, y0, y1, inf = f.segs[0]
    m = f.body.cube((x0 - 1, 21.5, z0 - 0.5), (int(w + 2), 3, int(d + 1)), inflate=0.35)
    toon(m, GREEN)
    hollow(m)
    for face in sides(m):
        with paint(face) as p:
            p.rect(0, p.h - 0.5, p.w, p.h, GOLD).rect(0, p.h - 0.65, p.w, p.h - 0.5, GOLD_D)
            for x in np.arange(0.6, p.w, 1.2):
                leaf_mark(p, x, p.h - 0.7, 0.9, GOLD_D)
    with paint(m.front) as p:
        p.clear(p.w / 2 - 1.2, 0, p.w / 2 + 1.2, p.h)  # open at the throat
        p.rect(p.w / 2 - 1.5, 0, p.w / 2 - 1.2, p.h, GOLD).rect(p.w / 2 + 1.2, 0, p.w / 2 + 1.5, p.h, GOLD)
    soft(f.body, m)
    # the brooch: a gold leaf with a glowing stone, and a white jabot under it
    jab = keep(f.body.cube((-1, 20.0, f.front - 0.85), (2, 3, 1), inflate=-0.05))
    toon(jab, WHITE)
    with paint(jab.front) as p:
        for yy in (0.8, 1.6, 2.4):
            p.line([(0.2, yy), (p.w - 0.2, yy)], shade(WHITE, 0.8))
    br = keep(f.body.cube((-1, 21.8, f.front - 1.15), (2, 2, 1), inflate=-0.1))
    toon_metal(br, GOLD)
    with paint(br.front) as p:
        p.clear()
        leaf_mark(p, 1.0, 2.0, 2.0, GOLD)
        p.ellipse(0.55, 0.55, 1.45, 1.45, GREEN_D).ellipse(0.7, 0.7, 1.3, 1.3, GLOW).px(3, 3, "#ffffff")
    # the cape: a centre panel and two side panels falling from the shoulders
    for k, (cx, rot, wd, ln) in enumerate(((0.0, (12, 0, 0), 6, 11), (-3.0, (12, -20, -8), 2, 10), (3.0, (12, 20, 8), 2, 10))):
        c = f.cape.cube((cx - wd / 2, 23 - ln, f.back + 0.35), (wd, ln, 1), rotation=rot, pivot=(cx, 23, f.back + 0.35))
        toon(c, GREEN, top=0.08, bottom=0.2)
        with paint(c.back) as p:
            for x in range(1, int(p.w)):
                p.line([(x, 1), (x, p.h - 1)], shade(GREEN, 0.84))
            p.rect(0, p.h - 0.6, p.w, p.h, GOLD).rect(0, p.h - 0.75, p.w, p.h - 0.6, GOLD_D)
            if k == 0:
                p.rect(0, 0, 0.3, p.h, GOLD).rect(p.w - 0.3, 0, p.w, p.h, GOLD)
                cx_ = p.w / 2  # the great leaf of Yggdrasil, in gold thread
                leaf_mark(p, cx_, p.h - 1.5, 6.0, GOLD, GOLD_D)
                for s_ in (-1, 1):
                    leaf_mark(p, cx_ + s_ * 1.6, p.h - 2.0, 2.6, GOLD_D, GOLD)
                vine(p, 0.8, GOLD_L, step=1.4, s=0.6)
            else:
                vine(p, p.h - 2.0, GOLD_L, step=1.2, s=0.6)
            for x in range(p.img.width):  # a softly cut hem
                if x % 4 == 1:
                    p.px(x, p.img.height - 1, (0, 0, 0, 0))
        with paint(c.front) as p:
            p.fill(shade(WHITE, 0.9))
            p.rect(0, p.h - 0.6, p.w, p.h, GOLD)


def legs_(f):
    """White stockings painted on, with a green band and a gold leaf; boots tooled with leaves, gold toe caps."""
    for k, leg in enumerate(f.legs_c):
        thigh = k % 2 == 0
        for face in sides(leg):
            with paint(face) as p:
                top = 3.0 if thigh else 0.0  # the stocking's top, on the thigh (8 high above the knee)
                if thigh:
                    p.rect(0, top, p.w, p.h, WHITE)
                    p.rect(0, top, p.w, top + 0.6, GREEN).rect(0, top + 0.6, p.w, top + 0.75, GOLD)
                    if face in (leg.front,):
                        leaf_mark(p, p.w / 2, top + 1.8, 1.0, GOLD)
                else:
                    p.fill(WHITE)
                    p.rect(p.w - 0.4, 0, p.w, p.h, shade(WHITE, 0.88))
    f.stocking_top = 11
    f.boot_top = max(f.boot_top, 4)
    for limb in f.leg_l:
        c = limb.bone.cube((limb.x0, 0, limb.z0), (limb.w, 4, limb.d), inflate=limb.inflate + 0.25)
        toon_leather(c, BOOT, stitch=False)
        for face in sides(c):
            with paint(face) as p:
                p.rect(0, 0, p.w, 0.7, GREEN).rect(0, 0.7, p.w, 0.85, GOLD)
                p.rect(0, p.h - 0.5, p.w, p.h, LEATHER_D)
                leaf_mark(p, p.w / 2, p.h - 0.9, 1.6, shade(BOOT, 1.35))
        soft(limb.bone, c)
        toe = keep(limb.bone.cube((limb.x0, 0, limb.z0 - 0.75), (limb.w, 1, 1), inflate=limb.inflate + 0.25))
        toon(toe, shade(BOOT, 0.92))
        with paint(toe.front) as p:
            p.rect(0.4, 0, p.w - 0.4, p.h, GOLD)


def ears(f):
    """Long pointed dark-elf ears, swept out and up from under the bob."""
    skin = f.look["skin"]
    for sx in (-1, 1):
        base, end = seg(f.head, (sx * (H / 2 - 0.2), 27.2, 0.4), (-12, 0, sx * 60), 1, 2, 2)
        tip_, _ = seg(f.head, tuple(np.array(end) - _rot(-12, 0, sx * 60) @ np.array([0, 0.4, 0])), (-18, 0, sx * 70), 1, 3, 1, inflate=-0.12)
        for c in (base, tip_):
            toon(c, skin)
            for face in (c.front, c.back):
                with paint(face) as p:
                    p.rect(0.25, 0.3, p.w - 0.25, p.h - 0.3, shade(skin, 0.78))
        for face in sides(tip_):
            with paint(face) as p:
                W = p.img.width
                for yy in range(0, 4):
                    p.px(0, yy, (0, 0, 0, 0)).px(W - 1, yy, (0, 0, 0, 0))
    # a sprig of leaves pinned over her left ear
    for k, (rz, ry) in enumerate(((-30, 20), (10, -10), (45, 30))):
        lf = f.head.cube((H / 2 - 1.2, 30.2, -2.2 + k * 0.6), (2, 3, 1), rotation=(-10, ry, rz), pivot=(H / 2 - 0.2, 30.2, -1.7 + k * 0.6), inflate=-0.1)
        leaf_cube(lf, (LEAF, LEAF_L, LEAF)[k])


# ------------------------------------------------------------------------------------------ the staff
def yggdrasil(f):
    """Shadow of Yggdrasil: a tall staff of dark twisted wood bound in gold, a gnarled root foot, and at its head a
    crown of branches that twist up round a great glowing green gem, with leaves and hanging vines."""
    h = Hand(f, f.weapon, f.hx - 0.5)
    x = h.x - 1.8  # held at her side, clear of her head
    ax, az = x + 0.5, -3.0  # the staff's axis
    top = 30
    shaft = h.cube((x, -1, -3.5), (1, top + 1, 1), inflate=0.2)
    toon(shaft, WOOD_DK, top=0.0, bottom=0.0)
    for face in sides(shaft):
        with paint(face) as p:
            for yy in np.arange(0, p.h, 1.6):  # the twist of the grain
                p.line([(0, yy), (p.w, yy + 0.8)], WOOD_DD)
                p.line([(0, yy + 0.25), (p.w, yy + 1.05)], shade(WOOD_DK, 1.35))
            for yy in (2.0, 9.0, 18.0):  # gold bands with a leaf
                p.rect(0, yy, p.w, yy + 0.5, GOLD).rect(0, yy + 0.5, p.w, yy + 0.65, GOLD_D)
            p.rect(0, 14.5, p.w, 17.0, LEATHER_D)  # the grip
            for yy in np.arange(14.6, 17.0, 0.4):
                p.line([(0, yy), (p.w, yy + 0.2)], LEATHER_L)
    # a spiral vine round the upper shaft
    for k in range(3):
        v = h.cube((x - 0.25, 22 + k * 2.4, -3.75), (1, 3, 1), inflate=-0.05, rotation=(0, 60 * k, 22), pivot=(ax, 22 + k * 2.4, az))
        toon(v, LEAF_D)
        with paint(v.front) as p:
            leaf_mark(p, 0.5, 2.4, 1.4, LEAF_L)
    # the root foot: three gnarled roots and a gold ferrule
    toon_metal(h.cube((x, -1, -3.5), (1, 1, 1), inflate=0.35), GOLD)
    for k in range(3):
        r_, _ = seg(f.weapon, (ax, -0.2 + h.dy, az + h.dz), (150, 120 * k, 0), 1, 2, 1, inflate=-0.05)
        toon(r_, WOOD_DD)
    # the collar under the crown
    col = h.cube((x - 0.5, top - 1, -4.0), (2, 2, 2), inflate=0.0)
    toon_metal(col, GOLD)
    with paint(col.front) as p:
        leaf_mark(p, 1.0, 2.0, 1.8, GOLD_D)
    # the crown: six branches rising and curving in round the gem, tips curling over it
    gem_y = top + 4.4
    for k in range(5):
        th = 72 * k + 15
        p0 = (ax, top + 0.6 + h.dy, az + h.dz)
        b1, e1 = seg(f.weapon, p0, (-52, th, 0), 1, 2, 1, inflate=0.08)
        b2, e2 = seg(f.weapon, tuple(np.array(e1) - _rot(-52, th, 0) @ np.array([0, 0.3, 0])), (-12, th, 0), 1, 4, 1, inflate=0.0)
        b3, e3 = seg(f.weapon, tuple(np.array(e2) - _rot(-12, th, 0) @ np.array([0, 0.3, 0])), (30, th, 0), 1, 2, 1, inflate=-0.1)
        for i, b in enumerate((b1, b2, b3)):
            toon(b, ("#4a3020", "#55382a", "#6a4a30")[i])
            for face in sides(b):
                with paint(face) as p:
                    p.line([(0, 0.3), (p.w, p.h - 0.3)], WOOD_DD)
                    if i == 0 and k % 2 == 0:
                        p.rect(0, p.h - 0.6, p.w, p.h - 0.2, GOLD)
        if True:  # a leaf at every branch's elbow
            lf = f.weapon.cube((e1[0] - 1, e1[1] - 0.5, e1[2] - 0.5), (2, 3, 1), rotation=(-50, th, 0), pivot=tuple(e1), inflate=-0.05)
            leaf_cube(lf, LEAF if k % 2 else LEAF_L)
    # the gem: a tall green crystal, an inner light and a shimmer round it
    g = h.cube((x - 0.5, gem_y - 2, -4.0), (2, 4, 2), rotation=(0, 45, 0), pivot=(ax, gem_y, az), inflate=0.1)
    glow_gem(g, GLOW)
    core = h.cube((x, gem_y - 0.5, -3.5), (1, 1, 1), rotation=(45, 45, 0), pivot=(ax, gem_y, az), inflate=0.55)
    glow_gem(core, GLOW_L)
    for k in range(2):  # points of the crystal
        pt = h.cube((x, gem_y + (1.9 if k == 0 else -2.9), -3.5), (1, 1, 1), rotation=(0, 45, 0), pivot=(ax, gem_y, az), inflate=0.15)
        glow_gem(pt, mix(GLOW, "#ffffff", 0.25))
    # vines hanging from the crown, leaf-tipped
    for k, (th, ln) in enumerate(((100, 5), (220, 4), (340, 6))):
        start = (ax + 1.2 * math.sin(math.radians(th)), top + 1.0 + h.dy, az + h.dz - 1.2 * math.cos(math.radians(th)))
        v = f.weapon.cube((start[0] - 0.5, start[1] - ln, start[2] - 0.5), (1, ln, 1), rotation=(4, 0, (-1) ** k * 5), pivot=start, inflate=-0.3)
        toon(v, LEAF_D)
        with paint(v.front) as p:
            for yy in np.arange(0.6, p.h, 1.2):
                p.rect(0.1, yy, 0.9, yy + 0.35, LEAF_L)
        lf = f.weapon.cube((start[0] - 1, start[1] - ln - 2.2, start[2] - 0.5), (2, 3, 1), rotation=(0, th, 180),
                           pivot=(start[0], start[1] - ln - 0.7, start[2]), inflate=-0.1)
        leaf_cube(lf, LEAF)


def dress(f, L_):
    clothe(f, WHITE, GREEN, f.look["skin"], sleeve=WHITE, neckline="round")
    sleeves_(f)
    legs_(f)
    bodice(f)
    skirts(f)
    ears(f)
    hair_style(f)
    capelet(f)
    yggdrasil(f)


def build():
    look, _, bones = npcs.PEOPLE[KEY]
    return npcs.build_person(KEY, look, dress, bones)()
