"""Two common (early-game) arms, plain and honest, finely painted (4 texels a unit) and drawn as inventory icons:

  * Adventurer's Longsword (blade): the sidearm of a Copper-plate adventurer - a straight double-edged blade of
    steel with a fuller, a plain dark-iron cross-guard, a leather-wrapped grip, a round iron pommel, scuffed and
    nicked from honest use.
  * Kingdom Soldier's Spear (polearm): the issue spear of the Re-Estize Kingdom's levies - an ash shaft with iron
    bands and langets, a leaf-shaped steel head in an iron socket, a red-and-white pennant tied below the head
    and an iron butt cap.

Built in weapons3d's weapon frame (the middle of the grip at the origin, up +Y, the flat of a blade facing +-X,
its width along Z). Nothing here glows; the only shine is a painted glint.
"""
from __future__ import annotations

import math
import random

from modelkit import shade, mix
from weapons3d import Weapon
from icons import Sprite

# ------------------------------------------------------------------ palette
STEEL, STEEL_L, STEEL_M, STEEL_D, STEEL_DD = "#98a3b1", "#e4eaf2", "#b4bec9", "#6a7482", "#4a525f"
IRON, IRON_L, IRON_D, IRON_DD = "#3b3b46", "#60616e", "#26262e", "#17171d"
LEATHER, LEATHER_L, LEATHER_D = "#5f3b1e", "#82552f", "#3a2412"
ASH, ASH_L, ASH_D, ASH_DD = "#cdb083", "#e1cc9f", "#a98658", "#8a6a40"
RED, RED_L, RED_D = "#b5272c", "#d44a4f", "#7f1a1f"
WHITE, WHITE_L, WHITE_D = "#eee8da", "#fffdf6", "#bdb5a2"
CORD, CORD_D = "#7b5a34", "#4f3820"


# ------------------------------------------------------------------ helpers
def clear(c, faces=None):
    for f in (faces or c.faces):
        f.fill(None)


def post(w, y, h, paint, seed, s=-0.22, x=0.0, z=0.0):
    """An eight-sided post: two crossed bars and the same two bars turned 45 degrees (about 1.6 across for s=-0.22)."""
    out = []
    for k, (sx, sz) in enumerate(((2, 1), (1, 2))):
        for turned in (False, True):
            c = w.box(x - sx / 2, y, z - sz / 2, sx, h, sz, STEEL, inflate=s,
                      rotation=(0, 45.0, 0) if turned else None, pivot=(x, y + h / 2, z) if turned else None)
            paint(c, seed + 2 * k + turned)
            out.append(c)
    return out


def ring(w, y, color_paint, seed, s=-0.05, x=0.0, z=0.0):
    c = w.box(x - 1, y, z - 1, 2, 1, 2, STEEL, inflate=s)
    color_paint(c, seed)
    return c


def _dir_rot(d):
    """The rotation (rx, ry, 0) that turns +Y onto the unit vector d."""
    dx, dy, dz = d
    ax = math.acos(max(-1.0, min(1.0, dy)))
    if ax < 1e-4:
        return None
    return (round(-math.degrees(ax), 3), round(math.degrees(math.atan2(dx, dz)), 3), 0)


