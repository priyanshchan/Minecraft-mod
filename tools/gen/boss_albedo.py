"""v11.11 boss: Albedo, Overseer of the Floor Guardians, rebuilt in full (all art is original).

Built on the same frame as her npcs.py model: `npcs.build_person("albedo", look, dress, bones)` with the same look and
bones ("robe", "wings"), so every bone, parent and pivot is the one her animations already move. Only the dress is new:

  * the gown: a white bodice laced and embroidered in gold, a long white underskirt, an open overskirt of layered
    panels with broad gold-embroidered hems, a gold sash with a violet gem, and a gold mesh collar over the bare
    shoulders with a violet pendant;
  * her battle look worn over it: a black breastplate edged in gold with a violet heart-gem, black pauldrons of three
    gold-edged lames, black gauntlets with gold cuffs and violet runes, black tassets over the hips and black sabatons,
    the white gown still showing between the plates;
  * curled white horns at the sides of her head, and great black feathered wings folded from the small of her back
    (on the wing bones, as before) in four rows of feathers with a violet sheen;
  * Ginnungagap rebuilt larger and finer: a tall black haft banded in gold, a gold socket set with a violet gem, a
    broad crescent blade whose edge glows dark violet, a top spike, a back spike and a pommel spike.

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
                        flared_skirt, collar, hair_style, wrap, boots, _rot)

KEY = "albedo"

WHITE = "#f4f2f2"
WHITE_D = "#d8d4dc"
BLACK = "#24202c"      # black plate, lit a little so its shapes read
BLACK_D = "#121018"
VIOLET = "#7a3ad0"
VIOLET_L = "#c79bff"
VIOLET_G = "#a45cff"   # the glow of the blade's edge and the gems
FEATHER = "#1a1622"
FEATHER_T = "#3a2f4a"
HORN = "#f4f0e2"
HORN_T = "#cfc6a8"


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


def beam(bone, p0, p1, w=1, d=1, inflate=0.0):
    """A box from point p0 towards p1: its local y runs along p0 -> p1 (length rounded), x and z across it."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    v = p1 - p0
    n = float(np.linalg.norm(v))
    dx, dy, dz = v / n
    a = math.asin(max(-1.0, min(1.0, dz)))
    b = math.atan2(-dx, dy)
    rot = (-math.degrees(a), 0.0, -math.degrees(b))
    c = bone.cube((p0[0] - w / 2, p0[1], p0[2] - d / 2), (w, max(1, int(round(n))), d), inflate=inflate,
                  rotation=rot, pivot=tuple(p0))
    return c


def filigree(p, color, x0, y0, x1, y1, step=1.6):
    """Gold scrollwork between two corners: a wave with curls under it."""
    k = 0
    x = x0
    while x < x1 - 0.2:
        mid = (y0 + y1) / 2
        up = k % 2 == 0
        p.line([(x, mid), (x + step / 2, y0 if up else y1), (x + step, mid)], color)
        p.px(p.p(x + step / 2), p.p(mid), color)
        x += step
        k += 1


def hem(p, color, depth, dark=None):
    """A broad embroidered hem at the bottom of a face."""
    dark = dark or shade(color, 0.7)
    p.rect(0, p.h - depth, p.w, p.h, mix(color, WHITE, 0.15))
    p.rect(0, p.h - depth, p.w, p.h - depth + 0.25, dark)
    p.rect(0, p.h - 0.3, p.w, p.h, dark)
    filigree(p, dark, 0.1, p.h - depth + 0.45, p.w, p.h - 0.5, 1.4)


def metal_face(p, color, trim=None, edge=0.4):
    if trim:
        p.rect(0, 0, p.w, edge, mix(trim, "#ffffff", 0.25)).rect(0, p.h - edge, p.w, p.h, shade(trim, 0.75))
        p.rect(0, 0, edge * 0.7, p.h, trim).rect(p.w - edge * 0.7, 0, p.w, p.h, shade(trim, 0.85))


