"""v11.11: Aura Bella Fiora, Guardian of the Sixth Floor, the beast tamer - rebuilt far more detailed.

The same rig as npcs.PEOPLE["aura"] (npcs.build_person with the same look and bones); only the dress is richer: a red
ranger's vest with gold trim over a white shirt, a scarf with tails that blow back, dark shorts, red-and-gold
gauntlets, tall boots, a dragon-scale emblem and beast-fang charms, a gold-handled whip coiled at her hip and a big
ornate composite bow across her back. All art is original.
"""
from __future__ import annotations

import math

import numpy as np

from modelkit import shade, mix, round_off
import npcs
from companions import (
    Figure, GOLD, GOLD_L, GOLD_D, LEATHER, LEATHER_D, LEATHER_L, BONE, BONE_D,
    paint, toon, toon_metal, toon_leather, hollow, sides, clothe, hair_style, Hand, grip, _rot,
)

KEY = "aura"
H = Figure.HEAD

RED, RED_D, RED_L = "#b3241c", "#7a1410", "#e0473a"
WHITE = "#f4f1ea"
SHORTS = "#2a2a33"
BOOT = "#6b4a36"
EMERALD = "#46e070"
SAPPHIRE = "#5ab0ff"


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


def gem(c, color):
    """A cut gem: a bright facet, a glint and a dark rim on every face."""
    for f in c.faces:
        with paint(f) as p:
            p.fill(shade(color, 0.75))
            p.rect(0.12, 0.12, p.w - 0.12, p.h - 0.12, color)
            p.rect(0.15, 0.15, p.w * 0.55, p.h * 0.5, mix(color, "#ffffff", 0.45))
            p.px(1, 1, "#ffffff")
    return c


def gold_edge(p, top=True, bottom=True, left=False, right=False, w=0.35):
    if top:
        p.rect(0, 0, p.w, w, GOLD_L).rect(0, w, p.w, w + 0.12, GOLD_D)
    if bottom:
        p.rect(0, p.h - w, p.w, p.h, GOLD).rect(0, p.h - w - 0.12, p.w, p.h - w, GOLD_D)
    if left:
        p.rect(0, 0, w, p.h, GOLD)
    if right:
        p.rect(p.w - w, 0, p.w, p.h, GOLD)


def scroll(p, y, color=GOLD, x0=0.3, x1=None, step=1.5):
    """A running band of gold scrollwork (small leaves on a line)."""
    x1 = p.w - 0.3 if x1 is None else x1
    p.rect(x0, y, x1, y + 0.25, shade(color, 0.85))
    x = x0
    k = 0
    while x < x1 - 0.5:
        dy = -0.5 if k % 2 == 0 else 0.5
        p.rect(x + 0.4, y + min(0, dy), x + 0.9, y + max(0, dy) + 0.25, color)
        x += step / 2
        k += 1


