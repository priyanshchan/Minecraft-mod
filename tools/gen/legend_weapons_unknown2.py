"""A third arm of the unknown tier, beside Ragnarok and Yggdrasil: finely painted 3D model (4 texels a unit) and
its inventory icon.

  * Genesis Hammer, the World-Forger (heavy, lightning): a colossal war hammer forged from a fallen star. Its
    head is an anvil-like block of dark star-iron cracked open on both flanks, veins of lightning running out
    from a white-hot core set in gold; two gold bands engraved with runes of creation ring it, a broad flared
    striking face sits at one end and a hooked three-taloned claw at the other, a crown of gold holds a
    star-shard on top, and a ring of storm-light orbits the head with bolts arcing to it. The long haft of dark
    metal is bound in gold and leather with glowing rune bands, and ends in a counterweight pommel round a storm
    gem.

Built in weapons3d's weapon frame (the middle of the grip at the origin, up +Y, the head's length along Z).
Painting works in the weapon's own frame: `paint` hands every texel of a box's faces to a function together with
the point of the weapon it covers, and single texels can glow (the lightning painted into the iron is lit in the
dark like the glowing boxes).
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

# ------------------------------------------------------------------ palette
IRON, IRON_L, IRON_M, IRON_D, IRON_DD = "#24202f", "#5a5474", "#36304a", "#16131e", "#0b0910"
GOLD, GOLD_L, GOLD_M, GOLD_D, GOLD_DD = "#d9a92b", "#f8de78", "#b98a1e", "#8a6414", "#5a400c"
BOLT_W, BOLT_P, BOLT_B, BOLT_V, BOLT_D = "#ffffff", "#e4eeff", "#9cc4ff", "#9a7cff", "#5a3cc8"
HOT_C, HOT_M = "#fffdf4", "#fff2c8"
LEATHER, LEATHER_L, LEATHER_D = "#4a2c18", "#6e4628", "#2a170b"
HAFT, HAFT_L, HAFT_D = "#2a2636", "#4a4460", "#15131c"

RUNES = [  # 3x5 glyphs of creation
    ["XXX", "X.X", "XXX", ".X.", ".X."],
    ["X.X", ".X.", "XXX", ".X.", "X.X"],
    [".X.", "X.X", ".X.", "X.X", ".X."],
    ["XX.", ".X.", ".XX", ".X.", "XX."],
    ["X..", "XXX", "X.X", "XXX", "..X"],
    [".X.", "XXX", "X.X", "X.X", "XXX"],
    ["XXX", ".X.", "X.X", ".X.", "XXX"],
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
    """A tapering horn, talon or spike: square-sectioned boxes chained end to end, each laid along its own
    direction, their sides cut down from radius r0 at the root to r1 at the end. colour(face, u, x, y) paints a
    texel, u running 0..1 from root to end. Returns the end point."""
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


def line(a, b):
    """Texels of a straight line (Bresenham)."""
    (x0, y0), (x1, y1) = a, b
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    out = []
    while True:
        out.append((x0, y0))
        if x0 == x1 and y0 == y1:
            return out
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def bolts(W, H, starts, seed, inside=None, reach=(10, 16), branch=0.45):
    """Lightning cracks in a W x H face: jagged bolts from each (x, y, angle) start, branching as they go.
    Returns {(x, y): level}: 0 the white core of a main bolt, 1 a branch core, 2 the glow round them."""
    rnd = random.Random(seed)
    out = {}

    def put(x, y, lv):
        if 0 <= x < W and 0 <= y < H and (inside is None or inside(x, y)):
            if lv < out.get((x, y), 9):
                out[(x, y)] = lv
            return True
        return False

    def walk(x, y, ang, budget, lv):
        while budget > 0:
            a = ang + rnd.uniform(-0.95, 0.95)
            n = rnd.randint(2, 4)
            nx, ny = int(round(x + math.cos(a) * n)), int(round(y + math.sin(a) * n))
            pts = line((x, y), (nx, ny))
            for px, py in pts[1:]:
                if not put(px, py, lv):
                    return
            x, y = nx, ny
            budget -= n
            if lv == 0 and rnd.random() < branch:
                walk(x, y, ang + rnd.choice((-1, 1)) * rnd.uniform(0.6, 1.1), rnd.randint(3, 6), 1)
    for sx, sy, ang in starts:
        put(sx, sy, 0)
        walk(sx, sy, ang, rnd.randint(*reach), 0)
    # the glow round the cores
    for (x, y), lv in list(out.items()):
        if lv > 1:
            continue
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            put(x + dx, y + dy, 2)
    return out


BOLT_COLS = {0: BOLT_W, 1: BOLT_B, 2: BOLT_D}


def star_iron(f, p, x, y, W, H, rim=True):
    """Dark star-iron: hammered, faintly flecked with starlight, its rims catching the light."""
    n = _vnoise(p[0] * 1.3, p[1] * 1.3, p[2] * 1.3, 7)
    col = mix(IRON_D, IRON_M, 0.25 + 0.6 * n)
    h = _hash(int(p[0] * 4), int(p[1] * 4), int(p[2] * 4), 3)
    if h > 0.985:
        col = mix(col, BOLT_B, 0.55)  # a fleck of the fallen star
    elif h < 0.06:
        col = mix(col, IRON_DD, 0.6)  # a hammer mark
    if f == "top":
        col = shade(col, 1.25)
    elif f == "bottom":
        col = shade(col, 0.7)
    if rim:
        if y == 0:
            col = mix(col, IRON_L, 0.75)
        elif y == 1 or x == 0:
            col = mix(col, IRON_L, 0.35)
        elif y == H - 1 or x == W - 1:
            col = mix(col, IRON_DD, 0.6)
    return col


def gold(f, x, y, W, H, seed=0):
    """Polished gold, lit on its upper rim, the light rolling across the face."""
    if f == "top":
        return GOLD_L if _hash(x, y, seed) > 0.25 else GOLD
    if f == "bottom":
        return GOLD_D
    col = mix(GOLD_L, GOLD_M, x / max(1, W - 1)) if f in ("right", "front") else mix(GOLD, GOLD_D, x / max(1, W - 1))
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


# ------------------------------------------------------------------ the hammer
HX, HY0, HY1, HZ = 3.5, 15.0, 23.0, 4.5  # the head's core: |x| <= HX, HY0 <= y <= HY1, |z| <= HZ
HCY = (HY0 + HY1) / 2


def genesis_hammer():
    w = FineWeapon("genesis_hammer", "heavy")

    # ---- the head: an anvil-like block of star-iron, both flanks cracked open round a white-hot core
    core = vbox(w, (-HX, HY0, -HZ), (int(2 * HX), int(HY1 - HY0), int(2 * HZ)), IRON)
    win_r = 3.54  # half diagonal of the core's gold-set window (a square turned 45 degrees)
    maps = {}
    for f in SIDES_X:
        face = getattr(core, f)
        W, H = face.w, face.h
        cx, cy = (W - 1) / 2, (H - 1) / 2
        starts = []
        for i, ang in enumerate((0.15, 0.95, 1.75, 2.45, 3.3, 4.05, 4.75, 5.55)):
            r = win_r * 4 + 1.0
            starts.append((int(round(cx + math.cos(ang) * r * 0.75)), int(round(cy + math.sin(ang) * r * 0.75)), ang))
        maps[f] = bolts(W, H, starts, 101 if f == "right" else 202, reach=(9, 15),
                        inside=lambda x, y, cx=cx, cy=cy: abs(x - cx) + abs(y - cy) > win_r * 4 - 1)
    for f in ("top", "bottom"):
        face = getattr(core, f)
        maps[f] = bolts(face.w, face.h, [(face.w // 2, face.h // 2, a) for a in (1.3, 4.4)], 303 if f == "top" else 404,
                        reach=(6, 10))

    def head_paint(f, p, q, x, y):
        face = getattr(core, f)
        W, H = face.w, face.h
        lv = maps.get(f, {}).get((x, y))
        if lv is not None:
            return lit(BOLT_COLS[lv])
        col = star_iron(f, p, x, y, W, H)
        if f in SIDES_X:  # the iron round the window heated violet
            d = abs(p[1] - HCY) + abs(p[2])
            if d < win_r + 1.6:
                col = mix(col, BOLT_D, 0.55 * (1 - (d - win_r) / 1.6))
        return col
    paint(w, core, head_paint)

    # the window: a gold-set square turned 45 degrees through the head, the white-hot heart of the star in it
    win = cbox(w, (0, HCY, 0), (int(2 * HX) + 1, 5, 5), GOLD, inflate=0.05, rotation=(45, 0, 0))

    def window(f, p, q, x, y):
        face = getattr(win, f)
        if f not in SIDES_X:
            return gold(f, x, y, face.w, face.h, 9)
        cx, cy = (face.w - 1) / 2, (face.h - 1) / 2
        E = cx  # the rim
        e = max(abs(x - cx), abs(y - cy))
        if e > E - 1.1:
            return GOLD_L if (x + y) % 5 else GOLD
        if e > E - 2.1:
            return GOLD_D if e > E - 1.6 or (x + y) % 2 else GOLD_M
        r = math.hypot(x - cx, y - cy) * 16 / face.w
        star = min(abs(x - cx), abs(y - cy)) < 0.6 and r < 5.5  # a four-pointed star of light
        if r < 1.6 or (star and r < 3.2):
            return lit(HOT_C)
        if r < 2.8 or star:
            return lit(mix(HOT_M, BOLT_P, 0.5))
        if r < 4.2:
            return lit(BOLT_B)
        return lit(mix(BOLT_V, BOLT_D, 0.3 if (x + y) % 2 else 0.0))
    paint(w, win, window)

    # gold bands of creation ringing the head, runes burning in them
    for bi, z0 in enumerate((-HZ + 0.4, HZ - 1.4)):
        band = vbox(w, (-HX - 0.5, HY0 - 0.5, z0), (int(2 * HX) + 1, int(HY1 - HY0) + 1, 1), GOLD, inflate=0.0)

        def band_paint(f, p, q, x, y, band=band, bi=bi):
            face = getattr(band, f)
            W, H = face.w, face.h
            if f in SIDES_X:  # runes run down the 4-texel flanks
                if x in (0, W - 1) or y in (0, H - 1):
                    return GOLD_L if y == 0 else GOLD_D if x == W - 1 or y == H - 1 else GOLD
                ry = y - 2
                if 0 <= ry < H - 4 and ry % 6 < 5 and rune_at(x - 1 if x < 3 else 9, ry % 6, ry // 6 + bi * 3 + (f == "left")):
                    return lit(BOLT_P if (ry // 6) % 2 else BOLT_B)
                return GOLD_DD if ry % 6 == 5 else GOLD_M
            if f in ("top", "bottom"):
                if f == "top" and 0 < y < face.h - 1 and x % 6 in (2, 3):
                    return lit(BOLT_B)
                return GOLD_L if f == "top" else GOLD_D
            return gold(f, x, y, W, H, 20 + bi)
        paint(w, band, band_paint)

    # ---- the striking face (+Z): flaring out like an anvil's, broad and flat, a star sigil struck in it
    neck = vbox(w, (-HX - 0.25, HY0 - 0.25, HZ - 0.1), (int(2 * HX) + 1, int(HY1 - HY0) + 1, 1), IRON, inflate=-0.25)
    paint(w, neck, lambda f, p, q, x, y: star_iron(f, p, x, y, getattr(neck, f).w, getattr(neck, f).h))
    face_box = vbox(w, (-HX - 0.75, HY0 - 0.75, HZ + 0.3), (int(2 * HX) + 2, int(HY1 - HY0) + 2, 2), IRON, inflate=-0.25)
    FW, FH = face_box.back.w, face_box.back.h
    fmap = bolts(FW, FH, [(FW // 2 + int(round(math.cos(a) * 7)), FH // 2 + int(round(math.sin(a) * 7)), a)
                          for a in (0.4, 1.6, 2.6, 3.7, 4.9, 5.9)], 505, reach=(5, 9), branch=0.3)

    def strike(f, p, q, x, y):
        face = getattr(face_box, f)
        W, H = face.w, face.h
        if f != "back":
            if f == "front":
                return star_iron(f, p, x, y, W, H, rim=False)
            if p[2] > HZ + 1.25:  # a gold rim round the striking face
                return GOLD_L if f == "top" or (f in SIDES_X and y == 0) else GOLD_D if f == "bottom" else GOLD
            if p[2] > HZ + 1.0:
                return GOLD_DD
            return star_iron(f, p, x, y, W, H)
        cx, cy = (W - 1) / 2, (H - 1) / 2
        if x < 2 or y < 2 or x >= W - 2 or y >= H - 2:
            return GOLD_L if y < 1 else GOLD if (x < 1 or y < 2) else GOLD_D
        dx, dy = x - cx, y - cy
        r = math.hypot(dx, dy)
        ang = math.atan2(dy, dx)
        star_r = 3.2 + 3.6 * abs(math.cos(4 * ang)) ** 6  # an eight-pointed star
        if r < 1.6:
            return lit(HOT_C)
        if r < star_r - 0.9:
            return lit(HOT_M if r < 3.0 else BOLT_P)
        if r < star_r:
            return lit(BOLT_B)
        if abs(r - 10.4) < 0.6:  # an engraved ring of gold, runes set round it
            return GOLD_M
        if 10.9 <= r < 14.0 and int((ang + math.pi) / (2 * math.pi) * 8) % 2 == 0 and _hash(x, y, 77) > 0.55:
            return lit(BOLT_V)
        lv = fmap.get((x, y))
        if lv is not None and r > star_r + 0.5:
            return lit(BOLT_COLS[lv])
        col = star_iron("back", p, x, y, W, H, rim=False)
        return shade(col, 1.15 - 0.3 * (y / H))
    paint(w, face_box, strike)

    # ---- the back (-Z): a collar, then a hooked claw of three talons
    collar = vbox(w, (-HX + 0.5, HY0 + 0.5, -HZ - 1.2), (int(2 * HX) - 1, int(HY1 - HY0) - 1, 2), IRON, inflate=-0.1)

    def collar_paint(f, p, q, x, y):
        face = getattr(collar, f)
        W, H = face.w, face.h
        if f in SIDES_X or f in ("top", "bottom"):
            if p[2] < -HZ - 0.65:
                return gold(f, x, y, W, H, 31)
            return star_iron(f, p, x, y, W, H)
        return star_iron(f, p, x, y, W, H)
    paint(w, collar, collar_paint)

    def talon(pts, r0, seed, r_end=0.06):
        """A hooked talon: boxes laid along pts, cut down to taper from its root to a point, a seam of lightning
        along its upper ridge and a white-hot point."""
        fine = [np.array(pts[0], float)]
        for a, b in zip(pts, pts[1:]):  # split into pieces short enough to follow the taper
            a, b = np.array(a, float), np.array(b, float)
            n = max(1, math.ceil(float(np.linalg.norm(b - a)) / 1.1))
            fine += [a + (b - a) * (j / n) for j in range(1, n + 1)]
        segs = list(zip(fine, fine[1:]))
        lens = [float(np.linalg.norm(np.array(b) - np.array(a))) for a, b in segs]
        total = sum(lens)
        s0 = 0.0
        for k, (a, b) in enumerate(segs):
            # each box only as thick as the talon where it starts, so cutting it down leaves it solid
            ra = r0 + (r_end - r0) * (s0 / total) ** 1.3
            t = max(1, math.ceil(2 * ra - 0.05))
            inf = max(-0.45, ra - t / 2)
            c = seg(w, a, b, t, IRON, inflate=inf, extra=0.45)
            a_ = np.array(a, float)
            axis = (np.array(b, float) - a_) / lens[k]
            m = _rot_matrix(*c.rotation)
            e1, e2 = m @ np.array((1.0, 0, 0)), m @ np.array((0, 0, 1.0))

            def fn(f, p, q, x, y, k=k, a_=a_, axis=axis, t=t, inf=inf, e1=e1, e2=e2, s0=s0):
                rel = np.array(p) - a_
                along = float(np.dot(rel, axis))
                u = max(0.0, min(1.0, (s0 + along) / total))  # 0 at the root .. 1 at the point
                off = rel - axis * along
                o1, o2 = abs(float(np.dot(off, e1))), abs(float(np.dot(off, e2)))
                r = r0 + (r_end - r0) * u ** 1.3
                if (min(o1, o2) if f in SIDES else max(o1, o2)) > r + 0.02:
                    return CLEAR
                if u > 0.86:
                    return lit(BOLT_W if u > 0.93 else BOLT_P)
                if off[1] > 0 and abs(off[0]) < 0.32 and u > 0.2:
                    return lit(BOLT_P if (x + y) % 3 else BOLT_W)
                if u < 0.08:
                    return gold(f, x, y, 8, 8, seed) if f != "bottom" else GOLD_D
                col = mix(IRON_M, IRON_D, 0.25 + 0.45 * (off[1] < -0.1))
                if off[1] > 0.15:
                    col = mix(col, IRON_L, 0.4)
                if off[0] > 0.3:
                    col = shade(col, 0.82)
                return col if _hash(x, y, k, seed) > 0.04 else IRON_DD
            paint(w, c, fn)
            s0 += lens[k]
    zb = -HZ - 1.0
    talon([(0, HCY + 0.3, zb), (0, HCY + 0.45, zb - 2.2), (0, HCY - 0.1, zb - 4.0), (0, HCY - 1.4, zb - 5.2),
           (0, HCY - 3.2, zb - 5.7)], 1.8, 41)  # the great middle talon
    talon([(0, HY1 - 1.0, zb), (0, HY1 + 0.4, zb - 1.8), (0, HY1 + 0.1, zb - 3.3), (0, HY1 - 1.2, zb - 4.0)],
          1.2, 42)  # the upper one, sweeping over
    talon([(0, HY0 + 1.1, zb), (0, HY0 - 0.3, zb - 1.5), (0, HY0 - 1.9, zb - 1.9)],
          1.15, 43)  # the lower one, raking down

    # ---- the crown: a gold cap holding a star-shard, the hammer's lightning rod
    cap = vbox(w, (-HX + 0.5, HY1 - 0.15, -HZ + 1.0), (int(2 * HX) - 1, 1, int(2 * HZ) - 2), GOLD, inflate=-0.05)

    def cap_paint(f, p, q, x, y):
        face = getattr(cap, f)
        if f == "top":
            d = max(abs(p[0]), abs(p[2]))
            if 1.0 < d < 1.6:
                return GOLD_D
            return GOLD_L if (x + y) % 7 else GOLD
        return gold(f, x, y, face.w, face.h, 50)
    paint(w, cap, cap_paint)
    for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):  # four prongs gripping the shard
        def prong(f, u, x, y):
            return GOLD_L if f in ("right", "front", "top") else GOLD_D if u > 0.6 else GOLD
        limb(w, (sx * 1.6, HY1 + 0.6, sz * 1.6), [(sx * -0.35, 1, sz * -0.35), (sx * -0.15, 1, sz * -0.15)],
             1, 1, -0.15, 0.4, 0.15, prong, overlap=0.1, point=False)
    shard_c = (0, HY1 + 3.0, 0)
    for k, (rot, size) in enumerate((((0, 45, 0), (2, 6, 2)), ((0, 0, 0), (2, 5, 2)))):
        sh = cbox(w, shard_c, size, BOLT_P, inflate=-0.1 * k, glow=True, rotation=rot if any(rot) else None)

        def shard(f, p, q, x, y, sh=sh, k=k):
            face = getattr(sh, f)
            if f in ("top", "bottom"):
                return CLEAR
            W, H = face.w, face.h
            t = (y + 0.5) / H  # 0 at the top
            half = (W / 2) * (t / 0.62 if t < 0.62 else (1 - t) / 0.38)  # a long upper point, a short lower one
            d = abs(x + 0.5 - W / 2)
            if d > half + 0.2:
                return CLEAR
            col = mix(HOT_C, BOLT_B, min(1.0, abs(t - 0.6) * 2.2))  # white-hot at the girdle, blue at the points
            if d > half - 1.0:
                col = mix(col, BOLT_V if f in ("left", "back") else "#ffffff", 0.5)  # the facet edges
            return col
        paint(w, sh, shard)
    w.tip = (0.0, shard_c[1] + 2.6, 0.0)

    # ---- the ring of storm-light orbiting the head, sparks riding it and bolts arcing to it
    RC = np.array((0.0, HCY + 1.0, -0.5))
    R = 7.2
    tilt_a, tilt_b = math.radians(28), math.radians(-22)
    u_ax = np.array((math.cos(tilt_a), 0.0, math.sin(tilt_a)))  # mostly across the head (x)
    v_ax = np.array((-math.sin(tilt_b) * 0.0, math.cos(tilt_b), math.sin(tilt_b)))  # mostly up, leaning
    v_ax = v_ax - u_ax * float(np.dot(u_ax, v_ax))
    v_ax /= np.linalg.norm(v_ax)

    def ring_pt(phi, r=R):
        a = math.radians(phi)
        return RC + r * (math.cos(a) * u_ax + math.sin(a) * v_ax)
    N = 22
    for i in range(N):
        a0, a1 = i * 360 / N, (i + 1) * 360 / N
        s = seg(w, ring_pt(a0), ring_pt(a1), 1, BOLT_B, glow=True, inflate=-0.32, extra=0.3)

        def ring_paint(f, p, q, x, y, i=i):
            if f in ("top", "bottom"):
                return BOLT_P
            if f in ("right", "front"):
                return BOLT_W if x in (1, 2) and _hash(y // 2, i) > 0.3 else BOLT_P
            return BOLT_B if x in (1, 2) else BOLT_V
        paint(w, s, ring_paint)
    for k, phi in enumerate((20, 140, 250)):  # sparks: little stars riding the ring
        c0 = ring_pt(phi)
        for rot in ((45, 45, 0), (0, 45, 45)):
            sp = cbox(w, tuple(c0), (1, 1, 1), HOT_C, inflate=0.0 if rot[0] else -0.1, glow=True, rotation=rot)
            paint(w, sp, lambda f, p, q, x, y: HOT_C if 0 < x < 3 and 0 < y < 3 else BOLT_P)
    # bolts arcing from the head's corners out to the ring
    rnd = random.Random(9)
    for k, (start, phi) in enumerate((((HX + 0.4, HY1, 2.5), 55), ((-HX - 0.4, HY0 + 0.6, -2.0), 215),
                                      ((HX + 0.4, HY0 + 0.4, -3.2), 330))):
        end = ring_pt(phi)
        pts = [np.array(start, float)]
        for j in (1, 2):
            t = j / 3
            mid = np.array(start) * (1 - t) + end * t
            mid = mid + np.array((rnd.uniform(-0.7, 0.7), rnd.uniform(-0.9, 0.9), rnd.uniform(-0.7, 0.7)))
            pts.append(mid)
        pts.append(end)
        for a, b in zip(pts, pts[1:]):
            s = seg(w, a, b, 1, BOLT_P, glow=True, inflate=-0.38, extra=0.15)
            paint(w, s, lambda f, p, q, x, y: BOLT_W if f in ("right", "front") else BOLT_B)

    # ---- the haft: dark metal, bound in gold, rune bands burning in it, leather where the hands hold it
    haft = vbox(w, (-0.75, -9.5, -0.75), (2, 25, 2), HAFT, inflate=-0.25)

    def haft_paint(f, p, q, x, y):
        if f not in SIDES:
            return HAFT_D
        col = [HAFT_L, HAFT, HAFT, HAFT_D, HAFT_D, HAFT, HAFT][min(6, x)]
        h = _hash(x, y // 4, SIDES.index(f))
        if h > 0.85:
            col = mix(col, HAFT_L, 0.3)
        return col
    paint(w, haft, haft_paint)

    # the socket under the head, and gold langets running down from it
    sock = vbox(w, (-1.5, HY0 - 1.8, -1.5), (3, 2, 3), GOLD, inflate=-0.05)
    paint(w, sock, lambda f, p, q, x, y: (lit(BOLT_B) if f in SIDES and y == 3 and x % 3 == 1
                                          else gold(f, x, y, getattr(sock, f).w, getattr(sock, f).h, 60)))
    for i, (dx, dz) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
        lg = vbox(w, (dx * 0.85 - 0.4, 8.8, dz * 0.85 - 0.4), (1, 5, 1), GOLD, inflate=-0.1)
        lg_h = lg.right.h

        def langet(f, p, q, x, y, lg=lg):
            face = getattr(lg, f)
            depth = 13.2 - p[1]  # from the socket down
            if depth > 3.2:  # a pointed end
                half = max(0.0, (4.3 - depth) * 1.6)
                if abs(x + 0.5 - face.w / 2) > half:
                    return CLEAR
            if f in SIDES and 1.0 < depth < 3.3 and x in (1, 2) and int(depth * 4) % 3 == 0:
                return lit(BOLT_P)
            return gold(f, x, y, face.w, face.h, 70 + i)
        paint(w, lg, langet)

    # rune bands: sleeves that are clear but for the runes, burning electric blue
    for i, (y0, n) in enumerate(((7.9, 5), (-9.2, 2))):
        sl = vbox(w, (-0.84, y0, -0.84), (2, n, 2), BOLT_B, inflate=-0.16, glow=True)

        def runes(f, p, q, x, y, i=i):
            if f not in SIDES:
                return CLEAR
            row = y - 1
            gy = row % 6
            if 0 <= row and gy < 5 and 2 <= x < 5 and rune_at(x - 2, gy, SIDES.index(f) * 2 + i * 3 + row // 6):
                return BOLT_P if (row // 6 + i) % 2 == 0 else BOLT_B
            return CLEAR
        paint(w, sl, runes)
    rb = vbox(w, (-0.84, 3.6, -0.84), (2, 4, 2), BOLT_B, inflate=-0.16, glow=True)

    def rb_paint(f, p, q, x, y):
        if f not in SIDES:
            return CLEAR
        if y in (0, 15):
            return BOLT_B
        gy = y - 2 if y < 8 else y - 9
        if 2 <= x < 5 and rune_at(x - 2, gy, SIDES.index(f) + 4 + (y >= 8)):
            return BOLT_P
        return CLEAR
    paint(w, rb, rb_paint)

    # gold rings binding the haft
    for k, y0 in enumerate((2.9, 7.5, 12.6, -6.45, -7.6)):
        rg = vbox(w, (-0.95, y0, -0.95), (2, 1, 2), GOLD, inflate=-0.05)

        def ring_band(f, p, q, x, y, rg=rg, k=k):
            face = getattr(rg, f)
            if f in SIDES and 0 < y < face.h - 1 and x % 3 == 1:
                return GOLD_D
            return gold(f, x, y, face.w, face.h, 80 + k)
        paint(w, rg, ring_band)

    # the grip: dark leather wound crosswise, bound with gold wire
    grip = vbox(w, (-0.85, -6.3, -0.85), (2, 9, 2), LEATHER, inflate=-0.15)

    def wrap(f, p, q, x, y):
        if f not in SIDES:
            return LEATHER_D
        d = (x + y) % 6
        col = LEATHER_L if d == 0 else LEATHER if d < 4 else LEATHER_D
        if (y % 12) in (0, 1) and _hash(x, y // 12) >= 0:
            col = GOLD if y % 12 == 0 else GOLD_D
        if x == 0:
            col = shade(col, 1.15)
        return col
    paint(w, grip, wrap)

    # ---- the pommel: a counterweight of star-iron banded in gold, gold claws below it closed round a storm gem
    PY = -10.3
    pw = cbox(w, (0, PY, 0), (3, 2, 3), IRON, inflate=0.0)
    paint(w, pw, lambda f, p, q, x, y: (gold(f, x, y, 12, 8, 90) if f in ("top", "bottom") or y < 1 or y > 6
                                        else star_iron(f, p, x, y, 12, 8, rim=False)))
    pw2 = cbox(w, (0, PY, 0), (3, 2, 3), IRON, inflate=-0.05, rotation=(0, 45, 0))
    paint(w, pw2, lambda f, p, q, x, y: (GOLD_L if y == 0 else GOLD_D if y == 7 else GOLD if f in ("top", "bottom")
                                         else lit(BOLT_B) if y in (3, 4) and x in (5, 6) else
                                         star_iron(f, p, x, y, 12, 8, rim=False)))
    OC = (0, PY - 2.2, 0)
    for k, (rot, inf) in enumerate((((0, 0, 0), 0.1), ((0, 45, 0), -0.1), ((45, 0, 0), -0.1))):
        o = cbox(w, OC, (2, 2, 2), BOLT_B, inflate=inf, glow=True, rotation=rot if any(rot) else None)

        def storm(f, p, q, x, y, k=k):
            r = math.hypot(x - 3.5, y - 3.5)
            if f == "top":
                return mix(HOT_C, BOLT_P, r / 5)
            if f == "bottom":
                return BOLT_V
            col = HOT_C if r < 1.6 else BOLT_P if r < 2.8 else BOLT_B if y < 6 else BOLT_V
            if _hash(x, y, k, 13) > 0.85 and r >= 1.6:
                col = BOLT_W  # a spark in the gem
            return col
        paint(w, o, storm)
    for sx, sz in ((-1, 0), (1, 0), (0, -1), (0, 1)):  # gold claws cupping the gem
        limb(w, (sx * 1.0, PY - 0.9, sz * 1.0), [(sx * 0.6, -1, sz * 0.6), (sx * 0.1, -1, sz * 0.1), (sx * -0.7, -1, sz * -0.7)],
             1, 1, -0.2, 0.32, 0.12, lambda f, u, x, y: GOLD_L if f in ("right", "front", "top") else GOLD_D,
             overlap=0.12, point=False)
    limb(w, (0, PY - 3.3, 0), [(0, -1, 0)], 1, 1, -0.1, 0.35, 0.05,
         lambda f, u, x, y: lit(BOLT_P) if u > 0.6 else GOLD_L if f in ("right", "front") else GOLD_D, overlap=0.05)
    return w


# ------------------------------------------------------------------ icon
def genesis_hammer_icon():
    """The hammer in the inventory: a long dark haft bound in gold and leather rising to the upper right, the
    great head of star-iron across its end with a white-hot heart set in gold and cracks of lightning, two gold
    bands, the broad striking face at the lower right, the hooked claw at the upper left, a star-shard on top
    and a ring of storm-light round it."""
    s = Sprite()
    s.shaft(1, 14, 8, HAFT_L, HAFT_D)
    for i, a, b in ((1, LEATHER_L, LEATHER_D), (2, GOLD_L, GOLD_D), (3, LEATHER_L, LEATHER_D), (4, LEATHER_L, LEATHER_D),
                    (6, BOLT_P, BOLT_V), (7, GOLD_L, GOLD_D)):
        s.px(1 + i, 14 - i, a).px(2 + i, 14 - i, b)
    s.px(0, 15, BOLT_P).px(1, 15, GOLD_D).px(0, 14, GOLD).px(1, 14, GOLD_L)  # the storm-gem pommel
    # the head, in diagonal coordinates: u = x - y runs up the haft, v = x + y across it (claw .. face)
    U0, V0 = 5, 15
    for y in range(16):
        for x in range(16):
            u, v = x - y, x + y
            col = None
            if abs(u - U0) <= 2 and 9 <= v <= 20:  # the block of star-iron
                col = {7: IRON_L, 6: IRON_M, 3: IRON_D}.get(u, IRON)
                d = abs(u - U0) + abs(v - V0)
                if d == 0:
                    col = HOT_C
                elif d == 2:
                    col = BOLT_B
                if v in (11, 19):  # the bands of creation
                    col = GOLD_L if u >= 6 else GOLD if u >= 4 else GOLD_D
            elif v in (21, 22) and 2 <= u <= 8:  # the broad striking face
                col = (GOLD_L if u >= 7 else GOLD if u >= 4 else GOLD_D) if v == 21 else (IRON_L if u >= 5 else IRON_M)
            elif v == 8 and 3 <= u <= 7:
                col = GOLD if u >= 5 else GOLD_D
            elif 3 <= v <= 7:  # the claw, hooking back towards the haft
                lo, hi = {7: (3, 6), 6: (2, 5), 5: (1, 4), 4: (0, 2), 3: (-1, 0)}[v]
                if lo <= u <= hi:
                    col = BOLT_P if v <= 3 else BOLT_B if u == hi and v <= 5 else IRON_M if u == hi else IRON_D
            if col is not None:
                s.px(x, y, col)
    for x, y in ((12, 7), (8, 3)):  # lightning cracking out from the heart
        s.px(x, y, BOLT_P)
    s.px(11, 3, GOLD_L).px(12, 4, GOLD).px(12, 3, HOT_C).px(13, 2, BOLT_P)  # the star-shard in its crown
    for x, y in ((14, 1), (15, 5), (6, 0)):  # sparks of storm-light
        s.px(x, y, BOLT_B)
    return s.outline(0.32).img


WEAPONS = {"genesis_hammer": genesis_hammer}
ICONS = {"genesis_hammer": genesis_hammer_icon}