def gem(bone, origin, size=(1, 1, 1), color=VIOLET, inflate=0.0, rotation=None, pivot=None):
    g = bone.cube(origin, size, inflate=inflate, rotation=rotation or (0, 0, 0), pivot=pivot or origin)
    for f in g.faces:
        with paint(f) as p:
            p.fill(color)
            p.rect(0, 0, p.w, p.h * 0.5, mix(color, VIOLET_L, 0.6))
            p.rect(0.15, 0.15, 0.45, 0.45, "#ffffff")
            p.outline(shade(color, 0.55))
    return g


# ------------------------------------------------------------------------------------------ the gown
def gown(f):
    skin = f.look["skin"]
    clothe(f, WHITE, WHITE, WHITE, sleeve=WHITE, hands=BLACK, neckline="v", trim=GOLD)
    chest, waist, hips = f.torso[0], f.torso[1], f.torso[2]
    with paint(waist.front) as p:  # the bodice laced in gold down the front
        cx = p.w / 2
        for k in range(4):
            y = 0.3 + k * 0.7
            p.line([(cx - 0.8, y), (cx + 0.8, y + 0.5)], GOLD).line([(cx + 0.8, y), (cx - 0.8, y + 0.5)], GOLD)
        p.rect(0.4, 0, 0.7, p.h, GOLD_D).rect(p.w - 0.7, 0, p.w - 0.4, p.h, GOLD_D)
    for c in (waist, hips):
        for fc in sides(c):
            with paint(fc) as p:
                filigree(p, mix(GOLD, WHITE, 0.25), 0, p.h - 1.0, p.w, p.h - 0.2, 1.2)
    with paint(chest.back) as p:  # the gown's open back, laced
        p.rect(p.w / 2 - 1.2, 0, p.w / 2 + 1.2, 1.4, skin)
        p.rect(0, 1.4, p.w, 1.7, GOLD)
    for c in f.arms_c:  # long white gloves, a gold band at the elbow
        for fc in sides(c):
            with paint(fc) as p:
                p.rect(0, 5.6, p.w, 6.1, GOLD).rect(0, 6.1, p.w, 6.3, GOLD_D)
                p.rect(0, 6.3, p.w, 7.0, mix(WHITE, VIOLET_L, 0.15))

    # the underskirt: long, white, a gold hem
    under = flared_skirt(f, WHITE, 11, None, 8, pleats=False)
    for c in under:
        for fc in sides(c):
            with paint(fc) as p:
                for k in range(1, int(p.w)):  # soft folds
                    p.line([(k, 1.5), (k, p.h - 1)], shade(WHITE, 0.9))
                hem(p, GOLD, 1.6)
    # the overskirt: open in front, layered panels with broad embroidered hems
    over = flared_skirt(f, WHITE, 9, None, 15, pleats=False, top=16.3)
    front = over[0]
    f.skirt_bone.cubes.remove(front)  # open in front: the underskirt shows between its corners
    over = over[1:]
    for c in over:
        for fc in sides(c):
            with paint(fc) as p:
                p.vgrad(shade(WHITE, 1.04), shade(WHITE_D, 0.98))
                for k in range(1, int(p.w)):
                    p.line([(k, 0.8), (k, p.h - 2.5)], shade(WHITE, 0.86))
                hem(p, GOLD, 2.2)
                p.rect(0, 0, 0.25, p.h, GOLD).rect(p.w - 0.25, 0, p.w, p.h, GOLD)
                for k in range(int(p.w)):  # a scalloped edge under the hem
                    p.px(p.p(k + 0.5), p.img.height - 1, (0, 0, 0, 0))
    # a gold-embroidered panel down the front of the underskirt
    x0, w, z0, d, y0, y1, inf = f.segs[2]
    hd = d / 2 + inf + 0.1
    panel = f.skirt_bone.cube((-1.5, 16 - 11, -hd - 0.85), (3, 11, 1), inflate=-0.2, rotation=(-8, 0, 0), pivot=(0, 16, -hd))
    toon(panel, WHITE)
    with paint(panel.front) as p:
        p.rect(0, 0, 0.35, p.h, GOLD).rect(p.w - 0.35, 0, p.w, p.h, GOLD)
        for k in range(5):  # a column of gold lilies
            y = 1.2 + k * 1.9
            p.poly([(p.w / 2, y - 0.7), (p.w / 2 + 0.6, y), (p.w / 2, y + 0.7), (p.w / 2 - 0.6, y)], GOLD)
            p.px(p.p(p.w / 2), p.p(y), VIOLET)
        p.rect(0, p.h - 0.6, p.w, p.h, GOLD_D)

    # the gold sash at the waist, a violet gem at its knot
    with New(f) as n:
        sash = wrap(f, 15.6, 16.6, GOLD, "metal", extra=0.62, chest=False)
    square(*n.cubes)
    for c in sash:
        for fc in sides(c):
            with paint(fc) as p:
                p.rect(0, 0, p.w, 0.2, GOLD_L).rect(0, p.h - 0.2, p.w, p.h, GOLD_D)
    gem(f.body, (-0.6, 15.5, f.front - 1.15), (1, 1, 1), VIOLET, inflate=0.15)
    for sx in (-1, 1):  # the sash's tails, falling over the skirt
        t = f.skirt_bone.cube((sx * 1.2 - 0.5, 16 - 5, -hd - 1.15), (1, 5, 1), inflate=-0.25, rotation=(-10, 0, sx * -10),
                              pivot=(sx * 0.8, 16, -hd - 0.9))
        toon_metal(t, GOLD)

    # the gold mesh collar over the shoulders, a violet pendant
    with New(f) as n:
        c = collar(f, GOLD, height=1)
    for fc in sides(c):
        with paint(fc) as p:
            p.fill(GOLD)
            for x in range(0, p.img.width, 3):
                p.px(x, 1, GOLD_D).px(x + 1, 2, GOLD_L)
            p.rect(0, 0, p.w, 0.25, GOLD_L)
    with paint(c.front) as p:
        p.clear(p.w / 2 - 1.5, 0, p.w / 2 + 1.5, 1)
    with paint(f.torso[0].front) as p:  # the mesh falls over the chest in a V of gold links
        cx = p.w / 2
        for k in range(3):
            y = 0.2 + k * 0.45
            p.line([(0.2, y), (cx, 1.6 + y), (p.w - 0.2, y)], GOLD if k != 1 else GOLD_D)
    gem(f.body, (-0.5, 21.4, f.front - 1.55), (1, 1, 1), VIOLET, inflate=-0.05, rotation=(0, 0, 45), pivot=(0, 21.9, f.front - 1.05))


