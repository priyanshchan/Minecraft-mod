"""v11.12 boss: Evil Lord Wrath, the Demon of Fury (all art is original).

A hulking red-black demon, built on the frame of `evil_lord_wrath` (monsters.demon): the same Rig call, so the same
bones, parents and pivots (root, body, head, rightArm, leftArm, rightLeg, leftLeg, weapon, offhand, rightWing,
leftWing), and the template's animations drive this model. No bones are added.

Slabs of muscle (a barrel chest, humped neck, thick arms and thighs) in blood-red hide scored by molten cracks,
molten plate over it (a furnace in the breast, spiked pauldrons, vambraces and greaves, a skull buckle and chains of
broken shackles), a snarling face with burning eyes, tusks and a maw of fire, great bull horns whose tips blaze,
a mane and tail of flame, hooves, short heavy bat wings held up and burning along their bones, and a giant flaming
cleaver of black iron. Glow is painted, as in monsters.py: ember and gold-white texels.
"""
from __future__ import annotations

import math
import random

import numpy as np

import companions
from modelkit import shade, mix, rgba
from companions import paint, toon, toon_metal, pixel_shade, hollow, sides, _rot
from monsters import Rig

KEY = "evil_lord_wrath"

HIDE = "#6a1618"
HIDE_D = "#3a0a0c"
PLATE = "#2e1c1e"
PLATE_L = "#4a2c2e"
EMBER = "#ff5a1a"
EMBER_L = "#ffd27a"
EMBER_D = "#8a1e0a"
FIRE = ("#fff0a0", "#ffb030", "#ff5a1a", "#a81808")
CRACK = (EMBER, EMBER_L, EMBER_D)
HORN = "#1a0c0c"
BONE = "#d8cdb2"
IRONC = "#2a2428"

# ------------------------------------------------------------------------------------------ shared kit
CLEAR = (0, 0, 0, 0)


class Grid:
    """A face painted in cells of half a unit (2 texels per unit at the chunky style), whatever the art style's
    resolution, so the pixel art keeps its size."""

    def __init__(self, p):
        self.p, self.img = p, p.img
        self.k = companions.R / 2.0
        self.W = max(1, int(round(p.img.width / self.k)))
        self.H = max(1, int(round(p.img.height / self.k)))

    def _span(self, i, n):
        a, b = int(round(i * self.k)), int(round((i + 1) * self.k))
        return range(max(0, a), min(n, max(b, a + 1)))

    def ok(self, x, y):
        return 0 <= x < self.W and 0 <= y < self.H

    def get(self, x, y):
        if not self.ok(x, y):
            return CLEAR
        return self.img.getpixel((min(self.img.width - 1, int(x * self.k)), min(self.img.height - 1, int(y * self.k))))

    def set(self, x, y, color):
        if self.ok(x, y):
            c = rgba(color) if isinstance(color, str) else tuple(color)
            for yy in self._span(y, self.img.height):
                for xx in self._span(x, self.img.width):
                    self.img.putpixel((xx, yy), c)
        return self

    def tint(self, x, y, color, t):
        if self.ok(x, y):
            for yy in self._span(y, self.img.height):
                for xx in self._span(x, self.img.width):
                    c = self.img.getpixel((xx, yy))
                    if c[3]:
                        self.img.putpixel((xx, yy), mix(c, color, t)[:3] + (c[3],))
        return self

    def solid(self, x, y):
        return self.get(x, y)[3] > 0

    def art(self, rows, pal, ox=0, oy=0):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != ".":
                    self.set(ox + i, oy + j, pal[ch])
        return self

    def hline(self, y, color, x0=0, x1=None):
        for x in range(x0, self.W if x1 is None else x1):
            self.set(x, y, color)
        return self

    def vline(self, x, color, y0=0, y1=None):
        for y in range(y0, self.H if y1 is None else y1):
            self.set(x, y, color)
        return self


def upseg(bone, base, w, length, d, rot, paint_fn=None, inflate=0.0):
    """A box standing on `base` (its bottom centre), turned about that point; returns it and its far end."""
    b = np.array(base, float)
    c = bone.cube((b[0] - w / 2, b[1], b[2] - d / 2), (w, length, d), inflate, rot, tuple(b))
    if paint_fn:
        paint_fn(c)
    return c, b + _rot(*rot) @ np.array([0, length - 0.35, 0])


def downseg(bone, top, w, length, d, rot, paint_fn=None, inflate=0.0):
    """A box hanging from `top` (its top centre), turned about that point; returns it and its far end."""
    t = np.array(top, float)
    c = bone.cube((t[0] - w / 2, t[1] - length, t[2] - d / 2), (w, length, d), inflate, rot, tuple(t))
    if paint_fn:
        paint_fn(c)
    return c, t + _rot(*rot) @ np.array([0, -length + 0.35, 0])


