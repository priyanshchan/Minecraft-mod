"""A god-tier legendary arm, modelled finely (4 texels per model unit) and painted texel by texel.

* Raiju Fang, Dagger of the Thunder Beast (dagger, lightning): a large curved dagger whose blade is the fang of a
  huge beast - pale ivory, rounded and ridged, cracked through with glowing yellow-white lightning veins that
  turn pale blue where they branch out, its edges rimmed in storm-silver. A crossguard of dark storm-silver shaped
  as the thunder beast's head, its jaws open and biting the root of the fang: small fangs in both jaws, glowing
  eyes under a heavy brow, lightning marks on its cheeks, jagged horns swept back as one quillon and a forked
  chin-beard as the other, a ruff of fur round its neck. The hilt is wrapped in dark blue-grey fur under crossing
  leather straps, bound with silver bands, and the pommel holds a crackling storm orb in four silver claws.
  Small arcs and sparks of lightning float beside the blade and the orb.

An ordinary weapons3d.Weapon builder: WEAPONS maps the key to a function returning an unfinished Weapon, ICONS
the key to a function returning its 16x16 inventory sprite.

Painting works in the weapon's own frame: `_paint` hands every texel of a box's faces to a function together
with the point of the weapon it covers (after the box's rotation), so patterns run on unbroken across the many
boxes the curved fang is built from, and shapes are cut out of a box by leaving texels clear (the attachable's
material cuts clear texels out). A painter may return `Glow(colour)`: that single texel is then lit in the dark
like the glowing boxes.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image

from modelkit import rgba, shade, mix
from weapons3d import Weapon, GRIP, GLOW_ALPHA
from icons import Sprite

CLEAR = (0, 0, 0, 0)
RES = 4


# ------------------------------------------------------------------ painting kit
class Glow:
    """A colour returned by a painter for a texel that glows."""
    __slots__ = ("col",)

    def __init__(self, col):
        self.col = col


class GlowWeapon(Weapon):
    """A Weapon painted at 4 texels a unit whose single painted texels may glow (see `Glow`)."""

    def __init__(self, key, kind):
        super().__init__(key, kind, res=RES)

    def texture(self):
        img = super().texture()
        a = np.asarray(img).copy()
        k = self.model.res
        for b in self.model.bones:
            for c in b.cubes:
                for name, x, y in getattr(c, "glow_px", ()):
                    f = getattr(c, name)
                    X, Y = c.uv[0] * k + f.x + x, c.uv[1] * k + f.y + y
                    if a[Y, X, 3]:
                        a[Y, X, 3] = GLOW_ALPHA
        return Image.fromarray(a, "RGBA")


def _hash(*args):
    """A deterministic number in [0, 1) for integer arguments."""
    n = 0x9E3779B9
    for a in args:
        n = (n ^ (int(a) & 0xFFFFFFFF)) * 0x01000193 & 0xFFFFFFFF
        n ^= n >> 13
        n = n * 0x5BD1E995 & 0xFFFFFFFF
        n ^= n >> 15
    return n / 4294967296.0


def _rot_matrix(rx, ry, rz):
    """Bedrock cube rotation, as modelkit renders it: X and Z left-handed, Y right-handed."""
    ax, ay, az = math.radians(-rx), math.radians(ry), math.radians(-rz)
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    mx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    my = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    mz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return mz @ my @ mx


def _dir_rot(d):
    """The rotation (rx, ry, 0) that turns +Y onto the unit vector d."""
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    ax = math.acos(max(-1.0, min(1.0, float(d[1]))))
    if ax < 1e-4:
        return (0.0, 0.0, 0.0)
    ay = math.atan2(float(d[0]), float(d[2]))
    return (round(-math.degrees(ax), 3), round(math.degrees(ay), 3), 0.0)


# Each face: the box corner its top-left texel sits at (0/1 per axis) and the directions of its u and v.
_FACES = {
    "front": ((0, 1, 0), (1, 0, 0), (0, -1, 0)),
    "back": ((1, 1, 1), (-1, 0, 0), (0, -1, 0)),
    "right": ((0, 1, 1), (0, 0, -1), (0, -1, 0)),
    "left": ((1, 1, 0), (0, 0, 1), (0, -1, 0)),
    "top": ((0, 1, 1), (1, 0, 0), (0, 0, -1)),
    "bottom": ((0, 0, 0), (1, 0, 0), (0, 0, 1)),
}
SIDES_X = ("right", "left")  # the faces looking down -X and +X
SIDES_Z = ("front", "back")  # the faces looking down -Z and +Z


def _paint(c, fn, faces=None):
    """Calls fn(face, p, q, x, y) for every texel of the box's faces: p is the point it covers in the weapon's
    frame (rotation applied), q the same point before the box's rotation, (x, y) the texel in the face. A colour
    returned is painted (CLEAR cuts the texel out, Glow(colour) paints a lit texel); None leaves it."""
    k = c.res
    infl = c.inflate
    o = [c.origin[i] - GRIP[i] - infl for i in range(3)]
    size = [c.size[i] + 2 * infl for i in range(3)]
    m = piv = None
    if c.rotation:
        m = _rot_matrix(*c.rotation)
        piv = np.array([c.pivot[i] - GRIP[i] for i in range(3)])
    glow = getattr(c, "glow_px", None)
    if glow is None:
        glow = c.glow_px = []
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
                if isinstance(col, Glow):
                    f.px(x, y, col.col)
                    glow.append((name, x, y))
                else:
                    f.px(x, y, col)
    return c


def vbox(w, lo, size, color, inflate=0.0, glow=False, rotation=None, pivot=None, noise=0):
    """A box placed by its visible low corner (inflate already applied), sizes whole numbers."""
    x, y, z = (lo[i] + inflate for i in range(3))
    return w.box(x, y, z, size[0], size[1], size[2], color, glow=glow, inflate=inflate, noise=noise,
                 rotation=rotation, pivot=pivot)


def limb(w, start, dirs, seg, n_sec, inflate, r0, r1, colour, glow=False, overlap=0.12, point=True):
    """A tapering horn, claw, tooth or tuft: square-sectioned boxes chained end to end, each pointing along its
    own direction, their sides cut down from radius r0 at the root to r1 at the end. colour(face, u, x, y)
    paints a texel, u running 0..1 from root to end. Returns the end point."""
    p = np.array(start, float)
    vis = seg + 2 * inflate
    step = vis - overlap
    total = step * len(dirs) + overlap
    half = (n_sec + 2 * inflate) / 2
    last = len(dirs) - 1
    for k, d in enumerate(dirs):
        rot = _dir_rot(d)
        piv = tuple(float(v) for v in p)
        c = vbox(w, (p[0] - half, p[1] - overlap, p[2] - half), (n_sec, seg, n_sec), "#808080", inflate=inflate,
                 glow=glow, rotation=rot if any(rot) else None, pivot=piv if any(rot) else None)

        def fn(f, P, q, x, y, k=k, piv=piv):
            a = k * step + (q[1] - piv[1]) + overlap
            u = max(0.0, min(1.0, a / total))
            r = r0 + (r1 - r0) * u
            if f in SIDES_X:
                off = abs(q[2] - piv[2])
            elif f in SIDES_Z:
                off = abs(q[0] - piv[0])
            else:
                if f == "top" and k == last and point and r1 < 0.2:
                    return CLEAR
                off = max(abs(q[0] - piv[0]), abs(q[2] - piv[2]))
            if off > r + 0.015:
                return CLEAR
            return colour(f, u, x, y)
        _paint(c, fn)
        p = p + _rot_matrix(*rot) @ np.array((0.0, step, 0.0))
    return p


def spike(w, start, d, length, r0, colour, r1=0.02):
    """A single tapering spike `length` long from `start` along d. Returns its end."""
    seg = max(1, int(math.floor(2 + length - 2 * r0 - 0.05)))
    inflate = (length - seg) / 2
    return limb(w, start, [d], seg, 2, inflate, r0, r1, colour, overlap=0.0)


def _ramp(stops, t):
    """Colour along a list of (position, colour) stops."""
    t = max(stops[0][0], min(stops[-1][0], t))
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            return mix(c0, c1, 0 if t1 == t0 else (t - t0) / (t1 - t0))
    return rgba(stops[-1][1])


class Spine:
    """A polyline in the y-z plane and coordinates measured from it: s along it, t away from it to its -Z side
    (for a line running up +Y)."""

    def __init__(self, pts):
        self.pts = [np.array(p, float) for p in pts]
        self.s0 = [0.0]
        for a, b in zip(self.pts, self.pts[1:]):
            self.s0.append(self.s0[-1] + float(np.linalg.norm(b - a)))
        self.length = self.s0[-1]

    def st(self, y, z):
        p = np.array((y, z), float)
        best = None
        n = len(self.pts) - 1
        for i in range(n):
            a, b = self.pts[i], self.pts[i + 1]
            d = b - a
            L = float(np.linalg.norm(d))
            u = d / L
            along = float(np.dot(p - a, u))
            lo = -1e9 if i == 0 else 0.0
            hi = 1e9 if i == n - 1 else L
            cl = max(lo, min(hi, along))
            q = a + u * cl
            dist = float(np.linalg.norm(p - q))
            if best is None or dist < best[0] - 1e-9:
                nrm = np.array((u[1], -u[0]))
                best = (dist, self.s0[i] + cl, float(np.dot(p - a, nrm)))
        return best[1], best[2]

    def at(self, s):
        """The point and the unit direction of the line at s."""
        s = max(0.0, min(self.length, s))
        for i in range(len(self.pts) - 1):
            if s <= self.s0[i + 1] + 1e-9 or i == len(self.pts) - 2:
                a, b = self.pts[i], self.pts[i + 1]
                d = (b - a) / np.linalg.norm(b - a)
                return a + d * (s - self.s0[i]), d
        raise AssertionError


def _seg_dist(px, py, ax, ay, bx, by):
    """Distance from a point to a segment, and how far along it (0..1) the nearest point lies."""
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    qx, qy = ax + dx * t, ay + dy * t
    return math.hypot(px - qx, py - qy), t


# ------------------------------------------------------------------ palette
IV_DD, IV_D, IV_M, IV, IV_L, IV_W = "#6f6552", "#a39780", "#c8bd9f", "#e0d7bd", "#f2ecda", "#fffcf0"
SS_DD, SS_D, SS, SS_L, SS_W = "#2b303d", "#4c5466", "#7f899c", "#bac4d6", "#eaf0f9"  # storm-silver
GD_DD, GD_D, GD, GD_M, GD_L = "#14171f", "#262b38", "#394154", "#545e78", "#8590ad"  # dark storm-silver
LT_W, LT_Y, LT_YD, LT_B, LT_BD = "#fffbe8", "#fff09a", "#e6c24a", "#bfe2ff", "#78b0ff"  # lightning
FUR_DD, FUR_D, FUR, FUR_M, FUR_L = "#141922", "#212a36", "#323e4e", "#4a586b", "#71829a"
LEA_D, LEA, LEA_L = "#171b24", "#2a303c", "#434b5b"
ORB_D, ORB, ORB_M = "#2a4aa8", "#4f7ae6", "#8fb4ff"

# ------------------------------------------------------------------ the fang
FANG_Y0 = 2.75  # where the fang's centre line starts (inside the beast's mouth)
FANG_L = 14.7  # the length of its centre line
FANG_BEND = 2.7  # how far the curve carries the point back (towards -Z)
STEP = 1.05  # each piece of the curved fang


def _fang_spine():
    pts = [np.array((FANG_Y0, 0.15))]
    n = int(round(FANG_L / STEP))
    for i in range(n):
        s = (i + 0.5) * STEP
        slope = 2.4 * FANG_BEND * s ** 1.4 / FANG_L ** 2.4
        a = math.atan(slope)
        pts.append(pts[-1] + STEP * np.array((math.cos(a), -math.sin(a))))
    return Spine(pts)


def _half_width(s, side):
    """Half the fang's width at s along its centre line, on the +Z (side > 0, the convex cutting edge) or -Z
    side: a swelling root, then a long taper to the point that bellies out on the convex side."""
    L = FANG_L
    if s < 0 or s > L:
        return 0.0
    root = 1.28 + 0.12 * math.sin(min(1.0, s / 2.2) * math.pi * 0.5)
    u = max(0.0, (s - 2.2) / (L - 2.2))
    if side > 0:
        k = (1 - u) ** 0.72 * (1 + 0.1 * math.sin(u * math.pi))
    else:
        k = (1 - u) ** 0.95
    return root * k


def _veins(seed=5):
    """The lightning cracks through the fang, as segments in (s, d) with a strength 0..1 (1 at the trunk): a
    bold zigzag trunk up the middle of the fang and a few forks running from its corners up and out towards
    the edges. Drawn broad enough to stay unbroken at four texels a unit."""
    rnd = random.Random(seed)
    segs = []
    s, d = 0.2, 0.0
    trunk = [(s, d)]
    side = 1
    while s < FANG_L * 0.78:
        s += rnd.uniform(1.15, 1.5)
        hw = min(_half_width(s, 1), _half_width(s, -1))
        d = side * rnd.uniform(0.32, 0.42) * hw
        side = -side
        trunk.append((s, d))
    for (s0, d0), (s1, d1) in zip(trunk, trunk[1:]):
        segs.append((s0, d0, s1, d1, 1.0 if s1 < FANG_L * 0.55 else 0.75))
    for i, (s0, d0) in enumerate(trunk[1:-1], 1):
        if i % 2 == 0 and i != 1:
            continue
        sd = 1 if d0 > 0 else -1
        ps, pd = s0, d0
        for j in range(3):
            ns = ps + rnd.uniform(0.7, 1.0)
            lim = _half_width(ns, sd) - 0.36
            nd = sd * min(lim, abs(pd) + rnd.uniform(0.3, 0.45))
            if abs(nd) <= abs(pd) + 0.05:
                break
            segs.append((ps, pd, ns, nd, 0.4))
            ps, pd = ns, nd
    return segs


VEINS = _veins()


def _vein_at(s, d):
    """(distance to the nearest crack less its half width, its strength)."""
    best = (9.0, 0.0)
    for s0, d0, s1, d1, k in VEINS:
        if s < min(s0, s1) - 0.5 or s > max(s0, s1) + 0.5:
            continue
        dist, _t = _seg_dist(s, d, s0, d0, s1, d1)
        dist -= 0.12 + 0.1 * k
        if dist < best[0]:
            best = (dist, k)
    return best


def _ivory(s, d, hw, lit=1.0):
    """The ivory of the fang: rounded (bright along its middle), faint growth bands across it, yellowing to the
    root, cracked through by the glowing veins."""
    r = min(1.0, abs(d) / max(0.05, hw))
    col = _ramp([(0, IV_L), (0.5, IV), (0.85, IV_M), (1, IV_D)], r)
    g = math.sin(s * 2.3 + 0.6 * math.sin(d * 2.0))
    col = shade(col, (1.0 + 0.035 * g) * lit)
    if s < 1.8:
        col = mix(col, IV_DD, 0.5 * (1 - s / 1.8) ** 1.5)
    v, k = _vein_at(s, d)
    if v < 0.0:
        if k < 0.5:  # the forks burn pale blue
            return Glow(LT_B if v > -0.12 else mix(LT_B, LT_W, 0.5))
        if k < 0.9:  # towards the point the trunk pales to blue-white
            return Glow(mix(LT_W, LT_B, 0.35) if v < -0.13 else LT_B)
        return Glow(LT_W if v < -0.13 else LT_Y)
    if v < 0.07:
        return mix(col, IV_D, 0.45)  # the dark rim of the crack
    if v < 0.25 and k >= 0.9:
        return mix(col, LT_Y, 0.2)
    return col


def build_fang(w):
    spine = _fang_spine()
    S = spine.length
    pts = spine.pts

    def sd(p):
        s, t = spine.st(p[1], p[2])
        return s, -t  # d: across the fang towards its convex edge (+Z)

    def plate_paint(f, p, q, x, y, rng=(-9.0, 99.0)):
        """The outermost (thinnest) layer: the whole outline, with the storm-silver rim."""
        if f not in SIDES_X:
            return CLEAR
        s, d = sd(p)
        if s > S + 0.02 or s < -0.3 or s < rng[0] or s > rng[1]:
            return CLEAR
        side = 1 if d > 0 else -1
        hw = _half_width(max(0.0, s), side)
        if abs(d) > hw + 0.01:
            return CLEAR
        e = hw - abs(d)  # in from the edge
        rim = (0.42 if side > 0 else 0.36) * max(0.55, 1 - 0.6 * s / S)
        if e < rim * 0.4:
            return SS_W if side > 0 else SS_L
        if e < rim:
            return SS_L if side > 0 else SS
        if e < rim + 0.12:
            return mix(SS, IV_M, 0.5)  # where the silver is set into the ivory
        return _ivory(s, d, hw, 0.97)

    def layer_paint(lit, s_end):
        """A layer of the ridge: ivory on its faces, a shadowed ledge where it steps down to the plate."""
        def fn(f, p, q, x, y):
            s, d = sd(p)
            if s > s_end or s < -0.3:
                return CLEAR
            hw = _half_width(max(0.0, s), 1 if d > 0 else -1)
            if f in SIDES_X:
                return _ivory(s, d, hw, lit)
            if f in SIDES_Z:
                col = _ivory(s, d, hw, 0.88)
                return col if isinstance(col, Glow) else mix(col, IV_M, 0.4)
            return IV_M
        return fn

    # The fang is a thin plate cut to its whole outline, with a ridge (two thicker layers) down its middle that
    # rounds it. The ridge layers have twice the texels a unit across (two-unit boxes shrunk by their inflate),
    # so the veins crossing them stay as fine as on the plate.
    for i in range(len(pts) - 1):
        P = pts[i]
        a = math.degrees(math.atan2(-(pts[i + 1][1] - P[1]), pts[i + 1][0] - P[0]))
        s_lo, s_hi = spine.s0[i], spine.s0[i + 1]
        rot, piv = (a, 0, 0), (0, P[0], P[1])
        # the plate
        infl = -0.32
        lo_z = -_half_width(s_lo, -1) - 0.05
        hi_z = _half_width(s_lo, 1) + 0.05
        n_z = max(1, math.ceil(hi_z - lo_z - 2 * infl))
        off = 0.011 * (i % 2 * 2 - 1)
        c = vbox(w, (-0.18 + off, P[0] - 0.06, P[1] + lo_z), (1, 2, n_z), IV, inflate=infl, rotation=rot, pivot=piv)
        lo_s = -9.0 if i == 0 else s_lo - 0.03
        _paint(c, lambda f, p, q, x, y, r=(lo_s, s_hi + 0.03): plate_paint(f, p, q, x, y, r))
        # the ridge: (thickness in boxes, length in boxes, inflate, light, where it ends along the fang)
        W_far = _half_width(s_hi, -1) + _half_width(s_hi, 1)
        for j, (n_x, n_y, infl, lit, s_end) in enumerate(((2, 3, -0.6, 1.02, S * 0.8), (2, 2, -0.45, 1.06, S * 0.58))):
            if s_lo >= s_end - 0.3:
                continue
            T = n_x + 2 * infl
            # as wide as fits inside the outline at the far end of the piece (keeping a margin to the edges)
            n_z = n_x
            while n_z + 1 + 2 * infl <= W_far * (0.66 if j == 0 else 0.42):
                n_z += 1
            vz = n_z + 2 * infl
            hp, hn = _half_width(s_hi, 1), _half_width(s_hi, -1)
            z0 = (hp - hn) / 2 - vz / 2
            c = vbox(w, (-T / 2 - off * (j + 1), P[0] - 0.08, P[1] + z0), (n_x, n_y, n_z), IV, inflate=infl,
                     rotation=rot, pivot=piv)
            _paint(c, layer_paint(lit, s_end))
    tip_p, _d = spine.at(S)
    w.tip = (0.0, round(float(tip_p[0]), 3), round(float(tip_p[1]), 3))
    return spine


# ------------------------------------------------------------------ the thunder beast's head (the guard)
def _tooth_col(f, u, x, y):
    col = _ramp([(0, IV_M), (0.5, IV_L), (1, IV_W)], u)
    return col if f in ("right", "front", "top") else shade(col, 0.82)


def _horn_col(f, u, x, y):
    col = _ramp([(0, GD_M), (0.4, SS_D), (0.75, SS), (1, SS_L)], u)
    if f in ("left", "back"):
        col = shade(col, 0.78)
    if u > 0.86:
        return Glow(LT_W if u > 0.94 else LT_Y)
    if (x + y) % 5 == 0 and u > 0.3:
        return Glow(LT_B) if _hash(x, y, len(f)) > 0.7 else col
    return col


def _fur_col(f, u, x, y):
    col = _ramp([(0, FUR_D), (0.55, FUR), (0.85, FUR_M), (1, FUR_L)], u)
    if x % 2:
        col = shade(col, 0.85)
    if f in ("left", "back"):
        col = shade(col, 0.85)
    return col


def rbox(w, piv, rx, lo, size, color, inflate=0.0, glow=False):
    """A box in the frame of a part turned by rx about X round `piv`: lo is its visible low corner relative to
    piv before the turn."""
    piv = np.asarray(piv, float)
    return vbox(w, tuple(piv + np.asarray(lo, float)), size, color, inflate=inflate, glow=glow,
                rotation=(rx, 0, 0) if rx else None, pivot=tuple(float(v) for v in piv) if rx else None)


def _to_world(piv, rx, local):
    return _rot_matrix(rx, 0, 0) @ np.asarray(local, float) + np.asarray(piv, float)


def _plates(u, v, base=GD):
    """Small overlapping scales of storm-silver (u across, v up in units), their free edges pointing down
    towards the hilt: lit at the top of each, a dark crescent under its edge."""
    r = math.floor(v * 3.3)
    k = u * 3.0 + 0.5 * (r % 2)
    dx = k - math.floor(k) - 0.5
    dy = v * 3.3 - r
    if dy < 0.3 and dx * dx * 4 + (dy / 0.3) ** 2 > 0.9 or dy < 0.12:
        return GD_D
    if dy > 0.72 and abs(dx) < 0.3:
        return GD_L
    return shade(base, 0.92 + 0.22 * dy)


GUM = "#1d1622"
TEETH_STEP = 0.42


def _teeth_row(l_along, depth, inner):
    """Teeth painted along the biting edge of a jaw seen side on: a row of little triangles (depth: how far in
    from the edge the texel lies, `inner` how deep the row reaches). None outside the row."""
    if depth > inner:
        return None
    ph = (l_along / TEETH_STEP) % 1.0
    half = 0.5 * (1 - depth / inner)
    if abs(ph - 0.5) < half:
        return IV_W if depth < inner * 0.45 else IV_L
    return GUM if depth < inner * 0.7 else None


def _mouth(x, y):
    """The inside of the mouth: dark, glints of the lightning light."""
    return Glow(LT_YD) if _hash(x, y, 77) > 0.95 else GUM


UJ_PIV, UJ_RX = (0.0, 2.85, -1.32), 24  # the upper jaw: hinged at the inner corner of its root, thrown back
LJ_PIV, LJ_RX = (0.0, 2.45, 1.4), -27  # the lower jaw, dropped open towards the edge
EYE = (-2.05, 3.05)  # (z, y) of the eye on the side of the head


def build_head(w):
    # ---- the throat under the fang, recessed between the cheeks: the floor of the mouth
    th = vbox(w, (-0.7, 1.35, -1.5), (1, 1, 3), GD, inflate=0.2)  # 1.4 x 1.4 x 3.4: y 1.35..2.75

    def throat(f, p, q, x, y):
        if f == "top":
            return _mouth(x, y)
        if f == "bottom":
            return GD_DD
        if f in SIDES_X:
            Y = p[1]
            return GUM if Y > 2.45 else _plates(p[2], Y, GD_D)
        return _plates(p[0], p[1], GD_D)
    _paint(th, throat)

    # ---- the cranium: the bulk of the head behind the upper jaw, its great eye on either side
    def head(f, p, q, x, y):
        X, Y, Z = p
        if f == "bottom":
            return GD_DD
        if f in SIDES_X:
            ex, ey = Z - EYE[0], Y - EYE[1]
            ea = ey + 0.45 * ex
            e = (ex / 0.5) ** 2 + (ea / 0.19) ** 2
            if e < 1.0:
                return Glow(LT_W if abs(ex + 0.03) < 0.12 else LT_Y)
            e2 = (ex / 0.68) ** 2 + (ea / 0.34) ** 2
            if e2 < 1.0:
                return GD_DD
            if 0.34 < ea < 0.5 and -0.75 < ex < 0.6:
                return SS_L if ea < 0.42 else SS  # the heavy brow over it
            # lightning streaming back from the eye across the cheek
            if ex < -0.55 and abs(ey + 0.25 - 0.22 * abs(((ex + 0.55) * 2.4) % 2 - 1)) < 0.08:
                return Glow(LT_B)
            return _plates(-Z, Y, GD)
        if f == "top":
            return GD_L if (x + y) % 4 else GD_M
        return _plates(X, Y, GD_M if f == "front" else GD_D)
    cr = vbox(w, (-1.0, 1.25, -3.35), (2, 2, 2), GD, inflate=0.0)  # 2 x 2 x 2: z -3.35..-1.35, y 1.25..3.25
    _paint(cr, head)
    crt = vbox(w, (-0.88, 3.0, -3.05), (2, 1, 2), GD, inflate=-0.12)  # its crown: 1.76 x 0.76 x 1.76
    _paint(crt, head)

    # ---- the upper jaw: a tapering muzzle thrown back as the jaws gape, teeth along its biting edge
    def muzzle(f, p, q, x, y):
        l = q - np.asarray(UJ_PIV)  # in the jaw's own frame: +Y along it, its biting edge at z = 0
        if f == "back":  # the palate
            return _mouth(x, y)
        if f == "bottom":
            return GD_DD
        if f in SIDES_X:
            t = _teeth_row(l[1], -l[2], 0.3)
            if t is not None:
                return t
            if -l[2] < 0.38:
                return GD_DD  # the lip
            if abs(l[2] + 0.8 - 0.1 * math.sin(l[1] * 4.5)) < 0.07 and 0.6 < l[1] < 2.3:
                return Glow(LT_B)  # lightning crackling down the muzzle
            return _plates(-l[2], l[1], GD)
        if f == "front":  # the bridge of the nose: a ridge of plates lit along its middle
            return SS if x in (2, 3, 4) and y % 3 == 0 else GD_L if x in (2, 3, 4) else GD_M
        return GD_L
    mz = rbox(w, UJ_PIV, UJ_RX, (-0.75, 0.0, -1.5), (2, 3, 2), GD, inflate=-0.25)  # 1.5 x 2.5 x 1.5
    _paint(mz, muzzle)
    nz = rbox(w, UJ_PIV, UJ_RX, (-0.6, 2.35, -1.2), (1, 1, 1), GD, inflate=0.1)  # 1.2 cube, the nose

    def nose(f, p, q, x, y):
        l = q - np.asarray(UJ_PIV)
        if f == "top":
            return GD_DD if x in (1, 3) and y == 3 else GD_L  # the nostrils
        if f == "back":
            return _mouth(x, y)
        if f in SIDES_X:
            t = _teeth_row(l[1], -l[2], 0.3)
            if t is not None:
                return t
            if -l[2] < 0.38:
                return GD_DD
        if f == "front":
            return SS_L if y == 0 else GD_L
        return SS_L if y == 0 else GD_M if y < 3 else GD_D
    _paint(nz, nose)

    # ---- the cheek under the lower jaw's hinge and the lower jaw, dropped open towards the edge
    def cheek(f, p, q, x, y):
        if f == "bottom":
            return GD_DD
        if f == "top":
            return GD_L
        if f in SIDES_X:
            # a lightning mark zigzagging down the cheek
            Y, Z = p[1], p[2]
            zz = 1.6 + 0.25 * abs(((Y - 1.2) * 2.6) % 2 - 1)
            if abs(Z - zz) < 0.09 and Y < 2.6:
                return Glow(LT_B)
            return _plates(Z, Y, GD)
        return _plates(p[0], p[1], GD_D)
    ck = vbox(w, (-0.9, 1.15, 1.1), (2, 2, 1), GD, inflate=-0.1)  # 1.8 x 1.8 x 0.8: z 1.1..1.9, y 1.15..2.95
    _paint(ck, cheek)

    def jaw(f, p, q, x, y):
        l = q - np.asarray(LJ_PIV)
        if f == "front":  # the inner face
            return _mouth(x, y)
        if f == "bottom":
            return GD_DD
        if f in SIDES_X:
            t = _teeth_row(l[1] + 0.2, l[2], 0.28)
            if t is not None:
                return t
            if l[2] < 0.36:
                return GD_DD
            return _plates(l[2], l[1], GD)
        if f == "back":
            return SS if y % 3 == 0 else GD_M
        return GD_L
    lj = rbox(w, LJ_PIV, LJ_RX, (-0.6, 0.0, 0.0), (1, 2, 1), GD, inflate=0.1)  # 1.2 x 2.2 x 1.2
    _paint(lj, jaw)
    ch = rbox(w, LJ_PIV, LJ_RX, (-0.45, 2.1, 0.05), (1, 1, 1), GD, inflate=-0.05)  # 0.9 cube, the chin
    _paint(ch, jaw)

    # ---- great canines at the front of both jaws and a few teeth standing proud of the rows
    for v, ln, r0, dy in ((0.7, 0.45, 0.13, -0.3), (1.6, 0.5, 0.13, -0.3), (2.85, 1.1, 0.21, -0.55)):
        d = _rot_matrix(UJ_RX, 0, 0) @ np.array((0.0, dy, 1.0))
        for sx in (-0.33, 0.33):
            spike(w, _to_world(UJ_PIV, UJ_RX, (sx, v, -0.05)), d, ln, r0, _tooth_col)
    for v, ln, r0, dy in ((0.8, 0.45, 0.12, 0.3), (2.45, 0.9, 0.19, 0.65)):
        d = _rot_matrix(LJ_RX, 0, 0) @ np.array((0.0, dy, -1.0))
        for sx in (-0.3, 0.3):
            spike(w, _to_world(LJ_PIV, LJ_RX, (sx, v, 0.05)), d, ln, r0, _tooth_col)

    # ---- jagged horns swept back from the crown like thunderbolts: the -Z quillon of the guard
    for sx in (-1, 1):
        dirs = [(0.3 * sx, 0.6, -1.0), (0.15 * sx, -0.45, -1.0), (0.1 * sx, 0.75, -1.0), (0.05 * sx, 0.15, -1.0)]
        limb(w, (0.45 * sx, 3.2, -3.1), dirs, 2, 2, -0.55, 0.42, 0.03, _horn_col, overlap=0.15)
    # pointed ears laid back between them
    for sx in (-1, 1):
        spike(w, (0.5 * sx, 3.6, -2.4), (0.3 * sx, 1.0, -0.85), 1.2, 0.27, _horn_col)
    # ---- a forked beard of lightning-tipped fur from under the jaw: the +Z quillon
    for sx in (-1, 1):
        limb(w, (0.35 * sx, 1.55, 1.85), [(0.3 * sx, -0.15, 1.0), (0.2 * sx, -0.7, 1.0), (0.1 * sx, -1.0, 0.4)],
             2, 2, -0.6, 0.36, 0.03, _horn_col, overlap=0.12)
    # ---- fur: a mane flaring back from the cheeks and a ruff round the neck falling over the hilt
    for sx in (-1, 1):
        for z0, y0, d in ((-2.9, 1.5, (0.7, -0.6, -0.8)), (-1.6, 1.5, (1.0, -0.5, -0.3)), (1.3, 1.4, (1.0, -0.5, 0.4))):
            spike(w, (0.75 * sx, y0, z0), (d[0] * sx, d[1], d[2]), 1.05, 0.25, _fur_col)
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        cx, cz = math.sin(a), math.cos(a)
        spike(w, (0.55 * cx, 1.4, 0.75 * cz - 0.15), (cx * 0.7, -1.0, cz * 0.7), 1.0 + 0.3 * _hash(k, 3), 0.27,
              _fur_col)


# ------------------------------------------------------------------ the hilt and the storm orb
def build_hilt(w):
    gr = vbox(w, (-0.65, -3.65, -0.65), (2, 6, 2), FUR, inflate=-0.35)  # 1.3 x 5.3 x 1.3, y -3.65..1.65

    def grip(f, p, q, x, y):
        if f in ("top", "bottom"):
            return FUR_DD
        # leather straps crossing the fur in a lattice, the fur showing between them in tufts
        Y = p[1]
        u = x / 5.2
        a = (Y * 0.9 + u) % 1.0
        b = (Y * 0.9 - u) % 1.0
        if a < 0.16 or b < 0.16:
            col = LEA_L if (a < 0.08 or b < 0.08) else LEA
            if f in ("left", "back"):
                col = shade(col, 0.85)
            return col
        if a < 0.22 or b < 0.22:
            return LEA_D
        h = _hash(x, y, len(f))
        col = FUR_M if h > 0.66 else FUR if h > 0.25 else FUR_D
        if y % 3 == 0 and h > 0.5:
            col = FUR_L
        if f in ("left", "back"):
            col = shade(col, 0.85)
        return col
    _paint(gr, grip)
    # silver bands: at the head of the hilt, twice down it, and the collar of the pommel
    for y0, big in ((1.15, False), (-0.6, False), (-2.6, False), (-3.95, True)):
        n, infl = (2, -0.18) if big else (2, -0.24)
        hb = vbox(w, (-(n + 2 * infl) / 2, y0, -(n + 2 * infl) / 2), (n, 1, n), SS, inflate=infl)

        def band(f, p, q, x, y, hb=hb):
            if f == "top":
                return SS_L
            if f == "bottom":
                return SS_DD
            fh = getattr(hb, f).h
            if y == 0:
                return SS_W
            if y == fh - 1:
                return SS_D
            if f in SIDES_X and x == getattr(hb, f).w // 2 and y == 1:
                return Glow(LT_B)
            return SS_L if x == 1 else SS
        _paint(hb, band)

    # ---- the storm orb: a ball of pale blue light crazed with yellow-white lightning
    OC = np.array((0.0, -5.05, 0.0))
    R = 0.92

    def orb(f, p, q, x, y):
        v = np.array(p) - OC
        r = float(np.linalg.norm(v))
        if r > R + 0.08:
            return CLEAR
        n = v / max(r, 1e-6)
        # lightning as the zero lines of a pair of waves over the sphere
        w1 = math.sin(n[0] * 5.1 + n[1] * 3.3 + math.sin(n[2] * 4.0) * 1.4)
        w2 = math.sin(n[2] * 5.7 - n[1] * 4.2 + math.sin(n[0] * 3.6) * 1.2)
        if abs(w1) < 0.16 or abs(w2) < 0.13:
            return Glow(LT_W if (abs(w1) < 0.07 or abs(w2) < 0.06) else LT_Y)
        k = 0.5 + 0.5 * math.sin(n[0] * 2 + n[1] * 2.5 - n[2] * 1.5)
        col = _ramp([(0, ORB_D), (0.5, ORB), (0.85, ORB_M), (1, LT_B)], k)
        if n[1] > 0.55 and n[0] < 0.1:
            col = mix(col, LT_B, 0.5)
        return Glow(col)
    # a cube and three slabs crossing it, each cut round to the sphere
    for size, infl in (((2, 2, 2), -0.2), ((2, 1, 1), -0.05), ((1, 2, 1), -0.05), ((1, 1, 2), -0.05)):
        lo = OC - np.array([n / 2 + infl for n in size])
        _paint(vbox(w, tuple(lo), size, ORB, inflate=infl, glow=True), orb)

    # ---- four silver claws from the collar, curling round the orb
    def claw_col(f, u, x, y):
        if u > 0.82:
            return GD_DD if u < 0.95 else GD_D  # dark talons
        col = _ramp([(0, SS_D), (0.5, SS), (0.8, SS_L)], u)
        if f in ("left", "back"):
            col = shade(col, 0.8)
        if u < 0.25 and y % 3 == 0:
            col = SS_D  # knuckle rings
        return col
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        cx, cz = math.sin(a), math.cos(a)
        dirs = [(cx * 1.0, -0.7, cz * 1.0), (cx * 0.35, -1.0, cz * 0.35), (-cx * 0.6, -1.0, -cz * 0.6)]
        limb(w, (0.45 * cx, -3.9, 0.45 * cz), dirs, 1, 1, -0.2, 0.28, 0.05, claw_col, overlap=0.1)
    return OC


# ------------------------------------------------------------------ floating arcs and sparks
def bolt(w, pts, colour=LT_W):
    """A zigzag arc of lightning through the points: thin glowing rods, each cut to its own length, white-hot
    along their middle."""
    for a, b in zip(pts, pts[1:]):
        a, b = np.array(a, float), np.array(b, float)
        L = float(np.linalg.norm(b - a))
        n = max(1, math.ceil(L + 0.8 - 0.05))
        c = vbox(w, (a[0] - 0.1, a[1] - 0.05, a[2] - 0.1), (1, n, 1), colour, inflate=-0.4, glow=True,
                 rotation=_dir_rot(b - a), pivot=tuple(a))

        def fn(f, p, q, x, y, a=a, L=L):
            if f == "top" or q[1] - a[1] > L + 0.08:
                return CLEAR
            return LT_W if f in ("right", "left") else colour
        _paint(c, fn)


def spark(w, p, size_inflate=-0.36, colour=LT_W):
    c = vbox(w, (p[0] - 0.14, p[1] - 0.14, p[2] - 0.14), (1, 1, 1), colour, inflate=size_inflate, glow=True)
    _paint(c, lambda f, P, q, x, y: colour)


def build_arcs(w, spine, OC):
    def at(s, d, x=0.0):
        P, dv = spine.at(s)
        n = np.array((dv[1], -dv[0]))  # towards -Z
        q = P - n * d  # d > 0 towards +Z
        return (x, float(q[0]), float(q[1]))
    rnd = random.Random(3)

    def zig(p0, p1, n, amp):
        """A jagged path of n strokes from p0 to p1, each corner thrown aside alternately."""
        p0, p1 = np.array(p0, float), np.array(p1, float)
        d = p1 - p0
        side = np.cross(d, (1.0, 0.0, 0.0))
        if np.linalg.norm(side) < 1e-6:
            side = np.array((0.0, 0.0, 1.0))
        side = side / np.linalg.norm(side)
        pts = [p0]
        for k in range(1, n):
            t = k / n + rnd.uniform(-0.08, 0.08)
            off = amp * (1 if k % 2 else -1) * rnd.uniform(0.6, 1.0)
            pts.append(p0 + d * t + side * off + np.array((rnd.uniform(-0.12, 0.12), 0, 0)))
        pts.append(p1)
        return pts
    # arcs leaping off the convex edge, crackling beside the back of the fang, and one near the point
    bolt(w, zig(at(5.3, 1.75, 0.2), at(8.0, 2.4, 0.35), 5, 0.3), LT_Y)
    bolt(w, zig(at(8.4, -1.45, -0.25), at(11.0, -2.05, -0.4), 5, 0.28), LT_B)
    bolt(w, zig(at(11.4, 1.3, 0.2), at(13.1, 1.6, 0.3), 4, 0.22), LT_W)
    bolt(w, zig(at(2.9, -1.9, 0.3), at(4.6, -2.3, 0.4), 3, 0.25), LT_W)
    for s, d, x, col in ((4.2, 2.3, 0.3, LT_Y), (7.4, -1.9, -0.2, LT_W), (9.6, 1.95, 0.3, LT_B),
                         (13.9, -1.0, 0.1, LT_W), (6.5, -2.6, -0.25, LT_B), (14.8, 1.0, -0.2, LT_Y)):
        spark(w, at(s, d, x), -0.37, col)
    # arcs leaping round the orb
    o = OC
    bolt(w, zig((0.7, o[1] + 0.7, 0.35), (1.2, o[1] - 0.9, 0.55), 4, 0.25), LT_Y)
    bolt(w, zig((-0.7, o[1] + 0.5, -0.45), (-1.2, o[1] - 0.8, -0.6), 3, 0.22), LT_B)
    spark(w, (0.2, o[1] - 1.45, -0.5), -0.37, LT_W)


# ------------------------------------------------------------------ the weapon
def raiju_fang():
    """Raiju Fang, Dagger of the Thunder Beast (god-tier)."""
    w = GlowWeapon("raiju_fang", "dagger")
    spine = build_fang(w)
    build_head(w)
    OC = build_hilt(w)
    build_arcs(w, spine, OC)
    return w


# ------------------------------------------------------------------ icon
def raiju_icon():
    """The dagger in the inventory: the storm orb in silver claws, a fur-wrapped hilt with a silver band, the dark
    beast-head guard with its glowing eye and open jaws, and the long curved ivory fang, wide at the root and
    bending back to its point, cracked by a lightning vein and rimmed in silver, a spark beside it."""
    s = Sprite()
    # the fang: rasterised from a curved centre line, its convex (lower right) edge rimmed in silver
    pts = []
    for k in range(41):
        t = k / 40
        x = 7.6 + 6.2 * t + 0.9 * t * t
        y = 8.4 - 6.0 * t - 1.6 * t * t
        pts.append((x, y, t))
    for py in range(16):
        for px in range(16):
            cx, cy = px + 0.5, py + 0.5
            best = min(pts, key=lambda q: (q[0] - cx) ** 2 + (q[1] - cy) ** 2)
            d = math.hypot(best[0] - cx, best[1] - cy)
            t = best[2]
            hw = 1.55 * (1 - t) ** 0.8 + 0.35
            if d > hw or t >= 0.999 and d > 0.5:
                continue
            side = (cx - best[0]) - (cy - best[1])  # > 0 towards the lower right
            if d > hw - 0.75 and side > 0:
                col = SS_L if t < 0.75 else SS_W
            elif d > hw - 0.75:
                col = IV_M
            else:
                col = IV_L if side < 0 else IV
            s.px(px, py, col)
    for x, y, col in ((8, 7, LT_Y), (9, 6, LT_W), (10, 6, LT_Y), (11, 4, LT_W), (12, 3, LT_B), (13, 2, LT_B)):
        s.px(x, y, col)  # the lightning vein up the fang
    # the beast's head gripping its root: the snout thrown back above, the jaw below, the eye alight
    s.stamp([
        "..gG..",
        ".gGgt.",
        "gGeg..",
        "dgggt.",
        ".dgdS.",
        "..d...",
    ], {"g": GD_M, "G": GD_L, "d": GD_D, "e": LT_Y, "t": IV_W, "S": SS}, 4, 6)
    s.px(3, 7, SS_L).px(2, 8, SS)  # a horn swept back
    # the hilt: dark fur, a silver band
    for i in range(3):
        x, y = 3 + i, 13 - i
        s.px(x, y, SS_L if i == 1 else FUR_M).px(x + 1, y, SS if i == 1 else FUR_D)
    # the storm orb in silver claws
    s.stamp(["Bc", "WB"], {"B": ORB, "W": LT_W, "c": ORB_M}, 1, 13)
    s.px(0, 14, ORB_D).px(1, 15, ORB_D).px(3, 14, SS_L).px(2, 12, SS)
    s.px(15, 6, LT_Y).px(14, 7, LT_W)  # a spark
    return s.outline().img


WEAPONS = {"raiju_fang": raiju_fang}
ICONS = {"raiju_fang": raiju_icon}
