"""v11.12 boss: Rubedo, the strongest of the Pleiades Stars, rebuilt in full (all art is original).

Built on the same frame as her person in npcs.py: `npcs.build_person("rubedo", look, dress, bones)` with the same look
and the same bones (the swaying `robe`), plus one added bone, `runes` (a child of `body`), so her animations
(look_at_target, idle, robe_walk, attack, cast) and the boss moves drive her as before.

A small, silent automaton in arcane armour: a hooded mantle of crimson lined with black and edged in gold falls from
her shoulders (a short capelet over a long cape), the hood lined in black and pointed at the back; under it a mask
of white porcelain with cut-out corners, a crimson jewel on the brow, narrow glowing crimson eyes and a thin line for
a mouth (the hair that is hers still falls in two crimson locks to the chest). A black cuirass edged in gold with a
crimson-and-gold rune heart, gorget, pauldrons of three lames with spikes, a gold sash with a glowing gem, tassets
of black and crimson, her white gown still showing in front between the open black overskirt, and sabatons and
greaves with gold knee cops. Her gauntlets are crimson crystal: faceted vambraces with shards along the forearm and
back of the hand. The red halo stays over her head, as a ring of glowing runes. On the added `runes` bone a great
ring of arcane rune tablets turns behind her back and three crimson orbs float at her sides.

Boxes the gown hides, and small trims, are kept square (turned by zero degrees) so the rounded style does not spend
the budget on them.
"""
from __future__ import annotations

import math

import numpy as np

import companions as _cmp
import npcs
from modelkit import shade, mix
from companions import (GOLD, GOLD_L, GOLD_D, paint, toon, toon_metal, toon_hair, pixel_shade, hollow, sides, clothe,
                        flared_skirt, wrap, lock, _rot, Figure)

KEY = "rubedo"
H = Figure.HEAD

CRIM = "#c2171d"      # her crimson (hair, eyes, trim of the old model)
CRIM_D = "#7a0f16"    # the deep crimson of the mantle's folds
CRIM_L = "#ff3a36"    # glowing crimson
CRIM_G = "#ff9a80"    # the glow's heart
BLACK = "#1b161d"
BLACK_L = "#34293a"
WHITE = "#f4f1ea"     # the old gown
PORC = "#f0ebe6"      # the mask's porcelain
CRYS = "#d8222f"      # crimson crystal
CRYS_L = "#ff7a88"
CRYS_D = "#6a0a18"
CLEAR = (0, 0, 0, 0)


def square(*cubes):
    for c in cubes:
        if not c.rotation:
            c.rotation, c.pivot = (0, 0, 0), tuple(c.origin)
    return cubes[0] if len(cubes) == 1 else cubes


def glow(c, core=CRIM_G, halo=CRIM_L):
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


def crystal(c, base=CRYS, hi=CRYS_L, deep=CRYS_D, glint=True):
    """Faceted crimson crystal: bright at the heart, deep red at the foot, white glints and a dark outline."""
    for f in c.faces:
        with paint(f) as p:
            p.vgrad(mix(base, hi, 0.55), shade(deep, 1.1))
            if f in sides(c) and p.w >= 1 and p.h >= 1.5:
                p.rect(p.w * 0.5, 0, p.w, p.h, base)
                p.line([(p.w * 0.5, 0), (p.w * 0.5, p.h)], hi)
                if glint:
                    p.px(p.p(p.w * 0.2), p.p(p.h * 0.25), "#ffffff")
            p.outline(shade(deep, 0.8))
    return c


def rune(p, x, y, k=0, cell=0.4, color=CRIM_L):
    from monsters import RUNE_GLYPHS
    g = RUNE_GLYPHS[k % len(RUNE_GLYPHS)]
    for j, row in enumerate(g):
        for i, ch in enumerate(row):
            if ch == "X":
                p.rect(x + i * cell, y + j * cell, x + (i + 1) * cell, y + (j + 1) * cell, color)


