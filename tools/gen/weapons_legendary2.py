"""The legendary tier, second set: finely painted 3D weapons (4 texels a unit) and their inventory icons. They stand
one step below the super-tier and god-tier arms: finer than the old rare weapons, lighter than the grand legend ones.

  * Frostfang, the Winter Wolf's Dagger (dagger, ice): a curved blade carved from the fang of a great winter wolf,
    bone-white at the root and fading to glacial blue at the edge and the point, frost cracks glowing pale blue
    through it and little frost spikes along its back; a silver guard in the shape of a wolf's head with the blade
    coming out of its jaws (small glowing eyes), a grip wrapped in grey-white fur and a pommel of blue ice.
  * Starlit Rapier (blade, arcane): a slender duelling rapier of midnight-blue steel, tiny stars glowing along the
    blade like a night sky and a thin violet edge line; a swept hilt of silver-gilt (a knuckle bow arching round the
    hand, curling quillons and a scrolled side ring) and a violet star-shaped gem in the pommel.
  * Venomclaw Gauntlets (fist, acid): dark green-black scaled gauntlets, three curved bone claws over the knuckles
    tipped with glowing acid-green venom, two glowing venom vials set in the back of the hand and a cuff ringed
    with short spikes.

Built in weapons3d's weapon frame (the middle of the grip at the origin, up +Y, the flat of a blade facing +-X; the
fist's frame for the gauntlets). Single painted texels can glow here, not only whole boxes.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image

from modelkit import shade, mix, rgba
from weapons3d import Weapon, GLOW_ALPHA, GRIP
from icons import Sprite

CLEAR = (0, 0, 0, 0)


class FineWeapon(Weapon):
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
def _dir_rot(d):
    """The rotation (rx, ry, 0) that turns +Y onto the unit vector d (Bedrock's order: X, then Y)."""
    dx, dy, dz = d
    ax = math.acos(max(-1.0, min(1.0, dy)))
    if ax < 1e-4:
        return None
    ay = math.atan2(dx, dz)
    return (round(-math.degrees(ax), 3), round(math.degrees(ay), 3), 0)


def _rot_matrix(rx, ry, rz):
    """Bedrock cube rotation, as modelkit renders it: X and Z left-handed, Y right-handed."""
    ax, ay, az = math.radians(-rx), math.radians(ry), math.radians(-rz)
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    mx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    my = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    mz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return mz @ my @ mx


# Each face: the box corner its top-left texel sits at (0/1 per axis) and the directions of its u and v.
_FACES = {
    "front": ((0, 1, 0), (1, 0, 0), (0, -1, 0)),
    "back": ((1, 1, 1), (-1, 0, 0), (0, -1, 0)),
    "right": ((0, 1, 1), (0, 0, -1), (0, -1, 0)),
    "left": ((1, 1, 0), (0, 0, 1), (0, -1, 0)),
    "top": ((0, 1, 1), (1, 0, 0), (0, 0, -1)),
    "bottom": ((0, 0, 0), (1, 0, 0), (0, 0, 1)),
}
SIDES_X = ("right", "left")


def paintw(w, c, fn, faces=None):
    """Calls fn(face_name, p, q, x, y) for every texel of the box's faces: p is the point it covers in the weapon's
    frame (rotation applied), q the same before the box's rotation. A returned colour is painted (CLEAR cuts the
    texel out), ("glow", colour) paints a texel that glows; None leaves it."""
    infl = c.inflate
    o = [c.origin[i] - GRIP[i] - infl for i in range(3)]
    size = [c.size[i] + 2 * infl for i in range(3)]
    m = piv = None
    if c.rotation:
        m = _rot_matrix(*c.rotation)
        piv = np.array([c.pivot[i] - GRIP[i] for i in range(3)])
    for name, (corner, ua, va) in _FACES.items():
        if faces is not None and name not in faces:
            continue
        f = getattr(c, name)
        if f.w == 0 or f.h == 0:
            continue
        base = [o[i] + corner[i] * size[i] for i in range(3)]
        su = sum(abs(ua[i]) * size[i] for i in range(3)) / f.w
        sv = sum(abs(va[i]) * size[i] for i in range(3)) / f.h
        for y in range(f.h):
            for x in range(f.w):
                q = tuple(base[i] + ua[i] * (x + 0.5) * su + va[i] * (y + 0.5) * sv for i in range(3))
                p = q if m is None else tuple(m @ (np.array(q) - piv) + piv)
                col = fn(name, p, q, x, y)
                if col is None:
                    continue
                if isinstance(col, tuple) and len(col) == 2 and col[0] == "glow":
                    w.glow_px(c, f, x, y, col[1])
                else:
                    f.px(x, y, col)


def seg(w, p, q, t, color, glow=False, inflate=0.0, extra=0.2, noise=3):
    """A t x n x t box laid from p to q (centred on the middle, long enough to close the joints)."""
    p, q = np.array(p, float), np.array(q, float)
    d = q - p
    length = float(np.linalg.norm(d))
    n = max(1, math.ceil(length + extra - 2 * inflate - 1e-6))
    mid = (p + q) / 2
    rot = _dir_rot(d / length) if length > 1e-6 else None
    c = w.box(mid[0] - t / 2, mid[1] - n / 2, mid[2] - t / 2, t, n, t, color, glow=glow, inflate=inflate,
              noise=noise, rotation=rot, pivot=tuple(mid) if rot else None)
    c.seg_info = (p, q)
    return c


def segp(w, p, q, t, fn, glow=False, inflate=0.0, extra=0.2):
    """A segment painted by fn(face, u, x, y, P): u runs 0..1 from p to q, P is the texel's point in the frame."""
    c = seg(w, p, q, t, "#808080", glow=glow, inflate=inflate, extra=extra, noise=0)
    p0, p1 = np.array(p, float), np.array(q, float)
    d = p1 - p0
    L2 = float(d @ d)

    def g(name, P, q_, x, y):
        u = max(0.0, min(1.0, float((np.array(P) - p0) @ d) / L2))
        return fn(name, u, x, y, P)
    paintw(w, c, g)
    return c


def ramp(stops, t):
    """Colour along a list of (position, colour) stops."""
    t = max(stops[0][0], min(stops[-1][0], t))
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            return mix(c0, c1, 0 if t1 == t0 else (t - t0) / (t1 - t0))
    return rgba(stops[-1][1])


def hsh(*args):
    """A deterministic number in [0, 1) for integer arguments."""
    n = 0x9E3779B9
    for a in args:
        n = (n ^ (int(a) & 0xFFFFFFFF)) * 0x01000193 & 0xFFFFFFFF
        n ^= n >> 13
        n = n * 0x5BD1E995 & 0xFFFFFFFF
        n ^= n >> 15
    return n / 4294967296.0


def dist_to_path(pt, path):
    """Distance from pt = (z, y) to a polyline of (z, y) points."""
    best = 1e9
    px, py = pt
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(px - (ax + t * dx), py - (ay + t * dy)))
    return best