# ------------------------------------------------------------------------------------------ the parts
def vest(f):
    """The red ranger's vest: open over the shirt, gold-edged, gold buttons and scrollwork, a beast sigil behind."""
    cubes = npcs.wrap(f, 15, 24, RED, "cloth", 0.3)
    for i, c in enumerate(cubes):
        top_y = c.origin[1] + c.size[1]
        with paint(c.front) as p:
            cx = p.w / 2
            # the opening: white shirt showing down the middle, narrowing to the waist
            half = 1.0 if top_y >= 24 else 0.65
            p.rect(cx - half, 0, cx + half, p.h, WHITE)
            p.rect(cx - half, 0, cx - half + 0.12, p.h, shade(WHITE, 0.8))
            p.rect(cx - 0.12, 0, cx + 0.12, p.h, shade(WHITE, 0.85))  # the shirt's placket
            for side in (-1, 1):
                ex = cx + side * half
                p.rect(min(ex, ex + side * 0.45), 0, max(ex, ex + side * 0.45), p.h, GOLD)
                p.rect(min(ex + side * 0.45, ex + side * 0.6), 0, max(ex + side * 0.45, ex + side * 0.6), p.h, GOLD_D)
            if top_y >= 24:  # lapels, buttons and the dragon-scale emblem over her heart
                for side in (-1, 1):
                    ex = cx + side * half
                    p.poly([(ex, 0), (ex + side * 1.4, 0), (ex + side * 0.5, 2.0)], RED_L)
                    p.line([(ex + side * 1.4, 0), (ex + side * 0.5, 2.0)], GOLD)
                for y in (2.6, 4.0):
                    p.rect(cx - 0.3, y, cx + 0.3, y + 0.5, GOLD_L).px(int(cx * 4), int(y * 4), "#ffffff")
                p.rect(0, 0, p.w, 0.3, GOLD)
            if i == 1:  # the waist: a laced panel at each side
                for side in (-1, 1):
                    lx = cx + side * 2.2
                    for y in (0.4, 1.3, 2.2):
                        p.line([(lx - 0.4, y), (lx + 0.4, y + 0.5)], GOLD_L)
            if i == 2:
                p.rect(0, p.h - 0.4, p.w, p.h, GOLD).rect(0, p.h - 0.55, p.w, p.h - 0.4, GOLD_D)
        with paint(c.back) as p:
            if top_y >= 24:  # a gold sigil of a beast's head between the shoulders
                cx = p.w / 2
                p.rect(0, 0, p.w, 0.3, GOLD)
                p.ellipse(cx - 1.6, 1.2, cx + 1.6, 4.2, GOLD_D).ellipse(cx - 1.3, 1.45, cx + 1.3, 3.95, RED_D)
                p.poly([(cx - 1.4, 1.6), (cx - 0.9, 0.7), (cx - 0.5, 1.6)], GOLD)  # ears
                p.poly([(cx + 0.5, 1.6), (cx + 0.9, 0.7), (cx + 1.4, 1.6)], GOLD)
                p.rect(cx - 0.8, 2.2, cx - 0.35, 2.6, GOLD_L).rect(cx + 0.35, 2.2, cx + 0.8, 2.6, GOLD_L)
                p.poly([(cx - 0.4, 3.0), (cx + 0.4, 3.0), (cx, 3.6)], GOLD)
                scroll(p, 4.55)
            elif i == 2:
                p.rect(0, p.h - 0.4, p.w, p.h, GOLD)
            else:
                scroll(p, 0.8)
        for face in (c.right, c.left):
            with paint(face) as p:
                p.rect(p.w / 2 - 0.12, 0, p.w / 2 + 0.12, p.h, GOLD_D)
                if i == 2:
                    p.rect(0, p.h - 0.4, p.w, p.h, GOLD)
    return cubes


def shirt_and_shorts(f):
    """Paint on the body: the shirt's sleeves with gold cuffs and armbands, the shorts on her thighs."""
    for c in f.arms_c:
        for face in sides(c):
            with paint(face) as p:
                for y in (2.0, 5.0, 7.5):  # soft folds
                    p.line([(0.2, y), (p.w - 0.2, y + 0.4)], shade(WHITE, 0.86))
                p.rect(0, 3.0, p.w, 3.6, RED).rect(0, 3.0, p.w, 3.15, GOLD).rect(0, 3.45, p.w, 3.6, GOLD)  # armband
    for k, thigh in enumerate(f.legs_c[0::2]):
        for face in sides(thigh):
            with paint(face) as p:
                p.rect(0, 0, p.w, 4.2, SHORTS)
                p.rect(0, 0, p.w, 0.6, shade(SHORTS, 1.25))
                for x in (0.7, 1.9):
                    p.line([(x, 0.8), (x + 0.2, 3.6)], shade(SHORTS, 0.75))
                p.rect(0, 3.8, p.w, 4.2, RED).rect(0, 4.2, p.w, 4.35, GOLD)
                if face is thigh.right and k == 0 or face is thigh.left and k == 1:  # a gold stripe down the outside
                    p.rect(p.w / 2 - 0.2, 0, p.w / 2 + 0.2, 3.8, GOLD)
    for c in f.torso:  # the hips under the vest: the shorts' waistband
        if c.origin[1] < 16:
            for face in sides(c):
                with paint(face) as p:
                    p.fill(SHORTS)


