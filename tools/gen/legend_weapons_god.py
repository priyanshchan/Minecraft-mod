"""Two god-tier legendary arms (v11.4), modelled finely (4 texels per model unit) and painted texel by texel.

* Thanatos, Scythe of the Reaper King (polearm, dark): a shaft of black bone-ebony bound in silver and glowing
  runes, vertebrae climbing to a crowned skull with burning eye sockets, and a vast crescent blade of dark steel
  whose inner edge is alight with violet and soul-green fire; a soul lantern swings on a chain beneath it.
* Gauntlets of the Dragon Emperor (fist, fire): a crimson-and-gold dragon-scale gauntlet - overlapping scale
  lames down the cuff with molten seams between them, horns swept back along the wrist, articulated finger
  plates ending in black claws and a snarling dragon's head on the knuckles with ember eyes and a burning maw.

Both are ordinary weapons3d.Weapon builders: WEAPONS maps each key to a function returning an unfinished Weapon,
ICONS each key to a function returning its 16x16 inventory sprite.

Painting works in the weapon's own frame: `_paint` hands every texel of a box's faces to a function together
with the point of the weapon it covers (after the box's rotation), so patterns run on unbroken across the many
boxes a curved part is built from, and shapes are cut out of a box by leaving texels clear (the attachable's
material cuts clear texels out).
"""
from __future__ import annotations

import math

import numpy as np

from modelkit import rgba, shade, mix
from weapons3d import Weapon, GRIP
from icons import Sprite, sprite16

CLEAR = (0, 0, 0, 0)
RES = 4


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


def _paint(c, fn, faces=None):
    """Calls fn(face, p, q, x, y) for every texel of the box's faces: p is the point it covers in the weapon's
    frame (rotation applied), q the same point before the box's rotation, (x, y) the texel in the face. A colour
    returned is painted (CLEAR cuts the texel out); None leaves it."""
    k = c.res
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
        # the face's texels stretch over the inflated box
        su = sum(abs(ua[i]) * size[i] for i in range(3)) / f.w
        sv = sum(abs(va[i]) * size[i] for i in range(3)) / f.h
        for y in range(f.h):
            for x in range(f.w):
                q = tuple(base[i] + ua[i] * (x + 0.5) * su + va[i] * (y + 0.5) * sv for i in range(3))
                p = q if m is None else tuple(m @ (np.array(q) - piv) + piv)
                col = fn(name, p, q, x, y)
                if col is not None:
                    f.px(x, y, col)


def vbox(w, lo, size, color, inflate=0.0, glow=False, rotation=None, pivot=None, noise=0):
    """A box placed by its visible low corner (inflate already applied), sizes whole numbers."""
    x, y, z = (lo[i] + inflate for i in range(3))
    return w.box(x, y, z, size[0], size[1], size[2], color, glow=glow, inflate=inflate, noise=noise,
                 rotation=rotation, pivot=pivot)


def limb(w, start, rots, seg, n_sec, inflate, r0, r1, colour, glow=False, overlap=0.12, point=True):
    """A tapering horn, claw or spike: square-sectioned boxes chained end to end, each turned by its own rotation
    (the box runs up its local +Y from its pivot), their sides cut down from radius r0 at the root to r1 at the
    end. colour(face, u, x, y) paints a texel, u running 0..1 from root to end. Returns the end point."""
    p = np.array(start, float)
    vis = seg + 2 * inflate
    step = vis - overlap
    total = step * len(rots) + overlap
    half = (n_sec + 2 * inflate) / 2
    last = len(rots) - 1
    for k, rot in enumerate(rots):
        piv = tuple(float(v) for v in p)
        c = vbox(w, (p[0] - half, p[1] - overlap, p[2] - half), (n_sec, seg, n_sec), "#808080", inflate=inflate,
                 glow=glow, rotation=tuple(rot), pivot=piv)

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
        _paint(c, fn)
        p = p + _rot_matrix(*rot) @ np.array((0.0, step, 0.0))
    return p


def _ramp(stops, t):
    """Colour along a list of (position, colour) stops."""
    t = max(stops[0][0], min(stops[-1][0], t))
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            return mix(c0, c1, 0 if t1 == t0 else (t - t0) / (t1 - t0))
    return rgba(stops[-1][1])


class Spine:
    """A polyline in the y-z plane (the back of a curved blade) and coordinates measured from it: s along it,
    t away from it towards the inner side."""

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
                nrm = np.array((u[1], -u[0]))  # towards the inner side
                best = (dist, self.s0[i] + cl, float(np.dot(p - a, nrm)))
        return best[1], best[2]


# ------------------------------------------------------------------ Thanatos
EBONY, EBONY_L, EBONY_M, EBONY_D = "#1d1824", "#463a58", "#2c2438", "#0b090f"
BONE, BONE_L, BONE_M, BONE_D, BONE_DD = "#d6ceb2", "#f3efe0", "#b5ac8e", "#857c62", "#4e4736"
SILVER, SILVER_L, SILVER_D, SILVER_DD = "#bcc4d0", "#f4f7fb", "#7a8494", "#454c58"
STEEL, STEEL_L, STEEL_M, STEEL_D = "#2e2a3a", "#6a6482", "#423c54", "#15131b"
SOUL, SOUL_L, SOUL_W = "#8dff5a", "#d6ffb8", "#f4fff0"
VIOLET, VIOLET_L, VIOLET_D = "#a24bff", "#d4a8ff", "#5a1f9c"