def jit(rnd, c, amount=7):
    d = rnd.randint(-amount, amount)
    c = rgba(c)
    return (max(0, min(255, c[0] + d)), max(0, min(255, c[1] + d)), max(0, min(255, c[2] + d)), 255)


def flat(w, c, color, noise=4, top=None, bottom=None, seed=0):
    """Paints every face of a box one colour with a little grain."""
    rnd = random.Random(seed)
    for i, f in enumerate(c.faces):
        for y in range(f.h):
            for x in range(f.w):
                f.px(x, y, jit(rnd, color, noise))
    if top:
        c.top.fill(top)
    if bottom:
        c.bottom.fill(bottom)
    return c


def shine(c, hi, lo, hi_rows=1, lo_rows=1):
    """A bright first row and a dark last row on the four sides: a rounded metal band."""
    for f in c.sides:
        for r in range(hi_rows):
            f.hline(r, hi)
        for r in range(lo_rows):
            f.hline(f.h - 1 - r, lo)


# ================================================================== Frostfang
BONE, BONE_L, BONE_D, BONE_DD = "#e9e4d8", "#fbf8ef", "#b9b2a2", "#857e70"
ICE, ICE_L, ICE_D, ICE_DD = "#8cc7ee", "#cbeeff", "#4d8dc4", "#2c5a92"
CRK_W, CRK, CRK_D = "#f6feff", "#c0ecff", "#82c8f2"
SILV, SILV_L, SILV_D, SILV_DD = "#c3cbd8", "#f2f6fb", "#7c8697", "#454c5b"
FUR, FUR_L, FUR_D, FUR_DD = "#cdd0d3", "#eceeef", "#8d949b", "#585d65"
EYE, EYE_W = "#7fd4ff", "#e6fbff"

FANG_Y0, FANG_L, FANG_CURVE = 3.0, 15.0, 3.0


def fang_zc(y):
    """The centre line of the fang: it leans away towards -Z as it climbs."""
    t = max(0.0, (y - FANG_Y0) / FANG_L)
    return -FANG_CURVE * t * t


# the frost cracks as (offset from the centre line, y) points
CRACKS = [[(0.3, 4.8), (-0.35, 6.2), (0.35, 7.7), (-0.4, 9.2), (0.2, 10.8), (-0.25, 12.3), (0.1, 13.6)],
          [(0.35, 7.7), (1.0, 8.4), (1.25, 9.6)], [(-0.4, 9.2), (-1.05, 9.9), (-1.2, 11.0)],
          [(0.2, 10.8), (0.8, 11.5)], [(0.3, 4.8), (1.0, 5.4), (1.2, 6.5)], [(-0.35, 6.2), (-1.0, 6.9)]]


