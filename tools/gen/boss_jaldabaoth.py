"""v11.12 boss: Jaldabaoth, the Demon Emperor - the Demiurge's disguise (all art is original).

A tall, slender demon wreathed in hellfire, built on the frame of `jaldabaoth` (monsters.demon): the same Rig call, so
the same bones, parents and pivots (root, body, head, rightArm, leftArm, rightLeg, leftLeg, weapon, offhand, rightWing,
leftWing), and the template's animations drive this model. No bones are added.

A white theatrical mask with a sinister smile and burning slits for eyes over a dark maroon face, a crown of ten black
horn tines tipped with embers over a halo of flame, a burning crimson cape with fire rising off it, armour of black iron
with molten cracks (a glowing emblem on the breast, lames, tassets, layered pauldrons with tongues of fire), claws of
flame on both hands, long greaves with fire at the heels, huge wings with flame membranes torn into tongues and
feathers of fire at their tips, and a slim hellfire rapier. Glow is painted, as in monsters.py: ember and gold-white
texels.
"""
from __future__ import annotations

import math
import random

import numpy as np

import companions
from modelkit import shade, mix, rgba
from companions import paint, toon, toon_metal, pixel_shade, hollow, sides, _rot
from monsters import Rig

KEY = "jaldabaoth"

SKIN = "#2a1a1c"
SUIT = "#5a1418"
SUIT_D = "#340a0e"
IRON = "#26222b"
IRON_L = "#3a3542"
GOLD = "#8a6a2a"
MASK = "#f1ede4"
EMBER = "#ff6a1a"
EMBER_L = "#ffd27a"
EMBER_D = "#7a1e0a"
FIRE = ("#fff1b0", "#ffc23a", "#ff6a1a", "#b3200c")
CRACK = (EMBER, EMBER_L, EMBER_D)
HORN = "#17121a"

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



