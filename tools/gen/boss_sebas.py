"""v11.12 boss: Sebas Tian, the butler of Nazarick and a dragonoid martial artist, rebuilt in full (all art is original).

Built on the same frame as his person in npcs.py (`npcs.build_person("sebas", look, dress, bones)` with the same look
and bones), so every bone, parent and pivot is the one his animations already move. Only the dress is new:

  * the butler's tailcoat in black, cut with peaked satin lapels, a double row of buttons, flapped hip pockets and
    two long swallow tails (on the cape bone, so they sway), over a grey waistcoat with gold buttons, a white shirt
    and a pinned white cravat;
  * the finishing touches: a silver pocket-watch on a swagged silver chain, gold cufflinks on crisp white cuffs, a
    lapel pin of Nazarick's sign, polished black shoes with toe caps and a shine, and a moustache cut finer and sharper;
  * his dragon blood: faint glowing gold dragon scales on both forearms, gold gauntlet-like knuckle guards over the
    white gloves, and a soft holy aura painted around each hand with a few drifting motes of light.

Boxes the cloth hides, and small trims, are kept square (turned by zero degrees) so the rounded style does not spend
the budget on them.
"""
from __future__ import annotations

import math

import numpy as np

import companions as _cmp
import npcs
from modelkit import shade, mix
from companions import (GOLD, GOLD_L, GOLD_D, SILVER, SILVER_L, SILVER_D, paint, toon, toon_metal, toon_hair, hollow,
                        sides, clothe, wrap, boots, hair_style, gloves)

KEY = "sebas"

COAT = "#1c1b25"
COAT_L = "#2c2b38"
SATIN = "#3a3948"
SHIRT = "#f6f5f8"
SHIRT_D = "#d4d3dc"
VEST = "#4a4b58"
VEST_D = "#363744"
TROUSER = "#1f1e28"
SHOE = "#14121a"
HAIR = "#e8e8ec"
SCALE = "#9a7424"      # the dragon scales: a dark base with dim gold edges and glowing rims
SCALE_D = "#30261a"
SCALE_G = "#ffe38a"
HOLY = "#fff2b8"
HOLY_G = "#ffe27a"


# ------------------------------------------------------------------------------------------ helpers
def square(*cubes):
    """Keeps boxes square: a turn of zero degrees, so the rounded style leaves them be (and the budget with it)."""
    for c in cubes:
        if not c.rotation:
            c.rotation, c.pivot = (0, 0, 0), tuple(c.origin)
    return cubes[0] if len(cubes) == 1 else cubes


def tilt(cube, rotation, pivot):
    cube.rotation, cube.pivot = rotation, tuple(pivot)
    return cube