def scarf(f):
    """A white scarf edged in red and gold round her neck, its two tails blown back over her right shoulder."""
    x0, w, z0, d, y0, y1, inf = f.segs[0]
    ring = f.body.cube((x0 - 0.5, 22.5, z0 - 0.5), (int(w + 1), 2, int(d + 1)), inflate=0.3)
    toon(ring, WHITE)
    hollow(ring)
    for face in sides(ring):
        with paint(face) as p:
            p.rect(0, p.h - 0.4, p.w, p.h, RED).rect(0, p.h - 0.55, p.w, p.h - 0.4, GOLD)
            for x in range(1, int(p.w * 2)):
                p.line([(x / 2, 0.3), (x / 2 + 0.3, p.h - 0.6)], shade(WHITE, 0.88))
    soft(f.body, ring)
    knot = keep(f.body.cube((-3.2, 21.6, f.front - 0.9), (2, 2, 1), inflate=0.1))
    toon(knot, WHITE)
    with paint(knot.front) as p:
        p.rect(0, p.h - 0.35, p.w, p.h, RED).line([(0.3, 0.3), (1.6, 1.5)], shade(WHITE, 0.8))
    for k, (dx, rot, length) in enumerate(((-2.2, (32, 0, -14), 6), (-0.8, (22, 0, -4), 5))):
        t = f.cape.cube((dx - 1, 22.5 - length, f.back + 0.3), (2, length, 1), rotation=rot, pivot=(dx, 22.5, f.back + 0.3))
        toon(t, WHITE)
        for face in (t.front, t.back, t.right, t.left):
            with paint(face) as p:
                p.rect(0, p.h - 0.9, p.w, p.h - 0.55, RED).rect(0, p.h - 0.55, p.w, p.h - 0.4, GOLD)
                for x in range(int(p.img.width)):
                    if x % 3 == 0:  # a fringe
                        p.px(x, p.img.height - 1, (0, 0, 0, 0))


def belt_and_charms(f):
    """A leather belt with a gold dragon buckle, a pouch, and three beast fangs hung from it on gold rings."""
    y = f.segs[2][4] + 1
    b = f.wrap(y, y + 1, 0.42)[0]
    toon_leather(b, LEATHER_D, stitch=False)
    hollow(b)
    for face in sides(b):
        with paint(face) as p:
            p.rect(0, 0, p.w, 0.15, GOLD_D).rect(0, p.h - 0.15, p.w, p.h, GOLD_D)
            for x in range(1, int(p.w)):
                p.rect(x - 0.1, 0.35, x + 0.1, 0.65, GOLD)  # studs
    soft(f.body, b)
    # the dragon-scale buckle: a gold plate set with scales and an emerald eye
    bk = keep(f.body.cube((-1.5, y - 0.5, f.front - 0.95), (3, 2, 1), inflate=0.05))
    toon_metal(bk, GOLD)
    with paint(bk.front) as p:
        p.rect(0.15, 0.15, p.w - 0.15, p.h - 0.15, GOLD_D)
        for r_, row in enumerate((0.3, 0.8, 1.3)):
            for x in np.arange(0.3 + (r_ % 2) * 0.35, p.w - 0.4, 0.7):
                p.ellipse(x, row, x + 0.6, row + 0.6, GOLD_L if r_ == 0 else GOLD).px(int(x * 4) + 1, int(row * 4) + 2, GOLD_D)
        p.ellipse(1.1, 0.55, 1.9, 1.45, "#0f3a1a").ellipse(1.25, 0.7, 1.75, 1.3, EMERALD).px(5, 3, "#ffffff")
    # a pouch on her left hip, a gold clasp
    pc = keep(f.body.cube((2.6, y - 2.3, -1.2), (1, 2, 2), inflate=0.2))
    toon_leather(pc, LEATHER)
    with paint(pc.left) as p:
        p.rect(0, 0, p.w, 0.7, LEATHER_L).rect(p.w / 2 - 0.3, 0.5, p.w / 2 + 0.3, 1.0, GOLD)
    # three fangs on gold rings, hanging at the front-left of the belt
    for k, (x, ln) in enumerate(((0.9, 2), (1.8, 3), (2.6, 2))):
        ring_ = keep(f.body.cube((x - 0.5, y - 0.7, f.front - 0.95), (1, 1, 1), inflate=-0.3))
        toon_metal(ring_, GOLD)
        fang = f.body.cube((x - 0.5, y - 0.8 - ln, f.front - 1.0), (1, ln, 1), inflate=-0.22,
                           rotation=(0, 0, (-1) ** k * 6), pivot=(x, y - 0.8, f.front - 0.5))
        for face in fang.faces:
            with paint(face) as p:
                p.vgrad(BONE, BONE_D)
                p.rect(0, 0, p.w, 0.4, shade(BONE_D, 0.8))
                p.rect(0, p.h - 0.5, p.w, p.h, mix(BONE, "#ffffff", 0.5))
        for face in (fang.right, fang.left, fang.front, fang.back):  # a point: clear the lower corners
            with paint(face) as p:
                W, Hh = p.img.width, p.img.height
                for yy in range(Hh - 2, Hh):
                    p.px(0, yy, (0, 0, 0, 0)).px(W - 1, yy, (0, 0, 0, 0))


