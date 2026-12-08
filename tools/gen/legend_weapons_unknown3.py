"""A fourth arm of the unknown tier, beside Ragnarok, Yggdrasil and the Genesis Hammer: a finely painted 3D model
(4 texels a unit, finer still on the ravens' heads, the ridge and the floating runes) and its inventory icon.

  * Gungnir, Spear of the All-Father (polearm, fire): a long divine spear. Its head is a broad leaf-shaped blade
    of white-gold sun-metal, built up in steps: a bright outer bevel, a broad damascened flat, an inner flat
    engraved with lines of burning runes, and a raised central ridge with a molten fuller sunk in it, runes
    burning white-hot down the fuller and rune strokes glowing up the ridge's flanks. Two swept wings flank its
    root, each a raised plate with a molten vein and engraved vanes, a gold rib running out into a spur and an
    ember at the root. A socket collar of dark iron carved with gold knotwork between eight-pointed gold
    flanges holds it, an ember set in a gold diamond on each flat; Huginn and Muninn reach out from it - ravens'
    heads with gaping gold beaks, ember breath, burning eyes trailing flame, a ruff of feathers at the nape and
    shaggy hackles - their wings folded down the collar's flats, gilded along the leading edge and smouldering
    at the tips. A tilted ring of burning runes and ember motes hangs round the head. The long shaft of dark
    ash-wood is inlaid with a spiral of gold wire, bound with eight-sided gold rings, carved knotwork sleeves
    and burning rune rings; a gold ring hangs from it with an ember and a raven's feather as charms; the grip is
    wound in raised turns of leather, and the butt is a knotwork ferrule with four gold talons clutching an
    ember gem above a stepped gold spike.

Built in weapons3d's weapon frame (the middle of the grip at the origin, up +Y, the flat of the blade facing
+-X, its width along Z). Painting works in the weapon's own frame: `paint` hands every texel of a box's faces to
a function together with the point of the weapon it covers, and single texels can glow (the runes and the heat
painted into the sun-metal are lit in the dark like the glowing boxes).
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

# ------------------------------------------------------------------ palette
SUN_W, SUN_L, SUN, SUN_M, SUN_D = "#fffbec", "#fbecb8", "#f1d68a", "#ddb75e", "#a9802e"
MOLT_W, MOLT_Y, MOLT_O, MOLT_R, MOLT_D = "#fffbe6", "#ffd666", "#ff9a2a", "#f0601a", "#a8320c"
GOLD, GOLD_L, GOLD_M, GOLD_D, GOLD_DD = "#d9a92b", "#f8de78", "#b98a1e", "#8a6414", "#5a400c"
IRON, IRON_L, IRON_M, IRON_D = "#2a2629", "#5a5258", "#3a3438", "#151215"
ASH, ASH_L, ASH_D, ASH_G = "#3e2c22", "#5a4232", "#25190f", "#2c1f16"
LEATHER, LEATHER_L, LEATHER_D = "#5a3218", "#7a4a26", "#2e180a"
RAVEN, RAVEN_L, RAVEN_S, RAVEN_D = "#17151c", "#34344a", "#41567e", "#09080c"

RUNES = [  # 3x5 glyphs, Elder-Futhark-like
    ["X.X", "XX.", "X..", "XX.", "X.X"],   # a kenaz-ish fork
    [".X.", "XXX", ".X.", ".X.", ".X."],   # tiwaz
    ["X..", "XX.", "X.X", "XX.", "X.."],   # thurisaz
    ["X.X", ".X.", ".X.", ".X.", "X.X"],   # algiz / gebo mix
    ["XX.", "X.X", "XX.", "X.X", "X.."],   # raidho
    ["X.X", "X.X", ".X.", "X.X", "X.X"],   # gebo
    [".X.", "X.X", ".X.", ".X.", ".X."],   # othala-ish
    ["X..", "X.X", "XX.", "X..", "X.."],   # fehu
]


class Lit(tuple):
    """A colour painted glowing."""


def lit(col):
    return Lit(rgba(col))


class FineWeapon(Weapon):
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


def _vnoise(x, y, z, seed=0):
    """Smooth value noise in [0, 1)."""
    xi, yi, zi = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - xi, y - yi, z - zi
    sx, sy, sz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                wgt = (sx if dx else 1 - sx) * (sy if dy else 1 - sy) * (sz if dz else 1 - sz)
                out += wgt * _hash(xi + dx, yi + dy, zi + dz, seed)
    return out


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
    d = np.array(d, float)
    d = d / np.linalg.norm(d)
    ax = math.acos(max(-1.0, min(1.0, d[1])))
    if ax < 1e-4:
        return (0, 0, 0)
    ay = math.atan2(d[0], d[2])
    return (round(-math.degrees(ax), 3), round(math.degrees(ay), 3), 0)


# Each face: the box corner its top-left texel sits at (0/1 per axis) and the directions of its u and v.
_FACES = {
    "front": ((0, 1, 0), (1, 0, 0), (0, -1, 0)),   # -Z
    "back": ((1, 1, 1), (-1, 0, 0), (0, -1, 0)),   # +Z
    "right": ((0, 1, 1), (0, 0, -1), (0, -1, 0)),  # -X
    "left": ((1, 1, 0), (0, 0, 1), (0, -1, 0)),    # +X
    "top": ((0, 1, 1), (1, 0, 0), (0, 0, -1)),
    "bottom": ((0, 0, 0), (1, 0, 0), (0, 0, 1)),
}
SIDES_X = ("right", "left")
SIDES_Z = ("front", "back")
SIDES = ("right", "front", "left", "back")


def paint(w, c, fn, faces=None):
    """Calls fn(face, p, q, x, y) for every texel of the box's faces: p is the point it covers in the weapon's
    frame (rotation applied), q the same point before the box's rotation, (x, y) the texel in the face. A colour
    returned is painted (CLEAR cuts the texel out, a Lit colour glows); None leaves it."""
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
                f.px(x, y, col)
                if isinstance(col, Lit):
                    w.glow_texels.append((c, f, x, y))


def vbox(w, lo, size, color, inflate=0.0, glow=False, rotation=None, pivot=None, noise=0):
    """A box placed by its visible low corner (inflate already applied), sizes whole numbers."""
    x, y, z = (lo[i] + inflate for i in range(3))
    return w.box(x, y, z, size[0], size[1], size[2], color, glow=glow, inflate=inflate, noise=noise,
                 rotation=rotation, pivot=pivot)


def cbox(w, centre, size, color, inflate=0.0, glow=False, rotation=None):
    """A box by its centre (rotations turn it about its centre)."""
    x, y, z = (centre[i] - size[i] / 2 for i in range(3))
    return w.box(x, y, z, size[0], size[1], size[2], color, glow=glow, inflate=inflate, noise=0,
                 rotation=rotation, pivot=tuple(centre) if rotation else None)


def seg(w, p, q, t, color, glow=False, inflate=0.0, extra=0.2):
    """A t x n x t box laid from p to q (centred on the middle, long enough to close the joints)."""
    p, q = np.array(p, float), np.array(q, float)
    d = q - p
    length = float(np.linalg.norm(d))
    n = max(1, math.ceil(length + extra - 2 * inflate - 1e-6))
    mid = (p + q) / 2
    rot = _dir_rot(d / length)
    return w.box(mid[0] - t / 2, mid[1] - n / 2, mid[2] - t / 2, t, n, t, color, glow=glow, inflate=inflate,
                 noise=0, rotation=rot, pivot=tuple(mid))


def limb(w, start, dirs, seg_len, n_sec, inflate, r0, r1, colour, overlap=0.12, point=True):
    """A tapering spike: square-sectioned boxes chained end to end, each laid along its own direction, their
    sides cut down from radius r0 at the root to r1 at the end. colour(face, u, x, y) paints a texel, u running
    0..1 from root to end. Returns the end point."""
    p = np.array(start, float)
    vis = seg_len + 2 * inflate
    step = vis - overlap
    total = step * len(dirs) + overlap
    half = (n_sec + 2 * inflate) / 2
    last = len(dirs) - 1
    for k, d in enumerate(dirs):
        rot = _dir_rot(d)
        piv = tuple(float(v) for v in p)
        c = vbox(w, (p[0] - half, p[1] - overlap, p[2] - half), (n_sec, seg_len, n_sec), "#808080",
                 inflate=inflate, rotation=rot, pivot=piv)

        def fn(f, P, q, x, y, k=k, piv=piv):
            a = k * step + (q[1] - piv[1]) + overlap
            u = max(0.0, min(1.0, a / total))
            r = r0 + (r1 - r0) * u
            if f in SIDES_X:
                off = abs(q[2] - piv[2])
            elif f in SIDES_Z:
                off = abs(q[0] - piv[0])
            else:
                off = 0.0
                if f == "top" and k == last and point and r1 < 0.2:
                    return CLEAR
            if off > r + 0.015:
                return CLEAR
            return colour(f, u, x, y)
        paint(w, c, fn)
        p = p + _rot_matrix(*rot) @ np.array((0.0, step, 0.0))
    return p


def _ramp(stops, t):
    t = max(0.0, min(1.0, t))
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            return mix(c0, c1, (t - t0) / max(1e-6, t1 - t0))
    return stops[-1][1]


def gold(f, x, y, W, H, seed=0):
    """Polished gold, lit on its upper rim, the light rolling across the face."""
    if f == "top":
        return GOLD_L if _hash(x, y, seed) > 0.25 else GOLD
    if f == "bottom":
        return GOLD_D
    t = x / max(1, W - 1)
    col = mix(GOLD_L, GOLD_M, t) if f in ("right", "front") else mix(GOLD, GOLD_D, t)
    if y == 0:
        col = GOLD_L
    elif y == H - 1:
        col = GOLD_DD
    if _hash(x, y, seed, 5) > 0.92:
        col = shade(col, 0.88)
    return col


def gold_box(w, c, seed=0):
    paint(w, c, lambda f, p, q, x, y: gold(f, x, y, getattr(c, f).w, getattr(c, f).h, seed))


def rune_at(gx, gy, k):
    """Whether texel (gx, gy) of a 3x5 cell carries a stroke of rune k."""
    g = RUNES[k % len(RUNES)]
    return 0 <= gx < 3 and 0 <= gy < 5 and g[gy][gx] == "X"



def _euler(m):
    """The rotation (rx, ry, rz), as _rot_matrix and the geometry take it, of the rotation matrix m."""
    ay = math.asin(max(-1.0, min(1.0, -m[2, 0])))
    ax = math.atan2(m[2, 1], m[2, 2])
    az = math.atan2(m[1, 0], m[0, 0])
    return (round(-math.degrees(ax), 3), round(math.degrees(ay), 3), round(-math.degrees(az), 3))


# Elder-Futhark runes drawn as strokes on a 5 x 9 grid (x 0..4 rightwards, y 0..8 downwards): the floating glyphs
GLYPHS = [
    [((0, 0), (0, 8)), ((0, 0), (3, 2)), ((0, 3), (3, 5))],                     # ansuz
    [((2, 0), (2, 8)), ((2, 0), (0, 2)), ((2, 0), (4, 2))],                     # tiwaz
    [((2, 0), (2, 8)), ((2, 4), (0, 1)), ((2, 4), (4, 1))],                     # algiz
    [((2, 0), (4, 3)), ((4, 3), (0, 8)), ((2, 0), (0, 3)), ((0, 3), (4, 8))],   # othala
    [((0, 0), (0, 8)), ((0, 0), (3, 2)), ((3, 2), (0, 4)), ((0, 4), (3, 8))],   # raidho
    [((3, 0), (1, 3)), ((1, 3), (3, 5)), ((3, 5), (1, 8))],                     # sowilo
    [((0, 0), (0, 8)), ((0, 3), (3, 0)), ((0, 5), (4, 2))],                     # fehu
    [((0, 1), (4, 7)), ((4, 1), (0, 7))],                                       # gebo
]
_GLYPH_CACHE = {}


def glyph_cells(k):
    """The grid cells the strokes of floating rune k pass through."""
    k %= len(GLYPHS)
    if k not in _GLYPH_CACHE:
        cells = set()
        for (x0, y0), (x1, y1) in GLYPHS[k]:
            n = max(abs(x1 - x0), abs(y1 - y0))
            for i in range(n + 1):
                t = i / n if n else 0.0
                cells.add((math.floor(x0 + (x1 - x0) * t + 0.5), math.floor(y0 + (y1 - y0) * t + 0.5)))
        _GLYPH_CACHE[k] = cells
    return _GLYPH_CACHE[k]


def knotwork(x, y, per=6, seed=9):
    """Norse interlace: two families of gold bands crossing on dark iron, each passing over and under in turn."""
    u, v = (x + y) % per, (x - y) % per
    on_a, on_b = u in (0, 1), v in (0, 1)
    over_a = ((x + y) // per + (x - y) // per) % 2 == 0
    if on_a and on_b:
        return GOLD_L if over_a else GOLD
    if on_a:
        return GOLD_D if (v in (2, per - 1) and not over_a) else (GOLD_L if u == 0 else GOLD_M)
    if on_b:
        return GOLD_D if (u in (2, per - 1) and over_a) else (GOLD if v == 0 else GOLD_M)
    return mix(IRON_D, IRON, _hash(x, y, seed))


def octagon(w, y, size, inflate, seed):
    """A gold ring of eight sides at height y (its centre): a square band and the same band turned 45 degrees."""
    out = []
    for k, rot in enumerate((None, (0, 45, 0))):
        c = cbox(w, (0, y, 0), (size, 1, size), GOLD, inflate=inflate, rotation=rot)
        H = 4

        def fn(f, p, q, x, y_, c=c, k=k):
            if f == "top":
                return GOLD_L if (x + y_) % 3 else GOLD
            if f == "bottom":
                return GOLD_DD
            if y_ == 0:
                return GOLD_L
            if y_ == H - 1:
                return GOLD_DD
            if (x + k) % 4 == 0:  # a ring of struck dots
                return GOLD_D
            return mix(GOLD_L, GOLD_M, x / max(1, getattr(c, f).w - 1)) if f in ("right", "front") else \
                mix(GOLD, GOLD_D, x / max(1, getattr(c, f).w - 1))
        paint(w, c, fn)
        out.append(c)
    return out


def gold_ramp(f, u, x, y):
    """Gold for a limb: lit along its top and first texel row, darkening towards its end."""
    if f == "top" or y == 0:
        return GOLD_L
    if f == "bottom":
        return GOLD_DD
    return mix(GOLD, GOLD_D, 0.2 + 0.6 * u) if f in ("right", "front") else mix(GOLD_M, GOLD_DD, 0.2 + 0.6 * u)


def raven_ramp(f, u, x, y):
    """A raven's feather for a limb: blue-black, a sheen down its quill, an ember at its point."""
    if u > 0.86:
        return lit(MOLT_R)
    if f == "top":
        return RAVEN_S
    if x == 1 or x == 2:
        return mix(RAVEN_S, RAVEN, u)
    return mix(RAVEN_L, RAVEN_D, u)


