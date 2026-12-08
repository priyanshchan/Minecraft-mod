"""Three more common (early-game) arms, plain and honest, finely painted (4 texels a unit) and drawn as icons:

  * Hunter's Knife (dagger): a broad single-edged hunting knife with a clip point - a steel blade with a bright
    honed edge and a little scuffing, a brass bolster, a stag-antler grip held by two brass rivets and a leather
    thong looped through the pommel.
  * Footman's Flanged Mace (heavy): the one-handed mace of the Kingdom's foot soldiers - a steel head of six
    flanges round a core with a small point on top, an iron collar, an ash haft wrapped in leather at the grip
    and a small round iron end-knob.
  * Brawler's Iron Knuckles (fist): worn on the fist - a leather hand-wrap with an iron knuckle bar of four studs,
    small iron plates on the back of the hand and a wrapped, buckled wrist strap.

Built in weapons3d's weapon frame (the middle of the grip at the origin, up +Y, the flat of a blade facing +-X,
its width along Z; the knuckles wear the frame of weapons3d.gauntlets). Nothing here glows; the only shine is a
painted glint.
"""
from __future__ import annotations

import math
import random

from modelkit import shade, mix
from weapons3d import Weapon
from icons import Sprite, sprite16

# ------------------------------------------------------------------ palette
STEEL, STEEL_L, STEEL_M, STEEL_D, STEEL_DD = "#aab3bf", "#e6ecf4", "#c6ced9", "#7d8794", "#59626f"
IRON, IRON_L, IRON_D, IRON_DD = "#3b3b46", "#60616e", "#26262e", "#17171d"
LEATHER, LEATHER_L, LEATHER_D = "#5f3b1e", "#82552f", "#3a2412"
ASH, ASH_L, ASH_D, ASH_DD = "#cdb083", "#e1cc9f", "#a98658", "#8a6a40"
BRASS, BRASS_L, BRASS_D, BRASS_DD = "#ae8230", "#dcb955", "#74521b", "#4a3210"
ANTLER, ANTLER_L, ANTLER_D, ANTLER_DD = "#d6cab0", "#ece3cc", "#a8977a", "#6f5f45"
WHITE_L = "#fffdf6"
CORD, CORD_D = "#7b5a34", "#4f3820"
WRAP, WRAP_L, WRAP_D = "#7d5a38", "#9c7648", "#4a3219"  # the pale worn leather of a hand-wrap


# ------------------------------------------------------------------ helpers
def clear(c, faces=None):
    for f in (faces or c.faces):
        f.fill(None)


def octagon(w, y, h, size, paint, seed, inflate=0.0, x=0.0, z=0.0, tip=-0.12):
    """An eight-sided post: a square box and the same box turned 45 degrees (a touch smaller, to blunt its corners)."""
    out = []
    for turned in (False, True):
        c = w.box(x - size / 2, y, z - size / 2, size, h, size, STEEL, inflate=inflate + (tip if turned else 0.0),
                  rotation=(0, 45.0, 0) if turned else None, pivot=(x, y + h / 2, z) if turned else None)
        paint(c, seed + turned)
        out.append(c)
    return out


def paint_iron_round(c, seed):
    paint_iron(c, seed, vbevel=False)


