"""A fourth arm of the unknown tier, beside Ragnarok, Yggdrasil and the Genesis Hammer: a finely painted 3D model
(4 texels a unit) and its inventory icon.

  * Gungnir, Spear of the All-Father (polearm, fire): a long divine spear. Its head is a broad leaf-shaped blade
    of white-gold sun-metal, stepped in two bevels to a bright edge, split by a molten-orange fuller in which
    runes burn white-hot; two smaller swept-back wings flank its root. A socket collar of dark iron and gold
    carved with Norse knotwork holds it, two ravens' heads with swept wings sitting on its flats, and a ring of
    floating rune-sparks circles the head. The long shaft of dark ash-wood is inlaid with a spiral of gold,
    bound with gold bands and burning rune rings, wrapped in leather at the grip, and ends in a gold butt-spike
    under an ember gem.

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


# ------------------------------------------------------------------ the spear's measures
YB, YT = 23.7, 31.8                # the leaf blade: its root and its point
LEAF = [(0.0, 0.7), (0.1, 1.65), (0.24, 2.45), (0.38, 2.72), (0.53, 2.5), (0.69, 1.95), (0.85, 1.12), (1.0, 0.0)]
SHAFT_LO, SHAFT_HI = -11.6, 19.8   # the ash-wood haft
COLLAR_Y0, COLLAR_Y1 = 19.4, 23.4  # the socket collar


def leaf_hw(y, scale=1.0):
    """Half width of the leaf blade at height y (0 outside it)."""
    t = (y - YB) / (YT - YB)
    if t < 0 or t > 1:
        return 0.0
    for (t0, h0), (t1, h1) in zip(LEAF, LEAF[1:]):
        if t <= t1:
            return scale * (h0 + (h1 - h0) * (t - t0) / (t1 - t0))
    return 0.0


def fuller_hw(y):
    """Half width of the molten fuller: straight up the blade, then narrowing to a point."""
    if y < YB + 0.5:
        return 0.0
    if y < 28.6:
        return 0.42
    return max(0.0, 0.42 * (30.4 - y) / 1.8)


def ash_wood(f, p, x, y, spiral=True):
    """Dark ash-wood: long grain, a faint sheen on the lit side, and a spiral of gold wire inlaid."""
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
    if spiral:
        ang = math.atan2(p[2], p[0]) / (2 * math.pi)
        ph = (ang + p[1] / 2.6) % 1.0
        if ph < 0.085:
            return GOLD_L if ph < 0.04 else GOLD_M
    return col


# ------------------------------------------------------------------ Gungnir
def gungnir():
    w = FineWeapon("gungnir", "polearm")

    # ---- the haft: dark ash-wood, a spiral of gold wire wound into it
    shaft = vbox(w, (-0.68, SHAFT_LO, -0.68), (1, int(SHAFT_HI - SHAFT_LO), 1), ASH, inflate=0.18)
    paint(w, shaft, lambda f, p, q, x, y: ash_wood(f, p, x, y, spiral=not (-4.8 < p[1] < 4.8)))

    # the grip: crossed straps of leather, a gold thread stitched along them
    grip = vbox(w, (-0.8, -4.6, -0.8), (1, 9, 1), LEATHER, inflate=0.3)

    def wrap(f, p, q, x, y):
        if f not in SIDES:
            return LEATHER_D
        d = (x + y) % 6
        col = LEATHER if d < 3 else shade(LEATHER, 0.82)
        if d == 0:
            col = LEATHER_D
        elif d == 3:
            col = LEATHER_L
        elif d == 4 and y % 3 == 0:
            col = GOLD_M
        if f in ("left", "back"):
            col = shade(col, 0.9)
        return col
    paint(w, grip, wrap)

    # gold bands
    for i, y0 in enumerate((-11.8, -5.15, 4.15, 11.7, 17.2)):
        band = vbox(w, (-0.88, y0, -0.88), (2, 1, 2), GOLD, inflate=-0.12)
        paint(w, band, lambda f, p, q, x, y, band=band, i=i: (
            GOLD_DD if f in SIDES and y == 2 else gold(f, x, y, getattr(band, f).w, getattr(band, f).h, i)))

    # burning rune rings: dark iron sleeves on which runes glow white-hot over a molten bed
    for i, y0 in enumerate((-9.1, 7.6, 14.2)):
        rr = vbox(w, (-0.8, y0, -0.8), (2, 2, 2), IRON, inflate=-0.2)

        def runes(f, p, q, x, y, i=i):
            if f not in SIDES:
                return GOLD if f == "top" else GOLD_D
            if y == 0:
                return GOLD_L
            if y == 7:
                return GOLD_D
            gx, gy = x - 2, y - 2
            k = i * 3 + SIDES.index(f)
            if rune_at(gx, gy, k):
                return lit(MOLT_W if gy in (1, 2, 3) else MOLT_Y)
            if 0 <= gx < 3 and 0 <= gy < 5 and any(rune_at(gx + dx, gy + dy, k) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                return lit(MOLT_R)
            if y in (1, 6):
                return lit(MOLT_D) if (x + i) % 2 else IRON_D
            return mix(IRON, IRON_M, _hash(x, y, i))
        paint(w, rr, runes)

    # ---- the butt: a gold cup round an ember gem, and a gold spike below
    cup = vbox(w, (-0.75, -13.1, -0.75), (2, 2, 2), GOLD, inflate=-0.25)

    def cupcol(f, p, q, x, y):
        if f in SIDES and 2 <= x <= 5 and 1 <= y <= 5:
            return CLEAR  # the cup is open on each side: the gem shows through
        return gold(f, x, y, 8, 8, 21)
    paint(w, cup, cupcol)
    gem = cbox(w, (0, -12.05, 0), (2, 2, 2), MOLT_O, inflate=-0.36, glow=True, rotation=(0, 45, 0))

    def ember(f, p, q, x, y):
        r = math.hypot(x - 3.5, y - 3.0) / 4.2
        return _ramp([(0, MOLT_W), (0.3, MOLT_Y), (0.62, MOLT_O), (1, MOLT_D)], r)
    paint(w, gem, ember)
    for s in (-1, 1):  # prongs gripping the gem
        for axis in (0, 2):
            c = [0.0, -12.05, 0.0]
            c[axis] = s * 0.78
            pr = cbox(w, tuple(c), (1, 2, 1), GOLD, inflate=-0.36)
            gold_box(w, pr, 30 + axis + s)
    limb(w, (0, -13.0, 0), [(0, -1, 0), (0, -1, 0)], 1, 1, 0.0, 0.42, 0.02,
         lambda f, u, x, y: GOLD_L if x == 0 or f == "top" else mix(GOLD, GOLD_D, u * 0.6 + x / 6))

    # ---- the socket collar: dark iron carved with gold knotwork, gold rings above and below
    low = vbox(w, (-1.1, COLLAR_Y0, -1.1), (3, 1, 3), GOLD, inflate=-0.4)
    gold_box(w, low, 41)
    col = vbox(w, (-1.3, COLLAR_Y0 + 0.65, -1.3), (3, 3, 3), IRON, inflate=-0.2)

    def knot(f, p, q, x, y):
        if f == "top" or f == "bottom":
            return IRON_D
        if y <= 0:
            return GOLD_L
        if y == 1:
            return GOLD_M
        if y >= 11:
            return GOLD_D
        if y == 10:
            return IRON_D
        yy = y - 2
        if f in SIDES_Z and 4 <= x <= 7 and 2 <= yy <= 5:  # an ember set in the knotwork
            r = math.hypot(x - 5.5, yy - 3.5)
            return lit(MOLT_W if r < 0.8 else MOLT_Y if r < 1.5 else MOLT_O)
        u, v = (x + yy) % 6, (x - yy) % 6
        on_a, on_b = u in (0, 1), v in (0, 1)
        over_a = ((x + yy) // 6 + (x - yy) // 6) % 2 == 0
        if on_a and on_b:
            return GOLD_L if over_a else GOLD
        if on_a:
            near_b = (x - yy) % 6 in (2, 5)
            return GOLD_D if (near_b and not over_a) else (GOLD_L if u == 0 else GOLD_M)
        if on_b:
            near_a = (x + yy) % 6 in (2, 5)
            return GOLD_D if (near_a and over_a) else (GOLD if v == 0 else GOLD_M)
        return mix(IRON_D, IRON, _hash(x, y, 9))
    paint(w, col, knot)
    top = vbox(w, (-1.1, COLLAR_Y1 - 0.75, -1.1), (3, 1, 3), GOLD, inflate=-0.4)
    gold_box(w, top, 42)
    neck = vbox(w, (-0.62, COLLAR_Y1 - 0.1, -0.62), (2, 1, 2), GOLD, inflate=-0.38)
    gold_box(w, neck, 43)

    # ---- the ravens, Huginn and Muninn: a head on each flat of the collar, wings swept back along it
    for s in (-1, 1):
        hc = (s * 1.6, 21.85, 0.0)
        head = cbox(w, hc, (1, 1, 1), RAVEN, inflate=-0.04)

        def rhead(f, p, q, x, y, s=s):
            col = RAVEN if y > 0 else RAVEN_L
            if f in SIDES_Z and y == 1 and x == (2 if s > 0 else 1):
                return lit(MOLT_Y)  # the burning eye
            if f in SIDES_Z and (x + y) % 3 == 0:
                col = RAVEN_S
            return col
        paint(w, head, rhead)
        crown = cbox(w, (s * 1.45, 22.3, 0.0), (1, 1, 1), RAVEN, inflate=-0.22, rotation=(0, 0, s * 35))
        paint(w, crown, lambda f, p, q, x, y: RAVEN_S if y == 0 else RAVEN)
        limb(w, (s * 2.0, 21.8, 0), [(s * 1.0, -0.35, 0)], 1, 1, -0.1, 0.32, 0.02,
             lambda f, u, x, y: GOLD_L if y == 0 else mix(GOLD, GOLD_D, u))
        for zs in (-1, 1):  # the wings: feathered plates swept down the collar
            wing = vbox(w, (s * 1.32 - 0.2, 19.7, 0.15 if zs > 0 else -2.25), (1, 3, 2), RAVEN, inflate=-0.3)

            def feathers(f, p, q, x, y, zs=zs, s=s):
                if f not in SIDES_X:
                    return CLEAR
                a = abs(p[2]) - 0.25  # out from the head
                sv = max(0.0, min(1.0, a / 1.85))
                ytop = 22.45 - 1.25 * sv ** 1.2
                k = int(sv * 5)
                ybot = 21.2 - 1.1 * sv - 0.35 * ((sv * 5) % 1.0)
                if a < 0 or p[1] > ytop or p[1] < ybot:
                    return CLEAR
                if p[1] > ytop - 0.22:
                    return GOLD_L if sv < 0.6 else GOLD
                if (sv * 5) % 1.0 < 0.18:
                    return RAVEN_D
                return mix(RAVEN_S, RAVEN, min(1.0, (ytop - p[1]) * 0.9)) if k % 2 else mix(RAVEN_L, RAVEN, min(1.0, (ytop - p[1]) * 0.9))
            paint(w, wing, feathers)

    # ---- the swept-back wings flanking the blade's root
    for s in (-1, 1):
        lug = vbox(w, (-0.2, 21.9, 0.5 if s > 0 else -4.9), (1, 4, 5), SUN, inflate=-0.3)

        def lugcol(f, p, q, x, y):
            if f not in SIDES_X:
                return CLEAR
            a = abs(p[2]) - 0.55
            sv = a / 3.75
            if sv < 0 or sv > 1:
                return CLEAR
            yup = 25.15 - 3.1 * sv ** 1.5
            ylo = 23.25 - 1.15 * sv ** 0.7
            if p[1] > yup or p[1] < ylo:
                return CLEAR
            e = min(yup - p[1], p[1] - ylo)
            mid = (yup + ylo) / 2
            if e < 0.2:
                return SUN_W if p[1] > mid else SUN_M
            if abs(p[1] - mid) < 0.16 and 0.08 < sv < 0.85:
                return lit(MOLT_O if sv > 0.6 else MOLT_Y)
            if e < 0.42:
                return SUN_L
            return mix(SUN, SUN_D, 0.25 + 0.35 * sv)
        paint(w, lug, lugcol)

    # ---- the leaf blade: an outer plate of bright bevel, an inner thicker plate, an edge strip round it
    for inner in (False, True):
        sc = 0.62 if inner else 1.0
        t_x = 1 if not inner else 1
        infl = -0.33 if not inner else -0.22
        plate = vbox(w, (-0.5 - infl, YB - 0.1, -2.85), (t_x, 9, 6), SUN, inflate=infl)

        def leafcol(f, p, q, x, y, sc=sc, inner=inner):
            if f not in SIDES_X:
                return CLEAR
            hw = leaf_hw(p[1], sc)
            d = abs(p[2])
            if d > hw or hw <= 0:
                return CLEAR
            e = hw - d
            t = (p[1] - YB) / (YT - YB)
            fh = fuller_hw(p[1])
            if d < fh + 0.32 and fh > 0:  # heat bleeding out of the fuller into the metal
                return lit(mix(MOLT_O, SUN_L, (d - fh) / 0.32 * 0.6 + 0.2))
            n = _vnoise(p[1] * 1.7, p[2] * 1.7, 0, 5)
            if not inner:
                if e < 0.16:
                    return SUN_W
                col = mix(SUN_L, SUN, min(1.0, e / 0.9))
                return shade(col, 0.96 + 0.08 * n)
            if e < 0.14:
                return SUN_M  # the step down to the bevel
            if e < 0.3:
                return SUN_D if f == "left" else SUN_M
            col = mix(SUN, SUN_M, 0.3 + 0.5 * min(1.0, d / max(0.1, hw)))
            if 0.42 < e < 0.55 and 0.12 < t < 0.8:
                col = mix(col, SUN_D, 0.6)  # an engraved line following the edge
            if _hash(int(p[1] * 4), int(p[2] * 4), 17) > 0.975:
                col = SUN_W
            return shade(col, 0.95 + 0.1 * n)
        paint(w, plate, leafcol)

    # the edge: thin bright strips round the leaf, meeting at the point
    pts = [(YB + t * (YT - YB), h) for t, h in LEAF]
    for s in (-1, 1):
        for (y0, h0), (y1, h1) in zip(pts, pts[1:]):
            a = (0.0, y0, s * max(0.0, h0 - 0.1))
            b = (0.0, y1, s * max(0.0, h1 - 0.1))
            e = seg(w, a, b, 1, SUN_W, inflate=-0.36, extra=0.32)
            paint(w, e, lambda f, p, q, x, y: SUN_W if f in SIDES_X or f == "top" else SUN_L)
    w.tip = (0.0, YT, 0.0)

    # the molten fuller, a white-hot seam in its heart and runes burning in it
    fl = vbox(w, (-0.42, YB + 0.4, -0.5), (1, 7, 1), MOLT_O, inflate=-0.08, glow=True)

    def fuller(f, p, q, x, y):
        fh = fuller_hw(p[1])
        if f in ("top", "bottom"):
            return CLEAR
        if f in SIDES_Z:
            return CLEAR if fh < 0.38 else lit(MOLT_R)
        if abs(p[2]) > fh or fh <= 0:
            return CLEAR
        k = int((YB + 0.4 + 7 - 0.16 - p[1]) * 4)  # texel rows from the top of the fuller
        gy = (k - 5) % 7
        cell = (k - 5) // 7
        if 0 <= cell < 3 and gy < 5 and rune_at(x if f == "left" else 3 - x, gy, cell * 2 + (f == "left")):
            return lit(MOLT_W)
        edge = abs(p[2]) > fh - 0.2
        return lit(MOLT_R if edge else (MOLT_O if (x + k) % 5 else MOLT_Y))
    paint(w, fl, fuller)

    # ---- the ring of rune-sparks floating round the head
    for i in range(10):
        a = math.radians(i * 36 + 8)
        r = 3.75 + 0.25 * math.sin(i * 1.7)
        cy = 27.4 + 0.9 * math.sin(a) + 0.3 * math.cos(i * 2.3)
        c = (r * math.cos(a), cy, r * math.sin(a))
        if i % 2 == 0:  # a rune tile turned towards the spear
            tile = cbox(w, c, (1, 1, 1), MOLT_O, inflate=-0.22, glow=True,
                        rotation=(0, round(-math.degrees(a) + 90, 2), 0))

            def tilecol(f, p, q, x, y, i=i):
                if f in ("top", "bottom") or f in SIDES_X:
                    return lit(MOLT_R)
                g = RUNES[i // 2 % len(RUNES)]
                gy = min(4, int(y * 5 / 4))
                return lit(MOLT_W if 0 < x < 4 and g[gy][x - 1] == "X" else MOLT_O)
            paint(w, tile, tilecol)
        else:  # an ember mote
            em = cbox(w, c, (1, 1, 1), MOLT_Y, inflate=-0.34, glow=True, rotation=(45, i * 20, 45))
            paint(w, em, lambda f, p, q, x, y: lit(MOLT_W if 1 <= x <= 2 and 1 <= y <= 2 else MOLT_Y))
    return w


# ------------------------------------------------------------------ icon
def gungnir_icon():
    """A long dark spear rising to the upper right: gold butt, banded haft, knotted collar, white-gold leaf
    head split by a molten fuller."""
    s = Sprite()
    s.shaft(1, 14, 8, ASH_L, ASH_D)
    for i in (1, 4, 7):  # gold bands / rune rings
        s.px(1 + i, 14 - i, GOLD_L if i != 4 else MOLT_Y).px(2 + i, 14 - i, GOLD_D if i != 4 else MOLT_O)
    s.px(0, 15, GOLD_L).px(1, 15, MOLT_O).px(0, 14, GOLD)  # butt spike and ember gem
    # the collar and its swept wings
    s.stamp([
        ".S.",
        "GKG",
        "gG.",
    ], {"G": GOLD, "K": "#2a2629", "g": GOLD_D, "S": SUN_M}, 8, 5)
    s.px(7, 4, SUN_M).px(6, 4, SUN_D).px(11, 8, SUN_M).px(11, 9, SUN_D)
    # the leaf head: from (10, 5) up to (15, 0)
    for i in range(6):
        x, y = 10 + i, 5 - i
        hw = (1, 2, 2, 2, 1, 0)[i]
        s.px(x, y, MOLT_Y if i < 4 else SUN_W)
        for k in range(1, hw + 1):
            s.px(x - k, y - k, SUN_L if k == hw else SUN)   # upper-left flank
            s.px(x + k, y + k, SUN_M if k == hw else SUN)   # lower-right flank
    s.px(10, 5, MOLT_O).px(15, 0, SUN_W)
    return s.outline(0.32).img


WEAPONS = {"gungnir": gungnir}
ICONS = {"gungnir": gungnir_icon}
