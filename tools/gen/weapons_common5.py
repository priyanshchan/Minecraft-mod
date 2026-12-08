"""Two more common (early-game) arms, plain and honest, finely painted (4 texels a unit) and drawn as icons:

  * Drover's Leather Whip (whip): a cattle drover's bullwhip - a stiff oak handle with a leather-wrapped grip,
    a brass end cap and collar, then a braided leather thong that tapers as it curls away (laid out as aura_whip
    lays out its lash) and ends in a frayed popper.
  * Militia Falchion (blade): the broad single-edged falchion of the town militia - a blade that swells toward a
    clipped point, nicked and dulled, a plain iron cross-guard bent slightly forward, a cord-bound wooden grip and
    a flat iron disc pommel.

Built in weapons3d's weapon frame (the middle of the grip at the origin, up +Y, the flat of a blade facing +-X,
its width along Z). Nothing here glows.
"""
from __future__ import annotations

import math
import random

from modelkit import shade, mix
from weapons3d import Weapon
from icons import sprite16

STEEL, STEEL_L, STEEL_M, STEEL_D, STEEL_DD = "#98a3b1", "#e4eaf2", "#b4bec9", "#6a7482", "#4a525f"
IRON, IRON_L, IRON_D, IRON_DD = "#3b3b46", "#60616e", "#26262e", "#17171d"
LEATHER, LEATHER_L, LEATHER_D = "#5f3b1e", "#82552f", "#3a2412"
OAK, OAK_L, OAK_D, OAK_DD = "#a0713f", "#bd8b53", "#74502a", "#4d321a"
BRASS, BRASS_L, BRASS_D, BRASS_DD = "#b8893a", "#e6c068", "#7a5622", "#4a3314"
CORD, CORD_D = "#7b5a34", "#4f3820"
WHITE_L = "#fffdf6"
STEEL_ = STEEL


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




def paint_brass(c, seed):
    """Brass: a warm body, a polished upper edge, dark pits, a green-brown shade underneath."""
    rnd = random.Random(seed)
    for f in c.sides:
        f.fill(BRASS)
        f.noise(7, seed + f.w)
        if f.h >= 2:
            f.hline(0, BRASS_L)
            f.hline(f.h - 1, BRASS_D)
        for _ in range(max(1, f.w * f.h // 12)):
            f.px(rnd.randrange(f.w), rnd.randrange(f.h), BRASS_L if rnd.random() < 0.5 else BRASS_D)
    c.top.fill(BRASS_L)
    c.bottom.fill(BRASS_D)


# ------------------------------------------------------------------ the whip
def paint_braid(c, seed, t):
    """A braided leather thong: slanting plaits, darker and thinner towards the tip (t 0..1 along it)."""
    rnd = random.Random(seed)
    for k, f in enumerate(c.sides):
        for ty in range(f.h):
            for tx in range(f.w):
                p = (tx * 2 + ty + k) % 4
                col = LEATHER_L if p == 0 else LEATHER if p in (1, 2) else LEATHER_D
                col = mix(col, LEATHER_D, 0.25 * t)
                f.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.05, 0.05)))
    c.top.fill(LEATHER_D)
    c.bottom.fill(LEATHER_D)


def paint_fray(c, seed):
    rnd = random.Random(seed)
    for f in c.faces:
        f.fill(mix(LEATHER_L, "#cfb48a", 0.5))
        f.noise(10, seed)
        for ty in range(f.h):
            if ty % 3 == 1:
                for tx in range(f.w):
                    f.px(tx, ty, shade(f.get(tx, ty), 0.8))


