"""v11.12 boss: Decem Hougan, the Elf King, rebuilt in full (all art is original).

Built on the same frame as his person in npcs.py: `npcs.build_person("decem", look, dress, bones)` with the same
look (his hair, the one change, is the golden blond the elf king is known for, in place of the old white) and the
same bones, so his animations (look_at_target, idle, walk, attack, cast) and the boss moves drive it.

An arrogant king in a royal robe of deep green and gold: a long robe whose open overskirt is hemmed in broad gold
embroidery of leaves, a cream under-robe with a gold panel down the front, a gold sash with an emerald leaf buckle,
wide sleeves with gold cuffs; a high stiff collar rising round the neck in three gold-edged panels; a regal mantle:
a shoulder cape of overlapping leaf-shaped plates in green and gold and a long train lined in gold, clasped at the
throat by an emerald brooch with a hanging pendant. On his head a crown of golden leaves (a band and a ring of
seven leaves, a green gem on the brow) over long blond hair, and long swept elven ears with gold cuffs. Gold rings
with gems on his fingers. In his right hand a druidic staff: a gnarled shaft of dark wood with roots at its foot,
rings of gold, and at its head four living branches curling round a glowing emerald, leaves along them and sparks of
green light drifting about it.

Boxes the robe hides, and small trims, are kept square (turned by zero degrees) so the rounded style does not spend
the budget on them.
"""
from __future__ import annotations

import math

import numpy as np

import companions as _cmp
import npcs
from modelkit import shade, mix
from companions import (GOLD, GOLD_L, GOLD_D, WOOD, WOOD_D, paint, toon, toon_metal, toon_hair, pixel_shade, hollow, sides,
                        clothe, flared_skirt, wrap, boots, hair_style, _rot, Figure)

KEY = "decem"
H = Figure.HEAD

GREEN = "#2f5a3a"     # the robe (the old model's colour)
GREEN_D = "#1c3a24"   # the deep green (the old model's darker colour)
GREEN_L = "#4f8a52"   # leaves and highlights
CREAM = "#e9e2c4"     # the under-robe and the shirt
EMER = "#63ff6b"      # the emerald light (the old gem)
EMER_D = "#1f9a3a"
BLOND = "#ecd27c"
BLOND_T = "#fff0b4"
CLEAR = (0, 0, 0, 0)


def square(*cubes):
    for c in cubes:
        if not c.rotation:
            c.rotation, c.pivot = (0, 0, 0), tuple(c.origin)
    return cubes[0] if len(cubes) == 1 else cubes


def glow(c, core="#c8ffc8", halo=EMER):
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, core, light=1.0, span=0.8, base=0.6, edge=1.2, dither=False)
            W, Hh = p.img.width, p.img.height
            for x in range(W):
                for y in (0, Hh - 1):
                    p.px(x, y, halo)
            for y in range(Hh):
                for x in (0, W - 1):
                    p.px(x, y, halo)
    return c


def gem(c, color=EMER, rim=None):
    for f in c.faces:
        with paint(f) as p:
            p.fill(shade(color, 0.7))
            p.rect(0.12, 0.12, p.w - 0.12, p.h - 0.12, color)
            p.rect(0.15, 0.15, p.w * 0.55, p.h * 0.5, mix(color, "#ffffff", 0.55))
            p.outline(rim or shade(color, 0.45))
    return c


def gold(c):
    toon_metal(c, GOLD)
    return c