# ------------------------------------------------------------------------------------------ the head
def build_head(rig):
    head, sk, top = rig.head, rig.skull, rig.top
    skin(sk, SKIN, CRACK, 1, 0.5)
    # the mask: porcelain white, black slanted brows, almond eyes burning, a red mark on the brow, a wide sinister
    # smile with teeth, a gold rim; the chin tapers to a point
    mk = head.cube((-3.5, top - 0.6, sk.origin[2] - 1.1), (7, 7, 1), 0.0)
    toon(mk, MASK)
    for f in (mk.top, mk.bottom, mk.left, mk.right, mk.back):
        with paint(f) as p:
            p.fill(shade(MASK, 0.8))
    with paint(mk.front) as p:
        g = Grid(p)
        W = g.W
        mir = lambda x: W - 1 - x
        for sx in (False, True):
            f = (lambda x: mir(x)) if sx else (lambda x: x)
            for x, y in ((2, 2), (3, 3), (4, 3), (5, 4)):  # the brows, sloping down to the nose
                g.set(f(x), y, "#14080a")
            for x in (2, 3, 4, 5):  # eyes: black almond, the fire in it
                g.set(f(x), 5, "#14080a")
            for x in (3, 4):
                g.set(f(x), 6, "#14080a")
            g.set(f(3), 5, EMBER).set(f(4), 5, EMBER_L).set(f(2), 6, shade(MASK, 0.8))
            g.set(f(3), 8, "#b3141a").set(f(3), 9, "#b3141a")  # tear marks
            g.vline(f(0), GOLD, 1, 12)
            g.set(f(1), 0, GOLD)
            g.set(f(6), 7, shade(MASK, 0.75))
        for x in (6, 7):
            g.set(x, 1, "#b3141a").set(x, 2, "#b3141a")
        g.set(6, 3, "#b3141a").set(7, 3, "#b3141a")
        for x, y in ((1, 9), (12, 9), (2, 10), (11, 10)):  # the smile: up at the cheeks
            g.set(x, y, "#14080a")
        for x in range(3, 11):
            g.set(x, 11, "#14080a")
            g.set(x, 10, "#8a0f14" if 3 < x < 10 else "#14080a")
            g.set(x, 12, "#14080a")
        for x in range(4, 10):
            g.set(x, 11, MASK if x % 2 == 0 else "#14080a")  # teeth
        for y in (12, 13):  # the chin comes to a point
            for x in range(W):
                if abs(x + 0.5 - W / 2) > (4.6 if y == 12 else 2.4):
                    g.set(x, y, CLEAR)
    # a cowl of mask frame behind the cheeks, a gold circlet-band and the crown
    for sx in (-1, 1):
        ch = head.cube((sx * 3.5 - 0.5 + (0 if sx > 0 else -0.0), top + 0.8, sk.origin[2] - 0.2), (1, 4, 3), 0.05, (0, 0, sx * -6), (sx * 3.5, top + 5, 0))
        plate(ch, IRON, GOLD, CRACK, 1 + sx, 0.4)
        upseg(head, (sx * 3.6, top + 3.2, 0.8), 1, 4, 2, (-65, 0, sx * 60), lambda c: skin(c, SKIN, CRACK, 9, 0.2))
    band = head.cube((-4, top + 5.2, -4), (8, 2, 8), 0.15)
    plate(band, IRON, GOLD, CRACK, 11, 0.5)
    hollow(band)
    for f in (band.front, band.back, band.left, band.right):
        with paint(f) as p:
            g = Grid(p)
            g.hline(0, GOLD).hline(g.H - 1, shade(GOLD, 0.7))
            for x in (2, g.W - 3):
                g.set(x, 1, EMBER_D).set(x, 2, EMBER)
            g.set(g.W // 2 - 1, 1, EMBER).set(g.W // 2, 1, EMBER).set(g.W // 2 - 1, 2, EMBER_L).set(g.W // 2, 2, EMBER)
    # the crown of horns: ten black tines fanned round the band, ember at their tips
    tines = [(0, -3.4, -8, 0, 6), (-2, -3.2, -2, -14, 5), (2, -3.2, -2, 14, 5), (-3.5, -1.6, 0, -26, 5), (3.5, -1.6, 0, 26, 5),
             (-3.8, 1.2, -8, -34, 5), (3.8, 1.2, -8, 34, 5), (-2, 3.3, -22, -14, 5), (2, 3.3, -22, 14, 5), (0, 3.5, -18, 0, 6)]
    for x, z, rx, rz, ln in tines:
        a, b = ln * 0.6, ln * 0.4
        horn(head, (x, top + 7.0, z), [(2, a, 2, (rx, 0, rz)), (1, b, 1, (rx * 1.4, 0, rz * 1.5))], HORN, "#6a1a20", EMBER)
    # the halo: a ring of flame blades round the back of the head
    for k, th in enumerate(range(-110, 111, 20)):
        r = math.radians(th)
        flame_blade(head, (math.sin(r) * 5.0, top + 4.0 + math.cos(r) * 5.0, 4.2), 2, 6.6 - abs(th) * 0.02 - (k % 2) * 1.6, (0, 0, th), FIRE, k)


# ------------------------------------------------------------------------------------------ the body
def build_body(rig):
    body = rig.body
    top, lt = rig.top, rig.leg_top
    toon(rig.torso, SUIT)
    with paint(rig.torso.front) as p:
        p.poly([(p.w / 2 - 1.5, 0), (p.w / 2 + 1.5, 0), (p.w / 2, 4)], "#f4f3f5")  # the shirt-front of the Demiurge's suit
    # layered black iron: a cuirass edged in ember, molten cracks, a glowing emblem on the breast
    cu = body.cube((-5, 19.5, -3.2), (10, 7.5, 6.4), 0.0)
    plate(cu, IRON, EMBER_D, CRACK, 1, 1.0)
    hollow(cu)
    with paint(cu.front) as p:
        g = Grid(p)
        g.hline(g.H - 1, EMBER)
        g.hline(g.H - 2, EMBER_D)
    for sx in (-1, 1):  # pectorals, ridged, a molten line in each
        pec = body.cube((sx * 2.8 - 2.2, 21.5, -3.9), (4.4, 4.5, 1), 0.0, (0, sx * -10, sx * 5), (sx * 2.8, 24, -3.4))
        plate(pec, IRON_L, EMBER_D, CRACK, 2 + sx, 0.6)
        with paint(pec.front) as p:
            g = Grid(p)
            for y in range(1, g.H - 1):
                g.set(0 if sx > 0 else g.W - 1, y, EMBER if y % 2 else EMBER_D)
    gem = body.cube((-1.5, 22.2, -4.4), (3, 3, 1), 0.0)
    toon_metal(gem, GOLD)
    with paint(gem.front) as p:  # a burning eye in a hexagonal setting
        g = Grid(p)
        g.art(["..rr..", ".rEEr.", "rEYYEr", "rEYYEr", ".rEEr.", "..rr.."], {"r": EMBER_D, "E": EMBER, "Y": EMBER_L})
    for k, y in enumerate((14.6, 16.4, 18.2)):  # fauld lames over the belly
        la = body.cube((-4.8 + k * 0.1, y, -2.9), (9.6 - k * 0.2, 2.1, 5.8), 0.1)
        plate(la, IRON, EMBER_D, CRACK, 3 + k, 0.0, slits=(k == 1))
        hollow(la)
        with paint(la.front) as p:
            g = Grid(p)
            g.hline(g.H - 1, EMBER if k % 2 == 0 else EMBER_D)
    for x, rx in ((-3.0, -6), (3.0, -6)):  # the keel: black ridge down the spine
        pass
    keel = body.cube((-0.5, 14.6, -3.6), (1, 12, 1), 0.0)
    toon_metal(keel, IRON_L, EMBER_D)
    with paint(keel.front) as p:
        g = Grid(p)
        for y in range(2, g.H, 3):
            g.set(0, y, EMBER).set(1, y, EMBER)
    gor = body.cube((-4.2, 26.2, -3.1), (8.4, 2.4, 6.2), 0.15)
    plate(gor, IRON, GOLD, CRACK, 7, 0.4)
    hollow(gor)
    for x, z, rot in ((-3.6, 2.6, (-30, 0, -22)), (3.6, 2.6, (-30, 0, 22)), (0, 3.0, (-36, 0, 0)), (-3.8, -0.2, (0, 0, -40)), (3.8, -0.2, (0, 0, 40))):
        thorn(body, (x, 28.2, z), 3, rot, IRON_L, EMBER)
    for sx in (-1, 1):  # collar shards flaring out behind the neck
        upseg(body, (sx * 3.0, 27.5, 2.4), 2, 6, 1, (-14, 0, sx * 24), lambda c, sx=sx: plate(c, IRON, EMBER_D, CRACK, 20 + sx, 0.6), -0.05)
    # the belt, a skull-less buckle of gold and ember, a ring of gold at the hips
    belt = body.cube((-5, 13.6, -3.1), (10, 1.6, 6.2), 0.0)
    plate(belt, IRON, GOLD, CRACK, 5, 0.2)
    hollow(belt)
    bk = body.cube((-1.6, 12.8, -3.9), (3.2, 3.2, 1), 0.0)
    toon_metal(bk, GOLD)
    with paint(bk.front) as p:
        g = Grid(p)
        g.art(["..rr..", ".rEEr.", "rEYYEr", "rEYYEr", ".rEEr.", "..rr.."], {"r": EMBER_D, "E": EMBER, "Y": EMBER_L})
    # the skirt: a long front plate, tassets and a crimson tabard behind them, all hanging to the knee
    tab = body.cube((-2.4, 3.0, -3.4), (4.8, 11, 1), 0.0, (-3, 0, 0), (0, 14, -3))
    cloth(tab, SUIT, GOLD, EMBER, 1, 2, True)
    with paint(tab.front) as p:
        g = Grid(p)
        g.vline(g.W // 2, EMBER_D, 4, g.H - 4)
    fr = body.cube((-2.0, 4.6, -4.0), (4, 9, 1), 0.0, (-5, 0, 0), (0, 14, -3.6))
    plate(fr, IRON, EMBER_D, CRACK, 8, 0.8)
    for sx in (-1, 1):
        ts = body.cube((sx * 4.4 - 1.4, 5.2, -3.4), (2.8, 9, 1), 0.0, (-4, 0, sx * 6), (sx * 4.4, 14, -3))
        plate(ts, IRON, EMBER_D, CRACK, 9 + sx, 0.7)
        sd = body.cube((sx * 5.4 - 0.5, 6.4, -2.2), (1, 8, 4.4), 0.0, (0, 0, sx * 12), (sx * 5.4, 14, 0))
        plate(sd, IRON, EMBER_D, CRACK, 11 + sx, 0.7)
    # the burning cape: layered crimson cloth from the shoulders, its hem consumed, fire rising off it and streaming from it
    for k, (w, y0, z, sc, c) in enumerate(((11, 1.5, 4.5, 4, SUIT), (9, 5.0, 5.5, 3, shade(SUIT, 0.75)))):
        cp = body.cube((-w / 2, y0, z), (w, 26.5 - y0, 1), 0.0, (4 + k * 2, 0, 0), (0, 26.5, z))
        cloth(cp, c, GOLD, EMBER, 20 + k, sc, False, 3)
        with paint(cp.back) as p:
            g = Grid(p)
            for x in range(g.W):
                for y in range(g.H - 3, g.H):
                    if g.solid(x, y) and (x + y) % 3 == 0:
                        g.set(x, y, EMBER_D)
    for k, (x, y, ln, rz) in enumerate(((-4.2, 6, 9, -8), (-2.2, 11, 10, -4), (0, 5, 11, 0), (2.2, 12, 9, 4), (4.2, 7, 10, 8), (-1.2, 18, 7, 0), (1.5, 19, 7, 2), (-3.2, 17, 6, -6))):
        flame_blade(body, (x, y, 6.4), 3, ln, (-12, 0, rz), FIRE, 30 + k)
    for k, x in enumerate((-4.5, -1.5, 1.5, 4.5)):  # flames streaming down off the hem
        flame_blade(body, (x, 6.4 + (k % 2) * 1.5, 5.8), 3, 5 + (k % 2) * 2, (-8 - k % 2 * 4, 0, 180), FIRE, 40 + k)
    # a silver-white ruff of the Demiurge's suit, a hint of the disguise: a pointed white cravat
    cr = body.cube((-1.5, 23.5, -3.7), (3, 4, 1), 0.0, (-6, 0, 0), (0, 27, -3.2))
    toon(cr, "#f4f3f5")
    with paint(cr.front) as p:
        g = Grid(p)
        for y in range(g.H):
            g.tint(g.W // 2, y, "#000000", 0.18)
        for x in range(g.W):
            for y in range(g.H):
                if abs(x + 0.5 - g.W / 2) > (g.H - y) * 0.45 + 0.4:
                    g.set(x, y, CLEAR)


# ------------------------------------------------------------------------------------------ the arms
def build_arms(rig):
    for k, (limb, sx) in enumerate(zip(rig.arm_l, (-1, 1))):
        bone = limb.bone
        toon(rig.arms_c[k], SUIT)
        cx = limb.x0 + limb.w / 2
        out = limb.x0 if sx < 0 else limb.x0 + limb.w
        # the pauldrons: a dome of black iron, two lames, ember trim, a ridge of spines, three tongues of fire
        rz = -sx * 12
        dome = bone.cube((cx - 3.2, 23.4, -3), (6.4, 4, 6), 0.2, (0, 0, rz), (cx, 27, 0))
        plate(dome, IRON, EMBER_D, CRACK, 40 + k, 0.8)
        with paint(dome.top) as p:
            g = Grid(p)
            g.vline(g.W // 2, EMBER, 0, g.H)
        for j, (y, h, rzz) in enumerate(((21.4, 3, -sx * 20), (19.4, 3, -sx * 28), (17.6, 2.5, -sx * 34))):
            lame = bone.cube((cx - 2.6 + sx * (0.5 + j * 0.3), y, -2.8 + j * 0.3), (5, h, 6 - j * 0.6), 0.1, (0, 0, rzz), (cx, 24.5, 0))
            plate(lame, IRON, EMBER_D, CRACK, 44 + k + j, 0.5)
            hollow(lame)
            trimmed(lame, EMBER if j == 0 else EMBER_D, ("bottom",))
        for j, z in enumerate((-1.8, 0.0, 1.8)):
            horn(bone, (cx + sx * (1.8 + 0.3 * (j == 1)), 27.0 + 0.2 * (j == 1), z), [(1, 3 + (j == 1), 1, (-z * 8, 0, sx * 30)), (1, 2, 1, (-z * 10, 0, sx * 8))], HORN, "#6a1a20", EMBER)
        for j, (x, z, ln, lean) in enumerate(((cx + sx * 0.5, 0.0, 8, sx * 8), (cx + sx * 1.6, -1.8, 6, sx * 20), (cx + sx * 1.6, 1.8, 6, sx * 20))):
            flame_blade(bone, (x, 28.4, z), 3, ln, (0, 0, lean), FIRE, 50 + k * 3 + j)
        # an iron vambrace edged in ember, an elbow spine, a wreath of fire round the forearm
        ua = bone.cube((cx - 2, 17.6, -2), (4, 2, 4), 0.35)
        plate(ua, IRON, EMBER_D, CRACK, 54 + k, 0.4)
        hollow(ua)
        vb = bone.cube((cx - 2, 12.8, -2), (4, 4.8, 4), 0.35)
        plate(vb, IRON, EMBER_D, CRACK, 56 + k, 1.0, slits=True)
        hollow(vb)
        trimmed(vb, EMBER, ("top", "bottom"))
        thorn(bone, (out + sx * 0.2, 16.5, 0.4), 3, (0, 0, sx * 70), IRON_L, EMBER)
        thorn(bone, (cx, 17.5, 2.1), 3, (-65, 0, 0), IRON_L, EMBER)
        flame_blade(bone, (out + sx * 0.8, 14.5, 0.2), 3, 6, (0, 0, sx * 14), FIRE, 60 + k)
        flame_blade(bone, (out + sx * 0.4, 13.0, 1.4), 2, 4, (-10, 0, sx * 28), FIRE, 62 + k)
        # the gauntlet and its claws of flame
        gl = bone.cube((cx - 1.7, 10.3, -1.7), (3.4, 3, 3.4), 0.0)
        plate(gl, IRON, EMBER_D, CRACK, 64 + k, 0.3)
        with paint(gl.front) as p:
            g = Grid(p)
            for x in range(0, g.W, 2):
                g.set(x, 0, EMBER_D)
        for j in range(4):
            x = cx - 1.2 + j * 0.8
            hook = (-48, 0, 0) if sx < 0 else (-18 + j * 3, 0, (j - 1.5) * -5)
            claw_seg(bone, (x, 10.6, -1.4), 1.8, hook, IRON_L, "#6a1a20", glow=EMBER)
            tipz = -1.4 - 1.6 * math.sin(math.radians(abs(hook[0])))
            flame_blade(bone, (x, 9.4 + (0.6 if sx < 0 else 0), tipz), 1, 5 + (j in (1, 2)), (hook[0] * 0.4, 0, 180 + hook[2]), FIRE, 70 + j + k * 4)
        thumb = (cx + sx * 1.5, 11.6, -1.0)
        claw_seg(bone, thumb, 1.6, (-30, 0, sx * 38), IRON_L, "#6a1a20", glow=EMBER)
        flame_blade(bone, (thumb[0] + sx * 0.9, 10.4, -1.7), 1, 4, (-12, 0, 180 + sx * 38), FIRE, 79 + k)


# ------------------------------------------------------------------------------------------ the legs
def build_legs(rig):
    for k, (limb, sx) in enumerate(zip(rig.leg_l, (-1, 1))):
        bone = limb.bone
        toon(rig.legs_c[k], SUIT_D)
        cx = limb.x0 + limb.w / 2
        cu = bone.cube((cx - 2, 8.4, -2.1), (4, 5.4, 4.2), 0.3)  # the cuisse
        plate(cu, IRON, EMBER_D, CRACK, 80 + k, 0.6)
        hollow(cu)
        trimmed(cu, EMBER_D, ("bottom",))
        kn = bone.cube((cx - 1.6, 7.4, -2.7), (3.2, 3, 1.4), 0.1)
        plate(kn, IRON_L, EMBER_D, CRACK, 82 + k, 0.0)
        with paint(kn.front) as p:
            Grid(p).art(["..rr..", ".rEEr.", ".rYEr.", "..rr.."], {"r": EMBER_D, "E": EMBER, "Y": EMBER_L}, 0, 1)
        thorn(bone, (cx, 8.8, -2.6), 3, (-60, 0, 0), IRON_L, EMBER)
        gv = bone.cube((cx - 2, 1.8, -2.1), (4, 6, 4.2), 0.3)  # the long greave
        plate(gv, IRON, EMBER_D, CRACK, 84 + k, 1.0, slits=True)
        hollow(gv)
        trimmed(gv, EMBER_D, ("top",))
        sh = bone.cube((cx - 1, 2.4, -2.6), (2, 5.5, 1), 0.0)  # a ridge down the shin
        toon_metal(sh, IRON_L, EMBER_D)
        for z in (-2.3, 2.3):
            pass
        sab = bone.cube((cx - 2, 0, -2.1), (4, 1.8, 4.2), 0.35)
        plate(sab, IRON, EMBER_D, CRACK, 86 + k, 0.2)
        toe = bone.cube((cx - 1.5, 0, -5.4), (3, 1.5, 3.8), 0.15, (-6, 0, 0), (cx, 0.8, -2))
        plate(toe, IRON, EMBER_D, CRACK, 88 + k, 0.2)
        horn(bone, (cx, 0.4, -5.2), [(1.6, 2, 1.6, (88, 0, 0))], HORN, "#6a1a20", EMBER)
        spur = (cx, 1.0, 2.2)
        thorn(bone, spur, 3, (-55, 0, 0), IRON_L, EMBER)
        flame_blade(bone, (cx, 1.6, 2.4), 3, 6, (-14, 0, 0), FIRE, 90 + k)


# ------------------------------------------------------------------------------------------ the wings
def build_wings(rig):
    z = rig.back + 0.5
    for sx in (-1, 1):
        bone = rig.rwing if sx < 0 else rig.lwing
        root = np.array([sx * 2.0, rig.top - 3, z])
        arm_rot = (0, sx * -25, sx * 62)
        _arm, wrist = upseg(bone, root, 2, 14, 2, arm_rot, horn_paint("#2c2530", "#6a1a20", 0, 1, rings=False))
        kn = bone.cube((wrist[0] - 1, wrist[1] - 1, wrist[2] - 1), (2, 2, 2), 0.2)
        toon_metal(kn, IRON, EMBER_D)
        for f in sides(kn):
            with paint(f) as p:
                Grid(p).art(["....", ".EY.", ".EE.", "...."], {"E": EMBER, "Y": EMBER_L})
        horn(bone, wrist + np.array([0, 0.6, 0]), [(1.4, 2.5, 1.4, (0, 0, sx * -20)), (1, 2.5, 1, (0, 0, sx * 40))], HORN, "#6a1a20", EMBER)
        fingers = [(sx * 94, 26), (sx * 120, 25), (sx * 146, 21), (sx * 170, 16)]
        widths = (10, 10, 9, 7)
        rnd = random.Random(sx + 9)
        for j, (rz, length) in enumerate(fingers):
            rot = (0, sx * -20, rz)
            fing = bone.cube((wrist[0] - 0.5, wrist[1], wrist[2] - 0.5), (1, length, 1), 0.05, rot, tuple(wrist))
            horn_paint("#2c2530", "#6a1a20", 0, 1)(fing)
            tip = wrist + _rot(*rot) @ np.array([0, length - 0.3, 0])
            t = bone.cube((tip[0] - 0.5, tip[1], tip[2] - 0.5), (1, 2, 1), -0.15, rot, tuple(tip))
            horn_paint(IRON_L, EMBER, 0, 1, rings=False)(t)
            flame_blade(bone, tuple(tip + _rot(*rot) @ np.array([0, 1.3, 0])), 3, 6 - j, rot, FIRE, 100 + j + (sx > 0) * 4)
            nxt = fingers[j + 1][0] if j + 1 < len(fingers) else sx * 198
            nlen = fingers[j + 1][1] if j + 1 < len(fingers) else 12
            mlen = int(min(length, nlen + 3))
            sheet = bone.cube((wrist[0] - widths[j] / 2, wrist[1], wrist[2] - 0.5 + j * 0.06), (widths[j], mlen, 1), -0.38,
                              (0, sx * -20, (rz + nxt) / 2), tuple(wrist))
            membrane(sheet, rnd, j, "#f0731c", "#3e0c0c", EMBER_L, "#ffe08a", "#ff9a2a", 4, 2, True)


# ------------------------------------------------------------------------------------------ the rapier
def fire_seg(c, k):
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, FIRE[2], span=0.8, base=0.5, edge=0.2, metal=True)
            g = Grid(p)
            W, H = g.W, g.H
            if f in (c.right, c.left):
                mid = H // 2
                for x in range(W):
                    g.set(x, mid, FIRE[0] if (x + k) % 3 else FIRE[1])
                    if H > 2:
                        g.set(x, mid - 1, FIRE[1]).set(x, mid + 1, FIRE[2]) if H > 3 else None
                    g.set(x, 0, FIRE[3]).set(x, H - 1, FIRE[3])
            else:
                p.fill(FIRE[1] if f in (c.top, c.bottom) else FIRE[2])


def build_sword(rig):
    """A slim hellfire rapier: a black iron grip and swept guard, a blade of white-hot flame, tongues licking off it."""
    w = rig.weapon
    x0, gy, gz = rig.hx - 0.5, rig.hy - 1.5, rig.hz + 0.5
    grip_ = w.cube((x0, gy - 0.5, gz - 4.0), (1, 1, 6), 0.1)
    for f in grip_.faces:
        with paint(f) as p:
            p.fill("#1a1014")
            g = Grid(p)
            for x in range(g.W):
                for y in range(g.H):
                    if (x + y) % 3 == 0:
                        g.set(x, y, SUIT)
    pom = w.cube((x0 - 0.5, gy - 1, gz + 2.0), (2, 2, 2), 0.0)
    toon_metal(pom, GOLD)
    with paint(pom.back) as p:
        Grid(p).art(["....", ".EY.", ".EE.", "...."], {"E": EMBER, "Y": EMBER_L})
    gb = w.cube((x0 - 0.5, gy - 1.2, gz - 5.4), (2, 2.4, 1.4), 0.1)
    plate(gb, IRON, GOLD, CRACK, 99, 0.3)
    for sy in (-1, 1):  # the swept guard, curling up and down round the blade like flames
        _q, end = upseg(w, (x0 + 0.5, gy + sy * 1.0, gz - 5.0), 1, 3.5, 1, (90 - sy * 90 + sy * 32, 0, 0), lambda c: plate(c, IRON, GOLD, CRACK, 98, 0))
        upseg(w, end, 1, 2.5, 1, (90 - sy * 90 + sy * 80, 0, 0), horn_paint(IRON_L, EMBER, 0, 1, EMBER, False))
    z = gz - 6.0
    for k, h in enumerate((3, 3, 3, 3, 3, 3, 2.5, 2.5, 2, 2, 2, 1.5)):
        seg = w.cube((x0, gy - h / 2, z - 2.5), (1, h, 2.5), 0.0)
        fire_seg(seg, k)
        z -= 2.5
    tip = w.cube((x0, gy - 0.6, z - 2), (1, 1.2, 2), -0.05)
    fire_seg(tip, 77)
    for k, (zz, ln) in enumerate(((gz - 9, 5), (gz - 14, 6), (gz - 19.5, 5))):  # tongues of fire licking up and back off the blade
        flame_blade(w, (x0 + 0.5, gy + 1.0, zz), 2, ln, (-20, 0, 0), FIRE, 110 + k)


def build():
    rig = Rig(KEY, head=(7, 7, 7), torso=(9, 13, 5), arm=(3, 14, 3), leg=(4, 14, 4), gap=0.6, bones=("wings",),
              arm_drop=2, bounds=(6.0, 5.0, 2.0))
    centred(rig.m)
    build_head(rig)
    build_body(rig)
    build_arms(rig)
    build_legs(rig)
    build_wings(rig)
    build_sword(rig)
    return rig.m