# ------------------------------------------------------------------------------------------ the battle armour
def armour(f):
    # the breastplate over the bodice: black, edged in gold, a violet heart-gem
    with New(f) as n:
        bp = wrap(f, 19.4, 23.4, BLACK, "metal", extra=0.38, chest=False)
    for fc in sides(bp[0]):
        with paint(fc) as p:
            metal_face(p, GOLD, GOLD, 0.35)
    with paint(bp[0].front) as p:
        cx = p.w / 2
        p.poly([(cx - 1.2, 0), (cx + 1.2, 0), (cx, 1.5)], (0, 0, 0, 0))  # the neckline, cut in a V
        p.line([(cx - 1.25, 0), (cx, 1.55), (cx + 1.25, 0)], GOLD)
        p.line([(cx, 1.8), (cx, p.h - 0.4)], VIOLET)
        for sx in (-1, 1):
            p.line([(cx + sx * 0.5, p.h - 0.4), (cx + sx * 2.2, 1.6), (cx + sx * 2.7, 0.4)], GOLD_D)
    f.overlays = [c for c in f.overlays if c not in bp]  # not cut by the bare shoulders
    f.chest = (BLACK, "metal", 0.5)
    gem(f.body, (-0.5, 19.1, f.front - 1.75), (1, 1, 1), VIOLET_G, inflate=0.1)

    # pauldrons: three gold-edged lames on each shoulder, the top one ridged, violet studs
    for limb, sx in zip(f.arm_l, (-1, 1)):
        cx = limb.x0 + limb.w / 2
        for i in range(3):
            y = limb.y1 - 1.6 - i * 1.25
            c = limb.bone.cube((limb.x0 - 0.7, y, limb.z0 - 0.7), (int(limb.w + 1), 2 if i == 0 else 1, int(limb.d + 1)),
                               inflate=0.35 - 0.06 * i, rotation=(0, 0, sx * (14 + 9 * i)), pivot=(cx, y + 2, 0))
            toon_metal(c, BLACK if i == 0 else shade(BLACK, 1.1))
            for fc in sides(c):
                with paint(fc) as p:
                    metal_face(p, GOLD, GOLD, 0.3)
                    if i == 1:
                        p.rect(0, p.h / 2 - 0.1, p.w, p.h / 2 + 0.1, VIOLET)
        ridge = limb.bone.cube((cx - 0.5, limb.y1 + 0.1, limb.z0 - 0.4), (1, 1, int(limb.d + 1)), inflate=-0.05,
                               rotation=(0, 0, sx * 14), pivot=(cx, limb.y1 + 0.4, 0))
        toon_metal(ridge, GOLD)
        gem(limb.bone, (cx + sx * 1.35 - 0.5, limb.y1 - 1.7, limb.z0 - 0.2), (1, 1, 1), VIOLET, inflate=-0.2,
            rotation=(0, 0, sx * 14), pivot=(cx, limb.y1 + 0.4, 0))

        # gauntlets: a black vambrace, a flared gold-edged cuff, knuckle plates, violet runes
        vam = square(limb.bone.cube((limb.x0, limb.y0 + 1.5, limb.z0), (limb.w, 4, limb.d), inflate=0.32))
        toon_metal(vam, BLACK)
        for fc in sides(vam):
            with paint(fc) as p:
                metal_face(p, GOLD, GOLD, 0.3)
                p.line([(p.w / 2, 0.8), (p.w / 2, p.h - 0.8)], VIOLET_G)
                p.px(p.p(p.w / 2) - 1, p.p(1.6), VIOLET_L).px(p.p(p.w / 2), p.p(2.6), VIOLET_L)
        cuff = limb.bone.cube((limb.x0 - 0.2, limb.y0 + 5.0, limb.z0 - 0.2), (int(limb.w), 1, int(limb.d)), inflate=0.5,
                              rotation=(0, 0, 0), pivot=(cx, limb.y0 + 5.5, 0))
        toon_metal(cuff, GOLD)
        hollow(cuff)
        knuck = square(limb.bone.cube((limb.x0, limb.y0 + 0.2, limb.z0 - 0.15), (limb.w, 1, 1), inflate=0.22))
        toon_metal(knuck, BLACK)
        for fc in sides(knuck):
            with paint(fc) as p:
                p.rect(0, 0, p.w, 0.25, GOLD)
        # a pointed gold-edged plate over the back of each hand
        plate_ = limb.bone.cube((cx - 0.5 + sx * 0.0, limb.y0 + 1.2, limb.z0 - 0.55), (1, 3, 1), inflate=-0.1,
                                rotation=(0, 0, 45), pivot=(cx, limb.y0 + 2.7, limb.z0 - 0.05))
        toon_metal(plate_, BLACK, GOLD)

    # tassets over the hips (on the gown, so they sway with it): two lames each side of the front, one each side
    x0, w, z0, d, y0, y1, inf = f.segs[2]
    hw, hd = w / 2 + inf + 0.1, d / 2 + inf + 0.1
    top = 16.6
    sk = f.skirt_bone
    for sx in (-1, 1):
        for i, (ln, extra) in enumerate(((6, 0.0), (3, 0.5))):
            t = sk.cube((sx * 2.4 - 1, top - ln - i * 0.2, -hd - 0.95 - extra * 0.3), (2, ln, 1), inflate=0.05 - 0.1 * i,
                        rotation=(-14 - 3 * i, sx * -18, sx * -10), pivot=(sx * 2.4, top, -hd - 0.5))
            toon_metal(t, BLACK if i == 0 else shade(BLACK, 1.18))
            for fc in sides(t):
                with paint(fc) as p:
                    metal_face(p, GOLD, GOLD, 0.3)
                    if i == 0:
                        p.poly([(0, p.h - 1.2), (p.w / 2, p.h), (p.w, p.h - 1.2), (p.w, p.h), (0, p.h)], (0, 0, 0, 0))
                        p.line([(0.2, p.h - 1.3), (p.w / 2, p.h - 0.1), (p.w - 0.2, p.h - 1.3)], GOLD)
                        p.line([(p.w / 2, 0.6), (p.w / 2, p.h - 1.5)], VIOLET)
        side = sk.cube((sx * (hw + 0.95) - 0.5, top - 4, -1.5), (1, 4, 3), inflate=0.05,
                       rotation=(0, 0, sx * 18), pivot=(sx * (hw + 0.4), top, 0))
        toon_metal(side, BLACK)
        for fc in sides(side):
            with paint(fc) as p:
                metal_face(p, GOLD, GOLD, 0.3)

    # sabatons under the hem
    with New(f) as n:
        boots(f, BLACK, 3, kind="metal", heel=True)
    square(*n.cubes)
    for c in n.cubes:
        for fc in sides(c):
            with paint(fc) as p:
                p.rect(0, 0, p.w, 0.25, GOLD)


