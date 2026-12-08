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


def segp(w, p, q, t, fn, glow=False, inflate=0.0, extra=0.2, r0=None, r1=None):
    """A segment painted by fn(face, u, x, y, P): u runs 0..1 from p to q, P is the texel's point in the frame.
    With r0, r1 the box is cut down to a taper: radius r0 at p, r1 at q (texels outside are left clear)."""
    c = seg(w, p, q, t, "#808080", glow=glow, inflate=inflate, extra=extra, noise=0)
    p0, p1 = np.array(p, float), np.array(q, float)
    d = p1 - p0
    L2 = float(d @ d)
    dn = d / math.sqrt(L2)

    mid = (p0 + p1) / 2

    def g(name, P, q_, x, y):
        v = np.array(P) - p0
        u = max(0.0, min(1.0, float(v @ d) / L2))
        if r0 is not None:
            if name in ("right", "left"):
                off = abs(q_[2] - mid[2])
            elif name in ("front", "back"):
                off = abs(q_[0] - mid[0])
            else:
                off = 0.0
                if name == "top" and r1 < 0.2:
                    return CLEAR
            if off > r0 + (r1 - r0) * u + 0.02:
                return CLEAR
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

    # ---- the wolf's head: a silver mask on both flats of the guard, forehead towards the grip and jaws round the
    # root of the blade. Eyes glow pale blue; ears lie flat at the lower corners.
    skull = w.box(-1.5, 0.4, -2.5, 3, 3, 5, SILV, inflate=0.0)
    # face texels: 20 wide (z -2.5..2.5), 12 tall (y 3.4 .. 0.4)

    def sk(name, p, q, x, y):
        f = getattr(skull, name)
        if name == "top":
            return SILV_L
        if name == "bottom":
            return SILV_DD
        if name in ("front", "back"):
            return SILV_D if y < 6 else SILV_DD
        z, yy = p[2], p[1]
        az = abs(z)
        # the face is upside down: ears at the bottom corners, the nose at the top, beside the blade's root.
        # the eyes slant, the inner end higher (angry once seen from the right way up)
        dz = az - 1.35
        ey = 1.85 - 0.45 * dz
        if abs(dz) < 0.58 and abs(yy - ey) < 0.2:
            return ("glow", EYE_W if abs(dz) < 0.2 else EYE)
        if abs(dz) < 0.85 and abs(yy - ey) < 0.45:
            return SILV_DD  # the dark socket
        # a heavy brow below each eye
        if abs(az - 1.3) < 0.95 and abs(yy - (ey - 0.75)) < 0.2:
            return SILV_L
        # the muzzle: the nose at the top
        if yy > 2.3 and az < 1.0:
            if yy > 2.75 and az < 0.5:
                return SILV_DD if yy > 3.0 else SILV_D
            return SILV_L if az < 0.6 else SILV
        if az < 0.3:
            return SILV_L  # the bridge of the nose running down between the eyes
        # cheek fur: short engraved lines sweeping outwards
        if az > 1.9 and yy < 2.6:
            return SILV_D if (int((yy + az * 1.3) * 4)) % 4 == 0 else SILV
        if yy > 3.1:
            return SILV_L
        col = SILV if int((yy + az * 0.8) * 4) % 5 else SILV_D
        return shade(col, 1.0 + 0.1 * (hsh(x, y, 2) - 0.5))
    paintw(w, skull, sk)
    for s in (-1, 1):
        # the jaws: upper and lower, each side of the blade, a fang at each tip
        jaw = w.box(-1, 3.4, 1.5 if s > 0 else -2.5, 2, 1, 1, SILV, inflate=0.0)
        flat(w, jaw, SILV, 3, top=SILV_L, bottom=SILV_DD, seed=5)
        for f in (jaw.left, jaw.right):
            f.hline(0, SILV_L)
        jw2 = w.box(-1, 4.4, 1.7 if s > 0 else -2.3, 2, 1, 1, SILV, inflate=-0.12)
        flat(w, jw2, SILV, 3, top=SILV_L, bottom=SILV_DD, seed=6)
        # a long fang curving in over the blade
        fz = 1.5 * s
        segp(w, (0, 3.9, fz * 1.25), (0, 5.6, fz * 0.95), 1,
             lambda name, u, x, y, P: BONE_L if name != "bottom" else BONE_D, inflate=-0.1, extra=0.2, r0=0.42, r1=0.05)
        # an ear laid flat at the lower corner of the mask, a pointed wedge swept out and down
        for x in (-1.0, 1.0):
            segp(w, (x, 1.4, s * 2.1), (x, -0.9, s * 3.7), 2,
                 lambda name, u, xx, yy, P: SILV_L if name == "top" else SILV_DD if name == "bottom" else
                 (SILV_D if (name in ("front", "back")) else (SILV_DD if 0.15 < u < 0.7 and abs(P[0]) > 0.3 else SILV)),
                 inflate=-0.4, extra=0.3, r0=1.05, r1=0.08)
    # a collar of silver where the head meets the fur, and a gem-less brow band on top of the head
    col = w.box(-1, -0.45, -1.5, 2, 1, 3, SILV, inflate=0.4)
    flat(w, col, SILV, 3, top=SILV_L, bottom=SILV_DD, seed=2)
    shine(col, SILV_L, SILV_D)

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
MID, MID_L, MID_D, MID_DD = "#25347a", "#3d52a6", "#16214f", "#0b1232"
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

    def gilt(c, seed=0):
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
                col = mix(col, GILT_L, 0.3)
            if name in ("back", "right"):
                col = shade(col, 0.86)
            if hsh(x, y, int(P[1] * 3)) < 0.06:
                col = GILT_D
            return col
        return segp(w, p, q, t, fn, inflate=inflate, extra=extra)

    def chain(path, **kw):
        for (za, ya), (zb, yb) in zip(path, path[1:]):
            gilt_seg((0, ya, za), (0, yb, zb), **kw)

    # ---- the blade: midnight-blue steel, a violet edge line along both edges, stars scattered over it
    TIP_Y = 22.4

    def hw(yv):
        return 0.8 if yv < 11.0 else max(0.1, 0.8 - 0.7 * (yv - 11.0) / (TIP_Y - 11.0))

    for k in range(12):
        y0 = 3.2 + 1.6 * k
        b = w.box(-0.5, y0, -1, 1, 2, 2, MID, inflate=RAP_I)

        def fn(name, p, q, x, yy, b=b, k=k):
            f = getattr(b, name)
            Y, z = p[1], p[2]
            if Y > TIP_Y + 0.05 and name not in ("top", "bottom"):
                return CLEAR
            if name in ("front", "back"):  # the edge seen end on: a thin violet line on a dark ground
                if abs(z) > hw(Y) + 0.2:
                    return CLEAR
                return ("glow", VIO) if 1 <= x <= 2 else MID_D
            if name in ("top", "bottom"):
                if abs(z) > hw(Y) + 0.02:
                    return CLEAR
                if name == "top":
                    return ("glow", VIO) if Y > TIP_Y - 0.3 else MID_L
                return MID_DD
            e = hw(Y) - abs(z)
            if e < 0:
                return CLEAR
            xx = x if name == "left" else f.w - 1 - x
            if e < 0.26:
                return ("glow", VIO_L if hsh(xx, int(Y * 4)) > 0.78 else VIO)
            t = (Y - 4) / 18.0
            if e < 0.5:
                return mix(MID_L, VIO_D, 0.3)  # the bevel catching the violet
            base = mix(MID_L, MID, 0.25 + 0.5 * t)
            if abs(z) < 0.13 and hw(Y) > 0.5:
                base = shade(base, 0.72)  # the shallow groove down the middle
            neb = math.sin(Y * 1.1 + z * 4.5) + 0.7 * math.sin(Y * 2.7 - z * 5.0)
            if neb > 1.0:
                base = mix(base, MID_L, 0.4)
            if e > 0.62:
                hh = hsh(int(Y * 4), int(z * 4 + 8), 77 + (1 if name == "left" else 2))
                if hh > 0.955:
                    return ("glow", STAR_W)
                if hh > 0.93:
                    return ("glow", STAR_B)
                if hh > 0.918:
                    return ("glow", VIO_L)
            return base
        paintw(w, b, fn)
    w.tip = (0.0, TIP_Y, 0.0)

    # ---- the ricasso: a short gilt block with a star engraved on it
    ric = w.box(-1, 3.0, -1, 2, 2, 2, GILT, inflate=0.15)
    gilt(ric, 3)
    for f in (ric.left, ric.right):
        f.hline(2, GILT_D)
        for (x, y_) in ((4, 4), (3, 5), (4, 5), (5, 5), (4, 6)):
            w.glow_px(ric, f, x, y_, VIO_L if (x, y_) == (4, 5) else VIO)

    # ---- the grip: dark violet leather wound with gilt wire
    grip = w.box(-1, -4, -1, 2, 7, 2, LEAT, inflate=-0.3)

    def gp(name, p, q, x, yy):
        if name in ("top", "bottom"):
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

    # ---- the hilt: a quillon, a knuckle bow arching round the hand and a swept ring
    chain([(-3.3, 3.3), (-1.7, 3.1), (0.0, 3.3), (1.7, 3.1), (3.3, 3.5)], inflate=0.0, extra=0.4)
    for z in (-3.7, 3.7):  # bead finials on the quillon ends
        bead = w.box(-1, 3.0, z - 1, 2, 2, 2, GILT, inflate=-0.45)
        flat(w, bead, GILT_L, 3, top="#ffffff", bottom=GILT_D, seed=2)
    chain([(-3.5, 3.4), (-4.3, 1.6), (-4.2, -0.6), (-3.4, -2.6), (-2.0, -4.0), (-0.9, -4.7)], inflate=-0.12, extra=0.3)
    for (z, yb) in ((-4.25, 0.6), (-3.75, -1.8)):  # small gilt studs along the bow
        st = w.box(-1, yb - 0.5, z - 0.5, 2, 1, 1, GILT_L, inflate=-0.22)
        flat(w, st, GILT_L, 2, top="#ffffff", seed=6)
    # the swept ring on the +Z side: a teardrop of gilt that closes back on the blade's root
    chain([(3.5, 3.6), (4.2, 4.8), (3.7, 6.0), (2.5, 6.5), (1.7, 5.7), (1.5, 4.5), (1.1, 3.7)], inflate=-0.2, extra=0.25)
    for (z, yb) in ((4.2, 4.8), (3.7, 6.0), (1.6, 5.3)):  # gilt beads along the ring
        bd = w.box(-1, yb - 0.5, z - 0.5, 2, 1, 1, GILT_L, inflate=-0.2)
        flat(w, bd, GILT_L, 2, top="#ffffff", seed=int(z * 3))
    for yb in (5.15, 2.2):  # filigree collars on the ricasso and below the guard
        cl = w.box(-1, yb, -1, 2, 1, 2, GILT, inflate=0.2)
        gilt(cl, int(yb * 2) % 5)
    # a short curl on the -Z side ending in a violet stone
    chain([(-3.4, 3.4), (-3.9, 4.6), (-3.3, 5.7)], inflate=-0.2, extra=0.25)
    for (z, yb) in ((-3.3, 5.9), (2.5, 6.7)):
        gm = w.box(-0.5, yb - 0.5, z - 0.5, 1, 1, 1, GEM, glow=True, inflate=-0.12)
        gm.fill(GEM)
        gm.left.px(1, 1, GEM_L)
        gm.right.px(1, 1, GEM_L)

    # ---- the pommel: a gilt cup holding a violet star-shaped gem
    pc = w.box(-1, -5.5, -1, 2, 1, 2, GILT, inflate=0.4)
    gilt(pc, 5)
    pc2 = w.box(-1, -6.4, -1, 2, 1, 2, GILT, inflate=-0.1)
    gilt(pc2, 6)
    SY = -9.0  # the star's heart

    def star_bar(c):
        def fn(name, p, q, x, y):
            f = getattr(c, name)
            if name in SIDES_X:
                cx, cy = f.w / 2, f.h / 2
                if abs(x + 0.5 - cx) < 1.3 and abs(y + 0.5 - cy) < 1.3:
                    return GEM_L
                if (x + y) % 4 == 0:
                    return GEM_L if hsh(x, y, 8) > 0.5 else GEM
            return mix(GEM, GEM_D, 0.5) if name == "bottom" else GEM
        paintw(w, c, fn)
    vbar = w.box(-0.5, SY - 2.5, -0.5, 1, 5, 1, GEM, glow=True, inflate=-0.12)
    star_bar(vbar)
    hbar = w.box(-0.5, SY - 0.5, -2.5, 1, 1, 5, GEM, glow=True, inflate=-0.12)
    star_bar(hbar)
    for rot in ((45, 0, 0), (-45, 0, 0)):
        dg = w.box(-0.5, SY - 0.5, -1.5, 1, 1, 3, GEM, glow=True, inflate=-0.12, rotation=rot, pivot=(0, SY, 0))
        star_bar(dg)
    core = w.box(-0.5, SY - 0.5, -0.5, 1, 1, 1, GEM_L, glow=True, inflate=0.2)
    core.fill(GEM_L)
    for sx in (-1, 1):  # a gilt claw either side holds the star to the cup
        segp(w, (sx * 0.6, -6.9, 0), (sx * 0.8, -8.4, 0), 1,
             lambda name, u, x, y, P: GILT if name not in ("top",) else GILT_L, inflate=-0.35, extra=0.1)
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


