"""v11.12 boss: Zesshi Zetsumei, the Slane Theocracy's trump card, rebuilt in full (all art is original).

Built on the same frame as her person in npcs.py (`npcs.build_person("zesshi", look, dress, bones)` with the same look
and bones), so every bone, parent and pivot is the one her animations already move. Only the dress is new:

  * a half-elf girl whose hair is white on one side and black on the other (the same locks, recoloured down the
    middle) with one blue and one red eye, as before;
  * black-and-white gothic armour in two halves that mirror her hair: a black cuirass laced in white with a pale
    moon-gem, a white lace gorget, a layered black skirt over a white petticoat, one black and one white pauldron
    (spiked), gauntlets and sabatons the same two ways round, and thigh stockings in the opposite colour to the boot;
  * a short black cape lined in white, clasped at the throat with a chain and a moon-gem, a white moon on its back;
  * a Rubik's-cube-like puzzle box hanging at her belt from a short chain (a coloured 3x3 on every face);
  * a huge black war-scythe: a tall haft banded in white, a silver socket with a moon-gem and a great crescent blade
    of pale moon-silver whose inner edge glows white-blue, with a spiked pommel.

Boxes the armour hides, and small trims, are kept square (turned by zero degrees) so the rounded style does not spend
the budget on them.
"""
from __future__ import annotations

import math

import numpy as np

import companions as _cmp
import npcs
from modelkit import shade, mix, rgba
from companions import (GOLD, GOLD_L, GOLD_D, SILVER, SILVER_L, SILVER_D, paint, toon, toon_metal, toon_hair, hollow,
                        sides, clothe, wrap, flared_skirt, collar, hair_style)

KEY = "zesshi"

BLACK = "#1b1a22"
BLACK_L = "#34313f"     # black plate, lit a little so its shapes read
BLACK_D = "#0e0d13"
WHITE = "#f1eff4"
WHITE_D = "#c9c6d2"
WHITE_DD = "#9a97a8"
MOON = "#e4e8f4"        # the scythe's pale blade
MOON_D = "#aab2c8"
GLOW = "#bfeaff"        # the glow of the blade's edge and the gems
GLOW_L = "#f2fbff"
GLOW_D = "#5ab4e8"
ROSE = "#c2171d"        # her red eye's colour, for one small accent


# ------------------------------------------------------------------------------------------ helpers
def square(*cubes):
    """Keeps boxes square: a turn of zero degrees, so the rounded style leaves them be (and the budget with it)."""
    for c in cubes:
        if not c.rotation:
            c.rotation, c.pivot = (0, 0, 0), tuple(c.origin)
    return cubes[0] if len(cubes) == 1 else cubes


