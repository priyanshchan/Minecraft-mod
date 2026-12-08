"""v11.11 boss: Shalltear Bloodfallen, Guardian of the First to Third Floors, rebuilt in full (all art is original).

Built on the same frame as her npcs.py model: `npcs.build_person("shalltear", look, dress, bones)` with the same look
(a young figure: the big head, red eyes, silver twin-tails) and the same bones, so every bone, parent and pivot is the
one her animations already move. No bones are added. Only the dress is new:

  * a gothic ball gown in black: a laced bodice with a white lace jabot, a high frilled collar and a big crimson bow
    at the throat, a skirt of four tiers (a white lace petticoat, the black gown, a frilled black overskirt), each hem
    trimmed in crimson and scalloped lace, a great crimson bow with long ribbons at the small of her back;
  * long silver twin-tails falling past her knees, tied with crimson bows, and a crimson bow with black lace on her
    head; her red eyes;
  * her battle look worn over the gown: crimson full plate pieces (a breastplate, pauldrons of three lames, clawed
    gauntlets, an armoured skirt of crimson lames over the hips) and a small wing-crest of blood-red plates at the
    back, the gown showing between them;
  * the Spuit Lance rebuilt: a huge pale bone-white lance, a crimson guard, a blood-red channel spiralling round it
    and glowing faintly, and a long point.

Boxes the gown hides, and small trims, are kept square (turned by zero degrees) so the rounded style does not spend
the budget on them.
"""
from __future__ import annotations

import math

import numpy as np

import companions as _cmp
import npcs
from modelkit import shade, mix
from companions import (SILVER, SILVER_L, SILVER_D, paint, toon, toon_metal, toon_hair, pixel_shade, hollow, sides,
                        clothe, flared_skirt, hair_cap, bangs, side_locks, chain, lock, wrap, boots, _rot)

KEY = "shalltear"

BLACK = "#1a1420"
BLACK_L = "#2c2234"
CRIMSON = "#c2171d"
CRIMSON_D = "#7a0c12"
CRIMSON_L = "#ff4a4a"
BLOOD = "#e0202c"       # the faint glow of the lance's channel and the gems
LACE = "#f4f1ea"
LACE_D = "#c9c2b8"
BONE_W = "#efe9dc"      # the lance: pale bone-white
BONE_S = "#c8bfa8"


# ------------------------------------------------------------------------------------------ helpers
def square(*cubes):
    """Keeps boxes square: a turn of zero degrees, so the rounded style leaves them be (and the budget with it)."""
    for c in cubes:
        if not c.rotation:
            c.rotation, c.pivot = (0, 0, 0), tuple(c.origin)
    return cubes[0] if len(cubes) == 1 else cubes


class New:
    """The boxes added to the model inside a `with` block."""

    def __init__(self, fig):
        self.fig = fig

    def __enter__(self):
        self.before = {b.name: len(b.cubes) for b in self.fig.m.bones}
        return self

    def __exit__(self, *exc):
        self.cubes = [c for b in self.fig.m.bones for c in b.cubes[self.before.get(b.name, 0):]]


def lace(p, y, color=LACE, depth=0.6):
    """A band of scalloped lace hanging from unit height y (to the face's bottom if it runs past)."""
    p.rect(0, y, p.w, y + depth * 0.5, color)
    k = 0.0
    while k < p.w:
        p.ellipse(k, y + depth * 0.1, k + 0.8, y + depth, color)
        p.px(p.p(k + 0.4), p.p(y + depth * 0.4), LACE_D)
        k += 0.8


def plate(p, color, edge=CRIMSON_D, hi=CRIMSON_L, width=0.3):
    p.rect(0, 0, p.w, width, hi).rect(0, p.h - width, p.w, p.h, edge)
    p.rect(0, 0, width * 0.7, p.h, mix(color, hi, 0.4)).rect(p.w - width * 0.7, 0, p.w, p.h, edge)