def scales(x, y, ox=0, oy=0, base=SC, hi=SC_L, dark=SC_D, seam=SC_DD):
    """Overlapping scales like roof tiles, 4 x 4 texels: lit along the top of each, dark below, each row half a scale
    over from the one above. Returns (colour, in_seam)."""
    r = (y + oy) // 4
    v = (y + oy) % 4
    u = (x + ox + 2 * (r % 2)) % 4
    if v == 3:
        return seam, True
    if v == 0:
        return (hi if u in (1, 2) else mix(base, hi, 0.45)), False
    if u == 0:
        return dark, False
    return (base if v == 1 else mix(base, dark, 0.45)), False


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
            col, in_seam = scales(x, y, ox + (x // 16) * 2, oy)
            if in_seam and vein and hsh(x, y, 11) < vein:
                return ("glow", AC_D if hsh(x, y, 4) > 0.3 else AC_DD)
            return jit(rnd, col, 4)
        paintw(w, c, fn)

    def bone_plate(c, seed):
        flat(w, c, BN, 3, top=BN_L, bottom=BN_D, seed=seed)
        shine(c, BN_L, BN_D)

    # ---- the hand: a shell of black-green scale over the back of the hand and the knuckles
    hand = w.box(-2, -3, -2, 4, 3, 4, SC, inflate=0.55)
    scaled(hand, trim=(BN_D, SC_DD), vein=0.22)
    hand.bottom.fill(SC_D)
    for x in range(0, hand.bottom.w, 4):  # the fist's end: seamed finger plates
        hand.bottom.vline(x, SC_DD)
    for y in range(0, hand.bottom.h, 6):
        hand.bottom.hline(y, SC_DD)
    # a dark steel knuckle guard across the front, ridged over each claw
    kguard = w.box(-2.2, -2.7, -3.15, 5, 2, 1, PLATE, inflate=-0.05)

    def kgp(name, p, q, x, y):
        f = getattr(kguard, name)
        if name == "top":
            return PLATE_L
        if name == "bottom":
            return PLATE_D
        if name == "front":
            return PLATE_L if y < 2 else PLATE if y < 5 else PLATE_D
        return PLATE if y < 4 else PLATE_D
    paintw(w, kguard, kgp)
    # ---- the bracer: two overlapping lames of scale up the forearm, then the cuff
    for k, (y0, hh, inf) in enumerate(((0.4, 2, 0.5), (2.0, 2, 0.6))):
        lame = w.box(-2, y0, -2, 4, hh, 4, SC, inflate=inf)
        scaled(lame, ox=k * 2, oy=1, trim=(BN_L, BN_D) if k == 0 else (PLATE_L, PLATE_D), vein=0.2)
        lame.bottom.fill(SC_DD)
    cuff = w.box(-3, 3.7, -3, 6, 1, 6, PLATE, inflate=0.0)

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
    # the ring of short spikes round the cuff, each a cone of bone leaning out
    pts = [(-2.5, -3.0), (0.0, -3.1), (2.5, -3.0), (3.1, 0.0), (2.5, 3.0), (0.0, 3.1), (-2.5, 3.0), (-3.1, 0.0)]
    for (px, pz) in pts:
        n = math.hypot(px, pz)
        ux, uz = px / n, pz / n
        segp(w, (px, 4.4, pz), (px + ux * 0.8, 6.0, pz + uz * 0.8), 2,
             lambda name, u, x, y, P: ramp([(0, BN_D), (0.4, BN), (1, BN_L)], u) if name != "bottom" else BN_DD,
             inflate=-0.5, extra=0.2, r0=0.55, r1=0.04)
    # spurs swept back from the wrist
    for z in (-1.0, 1.0):
        segp(w, (-2.4, 1.8, z), (-4.0, 3.6, z * 1.3), 1,
             lambda name, u, x, y, P: ramp([(0, BN_D), (0.5, BN), (1, BN_L)], u), inflate=-0.05, extra=0.2,
             r0=0.5, r1=0.05)

    # ---- the back of the hand: a dorsal plate holding two glowing venom vials
    dp = w.box(-3, -3.0, -2, 1, 4, 4, PLATE, inflate=0.0)

    def dpp(name, p, q, x, y):
        f = getattr(dp, name)
        if name == "top":
            return PLATE_L
        if name == "bottom":
            return PLATE_D
        if name in ("front", "back"):
            return PLATE_D
        if x == 0 or x == f.w - 1 or y == 0 or y >= f.h - 1:
            return PLATE_L if y == 0 else PLATE_D
        return PLATE if (x + y) % 6 else PLATE_D
    paintw(w, dp, dpp)
    for z in (-1.0, 1.0):
        vial = w.box(-4.0, -2.5, z - 0.5, 1, 3, 1, AC, glow=True, inflate=0.05)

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
                col = AC_W
            if name == "right" and hsh(x, y, 4) > 0.82:
                col = AC_W
            return col
        paintw(w, vial, vp)
        cap = w.box(-4.0, 0.55, z - 0.5, 1, 1, 1, BN, inflate=0.18)
        bone_plate(cap, 3)
        foot = w.box(-4.0, -3.3, z - 0.5, 1, 1, 1, BN_D, inflate=0.14)
        flat(w, foot, BN_D, 3, top=BN, seed=4)
    for z in (-2.0, 2.0):  # bone straps holding the vials' plate
        strap = w.box(-3.35, -1.5, z - 0.5, 1, 3, 1, BN, inflate=-0.2)
        flat(w, strap, BN_D, 3, top=BN, seed=2)

    # ---- the three claws: curved bone, curling over and down from the knuckles, their tips alight with venom
    CLAWS = [(-1.75, 1.2), (0.0, 1.0), (1.75, 1.2)]  # x of the root, spread at the tip
    base_path = [(-2.6, -1.8), (-3.9, -1.45), (-5.2, -1.9), (-6.3, -2.95), (-6.8, -4.4)]
    radii = [(0.9, 0.72), (0.72, 0.58), (0.58, 0.4), (0.4, 0.04)]
    for ci, (xc, spread) in enumerate(CLAWS):
        n = len(base_path) - 1
        for i, ((za, ya), (zb, yb)) in enumerate(zip(base_path, base_path[1:])):
            xa = xc * (1 + 0.1 * i)
            xb = xc * (1 + 0.1 * (i + 1)) + (0.18 * xc if i == n - 1 else 0)

            def clp(name, u, x, y, P, i=i):
                tt = (i + u) / n
                if name == "top":
                    return BN_L
                if name == "bottom":
                    return BN_DD
                if tt > 0.55:
                    k = (tt - 0.55) / 0.45
                    if tt > 0.66:
                        return ("glow", AC_W if tt > 0.94 else AC_L if hsh(x, y, 3) > 0.45 else AC)
                    return ramp([(0, BN), (1, AC_L)], k)
                col = ramp([(0, BN_D), (0.5, BN), (1, BN_L)], tt / 0.55)
                if name in ("left", "front") and x <= 1:
                    col = BN_L
                if name in ("right", "back") and x >= 6:
                    col = BN_D
                if hsh(x, y, i + 7 * ci) > 0.92:
                    col = BN_D
                return col
            segp(w, (xa, ya, za), (xb, yb, zb), 2, clp, inflate=-0.1, extra=0.35 if i < n - 1 else 0.15,
                 r0=radii[i][0], r1=radii[i][1])
        # a bone boss at the root of each claw
        kn = w.box(xc - 1, -2.9, -3.25, 2, 2, 1, BN, inflate=-0.12)
        bone_plate(kn, 6)
    # small barbs under each claw
    for xc, _sp in CLAWS:
        for (za, ya, zb, yb) in ((-4.6, -2.3, -4.35, -3.5), (-5.8, -3.3, -5.4, -4.4)):
            segp(w, (xc * 1.25, ya, za), (xc * 1.25, yb, zb), 1,
                 lambda name, u, x, y, P: ramp([(0, BN), (0.5, AC_L), (1, AC)], u) if name != "bottom" else AC,
                 inflate=-0.2, extra=0.15, r0=0.3, r1=0.03)
    # studs along the knuckle guard
    for xc, _sp in CLAWS:
        st = w.box(xc - 0.5, -1.2, -3.2, 1, 1, 1, BN, inflate=-0.12)
        bone_plate(st, 8)
    # side plates of scale on either side of the hand, rimmed in bone
    for z in (-1, 1):
        sp = w.box(-1.5, -2.8, 2.55 if z > 0 else -3.55, 3, 2, 1, SC, inflate=0.0)
        scaled(sp, oy=0, trim=(BN_L, BN_D))
    # venom feed-tubes running up the back of the forearm from the vials
    for z in (-1.0, 1.0):
        tube = w.box(-3.5, 0.8, z - 0.5, 1, 3, 1, AC, glow=True, inflate=-0.3)
        tube.fill(AC)
        tube.left.vline(1, AC_L)
        tube.right.vline(1, AC_L)
        j = w.box(-3.5, 3.6, z - 0.5, 1, 1, 1, BN, inflate=-0.05)
        bone_plate(j, 9)
    # small bone ridges along the back of the forearm
    for y in (1.0, 2.4):
        for z in (-1.9, 0.0, 1.9):
            segp(w, (-2.7, y, z), (-3.5, y + 0.9, z * 1.15), 1,
                 lambda name, u, x, yy, P: ramp([(0, BN_D), (1, BN_L)], u), inflate=-0.2, extra=0.1, r0=0.3, r1=0.04)
    # the venom, dripping from the tips
    for (x, y, z) in ((0.0, -5.9, -7.1), (-1.8, -5.5, -7.0), (1.9, -6.6, -6.9), (0.2, -7.4, -7.3)):
        d = w.box(x - 0.5, y - 0.5, z - 0.5, 1, 1, 1, AC, glow=True, inflate=-0.34)
        d.fill(AC_L)
    w.tip = (0.0, -4.6, -7.0)
    return w


WEAPONS = {"frostfang": frostfang, "starlit_rapier": starlit_rapier, "venomclaw_gauntlets": venomclaw_gauntlets}


# ------------------------------------------------------------------ icons
def _art(s, rows, pal, ox=0, oy=0):
    """Stamps rows of characters ('.' leaves the pixel) onto a sprite."""
    for j, line in enumerate(rows):
        for i, ch in enumerate(line):
            if ch != ".":
                s.px(ox + i, oy + j, pal[ch])
    return s


def frostfang_icon():
    """A curved fang of bone-white fading to glacial blue, frost cracks glowing in it and frost spikes on its back;
    a silver wolf's-head guard with pale eyes, a fur-wrapped grip and a pommel of blue ice."""
    s = Sprite()
    pal = {"W": BONE_L, "w": BONE, "b": BONE_D, "I": ICE_L, "i": ICE, "d": ICE_D, "C": CRK_W, "c": CRK,
           "S": SILV_L, "s": SILV, "t": SILV_D, "e": EYE_W, "F": FUR_L, "f": FUR, "g": FUR_D,
           "P": ICE_L, "p": ICE, "q": ICE_D}
    _art(s, [
        "................",
        "..............d.",
        ".............Id.",
        "............ICd.",
        "...........IiCd.",
        "..........IcCid.",
        ".........IWCcbd.",
        "........IwCwbb..",
        ".......wWwwb....",
    ], pal)
    _art(s, [
        "sSSSSs",
        "SetteS",
        "tsSSst",
        ".tsst.",
    ], pal, 5, 9)
    _art(s, [
        "Ff",
        ".g",
    ], pal, 3, 13)
    _art(s, [
        "Pp",
        "pq",
    ], pal, 1, 14)
    s.px(12, 7, ICE).px(14, 5, ICE_L).px(15, 3, CRK_W)  # frost spikes and a mote
    return s.outline(0.32).img


def starlit_rapier_icon():
    """A slender midnight-blue blade with a violet edge and stars along it, a swept gilt hilt (quillon, curling ring
    and knuckle bow) and a violet star gem at the pommel."""
    s = Sprite()
    for i in range(10):
        x, y = 6 + i, 9 - i
        s.px(x, y, MID_L if i % 2 else MID)
        s.px(x - 1, y, VIO if i % 3 else VIO_L)  # the lit edge, upper left
    for i, col in ((2, STAR_W), (5, STAR_B), (8, STAR_G)):
        s.px(6 + i, 9 - i, col)
    s.px(15, 0, VIO_L)
    for x, y in ((11, 6), (9, 3), (13, 5), (12, 2)):
        s.px(x, y, STAR_B if (x + y) % 2 else VIO_L)  # stars in the air round the blade
    # the grip, wound with gilt wire
    for i, (x, y) in enumerate(((5, 10), (4, 11), (3, 12), (2, 13))):
        s.px(x, y, LEAT).px(x - 1, y, LEAT_D if i % 2 else GILT_D)
    # the quillon, with bead ends, a curling ring above it and the knuckle bow below
    for (x, y, c) in ((3, 6, GILT_L), (4, 7, GILT), (5, 8, GILT_L), (6, 9, GILT), (7, 10, GILT), (8, 11, GILT_L),
                      (9, 12, GILT)):
        s.px(x, y, c)
    for (x, y, c) in ((2, 5, GILT), (3, 4, GILT_L), (4, 5, GILT_D)):
        s.px(x, y, c)  # the curling ring
    for (x, y) in ((9, 13), (8, 14), (6, 15), (4, 15)):
        s.px(x, y, GILT_D)  # the knuckle bow
    s.px(3, 14, GILT_D)
    # the star gem
    s.px(1, 14, GEM_L).px(0, 14, GEM).px(2, 14, GEM).px(1, 13, GEM).px(1, 15, GEM)
    return s.outline(0.3).img


def venomclaw_icon():
    """A black-green scaled gauntlet with a spiked cuff, a glowing venom vial on the back of the hand and three bone
    claws curling out from the knuckles, tipped with acid green."""
    s = Sprite()
    pal = {"c": PLATE_L, "p": PLATE, "S": SC_L, "s": SC, "d": SC_D, "D": SC_DD, "B": BN, "L": BN_L, "b": BN_D,
           "A": AC, "a": AC_L, "W": AC_W, "v": AC_D}
    # the cuff, lower left, ringed with bone spikes
    _art(s, [
        "B.B.....",
        "cpcpc...",
        "pSsSsp..",
        "pdSsdp..",
        "cpcpcp..",
        "B.B.B...",
    ], pal, 0, 9)
    # the hand: a block of scale, a bone ridge of knuckles along its front
    _art(s, [
        "..sSSsSs..",
        ".sSsdSsSd.",
        "sSdsSsdsSL",
        "dsSdsdSsdB",
        "sdsSdsSdsL",
        ".dDsDdsDd.",
    ], pal, 3, 6)
    s.px(3, 8, AC_L).px(3, 9, AC).px(4, 9, AC_D)  # the venom vial on the back of the hand
    s.px(2, 8, AC_D)
    # three claws curling out and up from the knuckles, the tips alight
    for path in (((13, 6), (13, 5), (14, 4), (14, 3), (15, 2)),
                 ((13, 8), (14, 7), (15, 6), (15, 5)),
                 ((13, 10), (14, 9), (15, 8), (15, 7))):
        n = len(path)
        for i, (x, y) in enumerate(path):
            s.px(x, y, BN_L if i == 0 else BN if i < n - 2 else AC_L if i == n - 2 else AC_W)
    s.px(15, 1, AC).px(12, 3, AC_L).px(15, 10, AC_D)  # drops of venom
    return s.outline(0.32).img


ICONS = {"frostfang": frostfang_icon, "starlit_rapier": starlit_rapier_icon, "venomclaw_gauntlets": venomclaw_icon}
