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
GD_DD, GD_D, GD, GD_M, GD_L = "#101219", "#1e222d", "#2f3442", "#454c60", "#6a7590"  # dark storm-silver
LT_W, LT_Y, LT_YD, LT_B, LT_BD = "#fffbe8", "#fff09a", "#e6c24a", "#bfe2ff", "#78b0ff"  # lightning
FUR_DD, FUR_D, FUR, FUR_M, FUR_L = "#141922", "#212a36", "#323e4e", "#4a586b", "#71829a"
LEA_D, LEA, LEA_L = "#171b24", "#2a303c", "#434b5b"
ORB_D, ORB, ORB_M = "#2a4aa8", "#4f7ae6", "#8fb4ff"

# ------------------------------------------------------------------ the fang
FANG_Y0 = 2.75  # where the fang's centre line starts (inside the beast's mouth)
FANG_L = 14.7  # the length of its centre line
FANG_BEND = 2.7  # how far the curve carries the point back (towards -Z)
STEP = 1.15  # each piece of the curved fang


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

    def plate_paint(f, p, q, x, y):
        """The outermost (thinnest) layer: the whole outline, with the storm-silver rim."""
        if f not in SIDES_X:
            return CLEAR
        s, d = sd(p)
        if s > S + 0.02 or s < -0.3:
            return CLEAR
        side = 1 if d > 0 else -1
        hw = _half_width(max(0.0, s), side)
        if abs(d) > hw + 0.01:
            return CLEAR
        e = hw - abs(d)  # in from the edge
        rim = (0.3 if side > 0 else 0.22) * max(0.35, 1 - s / S)
        if e < 0.09:
            return SS_W if side > 0 else SS_L
        if e < rim:
            return SS_L if e < rim * 0.55 else SS
        if e < rim + 0.08:
            return SS_D
        return _ivory(s, d, hw, 0.97)

    def layer_paint(frac, lit, s_end):
        def fn(f, p, q, x, y):
            s, d = sd(p)
            if s > s_end or s < -0.3:
                return CLEAR
            hw = _half_width(max(0.0, s), 1 if d > 0 else -1)
            if f in SIDES_X:
                return _ivory(s, d, hw, lit)
            if f in SIDES_Z:  # the step down to the thinner layer: a shadowed ledge
                return shade(_ivory(s, d, hw, 0.88) if not isinstance(_ivory(s, d, hw), Glow) else IV_M, 1.0)
            return IV_M
        return fn

    # (thickness, share of the width, light, where it ends along the fang)
    layers = [(0.36, None, 1.0, S), (0.8, 0.68, 1.02, S * 0.86), (1.22, 0.34, 1.06, S * 0.66)]
    for i in range(len(pts) - 1):
        P = pts[i]
        a = math.degrees(math.atan2(-(pts[i + 1][1] - P[1]), pts[i + 1][0] - P[0]))
        s_lo, s_hi = spine.s0[i], spine.s0[i + 1]
        rot, piv = (a, 0, 0), (0, P[0], P[1])
        for j, (T, share, lit, s_end) in enumerate(layers):
            if s_lo >= s_end - 0.2:
                continue
            taper = max(0.0, (s_lo - S * 0.35) / (S * 0.65))
            T = T * (1 - 0.45 * taper) if j else T
            infl = (T - 1) / 2
            n_y = 1 if 1 + 2 * infl >= STEP + 0.05 else 2
            vis_y = n_y + 2 * infl
            if share is None:
                lo_z = -_half_width(s_lo, -1) - 0.05
                hi_z = _half_width(s_lo, 1) + 0.05
                n_z = max(1, math.ceil(hi_z - lo_z - 2 * infl))
                vis_z = n_z + 2 * infl
                z0 = lo_z
                fn = plate_paint
            else:
                s_far = min(s_hi + 0.2, s_end)
                hn = share * _half_width(s_far, -1)
                hp = share * _half_width(s_far, 1)
                n_z = max(1, round(hn + hp - 2 * infl))
                vis_z = n_z + 2 * infl
                z0 = (hp - hn) / 2 - vis_z / 2
                fn = layer_paint(share, lit, s_end)
            off = (0.011 * ((i + j) % 3 - 1))
            c = vbox(w, (-T / 2 + off, P[0] - 0.06, P[1] + z0), (1, n_y, n_z), IV, inflate=infl, rotation=rot,
                     pivot=piv)
            _paint(c, fn)
            del vis_y, vis_z
    tip_p, _d = spine.at(S)
    w.tip = (0.0, round(float(tip_p[0]), 3), round(float(tip_p[1]), 3))
    return spine