def frostfang():
    w = FineWeapon("frostfang", "dagger")
    rnd = random.Random(2406)

    # ---- the pommel: a cluster of blue ice crystals under a silver cap
    def ice_gem(c, seed, hi=0.6):
        r = random.Random(seed)

        def fn(name, p, q, x, y):
            if name == "top":
                return ICE_L
            if name == "bottom":
                return ICE_DD
            f = getattr(c, name)
            t = y / max(1, f.h - 1)
            col = ramp([(0, ICE_L), (0.45, ICE), (1, ICE_D)], t)
            if name in ("right", "front"):
                col = shade(col, 1.12)
            if x == 0 and name != "left":
                col = shade(col, 0.82)
            if r.random() < 0.05:
                return ("glow", CRK)
            return col
        paintw(w, c, fn)

    cap = w.box(-1, -6, -1, 2, 1, 2, SILV, inflate=0.4)
    flat(w, cap, SILV, 4, top=SILV_L, bottom=SILV_DD, seed=1)
    shine(cap, SILV_L, SILV_D)
    for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):  # four silver claws round the crystal
        cl = seg(w, (sx * 0.95, -6.4, sz * 0.95), (sx * 1.0, -8.7, sz * 1.0), 1, SILV, inflate=-0.3, extra=0.1)
        flat(w, cl, SILV, 3, top=SILV_L, seed=3)
    main = w.box(-1, -9.0, -1, 2, 3, 2, ICE, inflate=-0.05, rotation=(0, 45, 0), pivot=(0, -7.5, 0))
    ice_gem(main, 11)
    low = w.box(-1, -10.2, -1, 2, 2, 2, ICE, inflate=-0.45, rotation=(0, 45, 0), pivot=(0, -9.2, 0))
    ice_gem(low, 12)
    pt = w.box(-1, -11.2, -1, 2, 2, 2, ICE, inflate=-0.8, rotation=(0, 45, 0), pivot=(0, -10.2, 0))
    ice_gem(pt, 13)
    for (dx, dz, ln, t) in ((1.5, 0.3, 2.0, 1), (-1.5, -0.4, 1.7, 1), (0.2, 1.6, 1.5, 1)):
        s = seg(w, (dx * 0.3, -7.3, dz * 0.3), (dx, -7.3 - ln * 0.4 + 0.0, dz), t, ICE, inflate=-0.25, extra=0.4)
        ice_gem(s, int(dx * 10 + 50))
    w.box(-0.5, -8.0, -0.5, 1, 1, 1, ICE_L, glow=True, inflate=-0.1)  # the cold heart of the crystal

    # ---- the grip: grey-white wolf fur bound with dark cord
    g = w.box(-1, -5, -1, 2, 5, 2, FUR, inflate=-0.2)

    def fur(name, p, q, x, y):
        if name == "top":
            return FUR_D
        if name == "bottom":
            return FUR_DD
        h = hsh(x, y, 5)
        if (x + y) % 7 == 0 or (x + y) % 7 == 1 and name in ("front", "back") and hsh(x, y, 9) > 0.4:
            return FUR_DD if (x + y) % 7 == 0 else FUR_D  # the cord winding up the grip
        col = ramp([(0, FUR_L), (0.5, FUR), (1, FUR_D)], h)
        if y % 3 == 1:
            col = shade(col, 0.93)
        if hsh(x, y // 2, 3) > 0.86:
            col = FUR_L  # a bright hair
        return col
    paintw(w, g, fur)
    for y, h in ((-5.35, 1), (-0.55, 1)):  # silver ferrules at either end
        b = w.box(-1, y, -1, 2, h, 2, SILV, inflate=0.3)
        flat(w, b, SILV, 3, top=SILV_L, bottom=SILV_DD, seed=int(y * 7) % 9)
        shine(b, SILV_L, SILV_D)
    # tufts of fur sticking out of the binding
    for z, x, dy in ((-0.9, 0.9, 1.8), (0.8, -0.9, 1.6), (0.9, 0.9, 1.4), (-0.8, -0.9, 1.7)):
        tuft = segp(w, (x * 0.9, -1.4 + dy * 0.0, z * 0.9), (x * 1.6, -2.9 - dy * 0.0, z * 1.5), 1,
                    lambda name, u, xx, yy, P: ramp([(0, FUR_L), (1, FUR_D)], u) if name != "top" else FUR_L,
                    inflate=-0.3, extra=0.1)

    # ---- the wolf's head, in profile along the blade: skull behind, the jaws open round the root of the fang
    skull = w.box(-1.5, 0.5, -2.5, 3, 2, 5, SILV, inflate=0.0)
    EYES = [(3, 2), (4, 2), (5, 3), (6, 3)]  # on the +Z half of the face, the eye slanting down towards the muzzle

    def sk(name, p, q, x, y):
        f = getattr(skull, name)
        if name == "top":
            return SILV_L if 3 < x < f.w - 4 else SILV
        if name == "bottom":
            return SILV_DD
        if name in ("front", "back"):
            return SILV_D if y < 4 else SILV_DD
        # the two flat faces: seen from either side the head's z runs the same way along the blade
        zz = p[2]
        u = (zz + 2.5) / 5.0  # 0 at the -Z side, 1 at the +Z side
        k = (u - 0.5)
        ex, ey = (int((0.78 - 0.0) * 19) if False else 0), 0
        # the eye sits at z about +1.0..+1.7 and low on the face
        if 0.62 < u < 0.82 and 1 <= y <= 3:
            if (u < 0.72 and y in (2, 3)) or (u >= 0.72 and y in (1, 2)):
                return ("glow", EYE_W if y == 2 else EYE)
        if 0.58 < u < 0.86 and 0 <= y <= 4:
            return SILV_DD  # the dark socket
        if y == 0:
            return SILV_L
        if y == f.h - 1:
            return SILV_D
        col = SILV if (int(u * 19) + y) % 5 else SILV_D  # engraved fur lines
        if y > 3 and (int(u * 19) * 2 + y) % 6 == 0:
            col = SILV_D
        return shade(col, 1.0 + 0.16 * (hsh(int(u * 19), y, 1) - 0.5))
    paintw(w, skull, sk)
    # the brow: a ridge over the eye
    brow = w.box(-1.2, 2.2, 0.6, 2, 1, 2, SILV, inflate=-0.1, rotation=(-24, 0, 0), pivot=(0, 2.5, 1.0))
    flat(w, brow, SILV, 3, top=SILV_L, bottom=SILV_DD, seed=7)
    brow.left.hline(0, SILV_L)
    brow.right.hline(0, SILV_L)
    for s in (-1, 1):
        # the jaws: the upper (+Z) and lower (-Z) jaw each side of the blade, a fang at each tip
        jaw = w.box(-1, 2.5, 1.5 if s > 0 else -2.5, 2, 2, 1, SILV, inflate=0.0)

        def jawp(name, p, q, x, y, jaw=jaw):
            f = getattr(jaw, name)
            if name == "top":
                return SILV_L
            if name == "bottom":
                return SILV_DD
            if name in SIDES_X:
                col = SILV_L if y == 0 else SILV if y < f.h - 3 else SILV_D
                if y >= f.h - 2 and x in (1, 2):
                    col = BONE_L  # the teeth
                return col
            return SILV_D if x else SILV
        paintw(w, jaw, jawp)
        fz = 2.0 * s
        fang = w.box(-0.5, 4.3, fz - 0.5, 1, 2, 1, BONE_L, inflate=-0.12, rotation=(s * 12, 0, 0), pivot=(0, 4.3, fz))
        flat(w, fang, BONE_L, 3, top="#ffffff", bottom=BONE_D, seed=3)
    for s in (-1, 1):  # a lower fang pointing in at the blade
        under = w.box(-0.5, 3.0, 1.0 * s - 0.5, 1, 2, 1, BONE_L, inflate=-0.3, rotation=(-s * 30, 0, 0),
                      pivot=(0, 3.2, 1.0 * s))
        flat(w, under, BONE_L, 2, top="#ffffff", seed=4)
    # the ears: a pair of pointed silver ears laid back from the top of the skull (the +Z side)
    for x in (-1.0, 1.0):
        e1 = segp(w, (x, 1.6, 2.1), (x, 0.9, 3.3), 1,
                  lambda name, u, xx, yy, P: SILV_L if name == "top" else SILV_DD if name == "bottom" else
                  (SILV if u < 0.8 else SILV_L), inflate=-0.1, extra=0.3)
        e2 = segp(w, (x, 1.0, 3.2), (x, 0.0, 3.9), 1,
                  lambda name, u, xx, yy, P: SILV_L if name == "top" else SILV_D if u > 0.6 else SILV, inflate=-0.3,
                  extra=0.2)
    # a collar of silver where the head meets the fur
    col = w.box(-1, -0.4, -1.5, 2, 1, 3, SILV, inflate=0.35)
    flat(w, col, SILV, 3, top=SILV_L, bottom=SILV_DD, seed=2)
    shine(col, SILV_L, SILV_D)
    # fur ruff behind the jaw: a few tufts swept back round the neck
    for z, dz in ((-2.0, -0.35), (-0.7, -0.1), (0.7, 0.1), (2.0, 0.35)):
        segp(w, (0.0, 0.7, z * 0.9), (0.0, -0.9, z * 0.9 + dz), 1,
             lambda name, u, x, y, P: ramp([(0, FUR_L), (1, FUR_D)], u) if name != "top" else FUR_L,
             inflate=-0.1, extra=0.2)

    # ---- the fang itself: slabs a unit high stepping up a curved outline, wide at the root and narrowing to the point
    INF = -0.15

    def hw(y):
        if y < 7.0:
            return 2.0 + 0.1 * (y - 3.0)
        return 2.4 * max(0.0, 1.0 - ((y - 7.0) / 11.0) ** 1.35)

    def zl(y):
        return fang_zc(y) - hw(y) * 0.95

    def zr(y):
        return fang_zc(y) + hw(y) * 1.05

    def blade_paint(cube, d):
        r = random.Random(int(cube.origin[1] * 10))
        zlo, zhi = cube.origin[2] - GRIP[2] - INF, cube.origin[2] - GRIP[2] + d + INF

        def fn(name, p, q, x, y):
            z, yy = p[2], p[1]
            a, b = zl(yy), zr(yy)
            if name == "front":
                return CLEAR if a - zlo > 0.3 else ICE_L
            if name == "back":
                return CLEAR if zhi - b > 0.3 else BONE_D
            if name in ("top", "bottom"):
                if z < a - 0.02 or z > b + 0.02:
                    return CLEAR
                return ICE_L if name == "top" else BONE_D
            if z < a or z > b:
                return CLEAR
            t = max(0.0, min(1.0, (yy - 3.0) / 14.6))
            u = (z - a) / max(0.4, b - a)  # 0 at the inner (-Z) edge, 1 at the back
            blue = max(0.0, min(1.0, t * 1.0 + (1 - u) * 0.85 - 0.32 + (r.random() - 0.5) * 0.12))
            col = mix(BONE if u > 0.45 else BONE_L, ICE_L if blue < 0.6 else ICE, min(1.0, blue * 1.15))
            if blue > 0.55:
                col = mix(col, ICE, (blue - 0.55) * 1.5)
            if blue > 0.92:
                col = mix(col, ICE_D, 0.25)
            if u > 0.86:
                col = mix(BONE_D, ICE_D, max(0.0, blue - 0.4) * 0.8)  # the thick back
            elif u < 0.14 or (z - a) < 0.3:
                col = mix(ICE_L, "#ffffff", 0.4) if t > 0.2 else mix(BONE_L, ICE_L, 0.4)  # the keen inner edge
            if abs(u - 0.55) < 0.06:
                col = shade(col, 0.92)  # a faint ridge
            dmin = 1e9
            for path in CRACKS:
                pts = [(fang_zc(yy_) + dz_, yy_) for dz_, yy_ in path]
                dmin = min(dmin, dist_to_path((z, yy), pts))
            if dmin < 0.11:
                return ("glow", CRK_W)
            if dmin < 0.2:
                return ("glow", CRK)
            if dmin < 0.29 and r.random() < 0.5:
                return ("glow", CRK_D)
            if r.random() < 0.05:
                col = shade(col, 1.07)
            return col
        paintw(w, cube, fn)

    y0s = [(2.85, 2), (4.55, 1), (5.25, 1)] + [(5.25 + 0.7 * k, 1) for k in range(1, 19)]
    for y0, h in y0s:
        if y0 > 17.4:
            break
        lo = min(zl(y0), zl(y0 + h)) - 0.1
        hi = max(zr(y0), zr(y0 + h)) + 0.1
        d = max(1, math.ceil(hi - lo - 2 * INF))
        mid = (lo + hi) / 2
        b = w.box(-0.5, y0, mid - d / 2, 1, h, d, BONE, inflate=INF)
        blade_paint(b, d)
    w.tip = (0.0, 18.0, fang_zc(18.0))

    # ---- frost spikes along the back of the fang
    for y, ln, lean in ((6.4, 2.4, 1.0), (8.9, 2.1, 1.0), (11.2, 1.8, 0.8), (13.4, 1.5, 0.6)):
        zb = zr(y) - 0.25
        segp(w, (0.0, y, zb), (0.0, y + ln * 0.55, zb + lean * ln * 0.8), 1,
             lambda name, u, x, yy, P: ("glow", CRK) if (u > 0.82 and name != "bottom") else
             ramp([(0, BONE_D), (0.3, ICE_L), (1, ICE)], u) if name != "top" else CRK_W,
             inflate=-0.12, extra=0.3)
    # a few small shards on the inner edge
    for y, ln in ((8.4, 1.3), (11.6, 1.1)):
        zb = zl(y) + 0.3
        segp(w, (0.0, y, zb), (0.0, y + ln * 0.6, zb - ln * 0.65), 1,
             lambda name, u, x, yy, P: ramp([(0, ICE_L), (1, ICE_D)], u) if name != "top" else CRK_W,
             inflate=-0.25, extra=0.2)
    # snow-motes drifting off the blade
    for (x, y, z) in ((1.2, 7.0, 3.6), (-1.1, 11.5, -3.2), (1.0, 14.8, -4.8), (-1.3, 5.5, 3.8), (0.9, 9.8, -2.5)):
        w.box(x - 0.5, y - 0.5, z - 0.5, 1, 1, 1, CRK, glow=True, inflate=-0.36, rotation=(30, 45, 0),
              pivot=(x, y, z))
    return w


# ================================================================== Starlit Rapier
MID, MID_L, MID_D, MID_DD = "#1e2a5c", "#32448a", "#111a3d", "#0a1029"
VIO, VIO_L, VIO_D = "#b684ff", "#e6d2ff", "#7a48e0"
STAR_W, STAR_B, STAR_G = "#fffbe6", "#cfe2ff", "#ffe9a0"
GILT, GILT_L, GILT_D, GILT_DD = "#d8bc72", "#f8e8a6", "#9a8038", "#5c4b1a"
LEAT, LEAT_D = "#2a1f55", "#150f33"
GEM, GEM_L, GEM_D = "#c48cff", "#f4e4ff", "#6a30d4"

RAP_ROWS = [(4, 2), (4, 2), (4, 2), (4, 2), (3, 1), (2, 1)]  # (height, width)
RAP_A, RAP_I = 3.4, -0.2


def starlit_rapier():
    w = FineWeapon("starlit_rapier", "blade")
    rnd = random.Random(8842)

    def gilt(c, seed=0, rim=True):
        flat(w, c, GILT, 4, top=GILT_L, bottom=GILT_DD, seed=seed)
        shine(c, GILT_L, GILT_D)
        return c

    def gilt_seg(p, q, t=1, inflate=-0.15, extra=0.25):
        def fn(name, u, x, y, P):
            if name == "top":
                return GILT_L
            if name == "bottom":
                return GILT_DD
            col = GILT_L if y == 0 else GILT_D if y >= 3 else GILT
            if name in ("front", "left"):
                col = mix(col, GILT_L, 0.25)
            if name in ("back", "right"):
                col = shade(col, 0.88)
            if hsh(x, y, int(P[1] * 3)) < 0.06:
                col = GILT_D
            return col
        return segp(w, p, q, t, fn, inflate=inflate, extra=extra)

    # ---- the blade: midnight-blue steel, a violet edge line along both edges, stars scattered over it
    y = RAP_A
    row_info = []
    for h, d in RAP_ROWS:
        row_info.append((y, h, d))
        y += h + 2 * RAP_I
    for ri, (y0, h, d) in enumerate(row_info):
        b = w.box(-0.5, y0 + RAP_I * 0 - 0.0, -d / 2, 1, h, d, MID, inflate=RAP_I)

        def fn(name, p, q, x, yy, b=b, d=d, ri=ri, y0=y0):
            f = getattr(b, name)
            if name == "top":
                return ("glow", VIO) if ri == len(row_info) - 1 else MID_L
            if name == "bottom":
                return MID_DD
            if name in ("front", "back"):
                return ("glow", VIO)  # the edge seen end on: the violet line
            W = f.w
            xx = x if name == "left" else W - 1 - x
            ex = min(xx, W - 1 - xx)
            Y = p[1]
            t = (Y - 4) / 18.0
            base = mix(MID, MID_D, 0.35 + 0.2 * t) if W > 4 else MID_D
            if ex == 0:
                return ("glow", VIO_L if hsh(xx, int(Y * 4)) > 0.7 else VIO)
            if ex == 1 and W > 4:
                return mix(MID_L, VIO_D, 0.35)  # the bevel catching the violet
            half = W / 2.0
            if W > 4 and abs(xx + 0.5 - half) < 0.6:
                base = MID_DD  # the shallow groove down the middle
            # a faint nebula: broad soft streaks of lighter blue
            neb = math.sin(Y * 1.1 + xx * 0.9) + 0.7 * math.sin(Y * 2.7 - xx * 1.3)
            if neb > 1.0:
                base = mix(base, MID_L, 0.35)
            # stars: bright pixels, a few with little crosses
            hh = hsh(int(Y * 4), xx, 77 + (1 if name == "left" else 2))
            if W > 4 and 1 < xx < W - 2:
                if hh > 0.9:
                    return ("glow", STAR_W)
                if hh > 0.845:
                    return ("glow", STAR_B)
                if hh > 0.825:
                    return ("glow", VIO_L)
            return base
        paintw(w, b, fn)
    # the larger stars, as little plus signs on the flats
    for yy, zc, side in ((8.2, 0.0, 1), (13.0, -0.1, -1), (17.0, 0.0, 1), (10.8, 0.1, -1), (20.0, 0.0, -1)):
        zc_x = 0
    TIP_Y = y + 0.4
    w.tip = (0.0, TIP_Y, 0.0)

    # ---- ricasso block with a gilt ferrule and a star engraved on it
    ric = w.box(-1, 3.0, -1.5, 2, 2, 3, GILT, inflate=0.1)
    gilt(ric, 3)
    for f in (ric.left, ric.right):
        f.hline(2, GILT_D)
        f.hline(f.h - 3, GILT_D)
        for (x, y_, c) in ((5, 3, GEM_L), (6, 3, GEM), (6, 2, GEM), (6, 4, GEM), (7, 3, GEM)):
            pass
    for f in (ric.left, ric.right):
        for (x, y_, c) in ((5, 4, "glow"), (6, 3, "glow"), (6, 4, "glow"), (6, 5, "glow"), (7, 4, "glow")):
            w.glow_px(ric, f, x, y_, VIO_L if (x, y_) == (6, 4) else VIO)
    cap = w.box(-0.5, 5.0, -1.0, 1, 1, 2, GILT, inflate=0.0)
    gilt(cap, 4)

    # ---- the grip: dark violet leather wound with gilt wire
    grip = w.box(-1, -4, -1, 2, 7, 2, LEAT, inflate=-0.3)

    def gp(name, p, q, x, yy):
        if name == "top":
            return LEAT_D
        if name == "bottom":
            return LEAT_D
        d = (x + yy) % 6
        if d == 0:
            return GILT_L if yy % 2 else GILT
        if d == 1:
            return GILT_D
        col = LEAT if (yy // 2) % 2 else shade(LEAT, 1.15)
        return jit(rnd, col, 5)
    paintw(w, grip, gp)
    for y_, inf in ((-4.3, 0.2), (2.45, 0.25)):
        c = w.box(-1, y_, -1, 2, 1, 2, GILT, inflate=inf)
        gilt(c, int(y_ * 3) % 7)

    # ---- the hilt: a guard block, a quillon bar, a knuckle bow arching round the hand, curling scrolls
    gb = w.box(-1.5, 3.0 + 0.2, -1.5, 3, 1, 3, GILT, inflate=0.0)
    gb.origin = gb.origin
    gilt(gb, 8)
    for f in (gb.left, gb.right):  # a violet stone set in each face of the guard
        for (x, y_) in ((5, 1), (6, 1), (5, 2), (6, 2)):
            pass
    zq = [(-3.4, 3.4), (-1.8, 3.1), (0.0, 3.3), (1.8, 3.1), (3.4, 3.5)]
    for (za, ya), (zb, yb) in zip(zq, zq[1:]):
        gilt_seg((0, ya, za), (0, yb, zb), 1, inflate=0.0, extra=0.4)
    for z in (-3.7, 3.7):  # bead finials on the quillon ends
        bead = w.box(-1, 3.0, z - 1, 2, 2, 2, GILT, inflate=-0.45, rotation=(0, 0, 0))
        flat(w, bead, GILT_L, 3, top="#ffffff", bottom=GILT_D, seed=2)
    # the knuckle bow: from the end of the quillon, out and down round the hand, to the pommel
    bow = [(-3.7, 3.4), (-4.3, 1.6), (-4.2, -0.6), (-3.4, -2.6), (-2.0, -4.0), (-0.9, -4.7)]
    for (za, ya), (zb, yb) in zip(bow, bow[1:]):
        gilt_seg((0, ya, za), (0, yb, zb), 1, inflate=-0.12, extra=0.3)
    for (z, yb) in ((-4.3, 0.6), (-3.8, -1.8)):  # small gilt studs along the bow
        st = w.box(-1, yb - 0.5, z - 0.5, 2, 1, 1, GILT_L, inflate=-0.22)
        flat(w, st, GILT_L, 2, top="#ffffff", seed=6)
    # the scroll curling up on the +Z side, a ring that closes back on the guard
    sc = [(3.7, 3.6), (4.3, 4.9), (3.7, 6.2), (2.4, 6.4), (1.7, 5.4), (1.9, 4.4)]
    for (za, ya), (zb, yb) in zip(sc, sc[1:]):
        gilt_seg((0, ya, za), (0, yb, zb), 1, inflate=-0.2, extra=0.25)
    # a smaller counter-scroll on the -Z side: the side ring of the guard
    sc2 = [(-1.6, 3.9), (-2.7, 5.0), (-2.2, 6.2), (-1.2, 6.3), (-0.9, 5.4)]
    for (za, ya), (zb, yb) in zip(sc2, sc2[1:]):
        gilt_seg((0, ya, za), (0, yb, zb), 1, inflate=-0.2, extra=0.25)
    for (z, yb) in ((2.4, 6.4), (-1.2, 6.3)):  # little violet stones at the scrolls' tips
        gm = w.box(-0.5, yb - 0.5, z - 0.5, 1, 1, 1, GEM, glow=True, inflate=-0.1)
        gm.fill(GEM_L)

    # ---- the pommel: a gilt cup holding a violet star-shaped gem
    pc = w.box(-1, -5.4, -1, 2, 1, 2, GILT, inflate=0.4)
    gilt(pc, 5)
    for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):  # four prongs
        pr = seg(w, (sx * 0.8, -6.0, sz * 0.8), (sx * 1.15, -7.9, sz * 1.15), 1, GILT, inflate=-0.35, extra=0.1)
        flat(w, pr, GILT, 3, top=GILT_L, seed=sx + 3 * sz)
    SY = -7.2  # the star's heart

    def star_bar(c, along):
        def fn(name, p, q, x, y):
            f = getattr(c, name)
            col = GEM_L if (x + y) % 5 == 0 and name in ("left", "right") else GEM
            if name in SIDES_X:
                cx, cy = f.w / 2, f.h / 2
                if abs(x + 0.5 - cx) < 1.2 and abs(y + 0.5 - cy) < 1.6:
                    return GEM_L
            return mix(GEM, GEM_D, 0.45) if name == "bottom" else col
        paintw(w, c, fn)
    vbar = w.box(-0.5, SY - 1.9, -0.5, 1, 4, 1, GEM, glow=True, inflate=-0.1)
    star_bar(vbar, "y")
    hbar = w.box(-0.5, SY - 0.5, -2.0, 1, 1, 4, GEM, glow=True, inflate=-0.1)
    star_bar(hbar, "z")
    for rot in ((45, 0, 0), (-45, 0, 0)):
        dg = w.box(-0.5, SY - 0.5, -1.0, 1, 1, 2, GEM, glow=True, inflate=-0.1, rotation=rot, pivot=(0, SY, 0))
        star_bar(dg, "z")
    core = w.box(-0.5, SY - 0.5, -0.5, 1, 1, 1, GEM_L, glow=True, inflate=0.1)
    core.fill(GEM_L)
    fin = w.box(-0.5, -10.2, -0.5, 1, 1, 1, GILT, inflate=-0.1)
    gilt(fin, 9)
    # tiny star-motes in the air beside the blade
    for (x, yy, z, col) in ((1.1, 9.0, 0.8, STAR_W), (-1.0, 14.0, -0.9, VIO_L), (0.9, 18.5, 0.7, STAR_B),
                            (-1.1, 6.8, 0.6, STAR_G), (1.0, 12.0, -1.0, STAR_B)):
        m = w.box(x - 0.5, yy - 0.5, z - 0.5, 1, 1, 1, col, glow=True, inflate=-0.38, rotation=(45, 0, 45),
                  pivot=(x, yy, z))
        m.fill(col)
    return w


# ================================================================== Venomclaw Gauntlets
SC, SC_L, SC_D, SC_DD = "#1f3328", "#3f6a4c", "#0f1b14", "#070d0a"
PLATE, PLATE_L, PLATE_D = "#2c3b33", "#51685a", "#141d18"
BN, BN_L, BN_D, BN_DD = "#e3d9bc", "#f8f1d8", "#a89d7c", "#6b6248"
AC, AC_L, AC_W, AC_D, AC_DD = "#7ee830", "#c3ff6a", "#f0ffc8", "#3fa818", "#1d6410"


def scales(x, y, ox=0, oy=0, base=SC, hi=SC_L, dark=SC_D, vein=False):
    """Overlapping scales like roof tiles: rimmed dark, lit at the top and along a keel."""
    X, Y = x + ox + 0.5, y + oy + 0.5
    r0 = int(Y // 4)
    for r in (r0 - 1, r0):
        off = 2 * (r % 2)
        c = round((X - off - 2) / 4) * 4 + off + 2
        for cc in (c - 4, c, c + 4):
            dx, dy = (X - cc) / 2.4, (Y - r * 4) / 4.6
            d = dx * dx + dy * dy
            if dy >= 0 and d <= 1:
                rim = 1 - math.sqrt(d)
                if rim < 0.16:
                    return SC_DD if not vein else ("glow", AC_DD)
                if rim < 0.3:
                    return dark
                if abs(dx) < 0.18:
                    return hi if dy < 0.55 else mix(base, hi, 0.4)
                if dx < -0.25 and dy < 0.5:
                    return mix(base, hi, 0.55)
                return base if dx < 0.3 else mix(base, dark, 0.4)
    return SC_DD


def venomclaw_gauntlets():
    w = FineWeapon("venomclaw_gauntlets", "fist")
    rnd = random.Random(4431)

    def scaled(c, ox=0, oy=0, trim=None, vein=0.0, bottom=SC_DD):
        def fn(name, p, q, x, y):
            f = getattr(c, name)
            if name == "top":
                return SC_D
            if name == "bottom":
                return bottom
            if trim and y >= f.h - 2:
                return trim[0] if y == f.h - 2 else trim[1]
            s = scales(x, y, ox, oy)
            if isinstance(s, tuple) and s[0] == "glow":
                return s if hsh(x, y, 5) < 0.5 else SC_DD
            if vein and hsh(x, y, 11) < vein and s == SC_DD:
                return ("glow", AC_D)
            return s
        paintw(w, c, fn)

    # ---- the hand: a shell of black-green scale over the back of the hand and knuckles
    hand = w.box(-2, -3, -2, 4, 3, 4, SC, inflate=0.55)
    scaled(hand, trim=(BN_D, SC_DD), vein=0.5)
    hand.bottom.fill(SC_D)
    for x in range(0, hand.bottom.w, 2):  # the fist's end: seamed plates
        hand.bottom.vline(x, SC_DD)
    # knuckle plates: three raised bosses of dark steel on the front, a bone ridge on each
    for xc in (-1.3, 0.0, 1.3):
        kb = w.box(xc - 0.5, -3.0, -3.05, 1, 2, 1, PLATE, inflate=0.0)

        def kp(name, p, q, x, y, kb=kb):
            f = getattr(kb, name)
            if name == "top":
                return PLATE_L
            if name == "bottom":
                return PLATE_D
            if name == "front":
                return BN if y < 3 else PLATE if y < 6 else PLATE_D
            return PLATE_L if y < 2 else PLATE if x else PLATE_D
        paintw(w, kb, kp)
    # ---- the bracer: two overlapping lames of scale up the forearm, then the cuff
    for k, (y0, hh, inf) in enumerate(((0.4, 2, 0.5), (2.0, 2, 0.58))):
        lame = w.box(-2, y0, -2, 4, hh, 4, SC, inflate=inf)
        scaled(lame, ox=k * 2, oy=1, trim=(PLATE_L, BN_D) if k == 0 else (BN, BN_D), vein=0.35)
        lame.bottom.fill(SC_DD)
    cuff = w.box(-3, 3.6, -3, 6, 1, 6, PLATE, inflate=0.0)

    def cf(name, p, q, x, y):
        f = getattr(cuff, name)
        if name == "top":
            return SC_DD if 2 < x < f.w - 3 and 2 < y < f.h - 3 else PLATE_L
        if name == "bottom":
            return SC_DD
        if y == 0:
            return PLATE_L
        if y == f.h - 1:
            return PLATE_D
        return PLATE if (x // 3) % 2 else shade(PLATE, 1.1)
    paintw(w, cuff, cf)
    # the ring of short spikes round the cuff
    pts = [(-2.4, -3.0), (0.0, -3.1), (2.4, -3.0), (3.1, 0.0), (2.4, 3.0), (0.0, 3.1), (-2.4, 3.0), (-3.1, 0.0)]
    for (px, pz) in pts:
        n = math.hypot(px, pz)
        ux, uz = px / n, pz / n
        sp = segp(w, (px, 4.4, pz), (px + ux * 1.4, 6.3, pz + uz * 1.4), 1,
                  lambda name, u, x, y, P: ramp([(0, BN_D), (0.4, BN), (1, BN_L)], u) if name != "bottom" else BN_DD,
                  inflate=-0.12, extra=0.2)
    # spurs swept back from the wrist
    for z in (-1.0, 1.0):
        segp(w, (-2.4, 2.0, z), (-3.7, 3.9, z * 1.25), 1,
             lambda name, u, x, y, P: ramp([(0, BN_D), (0.5, BN), (1, BN_L)], u), inflate=-0.12, extra=0.2)

    # ---- the back of the hand: a dorsal plate holding two glowing venom vials
    dp = w.box(-3, -3.0, -1, 1, 4, 2, PLATE, inflate=0.1)
    # the plate's flat face (-X) is 8 x 16 texels: gilt-less bone brackets and ribs
    def dpp(name, p, q, x, y):
        f = getattr(dp, name)
        if name == "top":
            return PLATE_L
        if name == "bottom":
            return PLATE_D
        if name in SIDES_X:
            return PLATE if (x + y) % 5 else PLATE_D
        return PLATE if (x + y) % 5 else PLATE_D
    paintw(w, dp, dpp)
    for z in (-1.0, 1.0):
        # the vial: a tube of glowing venom between a bone cap and a bone foot
        vial = w.box(-3.9, -2.3, z - 0.5, 1, 2, 1, AC, glow=True, inflate=0.05)

        def vp(name, p, q, x, y, vial=vial):
            f = getattr(vial, name)
            if name == "top":
                return AC_W
            if name == "bottom":
                return AC_D
            t = y / max(1, f.h - 1)
            col = ramp([(0, AC_L), (0.35, AC), (1, AC_D)], t)
            if name == "right":
                col = shade(col, 1.12)
            if x == 1 and name in ("right", "front"):
                col = AC_W  # the glass highlight
            if name == "right" and hsh(x, y, 4) > 0.82:
                col = AC_W  # a rising bubble
            return col
        paintw(w, vial, vp)
        cap = w.box(-3.9, -0.3, z - 0.5, 1, 1, 1, BN, inflate=0.18)
        flat(w, cap, BN, 3, top=BN_L, bottom=BN_D, seed=3)
        foot = w.box(-3.9, -3.2, z - 0.5, 1, 1, 1, BN_D, inflate=0.14)
        flat(w, foot, BN_D, 3, top=BN, seed=4)
        for ay in (-1.55, -0.85):  # glinting facets
            pass
    # ---- the three claws: curved bone, curling over and down from the knuckles, their tips alight with venom
    claw_paths = {
        -1.3: [(-2.5, -1.9), (-3.7, -1.55), (-5.0, -1.9), (-6.0, -2.8), (-6.5, -4.0)],
        0.0: [(-2.5, -2.0), (-3.9, -1.55), (-5.4, -1.85), (-6.5, -2.8), (-7.0, -4.2)],
        1.3: [(-2.5, -1.9), (-3.7, -1.55), (-5.0, -1.9), (-6.0, -2.8), (-6.5, -4.0)],
    }
    for xc, path in claw_paths.items():
        n = len(path) - 1
        for i, ((za, ya), (zb, yb)) in enumerate(zip(path, path[1:])):
            last = i == n - 1
            second = i == n - 2
            thick = 2 if i == 0 else 1
            infl = {0: -0.4, 1: -0.1, 2: -0.2, 3: -0.28}[i]

            def clp(name, u, x, y, P, i=i, last=last, second=second):
                tt = (i + u) / n
                if name == "top":
                    return BN_L
                if name == "bottom":
                    return BN_DD
                if tt > 0.62:
                    k = (tt - 0.62) / 0.38
                    g = ramp([(0, BN), (0.45, AC_L), (1, AC)], k)
                    if tt > 0.72:
                        return ("glow", AC_W if (tt > 0.93) else AC_L if hsh(x, y, 3) > 0.4 else AC)
                    return g
                col = ramp([(0, BN_D), (0.5, BN), (1, BN_L)], tt / 0.62)
                if name in ("left", "front") and x == 0:
                    col = BN_L
                if name in ("right", "back") and x >= 3:
                    col = BN_D
                if hsh(x, y, i) > 0.9:
                    col = BN_D  # a growth line in the bone
                return col
            segp(w, (xc, ya, za), (xc, yb, zb), thick, clp, inflate=infl, extra=0.25 if not last else 0.1,
                 glow=False)
    # the venom, dripping from the tips
    for (x, y, z, s) in ((0.0, -5.9, -7.2, 0.0), (-1.3, -5.2, -6.7, 0.0), (1.35, -6.5, -6.6, 0.0), (0.1, -7.3, -7.4, 0.0)):
        d = w.box(x - 0.5, y - 0.5, z - 0.5, 1, 1, 1, AC, glow=True, inflate=-0.34)
        d.fill(AC_L)
    w.tip = (0.0, -4.4, -7.0)
    # little spurs: bone knobs at the base of each claw
    for xc in (-1.3, 0.0, 1.3):
        kn = w.box(xc - 0.5, -2.65, -3.25, 1, 1, 1, BN, inflate=-0.1)
        flat(w, kn, BN, 3, top=BN_L, bottom=BN_D, seed=6)
    return w


WEAPONS = {"frostfang": frostfang, "starlit_rapier": starlit_rapier, "venomclaw_gauntlets": venomclaw_gauntlets}


# ------------------------------------------------------------------ icons
def frostfang_icon():
    s = Sprite()
    # the curved fang, rasterised from a centre line bending back to the point
    pts = []
    for k in range(41):
        t = k / 40
        x = 6.6 + 8.0 * t - 0.4 * t * t
        y = 9.0 - 8.0 * t - 1.6 * t * t * 0 - 2.0 * t * t * (-1)
        pts.append((x, y, t))
    for py in range(16):
        for px in range(16):
            cx, cy = px + 0.5, py + 0.5
            best = min(pts, key=lambda q: (q[0] - cx) ** 2 + (q[1] - cy) ** 2)
            d = math.hypot(best[0] - cx, best[1] - cy)
            t = best[2]
            hw = 1.65 * (1 - t) ** 0.8 + 0.3
            if d > hw or (t >= 0.999 and d > 0.5):
                continue
            side = (cx - best[0]) + (cy - best[1])  # > 0 on the lower right (the back)
            if d > hw - 0.7 and side > 0:
                col = BONE_D if t < 0.5 else ICE_D
            elif d > hw - 0.7:
                col = mix(ICE_L, "#ffffff", 0.3) if t > 0.2 else BONE_L
            else:
                col = mix(BONE_L, ICE, min(1.0, t * 1.2)) if side < 0 else mix(BONE, ICE_D, min(1.0, t * 1.0))
            s.px(px, py, col)
    for x, y, col in ((8, 8, CRK_W), (9, 7, CRK), (9, 6, CRK_W), (10, 5, CRK), (11, 4, CRK_W), (12, 3, CRK)):
        s.px(x, y, col)  # the frost cracks
    s.px(12, 6, ICE_L).px(11, 7, ICE_L)  # frost spikes on the back
    # the wolf-head guard
    s.stamp([
        ".sS...",
        "sSSSsS",
        "SeSsSe",
        "dsSSsd",
        ".dsSd.",
    ], {"s": SILV, "S": SILV_L, "d": SILV_D, "e": EYE_W}, 3, 8)
    # fur grip and an ice pommel
    for i in range(3):
        x, y = 3 - i, 12 + i
        s.px(x, y, FUR_L if i != 1 else FUR_D).px(x + 1, y - 1, FUR_D if i != 1 else FUR)
    s.px(1, 14, ICE_L).px(0, 14, ICE).px(0, 15, ICE_D).px(1, 15, ICE).px(2, 15, ICE_D)
    s.px(14, 8, CRK_W)  # a snow-mote
    return s.outline(0.32).img


def starlit_rapier_icon():
    s = Sprite()
    # the blade: two pixels wide, midnight blue with a violet edge, stars along it
    for i in range(12):
        x, y = 5 + i, 10 - i
        if i >= 10:
            s.px(x, y, MID_L)
            continue
        s.px(x, y, VIO if i % 3 else VIO_L)  # the lit edge, upper left
        s.px(x + 1, y, MID_L if i % 2 else MID)
        s.px(x, y + 1, MID_D)
    for x, y, col in ((8, 6, STAR_W), (11, 4, STAR_B), (13, 2, STAR_W), (9, 8, VIO_L), (12, 1, STAR_G), (14, 4, STAR_B)):
        s.px(x, y, col)
    # the swept hilt: quillon, scroll, knuckle bow and the grip
    s.stamp([
        "..gG..",
        ".g..G.",
        "..gG..",
    ], {"g": GILT, "G": GILT_L}, 3, 9)
    for i in range(8):
        x = 2 + (i * 5) // 8
        s.px(2 + i // 3, 9 + i // 1 - 1 if i < 5 else 12 + (i - 5) // 3, GILT_D)
    for i, (x, y) in enumerate(((3, 12), (4, 11), (5, 10))):
        pass
    s.px(4, 12, LEAT).px(3, 13, LEAT_D).px(4, 11, LEAT_D).px(5, 11, LEAT)  # the grip
    s.px(6, 9, GILT_L).px(7, 8, GILT).px(5, 10, GILT).px(4, 10, GILT_D).px(6, 10, GILT_D)  # the quillon bar
    s.px(2, 11, GILT).px(2, 12, GILT_D).px(2, 13, GILT).px(3, 14, GILT_D)  # the knuckle bow
    s.px(2, 8, GILT).px(3, 8, GILT_L)  # a scroll
    # the star gem in the pommel
    s.px(1, 14, GEM_L).px(0, 14, GEM).px(2, 14, GEM).px(1, 13, GEM).px(1, 15, GEM)
    return s.outline(0.3).img


def venomclaw_icon():
    s = Sprite()
    # the gauntlet: scaled cuff low left, the fist, three curved claws and glowing venom
    s.stamp([
        "..BB.B..",
        ".ccccccc",
        "cSSSsSSS",
        "cSsSSsSS",
        "dsSSsSSd",
        "dSsSSsSd",
        ".dddDDd.",
    ], {"B": BN, "c": PLATE_L, "S": SC_L, "s": SC, "d": SC_D, "D": SC_DD}, 0, 7)
    s.px(1, 8, BN_L).px(2, 7, BN_L).px(4, 7, BN)
    s.px(2, 10, AC_L).px(2, 11, AC).px(1, 10, AC)  # the venom vial on the back of the hand
    # claws curling up and out from the knuckles
    for k, (x0, y0) in enumerate(((7, 9), (7, 7), (7, 5))):
        pts = [(x0 + 1, y0 - 1), (x0 + 2, y0 - 2), (x0 + 3, y0 - 2 - (k == 0))]
        s.px(x0, y0, BN)
        for i, (x, y) in enumerate(pts):
            s.px(x, y, BN_L if i == 0 else BN)
    s.px(10, 5, BN).px(11, 4, AC_L)
    s.px(10, 7, BN).px(11, 6, AC_L).px(12, 6, AC)
    s.px(10, 3, BN).px(11, 2, AC_L).px(12, 1, AC_W)
    s.px(13, 4, AC).px(14, 2, AC_L).px(13, 7, AC_D)  # venom drops
    return s.outline(0.32).img


ICONS = {"frostfang": frostfang_icon, "starlit_rapier": starlit_rapier_icon, "venomclaw_gauntlets": venomclaw_icon}