def plate(c, base=BLACK, edge=GOLD, rim=0.3):
    toon_metal(c, base)
    for f in sides(c):
        with paint(f) as p:
            if p.h >= 1 and p.w >= 1:
                p.rect(0, 0, p.w, rim, mix(edge, "#ffffff", 0.25)).rect(0, p.h - rim, p.w, p.h, shade(edge, 0.7))
                p.rect(0, 0, rim * 0.7, p.h, edge).rect(p.w - rim * 0.7, 0, p.w, p.h, shade(edge, 0.85))
    return c


def gold(c):
    toon_metal(c, GOLD)
    return c


# ------------------------------------------------------------------------------------------ the head
def mask_face(f):
    """The mask: a plate of white porcelain over the face, its corners cut away, narrow glowing eyes, a crimson jewel."""
    mk = f.head.cube((-3.0, 24.4, -H / 2 - 1.0), (6, 6, 1), 0.0)
    toon(mk, PORC)
    with paint(mk.front) as p:
        W, Hh = p.w, p.h
        cx = W / 2
        p.vgrad(shade(PORC, 1.04), shade(PORC, 0.88))
        p.clear(0, 0, 0.7, 1.0).clear(W - 0.7, 0, W, 1.0)        # cut-away corners: a long, narrow shield
        p.clear(0, Hh - 2.0, 1.0, Hh).clear(W - 1.0, Hh - 2.0, W, Hh)
        p.clear(0.9, Hh - 1.0, 2.0, Hh).clear(W - 2.0, Hh - 1.0, W - 0.9, Hh)
        p.line([(0.6, 1.0), (0.6, Hh - 2.2), (2.0, Hh - 0.6), (cx, Hh - 0.2), (W - 2.0, Hh - 0.6), (W - 0.6, Hh - 2.2), (W - 0.6, 1.0)], GOLD)
        p.rect(0.7, 0, W - 0.7, 0.4, GOLD)
        # the eyes: two narrow slits slanting down to the nose, glowing crimson inside a dark rim
        for sx in (-1, 1):
            ex = cx + sx * 1.5
            p.rect(ex - 1.2, 1.9, ex + 1.2, 3.1, BLACK)
            p.rect(ex - 1.0, 2.1, ex + 1.0, 2.9, CRIM_L)
            p.rect(ex - 0.6, 2.3, ex + 0.6, 2.7, "#ffe0d0")
            p.line([(ex - 1.3, 1.7 + (0.2 if sx < 0 else -0.2)), (ex + 1.3, 1.7 + (-0.2 if sx < 0 else 0.2))], GOLD_D)
        p.line([(cx, 2.2), (cx, 4.0)], shade(PORC, 0.7))  # the ridge of the nose
        p.line([(cx - 0.9, 4.8), (cx + 0.9, 4.8)], shade(PORC, 0.45))  # a thin line for a mouth
        p.line([(0.9, 3.8), (1.6, 4.4)], CRIM_D).line([(W - 0.9, 3.8), (W - 1.6, 4.4)], CRIM_D)  # tear-lines of crimson
        p.poly([(cx, 0.5), (cx + 0.5, 1.0), (cx, 1.5), (cx - 0.5, 1.0)], CRIM)  # the brow jewel
        p.px(p.p(cx) - 1, p.p(1.0) - 1, "#ffffff")
    with paint(mk.right) as p:
        p.fill(shade(PORC, 0.8))
    with paint(mk.left) as p:
        p.fill(shade(PORC, 0.8))
    with paint(mk.top) as p:
        p.fill(GOLD)
    with paint(mk.bottom) as p:
        p.fill(shade(PORC, 0.7))
    # the brow jewel standing proud, a gold band across the brow
    jw = f.head.cube((-0.5, 30.3, -H / 2 - 1.4), (1, 1, 1), 0.0, (0, 0, 45), (0, 30.8, -H / 2 - 0.9))
    glow(jw, CRIM_G, CRIM)
    return mk