def gauntlets(f):
    """Red leather gauntlets with gold cuffs and gold scale plates over the backs of the forearms; white gloves."""
    for limb, arm in zip(f.arm_l, f.arms_c):
        for face in sides(arm):  # the gloved hand under it
            with paint(face) as p:
                p.rect(0, p.h - 1.5, p.w, p.h, WHITE).rect(0, p.h - 1.5, p.w, p.h - 1.3, shade(WHITE, 0.8))
        with paint(arm.bottom) as p:
            p.fill(shade(WHITE, 0.85))
        g = limb.bone.cube((limb.x0, limb.y0 + 1.5, limb.z0), (limb.w, 4, limb.d), inflate=0.32)
        toon_leather(g, RED, stitch=False)
        hollow(g)
        for face in sides(g):
            with paint(face) as p:
                p.rect(0, 0, p.w, 0.6, GOLD).rect(0, 0.6, p.w, 0.75, GOLD_D)
                p.rect(0, p.h - 0.5, p.w, p.h, GOLD).rect(0, p.h - 0.65, p.w, p.h - 0.5, GOLD_D)
                for row in range(3):  # dark red scales, each rimmed in gold below
                    yy = 1.0 + row * 0.85
                    for x in np.arange(0.1 + (row % 2) * 0.35, p.w - 0.3, 0.7):
                        p.ellipse(x, yy, x + 0.65, yy + 0.75, shade(RED, 0.8 + row * 0.08)).rect(x + 0.15, yy + 0.6, x + 0.5, yy + 0.75, GOLD_D)
        soft(limb.bone, g)
        # a gold knuckle plate with a small gem
        gx = limb.x0 + limb.w / 2
        kn = keep(limb.bone.cube((gx - 1, limb.y0 + 2.5, limb.z0 - 0.75), (2, 2, 1), inflate=-0.05))
        toon_metal(kn, GOLD)
        with paint(kn.front) as p:
            p.ellipse(0.5, 0.5, 1.5, 1.5, shade(RED, 0.6)).ellipse(0.65, 0.65, 1.35, 1.35, RED_L).px(3, 3, "#ffffff")