def leaf(c, base=GOLD, vein=None, edge=None):
    """A leaf painted on a thin box: pointed at the tip, a midrib and side veins, transparent corners."""
    vein = vein or shade(base, 0.62)
    edge = edge or shade(base, 0.55)
    for f in c.faces:
        with paint(f) as p:
            if f in sides(c):
                W, Hh = p.w, p.h
                p.vgrad(mix(base, "#ffffff", 0.25), shade(base, 0.85))
                p.line([(W / 2, 0.2), (W / 2, Hh - 0.1)], vein)
                for k in range(1, int(Hh), 1):
                    p.line([(W / 2, Hh - k - 0.3), (0.2, Hh - k - 0.9)], vein)
                    p.line([(W / 2, Hh - k - 0.3), (W - 0.2, Hh - k - 0.9)], vein)
                # the pointed tip: cut the top corners away
                for y in range(p.p(Hh * 0.5)):
                    cut = int((p.p(Hh * 0.5) - y) / max(1, p.p(Hh * 0.5)) * p.p(W / 2 * 0.95))
                    for x in range(cut):
                        p.px(x, y, CLEAR)
                        p.px(p.img.width - 1 - x, y, CLEAR)
            else:
                p.fill(shade(base, 0.8))
    return c


def rune_vine(p, y, color, x0=0.0, x1=None, step=1.4):
    """A running vine of tiny leaves along a hem."""
    x1 = p.w if x1 is None else x1
    k = 0
    x = x0 + 0.3
    while x < x1 - 0.5:
        up = k % 2 == 0
        p.line([(x, y + 0.4), (x + step / 2, y + (0.0 if up else 0.8)), (x + step, y + 0.4)], color)
        p.px(p.p(x + step / 2), p.p(y + (0.0 if up else 0.8)) - (1 if up else 0), shade(color, 1.2))
        x += step
        k += 1


def embroider(p, color, hem=1.6, dark=None):
    dark = dark or shade(color, 0.65)
    p.rect(0, p.h - hem, p.w, p.h, color)
    p.rect(0, p.h - hem, p.w, p.h - hem + 0.25, mix(color, "#ffffff", 0.3))
    p.rect(0, p.h - 0.3, p.w, p.h, dark)
    rune_vine(p, p.h - hem + 0.45, dark, 0, p.w, 1.3)


