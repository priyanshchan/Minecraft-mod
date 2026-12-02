"""A god-tier arcane staff, modelled finely (4 texels per model unit) and painted texel by texel.

* Polaris, Staff of the Seven Stars (staff, arcane): a tall staff of deep midnight-blue star-iron, wound in
  silver filigree and strewn with tiny painted stars that glow. Silver bands engraved with constellations (their
  stars lit) ring the shaft; the grip is wrapped in violet silk crossed with silver thread; the foot is a
  pointed silver spike set with a small star gem. At the head a silver crescent moon cradles a crown of four
  curling silver arms, and in the crown burns Polaris itself: a bright white star crystal throwing out the long
  four-pointed rays of a twinkling star. Round it, on a tilted ring, float seven smaller star crystals of
  differing brightness, linked by thin threads of violet-white light into a constellation; star charms hang on
  fine chains from the crescent and the collar.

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


class StarWeapon(Weapon):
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


def _unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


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
DIM = ("left", "back")  # the faces turned from the light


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


def cbox(w, centre, size, color, inflate=0.0, glow=False, rotation=None):
    """A box centred on a point, turned about that point."""
    x, y, z = (centre[i] - size[i] / 2 for i in range(3))
    rot = rotation if rotation and any(rotation) else None
    return w.box(x, y, z, size[0], size[1], size[2], color, glow=glow, inflate=inflate, noise=0,
                 rotation=rot, pivot=tuple(centre) if rot else None)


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


def ray(w, start, d, length, r0, colour=None, glow=True):
    """A pointed ray of `length` from `start` along d, r0 its half width at the root."""
    inf = max(-0.45, min(0.0, r0 - 0.5 + 0.02))
    n = max(1, round(length - 2 * inf))
    return limb(w, tuple(start), [_dir_rot(tuple(_unit(d)))], n, 1, inf, r0, 0.02, colour or _ray_col, glow=glow,
                overlap=0.0)


# ------------------------------------------------------------------ palette
IRON_DD, IRON_D, IRON, IRON_M, IRON_L = "#070a1c", "#0d1430", "#152048", "#1f2d62", "#2d3f82"
NEBULA = "#3a2a78"
SIL_W, SIL_L, SIL, SIL_M, SIL_D, SIL_DD = "#ffffff", "#e8ecf6", "#c6ccdc", "#9ca3bb", "#6d7493", "#454b66"
STAR_W, STAR_C, STAR_L, STAR, STAR_M, STAR_D = "#ffffff", "#f6f2ff", "#e0d6ff", "#bba6ff", "#9273f2", "#6a4cd4"
SILK_L, SILK, SILK_M, SILK_D = "#6f5bb8", "#4d3b92", "#382a72", "#231a4e"

FOOT = -9.8  # where the shaft meets the foot
NECK = 13.0  # where the shaft meets the head
CY = 19.2  # the heart of the star


def _silver(f, x=0, y=0, seed=0):
    """Polished silver by face: lit from the top and the right."""
    col = {"top": SIL_L, "right": SIL, "front": SIL, "left": SIL_M, "back": SIL_M, "bottom": SIL_D}[f]
    if _hash(x, y, seed, len(f)) > 0.88:
        col = shade(col, 1.06)
    return col


def _silver_col(f, u, x, y):
    """Silver for limb(): brighter towards the point."""
    col = _ramp([(0, SIL_M), (0.6, SIL), (1, SIL_W)], u)
    if f in ("right", "front", "top") and x == 1:
        return mix(col, SIL_W, 0.5)
    if f in DIM:
        return shade(col, 0.84)
    return col


def _ray_col(f, u, x, y):
    """A ray of starlight: lavender at the root, white at the point."""
    col = _ramp([(0, STAR), (0.45, STAR_L), (1, STAR_W)], u)
    if f in ("left", "back", "bottom"):
        col = mix(col, STAR_M, 0.25)
    return col


def _star_iron(p, f, x, y, seed=0):
    """Midnight star-iron: a dark blue clouded faintly with violet nebula, lit along its upper right faces."""
    cl = 0.5 + 0.5 * math.sin(p[1] * 0.55 + 1.7 * math.sin(p[1] * 0.23 + seed) + (p[0] - p[2]) * 1.4)
    col = mix(IRON, IRON_M, cl * 0.8)
    neb = math.sin(p[1] * 0.9 + 2.0 * math.sin(p[1] * 0.31 + p[0] * 2 + seed * 0.7))
    if neb > 0.55:
        col = mix(col, NEBULA, (neb - 0.55) * 1.4)
    if f in DIM:
        col = shade(col, 0.78)
    elif f == "right" and x == 0 or f == "front" and x == 0:
        col = mix(col, IRON_L, 0.6)  # the lit edge
    return col


def _starfield(f, p, x, y, seed, density=0.035):
    """Tiny painted stars that glow, scattered over star-iron; None where there is none."""
    h = _hash(x, int(p[1] * 4), seed, len(f) * 7)
    if h < density * 0.3:
        return Lit(STAR_W)
    if h < density:
        return Lit(STAR_L) if h < density * 0.65 else Lit(STAR)
    return None


# ------------------------------------------------------------------ constellations engraved on the bands
# 8 texels round each face by 6 tall: '*' a bright star, '+' a dim star, '-' a line of the figure.
CONSTELLATIONS = [
    ["........",
     ".*......",
     "..-.....",
     "...+--*.",
     "......-.",
     ".....*.."],
    ["....*...",
     "...-....",
     "..+.....",
     "..-..-*.",
     "..*-+...",
     "........"],
    ["........",
     "*-+.....",
     "...-....",
     "....*...",
     "....-...",
     "....+-*."],
    ["......*.",
     ".+...-..",
     "..-.+...",
     "...*....",
     "........",
     ".*......"],
]


def _band(w, y0, h=1, wd=1.9, seed=0, engraved=False):
    """A silver band round the shaft; engraved bands carry a constellation on each face, its stars lit."""
    c = vbox(w, (-wd / 2, y0, -wd / 2), (2, h, 2), SIL, inflate=(wd - 2) / 2)
    faces = {"right": 0, "front": 1, "left": 2, "back": 3}

    def fn(f, p, q, x, y):
        if f in ("top", "bottom"):
            return SIL_L if f == "top" else SIL_D
        last = 4 * h - 1
        if y == 0:
            return SIL_W
        if y == last:
            return SIL_DD
        if not engraved:
            if y == 2 and x % 3 == 1:
                return Lit(STAR_L)
            return _silver(f, x, y, seed)
        art = CONSTELLATIONS[(faces[f] + seed) % 4]
        ch = art[y - 1][x] if h == 2 and 1 <= y <= 6 else "."
        if ch == "*":
            return Lit(STAR_W)
        if ch == "+":
            return Lit(STAR_L)
        if ch == "-":
            return STAR_M
        return mix(IRON_D, SIL_DD, 0.35)  # the engraved ground, filled dark like niello
    _paint(w, c, fn)
    return c


# ------------------------------------------------------------------ small parts
def _star_crystal(w, centre, size, seed=0, ray_axes=((0, 1, 0),)):
    """A small floating star crystal: two glowing cubes turned against each other (a faceted point of light,
    white at its heart) and a cross of thin rays."""
    for k, (rot, inf) in enumerate((((0, 45, 0), -0.5 + 0.36 * size), ((45, 0, 45), -0.5 + 0.3 * size))):
        b = cbox(w, centre, (1, 1, 1), STAR_L, inflate=inf, glow=True, rotation=rot)

        def fn(f, p, q, x, y, k=k):
            if f == "bottom":
                return STAR
            d = abs(x - 1.5) + abs(y - 1.5)
            return STAR_W if d < 1.1 else STAR_C if d < 2.1 else STAR_L
        _paint(w, b, fn)
    for j, d in enumerate(ray_axes):
        d = _unit(d)
        ln = size * (1.25 if j == 0 else 0.9)
        for s in (1, -1):
            ray(w, np.array(centre) + s * d * size * 0.25, s * d, ln, 0.16)


def _charm(w, top, chain_len, turn, seed=0):
    """A five-pointed silver star charm hanging on a fine chain from `top`."""
    x, y, z = top
    links = max(1, round(chain_len / 1.1))
    step = chain_len / links
    for i in range(links):
        c = vbox(w, (x - 0.12, y - (i + 1) * step - 0.05, z - 0.12), (1, 1, 1), SIL, inflate=-0.38,
                 rotation=(0, 45 * (i % 2), 0), pivot=(x, y, z))
        # stretch: a link is a thin 1-unit box; a second one fills the gap
        _paint(w, c, lambda f, p, q, xx, yy, i=i: SIL_L if (yy + i) % 2 == 0 else SIL_M)
        c2 = vbox(w, (x - 0.12, y - (i + 1) * step + 0.45, z - 0.12), (1, 1, 1), SIL, inflate=-0.38,
                  rotation=(0, 45 * ((i + 1) % 2), 0), pivot=(x, y, z))
        _paint(w, c2, lambda f, p, q, xx, yy: SIL if yy % 2 else SIL_D)
    cy = y - chain_len - 0.85
    plate = cbox(w, (x, cy, z), (1, 3, 3), SIL, inflate=-0.45, rotation=(0, turn, 0))

    def star(f, p, q, xx, yy):
        if f not in SIDES_X:
            return CLEAR
        u = (xx + 0.5) / 12 * 2 - 1
        v = (yy + 0.5) / 12 * 2 - 1
        r = math.hypot(u, v)
        a = math.atan2(u, -v)  # 0 at the top point
        lim = 0.42 + 0.55 * max(0.0, math.cos(2.5 * a)) ** 2
        if r > lim:
            return CLEAR
        if r < 0.28:
            return Lit(STAR_W) if r < 0.15 else Lit(STAR_L)
        col = SIL_L if u + v < 0 else SIL
        if r > lim - 0.18:
            col = SIL_W if u < 0 else SIL_M
        return shade(col, 0.88) if f == "left" else col
    _paint(w, plate, star)
    # the bail it hangs by
    bail = cbox(w, (x, cy + 1.0, z), (1, 1, 1), SIL, inflate=-0.36, rotation=(0, turn, 0))
    _paint(w, bail, lambda f, p, q, xx, yy: SIL_L)


# ------------------------------------------------------------------ Polaris
def polaris_staff():
    """Polaris, Staff of the Seven Stars (god-tier arcane staff)."""
    w = StarWeapon("polaris_staff", "staff")

    # ================================================================ the shaft of star-iron
    def shaft_paint(seed):
        def fn(f, p, q, x, y):
            if f not in SIDES:
                return IRON_D
            th = math.atan2(p[0], p[2]) / (2 * math.pi)
            # silver filigree: two fine helices crossing, with tiny curls budding from them
            for k, sgn in ((0.0, 1), (0.5, -1)):
                ph = (sgn * th + p[1] / 3.4 + k) % 1.0
                if abs(ph - 0.5) < 0.045:
                    return SIL_L if f in ("right", "front") else SIL_M
                if 0.05 < abs(ph - 0.5) < 0.11 and int(p[1] * 4 + seed) % 6 == 0:
                    return SIL_D
            st = _starfield(f, p, x, y, seed)
            if st is not None:
                return st
            return _star_iron(p, f, x, y, seed)
        return fn

    lower = vbox(w, (-0.65, FOOT, -0.65), (2, 6, 2), IRON, inflate=-0.35)
    _paint(w, lower, shaft_paint(1))
    upper = vbox(w, (-0.65, 3.8, -0.65), (2, 10, 2), IRON, inflate=-0.35)
    _paint(w, upper, shaft_paint(2))

    # ---- the grip, wrapped crosswise in violet silk bound with silver thread
    grip = vbox(w, (-0.85, -4.0, -0.85), (2, 8, 2), SILK, inflate=-0.15)

    def grip_paint(f, p, q, x, y):
        if f not in SIDES:
            return CLEAR
        a = (x + y) % 8
        b = (y - x) % 8
        if a == 0 or b == 0:
            if (x + y) % 16 == 0:
                return Lit(STAR_L)  # a seed pearl where the threads cross
            return (SIL if f in ("right", "front") else SIL_M) if a == 0 else SIL_D
        col = SILK if (y // 4) % 2 == 0 else SILK_L
        if a == 1 or b == 7:
            col = SILK_D
        elif a in (2, 3):
            col = mix(col, STAR_M, 0.3)
        return shade(col, 0.85) if f in DIM else col
    _paint(w, grip, grip_paint)

    # ---- silver bands: plain rings and engraved constellation bands
    _band(w, -4.75, seed=0)
    _band(w, 3.95, seed=1)
    _band(w, -8.6, h=2, wd=1.85, seed=0, engraved=True)
    _band(w, 6.6, h=2, wd=1.85, seed=2, engraved=True)
    _band(w, 10.4, wd=1.75, seed=3)
    _band(w, -6.0, wd=1.7, seed=4)

    # ================================================================ the foot: a pointed silver spike, a star gem
    cuff = vbox(w, (-0.95, FOOT - 0.7, -0.95), (2, 1, 2), SIL, inflate=-0.05)

    def cuff_paint(f, p, q, x, y):
        if f in ("top", "bottom"):
            return SIL_L if f == "top" else SIL_D
        if y == 0:
            return SIL_W
        if y == 3:
            return SIL_DD
        if 3 <= x <= 4 and 1 <= y <= 2:
            return Lit(STAR_W)
        if (x in (2, 5) and 1 <= y <= 2):
            return Lit(STAR) if y == 1 else STAR_M
        return _silver(f, x, y, 40)
    _paint(w, cuff, cuff_paint)
    # the gem itself, a small star crystal set in the cuff's front and back
    for sx in (1, -1):
        g = cbox(w, (sx * 0.86, FOOT - 0.2, 0), (1, 1, 1), STAR_L, inflate=-0.3, glow=True, rotation=(0, 0, 45))
        _paint(w, g, lambda f, p, q, x, y: STAR_W if (x + y) % 3 == 0 else STAR_L)
    # the point: a stepped silver cone, finished with a fine spike
    T = FOOT - 0.7
    for k, (sz, inf, top) in enumerate(((2, -0.15, T), (1, 0.15, T - 0.5), (1, -0.15, T - 1.7))):
        h = sz + 2 * inf  # visible width; the first is a flat step, the others cubes
        vh = 0.7 if k == 0 else h
        cone = vbox(w, (-h / 2, top - vh, -h / 2), (sz, 1, sz), SIL, inflate=inf)
        _paint(w, cone, lambda f, p, q, x, y: SIL_W if (f in SIDES and y == 0) else
               SIL_D if f == "bottom" else _silver(f, x, y, 41))
    ray(w, (0, T - 2.3, 0), (0, -1, 0), 1.1, 0.3, _silver_col, glow=False)

    # ================================================================ the head
    # ---- the neck: a flared silver collar where the shaft ends
    neck = vbox(w, (-0.92, NECK - 0.8, -0.92), (2, 1, 2), SIL, inflate=-0.04)
    _paint(w, neck, lambda f, p, q, x, y: SIL_W if (f in SIDES and y == 0) else
           Lit(STAR_L) if (f in SIDES and y == 2 and x % 4 == 1) else _silver(f, x, y, 50))
    flare = vbox(w, (-1.25, NECK + 0.2, -1.25), (3, 1, 3), SIL, inflate=-0.25)

    def flare_paint(f, p, q, x, y):
        if f == "top":
            return SIL_L
        if f == "bottom":
            return SIL_DD
        if y == 0:
            return SIL_W
        if y == 3:
            return SIL_D
        if y in (1, 2) and x % 4 == 2:
            return Lit(STAR_W) if y == 1 else Lit(STAR)
        return _silver(f, x, y, 51)
    _paint(w, flare, flare_paint)
    # a short stem up through the crescent to the crown's cup
    stem = vbox(w, (-0.55, NECK + 1.0, -0.55), (2, 3, 2), IRON, inflate=-0.45)

    def stem_paint(f, p, q, x, y):
        if f not in SIDES:
            return SIL_D
        ph = (math.atan2(p[0], p[2]) / (2 * math.pi) + p[1] / 1.6) % 1.0
        if ph < 0.18:
            return SIL_L if f in ("right", "front") else SIL_M
        return _star_iron(p, f, x, y, 5)
    _paint(w, stem, stem_paint)

    # hooks at the flare's sides, each hanging a star charm
    for sx in (1, -1):
        hook = seg(w, (sx * 0.9, NECK + 0.7, 0), (sx * 1.75, NECK + 0.95, 0), 1, SIL, inflate=-0.36, extra=0.1)
        _paint(w, hook, lambda f, p, q, x, y: _silver(f, x, y, 52))
        _charm(w, (sx * 1.75, NECK + 0.9, 0), 1.9, 35 * sx, seed=sx)

    # ---- the crescent moon beneath the crown, horns rising either side (it lies in the Z-Y plane)
    MY, MR = 16.9, 2.45
    n = 12
    a0, a1 = math.radians(-128), math.radians(128)

    def moon_pt(a, r=MR):
        return (0.0, MY - r * math.cos(a), r * math.sin(a))
    for k in range(n):
        ta, tb = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        mid = (ta + tb) / 2
        wgt = math.cos(mid / 2.25)  # broad at the bottom, thin at the horns
        inf = -0.48 + 0.42 * max(0.0, wgt) ** 1.4
        b = seg(w, moon_pt(ta), moon_pt(tb), 1, SIL, inflate=inf, extra=0.12)

        def moon(f, p, q, x, y, k=k):
            r = math.hypot(p[1] - MY, p[2])
            if f in ("top", "bottom"):
                return SIL_L if r > MR else SIL_D
            # the outer rim polished bright, the inner hollow shadowed, a line of lit dots along its middle
            col = SIL if f in ("right", "front") else SIL_M
            if r > MR + 0.12:
                col = SIL_W if f in ("right", "front") else SIL_L
            elif r < MR - 0.15:
                col = SIL_D
            if f in SIDES_X and abs(r - MR) < 0.08 and (y + k) % 3 == 0:
                return Lit(STAR_C)
            return col
        _paint(w, b, moon)
    for s in (1, -1):  # the horn points
        a = s * math.radians(128)
        p = moon_pt(a)
        d = _unit((0.0, math.sin(a) * s, math.cos(a) * s))
        d = _unit(d * 0.6 + np.array((0, 1.0, s * 0.25)))
        limb(w, p, [_dir_rot(tuple(d))], 1, 1, -0.3, 0.2, 0.02, _silver_col, overlap=0.0)
    # charms hanging from the crescent's outer curve
    for s in (1, -1):
        p = moon_pt(s * math.radians(88), MR + 0.28)
        _charm(w, p, 1.6, -30 * s, seed=10 + s)

    # ---- the crown: a cup on the stem and four silver arms curling up round the star
    cup = vbox(w, (-1.05, 16.0, -1.05), (2, 1, 2), SIL, inflate=0.05)

    def cup_paint(f, p, q, x, y):
        if f == "top":
            return CLEAR if math.hypot(p[0], p[2]) < 0.6 else SIL_L
        if f == "bottom":
            return SIL_D
        if y == 0:
            return SIL_W
        if y == 3:
            return SIL_D
        if y == 2 and x % 2 == 0:
            return Lit(STAR_L) if x % 4 == 0 else SIL_DD
        return _silver(f, x, y, 60)
    _paint(w, cup, cup_paint)
    ARM = ((0.7, 16.7), (1.55, 17.4), (1.95, 18.6), (1.85, 19.9), (1.35, 20.85))
    for i in range(4):
        az = math.radians(45 + 90 * i)
        ca, sa = math.sin(az), math.cos(az)
        pts = [(ca * r, y, sa * r) for r, y in ARM]
        for j, (p, q) in enumerate(zip(pts, pts[1:])):
            inf = (-0.2, -0.24, -0.28, -0.32)[j]
            b = seg(w, p, q, 1, SIL, inflate=inf, extra=0.25)

            def arm_paint(f, P, Q, x, y, j=j, i=i):
                if f in SIDES and (y + j * 2) % 6 == 0:
                    return SIL_W  # a little ridge of filigree
                return _silver(f, x, y, 70 + i * 5 + j)
            _paint(w, b, arm_paint)
        # the arm's tip curls inwards to a point
        d = _unit(np.array(pts[-1]) - np.array(pts[-2])) * 0.4 + _unit((-ca, 0.9, -sa)) * 0.6
        limb(w, pts[-1], [_dir_rot(tuple(_unit(d)))], 1, 1, -0.28, 0.22, 0.02, _silver_col, overlap=0.0)
        # a lit bead where each arm swells outward
        g = (ca * 2.02, 18.55, sa * 2.02)
        bead = cbox(w, g, (1, 1, 1), STAR_L, inflate=-0.3, glow=True, rotation=(0, math.degrees(az) + 45, 0))
        _paint(w, bead, lambda f, p, q, x, y: STAR_W if f == "top" or (x + y) % 3 == 0 else STAR)

    # ---- Polaris: the central star crystal
    for rot, inf in (((0, 0, 0), -0.3), ((0, 45, 0), -0.45), ((45, 0, 0), -0.45), ((0, 0, 45), -0.45)):
        orb = cbox(w, (0, CY, 0), (3, 3, 3), STAR_C, inflate=inf, glow=True, rotation=rot)

        def orb_paint(f, p, q, x, y):
            d = math.sqrt(p[0] ** 2 + (p[1] - CY - 0.25) ** 2 + p[2] ** 2)
            return _ramp([(1.0, STAR_W), (1.3, STAR_C), (1.55, STAR_L), (1.8, STAR)], d)
        _paint(w, orb, orb_paint)
    # the rays of a twinkling star: long up and down, shorter to the sides, short diagonals between
    rays = [((0, 1, 0), 3.1, 0.42), ((0, -1, 0), 1.2, 0.32), ((0, 0, 1), 2.0, 0.36), ((0, 0, -1), 2.0, 0.36),
            ((1, 0, 0), 1.4, 0.3), ((-1, 0, 0), 1.4, 0.3)]
    for sy in (1, -1):
        for sz in (1, -1):
            rays.append(((0, sy, sz), 1.0, 0.22))
            rays.append(((sz * 0.8, sy, 0), 0.8, 0.2))
    for d, ln, r0 in rays:
        ray(w, np.array((0, CY, 0)) + _unit(d) * 1.05, d, ln, r0)
    w.tip = (0.0, CY, 0.0)

    # ---- the seven stars, floating on a tilted ring round Polaris, linked by threads of light
    ring_m = _rot_matrix(0, 20, 0) @ _rot_matrix(18, 0, 0)
    RR = 3.35
    stars = []
    for k, (ang, dr, dy, size) in enumerate((
            (8, 0.0, 0.1, 1.25), (58, 0.15, -0.2, 0.95), (106, -0.1, 0.25, 1.1), (160, 0.1, 0.0, 0.9),
            (212, -0.05, -0.25, 1.15), (262, 0.12, 0.2, 0.9), (312, -0.1, 0.0, 1.0))):
        a = math.radians(ang)
        local = np.array((math.cos(a) * (RR + dr), dy, math.sin(a) * (RR + dr)))
        stars.append(tuple(ring_m @ local + np.array((0, CY + 0.2, 0))))
    for k in range(7):
        p, q = np.array(stars[k]), np.array(stars[(k + 1) % 7])
        d = _unit(q - p)
        th = seg(w, tuple(p + d * 0.35), tuple(q - d * 0.35), 1, STAR, glow=True, inflate=-0.42, extra=0.0)
        _paint(w, th, lambda f, P, Q, x, y, k=k: STAR_C if (y + k) % 4 else STAR_W)
    for k, c in enumerate(stars):
        size = (1.25, 0.95, 1.1, 0.9, 1.15, 0.9, 1.0)[k]
        tang = _unit(np.array(stars[(k + 1) % 7]) - np.array(stars[k - 1]))
        _star_crystal(w, c, size, seed=k, ray_axes=[(0, 1, 0), tuple(tang)])
    return w


# ------------------------------------------------------------------ icon
def polaris_icon():
    """The staff in the inventory: a midnight-blue shaft banded in silver rising from a silver point to a
    silver crescent cupping a white four-pointed star, small stars of the constellation scattered round it."""
    s = Sprite()
    # the shaft of star-iron, two texels wide, silver bands and a lit star painted on it
    s.shaft(2, 13, 7, IRON_M, IRON_DD)
    for i in (1, 5):
        s.px(2 + i, 13 - i, SIL_L).px(3 + i, 13 - i, SIL_D)
    s.px(5, 10, STAR_L)
    s.px(4, 9, SILK_L).px(5, 9, SILK).px(3, 10, SILK_L).px(4, 10, SILK)  # the violet grip
    s.px(2, 11, SILK_L).px(3, 11, SILK_D)
    s.px(1, 14, SIL_L).px(2, 14, SIL_M).px(0, 15, SIL_W)  # the silver foot
    # the crescent, its horns reaching up either side of the star
    for x, y, c in ((8, 7, SIL_L), (9, 8, SIL_L), (7, 6, SIL_W), (8, 6, SIL_D), (7, 5, SIL_W), (8, 5, SIL_D),
                    (7, 4, SIL_W), (7, 3, SIL_W), (10, 8, SIL_W), (10, 7, SIL_D), (11, 8, SIL_W), (12, 8, SIL_W),
                    (13, 8, SIL_L), (8, 2, SIL_L), (14, 7, SIL_L)):
        s.px(x, y, c)
    s.px(9, 7, SIL_M).px(9, 6, SIL)  # the cup
    # Polaris: a white star with long rays
    for x, y, c in ((11, 4, STAR_W), (10, 4, STAR_C), (12, 4, STAR_C), (11, 3, STAR_C), (11, 5, STAR_C),
                    (10, 5, STAR_L), (12, 3, STAR_L), (10, 3, STAR), (12, 5, STAR),
                    (11, 2, STAR_L), (11, 1, STAR), (11, 0, STAR_M), (13, 4, STAR_L), (14, 4, STAR),
                    (9, 4, STAR_L), (11, 6, STAR_L)):
        s.px(x, y, c)
    # the seven stars round it
    for x, y, c in ((6, 1, STAR_C), (14, 1, STAR_L), (15, 6, STAR_C), (14, 11, STAR_L), (4, 5, STAR_L),
                    (9, 0, STAR), (15, 3, STAR)):
        s.px(x, y, c)
    return s.outline(0.35).img


WEAPONS = {"polaris_staff": polaris_staff}
ICONS = {"polaris_staff": polaris_icon}