def boots_(f):
    """Tall brown boots: gold cuffs, gold toe caps, laces and a gold knee guard set with a gem."""
    f.boot_top = max(f.boot_top, 5)
    for k, limb in enumerate(f.leg_l):
        c = limb.bone.cube((limb.x0, 0, limb.z0), (limb.w, 5, limb.d), inflate=limb.inflate + 0.25)
        toon_leather(c, BOOT, stitch=False)
        for face in sides(c):
            with paint(face) as p:
                p.rect(0, 0, p.w, 0.9, GOLD).rect(0, 0.9, p.w, 1.1, GOLD_D)
                p.rect(0, p.h - 0.6, p.w, p.h, LEATHER_D)  # the sole
                if face is c.front:
                    for yy in np.arange(1.4, 4.2, 0.6):  # laces
                        p.line([(p.w / 2 - 0.6, yy), (p.w / 2 + 0.6, yy + 0.3)], "#e8d8b0")
                    p.rect(p.w / 2 - 0.08, 1.2, p.w / 2 + 0.08, 4.3, shade(BOOT, 0.6))
                else:
                    p.line([(0.3, 2.2), (p.w - 0.3, 2.6)], shade(BOOT, 0.75))
        soft(limb.bone, c)
        toe = keep(limb.bone.cube((limb.x0, 0, limb.z0 - 0.75), (limb.w, 1, 1), inflate=limb.inflate + 0.25))
        toon(toe, shade(BOOT, 0.92))
        with paint(toe.front) as p:
            p.rect(0.3, 0, p.w - 0.3, p.h, GOLD).rect(0.3, p.h - 0.25, p.w - 0.3, p.h, GOLD_D)
        with paint(toe.top) as p:
            p.rect(0.3, 0, p.w - 0.3, 0.5, GOLD_L)
        # the knee guard: a dark leather plate at the boot's top, rimmed in gold, a red gem in it
        kg = keep(limb.bone.cube((limb.x0 + 0.5, 4.3, limb.z0 - 0.8), (2, 2, 1), inflate=-0.1))
        toon_leather(kg, LEATHER_D, stitch=False)
        with paint(kg.front) as p:
            p.clear()
            p.poly([(0, 0), (p.w, 0), (p.w, p.h * 0.6), (p.w / 2, p.h), (0, p.h * 0.6)], GOLD_D)
            p.poly([(0.25, 0.2), (p.w - 0.25, 0.2), (p.w - 0.25, p.h * 0.55), (p.w / 2, p.h - 0.3), (0.25, p.h * 0.55)], LEATHER_D)
            p.ellipse(0.6, 0.5, 1.4, 1.3, RED_D).ellipse(0.72, 0.62, 1.28, 1.18, RED_L).px(3, 3, "#ffffff")


def ears(f):
    """Long pointed dark-elf ears, swept back and up."""
    skin = f.look["skin"]
    for sx in (-1, 1):
        base, end = seg(f.head, (sx * (H / 2 - 0.2), 27.4, 0.4), (-14, 0, sx * 56), 1, 2, 2, inflate=0.0)
        tip_, _ = seg(f.head, tuple(np.array(end) - _rot(-14, 0, sx * 56) @ np.array([0, 0.4, 0])), (-20, 0, sx * 66), 1, 3, 1, inflate=-0.12)
        for c in (base, tip_):
            toon(c, skin)
            for face in (c.front, c.back):
                with paint(face) as p:
                    p.rect(0.25, 0.3, p.w - 0.25, p.h - 0.3, shade(skin, 0.78))
        with paint(tip_.front) as p:
            p.rect(0, p.h - 1.0, p.w, p.h, shade(skin, 1.08))
        for face in sides(tip_):  # a pointed tip
            with paint(face) as p:
                W = p.img.width
                for yy in range(0, 4):
                    p.px(0, yy, (0, 0, 0, 0)).px(W - 1, yy, (0, 0, 0, 0))


def shoulder_guard(f):
    """A red leather guard on her left (bow) shoulder, edged in gold, a gold stud."""
    limb = f.arm_l[1]
    c = limb.bone.cube((limb.x0 - 0.6, limb.y1 - 2.2, limb.z0 - 0.6), (3, 2, 3), inflate=0.2, rotation=(0, 0, 14),
                       pivot=(limb.x0 + limb.w / 2, limb.y1, 0))
    toon_leather(c, RED, stitch=False)
    for face in sides(c):
        with paint(face) as p:
            gold_edge(p, top=False)
            p.ellipse(p.w / 2 - 0.4, 0.4, p.w / 2 + 0.4, 1.2, GOLD_L)
    with paint(c.top) as p:
        p.rect(0, 0, p.w, 0.3, GOLD).rect(0, p.h - 0.3, p.w, p.h, GOLD)