# ------------------------------------------------------------------ the thunder beast's head (the guard)
def _metal(f, x, y, h, base=GD):
    """Dark storm-silver: lit along the top, dark at the foot."""
    if y == 0:
        return GD_L
    if y >= h - 1:
        return GD_DD
    return shade(base, 1.0 + 0.06 * math.sin(x * 1.7 + y * 0.9))


def _tooth_col(f, u, x, y):
    col = _ramp([(0, IV_M), (0.5, IV_L), (1, IV_W)], u)
    return col if f in ("right", "front", "top") else shade(col, 0.82)


def _horn_col(f, u, x, y):
    col = _ramp([(0, GD_D), (0.45, GD_M), (0.8, SS), (1, SS_L)], u)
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


def _scales(X, Y, base=GD):
    """Overlapping plates of dark storm-silver, free edges pointing down towards the hilt."""
    r = math.floor(Y * 3.2)
    cx = math.floor(X * 2.4 + 0.5 * (r % 2))
    dy = Y * 3.2 - r
    dx = X * 2.4 + 0.5 * (r % 2) - cx - 0.5
    if dy < 0.28 and abs(dx) > 0.1:
        return GD_DD
    if dy > 0.75:
        return GD_L if dx < 0.1 else GD_M
    return shade(base, 1.0 + 0.25 * (dy - 0.5))


UJ_PIV, UJ_RX = (0.0, 2.45, -1.3), 20  # the upper jaw: hinged at the inner corner of its root, thrown back
LJ_PIV, LJ_RX = (0.0, 2.45, 1.35), -28  # the lower jaw, dropped open towards the edge