def paint_wrap(c, seed):
    """Leather bound round in a slanting spiral: broad turns with a dark seam between them."""
    rnd = random.Random(seed)
    for k, f in enumerate(c.sides):
        W, H = f.w, f.h
        for ty in range(H):
            for tx in range(W):
                p = (tx + ty + k * 3) % 8
                col = LEATHER_D if p == 0 else shade(LEATHER, 0.82) if p == 1 else LEATHER if p < 5 else LEATHER_L if p < 7 else mix(LEATHER_L, LEATHER, 0.5)
                f.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.04, 0.04)))
        for _ in range(H // 4):
            f.px(rnd.randrange(W), rnd.randrange(H), mix(LEATHER_L, "#b08a5c", 0.6))
    c.top.fill(LEATHER_D)
    c.bottom.fill(LEATHER_D)


def post(w, y, h, paint, seed, s=-0.22, x=0.0, z=0.0):
    """An eight-sided post of two crossed bars and the same two bars turned 45 degrees (about 1.6 across for s=-0.22)."""
    out = []
    for k, (sx, sz) in enumerate(((2, 1), (1, 2))):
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


def paint_iron(c, seed, bevel=True, vbevel=True):
    """Dark forged iron: a lit upper edge, hammered grain, a few paler scuffs where it was knocked."""
    rnd = random.Random(seed)
    for f in c.sides:
        f.fill(IRON)
        f.noise(7, seed + f.w)
        if bevel and f.w >= 3 and f.h >= 3:
            f.hline(0, IRON_L)
            f.hline(f.h - 1, IRON_D)
            if vbevel:
                f.vline(0, shade(IRON_L, 0.85))
                f.vline(f.w - 1, IRON_D)
        for _ in range(max(1, f.w * f.h // 22)):
            f.px(rnd.randrange(f.w), rnd.randrange(f.h), IRON_L if rnd.random() < 0.6 else IRON_DD)
    c.top.fill(IRON_L)
    c.bottom.fill(IRON_D)


def paint_leather(c, seed, base=(LEATHER, LEATHER_L, LEATHER_D), fleck="#b08a5c"):
    """A strip of leather wound round: slanting bands with a dark seam, the edges worn pale."""
    col0, col1, colD = base
    rnd = random.Random(seed)
    for k, f in enumerate(c.sides):
        W, H = f.w, f.h
        for ty in range(H):
            for tx in range(W):
                p = (tx + ty + (k % 2) * 3) % 8
                col = colD if p in (0, 1) else col0 if p in (2, 3, 4) else col1 if p == 5 else mix(col0, col1, 0.4)
                f.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.05, 0.05)))
        for _ in range(H // 3):
            f.px(rnd.randrange(W), rnd.randrange(H), mix(col1, fleck, 0.5))
    c.top.fill(colD)
    c.bottom.fill(colD)


def paint_ball(c, seed, spot=True):
    """Round iron: light rolling across from above, a polished spot, a few knocks."""
    rnd = random.Random(seed)
    for f in c.sides:
        W, H = f.w, f.h
        for ty in range(H):
            t = ty / max(1, H - 1)
            v = 1.3 - 0.7 * t
            for tx in range(W):
                f.px(tx, ty, shade(IRON_L if t < 0.55 else IRON, v * (1 + rnd.uniform(-0.05, 0.05))))
        f.hline(0, shade(IRON_L, 1.25))
        f.hline(H - 1, IRON_DD)
        f.px(rnd.randrange(W), rnd.randrange(1, H - 1), IRON_DD)
        if spot and seed % 2 == 0:
            f.px(1, 2, WHITE_L)
    c.top.fill(IRON_L)
    c.bottom.fill(IRON_D)


def paint_brass(c, seed, bevel=True):
    """Worn brass: a bright upper edge, soft grain, a dark lower edge."""
    rnd = random.Random(seed)
    for f in c.sides:
        f.fill(BRASS)
        f.noise(6, seed + f.w)
        if bevel and f.w >= 3 and f.h >= 3:
            f.hline(0, BRASS_L)
            f.hline(f.h - 1, BRASS_D)
            f.vline(0, shade(BRASS_L, 0.9))
            f.vline(f.w - 1, BRASS_D)
        for _ in range(max(1, f.w * f.h // 18)):
            f.px(rnd.randrange(f.w), rnd.randrange(f.h), BRASS_L if rnd.random() < 0.55 else BRASS_D)
    c.top.fill(BRASS_L)
    c.bottom.fill(BRASS_D)


def paint_rivet(c, col=BRASS, hi=BRASS_L, dark=BRASS_DD):
    for f in c.faces:
        f.fill(col)
        f.px(0, 0, hi)
        f.px(f.w - 1, f.h - 1, dark)


def paint_cord(c, seed, col=CORD, dark=CORD_D):
    for f in c.faces:
        f.fill(col)
        f.noise(8, seed)
    for f in c.sides:
        for ty in range(0, f.h, 3):
            f.hline(ty, dark)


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
        for _ in range(max(2, W // 2)):
            tx, ty = rnd.randrange(W), rnd.randrange(H)
            for i in range(rnd.randint(8, 26)):
                f.px(tx, ty + i, ASH_D if rnd.random() < 0.8 else ASH_DD)
        if rnd.random() < 0.5 and W >= 3:
            kx, ky = rnd.randrange(1, W - 1), rnd.randrange(8, max(9, H - 8))
            for dx, dy, col in ((0, 0, ASH_DD), (1, 0, ASH_D), (-1, 0, ASH_D), (0, 1, ASH_D), (0, -1, ASH_D), (0, 2, ASH_DD)):
                f.px(kx + dx, ky + dy, col)
    c.top.fill(ASH_D)
    c.bottom.fill(ASH_DD)


def paint_antler(c, seed, rings=(), burr=False):
    """Stag antler: pale horn with long darker ridges, small pits, a few fine rings and bright flecks."""
    rnd = random.Random(seed)
    for k, f in enumerate(c.sides):
        W, H = f.w, f.h
        base = [rnd.uniform(0.93, 1.07) for _ in range(W)]
        for ty in range(H):
            for tx in range(W):
                s = base[tx] * (1.0 + 0.04 * math.sin(ty * 0.5 + tx * 1.9 + k * 2))
                col = ANTLER_L if base[tx] > 1.035 else ANTLER if base[tx] > 0.965 else mix(ANTLER, ANTLER_D, 0.55)
                f.px(tx, ty, shade(col, s * (1 + rnd.uniform(-0.03, 0.03))))
        for _ in range(max(2, W // 2)):  # long ridges of darker horn
            tx, ty = rnd.randrange(W), rnd.randrange(H)
            for i in range(rnd.randint(4, 10)):
                f.px(tx, ty + i, ANTLER_D if rnd.random() < 0.85 else mix(ANTLER_D, ANTLER_DD, 0.5))
        for _ in range(H // 6):  # pits
            f.px(rnd.randrange(W), rnd.randrange(H), ANTLER_D)
        for _ in range(H // 3):  # bright flecks
            f.px(rnd.randrange(W), rnd.randrange(H), ANTLER_L)
        for ry in rings:  # fine growth rings: a dark line with a pale one beneath
            for tx in range(W):
                f.px(tx, ry, mix(f.get(tx, ry), ANTLER_DD, 0.8))
                f.px(tx, ry + 1, mix(f.get(tx, ry + 1), ANTLER_D, 0.7))
                f.px(tx, ry + 2, shade(ANTLER_L, 1.04))
        if burr:  # the rough, pearled ring at the base of the antler
            for ty in range(H):
                for tx in range(W):
                    f.px(tx, ty, shade(mix(ANTLER, ANTLER_D, 0.55), 1.0 + rnd.uniform(-0.05, 0.05)))
            for ty in range(1, H - 1, 3):
                for tx in range((ty // 3) % 2, W, 3):
                    f.px(tx, ty, ANTLER_L)
                    f.px(tx, ty + 1, ANTLER_D)
            f.hline(H - 1, ANTLER_DD)
    c.top.fill(ANTLER_D)
    c.bottom.fill(ANTLER_DD)


def lerp_y(poly, y):
    """z along a polyline of (z, y) points (y rising) at height y."""
    if y <= poly[0][1]:
        return poly[0][0]
    for (z0, y0), (z1, y1) in zip(poly, poly[1:]):
        if y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return poly[-1][0]


# ------------------------------------------------------------------ the hunter's knife
KNIFE_EDGE = [(1.5, 2.3), (1.5, 5.2), (1.4, 6.6), (1.1, 8.0), (0.7, 9.3), (0.22, 10.6), (-0.2, 11.55)]  # the belly (z, y)
KNIFE_CLIP = [(-1.35, 2.3), (-1.35, 8.4), (-0.65, 9.9), (-0.2, 11.55)]  # the spine, then the clip's concave false edge
KNIFE_Y0, KNIFE_Y1, KNIFE_ZH = 2.25, 11.75, 1.75  # the plate's extent


def paint_knife_flat(face, mirror, seed, nick, glint):
    """One flat of the knife blade, cut to its clip-point outline: honed edge, bevel, plain flat, a short groove."""
    W, H = face.w, face.h
    rnd = random.Random(seed)
    for ty in range(H):
        y = KNIFE_Y1 - (ty + 0.5) / H * (KNIFE_Y1 - KNIFE_Y0)
        ze, zs = lerp_y(KNIFE_EDGE, y), lerp_y(KNIFE_CLIP, y)
        for tx in range(W):
            u = (tx + 0.5) / W
            z = (-KNIFE_ZH + u * 2 * KNIFE_ZH) if not mirror else (KNIFE_ZH - u * 2 * KNIFE_ZH)
            if z < zs - 0.02 or z > ze + 0.02 or y > 11.6:
                face.px(tx, ty, None)
                continue
            de, ds = (ze - z) * 0.95, z - zs
            if y < 3.25:  # the ricasso: plain flat metal
                col = STEEL_M if de < 0.2 else STEEL
                if y < 2.7:
                    col = shade(col, 0.86)
            elif de < 0.2:
                col = STEEL_L
            elif de < 0.5:
                col = STEEL_M
            elif de < 0.72:
                col = mix(STEEL_M, STEEL, 0.5)
            else:
                col = mix(STEEL, STEEL_D, 0.3)
                if ds < 0.45:
                    col = STEEL_D if y < 8.4 else STEEL_M  # the spine shoulder; the sharpened false edge
                elif y > 8.4 and ds < 0.7:
                    col = STEEL_M
            if 3.1 < y < 8.0 and -0.62 < z < -0.42:  # the shallow groove, dark above and catching light below
                col = STEEL_DD if abs(z + 0.52) < 0.07 else STEEL_D
            elif 3.1 < y < 8.0 and -0.42 <= z < -0.28:
                col = STEEL_L
            face.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.035, 0.035)))
    for _ in range(H // 4):  # grinding streaks along the blade
        tx, ty = rnd.randrange(W), rnd.randrange(H - 10)
        for i in range(rnd.randint(3, 8)):
            c = face.get(tx, ty + i)
            if c[3]:
                face.px(tx, ty + i, shade(c, 1.08 if rnd.random() < 0.5 else 0.93))
    scuffs(face, rnd, 4, STEEL_L, STEEL_DD, rows=(int(H * 0.25), int(H * 0.8)), cols=(3, W - 3))
    for dy in range(3):  # a little patina by the ricasso
        for tx in range(W):
            c = face.get(tx, H - 2 - dy)
            if c[3] and rnd.random() < 0.5:
                face.px(tx, H - 2 - dy, shade(c, 0.88))
    for i, depth in enumerate((1, 2, 1)):  # a nick bitten out of the edge
        for k in range(depth):
            tx = (W - 1 - k) if not mirror else k
            if face.get(tx, nick + i)[3]:
                face.px(tx, nick + i, None)
    if glint:  # a bright, polished spot near the point
        for tx, ty in glint:
            if face.get(tx, ty)[3]:
                face.px(tx, ty, WHITE_L)


def knife_blade(w):
    plate = w.box(-0.5, 2.0, -2.0, 1, 10, 4, STEEL, inflate=-0.25)
    clear(plate)
    # (the -x face is "right": its texel 0 is at +z; the +x face is "left": its texel 0 is at -z)
    paint_knife_flat(plate.right, True, 201, 32, ((6, 4), (6, 5), (7, 5)))
    paint_knife_flat(plate.left, False, 202, 22, ((8, 4),))
    # the spine: a straight back, then the false edge of the clip
    spine = w.box(-0.5, 2.25, -1.35 - 0.5, 1, 6, 1, STEEL, inflate=-0.12)
    for f in spine.sides:
        for x, col in enumerate((STEEL_D, STEEL, STEEL_M, STEEL_D)):
            f.vline(x, col)
        f.noise(4, 5)
    spine.top.fill(STEEL_M)
    spine.bottom.fill(STEEL_D)
    for f in (spine.right, spine.left):
        scuffs(f, random.Random(210 + f.w), 2, STEEL_L, STEEL_DD)
    cp = [(-1.35, 8.2)] + KNIFE_CLIP[2:]
    for i, ((z0, y0), (z1, y1)) in enumerate(zip(cp, cp[1:])):
        last = i == len(cp) - 2
        ck = strip(w, (0, y0, z0 + 0.1), (0, y1 - (0.45 if last else 0), z1 + 0.1 - (0.12 if last else 0)), 1, -0.22)
        for f in ck.sides:
            for x, col in enumerate((STEEL_M, STEEL_L, STEEL, STEEL_D)):
                f.vline(x, col)
        ck.top.fill(STEEL_L)
        ck.bottom.fill(STEEL)
    # the belly: strips laid down the cutting edge, bright where it was honed
    pts = [(KNIFE_EDGE[i][0], KNIFE_EDGE[i][1]) for i in range(len(KNIFE_EDGE))]
    pts[0] = (1.5, 2.4)
    for i, ((z0, y0), (z1, y1)) in enumerate(zip(pts, pts[1:])):
        e = strip(w, (0, y0, z0), (0, y1 - (0.4 if i == len(pts) - 2 else 0), z1), 1, -0.34)
        for f in e.sides:
            for x, col in enumerate((STEEL_M, STEEL_L, STEEL_L, STEEL_M)):
                f.vline(x, col)
        e.top.fill(STEEL_L)
        e.bottom.fill(STEEL_M)
    w.tip = (0.0, 11.6, -0.2)


def hunters_knife():
    w = Weapon("hunters_knife", "dagger", res=4)

    # ---- the leather thong: a loop through the pommel lug, a little knot and a short tail
    lug = w.box(-0.5, -5.0, -0.5, 1, 1, 1, BRASS, inflate=-0.1)
    paint_brass(lug, 301, bevel=False)
    cap = w.box(-1, -4.0, -1, 2, 1, 2, BRASS, inflate=-0.12)  # the brass pommel cap
    paint_brass(cap, 302)
    cap2 = w.box(-1, -3.5, -1, 2, 1, 2, BRASS, inflate=-0.34)  # a neck under the grip
    paint_brass(cap2, 303)
    # the loop: two strands run out from the lug and meet below in a rounded bottom, with a knot and two tails
    loop = [((-0.25, -5.3), (-1.1, -7.3)), ((-1.1, -7.3), (-0.9, -8.9)), ((0.25, -5.3), (1.1, -7.3)),
            ((1.1, -7.3), (0.9, -8.9)), ((-0.9, -8.9), (0.9, -8.9))]
    for i, ((z0, y0), (z1, y1)) in enumerate(loop):
        t = strip(w, (0, y0, z0), (0, y1, z1), 1, -0.3)
        paint_cord(t, 305 + i, LEATHER_L, LEATHER_D)
    knot = w.box(-0.5, -9.7, -0.5, 1, 1, 1, LEATHER, inflate=-0.2)
    paint_cord(knot, 310, LEATHER, LEATHER_D)
    for z, y1 in ((-0.35, -11.2), (0.4, -10.6)):  # the tied-off tails
        t = strip(w, (0, -9.4, 0.0), (0, y1, z), 1, -0.38)
        paint_cord(t, 311, LEATHER_L, LEATHER_D)

    # ---- the stag-antler grip: an eight-sided post, a darker ring, a pearled burr, two brass rivets through it
    g = post(w, -3.0, 4, lambda c, s: paint_antler(c, s, rings=(2, 8, 13)), 320, s=0.1)
    burr = w.box(-1, 0.1, -1, 2, 1, 2, STEEL, inflate=0.2)
    paint_antler(burr, 330, burr=True)
    for x in (-1.0, 1.0):
        for y in (-1.8, -0.2):
            rv = w.box(x * 1.1 - 0.5, y - 0.5, -0.5, 1, 1, 1, BRASS, inflate=-0.3)
            paint_rivet(rv)
    mid = w.box(-1, -1.15, -1, 2, 1, 2, ANTLER, inflate=-0.12)  # a polished band round the middle
    paint_antler(mid, 340, rings=(1, 2))

    # ---- the brass bolster
    bol = w.box(-1, 1.0, -2, 2, 1, 4, BRASS, inflate=0.05)
    paint_brass(bol, 350)
    for f in (bol.right, bol.left):
        f.px(4, 2, BRASS_DD)
        f.px(11, 2, BRASS_DD)
    lip = w.box(-1, 1.95, -1.5, 2, 1, 3, BRASS, inflate=-0.35)
    paint_brass(lip, 351)

    knife_blade(w)
    return w


# ------------------------------------------------------------------ the flanged mace
HEAD, HEAD_L, HEAD_D = "#7a8492", "#c2cbd7", "#4f5866"  # the dull forged steel of the head


def paint_flange(c, seed, outer):
    """A steel flange: lit upper edge, dark lower edge, darkness down by the core, a bright polished outer end."""
    rnd = random.Random(seed)
    for k, f in enumerate((c.right, c.left)):
        W, H = f.w, f.h
        for ty in range(H):
            for tx in range(W):
                t = tx / max(1, W - 1) if k == 0 else 1 - tx / max(1, W - 1)
                col = mix(HEAD_D, HEAD, 0.4 + 0.6 * (1 - t)) if not outer else mix(HEAD, HEAD_L, 0.3)
                f.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.04, 0.04)))
        f.hline(0, HEAD_L)
        f.hline(1, mix(HEAD, HEAD_L, 0.5))
        f.hline(H - 1, STEEL_DD)
        f.hline(H - 2, HEAD_D)
        scuffs(f, rnd, 2, HEAD_L, STEEL_DD, rows=(2, max(3, H - 2)))
        if rnd.random() < 0.6:
            f.px(rnd.randrange(1, W - 1), rnd.randrange(2, H - 2), STEEL_DD)  # a dent
    for f in (c.front, c.back):
        f.fill(HEAD_L if outer else HEAD)
        f.noise(5, seed)
        f.hline(0, STEEL_L)
        f.hline(f.h - 1, HEAD_D)
        f.vline(0, HEAD)
        f.vline(f.w - 1, HEAD_D)
    c.top.fill(HEAD_L)
    c.bottom.fill(HEAD_D)


def paint_core(c, seed):
    """The steel core: a rolled sheen up the middle, a few hammer marks."""
    rnd = random.Random(seed)
    for f in c.sides:
        W, H = f.w, f.h
        for ty in range(H):
            for tx in range(W):
                u = tx / max(1, W - 1)
                col = HEAD_L if 0.3 < u < 0.42 else HEAD if u < 0.8 else HEAD_D
                f.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.04, 0.04)))
        f.hline(0, HEAD_L)
        f.hline(H - 1, HEAD_D)
        scuffs(f, rnd, 3, HEAD_L, STEEL_DD)
        for _ in range(3):
            f.px(rnd.randrange(W), rnd.randrange(1, H - 1), STEEL_DD)
    c.top.fill(HEAD_L)
    c.bottom.fill(HEAD_D)


def paint_spike(c, seed):
    for f in c.sides:
        f.fill(HEAD)
        f.noise(4, seed)
        f.vline(0, HEAD_L)
        f.vline(f.w - 1, HEAD_D)
    c.top.fill(WHITE_L if seed % 2 else HEAD_L)
    c.bottom.fill(HEAD_D)


def footmans_mace():
    w = Weapon("footman_mace", "heavy", res=4)
    HAFT0, HAFTL = -5.0, 12  # the ash haft runs from y -5 to 7

    # ---- the haft and its leather-wrapped grip, bound at each end with cord
    post(w, HAFT0, HAFTL, paint_ash, 401, s=-0.05)
    post(w, -4.0, 6, paint_wrap, 405, s=0.12)
    for y, seed in ((-4.35, 406), (1.85, 407)):
        r = ring(w, y, lambda c, s: paint_cord(c, s), seed, 0.05)
    for y in (-2.0, -0.2):  # raised turns of the wrap
        t = ring(w, y, paint_wrap, 410 + int(y * 3), 0.0)

    # ---- the end-knob: a small round iron ball on a neck, between a washer and a peened button
    washer = w.box(-1, -5.5, -1, 2, 1, 2, IRON, inflate=0.0)
    paint_iron(washer, 420)
    octagon(w, -7.6, 2, 2, paint_ball, 421, inflate=0.2, tip=-0.2)
    b = w.box(-0.5, -8.0, -0.5, 1, 1, 1, IRON, inflate=-0.1)
    paint_iron(b, 425)

    # ---- two iron langets strapping the haft below the head
    for i, x in enumerate((0.95, -0.95)):
        lang = w.box(x - 0.5, 2.0, -1.0, 1, 5, 2, IRON, inflate=-0.3)
        paint_iron(lang, 430 + i, bevel=False)
        for f in lang.sides:
            for ty in range(3, f.h, 7):
                f.px(f.w // 2, ty, IRON_L)
    # ---- the iron socket and collar
    octagon(w, 6.0, 2, 2, paint_iron_round, 440, inflate=0.3, tip=-0.2)
    for seed, (y, size, infl) in enumerate(((6.9, 2, 0.5), )):
        octagon(w, y, 1, size, paint_iron_round, 445, inflate=infl, tip=-0.2)
    collar = octagon(w, 7.7, 1, 3, paint_iron_round, 450, inflate=0.1, tip=-0.2)
    for f in collar[0].sides:
        f.px(2, 2, IRON_L)
        f.px(f.w - 3, 2, IRON_L)  # rivets

    # ---- the head: a steel core and six flanges, tall at the root and stepping down to a bright outer edge
    CY0, CH = 8.7, 6
    octagon(w, CY0, CH, 3, paint_core, 460, inflate=-0.1, tip=-0.15)
    yc = CY0 + CH / 2
    for k in range(6):
        ang = 60.0 * k
        for j, (h, r0, d, outer) in enumerate(((5, 1.0, 2, False), (3, 2.9, 1, True))):
            f = w.box(-0.5, yc - h / 2, r0, 1, h, d, STEEL, inflate=-0.05, rotation=(0, ang, 0), pivot=(0, yc, 0))
            paint_flange(f, 470 + 7 * k + j, outer)

    # ---- the small point on top: a short stepped spike
    octagon(w, CY0 + CH, 1, 2, paint_spike, 490, inflate=-0.1, tip=-0.2)
    sp = w.box(-0.5, CY0 + CH + 0.9, -0.5, 1, 1, 1, STEEL, inflate=-0.1)
    paint_spike(sp, 491)
    tp = w.box(-0.5, CY0 + CH + 1.8, -0.5, 1, 1, 1, STEEL, inflate=-0.32)
    paint_spike(tp, 493)
    w.tip = (0.0, CY0 + CH + 2.4, 0.0)
    return w


# ------------------------------------------------------------------ the brawler's knuckles
def paint_bandage(c, seed, base=(WRAP, WRAP_L, WRAP_D), diag=1):
    """A hand-wrap: strips of worn leather wound round on a slant, a dark seam and a pale worn edge on each turn."""
    col0, col1, colD = base
    rnd = random.Random(seed)
    for k, f in enumerate(c.sides):
        W, H = f.w, f.h
        for ty in range(H):
            for tx in range(W):
                p = (tx * diag + ty + k * 2) % 6
                col = colD if p == 0 else mix(col0, colD, 0.45) if p == 1 else col0 if p < 4 else col1 if p == 4 else mix(col0, col1, 0.5)
                f.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.03, 0.03)))
        for _ in range(max(1, W * H // 40)):  # fraying and dirt
            f.px(rnd.randrange(W), rnd.randrange(H), mix(col0, "#2a1a0c", 0.45) if rnd.random() < 0.5 else col1)
        f.hline(0, shade(col1, 0.95))
        f.hline(H - 1, colD)
    c.top.fill(col1)
    c.bottom.fill(colD)
    c.top.noise(5, seed)


def paint_plate(c, seed, rivets=True):
    """A small iron plate: a lit edge, a dark one, hammered grain and a rivet at each end."""
    paint_iron(c, seed)
    f = c.front  # the face turned away from the hand
    f.fill(IRON)
    f.noise(7, seed)
    f.hline(0, IRON_L)
    f.hline(f.h - 1, IRON_D)
    f.vline(0, IRON_L)
    f.vline(f.w - 1, IRON_D)
    if rivets:
        for x in (2, f.w - 3):
            f.px(x, f.h // 2, STEEL_L)
            f.px(x, f.h // 2 + 1, IRON_DD)
    rnd = random.Random(seed)
    for _ in range(3):
        f.px(rnd.randrange(1, f.w - 1), rnd.randrange(1, f.h - 1), IRON_L if rnd.random() < 0.5 else IRON_DD)


def paint_stud(c, seed):
    """A round iron stud, bright where it has hit things."""
    paint_ball(c, seed, spot=False)
    f = c.front
    f.fill(IRON_L)
    f.hline(f.h - 1, IRON)
    f.vline(f.w - 1, IRON)
    f.px(0, 0, STEEL_L)
    f.px(1, 0, STEEL_M)
    f.px(0, 1, STEEL_M)


def paint_buckle(c):
    """The buckle on the front of the strap: an iron frame round a window of leather, with its tongue across."""
    f = c.front
    W, H = f.w, f.h
    for ty in range(H):
        for tx in range(W):
            edge = tx < 2 or tx >= W - 2 or ty < 2 or ty >= H - 2
            f.px(tx, ty, shade(IRON_L if edge else LEATHER_D, 1.0))
    f.hline(0, STEEL_M)
    f.vline(0, STEEL_M)
    f.hline(H - 1, IRON_D)
    f.vline(W - 1, IRON_D)
    f.hline(H // 2, STEEL, 2, W - 2)  # the tongue
    f.px(W - 3, H // 2 - 1, STEEL)
    f.px(W - 3, H // 2 + 1, STEEL)
    for ff in (c.right, c.left, c.back, c.top, c.bottom):
        ff.fill(IRON)
        ff.noise(5, 8)
    c.top.fill(IRON_L)
    c.bottom.fill(IRON_D)


def brawler_knuckles():
    w = Weapon("brawler_knuckles", "fist", res=4)
    # the frame of weapons3d.gauntlets: the arm runs x -2..2, z -2..2, y -1.5..10.5, its end at the bottom; the knuckles
    # lie across that end on -z and the back of the hand faces -z too

    # ---- the hand-wrap: strips of worn leather wound round the hand in slightly uneven turns
    for i in range(4):
        y = -2.3 + i
        b = w.box(-2, y, -2, 4, 1, 4, WRAP, inflate=0.35 if i % 2 == 0 else 0.46)
        paint_bandage(b, 501 + i, diag=1 if i % 2 else -1)
    # a loose strip crossing the palm side, wound on a slant
    cross = w.box(-0.5, -1.7, 2.1, 1, 4, 1, WRAP, inflate=-0.35, rotation=(0, 0, 28), pivot=(0, 0.3, 2.3))
    paint_bandage(cross, 510, diag=1)

    # ---- the knuckle bar: iron across the end of the hand on -z, with a cheek wrapping each side, four studs on it
    bar = w.box(-2.5, -2.6, -3.0, 5, 1, 1, IRON, inflate=-0.05)
    paint_plate(bar, 520, rivets=False)
    for sgn, name in ((-1, "l"), (1, "r")):
        cheek = w.box(sgn * 2.25 - 0.5, -2.6, -2.1, 1, 1, 2, IRON, inflate=-0.05)
        paint_iron(cheek, 523 + sgn)
    for i, x in enumerate((-1.5, -0.5, 0.5, 1.5)):
        st = w.box(x - 0.5, -2.6, -3.7, 1, 1, 1, IRON, inflate=-0.05)
        paint_stud(st, 530 + i)

    # ---- small iron plates on the back of the hand, laid like shingles up the wrap
    for i, y in enumerate((-1.3, -0.25, 0.8)):
        pl = w.box(-1.5, y, -2.95, 3, 1, 1, IRON, inflate=-0.05, rotation=(-9, 0, 0), pivot=(0, y + 1, -2.4))
        paint_plate(pl, 540 + i)

    # ---- the wrist: a wide cuff of dark leather turns with a flared rim, a strap and its buckle
    for i, (y, infl) in enumerate(((1.9, 0.5), (2.9, 0.62), (3.9, 0.5))):
        cb = w.box(-2, y, -2, 4, 1, 4, LEATHER, inflate=infl)
        paint_bandage(cb, 550 + i, base=(LEATHER, LEATHER_L, LEATHER_D), diag=1 if i % 2 else -1)
    rim = w.box(-2, 4.9, -2, 4, 1, 4, LEATHER, inflate=0.42)
    paint_bandage(rim, 560, base=(LEATHER_L, "#9a6a3a", LEATHER), diag=-1)
    strap = w.box(-2, 3.05, -2, 4, 1, 4, LEATHER_L, inflate=0.72)
    paint_bandage(strap, 562, base=(LEATHER_L, "#9a6a3a", LEATHER), diag=1)
    for f in strap.sides:
        f.hline(0, LEATHER_D)
        f.hline(f.h - 1, LEATHER_D)
    bk = w.box(-1.5, 2.9, -3.0, 3, 2, 1, IRON, inflate=-0.08)
    paint_buckle(bk)
    tail = w.box(0.3, 3.15, -2.95, 2, 1, 1, LEATHER, inflate=-0.22)
    paint_cord(tail, 565, LEATHER_L, LEATHER_D)
    end = w.box(1.8, 3.15, -3.0, 1, 1, 1, LEATHER, inflate=-0.25, rotation=(0, 40, 0), pivot=(2.3, 3.65, -2.6))
    paint_cord(end, 566, LEATHER_L, LEATHER_D)
    for x in (-1.8, 1.8):  # rivets holding the strap
        rv = w.box(x - 0.5, 2.35, -2.0 - 0.45, 1, 1, 1, BRASS, inflate=-0.35)
        paint_rivet(rv)
    # ---- the knot where the hand-wrap is tied off on the outer side, with its two loose ends
    knot = w.box(-2.9, 1.0, -0.5, 1, 1, 1, WRAP, inflate=-0.1)
    paint_bandage(knot, 570)
    for z, ln, rz in ((-0.6, 3, 14), (0.5, 2, -10)):
        t = w.box(-2.95, 0.2 - ln + 1, z - 0.5, 1, ln, 1, WRAP, inflate=-0.3, rotation=(0, 0, rz), pivot=(-2.4, 1.2, z))
        paint_bandage(t, 571 + ln)
    w.tip = (0.0, -3.0, -3.0)
    return w


# ------------------------------------------------------------------ icons
def knife_icon():
    """A broad hunting knife: a clip-point steel blade with a bright edge, a brass bolster, an antler grip and a thong."""
    pal = {"L": "#f1f5fa", "S": "#b4bec9", "D": "#6a7482", "d": "#4a525f", "B": "#e6c25a", "b": "#ae8230",
           "A": "#ece3cc", "a": "#a8977a", "k": "#6f5f45", "R": "#7b5a34", "r": "#4f3820"}
    rows = [
        "................",
        "..............L.",
        ".............LS.",
        "............LSS.",
        "...........LSSD.",
        ".........LSSSD..",
        "........LSSSD...",
        ".......LSSSD....",
        "......LSSSD.....",
        "......LSSD......",
        ".....BBBBb......",
        "....BbbbB.......",
        "...AAAa.........",
        "..AbAak.........",
        ".AAAak..........",
        "RAkk............",
    ]
    return sprite16(rows, pal)


def mace_icon():
    """An ash-hafted flanged mace: a steel head of flanges round a core with a point on top, an iron collar, a leather grip."""
    pal = {"L": "#f1f5fa", "S": "#b4bec9", "M": "#8791a0", "D": "#5b6472", "i": "#60616e", "k": "#26262e",
           "A": "#e1cc9f", "a": "#a98658", "T": "#b08a5c", "t": "#5f3b1e", "r": "#3a2412"}
    head = [
        "...L...",
        "..LSD..",
        ".LSSSMD",
        "LSLkSMD",
        "LSSkSMD",
        ".SSkSMD",
        ".DMMMD.",
        "..ikki.",
    ]
    s = Sprite().stamp(head, pal, 7, 0)
    for i in range(2, 10):  # the haft, up and to the right: ash, with a leather-wrapped grip
        grip = 3 <= i <= 6
        s.px(i, 17 - i, pal["T"] if grip else pal["A"]).px(i + 1, 17 - i, pal["t"] if grip else pal["a"])
    for i in (4, 6):
        s.px(i, 17 - i, pal["r"])
    s.px(0, 15, "#80818e").px(1, 15, "#3b3b46").px(1, 14, "#60616e")  # the iron knob
    s.px(9, 8, pal["i"]).px(10, 8, pal["k"])  # the collar's foot
    return s.outline(0.35).img


def knuckles_icon():
    """A wrapped fist seen from the front: four studs on an iron knuckle bar, four fingers of leather wrap, small iron
    plates on the back of the hand and a narrower wrist strap with its buckle."""
    pal = {"L": "#f1f5fa", "S": "#b4bec9", "D": "#60616e", "d": "#3b3b46", "k": "#26262e",
           "W": "#a98152", "w": "#7d5a38", "v": "#3a2412", "P": "#c29a68", "t": "#5f3b1e", "T": "#3a2412", "B": "#e6c25a"}
    spec = [
        (3, "LS.LS.LS.LS"),
        (3, "SD.SD.SD.SD"),
        (2, "kDLDDLDDLDDk"),
        (2, "vWWvWWvWWvWWv"),
        (2, "vWPvWPvWPvWPv"),
        (2, "vwwvwwvwwvwwv"),
        (2, "vwwvwwvwwvwwv"),
        (3, "vwwwPwwwwwv"),
        (3, "vSLSSSSSLSv"),
        (3, "vddddddddddv"[:11]),
        (4, "kttPtttPk"),
        (4, "kTtBBtttk"),
        (4, "kTtBTtttk"),
        (4, "kTtttttTk"),
    ]
    rows = ["." * 16]
    for x0, text in spec:
        rows.append(("." * x0 + text).ljust(16, "."))
    rows.append("." * 16)
    return sprite16(rows, pal)


WEAPONS = {"hunters_knife": hunters_knife, "footman_mace": footmans_mace, "brawler_knuckles": brawler_knuckles}
ICONS = {"hunters_knife": knife_icon, "footman_mace": mace_icon, "brawler_knuckles": knuckles_icon}
