"""The legendary tier, part four: two finely painted 3D weapons (4 texels a unit) made from trophies of the new side
bosses, and their inventory icons. One step below the super-tier and god-tier arms.

  * Lash of the Dune Queen (whip, acid): a sand-gold carapace handle with bronze bands and an amber pommel gem; a
    lash of tapering, segmented amber carapace plates with a thin glowing venom vein, ending in a curved stinger whose
    tip glows venom-green, a few venom drops falling from it.
  * Wildheart, the Hunter's Falchion (blade, ice): a broad frost-steel falchion widening towards a clipped point, a
    frost-blue glowing edge and frost patterns, a great pale yeti fang as the spine at the blade's base, a crossguard
    of two curled troll tusks, a white yeti-fur grip and a pulsing green troll's-heart gem in the pommel.

Built in weapons3d's weapon frame (grip middle at the origin, up +Y, blade flats facing +-X).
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




def bevel(face_name, x, y, w, h):
    return None


# ================================================================== Lash of the Dune Queen
AMB, AMB_L, AMB_D, AMB_DD = "#d28a24", "#f4c25a", "#96560f", "#552e07"
SAND, SAND_L, SAND_D, SAND_DD = "#c89a4a", "#e0b866", "#8f6a2a", "#5a3f14"
BRZ, BRZ_L, BRZ_D, BRZ_DD = "#a8692a", "#dc9a4c", "#6e3f14", "#3e2108"
VEN, VEN_L, VEN_W, VEN_D = "#9cff3a", "#d6ff8c", "#f2ffd2", "#4fa81a"


def dune_queen_lash():
    w = FineWeapon("dune_queen_lash", "whip")
    rnd = random.Random(5511)

    # ---- the handle: sand-gold carapace plates, bronze bands, claws, an amber gem
    grip = w.box(-1, -3.5, -1, 2, 8, 2, SAND, inflate=-0.25)

    def gp(name, p, q, x, y):
        if name in ("top", "bottom"):
            return SAND_D
        r = y % 8
        col = SAND_L if r == 0 else SAND_DD if r == 7 else SAND_D if r == 6 else SAND
        if (x + (y // 8)) % 3 == 0 and r in (2, 3):
            col = mix(col, SAND_L, 0.35)  # chitin pores
        return jit(rnd, col, 5)
    paintw(w, grip, gp)

    def band(y, inf=0.22, h=1):
        c = w.box(-1, y, -1, 2, h, 2, BRZ, inflate=inf)
        flat(w, c, BRZ, 4, top=BRZ_L, bottom=BRZ_DD, seed=int(y * 7) % 11)
        shine(c, BRZ_L, BRZ_D)
        return c
    band(-3.6)
    band(0.0)
    band(3.7, 0.32)
    for yv in (-3.1, 0.5):  # bronze rivets
        for (x, z) in ((1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2)):
            rv = w.box(x - 0.5, yv - 0.5, z - 0.5, 1, 1, 1, BRZ_L, inflate=-0.3)
            flat(w, rv, BRZ_L, 3, top="#ffe0a0", seed=9)
    for sz in (-1, 1):  # amber studs on the top band
        am = w.box(-0.5, 3.7, sz * 1.15 - 0.5, 1, 1, 1, AMB_L, glow=True, inflate=-0.1)
        am.fill(AMB_L)
    # the pommel: a bronze cup around an amber gem, a short spur below
    cup = w.box(-1, -4.9, -1, 2, 1, 2, BRZ, inflate=0.45)
    flat(w, cup, BRZ, 4, top=BRZ_L, bottom=BRZ_DD, seed=3)
    shine(cup, BRZ_L, BRZ_D)
    gem = w.box(-1, -7.0, -1, 2, 2, 2, AMB, glow=True, inflate=0.0)

    def gemfn(name, p, q, x, y):
        f = getattr(gem, name)
        if name == "bottom":
            return AMB_D
        edge = x in (0, f.w - 1) or y in (0, f.h - 1)
        if edge:
            return AMB_D
        if 2 <= x <= 5 and 2 <= y <= 5:
            return ("glow", "#fff1b0" if 3 <= x <= 4 and 3 <= y <= 4 else AMB_L)
        return ("glow", AMB)
    paintw(w, gem, gemfn)
    for sz in (-1, 1):  # bronze claws holding the gem
        segp(w, (0, -5.2, sz * 1.3), (0, -7.4, sz * 1.1), 1,
             lambda name, u, x, y, P: BRZ_L if name == "top" else BRZ, inflate=-0.3, extra=0.1)
    # the queen's pincers: two curved claws rising from the top band either side of the lash's root
    for sz in (-1, 1):
        pts = [(sz * 1.2, 4.0), (sz * 2.0, 5.2), (sz * 2.1, 6.6), (sz * 1.5, 7.7)]
        for (za, ya), (zb, yb) in zip(pts, pts[1:]):
            def fn(name, u, x, y, P):
                if name == "top":
                    return SAND_L
                return mix(SAND_L, SAND_D, 0.25 + 0.45 * u) if y < 3 else SAND_D
            segp(w, (0, ya, za), (0, yb, zb), 1, fn, inflate=-0.1, extra=0.25, r0=0.5, r1=0.4)

    # ---- the lash: tapering, segmented amber plates curling down and back
    pos = [(4.4, 0.0)]  # (y, z) of the joints
    angle, y, z = 0.0, 4.4, 0.0
    N = 11
    plates = []
    for i in range(N):
        angle += 11 + 0.9 * i
        step = 1.9
        ny = y + step * math.cos(math.radians(angle))
        nz = z - step * math.sin(math.radians(angle)) * 0.6
        plates.append(((y, z), (ny, nz)))
        y, z = ny, nz
    for i, ((ya, za), (yb, zb)) in enumerate(plates):
        u0 = i / N
        infl = 0.3 - 0.8 * u0  # the plates thin out towards the stinger
        tt = 2

        def fn(name, u, x, yy, P, i=i):
            if name == "top":
                return AMB_L
            if name == "bottom":
                return AMB_DD
            f_h = 8
            row = yy % 8 if yy < 7 else yy  # shared seam pattern by texel row
            base = AMB
            if yy <= 1:
                base = AMB_L  # the plate's lit lip
            elif yy >= 6:
                base = AMB_D
            if name in ("back", "right"):
                base = shade(base, 0.88)
            if name in ("left", "right"):
                # a thin venom vein down the middle of each flat, dotted with brighter beads
                if x in (3, 4) and 1 <= yy <= 6:
                    return ("glow", VEN_L if (yy + i) % 3 == 0 else VEN)
                if x in (2, 5) and 1 <= yy <= 6:
                    return mix(base, VEN_D, 0.35)
            if hsh(x, yy, i) < 0.08:
                base = AMB_D
            return jit(rnd, base, 5)
        segp(w, (0, ya, za), (0, yb, zb), tt, fn, inflate=infl, extra=0.35)
        # the dark joint between plates, with a bone spine on every other one
        j = w.box(-1, yb - 0.25, zb - 1, 2, 1, 2, AMB_DD, inflate=infl - 0.2)
        flat(w, j, AMB_DD, 3, top=AMB_D, bottom=AMB_DD, seed=i)
    # small spines along the outer curve
    for i in range(1, N - 2):
        (ya, za), (yb, zb) = plates[i]
        d = np.array([yb - ya, zb - za])
        d /= np.linalg.norm(d)
        n = np.array([-d[1], d[0]])  # sideways in the y-z plane, away from the curl
        cy, cz = (ya + yb) / 2 + n[0] * 0.9, (za + zb) / 2 + n[1] * 0.9
        sp = w.box(-0.5, cy - 0.5, cz - 0.5, 1, 1, 1, SAND_L, inflate=-0.2)
        flat(w, sp, SAND_L, 3, top="#fff3c0", seed=i)

    # ---- the stinger: a curved barb hooking back up, tip and vein glowing venom-green
    (y0, z0) = plates[-1][1]
    path = [(y0, z0)]
    ang = math.degrees(math.atan2(-(plates[-1][1][1] - plates[-1][0][1]), plates[-1][1][0] - plates[-1][0][0]))
    for k in range(4):
        ang -= 22 + 9 * k  # curling back the other way, ever tighter
        path.append((path[-1][0] + 1.9 * math.cos(math.radians(ang)),
                     path[-1][1] - 1.9 * math.sin(math.radians(ang)) * 0.6))
    ns = len(path) - 1
    for k, ((ya, za), (yb, zb)) in enumerate(zip(path, path[1:])):
        r0, r1 = 1.0 - 0.17 * k, 1.0 - 0.2 * (k + 1)
        last = k == ns - 1

        def fn(name, u, x, yy, P, k=k, last=last):
            if name == "top":
                return ("glow", VEN_W) if last else AMB_L
            if name == "bottom":
                return AMB_DD
            if last or (k == ns - 2 and u > 0.6):
                return ("glow", VEN_W if u > 0.8 and x in (3, 4) else VEN)
            if x in (3, 4):
                return ("glow", VEN)
            return jit(rnd, AMB if yy % 8 else AMB_L, 5)
        segp(w, (0, ya, za), (0, yb, zb), 2, fn, inflate=-0.1, extra=0.25, r0=r0, r1=max(0.06, r1))
    tipy, tipz = path[-1]
    w.tip = (0.0, tipy, tipz)
    # venom drops falling from the stinger
    for (dy, dz, s) in ((-1.4, 0.3, 0.5), (-3.0, -0.2, 0.35), (-4.4, 0.4, 0.3)):
        d = w.box(-0.5, tipy + dy - 0.5, tipz + dz - 0.5, 1, 1, 1, VEN, glow=True, inflate=-0.5 + 0.12 * (0.5 - s),
                  rotation=(0, 0, 45), pivot=(0, tipy + dy, tipz + dz))
        d.fill(VEN_L)
    return w


# ================================================================== Wildheart
FS, FS_L, FS_D, FS_DD = "#d4e2ee", "#f4fbff", "#8aa2b8", "#516479"
FR, FR_L, FR_W = "#7fe0ff", "#c4f4ff", "#f2fdff"
FANG, FANG_L2, FANG_D, FANG_DD = "#ece6d6", "#fbf8ee", "#bdb4a0", "#847a66"
TUSK, TUSK_L, TUSK_D, TUSK_DD = "#e6d8a6", "#f8efc8", "#b0a068", "#6e6030"
WOOL, WOOL_L, WOOL_D = "#f4f6f8", "#ffffff", "#bcc4cc"
LEA, LEA_D = "#4a3a2c", "#2a1e14"
IRON, IRON_L, IRON_D = "#5a6672", "#8796a4", "#303a44"
HEART, HEART_L, HEART_W, HEART_D = "#6aff6a", "#b6ffb0", "#f0fff0", "#27b027"

BL_Y0, TIP = 3.0, 23.0
SPINE_Z = 1.5


def zhi(y):
    return SPINE_Z if y < 21.4 else SPINE_Z - 0.6 * (y - 21.4) / 1.6


def zlo(y):
    if y <= 17.5:
        return -0.9 - 1.8 * math.sin(max(0.0, y - 3.0) / 14.5 * math.pi / 2)
    return -2.7 + 3.6 * ((y - 17.5) / 5.5) ** 1.6


def inside(z, y):
    return BL_Y0 - 0.01 <= y <= TIP and zlo(y) <= z <= zhi(y)


EDGE_PATH = [(zlo(3.0 + k * 0.5), 3.0 + k * 0.5) for k in range(41)]
# frost ferns: (z, y) polylines on the flats
FERNS = [[(-0.3, 5.5), (-0.1, 8.0), (-0.4, 11.0), (-0.1, 14.0), (-0.3, 17.0), (0.0, 19.5)],
         [(-0.1, 8.0), (-1.0, 9.2)], [(-0.4, 11.0), (-1.3, 12.2)], [(-0.1, 14.0), (-1.1, 15.4)],
         [(-0.3, 11.0), (0.6, 12.0)], [(-0.1, 8.0), (0.7, 9.1)], [(-0.1, 14.0), (0.7, 15.1)]]


def wildheart_falchion():
    w = FineWeapon("wildheart_falchion", "blade")
    rnd = random.Random(7731)

    # ---- the blade: pale frost-steel, glowing frost-blue edge, fern patterns
    for k in range(10):
        y0 = BL_Y0 + 2 * k
        b = w.box(-0.5, y0, -3, 1, 2, 5, FS)

        def fn(name, p, q, x, yy, b=b):
            Y, z = p[1], p[2]
            if name in ("front", "back"):
                return CLEAR  # the box's own ends are not the blade's edge
            if name in ("top", "bottom"):
                probe = Y + (0.3 if name == "top" else -0.3)
                if not inside(z, Y) or inside(z, probe):
                    return CLEAR
                return ("glow", FR) if (Y > 17.5 or name == "top") else FS_D
            if not inside(z, Y):
                return CLEAR
            de = min(zlo(Y) - z if False else 9, 9)
            # distance to the cutting edge (lower belly and the clip), measured on the (z, y) plane
            d_edge = dist_to_path((z, Y), EDGE_PATH + [(zlo(Y2), Y2) for Y2 in (17.5 + 0.5 * m for m in range(12))])
            d_edge = min(d_edge, dist_to_path((z, Y), [(zhi(21.4), 21.4), (zhi(TIP), TIP)]))
            if d_edge < 0.27:
                return ("glow", FR_W if hsh(int(Y * 4), x) > 0.8 else FR)
            if d_edge < 0.5:
                return mix(FS_L, FR, 0.55)  # the frosted bevel
            ds = abs(z - zhi(Y))
            if ds < 0.3 and Y < 21.4:
                return FS_DD  # the dark back of the spine
            if ds < 0.55 and Y < 21.4:
                return FS_D
            t = (Y - 3) / 20.0
            base = mix(FS_L, FS, 0.35 + 0.65 * t)
            if name == "right":
                base = shade(base, 0.9)
            # a shallow fuller near the spine
            if 0.55 < ds < 0.85 and Y < 20:
                base = shade(base, 0.82)
            # frost ferns, fainter higher up
            for fi, fp in enumerate(FERNS):
                dd = dist_to_path((z, Y), fp)
                if dd < 0.14:
                    return ("glow", FR_L if fi == 0 else FR)
            # frost crystals creeping up from the root, speckles of hoar
            if Y < 9 and hsh(int(Y * 4), int(z * 4 + 20), 3) > 0.84 - 0.03 * (9 - Y):
                return ("glow", FR_L)
            if hsh(int(Y * 4), int(z * 4 + 20), 9 if name == "left" else 5) > 0.975:
                return ("glow", FR_W)
            return jit(rnd, base, 4)
        paintw(w, b, fn)
    w.tip = (0.0, TIP, 0.5)

    # ---- the ricasso / blade root: an iron-bound collar
    col = w.box(-1, 2.2, -2, 2, 1, 4, IRON, inflate=0.1)
    flat(w, col, IRON, 4, top=IRON_L, bottom=IRON_D, seed=4)
    shine(col, IRON_L, IRON_D)

    # ---- the spine: a great pale yeti fang curving up along the back of the blade
    fpts = [(2.0, 3.0), (2.5, 6.0), (2.45, 9.3), (2.1, 12.4), (1.55, 15.0)]
    for k, ((za, ya), (zb, yb)) in enumerate(zip(fpts, fpts[1:])):
        r0 = 1.0 - 0.17 * k
        r1 = 1.0 - 0.17 * (k + 1)

        def fn(name, u, x, yy, P, k=k):
            if name == "top":
                return FANG_L2
            if name == "bottom":
                return FANG_DD
            f_ridge = (x in (3, 4)) and name in ("left", "right")
            base = mix(FANG_L2, FANG, 0.4) if f_ridge else FANG if name in ("left", "front") else FANG_D
            if yy < 2:
                base = mix(base, FANG_L2, 0.4)
            if (name in ("left", "right")) and x in (1, 6) and hsh(yy, k, x) < 0.5:
                base = mix(base, FANG_D, 0.6)  # growth lines
            if k == 0 and (name in ("left", "right")) and 3 <= x <= 4 and yy % 4 == 1:
                return ("glow", FR)
            return jit(rnd, base, 4)
        segp(w, (0, ya, za), (0, yb, zb), 2, fn, extra=0.3, r0=r0, r1=max(0.15, r1))
    # the fang's root: a fur-and-iron cuff where it meets the guard
    cuff = w.box(-1, 3.0, 1.0, 2, 1, 2, IRON, inflate=0.3)
    flat(w, cuff, IRON, 4, top=IRON_L, bottom=IRON_D, seed=8)
    shine(cuff, IRON_L, IRON_D)

    # ---- the crossguard: two curled troll tusks
    def tusk(sz, pts, r_scale=1.0):
        n = len(pts) - 1
        for k, ((za, ya), (zb, yb)) in enumerate(zip(pts, pts[1:])):
            r0, r1 = (1.0 - 0.75 * k / n) * r_scale, (1.0 - 0.75 * (k + 1) / n) * r_scale

            def fn(name, u, x, yy, P, k=k):
                if name == "top":
                    return TUSK
                if name == "bottom":
                    return TUSK_DD
                base = TUSK_L if name in ("left", "front") and x in (2, 3, 4) else TUSK if name in ("left", "front") else TUSK_D
                if k == 0:
                    base = mix(base, TUSK_DD, 0.5 - 0.3 * u)
                if yy % 5 == 0 and k > 0:
                    base = mix(base, TUSK_D, 0.6)  # growth ridges
                return jit(rnd, base, 4)
            segp(w, (0, ya, za), (0, yb, zb), 2, fn, extra=0.3, r0=max(0.15, r0), r1=max(0.12, r1))
    tusk(-1, [(-0.8, 2.6), (-2.5, 2.1), (-4.0, 2.7), (-4.9, 4.2), (-4.7, 5.8)])
    tusk(1, [(0.8, 2.6), (2.5, 2.1), (4.0, 2.7), (4.9, 4.2), (4.7, 5.8)], 0.95)
    for sz in (-1, 1):  # a leather lashing where each tusk leaves the guard
        lash = w.box(-1, 1.9, sz * 1.1 - 0.5, 2, 2, 1, LEA, inflate=0.3)
        flat(w, lash, LEA, 4, top=LEA_D, bottom=LEA_D, seed=sz + 3)
        lash.front.hline(1, LEA_D)
    # frost-blue gem studs in the guard's centre
    for yv in (2.75,):
        g = w.box(-0.5, yv - 0.5, -0.5, 1, 1, 1, FR, glow=True, inflate=0.55)
        g.fill(FR)
        g.left.px(1, 1, FR_W)
        g.right.px(2, 2, FR_W)

    # ---- the grip: white yeti fur
    grip = w.box(-1, -4, -1, 2, 6, 2, WOOL, inflate=0.3)

    def fur(name, p, q, x, yy):
        if name in ("top", "bottom"):
            return WOOL_D
        col = WOOL_L if hsh(x, yy // 2, 1) > 0.45 else WOOL
        if yy % 4 == 3:
            col = WOOL_D  # the pelt's strands
        return jit(rnd, col, 5)
    paintw(w, grip, fur)
    for yv in (-3.5, -0.7):  # leather lashing over the fur
        s = w.box(-1, yv, -1, 2, 1, 2, LEA, inflate=0.1)
        flat(w, s, LEA, 4, top=LEA_D, bottom=LEA_D, seed=int(yv * 3) % 9)
    for (x, yv, z, tilt) in ((1.15, -2.3, 0.5, (0, 0, -25)), (-1.15, -0.1, -0.4, (0, 0, 25)),
                             (0.5, 0.6, 1.15, (25, 0, 0)), (-0.4, -2.9, -1.15, (-25, 0, 0)),
                             (1.15, 0.5, -0.3, (0, 0, -25))):
        t = w.box(x - 0.5, yv - 0.5, z - 0.5, 1, 1, 1, WOOL_L, inflate=-0.1, rotation=tilt, pivot=(x, yv, z))
        flat(w, t, WOOL_L, 4, bottom=WOOL_D, seed=5)

    # ---- the pommel: an iron cup holding the troll's heart, bone claws round it
    cup = w.box(-1, -5.3, -1, 2, 1, 2, IRON, inflate=0.45)
    flat(w, cup, IRON, 4, top=IRON_L, bottom=IRON_D, seed=6)
    shine(cup, IRON_L, IRON_D)
    heart = w.box(-1, -7.8, -1, 2, 2, 2, HEART, glow=True, inflate=0.3)

    def hf(name, p, q, x, yy):
        f = getattr(heart, name)
        if name == "bottom":
            return ("glow", HEART_D)
        if 2 <= x <= f.w - 3 and 2 <= yy <= f.h - 3:
            return ("glow", HEART_W if (x + yy) % 2 == 0 else HEART_L)  # the pulsing core
        # darker veins at the rim, the heart's ventricles
        if (x * 3 + yy * 5) % 7 == 0:
            return ("glow", HEART_D)
        return ("glow", HEART if (x + yy) % 3 else HEART_L)
    paintw(w, heart, hf)
    for sx, sz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        segp(w, (sx * 0.9, -5.5, sz * 0.9), (sx * 1.7, -7.2, sz * 1.7), 1,
             lambda name, u, x, y, P: TUSK_L if name == "top" else TUSK, inflate=-0.3, extra=0.1)
    # frost-crystal shards growing from the spine, and a ruff of fur at the guard
    for (z, yv, rot) in ((2.4, 10.5, (0, 0, 20)), (2.7, 8.0, (0, 0, -20)), (2.1, 13.0, (0, 0, 25)),
                         (2.6, 5.0, (0, 0, 15))):
        sh = w.box(-0.5, yv - 1, z - 0.5, 1, 2, 1, FR, glow=True, inflate=-0.25, rotation=(rot[2], 0, 0),
                   pivot=(0, yv, z))
        flat(w, sh, FR_L, 2, top=FR_W, bottom=FR, seed=2)
    for (x, z, rot) in ((1.0, -1.3, (0, 0, -35)), (-1.0, -1.2, (0, 0, 35)), (1.0, 0.8, (20, 0, -30)),
                        (-1.0, 0.9, (-20, 0, 30))):
        tf = w.box(x - 0.5, 1.1, z - 0.5, 1, 2, 1, WOOL_L, inflate=-0.1, rotation=rot, pivot=(x, 1.2, z))
        flat(w, tf, WOOL_L, 4, bottom=WOOL_D, seed=7)
    # iron ferrules on the tusks, studs on the collar, fur at the pommel, frost spikes at the point
    for (z, yv) in ((-0.9, 2.6), (0.9, 2.6)):
        fe = w.box(-1, yv - 0.5, z - 0.5, 2, 1, 1, IRON, inflate=0.2)
        flat(w, fe, IRON, 3, top=IRON_L, bottom=IRON_D, seed=3)
    for z in (-1.4, 1.4):
        st = w.box(-0.5, 2.2, z - 0.5, 1, 1, 1, IRON_L, inflate=0.25)
        flat(w, st, IRON_L, 3, top="#d0dce8", seed=5)
    for (x, z, rot) in ((1.0, 0.8, (0, 0, 30)), (-1.0, 0.8, (0, 0, -30)), (0.8, -1.0, (-25, 0, 0)),
                        (-0.8, -1.0, (25, 0, 0))):
        tf = w.box(x - 0.5, -4.3, z - 0.5, 1, 2, 1, WOOL_L, inflate=-0.1, rotation=rot, pivot=(x, -3.6, z))
        flat(w, tf, WOOL_L, 4, bottom=WOOL_D, seed=8)
    for (z, yv, r) in ((-2.4, 16.3, 30), (-1.5, 19.6, 25), (-2.8, 13.5, 35)):
        sp = w.box(-0.5, yv - 1, z - 0.5, 1, 2, 1, FR, glow=True, inflate=-0.3, rotation=(0, 0, r),
                   pivot=(0, yv, z))
        flat(w, sp, FR_L, 2, top=FR_W, seed=4)
    # tiny motes of frost in the air beside the blade
    for (x, yy, z) in ((1.0, 9.0, -2.4), (-1.0, 13.0, -3.4), (1.0, 18.0, -2.4)):
        m = w.box(x - 0.5, yy - 0.5, z - 0.5, 1, 1, 1, FR_W, glow=True, inflate=-0.4, rotation=(45, 0, 45),
                  pivot=(x, yy, z))
        m.fill(FR_W)
    return w


WEAPONS = {"dune_queen_lash": dune_queen_lash, "wildheart_falchion": wildheart_falchion}


# ------------------------------------------------------------------ icons
def dune_queen_lash_icon():
    """A sand-gold carapace handle with a bronze band and amber pommel; a lash of amber plates arcing up and over,
    a venom-green vein along it, ending in a hooked stinger with a glowing tip and a few drops."""
    s = Sprite()
    # the handle, lower left
    for i, (x, y) in enumerate(((1, 14), (2, 13), (3, 12), (4, 11))):
        s.px(x, y, SAND_L if i % 2 else SAND).px(x + 1, y, SAND_D)
    s.px(3, 12, BRZ_L).px(4, 12, BRZ)
    s.px(0, 15, AMB_L).px(1, 15, AMB).px(0, 14, AMB)
    s.px(5, 10, BRZ_L).px(6, 10, BRZ_D)
    # the lash: a thick arc of amber plates, a vein of venom, ending in a hooked stinger
    def bez(p0, c, p1, t):
        return tuple((1 - t) ** 2 * p0[k] + 2 * (1 - t) * t * c[k] + t * t * p1[k] for k in (0, 1))
    pts = [bez((5.5, 9.5), (5.5, 0.5), (11.5, 1.5), k / 17) for k in range(18)]
    pts += [bez((11.5, 1.5), (15.5, 2.5), (12.5, 8.5), k / 9) for k in range(1, 10)]
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        r = 0.95 if i < 20 else 0.5
        base = AMB_L if (i // 2) % 2 == 0 else AMB
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx * dx + dy * dy <= 1 + (1 if r > 0.9 else 0) * 0 and (r > 0.9 or (dx, dy) == (0, 0)):
                    c = base if (dx, dy) in ((0, 0), (0, -1), (-1, 0)) else AMB_D
                    s.px(round(x) + dx, round(y) + dy, c)
    for i, (x, y) in enumerate(pts):
        if i % 3 == 1 and i < 22:
            s.px(round(x), round(y), VEN)
        if i >= n - 4:
            s.px(round(x), round(y), VEN_W if i == n - 1 else VEN_L if i == n - 2 else VEN)
    s.px(10, 9, VEN).px(11, 11, VEN_L).px(9, 12, VEN_D)  # drops of venom
    return s.outline(0.32).img


def wildheart_falchion_icon():
    """A broad pale frost-steel falchion with a glowing frost-blue edge, a pale fang along its spine, a crossguard
    of two curled tusks, a white fur grip and a green troll's-heart pommel."""
    s = Sprite()
    for i in range(10):
        x, y = 6 + i, 9 - i
        wide = 2 <= i <= 8
        s.px(x, y, FR_L if i % 3 == 0 else FR)  # the glowing edge (upper left)
        s.px(x + 1, y, FS_L).px(x + 1, y + 1, FS_L if i % 2 else FS)
        if wide:
            s.px(x + 2, y + 1, FS).px(x + 2, y + 2, FS_D)
        if i in (3, 6):
            s.px(x + 1, y + 1, FR)  # frost pattern
            s.px(x + 1, y, FR_W)
    s.px(15, 0, FR_W).px(14, 0, FR)
    # the fang along the spine
    for i in range(6):
        s.px(9 + i, 12 - i, FANG_L2 if i % 2 else "#ffffff").px(10 + i, 12 - i, FANG_D)
    s.px(8, 12, FANG).px(15, 6, FANG_DD)
    # the tusks: curled up either side of the guard
    for (x, y) in ((3, 8), (4, 9), (5, 10), (6, 11)):
        s.px(x, y, TUSK if (x + y) % 2 else TUSK_L)
    s.px(2, 7, TUSK_L).px(2, 6, TUSK_D)
    s.px(7, 12, TUSK).px(8, 13, TUSK_L).px(9, 13, TUSK_D)
    # the fur grip and the green heart
    s.px(4, 12, WOOL_L).px(5, 11, WOOL).px(3, 13, WOOL).px(4, 13, WOOL_D).px(2, 14, WOOL_L).px(3, 14, WOOL_D)
    s.px(1, 15, HEART_L).px(0, 15, HEART).px(1, 14, HEART).px(0, 14, HEART_D)
    return s.outline(0.3).img


ICONS = {"dune_queen_lash": dune_queen_lash_icon, "wildheart_falchion": wildheart_falchion_icon}