def strip(w, p, q, t, inflate):
    """A thin box t across, laid from p to q (a bevel strip along a slanting edge)."""
    mid = [(p[i] + q[i]) / 2 for i in range(3)]
    d = [q[i] - p[i] for i in range(3)]
    length = math.sqrt(sum(v * v for v in d))
    n = max(1, math.ceil(length + 0.2 - 2 * inflate - 1e-6))
    rot = _dir_rot([v / length for v in d])
    return w.box(mid[0] - t / 2, mid[1] - n / 2, mid[2] - t / 2, t, n, t, STEEL, inflate=inflate,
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
        if seed % 2 == 0:  # a polished spot
            f.px(1, 2, WHITE_L)
    c.top.fill(IRON_L)
    c.bottom.fill(IRON_D)


# ------------------------------------------------------------------ the longsword
def paint_flat(face, outer_left, seed, notch=None, light=1.0):
    """One flat of a blade flank (4 texels wide): a bright cutting edge, the bevel, plain steel, the fuller's wall."""
    W, H = face.w, face.h
    rnd = random.Random(seed)
    cols = [STEEL_L, STEEL_M, STEEL, STEEL_D]  # from the outer edge in
    for ty in range(H):
        for tx in range(W):
            d = tx if outer_left else W - 1 - tx
            face.px(tx, ty, shade(cols[min(d, 3)], light * (1.0 + rnd.uniform(-0.035, 0.035))))
    for _ in range(H // 5):  # grinding streaks along the blade
        tx, ty = rnd.randrange(W), rnd.randrange(H - 8)
        if (tx if outer_left else W - 1 - tx) in (1, 2):
            for i in range(rnd.randint(3, 8)):
                face.px(tx, ty + i, shade(face.get(tx, ty + i), 1.08 if rnd.random() < 0.5 else 0.92))
    if notch is not None:  # a nick bitten out of the cutting edge
        for i, depth in enumerate((1, 2, 1)):
            for k in range(depth):
                face.px(k if outer_left else W - 1 - k, notch + i, None)


def paint_fuller(face, seed, mirror):
    """The fuller: a long groove, dark in one wall and catching the light along the other."""
    W, H = face.w, face.h
    rnd = random.Random(seed)
    for ty in range(H):
        for tx in range(W):
            u = (W - 1 - tx) if mirror else tx  # 0 at the dark wall
            col = STEEL_DD if u < 1 else STEEL_D if u < 3 else mix(STEEL_D, STEEL, 0.5) if u < W - 2 else STEEL_M
            face.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.03, 0.03)))
    for _ in range(2):
        tx, ty = rnd.randrange(2, W - 2), rnd.randrange(H - 8)
        for i in range(rnd.randint(3, 6)):
            face.px(tx, ty + i, STEEL_L if i % 2 == 0 else STEEL_M)