def drover_whip():
    w = Weapon("drover_whip", "whip", res=4)

    # ---- the brass end cap and a swivel ring, the oak butt of the handle
    cap = w.box(-1, -4.6, -1, 2, 1, 2, BRASS, inflate=0.12)
    paint_brass(cap, 501)
    btn = w.box(-0.5, -5.45, -0.5, 1, 1, 1, BRASS, inflate=-0.05)
    paint_brass(btn, 502)
    # a wrist loop of plaited leather hanging from the cap
    pts = [(-0.0, -5.6, 0.0), (0.0, -7.4, -1.0), (0.0, -9.4, -1.0), (0.0, -10.6, 0.5), (0.0, -9.4, 1.9), (0.0, -7.2, 1.5)]
    for i in range(len(pts) - 1):
        s = strip(w, pts[i], pts[i + 1], 1, -0.35)
        paint_leather(s, 510 + i)
    post(w, -3.6, 2, paint_oak, 520, s=0.0)  # the butt of the oak handle, a hair wider than the grip

    # ---- the leather-wrapped grip: an eight-sided post with raised turns of thong
    post(w, -1.8, 5, paint_leather, 530, s=0.1)
    for y in (-1.2, 0.4, 2.0):
        t = ring(w, y, paint_leather, 535, -0.02)
        for f in t.sides:
            f.fill(LEATHER_D)
            f.noise(5, 4)
            f.hline(0, LEATHER)
        t.top.fill(LEATHER)

    # ---- the brass collar over the top of the grip, then the stiff oak neck the thong is tied to
    col = w.box(-1, 3.2, -1, 2, 1, 2, BRASS, inflate=0.18)
    paint_brass(col, 540)
    post(w, 4.1, 2, paint_oak, 545, s=-0.08)
    knot = w.box(-1, 6.0, -1, 2, 1, 2, LEATHER, inflate=-0.12)  # the knot the thong springs from
    paint_leather(knot, 550)
    for f in knot.sides:
        f.hline(0, LEATHER_D)
        f.hline(f.h - 1, LEATHER_D)

    # ---- the thong: aura_whip's lash, curling down and back, tapering as it goes
    N, L = 12, 1.75
    angle, y, z = 0.0, 6.5, 0.0
    P = [(0.0, y, z)]
    for i in range(N):
        angle += 13.3
        y += L * math.cos(math.radians(angle))
        z -= L * math.sin(math.radians(angle)) * 0.6
        P.append((0.0, y, z))
    for i in range(N):
        t = i / (N - 1)
        s = strip(w, P[i], P[i + 1], 1, 0.22 - 0.55 * t)
        paint_braid(s, 560 + i, t)
    # a small knot of waxed thread where the thong narrows
    kn = w.box(P[7][0] - 1, P[7][1] - 0.5, P[7][2] - 1, 2, 1, 2, CORD, inflate=-0.55,
               rotation=(-(7 * 13.3) * 0.62, 0, 0), pivot=P[7])
    paint_leather(kn, 580)

    # ---- the popper: a short frayed tail of three loose strands
    ex = P[-1]
    for k, (dy, dz, tilt) in enumerate(((1.4, -0.35, 0), (1.1, 0.55, 28), (0.9, -1.1, -34))):
        q = (0.0, ex[1] + dy * 1.0, ex[2] + dz)
        # lay the strand slightly differently each time
        sg = strip(w, ex, (0.0, ex[1] + dy * 1.7, ex[2] + dz * 2.0 - 0.2 * k), 1, -0.3 - 0.05 * k)
        paint_fray(sg, 590 + k)
    w.tip = (0.0, ex[1] + 2.2, ex[2] - 0.6)
    return w


# ------------------------------------------------------------------ the falchion
ZE, ZS = -3.0, 1.5      # the plate runs from z -3.5 to 1.5 (box depth 5); the spine is straight at z 1.5
Y0, YT = 4.0, 20.0


def edge_z(y):
    """The cutting edge: a straight ricasso, swelling out to the belly, then sweeping in to the point."""
    if y < 6.0:
        return -1.5
    if y < 14.0:
        u = (y - 6.0) / 8.0
        return -1.5 - 1.8 * math.sin(u * math.pi / 2)
    u = (y - 14.0) / (YT - 14.0)
    return -3.3 + 3.0 * (u ** 1.8)


def spine_z(y):
    """The back of the blade: straight, then the clipped point falls off it."""
    if y < 16.6:
        return ZS
    u = (y - 16.6) / (YT - 16.6)
    return ZS - 1.9 * (u ** 1.3)


def inside(y, z):
    if y > YT or y < Y0:
        return False
    return edge_z(y) < z < spine_z(y) and z < spine_z(y) and (z - edge_z(y)) > 0.02


NICKS = ((10.4, 0.55), (13.6, 0.7))   # (y, depth) on the edge
DULL = ((7.0, 12.0),)