# ------------------------------------------------------------------------------------------ horns and wings
def curled_horns(f):
    """White horns curling from the temples: up and back, round and down past the ears, the point turned forward."""
    H = _cmp.Figure.HEAD
    for sx in (-1, 1):
        pts = [(4.0, 30.6, -1.6), (5.0, 32.1, -1.0), (5.9, 32.8, 0.4), (6.5, 32.2, 1.9), (6.7, 30.6, 2.4), (6.5, 29.2, 1.5),
               (6.1, 28.7, 0.0), (5.6, 29.0, -1.3)]
        pts = [np.array((sx * x, y, z)) for x, y, z in pts]
        widths = (2, 2, 2, 1, 1, 1, 1)
        total = len(pts) - 1
        for i in range(total):
            a, b = pts[i], pts[i + 1]
            # each segment reaches a little past the next point, so the curl closes without gaps
            v = b - a
            b2 = a + v * (1 + 0.35 / max(0.1, float(np.linalg.norm(v))))
            w = widths[i]
            c = beam(f.head, a, b2, w, w, inflate=0.0 if w == 2 else 0.1)
            for fc in c.faces:
                with paint(fc) as p:
                    pixel_shade(p, HORN, tip=HORN_T, grad=(i / total, (i + 1) / total), span=1.4)
                    for k in range(0, p.img.height, 3):  # the ridges of a horn
                        for x in range(p.img.width):
                            px = p.img.getpixel((x, k))
                            if px[3]:
                                p.img.putpixel((x, k), shade(px, 0.86))
        root = f.head.cube((sx * 4.25 - 0.75, 29.9, -2.3), (1, 1, 1), inflate=0.15, rotation=(0, 0, 0), pivot=(sx * 4.25, 30.4, -1.8))
        toon(root, shade(HORN, 0.9))