def whip(f):
    """Her whip: a gold-bound handle in hand with an emerald pommel, the braided lash coiled in loops at her hip."""
    h = Hand(f, f.weapon, f.hx - 0.5)
    x = h.x
    hd = h.cube((x, 12.5, -6), (1, 1, 4))
    grip(hd, "#3a1a10", GOLD)
    with paint(hd.right) as p:
        p.rect(0, 0, 0.5, p.h, GOLD).rect(p.w - 0.5, 0, p.w, p.h, GOLD)
    with paint(hd.left) as p:
        p.rect(0, 0, 0.5, p.h, GOLD).rect(p.w - 0.5, 0, p.w, p.h, GOLD)
    toon_metal(h.cube((x - 0.25, 12.25, -2.7), (1, 1, 1), inflate=0.22), GOLD)  # the pommel collar
    gem(h.cube((x - 0.25, 12.25, -2.0), (1, 1, 1), inflate=0.08), EMERALD)  # the pommel stone
    toon_metal(h.cube((x - 0.25, 12.25, -6.8), (1, 1, 1), inflate=0.2), GOLD)  # the ferrule
    # the lash runs back from the ferrule and down into a coil that hangs at her hip
    lash = h.cube((x, 8.8, -7.0), (1, 4, 1), inflate=-0.3, rotation=(-28, 0, 0), pivot=(x + 0.5, 12.5, -6.6))
    toon_leather(lash, "#5a3a26", stitch=False)
    for k, (dx, dy, dz, ry, size) in enumerate(((-0.6, 6.2, -6.4, 40, 5), (-0.2, 6.6, -6.0, 25, 4))):
        disc = h.cube((x + dx, dy, dz), (size, size, 1), rotation=(4, ry, 0), pivot=(x + dx, dy + size / 2, dz + 0.5))
        for face in disc.faces:
            with paint(face) as p:
                p.clear()
        for face in (disc.front, disc.back):  # the braided loops of the coil, seen flat
            with paint(face) as p:
                n = size
                for ring in range(3):
                    a, b = 0.15 + ring * 0.55, n - 0.15 - ring * 0.55
                    col = ("#6b4a36", "#5a3a26", "#7a5640")[ring]
                    p.ellipse(a, a, b, b, shade(col, 0.6)).ellipse(a + 0.12, a + 0.12, b - 0.12, b - 0.12, col)
                    for t in range(0, 360, 40):  # the braid
                        rr = (b - a) / 2 - 0.2
                        px_ = n / 2 + rr * math.cos(math.radians(t + ring * 20))
                        py_ = n / 2 + rr * math.sin(math.radians(t + ring * 20))
                        p.rect(px_ - 0.1, py_ - 0.1, px_ + 0.15, py_ + 0.15, shade(col, 1.35))
                c_ = n / 2
                hole = 0.15 + 3 * 0.55
                p.ellipse(hole, hole, n - hole, n - hole, (0, 0, 0, 0))
                p.rect(c_ - 0.25, 0.1, c_ + 0.25, 0.9, GOLD)  # a gold binding round the coil