# ------------------------------------------------------------------ the spear's measures
YB, YT = 23.7, 32.4                # the leaf blade: its root and its point
LEAF = [(0.0, 0.7), (0.1, 1.6), (0.23, 2.4), (0.37, 2.68), (0.52, 2.5), (0.68, 1.95), (0.85, 1.1), (1.0, 0.0)]
SHAFT_LO, SHAFT_HI = -11.6, 19.8   # the ash-wood haft
COLLAR_Y0, COLLAR_Y1 = 19.3, 23.4  # the socket collar, flange to throat


def leaf_hw(y, scale=1.0):
    """Half width of the leaf blade at height y (0 outside it)."""
    t = (y - YB) / (YT - YB)
    if t < 0 or t > 1:
        return 0.0
    for (t0, h0), (t1, h1) in zip(LEAF, LEAF[1:]):
        if t <= t1:
            return scale * (h0 + (h1 - h0) * (t - t0) / (t1 - t0))
    return 0.0


def ridge_hw(y):
    """Half width of the raised central ridge, narrowing with the leaf to the point."""
    return min(0.6, 0.42 * leaf_hw(y))


def fuller_hw(y):
    """Half width of the molten fuller sunk in the ridge: straight up the blade, then narrowing to a point."""
    if y < YB + 0.45:
        return 0.0
    f = 0.38 if y < 29.4 else 0.38 * (31.3 - y) / 1.9
    return max(0.0, min(f, ridge_hw(y) - 0.16))