def build_head(w):
    # ---- the base of the head, where the jaws hinge: the body of the guard
    bs = vbox(w, (-0.8, 1.15, -1.95), (2, 2, 4), GD, inflate=-0.2)  # 1.6 x 1.6 x 3.6

    def base(f, p, q, x, y):
        X, Y, Z = p
        if f == "bottom":
            return GD_DD
        if f == "top":  # the floor of the mouth round the root of the fang, lit from the throat
            if -1.3 < Z < 1.35:
                return Glow(LT_YD) if (x + y) % 3 == 0 else "#20140c"
            return GD_M
        if f in SIDES_X:
            # lightning marks across the jowl, zigzagging back from the corner of the mouth
            zz = 2.0 + 0.3 * abs(((Z - 1.6) * 1.9) % 2 - 1)
            if -1.2 < Z < 1.4 and abs(Y - zz) < 0.1:
                return Glow(LT_B if Z < 0.6 else LT_W)
            return _scales(Z + 3, Y)
        return _scales(X + 3, Y, GD_D)
    _paint(bs, base)
    # the jowl hanging lower at the front, under the hinge of the lower jaw
    jw = vbox(w, (-0.7, 0.95, 0.15), (1, 1, 2), GD, inflate=0.2)  # 1.4 x 1.4 x 2.4
    _paint(jw, lambda f, p, q, x, y: GD_DD if f == "bottom" else _scales(p[2] + 3, p[1], GD_D))

    # ---- the cranium behind the eyes and the upper jaw thrown back from it
    cr = vbox(w, (-0.75, 1.55, -3.3), (2, 2, 2), GD, inflate=-0.25)  # 1.5 cube

    def cranium(f, p, q, x, y):
        if f == "bottom":
            return GD_DD
        if f in ("top", "front"):
            return _scales(p[0] + 3, p[1] + p[2], GD_M)
        return _scales(p[2] + 3, p[1])
    _paint(cr, cranium)

    def snout(f, p, q, x, y):
        l = q - np.asarray(UJ_PIV)  # in the jaw's own frame: +Y along it, its inner (biting) face at z = 0
        if f == "back":  # the palate and gums, lit by the lightning in the mouth
            return Glow(LT_YD) if (x * 3 + y) % 7 == 0 else "#2a1a14"
        if f == "bottom":
            return GD_DD
        if f in SIDES_X:
            # the eye: a slanted almond of light in a dark socket, low on the snout by the cranium
            ex, ey = l[2] + 0.82, l[1] - 0.62
            ea = ey - 0.35 * ex
            if (ex / 0.42) ** 2 + (ea / 0.15) ** 2 < 1.0:
                return Glow(LT_W if abs(ex - 0.05) < 0.12 else LT_Y)
            if (ex / 0.56) ** 2 + (ea / 0.27) ** 2 < 1.0:
                return GD_DD
            # the lip: a seam of light along the biting edge, the snout scaled above it
            if l[2] > -0.22:
                return Glow(LT_B) if (y % 4 == 0) else GD_D
            if l[2] > -0.32:
                return GD_DD
            if l[1] > 0.95 and abs(l[2] + 0.75 - 0.18 * math.sin(l[1] * 5)) < 0.08:
                return Glow(LT_B)  # a crackle of lightning down the muzzle
            return _scales(l[2] + 3, l[1] + 3)
        if f == "front":  # the bridge of the nose: a ridge of plates
            return GD_L if y % 3 == 0 else GD_M
        return GD_M
    sn = rbox(w, UJ_PIV, UJ_RX, (-0.8, 0.0, -1.6), (2, 2, 2), GD, inflate=-0.2)  # 1.6 cube
    _paint(sn, snout)
    mz = rbox(w, UJ_PIV, UJ_RX, (-0.6, 1.45, -1.25), (1, 2, 1), GD, inflate=0.1)  # 1.2 x 2.2 x 1.2
    _paint(mz, snout)
    nose = rbox(w, UJ_PIV, UJ_RX, (-0.48, 3.55, -1.05), (1, 1, 1), GD, inflate=-0.02)

    def nose_p(f, p, q, x, y):
        if f == "top":
            return GD_DD if x in (0, 3) and y in (1, 2) else GD_M  # nostrils
        if f == "back":
            return "#2a1a14"
        return GD_L if y == 0 else GD_M if y < 2 else GD_D
    _paint(nose, nose_p)
    # the brow: a heavy ridge over each eye, jutting out from the side of the head
    for sx in (-1, 1):
        br = rbox(w, UJ_PIV, UJ_RX + 28, (0.62 if sx > 0 else -0.97, 0.62, -1.7), (1, 1, 2), GD, inflate=-0.33)
        _paint(br, lambda f, p, q, x, y: GD_L if f == "top" else GD_M if y == 0 else GD_D)

    # ---- the lower jaw
    def jaw(f, p, q, x, y):
        l = q - np.asarray(LJ_PIV)
        if f == "front":  # the inner face: gums lit from the mouth
            return Glow(LT_YD) if (x * 3 + y) % 7 == 0 else "#2a1a14"
        if f == "bottom":
            return GD_DD
        if f in SIDES_X:
            if l[2] < 0.2:
                return Glow(LT_B) if (y % 4 == 2) else GD_D
            if l[2] < 0.3:
                return GD_DD
            return _scales(l[2] + 3, l[1] + 3, GD_D)
        return GD_M if f == "top" else _scales(l[0] + 3, l[1], GD_D)
    lj = rbox(w, LJ_PIV, LJ_RX, (-0.65, 0.0, 0.0), (1, 2, 1), GD, inflate=0.15)  # 1.3 x 2.3 x 1.3
    _paint(lj, jaw)
    ch = rbox(w, LJ_PIV, LJ_RX, (-0.45, 2.2, 0.05), (1, 1, 1), GD, inflate=-0.05)  # 0.9 cube, the chin
    _paint(ch, jaw)

    # ---- teeth: rows of small fangs biting at the fang from both jaws, great canines at the front
    for v, ln, r0, dy in ((0.45, 0.5, 0.15, -0.25), (1.05, 0.5, 0.14, -0.25), (1.65, 0.5, 0.13, -0.2),
                          (2.3, 0.55, 0.13, -0.2), (3.15, 1.05, 0.21, -0.55)):
        d = _rot_matrix(UJ_RX, 0, 0) @ np.array((0.0, dy, 1.0))
        for sx in (-0.38, 0.38):
            spike(w, _to_world(UJ_PIV, UJ_RX, (sx, v, -0.02)), d, ln, r0, _tooth_col)
    for v, ln, r0, dy in ((0.5, 0.45, 0.14, 0.2), (1.2, 0.45, 0.13, 0.2), (2.55, 0.9, 0.2, 0.55)):
        d = _rot_matrix(LJ_RX, 0, 0) @ np.array((0.0, dy, -1.0))
        for sx in (-0.33, 0.33):
            spike(w, _to_world(LJ_PIV, LJ_RX, (sx, v, 0.02)), d, ln, r0, _tooth_col)

    # ---- jagged horns swept back from the crown: the -Z quillon of the guard
    for sx in (-1, 1):
        dirs = [(0.35 * sx, 0.55, -1.0), (0.2 * sx, -0.35, -1.0), (0.15 * sx, 0.7, -1.0), (0.05 * sx, 0.1, -1.0)]
        limb(w, (0.42 * sx, 2.75, -2.9), dirs, 2, 2, -0.55, 0.42, 0.03, _horn_col, overlap=0.15)
    # pointed ears above them, laid back
    for sx in (-1, 1):
        spike(w, (0.55 * sx, 3.0, -2.2), (0.45 * sx, 1.0, -0.7), 1.0, 0.24, _horn_col)
    # ---- a forked beard of lightning-tipped fur sweeping forward from the chin: the +Z quillon
    for sx in (-1, 1):
        limb(w, (0.3 * sx, 1.35, 1.95), [(0.3 * sx, -0.25, 1.0), (0.2 * sx, -0.75, 1.0), (0.1 * sx, -1.0, 0.5)],
             2, 2, -0.6, 0.36, 0.03, _horn_col, overlap=0.12)
    # ---- whiskers of fur flaring out from the cheeks, and the ruff round the neck over the hilt
    for sx in (-1, 1):
        for z0, dz in ((-1.0, -0.6), (0.4, -0.2)):
            spike(w, (0.6 * sx, 1.9, z0), (1.0 * sx, -0.35, dz), 1.0, 0.22, _fur_col)
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        cx, cz = math.sin(a), math.cos(a)
        spike(w, (0.55 * cx, 1.3, 0.75 * cz - 0.15), (cx * 0.7, -1.0, cz * 0.7), 1.0 + 0.3 * _hash(k, 3), 0.27,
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
    for size, lo in (((2, 2, 2), (-0.8, -0.8, -0.8)), ((2, 1, 1), (-0.95, -0.55, -0.55)),
                     ((1, 2, 1), (-0.55, -0.95, -0.55)), ((1, 1, 2), (-0.55, -0.55, -0.95))):
        infl = {2: -0.2}.get(size[0] if size[0] == 2 and size[1] == 2 else 0, None)
        if size == (2, 2, 2):
            infl = -0.2
            c = vbox(w, tuple(OC + np.array(lo)), size, ORB, inflate=infl, glow=True)
        else:
            vis = [1.9 if s == 2 else 1.1 for s in size]
            infl = -0.05 if True else 0
            # a slab longer along one axis: (2,1,1) inflated so it reads 1.9 x 0.9 x 0.9
            c = vbox(w, tuple(OC + np.array(lo)), size, ORB, inflate=-0.05, glow=True)
            del vis
        _paint(c, orb)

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
def bolt(w, pts, colour=LT_W, r=0.09):
    """A zigzag arc of lightning through the points: thin glowing rods, each cut to its own length."""
    for a, b in zip(pts, pts[1:]):
        a, b = np.array(a, float), np.array(b, float)
        L = float(np.linalg.norm(b - a))
        rot = _dir_rot(b - a)
        c = vbox(w, (a[0] - 0.1, a[1] - 0.02, a[2] - 0.1), (1, 2, 1), colour, inflate=-0.4, glow=True,
                 rotation=rot, pivot=tuple(a))

        def fn(f, p, q, x, y, a=a, L=L):
            along = q[1] - a[1]
            if along > L + 0.06:
                return CLEAR
            if f in ("top", "bottom"):
                return LT_W
            t = along / max(L, 1e-6)
            return LT_W if (x + y) % 3 else colour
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
    # an arc leaping off the convex edge near the middle of the fang
    bolt(w, [at(5.6, 1.9, 0.2), at(6.3, 2.5, 0.35), at(6.9, 2.05, 0.2), at(7.7, 2.6, 0.4)], LT_Y)
    # one crackling along beside the back of the fang, higher up
    bolt(w, [at(8.6, -1.6, -0.3), at(9.3, -2.2, -0.45), at(10.1, -1.75, -0.3), at(10.7, -2.25, -0.4)], LT_B)
    # a small one close to the point
    bolt(w, [at(11.6, 1.45, 0.25), at(12.2, 1.9, 0.3), at(12.7, 1.4, 0.2)], LT_W)
    for s, d, x, col in ((4.2, -2.2, 0.3, LT_Y), (7.4, -1.9, -0.2, LT_W), (9.6, 1.95, 0.3, LT_B),
                         (13.4, -1.1, 0.1, LT_W), (3.4, 2.45, -0.25, LT_B)):
        spark(w, at(s, d, x), -0.37, col)
    # arcs leaping round the orb
    o = OC
    bolt(w, [(0.9, o[1] + 0.6, 0.3), (1.35, o[1] + 0.1, 0.55), (1.1, o[1] - 0.45, 0.25), (1.4, o[1] - 0.9, 0.5)], LT_Y)
    bolt(w, [(-0.9, o[1] + 0.3, -0.4), (-1.35, o[1] - 0.15, -0.65), (-1.05, o[1] - 0.7, -0.4)], LT_B)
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
    """The dagger in the inventory: the storm orb in silver claws, a fur-wrapped hilt with silver bands, the
    dark beast-head guard with a glowing eye, and the long curved ivory fang cracked with lightning, its edge
    rimmed in silver, a spark beside it."""
    s = Sprite()
    s.stamp(["bB.", "BWB", ".Bb"], {"B": ORB, "W": LT_W, "b": ORB_M}, 0, 13)  # the storm orb
    s.px(2, 12, SS_L).px(3, 13, SS)  # the claws
    for i in range(3):  # the hilt: fur and silver bands
        x, y = 3 + i, 12 - i
        s.px(x, y, SS_L if i == 1 else FUR_M).px(x + 1, y, SS if i == 1 else FUR_D)
    # the beast's head: dark storm-silver, a glowing eye, horns back, jaw forward
    s.stamp([
        "h.Gg.",
        ".GeGt",
        "GGG.j",
        ".Gj..",
    ], {"G": GD_M, "g": GD_L, "e": LT_Y, "h": SS_L, "t": IV_W, "j": GD}, 4, 6)
    # the fang: a curved ivory blade, wide at the root, bending back to the point
    path = [(8, 7), (9, 6), (10, 5), (11, 4), (12, 3), (12, 2), (13, 1), (13, 0)]
    for k, (x, y) in enumerate(path):
        s.px(x, y, IV_L if k % 2 == 0 else IV)
        if k < 6:
            s.px(x + 1, y + 1 if k < 5 else y, SS_L)  # the silver-rimmed convex edge
        if k < 4:
            s.px(x - 1, y, IV_M)  # the root is wide
    s.px(8, 8, IV_M).px(9, 7, LT_Y).px(10, 6, IV_M).px(11, 5, LT_W).px(12, 4, SS_L)  # the lightning vein
    s.px(9, 6, LT_W).px(11, 3, LT_Y).px(14, 1, LT_B)
    s.px(14, 5, LT_Y).px(15, 4, LT_W)  # a spark
    return s.outline().img


WEAPONS = {"raiju_fang": raiju_fang}
ICONS = {"raiju_fang": raiju_icon}