# ------------------------------------------------------------------------------------------ robes
def robes(f):
    clothe(f, CREAM, GREEN_D, GREEN_D, sleeve=GREEN, neckline="high", trim=GOLD)
    for c in f.legs_c + f.torso:
        square(c)
    skin = f.look["skin"]
    # the cream under-robe, long, with a gold-embroidered panel down the front
    under = flared_skirt(f, CREAM, 12, None, 7, pleats=False)
    for c in under:
        for fc in sides(c):
            with paint(fc) as p:
                p.vgrad(shade(CREAM, 1.04), shade(CREAM, 0.84))
                for k in range(1, int(p.w)):
                    p.line([(k, 1.0), (k, p.h - 2.0)], shade(CREAM, 0.9))
                embroider(p, GOLD, 1.8)
    x0, w, z0, d, y0, y1, inf = f.segs[2]
    hd = d / 2 + inf + 0.1
    panel = (f.skirt_bone or f.body).cube((-1.5, y1 - 12.5, -hd - 1.0), (3, 12, 1), 0.0, (-5, 0, 0), (0, y1, -hd))
    toon(panel, GREEN)
    with paint(panel.front) as p:
        p.rect(0, 0, 0.35, p.h, GOLD).rect(p.w - 0.35, 0, p.w, p.h, GOLD)
        for k in range(5):
            y = 1.3 + k * 2.1
            p.poly([(p.w / 2, y - 0.8), (p.w / 2 + 0.7, y), (p.w / 2, y + 0.8), (p.w / 2 - 0.7, y)], GOLD)
            p.px(p.p(p.w / 2), p.p(y), EMER)
        embroider(p, GOLD, 1.0)
    # the green overskirt, open in front, broad gold hems of leaves
    over = flared_skirt(f, GREEN, 11, None, 14, pleats=False, top=y1 + 1.0)
    (f.skirt_bone or f.body).cubes.remove(over[0])
    for c in over[1:]:
        for fc in sides(c):
            with paint(fc) as p:
                p.vgrad(shade(GREEN, 1.12), shade(GREEN, 0.78))
                for k in range(1, int(p.w)):
                    p.line([(k, 0.8), (k, p.h - 2.8)], shade(GREEN, 0.78))
                embroider(p, GOLD, 2.4)
                p.rect(0, 0, 0.25, p.h, GOLD).rect(p.w - 0.25, 0, p.w, p.h, GOLD)
    # the coat over the torso: green, gold borders either side of the opening, a cream vest showing
    coat = wrap(f, 15, 24, GREEN, "cloth", 0.32, chest=True)
    square(*coat)
    f.overlays = [c for c in f.overlays if c not in coat]
    with paint(coat[0].front) as p:
        cx = p.w / 2
        p.clear(cx - 1.4, 0, cx + 1.4, p.h)
        p.rect(cx - 1.7, 0, cx - 1.4, p.h, GOLD).rect(cx + 1.4, 0, cx + 1.7, p.h, GOLD)
        p.rect(cx - 1.4, 0, cx + 1.4, 0.6, CREAM)
    for c in coat[1:]:
        with paint(c.front) as p:
            cx = p.w / 2
            p.clear(cx - 1.4, 0, cx + 1.4, p.h)
            p.rect(cx - 1.7, 0, cx - 1.4, p.h, GOLD).rect(cx + 1.4, 0, cx + 1.7, p.h, GOLD)
    for c in coat:
        for fc in (c.right, c.left):
            with paint(fc) as p:
                rune_vine(p, p.h * 0.5, GOLD, 0, p.w, 1.2)
    # the cream vest beneath: a gold-embroidered placket
    vest = f.body.cube((-2.0, 15.0, f.front + 0.2), (4, 9, 1), 0.0)
    square(vest)
    toon(vest, CREAM)
    with paint(vest.front) as p:
        for k in range(4):
            p.rect(p.w / 2 - 0.3, 1.0 + k * 2.2, p.w / 2 + 0.3, 1.6 + k * 2.2, GOLD)
        p.rect(0, 0, 0.3, p.h, GOLD_D).rect(p.w - 0.3, 0, p.w, p.h, GOLD_D)
    # the sash: gold, an emerald leaf buckle, two long tails of green
    sash = f.body.cube((-3.5, 15.0, f.front - 0.2), (7, 1, int(f.back - f.front) + 1), 0.52)
    square(sash)
    gold(sash)
    with paint(sash.front) as p:
        rune_vine(p, 0.1, GOLD_D, 0, p.w, 1.0)
    bk = f.body.cube((-1.0, 14.2, f.front - 1.1), (2, 3, 1), 0.0, (0, 0, 0), (0, 15.5, f.front - 0.6))
    leaf(bk, GOLD, GOLD_D)
    gem(f.body.cube((-0.5, 14.9, f.front - 1.6), (1, 1, 1), 0.05, (0, 0, 45), (0, 15.4, f.front - 1.1)), EMER)
    for sx in (-1, 1):
        t = (f.skirt_bone or f.body).cube((sx * 1.7 - 0.5, y1 + 0.9 - 8, -hd - 1.3), (1, 8, 1), 0.0, (-5, 0, sx * -5), (sx * 1.5, y1 + 0.9, -hd - 0.8))
        toon(t, GREEN)
        with paint(t.front) as p:
            p.rect(0, p.h - 1.0, p.w, p.h, GOLD)
            p.line([(p.w / 2, 0.3), (p.w / 2, p.h - 1.0)], GOLD_D)
    # sleeves: wide, green, gold-edged, leaf embroidery; a gold cuff at the wrist and rings on the fingers
    for limb, sx in zip(f.arm_l, (-1, 1)):
        b = limb.bone
        sl = limb.cube(limb.y0 + 3, limb.y1, 0.6)
        toon(sl, GREEN)
        hollow(sl)
        f.sleeve_cubes.append(sl)
        for fc in sides(sl):
            with paint(fc) as p:
                for k in range(1, int(p.w)):
                    p.line([(k, 1.2), (k, p.h - 2.0)], shade(GREEN, 0.8))
                embroider(p, GOLD, 1.5)
                p.rect(0, 0, p.w, 0.3, GOLD)
        flare = b.cube((limb.x0 - 0.8, limb.y0 + 2.0, limb.z0 - 0.8), (5, 2, 5), 0.0, (0, 0, 0), (limb.x0 + 1.5, limb.y0 + 4, 0))
        toon(flare, GREEN)
        hollow(flare)
        for fc in sides(flare):
            with paint(fc) as p:
                embroider(p, GOLD, 1.0)
        cuff = b.cube((limb.x0, limb.y0 + 0.6, limb.z0), (3, 2, 3), 0.3)
        square(cuff)
        gold(cuff)
        for fc in sides(cuff):
            with paint(fc) as p:
                p.rect(0, p.h / 2 - 0.2, p.w, p.h / 2 + 0.2, GOLD_D)
                p.px(p.p(p.w / 2), p.p(p.h / 2), EMER)
        for k, (dx, col) in enumerate(((0.3, EMER), (1.8, "#ff5a6a"))):  # rings on the fingers, set with gems
            rg = b.cube((limb.x0 + dx, limb.y0 - 0.7, limb.z0 - 0.3), (1, 1, 1), 0.2)
            square(rg)
            gold(rg)
            gem(b.cube((limb.x0 + dx + 0.1, limb.y0 - 0.35, limb.z0 - 0.7), (1, 1, 1), -0.2, (0, 0, 45), (limb.x0 + dx + 0.5, limb.y0, limb.z0)), col)


