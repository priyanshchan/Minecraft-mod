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
MOON_DD, MOON_D, MOON_M, MOON, MOON_L, MOON_W = "#1d2438", "#36425e", "#6b7c9e", "#aebcd6", "#dbe5f4", "#f7faff"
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


def _frost_fern(s, d, seed):
    """Fronds of frost growing out from the back of the blade: a stem slanting forward and up with short
    side branches. Returns 0 (none), 1 (rime) or 2 (bright stem)."""
    for k in range(10):
        s0 = 0.7 + k * 1.05 + 0.4 * _hash(k, seed)
        reach = 0.55 + 0.22 * _hash(k, seed, 3) - 0.025 * k
        if reach < 0.2:
            continue
        # the stem: from the back (d = 0) at s0, slanting up as it grows towards the edge
        ds = s - s0
        along = d
        if along < 0 or along > reach:
            continue
        stem = 0.55 * along
        if abs(ds - stem) < 0.09:
            return 2
        # branches off the stem, both ways, at 45 degrees, shorter towards its end
        for j in range(1, 4):
            bd = reach * j / 4.2
            if along < bd:
                continue
            bl = (reach - bd) * 0.5
            dd = along - bd
            if dd <= bl and (abs(ds - (stem - 0.55 * dd + dd)) < 0.08 or abs(ds - (0.55 * bd - dd * 0.9)) < 0.08):
                return 1
    return 0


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
        if e < 0.13:
            return Glow(ICE_W) if _hash(int(s * 9), 5) > 0.55 else MOON_W
        if abs(e - h) < 0.1:
            return Glow(ICE_L if _hash(int(s * 11), int(e * 20)) > 0.3 else ICE)
        if e < h:  # the hardened edge: frosted white crystal (nie) with ashi of light running to the edge
            ph = (s * 1.25) % 1.0
            if ph < 0.09 and e > 0.24:
                return Glow(ICE)
            n = _hash(int(s * 7), int(e * 8), 3)
            if n > 0.88:
                return Glow(ICE_W)
            return mix(MOON_L, ICE_L, 0.25 + 0.3 * (1 - e / h)) if n > 0.3 else MOON_L
        # the ji: pale moon-steel with a fine wood-grain hada and a mist of light (utsuri) above the hamon
        g = math.sin(s * 3.1 + 2.2 * math.sin(d * 4.0 + s * 0.7)) * 0.5 + 0.5
        col = mix(MOON_M, MOON, 0.45 + 0.4 * g)
        if e < h + 0.3:
            col = mix(col, ICE_L, 0.35 * (1 - (e - h) / 0.3))
        if _hash(int(s * 8), int(d * 8), 7) > 0.93:
            col = Glow(mix(ICE_L, MOON_W, 0.5))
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
        fern = _frost_fern(s, d, 1 if f == "left" else 2)
        if fern == 2:
            return Glow(ICE_L)
        if fern == 1:
            return mix(ICE_L, MOON_W, 0.4)
        if d < 0.12:
            return MOON_M
        # dark mirror-polish with a groove (bo-hi) down its middle
        col = mix(MOON_DD, MOON_D, 0.5 + 0.5 * math.sin(s * 0.9 + d * 2))
        if 0.22 < d < 0.4 and 0.5 < s < BLADE_L - 3.6:
            col = mix(col, MOON_DD, 0.7) if d > 0.31 else mix(col, MOON_M, 0.3)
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
        limb(w, (0, P[0], P[1] + 0.15), [(base + tilt, 0, side)], seg, 1, -0.2, 0.1 + 0.2 * size, 0.02, ice_col,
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
    TY0, TH = 3.2, 0.75  # the tsuba's lower face and thickness
    for y0 in (TY0 - 0.2, TY0 + TH):
        sp = vbox(w, (-0.6, y0, -1.6), (2, 1, 4), SILVER, inflate=-0.4)
        _paint(sp, lambda f, p, q, x, y: SILVER_L if f == "top" else SILVER_D if f == "bottom" else
               (SILVER if x % 4 else SILVER_D))

    def in_tsuba(x, z):
        """The guard seen from above: a crescent moon round the blade, its horns sweeping forward to the edge
        side, joined by an oval plate round the tang; a moon-window cut through between them."""
        outer = x * x / 1.95 ** 2 + (z + 0.25) ** 2 / 2.05 ** 2 <= 1
        hole = x * x / 1.42 ** 2 + (z - 1.0) ** 2 / 1.55 ** 2 <= 1
        plate = x * x / 0.95 ** 2 + (z - 0.05) ** 2 / 1.5 ** 2 <= 1
        return outer and (not hole or plate)

    def tsuba_kind(x, z):
        """0 outside, 1 rim, 2 the moon's face, 3 the plate's indigo field."""
        if not in_tsuba(x, z):
            return 0
        if not all(in_tsuba(x + dx, z + dz) for dx, dz in ((0.22, 0), (-0.22, 0), (0, 0.22), (0, -0.22))):
            return 1
        plate = x * x / 0.75 ** 2 + (z - 0.05) ** 2 / 1.3 ** 2 <= 1
        return 3 if plate else 2

    def tsuba_paint(f, p, q, x, y):
        X, Z = p[0], p[2]
        if f in ("top", "bottom"):
            k = tsuba_kind(X, Z)
            if k <= 1:
                return SILVER_L if f == "top" and Z < 0.3 else SILVER if f == "top" else SILVER_D
            if k == 2:  # the moon's face: silver with soft craters
                n = math.sin(X * 5.1 + Z * 3.3) + math.sin(X * 2.3 - Z * 6.1)
                col = mix(SILVER, SILVER_L, 0.45 + 0.22 * n) if f == "top" else SILVER_D
                if _hash(int((X + 4) * 8), int((Z + 4) * 8), 4) > 0.88:
                    col = mix(col, SILVER_D, 0.6)
                return col
            if int((X + 3) * 8) % 2 == 0 and int((Z + 3) * 8) % 2 == 0:  # nanako: fine fish-roe dots
                return IND_L if f == "top" else IND
            return IND if f == "top" else IND_D
        return SILVER_L if y == 0 else SILVER if y == 1 else SILVER_D

    # strips across z, each fitted inside the shape by two boxes flush with its two sides (box sizes are
    # whole numbers, so one box seldom fits); the strips overlap, and their tops are painted alike
    zs = [-2.3 + 0.375 * k for k in range(12)]
    for z0 in zs:
        samp = [z0 + 0.75 * t / 6 for t in range(7)]
        inside = [all(in_tsuba(X / 40, z) for z in samp) for X in range(-80, 81)]
        runs, a = [], None
        for i, ok in enumerate(inside + [False]):
            if ok and a is None:
                a = i
            elif not ok and a is not None:
                runs.append(((a - 80) / 40, (i - 1 - 80) / 40))
                a = None
        for a, b in runs:
            span = b - a
            if span < 0.75:
                continue
            n = int(math.floor(span - 0.75 + 1e-6))
            wv = n + 0.75
            for x0 in ((a,) if span - wv < 0.05 else (a, b - wv)):
                c = vbox(w, (x0, TY0, z0), (n + 1, 1, 1), SILVER, inflate=-0.125)
                _paint(c, tsuba_paint)
    # the moonstone: a glowing cabochon in a silver bezel at the crescent's thick back, standing proud of
    # the guard above and below
    MZ = -1.85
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