def gem(bone, origin, color=BLOOD, inflate=0.0, rotation=(0, 0, 0), pivot=None):
    g = bone.cube(origin, (1, 1, 1), inflate=inflate, rotation=rotation, pivot=pivot or origin)
    for f in g.faces:
        with paint(f) as p:
            p.fill(color).rect(0, 0, p.w, 0.5, mix(color, "#ffffff", 0.35)).rect(0.15, 0.15, 0.4, 0.4, "#ffffff")
            p.outline(shade(color, 0.5))
    return g


def bow(bone, at, size=1.0, color=CRIMSON, tails=4, spread=18, tilt=(0, 0, 0), back=False):
    """A big ribbon bow: two loops, a knot and two long tails. `back` turns it to face backwards."""
    x, y, z = at
    s = 1 if not back else -1
    out = []
    w = max(2, int(round(2 * size)))
    h = max(2, int(round(2 * size)))
    for sx in (-1, 1):
        loop = bone.cube((x + (0.3 if sx > 0 else -w - 0.3), y - h / 2, z - 0.5), (w, h, 1),
                         rotation=(tilt[0], tilt[1], sx * -18), pivot=(x, y, z))
        toon(loop, color)
        with paint(loop.front if not back else loop.back) as p:  # the fold of the loop and a lace edge
            p.rect(p.w * (0.1 if sx > 0 else 0.6), p.h * 0.35, p.w * (0.4 if sx > 0 else 0.9), p.h * 0.65, shade(color, 0.6))
            p.rect(0, 0, p.w, 0.25, mix(color, "#ffffff", 0.3))
        out.append(loop)
    knot = bone.cube((x - 0.5, y - 0.5, z - 0.6 * s - 0.5), (1, 1, 1), inflate=0.15 * size, rotation=(0, 0, 0), pivot=(x, y, z))
    toon(knot, shade(color, 0.85))
    out.append(knot)
    if tails:
        for sx in (-1, 1):
            t = bone.cube((x - 0.5, y - tails, z - 0.4), (1, tails, 1), inflate=-0.1,
                          rotation=(tilt[0] + (8 if back else -8), 0, sx * spread), pivot=(x, y, z))
            toon(t, color)
            with paint(t.front if not back else t.back) as p:
                p.poly([(0, p.h), (p.w / 2, p.h - 0.6), (p.w, p.h), (p.w, p.h + 1), (0, p.h + 1)], (0, 0, 0, 0))
                p.rect(0, 0, p.w, p.h - 0.5, color).rect(0, 0, 0.15, p.h - 0.5, CRIMSON_L)
            for fc in sides(t):
                with paint(fc) as p:  # a forked ribbon end
                    p.poly([(0, p.h), (p.w / 2, p.h - 0.6), (p.w, p.h)], (0, 0, 0, 0))
            out.append(t)
    return out