def cracks(g, rnd, n, color, core, halo):
    """Crooked glowing cracks running down a face, a dim halo each side, hot cores here and there."""
    lit = set()
    for _ in range(n):
        x, y, dx = rnd.randrange(g.W), rnd.randrange(g.H), rnd.choice((-1, 1))
        path = []
        for _k in range(rnd.randint(4, max(5, g.H * 2 // 3))):
            if not g.ok(x, y):
                break
            path.append((x, y))
            y += 1
            if rnd.random() < 0.45:
                x += dx
            if rnd.random() < 0.2:
                dx = -dx
        for x, y in path:
            for hx, hy in ((x - 1, y), (x + 1, y)):
                if (hx, hy) not in lit and g.solid(hx, hy):
                    g.tint(hx, hy, halo, 0.5)
        for i, (x, y) in enumerate(path):
            if g.solid(x, y):
                g.set(x, y, core if i % 5 == 2 else color)
                lit.add((x, y))


def pits(g, rnd, dark, n):
    for _ in range(n):
        x, y = rnd.randrange(g.W), rnd.randrange(g.H)
        for dx, dy in ((0, 0), (1, 0), (0, 1)):
            if rnd.random() < 0.7 and g.solid(x + dx, y + dy):
                g.tint(x + dx, y + dy, dark, 0.55)


def skin(c, color, pal, seed=0, density=1.0, facet="#ffffff", ft=0.0):
    """Hide split by glowing cracks (pal = (crack, core, halo))."""
    toon(c, color)
    rnd = random.Random(seed * 977 + 13)
    for f in sides(c):
        with paint(f) as p:
            g = Grid(p)
            if ft:
                for _ in range(max(1, g.W * g.H // 24)):
                    x, y, dx = rnd.randrange(g.W), rnd.randrange(g.H), rnd.choice((-1, 1))
                    for k in range(rnd.randint(1, 3)):
                        g.tint(x + k * dx, y + k, facet, ft)
            n = g.W * g.H / 110 * density
            n = int(n) + (1 if rnd.random() < n - int(n) else 0)
            cracks(g, rnd, n, *pal)
    return c


def plate(c, base, trim=None, pal=None, seed=0, density=0.0, slits=False):
    """Metal plate, pitted; `density` of molten cracks (pal = (crack, core, halo)); `slits` a molten seam."""
    toon_metal(c, base, trim)
    rnd = random.Random(seed * 31 + 7)
    for f in sides(c) + [c.top]:
        with paint(f) as p:
            g = Grid(p)
            pits(g, rnd, "#07060a", max(1, g.W * g.H // 40))
            if pal and density and f is not c.top:
                n = g.W * g.H / 90 * density
                n = int(n) + (1 if rnd.random() < n - int(n) else 0)
                cracks(g, rnd, n, *pal)
            if pal and slits and f in sides(c) and g.H >= 6 and g.W >= 4:
                y = g.H // 2
                for x in range(1, g.W - 1):
                    if x % 3:
                        g.set(x, y, pal[0] if x % 3 == 1 else pal[1])
                        g.set(x, y + 1, pal[2])
    return c


def trimmed(c, edge, which=("top", "bottom")):
    """A thin glowing/gold rim along the top and/or bottom of the side faces."""
    for f in sides(c):
        with paint(f) as p:
            g = Grid(p)
            if "top" in which:
                g.hline(0, edge)
            if "bottom" in which:
                g.hline(g.H - 1, shade(edge, 0.7) if isinstance(edge, str) else edge)
    return c


def cloth(c, color, trim, burn=None, seed=0, tatter=3, top_trim=True, holes=0):
    """A ragged heavy cloth: folds, a trim, a torn hem (rimmed with `burn` light if given)."""
    toon(c, color)
    rnd = random.Random(seed * 17 + 5)
    for f in sides(c):
        with paint(f) as p:
            g = Grid(p)
            W, H = g.W, g.H
            for x in range(W):
                k = (x + seed) % 4
                if k in (0, 3):
                    for y in range(H):
                        g.tint(x, y, "#000000" if k == 0 else "#ffffff", 0.22 if k == 0 else 0.08)
            if top_trim and H >= 6:
                for x in range(W):
                    g.set(x, 1, mix(trim, "#ffffff", 0.15)).set(x, 2, shade(trim, 0.7))
            if f in (c.front, c.back) and holes:
                for _ in range(holes):
                    hx, hy = rnd.randrange(1, max(2, W - 2)), rnd.randrange(H // 2, max(H // 2 + 1, H - 3))
                    g.set(hx, hy, CLEAR).set(hx + 1, hy, CLEAR)
                    if burn:
                        for ex, ey in ((hx - 1, hy), (hx + 2, hy), (hx, hy - 1), (hx + 1, hy + 1)):
                            if g.solid(ex, ey):
                                g.set(ex, ey, burn)
            for x in range(W):
                cut = rnd.randint(0, tatter * 2) if rnd.random() < 0.75 else 0
                for k in range(cut):
                    g.set(x, H - 1 - k, CLEAR)
                if g.solid(x, H - 1 - cut):
                    g.set(x, H - 1 - cut, burn if burn and rnd.random() < 0.6 else shade(color, 0.55))
    return c


def horn_paint(base, tip, g0, g1, glow_tip=None, rings=True, ring_dark=0.3):
    def fn(c):
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, base, tip=tip, grad=(g0, g1), span=1.6)
                g = Grid(p)
                if rings and f in sides(c) and g.H >= 4:
                    for y in range(1, g.H, 3):
                        for x in range(g.W):
                            g.tint(x, y, "#000000", ring_dark)
                if glow_tip and f is not c.bottom:
                    for x in range(g.W):
                        g.set(x, 0, mix(glow_tip, "#ffffff", 0.5) if f is c.top else glow_tip)
                        if f is not c.top:
                            g.tint(x, 1, glow_tip, 0.6)
    return fn


def horn(bone, base, parts, color, tip, glow=None, rings=True):
    """A horn of boxes standing end to end; parts = (w, length, d, rotation)."""
    total = sum(q[1] for q in parts)
    done, point = 0, np.array(base, float)
    out = []
    for i, (w, length, d, rot) in enumerate(parts):
        g0, g1 = done / total, (done + length) / total
        c, point = upseg(bone, point, w, length, d, rot, horn_paint(color, tip, g0, g1, glow if i == len(parts) - 1 else None, rings))
        out.append(c)
        done += length
    return out


def thorn(bone, base, length, rot, color, tip, w=1, inflate=-0.15):
    def fn(c):
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, tip, tip=color, grad=(0.0, 1.0), span=1.4, metal=True)
    return upseg(bone, base, w, length, w, rot, fn, inflate=inflate)[0]


def flame_face(p, pal, rnd):
    """A flame silhouette on a face: pointed at the top, hot at the base and centre, licking edges."""
    g = Grid(p)
    W, H = g.W, g.H
    core, hot, mid, out = pal
    for y in range(H):
        t = y / max(1, H - 1)
        prof = min(1.0, 0.1 + t * 1.3) ** 0.85
        hw = max(0.5, (W / 2) * (prof + rnd.uniform(-0.14, 0.12)))
        for x in range(W):
            d = abs(x + 0.5 - W / 2)
            if d > hw + 0.01:
                g.set(x, y, CLEAR)
            else:
                dd = d / (W / 2)
                heat = 0.2 + 0.6 * t - 0.55 * dd + rnd.uniform(-0.08, 0.08)
                g.set(x, y, core if heat > 0.72 else hot if heat > 0.5 else mid if heat > 0.27 else out)


def flame_blade(bone, base, w, length, rot, pal, seed=0, d=1):
    """A tongue of flame standing on `base`, its tip along +y (hang it with rot z = 180)."""
    rnd = random.Random(seed * 7 + 1)

    def fn(c):
        for f in c.faces:
            with paint(f) as p:
                if f in (c.front, c.back):
                    flame_face(p, pal, rnd)
                elif f is c.top:
                    p.fill(pal[3])
                elif f is c.bottom:
                    p.fill(pal[0])
                else:
                    pixel_shade(p, pal[2], tip=pal[3], grad=(0.0, 1.0), span=0.6, base=0.4, edge=0.1)
                    g = Grid(p)
                    for y in range(g.H):
                        if y > g.H * 0.6:
                            for x in range(g.W):
                                g.set(x, y, pal[1])
    return upseg(bone, base, w, length, d, rot, fn, inflate=-0.1)[0]


def crystal(bone, base, w, length, rot, pal, d=None):
    """A faceted crystal standing on `base`: a pointed prism, a glowing core down its middle (pal = dark, mid, light, core)."""
    dk, md, lt, core = pal
    d = d or w

    def fn(c):
        for f in c.faces:
            with paint(f) as p:
                g = Grid(p)
                W, H = g.W, g.H
                if f in sides(c):
                    for y in range(H):
                        for x in range(W):
                            u = (x + 0.5) / W
                            col = lt if u < 0.34 else md if u < 0.68 else dk
                            g.set(x, y, col)
                    mx = W // 2
                    for y in range(2, H):
                        g.set(mx, y, core)
                        if W > 3:
                            g.set(mx - 1 if W % 2 == 0 else mx + 1, y, mix(core, md, 0.5))
                    # the tip tapers to a point
                    for y in range(min(3, H)):
                        for x in range(W):
                            if abs(x + 0.5 - W / 2) > (y + 0.6) * W / 6:
                                g.set(x, y, CLEAR)
                elif f is c.top:
                    p.fill(core)
                else:
                    p.fill(dk)
    return upseg(bone, base, w, length, d, rot, fn, inflate=-0.05)[0]


def claw_seg(bone, base, length, rot, base_col, tip_col, w=1, glow=None):
    def fn(c):
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, base_col, tip=tip_col, grad=(0.0, 1.0), span=1.2)
                if glow and f in sides(c):
                    g = Grid(p)
                    g.set(g.W // 2, 0, glow)
    return downseg(bone, base, w, length, w, rot, fn, inflate=-0.12)[0]


def membrane(sheet, rnd, j, top, bot, vein, rim, rimd, amp=4, holes=2, tongue=False):
    """A wing membrane: veins of light, a ragged trailing edge rimmed with light, holes burnt through. The front and
    back are painted as mirror images so the holes go right through."""
    W, H = int(sheet.size[0] * 2), int(sheet.size[1] * 2)
    hl = [(rnd.randrange(3, max(4, W - 4)), rnd.randrange(H // 3, max(H // 3 + 1, H - 5)), rnd.choice((1, 2))) for _ in range(holes)]
    if tongue:  # sharp flame tongues
        cuts = [int(amp * 2 * abs(math.sin((x + j) * math.pi / 3.0)) * (0.6 + 0.4 * math.sin(math.pi * (x + 0.5) / W))) + rnd.randint(0, 1)
                for x in range(W)]
    else:
        cuts = [int((amp - 1 + j % 2) * 2 * math.sin(math.pi * (x + 0.5) / W)) + (rnd.randint(0, 2) if 0 < x < W - 1 else 0)
                for x in range(W)]
    veins = [rnd.randrange(1, W - 1) for _ in range(2)]
    for f in sheet.faces:
        with paint(f) as p:
            if f not in (sheet.front, sheet.back):
                p.clear()
                continue
            pixel_shade(p, top, tip=bot, grad=(0.0, 1.0), span=1.2, edge=0.3)
        mirror = f is sheet.back
        with paint(f) as p:
            g = Grid(p)
            for vx in veins:
                x = W - 1 - vx if mirror else vx
                for y in range(H // 3, H):
                    g.tint(x, y, vein, 0.25 + 0.5 * (y / H))
            for hx, hy, r in hl:
                x = W - 1 - hx if mirror else hx
                for dy in range(-r - 1, r + 2):
                    for dx in range(-r - 1, r + 2):
                        d2 = dx * dx + dy * dy
                        if d2 <= r * r:
                            g.set(x + dx, hy + dy, CLEAR)
                        elif d2 <= (r + 1) * (r + 1) and g.solid(x + dx, hy + dy):
                            g.set(x + dx, hy + dy, rim if dy > 0 else rimd)
            for x in range(W):
                xx = W - 1 - x if mirror else x
                for kk in range(cuts[x]):
                    g.set(xx, kk, CLEAR)
                if cuts[x] < H:
                    g.set(xx, cuts[x], rim if x % 2 else rimd)


def centred(model):
    """Bone.cube truncates sizes to whole units; here sizes are rounded and the box kept centred, so fractional
    sizes in the code below mean what they say (to the nearest unit)."""
    for bone in model.bones:
        def cube(origin, size, inflate=0.0, rotation=None, pivot=None, _orig=bone.cube):
            sz = [max(1, int(round(v))) for v in size]
            o = tuple(origin[i] + (size[i] - sz[i]) / 2 for i in range(3))
            return _orig(o, tuple(sz), inflate, rotation, pivot)
        bone.cube = cube



def muscle(c, seed, density=1.0):
    skin(c, HIDE, CRACK, seed, density, "#ff8a7a", 0.18)
    return c


# ------------------------------------------------------------------------------------------ the head
def build_head(rig):
    head, sk, top = rig.head, rig.skull, rig.top
    z0 = sk.origin[2]
    muscle(sk, 1, 0.6)
    sk.inflate = 0.5
    pal = {"k": "#120506", "d": HIDE_D, "E": EMBER, "Y": EMBER_L, "r": EMBER_D, "w": BONE, "h": HIDE}
    with paint(sk.front) as p:
        g = Grid(p)
        for sx in (False, True):
            f = (lambda x: g.W - 1 - x) if sx else (lambda x: x)
            for x, y in ((1, 4), (2, 5), (3, 5), (4, 6), (5, 6)):  # brows knotted down into a scowl
                g.set(f(x), y - 2, "#120506").set(f(x), y - 1, HIDE_D)
            for x in (2, 3, 4):  # eyes: burning slits
                g.set(f(x), 6, "#120506")
            g.set(f(2), 7, EMBER).set(f(3), 7, EMBER_L).set(f(4), 7, EMBER)
            g.set(f(5), 6, "#120506").set(f(3), 8, EMBER_D)
        g.set(6, 9, "#120506").set(7, 9, "#120506").set(6, 10, HIDE_D).set(7, 10, HIDE_D)  # nostrils
        g.hline(12, "#120506", 2, 12)
        g.hline(13, EMBER_D, 3, 11)
    brow = head.cube((-4, top + 4.6, z0 - 0.9), (8, 1.4, 2), 0.1)
    muscle(brow, 2, 0.0)
    with paint(brow.front) as p:
        g = Grid(p)
        g.hline(g.H - 1, HIDE_D)
        for x in range(g.W):
            if abs(x + 0.5 - g.W / 2) < 2:
                g.set(x, g.H - 1, "#120506")
    # the maw: a heavy underbite, the fire inside, tusks up to the cheeks, lower teeth
    jaw = head.cube((-3.6, top - 0.9, z0 - 1.9), (7.2, 3.0, 4.6), 0.15)
    muscle(jaw, 3, 0.2)
    with paint(jaw.front) as p:
        g = Grid(p)
        for x in range(1, g.W - 1, 2):
            g.set(x, 0, BONE).set(x, 1, BONE)
        g.hline(g.H - 1, HIDE_D)
    with paint(jaw.top) as p:
        g = Grid(p)
        for x in range(g.W):
            for y in range(g.H):
                g.set(x, y, EMBER_D if (x + y) % 3 else EMBER)
    for sx in (-1, 1):
        tk = head.cube((sx * 2.8 - 0.6, top + 0.2, z0 - 2.2), (1.2, 3.6, 1.2), 0.0, (-10, 0, sx * 12), (sx * 2.8, top + 0.2, z0 - 2.2))
        for f in tk.faces:
            with paint(f) as p:
                pixel_shade(p, BONE, tip="#8a7e66", grad=(1.0, 0.0), span=1.0)
        cb = head.cube((sx * 3.5 - 0.5, top + 1.0, z0 + 0.8), (1, 3.4, 2.6), 0.1, (0, 0, sx * -8), (sx * 3.5, top + 2, 0))
        muscle(cb, 4 + sx, 0.4)
    for sx in (-1, 1):  # swept ears
        upseg(head, (sx * 3.6, top + 3.5, 0.8), 1, 4.5, 2, (-68, 0, sx * 62), lambda c: muscle(c, 9, 0.2))
    # bull horns: thick out of the temples, sweeping out and forward, the tips ablaze
    for sx in (-1, 1):
        parts = [(3.2, 4, 3.2, (0, 0, sx * 78)), (2.6, 4, 2.6, (14, 0, sx * 50)), (2, 3.5, 2, (52, 0, sx * 30)), (1.4, 3, 1.4, (78, 0, sx * 10))]
        cs = horn(head, (sx * 3.4, top + 5.0, -0.6), parts, HORN, "#5a1410", None)
        # the horn's end point, for the flame
        pt = np.array((sx * 3.4, top + 5.0, -0.6))
        for (w, ln, d, rot) in parts:
            pt = pt + _rot(*rot) @ np.array([0, ln - 0.35, 0])
        flame_blade(head, tuple(pt), 3, 5, (80, 0, sx * 4), FIRE, 5 + (sx > 0))
        flame_blade(head, tuple(pt + np.array([sx * -0.4, 0.0, 0.0])), 2, 4, (30, 0, sx * 30), FIRE, 7 + (sx > 0))
    # a crest of black spines and a mane of fire down the back of the skull
    for k, (y, rx) in enumerate(((top + 5.6, -50), (top + 3.6, -62), (top + 1.6, -74))):
        upseg(head, (0, y, z0 + sk.size[2] - 0.2), 1.4, 3.5 - k * 0.5, 1.4, (rx, 0, 0), horn_paint(HORN, "#5a1410", 0, 1, EMBER))
    for k, x in enumerate((-3, -1.5, 0, 1.5, 3)):
        flame_blade(head, (x, top + 6.6, 2.0), 3, 5.5 - abs(x) * 0.5, (-30, 0, x * 7), FIRE, 10 + k)


# ------------------------------------------------------------------------------------------ the body
def build_body(rig):
    body = rig.body
    top, lt = rig.top, rig.leg_top
    muscle(rig.torso, 11, 1.0)
    # the barrel chest and the hump of the neck, slabs of muscle
    ch = body.cube((-5.6, 18.6, -3.7), (11.2, 8.4, 7.4), 0.0)
    muscle(ch, 12, 1.2)
    with paint(ch.front) as p:
        g = Grid(p)
        g.vline(g.W // 2, HIDE_D, 3, 12)
        for y in (13, 16):
            g.hline(y, HIDE_D, 1, g.W - 1)
    for sx in (-1, 1):
        pec = body.cube((sx * 2.9 - 2.5, 21.6, -4.6), (5, 4.6, 1.6), 0.15, (0, 0, sx * -4), (sx * 2.9, 24, -4))
        muscle(pec, 13 + sx, 0.4)
    hump = body.cube((-5.2, 22.6, -0.4), (10.4, 4.8, 6.2), 0.2, (8, 0, 0), (0, 24, 2))
    muscle(hump, 15, 1.0)
    for k, x in enumerate((-3.6, -1.2, 1.2, 3.6)):  # a ridge of bone spines down the back
        horn(body, (x, 26.5, 3.8), [(1.6, 3 + (k % 2), 1.6, (-60, 0, x * 3))], HORN, "#5a1410", EMBER)
    ab = body.cube((-4.6, 14.6, -3.4), (9.2, 4.4, 6.8), 0.0)
    muscle(ab, 16, 0.8)
    with paint(ab.front) as p:
        g = Grid(p)
        g.vline(g.W // 2, HIDE_D)
        for y in (2, 5):
            g.hline(y, HIDE_D)
    # molten plate: a cuirass of two slabs with a furnace between them, its grille alight
    for sx in (-1, 1):
        pl = body.cube((sx * 3.0 - 2.6, 20.4, -5.1), (5.2, 6.2, 1.4), 0.0, (0, sx * -7, sx * 3), (sx * 3.0, 23.5, -4.4))
        plate(pl, PLATE, EMBER_D, CRACK, 20 + sx, 1.0)
        with paint(pl.front) as p:
            g = Grid(p)
            g.hline(g.H - 1, EMBER).hline(g.H - 2, EMBER_D)
            g.vline(0 if sx > 0 else g.W - 1, EMBER_D)
        pl2 = body.cube((sx * 3.4 - 2.6, 18.2, -4.7), (5.2, 2.4, 1.2), 0.0, (0, sx * -5, 0), (sx * 3.4, 19.4, -4.2))
        plate(pl2, PLATE_L, EMBER_D, CRACK, 22 + sx, 0.5)
    fu = body.cube((-1.5, 19.6, -5.0), (3, 6, 1.2), 0.0)
    plate(fu, IRONC, EMBER_D)
    with paint(fu.front) as p:
        g = Grid(p)
        for y in range(1, g.H - 1):
            for x in range(1, g.W - 1):
                g.set(x, y, EMBER_L if (x == g.W // 2 and y % 2) else EMBER if y % 2 else "#120506")
    for sx in (-1, 1):
        for k in range(3):  # bolts and spikes along the plates' edge
            thorn(body, (sx * (5.8 + 0.2 * k), 22.0 + k * 1.5, -4.2), 2.5 - k * 0.4, (-20, 0, sx * -70), PLATE_L, EMBER)
    gor = body.cube((-4.6, 26.2, -3.4), (9.2, 2.2, 6.8), 0.2)
    plate(gor, PLATE, EMBER_D, CRACK, 24, 0.5)
    hollow(gor)
    # the belt, a great skull buckle, hanging chains of broken shackles, tassets
    belt = body.cube((-5.4, 13.4, -3.6), (10.8, 2.0, 7.2), 0.0)
    plate(belt, PLATE, EMBER_D, CRACK, 25, 0.3)
    hollow(belt)
    sk = body.cube((-2, 11.6, -4.7), (4, 4, 1.4), 0.0)
    toon(sk, BONE)
    with paint(sk.front) as p:
        g = Grid(p)
        g.art(["..XXXX..", ".XXXXXX.", "XXXXXXXX", "XEEXXEEX", "XEYXXYEX", "XXXKKXXX", ".XXXXXX.", "..XKXK.."],
              {"X": BONE, "E": EMBER, "Y": EMBER_L, "K": "#120506"})
    for sx in (-1, 1):
        for k, (x, z) in enumerate(((sx * 4.4, -3.9), (sx * 5.4, -1.0), (sx * 5.0, 2.2))):
            y = 13.4
            for j in range(3 + (k == 1)):
                ln = body.cube((x - 0.5, y - 2, z - 0.5), (1, 2, 1), -0.2 if j % 2 else -0.1, (0, 0, (j % 2) * 10 - 5), (x, y, z))
                for f in ln.faces:
                    with paint(f) as p:
                        p.fill(shade(IRONC, 1.7 if j % 2 else 1.4))
                y -= 1.55
            sh = body.cube((x - 1, y - 1.4, z - 1), (2, 1.6, 2), -0.1)
            toon_metal(sh, PLATE_L, EMBER_D)  # the broken shackle's ring, still hot
            with paint(sh.front) as p:
                Grid(p).hline(0, EMBER)
        ts = body.cube((sx * 4.3 - 1.5, 6.4, -3.8), (3, 7.4, 1.2), 0.0, (-5, 0, sx * 6), (sx * 4.3, 14, -3.4))
        plate(ts, PLATE, EMBER_D, CRACK, 26 + sx, 0.8)
        hollow(ts)
    lo = body.cube((-2.2, 4.4, -4.0), (4.4, 9.6, 1.0), 0.0, (-4, 0, 0), (0, 14, -3.6))  # a hide loincloth
    cloth(lo, HIDE_D, EMBER_D, EMBER, 3, 3, True)
    bk = body.cube((-6.4, 5.0, 2.0), (12.8, 9.0, 1.2), 0.0, (6, 0, 0), (0, 14, 2.6))
    cloth(bk, HIDE_D, EMBER_D, EMBER, 4, 4, True)
    # the tail: thick, ridged, curling up at the end into a flame
    point = np.array([0, 15.5, 3.0])
    parts = [(3.4, 5, 3.4, (60, 0, 0)), (3, 5, 3, (76, 0, -6)), (2.4, 4.5, 2.4, (94, 0, 5)), (1.8, 4, 1.8, (118, 0, 8))]
    for i, (w, ln, d, rot) in enumerate(parts):
        _c, nxt = downseg(body, point, w, ln, d, rot, lambda c, i=i: muscle(c, 30 + i, 0.8))
        if i < 3:
            thorn(body, tuple(point + np.array([0, 0.8, 0])), 2.4, (-40, 0, 0), HORN, "#5a1410", 1.2)
        point = nxt
    flame_blade(body, tuple(point + np.array([0, -0.6, 0.4])), 3, 8, (-25, 0, 0), FIRE, 40)
    flame_blade(body, tuple(point + np.array([0, -0.6, 0.4])), 2, 6, (-45, 0, 14), FIRE, 41)


# ------------------------------------------------------------------------------------------ the arms
def build_arms(rig):
    for k, (limb, sx) in enumerate(zip(rig.arm_l, (-1, 1))):
        bone = limb.bone
        muscle(rig.arms_c[k], 50 + k, 1.0)
        cx = limb.x0 + limb.w / 2
        out = limb.x0 if sx < 0 else limb.x0 + limb.w
        # biceps and the forearm's slab of muscle
        ua = bone.cube((cx - 2.8, 17.4, -2.8), (5.6, 6.8, 5.6), 0.0)
        muscle(ua, 52 + k, 1.4)
        fa = bone.cube((cx - 2.9, 10.6, -2.9), (5.8, 6.8, 5.8), 0.0)
        muscle(fa, 54 + k, 1.2)
        # the huge pauldron: a dome of molten plate, lames under it, a skull boss, three great spikes and fire
        rz = -sx * 10
        dome = bone.cube((cx - 4.2 + sx * 1.3, 22.8, -4.2), (8.4, 4.6, 8.4), 0.25, (0, 0, rz), (cx, 27, 0))
        plate(dome, PLATE, EMBER_D, CRACK, 60 + k, 1.2)
        with paint(dome.top) as p:
            g = Grid(p)
            g.hline(g.H // 2, EMBER_D, 1, g.W - 1)
        for j, (y, h, rzz) in enumerate(((21.0, 3, -sx * 18), (18.6, 3, -sx * 26))):
            lame = bone.cube((cx - 3.4 + sx * (0.8 + j * 0.3), y, -3.8 + j * 0.4), (6.4, h, 7.6 - j * 0.8), 0.15, (0, 0, rzz), (cx, 24.5, 0))
            plate(lame, PLATE_L if j else PLATE, EMBER_D, CRACK, 62 + k + j, 0.7)
            hollow(lame)
            trimmed(lame, EMBER, ("bottom",))
        for j, z in enumerate((-2.8, 0.0, 2.8)):
            horn(bone, (cx + sx * (3.4 + 0.4 * (j == 1)), 26.6, z), [(2, 3.2 + (j == 1) * 1.5, 2, (-z * 6, 0, sx * 46)), (1.2, 2.6, 1.2, (-z * 9, 0, sx * 22))], HORN, "#5a1410", EMBER)
        flame_blade(bone, (cx + sx * 1.4, 27.6, 0.0), 4, 6, (0, 0, sx * 14), FIRE, 64 + k)
        flame_blade(bone, (cx + sx * 2.6, 27.2, -2.4), 3, 4, (0, 0, sx * 26), FIRE, 66 + k)
        # the vambrace: plates strapped over the forearm, the broken shackle hanging off the wrist in a chain
        vb = bone.cube((cx - 2.9, 12.2, -2.9), (5.8, 5, 5.8), 0.35)
        plate(vb, PLATE, EMBER_D, CRACK, 68 + k, 1.0, slits=True)
        hollow(vb)
        trimmed(vb, EMBER, ("top", "bottom"))
        for j in range(3):
            thorn(bone, (out + sx * 0.3, 13.4 + j * 1.6, 0.0), 2.4, (0, 0, sx * 80), PLATE_L, EMBER)
        sh = bone.cube((cx - 3.0, 17.4, -3.0), (6, 1.6, 6), 0.3)
        toon_metal(sh, IRONC, EMBER_D)
        hollow(sh)
        with paint(sh.front) as p:
            g = Grid(p)
            g.hline(g.H - 1, EMBER)
        y = 17.4
        for j in range(3):  # shackle chain from the elbow
            ln = bone.cube((cx + sx * 3.2 - 0.5, y - 2, -0.5), (1, 2, 1), -0.15 if j % 2 else -0.05)
            for f in ln.faces:
                with paint(f) as p:
                    p.fill(shade(IRONC, 1.7 if j % 2 else 1.4))
            y -= 1.6
        # the fist, spiked knuckles
        fist = bone.cube((cx - 2.6, 9.0, -2.6), (5.2, 3.8, 5.2), 0.0)
        muscle(fist, 70 + k, 0.4)
        with paint(fist.front) as p:
            g = Grid(p)
            for x in range(1, g.W - 1, 3):
                g.vline(x, HIDE_D, 0, g.H - 3)
        kn = bone.cube((cx - 2.8, 10.0, -3.5), (5.6, 1.8, 1.2), 0.1)
        plate(kn, IRONC, EMBER_D)
        for j in range(4):
            thorn(bone, (cx - 2.1 + j * 1.4, 10.9, -3.8), 1.8, (-82, 0, 0), PLATE_L, EMBER)
        for j in range(3):  # black talons curled forward over the grip
            claw_seg(bone, (cx - 1.5 + j * 1.5, 9.2, -2.6), 2.2, (-35, 0, 0), HORN, "#5a1410", w=1.2)


# ------------------------------------------------------------------------------------------ the legs
def build_legs(rig):
    for k, (limb, sx) in enumerate(zip(rig.leg_l, (-1, 1))):
        bone = limb.bone
        muscle(rig.legs_c[k], 80 + k, 0.8)
        cx = limb.x0 + limb.w / 2
        ox = cx + sx * 0.35
        th = bone.cube((ox - 2.5, 7.6, -3.0), (5, 6.6, 6), 0.0)
        muscle(th, 82 + k, 1.2)
        calf = bone.cube((ox - 2.4, 2.4, -2.6), (4.8, 5.6, 5.2), 0.0)
        muscle(calf, 84 + k, 1.0)
        tas = bone.cube((ox - 2.6, 8.0, -3.4), (5.2, 4.8, 1.2), 0.1, (-6, 0, 0), (ox, 13, -3))
        plate(tas, PLATE, EMBER_D, CRACK, 86 + k, 0.9)
        hollow(tas)
        trimmed(tas, EMBER_D, ("bottom",))
        kc = bone.cube((ox - 2.2, 6.4, -3.6), (4.4, 3.2, 1.6), 0.1)  # knee guard, a spike in it
        plate(kc, PLATE_L, EMBER_D, CRACK, 88 + k, 0.5)
        thorn(bone, (ox, 8.0, -3.6), 3.4, (-70, 0, 0), HORN, EMBER, 1.6)
        gv = bone.cube((ox - 2.6, 2.0, -2.8), (5.2, 4.6, 5.6), 0.15)
        plate(gv, PLATE, EMBER_D, CRACK, 90 + k, 1.0, slits=True)
        hollow(gv)
        trimmed(gv, EMBER_D, ("top",))
        hv = bone.cube((ox - 2.5, 0, -3.0), (5, 2.2, 6), 0.0)  # the hoof: cloven, black, heel-spurred
        toon(hv, "#1a0c0c")
        ft = bone.cube((ox - 2.5, 0, -6.2), (5, 2, 3.4), 0.0)
        toon(ft, "#1a0c0c")
        with paint(ft.front) as p:
            g = Grid(p)
            g.vline(g.W // 2, "#050203")
            g.hline(0, "#3a2a2c")
        for x in (-1.2, 1.2):
            thorn(bone, (ox + x, 1.6, -6.0), 1.6, (-80, 0, 0), HORN, "#5a1410", 1.4)
        thorn(bone, (ox, 1.2, 3.0), 3, (-60, 0, 0), HORN, EMBER, 1.5)
        flame_blade(bone, (ox, 3.4, 3.0), 3, 5, (-12, 0, 0), FIRE, 92 + k)


# ------------------------------------------------------------------------------------------ the wings
def build_wings(rig):
    z = rig.back + 0.5
    for sx in (-1, 1):
        bone = rig.rwing if sx < 0 else rig.lwing
        root = np.array([sx * 2.0, rig.top - 3, z])
        _arm, wrist = upseg(bone, root, 2.6, 10, 2.6, (0, sx * -25, sx * 40), horn_paint("#3a1a1c", "#6a1a1a", 0, 1, rings=True))
        kn = bone.cube((wrist[0] - 1.3, wrist[1] - 1.2, wrist[2] - 1.3), (2.6, 2.6, 2.6), 0.2)
        plate(kn, PLATE, EMBER_D, CRACK, 100, 0.5)
        thorn(bone, tuple(wrist + np.array([0, 0.8, 0])), 3, (0, 0, sx * -30), PLATE_L, EMBER, 1.4)
        fingers = [(sx * 62, 17), (sx * 86, 17), (sx * 110, 15), (sx * 136, 12)]
        rnd = random.Random(sx + 17)
        for j, (rz, length) in enumerate(fingers):
            rot = (0, sx * -20, rz)
            fing = bone.cube((wrist[0] - 0.6, wrist[1], wrist[2] - 0.6), (1.2, length, 1.2), 0.05, rot, tuple(wrist))
            horn_paint("#3a1a1c", "#6a1a1a", 0, 1)(fing)
            tip = wrist + _rot(*rot) @ np.array([0, length - 0.3, 0])
            flame_blade(bone, tuple(tip), 3, 6 - j * 0.5, (rot[0], rot[1], rot[2]), FIRE, 110 + j + (sx > 0) * 4)
            mid = wrist + _rot(*rot) @ np.array([0, length * 0.55, 0])
            flame_blade(bone, tuple(mid), 2.4, 4, (rot[0], rot[1], rot[2] + sx * 28), FIRE, 120 + j + (sx > 0) * 4)
            nxt = fingers[j + 1][0] if j + 1 < len(fingers) else sx * 160
            nlen = fingers[j + 1][1] if j + 1 < len(fingers) else 9
            mlen = int(min(length, nlen + 2))
            sheet = bone.cube((wrist[0] - 4, wrist[1], wrist[2] - 0.5 + j * 0.06), (8, mlen, 1), -0.38, (0, sx * -20, (rz + nxt) / 2), tuple(wrist))
            membrane(sheet, rnd, j, "#8a2214", "#1e0606", "#ff7a1a", "#ff7a1a", EMBER_D, 4, 3, False)


# ------------------------------------------------------------------------------------------ the cleaver
def blade_seg(c, k, edge_hot=True):
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, "#34282c", span=1.4, base=1.0, metal=True)
            g = Grid(p)
            W, H = g.W, g.H
            rnd = random.Random(k * 13 + 5)
            if f in (c.right, c.left):
                pits(g, rnd, "#07060a", max(1, W * H // 16))
                cracks(g, rnd, 2, EMBER, EMBER_L, EMBER_D)
                for x in range(W):  # the molten edge along the belly, a dark etched fuller along the spine
                    g.set(x, H - 1, EMBER_L).set(x, H - 2, EMBER)
                    if H > 5:
                        g.tint(x, H - 3, EMBER_D, 0.7)
                    g.set(x, 1, "#0c0608")
                    g.set(x, 0, shade(IRONC, 1.8))
            elif f in (c.top,):
                g.hline(0, EMBER_D)
                for x in range(W):
                    for y in range(H):
                        g.set(x, y, EMBER_D if (x + y) % 2 else shade(IRONC, 1.5))
            elif f is c.bottom:
                for x in range(W):
                    for y in range(H):
                        g.set(x, y, EMBER_L if (x + y) % 2 else EMBER)


def build_sword(rig):
    """A giant cleaver of black iron: a long grip bound in strips, a skull guard, a broad notched slab widest at its
    end, molten along the edge, flames licking off its spine."""
    w = rig.weapon
    x0, gy, gz = rig.hx - 0.5, rig.hy - 1.5, rig.hz + 0.5
    grip_ = w.cube((x0 - 0.5, gy - 1, gz - 3.5), (2, 2, 8), 0.0)
    for f in grip_.faces:
        with paint(f) as p:
            p.fill("#1a0c0e")
            g = Grid(p)
            for x in range(g.W):
                for y in range(g.H):
                    if (x + y) % 3 == 0:
                        g.set(x, y, HIDE_D)
    pom = w.cube((x0 - 1, gy - 1.6, gz + 4.0), (3, 3.2, 2), 0.0)
    plate(pom, PLATE, EMBER_D, CRACK, 130, 0.3)
    gd = w.cube((x0 - 1.4, gy - 2.4, gz - 6.8), (3.8, 5.6, 2.2), 0.0)
    plate(gd, PLATE, EMBER_D, CRACK, 131, 0.6)
    for f in (gd.right, gd.left):
        with paint(f) as p:
            Grid(p).art(["XXXX", "EXXE", "XXXX", ".KK."], {"X": BONE, "E": EMBER, "K": "#120506"}, 0, 1)
    for sy in (-1, 1):
        thorn(w, (x0 + 0.5, gy + sy * 2.4, gz - 6.0), 3.4, (90 - sy * 90 + sy * 40, 0, 0), PLATE_L, EMBER, 1.2)
    ytop = gy + 1.2
    z = gz - 9.0
    heights = (5, 7, 8, 9, 10, 10, 10, 9)
    for k, h in enumerate(heights):
        seg = w.cube((x0 - 0.5, ytop - h, z - 3), (2, h, 3), 0.0)
        blade_seg(seg, k)
        z -= 3
    # the squared, swept tip and the notches bitten from the edge
    tip = w.cube((x0 - 0.5, ytop - 7.0, z - 3), (2, 7, 3), 0.0, (0, 0, 0))
    blade_seg(tip, 20)
    for k, zz in enumerate((gz - 12.5, gz - 18.5, gz - 24.0)):  # teeth along the spine
        thorn(w, (x0 + 0.5, ytop, zz), 2.6, (-30, 0, 0), HORN, EMBER, 1.2)
    for k, (zz, ln) in enumerate(((gz - 12, 7), (gz - 16.5, 9), (gz - 21, 9), (gz - 26.5, 7))):
        flame_blade(w, (x0 + 0.5, ytop + 0.4, zz), 3, ln, (-18, 0, 0), FIRE, 140 + k)
    for k, zz in enumerate((gz - 30.5, gz - 31.5)):
        flame_blade(w, (x0 + 0.5, ytop - 4 + k * 2, zz - 1.5), 3, 6, (-86, 0, 0), FIRE, 150 + k)


def build():
    rig = Rig(KEY, head=(7, 7, 7), torso=(9, 13, 5), arm=(3, 14, 3), leg=(4, 14, 4), gap=0.6, bones=("wings",),
              arm_drop=2, bounds=(5.0, 4.2, 2.0))
    centred(rig.m)
    build_head(rig)
    build_body(rig)
    build_arms(rig)
    build_legs(rig)
    build_wings(rig)
    build_sword(rig)
    return rig.m