# ------------------------------------------------------------------------------------------ the tailcoat
def tailcoat(f):
    skin = f.look["skin"]
    clothe(f, SHIRT, TROUSER, TROUSER, sleeve=COAT, neckline="high")
    coat = wrap(f, 13, 24, COAT, "cloth", 0.3, chest=False)
    chest, waist = coat[0], coat[1]
    for c in coat:
        for fc in (c.right, c.left, c.back):
            with paint(fc) as p:
                p.vgrad(shade(COAT, 1.12), shade(COAT, 0.85))
    with paint(chest.back) as p:  # a back seam and the tails' waist seam
        p.line([(p.w / 2, 0), (p.w / 2, p.h)], shade(COAT, 0.6))
        p.rect(0, p.h - 0.2, p.w, p.h, shade(COAT, 0.6))
    for c in coat:
        with paint(c.back) as p:
            p.line([(p.w / 2, 0), (p.w / 2, p.h)], shade(COAT, 0.62))
    for c in coat:  # seams down the side
        for fc in (c.right, c.left):
            with paint(fc) as p:
                p.line([(p.w / 2, 0), (p.w / 2, p.h)], shade(COAT, 0.7))

    # the front of the chest: coat open to a V over a waistcoat, a white shirt and the cravat
    with paint(chest.front) as p:
        cx = p.w / 2
        p.vgrad(shade(COAT, 1.12), shade(COAT, 0.9))
        p.poly([(cx - 1.7, 0), (cx + 1.7, 0), (cx + 0.9, p.h), (cx - 0.9, p.h)], SHIRT)   # the shirt
        p.poly([(cx - 1.35, 1.7), (cx + 1.35, 1.7), (cx + 0.95, p.h), (cx - 0.95, p.h)], VEST)  # the waistcoat's V
        for k in range(3):  # its pinstripe
            p.line([(cx - 0.9 + k * 0.9, 1.9 + k * 0.1), (cx - 0.7 + k * 0.7, p.h)], shade(VEST, 0.8))
        # peaked lapels of satin, wide at the shoulder and narrowing to the buttons
        for sx in (-1, 1):
            p.poly([(cx + sx * 1.7, 0), (cx + sx * 3.1, 0), (cx + sx * 3.2, 1.0), (cx + sx * 2.5, 2.2),
                    (cx + sx * 1.3, p.h * 0.88), (cx + sx * 0.95, p.h * 0.88), (cx + sx * 1.35, 1.7)], SATIN)
            p.line([(cx + sx * 1.7, 0), (cx + sx * 1.35, 1.7), (cx + sx * 0.95, p.h * 0.88)], shade(SATIN, 1.5))
            p.line([(cx + sx * 3.1, 0.1), (cx + sx * 3.2, 1.0), (cx + sx * 2.5, 2.2)], shade(SATIN, 1.5))
        for k in range(3):  # gold waistcoat buttons
            p.rect(cx - 0.2, 2.3 + k * 1.3, cx + 0.2, 2.7 + k * 1.3, GOLD_L)
    with paint(waist.front) as p:
        cx = p.w / 2
        p.vgrad(shade(COAT, 1.1), shade(COAT, 0.88))
        p.poly([(cx - 0.95, 0), (cx + 0.95, 0), (cx + 1.5, p.h), (cx - 1.5, p.h)], VEST)
        for k in range(2):
            p.line([(cx - 0.9 + k * 0.9, 0), (cx - 1.2 + k * 1.2, p.h)], shade(VEST, 0.8))
        for k in range(2):
            p.rect(cx - 0.2, 0.5 + k * 1.2, cx + 0.2, 0.9 + k * 1.2, GOLD_L)
        for sx in (-1, 1):  # the coat's front edges, cut away in a curve
            p.poly([(cx + sx * 0.95, 0), (cx + sx * 1.5, p.h), (cx + sx * 1.1, p.h)], shade(SATIN, 1.2))
            p.line([(cx + sx * 0.95, 0), (cx + sx * 1.5, p.h)], shade(SATIN, 1.6))
    hip = coat[2]
    with paint(hip.front) as p:
        cx = p.w / 2
        p.vgrad(shade(COAT, 1.08), shade(COAT, 0.86))
        p.poly([(cx - 1.5, 0), (cx + 1.5, 0), (cx + 2.1, p.h), (cx - 2.1, p.h)], TROUSER)

    # the pocket flaps on the hips, the pocket-watch pocket and its silver chain
    for sx in (-1, 1):
        fl = f.body.cube((sx * 2.6 - 1.2, 13.4, f.front - 0.75), (2.4, 1, 1), inflate=-0.1, rotation=(0, 0, 0),
                         pivot=(sx * 2.6, 13.4, f.front))
        toon(fl, COAT_L)
        with paint(fl.front) as p:
            p.rect(0, p.h - 0.25, p.w, p.h, shade(SATIN, 1.5)).rect(0, 0, p.w, 0.2, shade(COAT, 0.6))
    with paint(waist.front) as p:  # the chain: from a waistcoat button across to the pocket, with a hanging fob
        cx = p.w / 2
        pts = [(cx, 0.6), (cx + 0.6, 1.3), (cx + 1.3, 1.6), (cx + 2.1, 1.3)]
        p.line(pts, SILVER_L)
        p.line([(cx - 0.4, 0.7), (cx - 1.0, 1.4), (cx - 1.5, 2.0)], SILVER)
    watch = f.body.cube((2.3 - 0.6, 14.9, f.front - 0.55), (1, 1, 1), inflate=0.05, rotation=(0, 0, 0), pivot=(2.3, 15.4, f.front))
    toon_metal(watch, SILVER, SILVER_L)
    with paint(watch.front) as p:  # the dial: a white face, a gold ring and two hands
        p.fill(SILVER).ellipse(0.1, 0.1, p.w - 0.1, p.h - 0.1, "#f8f6ee", GOLD)
        p.line([(p.w / 2, p.h / 2), (p.w / 2, 0.35)], "#2a2630").line([(p.w / 2, p.h / 2), (p.w - 0.35, p.h / 2)], "#2a2630")

    # the pinned cravat: a white fold of silk at the throat, a gold stickpin
    cr = f.body.cube((-1.4, 21.0, f.front - 0.55), (3, 3, 1), inflate=0.0, rotation=(-6, 0, 0), pivot=(0, 24, f.front))
    toon(cr, SHIRT, light=1.08)
    with paint(cr.front) as p:
        cx = p.w / 2
        p.poly([(0, 0), (p.w, 0), (cx + 0.5, p.h), (cx - 0.5, p.h)], SHIRT)
        p.line([(0.2, 0.2), (cx - 0.15, p.h - 0.3)], SHIRT_D).line([(p.w - 0.2, 0.2), (cx + 0.15, p.h - 0.3)], SHIRT_D)
        p.line([(cx, 0.4), (cx, p.h)], SHIRT_D)
        p.clear(0, p.h - 0.35, 0.8, p.h).clear(p.w - 0.8, p.h - 0.35, p.w, p.h)
    sq = square(f.body.cube((-0.2, 22.0, f.front - 0.95), (1, 1, 1), inflate=-0.3))
    toon_metal(sq, GOLD_L)
    # the lapel pin of Nazarick's sign (on the left lapel: a gold ring round a violet gem with four points)
    pin = f.body.cube((2.3 - 0.5, 21.1, f.front - 0.6), (1, 1, 1), inflate=0.0, rotation=(0, 0, 45), pivot=(2.3, 21.6, f.front))
    for fc in pin.faces:
        with paint(fc) as p:
            p.fill(GOLD_L).outline(GOLD_D)
            p.rect(p.w * 0.3, p.h * 0.3, p.w * 0.7, p.h * 0.7, "#7a3ad0")
            p.px(p.p(p.w * 0.5), p.p(p.h * 0.5), "#e6c8ff")

    # an upright handkerchief in the breast pocket
    kp = f.body.cube((-2.9, 22.0, f.front - 0.6), (1, 1, 1), inflate=0.0, rotation=(0, 0, 15), pivot=(-2.6, 22.0, f.front))
    toon(kp, SHIRT)
    with paint(kp.front) as p:
        p.poly([(0, p.h), (p.w * 0.2, 0), (p.w * 0.5, p.h * 0.4), (p.w * 0.8, 0), (p.w, p.h)], SHIRT)
        p.clear(0, 0, p.w * 0.1, p.h * 0.3)

    # the long tails: two swallow tails on the cape bone, to the knee, tapering to a point and lined in satin
    f.cape.cubes[:] = []
    for sx in (-1, 1):
        t = f.cape.cube((sx * 1.85 - 1.7, 5.0, f.back + 0.05), (3.4, 10, 1), inflate=0.0, rotation=(5, 0, sx * 3),
                        pivot=(sx * 1.85, 15, f.back))
        toon(t, COAT, top=0.08, bottom=0.2)
        with paint(t.back) as p:
            p.vgrad(shade(COAT, 1.18), shade(COAT, 0.78))
            p.line([(p.w / 2, 0.4), (p.w / 2, p.h - 1.4)], shade(COAT, 0.62))
            for x in (0.3, p.w - 0.3):
                p.line([(x, 0), (x, p.h - 1)], SATIN)
            p.rect(0, 0, p.w, 0.3, shade(COAT, 0.62))
            # the swallow cut: two points at the bottom, the inner edge longer
            inner = -sx
            p.poly([(0, p.h), (0, p.h - 1.6), (p.w * 0.35, p.h)], (0, 0, 0, 0))
            p.poly([(p.w, p.h), (p.w, p.h - 1.6), (p.w * 0.65, p.h)], (0, 0, 0, 0))
        with paint(t.front) as p:
            p.vgrad(shade(SATIN, 1.1), shade(SATIN, 0.8)).outline(shade(SATIN, 0.55))
            p.poly([(0, p.h), (0, p.h - 1.6), (p.w * 0.35, p.h)], (0, 0, 0, 0))
            p.poly([(p.w, p.h), (p.w, p.h - 1.6), (p.w * 0.65, p.h)], (0, 0, 0, 0))
        for fc in (t.right, t.left):
            with paint(fc) as p:
                p.fill(shade(SATIN, 0.9))
        # a gold button at the top of each tail
        b = f.cape.cube((sx * 1.85 - 0.5, 14.3, f.back + 1.05), (1, 1, 1), inflate=-0.3, rotation=(0, 0, 0),
                        pivot=(sx * 1.85, 14.6, f.back + 1.1))
        toon_metal(b, GOLD_L)
    # the coat's two back buttons at the waist
    for sx in (-1, 1):
        b = f.body.cube((sx * 1.2 - 0.5, 15.2, f.back + 0.35), (1, 1, 1), inflate=-0.3, rotation=(0, 0, 0),
                        pivot=(sx * 1.2, 15.4, f.back + 0.4))
        toon_metal(b, GOLD_L)

    # the trousers: creased, over polished shoes
    for limb in f.leg_l:
        t = square(limb.cube(3, limb.y1, 0.18))
        toon(t, TROUSER)
        hollow(t)
        for fc in (t.front, t.back):
            with paint(fc) as p:
                p.line([(p.w / 2, 0.5), (p.w / 2, p.h - 0.5)], shade(TROUSER, 1.5))
        for fc in (t.right, t.left):
            with paint(fc) as p:
                p.rect(0, p.h - 1.2, p.w, p.h, shade(TROUSER, 0.8))
    shoes = boots(f, SHOE, 2)
    for limb, c in zip(f.leg_l, shoes):
        for fc in sides(c):
            with paint(fc) as p:  # the shine along the top of the toe, and a thin welt
                p.rect(0, 0, p.w, 0.25, shade(SHOE, 2.2)).rect(0, p.h - 0.3, p.w, p.h, "#0a0810")
        cap = limb.bone.cube((limb.x0, 0.9, limb.z0 - 1.0), (limb.w, 1, 1), inflate=limb.inflate + 0.15, rotation=(0, 0, 0),
                             pivot=(limb.x0, 0.9, limb.z0))
        toon(cap, shade(SHOE, 1.25), light=1.5)
        with paint(cap.front) as p:
            p.rect(p.w * 0.15, 0.1, p.w * 0.85, 0.45, "#7a7886")
        sole = limb.bone.cube((limb.x0, 0, limb.z0 - 0.9), (limb.w, 1, 1), inflate=limb.inflate + 0.12, rotation=(0, 0, 0),
                              pivot=(limb.x0, 0, limb.z0))
        toon(sole, "#0a0810")