def blade_face(f, side, seed):
    """Paint one flat of the plate by its silhouette: edge bevel, flat, fuller groove, dull patches, nicks."""
    W, H = f.w, f.h
    rnd = random.Random(seed)
    zlo = -3.5
    for ty in range(H):
        y = YT - (ty + 0.5) / 4.0
        for tx in range(W):
            # texel 0 sits at +z on the -x face (side 0) and at -z on the +x face (side 1)
            z = (ZS - (tx + 0.5) / 4.0) if side == 0 else (zlo + (tx + 0.5) / 4.0)
            ez = edge_z(y)
            for ny, dep in NICKS:
                if abs(y - ny) < 0.45:
                    ez += dep * (1 - abs(y - ny) / 0.45)
            sz = spine_z(y)
            if not (ez < z < sz) or y > YT:
                f.px(tx, ty, None)
                continue
            de, ds = z - ez, sz - z
            if de < 0.45:
                col = STEEL_L
            elif de < 1.1:
                col = STEEL_M
            elif ds < 0.3:
                col = STEEL_D
            elif ds < 0.75:
                col = mix(STEEL, STEEL_D, 0.5)
            else:
                col = STEEL
            # the fuller: a groove near the spine, dark wall above, lit wall below
            if Y0 + 1.5 < y < 15.0 and 0.2 < z - 0.0 < 1.0 and y < 15.0 - (1.0 - (z - 0.2)) * 0.0:
                zz = z - 0.2
                col = STEEL_DD if zz < 0.2 else STEEL_D if zz < 0.5 else mix(STEEL_D, STEEL_M, 0.6)
            # dull, worked patches
            for (y0, y1) in DULL:
                if y0 < y < y1 and 0.9 < de < 3.2 and rnd.random() < 0.8:
                    col = mix(col, STEEL_D, 0.25)
            f.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.035, 0.035)))
    for _ in range(H // 5):  # grinding streaks
        tx, ty = rnd.randrange(W), rnd.randrange(H - 8)
        for i in range(rnd.randint(3, 8)):
            if f.get(tx, ty + i)[3]:
                f.px(tx, ty + i, shade(f.get(tx, ty + i), 1.07 if i % 2 else 0.93))
    scuffs(f, rnd, 3, STEEL_L, STEEL_DD)
    for ny, dep in NICKS:  # a bright burr either side of the nick
        ty = int((YT - ny) * 4)
        for dy in (-3, 3):
            for tx in range(W):
                if f.get(tx, ty + dy)[3]:
                    f.px(tx, ty + dy, STEEL_L)
                    break


def falchion_blade(w):
    H = int(YT - Y0)
    plate = w.box(-0.5, Y0, -3.5, 1, H, 5, STEEL, inflate=-0.28)
    for f in plate.faces:
        f.fill(None)
    blade_face(plate.right, 0, 601)
    blade_face(plate.left, 1, 602)
    # the spine edge seen from behind, only as far as the spine runs straight
    for y in range(plate.back.h):
        yy = YT - (y + 0.5) / 4.0
        if yy < 16.6:
            for x in range(plate.back.w):
                plate.back.px(x, y, STEEL_M if x else STEEL_D)
    # the spine: a thick back to the blade
    sp = w.box(-1, Y0 + 0.4, ZS - 1.0, 2, int(16.6 - Y0 - 0.4) + 1, 1, STEEL, inflate=-0.3)
    for f in sp.sides:
        f.fill(STEEL_D)
        f.vline(0, STEEL_M)
        f.noise(4, 7)
    sp.top.fill(STEEL_M)
    sp.back.fill(STEEL_M)
    # the clip: the false edge falling away to the point
    q = [(spine_z(16.6), 16.6), (spine_z(17.8), 17.8), (spine_z(18.8), 18.8), (spine_z(19.6), 19.6)]
    for i in range(3):
        e = strip(w, (0, q[i][1], q[i][0] - 0.2), (0, q[i + 1][1], q[i + 1][0] - 0.2), 1, -0.4)
        for f in e.sides:
            f.fill(STEEL_M)
            f.vline(0, STEEL_L)
        e.top.fill(STEEL_L)
        e.bottom.fill(STEEL)
    w.tip = (0.0, YT, -0.5)


def militia_falchion():
    w = Weapon("militia_falchion", "blade", res=4)

    # ---- the flat iron disc pommel: a thin round plate on a neck, with a peened button
    post(w, -5.4, 1, paint_pommel, 11, s=0.35, a=3)
    post(w, -5.4, 1, paint_pommel, 12, s=0.0, a=4)
    for y, s, seed in ((-6.3, -0.15, 13), (-4.3, -0.05, 14)):
        b = w.box(-0.5, y, -0.5, 1, 1, 1, IRON, inflate=s)
        paint_iron(b, seed)

    # ---- the grip: an eight-sided post of wood bound with cord
    post(w, -3.3, 6, paint_oak, 21, s=-0.12)
    for k, y in enumerate((-3.1, -1.8, -0.5, 0.8, 2.0)):
        t = ring(w, y, paint_cord, 25 + k, 0.0)
        for f in t.sides:
            f.fill(CORD)
            f.noise(6, 4 + k)
            f.hline(0, mix(CORD, "#a07c4c", 0.6))
            f.hline(f.h - 1, CORD_D)
        t.top.fill(CORD)
        t.bottom.fill(CORD_D)

    # ---- the cross-guard: a plain bar of iron, the arms curving forward (up toward the point)
    mid = w.box(-1, 2.9, -1.5, 2, 1, 3, IRON, inflate=0.05)
    paint_iron(mid, 31)
    for sgn in (-1, 1):
        zin = 1.3 if sgn > 0 else -3.3
        piv = (0, 3.4, 1.3 * sgn)
        arm = w.box(-0.5, 2.9, zin, 1, 1, 2, IRON, inflate=-0.03, rotation=(11 * sgn, 0, 0), pivot=piv)
        paint_iron(arm, 32 + sgn)
        tipk = w.box(-0.5, 2.95, 3.2 * sgn - 0.5, 1, 1, 1, IRON, inflate=-0.1, rotation=(20 * sgn, 0, 0), pivot=piv)
        paint_iron(tipk, 35 + sgn)
        for f in mid.sides:
            f.px(2 if sgn > 0 else f.w - 3, 2, IRON_L)
    collar = w.box(-1, 3.95, -1, 2, 1, 2, IRON, inflate=-0.25)
    paint_iron(collar, 38)
    boss = w.box(-1, 2.35, -1, 2, 1, 2, IRON, inflate=-0.1)
    paint_iron(boss, 39)
    for x in (-1.05, 1.05):
        rv = w.box(x - 0.5, 3.0, -0.5, 1, 1, 1, IRON_L, inflate=-0.35)
        for f in rv.faces:
            f.fill(IRON_L)
            f.px(0, 0, STEEL_L)

    falchion_blade(w)
    return w


# ------------------------------------------------------------------ icons
def whip_icon():
    """A bullwhip: a brass-capped handle low left, a braided thong arching up and over to a frayed flick."""
    pal = {"b": "#e6c068", "B": "#b8893a", "d": "#7a5622", "o": "#bd8b53", "O": "#74502a",
           "l": "#82552f", "L": "#5f3b1e", "k": "#3a2412", "f": "#d9c3a0", "F": "#a88a5c"}
    rows = [
        "................",
        "........lLLL....",
        ".......lL..Lk...",
        "......lL....Lk..",
        ".....lL......Lk.",
        "....lL........L.",
        "....L.........Lf",
        "....L.........LF",
        "....lL........F.",
        ".....Lk.........",
        "......k.........",
        ".....oO.........",
        "....oO..........",
        "...lL...........",
        "..Bb............",
        ".Bd.............",
    ]
    return sprite16(rows, pal)


def falchion_icon():
    """A broad single-edged falchion: a belly-swollen clipped blade, an iron guard, a cord grip, a disc pommel."""
    from icons import Sprite
    s = Sprite()
    edge, mid, body, dark, back = "#f1f5fa", "#c8d0da", "#a4aebb", "#6a7482", "#4f5864"
    widths = (2, 2, 3, 3, 4, 4, 4, 3, 2, 1)  # the blade rising up and right: narrow, swelling, then clipped
    for i, wd in enumerate(widths):
        x, y = 6 + i, 9 - i
        for j in range(wd):
            if j == 0:
                c = back if i < 8 else mid
            elif j == wd - 1:
                c = edge
            elif j == wd - 2 and wd > 2:
                c = mid
            else:
                c = body
            s.px(x + j, y, c)
        s.px(x + wd - 1, y + 1, dark if wd > 2 else edge)  # the bevel under the belly
    s.px(15, 0, edge)
    s.px(13, 3, None).px(14, 3, mid)  # a nick bitten out of the edge
    for x, y, c in ((3, 8, "#80818e"), (4, 9, "#60616e"), (5, 10, "#3b3b46"), (6, 11, "#26262e"), (7, 12, "#26262e"),
                    (5, 9, "#26262e"), (4, 10, "#26262e")):
        s.px(x, y, c)
    for x, y, c in ((4, 11, "#a06a38"), (3, 11, "#6a4222"), (3, 12, "#a06a38"), (2, 12, "#6a4222"),
                    (2, 13, "#a06a38"), (1, 13, "#6a4222"), (1, 14, "#a06a38")):
        s.px(x, y, c)
    s.px(0, 14, "#80818e").px(0, 15, "#4a4a58").px(1, 15, "#60616e")
    return s.outline(0.35).img


WEAPONS = {"drover_whip": drover_whip, "militia_falchion": militia_falchion}
ICONS = {"drover_whip": whip_icon, "militia_falchion": falchion_icon}