RUNES = [  # 3x5 glyphs
    ["X.X", ".X.", "X.X", "..X", "..X"],
    ["XXX", "X..", "XX.", "X..", "X.."],
    [".X.", "XXX", ".X.", ".X.", "X.X"],
    ["X..", "XX.", "X.X", "XX.", "X.."],
    ["XXX", ".X.", ".X.", "XXX", "X.X"],
    ["X.X", "XXX", "X.X", ".X.", ".X."],
]


def _shaft_wood(face, x, y, seed=0):
    """Black bone-ebony: lit along one edge, grain streaks, a faint node every four units."""
    col = [EBONY_M, EBONY, EBONY, EBONY_D][min(3, x)]
    h = _hash(x, y // 3, seed, len(face))
    if h > 0.8:
        col = mix(col, EBONY_L, 0.35)
    elif h < 0.15:
        col = mix(col, EBONY_D, 0.5)
    if y % 16 == 0:
        col = mix(col, "#5a4a70", 0.5)
    elif y % 16 == 1:
        col = mix(col, EBONY_D, 0.6)
    return col


def _silver_ring(c, engrave=True):
    def fn(face, p, q, x, y):
        if face in ("top", "bottom"):
            return SILVER_L if face == "top" else SILVER_DD
        f = getattr(c, face)
        col = SILVER
        if y == 0:
            col = SILVER_L
        elif y == f.h - 1:
            col = SILVER_D
        if engrave and 0 < y < f.h - 1 and (x % 3 == 1):
            col = SILVER_DD
        if x == 0:
            col = shade(col, 1.08)
        return col
    _paint(c, fn)


def _bone_col(f, u, x, y):
    col = _ramp([(0, BONE), (0.7, BONE_M), (1, BONE_D)], u)
    if f == "top":
        return shade(col, 1.12)
    if f in ("left", "back", "bottom"):
        return shade(col, 0.85)
    return col


def _silver_col(f, u, x, y):
    if f in ("right", "front", "top"):
        return SILVER_L if x == 1 else SILVER
    return SILVER_D


def thanatos_scythe():
    """Thanatos, Scythe of the Reaper King (god-tier)."""
    w = Weapon("thanatos_scythe", "polearm", res=RES)

    # ---- the shaft: black bone-ebony, y -12 .. 19.5
    shaft = vbox(w, (-0.6, -12.2, -0.6), (1, 32, 1), EBONY, inflate=0.1)
    _paint(shaft, lambda f, p, q, x, y: _shaft_wood(f, x, y) if f in SIDES else EBONY_D)

    # the grip: crossed straps of dark leather stitched in violet, y -5 .. 3
    grip = vbox(w, (-0.72, -5.0, -0.72), (1, 8, 1), "#2a2030", inflate=0.22)

    def wrap(f, p, q, x, y):
        if f not in SIDES:
            return "#1a141f"
        d = (x + y) % 6
        col = "#3a2c44" if d < 3 else "#2a1f33"
        if d == 0:
            col = "#130e17"
        if d == 3:
            col = "#4e3c5c"
        if d == 1 and y % 4 == 0:
            col = VIOLET_D
        return col
    _paint(grip, wrap)

    # silver bands
    for y0 in (-12.0, -8.6, -5.35, 2.9, 7.75, 12.6):
        _silver_ring(vbox(w, (-0.8, y0, -0.8), (2, 1, 2), SILVER, inflate=-0.2))

    # glowing runes bound round the shaft between the bands (a sleeve that is clear but for the runes)
    for i, (y0, y1) in enumerate(((3.5, 7.75), (8.35, 12.6))):
        sl = vbox(w, (-0.66, y0, -0.66), (1, int(round(y1 - y0 + 0.24)), 1), VIOLET, inflate=0.16, glow=True)

        def runes(f, p, q, x, y, i=i):
            if f not in SIDES:
                return CLEAR
            row = y - 2
            glyph = RUNES[(SIDES.index(f) * 2 + i * 3 + row // 8) % len(RUNES)]
            gy = row % 8
            if 0 <= row and gy < 5 and 0 < x < 4 and glyph[gy][x - 1] == "X":
                return VIOLET_L if (row // 8 + i) % 2 == 0 else mix(SOUL, VIOLET_L, 0.25)
            return CLEAR
        _paint(sl, runes)

    # ---- vertebrae climbing to the head, soul-light between them
    core = vbox(w, (-0.72, 12.9, -0.72), (1, 7, 1), SOUL, inflate=0.22, glow=True)

    def soulcore(f, p, q, x, y):
        if f not in SIDES:
            return CLEAR
        t = 0.5 + 0.5 * math.sin(p[1] * 3.1)
        return _ramp([(0, VIOLET_D), (0.5, VIOLET), (1, SOUL)], t * 0.8 + 0.2 * _hash(x, y))
    _paint(core, soulcore)
    for i, y0 in enumerate((13.2, 14.75, 16.3, 17.85)):
        cen = vbox(w, (-0.95, y0, -0.95), (2, 1, 2), BONE, inflate=-0.05)

        def centrum(f, p, q, x, y):
            if f in SIDES:
                col = BONE_L if y < 1 else BONE_D if y >= 3 else BONE
                if x in (0, 7):
                    col = shade(col, 0.88)
                return col
            return BONE_L if f == "top" and 1 < x < 6 and 1 < y < 6 else BONE_M
        _paint(cen, centrum)
        # the spinous process slanting back and down, the transverse ones out to the sides
        limb(w, (0, y0 + 0.45, 0.55), [(-112, 0, 0), (-128, 0, 0)], 1, 1, -0.12, 0.38, 0.08, _bone_col)
        for sx in (-1, 1):
            limb(w, (0.75 * sx, y0 + 0.45, 0), [(0, 0, 100 * sx)], 1, 1, -0.18, 0.3, 0.12, _bone_col, point=False)

    # ---- the crowned skull at the head: a two-faced death's head looking out from both flats of the blade
    skull = vbox(w, (-1.55, 19.4, -1.55), (3, 3, 3), BONE, inflate=0.05)
    FACE = [  # 12 x 12, across z, down y
        "LLLLLLLLLLLL",
        "LBBBBBBBBBBL",
        "BBBBBkBBBBBB",
        "BBMMMBkMMMBB",
        "BMddddBddddM",
        "MdDDDDbDDDDd",
        "MdDDDDbDDDDd",
        "MdDDDDBDDDDd",
        "BMddddBddddM",
        "BBMMMbnbMMMB",
        "BBBBMnnnMBBB",
        "MBTTTTTTTTBM",
    ]
    pal = {"L": BONE_L, "B": BONE, "M": BONE_M, "d": BONE_D, "D": "#1a1420", "b": BONE_DD, "n": "#241c22",
           "k": BONE_D, "T": "#f8f6ea"}

    def skull_paint(f, p, q, x, y):
        if f in SIDES_X:
            return pal[FACE[y][x if f == "left" else 11 - x]]
        if f == "top":
            return BONE_L if _hash(x, y, 7) > 0.3 else BONE
        if f == "bottom":
            return BONE_D
        col = BONE if 2 < x < 9 else BONE_M  # the temples, rounded
        if y < 1:
            col = BONE_L
        if y > 9:
            col = BONE_M
        return col
    _paint(skull, skull_paint)
    jaw = vbox(w, (-1.35, 18.55, -1.2), (3, 1, 2), BONE, inflate=-0.1)
    JAW = ["TbTbTbTb", "TTTTTTTT", "MBBBBBBM", "dMMMMMMd"]

    def jaw_paint(f, p, q, x, y):
        if f in SIDES_X:
            return {"T": "#f8f6ea", "b": "#241c22", "M": BONE_M, "B": BONE, "d": BONE_D}[JAW[y][x]]
        return BONE_M if f != "top" else BONE
    _paint(jaw, jaw_paint)
    # the burning eyes: small green flames deep in the black sockets, seen from both sides
    for zc in (-0.62, 0.62):
        eye = vbox(w, (-1.58, 20.4, zc - 0.5), (3, 1, 1), SOUL, inflate=0.08, glow=True)
        EYE = ["..v.", ".gWg", ".WWg", "..g."]

        def eye_paint(f, p, q, x, y):
            if f not in SIDES_X:
                return CLEAR
            ch = EYE[y][x if (f == "left") == (zc > 0) else 3 - x]
            return {"v": VIOLET, "g": SOUL, "W": SOUL_W}.get(ch, CLEAR)
        _paint(eye, eye_paint)
    # the crown of the Reaper King: a silver circlet with three points, soul gems on its brow
    crown = vbox(w, (-1.68, 22.0, -1.68), (3, 1, 3), SILVER, inflate=0.13)

    def crown_paint(f, p, q, x, y):
        if f == "top":
            return CLEAR if (2 < x < 9 and 2 < y < 9) else SILVER_L
        if f == "bottom":
            return SILVER_DD
        col = SILVER if y not in (0, 3) else (SILVER_L if y == 0 else SILVER_D)
        if y in (1, 2) and x % 4 == 2:
            col = "#2a2030"
        return col
    _paint(crown, crown_paint)
    for zc, ln, sec in ((-1.1, 1, 1), (1.1, 1, 1), (0.0, 2, 2)):
        r0 = 0.42 if sec == 1 else 0.78
        limb(w, (0, 22.9, zc), [(0, 0, 0)], ln + 1, sec, -0.1, r0, 0.04, _silver_col, overlap=0.0)
    for sx in (-1, 1):
        g = vbox(w, (-1.84 if sx < 0 else 1.29, 22.12, -0.28), (1, 1, 1), SOUL, inflate=-0.22, glow=True)
        _paint(g, lambda f, p, q, x, y: SOUL_W if (x, y) == (1, 0) else SOUL if (x + y) % 2 else VIOLET)

    # ---- the back horn: bone curling back and up behind the head
    limb(w, (0, 20.9, 1.2), [(-78, 0, 0), (-62, 0, 0), (-40, 0, 0), (-18, 0, 0), (0, 0, 0)], 1, 1, 0.0, 0.48, 0.05,
         _bone_col, overlap=0.15)

    # ---- the blade: a crescent of dark steel built from turned segments along its curving back
    STEP, N = 1.5, 11
    p0 = np.array((22.35, -0.4))  # (y, z) where the back of the blade leaves the skull
    angles = [-17 + 108 * ((i + 0.5) / N) ** 1.7 for i in range(N)]
    pts = [p0]
    for a in angles:
        r = math.radians(a)
        pts.append(pts[-1] + STEP * np.array((-math.sin(r), -math.cos(r))))
    spine = Spine(pts)
    S = spine.length
    W0 = 4.5

    def width(s):
        u = max(0.0, s) / S
        if u >= 1:
            return 0.0
        return W0 * (1 - u ** 2.2) ** 0.9 * (1 - 0.12 * u)

    def lick(s):
        """Tongues of soul-fire along the edge."""
        u = s / S
        v = max(0.0, math.sin(s * 3.4 + 0.6)) ** 1.5 * (0.55 + 0.3 * math.sin(s * 1.3))
        return v * (1 - u ** 1.4) * 1.15

    def rune_at(s, t, wd):
        """A line of runes along the middle of the blade."""
        t0 = wd * 0.4 - 0.62
        if not (1.4 < s < 10.2) or wd < 1.8:
            return False
        k = int((s - 1.4) // 2.2)
        gs = (s - 1.4) - k * 2.2
        gx, gy = int(gs / 0.25), int((t - t0) / 0.25)
        if 0 <= gx < 3 and 0 <= gy < 5:
            return RUNES[(k * 2 + 1) % len(RUNES)][gy][gx] == "X"
        return False

    for i in range(N):
        P = pts[i]
        hmax = max(width(spine.s0[i] + STEP * j / 4) for j in range(5)) + 0.5
        nh = max(1, int(math.ceil(hmax + 0.5)))
        off = 0.012 if i % 2 else -0.012
        rot = (angles[i], 0, 0)
        piv = (0, P[0], P[1])
        steel = vbox(w, (-0.25 + off, P[0] - (nh - 0.5), P[1] - STEP), (1, nh, 2), STEEL, inflate=-0.25,
                     rotation=rot, pivot=piv)

        def steel_paint(f, p, q, x, y, i=i):
            s, t = spine.st(p[1], p[2])
            wd = width(s)
            if f in ("bottom", "front", "back"):
                return CLEAR
            if t > wd + 0.02 or s > S:
                return CLEAR
            if f == "top":
                return STEEL_M
            e = wd - t  # in from the cutting edge
            ripple = math.sin(s * 2.6 + t * 1.7 + math.sin(t * 3.0 + s * 0.8) * 1.4)
            col = mix(STEEL, STEEL_M, 0.5 + 0.5 * ripple)
            if e < 1.1:  # the honed bevel, lit violet by the fire on the edge
                col = mix(col, mix(STEEL_L, VIOLET_D, 0.45), (1.1 - e) / 1.1 * 0.9)
            if t < 0.9:
                col = mix(col, STEEL_D, 0.5 * (1 - t / 0.9))
            if abs(t - (wd * 0.4 - 0.62 + 0.62)) < 0.85 and 1.2 < s < 10.4 and wd >= 1.8:
                col = mix(col, STEEL_D, 0.6)  # the fuller the runes burn in
            if _hash(x, y, i, len(f)) > 0.94:
                col = shade(col, 1.2)
            return col
        _paint(steel, steel_paint)

        # the silver back of the blade
        ridge = vbox(w, (-0.36 - off, P[0] - 0.55, P[1] - STEP - 0.08), (1, 1, 2), SILVER, inflate=-0.14,
                     rotation=rot, pivot=piv)

        def ridge_paint(f, p, q, x, y):
            s, t = spine.st(p[1], p[2])
            wd = width(s)
            if s > S - 0.05 or (t > max(0.1, wd * 0.5) and f != "top"):
                return CLEAR
            if f == "top":
                return SILVER_L if x in (1, 2) else SILVER
            if f == "bottom":
                return SILVER_DD
            if f in ("front", "back"):
                return SILVER_D
            col = SILVER if y > 0 else SILVER_L
            if y == 2:
                col = SILVER_D
            if int(s * 4) % 5 == 0 and y == 1:
                col = SILVER_DD  # notches of engraving
            return col
        _paint(ridge, ridge_paint)

        # the soul-fire along the inner edge, and the runes: a glowing skin, clear elsewhere
        gh = max(1, int(math.ceil(hmax + 1.3 + 0.4)))
        fire = vbox(w, (-0.3 + off, P[0] - (gh - 0.4), P[1] - STEP - 0.03), (1, gh, 2), SOUL, inflate=-0.2,
                    glow=True, rotation=rot, pivot=piv)

        def fire_paint(f, p, q, x, y):
            if f not in SIDES_X:
                return CLEAR
            s, t = spine.st(p[1], p[2])
            if s > S + 0.05:
                return CLEAR
            wd = width(s)
            e = t - wd  # + beyond the edge
            if rune_at(s, t, wd):
                return VIOLET_L
            if -0.3 <= e <= 0.02:
                return SOUL_W if e > -0.14 else SOUL_L
            if -0.8 <= e < -0.3 and math.sin(s * 4.2 + e * 5.0) > 0.35 + (-0.3 - e) * 1.2:
                return mix(VIOLET, VIOLET_L, 0.3)  # streaks of fire flowing along the edge
            lk = lick(s)
            if 0.02 < e <= lk:
                return _ramp([(0, SOUL), (0.5, mix(SOUL, VIOLET, 0.6)), (1, VIOLET)], e / max(0.01, lk))
            return CLEAR
        _paint(fire, fire_paint)
    w.tip = (0.0, round(float(pts[-1][0]), 3), round(float(pts[-1][1]), 3))

    # ---- the soul lantern on its chain, hanging from the heel of the blade
    lz = -2.35
    for j in range(5):
        y0 = 18.55 - j * 0.55
        link = vbox(w, (-0.3, y0, lz - 0.3), (1, 1, 1), SILVER, inflate=-0.2,
                    rotation=(0, 0 if j % 2 == 0 else 90, 0), pivot=(0, y0, lz))

        def link_paint(f, p, q, x, y):
            if f in SIDES_X:
                return CLEAR if (x in (1, 2) and y in (1, 2)) else (SILVER_L if y == 0 else SILVER)
            return CLEAR if f in ("front", "back") and x in (1, 2) and y in (1, 2) else SILVER_D
        _paint(link, link_paint)
    ly = 13.2  # bottom of the lantern
    roof = vbox(w, (-0.85, ly + 2.25, lz - 0.85), (2, 1, 2), SILVER, inflate=-0.15)

    def roof_paint(f, p, q, x, y):
        if f == "top":
            return SILVER_L if (2 < x < 5 and 2 < y < 5) else SILVER
        if f == "bottom":
            return SILVER_DD
        half = 0.85 - 0.5 * (q[1] - (ly + 2.25)) / 0.7
        u = abs(q[0]) if f in ("front", "back") else abs(q[2] - lz)
        if u > half + 0.02:
            return CLEAR
        return SILVER_L if y == 0 else SILVER if f in ("right", "front") else SILVER_D
    _paint(roof, roof_paint)
    limb(w, (0, ly + 2.9, lz), [(0, 0, 0)], 1, 1, -0.25, 0.25, 0.05, _silver_col, overlap=0.0)
    base = vbox(w, (-0.8, ly, lz - 0.8), (2, 1, 2), SILVER, inflate=-0.2)
    _silver_ring(base, engrave=False)
    soul = vbox(w, (-0.62, ly + 0.55, lz - 0.62), (2, 2, 2), SOUL, inflate=-0.19, glow=True)

    def lantern_glass(f, p, q, x, y):
        if f in ("top", "bottom"):
            return VIOLET_D
        if x in (0, 7):
            return "#1a1420"  # the cage's corner bars, dark against the light
        if x in (3, 4):
            return "#2a2030"
        cx = abs(x - 3.5) / 3.5
        hgt = 1 - y / 6.5
        flame_r = 0.95 - 0.75 * hgt
        if cx < flame_r * 0.5:
            return SOUL_W
        if cx < flame_r:
            return SOUL
        return mix(VIOLET_D, VIOLET, 0.3 + 0.5 * (1 - hgt))
    _paint(soul, lantern_glass)
    limb(w, (0, ly + 0.1, lz), [(180, 0, 0)], 1, 1, -0.2, 0.3, 0.04, _silver_col, overlap=0.0)

    # ---- the butt: a silver ferrule and a spike with four barbs
    fer = vbox(w, (-0.85, -13.3, -0.85), (2, 2, 2), SILVER, inflate=-0.15)
    _silver_ring(fer)
    limb(w, (0, -13.1, 0), [(180, 45, 0)], 4, 1, 0.08, 0.58, 0.03, _silver_col, overlap=0.0)
    for rx, rz in ((150, 0), (-150, 0), (0, 150), (0, -150)):
        limb(w, (0, -12.9, 0), [(rx, 0, rz)], 2, 1, -0.2, 0.3, 0.03, _silver_col, overlap=0.0)
    return w


# ------------------------------------------------------------------ the Dragon Emperor's gauntlets
CRIMSON, CRIMSON_L, CRIMSON_M, CRIMSON_D, CRIMSON_DD = "#b8182a", "#e04452", "#931222", "#5e0a14", "#2e0408"
GOLD, GOLD_L, GOLD_D, GOLD_DD = "#d9a92b", "#fbe08a", "#96701a", "#5a420c"
EMBER, EMBER_L, EMBER_W, EMBER_D = "#ff7a1a", "#ffc04a", "#fff2b0", "#c2300c"
CLAW, CLAW_L = "#17121a", "#5a5068"
IVORY = "#f1e6c4"

def _scales(x, y, ox=0, oy=0):
    """Overlapping dragon scales pointing down like roof tiles: each row half a scale over from the last, each
    scale lying over the tops of the row below; rimmed dark, lit at the top left, a keel down the middle."""
    X, Y = x + ox + 0.5, y + oy + 0.5
    r0 = int(Y // 4)
    for r in (r0 - 1, r0):
        off = 3 * (r % 2)
        c = round((X - off - 3) / 6) * 6 + off + 3
        for cc in (c - 6, c, c + 6):
            dx, dy = (X - cc) / 3.4, (Y - r * 4) / 5.2
            d = dx * dx + dy * dy
            if dy >= 0 and d <= 1:
                rim = 1 - math.sqrt(d)
                if rim < 0.13:
                    return CRIMSON_DD
                if rim < 0.26:
                    return CRIMSON_D if dx > -0.2 else CRIMSON_M
                if abs(dx) < 0.15:
                    return CRIMSON_L if dy < 0.6 else CRIMSON
                if dx < -0.2 and dy < 0.55:
                    return mix(CRIMSON, CRIMSON_L, 0.6)
                return CRIMSON if dx < 0.3 else CRIMSON_M
    return CRIMSON_DD


def _horn_col(f, u, x, y):
    col = _ramp([(0, "#3a1a14"), (0.35, GOLD_D), (0.75, GOLD), (1, IVORY)], u)
    if f in ("right", "front", "top"):
        return shade(col, 1.12)
    if f in ("left", "back"):
        return shade(col, 0.85)
    return col


def _claw_col(f, u, x, y):
    col = _ramp([(0, CLAW), (0.7, "#2a2230"), (1, "#9a90a8")], u)
    if f in ("right", "front") and x == 1:
        return mix(col, CLAW_L, 0.7)
    return col


def _fang_col(f, u, x, y):
    return _ramp([(0, "#e8e0c8"), (1, "#ffffff")], u) if f in ("right", "front") else "#c8c0a8"


def dragon_emperor_gauntlets():
    """Gauntlets of the Dragon Emperor (god-tier). In the fist frame the arm runs x -2..2, z -2..2, y -1.5 up;
    the fist's end is at the bottom, the knuckles towards -Z, the back of the hand towards -X."""
    w = Weapon("dragon_emperor_gauntlets", "fist", res=RES)

    # ---- the molten core: seen glowing in the seams between the plates
    core = vbox(w, (-2.42, -2.95, -2.42), (4, 6, 4), EMBER, inflate=0.42, glow=True)

    def lava(f, p, q, x, y):
        v = math.sin(p[1] * 2.7 + p[0] * 1.3 + p[2] * 1.1) + 0.6 * math.sin(p[1] * 5.1 - p[0] * 2.3 + p[2] * 3.7)
        if f in ("top", "bottom"):
            return CLEAR
        return _ramp([(-1.6, EMBER_D), (-0.2, EMBER), (0.8, EMBER_L), (1.6, EMBER_W)], v)
    _paint(core, lava)

    # ---- the hand: a shell of scale over the back of the hand and the knuckles
    hand = vbox(w, (-2.55, -3.05, -2.55), (4, 3, 4), CRIMSON, inflate=0.55)

    def hand_paint(f, p, q, x, y):
        fc = getattr(hand, f)
        if f == "bottom":  # the fist's face
            return CRIMSON_D if (x + y) % 2 else CRIMSON_DD
        if f == "top":
            return CLEAR
        if y >= fc.h - 2:
            return GOLD_L if y == fc.h - 2 else GOLD_D
        if y == 0:
            return GOLD
        return _scales(x, y - 1)
    _paint(hand, hand_paint)
    # a gold boss holding an ember dragon's-eye on either side of the hand
    for sx in (-1, 1):
        boss = vbox(w, (-2.85 if sx < 0 else 2.25, -2.3, -0.9), (1, 2, 2), GOLD, inflate=-0.2)

        def boss_paint(f, p, q, x, y):
            if f in SIDES_X:
                cx, cy = x - 3.5, y - 3.5
                r = math.hypot(cx, cy)
                if r > 3.7:
                    return CLEAR
                if r > 2.7:
                    return GOLD_L if cx + cy < -1 else GOLD if cx + cy < 2 else GOLD_D
                return GOLD_DD
            if f == "top":
                return GOLD_L
            return GOLD_D
        _paint(boss, boss_paint)
        gem = vbox(w, (-3.0 if sx < 0 else 2.55, -1.8, -0.5), (1, 1, 1), EMBER, inflate=-0.05, glow=True)
        DEYE = [".LE.", "LWdE", "EWdE", ".EE."]

        def gem_paint(f, p, q, x, y):
            if f in SIDES_X:
                ch = DEYE[y][x]
                return {"L": EMBER_L, "E": EMBER, "W": EMBER_W, "d": "#3a0a04"}.get(ch, CLEAR)
            return CLEAR
        _paint(gem, gem_paint)

    # ---- the cuff: two lames of scale flaring towards the elbow, molten light between them, a gold rim
    for k in range(2):
        wd = 5.3 + 0.25 * k
        i = (wd - 6) / 2
        y0 = 0.15 + 1.75 * k
        lame = vbox(w, (-wd / 2, y0, -wd / 2), (6, 2, 6), CRIMSON, inflate=i)

        def lame_paint(f, p, q, x, y, k=k, lame=lame):
            fc = getattr(lame, f)
            if f == "top":
                return GOLD_D if (x in (0, fc.w - 1) or y in (0, fc.h - 1)) else CLEAR
            if f == "bottom":
                return CRIMSON_DD
            if y == fc.h - 1:
                return CLEAR if x % 6 in (0, 5) else GOLD  # a scalloped lower edge: the molten seam shows
            if y == fc.h - 2:
                return GOLD_D if x % 6 in (0, 5) else GOLD_L
            return _scales(x, y, ox=k * 3, oy=1)
        _paint(lame, lame_paint)
    rim = vbox(w, (-2.95, 3.55, -2.95), (6, 1, 6), GOLD, inflate=-0.05)

    def rim_paint(f, p, q, x, y):
        if f == "top":
            return CLEAR if 2 < x < 21 and 2 < y < 21 else GOLD
        if f == "bottom":
            return GOLD_DD
        if y < 2 and abs((x % 6) - 2.5) > (y + 1) * 1.1:
            return CLEAR  # a row of small points along the flared top of the cuff
        return GOLD_L if y == 1 else GOLD if y < 3 else GOLD_D
    _paint(rim, rim_paint)

    # ---- horns swept back along the wrist, on the back of the hand and behind
    for y, sz, rots in ((-1.3, 0.42, [(0, 0, -74), (0, 0, -55), (0, 0, -36), (0, 0, -18)]),
                        (0.8, 0.4, [(0, 0, -66), (0, 0, -46), (0, 0, -26), (0, 0, -8)]),
                        (2.55, 0.36, [(0, 0, -58), (0, 0, -36), (0, 0, -14)])):
        limb(w, (-2.45, y, 0.5), rots, 1, 1, -0.05, sz, 0.03, _horn_col, overlap=0.15)
    for y, sz in ((0.6, 0.36), (2.3, 0.32)):
        limb(w, (-0.2, y, 2.55), [(-70, 0, 0), (-35, 0, 0)], 1, 1, -0.05, sz, 0.04, _horn_col, overlap=0.15)

    # ---- the fingers: articulated plates across the fist's face, ending in black claws
    for j, xc in enumerate((-1.68, -0.56, 0.56, 1.68)):
        for m, z0 in enumerate((-2.75, -0.85)):
            pl = vbox(w, (xc - 0.5, -3.6 + 0.1 * m, z0), (1, 1, 2), CRIMSON, inflate=-0.02)

            def plate(f, p, q, x, y, m=m):
                if f == "bottom":
                    if y in (0, 7):
                        return GOLD_D
                    return GOLD_L if x == 1 and y < 4 else GOLD if x < 3 else GOLD_D
                if f in SIDES_X:
                    return CRIMSON_M if y < 2 else CRIMSON_DD
                if f == "front":
                    return GOLD if y > 0 else GOLD_L
                return CRIMSON_D
            _paint(pl, plate)
        limb(w, (xc, -3.35, 1.05), [(-172, 0, 0), (-150, 0, 0), (-125, 0, 0)], 1, 1, -0.1, 0.4, 0.03, _claw_col,
             overlap=0.12)

    # ---- the dragon's head on the knuckles, snarling forward
    hz = -2.75  # where the head meets the knuckles
    cz0 = hz - 1.7  # the front of its skull
    cran = vbox(w, (-1.35, -1.45, cz0), (3, 2, 2), CRIMSON, inflate=-0.15)

    def cran_paint(f, p, q, x, y):
        if f == "top":
            return _scales(x, y, 1)
        if f == "bottom":
            return CRIMSON_DD
        if f == "front":
            return CRIMSON_D if y > 3 else CRIMSON_M
        return _scales(x, y, 2) if y < 5 else CRIMSON_D
    _paint(cran, cran_paint)
    # a crest of gold on its brow
    crest = vbox(w, (-0.5, 0.15, cz0 + 0.1), (1, 1, 2), GOLD, inflate=-0.1)
    _paint(crest, lambda f, p, q, x, y: GOLD_L if f in ("top", "right") else GOLD if f != "bottom" else GOLD_D)
    gem = vbox(w, (-0.35, -0.05, cz0 - 0.05), (1, 1, 1), EMBER, inflate=-0.15, glow=True)
    _paint(gem, lambda f, p, q, x, y: EMBER_W if (x, y) == (1, 1) else EMBER_L if f == "front" else EMBER)
    # heavy brows of gold, slanting down to a scowl
    for sx in (-1, 1):
        brow = vbox(w, (0.15 if sx > 0 else -1.55, 0.0, cz0 - 0.25), (2, 1, 2), GOLD, inflate=-0.3,
                    rotation=(0, 0, 18 * sx), pivot=(0.25 * sx, 0.25, cz0))

        def brow_paint(f, p, q, x, y):
            if f == "top":
                return GOLD_L
            if f == "bottom":
                return GOLD_DD
            return GOLD if y < 2 else GOLD_D
        _paint(brow, brow_paint)
        # the burning eyes beneath them
        eye = vbox(w, (0.45 if sx > 0 else -1.4, -0.55, cz0 - 0.06), (1, 1, 1), EMBER, inflate=-0.05, glow=True)

        def eye_paint(f, p, q, x, y, sx=sx):
            if f == "front":
                SL = [".LL.", "LWWE", "EWE.", "...."] if sx < 0 else [".LL.", "EWWL", ".EWE", "...."]
                return {"L": EMBER_L, "W": EMBER_W, "E": EMBER}.get(SL[y][x], CLEAR)
            if f == ("right" if sx < 0 else "left"):
                return EMBER if y in (1, 2) and x < 3 else CLEAR
            return CLEAR
        _paint(eye, eye_paint)
    # the snout and upper jaw, lined with teeth
    sn_len = 2.2
    snout = vbox(w, (-0.9, -1.25, cz0 - sn_len), (2, 1, 3), CRIMSON, inflate=-0.05)

    def snout_paint(f, p, q, x, y):
        d = cz0 - q[2]  # how far forward of the skull
        if f in SIDES_X:
            if y >= 3:
                return "#f4ecd4" if x % 2 == 0 and d > 0.3 else "#3a0a08"  # the upper teeth
            return CRIMSON_M if y < 1 else CRIMSON if y < 2 else CRIMSON_D
        if f == "top":
            if d > sn_len - 0.55 and 0.18 < abs(q[0]) < 0.5:
                return "#1a0605"  # nostrils
            return _scales(x, y, 2) if d < 1.3 else CRIMSON_L if 1 < x < 6 else CRIMSON
        if f == "front":
            return CRIMSON_M if y < 2 else "#f4ecd4" if x % 2 == 0 else "#3a0a08"
        return CRIMSON_DD
    _paint(snout, snout_paint)
    # nostril embers
    for sx in (-1, 1):
        nb = vbox(w, (0.12 * sx - 0.25 + (0.12 if sx > 0 else 0), -0.4, cz0 - sn_len + 0.1), (1, 1, 1), EMBER,
                  inflate=-0.38, glow=True)
        _paint(nb, lambda f, p, q, x, y: EMBER_L)
    # the lower jaw, dropped open in a roar
    jaw = vbox(w, (-0.75, -1.85, cz0 - sn_len + 0.25), (2, 1, 3), CRIMSON_M, inflate=-0.1, rotation=(24, 0, 0),
               pivot=(0, -1.3, cz0 + 0.2))

    def jaw_paint(f, p, q, x, y):
        if f == "top":
            return "#3a0a08"
        if f in SIDES_X:
            return ("#f4ecd4" if x % 2 == 1 else "#3a0a08") if y == 0 else CRIMSON_M if y < 2 else CRIMSON_D
        if f == "front":
            return "#f4ecd4" if y == 0 and x % 2 else CRIMSON_M
        return CRIMSON_DD
    _paint(jaw, jaw_paint)
    # the fire in its throat
    maw = vbox(w, (-0.62, -1.75, cz0 - sn_len + 0.5), (1, 1, 2), EMBER, inflate=0.06, glow=True)
    _paint(maw, lambda f, p, q, x, y: EMBER_W if f == "front" and 0 < x < 3 else EMBER_L if _hash(x, y) > 0.4 else EMBER)
    # fangs
    for sx in (-1, 1):
        limb(w, (0.6 * sx, -1.2, cz0 - sn_len + 0.3), [(180, 0, 0)], 1, 1, -0.28, 0.22, 0.02, _fang_col, overlap=0.0)
        limb(w, (0.45 * sx, -1.9, cz0 - sn_len + 0.65), [(30, 0, 0)], 1, 1, -0.3, 0.2, 0.02, _fang_col, overlap=0.0)
    # horns sweeping back from its head and up along the gauntlet; spines on its cheeks
    for sx in (-1, 1):
        limb(w, (0.95 * sx, 0.25, cz0 + 0.9), [(-38, 0, 30 * sx), (-16, 0, 22 * sx), (4, 0, 12 * sx), (14, 0, 4 * sx), (20, 0, -2 * sx)],
             1, 1, -0.05, 0.42, 0.03, _horn_col, overlap=0.15)
        limb(w, (1.25 * sx, -0.95, cz0 + 0.6), [(-80, 0, 70 * sx)], 2, 1, -0.15, 0.32, 0.03, _horn_col, overlap=0.0)
    w.tip = (0.0, -1.5, round(cz0 - sn_len - 0.3, 3))
    return w


# ------------------------------------------------------------------ icons
def thanatos_icon():
    """The scythe in the inventory: a black shaft rising to a crowned skull with green eyes, and the crescent
    blade sweeping over and down to the left, its inner edge burning soul-green."""
    s = Sprite()
    s.shaft(1, 14, 9, "#3a3048", "#1d1824")
    for i in (2, 5):  # silver bands
        s.px(1 + i, 14 - i, SILVER_L).px(2 + i, 14 - i, SILVER_D)
    s.px(0, 15, SILVER)  # the butt spike
    # the crescent: inside one circle and outside another, left of the head
    for y in range(16):
        for x in range(16):
            do = math.hypot(x + 0.5 - 9.0, y + 0.5 - 12.5)
            di = math.hypot(x + 0.5 - 7.2, y + 0.5 - 14.5)
            if do <= 11.5 and di > 10.6 and x <= 8 and y <= 9:
                if do > 10.5:
                    col = SILVER_L if y < 2 else SILVER
                elif di < 11.5:
                    col = SOUL_L if x > 3 else SOUL
                else:
                    col = STEEL_M if (x + y) % 3 else STEEL
                s.px(x, y, col)
    s.stamp([
        ".S.S.",
        "SScSS",
        ".BBB.",
        ".gBg.",
        ".BtB.",
        "..b..",
    ], {"S": SILVER, "c": SOUL, "B": BONE, "b": BONE_D, "g": SOUL, "t": "#2a2030"}, 8, 1)
    for x, y in ((3, 4), (5, 4), (7, 4)):  # tongues of violet fire under the edge
        if s.img.getpixel((x, y))[3] == 0:
            s.px(x, y, VIOLET)
    return s.outline().img


def dragon_gauntlets_icon():
    """The gauntlet in the inventory: a crimson cuff of scale bound in gold with horns swept back, a snarling
    dragon's head on the knuckles breathing embers, black claws below."""
    rows = [
        "................",
        "...LGLGLGLG.....",
        "..GGGGGGGGGG....",
        "h..RrRRrRRd.....",
        ".hHRRRrRRrd.....",
        "..HRrRRRrRd.....",
        "...eEeeEeeE.....",
        "...RRrRRrRd..A..",
        "..hRrRRrRRdaA...",
        ".hHRRrRRCCaCC...",
        "..HoORRCCxCCCC..",
        "...ooRRCCCtttCF.",
        "...GGGGcCfFFEE..",
        "...KgKgKcCtttC..",
        "...K.K.K..ccc...",
        "................",
    ]
    pal = {"R": CRIMSON, "r": CRIMSON_L, "d": CRIMSON_D, "G": GOLD, "L": GOLD_L, "g": GOLD_D, "h": IVORY,
           "H": GOLD_D, "e": EMBER, "E": EMBER_L, "a": GOLD, "A": GOLD_L, "C": "#d02232", "c": CRIMSON_D,
           "x": EMBER_W, "t": "#f4ecd4", "F": EMBER_L, "f": EMBER, "o": GOLD, "O": EMBER, "K": CLAW}
    return sprite16(rows, pal)


WEAPONS = {"thanatos_scythe": thanatos_scythe, "dragon_emperor_gauntlets": dragon_emperor_gauntlets}
ICONS = {"thanatos_scythe": thanatos_icon, "dragon_emperor_gauntlets": dragon_gauntlets_icon}