def cuffs_and_links(f):
    """White shirt cuffs under the sleeves, each fastened with a gold cufflink; white gloves below."""
    gloves(f, SHIRT)
    for limb, sx in zip(f.arm_l, (-1, 1)):
        cuff = square(limb.cube(limb.y0 + 2, limb.y0 + 3.6, 0.26))
        toon(cuff, SHIRT, light=1.08)
        hollow(cuff)
        for fc in sides(cuff):
            with paint(fc) as p:
                p.rect(0, p.h - 0.3, p.w, p.h, SHIRT_D).rect(0, 0, p.w, 0.3, SHIRT_D)
        cx = limb.x0 + limb.w / 2
        link = square(limb.bone.cube((cx + sx * 1.5 - 0.4, limb.y0 + 2.4, limb.z0 + limb.d / 2 - 0.4), (1, 1, 1), inflate=-0.1))
        toon_metal(link, GOLD_L)
        with paint(link.right if sx > 0 else link.left) as p:
            p.rect(0.2, 0.2, p.w - 0.2, p.h - 0.2, GOLD_L).rect(p.w * 0.35, p.h * 0.35, p.w * 0.65, p.h * 0.65, "#7a3ad0")
        link2 = square(limb.bone.cube((cx - sx * 1.5 - 0.4, limb.y0 + 2.4, limb.z0 + limb.d / 2 - 0.4), (1, 1, 1), inflate=-0.1))
        toon_metal(link2, GOLD)