def wings(f):
    """Great black wings folded from the small of the back: a dark arm rising to the wrist, and three layers of
    feathers hung along it (coverts, secondaries, the long primaries behind), longest at the wrist."""
    z = f.back + 0.8
    for sx in (-1, 1):
        wing = f.rwing if sx < 0 else f.lwing
        root = np.array([sx * 1.2, f.segs[2][5] + 2.5, z])
        wrist = root + np.array([sx * 3.4, 4.6, 1.6])
        arm = beam(wing, root, wrist, 2, 1, inflate=0.1)
        toon(arm, FEATHER)
        with paint(arm.back) as p:
            p.rect(0, 0, p.w, p.h, shade(FEATHER, 1.25)).rect(p.w / 2 - 0.15, 0, p.w / 2 + 0.15, p.h, VIOLET)
        knob = wing.cube((wrist[0] - 0.75, wrist[1] - 0.75, wrist[2] - 0.75), (1, 1, 1), inflate=0.3, rotation=(0, 0, 0),
                         pivot=tuple(wrist))
        toon(knob, shade(FEATHER, 1.3))
        rows = (  # (count, shortest, longest, x-tilt, depth behind the arm)
            (4, 4, 6, -14, -0.1),     # coverts, short over the top
            (5, 7, 11, -18, 0.35),    # secondaries
            (5, 10, 16, -22, 0.8),    # the primaries, longest at the wrist
        )
        for row, (n, short, long_, rx, dz) in enumerate(rows):
            for i in range(n):
                t = i / max(1, n - 1)
                anchor = root + (wrist - root) * (0.12 + 0.88 * t) + np.array([0, -0.3 * row, dz])
                length = int(round(short + (long_ - short) * t))
                rot = (rx - 4 * t, sx * -20, sx * (178 - 22 * t - 4 * row))
                c = wing.cube((anchor[0] - 1, anchor[1] - 0.2, anchor[2] - 0.5), (2, length, 1), rotation=rot, pivot=tuple(anchor))
                toon_hair(c, FEATHER, "point", False, row * 11 + i + (5 if sx > 0 else 0), FEATHER_T, (0.0, 1.0))
                for fc in (c.front, c.back):
                    with paint(fc) as p:  # the quill and a violet sheen
                        p.line([(p.w / 2, 0.3), (p.w / 2, p.h - 1)], shade(FEATHER, 1.6))
                        if (i + row) % 2 == 0:
                            for y in range(p.p(1), p.p(p.h * 0.6), 2):
                                p.blend(p.p(0.3), y, VIOLET, 0.45)


