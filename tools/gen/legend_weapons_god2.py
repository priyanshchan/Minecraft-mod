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
from icons import Sprite, sprite16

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
BLADE_Z0 = -1.05  # the back of the blade at its root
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
        return 2.15
    if s <= sk:
        return 2.15 - 0.32 * s / sk
    u = min(1.0, (s - sk) / (L - sk))
    return 1.83 * (1 - u ** 2.1) ** 0.62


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


CRYSTALS = [  # (s along the back, size, tilt back from it, tilt aside)
    (2.0, 1.0, 34, 0), (2.35, 0.7, 62, 18), (1.75, 0.55, 16, -20), (4.5, 0.85, 42, -8), (4.8, 0.5, 66, 14),
    (7.3, 0.75, 32, 10), (7.6, 0.45, 58, -14), (10.2, 0.6, 44, 0), (12.8, 0.5, 36, -10), (15.1, 0.4, 50, 8),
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
            return Glow(ICE_L)
        if e < h:  # the hardened edge: frosted white, ashi of light running down to the edge, bright nie
            if abs(((s + 0.3) % 0.85) - 0.42) < 0.09 and e > 0.22:
                return mix(ICE_L, MOON_L, 0.3)
            if _hash(int(s * 5.7), int(e * 5), 3) > 0.94:
                return Glow(ICE_W)
            return mix(MOON_L, MOON_W, 0.5 * (1 - e / h))
        if e < h + 0.26:  # the blue haze of the hamon
            return mix(MOON, ICE, 0.45)
        # the ji: moon-steel darkening towards the shinogi, with a faint wood-grain hada
        g = math.sin(s * 3.1 + 2.2 * math.sin(d * 4.0 + s * 0.7))
        t = max(0.0, min(1.0, (d - 0.6) / max(0.1, W - h - 0.85)))
        col = shade(mix(MOON_M, MOON, 0.25 + 0.75 * t), 1.0 + 0.04 * g)
        # the crescent moon engraved near the root
        if _crescent(s - 1.55, d - 1.15, 0.4):
            return Glow(ICE_W)
        if _crescent(s - 1.55, d - 1.15, 0.5) or abs(s - 1.55) + abs(d - 1.15) < 0.62 and \
                _crescent(s - 1.55, d - 1.15, 0.47):
            return MOON_D
        for ss, dd in ((2.45, 1.0), (2.75, 1.3), (2.35, 1.45)):  # three stars beside it
            if abs(s - ss) < 0.1 and abs(d - dd) < 0.1:
                return Glow(ICE_W)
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
    for s0, size, tilt, side in CRYSTALS:
        P, dv = spine.at(s0)
        base = math.degrees(math.atan2(-dv[1], dv[0]))
        seg = 2 if size >= 0.7 else 1
        limb(w, (0, P[0], P[1] + 0.15), [(base + tilt, 0, side)], seg, 1, -0.1, 0.12 + 0.26 * size, 0.02, ice_col,
             overlap=0.15)

    # ---- the habaki: a silver collar round the root of the blade, hatched with fine diagonal lines
    hb = vbox(w, (-0.4, 4.2, -1.37), (1, 1, 3), SILVER, inflate=-0.1)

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
        if f in SIDES_X and abs(x - 6) <= 1 and y in (1, 2):
            return Glow(ICE_W) if (x, y) == (6, 1) else SILVER_L
        return col
    _paint(hb, habaki)

    # ---- seppa and the crescent-moon tsuba
    TY0, TH = 3.2, 0.6  # the tsuba's lower face and thickness
    for y0 in (TY0 - 0.2, TY0 + TH):
        sp = vbox(w, (-0.6, y0, -1.6), (2, 1, 4), SILVER, inflate=-0.4)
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
    tk = vbox(w, (-0.65, -4.5, -0.65), (1, 7, 1), IND, inflate=0.15)

    def tsuka(f, p, q, x, y):
        if f in ("top", "bottom"):
            return IND_D
        P = 6.0  # texels per diamond
        v = (y + 1) % P - P / 2 + 0.5
        u = x - 2
        dia = abs(u) / 2.6 + abs(v) / (P / 2)
        # the crossing bands of silk: they twist, lit on one edge
        if dia < 0.62:
            return SAME if _hash(x, y, len(f)) > 0.35 else SAME_D  # the same showing through (hishigami)
        if dia < 0.85:
            return IND_DD
        side = (u > 0) == (v > 0)
        col = IND_L if side and dia < 1.15 else IND if side else IND_D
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
    a = np.array((0.0, -5.2, 0.05))
    rx = -160.0
    cc = vbox(w, (a[0] - 0.12, a[1], a[2] - 0.12), (1, 2, 1), IND_L, inflate=-0.38, rotation=(rx, 0, 0),
              pivot=tuple(a))
    _paint(cc, lambda f, p, q, x, y: IND_L if (x + y) % 2 else ICE_D)
    B = a + _rot_matrix(rx, 0, 0) @ np.array((0.0, 1.24, 0.0))
    bead = vbox(w, (B[0] - 0.3, B[1] - 0.45, B[2] - 0.3), (1, 1, 1), MSTONE, inflate=-0.2, glow=True)
    _paint(bead, lambda f, p, q, x, y: MSTONE_L if (x, y) == (1, 1) else MSTONE_B if x > 1 else MSTONE)
    ts = vbox(w, (B[0] - 0.35, B[1] - 2.15, B[2] - 0.35), (1, 2, 1), ICE, inflate=-0.15, rotation=(-10, 0, 0),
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


WEAPONS = {"tsukuyomi_blade": tsukuyomi_blade}
ICONS = {}