# ------------------------------------------------------------------------------------------ the dragon
def scale_pattern(p, base, edge, glow, rows_h=0.75, cols=4.0):
    """Overlapping dragon scales: rows of rounded scales, dark in the middle, a dim gold rim and a glowing lower tip.
    Drawn row by row from the top so each row's scales overlap the one above."""
    W, Hh = p.img.width, p.img.height
    cw = max(5, int(round(p.w * p.r / cols)))
    rh = max(3, int(round(rows_h * p.r)))
    p.fill(base)
    for row, y0 in enumerate(range(-rh, Hh + rh, rh)):
        off = cw // 2 if row % 2 else 0
        for x0 in range(-cw + off, W + cw, cw):
            cx = x0 + cw / 2.0 - 0.5
            ry = rh * 1.35
            for x in range(x0, x0 + cw):
                for y in range(y0, int(y0 + ry) + 1):
                    if not (0 <= x < W and 0 <= y < Hh):
                        continue
                    u = (x - cx) / (cw / 2.0)
                    v = (y - y0) / ry
                    d = u * u + v * v
                    if d > 1.0:
                        continue
                    c = shade(base, 1.15 - 0.3 * v)
                    if d > 0.5 and v > 0.12:
                        c = edge
                    if d > 0.5 and v > 0.5:
                        c = glow
                    p.img.putpixel((x, y), _rgba(c))
    return p


