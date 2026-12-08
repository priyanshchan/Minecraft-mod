"""Two more common (early-game) arms, plain and honest, finely painted (4 texels a unit) and drawn as icons:

  * Apprentice's Oak Staff (staff): a magic-school apprentice's first staff - a straight oak shaft with its grain
    showing, a leather-wrapped hand grip, an iron ferrule at the foot, a carved forked head whose two prongs cradle
    a small rough amethyst (a few facets of it glow faintly) and an indigo cloth ribbon tied below the head.
  * Mercenary's Greatsword (greatsword): the plain two-hander of a sell-sword company - a long broad steel blade,
    nicked and dulled by work, a leather-wrapped ricasso with a pair of parrying lugs above it, a wide straight
    iron cross-guard, a long leather two-hand grip and a pear-shaped iron pommel.

Built in weapons3d's weapon frame (the middle of the grip at the origin, up +Y, the flat of a blade facing +-X,
its width along Z). Nothing here is lit except a few painted facets of the amethyst.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image

from modelkit import shade, mix
from weapons3d import Weapon, GLOW_ALPHA
from icons import sprite16

# ------------------------------------------------------------------ palette
STEEL, STEEL_L, STEEL_M, STEEL_D, STEEL_DD = "#98a3b1", "#e4eaf2", "#b4bec9", "#6a7482", "#4a525f"
IRON, IRON_L, IRON_D, IRON_DD = "#3b3b46", "#60616e", "#26262e", "#17171d"
LEATHER, LEATHER_L, LEATHER_D = "#5f3b1e", "#82552f", "#3a2412"
OAK, OAK_L, OAK_D, OAK_DD = "#a0713f", "#bd8b53", "#74502a", "#4d321a"
AM, AM_L, AM_D, AM_DD, AM_W = "#8c4cc8", "#b684ea", "#5d3190", "#34195a", "#e2c4fc"
ROCK, ROCK_L, ROCK_D = "#6c6068", "#8c7f88", "#463d46"
CLOTH, CLOTH_L, CLOTH_D = "#3d4d96", "#5f72c0", "#262f66"
CORD, CORD_D = "#7b5a34", "#4f3820"
WHITE_L = "#fffdf6"


class Fine(Weapon):
    """A Weapon painted at 4 texels a unit whose single painted texels may glow."""

    def __init__(self, key, kind):
        super().__init__(key, kind, res=4)
        self.glow_texels = []  # (cube, face, x, y)

    def glow_px(self, cube, face, x, y, color):
        if 0 <= x < face.w and 0 <= y < face.h:
            face.px(x, y, color)
            self.glow_texels.append((cube, face, x, y))

    def texture(self):
        img = super().texture()
        a = np.asarray(img).copy()
        k = self.model.res
        for c, f, x, y in self.glow_texels:
            if c.uv is None:
                continue
            X, Y = c.uv[0] * k + f.x + x, c.uv[1] * k + f.y + y
            if a[Y, X, 3]:
                a[Y, X, 3] = GLOW_ALPHA
        return Image.fromarray(a, "RGBA")


# ------------------------------------------------------------------ helpers
def clear(c, faces=None):
    for f in (faces or c.faces):
        f.fill(None)


def post(w, y, h, paint, seed, s=-0.22, a=2, x=0.0, z=0.0):
    """An eight-sided post: two crossed bars and the same two bars turned 45 degrees."""
    out = []
    for k, (sx, sz) in enumerate(((a, a - 1), (a - 1, a))):
        for turned in (False, True):
            c = w.box(x - sx / 2, y, z - sz / 2, sx, h, sz, STEEL, inflate=s,
                      rotation=(0, 45.0, 0) if turned else None, pivot=(x, y + h / 2, z) if turned else None)
            paint(c, seed + 2 * k + turned)
            out.append(c)
    return out


def ring(w, y, paint, seed, s=-0.05, x=0.0, z=0.0):
    c = w.box(x - 1, y, z - 1, 2, 1, 2, STEEL, inflate=s)
    paint(c, seed)
    return c


def _dir_rot(d):
    """The rotation (rx, ry, 0) that turns +Y onto the unit vector d."""
    dx, dy, dz = d
    ax = math.acos(max(-1.0, min(1.0, dy)))
    if ax < 1e-4:
        return None
    return (round(-math.degrees(ax), 3), round(math.degrees(math.atan2(dx, dz)), 3), 0)


def strip(w, p, q, t, inflate, color=STEEL, tz=None):
    """A thin box t across (tz along z if given), laid from p to q."""
    mid = [(p[i] + q[i]) / 2 for i in range(3)]
    d = [q[i] - p[i] for i in range(3)]
    length = math.sqrt(sum(v * v for v in d))
    n = max(1, math.ceil(length + 0.2 - 2 * inflate - 1e-6))
    rot = _dir_rot([v / length for v in d])
    tz = t if tz is None else tz
    return w.box(mid[0] - t / 2, mid[1] - n / 2, mid[2] - tz / 2, t, n, tz, color, inflate=inflate,
                 rotation=rot, pivot=tuple(mid) if rot else None)


def scuffs(face, rnd, count, light, dark, rows=None, cols=None):
    """Short faint scratches across a face."""
    for _ in range(count):
        x = rnd.randrange(*(cols or (0, face.w)))
        y = rnd.randrange(*(rows or (0, face.h)))
        dx = rnd.choice((-1, 1))
        col = light if rnd.random() < 0.6 else dark
        for i in range(rnd.randint(2, 5)):
            px, py = x + i * dx, y + i // 2
            if 0 <= px < face.w and 0 <= py < face.h and face.get(px, py)[3]:
                face.px(px, py, mix(face.get(px, py), col, 0.6))


def paint_iron(c, seed, bevel=True):
    """Dark forged iron: a lit upper edge, hammered grain, a few paler scuffs where it was knocked."""
    rnd = random.Random(seed)
    for f in c.sides:
        f.fill(IRON)
        f.noise(7, seed + f.w)
        if bevel and f.w >= 3 and f.h >= 3:
            f.hline(0, IRON_L)
            f.hline(f.h - 1, IRON_D)
            f.vline(0, shade(IRON_L, 0.85))
            f.vline(f.w - 1, IRON_D)
        for _ in range(max(1, f.w * f.h // 22)):
            f.px(rnd.randrange(f.w), rnd.randrange(f.h), IRON_L if rnd.random() < 0.6 else IRON_DD)
    c.top.fill(IRON_L)
    c.bottom.fill(IRON_D)


def paint_leather(c, seed):
    """A strip of leather wound round: slanting bands with a dark seam, the edges worn pale."""
    rnd = random.Random(seed)
    for k, f in enumerate(c.sides):
        W, H = f.w, f.h
        for ty in range(H):
            for tx in range(W):
                p = (tx + ty + (k % 2) * 3) % 8
                col = LEATHER_D if p in (0, 1) else LEATHER if p in (2, 3, 4) else LEATHER_L if p == 5 else mix(LEATHER, LEATHER_L, 0.4)
                f.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.05, 0.05)))
        for _ in range(H // 3):
            f.px(rnd.randrange(W), rnd.randrange(H), mix(LEATHER_L, "#b08a5c", 0.5))
    c.top.fill(LEATHER_D)
    c.bottom.fill(LEATHER_D)


def paint_cord(c, seed):
    for f in c.faces:
        f.fill(CORD)
        f.noise(8, seed)
    for f in c.sides:
        f.hline(1, CORD_D)
        f.hline(2, CORD_D)


def paint_pommel(c, seed):
    """Round iron: light rolling across from the left, a polished spot, a few knocks."""
    rnd = random.Random(seed)
    for f in c.sides:
        W, H = f.w, f.h
        for ty in range(H):
            t = ty / max(1, H - 1)  # lit from above, rolling off into shadow below
            v = 1.3 - 0.7 * t
            for tx in range(W):
                f.px(tx, ty, shade(IRON_L if t < 0.55 else IRON, v * (1 + rnd.uniform(-0.05, 0.05))))
        f.hline(0, shade(IRON_L, 1.25))
        f.hline(H - 1, IRON_DD)
        f.px(rnd.randrange(W), rnd.randrange(1, H - 1), IRON_DD)
        if seed % 2 == 0 and H > 3:  # a polished spot
            f.px(1, 2, WHITE_L)
    c.top.fill(IRON_L)
    c.bottom.fill(IRON_D)


# ------------------------------------------------------------------ the oak
def paint_oak(c, seed, carve=None):
    """Oak: long wavy grain lines with cathedral swirls, pores and a knot; the end grain darker."""
    rnd = random.Random(seed)
    for k, f in enumerate(c.sides):
        W, H = f.w, f.h
        ph, ph2 = rnd.uniform(0, 6), rnd.uniform(0, 6)
        for ty in range(H):
            for tx in range(W):
                g = math.sin((tx + 1.5 * math.sin(ty * 0.085 + ph) + 0.6 * math.sin(ty * 0.31 + k)) * 1.9 + ph2)
                if g > 0.72:
                    col = OAK_D
                elif g < -0.8:
                    col = OAK_L
                else:
                    col = mix(OAK, OAK_L, 0.35) if g < -0.2 else OAK
                f.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.04, 0.04)))
        for _ in range(max(2, W * H // 70)):  # pores: short dark flecks along the grain
            tx, ty = rnd.randrange(W), rnd.randrange(H)
            for i in range(rnd.randint(1, 4)):
                f.px(tx, ty + i, OAK_DD if rnd.random() < 0.7 else OAK_D)
        if H >= 40 and rnd.random() < 0.8 and W >= 4:  # a knot, ringed by swirling grain
            kx, ky = rnd.randrange(1, W - 2), rnd.randrange(10, H - 10)
            for dx, dy, col in ((0, 0, OAK_DD), (1, 0, OAK_DD), (0, 1, OAK_D), (1, 1, OAK_DD), (-1, 0, OAK_D), (2, 0, OAK_D),
                                (0, -1, OAK_D), (1, -1, OAK_D), (0, 2, OAK_D), (1, 2, OAK_D), (2, 1, OAK_D), (-1, 1, OAK_D)):
                f.px(kx + dx, ky + dy, col)
            f.px(kx - 1, ky - 1, OAK_L)
            f.px(kx + 2, ky + 2, OAK_L)
        f.vline(0, shade(OAK_L, 1.05)) if W >= 3 else None  # a lit edge and a shaded one
        f.vline(W - 1, OAK_D) if W >= 3 else None
    c.top.fill(OAK_D)
    c.bottom.fill(OAK_DD)
    for f in (c.top, c.bottom):  # end grain: rings
        for ty in range(f.h):
            for tx in range(f.w):
                d = math.hypot(tx - f.w / 2 + 0.5, ty - f.h / 2 + 0.5)
                if int(d * 1.4) % 2:
                    f.px(tx, ty, OAK_DD if f is c.bottom else OAK)


# ------------------------------------------------------------------ the apprentice's staff
def paint_crystal(w, c, seed, bright=1.0):
    """Rough amethyst: vertical facets, a pale rim, a darker foot, a few lit facets."""
    rnd = random.Random(seed)
    for k, f in enumerate(c.sides):
        W, H = f.w, f.h
        cut = rnd.randrange(1, max(2, W - 1))  # a facet edge somewhere across the face
        for ty in range(H):
            t = ty / max(1, H - 1)
            for tx in range(W):
                base = AM_L if (tx < cut) == (k % 2 == 0) else AM
                if t > 0.7:
                    base = mix(base, AM_D, (t - 0.7) * 2.2)
                f.px(tx, ty, shade(base, 1.0 + rnd.uniform(-0.05, 0.05)))
        f.vline(cut, AM_L, 0, max(1, H - 1))  # the ridge between facets
        f.hline(H - 1, AM_DD)
        for _ in range(max(1, W * H // 14)):  # the faint glow: bright texels along the ridge and a few scattered
            tx = cut + rnd.choice((-1, 0, 0, 1)) if rnd.random() < 0.7 else rnd.randrange(W)
            w.glow_px(c, f, tx, rnd.randrange(H - 1), AM_W if rnd.random() < 0.4 else AM_L)
    c.top.fill(AM_W)
    for tx in range(c.top.w):
        for ty in range(c.top.h):
            w.glow_px(c, c.top, tx, ty, AM_L if (tx + ty) % 2 else AM_W)
    c.bottom.fill(AM_DD)


def paint_rock(c, seed):
    rnd = random.Random(seed)
    for f in c.faces:
        f.fill(ROCK)
        f.noise(10, seed + f.w)
        for _ in range(max(2, f.w * f.h // 5)):
            f.px(rnd.randrange(f.w), rnd.randrange(f.h), ROCK_L if rnd.random() < 0.5 else ROCK_D)
        if f.w > 2:
            f.hline(0, ROCK_L)
            f.hline(f.h - 1, ROCK_D)
    c.top.fill(ROCK_L)
    c.top.noise(10, seed)


def paint_cloth_tail(face, t0, t1, tail, seed):
    """A ribbon length (t0..t1 down the whole tail): a woven look, a pale hem, a dark fold, narrowing and
    ending in a swallow-tail notch."""
    W, H = face.w, face.h
    rnd = random.Random(seed)
    mid = (W - 1) / 2
    for ty in range(H):
        t = t0 + (t1 - t0) * ty / max(1, H - 1)
        half = (W / 2) * (1.0 - 0.28 * t)
        notch = max(0.0, (t - 0.82) / 0.18) * half * 1.1 if tail else 0.0
        for tx in range(W):
            off = abs(tx - mid)
            if off > half or (notch and off < notch):
                face.px(tx, ty, None)
                continue
            col = CLOTH
            if off > half - 1:
                col = CLOTH_L
            elif abs(tx - mid) < 0.8:
                col = CLOTH_D
            elif off > half - 2.3:
                col = mix(CLOTH, CLOTH_L, 0.4)
            face.px(tx, ty, shade(col, (0.95 if (tx + ty) % 2 else 1.0) * (1 + rnd.uniform(-0.03, 0.03))))


def apprentice_staff():
    w = Fine("apprentice_staff", "staff")
    SH0, SHT = -11.0, 14.0  # the shaft runs from y -11 to 14

    # ---- the oak shaft, eight-sided, with two real knots standing proud
    post(w, SH0, int(SHT - SH0), paint_oak, 201, s=-0.1)
    for (y, side, seed) in ((6.0, 1, 3), (-7.2, -1, 4)):
        kn = w.box(-0.5 + (0.75 * side), y, -0.5, 1, 1, 1, OAK, inflate=-0.25)
        for f in kn.faces:
            f.fill(OAK_D)
            f.noise(8, seed)
            f.px(f.w // 2, f.h // 2, OAK_DD)
        kn.top.fill(OAK_L)

    # ---- a hand-grip of leather bound round the shaft where it is held
    post(w, -4.0, 5, paint_leather, 210, s=-0.0)
    for y, seed in ((-4.1, 215), (0.2, 216)):
        ring(w, y, paint_iron, seed, -0.12)  # thin iron binding bands at each end of the grip

    # ---- the iron ferrule: a tube with rolled lips and a short spike
    post(w, SH0 - 0.5, 3, paint_iron, 220, s=0.0)
    ring(w, SH0 + 2.2, paint_iron, 224, 0.05)
    ring(w, SH0 - 0.6, paint_iron, 225, -0.08)
    spike = w.box(-0.5, SH0 - 1.9, -0.5, 1, 1, 1, IRON, inflate=-0.1)
    paint_iron(spike, 226, bevel=False)

    # ---- the carved head: a swelling neck with ring-carvings, then a cup that the prongs rise from
    post(w, SHT, 3, paint_oak, 230, s=0.18)
    for y, seed in ((SHT - 0.3, 231), (SHT + 2.6, 232)):  # carved collar rings
        r = ring(w, y, paint_oak, seed, 0.12)
        for f in r.sides:
            f.hline(0, OAK_L)
            f.hline(f.h - 1, OAK_DD)
    cup = w.box(-1, SHT + 3.3, -1.5, 2, 1, 3, OAK, inflate=-0.05)
    paint_oak(cup, 233)
    # a rough chunk of amethyst matrix the crystal grows from
    rock = w.box(-1, SHT + 4.2, -1, 2, 1, 2, ROCK, inflate=-0.08)
    paint_rock(rock, 234)

    # ---- the two prongs: each curves out of the cup, rises and leans back in towards the crystal
    base_y = SHT + 3.6
    for sgn in (-1, 1):
        pts = [(0.7, base_y), (1.95, base_y + 2.0), (2.25, base_y + 4.4), (1.65, base_y + 6.2)]
        for i in range(len(pts) - 1):
            p = (0, pts[i][1], sgn * pts[i][0])
            q = (0, pts[i + 1][1], sgn * pts[i + 1][0])
            s = strip(w, p, q, 1, (0.3, 0.2, 0.08)[i])
            paint_oak(s, 240 + i + 5 * (sgn > 0))
        tip = strip(w, (0, base_y + 6.1, sgn * 1.7), (0, base_y + 6.9, sgn * 1.25), 1, -0.3)
        paint_oak(tip, 250 + (sgn > 0))
        for f in tip.sides:
            f.hline(0, OAK_L)

    # ---- the crystal: a fat main shard under a spire, three leaning shards and a chip, all rough-cut
    cy = base_y + 1.4
    core = w.box(-1, cy, -1, 2, 3, 2, AM, inflate=-0.12, rotation=(0, 30, 0), pivot=(0, cy + 1.5, 0))
    paint_crystal(w, core, 261)
    spire = w.box(-0.5, cy + 2.8, -0.5, 1, 2, 1, AM, inflate=-0.1, rotation=(0, 30, 5), pivot=(0, cy + 2.8, 0))
    paint_crystal(w, spire, 262)
    tipc = w.box(-0.5, cy + 4.5, -0.5, 1, 1, 1, AM, inflate=-0.32, rotation=(0, 30, 5), pivot=(0, cy + 2.8, 0))
    paint_crystal(w, tipc, 266)
    sh1 = w.box(-0.5, cy + 0.2, -1.5, 1, 3, 1, AM, inflate=-0.12, rotation=(-24, 0, 0), pivot=(0, cy + 0.2, -1.0))
    paint_crystal(w, sh1, 263)
    sh2 = w.box(-0.5, cy + 0.3, 0.5, 1, 2, 1, AM, inflate=-0.12, rotation=(28, 15, 0), pivot=(0, cy + 0.3, 1.0))
    paint_crystal(w, sh2, 264)
    chip = w.box(0.1, cy + 0.2, -0.4, 1, 2, 1, AM, inflate=-0.18, rotation=(0, 0, -26), pivot=(0.6, cy + 0.2, 0))
    paint_crystal(w, chip, 265)
    w.tip = (0.0, cy + 5.0, 0.0)

    # ---- the ribbon: a knot tied below the head and two cloth tails drifting down
    kn = ring(w, SHT - 1.9, paint_cord, 9, 0.1)
    for f in kn.sides:
        f.fill(CLOTH)
        f.noise(5, 3)
        f.hline(0, CLOTH_L)
        f.hline(f.h - 1, CLOTH_D)
    for i, (zc, yaw, roll, segs) in enumerate(((0.95, 12, 10, 2), (-0.95, -14, 16, 3))):
        pos = [0.0, SHT - 1.6, zc]
        L = 3.2
        for sgi in range(segs):
            r = math.radians(roll + 7 * sgi)
            yw = math.radians(yaw * (1 if sgi == 0 else -0.6))
            d = (-math.sin(r) * math.cos(yw), -math.cos(r), math.sin(yw))
            c = [pos[k] + d[k] * L / 2 for k in range(3)]
            seg = w.box(c[0] - 0.5, c[1] - 2, c[2] - 1.5, 1, 4, 3, CLOTH, inflate=-0.4,
                        rotation=(0, round(yaw * (1 if sgi == 0 else -0.6), 2), roll + 7 * sgi), pivot=tuple(c))
            clear(seg, [seg.front, seg.back, seg.top, seg.bottom])
            t0, t1 = sgi / segs, (sgi + 1) / segs
            paint_cloth_tail(seg.right, t0, t1, sgi == segs - 1, 270 + 2 * sgi + 10 * i)
            paint_cloth_tail(seg.left, t0, t1, sgi == segs - 1, 271 + 2 * sgi + 10 * i)
            pos = [pos[k] + d[k] * (L - 0.15) for k in range(3)]
    return w


# ------------------------------------------------------------------ the greatsword
def paint_flat(face, outer_left, seed, notches=(), dull=()):
    """One flat of a broad blade flank (8 texels wide): a bright cutting edge, a ground bevel, plain worn steel,
    a dark shoulder where it falls to the fuller. `dull` patches have lost their polish; `notches` are nicks."""
    W, H = face.w, face.h
    rnd = random.Random(seed)
    cols = [STEEL_L, STEEL_M, STEEL, STEEL, STEEL, mix(STEEL, STEEL_D, 0.35), STEEL_D, STEEL_D]
    for ty in range(H):
        for tx in range(W):
            d = tx if outer_left else W - 1 - tx
            col = cols[min(d, len(cols) - 1)]
            f = 1.0 + rnd.uniform(-0.035, 0.035)
            for (y0, y1) in dull:
                if y0 <= ty < y1 and 1 <= d <= 5:
                    col = mix(col, STEEL_D, 0.28 if rnd.random() < 0.8 else 0.12)
            face.px(tx, ty, shade(col, f))
    for _ in range(H // 5):  # grinding streaks along the blade
        tx, ty = rnd.randrange(W), rnd.randrange(max(1, H - 8))
        if (tx if outer_left else W - 1 - tx) in (1, 2, 3, 4):
            for i in range(rnd.randint(3, 9)):
                face.px(tx, ty + i, shade(face.get(tx, ty + i), 1.08 if rnd.random() < 0.5 else 0.92))
    scuffs(face, rnd, max(2, H // 14), STEEL_L, STEEL_DD, cols=(1, W - 1))
    for ny in notches:  # a nick bitten out of the cutting edge
        for i, depth in enumerate((1, 2, 3, 2, 1)):
            for k in range(depth):
                face.px(k if outer_left else W - 1 - k, ny + i, None)
        for i in (-1, 5):
            face.px(2 if outer_left else W - 3, ny + i + (1 if i < 0 else -1), STEEL_L)  # the burr catches the light


def paint_fuller(face, seed, mirror):
    """The fuller: a groove, dark in one wall and catching the light along the other."""
    W, H = face.w, face.h
    rnd = random.Random(seed)
    for ty in range(H):
        for tx in range(W):
            u = (W - 1 - tx) if mirror else tx  # 0 at the dark wall
            col = STEEL_DD if u < 1 else STEEL_D if u < 3 else mix(STEEL_D, STEEL, 0.5) if u < W - 2 else STEEL_M
            face.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.03, 0.03)))
    for _ in range(2):
        tx, ty = rnd.randrange(2, max(3, W - 2)), rnd.randrange(max(1, H - 8))
        for i in range(rnd.randint(3, 6)):
            face.px(tx, ty + i, STEEL_L if i % 2 == 0 else STEEL_M)


def greatsword_blade(w):
    Y0, RIC, BODY, FUL, TIP = 5.0, 3, 13, 9, 7
    yb = Y0 + RIC                 # where the broad blade begins
    ytop = yb + BODY + TIP

    # ---- the ricasso: the blunt stretch above the guard, wrapped in leather, bound with cord top and bottom
    r = w.box(-0.5, Y0, -1.5, 1, RIC, 3, LEATHER, inflate=0.1)
    paint_leather(r, 301)
    for k, y in enumerate((Y0 + 0.0, Y0 + RIC - 1.0)):
        b = w.box(-0.5, y, -1.5, 1, 1, 3, CORD, inflate=0.16)
        paint_cord(b, 302 + k)

    # ---- parrying lugs where the ricasso meets the edge: a short iron hook each side, tips turned to the guard
    for sgn in (-1, 1):
        piv = (0, yb - 0.7, 1.4 * sgn)
        lug = w.box(-0.5, yb - 1.4, (1.4 if sgn > 0 else -3.4), 1, 1, 2, IRON, inflate=0.0,
                    rotation=(14 * sgn, 0, 0), pivot=piv)
        paint_iron(lug, 310 + sgn)
        hook = w.box(-0.5, yb - 2.1, (3.0 if sgn > 0 else -4.0), 1, 1, 1, IRON, inflate=-0.05,
                     rotation=(40 * sgn, 0, 0), pivot=(0, yb - 1.0, 3.2 * sgn))
        paint_iron(hook, 314 + sgn)

    # ---- the body: two broad flanks and a recessed fuller between them, a plain rib above the fuller
    left = w.box(-0.5, yb, -2.5, 1, BODY, 2, STEEL, inflate=-0.05)
    right = w.box(-0.5, yb, 0.5, 1, BODY, 2, STEEL, inflate=-0.05)
    fuller = w.box(-0.5, yb, -1, 1, FUL, 2, STEEL, inflate=-0.3)
    rib = w.box(-0.5, yb + FUL, -0.5, 1, BODY - FUL, 1, STEEL, inflate=0.05)
    nicks = {"left": (26, 7), "right": (38, 5)}  # texel rows from the top of each flank
    dull = {"left": ((4, 18), (30, 44)), "right": ((8, 22), (28, 40))}
    # a face's texel 0 sits at +z on the -x face (right) and at -z on the +x face (left)
    paint_flat(left.left, True, 351, [nicks["left"][0]], dull["left"])
    paint_flat(left.right, False, 352, [nicks["left"][0]], dull["left"])
    paint_flat(right.left, False, 353, [nicks["right"][0]], dull["right"])
    paint_flat(right.right, True, 354, [nicks["right"][0]], dull["right"])
    for flank, edge_face, ny in ((left, left.front, nicks["left"][0]), (right, right.back, nicks["right"][0])):
        for f in (flank.front, flank.back):
            f.fill(STEEL_M)
            f.noise(4, 5 + ny)
            f.vline(1, STEEL_L)
        flank.top.fill(STEEL_M)
        flank.bottom.fill(STEEL_D)
        for i, depth in enumerate((1, 2, 3, 2, 1)):  # the nick seen end-on
            edge_face.hline(ny + i, None)
        edge_face.hline(ny - 1, STEEL_DD)
        edge_face.hline(ny + 5, STEEL_D)
    paint_fuller(fuller.right, 360, False)
    paint_fuller(fuller.left, 361, True)
    for f in (fuller.front, fuller.back, fuller.top, fuller.bottom):
        f.fill(STEEL_D)
    for f in rib.sides:  # the central rib: lit half, shaded half
        f.fill(STEEL_M)
        f.vline(0, STEEL_L)
        f.vline(f.w - 1, STEEL_D)
        f.noise(4, 7)
    rib.top.fill(STEEL_M)
    rib.bottom.fill(STEEL_D)
    for i, f in enumerate((fuller.left, fuller.right)):
        scuffs(f, random.Random(370 + i), 2, STEEL_L, STEEL_DD)

    # ---- the point: one plate cut to a taper, a diamond rib up it, bevel strips down both edges
    ty0 = yb + BODY
    tip = w.box(-0.5, ty0, -2.5, 1, TIP, 5, STEEL, inflate=-0.05)
    clear(tip, [tip.front, tip.back, tip.top, tip.bottom])
    for i, f in enumerate((tip.right, tip.left)):
        W, H = f.w, f.h
        rnd = random.Random(380 + i)
        for ty in range(H):
            u = (ty + 1) / H
            hw = (W / 2) * u ** 0.9 - 0.2
            for tx in range(W):
                dist = abs(tx + 0.5 - W / 2)
                e = hw - dist
                if e <= 0:
                    f.px(tx, ty, None)
                    continue
                col = STEEL_L if e < 1 else STEEL_M if e < 2.2 else STEEL
                if dist < 1.0:
                    col = shade(STEEL, 1.12 if (tx < W / 2) == (i == 0) else 0.82)
                elif (tx + 0.5 < W / 2) == (i == 0):
                    col = shade(col, 1.08)
                else:
                    col = shade(col, 0.9)
                f.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.03, 0.03)))
    trib = w.box(-0.5, ty0 + 0.2, -0.5, 1, TIP - 2, 1, STEEL, inflate=-0.2, rotation=(0, 45, 0), pivot=(0, ty0 + 2.8, 0))
    for f in trib.sides:
        f.fill(STEEL_M)
        f.vline(0, STEEL_L)
        f.vline(f.w - 1, STEEL_D)
    trib.top.fill(STEEL_L)
    for sgn in (-1, 1):
        e = strip(w, (0, ty0 + 0.05, sgn * 2.36), (0, ytop - 0.3, 0.0), 1, -0.34)
        for f in e.sides:
            for x, col in enumerate((STEEL_D, STEEL, STEEL_M, STEEL)):
                f.vline(x, col)
        e.top.fill(STEEL_M)
        e.bottom.fill(STEEL)
    # a couple of white glints near the point, a nick above the lugs (painted, not lit)
    tip.right.px(tip.right.w // 2 - 3, tip.right.h - 9, WHITE_L)
    tip.right.px(tip.right.w // 2 - 3, tip.right.h - 8, WHITE_L)
    w.tip = (0.0, ytop, 0.0)


def mercenary_greatsword():
    w = Fine("mercenary_greatsword", "greatsword")

    # ---- the pear-shaped iron pommel: a button, a heavy bulb, a narrowing shoulder, a neck ring
    btn = w.box(-0.5, -9.0, -0.5, 1, 1, 1, IRON, inflate=0.05)
    paint_pommel(btn, 400)
    post(w, -8.4, 3, paint_pommel, 401, s=-0.1, a=3)
    post(w, -5.4, 1, paint_pommel, 405, s=0.0, a=2)
    ring(w, -4.7, paint_iron, 409, -0.1)

    # ---- the long two-hand grip: an eight-sided post wound with leather, an iron ferrule at the guard end
    post(w, -4.0, 7, paint_leather, 411, s=0.0)
    ring(w, 2.1, paint_iron, 415, -0.08)
    for y in (-2.2, -0.2):  # two raised turns of thong
        t = ring(w, y, paint_leather, 416, -0.14)
        for f in t.sides:
            f.fill(LEATHER_D)
            f.noise(5, 4)
            f.hline(0, LEATHER)
        t.top.fill(LEATHER)

    # ---- the cross-guard: a wide straight bar of dark iron with a stout hub and squared, swelling ends
    hub = w.box(-1, 3.0, -2, 2, 1, 4, IRON, inflate=0.08)
    paint_iron(hub, 421)
    for sgn in (-1, 1):
        zin = 1.9 if sgn > 0 else -4.9
        arm = w.box(-0.5, 3.0, zin, 1, 1, 3, IRON, inflate=0.1)
        paint_iron(arm, 422 + sgn)
        cap = w.box(-0.5, 3.0, 4.6 * sgn - 0.5, 1, 1, 1, IRON, inflate=0.3)
        paint_iron(cap, 425 + sgn)
        for f in hub.sides:
            f.px(1 if sgn > 0 else f.w - 2, 2, IRON_L)  # rivets
    collar = w.box(-1, 4.0, -2, 2, 1, 4, IRON, inflate=-0.12)  # the block the blade is set into
    paint_iron(collar, 428)
    for x in (-1.05, 1.05):  # rivet heads through the hub
        rv = w.box(x - 0.5, 3.1, -0.5, 1, 1, 1, IRON_L, inflate=-0.35)
        for f in rv.faces:
            f.fill(IRON_L)
            f.px(0, 0, STEEL_L)

    greatsword_blade(w)
    return w


# ------------------------------------------------------------------ icons
def staff_icon():
    """An oak staff, iron-shod, with an indigo ribbon and a forked head cradling an amethyst."""
    pal = {"o": "#bd8b53", "O": "#8a5f33", "d": "#4d321a", "i": "#60616e", "I": "#26262e",
           "p": "#d6aaf6", "P": "#9c5fd6", "q": "#6a3a9f", "w": "#f1dcff",
           "b": "#5f72c0", "B": "#3d4d96", "L": "#82552f", "l": "#bd8b53"}
    rows = [
        "...........d....",
        "..........dPwd..",
        ".........dPpPqd.",
        ".........dpPqPd.",
        "........oddPqd..",
        ".......oOOddo...",
        "......oObBo.....",
        ".....oObBb......",
        "....oOLb........",
        "...oOLl.........",
        "..oOl...........",
        ".iOo............",
        "iIo.............",
        "II..............",
        "................",
        "................",
    ]
    return sprite16(rows, pal)


def greatsword_icon():
    """A broad nicked steel greatsword: a wide dark cross-guard, a leather grip, a pear-shaped pommel."""
    from icons import Sprite
    s = Sprite()
    edge, mid, body, dark, fuller = "#f1f5fa", "#c8d0da", "#98a3b1", "#6a7482", "#7d8898"
    for i in range(11):  # the blade, rising up and to the right, three wide
        x, y = 5 + i, 10 - i
        s.px(x, y, edge).px(x + 1, y, fuller if 1 <= i <= 7 else body).px(x + 2, y, dark if i < 10 else None)
        if i < 10:
            s.px(x + 1, y + 1, mid if i > 6 else body).px(x + 2, y + 1, dark)
    s.px(15, 0, edge).px(14, 0, None)
    s.px(10, 5, None).px(9, 6, None)  # a nick bitten out of the edge
    s.px(11, 4, mid)
    for k in range(-3, 4):  # the wide cross-guard, running up-left to down-right
        x, y = 5 + k, 10 + k
        s.px(x, y, "#4a4a58" if k % 2 else "#3b3b46").px(x + 1, y, "#26262e")
        s.px(x, y - 1, "#60616e") if k in (-2, 0, 2) else None
    s.px(2, 7, "#80818e").px(8, 13, "#26262e").px(9, 13, "#17171d")
    for i, (x, y, c) in enumerate(((4, 11, "#82552f"), (3, 12, "#3a2412"), (3, 11, "#3a2412"), (2, 12, "#82552f"),
                                   (2, 13, "#3a2412"), (1, 13, "#82552f"), (1, 14, "#3a2412"))):
        s.px(x, y, c)
    s.px(0, 14, "#60616e").px(0, 15, "#26262e").px(1, 15, "#3b3b46").px(1, 14, "#80818e")
    return s.outline(0.35).img


WEAPONS = {"apprentice_staff": apprentice_staff, "mercenary_greatsword": mercenary_greatsword}
ICONS = {"apprentice_staff": staff_icon, "mercenary_greatsword": greatsword_icon}