# ------------------------------------------------------------------------------------------ the gown
def gown(f):
    skin = f.look["skin"]
    clothe(f, BLACK, BLACK, BLACK, sleeve=BLACK, hands=CRIMSON, neckline="high", trim=CRIMSON)
    square(*f.legs_c)  # under the ball gown
    chest, waist, hips = f.torso[0], f.torso[1], f.torso[2]
    with paint(chest.front) as p:  # a white lace jabot down the bodice
        cx = p.w / 2
        for k in range(4):
            y = 0.6 + k * 1.0
            p.ellipse(cx - 1.0 + 0.1 * k, y, cx + 1.0 - 0.1 * k, y + 1.1, LACE)
            p.line([(cx - 0.8, y + 0.9), (cx + 0.8, y + 0.9)], LACE_D)
    with paint(waist.front) as p:  # the corset, laced in crimson
        cx = p.w / 2
        for k in range(4):
            y = 0.2 + k * 0.7
            p.line([(cx - 0.9, y), (cx + 0.9, y + 0.5)], CRIMSON).line([(cx + 0.9, y), (cx - 0.9, y + 0.5)], CRIMSON)
        p.rect(0.3, 0, 0.55, p.h, CRIMSON_D).rect(p.w - 0.55, 0, p.w - 0.3, p.h, CRIMSON_D)
    for c in (waist,):
        for fc in sides(c):
            with paint(fc) as p:
                p.rect(0, p.h - 0.35, p.w, p.h, CRIMSON)
    for c in f.arms_c:  # black sleeves, a crimson band below the shoulder
        for fc in sides(c):
            with paint(fc) as p:
                p.rect(0, 3.2, p.w, 3.5, CRIMSON)

    # the skirt: four tiers, each hem scalloped lace over crimson
    hang = f.body
    tiers = (  # (colour, length, flare, top, hem colour, lace)
        (LACE, 11, 20, 16.0, LACE_D, True),     # the lace petticoat, longest
        (BLACK, 10, 24, 16.0, CRIMSON, True),   # the gown
        (BLACK_L, 7, 30, 16.2, CRIMSON, True),  # the frilled overskirt
    )
    for i, (color, length, flare, top, trim, lace_) in enumerate(tiers):
        with New(f) as n:
            panels = flared_skirt(f, color, length, None, flare, pleats=i != 0, top=top)
        for c in panels:
            for fc in sides(c):
                with paint(fc) as p:
                    if i == 0:
                        for k in range(int(p.h)):  # tiers of ruffles
                            if k % 2 == 0:
                                lace(p, k, LACE, 0.7)
                        continue
                    p.rect(0, p.h - 1.4, p.w, p.h - 0.9, trim)
                    p.rect(0, p.h - 0.9, p.w, p.h - 0.75, shade(trim, 0.6))
                    lace(p, p.h - 0.75, LACE, 0.75)
                    if i == 2:  # a second ruffle and a row of crimson rosettes
                        for k in range(int(p.w)):
                            p.ellipse(k + 0.15, p.h - 2.4, k + 0.85, p.h - 1.7, CRIMSON).px(p.p(k + 0.5), p.p(p.h - 2.05), CRIMSON_L)
            for fc in (c.top, c.bottom):
                with paint(fc) as p:
                    p.clear()

    # the high frilled collar and the big crimson bow at the throat
    x0, w, z0, d, y0, y1, inf = f.segs[0]
    col = square(f.body.cube((x0 - 0.3, 23, z0 - 0.3), (int(w), 1, int(d)), inflate=0.45))
    for fc in col.faces:
        with paint(fc) as p:
            p.fill(LACE)
            lace(p, 0.1, LACE, 0.9)
            p.rect(0, 0, p.w, 0.2, CRIMSON)
    hollow(col)
    bow(f.body, (0, 22.2, f.front - 1.1), 1.0, CRIMSON, tails=3, spread=14)
    gem(f.body, (-0.5, 21.75, f.front - 1.95), BLOOD, inflate=-0.05)
    # the great bow at the small of the back, its ribbons down the skirt
    bow(f.body, (0, 16.8, f.back + 1.1), 1.5, CRIMSON, tails=9, spread=12, back=True)