def ash_wood(f, p, x, y, spiral=True):
    """Dark ash-wood: long grain, a faint sheen on the lit side, and a spiral of gold wire inlaid in a groove."""
    if f == "top":
        return ASH_L
    if f == "bottom":
        return ASH_D
    g = _vnoise(x * 0.9 + SIDES.index(f) * 7, p[1] * 0.6, 0, 11)
    col = mix(ASH_D, ASH_L, 0.2 + 0.6 * g)
    if (x + int(p[1] * 1.6)) % 7 == 0 and _hash(x, int(p[1] * 4), 3) > 0.3:
        col = mix(col, ASH_G, 0.7)  # a grain line
    if f in ("right", "front"):
        col = shade(col, 1.12)
    if spiral:  # the wire winds round the haft: its phase runs on round the four faces and up
        perim = (SIDES.index(f) * 4 + x) / 16.0
        ph = (perim + p[1] / 2.6) % 1.0
        if ph < 0.07:
            return GOLD_L if f in ("right", "front") else GOLD
        if ph < 0.12:
            return GOLD_M if f in ("right", "front") else GOLD_D
        if ph < 0.16 or ph > 0.97:
            return ASH_D  # the groove the wire is laid in
    return col


def raven_wing(a, y):
    """A raven's wing folded at its side, as seen on the collar's flat, in (a = distance out from the axis,
    height y): from the shoulder under the neck it runs out to the wrist beneath the head, the primaries
    sweeping from there down and in to the tip. None outside it, else (v down the wing 0..1, f across it from
    the body side 0..1, the wing's width there)."""
    y_top, y_tip = 21.2, 17.4
    v = (y_top - y) / (y_top - y_tip)
    if v < 0 or v > 1:
        return None
    a_in = 0.9 - 0.25 * v if v < 0.7 else 0.725 + 0.375 * (v - 0.7) / 0.3
    if v < 0.3:
        a_out = 0.9 + 1.8 * math.sqrt(v / 0.3)
    else:
        a_out = 2.7 - 1.6 * ((v - 0.3) / 0.7) ** 0.8
    wd = a_out - a_in
    if wd <= 0 or a < a_in or a > a_out:
        return None
    return v, (a - a_in) / wd, wd


def side_wing(a, inset=0.0):
    """The swept wing flanking the blade's root at distance a out from the axis: (y of its upper edge, of its
    lower edge), inset by `inset` all round, or None."""
    a0, a1 = 0.55, 4.3
    sv = (a - a0) / (a1 - a0)
    if sv < 0 or sv > 1:
        return None
    yup = 25.25 - 3.2 * sv ** 1.45 - inset
    ylo = 23.25 - 1.2 * sv ** 0.7 + inset
    if inset:
        ylo += 0.25 * sv  # the raised plate runs out before the tip
    return (yup, ylo) if yup > ylo else None


# ------------------------------------------------------------------ Gungnir
def gungnir():
    w = FineWeapon("gungnir", "polearm")
    _haft(w)
    _butt(w)
    _collar(w)
    for s in (-1, 1):
        _raven(w, s)
    _blade(w)
    _rune_ring(w)
    return w