def great_bow(f):
    """A big ornate composite bow slung across her back: a gold-bound riser with a sapphire, horn-and-red limbs that
    sweep out and recurve at gold-capped tips, a taut string; with a red strap across her chest."""
    bone = f.body
    z = f.back + 1.15
    tilt = -62  # slung across her back, from her right shoulder down to her left hip
    cx, cy = 0.0, 18.0
    # the riser and its grip
    riser = bone.cube((cx - 0.75, cy - 2.5, z - 0.5), (1, 5, 1), inflate=0.15, rotation=(0, 0, tilt), pivot=(cx, cy, z))
    toon(riser, "#3a2418")
    for face in riser.faces:
        with paint(face) as p:
            if face in (riser.front, riser.back, riser.right, riser.left):
                p.rect(0, 1.6, p.w, 3.4, LEATHER_D)
                for yy in np.arange(1.7, 3.3, 0.4):
                    p.line([(0, yy), (p.w, yy + 0.2)], LEATHER_L)
                p.rect(0, 1.45, p.w, 1.65, GOLD).rect(0, 3.35, p.w, 3.55, GOLD)
                p.rect(0, 0, p.w, 0.4, GOLD).rect(0, p.h - 0.4, p.w, p.h, GOLD)
    jewel = gem(bone.cube((cx - 0.75, cy - 0.5, z - 0.95), (1, 1, 1), inflate=0.05, rotation=(0, 0, tilt), pivot=(cx, cy, z)), SAPPHIRE)
    # the limbs: three segments each, bending away from the string and recurving at the tips
    limb_col, horn = RED, "#e8dcc0"
    for sgn in (1, -1):
        point = np.array(_rot(0, 0, tilt) @ np.array([-0.25, sgn * 2.4, 0])) + np.array([cx, cy, z])
        bends = (12, 10, -36)
        ang = 0.0
        for i, (bend, ln) in enumerate(zip(bends, (5, 5, 3))):
            ang += bend
            rz = tilt + (ang if sgn > 0 else 180 - ang)
            c, end = seg(bone, tuple(point), (0, 0, rz), 1, ln, 1, inflate=0.12 - i * 0.04)
            for face in c.faces:
                with paint(face) as p:
                    p.vgrad(shade(limb_col, 1.15), shade(limb_col, 0.85))
                    p.rect(0, 0, 0.35, p.h, horn).rect(p.w - 0.35, 0, p.w, p.h, shade(horn, 0.8))  # horn laminate
                    for yy in np.arange(0.6, p.h, 1.2):
                        p.line([(0.3, yy), (p.w - 0.3, yy + 0.5)], GOLD)  # gold wire wrap
            point = np.array(end) - _rot(0, 0, rz) @ np.array([0, 0.3, 0])
        cap_ = bone.cube((point[0] - 0.5, point[1] - 0.5, point[2] - 0.5), (1, 1, 1), inflate=0.15, rotation=(0, 0, tilt), pivot=tuple(point))
        toon_metal(cap_, GOLD)
        if sgn > 0:
            top_tip = point
        else:
            low_tip = point
    # the string, from tip to tip
    d = np.array(low_tip) - np.array(top_tip)
    length = float(np.linalg.norm(d[:2]))
    ang = np.degrees(np.arctan2(d[0], -d[1]))
    s = bone.cube((top_tip[0] - 0.5, top_tip[1] - length, z + 0.1 - 0.5), (1, int(round(length)), 1), inflate=-0.42,
                  rotation=(0, 0, -ang), pivot=(top_tip[0], top_tip[1], z + 0.1))
    toon(s, "#f4efe0", outline=False)
    # the strap across her chest, from the left hip over the right shoulder
    strap = f.body.cube((-0.5, 14.5, f.front - 0.75), (1, 11, 1), rotation=(0, 0, -36), pivot=(0, 19.5, f.front - 0.25), inflate=-0.1)
    toon_leather(strap, RED_D, stitch=False)
    for face in (strap.front, strap.back):
        with paint(face) as p:
            p.rect(0, 0, 0.18, p.h, GOLD).rect(p.w - 0.18, 0, p.w, p.h, GOLD)
            p.rect(0, 4.5, p.w, 5.5, GOLD).ellipse(0.2, 4.7, 0.8, 5.3, EMERALD)  # a gold boss on the strap
    sb = f.body.cube((-0.5, 14.5, f.back - 0.25), (1, 11, 1), rotation=(0, 0, 36), pivot=(0, 19.5, f.back - 0.25), inflate=-0.1)
    toon_leather(sb, RED_D, stitch=False)


def dress(f, L_):
    clothe(f, WHITE, SHORTS, f.look["skin"], sleeve=WHITE, neckline="round")
    shirt_and_shorts(f)
    vest(f)
    belt_and_charms(f)
    gauntlets(f)
    boots_(f)
    ears(f)
    hair_style(f)
    scarf(f)
    shoulder_guard(f)
    great_bow(f)
    whip(f)


def build():
    look, _, bones = npcs.PEOPLE[KEY]
    return npcs.build_person(KEY, look, dress, bones)()
