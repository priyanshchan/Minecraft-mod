"""Two more god-tier legendary arms (v11.5), modelled finely (4 texels per model unit) and painted texel by texel.

* Tsukuyomi, Blade of the Void Moon (blade, ice): a long, slender, gently curved odachi of pale moon-steel. A
  wavy hamon burns icy blue along its edge with glowing ashi running down to the frosted edge, frost ferns
  creep over the dark polished shinogi-ji from a rime-white spine where ice crystals grow, a crescent moon is
  engraved by the habaki; the tsuba is a silver crescent moon set with a glowing moonstone, the hilt wrapped in
  dark indigo silk over pale same with silver crescent menuki, and a moon-blue tassel hangs from the kashira.
* Echidna's Lash, Whip of the Venom Queen (whip, acid): a lash of serpent vertebrae in purple-black scale,
  acid-green light burning in the seams between them and down their flanks, dorsal spines along its back,
  shrinking segment by segment as it coils to a fanged serpent's head that drips glowing venom. The handle is a
  coiled snake of black scale wound round a core bound in antique gold, its head the pommel, emerald-eyed.

Both are ordinary weapons3d.Weapon builders: WEAPONS maps each key to a function returning an unfinished Weapon,
ICONS each key to a function returning its 16x16 inventory sprite.

Painting works in the weapon's own frame: `_paint` hands every texel of a box's faces to a function together
with the point of the weapon it covers (after the box's rotation), so patterns run on unbroken across the many
boxes a curved part is built from, and shapes are cut out of a box by leaving texels clear (the attachable's
material cuts clear texels out). A painter may return `Glow(colour)`: that single texel is then lit in the dark
like the glowing boxes.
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
SIDES = ("right", "front", "left", "back")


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


def vbox(w, lo, size, color, inflate=0.0, glow=False, rotation=None, pivot=None, noise=0):
    """A box placed by its visible low corner (inflate already applied), sizes whole numbers."""
    x, y, z = (lo[i] + inflate for i in range(3))
    return w.box(x, y, z, size[0], size[1], size[2], color, glow=glow, inflate=inflate, noise=noise,
                 rotation=rotation, pivot=pivot)


def limb(w, start, rots, seg, n_sec, inflate, r0, r1, colour, glow=False, overlap=0.12, point=True):
    """A tapering horn, spike, fang or crystal: square-sectioned boxes chained end to end, each turned by its own
    rotation (the box runs up its local +Y from its pivot), their sides cut down from radius r0 at the root to
    r1 at the end. colour(face, u, x, y) paints a texel, u running 0..1 from root to end. Returns the end."""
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
                if f == "top" and k == last and point and r1 < 0.2:
                    return CLEAR
                off = max(abs(q[0] - piv[0]), abs(q[2] - piv[2]))
            if off > r + 0.015:
                return CLEAR
            return colour(f, u, x, y)
        _paint(c, fn)
        p = p + _rot_matrix(*rot) @ np.array((0.0, step, 0.0))
    return p


def spike(w, start, rot, length, r0, colour, r1=0.02):
    """A single tapering spike `length` long from `start` along the rotation's +Y, painted finely (texels a
    tenth of a unit or so whatever its size). Returns its end."""
    seg = max(1, int(math.floor(2 + length - 2 * r0 - 0.05)))
    inflate = (length - seg) / 2
    return limb(w, start, [rot], seg, 2, inflate, r0, r1, colour, overlap=0.0)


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


SILVER, SILVER_L, SILVER_D, SILVER_DD = "#c4ccda", "#f6f9fd", "#808aa0", "#464e60"


def _silver(face, x, y, h, lit_x=0):
    col = SILVER
    if y == 0:
        col = SILVER_L
    elif y == h - 1:
        col = SILVER_D
    if x == lit_x:
        col = shade(col, 1.08)
    return col


# ------------------------------------------------------------------ Tsukuyomi
MOON_DD, MOON_D, MOON_M, MOON, MOON_L, MOON_W = "#161c30", "#2c3753", "#56668a", "#8d9dbf", "#d3def0", "#f7faff"
ICE_D, ICE, ICE_L, ICE_W = "#3d8fe0", "#7fd0ff", "#bdeeff", "#ecfbff"
IND_DD, IND_D, IND, IND_L = "#0e0f2a", "#191b44", "#262a66", "#3d4396"
SAME, SAME_D = "#d8dce8", "#a4abc0"
MSTONE, MSTONE_L, MSTONE_B, MSTONE_V = "#dfe9fb", "#ffffff", "#8fb8ff", "#c6b6ff"

BLADE_Y0 = 4.35  # where the blade's back leaves the habaki (inside it)
BLADE_Z0 = -0.92  # the back of the blade at its root
BLADE_L = 20.25  # the length of its back
BLADE_SORI = 2.5  # how far the curve carries the point back (towards -Z)
STEP = 1.35  # each piece of the curved blade


def _katana_spine():
    pts = [np.array((BLADE_Y0, BLADE_Z0))]
    n = int(round(BLADE_L / STEP))
    for i in range(n):
        s = (i + 0.5) * STEP
        slope = 2 * BLADE_SORI * s / BLADE_L ** 2
        a = math.atan(slope)
        pts.append(pts[-1] + STEP * np.array((math.cos(a), -math.sin(a))))
    return Spine(pts)


def _width(s):
    """The blade's width from back to edge at s along its back: a long slow taper, then the kissaki curving up
    to meet the back at the point."""
    L = BLADE_L
    sk = L - 2.6  # the yokote, where the point begins
    if s < 0:
        return 1.85
    if s <= sk:
        return 1.85 - 0.27 * s / sk
    u = min(1.0, (s - sk) / (L - sk))
    return 1.58 * (1 - u ** 2.1) ** 0.62


def _shinogi(s):
    """How far the raised back (shinogi-ji) reaches from the back of the blade."""
    sk = BLADE_L - 2.6
    if s <= sk:
        return 0.6
    u = min(1.0, (s - sk) / (BLADE_L - sk))
    return 0.6 * (1 - u ** 1.6) ** 0.8


def _hamon(s):
    """Distance of the tempered line from the cutting edge: a rolling notare with gunome peaks."""
    sk = BLADE_L - 2.6
    e = 0.6 + 0.17 * math.sin(s * 2.35 + 0.4) + 0.09 * math.sin(s * 5.6 + 1.3) + 0.05 * math.sin(s * 11.0)
    if s < 0.9:  # it starts low and straight above the habaki (the hamachi)
        e = mix_f(0.42, e, max(0.0, s - 0.2) / 0.7)
    if s > sk:  # the boshi: in the point it follows the edge round, narrower
        u = min(1.0, (s - sk) / (BLADE_L - sk))
        e = mix_f(e, 0.38, min(1.0, u * 1.6))
    return e


def mix_f(a, b, t):
    return a + (b - a) * max(0.0, min(1.0, t))


def _crescent(du, dv, r=0.36, off=(0.13, -0.12)):
    """Inside a crescent moon centred at (0, 0) in some plane coordinates."""
    return du * du + dv * dv <= r * r and (du - off[0]) ** 2 + (dv - off[1]) ** 2 > (r * 0.86) ** 2


CRYSTALS = [  # clusters of ice along the back: (s along it, size, [(tilt back from it, tilt aside, length)])
    (1.9, 1.0, [(30, 0, 1.0), (58, 22, 0.7), (12, -24, 0.55)]),
    (4.6, 0.85, [(38, -8, 0.9), (64, 16, 0.55)]),
    (7.3, 0.75, [(30, 10, 0.85), (56, -18, 0.5), (14, 20, 0.4)]),
    (10.2, 0.6, [(42, 0, 0.7), (20, -18, 0.4)]),
    (12.9, 0.5, [(34, -10, 0.6), (58, 14, 0.35)]),
    (15.3, 0.4, [(46, 6, 0.45)]),
]


def tsukuyomi_blade():
    """Tsukuyomi, Blade of the Void Moon (god-tier)."""
    w = GlowWeapon("tsukuyomi_blade", "blade")
    spine = _katana_spine()
    S = spine.length
    pts = spine.pts

    def sd(p):
        s, t = spine.st(p[1], p[2])
        return s, -t  # d: in from the back of the blade towards the edge (+Z)

    # ---- the blade: a plate of moon-steel built in turned pieces along its curving back
    def plate_paint(f, p, q, x, y):
        if f not in SIDES_X:
            return CLEAR
        s, d = sd(p)
        if s > S + 0.02 or s < -0.05:
            return CLEAR
        W = _width(s)
        if d > W + 0.01 or d < -0.02:
            return CLEAR
        e = W - d  # in from the cutting edge
        h = _hamon(s)
        if e < 0.12:
            return Glow(MOON_W)
        if abs(e - h) < 0.11:
            return Glow(ICE if e > h else mix(ICE, ICE_L, 0.5))
        if e < h:  # the hardened edge: frosted white, ashi of light running down to the edge, bright nie
            if abs(((s + 0.3) % 0.85) - 0.42) < 0.09 and e > 0.22:
                return mix(ICE_L, MOON_L, 0.3)
            if _hash(int(s * 5.7), int(e * 5), 3) > 0.95:
                return Glow(ICE_W)
            return mix(MOON_L, MOON_W, 0.6 * (1 - e / h))
        if e < h + 0.3:  # the blue haze of the hamon
            return mix(MOON, ICE_D, 0.45 * (1 - (e - h - 0.11) / 0.19))
        # the ji: moon-steel darkening towards the shinogi, with a faint wood-grain hada
        g = math.sin(s * 3.1 + 2.2 * math.sin(d * 4.0 + s * 0.7))
        t = max(0.0, min(1.0, (d - 0.6) / max(0.1, W - h - 0.85)))
        col = shade(mix(MOON_M, MOON, 0.25 + 0.75 * t), 1.0 + 0.04 * g)
        # the crescent moon engraved near the root
        if _crescent(s - 1.5, d - 0.85, 0.36):
            return Glow(ICE_W)
        if _crescent(s - 1.5, d - 0.85, 0.46):
            return MOON_D
        return col

    def shinogi_paint(f, p, q, x, y):
        s, d = sd(p)
        if s > S + 0.02 or s < -0.05:
            return CLEAR
        sh = _shinogi(s)
        if f == "front":  # the back of the blade (mune): bright silver dusted with rime
            if s > S - 0.2:
                return CLEAR
            if _hash(int(s * 10), x, 2) > 0.62:
                return MOON_W if _hash(int(s * 10), x) > 0.4 else Glow(ICE_W)
            return MOON_L if x in (1, 2) else MOON
        if f in ("top", "bottom", "back"):
            return CLEAR
        if d > sh + 0.01 or d < -0.02:
            return CLEAR
        if sh - d < 0.1:  # the shinogi: the ridge line catches the light
            return MOON_W
        if d < 0.1:
            return MOON_M
        # dark mirror-polish, rime creeping over it from the back in streaks that slant up the blade
        col = mix(MOON_DD, MOON_D, 0.5 + 0.5 * math.sin(s * 0.9 + d * 2))
        k = (s - d * 0.8) * 2.2
        if (k % 1.0) < 0.22 and _hash(int(k), 9) < 0.55 - 0.02 * s and d < 0.45:
            col = Glow(mix(ICE_L, MOON_W, 0.3)) if d < 0.25 else mix(ICE, MOON_D, 0.4)
        return col

    for i in range(len(pts) - 1):
        P = pts[i]
        a = math.degrees(math.atan2(-(pts[i + 1][1] - P[1]), pts[i + 1][0] - P[0]))
        off = 0.012 if i % 2 else -0.012
        rot, piv = (a, 0, 0), (0, P[0], P[1])
        plate = vbox(w, (-0.2 + off, P[0] - 0.05, P[1] - 0.1), (1, 2, 3), MOON, inflate=-0.3, rotation=rot, pivot=piv)
        _paint(plate, plate_paint)
        sh = vbox(w, (-0.3 - off, P[0] - 0.12, P[1] - 0.02), (1, 2, 1), MOON_D, inflate=-0.2, rotation=rot, pivot=piv)
        _paint(sh, shinogi_paint)
    tip_p, _d = spine.at(S)
    w.tip = (0.0, round(float(tip_p[0]), 3), round(float(tip_p[1]) + 0.1, 3))

    # ---- frost crystals growing from the back of the blade, larger towards the root
    def ice_col(f, u, x, y):
        col = _ramp([(0, ICE_D), (0.45, ICE), (0.8, ICE_L), (1, ICE_W)], u)
        if f in ("right", "front"):
            col = mix(col, ICE_W, 0.35 if x == 1 else 0.15)
        elif f in ("left", "back"):
            col = shade(col, 0.85)
        return Glow(col)
    for s0, size, shards in CRYSTALS:
        P, dv = spine.at(s0)
        base = math.degrees(math.atan2(-dv[1], dv[0]))
        for tilt, side, ln in shards:
            r0 = 0.1 + 0.2 * size * (0.6 + 0.4 * ln)
            spike(w, (0, P[0], P[1] + 0.15), (base + tilt, 0, side), 0.5 + 1.1 * ln * size ** 0.5, r0, ice_col)

    # ---- the habaki: a silver collar round the root of the blade, hatched with fine diagonal lines
    hb = vbox(w, (-0.55, 4.12, -1.02), (1, 1, 2), SILVER, inflate=0.05)

    def habaki(f, p, q, x, y):
        if f == "bottom":
            return SILVER_DD
        if f == "top":
            return SILVER_L if 0 < x < 3 else SILVER
        fc = getattr(hb, f)
        if y == 0:
            return SILVER_L
        if y == fc.h - 1:
            return SILVER_D
        col = SILVER if (x + y) % 3 else SILVER_D
        if f in SIDES_X and abs(x - 4) <= 1 and y in (1, 2):
            return Glow(ICE_W) if (x, y) == (4, 1) else SILVER_L
        return col
    _paint(hb, habaki)

    # ---- seppa and the crescent-moon tsuba
    TY0, TH = 3.2, 0.6  # the tsuba's lower face and thickness
    for y0 in (TY0 - 0.2, TY0 + TH):
        sp = vbox(w, (-0.6, y0, -1.1), (2, 1, 3), SILVER, inflate=-0.4)
        _paint(sp, lambda f, p, q, x, y: SILVER_L if f == "top" else SILVER_D if f == "bottom" else
               (SILVER if x % 4 else SILVER_D))

    # The guard seen from above: a crescent moon of silver curled round the blade, thick at the back and its
    # horns reaching forward to the edge side, and an oval plate of indigo shakudo between the horns round the
    # tang, a moon-window open on either side of it.
    C1, R1, C2, R2 = -0.1, 2.0, 0.55, 1.6  # the moon: inside the first circle and outside the second

    def moon_d(x, z):
        """How far inside the crescent (x, z) lies (negative outside)."""
        return min(R1 - math.hypot(x, z - C1), math.hypot(x, z - C2) - R2)

    def moon_paint(f, p, q, x, y):
        X, Z = p[0], p[2]
        m = moon_d(X, Z)
        if m < -0.04:
            return CLEAR
        if f in ("top", "bottom"):
            if f == "bottom":
                return SILVER_D if m > 0.15 else SILVER_DD
            if m < 0.16:
                return SILVER_L if R1 - math.hypot(X, Z - C1) < 0.16 else SILVER_D
            n = math.sin(X * 4.1 + Z * 2.3) * 0.5 + math.sin(X * 1.7 - Z * 5.1) * 0.5
            col = mix(SILVER, SILVER_L, 0.45 + 0.35 * n)
            for cx, cz, r in ((-0.7, -1.55, 0.26), (0.55, -1.7, 0.18), (1.45, -0.35, 0.2), (-1.5, 0.1, 0.17),
                              (0.05, -1.3, 0.14)):  # craters
                dd = math.hypot(X - cx, Z - cz)
                if dd < r:
                    return SILVER_D if (X - cx) + (Z - cz) < 0 else mix(SILVER, SILVER_D, 0.4)
                if dd < r + 0.12 and (X - cx) + (Z - cz) > 0:
                    return SILVER_L
            return col
        return SILVER_L if y == 0 else SILVER if y == 1 else SILVER_D

    yc = TY0 + TH / 2
    for k in range(13):
        th = -135 + 270 * k / 12
        c = vbox(w, (-0.8, TY0, C1 - R1), (2, 1, 2), SILVER, inflate=-0.2, rotation=(0, th, 0), pivot=(0, yc, C1))
        _paint(c, moon_paint)
    pl = vbox(w, (-0.8, TY0 + 0.01, -1.25), (2, 1, 3), IND, inflate=-0.2)

    def plate_paint2(f, p, q, x, y):
        X, Z = p[0], p[2]
        r = (X / 0.8) ** 2 + (Z / 1.3) ** 2
        if r > 1.0:
            return CLEAR
        if f in ("top", "bottom"):
            if r > 0.62:
                return SILVER_L if f == "top" else SILVER_D  # a silver rim round the plate
            if f == "bottom":
                return IND_D
            if x % 2 == 0 and y % 2 == 0:  # nanako: fine fish-roe dots
                return IND_L
            return IND
        return SILVER_L if y == 0 else SILVER if y == 1 else SILVER_D
    _paint(pl, plate_paint2)
    # the moonstone: a glowing cabochon in a silver bezel at the crescent's thick back, standing proud of
    # the guard above and below
    MZ = -1.6
    bez = vbox(w, (-0.55, TY0 + TH / 2 - 0.55, MZ - 0.55), (1, 1, 1), SILVER, inflate=0.05)

    def bezel(f, p, q, x, y):
        if f in ("top", "bottom"):
            return SILVER_L if f == "top" else SILVER_D
        if 0 < x < 3 and 0 < y < 3:
            return Glow(MSTONE_B if (x + y) % 2 else MSTONE)
        return SILVER_L if y == 0 else SILVER if y < 3 else SILVER_D
    _paint(bez, bezel)

    def moonstone(f, p, q, x, y):
        # milky white with a blue sheen drifting across it (adularescence) and a lilac flash
        v = math.sin(p[0] * 7 + p[1] * 5 + p[2] * 3)
        col = _ramp([(-1, MSTONE_V), (-0.2, MSTONE), (0.5, MSTONE_B), (1, MSTONE_L)], v)
        if (x, y) == (1, 1):
            col = MSTONE_L
        return Glow(col)
    for yc in (TY0 + TH / 2 + 0.55, TY0 + TH / 2 - 0.55):
        ms = vbox(w, (-0.35, yc - 0.35, MZ - 0.35), (1, 1, 1), MSTONE, inflate=-0.15)
        _paint(ms, moonstone)

    # ---- the tsuka: indigo silk wrapped in diamonds over pale same, silver fuchi and kashira
    tk = vbox(w, (-0.65, -4.5, -0.65), (2, 8, 2), IND, inflate=-0.35)

    def tsuka(f, p, q, x, y):
        if f in ("top", "bottom"):
            return IND_D
        P = 8  # texels per diamond
        v = (y + 2) % P - 3.5
        u = x - 3.5
        dia = abs(u) / 4.0 + abs(v) / 4.0
        # diamonds of pale same between the crossing bands of silk, which twist and catch the light
        if dia < 0.6:
            return SAME if abs(u) + abs(v) > 1.2 or _hash(x, y, len(f)) > 0.5 else SAME_D
        if dia < 0.74:
            return IND_DD
        side = (u > 0) == (v > 0)
        col = (IND_L if dia < 0.85 else IND) if side else (IND if dia < 0.85 else IND_D)
        if f in ("left", "back"):
            col = shade(col, 0.85)
        return col
    _paint(tk, tsuka)
    fu = vbox(w, (-0.8, 2.38, -0.8), (2, 1, 2), SILVER, inflate=-0.2)
    _paint(fu, lambda f, p, q, x, y: SILVER_L if f == "top" else SILVER_DD if f == "bottom" else
           (Glow(ICE_L) if y in (1,) and x % 3 == 1 else _silver(f, x, y, 4)))
    # menuki: silver crescent moons under the wrap on either side of the hilt
    for sx in (-1, 1):
        mk = vbox(w, (0.6 if sx > 0 else -0.92, -1.3, -0.5), (1, 2, 1), SILVER, inflate=-0.34)

        def menuki(f, p, q, x, y, sx=sx):
            if f not in SIDES_X:
                return SILVER_D
            if _crescent((x - 1.5) / 4, (y - 3.5) / 4, 0.42, (0.12, -0.15)):
                return SILVER_L if y < 4 else SILVER
            if (x, y) in ((2, 1), (1, 6)):
                return Glow(ICE_W)
            return CLEAR
        _paint(mk, menuki)
    ka = vbox(w, (-0.78, -5.05, -0.78), (2, 1, 2), SILVER, inflate=-0.22)

    def kashira(f, p, q, x, y):
        if f == "bottom":
            return Glow(ICE_L) if _crescent((x - 3.5) / 6, (y - 3.5) / 6, 0.4) else SILVER_D
        if f == "top":
            return SILVER
        return _silver(f, x, y, 3) if not (y == 1 and x % 4 == 2) else SILVER_DD
    _paint(ka, kashira)
    cap = vbox(w, (-0.6, -5.3, -0.6), (1, 1, 1), SILVER, inflate=-0.12)
    _paint(cap, lambda f, p, q, x, y: SILVER_D if f == "bottom" else SILVER_L if y == 0 else SILVER)

    # ---- the tassel: a cord from the kashira, a glowing moon bead, and a fall of pale blue silk
    a = np.array((0.0, -5.2, -0.05))
    rx = 155.0
    cc = vbox(w, (a[0] - 0.12, a[1], a[2] - 0.12), (1, 2, 1), IND_L, inflate=-0.38, rotation=(rx, 0, 0),
              pivot=tuple(a))
    _paint(cc, lambda f, p, q, x, y: IND_L if (x + y) % 2 else ICE_D)
    B = a + _rot_matrix(rx, 0, 0) @ np.array((0.0, 1.24, 0.0))
    bead = vbox(w, (B[0] - 0.3, B[1] - 0.45, B[2] - 0.3), (1, 1, 1), MSTONE, inflate=-0.2, glow=True)
    _paint(bead, lambda f, p, q, x, y: MSTONE_L if (x, y) == (1, 1) else MSTONE_B if x > 1 else MSTONE)
    ts = vbox(w, (B[0] - 0.35, B[1] - 2.15, B[2] - 0.35), (1, 2, 1), ICE, inflate=-0.15, rotation=(12, 0, 0),
              pivot=tuple(B))

    def tassel(f, p, q, x, y):
        if f == "top":
            return SILVER_L
        if f == "bottom":
            return CLEAR
        ln = 8 - int(_hash(x, len(f)) * 2.5)  # strands of uneven length
        if y >= ln:
            return CLEAR
        if y < 1:
            return SILVER if x % 2 else SILVER_L  # its silver cap
        col = ICE_L if x % 2 == 0 else ICE
        if y > 5:
            return Glow(ICE_W if x % 2 == 0 else ICE_L)
        return col if f in ("right", "front") else shade(col, 0.85)
    _paint(ts, tassel)
    return w


# ------------------------------------------------------------------ Echidna's Lash
SC_DD, SC_D, SC, SC_M, SC_L = "#0c0711", "#1a0f24", "#2b1839", "#432657", "#6b3f8c"
BELLY, BELLY_L, BELLY_D = "#3b2b47", "#5d4a6c", "#21172a"
ACID_D, ACID, ACID_L, ACID_W = "#3aa418", "#7dff3a", "#c2ff78", "#efffd0"
AGOLD, AGOLD_L, AGOLD_D, AGOLD_DD = "#c39a38", "#efd27a", "#7a5a18", "#3c2a08"
EMER, EMER_L, EMER_D = "#1bc46c", "#8affc0", "#0a5c32"
FANG, FANG_D = "#f1ead2", "#b8ae90"
SPINE, SPINE_L = "#24182c", "#55406a"


def _euler(m):
    """The Bedrock rotation (rx, ry, rz) whose matrix (_rot_matrix) is m."""
    ay = -math.asin(max(-1.0, min(1.0, m[2, 0])))
    ax = math.atan2(m[2, 1], m[2, 2])
    az = math.atan2(m[1, 0], m[0, 0])
    return (round(-math.degrees(ax), 4), round(math.degrees(ay), 4), round(-math.degrees(az), 4))


def _frame(t, n):
    """A rotation whose local +Y runs along t and local +Z towards n (made square to t)."""
    t = np.asarray(t, float) / np.linalg.norm(t)
    n = np.asarray(n, float) - np.dot(n, t) * t
    n /= np.linalg.norm(n)
    b = np.cross(t, n)
    return np.column_stack((b, t, n))


def _axis_rot(axis, deg):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    x, y, z = a
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def fbox(w, origin, m, lo, size, color, inflate=0.0, glow=False):
    """A box in a local frame: origin and rotation m (columns: the local axes in the weapon frame), its
    visible low corner at lo in that frame."""
    o = np.asarray(origin, float)
    rot = _euler(m)
    if max(abs(v) for v in rot) < 1e-3:
        rot = None
    return vbox(w, tuple(o + np.asarray(lo, float)), size, color, inflate=inflate, glow=glow, rotation=rot,
                pivot=tuple(float(v) for v in o) if rot else None)


def _scale_px(x, y, ox=0.0, oy=0.0, seam=None):
    """Overlapping serpent scales on a face, their free edges pointing down the face (towards the handle):
    rimmed dark, lit at the top, a violet sheen; the gaps between them are the seams (`seam` colours them)."""
    X, Y = x + 0.5 + ox, y + 0.5 + oy
    r = math.floor(Y / 3.0)
    off = 2.0 * (r % 2)
    cx = math.floor((X - off) / 4.0) * 4.0 + off + 2.0
    dx, dy = (X - cx) / 2.0, (Y - r * 3.0) / 3.0
    if dy > 0.45 and dx * dx + ((dy - 0.45) / 0.55) ** 2 > 0.92:
        return seam if seam is not None else SC_DD
    if dy < 0.3:
        return SC_L if dx < 0 else SC_M
    if dy < 0.65:
        return SC_M if dx < -0.3 else SC
    return SC_D


def serpent_head(w, ho, tm, gape, eye):
    """A viper's head in the frame tm at ho (local +Y along the snout, +Z its crown, the jaw hinge at the
    origin): a wedge of two turned halves, a crown of plates under a gold diadem, slit eyes (eye: base, light,
    pupil-dark colours) under horned brows, fangs, and the lower jaw dropped open by `gape` degrees, the mouth
    alight with venom. Returns the front of the mouth and the points of the two great fangs."""
    ho = np.asarray(ho, float)

    def part(lo, size, inflate, rot=None, piv=(0.0, 0.0, 0.0), color=SC, glow=False):
        r = np.eye(3) if rot is None else rot
        pv = np.asarray(piv, float)
        return fbox(w, ho + tm @ pv, tm @ r, np.asarray(lo, float) - pv, size, color, inflate=inflate, glow=glow)

    def local(p):
        return tm.T @ (np.asarray(p, float) - ho)

    up = _axis_rot((1, 0, 0), 8 if gape else 0)  # the upper jaw lifts a little as the mouth opens
    for sx in (-1, 1):
        # the upper head: half a wedge, its outer wall turned in towards the snout
        c = part((0.0 if sx > 0 else -0.8, 0.0, -0.15), (2, 3, 2), -0.6,
                 up @ _axis_rot((0, 0, 1), 15 * sx), (0.8 * sx, 0.0, -0.15))

        def upper(f, p, q, x, y, sx=sx):
            l = local(p)
            if f == "top":  # the crown: large plates, a gold diadem across the brow, nostrils at the snout
                if 0.45 < l[1] < 0.68:
                    return AGOLD_L if l[1] > 0.56 else AGOLD
                if l[1] > 1.55 and 0.12 < abs(l[0]) < 0.3:
                    return SC_DD
                if abs(l[0]) < 0.1 and l[1] < 0.45:
                    return Glow(ACID)  # a seam of venom-light down the back of the head
                k = (int((l[0] + 2) * 3.2) + int(l[1] * 3.2)) % 2
                return SC_L if k else SC_M
            if f == "bottom":  # the roof of the mouth
                return Glow(ACID_D) if gape and l[1] > 0.4 and abs(l[0]) < 0.45 else SC_DD
            if f == "front":  # the tip of the snout
                return SC_L if y < 2 else SC_M if y < 5 else SC_D
            if f == "back":
                return SC_D
            if f == ("left" if sx > 0 else "right"):  # the outer cheek: scales, a row of teeth along its foot
                if y == 7 and l[1] > 0.35:
                    return FANG if x % 2 == 0 else SC_DD
                if y == 0:
                    return SC_L
                return _scale_px(x, y, 1, 1)
            return CLEAR
        _paint(c, upper)
        # the lower jaw: half a wedge, dropped open from the hinge
        c = part((0.0 if sx > 0 else -0.6, 0.05, -0.75), (2, 3, 2), -0.7,
                 _axis_rot((1, 0, 0), -gape) @ _axis_rot((0, 0, 1), 13 * sx), (0.6 * sx, 0.0, -0.15))

        def lower(f, p, q, x, y, sx=sx):
            l = local(p)
            if f == "top":  # inside the mouth: the venom-wet floor
                if not gape:
                    return SC_DD
                return Glow(ACID_L) if (x + y) % 3 else Glow(ACID)
            if f == "bottom":
                return BELLY_L if y % 2 else BELLY
            if f == ("left" if sx > 0 else "right"):
                if y == 0:
                    return FANG if x % 2 else SC_DD
                return _scale_px(x, y, 2, 0) if y < 6 else BELLY
            if f == "front":
                return SC_M
            return CLEAR if f != "back" else SC_D
        _paint(c, lower)
        # a slit eye under a horned brow
        e = part((0.6 * sx - 0.2, 0.55, 0.15), (1, 1, 1), -0.3, color=eye[0], glow=True)

        def eye_paint(f, p, q, x, y, sx=sx):
            if f == "top":
                return SC_D
            if x == 1 or x == 2:
                return eye[2] if f in SIDES_X else eye[0]
            return eye[1] if y < 2 else eye[0]
        _paint(e, eye_paint)
        spike(w, ho + tm @ np.array((0.45 * sx, 0.72, 0.5)),
              _euler(tm @ _axis_rot((1, 0, 0), 128) @ _axis_rot((0, 0, 1), -20 * sx)), 0.75, 0.13,
              lambda f, u, x, y: _ramp([(0, SC_M), (0.45, AGOLD_D), (1, AGOLD_L)], u))
    # the back of the head, where the jaws hinge, and a hood of spines fanning back from it
    nb = part((-0.7, -0.4, -0.7), (2, 1, 2), -0.3)
    _paint(nb, lambda f, p, q, x, y: (SC_L if y < 2 else SC_M if y < 4 else BELLY) if f == "back" else
           BELLY if f == "front" else _scale_px(x, y, 0, 2))
    for k, (ang, side) in enumerate(((150, 0), (138, 34), (138, -34), (122, 60), (122, -60))):
        spike(w, ho + tm @ np.array((0.0, 0.05, 0.3)),
              _euler(tm @ _axis_rot((0, 1, 0), side) @ _axis_rot((1, 0, 0), ang)), 1.2 if k == 0 else 0.95,
              0.16 if k == 0 else 0.13,
              lambda f, u, x, y: Glow(ACID_L) if u > 0.85 else _ramp([(0, SC), (0.5, SC_L), (0.85, AGOLD)], u))
    # fangs: two great ones from the upper jaw, two small ones rising from the lower
    tips = []
    fr = _axis_rot((1, 0, 0), -gape) if gape else np.eye(3)
    for sx in (-1, 1):
        root = ho + tm @ up @ np.array((0.25 * sx, 1.5, -0.12))
        end = spike(w, root, _euler(tm @ up @ _axis_rot((1, 0, 0), -112)), 0.85 if gape else 0.4, 0.12,
                    lambda f, u, x, y: Glow(ACID_L) if u > 0.85 else _ramp([(0, FANG), (1, "#fffbe8")], u)
                    if f in ("right", "front") else FANG_D)
        tips.append(end)
        if gape:
            spike(w, ho + tm @ fr @ np.array((0.22 * sx, 1.4, -0.2)), _euler(tm @ fr @ _axis_rot((1, 0, 0), 75)),
                  0.4, 0.08, lambda f, u, x, y: FANG if f in ("right", "front") else FANG_D)
    if gape:  # a forked tongue flicking out
        for sx in (-1, 1):
            spike(w, ho + tm @ np.array((0.0, 1.1, -0.35)),
                  _euler(tm @ _axis_rot((0, 0, 1), -14 * sx) @ _axis_rot((1, 0, 0), -14)), 0.8, 0.06,
                  lambda f, u, x, y: "#b02858" if u < 0.7 else "#ff6f9a", r1=0.04)
    return ho + tm @ np.array((0.0, 1.9, -0.3)), tips


def echidna_lash():
    """Echidna's Lash, Whip of the Venom Queen (god-tier)."""
    w = GlowWeapon("echidna_lash", "whip")

    # ---- the handle's core: black scale bound in antique gold, y -3.6 .. 3.6
    core = vbox(w, (-0.6, -3.6, -0.6), (2, 8, 2), SC, inflate=-0.4)
    def wrap(f, p, q, x, y):
        """Black leather bound round it in a spiral, a thread of acid-green stitched along each turn."""
        if f not in SIDES:
            return SC_D
        u = x + 8 * SIDES.index(f)
        b = (y + u * 0.5) % 7
        if b < 1:
            return SC_DD
        if b < 2:
            return SC_L
        if b < 2.5 and u % 4 == 1:
            return Glow(ACID_D)
        return SC_M if b < 4 else SC
    _paint(core, wrap)
    for y0 in (-3.75, 3.05):
        band = vbox(w, (-0.75, y0, -0.75), (2, 1, 2), AGOLD, inflate=-0.25)

        def band_paint(f, p, q, x, y):
            if f in ("top", "bottom"):
                return AGOLD_L if f == "top" else AGOLD_DD
            col = AGOLD_L if y == 0 else AGOLD if y == 1 else AGOLD_D
            if y == 1 and x % 3 == 1:
                return Glow(EMER) if x % 6 == 1 else AGOLD_DD
            return col
        _paint(band, band_paint)

    # ---- the coiled snake wound up the handle: from its head at the pommel, round and round to its tail
    R, Y0, Y1, TURNS = 0.85, -3.1, 2.75, 2.2
    nseg = 21
    hel = []
    for i in range(nseg + 1):
        u = i / nseg
        ang = 2 * math.pi * TURNS * u + 0.6
        hel.append(np.array((R * math.cos(ang), Y0 + (Y1 - Y0) * u, R * math.sin(ang))))
    for i in range(nseg):
        a, b = hel[i], hel[i + 1]
        mid = (a + b) / 2
        out = np.array((mid[0], 0.0, mid[2]))
        m = _frame(b - a, out)
        sec = 0.72 - 0.2 * (i / nseg)
        c = fbox(w, mid, m, (-sec / 2, -sec / 2, -sec / 2), (2, 2, 2), SC, inflate=(sec - 2) / 2)

        def coil_paint(f, p, q, x, y, i=i):
            if f == "back":  # its back, turned outwards: a row of large dorsal scales, a seam glowing down it
                if x in (3, 4):
                    return Glow(ACID) if (y + i) % 4 else Glow(ACID_L)
                return _scale_px(x, y, 1, i * 2)
            if f in SIDES_X:
                return _scale_px(x, y, 0, i * 2) if y % 8 != 7 else Glow(ACID_D)
            if f == "front":
                return BELLY_L if y % 3 else BELLY_D
            return SC_D
        _paint(c, coil_paint)

    # ---- the pommel: the snake's head, turned down past the gold band, emerald-eyed, its jaws shut
    top = hel[0]
    neck_end = np.array((0.0, -4.0, 0.0))
    m = _frame(neck_end - top, (0, 0, -1))
    mid = (top + neck_end) / 2
    L = float(np.linalg.norm(neck_end - top)) + 0.2
    nk = fbox(w, mid, m, (-0.33, -L / 2, -0.33), (1, 1, 1), SC, inflate=-0.17)
    _paint(nk, lambda f, p, q, x, y: _scale_px(x, y) if f != "front" else BELLY)
    serpent_head(w, np.array((0.0, -3.75, 0.0)), _frame((0, -1, 0), (0, 0, -1)), 0.0, (EMER, EMER_L, EMER_D))

    # ---- the lash: serpent vertebrae shrinking as it coils over, acid light burning between them
    N = 22
    secs = [0.98 - 0.6 * (i / (N - 1)) ** 0.9 for i in range(N)]
    gaps = [0.06 + 0.22 * s for s in secs]
    S = sum(secs) + sum(gaps)
    p = np.array((0.0, 3.55, 0.0))
    pts, frames = [], []
    s_acc = 0.0

    def theta(s):
        """The lash rises, arcs over forward and down, and the head rears to face forward again."""
        u = max(0.0, min(1.0, s / S))
        return math.radians(280.0 * u ** 1.6 - 2000.0 * max(0.0, u - 0.7) ** 2)

    def tangent(s):
        th = theta(s)
        sway = 0.22 * math.cos(math.pi * s / S * 1.3)
        return np.array((sway, math.cos(th), -math.sin(th)))

    def outer(s):
        th = theta(s)
        return np.array((0.0, math.sin(th), math.cos(th)))

    def advance(p, s, ds, k=6):
        for j in range(k):
            t = tangent(s + ds * (j + 0.5) / k)
            p = p + t / np.linalg.norm(t) * ds / k
        return p
    for i in range(N):
        g = gaps[i]
        a = advance(p, s_acc, g)  # the gap before this vertebra
        s0 = s_acc + g
        b = advance(a, s0, secs[i])
        sm = s0 + secs[i] / 2
        pts.append((p, a, b, s_acc, s0))
        frames.append(_frame(b - a, outer(sm)))
        p, s_acc = b, s0 + secs[i]
    tip_pos, tip_s = p, s_acc

    for i in range(N):
        gp, a, b, sg, s0 = pts[i]
        m = frames[i]
        sec = secs[i]
        inf = (sec - 2) / 2
        mid = (a + b) / 2
        v = fbox(w, mid, m, (-sec / 2, -sec / 2, -sec / 2), (2, 2, 2), SC, inflate=inf)

        def vert_paint(f, P, q, x, y, i=i):
            if f in SIDES_X:  # the flanks: scales, an acid seam zig-zagging along between their rows
                zz = 3 + (1 if (x // 2) % 2 else 0)
                if y == zz:
                    return Glow(ACID if x % 3 else ACID_L)
                return _scale_px(x, y, i * 2, 1)
            if f == "back":  # the dorsal ridge
                if x in (3, 4):
                    return SC_L if y < 4 else SC_M
                return _scale_px(x, y, i, 0)
            if f == "front":  # belly plates
                if y in (0, 4):
                    return Glow(ACID_D)
                return BELLY_L if y in (1, 5) else BELLY
            # the vertebra's ends, seen in the gaps: bone ringed with acid light
            r = max(abs(x - 3.5), abs(y - 3.5))
            return Glow(ACID_L) if r < 1.5 else Glow(ACID) if r < 2.5 else SC_D
        _paint(v, vert_paint)
        # the joint: a knot of acid light bridging the gap before this vertebra
        jm = frames[i - 1] if i else _frame((0, 1, 0), (0, 0, 1))
        jc = (gp + a) / 2
        js = max(0.3, 0.62 * sec)
        jn = fbox(w, jc, jm, (-js / 2, -js / 2, -js / 2), (1, 1, 1), ACID, inflate=(js - 1) / 2, glow=True)
        _paint(jn, lambda f, P, q, x, y: ACID_W if (x in (1, 2) and y in (1, 2)) else ACID_L if (x + y) % 2 else ACID)
        # dorsal spines raked back towards the handle, venom-tipped; small barbs on the flanks of every other
        if i < N - 3:
            ln = 0.55 + 0.75 * sec
            spm = m @ _axis_rot((1, 0, 0), 118)  # out of the back, leaning back down the lash
            base = mid + m @ np.array((0.0, 0.0, sec / 2 - 0.08))
            spike(w, base, _euler(spm), ln, 0.07 + 0.18 * sec,
                  lambda f, u, x, y: Glow(ACID_L) if u > 0.82 else
                  (_ramp([(0, SPINE), (0.6, SPINE_L), (0.82, ACID_D)], u) if f in ("right", "front") else SPINE))
        if i % 2 == 0 and 2 <= i < N - 4:
            for sx in (-1, 1):
                bm = m @ _axis_rot((0, 0, 1), -112 * sx)
                spike(w, mid + m @ np.array((sx * (sec / 2 - 0.05), 0.0, 0.0)), _euler(bm), 0.3 + 0.5 * sec,
                      0.05 + 0.1 * sec,
                      lambda f, u, x, y: Glow(ACID) if u > 0.8 else SPINE_L if f in ("right", "front") else SPINE)

    # ---- the serpent's head at the tip: jaws open, fangs bared, venom dripping
    tm = _frame(tangent(tip_s), outer(tip_s))  # +Y forward along the snout, +Z its crown
    mouth, fangs = serpent_head(w, tip_pos - tm @ np.array((0, 0.1, 0)), tm, 30.0, (ACID, "#f6ff9a", ACID_D))
    # the venom: drops hanging from the fangs, falling
    for k, d in enumerate(fangs):
        for j, (dy, sz) in enumerate(((-0.3, 0.3), (-0.95, 0.22))):
            c = vbox(w, (d[0] - sz / 2, d[1] + dy - sz / 2 - 0.15 * k, d[2] - sz / 2), (1, 1, 1), ACID,
                     inflate=(sz - 1) / 2, glow=True)
            _paint(c, lambda f, P, q, x, y: ACID_W if (x, y) == (1, 1) else ACID_L if y < 2 else ACID)
    w.tip = tuple(round(float(v), 3) for v in mouth)
    return w


# ------------------------------------------------------------------ icons
def tsukuyomi_icon():
    """The katana in the inventory: an indigo hilt wrapped in diamonds, a silver crescent guard with its
    moonstone, and a long pale blade bending back towards the point, its hamon burning icy blue, frost on
    its back."""
    s = Sprite()
    s.px(0, 15, SILVER_L).px(1, 15, ICE)  # the kashira, a glint of the tassel
    for i in range(4):  # the hilt: indigo silk with pale diamonds of same
        x, y = 1 + i, 14 - i
        s.px(x, y, SAME if i % 2 else IND_L).px(x + 1, y, IND_D if i % 2 else IND)
    s.stamp(["..L", ".mS", "LS."], {"L": SILVER_L, "S": SILVER, "m": MSTONE_B}, 3, 10)  # the crescent guard
    s.px(2, 10, SILVER_D)
    for i in range(10):
        x, y = 5 + i, 10 - i
        if i >= 8:
            x -= 1 if i == 9 else 0  # the point bends back
        s.px(x, y, MOON_W if i % 2 else MOON_L)  # the back, rimed white
        s.px(x + 1, y, ICE if i % 3 != 1 else ICE_L)  # the hamon's glow over the edge
        if i % 3 == 0 and i < 8:
            s.px(x + 1, y + 1, MOON_M)
    s.px(14, 0, MOON_W)
    for x, y in ((6, 8), (9, 5)):  # frost crystals on the back
        s.px(x, y, ICE_L)
    return s.outline().img


def echidna_icon():
    """The whip in the inventory: a snake-coiled handle bound in gold, the lash of scaled vertebrae rising
    and arcing over, glowing green at its seams, to a fanged serpent's head dripping venom."""
    s = Sprite()
    for i in range(4):  # the handle, a green coil wound round it
        x, y = 1 + i, 14 - i
        s.px(x, y, SC_M).px(x + 1, y, SC_D)
        if i % 2 == 0:
            s.px(x + 1, y, ACID)
    s.px(0, 15, AGOLD).px(1, 15, EMER)  # the pommel's emerald eye
    s.px(5, 10, AGOLD_L).px(6, 10, AGOLD).px(5, 11, AGOLD_D)
    # the lash: an arc from the collar up and over to the right, thinning
    cx, cy, r = 9.6, 6.6, 4.6
    pts = []
    for k in range(60):
        a = math.radians(215 - 245 * k / 59)
        pts.append((int(round(cx + r * math.cos(a))), int(round(cy - r * math.sin(a)))))
    seen = []
    for p in pts:
        if p not in seen:
            seen.append(p)
    for j, (x, y) in enumerate(seen):
        s.px(x, y, ACID if j % 3 == 1 else SC_L if j % 3 == 0 else SC_M)
        if j < len(seen) * 0.55:  # thicker towards the handle
            s.px(x + (-1 if x < cx else 1), y + (-1 if y < cy else 0), SC_D)
    s.stamp([
        "hHHH.",
        "HHeHH",
        ".jjjf",
        "..f.d",
        "....d",
    ], {"h": SC_L, "H": SC_M, "e": ACID_W, "j": ACID, "f": FANG, "d": ACID_L}, 11, 9)
    return s.outline().img


WEAPONS = {"tsukuyomi_blade": tsukuyomi_blade, "echidna_lash": echidna_lash}
ICONS = {"tsukuyomi_blade": tsukuyomi_icon, "echidna_lash": echidna_icon}