# ------------------------------------------------------------------------------------------ mantle and collar
def mantle(f):
    """A regal mantle: a shoulder cape of overlapping leaf plates, a long gold-lined train, a brooch and pendant."""
    # the shoulder cape: three rings of leaf plates round the shoulders, each overlapping the one above
    for ring, (y, count, ln, rx) in enumerate(((23.4, 8, 4, 28), (21.6, 8, 4, 26), (20.0, 6, 3, 24))):
        for k in range(count):
            a = 2 * math.pi * (k + 0.5 * (ring % 2)) / count
            rx_, rz_ = 4.4 + 0.6 * ring, 2.9 + 0.4 * ring
            x, z = rx_ * math.sin(a), -rz_ * math.cos(a)
            yaw = -math.degrees(a)
            c = f.body.cube((x - 1.5, y - ln, z - 0.5), (3, ln, 1), 0.0, (-rx, yaw, 0), (x, y, z))
            leaf(c, GREEN if (k + ring) % 2 == 0 else GREEN_L, GOLD, GOLD)
            with paint(c.front) as p:
                p.rect(0, p.h - 0.4, p.w, p.h, GOLD)
    # the train: a long cape, green outside, gold within, gold-edged and embroidered
    for ln, wd, col, dz, rx in ((21, 9, GREEN, 0.0, 9), (14, 7, GREEN_D, 0.6, 7)):
        c = f.cape.cube((-wd / 2, 24 - ln, f.back + 0.25 + dz), (wd, ln, 1), rotation=(rx, 0, 0), pivot=(0, 24, f.back))
        toon(c, col, top=0.08, bottom=0.2)
        with paint(c.back) as p:
            p.rect(0, 0, 0.45, p.h, GOLD).rect(p.w - 0.45, 0, p.w, p.h, GOLD)
            embroider(p, GOLD, 2.0)
            for k in range(1, int(p.w), 2):
                p.line([(k, 1.0), (k, p.h - 2.2)], shade(col, 0.8))
            if ln > 15:  # a great gold leaf-crest between the shoulders
                for j in range(3):
                    p.poly([(p.w / 2, 2.0 + j * 3), (p.w / 2 + 1.5, 3.2 + j * 3), (p.w / 2, 5.0 + j * 3), (p.w / 2 - 1.5, 3.2 + j * 3)], GOLD)
                    p.line([(p.w / 2, 2.0 + j * 3), (p.w / 2, 5.0 + j * 3)], GOLD_D)
        with paint(c.front) as p:
            p.fill(GOLD).rect(0.3, 0.0, p.w - 0.3, p.h - 0.4, mix(GOLD, "#ffffff", 0.1)).outline(GOLD_D)
            for k in range(1, int(p.w), 2):
                p.line([(k, 0.5), (k, p.h - 0.6)], shade(GOLD, 0.9))
    # the high collar: a stiff standing band round the neck and three flared gold-edged panels
    ring_ = f.body.cube((-3.5, 23.4, f.front - 0.2), (7, 2, int(f.back - f.front) + 1), 0.5)
    square(ring_)
    toon_metal(ring_, GREEN)
    hollow(ring_)
    for fc in sides(ring_):
        with paint(fc) as p:
            p.rect(0, 0, p.w, 0.4, GOLD).rect(0, p.h - 0.3, p.w, p.h, GOLD_D)
    with paint(ring_.front) as p:
        p.clear(p.w / 2 - 1.2, 0, p.w / 2 + 1.2, p.h)
    for sx in (-1, 1):  # the side panels, flared up and out round the neck
        pn = f.body.cube((sx * 3.6 - 1.0, 24.0, -0.8), (2, 5, 1), 0.0, (0, 0, sx * -30), (sx * 3.2, 24.0, 0))
        toon_metal(pn, GREEN)
        for fc in sides(pn):
            with paint(fc) as p:
                p.rect(0, 0, p.w, 0.3, GOLD).rect(0, 0, 0.3, p.h, GOLD).rect(p.w - 0.3, 0, p.w, p.h, GOLD)
                p.line([(p.w / 2, 0.8), (p.w / 2, p.h - 0.8)], GOLD_D)
                p.px(p.p(p.w / 2), p.p(2), EMER)
    bp = f.body.cube((-2.5, 24.0, f.back - 0.1), (5, 5, 1), 0.0, (8, 0, 0), (0, 24.0, f.back))
    toon_metal(bp, GREEN)
    for fc in sides(bp):
        with paint(fc) as p:
            p.rect(0, 0, p.w, 0.3, GOLD).rect(0, 0, 0.3, p.h, GOLD).rect(p.w - 0.3, 0, p.w, p.h, GOLD)
            p.poly([(p.w / 2, 0.8), (p.w / 2 + 1.0, 2.2), (p.w / 2, 4.0), (p.w / 2 - 1.0, 2.2)], GOLD)
            p.px(p.p(p.w / 2), p.p(2.2), EMER)
    # the brooch at the throat and a pendant on a chain
    gold(f.body.cube((-1.0, 21.2, f.front - 1.0), (2, 2, 1), 0.05, (0, 0, 45), (0, 22.2, f.front - 0.5)))
    gem(f.body.cube((-0.5, 21.7, f.front - 1.5), (1, 1, 1), 0.0, (0, 0, 45), (0, 22.2, f.front - 1.0)), EMER)
    ch = f.body.cube((-0.5, 17.0, f.front - 0.8), (1, 4, 1), -0.35, (0, 0, 0), (0, 21, f.front))
    gold(ch)
    gem(f.body.cube((-1.0, 15.6, f.front - 1.1), (2, 2, 1), -0.1, (0, 0, 45), (0, 16.6, f.front - 0.6)), EMER_D)