def longsword_blade(w):
    Y0, RIC, BODY, TIP = 4.0, 2, 9, 5  # the blade starts at y 4: a plain ricasso, the straight body, the point
    ytop = Y0 + RIC + BODY + TIP
    # ---- ricasso: plain steel above the guard, a small maker's stamp, the guard's shadow
    r = w.box(-0.5, Y0, -1.5, 1, RIC, 3, STEEL, inflate=-0.05)
    for i, f in enumerate((r.right, r.left)):
        W, H = f.w, f.h
        rnd = random.Random(40 + i)
        for ty in range(H):
            for tx in range(W):
                d = min(tx, W - 1 - tx)
                col = STEEL_L if d == 0 else STEEL_M if d == 1 else STEEL
                f.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.03, 0.03)))
        f.hline(H - 1, STEEL_D)
        f.hline(H - 2, mix(STEEL, STEEL_D, 0.4), 1, W - 1)
        f.hline(0, STEEL_D, 1, W - 1)
        for tx, ty in ((5, 3), (6, 4), (5, 5), (6, 3), (5, 4), (6, 5)) if i == 0 else ((5, 4), (6, 5), (5, 3)):
            f.px(tx, ty, mix(STEEL, STEEL_DD, 0.65))  # the stamp
    for f in (r.front, r.back):
        f.fill(STEEL_M)
        f.noise(4, 9)
    r.top.fill(STEEL_M)
    # ---- the body: two flanks and a recessed fuller between them
    y = Y0 + RIC
    left = w.box(-0.5, y, -1.55, 1, BODY, 1, STEEL, inflate=-0.05)
    right = w.box(-0.5, y, 0.55, 1, BODY, 1, STEEL, inflate=-0.05)
    fuller = w.box(-0.5, y, -1.0, 1, BODY, 2, STEEL, inflate=-0.3)
    notches = {"left": 14, "right": 27}  # texel rows from the top of the flank
    # a face's texel 0 sits at +z on the -x face (right) and at -z on the +x face (left)
    paint_flat(left.left, True, 51, notches["left"])
    paint_flat(left.right, False, 52, notches["left"])
    paint_flat(right.left, False, 53, notches["right"])
    paint_flat(right.right, True, 54, notches["right"])
    for flank, edge_face, ny in ((left, left.front, notches["left"]), (right, right.back, notches["right"])):
        for f in (flank.front, flank.back):
            f.fill(STEEL_M)
            f.noise(4, 5 + ny)
            f.vline(1, STEEL_L)
        flank.top.fill(STEEL_M)
        edge_face.hline(ny, STEEL_DD)
        edge_face.hline(ny + 1, None)
        edge_face.hline(ny + 2, STEEL_D)
    paint_fuller(fuller.right, 60, False)
    paint_fuller(fuller.left, 61, True)
    for f in (fuller.front, fuller.back, fuller.top):
        f.fill(STEEL_D)
    for i, f in enumerate((left.right, right.right, left.left, right.left)):  # scuffs across the flats
        scuffs(f, random.Random(70 + i), 2, STEEL_L, STEEL_DD)
    scuffs(fuller.left, random.Random(75), 2, STEEL_L, STEEL_DD)
    scuffs(fuller.right, random.Random(76), 2, STEEL_L, STEEL_DD)
    # ---- the point, one plate cut to a taper, bevel strips laid down both edges
    ty0 = y + BODY
    tip = w.box(-0.5, ty0, -1.5, 1, TIP, 3, STEEL, inflate=-0.05)
    clear(tip, [tip.front, tip.back, tip.top, tip.bottom])
    for i, f in enumerate((tip.right, tip.left)):
        W, H = f.w, f.h
        rnd = random.Random(80 + i)
        for ty in range(H):
            u = (ty + 1) / H
            hw = (W / 2) * u ** 0.92 - 0.2
            for tx in range(W):
                dist = abs(tx + 0.5 - W / 2)
                e = hw - dist
                if e <= 0:
                    f.px(tx, ty, None)
                    continue
                col = STEEL_L if e < 1 else STEEL_M if e < 2 else STEEL
                if (tx + 0.5 < W / 2) == (i == 0):  # the lit half of a lenticular section
                    col = shade(col, 1.1)
                else:
                    col = shade(col, 0.88)
                f.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.03, 0.03)))
    for sgn in (-1, 1):
        e = strip(w, (0, ty0 + 0.05, sgn * 1.38), (0, ytop - 0.3, 0.0), 1, -0.34)
        for f in e.sides:
            for x, col in enumerate((STEEL_D, STEEL, STEEL_M, STEEL)):
                f.vline(x, col)
        e.top.fill(STEEL_M)
        e.bottom.fill(STEEL)
    # the polished glint: a couple of painted white texels near the point (not a glow)
    tip.right.px(tip.right.w // 2 - 2, tip.right.h - 8, WHITE_L)
    tip.right.px(tip.right.w // 2 - 2, tip.right.h - 7, WHITE_L)
    w.tip = (0.0, ytop, 0.0)


def adventurer_longsword():
    w = Weapon("adventurer_longsword", "blade", res=4)

    # ---- the round iron pommel: an eight-sided ball between a peened button and a neck
    post(w, -5.5, 2, paint_pommel, 11, s=0.1)
    for y, s, seed in ((-6.3, -0.1, 12), (-3.7, 0.0, 13)):
        b = w.box(-0.5, y, -0.5, 1, 1, 1, IRON, inflate=s)
        paint_iron(b, seed)

    # ---- the grip: an eight-sided post wound with leather, a ferrule at each end and two raised turns
    post(w, -3, 6, paint_leather, 21)
    for y, seed in ((-3.0, 22), (2.05, 23)):
        ring(w, y, paint_iron, seed, -0.03)
    for y in (-0.7, 0.8):
        t = ring(w, y, paint_leather, 25, -0.15)
        for f in t.sides:
            f.fill(LEATHER_D)
            f.noise(5, 4)
            f.hline(0, LEATHER)
        t.top.fill(LEATHER)

    # ---- the cross-guard: a plain bar of dark iron, its arms rising a touch and ending in round knobs
    mid = w.box(-1, 2.9, -1.5, 2, 1, 3, IRON, inflate=0.05)
    paint_iron(mid, 31)
    for sgn in (-1, 1):
        zin = 1.3 if sgn > 0 else -3.3
        piv = (0, 3.4, 1.3 * sgn)
        arm = w.box(-0.5, 2.9, zin, 1, 1, 2, IRON, inflate=-0.03, rotation=(6 * sgn, 0, 0), pivot=piv)
        paint_iron(arm, 32 + sgn)
        knob = w.box(-0.5, 2.95, 3.3 * sgn - 0.5, 1, 1, 1, IRON, inflate=0.12, rotation=(6 * sgn, 0, 0), pivot=piv)
        paint_iron(knob, 35 + sgn)
        for f in mid.sides:
            f.px(2 if sgn > 0 else f.w - 3, 2, IRON_L)  # the rivets
    collar = w.box(-1, 3.95, -1, 2, 1, 2, IRON, inflate=-0.3)
    paint_iron(collar, 38)
    boss = w.box(-1, 2.35, -1, 2, 1, 2, IRON, inflate=-0.1)  # a boss under the bar where the grip meets it
    paint_iron(boss, 39)
    for x in (-1.05, 1.05):  # two rivet heads through the guard
        rv = w.box(x - 0.5, 3.0, -0.5, 1, 1, 1, IRON_L, inflate=-0.35)
        for f in rv.faces:
            f.fill(IRON_L)
            f.px(0, 0, STEEL_L)

    longsword_blade(w)
    return w


# ------------------------------------------------------------------ the spear
def paint_ash(c, seed):
    """Ash wood: pale straight grain in long streaks, a knot or two."""
    rnd = random.Random(seed)
    for k, f in enumerate(c.sides):
        W, H = f.w, f.h
        base = [rnd.uniform(0.94, 1.06) for _ in range(W)]
        for ty in range(H):
            for tx in range(W):
                s = base[tx] * (1.0 + 0.03 * math.sin(ty * 0.22 + tx * 1.7 + k))
                col = ASH_L if base[tx] > 1.03 else ASH if base[tx] > 0.97 else ASH_D
                f.px(tx, ty, shade(col, s * (1 + rnd.uniform(-0.03, 0.03))))
        for _ in range(max(2, W // 2)):  # long streaks of grain
            tx, ty = rnd.randrange(W), rnd.randrange(H)
            for i in range(rnd.randint(8, 26)):
                f.px(tx, ty + i, ASH_D if rnd.random() < 0.8 else ASH_DD)
        if rnd.random() < 0.5 and W >= 3:  # a knot
            kx, ky = rnd.randrange(1, W - 1), rnd.randrange(8, max(9, H - 8))
            for dx, dy, col in ((0, 0, ASH_DD), (1, 0, ASH_D), (-1, 0, ASH_D), (0, 1, ASH_D), (0, -1, ASH_D), (0, 2, ASH_DD)):
                f.px(kx + dx, ky + dy, col)
    c.top.fill(ASH_D)
    c.bottom.fill(ASH_DD)


def paint_cloth(face, t0, t1, far_at_zero, seed):
    """One face of a pennant segment (t0..t1 along the whole flag): red above, white below, a woven look, the flag
    narrowing towards its end and a swallow-tail notch cut into it."""
    W, H = face.w, face.h
    rnd = random.Random(seed)
    mid = (H - 1) / 2
    for ty in range(H):
        for tx in range(W):
            local = (W - 1 - tx) / max(1, W - 1) if far_at_zero else tx / max(1, W - 1)
            t = t0 + (t1 - t0) * local
            half = (H / 2) * (1.0 - 0.42 * t)  # the flag narrows
            off = abs(ty - mid)
            notch = max(0.0, (t - 0.72) / 0.28) * half * 1.05  # swallow tail
            if off > half or (t > 0.72 and off < notch):
                face.px(tx, ty, None)
                continue
            red = ty < H / 2
            col = RED if red else WHITE
            if off > half - 1:
                col = RED_D if red else WHITE_D
            elif abs(ty - mid) < 1:
                col = RED_D
            elif off > half - 2.2:
                col = RED_L if red else WHITE_L
            face.px(tx, ty, shade(col, (0.96 if (tx + ty) % 2 else 1.0) * (1 + rnd.uniform(-0.03, 0.03))))


def paint_cord(c, seed):
    for f in c.faces:
        f.fill(CORD)
        f.noise(8, seed)
    for f in c.sides:
        f.hline(1, CORD_D)
        f.hline(2, CORD_D)


def kingdom_spear():
    w = Weapon("kingdom_spear", "polearm", res=4)
    SH0, SHL = -8.0, 19  # the shaft runs from y -8 to 11

    # ---- the ash shaft, eight-sided
    post(w, SH0, SHL, paint_ash, 101)

    # ---- a hand-grip of leather bound round the shaft where it is held
    post(w, -2.0, 4, paint_leather, 105, s=-0.12)

    # ---- iron: the butt cap with its spike, three bands, and four langets running down from the socket
    cap = w.box(-1, SH0 - 0.9, -1, 2, 2, 2, IRON, inflate=-0.1)
    paint_iron(cap, 111)
    ring(w, SH0 + 1.1, paint_iron, 112, -0.05)
    spike = w.box(-0.5, SH0 - 2.3, -0.5, 1, 2, 1, IRON, inflate=-0.25)
    paint_iron(spike, 113)
    for i, y in enumerate((-3.0, 2.3, 6.3)):
        b = ring(w, y, paint_iron, 120 + i, -0.05)
        for f in b.sides:
            f.px(1, 1, IRON_L)
            f.px(f.w - 2, 1, IRON_L)  # rivets
    for i, (x, z) in enumerate(((0.92, 0), (-0.92, 0), (0, 0.92), (0, -0.92))):
        lang = w.box(x - 0.5, 6.4, z - 0.5, 1, 5, 1, IRON, inflate=-0.25)
        paint_iron(lang, 130 + i, bevel=False)
        for f in lang.sides:
            for ty in range(3, f.h, 7):
                f.px(f.w // 2, ty, IRON_L)  # nail heads

    # ---- the socket: an iron cone of eight sides with a rolled lip at each end
    post(w, 10.6, 3, paint_iron, 140, s=-0.1)
    ring(w, 10.3, paint_iron, 144, -0.03)
    ring(w, 13.0, paint_iron, 145, -0.08)

    # ---- the leaf-shaped head: a thin plate cut to a leaf, a diamond rib down its middle
    HY, HH, HW = 12.4, 9, 4
    plate = w.box(-0.5, HY, -HW / 2, 1, HH, HW, STEEL, inflate=-0.35)
    clear(plate, [plate.front, plate.back, plate.top, plate.bottom])
    for i, f in enumerate((plate.right, plate.left)):
        W, H = f.w, f.h
        rnd = random.Random(160 + i)
        for ty in range(H):
            u = 1 - ty / (H - 1)  # 0 at the foot of the leaf, 1 at its point
            hw = (W / 2) * math.sin(math.pi * (u ** 0.6)) ** 0.8 if u < 1 else 0.0
            hw = max(hw, 1.7 if u < 0.1 else 0.0)
            for tx in range(W):
                dist = abs(tx + 0.5 - W / 2)
                e = hw - dist
                if e <= 0:
                    f.px(tx, ty, None)
                    continue
                col = STEEL_L if e < 1.1 else STEEL_M if e < 2.3 else STEEL
                if dist < 1.1:
                    col = shade(STEEL, 1.1 if (tx < W / 2) == (i == 0) else 0.82)  # the rib
                f.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.035, 0.035)))
        scuffs(f, rnd, 3, STEEL_L, STEEL_DD, rows=(8, H - 6))
        f.px(f.w // 2 + (4 if i == 0 else -4), 17, None)  # a nick in the edge
        f.px(f.w // 2 + (5 if i == 0 else -5), 17, None)
        f.px(f.w // 2 + (4 if i == 0 else -4), 18, None)
    rib = w.box(-0.5, HY + 0.4, -0.5, 1, 6, 1, STEEL, inflate=-0.2, rotation=(0, 45, 0), pivot=(0, HY + 3, 0))
    for f in rib.sides:
        f.fill(STEEL_M)
        f.vline(0, STEEL_L)
        f.vline(f.w - 1, STEEL_D)
    rib.top.fill(STEEL_L)
    w.tip = (0.0, HY + HH, 0.0)

    # ---- the pennant: a cord tied round the shaft, two ribbons hanging and a streaming, swallow-tailed flag
    knot = ring(w, 8.4, paint_cord, 7, -0.1)
    for i, (zc, col, drift) in enumerate(((0.98, RED, 7), (-0.98, WHITE, -9))):
        t = w.box(-0.7, 6.0, zc - 0.5, 2, 3, 1, col, inflate=-0.4, rotation=(drift, 0, 0), pivot=(0, 8.4, zc))
        for f in t.faces:
            f.fill(col)
            f.noise(4, 3 + i)
            f.hline(0, shade(col, 0.82))
        t.bottom.fill(shade(col, 0.8))
    L, overlap, hseg = 2.2, 0.12, 5
    pos = [-0.85, 8.6, 0.0]
    angles = ((-3, 0), (-9, 9), (-16, -7))  # droop (about z), wave (about y) of each length of cloth
    for i, (pitch, yaw) in enumerate(angles):
        pr, yr = math.radians(pitch), math.radians(yaw)
        d = (-math.cos(pr) * math.cos(yr), math.sin(pr) * math.cos(yr), math.sin(yr))
        c = [pos[k] + d[k] * L / 2 for k in range(3)]
        seg = w.box(c[0] - 1.5, c[1] - hseg / 2, c[2] - 0.5, 3, hseg, 1, RED, inflate=-0.4,
                    rotation=(0, yaw, pitch), pivot=tuple(c))
        clear(seg, [seg.right, seg.left, seg.top, seg.bottom])
        t0, t1 = i / len(angles), (i + 1) / len(angles)
        paint_cloth(seg.front, t0, t1, True, 170 + 2 * i)
        paint_cloth(seg.back, t0, t1, False, 171 + 2 * i)
        pos = [pos[k] + d[k] * (L - overlap) for k in range(3)]
    return w


# ------------------------------------------------------------------ icons
def sword_icon():
    """A plain steel longsword: a fullered blade with a nick in its edge, a dark cross-guard, a leather grip, an iron pommel."""
    s = Sprite()
    edge, mid, dark, fuller = "#f1f5fa", "#b4bec9", "#6a7482", "#8791a0"
    for i in range(10):  # the blade, rising up and to the right
        x, y = 5 + i, 10 - i
        s.px(x, y, edge).px(x + 1, y, fuller if 2 <= i <= 7 else mid)
        if i < 9:
            s.px(x + 1, y + 1, dark)
    s.px(15, 0, edge)
    s.px(10, 5, None)  # a nick bitten out of the edge
    s.px(8, 7, mid)
    guard = ((2, 8, "#4a4a58"), (3, 8, "#26262e"), (3, 9, "#60616e"), (4, 9, "#26262e"), (4, 10, "#4a4a58"),
             (5, 11, "#3b3b46"), (6, 12, "#4a4a58"), (7, 12, "#26262e"), (6, 11, "#3b3b46"))
    for x, y, c in guard:
        s.px(x, y, c)
    s.px(3, 8, "#60616e").px(2, 8, "#80818e").px(1, 7, "#4a4a58").px(7, 13, "#26262e")
    grip = ((3, 11, "#82552f"), (4, 11, "#3a2412"), (2, 12, "#3a2412"), (3, 12, "#82552f"),
            (1, 13, "#82552f"), (2, 13, "#3a2412"), (0, 14, "#3a2412"), (1, 14, "#82552f"))
    for x, y, c in grip:
        s.px(x, y, c)
    s.px(0, 15, "#80818e").px(1, 15, "#3b3b46")
    return s.outline(0.35).img


def spear_icon():
    """An ash spear with iron bands, a leaf-shaped steel head and a red-and-white pennant."""
    s = Sprite()
    ash, ash_l, ash_d = "#d9bf8f", "#ecdab0", "#a98658"
    for i in range(1, 8):  # the shaft, up and to the right
        s.px(i, 15 - i, ash_l if i % 3 == 1 else ash).px(i + 1, 15 - i, ash_d)
    for i in (3, 6):  # iron bands
        s.px(i, 15 - i, "#60616e").px(i + 1, 15 - i, "#26262e")
    s.px(0, 15, "#80818e").px(1, 15, "#3b3b46")  # the butt cap
    for x, y, c in ((7, 7, "#60616e"), (8, 7, "#26262e"), (8, 6, "#60616e"), (9, 6, "#26262e"),
                    (9, 5, "#80818e"), (10, 5, "#3b3b46")):  # the socket
        s.px(x, y, c)
    leaf = {4: (10, "LD"), 3: (9, "LSSSD"), 2: (10, "LSSSD"), 1: (12, "LSD"), 0: (14, "L")}
    colours = {"L": "#eef2f8", "S": "#b4bec9", "D": "#6a7482"}
    for y, (x0, row) in leaf.items():
        for k, ch in enumerate(row):
            s.px(x0 + k, y, colours[ch])
    s.px(11, 3, "#98a3b1").px(12, 2, "#98a3b1").px(13, 1, "#d6dde8")
    # the pennant tied below the head, streaming out to the right
    s.px(7, 10, CORD).px(7, 9, CORD_D)
    for x, c in ((8, RED), (9, RED_L), (10, RED_L), (11, RED), (12, RED)):
        s.px(x, 10, c)
    for x, c in ((8, WHITE_D), (9, WHITE), (10, WHITE_L), (11, WHITE)):
        s.px(x, 11, c)
    s.px(9, 12, WHITE_D).px(10, 12, WHITE)
    return s.outline(0.35).img


WEAPONS = {"adventurer_longsword": adventurer_longsword, "kingdom_spear": kingdom_spear}
ICONS = {"adventurer_longsword": sword_icon, "kingdom_spear": spear_icon}