# ------------------------------------------------------------------------------------------ Ginnungagap
def bardiche(f):
    """Her great black bardiche: a tall haft, a gold socket and a broad crescent blade with a dark violet glowing edge."""
    wb = f.weapon
    x = f.hx - 1.0  # the haft's centre, at the outer edge of the hand (clear of her face and hair)
    zc = f.hz - 1.0
    bottom, height = -3.0, 40
    haft = wb.cube((x - 0.5, bottom, zc - 0.5), (1, height, 1), inflate=0.05)
    toon(haft, BLACK_D)
    for fc in sides(haft):
        with paint(fc) as p:
            for y in (4, 10, 19, 26):  # gold bands, and a gold-wrapped grip where the hand holds it
                p.rect(0, p.h - y - 0.4, p.w, p.h - y, GOLD)
            p.rect(0, 1.0, p.w, 2.0, shade(GOLD, 0.9))
    grip_ = wb.cube((x - 0.5, f.hy - 2.5, zc - 0.5), (1, 5, 1), inflate=0.15, rotation=(0, 0, 0), pivot=(x, f.hy, zc))
    for fc in grip_.faces:
        with paint(fc) as p:
            p.fill(BLACK)
            for k in range(0, p.img.width + p.img.height, 3):
                p.line([(k / 4, 0), (k / 4 - p.h, p.h)], VIOLET)
    # pommel: a gold cap and a short black spike
    cap = wb.cube((x - 0.5, bottom, zc - 0.5), (1, 1, 1), inflate=0.3, rotation=(0, 0, 0), pivot=(x, bottom, zc))
    toon_metal(cap, GOLD)
    sp = wb.cube((x - 0.5, bottom - 1.6, zc - 0.5), (1, 2, 1), inflate=-0.15, rotation=(0, 45, 0), pivot=(x, bottom, zc))
    toon_metal(sp, BLACK)

    top = bottom + height  # 37
    cy = top - 7.5  # the crescent's centre height
    # the socket: gold rings and a langet up the haft, a violet gem
    for y, inf in ((cy - 6.2, 0.35), (cy - 5.4, 0.22), (cy + 6.0, 0.3)):
        r = wb.cube((x - 0.5, y, zc - 0.5), (1, 1, 1), inflate=inf, rotation=(0, 0, 0), pivot=(x, y, zc))
        toon_metal(r, GOLD)
    langet = wb.cube((x - 0.5, cy - 5, zc - 0.5), (1, 11, 1), inflate=0.18, rotation=(0, 0, 0), pivot=(x, cy, zc))
    toon_metal(langet, GOLD_D)
    for fc in sides(langet):
        with paint(fc) as p:
            filigree(p, GOLD_L, 0.1, 1, p.w - 0.1, p.h - 1, 1.2)
    g = gem(wb, (x - 0.5, cy - 0.5, zc - 1.0), (1, 1, 1), VIOLET_G, inflate=0.25)

    # the crescent: an arc of black steel bowed forward, thickest in the middle, its outer edge glowing violet
    R, cz = 7.2, zc - 1.6
    n = 7
    angles = [math.radians(-80 + 160 * k / n) for k in range(n + 1)]  # from below to above, bowed forward (-z)
    pts = [np.array((x, cy + R * math.sin(a), cz - R * math.cos(a))) for a in angles]
    thick = (1, 2, 3, 3, 3, 3, 2, 1)
    for k in range(n):
        a, b = pts[k + 1], pts[k]  # walk from above to below: the outward side is the box's +z
        v = b - a
        b2 = a + v * (1 + 0.3 / float(np.linalg.norm(v)))
        t = max(thick[k], thick[k + 1])
        mid_out = 0.5 * t  # set the box inward from the arc so its outer face lies on the arc
        normal = np.array((0, (a[1] + b[1]) / 2 - cy, (a[2] + b[2]) / 2 - cz))
        normal /= np.linalg.norm(normal)
        off = -normal * (mid_out - 0.5)
        c = beam(wb, a + off, b2 + off, 1, t, inflate=0.0)
        for fc in c.faces:
            with paint(fc) as p:
                p.vgrad(shade(BLACK, 1.35), shade(BLACK, 0.9))
        # the outer edge: the box's +z face, and the outer strip of its two broad faces, glowing violet
        with paint(c.back) as p:
            p.fill(VIOLET_G)
            p.rect(0, 0, 0.4, p.h, VIOLET_L)
        with paint(c.right) as p:  # +z is at the right face's left columns
            p.rect(0, 0, 0.55, p.h, VIOLET_G).rect(0, 0, 0.25, p.h, VIOLET_L)
            p.rect(0.55, 0, 0.8, p.h, shade(VIOLET, 0.6))
            if t >= 3:
                p.line([(1.6, 0.4), (1.6, p.h - 0.4)], shade(VIOLET, 0.75))
        with paint(c.left) as p:  # and at the left face's right columns
            p.rect(p.w - 0.55, 0, p.w, p.h, VIOLET_G).rect(p.w - 0.25, 0, p.w, p.h, VIOLET_L)
            p.rect(p.w - 0.8, 0, p.w - 0.55, p.h, shade(VIOLET, 0.6))
            if t >= 3:
                p.line([(p.w - 1.6, 0.4), (p.w - 1.6, p.h - 0.4)], shade(VIOLET, 0.75))
    # the blade's two horns joined to the socket by gold-edged black arms
    for end, sgn in ((pts[0], -1), (pts[-1], 1)):
        y_on = cy + sgn * 5.6
        arm = beam(wb, np.array((x, y_on, zc - 0.4)), end + np.array((0, -sgn * 0.3, 0.3)), 1, 1, inflate=0.12)
        toon_metal(arm, BLACK, GOLD)
    # the back spike and the top spike
    back = beam(wb, np.array((x, cy, zc + 0.3)), np.array((x, cy - 1.2, zc + 4.5)), 1, 2, inflate=-0.1)
    toon_metal(back, BLACK, GOLD)
    with paint(back.back) as p:
        p.fill(VIOLET_G)
    tip = wb.cube((x - 0.5, top, zc - 0.5), (1, 3, 1), inflate=0.05, rotation=(0, 45, 0), pivot=(x, top, zc))
    toon_metal(tip, BLACK)
    for fc in sides(tip):
        with paint(fc) as p:
            p.rect(0, 0, p.w, p.h, VIOLET_G).rect(0.3, 0.5, p.w - 0.3, p.h, BLACK)
            p.poly([(0, 0), (p.w / 2 - 0.1, 0), (0, p.h * 0.6)], (0, 0, 0, 0)).poly([(p.w, 0), (p.w / 2 + 0.1, 0), (p.w, p.h * 0.6)], (0, 0, 0, 0))
    collar_ = wb.cube((x - 0.5, top - 0.6, zc - 0.5), (1, 1, 1), inflate=0.3, rotation=(0, 0, 0), pivot=(x, top, zc))
    toon_metal(collar_, GOLD)


# ------------------------------------------------------------------------------------------ the dress
def dress(f, L_):
    square(*f.legs_c)  # under the gown
    gown(f)
    armour(f)
    hair_style(f)
    curled_horns(f)
    wings(f)
    bardiche(f)


def build():
    look, _old, bones = npcs.PEOPLE[KEY]
    return npcs.build_person(KEY, look, dress, bones)()