# ------------------------------------------------------------------------------------------ the head
def crown_and_ears(f):
    top = 24 + H
    band = f.head.cube((-H / 2, top - 0.2, -H / 2), (H, 1, H), 0.95)
    square(band)
    gold(band)
    hollow(band)
    for fc in sides(band):
        with paint(fc) as p:
            p.rect(0, 0, p.w, 0.3, GOLD_L).rect(0, p.h - 0.3, p.w, p.h, GOLD_D)
            rune_vine(p, 0.2, GOLD_D, 0, p.w, 1.0)
    # eight leaves round the band, the tallest at the front, each leaning out
    n = 8
    for k in range(n):
        a = 2 * math.pi * k / n
        x, z = 5.1 * math.sin(a), -5.1 * math.cos(a)
        ln = 5 if k == 0 else (4 if k in (1, n - 1) else 3)
        c = f.head.cube((x - 1.5, top + 0.9, z - 0.5), (3, ln, 1), 0.0, (14, -math.degrees(a), 0), (x, top + 0.9, z))
        leaf(c, GOLD, GOLD_D, GOLD_D)
    g = f.head.cube((-0.5, top - 0.4, -H / 2 - 1.4), (1, 2, 1), 0.1, (0, 0, 0), (0, top + 0.6, -H / 2 - 0.9))
    gem(g, EMER)
    # long, swept elven ears with gold cuffs
    skin = f.look["skin"]
    for sx in (-1, 1):
        for i, (y, ln, rz, dx) in enumerate(((27.8, 4, 40, 5.2), (31.0, 3, 66, 7.4))):
            e = f.head.cube((sx * dx - 1.0, y, -0.5), (2 if i == 0 else 1, ln, 1), 0.0, (-8 * i, 0, sx * -rz), (sx * dx, y, 0))
            toon(e, mix(skin, "#ffb0a0", 0.12 + 0.06 * i))
            for fc in (e.top, e.bottom):
                with paint(fc) as p:
                    p.fill(shade(skin, 0.92))
        cf = f.head.cube((sx * 6.4 - 0.5, 30.0, -0.5), (1, 1, 1), 0.3, (0, 0, sx * -50), (sx * 6.4, 30.5, 0))
        gold(cf)
        gem(f.head.cube((sx * 5.0 - 0.5, 26.0, -0.5), (1, 1, 1), -0.3, (0, 0, 45), (sx * 5.0, 26.5, 0)), EMER)