def beam(bone, p0, p1, w=1, d=1, inflate=0.0):
    """A box from point p0 towards p1: its local y runs along p0 -> p1 (length rounded), x and z across it."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    v = p1 - p0
    n = float(np.linalg.norm(v))
    dx, dy, dz = v / n
    a = math.asin(max(-1.0, min(1.0, dz)))
    b = math.atan2(-dx, dy)
    rot = (-math.degrees(a), 0.0, -math.degrees(b))
    return bone.cube((p0[0] - w / 2, p0[1], p0[2] - d / 2), (w, max(1, int(round(n))), d), inflate=inflate,
                     rotation=rot, pivot=tuple(p0))


def gem(bone, origin, size=(1, 1, 1), color=GLOW, inflate=0.0, rotation=None, pivot=None):
    g = bone.cube(origin, size, inflate=inflate, rotation=rotation or (0, 0, 0), pivot=pivot or origin)
    for f in g.faces:
        with paint(f) as p:
            p.fill(color)
            p.rect(0, 0, p.w, p.h * 0.5, mix(color, GLOW_L, 0.6))
            p.rect(0.15, 0.15, 0.45, 0.45, "#ffffff")
            p.outline(shade(color, 0.55))
    return g


def metal_face(p, color, trim, edge=0.35):
    """Plate with a lit top edge, a dark bottom edge and trim down both sides."""
    p.rect(0, 0, p.w, edge, mix(trim, "#ffffff", 0.2)).rect(0, p.h - edge, p.w, p.h, shade(trim, 0.7))
    p.rect(0, 0, edge * 0.7, p.h, trim).rect(p.w - edge * 0.7, 0, p.w, p.h, shade(trim, 0.8))


def lace(p, color, x0, y0, x1, y1, step=0.7):
    """A fringe of lace: little arches along the bottom edge."""
    x = x0
    while x < x1 - 0.2:
        p.ellipse(x, y0, x + step, y1, color)
        x += step


# ------------------------------------------------------------------------------------------ her hair
def recolour(face, fn, x_of):
    """Applies fn(rgba, model_x) to every opaque pixel of a face."""
    with paint(face) as p:
        W, Hh = p.img.width, p.img.height
        for x in range(W):
            mx = x_of(x / W)
            for y in range(Hh):
                c = p.img.getpixel((x, y))
                if c[3]:
                    p.img.putpixel((x, y), fn(c, mx))


def split_hair(f):
    """Half white, half black: her left half (+x) black, her right half (-x) white, down the middle of every lock."""
    black_dark, black_lit = np.array(rgba("#0c0b11")[:3], float), np.array(rgba("#4e4a60")[:3], float)
    white_dark, white_lit = np.array(rgba("#a7a5b6")[:3], float), np.array(rgba("#fbfafd")[:3], float)

    def tone(c, mx):
        lum = (c[0] + c[1] + c[2]) / 765.0
        if mx > 0.05:  # black half: the shading of the white, mapped to blacks
            t = max(0.0, min(1.0, (lum - 0.2) / 0.75)) ** 1.4
            v = black_dark + (black_lit - black_dark) * t
        else:  # white half: the dark tips of the fade lifted back to white
            t = max(0.0, min(1.0, 0.45 + 0.65 * lum))
            v = white_dark + (white_lit - white_dark) * t
        return (int(v[0]), int(v[1]), int(v[2]), c[3])

    for c in list(f.head.cubes):
        if c is f.skull or c.size == (2, 1, 2):  # the head itself and the neck
            continue
        x0, y0, z0 = c.origin
        W, _, D = c.size
        cx = x0 + W / 2
        wide = W >= 5
        xs = {
            c.front: (lambda u, x0=x0, W=W: x0 + u * W),
            c.back: (lambda u, x0=x0, W=W: x0 + W - u * W),
            c.top: (lambda u, x0=x0, W=W: x0 + u * W),
            c.bottom: (lambda u, x0=x0, W=W: x0 + u * W),
            c.right: (lambda u, x0=x0: x0 + 0.01),
            c.left: (lambda u, x0=x0, W=W: x0 + W - 0.01),
        }
        for face, fx in xs.items():
            if wide:
                recolour(face, tone, fx)
            else:
                recolour(face, tone, lambda u, cx=cx: cx)
    # the skull's own front keeps her face: nothing to do there


# ------------------------------------------------------------------------------------------ armour
def cuirass(f):
    """The black cuirass: lit plates edged in white, white lacing at the waist, a moon-gem at the heart."""
    clothe(f, BLACK, BLACK, BLACK, sleeve=BLACK, neckline="high", trim=WHITE)
    with paint(f.torso[0].front) as p:
        p.rect(0, 0, p.w, 0.35, WHITE)
    cubes = wrap(f, 16, 24, BLACK_L, "metal", 0.42)
    square(*cubes)
    chest, waist = cubes[0], cubes[1]
    for c in cubes:
        for fc in sides(c):
            with paint(fc) as p:
                p.vgrad(shade(BLACK_L, 1.12), shade(BLACK_L, 0.78))
                p.rect(0, 0, 0.3, p.h, WHITE_D).rect(p.w - 0.3, 0, p.w, p.h, shade(WHITE_D, 0.7))
    with paint(chest.front) as p:
        cx = p.w / 2
        p.rect(0, 0, p.w, 0.5, WHITE).rect(0, 0.5, p.w, 0.7, WHITE_DD)
        p.clear(cx - 1.1, 0, cx + 1.1, 0.6)                     # the neck, open for the gorget
        # two white ribs sweeping up from the centre to the shoulders, a pale bust-line below
        for sx in (-1, 1):
            p.line([(cx + sx * 0.5, p.h - 0.4), (cx + sx * 2.0, 2.0), (cx + sx * 2.6, 0.7)], WHITE)
            p.line([(cx + sx * 0.5, p.h - 0.2), (cx + sx * 1.9, 2.3), (cx + sx * 2.5, 1.1)], WHITE_DD)
        p.line([(cx, 1.0), (cx, p.h - 0.2)], WHITE_D)
        p.poly([(cx - 0.9, 1.4), (cx, 0.9), (cx + 0.9, 1.4), (cx, 2.6)], BLACK_D)   # a setting for the gem
        p.poly([(cx - 0.9, 1.4), (cx, 0.9), (cx + 0.9, 1.4), (cx, 2.6)], WHITE_D)
        p.poly([(cx - 0.5, 1.45), (cx, 1.15), (cx + 0.5, 1.45), (cx, 2.1)], BLACK_D)
    with paint(waist.front) as p:  # corset lacing, crossed in white, with a pale panel either side
        cx = p.w / 2
        for k in range(3):
            y = 0.2 + k * 0.85
            p.line([(cx - 0.9, y), (cx + 0.9, y + 0.7)], WHITE).line([(cx + 0.9, y), (cx - 0.9, y + 0.7)], WHITE)
        p.rect(cx - 0.12, 0, cx + 0.12, p.h, WHITE_DD)
        for sx in (-1, 1):
            p.line([(cx + sx * 1.3, 0), (cx + sx * 1.3, p.h)], WHITE_D)
            p.line([(cx + sx * 2.2, 0.2), (cx + sx * 2.2, p.h - 0.2)], shade(WHITE_D, 0.8))
        p.rect(0, p.h - 0.3, p.w, p.h, WHITE)
    with paint(chest.back) as p:  # the back plate: a white spine and an inverted V
        cx = p.w / 2
        p.line([(cx, 0.5), (cx, p.h)], WHITE_D)
        for sx in (-1, 1):
            p.line([(cx, 1.2), (cx + sx * 2.4, 3.4)], WHITE).line([(cx, 2.4), (cx + sx * 2.4, 4.6)], WHITE_DD)
        p.rect(0, 0, p.w, 0.5, WHITE)
    # the moon-gem set at the heart
    gem(f.body, (-0.5, 20.3, f.front - 1.55), (1, 1, 1), GLOW, inflate=0.08)
    f.chest = (BLACK_L, "metal", 0.5)
    for c in cubes:  # the plates stand clear of the hips' fold
        pass


def gorget(f):
    """A white lace gorget: a high ruff round the throat, black ribbon and a drop of moon-glass."""
    with_c = collar(f, WHITE, height=2)
    square(with_c)
    for fc in sides(with_c):
        with paint(fc) as p:
            p.vgrad(shade(WHITE, 1.04), shade(WHITE_D, 0.95))
            for x in range(0, p.img.width, 3):
                p.px(x, 1, WHITE_DD).px(x + 1, 2, WHITE_DD)
            lace(p, WHITE_D, 0, p.h - 0.8, p.w, p.h + 0.2, 0.7)
    with paint(with_c.front) as p:
        p.clear(p.w / 2 - 1.2, 0, p.w / 2 + 1.2, p.h)
    rib = f.body.cube((-1.0, 22.0, f.front - 0.75), (2, 1, 1), inflate=0.0, rotation=(0, 0, 0), pivot=(0, 22, f.front))
    toon(rib, BLACK)
    with paint(rib.front) as p:
        p.rect(0, 0, p.w, 0.2, WHITE_D)
    gem(f.body, (-0.4, 21.3, f.front - 1.0), (1, 1, 1), GLOW, inflate=-0.1)


def skirts(f):
    """A white petticoat under a layered black skirt, lace on its hem, and side plates over the hips."""
    under = flared_skirt(f, WHITE, 8, None, 12, pleats=False, top=15.6)
    for c in under:
        for fc in sides(c):
            with paint(fc) as p:
                p.vgrad(shade(WHITE, 1.02), shade(WHITE_D, 0.95))
                for k in range(1, int(p.w)):
                    p.line([(k, 0.3), (k, p.h - 0.8)], shade(WHITE_D, 0.9))
                lace(p, WHITE_DD, 0, p.h - 0.9, p.w, p.h, 0.6)
    over = flared_skirt(f, BLACK, 5, WHITE, 24, pleats=True, top=16.2)
    for c in over:
        for fc in sides(c):
            with paint(fc) as p:
                p.rect(0, p.h - 0.55, p.w, p.h - 0.35, WHITE_DD)
    # the belt: black leather, silver studs, a ring buckle
    y = 16.0
    ring = f.wrap(y, y + 1, 0.55)
    square(*ring)
    for c in ring:
        for fc in sides(c):
            with paint(fc) as p:
                p.vgrad(shade(BLACK_L, 1.1), shade(BLACK_D, 1.0))
                for k in range(0, int(p.w), 2):
                    p.rect(k + 0.3, p.h / 2 - 0.15, k + 0.55, p.h / 2 + 0.15, SILVER_L)
                p.rect(0, 0, p.w, 0.2, WHITE_D).rect(0, p.h - 0.2, p.w, p.h, BLACK_D)
    bk = f.body.cube((-1.0, y - 0.2, f.front - 1.0), (2, 1, 1), inflate=0.1, rotation=(0, 0, 0), pivot=(0, y, f.front))
    toon_metal(bk, SILVER)
    with paint(bk.front) as p:
        p.rect(0.3, 0.2, p.w - 0.3, p.h - 0.2, SILVER_D).rect(0.55, 0.35, p.w - 0.55, p.h - 0.35, GLOW_D)
    # side plates (faulds) over each hip, spiked
    x0, w, z0, d, y0, y1, inf = f.segs[2]
    hw = w / 2 + inf + 0.1
    for sx in (-1, 1):
        col, tr = (BLACK_L, WHITE) if sx < 0 else (WHITE, BLACK_L)
        pl = f.body.cube((sx * (hw + 0.55) - 0.5, 12.2, -1.6), (1, 4, 3), inflate=0.05, rotation=(0, 0, sx * 14),
                         pivot=(sx * hw, 16, 0))
        toon_metal(pl, col, tr)
        for fc in sides(pl):
            with paint(fc) as p:
                metal_face(p, col, tr, 0.3)


def shoulders_and_hands(f):
    """The pauldrons and gauntlets: the right ones black edged in white, the left ones white edged in black."""
    for limb, sx in zip(f.arm_l, (-1, 1)):
        col, tr = (BLACK_L, WHITE) if sx < 0 else (WHITE, BLACK_L)
        cx = limb.x0 + limb.w / 2
        for i in range(2):
            y = limb.y1 - 1.7 - i * 1.3
            c = limb.bone.cube((limb.x0 - 0.7, y, limb.z0 - 0.7), (int(limb.w + 1), 2 if i == 0 else 1, int(limb.d + 1)),
                               inflate=0.35 - 0.08 * i, rotation=(0, 0, sx * (14 + 9 * i)), pivot=(cx, y + 2, 0))
            toon_metal(c, col if i == 0 else shade(col, 0.92))
            for fc in sides(c):
                with paint(fc) as p:
                    metal_face(p, col, tr, 0.3)
        sp = beam(limb.bone, (cx + sx * 1.4, limb.y1 - 0.8, limb.z0 + limb.d / 2), (cx + sx * 2.6, limb.y1 + 0.9, limb.z0 + limb.d / 2), 1, 1,
                  inflate=0.0)
        toon_metal(sp, col, tr)
        gem(limb.bone, (cx + sx * 1.3 - 0.5, limb.y1 - 1.9, limb.z0 - 0.35), (1, 1, 1), GLOW, inflate=-0.25,
            rotation=(0, 0, sx * 14), pivot=(cx, limb.y1 + 0.4, 0))

        # gauntlets: a vambrace in the arm's colour, a flared cuff, a knuckle plate with three studs
        vam = square(limb.bone.cube((limb.x0, limb.y0 + 1.5, limb.z0), (limb.w, 4, limb.d), inflate=0.3))
        toon_metal(vam, col)
        for fc in sides(vam):
            with paint(fc) as p:
                metal_face(p, col, tr, 0.3)
                p.line([(p.w / 2, 0.8), (p.w / 2, p.h - 0.8)], tr)
                p.px(p.p(p.w / 2) - 1, p.p(1.5), GLOW).px(p.p(p.w / 2), p.p(2.5), GLOW)
        cuff = square(limb.bone.cube((limb.x0 - 0.2, limb.y0 + 5.1, limb.z0 - 0.2), (limb.w, 1, limb.d), inflate=0.48))
        toon_metal(cuff, tr, col)
        hollow(cuff)
        hand = square(limb.bone.cube((limb.x0, limb.y0 - 0.1, limb.z0 - 0.15), (limb.w, 1, 1), inflate=0.22))
        toon_metal(hand, col, tr)
        for k in range(3):  # claw-tips of the fingers
            tip = limb.bone.cube((limb.x0 + 0.1 + k - 0.5 + 0.5, limb.y0 - 0.9, limb.z0 - 0.5), (1, 1, 1), inflate=-0.25,
                                 rotation=(-12, 0, 0), pivot=(limb.x0 + 0.5 + k, limb.y0, limb.z0))
            toon_metal(tip, tr, col)


def legs_and_boots(f):
    """Opposite stockings (right black, left white) under armoured boots the other way round, spiked knee guards."""
    thigh_r, shin_r, thigh_l, shin_l = f.legs_c
    for c, col, band in ((thigh_r, WHITE, BLACK_L), (thigh_l, BLACK, WHITE), (shin_r, WHITE, BLACK_L), (shin_l, BLACK, WHITE)):
        toon(c, col, top=0.0, bottom=0.15)
    for c, band in ((thigh_r, BLACK_L), (thigh_l, WHITE)):
        for fc in sides(c):
            with paint(fc) as p:  # a garter band at the top of the thigh, with a small clasp
                p.rect(0, 0.4, p.w, 1.0, band).rect(0, 1.0, p.w, 1.2, shade(band, 0.7))
        with paint(c.front) as p:
            p.rect(p.w / 2 - 0.3, 0.4, p.w / 2 + 0.3, 1.0, GLOW)
    f.stocking_top = 14   # the stockings reach the skirt, so no bare thigh is drawn
    f.boot_top = max(f.boot_top, 8)
    for limb, sx in zip(f.leg_l, (-1, 1)):
        col, tr = (BLACK_L, WHITE) if sx < 0 else (WHITE, BLACK_L)
        cx = limb.x0 + limb.w / 2
        boot = square(limb.bone.cube((limb.x0, 0, limb.z0), (limb.w, 7, limb.d), inflate=limb.inflate + 0.3))
        toon_metal(boot, col)
        for fc in sides(boot):
            with paint(fc) as p:
                metal_face(p, col, tr, 0.3)
                p.rect(0, 2.4, p.w, 2.7, tr)
                p.rect(0, p.h - 1.0, p.w, p.h - 0.7, tr)
        with paint(boot.front) as p:  # a ridge down the shin and three buckles
            p.line([(p.w / 2, 0.5), (p.w / 2, p.h - 1.2)], tr)
            for y in (1.6, 3.4, 5.2):
                p.rect(p.w / 2 - 0.5, y, p.w / 2 + 0.5, y + 0.35, GLOW_D)
        # a pointed toe, the sole and a heel spike
        toe = limb.bone.cube((limb.x0, 0, limb.z0 - 1.3), (limb.w, 2, 2), inflate=limb.inflate + 0.25, rotation=(0, 0, 0),
                             pivot=(cx, 0, limb.z0))
        toe.rotation = (-6, 0, 0)
        toon_metal(toe, col, tr)
        sole = square(limb.bone.cube((limb.x0, 0, limb.z0 - 1.0), (limb.w, 1, int(limb.d + 1)), inflate=limb.inflate + 0.36))
        toon(sole, BLACK_D)
        spur = beam(limb.bone, (cx, 1.6, limb.z0 + limb.d + 0.2), (cx, 0.3, limb.z0 + limb.d + 1.7), 1, 1, inflate=-0.05)
        toon_metal(spur, tr, col)
        # the knee guard: a rounded cap with a swept spike
        kn = limb.bone.cube((limb.x0 - 0.1, 6.6, limb.z0 - 1.0), (limb.w, 2, 1), inflate=limb.inflate + 0.2, rotation=(-12, 0, 0),
                            pivot=(cx, 7.6, limb.z0))
        toon_metal(kn, col, tr)
        for fc in sides(kn):
            with paint(fc) as p:
                metal_face(p, col, tr, 0.25)
        ks = beam(limb.bone, (cx, 7.8, limb.z0 - 0.8), (cx, 9.4, limb.z0 - 2.6), 1, 1, inflate=-0.1)
        toon_metal(ks, tr, col)


def cape_and_cube(f):
    """The short cape lined in white with a white moon, its chain clasp; and the puzzle box at her belt."""
    cl = f.cape.cube((-3.5, 12, f.back + 0.25), (7, 12, 1), rotation=(10, 0, 0), pivot=(0, 24, f.back))
    toon(cl, BLACK, top=0.08, bottom=0.2)
    with paint(cl.back) as p:
        p.rect(0, 0, p.w, p.h, shade(BLACK, 1.0))
        p.vgrad(shade(BLACK_L, 1.0), BLACK)
        p.rect(0, p.h - 0.5, p.w, p.h, WHITE).rect(0, 0, 0.35, p.h, WHITE_DD).rect(p.w - 0.35, 0, p.w, p.h, WHITE_DD)
        cx = p.w / 2
        p.ellipse(cx - 1.6, 1.6, cx + 1.6, 5.2, WHITE)            # a white crescent moon
        p.ellipse(cx - 0.9, 1.2, cx + 2.2, 4.8, shade(BLACK_L, 1.0))
        for k in range(1, 6):
            p.line([(k + 0.5, 6), (k + 0.5, p.h - 0.7)], shade(BLACK, 0.85))
        p.poly([(0, p.h), (0, p.h - 1.1), (p.w * 0.3, p.h)], (0, 0, 0, 0)).poly([(p.w, p.h), (p.w, p.h - 1.1), (p.w * 0.7, p.h)], (0, 0, 0, 0))
    with paint(cl.front) as p:
        p.fill(WHITE).vgrad(WHITE, WHITE_D).outline(WHITE_DD)
        p.poly([(0, p.h), (0, p.h - 1.1), (p.w * 0.3, p.h)], (0, 0, 0, 0)).poly([(p.w, p.h), (p.w, p.h - 1.1), (p.w * 0.7, p.h)], (0, 0, 0, 0))
    # a short mantle over the shoulders, and the clasp: two chain links and a moon-gem at the throat
    mantle = square(f.body.cube((-4.0, 22.2, f.front - 0.2), (8, 2, int(f.back - f.front + 1)), inflate=0.3))
    toon(mantle, BLACK_L)
    for fc in sides(mantle):
        with paint(fc) as p:
            p.rect(0, p.h - 0.4, p.w, p.h, WHITE)
    with paint(mantle.front) as p:
        p.clear(1.5, 0, p.w - 1.5, p.h)
    hollow(mantle)
    for sx in (-1, 1):
        lk = f.body.cube((sx * 1.6 - 0.5, 22.0, f.front - 0.95), (1, 1, 1), inflate=-0.3, rotation=(0, 0, sx * 35),
                         pivot=(sx * 1.6, 22.5, f.front - 0.5))
        toon_metal(lk, SILVER_L)

    # the puzzle box on a short chain at her belt, over the left hip
    bx, by, bz = 2.8, 13.2, f.front - 2.6
    for k, (dy, rz) in enumerate(((2.6, 18), (1.4, -22))):  # chain links from the belt down to the cube
        lk = f.body.cube((bx - 0.2 - 0.5, by + dy - 0.5, f.front - 1.0 - 0.4), (1, 1, 1), inflate=-0.34, rotation=(0, 0, rz),
                         pivot=(bx, by + dy, f.front - 0.9))
        toon_metal(lk, SILVER_L)
    cube = f.body.cube((bx - 1.2, by - 0.9, bz - 1.2), (2, 2, 2), inflate=0.3, rotation=(8, 30, 6), pivot=(bx, by + 1.1, f.front - 0.9))
    palette = ["#d8242c", "#f08a1c", "#f4d41c", "#f4f4f4", "#22a84a", "#2a62d8"]
    import random
    rnd = random.Random(7)
    for i, fc in enumerate(cube.faces):
        with paint(fc) as p:
            p.fill("#0e0d12")
            W, Hh = p.img.width, p.img.height
            cell = (W - 1) / 3.0
            base = palette[i % 6]
            for gy in range(3):
                for gx in range(3):
                    col = base if (gx + gy + i) % 4 else palette[(i + 1 + gx + gy) % 6]  # a half-solved scramble
                    x0 = int(round(1 + gx * cell))
                    y0 = int(round(1 + gy * ((Hh - 1) / 3.0)))
                    x1 = int(round((gx + 1) * cell))
                    y1 = int(round((gy + 1) * ((Hh - 1) / 3.0)))
                    p.img.paste(rgba(col), (x0, y0, max(x0 + 1, x1), max(y0 + 1, y1)))
            p.px(1, 1, shade(base, 1.4))
    ring = f.body.cube((bx - 0.5, by + 1.7, bz + 0.3), (1, 1, 1), inflate=-0.25, rotation=(0, 0, 45), pivot=(bx, by + 2.2, bz + 0.8))
    toon_metal(ring, SILVER_L)


# ------------------------------------------------------------------------------------------ the war-scythe
def war_scythe(f):
    """A huge black war-scythe: a tall banded haft, a silver socket with a moon-gem, a great crescent blade of pale
    moon-silver bowed forward and down, its inner edge glowing white-blue, a back spike and a spiked pommel."""
    wb = f.weapon
    x = f.hx - 1.0
    zc = f.hz - 1.0
    bottom, height = -1.5, 43.5
    haft = wb.cube((x - 0.5, bottom, zc - 0.5), (1, height, 1), inflate=0.05)
    toon(haft, BLACK_D)
    for fc in sides(haft):
        with paint(fc) as p:
            for y in (3, 9, 17, 25, 33, 40):  # white bands
                p.rect(0, p.h - y - 0.4, p.w, p.h - y, WHITE_D)
            p.line([(p.w / 2, 0), (p.w / 2, p.h)], shade(BLACK_L, 1.1))
    grip = wb.cube((x - 0.5, f.hy - 2.5, zc - 0.5), (1, 5, 1), inflate=0.15, rotation=(0, 0, 0), pivot=(x, f.hy, zc))
    for fc in grip.faces:
        with paint(fc) as p:
            p.fill(BLACK)
            for k in range(1, 5):
                p.rect(0, k * 1.0 - 0.2, p.w, k * 1.0, WHITE_DD)
    cap = wb.cube((x - 0.5, bottom, zc - 0.5), (1, 1, 1), inflate=0.3, rotation=(0, 0, 0), pivot=(x, bottom, zc))
    toon_metal(cap, SILVER)
    sp = wb.cube((x - 0.5, bottom - 1.7, zc - 0.5), (1, 2, 1), inflate=-0.12, rotation=(0, 45, 0), pivot=(x, bottom, zc))
    toon_metal(sp, SILVER_L)
    top = bottom + height   # 42
    # the socket where the blade meets the haft: silver rings, a langet, a moon-gem
    for y, inf in ((top - 5.5, 0.32), (top - 4.6, 0.2), (top - 0.8, 0.34)):
        r = wb.cube((x - 0.5, y, zc - 0.5), (1, 1, 1), inflate=inf, rotation=(0, 0, 0), pivot=(x, y, zc))
        toon_metal(r, SILVER)
    lang = wb.cube((x - 0.5, top - 5.0, zc - 0.5), (1, 5, 1), inflate=0.16, rotation=(0, 0, 0), pivot=(x, top - 2.5, zc))
    toon_metal(lang, SILVER_D)
    gem(wb, (x - 0.5, top - 3.3, zc - 1.0), (1, 1, 1), GLOW, inflate=0.22)

    # the blade: from the socket forward and down in a great crescent, thick at the back and tapering to the tip;
    # its inner (cutting) edge toward the haft glows
    cyc, czc = top - 12.5, zc          # centre of the arc: below the top of the haft, on the haft
    a_r, b_r = 17.0, 12.5               # forward radius (z) and vertical radius (y)
    n = 14
    phis = [math.radians(92 - 86 * k / n) for k in range(n + 1)]
    pts = [np.array((x, cyc + b_r * math.sin(a), czc - a_r * math.cos(a))) for a in phis]
    thick = [max(1, int(round(1.2 + 5.6 * math.sin(math.pi * (k + 0.2) / (n + 0.6)) ** 0.9))) for k in range(n + 1)]
    for k in range(n):
        a, b = pts[k], pts[k + 1]
        v = b - a
        ln = float(np.linalg.norm(v))
        b2 = a + v * (1 + 0.35 / ln)
        t = max(thick[k], thick[k + 1])
        c = beam(wb, a, b2, 1, t, inflate=0.0)
        for fc in c.faces:
            with paint(fc) as p:
                p.vgrad(shade(MOON, 1.05), shade(MOON_D, 0.95))
        # which of the two long edges faces the haft depends on the beam: paint the glow on the box's -z face and
        # the strip beside it, the dark spine on +z
        with paint(c.back) as p:       # the +z face: the inner, cutting edge
            p.fill(GLOW).rect(0, 0, 0.4, p.h, GLOW_L)
        with paint(c.front) as p:
            p.fill(shade(MOON_D, 0.8))
        for fc, edge_left in ((c.right, True), (c.left, False)):
            with paint(fc) as p:
                # the strip along the glowing edge
                if edge_left:
                    p.rect(0, 0, 0.9, p.h, GLOW).rect(0, 0, 0.4, p.h, GLOW_L).rect(0.9, 0, 1.2, p.h, GLOW_D)
                else:
                    p.rect(p.w - 0.9, 0, p.w, p.h, GLOW).rect(p.w - 0.4, 0, p.w, p.h, GLOW_L).rect(p.w - 1.2, 0, p.w - 0.9, p.h, GLOW_D)
                p.rect(p.w / 2 - 0.2, 0.3, p.w / 2 + 0.2, p.h - 0.3, shade(MOON, 0.88))
    # a fine ridge along the spine of the blade, and the tip
    tip = beam(wb, pts[-1], pts[-1] + np.array((0, -2.6, -1.6)), 1, 1, inflate=0.05)
    toon(tip, GLOW_L)
    # the blade's root: a thick arm from the socket
    root = beam(wb, np.array((x, top - 4.2, zc - 0.4)), pts[1] + np.array((0, 0, 0.6)), 1, 2, inflate=-0.05)
    toon_metal(root, BLACK_L, WHITE_D)
    # the back spike, a crescent mate to the great blade: a short horn off the back
    back = beam(wb, np.array((x, top - 1.6, zc + 0.4)), np.array((x, top - 3.4, zc + 4.8)), 1, 1, inflate=-0.05)
    toon_metal(back, MOON, WHITE_D)
    topsp = wb.cube((x - 0.5, top, zc - 0.5), (1, 3, 1), inflate=0.0, rotation=(0, 45, 0), pivot=(x, top, zc))
    toon_metal(topsp, MOON, WHITE_D)


def dress(f, L_):
    for c in f.legs_c:
        square(c)
    cuirass(f)
    gorget(f)
    skirts(f)
    shoulders_and_hands(f)
    legs_and_boots(f)
    hair_style(f)
    split_hair(f)
    cape_and_cube(f)
    war_scythe(f)


def build():
    look, _old, bones = npcs.PEOPLE[KEY]
    return npcs.build_person(KEY, look, dress, bones)()