# ------------------------------------------------------------------------------------------ the armour
def armour(f):
    # the breastplate over the bodice, the jabot showing at its open front
    with New(f) as n:
        bp = wrap(f, 19.3, 22.3, CRIMSON, "metal", extra=0.36, chest=False)
    square(*n.cubes)
    for c in bp:
        for fc in sides(c):
            with paint(fc) as p:
                plate(p, CRIMSON)
        with paint(c.front) as p:
            cx = p.w / 2
            p.poly([(cx - 1.0, 0), (cx + 1.0, 0), (cx + 0.4, p.h), (cx - 0.4, p.h)], (0, 0, 0, 0))  # open down the front
            p.line([(cx - 1.05, 0), (cx - 0.45, p.h)], SILVER_L).line([(cx + 1.05, 0), (cx + 0.45, p.h)], SILVER_L)
            for sx in (-1, 1):
                p.line([(cx + sx * 1.6, 0.5), (cx + sx * 2.5, 1.6), (cx + sx * 1.8, p.h - 0.4)], CRIMSON_D)
    # a crimson waist plate below it
    with New(f) as n:
        wp = wrap(f, 16.2, 17.2, CRIMSON_D, "metal", extra=0.34, chest=False)
    square(*n.cubes)
    gem(f.body, (-0.5, 16.2, f.front - 1.15), BLOOD, inflate=0.1)

    # pauldrons: three crimson lames, edged dark, a point at the top
    for limb, sx in zip(f.arm_l, (-1, 1)):
        cx = limb.x0 + limb.w / 2
        for i in range(3):
            y = limb.y1 - 1.6 - i * 1.2
            c = limb.bone.cube((limb.x0 - 0.7, y, limb.z0 - 0.7), (int(limb.w + 1), 2 if i == 0 else 1, int(limb.d + 1)),
                               inflate=0.32 - 0.06 * i, rotation=(0, 0, sx * (14 + 10 * i)), pivot=(cx, y + 2, 0))
            toon_metal(c, CRIMSON if i != 1 else shade(CRIMSON, 0.85))
            for fc in sides(c):
                with paint(fc) as p:
                    plate(p, CRIMSON, width=0.25)
        spike = limb.bone.cube((cx - 0.5, limb.y1 + 0.3, -0.5), (1, 2, 1), inflate=-0.1, rotation=(0, 45, sx * 30),
                               pivot=(cx, limb.y1 + 0.3, 0))
        toon_metal(spike, CRIMSON_D)
        # frilled lace cuffs below the elbow, then crimson gauntlets with claws
        frill = square(limb.bone.cube((limb.x0, limb.y0 + 4.2, limb.z0), (limb.w, 1, limb.d), inflate=0.55))
        for fc in frill.faces:
            with paint(fc) as p:
                p.fill(LACE)
                lace(p, 0.2, LACE, 0.8)
        hollow(frill)
        vam = square(limb.bone.cube((limb.x0, limb.y0 + 1.3, limb.z0), (limb.w, 3, limb.d), inflate=0.33))
        toon_metal(vam, CRIMSON)
        for fc in sides(vam):
            with paint(fc) as p:
                plate(p, CRIMSON, width=0.25)
                p.poly([(p.w / 2 - 0.5, 0.6), (p.w / 2 + 0.5, 0.6), (p.w / 2, 2.2)], CRIMSON_D)
        flare = limb.bone.cube((limb.x0, limb.y0 + 4.0, limb.z0), (limb.w, 1, limb.d), inflate=0.55,
                               rotation=(0, 0, 0), pivot=(cx, limb.y0 + 4.5, 0))
        toon_metal(flare, CRIMSON_D)
        hollow(flare)
        for k, dx in enumerate((-0.6, 0.0, 0.6)):  # three claws, curving down and in from the fingers
            claw = limb.bone.cube((cx + dx - 0.5, limb.y0 - 1.6, limb.z0 - 0.4), (1, 2, 1), inflate=-0.3,
                                  rotation=(-18, 0, dx * 12), pivot=(cx + dx, limb.y0 + 0.2, limb.z0 - 0.1))
            for fc in claw.faces:
                with paint(fc) as p:
                    p.vgrad(CRIMSON, shade(CRIMSON_D, 0.7))
                    p.rect(0, p.h - 0.6, p.w, p.h, SILVER_L)

    # the armoured skirt: crimson lames over the hips, the gown flaring out beneath
    with New(f) as n:
        lames = flared_skirt(f, CRIMSON, 4, None, 30, pleats=False, top=16.6)
    for c in lames[:2]:  # open at the front and back: the gown shows between the side lames
        f.body.cubes.remove(c)
    lames = lames[2:]
    for i, c in enumerate(lames):
        for fc in c.faces:
            with paint(fc) as p:
                pixel_shade(p, CRIMSON, metal=True, span=2.0, base=1.0)
                if fc in sides(c):
                    plate(p, CRIMSON, width=0.25)
                    p.rect(0, p.h * 0.5 - 0.1, p.w, p.h * 0.5 + 0.1, CRIMSON_D)
                    p.poly([(0, p.h - 0.8), (p.w / 2, p.h), (0, p.h)], (0, 0, 0, 0)).poly([(p.w, p.h - 0.8), (p.w / 2, p.h), (p.w, p.h)], (0, 0, 0, 0))
                else:
                    p.clear()

    # the wing-crest at the back: two small wings of blood-red plates swept up and out from the shoulder blades
    zb = f.back + 0.55
    for sx in (-1, 1):
        root = (sx * 1.8, 21.5, zb)
        for k, (ln, rz) in enumerate(((7, 52), (6, 72), (4, 94))):
            c = f.body.cube((root[0] - 0.5, root[1], zb - 0.5), (1, ln, 1), inflate=-0.05 - 0.05 * k,
                            rotation=(-34, 0, sx * -rz), pivot=root)
            toon_metal(c, CRIMSON if k != 1 else CRIMSON_D)
            for fc in sides(c):
                with paint(fc) as p:
                    p.poly([(0, 0), (p.w, 0), (0, 1.0)], (0, 0, 0, 0))  # a pointed tip
                    p.rect(0, p.h - 0.4, p.w, p.h, CRIMSON_D)
        base = f.body.cube((root[0] - 1, 20.7, zb - 0.6), (2, 2, 1), inflate=0.05, rotation=(0, 0, sx * -20), pivot=root)
        toon_metal(base, CRIMSON_D)
    gem(f.body, (-0.5, 21.1, zb - 0.2), BLOOD, inflate=0.1)

    # boots under the gown, crimson heels
    with New(f) as n:
        boots(f, BLACK, 3, kind="leather", heel=True)
    square(*n.cubes)
    for c in n.cubes:
        for fc in sides(c):
            with paint(fc) as p:
                p.rect(0, 0, p.w, 0.3, CRIMSON)