def _haft(w):
    # ---- the haft: dark ash-wood, a spiral of gold wire wound into it
    shaft = vbox(w, (-0.68, SHAFT_LO, -0.68), (1, int(SHAFT_HI - SHAFT_LO), 1), ASH, inflate=0.18)
    paint(w, shaft, lambda f, p, q, x, y: ash_wood(f, p, x, y, spiral=not (-5.6 < p[1] < 5.3)))

    # the grip: a leather core, wound round in seven raised turns of strap, gold wire in the gaps between them
    core = vbox(w, (-0.76, -4.72, -0.76), (1, 9, 1), LEATHER, inflate=0.26)

    def corecol(f, p, q, x, y):
        if f not in SIDES:
            return LEATHER_D
        return GOLD_M if (y + x // 2) % 5 == 0 else (LEATHER_D if y % 2 else shade(LEATHER, 0.7))
    paint(w, core, corecol)
    for i in range(7):
        yy = -3.75 + i * 1.22
        turn = cbox(w, (0, yy, 0), (2, 1, 2), LEATHER, inflate=-0.19, rotation=(7, 0, 11))

        def wrap(f, p, q, x, y, i=i):
            if f == "top":
                return LEATHER_L
            if f == "bottom":
                return LEATHER_D
            col = mix(LEATHER_L, LEATHER, x / 7) if f in ("right", "front") else mix(LEATHER, LEATHER_D, x / 7)
            if y == 0:
                col = shade(col, 1.15)
            elif y == 3:
                col = LEATHER_D
            if y == 1 and (x + i) % 3 == 0:
                col = shade(col, 0.75)  # the stitching
            return col
        paint(w, turn, wrap)

    # the grip's ends and the bands up the haft: eight-sided gold rings
    for i, yc in enumerate((-5.05, 4.72, 17.3)):
        octagon(w, yc, 2, -0.16 if i < 2 else -0.12, 50 + i)

    # carved knotwork sleeves: gold interlace on dark iron, an eight-sided gold rim beneath each
    for i, y0 in enumerate((6.4, 13.6)):
        kb = vbox(w, (-0.8, y0, -0.8), (2, 2, 2), IRON, inflate=-0.2)

        def knot(f, p, q, x, y, i=i):
            if f not in SIDES:
                return GOLD if f == "top" else GOLD_D
            if y == 0:
                return GOLD_L
            if y == 7:
                return GOLD_D
            return knotwork(x + 2 * i + 1, y + 1, 6, 20 + i)
        paint(w, kb, knot)
        octagon(w, y0 + 0.04, 2, -0.31, 60 + i)

    # burning rune rings: iron sleeves on which runes glow white-hot over a molten bed, rimmed in gold
    for i, y0 in enumerate((-9.6, 9.9)):
        rr = vbox(w, (-0.8, y0, -0.8), (2, 2, 2), IRON, inflate=-0.2)

        def runes(f, p, q, x, y, i=i):
            if f not in SIDES:
                return GOLD if f == "top" else GOLD_D
            if y in (0, 7):
                return IRON_D
            gx, gy = x - 2, y - 2
            k = i * 4 + SIDES.index(f) + 1
            if rune_at(gx, gy, k):
                return lit(MOLT_W if gy in (1, 2, 3) else MOLT_Y)
            if any(rune_at(gx + dx, gy + dy, k) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                return lit(MOLT_R)
            if y in (1, 6):
                return lit(MOLT_D) if (x + i) % 2 else IRON_D
            return mix(IRON, IRON_M, _hash(x, y, i))
        paint(w, rr, runes)
        for yc in (y0 + 0.02, y0 + 1.58):
            c = cbox(w, (0, yc, 0), (2, 1, 2), GOLD, inflate=-0.34, rotation=(0, 45, 0))
            gold_box(w, c, 70 + i)

    # ---- a gold ring hung from the upper knotwork, an ember and a raven's feather dangling from it
    RX, RY = 1.08, 12.82
    staple = cbox(w, (0.86, 13.52, 0), (1, 1, 1), GOLD, inflate=-0.33)
    gold_box(w, staple, 80)
    ring = cbox(w, (RX, RY, 0), (2, 3, 3), GOLD, inflate=-0.88)

    def ringcol(f, p, q, x, y):
        if f not in SIDES_X:
            return CLEAR
        dy, dz = p[1] - RY, p[2]
        r = math.hypot(dy, dz)
        if r < 0.38 or r > 0.6:
            return CLEAR
        light = (dy - dz * (1 if f == "left" else -1)) / max(r, 1e-6)  # lit from the upper side
        if r > 0.55 or r < 0.42:
            return GOLD_D if light < 0 else GOLD
        return GOLD_L if light > 0.3 else (GOLD if light > -0.4 else GOLD_M)
    paint(w, ring, ringcol)
    for zc in (-0.2, 0.2):
        ln = cbox(w, (RX, RY - 0.62, zc), (1, 1, 1), GOLD, inflate=-0.37)
        gold_box(w, ln, 81)
    ember = cbox(w, (RX, RY - 1.08, -0.22), (1, 1, 1), MOLT_O, inflate=-0.2, glow=True, rotation=(45, 0, 0))

    def embercol(f, p, q, x, y):
        r = math.hypot(x - 1.5, y - 1.5) / 2.2
        return lit(_ramp([(0, MOLT_W), (0.35, MOLT_Y), (0.7, MOLT_O), (1, MOLT_R)], r))
    paint(w, ember, embercol)
    FY0, FY1 = RY - 0.68, RY - 1.95  # the feather's quill end and its tip
    feather = cbox(w, (RX, (FY0 + FY1) / 2, 0.3), (1, 2, 2), RAVEN, inflate=-0.38)

    def feathercol(f, p, q, x, y):
        if f not in SIDES_X:
            return CLEAR
        t = (FY0 - p[1]) / (FY0 - FY1)
        if t < 0 or t > 1:
            return CLEAR
        zc = 0.27 + 0.12 * t * t
        d = p[2] - zc
        hw = 0.05 if t < 0.12 else 0.26 * math.sin(math.pi * min(1.0, (t - 0.05) / 0.98)) ** 0.7
        if abs(d) > max(hw, 0.05):
            return CLEAR
        if abs(d) < 0.05:
            return GOLD_L if t < 0.6 else GOLD  # the quill
        if t > 0.82:
            return lit(MOLT_O if t > 0.92 else MOLT_R)
        return RAVEN_S if (y + (d > 0)) % 3 == 0 else (RAVEN_L if d < 0 else RAVEN)
    paint(w, feather, feathercol)


def _butt(w):
    # ---- the butt: a knotwork ferrule, four gold talons clutching an ember gem, a stepped cap and spike
    fer = vbox(w, (-0.9, -12.4, -0.9), (2, 1, 2), GOLD, inflate=-0.1)

    def ferrule(f, p, q, x, y):
        if f not in SIDES:
            return GOLD_L if f == "top" else GOLD_DD
        if y == 0:
            return GOLD_L
        if y == 3:
            return GOLD_DD
        k = (x + y) % 4 if y == 1 else (x - y) % 4
        return GOLD_D if k == 0 else (GOLD_L if k == 1 and f in ("right", "front") else GOLD)
    paint(w, fer, ferrule)
    fl = cbox(w, (0, -12.55, 0), (2, 1, 2), GOLD, inflate=-0.2, rotation=(0, 45, 0))
    gold_box(w, fl, 31)

    GY = -13.72  # the gem's centre
    # stood on a corner (its long diagonal up the spear), a girdle of a second cube turned 45 degrees round it
    d = np.ones(3) / math.sqrt(3)
    ax = np.cross(d, (0.0, 1.0, 0.0))
    ax /= np.linalg.norm(ax)
    th = math.acos(d[1])
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    on_corner = _euler(np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K)
    gem = cbox(w, (0, GY, 0), (2, 2, 2), MOLT_O, inflate=-0.5, glow=True, rotation=on_corner)
    gem2 = cbox(w, (0, GY, 0), (2, 2, 2), MOLT_Y, inflate=-0.56, glow=True, rotation=(0, 45, 0))

    def ember(f, p, q, x, y):
        r = math.hypot(x - 3.5, y - 3.5) / 4.6
        if f in ("top", "bottom"):
            return lit(MOLT_Y if r < 0.5 else MOLT_O)
        facet = (x + y) % 4 == 0 or (x - y) % 4 == 0
        col = _ramp([(0, MOLT_W), (0.3, MOLT_Y), (0.62, MOLT_O), (1, MOLT_R)], r)
        return lit(shade(col, 0.86) if facet and r > 0.25 else col)
    paint(w, gem, ember)
    paint(w, gem2, ember)
    for sx in (-1, 1):  # the talons, on the diagonals: out from the flare round the gem's girth, in under it
        for sz in (-1, 1):
            d = np.array((sx, 0.0, sz)) / math.sqrt(2)
            pts = [d * 0.6 + (0, -12.7, 0), d * 0.86 + (0, -13.6, 0), d * 0.42 + (0, -14.45, 0)]
            for k in range(2):
                tal = seg(w, pts[k], pts[k + 1], 1, GOLD, inflate=-0.35, extra=0.0)
                paint(w, tal, lambda f, p, q, x, y, k=k: GOLD_DD if (y == 2 and k == 0) else
                      (GOLD_L if (f == "top" or x == 0) else gold_ramp(f, 0.3 + 0.4 * k, x, y)))
    cup = cbox(w, (0, -14.78, 0), (2, 1, 2), GOLD, inflate=-0.25, rotation=(0, 45, 0))
    gold_box(w, cup, 32)
    for k, (yy, infl, rot) in enumerate(((-15.22, -0.14, None), (-15.66, -0.26, (0, 45, 0)),
                                         (-16.02, -0.35, None))):
        sp = cbox(w, (0, yy, 0), (1, 1, 1), GOLD, inflate=infl, rotation=rot)
        paint(w, sp, lambda f, p, q, x, y, k=k: GOLD_L if (x == 0 or f == "top") else
              mix(GOLD, GOLD_D, 0.3 * k + x / 6))
    pt = cbox(w, (0, -16.25, 0), (1, 1, 1), GOLD_L, inflate=-0.4, rotation=(45, 0, 45))
    gold_box(w, pt, 25)


def _collar(w):
    # ---- the socket collar: dark iron carved with gold knotwork between eight-pointed gold flanges
    octagon(w, COLLAR_Y0 + 0.15, 3, -0.35, 41)
    col = vbox(w, (-1.3, COLLAR_Y0 + 0.3, -1.3), (4, 4, 4), IRON, inflate=-0.7)  # y 19.6 .. 22.2

    def knot(f, p, q, x, y):
        if f in ("top", "bottom"):
            return IRON_D
        if y <= 0:
            return GOLD_L
        if y == 1:
            return GOLD_M
        if y >= 15:
            return GOLD_DD
        if y == 14:
            return GOLD_D
        if y == 13 or y == 2:
            return IRON_D
        return knotwork(x + 1, y - 3, 8, 9)
    paint(w, col, knot)
    octagon(w, 22.35, 3, -0.35, 42)
    th = cbox(w, (0, 22.8, 0), (2, 1, 2), GOLD, inflate=-0.2)  # the throat, stepping in to the blade
    gold_box(w, th, 43)
    th2 = cbox(w, (0, 23.4, 0), (2, 1, 2), GOLD, inflate=-0.27, rotation=(0, 45, 0))
    gold_box(w, th2, 44)

    # an ember set in each flat, in a diamond of gold
    for xs in (-1, 1):
        bz = cbox(w, (xs * 1.36, 20.9, 0), (1, 2, 2), GOLD, inflate=-0.35, rotation=(45, 0, 0))
        paint(w, bz, lambda f, p, q, x, y: GOLD_L if (x == 0 or y == 0) else (GOLD_DD if (x == 7 or y == 7)
                                                                                else GOLD))
        gm = cbox(w, (xs * 1.45, 20.9, 0), (1, 1, 1), MOLT_O, inflate=-0.08, glow=True, rotation=(45, 0, 0))

        def gemcol(f, p, q, x, y):
            r = math.hypot(p[1] - 20.9 - 0.08, p[2] - 0.08) / 0.62
            return lit(_ramp([(0, MOLT_W), (0.3, MOLT_Y), (0.65, MOLT_O), (1, MOLT_D)], r))
        paint(w, gm, gemcol)


def rbox(w, centre, size, color, inflate, rot, piv):
    """A box by its centre in a part's own frame, the whole part turned by rot about piv."""
    x, y, z = (centre[i] - size[i] / 2 for i in range(3))
    return w.box(x, y, z, size[0], size[1], size[2], color, inflate=inflate, noise=0, rotation=rot,
                 pivot=tuple(piv))


def feathers_on(f, x, y, row_h, a, y_w, top=22.0):
    """Small blue-black feathers laid back in scallops, a sheen on each: (a, y_w) the texel's place."""
    row = int((top - y_w) / row_h)
    ph = (a * 3.4 + 0.5 * (row % 2)) % 1.0
    vv = ((top - y_w) / row_h) % 1.0
    if ph < 0.16 or vv > 0.82:
        return RAVEN_D
    if vv < 0.3 and ph > 0.4:
        return RAVEN_S
    return RAVEN_L if ph < 0.45 else RAVEN


def _raven(w, s):
    """Huginn (s = 1) or Muninn (s = -1): a raven's head reaching out from the collar along s*Z, its beak gaping
    on a breath of embers and its eye burning, its wings folded down the collar's flats and flaring at the tips."""
    N = np.array((0.0, 20.7, s * 1.3))  # where the neck leaves the collar: the head turns about it
    tilt = 8.0                           # the head bowed a little, the beak thrust out and down
    Rm = _rot_matrix(-s * tilt, 0, 0)
    rot = _euler(Rm)

    def L(pt):  # a point of the head's own frame (s folded in) to the weapon's
        return tuple(Rm @ (np.array(pt, float) - N) + N)

    def Ld(d):
        return tuple(Rm @ np.array(d, float))

    EY, EZ = 21.15, 2.95  # the eye, in the head's frame: its height and its distance out

    def local(p):  # a texel's point back in the head's frame
        return Rm.T @ (np.array(p, float) - N) + N

    neck = rbox(w, (0, 20.72, s * 1.5), (2, 2, 1), RAVEN, -0.3, rot, N)
    paint(w, neck, lambda f, p, q, x, y: RAVEN_D if f == "bottom" else
          feathers_on(f, x, y, 0.3, abs(q[0]) + abs(q[2]), q[1], 21.6))

    skull = rbox(w, (0, 20.86, s * 2.5), (3, 3, 3), RAVEN, -0.7, rot, N)  # 1.6 across, 12 texels a side
    crown = rbox(w, (0, 21.66, s * 2.25), (2, 1, 2), RAVEN, -0.35, rot, N)
    beard = rbox(w, (0, 19.95, s * 2.75), (2, 2, 2), RAVEN, -0.45, rot, N)

    def headcol(f, p, q, x, y):
        a, yy = abs(q[2]), q[1]
        if f == "top":
            return RAVEN_S if (x + y // 2) % 4 == 0 else (RAVEN_L if (x + y) % 4 == 2 else RAVEN)
        if f == "bottom":
            return RAVEN_D
        if f in SIDES_Z:
            front = (f == "back") if s > 0 else (f == "front")
            if front and abs(q[0]) < 0.45 and 20.5 < yy < 21.3:
                return GOLD_D  # where the beak is set
            return RAVEN_D if (x + y) % 3 == 0 else (RAVEN_S if (x * 2 + y) % 7 == 0 else RAVEN)
        d = math.hypot(yy - EY, a - EZ)
        if d < 0.09:
            return lit(MOLT_W)
        if d < 0.18:
            return lit(MOLT_Y)
        if d < 0.27:
            return lit(MOLT_O)
        if d < 0.35:
            return GOLD
        if EZ - 1.0 < a < EZ - 0.3 and abs(yy - (EY + 0.25 * (EZ - 0.3 - a))) < 0.07:
            return lit(MOLT_R if a < EZ - 0.65 else MOLT_O)  # a wisp of flame trailing back from the eye
        b = yy - EY - 0.3 + 0.32 * (a - EZ)
        if 0 < b < 0.13 and a > EZ - 0.6:
            return RAVEN_D  # the brow, slanting hard down to the beak
        if 0.13 <= b < 0.22 and a > EZ - 0.5:
            return RAVEN_S
        return feathers_on(f, x, y, 0.26, a, yy, 22.1)
    paint(w, skull, headcol)
    paint(w, crown, headcol)

    def beardcol(f, p, q, x, y):  # shaggy hackles at the throat, hanging in points
        if f in ("top", "bottom"):
            return CLEAR if f == "bottom" else RAVEN
        u = abs(q[2]) if f in SIDES_X else q[0]
        saw = abs(((u + 0.6) / 0.3) % 1.0 - 0.5) * 2  # 0 at a point, 1 between two
        if q[1] < 19.45 + 0.4 * saw:
            return CLEAR
        if q[1] < 19.6 + 0.4 * saw:
            return RAVEN_S if saw < 0.4 else RAVEN_D
        return RAVEN_L if (x + y) % 3 == 0 else RAVEN
    paint(w, beard, beardcol)

    # the beak: gold, deep at the root, arched along the top and hooked down at its point; the lower mandible
    # gapes beneath it on a breath of embers
    for centre, infl in (((0, 20.95, 3.67), -0.08), ((0, 20.8, 4.3), -0.22), ((0, 20.5, 4.67), -0.34)):
        b = rbox(w, (0, centre[1], s * centre[2]), (1, 1, 1), GOLD, infl, rot, N)

        def beakcol(f, p, q, x, y, root=centre[2] < 4):
            if f == "top":
                return GOLD_L
            if f == "bottom":
                return GOLD_DD
            if f in SIDES_X and root and y == 1 and x in (1, 2):
                return GOLD_DD  # the nostril
            if y == 0:
                return GOLD_L
            if y == 3:
                return GOLD_D
            return GOLD if f in SIDES_X else GOLD_M
        paint(w, b, beakcol)
    for centre, infl in (((0, 20.12, 3.8), -0.27), ((0, 20.04, 4.22), -0.36)):
        b = rbox(w, (0, centre[1], s * centre[2]), (1, 1, 1), GOLD, infl, rot, N)
        paint(w, b, lambda f, p, q, x, y: GOLD_DD if f == "bottom" else (GOLD if y == 0 else GOLD_M))
    maw = cbox(w, L((0, 20.42, s * 3.82)), (1, 1, 1), MOLT_Y, inflate=-0.3, glow=True)
    paint(w, maw, lambda f, p, q, x, y: lit(MOLT_W if 1 <= x <= 2 and 1 <= y <= 2 else MOLT_O))

    # head feathers: a ruff splayed back from the nape
    for d in ((0.0, 0.75, -s * 1.0), (0.85, 0.45, -s * 0.7), (-0.85, 0.45, -s * 0.7)):
        st = (0.3 * np.sign(d[0]), 21.45, s * 2.0)
        limb(w, L(st), [Ld(d)], 2, 1, -0.22, 0.28, 0.02, raven_ramp)

    # the wings, folded at the raven's sides: the primaries sweeping down from the wrist under its head, their
    # tips flaring out from the collar, the coverts layered over their roots
    for xs in (-1, 1):
        sh = (xs * 1.42, 21.2, s * 1.0)  # the shoulder the wing turns about
        wr = (0, 0, -xs * 9)
        x0 = 1.3 if xs > 0 else -1.54
        plate = vbox(w, (x0, 17.25, 0.6 if s > 0 else -2.84), (1, 5, 3), RAVEN, inflate=-0.38, rotation=wr,
                     pivot=sh)

        def primaries(f, p, q, x, y):
            if f not in SIDES_X:
                return CLEAR
            a = abs(q[2])
            r = raven_wing(a, q[1])
            if r is None:
                return CLEAR
            v, fr, wd = r
            e_out = (1 - fr) * wd
            if v > 0.3:  # the outer edge cut into a row of feather points
                saw = ((q[1] + 0.13) / 0.5) % 1.0
                if e_out < 0.32 * saw:
                    return CLEAR
                if e_out < 0.32 * saw + 0.13:
                    return lit(MOLT_O) if v > 0.82 else GOLD_D
            elif e_out < 0.14:
                return GOLD_L  # the wrist's leading edge, gilded
            if v > 0.9:
                return lit(MOLT_R)  # the tip smouldering
            if fr * wd < 0.14:
                return RAVEN_D
            k = (e_out + 0.25 * (q[1] - 17.4)) / 0.55  # the primaries run from the wrist down to the tip
            kk = k % 1.0
            if kk < 0.2:
                return GOLD_D if int(k) % 2 else RAVEN_D  # the feathers' edges, every other one gilded
            if kk < 0.42:
                return RAVEN_S  # the sheen along each feather
            return mix(RAVEN_L, RAVEN, min(1.0, v * 1.2)) if int(k) % 2 else mix(RAVEN, RAVEN_D, v * 0.4)
        paint(w, plate, primaries)

        x1 = 1.52 if xs > 0 else -1.72
        cov = vbox(w, (x1, 19.5, 0.6 if s > 0 else -2.8), (1, 3, 3), RAVEN, inflate=-0.4, rotation=wr, pivot=sh)

        def coverts(f, p, q, x, y):
            if f not in SIDES_X:
                return CLEAR
            a = abs(q[2])
            r = raven_wing(a, q[1])
            if r is None:
                return CLEAR
            v, fr, wd = r
            if v > 0.36 - 0.05 * math.cos(a * 2 * math.pi / 0.4):
                return CLEAR  # scalloped along the bottom
            if (1 - fr) * wd < 0.16:
                return GOLD_L
            row = int(v / 0.1)
            ph = (a / 0.34 + 0.5 * (row % 2)) % 1.0
            vv = (v / 0.1) % 1.0
            if vv > 0.75:
                return GOLD_D
            if ph < 0.12:
                return RAVEN_D
            return RAVEN_S if vv < 0.3 else (RAVEN_L if ph < 0.5 else RAVEN)
        paint(w, cov, coverts)


def _blade(w):
    # ---- the swept wings flanking the blade's root: a bright plate, a raised plate with a molten vein along
    # it, a gold rib along the top running out into a spur, an ember at the root
    for s in (-1, 1):
        lug = vbox(w, (-0.15, 21.8, 0.5 if s > 0 else -4.8), (1, 4, 5), SUN, inflate=-0.35)

        def lugcol(f, p, q, x, y):
            if f not in SIDES_X:
                return CLEAR
            r = side_wing(abs(p[2]))
            if r is None or not (r[1] <= p[1] <= r[0]):
                return CLEAR
            e = min(r[0] - p[1], p[1] - r[1])
            if e < 0.2:
                return SUN_W if p[1] > (r[0] + r[1]) / 2 else SUN_M
            return mix(SUN_L, SUN, min(1.0, (e - 0.2) / 0.3))
        paint(w, lug, lugcol)
        lug2 = vbox(w, (-0.3, 22.0, 0.5 if s > 0 else -4.6), (1, 4, 5), SUN, inflate=-0.2)

        def lug2col(f, p, q, x, y):
            if f not in SIDES_X:
                return CLEAR
            a = abs(p[2])
            r = side_wing(a, 0.28)
            if r is None or not (r[1] <= p[1] <= r[0]) or a > 3.7:
                return CLEAR
            yup, ylo = r
            mid = (yup + ylo) / 2
            if p[1] - ylo < 0.16 or yup - p[1] < 0.16 or a > 3.55:
                return SUN_D if p[1] < mid else SUN_W  # the step down to the outer plate
            if abs(p[1] - mid) < 0.17 and a > 0.75:
                return lit(MOLT_Y if a < 2.2 else MOLT_O)
            if abs(p[1] - mid) < 0.36 and a > 0.75:
                return lit(MOLT_R) if abs(p[1] - mid) < 0.3 else SUN_D
            # vanes engraved slanting back from the vein, like a feather's
            ph = ((a + abs(p[1] - mid) * 1.3) / 0.7) % 1.0
            if ph < 0.14:
                return SUN_D
            return mix(SUN_L, SUN_M, 0.3 + 0.4 * (a / 3.7))
        paint(w, lug2, lug2col)
        for a0, a1 in ((0.65, 2.4), (2.4, 4.3)):
            ya, yb = side_wing(a0)[0] - 0.05, side_wing(min(a1, 4.29))[0] - 0.05
            rib = seg(w, (0, ya, s * a0), (0, yb, s * a1), 1, GOLD, inflate=-0.32, extra=0.2)
            paint(w, rib, lambda f, p, q, x, y: GOLD_L if (f == "top" or x == 0) else
                  (GOLD_D if f == "bottom" else GOLD))
        gm = cbox(w, (0, 23.78, s * 0.98), (1, 1, 1), MOLT_O, inflate=-0.14, glow=True, rotation=(45, 0, 0))
        paint(w, gm, lambda f, p, q, x, y: lit(MOLT_W if 1 <= x <= 2 and 1 <= y <= 2 else MOLT_Y if
                                               (x in (0, 3)) == (y in (0, 3)) else MOLT_O))

    # ---- the leaf blade, in steps: a bright outer bevel, a broader flat, an inner flat engraved with runes,
    # and the raised ridge down its heart with the molten fuller sunk in it
    plates = ((1.0, -0.35, (-0.15, YB - 0.1, -3.1), (1, 10, 7)),
              (0.74, -0.25, (-0.25, YB - 0.05, -2.25), (1, 10, 5)),
              (0.46, -0.15, (-0.35, YB, -1.35), (1, 9, 3)))
    for level, (sc, infl, lo, size) in enumerate(plates):
        plate = vbox(w, lo, size, SUN, inflate=infl)

        def leafcol(f, p, q, x, y, sc=sc, level=level):
            if f not in SIDES_X:
                return CLEAR
            hw = leaf_hw(p[1], sc)
            d = abs(p[2])
            if d > hw or hw <= 0:
                return CLEAR
            e = hw - d
            t = (p[1] - YB) / (YT - YB)
            n = _vnoise(p[1] * 1.3, p[2] * 1.3, level, 5)
            sheen = max(0.0, 1 - abs((p[1] - YB) - 1.6 * p[2] * (1 if f == "left" else -1) - 3.2) / 1.1)
            heat = max(0.0, 1 - t / 0.22)  # the root still glowing from the forge
            if level == 0:  # the outer bevel: bright, brightest at the very edge
                if e < 0.14:
                    return SUN_W
                col = mix(SUN_W, SUN_L, min(1.0, e / 0.45))
                col = mix(col, SUN, 0.3 * t)
                col = shade(mix(col, SUN_W, 0.5 * sheen), 0.98 + 0.04 * n)
                return lit(mix(col, MOLT_Y, 0.55 * heat)) if heat > 0.45 and e > 0.2 else col

            def out(dy, dz):  # whether a texel this far off lies outside this plate
                return abs(p[2] + dz) > leaf_hw(p[1] + dy, sc)
            near = [(0.25, 0), (-0.25, 0), (0, 0.25), (0, -0.25)]
            if any(out(dy, dz) for dy, dz in near):
                return SUN_D if f == "left" else SUN_M  # the step down to the plate below
            if any(out(2 * dy, 2 * dz) for dy, dz in near):
                return SUN_W  # its lit lip
            if level == 1:  # the broad flat: a damascened ripple, an engraved line following the step
                if abs(e - 0.62) < 0.1 and t < 0.9:
                    return SUN_D
                wave = _vnoise(p[1] * 2.2 + d * 3.0, d * 2.0, 3, 8)
                col = mix(SUN_L, SUN_M, 0.15 + 0.5 * wave)
                return shade(mix(col, SUN_W, 0.4 * sheen), 0.98 + 0.04 * n)
            # the inner flat: an engraved line of runes burning along each side of the ridge
            rw = ridge_hw(p[1])
            g = d - rw - 0.16  # out from the ridge's foot
            k = int((p[1] - YB - 0.5) * 4)  # texel rows up the blade
            if 0 <= k and p[1] < 30.6:
                if 0 <= g < 0.26:
                    gx = 0 if g < 0.13 else 1
                    cell, gy = divmod(k, 7)
                    if gy < 5 and rune_at(gx if f == "left" else 1 - gx, gy, cell + (p[2] > 0) * 3 + 1):
                        return lit(MOLT_Y)
                    if gy >= 5 and gx == 0:
                        return lit(MOLT_R) if gy == 5 else SUN_D
                    return SUN_M if gx == 0 else SUN_D
                if -0.12 < g < 0:
                    return SUN_D  # the groove the runes are cut in
            col = mix(SUN_L, SUN_M, 0.1 + 0.5 * min(1.0, e / 0.8))
            col = mix(col, SUN_W, 0.45 * sheen)
            return shade(col, 0.98 + 0.04 * n)
        paint(w, plate, leafcol)

    # the raised ridge, the fuller sunk in it: 1.2 thick, painted at 8 texels across
    ridge = vbox(w, (-0.6, YB + 0.05, -0.6), (2, 9, 2), SUN, inflate=-0.4)  # y 23.75 .. 31.95

    def ridgecol(f, p, q, x, y):
        rw = ridge_hw(p[1])
        if f in ("top",):
            return CLEAR
        if f == "bottom":
            return SUN_D
        if f in SIDES_Z:  # its flanks, seen past the plates: rune strokes burning in a line up them
            if rw < 0.56:
                return CLEAR
            k = int((p[1] - YB) * 4.4)
            xo = x if x < 4 else 7 - x  # 0 at the outside
            if xo == 0 and k % 6 in (1, 2, 3):
                return lit(MOLT_Y)
            if xo == 1 and k % 6 == 2:
                return lit(MOLT_O)
            return SUN_M if xo < 2 else SUN_D
        d = abs(p[2])
        if d > rw:
            return CLEAR
        fh = fuller_hw(p[1])
        if fh <= 0.05 or d > fh:  # the ridge's rails, catching the light, shadowed down into the fuller
            if d > fh + 0.15 or fh <= 0.05:
                return SUN_W if p[2] * (1 if f == "left" else -1) > 0 else SUN_L
            return SUN_D
        # the fuller: molten metal with runes burning white-hot in it
        k = int((31.0 - p[1]) * 36 / 8.2)  # texel rows down from near the top
        cell, gy = divmod(k - 2, 7)
        gx = x - 3 if f == "left" else 4 - x
        if 0 <= cell < 4 and gy < 5 and 0 <= gx < 3:
            kk = cell * 2 + (f == "left")
            if rune_at(gx, gy, kk):
                return lit(MOLT_W)
            if any(rune_at(gx + dx, gy + dy, kk) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                return lit(MOLT_Y)
        if d > fh - 0.12:
            return lit(MOLT_R)
        return lit(mix(MOLT_O, MOLT_R, 0.25 * _hash(x, k, 7)))
    paint(w, ridge, ridgecol)

    # the edge: thin bright strips round the leaf, meeting at the point
    pts = [(YB + t * (YT - YB), h) for t, h in LEAF]
    for s in (-1, 1):
        for (y0, h0), (y1, h1) in zip(pts, pts[1:]):
            a = (0.0, y0, s * max(0.0, h0 - 0.1))
            b = (0.0, y1, s * max(0.0, h1 - 0.1))
            e = seg(w, a, b, 1, SUN_W, inflate=-0.36, extra=0.32)
            paint(w, e, lambda f, p, q, x, y: SUN_W if f in SIDES_X or f == "top" else SUN_L)
    w.tip = (0.0, YT, 0.0)


def _rune_ring(w):
    # ---- a tilted ring of burning runes hanging in the air round the head, ember motes drifting between them
    centre = np.array((0.0, 27.5, 0.0))
    tilt = _rot_matrix(16, 0, 9)
    R = 3.85
    for i in range(6):
        a = math.radians(i * 60 + 20)
        pos = tilt @ np.array((R * math.cos(a), 0.0, R * math.sin(a))) + centre
        orient = tilt @ _rot_matrix(0, 90 - math.degrees(a), 0)
        g = cbox(w, tuple(pos), (2, 3, 1), MOLT_O, inflate=-0.42, glow=True, rotation=_euler(orient))
        cells = glyph_cells([0, 3, 1, 4, 2, 5][i])

        def glyph(f, p, q, x, y, cells=cells):
            if f not in SIDES_Z:
                return CLEAR
            gx = (x if f == "front" else 7 - x) - 2
            gy = y - 2
            if (gx, gy) in cells:
                return lit(MOLT_W if 1 <= gy <= 7 else MOLT_Y)
            if any((gx + dx, gy + dy) in cells for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                return lit(MOLT_O)
            return CLEAR
        paint(w, g, glyph)
    for i in range(8):
        a = math.radians(i * 45 + 48 + 9 * math.sin(i * 2.1))
        r = R + 0.35 * math.sin(i * 1.7)
        pos = tilt @ np.array((r * math.cos(a), 0.3 * math.cos(i * 2.3), r * math.sin(a))) + centre
        big = i % 2 == 0
        em = cbox(w, tuple(pos), (1, 1, 1), MOLT_Y, inflate=-0.36 if big else -0.41, glow=True,
                  rotation=(45, i * 20, 45))
        paint(w, em, lambda f, p, q, x, y: lit(MOLT_W if 1 <= x <= 2 and 1 <= y <= 2 else MOLT_Y))


# ------------------------------------------------------------------ icon
def gungnir_icon():
    """A long dark spear rising from the lower left to the upper right: a gold butt-spike under an ember gem, an
    ash haft bound in gold with a burning rune ring and a hanging gold ring, the dark collar with an ember in it
    and a raven's head to either side (gold beak, burning eye), swept gold wings, and a white-gold leaf head
    split by a molten fuller, rune-sparks hanging beside it."""
    # laid out in diagonal coordinates: t = x - y + 15 runs up the spear (0 at the butt, 30 at the point),
    # s = x + y - 15 across it (the haft is s = 0 and 1; negative is the upper left side)
    blade_hw = {17: 1, 18: 1, 19: 2, 20: 2, 21: 2, 22: 2, 23: 2, 24: 2, 25: 2, 26: 1, 27: 1, 28: 1, 29: 1}

    def colour(t, s):
        if t == 30:
            return SUN_W if s == 0 else None
        if t in blade_hw:  # the leaf head
            lo, hi = -blade_hw[t], 1 + blade_hw[t]
            if t == 29:
                return {-1: SUN_W, 1: SUN_M}.get(s)
            if not lo <= s <= hi:
                return None
            if s in (0, 1) and 18 <= t <= 26:
                return (MOLT_W if t in (21, 22) else MOLT_Y) if s == 0 else MOLT_O
            if s == lo:
                return SUN_W
            if s == hi:
                return SUN_D
            return SUN_L if s <= 0 else SUN_M
        if t == 16:  # the swept wings at the blade's root
            return {-2: GOLD_L, -1: SUN_L, 0: GOLD_L, 1: GOLD, 2: SUN_M, 3: GOLD_D}.get(s)
        if t == 15:
            return {-3: GOLD_L, -2: GOLD, -1: GOLD_L, 0: GOLD, 1: GOLD_D, 2: GOLD, 3: GOLD_D,
                    4: GOLD_DD}.get(s)
        if t == 14:  # the wings' swept tips, and the top of the collar
            return {-4: GOLD_L, -1: GOLD, 0: GOLD_L, 1: GOLD_D, 2: GOLD_M, 5: GOLD_D}.get(s)
        if 11 <= t <= 13:  # the collar, an ember in it, the ravens' heads out to either side
            if -1 <= s <= 2:
                if t == 12 and s in (0, 1):
                    return MOLT_Y if s == 0 else MOLT_O
                return IRON_L if s <= 0 else IRON
            return {(12, -2): RAVEN_L, (11, -3): MOLT_Y, (12, -4): GOLD_L, (13, -3): RAVEN, (13, -5): GOLD,
                    (13, 3): RAVEN_L, (12, 4): MOLT_Y, (11, 3): RAVEN, (13, 5): GOLD_L, (12, 6): GOLD_D}.get((t, s))
        if t == 10:  # the gold flange under the collar, the ravens' wingtips beside it
            return {-2: RAVEN, -1: GOLD_L, 0: GOLD, 1: GOLD_D, 2: GOLD_D, 3: RAVEN_D}.get(s)
        if 2 <= t <= 9:  # the haft
            if t == 7 and s in (-1, 2):
                return GOLD_L if s < 0 else GOLD_D  # the hanging ring
            if s not in (0, 1):
                return None
            if t in (4, 5):
                return (MOLT_W if t == 5 else MOLT_Y) if s == 0 else MOLT_R  # the burning rune ring
            if t in (3, 8):
                return GOLD_L if s == 0 else GOLD_D
            return ASH_L if s == 0 else ASH_D
        if t == 1:  # the ember gem in its claws
            return {-1: GOLD_L, 0: MOLT_W, 1: MOLT_O, 2: GOLD_D}.get(s)
        if t == 0:
            return {0: MOLT_R, 1: GOLD_D, -2: GOLD_D, 2: GOLD_D}.get(s)
        if t == -1:
            return GOLD_L if s == -1 else None
        return None

    spr = Sprite()
    for y in range(16):
        for x in range(16):
            col = colour(x - y + 15, x + y - 15)
            if col is not None:
                spr.img.putpixel((x, y), rgba(col))
    for x, y, col in ((9, 1, MOLT_Y), (14, 7, MOLT_O)):  # rune-sparks hanging beside the head
        spr.img.putpixel((x, y), rgba(col))
    return spr.outline(0.32).img


WEAPONS = {"gungnir": gungnir}
ICONS = {"gungnir": gungnir_icon}
