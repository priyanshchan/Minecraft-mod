"""A god-tier holy arm, modelled finely (4 texels per model unit) and painted texel by texel.

* Judgement of the Seraphim (heavy, holy): a great flanged mace of white marble and gold. Its head is a
  crowned sphere banded in gold, with six flanges shaped as folded seraph wings (each feather painted, the
  coverts raised over the flight feathers, a gold arm along the leading edge ending in a spur and a sun gem
  at the wrist); between the wings, through pointed windows rimmed in gold, a sun-core burns white-gold. A gold
  circlet crowns the sphere, a spire lifts a small sun above it and a halo floats over all. Beneath the head a
  pair of spread gold-and-white wings forms the guard; the long white haft is wound in gold filigree and a
  spiral of blue-white silk, its grip bound crosswise in silk, silk ribbons flutter from a band below the
  guard, and the pommel is a sun gem in a burst of gold rays.

An ordinary weapons3d.Weapon builder: WEAPONS maps the key to a function returning an unfinished Weapon, ICONS
the key to a function returning its 16x16 inventory sprite.

Painting works in the weapon's own frame: `_paint` hands every texel of a box's faces to a function together
with the point of the weapon it covers (after the box's rotation), so patterns run on unbroken across the
boxes a part is built from, and shapes are cut out of a box by leaving texels clear. A texel painted as
`Lit(colour)` glows in the dark like the glowing boxes do.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from modelkit import rgba, shade, mix
from weapons3d import Weapon, GRIP, GLOW_ALPHA
from icons import Sprite

CLEAR = (0, 0, 0, 0)
RES = 4


class Lit:
    """A colour for a texel that glows."""
    __slots__ = ("c",)

    def __init__(self, c):
        self.c = c


class HolyWeapon(Weapon):
    """A Weapon painted at 4 texels a unit whose single painted texels may glow."""

    def __init__(self, key, kind):
        super().__init__(key, kind, res=RES)
        self.glow_texels = []  # (cube, face, x, y)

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


# ------------------------------------------------------------------ painting kit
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
    """The rotation (rx, ry, 0) that turns +Y onto the unit vector d (Bedrock's order: X, then Y)."""
    dx, dy, dz = d
    ax = math.acos(max(-1.0, min(1.0, dy)))
    if ax < 1e-4:
        return (0, 0, 0)
    ay = math.atan2(dx, dz)
    return (round(-math.degrees(ax), 3), round(math.degrees(ay), 3), 0)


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
SIDES = ("right", "front", "left", "back")


def _paint(w, c, fn, faces=None):
    """Calls fn(face, p, q, x, y) for every texel of the box's faces: p is the point it covers in the weapon's
    frame (rotation applied), q the same point before the box's rotation, (x, y) the texel in the face. A colour
    returned is painted (CLEAR cuts the texel out, Lit(colour) makes it glow); None leaves it."""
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
                if isinstance(col, Lit):
                    f.px(x, y, col.c)
                    w.glow_texels.append((c, f, x, y))
                else:
                    f.px(x, y, col)


def vbox(w, lo, size, color, inflate=0.0, glow=False, rotation=None, pivot=None):
    """A box placed by its visible low corner (inflate already applied), sizes whole numbers."""
    x, y, z = (lo[i] + inflate for i in range(3))
    return w.box(x, y, z, size[0], size[1], size[2], color, glow=glow, inflate=inflate, noise=0,
                 rotation=rotation, pivot=pivot)


def seg(w, p, q, t, color, glow=False, inflate=0.0, extra=0.2):
    """A t x n x t box laid from p to q (centred on the middle, long enough to close the joints)."""
    p, q = np.array(p, float), np.array(q, float)
    d = q - p
    length = float(np.linalg.norm(d))
    n = max(1, math.ceil(length + extra - 2 * inflate - 1e-6))
    mid = (p + q) / 2
    rot = _dir_rot(d / length)
    return w.box(mid[0] - t / 2, mid[1] - n / 2, mid[2] - t / 2, t, n, t, color, glow=glow, inflate=inflate,
                 noise=0, rotation=rot if any(rot) else None, pivot=tuple(mid) if any(rot) else None)


def limb(w, start, rots, seg_len, n_sec, inflate, r0, r1, colour, glow=False, overlap=0.12, point=True):
    """A tapering spike or ray: square-sectioned boxes chained end to end, each turned by its own rotation
    (the box runs up its local +Y from its pivot), their sides cut down from radius r0 at the root to r1 at the
    end. colour(face, u, x, y) paints a texel, u running 0..1 from root to end. Returns the end point."""
    p = np.array(start, float)
    vis = seg_len + 2 * inflate
    step = vis - overlap
    total = step * len(rots) + overlap
    half = (n_sec + 2 * inflate) / 2
    last = len(rots) - 1
    for k, rot in enumerate(rots):
        piv = tuple(float(v) for v in p)
        c = vbox(w, (p[0] - half, p[1] - overlap, p[2] - half), (n_sec, seg_len, n_sec), "#808080",
                 inflate=inflate, glow=glow, rotation=tuple(rot), pivot=piv)

        def fn(f, P, q, x, y, k=k, piv=piv):
            a = k * step + (q[1] - piv[1]) + overlap
            u = max(0.0, min(1.0, a / total))
            r = r0 + (r1 - r0) * u
            if f in ("right", "left"):
                off = abs(q[2] - piv[2])
            elif f in ("front", "back"):
                off = abs(q[0] - piv[0])
            else:
                off = 0.0
                if f == "top" and k == last and point and r1 < 0.2:
                    return CLEAR
            if off > r + 0.015:
                return CLEAR
            return colour(f, u, x, y)
        _paint(w, c, fn)
        p = p + _rot_matrix(*rot) @ np.array((0.0, step, 0.0))
    return p


def _ramp(stops, t):
    """Colour along a list of (position, colour) stops."""
    t = max(stops[0][0], min(stops[-1][0], t))
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            return mix(c0, c1, 0 if t1 == t0 else (t - t0) / (t1 - t0))
    return rgba(stops[-1][1])


# ------------------------------------------------------------------ palette
MARBLE_L, MARBLE, MARBLE_M, VEIN = "#fffdf8", "#f1eee6", "#dedbd6", "#b9bccb"
WHITE_L, WHITE, WHITE_M, WHITE_D, WHITE_DD = "#ffffff", "#f6f5f0", "#e2e3ea", "#bfc5d8", "#8f97b4"
GOLD_LL, GOLD_L, GOLD, GOLD_M, GOLD_D, GOLD_DD = "#fff4c4", "#ffe07a", "#e7b63e", "#c8942a", "#946414", "#5a3a08"
SUN_W, SUN_C, SUN_L, SUN, SUN_O, SUN_R = "#ffffff", "#fffbe2", "#fff0a0", "#ffd450", "#ffaa2e", "#f07818"
SILK_L, SILK, SILK_M, SILK_D, SILK_DD = "#f4f9ff", "#d8e8ff", "#acc8f0", "#7c9fd6", "#4e6eaa"
QUILL = "#ecd8a0"

YC = 14.0  # the centre of the head
GY = YC - 4.35  # the winged guard
HEX = (0, 60, -60)  # the head is built of hexagonal prisms: three boxes turned 60 degrees apart


def _gold(f, x=0, y=0, seed=0):
    """Plain polished gold by face: lit from the top and the right."""
    col = {"top": GOLD_L, "right": GOLD, "front": GOLD, "left": GOLD_M, "back": GOLD_M, "bottom": GOLD_D}[f]
    if _hash(x, y, seed, len(f)) > 0.86:
        col = shade(col, 1.08)
    return col


def _gold_col(f, u, x, y):
    """Gold for limb(): brighter towards the point."""
    col = _ramp([(0, GOLD_M), (0.6, GOLD), (1, GOLD_LL)], u)
    if f in ("right", "front", "top") and x == 1:
        return mix(col, GOLD_LL, 0.5)
    if f in ("left", "back"):
        return shade(col, 0.86)
    return col


def _ray_col(f, u, x, y):
    """A ray of the sun: gold at the root, white-gold at its point."""
    col = _ramp([(0, GOLD), (0.55, GOLD_L), (1, GOLD_LL)], u)
    if f in ("left", "back", "bottom"):
        col = shade(col, 0.85)
    return col


def _marble(p, x, y, seed=0, gold=True):
    """White marble: soft clouding, grey-blue veins and the odd thread of gold, all running on in 3D."""
    cl = 0.5 + 0.5 * math.sin(p[1] * 0.9 + p[2] * 1.3 + p[0] * 0.7)
    col = mix(MARBLE_L, MARBLE, cl)
    n = math.sin(p[0] * 1.6 + p[1] * 1.05 + 1.5 * math.sin(p[2] * 2.1 + p[1] * 1.6))
    if abs(n) < 0.16:
        col = mix(col, VEIN, 0.55 - abs(n) * 2)
    b = math.sin(p[1] * 1.2 - p[0] * 2.2 + 1.3 * math.sin(p[2] * 1.7 - p[1] * 0.6) + 0.7)
    if gold and abs(b) < 0.035:
        col = mix(col, GOLD, 0.75)
    if _hash(x, y, seed) > 0.92:
        col = shade(col, 0.97)
    return col


def _face_axes(p):
    """The nearest of the hexagonal head's six faces to p (their centres lie at 30 + 60k degrees round Y,
    measured from +Z towards +X): its angle, and p's offset across it."""
    phi = math.degrees(math.atan2(p[0], p[2]))
    c = 30 + 60 * round((phi - 30) / 60)
    a = math.radians(c)
    return c, p[0] * math.cos(a) - p[2] * math.sin(a)


def _window(v):
    """The half width of a pointed window at height v from the head's centre."""
    return max(0.0, 0.72 * (1 - (v / 1.4) ** 2))


# ------------------------------------------------------------------ the wing
class Wing:
    """A wing drawn in a plane: an arm from shoulder S to wrist Wr with the feathers hanging from it along D.
    A point P of the plane is measured as P = S + t (Wr - S) + s D: t along the arm, s down the feathers.
    `tip(r)` gives the height at which a feather hanging at plane position r ends."""

    def __init__(self, S, Wr, D, nf, tip, coverts=1.15, arm=0.3, seed=0):
        self.S = np.array(S, float)
        self.A = np.array(Wr, float) - self.S
        d = np.array(D, float)
        self.D = d / np.linalg.norm(d)
        self.nf, self.tip, self.cov, self.arm, self.seed = nf, tip, coverts, arm, seed
        self.det = self.A[0] * self.D[1] - self.A[1] * self.D[0]

    def coords(self, P):
        r = np.array(P, float) - self.S
        t = (r[0] * self.D[1] - r[1] * self.D[0]) / self.det
        s = (self.A[0] * r[1] - self.A[1] * r[0]) / self.det
        return t, s

    def at(self, P):
        """None outside the wing; else (part, t, s, x, k, left): part is 'arm', 'covert' or 'flight', x runs
        0..1 across a feather, `left` is how far above the feather's tip the point is."""
        t, s = self.coords(P)
        if t < -0.02 or t > 1.0 or s < -0.2:
            return None
        k = min(self.nf - 1, max(0, int(t * self.nf)))
        x = t * self.nf - k
        tc = (k + 0.5) / self.nf
        C = self.S + tc * self.A
        s_tip = (C[1] - self.tip(C[0])) / -self.D[1]
        s_lim = s_tip - 0.5 * (2 * x - 1) ** 2
        if s > s_lim:
            return None
        if s < self.arm:
            return ("arm", t, s, x, k, s_lim - s)
        if s < self.arm + self.cov:
            return ("covert", t, s, x, k, s_lim - s)
        return ("flight", t, s, x, k, s_lim - s)

    def colour(self, hit, face, xi, yi):
        part, t, s, x, k, left = hit
        if part == "arm":
            return GOLD_L if s < 0.05 else GOLD
        if part == "covert":
            # two rows of small rounded feathers washed with gold, each row offset half a feather
            row_h = self.cov / 2
            j = int((s - self.arm) / row_h)
            n = self.nf * 1.6
            xc = (t * n + 0.5 * j) % 1.0
            sc = ((s - self.arm) - j * row_h) / row_h
            edge = 0.55 + 0.45 * math.sqrt(max(0.0, 1 - (2 * xc - 1) ** 2))
            if sc > edge:
                return GOLD_M if j == 0 else WHITE_D
            if sc > edge - 0.25:
                return GOLD_L if j == 0 else WHITE_M
            if xc < 0.3:
                return WHITE_L
            return GOLD_LL if j == 0 else WHITE
        # the flight feathers: lit on the left edge, shadowed under the next feather, a gold quill down the middle
        cool = min(1.0, max(0.0, (s - self.arm - self.cov) / 4.0))
        col = mix(WHITE_L, WHITE_M, cool)
        if x > 0.78:
            col = WHITE_D if x > 0.9 else mix(col, WHITE_D, 0.5)
        elif x < 0.2:
            col = WHITE_L
        elif abs(x - 0.45) < 0.1 and left > 0.3:
            col = GOLD_L if k % 2 == 0 else QUILL
        if left < 0.26:
            col = SILK_D if x > 0.6 else SILK_M  # the feather's tip, shadowed blue
        return col


def _wing_plate(w, box, wing, frame, covert_only=False):
    """Paints a plate (a box thin in X) as the wing: texels outside are cut away. frame(p, q) gives the
    point's (r, v) in the wing's plane."""
    def fn(f, p, q, x, y):
        hit = wing.at(frame(p, q))
        if hit is None or (covert_only and hit[0] == "flight"):
            return CLEAR
        if f not in SIDES_X:
            return GOLD_M if hit[0] == "arm" else WHITE_D if hit[0] == "flight" else WHITE_M
        return wing.colour(hit, f, x, y)
    _paint(w, box, fn)


# ------------------------------------------------------------------ Judgement of the Seraphim
def seraphim_judgement():
    """Judgement of the Seraphim (god-tier holy mace)."""
    w = HolyWeapon("seraphim_judgement", "heavy")

    # ================================================================ the haft
    haft = vbox(w, (-0.7, -4.8, -0.7), (2, 15, 2), WHITE, inflate=-0.3)

    def haft_paint(f, p, q, x, y):
        if f not in SIDES:
            return GOLD_M
        th = math.atan2(p[0], p[2]) / (2 * math.pi)
        col = _marble(p, x, y, 3, gold=False)
        col = mix(col, WHITE_M, 0.25) if f in ("left", "back") else col
        # gold filigree: a fine double helix with little curls budding off it
        for k in (0.0, 0.5):
            ph = (th + p[1] / 2.6 + k) % 1.0
            if abs(ph - 0.5) < 0.055:
                return GOLD_L if f in ("right", "front") else GOLD
            if 0.06 < abs(ph - 0.5) < 0.14 and int(p[1] * 4) % 5 == 0:
                return GOLD_M
        return col
    _paint(w, haft, haft_paint)

    # the grip, bound crosswise in blue-white silk with gold thread between the turns
    grip = vbox(w, (-0.85, -4.15, -0.85), (2, 8, 2), SILK, inflate=-0.15)

    def grip_paint(f, p, q, x, y):
        if f not in SIDES:
            return CLEAR
        a = (x + y) % 8
        b = (y - x) % 8
        if a == 0 or b == 0:
            return GOLD if a == 0 else GOLD_M
        col = SILK if (y // 4) % 2 == 0 else SILK_L
        if a == 1 or b == 7:
            col = SILK_D
        elif a in (2, 3):
            col = mix(col, WHITE_L, 0.4)
        return shade(col, 0.9) if f in ("left", "back") else col
    _paint(w, grip, grip_paint)

    # the silk ribbon wound in a spiral up the haft between the grip and the guard
    sleeve = vbox(w, (-0.78, 4.0, -0.78), (2, 5, 2), SILK, inflate=-0.22)

    def sleeve_paint(f, p, q, x, y):
        if f not in SIDES:
            return CLEAR
        th = math.atan2(p[0], p[2]) / (2 * math.pi)
        ph = (-th + p[1] / 1.9) % 1.0
        if ph > 0.34:
            return CLEAR
        if ph < 0.05 or ph > 0.29:
            return GOLD_L if ph < 0.05 else GOLD_M
        col = _ramp([(0.05, SILK_L), (0.17, SILK), (0.29, SILK_M)], ph)
        return shade(col, 0.9) if f in ("left", "back") else col
    _paint(w, sleeve, sleeve_paint)

    # gold bands, engraved
    def band(y0, wd=1.8, seed=0):
        c = vbox(w, (-wd / 2, y0, -wd / 2), (2, 1, 2), GOLD, inflate=(wd - 2) / 2)

        def fn(f, p, q, x, y):
            if f in ("top", "bottom"):
                return GOLD_L if f == "top" else GOLD_D
            if y == 0:
                return GOLD_LL
            if y == 2 and x % 2 == 0:
                return Lit(GOLD_LL) if x % 4 == 0 else GOLD_D
            col = _gold(f, x, y, seed)
            return col
        _paint(w, c, fn)
        return c
    band(-5.0, seed=1)
    band(3.4, seed=2)
    band(8.95, seed=3)
    band(6.6, wd=1.7, seed=4)

    # ================================================================ the pommel: a sun gem in a burst of rays
    PY = -6.55
    cup = vbox(w, (-0.95, -5.75, -0.95), (2, 1, 2), GOLD, inflate=-0.05)
    _paint(w, cup, lambda f, p, q, x, y: GOLD_LL if (f in SIDES and y == 0) else _gold(f, x, y, 5))
    for rot, inf in (((0, 0, 0), -0.12), ((0, 45, 0), -0.28), ((45, 0, 0), -0.28)):
        orb = vbox(w, (-1 - inf, PY - 1 - inf, -1 - inf), (2, 2, 2), SUN, inflate=inf, glow=True,
                   rotation=rot if any(rot) else None, pivot=(0, PY, 0) if any(rot) else None)

        def orb_paint(f, p, q, x, y):
            d = math.sqrt((p[0]) ** 2 + (p[1] - PY - 0.3) ** 2 + (p[2]) ** 2)
            return _ramp([(0.35, SUN_W), (0.7, SUN_L), (0.95, SUN), (1.2, SUN_O)], d)
        _paint(w, orb, orb_paint)
    for i, ang in enumerate(range(45, 360, 45)):
        a = math.radians(ang)
        d = (0.0, math.cos(a), math.sin(a))
        start = (0.0, PY + d[1] * 0.75, d[2] * 0.75)
        if ang == 180:
            limb(w, start, [_dir_rot(d)], 2, 1, -0.1, 0.38, 0.03, _ray_col, overlap=0.0)
        else:
            ln = 1 if i % 2 == 0 else 2
            limb(w, start, [_dir_rot(d)], ln, 1, -0.2 if ln == 1 else -0.25, 0.3, 0.03, _ray_col, overlap=0.0)
    for sx in (-1, 1):
        for ang in (110, 160):
            a = math.radians(ang)
            d = (sx * math.sin(a), math.cos(a), 0.0)
            start = (d[0] * 0.75, PY + d[1] * 0.75, 0.0)
            limb(w, start, [_dir_rot(d)], 1, 1, -0.2, 0.28, 0.03, _ray_col, overlap=0.0)

    # ================================================================ the head: a crowned sphere of marble
    # Four hexagonal tiers, each a little narrower and taller than the last, round off into a sphere: a gold
    # belt at the equator, marble above and below. Six pointed windows pierce the belt and the tier behind it;
    # inside, the tiers are cut away so the windows look straight onto the sun-core.
    TIERS = (  # box w, h, a, inflate -> inradius, half height
        (6, 1, 4, -0.2),   # 2.8, 0.3: the gold belt
        (5, 3, 3, 0.0),    # 2.5, 1.5
        (4, 4, 2, 0.1),    # 2.1, 2.1
        (3, 5, 2, -0.1),   # 1.4, 2.4
    )

    def shell_paint(tier):
        def fn(f, p, q, x, y):
            v = p[1] - YC
            av = abs(v)
            r = math.hypot(p[0], p[2])
            if f in ("top", "bottom"):
                if tier == 0:
                    _c, s0 = _face_axes(p)
                    if r < 2.48 or abs(s0) < _window(0.0) + 0.05:
                        return CLEAR  # inside the tier above, or open over the window
                    return GOLD_L if f == "top" else GOLD_D
                col = _marble(p, x, y, 10 + tier, gold=False)
                if tier in (1, 2) and r > (2.35 if tier == 1 else 1.9):
                    col = GOLD if f == "top" else GOLD_M  # a gold rim round each step
                return col if f == "top" else shade(col, 0.8)
            c, s = _face_axes(p)
            win = av < 1.35 and abs(s) < _window(v)
            rim = av < 1.5 and abs(s) < _window(v * 0.9) + 0.28
            if tier == 0:  # the gold belt
                if win:
                    return CLEAR
                if rim:
                    return Lit(GOLD_LL) if abs(s) < _window(v * 0.9) + 0.14 else Lit(GOLD_L)
                if y == 0:
                    return GOLD_LL
                return GOLD_M if (x % 4 == 0) else GOLD
            if tier == 1:
                if av < 0.25:
                    return CLEAR  # behind the belt
                if win:
                    return CLEAR
                if rim:
                    return Lit(GOLD_LL) if abs(s) < _window(v * 0.9) + 0.14 else Lit(GOLD_L)
                if abs(s) > 1.25:
                    return GOLD_M
                return _marble(p, x, y, 11)
            if tier == 2:
                if av < 1.45:
                    return CLEAR  # inside: only ever seen through the windows
                if 1.62 < av < 1.9 and abs(s) < 0.95 and x % 3 == 1:
                    return Lit(GOLD_L) if abs(s) < 0.25 else GOLD  # a row of gold studs
                return _marble(p, x, y, 12)
            if v < -2.15:
                return GOLD if v > -2.3 else GOLD_M
            return _marble(p, x, y, 13)
        return fn

    for tier, (bw, bh, ba, inf) in enumerate(TIERS):
        for ang in HEX:
            c = w.box(-bw / 2, YC - bh / 2, -ba / 2, bw, bh, ba, MARBLE, inflate=inf, noise=0,
                      rotation=(0, ang, 0) if ang else None, pivot=(0, YC, 0) if ang else None)
            _paint(w, c, shell_paint(tier))

    # the sun-core inside, seen burning through the windows
    for ang in HEX:
        c = w.box(-2, YC - 2, -1, 4, 4, 2, SUN, inflate=-0.2, glow=True, noise=0,
                  rotation=(0, ang, 0) if ang else None, pivot=(0, YC, 0) if ang else None)

        def core(f, p, q, x, y):
            if f in ("top", "bottom"):
                return SUN_O
            _c, s = _face_axes(p)
            v = p[1] - YC
            d = math.hypot(s / 0.75, v / 1.4)
            ang_ = math.atan2(v, s)
            flare = 0.14 * math.cos(ang_ * 6)
            return _ramp([(0.0, SUN_C), (0.15, SUN_L), (0.4, SUN), (0.7, SUN_O), (1.0, SUN_R)], d - flare)
        _paint(w, c, core)

    # ---- the six folded wings: flanges rising at the hexagon's corners
    def flange_tip(r):
        if r >= 3.9:
            return -0.35 + (r - 3.9) * 1.2
        return -0.35 - 3.45 * ((3.9 - r) / 2.75) ** 0.85

    flange = Wing(S=(1.25, 2.75), Wr=(4.25, 3.75), D=(-0.06, -1), nf=4, tip=flange_tip, coverts=1.2, arm=0.3)
    for i in range(6):
        ang = i * 60
        rot = (0, ang, 0) if ang else None
        piv = (0, YC, 0) if ang else None
        frame = lambda p, q: (q[2], q[1] - YC)
        plate = vbox(w, (-0.15, YC - 4.15, 0.9), (1, 9, 5), WHITE, inflate=-0.35, rotation=rot, pivot=piv)
        _wing_plate(w, plate, flange, frame)
        cov = vbox(w, (-0.28, YC + 1.2, 1.05), (1, 3, 4), WHITE, inflate=-0.22, rotation=rot, pivot=piv)
        _wing_plate(w, cov, flange, frame, covert_only=True)
        # the gold arm along the leading edge, a spur rising from the wrist and a sun gem set in it
        m = _rot_matrix(0, ang, 0)
        P = lambda r, v: tuple(m @ np.array((0.0, v, r)) + np.array((0.0, YC, 0.0)))
        arm = seg(w, P(1.1, 2.72), P(4.2, 3.74), 1, GOLD, inflate=-0.29, extra=0.1)
        _paint(w, arm, lambda f, p, q, x, y: _gold(f, x, y, i))
        d = m @ np.array((0.0, 0.8, 0.6))
        limb(w, P(4.1, 3.68), [_dir_rot(tuple(d / np.linalg.norm(d)))], 1, 1, -0.2, 0.26, 0.03, _gold_col,
             overlap=0.0)
        g = P(4.1, 3.62)
        gem = w.box(g[0] - 0.5, g[1] - 0.5, g[2] - 0.5, 1, 1, 1, SUN, glow=True, inflate=-0.27, noise=0,
                    rotation=(0, ang + 45, 0), pivot=g)
        _paint(w, gem, lambda f, p, q, x, y: SUN_W if f == "top" else SUN_L if (x + y) % 3 else SUN)

    # ---- the crown: a gold circlet over the sphere, six points between the wings
    for ang in HEX:
        c = w.box(-1.5, YC + 2.4, -1, 3, 1, 2, GOLD, inflate=0.2, noise=0,
                  rotation=(0, ang, 0) if ang else None, pivot=(0, YC, 0) if ang else None)

        def circlet(f, p, q, x, y):
            r = math.hypot(p[0], p[2])
            if f == "top":
                return CLEAR if r < 1.3 else GOLD_L
            if f == "bottom":
                return GOLD_D
            _c, s = _face_axes(p)
            if y == 0:
                return GOLD_LL
            if y == 4:
                return GOLD_D
            if abs(s) < 0.2 and 1 <= y <= 3:
                return Lit(SILK_L) if y == 2 else Lit(SILK_M)  # a sapphire under each point
            if y == 2 and abs(s) > 0.5 and x % 2 == 0:
                return GOLD_D
            return GOLD if f in ("right", "front") else GOLD_M
        _paint(w, c, circlet)
    for k in range(6):
        a = math.radians(30 + 60 * k)
        d = np.array((math.sin(a) * 0.3, 1.0, math.cos(a) * 0.3))
        d /= np.linalg.norm(d)
        limb(w, (math.sin(a) * 1.5, YC + 3.45, math.cos(a) * 1.5), [_dir_rot(tuple(d))], 2, 1, -0.28, 0.22, 0.03,
             _gold_col, overlap=0.0)

    # ---- the spire, a small sun at its head and a point of gold above
    stem = seg(w, (0, YC + 2.7, 0), (0, YC + 4.4, 0), 1, GOLD, inflate=-0.22)
    _paint(w, stem, lambda f, p, q, x, y: GOLD_LL if (f in SIDES and y % 4 == 0) else _gold(f, x, y, 9))
    SY = YC + 5.0
    for rot, inf in (((0, 0, 0), -0.22), ((0, 45, 0), -0.3)):
        orb = vbox(w, (-1 - inf, SY - 1 - inf, -1 - inf), (2, 2, 2), SUN, inflate=inf, glow=True,
                   rotation=rot if any(rot) else None, pivot=(0, SY, 0) if any(rot) else None)

        def sun_paint(f, p, q, x, y):
            if f == "top":
                return SUN_C
            if f == "bottom":
                return SUN_O
            d = math.hypot(x - 3.5, y - 3.0) / 4.0
            return _ramp([(0.0, SUN_W), (0.3, SUN_C), (0.6, SUN_L), (0.85, SUN), (1.1, SUN_O)], d)
        _paint(w, orb, sun_paint)
    limb(w, (0, SY + 0.6, 0), [(0, 45, 0)], 2, 1, -0.1, 0.32, 0.03, _gold_col, overlap=0.0)

    # ---- the halo, floating above
    HY, HR = YC + 7.1, 2.1
    n = 14
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        p0 = (HR * math.sin(a0), HY, HR * math.cos(a0))
        p1 = (HR * math.sin(a1), HY, HR * math.cos(a1))
        h = seg(w, p0, p1, 1, SUN_L, glow=True, inflate=-0.3, extra=0.15)

        def halo(f, p, q, x, y):
            if f == "top":
                return SUN_W
            if f == "bottom":
                return SUN
            return SUN_C if (x + y) % 3 else SUN_W
        _paint(w, h, halo)
    w.tip = (0.0, SY, 0.0)

    # ================================================================ the guard: a pair of spread wings
    collar = vbox(w, (-1.0, GY - 0.9, -1.0), (2, 2, 2), GOLD, inflate=0.0)

    def collar_paint(f, p, q, x, y):
        if f in ("top", "bottom"):
            return GOLD_L if f == "top" else GOLD_D
        if y in (0, 7):
            return GOLD_LL if y == 0 else GOLD_D
        if f in SIDES_X and 2 <= y <= 5 and 2 <= x <= 5:  # a sun gem set in each side
            dd = abs(x - 3.5) + abs(y - 3.5)
            return Lit(SUN_W) if dd < 1.1 else Lit(SUN) if dd < 2.1 else GOLD_D
        return _gold(f, x, y, 21)
    _paint(w, collar, collar_paint)
    flare = vbox(w, (-1.3, GY + 1.0, -1.3), (3, 1, 3), GOLD, inflate=-0.2)
    _paint(w, flare, lambda f, p, q, x, y: GOLD_LL if (f in SIDES and y == 0) else _gold(f, x, y, 22))

    def guard_tip(u):
        t = max(0.0, min(1.0, (u - 0.8) / 3.9))
        return -0.55 - 1.55 * t ** 0.8

    guard = Wing(S=(0.85, 0.55), Wr=(4.75, 1.55), D=(0.3, -1), nf=5, tip=guard_tip, coverts=0.85, arm=0.28)
    for sz in (-1, 1):
        frame = lambda p, q, sz=sz: (q[2] * sz, q[1] - GY)
        lo_z = 0.55 if sz > 0 else -0.55 - 5.24
        plate = vbox(w, (-0.12, GY - 2.75, lo_z), (1, 6, 6), WHITE, inflate=-0.38)
        _wing_plate(w, plate, guard, frame)
        lo_z = 0.7 if sz > 0 else -0.7 - 4.5
        cov = vbox(w, (-0.25, GY - 0.55, lo_z), (1, 3, 5), WHITE, inflate=-0.25)
        _wing_plate(w, cov, guard, frame, covert_only=True)
        arm = seg(w, (0, GY + 0.5, sz * 0.75), (0, GY + 1.6, sz * 4.8), 1, GOLD, inflate=-0.27, extra=0.1)
        _paint(w, arm, lambda f, p, q, x, y: _gold(f, x, y, 30))
        d = np.array((0.0, 0.75, sz * 0.66))
        limb(w, (0, GY + 1.5, sz * 4.7), [_dir_rot(tuple(d / np.linalg.norm(d)))], 1, 1, -0.15, 0.32, 0.03,
             _gold_col, overlap=0.0)
        g = (0.0, GY + 1.42, sz * 4.6)
        gem = w.box(-0.5, g[1] - 0.5, g[2] - 0.5, 1, 1, 1, SUN, glow=True, inflate=-0.27, noise=0,
                    rotation=(45, 0, 0), pivot=g)
        _paint(w, gem, lambda f, p, q, x, y: SUN_W if f == "top" else SUN_L if (x + y) % 3 else SUN)

    # ================================================================ silk ribbons fluttering from the band
    for sz, dirs in ((1, ((0.15, -0.8, 1.0), (0.05, -1, 0.3), (-0.1, -1, 0.55), (0.08, -1, 0.05))),
                     (-1, ((-0.12, -0.9, -0.9), (0.06, -1, -0.15), (-0.06, -1, -0.5), (0.1, -1, -0.1)))):
        p = np.array((0.0, 7.0, sz * 0.7))
        for j, d in enumerate(dirs):
            d = np.array(d, float)
            d /= np.linalg.norm(d)
            L = 1.2 if j == 0 else 1.75
            q = p + d * L
            mid = (p + q) / 2
            rot = _dir_rot(tuple(d))
            rb = w.box(mid[0] - 0.5, mid[1] - 1.5, mid[2] - 1, 1, 3, 2, SILK, inflate=-0.45, noise=0,
                       rotation=rot, pivot=tuple(mid))
            last = j == len(dirs) - 1

            def ribbon(f, P, Q, x, y, j=j, last=last, rb=rb):
                if f not in SIDES_X:
                    return CLEAR
                fh = rb.right.h
                if x in (0, 7):
                    return CLEAR
                if last:
                    depth = fh - 1 - y
                    if abs(x - 3.5) < 2.4 - depth * 0.8:
                        return CLEAR
                if x in (1, 6):
                    return GOLD if x == 1 else GOLD_M
                fold = math.sin((y + j * fh) * 0.45 + x * 0.3)
                col = _ramp([(-1, SILK), (0, SILK_L), (1, WHITE_L)], fold)
                if j == 0 and y < 3:
                    col = SILK_M  # gathered under the band
                return shade(col, 0.88) if f == "left" else col
            _paint(w, rb, ribbon)
            p = q - d * 0.1
    return w


# ------------------------------------------------------------------ icon
def seraphim_icon():
    """The mace in the inventory: a white haft wound in gold and silk rising from a sun-gem pommel through a
    pair of spread wings to a white-and-gold head of folded wings with a sun burning at its heart, a crown
    and a halo above it."""
    rows = [
        ".........hHHHHh.",
        "...........LG...",
        ".........G.GL.G.",
        "........LGGLLGGL",
        "........WGmmmmGW",
        "........WWmSSmWW",
        "........WWoCCoWW",
        "........dWmSSmWd",
        "........s.GGGG.s",
        ".........GG.....",
        "........WR......",
        ".......LG.......",
        "......WR........",
        "...L.WR.........",
        "..LCLg..........",
        "...o............",
    ]
    pal = {"h": SUN_L, "H": SUN_W, "G": GOLD, "g": GOLD_M, "L": GOLD_L, "W": WHITE, "d": WHITE_D,
           "m": MARBLE, "o": SUN_O, "S": SUN, "C": SUN_W, "R": SILK_M, "s": SILK_M}
    s = Sprite().stamp(rows, pal)
    return s.outline(0.35).img


WEAPONS = {"seraphim_judgement": seraphim_judgement}
ICONS = {"seraphim_judgement": seraphim_icon}