# ------------------------------------------------------------------------------------------ hair and head
def hair(f):
    """Silver hair: the cap, a hime fringe, side locks, and twin-tails falling past her knees, tied with crimson bows."""
    H = _cmp.Figure.HEAD
    top = 24 + H
    hair_cap(f, "jaw", "full", 0.45)
    bangs(f, f.look.get("fringe", "hime"))
    side_locks(f, 8)
    for sx in (-1, 1):
        chain(f, (sx * (H / 2 + 1.1), top - 1.5, 1), [(3, 4, 3, (0, 0, sx * 35)), (3, 6, 3, (6, 0, sx * 12)), (3, 6, 2, (9, 0, 2 * sx)),
                                                     (2, 5, 2, (6, 0, -sx * 4)), (1, 4, 1, (2, 0, -sx * 10))])
        # a second, slimmer lock in each tail, so it falls in layers
        chain(f, (sx * (H / 2 + 0.9), top - 2.0, 2.0), [(2, 6, 2, (10, 0, sx * 22)), (2, 6, 1, (12, 0, sx * 4)), (1, 4, 1, (8, 0, -sx * 6))])
        bow(f.head, (sx * (H / 2 + 0.6), top - 1.5, 1.0), 0.9, CRIMSON, tails=3, spread=16, tilt=(0, sx * 70, 0))
    # the headdress: a big crimson bow with black lace, set over the back of the crown
    band = f.head.cube((-H / 2, top - 1.0, 1.5), (H, 1, 2), inflate=0.6, rotation=(-35, 0, 0), pivot=(0, top, 2.5))
    for fc in band.faces:
        with paint(fc) as p:
            p.fill(BLACK)
            lace(p, 0.2, BLACK_L, 0.8)
            p.rect(0, 0, p.w, 0.25, CRIMSON)
    bow(f.head, (0, top + 0.8, 2.6), 1.5, CRIMSON, tails=0, tilt=(-35, 0, 0))


def eyes(f):
    """Her red eyes, lit: a brighter iris and a glint."""
    skull = f.skull
    with paint(skull.front) as p:
        img = p.img
        for y in range(img.height):
            for x in range(img.width):
                r, g, b, a = img.getpixel((x, y))
                if a and r > 150 and g < 70 and b < 70:  # the red of the iris
                    img.putpixel((x, y), mix((r, g, b, a), BLOOD, 0.35)[:3] + (a,))