def _rgba(c):
    from modelkit import rgba
    return rgba(c)


def dragon_arms(f):
    """Faint glowing gold scales over the forearms, gold gauntlet-like guards over the knuckles, a holy aura."""
    for limb, sx in zip(f.arm_l, (-1, 1)):
        cx = limb.x0 + limb.w / 2
        # the scales: a shell round the forearm between the cuff and the elbow
        sh = square(limb.bone.cube((limb.x0, limb.y0 + 3.6, limb.z0), (limb.w, 5, limb.d), inflate=0.42))
        toon(sh, SCALE_D, outline=False)
        for fc in sides(sh):
            with paint(fc) as p:
                scale_pattern(p, SCALE_D, SCALE, SCALE_G, 0.9, 2.0)
                for y in range(0, p.img.height, 2):  # a faint shimmer
                    p.blend(0, y, SCALE_G, 0.0)
                p.rect(0, 0, p.w, 0.25, SCALE).rect(0, p.h - 0.25, p.w, p.h, SCALE)
        for fc in (sh.top, sh.bottom):
            with paint(fc) as p:
                p.clear()
        # the elbow guard: a ridged gold plate at the back of the elbow, tipped with a spike
        el = limb.bone.cube((cx - 0.5, limb.y0 + 8.4, limb.z0 + limb.d - 0.2), (1, 1, 1), inflate=0.0, rotation=(-30, 0, 0),
                            pivot=(cx, limb.y0 + 8.6, limb.z0 + limb.d))
        toon_metal(el, SCALE, SCALE_G)
        # the knuckle guards: a gold plate over the back of the hand, a bar of knuckles and thumb-side wing
        plate = square(limb.bone.cube((limb.x0, limb.y0 + 0.1, limb.z0 - 0.6), (limb.w, 2, 1), inflate=0.12))
        toon_metal(plate, SCALE, SCALE_G)
        for fc in sides(plate):
            with paint(fc) as p:
                p.vgrad(mix(SCALE, "#ffffff", 0.25), shade(SCALE, 0.65))
                p.rect(0, 0, p.w, 0.25, SCALE_G).rect(0, p.h - 0.25, p.w, p.h, SCALE_D)
        with paint(plate.front) as p:
            for k in range(3):  # four ridges, a scale at each
                x = 0.45 + k * 0.7 + 0.0
                p.line([(x, 0.4), (x, p.h - 0.4)], SCALE_D)
            p.rect(p.w / 2 - 0.35, 0.5, p.w / 2 + 0.35, 1.2, SCALE_G)
        for k in range(3):  # studs of knuckle
            kn = limb.bone.cube((limb.x0 + 0.1 + k, limb.y0 - 0.3, limb.z0 - 1.0), (1, 1, 1), inflate=-0.3, rotation=(0, 0, 0),
                                pivot=(limb.x0 + k, limb.y0, limb.z0 - 0.6))
            toon_metal(kn, SCALE_G, SCALE)
        wing = limb.bone.cube((cx + sx * 1.3 - 0.4, limb.y0 + 0.4, limb.z0 - 0.2), (1, 2, 1), inflate=-0.1, rotation=(0, 0, 0),
                              pivot=(cx, limb.y0 + 1, limb.z0))
        toon_metal(wing, SCALE, SCALE_G)
        # the holy aura: a soft shell of pale light round the hand, thickest at the fingers
        aura = square(limb.bone.cube((limb.x0 - 0.3, limb.y0 - 1.0, limb.z0 - 0.3), (limb.w + 0.6, 3, limb.d + 0.6), inflate=0.55))
        for fc in aura.faces:
            with paint(fc) as p:
                p.clear()
                W, Hh = p.img.width, p.img.height
                for x in range(W):
                    for y in range(Hh):
                        t = 1 - y / Hh  # brighter towards the bottom
                        if (x * 7 + y * 13) % 9 == 0 or ((x * 5 + y * 3) % 7 == 0 and y > Hh * 0.55):
                            p.img.putpixel((x, y), _rgba(HOLY if (x + y) % 2 else HOLY_G))
        # drifting motes of holy light round the hands
        for k, (dx, dy, dz) in enumerate(((sx * 1.9, 0.2, -0.8), (-sx * 0.6, -1.4, 1.2), (sx * 1.2, 2.6, -1.8))):
            m = limb.bone.cube((cx + dx - 0.5, limb.y0 + dy, limb.z0 + limb.d / 2 + dz - 0.5), (1, 1, 1), inflate=-0.2,
                               rotation=(45, 0, 45), pivot=(cx + dx, limb.y0 + dy + 0.5, limb.z0 + limb.d / 2 + dz))
            for fc in m.faces:
                with paint(fc) as p:
                    p.fill(HOLY).rect(p.w * 0.25, p.h * 0.25, p.w * 0.75, p.h * 0.75, "#ffffff")