def hood_and_mantle(f):
    """A crimson hood lined in black, its opening edged in gold, pointed behind; a capelet and a long cape."""
    f.headwear = True
    f.neck_open = False
    hd = f.head.cube((-H / 2, 24, -H / 2), (H, H, H), inflate=0.8)
    toon(hd, CRIM)
    with paint(hd.front) as p:
        p.clear(1.0, 1.6, H - 1.0, 9)
        p.rect(0.6, 1.1, H - 0.6, 1.6, GOLD).rect(0.6, 1.6, 1.0, H, GOLD).rect(H - 1.0, 1.6, H - 0.6, H, GOLD)
        p.rect(1.0, 1.6, 1.4, H, shade(BLACK, 1.0)).rect(H - 1.4, 1.6, H - 1.0, H, BLACK)
        p.rect(0, 0, p.w, 0.5, CRIM_D)
    for fc in (hd.right, hd.left, hd.back):  # black folds and a gold seam
        with paint(fc) as p:
            for k in range(1, int(p.w), 2):
                p.line([(k, 0.6), (k, p.h - 0.5)], CRIM_D)
    with paint(hd.back) as p:  # a rune sewn on the back of the hood
        rune(p, p.w / 2 - 0.4, 2.2, 3, 0.4, GOLD_L)
    with paint(hd.bottom) as p:
        p.clear()
    tip = f.head.cube((-1, 24 + H - 3.4, H / 2 + 0.6), (2, 4, 2), rotation=(-38, 0, 0), pivot=(0, 24 + H - 1, H / 2 + 0.6))
    toon(tip, CRIM)
    with paint(tip.back) as p:
        p.rect(0, p.h - 0.6, p.w, p.h, GOLD)
    # the capelet over the shoulders (square, so it does not spend the budget) and the shoulder drape
    cap = f.body.cube((-4.5, 21.2, f.front - 0.6), (9, 3, int(f.back - f.front) + 1), 0.45)
    square(cap)
    toon(cap, CRIM)
    hollow(cap)
    for fc in sides(cap):
        with paint(fc) as p:
            p.rect(0, 0, p.w, 0.35, GOLD).rect(0, p.h - 0.7, p.w, p.h - 0.35, BLACK).rect(0, p.h - 0.35, p.w, p.h, GOLD)
            for k in range(1, int(p.w), 2):
                p.line([(k, 0.5), (k, p.h - 0.8)], CRIM_D)
    with paint(cap.front) as p:
        p.clear(p.w / 2 - 1.2, 0, p.w / 2 + 1.2, p.h * 0.6)
    # the cape: crimson outside, black within, gold-edged, a gold rune; plus a shorter lining cape
    for ln, wd, col, dz, rx in ((19, 8, CRIM, 0.0, 9), (13, 6, CRIM_D, 0.5, 7)):
        c = f.cape.cube((-wd / 2, 24 - ln, f.back + 0.25 + dz), (wd, ln, 1), rotation=(rx, 0, 0), pivot=(0, 24, f.back))
        toon(c, col, top=0.08, bottom=0.2)
        with paint(c.back) as p:
            p.rect(0, p.h - 0.7, p.w, p.h, GOLD).rect(0, 0, 0.4, p.h, GOLD).rect(p.w - 0.4, 0, p.w, p.h, GOLD)
            p.rect(0.4, p.h - 1.3, p.w - 0.4, p.h - 0.7, BLACK)
            for k in range(1, int(p.w), 2):
                p.line([(k, 1.5), (k, p.h - 1.4)], shade(col, 0.82))
            if ln > 15:
                p.ellipse(p.w / 2 - 1.5, 3.0, p.w / 2 + 1.5, 6.0, GOLD_D)
                p.ellipse(p.w / 2 - 1.1, 3.4, p.w / 2 + 1.1, 5.6, BLACK)
                rune(p, p.w / 2 - 0.4, 3.7, 1, 0.4, CRIM_L)
                for k in range(5):
                    a = k * 2 * math.pi / 5
                    p.px(p.p(p.w / 2 + 1.9 * math.cos(a)), p.p(4.5 + 1.9 * math.sin(a)), GOLD_L)
        with paint(c.front) as p:
            p.fill(BLACK).outline(shade(BLACK, 1.6))
    # a tiara of crimson crystal shards along the hood's brow, and gold drops hung at the sides of the mask
    for k, (x, dz, rz, ln) in enumerate(((-2.8, 0, 22, 2), (-1.4, 0, 10, 3), (0, 0, 0, 4), (1.4, 0, -10, 3), (2.8, 0, -22, 2))):
        sh = f.head.cube((x - 0.5, 24 + H + 0.4, -H / 2 - 0.5), (1, ln, 1), 0.0, (-14, 0, rz), (x, 24 + H + 0.4, -H / 2))
        crystal(sh)
    for sx in (-1, 1):
        ch = f.head.cube((sx * 3.7 - 0.5, 27.3, -H / 2 - 1.1), (1, 3, 1), -0.3, (0, 0, 0), (sx * 3.7, 30.3, -H / 2 - 0.6))
        toon_metal(ch, GOLD)
        glow(f.head.cube((sx * 3.7 - 0.5, 26.4, -H / 2 - 1.1), (1, 1, 1), -0.05, (0, 0, 45), (sx * 3.7, 26.9, -H / 2 - 0.6)))
    hair_locks(f)