# ------------------------------------------------------------------------------------------ the Spuit Lance
def spuit_lance(f):
    """A huge jousting lance of pale bone, held forward: a crimson guard, a cone wound with a glowing blood-red
    channel, and a long point."""
    wb = f.weapon
    cx, cy = f.hx, f.hy + 0.3  # the lance's axis, through the hand
    z = f.hz - 1.0  # the guard's front face

    def ring(z0, size, length, color, inflate=0.0, rot=0):
        c = wb.cube((cx - size / 2, cy - size / 2, z0 - length), (size, size, length), inflate=inflate,
                    rotation=(0, 0, rot), pivot=(cx, cy, z0))
        return c

    # behind the hand: the grip and a counterweight
    g = ring(z + 4.5, 1, 4, BLACK, 0.12)
    for fc in g.faces:
        with paint(fc) as p:
            p.fill(BLACK)
            for k in range(0, p.img.width + p.img.height, 3):
                p.line([(k / 4, 0), (k / 4 - p.h, p.h)], CRIMSON_D)
    pom = ring(z + 5.5, 2, 1, CRIMSON, 0.05, 45)
    toon_metal(pom, CRIMSON)
    # the guard (vamplate): a crimson octagon flaring forward
    for k, (size, ln, rot, col) in enumerate(((5, 1, 0, CRIMSON), (5, 1, 45, CRIMSON_D), (3, 2, 0, CRIMSON))):
        c = ring(z - 0.4 * (k == 2), size, ln, col, -0.1 if k < 2 else 0.1, rot)
        toon_metal(c, col)
        for fc in sides(c):
            with paint(fc) as p:
                p.rect(0, 0, p.w, 0.3, CRIMSON_L).rect(0, p.h - 0.3, p.w, p.h, CRIMSON_D)
        with paint(c.front) as p:
            p.ellipse(p.w / 2 - 1.2, p.h / 2 - 1.2, p.w / 2 + 1.2, p.h / 2 + 1.2, None, CRIMSON_L)
    gem(wb, (cx - 0.5, cy + 1.7, z - 1.4), BLOOD, inflate=0.05)
    # the cone of bone: segments narrowing forward, a channel spiralling round them
    zz = z - 2.2
    segs = ((4, 4), (3, 6), (2, 7), (1, 6))
    phase = 0.0
    for size, ln in segs:
        c = ring(zz, size, ln, BONE_W, 0.15 if size > 1 else 0.05)
        toon(c, BONE_W)
        # the side faces run along the lance (their width is its length): the channel crosses them diagonally,
        # each face a quarter turn further on
        for i, fc in enumerate((c.top, c.left, c.bottom, c.right)):
            with paint(fc) as p:
                L = p.h if fc in (c.top, c.bottom) else p.w
                Wd = p.w if fc in (c.top, c.bottom) else p.h
                period = 3.0
                for s in np.arange(0, L, 0.25):
                    off = ((s + phase + i * period / 4) % period) / period * Wd
                    for dw in (0.0, 0.25):
                        u = min(Wd - 0.01, off + dw)
                        if fc in (c.top, c.bottom):
                            p.rect(u, s, u + 0.3, s + 0.3, CRIMSON if dw else BLOOD)
                        else:
                            p.rect(s, u, s + 0.3, u + 0.3, CRIMSON if dw else BLOOD)
                for k in range(0, int(L), 2):  # grooves of the bone
                    if fc in (c.top, c.bottom):
                        p.rect(0, k, p.w, k + 0.15, BONE_S)
                    else:
                        p.rect(k, 0, k + 0.15, p.h, BONE_S)
        phase += ln
        band = ring(zz + 0.2, size, 1, CRIMSON_D, 0.3)  # a crimson ring where each segment begins
        toon_metal(band, CRIMSON_D)
        zz -= ln
    # the long point
    pt = ring(zz + 0.1, 1, 5, BONE_W, -0.15, 45)
    for fc in pt.faces:
        with paint(fc) as p:
            p.vgrad(BONE_W, mix(BONE_W, BLOOD, 0.4))
    tip = ring(zz - 4.6, 1, 2, BLOOD, -0.3, 45)
    for fc in tip.faces:
        with paint(fc) as p:
            p.fill(BLOOD).rect(0, 0, p.w, 0.3, CRIMSON_L)


# ------------------------------------------------------------------------------------------ the dress
def dress(f, L_):
    gown(f)
    armour(f)
    hair(f)
    eyes(f)
    spuit_lance(f)


def build():
    look, _old, bones = npcs.PEOPLE[KEY]
    return npcs.build_person(KEY, look, dress, bones)()