# ------------------------------------------------------------------------------------------ the face
def moustache(f):
    """A finer, sharper moustache: two tapering wings swept out past the mouth, and a narrow imperial under the lip."""
    H = _cmp.Figure.HEAD
    z = -H / 2 - 0.62
    for sx in (-1, 1):  # two wings, swept out and up past the mouth, thinner towards the tips
        for i, (x, y, w, rz, inf) in enumerate(((0.0, 24.85, 2, sx * -3, -0.2), (1.5, 25.0, 2, sx * -24, -0.3))):
            c = f.head.cube((sx * x - (0 if sx > 0 else w), y, z), (w, 1, 1), inflate=inf, rotation=(0, 0, rz),
                            pivot=(sx * x, y + 0.5, z))
            toon_hair(c, HAIR, "point", False, 11 + i, "#b8b8c2")
    # brows cut sharper, a faint line at each side of the nose
    with paint(f.skull.front) as p:
        r = p.r
        for sx in (-1, 1):
            cx = p.w / 2 + sx * 1.6
            p.line([(cx - sx * 1.2, 3.1), (cx + sx * 1.3, 2.7)], shade(HAIR, 0.62))
            p.px(p.p(p.w / 2 + sx * 0.8), p.p(5.5), shade(f.look["skin"], 0.8))
            p.px(p.p(p.w / 2 + sx * 1.9), p.p(6.3), shade(f.look["skin"], 0.85))


def dress(f, L_):
    tailcoat(f)
    cuffs_and_links(f)
    dragon_arms(f)
    hair_style(f)
    moustache(f)


def build():
    look, _old, bones = npcs.PEOPLE[KEY]
    return npcs.build_person(KEY, look, dress, bones)()