def hair_locks(f):
    """What shows of her hair: two long crimson locks falling from the hood to the chest."""
    for sx in (-1, 1):
        lock(f, (sx * (H / 2 + 0.2), 24 + H - 1.2, -2.6), 2, 11, 1, (-3, 0, sx * -4), "point", grad=(0.0, 0.9), inflate=0.0)


# ------------------------------------------------------------------------------------------ the armour
def body_armour(f):
    clothe(f, BLACK, BLACK, BLACK, sleeve=BLACK, hands=CRYS, neckline="high", trim=GOLD)
    for c in f.legs_c:
        square(c)
    # the white gown beneath, kept: a long skirt with crimson hems, showing between the black overskirt
    under = flared_skirt(f, WHITE, 11, CRIM, 9, pleats=False, second=CRIM)
    for c in under:
        for fc in sides(c):
            with paint(fc) as p:
                for k in range(1, int(p.w)):
                    p.line([(k, 0.8), (k, p.h - 1.4)], shade(WHITE, 0.9))
                p.rect(0, p.h - 0.6, p.w, p.h, CRIM).rect(0, p.h - 0.9, p.w, p.h - 0.6, GOLD)
    # the black overskirt, open at the front: broad hems of crimson and gold
    over = flared_skirt(f, BLACK, 9, None, 15, pleats=False, top=16.4)
    f.skirt_bone.cubes.remove(over[0])
    for c in over[1:]:
        for fc in sides(c):
            with paint(fc) as p:
                p.vgrad(shade(BLACK, 1.25), shade(BLACK, 0.85))
                for k in range(1, int(p.w)):
                    p.line([(k, 0.8), (k, p.h - 2.2)], shade(BLACK, 1.5))
                p.rect(0, p.h - 2.0, p.w, p.h, CRIM_D).rect(0, p.h - 2.0, p.w, p.h - 1.7, GOLD)
                p.rect(0, p.h - 0.3, p.w, p.h, GOLD)
                for x in range(0, p.img.width, 3):
                    p.px(x + 1, p.p(p.h - 1.0), CRIM_L)
                p.rect(0, 0, 0.25, p.h, GOLD).rect(p.w - 0.25, 0, p.w, p.h, GOLD)

    # the cuirass over chest and waist: black, gold edges, a crimson rune-heart
    bp = wrap(f, 17.2, 24, BLACK, "metal", extra=0.5, chest=True, trim=None)
    square(*bp)
    for c in bp:
        plate(c, BLACK, GOLD, 0.3)
    f.overlays = [c for c in f.overlays if c not in bp]
    with paint(bp[0].front) as p:
        cx = p.w / 2
        p.vgrad(shade(BLACK, 1.5), shade(BLACK, 0.9))
        p.rect(0, 0, p.w, 0.4, GOLD_L).rect(0, 0.4, p.w, 0.6, GOLD_D)
        p.line([(0.6, 1.4), (cx - 0.4, 2.2), (cx, 3.0), (cx + 0.4, 2.2), (p.w - 0.6, 1.4)], GOLD)
        p.ellipse(cx - 1.3, 1.5, cx + 1.3, 4.1, GOLD_D)
        p.ellipse(cx - 1.0, 1.8, cx + 1.0, 3.8, CRIM)
        rune(p, cx - 0.4, 2.2, 0, 0.4, CRIM_G)
        for sx in (-1, 1):
            p.line([(cx + sx * 1.9, 4.2), (cx + sx * 2.4, p.h - 0.3)], GOLD_D)
            p.line([(cx + sx * 1.0, 4.3), (cx + sx * 1.0, p.h - 0.3)], CRIM_D)
    for c in bp[1:]:
        with paint(c.front) as p:
            p.rect(p.w / 2 - 0.3, 0, p.w / 2 + 0.3, p.h, GOLD_D)
            rune(p, p.w / 2 - 0.4, 0.5, 2, 0.4, CRIM_L) if p.h >= 2 else None
    with paint(bp[0].back) as p:
        p.rect(p.w / 2 - 0.3, 0, p.w / 2 + 0.3, p.h, GOLD)
        for k in range(3):
            rune(p, p.w / 2 - 2.2, 0.8 + k * 1.4, k, 0.4, CRIM_L)
            rune(p, p.w / 2 + 1.4, 0.8 + k * 1.4, k + 1, 0.4, CRIM_L)

    # the gorget, a ring of black plate with four gold points
    gg = f.body.cube((-3.5, 23.0, f.front - 0.5), (7, 2, int(f.back - f.front) + 1), 0.3)
    square(gg)
    plate(gg, BLACK, GOLD, 0.3)
    hollow(gg)
    # the sash at the waist: gold, a glowing gem, two tails
    sash = f.body.cube((-3.0, 16.0, f.front - 0.2), (6, 1, int(f.back - f.front) + 1), 0.62)
    square(sash)
    gold(sash)
    gem = f.body.cube((-0.75, 15.6, f.front - 1.5), (1, 2, 1), 0.2, (0, 0, 45), (0, 16.6, f.front - 1.0))
    glow(gem)
    for sx in (-1, 1):
        t = f.skirt_bone.cube((sx * 1.4 - 0.5, 16.4 - 6, f.front - 1.4), (1, 6, 1), 0.0, (-6, 0, sx * -4), (sx * 1.2, 16.4, f.front - 1.0))
        toon(t, CRIM)
        with paint(t.front) as p:
            p.rect(0, p.h - 0.7, p.w, p.h, GOLD)
    # tassets: black and crimson plates over the hips, hung on the skirt so they sway with it
    for sx in (-1, 1):
        for i, (ln, dx, rz, col) in enumerate(((5, 3.0, -9, BLACK), (4, 4.3, -16, CRIM_D))):
            t = f.skirt_bone.cube((sx * dx - 1, 16.2 - ln, f.front - 1.4 - i * 0.1), (2, ln, 1), 0.0, (-8 - i * 4, 0, sx * rz), (sx * dx, 16.2, f.front - 1.0))
            plate(t, col, GOLD, 0.25)
            with paint(t.front) as p:
                p.line([(p.w / 2, 0.8), (p.w / 2, p.h - 0.9)], CRIM_L)
        hg = f.skirt_bone.cube((sx * 4.4 - 0.5, 12.8, -1.5), (1, 4, 3), 0.1, (0, 0, sx * 10), (sx * 4.2, 16.3, 0))
        plate(hg, BLACK, GOLD)
        with paint(hg.left if sx > 0 else hg.right) as p:
            rune(p, p.w / 2 - 0.4, 1.0, sx + 2, 0.4, CRIM_L)

    # pauldrons: three gold-edged lames each, a spike and a glowing gem
    for limb, sx in zip(f.arm_l, (-1, 1)):
        b = limb.bone
        cx = limb.x0 + limb.w / 2
        for i in range(3):
            y = limb.y1 - 2.0 - i * 1.2
            c = b.cube((limb.x0 - 0.8, y, limb.z0 - 0.8), (4, 2 if i == 0 else 1, 4), 0.3 - 0.05 * i, (0, 0, -sx * (12 + 8 * i)), (cx, y + 2, 0))
            plate(c, BLACK if i != 1 else CRIM_D, GOLD, 0.3)
        sp = b.cube((cx + sx * 1.0 - 0.5, limb.y1 + 0.3, -0.5), (1, 3, 1), 0.0, (0, 0, sx * 30), (cx + sx * 1.0, limb.y1 + 0.3, 0))
        crystal(sp)
        g = b.cube((cx + sx * 2.2 - 0.5, limb.y1 - 3.4, -0.5), (1, 1, 1), 0.0, (0, 0, -sx * 22), (cx + sx * 2.0, limb.y1 - 2, 0))
        glow(g)
        # the gauntlet of crimson crystal: a faceted vambrace, a flared gold cuff, shards along the arm and over the hand
        vam = b.cube((limb.x0, limb.y0 + 0.2, limb.z0), (limb.w, 5, limb.d), 0.34)
        square(vam)
        crystal(vam)
        for fc in sides(vam):
            with paint(fc) as p:
                p.rect(0, 0, p.w, 0.4, GOLD).rect(0, p.h - 0.4, p.w, p.h, GOLD_D)
                p.line([(p.w * 0.3, 1.0), (p.w * 0.7, p.h * 0.5), (p.w * 0.3, p.h - 1.0)], CRYS_L)
        cuff = b.cube((limb.x0 - 0.3, limb.y0 + 5.2, limb.z0 - 0.3), (limb.w, 1, limb.d), 0.55)
        square(cuff)
        gold(cuff)
        hollow(cuff)
        for k, (dy, rz, ln) in enumerate(((2.8, 28, 3), (1.6, -26, 3), (4.0, 20, 2))):
            sh = b.cube((cx + (sx if k != 1 else -sx) * 0.9 - 0.5, limb.y0 + dy, limb.z0 - 0.2), (1, ln, 1), 0.0,
                        (-24, 0, (sx if k != 1 else -sx) * rz), (cx, limb.y0 + dy, limb.z0 + 0.4))
            crystal(sh)
        kn = b.cube((limb.x0 + 0.2, limb.y0 - 0.8, limb.z0 - 0.2), (limb.w, 1, limb.d), 0.2)
        square(kn)
        crystal(kn)
        for k in range(2):
            fs = b.cube((limb.x0 + 0.3 + k * 1.0, limb.y0 - 2.0, limb.z0 - 0.5), (1, 2, 1), 0.0, (0, 0, 0), (cx, limb.y0 - 1, 0))
            crystal(fs)
            square(fs)

    # greaves and sabatons: black plate to the knee, gold knee cops with crimson gems
    for limb, sx in zip(f.leg_l, (-1, 1)):
        b = limb.bone
        cx = limb.x0 + limb.w / 2
        gr = b.cube((limb.x0, 0, limb.z0), (limb.w, 7, limb.d), 0.3)
        square(gr)
        plate(gr, BLACK, GOLD, 0.3)
        with paint(gr.front) as p:
            p.line([(p.w / 2, 1.5), (p.w / 2, p.h - 1.0)], CRIM_L)
            p.rect(0, 0, p.w, 0.3, GOLD)
        for fc in (gr.right, gr.left):
            with paint(fc) as p:
                p.rect(0, p.h - 2.0, p.w, p.h - 1.7, CRIM_D)
        kc = b.cube((cx - 1.0, 6.8, limb.z0 - 0.8), (2, 2, 1), 0.2, (0, 0, 45), (cx, 7.8, limb.z0 - 0.3))
        gold(kc)
        glow(b.cube((cx - 0.5, 7.2, limb.z0 - 1.5), (1, 1, 1), 0.0, (0, 0, 45), (cx, 7.7, limb.z0 - 1.0)))
        toe = b.cube((limb.x0, 0, limb.z0 - 1.6), (limb.w, 2, 2), 0.28)
        square(toe)
        plate(toe, BLACK, GOLD, 0.3)
        tp = b.cube((cx - 0.5, 0.2, limb.z0 - 2.6), (1, 1, 1), 0.0, (0, 0, 0), (cx, 0.5, limb.z0 - 2.1))
        crystal(tp)
        heel = b.cube((limb.x0 + 0.3, 0, limb.z0 + limb.d - 0.3), (limb.w - 1, 2, 1), 0.2)
        square(heel)
        plate(heel, BLACK, GOLD, 0.25)