# ------------------------------------------------------------------------------------------ the staff
def druid_staff(f):
    """A druidic staff: a gnarled shaft with roots at its foot, gold rings, and four living branches curling round a
    glowing emerald at its head, with leaves along them."""
    wb = f.weapon
    x, zc = f.hx, f.hz - 1.0
    bottom = -3.5  # the figure stands on lifted legs: the foot of the staff reaches the ground
    L0 = f.hy - bottom  # where the hand holds it (above the foot)
    parts = [(bottom, 9, 0.0), (bottom + 9, 8, 6.0), (bottom + 17, 8, -6.0), (bottom + 25, 8, 4.0)]
    bark = "#5b3d22"

    def bark_c(c):
        toon(c, bark, top=0.0, bottom=0.0)
        for fc in sides(c):
            with paint(fc) as p:
                for y in range(2, int(p.h), 3):
                    p.line([(0, y), (p.w, y + 0.7)], shade(bark, 0.7))
                for yy in range(1, int(p.h), 4):
                    p.px(p.p(0.3), p.p(yy), shade(bark, 1.3))
        return c

    pivot_pt = np.array([x, bottom, zc])
    for i, (y0, ln, rz) in enumerate(parts):
        c = wb.cube((x - 0.5, y0, zc - 0.5), (1, ln, 1), 0.12 if i % 2 == 0 else 0.0, (0, 0, rz) if rz else None, (x, y0, zc) if rz else None)
        bark_c(c)
        if not rz:
            square(c)
    for dx, dz, rz, rx in ((-1, 0, 38, 0), (1, 0, -38, 0), (0, -1, 0, 36), (0, 1, 0, -36)):  # roots at the foot
        r = wb.cube((x + dx * 0.8 - 0.5, bottom - 0.2, zc + dz * 0.8 - 0.5), (1, 2, 1), -0.1, (rx, 0, rz), (x + dx * 0.5, bottom + 1.6, zc + dz * 0.5))
        bark_c(r)
    for y, inf in ((bottom + 9, 0.3), (bottom + 18, 0.34), (bottom + 28.5, 0.3)):  # gold rings
        rg = wb.cube((x - 0.5, y, zc - 0.5), (1, 1, 1), inf)
        square(rg)
        gold(rg)
    gp = wb.cube((x - 0.5, f.hy - 2.0, zc - 0.5), (1, 4, 1), 0.3)  # the gold-bound grip
    square(gp)
    for fc in gp.faces:
        with paint(fc) as p:
            p.fill(GREEN_D)
            for k in range(0, p.img.width + p.img.height, 3):
                p.line([(k / 4, 0), (k / 4 - p.h, p.h)], GOLD)
    # the head: a collar of gold, then four branches rising and curling inward round the emerald
    top_y = bottom + 33
    top_p = np.array([x, top_y, zc])
    gold(wb.cube((x - 0.5, top_y - 0.5, zc - 0.5), (1, 1, 1), 0.48))
    gold(wb.cube((x - 0.5, top_y + 0.6, zc - 0.5), (1, 1, 1), 0.36))
    cy = top_y + 4.2
    leaves = []
    for k, (dx, dz) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
        # each branch: three segments leaning out then curling in
        pt = np.array([x + dx * 0.7, top_y + 1.0, zc + dz * 0.7])
        angles = (34, 12, -16)
        lens = (3, 3, 2)
        for j, (ang, ln) in enumerate(zip(angles, lens)):
            rot = (-dz * ang, 0, dx * ang)
            seg = wb.cube((pt[0] - 0.5, pt[1], pt[2] - 0.5), (1, ln, 1), 0.0 if j == 2 else 0.05, rot, tuple(pt))
            bark_c(seg)
            end = pt + _rot(*rot) @ np.array([0, ln - 0.3, 0])
            if j == 1:  # a leaf at the second joint
                lf = wb.cube((end[0] - 1.0 + dx * 0.4, end[1] - 1.0, end[2] - 0.5 + dz * 0.4), (2, 2, 1), 0.0, (0, 90 if dx else 0, -dx * 30 if dx else dz * 30), tuple(end))
                leaf(lf, "#7fcf5c", GREEN, GREEN)
            pt = end
    gem_c = wb.cube((x - 1, cy - 1.5, zc - 1), (2, 3, 2), 0.3, (0, 45, 0), (x, cy, zc))
    gem(gem_c, EMER, "#c8ffc8")
    glow(wb.cube((x - 0.5, cy - 0.5, zc - 0.5), (1, 1, 1), 0.55, (45, 0, 45), (x, cy, zc)), "#e8ffe8", EMER)
    leaf(wb.cube((x - 1.0, cy + 2.4, zc - 0.5), (2, 3, 1), 0.0, (0, 0, 0), (x, cy + 2.4, zc)), "#7fcf5c", GREEN, GREEN)
    for sx_, sy_, sz_ in ((-3.8, 1.5, 0.5), (3.6, -1.0, -0.8), (-2.5, -2.8, 1.4), (2.8, 3.2, 0.8), (0.5, 5.8, -1.5)):  # sparks of green light
        glow(wb.cube((x + sx_ - 0.5, cy + sy_ - 0.5, zc + sz_ - 0.5), (1, 1, 1), -0.25))


# ------------------------------------------------------------------------------------------ the dress
def dress(f, L_):
    robes(f)
    mantle(f)
    boots(f, GREEN_D, 3, cuff=GOLD)
    hair_style(f)
    crown_and_ears(f)
    druid_staff(f)


def build():
    look, _old, bones = npcs.PEOPLE[KEY]
    return npcs.build_person(KEY, dict(look, hair=BLOND, tip=BLOND_T), dress, bones)()