def halo_ring(f):
    """Her red halo, kept as a ring of glowing runes."""
    y = 24 + H + 3.6
    for x0, z0, w, d in ((-3, -3, 6, 1), (-3, 2, 6, 1), (-3, -2, 1, 4), (2, -2, 1, 4)):
        c = f.head.cube((x0, y, z0), (w, 1, d), 0.0, (0, 0, 0), (0, y, 0))
        glow(c, CRIM_G, CRIM_L)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        pn = f.head.cube((3.9 * math.cos(a) - 0.5, y + 0.6, 3.9 * math.sin(a) - 0.5), (1, 1, 1), -0.1, (0, 45, 0), (3.9 * math.cos(a), y + 1, 3.9 * math.sin(a)))
        glow(pn)


# ------------------------------------------------------------------------------------------ the runes
def runes(f):
    """A great ring of arcane rune tablets turning behind her, and three orbs floating at her sides."""
    bone = f.m.bone("runes", (0, 24, 0), parent="body")
    cx, cy, cz = 0.0, 22.0, 5.4
    n = 10
    r = 8.5
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        t = bone.cube((x - 1.5, y - 1.5, cz - 0.5), (3, 3, 1), 0.0, (0, 0, -math.degrees(a) + 90), (x, y, cz))
        toon_metal(t, BLACK)
        with paint(t.front) as p:
            p.fill(BLACK_L).outline(GOLD)
            rune(p, p.w / 2 - 0.6, p.h / 2 - 1.0, k, 0.4, CRIM_L)
            p.rect(0.5, 0.5, 0.9, 0.9, GOLD_L)
        with paint(t.back) as p:
            p.fill(BLACK_L).outline(GOLD)
            rune(p, p.w / 2 - 0.6, p.h / 2 - 1.0, k + 3, 0.4, CRIM_L)
    for k in range(n):  # thin lines of light joining the tablets
        a = 2 * math.pi * (k + 0.5) / n
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        c = bone.cube((x - 0.5, y - 1.0, cz - 0.5), (1, 2, 1), -0.25, (0, 0, -math.degrees(a) + 90), (x, y, cz))
        glow(c)
    inner = bone.cube((cx - 1.5, cy - 1.5, cz - 0.5), (3, 3, 1), 0.0, (0, 0, 45), (cx, cy, cz))
    glow(inner, CRIM_G, CRIM)
    for k, (x, y, z) in enumerate(((-9.5, 17, -1.0), (9.5, 17, 0.5), (8.0, 30, 3.0))):  # floating orbs
        o = bone.cube((x - 1, y - 1, z - 1), (2, 2, 2), 0.1, (0, 0, 0), (x, y, z))
        glow(o, "#ff5a44", CRIM)
        for dx, dy in ((0, 2.4), (0, -2.4)):
            sp = bone.cube((x + dx - 0.5, y + dy - 0.5, z - 0.5), (1, 1, 1), -0.2, (0, 0, 0), (x, y, z))
            glow(sp)


def dress(f, L_):
    body_armour(f)
    hood_and_mantle(f)
    mask_face(f)
    halo_ring(f)
    runes(f)


def build():
    look, _old, bones = npcs.PEOPLE[KEY]
    return npcs.build_person(KEY, look, dress, bones)()
