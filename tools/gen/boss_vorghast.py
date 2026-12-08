"""v11.4 boss: Vor'ghast, the Demon God of the Withered Crown (all art is original).

Sealed away by heroes two centuries ago, now risen: a towering demon king of cracked obsidian hide split by
molten veins, a crown of withered, blackened gold grown into a ring of curving horns, burning eyes in a gaunt,
regal face over a fanged jaw, great tattered wings lit through their holes by embers, layered armour of
corroded gold and black iron (skulls and thorns), a ragged crimson mantle and loincloth, clawed hands,
digitigrade legs, chains hung with embers, and a jagged black-iron flamberge with a molten edge.

Built on the frame of `evil_lord_wrath` (monsters.demon): the same Rig call, so the same bones, parents and
pivots (root, body, head, rightArm, leftArm, rightLeg, leftLeg, weapon, offhand, rightWing, leftWing), and the
template's animations drive this model. No bones are added. Glow is painted, as in monsters.py: ember and
gold-white texels (eyes, veins, gems, the blade's edges, the holes in the wings, the coals in the chains).
"""
from __future__ import annotations

import math
import random

import numpy as np

import companions
from modelkit import shade, mix, rgba
from companions import paint, toon, toon_metal, pixel_shade, hollow, sides, _rot
from monsters import Rig, flame

KEY = "vorghast"

# ------------------------------------------------------------------------------------------ palette
OBS = "#14101a"        # obsidian
HIDE = "#2a2230"       # obsidian hide as painted (lit a little so the shapes still read)
FACET = "#544666"      # glassy light on the cracked facets
EMBER = "#ff6a1a"
EMBER_L = "#ffd27a"
EMBER_D = "#7a1e0a"
WGOLD = "#8a6a2a"      # withered gold
WGOLD_D = "#4e3a16"
IRON = "#2c2832"       # black iron
CRIMSON = "#5a1418"
BONE_C = "#d9ceb2"
CLAW = "#1a1418"
CLEAR = (0, 0, 0, 0)


# ------------------------------------------------------------------------------------------ a pixel grid
class Grid:
    """A face painted in cells of half a unit (the monsters' chunky 2 texels per unit), whatever resolution the
    art style paints at, so the pixel art keeps its size."""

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


# ------------------------------------------------------------------------------------------ materials
def _facets(g, rnd, n):
    """Short glassy streaks: the light on cracked obsidian."""
    for _ in range(n):
        x, y, dx = rnd.randrange(g.W), rnd.randrange(g.H), rnd.choice((-1, 1))
        for k in range(rnd.randint(1, 3)):
            if g.solid(x + k * dx, y + k):
                g.tint(x + k * dx, y + k, FACET, 0.5)


def _veins(g, rnd, n, color=EMBER, core=EMBER_L, halo=EMBER_D):
    """Molten veins: crooked cracks running down the face, a dark-red halo, hot cores here and there."""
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


def hide(c, seed=0, density=1.0, color=HIDE):
    """Cracked obsidian hide split by glowing molten veins."""
    toon(c, color)
    rnd = random.Random(seed * 977 + 13)
    for f in sides(c):
        with paint(f) as p:
            g = Grid(p)
            area = g.W * g.H
            _facets(g, rnd, max(1, area // 24))
            n = area / 110 * density
            n = int(n) + (1 if rnd.random() < n - int(n) else 0)
            _veins(g, rnd, n)
    return c


def _corrode(g, rnd, dark, n):
    for _ in range(n):
        x, y = rnd.randrange(g.W), rnd.randrange(g.H)
        for dx, dy in ((0, 0), (1, 0), (0, 1)):
            if rnd.random() < 0.7 and g.solid(x + dx, y + dy):
                g.tint(x + dx, y + dy, dark, 0.55)


def iron(c, trim=WGOLD, seed=0, slits=False):
    """Black iron, pitted, with a withered-gold trim; `slits` lets molten light show through."""
    toon_metal(c, IRON, trim)
    rnd = random.Random(seed * 31 + 7)
    for f in sides(c) + [c.top]:
        with paint(f) as p:
            g = Grid(p)
            _corrode(g, rnd, "#100e14", max(1, g.W * g.H // 40))
            if slits and f in sides(c) and g.H >= 6 and g.W >= 4:
                y = g.H // 2
                for x in range(1, g.W - 1):
                    if x % 3:
                        g.set(x, y, EMBER if x % 3 == 1 else EMBER_L)
                        g.set(x, y + 1, EMBER_D)
    return c


def gold(c, trim=None, seed=0):
    """Withered, blackened gold."""
    toon_metal(c, WGOLD, trim)
    rnd = random.Random(seed * 53 + 3)
    for f in c.faces:
        with paint(f) as p:
            g = Grid(p)
            _corrode(g, rnd, "#241a0c", max(1, g.W * g.H // 26))
    return c


def cloth(c, color=CRIMSON, trim=WGOLD, seed=0, tatter=3, top_trim=True, sigil=False, holes=2):
    """A ragged, heavy cloth: folds, a gold border, a torn and singed hem, a few holes burnt through."""
    toon(c, color)
    rnd = random.Random(seed * 17 + 5)
    for f in sides(c):
        with paint(f) as p:
            g = Grid(p)
            W, H = g.W, g.H
            for x in range(W):  # folds
                k = (x + seed) % 4
                if k in (0, 3):
                    for y in range(H):
                        g.tint(x, y, "#000000" if k == 0 else "#ffffff", 0.22 if k == 0 else 0.08)
            if top_trim and H >= 6:
                for x in range(W):
                    g.set(x, 1, mix(trim, "#ffffff", 0.15)).set(x, 2, shade(trim, 0.7))
                    if x % 3 == 1 and H >= 10:
                        g.set(x, 4, shade(trim, 0.85))
            if sigil and W >= 8 and H >= 14:  # the withered crown, stitched in gold over a burning eye
                cx, cy = W // 2, 7
                for dx in range(-3, 4):
                    g.set(cx + dx, cy + 2, trim)
                for dx in (-3, -1, 1, 3):
                    g.set(cx + dx, cy + 1, trim).set(cx + dx, cy, shade(trim, 1.25))
                for dx in (-3, 0, 3):
                    g.set(cx + dx, cy - 1, trim)
                g.set(cx, cy + 1, EMBER).set(cx, cy + 4, trim).set(cx, cy + 5, shade(trim, 0.8)).set(cx, cy + 6, shade(trim, 0.6))
            if f in (c.front, c.back) and holes:
                for _ in range(holes):
                    hx, hy = rnd.randrange(1, max(2, W - 2)), rnd.randrange(H // 2, max(H // 2 + 1, H - 3))
                    g.set(hx, hy, CLEAR).set(hx + 1, hy, CLEAR)
                    for ex, ey in ((hx - 1, hy), (hx + 2, hy), (hx, hy - 1), (hx + 1, hy + 1)):
                        if g.solid(ex, ey):
                            g.set(ex, ey, EMBER if rnd.random() < 0.5 else EMBER_D)
            for x in range(W):  # the torn hem, singed
                cut = rnd.randint(0, tatter * 2) if rnd.random() < 0.75 else 0
                for k in range(cut):
                    g.set(x, H - 1 - k, CLEAR)
                if g.solid(x, H - 1 - cut):
                    g.set(x, H - 1 - cut, shade(color, 0.55) if rnd.random() < 0.6 else EMBER_D)
    return c


def glowing(c, color=EMBER, core=EMBER_L):
    return flame(c, color, core)


SKULL6 = [".XXXX.", "XXXXXX", "XEXXEX", "XEXXEX", ".XKKX.", ".XKXK."]
SKULL8 = ["..XXXX..", ".XXXXXX.", "XXXXXXXX", "XEEXXEEX", "XEYXXYEX", "XXXKKXXX", ".XXXXXX.", "..XKXK.."]


def skull_art(p, rows, ox, oy, color=BONE_C):
    g = Grid(p)
    pal = {"X": color, "E": EMBER, "Y": EMBER_L, "K": "#0c0a10"}
    g.art(rows, pal, ox, oy)
    for j, row in enumerate(rows):  # the lower half in shadow, an outline at the sides
        for i, ch in enumerate(row):
            if ch == "X" and j >= len(rows) // 2:
                g.set(ox + i, oy + j, shade(color, 0.8))
    return p


# ------------------------------------------------------------------------------------------ parts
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


def horn_paint(base, tip, g0, g1, glow_tip=False, rings=True):
    def fn(c):
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, base, tip=tip, grad=(g0, g1), span=1.6)
                g = Grid(p)
                if rings and f in sides(c) and g.H >= 4:  # growth rings
                    for y in range(1, g.H, 3):
                        for x in range(g.W):
                            g.tint(x, y, "#000000", 0.3)
                if glow_tip and f is not c.bottom:
                    for x in range(g.W):
                        g.set(x, 0, EMBER_L if f is c.top else EMBER)
                        if f is not c.top:
                            g.tint(x, 1, EMBER, 0.6)
    return fn


def horn(bone, base, parts, color=OBS, tip=WGOLD, glow=True):
    """A horn of boxes standing end to end; parts = (w, length, d, rotation)."""
    total = sum(q[1] for q in parts)
    done, point = 0, np.array(base, float)
    out = []
    for i, (w, length, d, rot) in enumerate(parts):
        g0, g1 = done / total, (done + length) / total
        c, point = upseg(bone, point, w, length, d, rot, horn_paint(color, tip, g0, g1, glow and i == len(parts) - 1))
        out.append(c)
        done += length
    return out


def thorn(bone, base, length, rot, w=1, color=WGOLD, tip=EMBER):
    def fn(c):
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, tip, tip=color, grad=(0.0, 1.0), span=1.4, metal=True)
    return upseg(bone, base, w, length, w, rot, fn, inflate=-0.15)[0]


def chain(bone, top, links, ember=True):
    """Black iron links hanging from `top`, a coal caught in the last."""
    x, y, z = top
    for i in range(links):
        link = bone.cube((x - 0.5, y - 2, z - 0.5), (1, 2, 1), -0.22 if i % 2 else -0.12)
        for f in link.faces:
            with paint(f) as p:
                g = Grid(p)
                p.fill(shade(IRON, 1.6 if i % 2 else 1.3))
                if f in sides(link):
                    g.set(0, 0, mix(IRON, "#ffffff", 0.5)).set(0, g.H - 1, "#08060a").set(1, g.H - 1, "#08060a")
        y -= 1.55
    if ember:
        coal = bone.cube((x - 0.5, y - 1.3, z - 0.5), (1, 1, 1), 0.05)
        glowing(coal)


def claw(bone, base, length, rot):
    def fn(c):
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, "#4a3e52", tip=CLAW, grad=(0.0, 1.0), span=1.2)
    return downseg(bone, base, 1, length, 1, rot, fn, inflate=-0.12)[0]


# ------------------------------------------------------------------------------------------ the head
FACE = [  # 14 x 14 cells: the crown hides the top rows, the jaw the bottom ones
    "..............",
    "..............",
    "..............",
    "dhhhhhlvlhhhhd",
    "dhhhhhllhhhhhd",
    "kkkhhhllhhhkkk",
    "dkkkkhllhkkkkd",
    "drYYEkllkEYYrd",
    "dkrEEkllkEErkd",
    "dhkkkhllhkkkhd",
    "dkhhhkkkkhhhkd",
    "dkdhhhhhhhhdkd",
    "dkkwkkkkkkwkkd",
    "kkkkkkkkkkkkkk",
]
JAW = [
    "dwkkkkkkwd",
    "kwEYYYYEwk",
    "dkwEEEEwkd",
    "ddkwkkwkdd",
]


def build_head(rig):
    head, sk = rig.head, rig.skull
    top = rig.top
    hide(sk, 1, 0.8)
    pal = {"d": shade(HIDE, 0.7), "h": HIDE, "l": mix(HIDE, FACET, 0.6), "v": EMBER, "k": "#0a070c",
           "r": EMBER_D, "E": EMBER, "Y": EMBER_L, "w": BONE_C}
    with paint(sk.front) as p:
        Grid(p).art(FACE, pal)
    # the brows: two heavy ridges sloping down to the nose, a scowl
    for sx in (-1, 1):
        b = head.cube((sx * 1.9 - 2, top + 4.1, sk.origin[2] - 0.7), (4, 1, 2), 0.05, (0, 0, sx * 14), (sx * 0.2, top + 4.6, sk.origin[2]))
        toon(b, shade(HIDE, 0.9))
        with paint(b.front) as p:
            g = Grid(p)
            for x in range(g.W):
                g.set(x, g.H - 1, "#0a070c")
    # cheekbones: gaunt and sharp
    for sx in (-1, 1):
        cb = head.cube((sx * 2.9 - 0.5, top + 1.5, sk.origin[2] - 0.5), (1, 2, 3), 0.0, (0, 0, sx * -10), (sx * 2.9, top + 2.5, sk.origin[2]))
        hide(cb, 4 + sx, 0.0)
    # the fanged jaw, its throat molten
    jaw = head.cube((-2.5, top - 1.2, sk.origin[2] - 0.6), (5, 2, 4), 0.1)
    hide(jaw, 2, 0.3)
    with paint(jaw.front) as p:
        Grid(p).art(JAW, pal)
    chin = head.cube((-1, top - 2.6, sk.origin[2] - 0.2), (2, 2, 2), -0.1, (-20, 0, 0), (0, top - 1.2, sk.origin[2] + 0.5))
    hide(chin, 3, 0.0)
    for sx in (-1, 1):  # long upper fangs over the jaw
        fang = head.cube((sx * 1.6 - 0.5, top - 1.4, sk.origin[2] - 0.9), (1, 2, 1), -0.18)
        for f in fang.faces:
            with paint(f) as p:
                pixel_shade(p, "#f4eedc", tip=BONE_C, grad=(0.0, 1.0), span=1.0)
    # swept-back pointed ears
    for sx in (-1, 1):
        upseg(head, (sx * 3.6, top + 3.0, 0.5), 1, 4, 2, (-60, 0, sx * 55), lambda c: hide(c, 9, 0.5))
    # the crown: a band of withered gold, ember gems, grown into a ring of horns
    band = head.cube((-4, top + 5, -4), (8, 2, 8), 0.15)
    gold(band, WGOLD_D, 11)
    hollow(band)
    for f in (band.front, band.back, band.left, band.right):
        with paint(f) as p:
            g = Grid(p)
            for x in (2, g.W - 3):
                g.set(x, 1, EMBER_D).set(x, 2, EMBER)
            g.set(g.W // 2 - 1, 1, EMBER).set(g.W // 2, 1, EMBER).set(g.W // 2 - 1, 2, EMBER_L).set(g.W // 2, 2, EMBER)
    # the crown's front peak over the brow, a gem burning in it
    peak = head.cube((-1.5, top + 5.5, -4.6), (3, 3, 1), 0.0)
    gold(peak, None, 12)
    with paint(peak.front) as p:
        g = Grid(p)
        g.art(["XX..XX", "X....X", "......", "......", "......", "......"], {"X": CLEAR})
        g.art(["..rr..", ".rEEr.", ".rYEr.", "..rr.."], {"r": EMBER_D, "E": EMBER, "Y": EMBER_L}, 0, 1)
    for f in (peak.left, peak.right, peak.back):
        with paint(f) as p:
            Grid(p).art(["X.", "X."], {"X": CLEAR})
    # broken points round the band
    for x, z, length in ((-3.6, -4.1, 2), (3.6, -4.1, 2), (-4.1, 0.0, 1), (4.1, 0.0, 2), (-3.0, 4.1, 1), (3.0, 4.1, 2)):
        rot = (-(z / 4.1) * 14 if abs(z) > 3 else 0, 0, (x / 4.1) * 14 if abs(x) > 3 else 0)
        upseg(head, (x, top + 6.8, z), 1, length, 1, rot, lambda c: gold(c, None, 13), -0.1)
    # the great horns: out of the crown at the temples, sweeping out, back and up, the tips hot
    for sx in (-1, 1):
        horn(head, (sx * 3.6, top + 5.6, -0.2), [(3, 4, 3, (-12, 0, sx * 72)), (2, 4, 2, (-30, 0, sx * 38)),
                                                (2, 4, 2, (-40, 0, sx * 8)), (1, 4, 1, (-28, 0, sx * -18))],
             OBS, WGOLD, True)
        # the ring's lesser horns, over the brow and behind
        horn(head, (sx * 2.4, top + 6.8, -3.3), [(1, 3, 1, (10, 0, sx * 20)), (1, 2, 1, (-14, 0, sx * 6))], OBS, WGOLD, True)
        horn(head, (sx * 2.0, top + 6.8, 3.2), [(1, 3, 1, (-34, 0, sx * 12)), (1, 2, 1, (-62, 0, sx * 6))], OBS, WGOLD, True)
    # a mane of black spines down the back of the skull
    for k, (y, rx) in enumerate(((top + 4.5, -70), (top + 2.5, -82), (top + 0.5, -96))):
        upseg(head, (0, y, sk.origin[2] + sk.size[2] - 0.3), 1, 3 - k // 2, 1, (rx, 0, 0), horn_paint(OBS, EMBER_D, 0, 1))


# ------------------------------------------------------------------------------------------ the body
def build_body(rig):
    body = rig.body
    hide(rig.torso, 2, 1.2)
    with paint(rig.torso.front) as p:  # the belly's plates of rock, ridged
        g = Grid(p)
        for y in (16, 19, 22):
            for x in range(4, g.W - 4):
                g.set(x, y, "#0c0a10")
        for y in range(14, 24):
            g.set(g.W // 2, y, "#0c0a10")
    # the cuirass of black iron, gold-trimmed, molten light in its seam
    cu = body.cube((-5, 19, -3), (10, 8, 6), 0.0)
    iron(cu, WGOLD, 1)
    hollow(cu)
    with paint(cu.front) as p:
        g = Grid(p)
        for x in range(g.W):
            g.set(x, 7, EMBER_D)
            if x % 3 == 1:
                g.set(x, 7, EMBER)
    with paint(cu.back) as p:  # the back: a ridge of plates
        g = Grid(p)
        for k in range(3):
            for x in range(6 + k, g.W - 6 - k):
                g.set(x, 3 + k * 4, shade(IRON, 0.6)).set(x, 4 + k * 4, mix(IRON, WGOLD, 0.5))
    # pectoral plates of black iron edged in gold, layered over the cuirass, thorned tracery
    for sx in (-1, 1):
        pec = body.cube((sx * 2.7 - 2, 22.2, -3.5), (4, 4, 1), 0.0, (0, sx * -8, sx * 4), (sx * 2.7, 24, -3))
        iron(pec, WGOLD, 2 + sx)
        with paint(pec.front) as p:
            g = Grid(p)
            for y in range(g.H):
                g.set(0 if sx > 0 else g.W - 1, y, WGOLD)
            for k in range(2):
                x = 2 + k * 3
                g.set(x, 3, WGOLD).set(x + 1, 4, WGOLD).set(x, 5, WGOLD_D).set(x + 1, 4 + 1, EMBER_D)
    # the keel: a gold spine with a skull, its eyes burning, a molten drip below
    keel = body.cube((-1.5, 19.6, -3.9), (3, 7, 1), 0.0)
    gold(keel, None, 3)
    with paint(keel.front) as p:
        skull_art(p, SKULL6, 0, 1, mix(BONE_C, WGOLD, 0.35))
        g = Grid(p)
        for y in range(8, g.H - 1):
            g.set(2, y, EMBER if y % 3 else EMBER_L).set(3, y, EMBER_D)
    # gorget: a collar of gold round the neck, thorns standing from its sides and back
    gor = body.cube((-4, 25.5, -3.2), (8, 2, 6), 0.25)
    gold(gor, WGOLD_D, 4)
    hollow(gor)
    for x, z, rot in ((-3.4, 2.6, (-30, 0, -20)), (3.4, 2.6, (-30, 0, 20)), (0, 2.8, (-35, 0, 0))):
        thorn(body, (x, 27.3, z), 2, rot)
    # the belt and its skull buckle, chains slung from it, coals in their ends
    belt = body.cube((-5, 14, -3), (10, 2, 6), 0.0)
    iron(belt, WGOLD, 5)
    hollow(belt)
    buckle = body.cube((-1.5, 13.4, -3.8), (3, 3, 1), 0.0)
    gold(buckle, None, 6)
    with paint(buckle.front) as p:
        skull_art(p, SKULL6, 0, 0, mix(BONE_C, WGOLD, 0.25))
    for sx in (-1, 1):
        chain(body, (sx * 4.4, 14.2, -3.3), 3)
        chain(body, (sx * 5.2, 14.4, 0.0), 4)
    # loincloth: a ragged crimson panel in front, a longer one behind, both singed
    front = body.cube((-2.5, 3, -3.6), (5, 11, 1), 0.0, (-4, 0, 0), (0, 14, -3.1))
    cloth(front, CRIMSON, WGOLD, 1, 2, True, True)
    for sx in (-1, 1):  # behind, two flaps either side of the tail
        rear = body.cube((-3.6 if sx < 0 else 0.6, 3, 3.1), (3, 11, 1), 0.0, (8, 0, sx * -5), (sx * 2.1, 14, 3.1))
        cloth(rear, shade(CRIMSON, 0.9), WGOLD, 2 + sx, 3, True, False, 1)
    # the mantle: a high ragged collar and two long tails of crimson down the back, between the wings
    col = body.cube((-4.5, 24.5, 3.4), (9, 5, 1), 0.0, (-22, 0, 0), (0, 24.5, 3.9))
    cloth(col, shade(CRIMSON, 0.85), WGOLD, 3, 2, False, False, 0)
    for f in (col.front, col.back):
        with paint(f) as p:
            g = Grid(p)
            for x in range(g.W):
                g.set(x, g.H - 1, WGOLD)
    for sx in (-1, 1):
        x0 = 1.2 if sx > 0 else -5.2
        m = body.cube((x0, 7, 3.0), (4, 18, 1), 0.0, (9, 0, sx * -4), (x0 + 2, 25, 3.0))
        cloth(m, CRIMSON, WGOLD, 4 + sx, 4, True, False, 3)
    # a long tail, ridged with spines, a barbed tip, out between the mantle's tails
    point = np.array([0, 15.0, 2.6])
    parts = [(2, 4, 2, (58, 0, 0)), (2, 4, 2, (70, 0, -6)), (1, 4, 1, (80, 0, 4)), (1, 3, 1, (72, 0, 10))]
    for i, (w, length, d, rot) in enumerate(parts):
        _c, nxt = downseg(body, point, w, length, d, rot, lambda c, i=i: hide(c, 20 + i, 1.0))
        if 0 < i < 3:
            thorn(body, tuple(point + np.array([0, 0.3, 0])), 2, (-35, 0, 0), color=OBS, tip=WGOLD)
        point = nxt
    barb = body.cube((point[0] - 1.5, point[1] - 0.5, point[2] - 1), (3, 1, 2), 0.0, (parts[-1][3][0], 0, 0), tuple(point))
    gold(barb, None, 8)
    downseg(body, point, 1, 2, 1, (parts[-1][3][0], 0, 0), horn_paint(OBS, EMBER, 0, 1, False, False))


# ------------------------------------------------------------------------------------------ the arms
def build_arms(rig):
    for k, (limb, sx) in enumerate(zip(rig.arm_l, (-1, 1))):
        bone = limb.bone
        hide(rig.arms_c[k], 30 + k, 1.0)
        cx = limb.x0 + limb.w / 2  # +-6
        out = limb.x0 if sx < 0 else limb.x0 + limb.w  # the outer face's x
        # a heavy, corded upper arm
        ua = bone.cube((cx - 2 + sx * 0.4, 19, -2), (4, 6, 4), 0.0)
        hide(ua, 32 + k, 1.3)
        # the vambrace, a gold cuff, thorns down its outer edge
        vb = bone.cube((cx - 2, 14, -2), (4, 5, 4), 0.25)
        iron(vb, WGOLD, 34 + k, True)
        cuff = bone.cube((cx - 2, 18.2, -2), (4, 1, 4), 0.5)
        gold(cuff, None, 36 + k)
        hollow(cuff)
        for j in range(3):
            thorn(bone, (out + sx * 0.1, 14.6 + j * 1.5, 0), 2, (0, 0, sx * 70), color=WGOLD, tip=EMBER)
        # the clawed hand
        fist = bone.cube((cx - 2, 10.5, -2), (4, 3, 4), 0.0)
        hide(fist, 38 + k, 0.5)
        with paint(fist.front) as p:
            g = Grid(p)
            for j in range(4):
                g.set(j * 2, 1, mix(HIDE, FACET, 0.7)).set(j * 2 + 1, 1, mix(HIDE, FACET, 0.4))  # knuckles
        for j in range(4):
            x = cx - 1.5 + j
            if sx < 0:  # the sword hand: talons curled over the grip
                claw(bone, (x, 11.0, -2.0), 2, (-55, 0, 0))
            else:  # the open hand: long hooked talons
                claw(bone, (x, 10.8, -1.4), 3, (-25 + j * 3, 0, (j - 1.5) * -6))
        if sx < 0:
            claw(bone, (cx + 1.8, 12.4, -1.5), 2, (-40, 0, 40))  # the thumb
        else:
            claw(bone, (cx - 1.8, 12.0, -1.5), 2, (-30, 0, -30))
        # the pauldron: a dome of iron, a gold lame and an iron one below it, a skull on its face, thorns on its crest
        rz = -sx * 14
        dome = bone.cube((cx - 3, 23.2, -3), (6, 4, 6), 0.2, (0, 0, rz), (cx, 27, 0))
        iron(dome, WGOLD, 40 + k)
        with paint(dome.top) as p:
            g = Grid(p)
            for y in range(g.H):
                g.set(g.W // 2 - 1, y, WGOLD).set(g.W // 2, y, shade(WGOLD, 0.8))
        for j, (y, h, rzz, mat) in enumerate(((21.4, 3, -sx * 22, "gold"), (19.6, 3, -sx * 30, "iron"))):
            lame = bone.cube((cx - 2.6 + sx * 0.6, y, -2.8), (5, h, 6), 0.1, (0, 0, rzz), (cx, 24.5, 0))
            if mat == "gold":
                gold(lame, WGOLD_D, 42 + k)
            else:
                iron(lame, WGOLD, 44 + k, True)
            hollow(lame)
        # the skull boss on the pauldron's outer face
        sk = bone.cube((out + sx * 1.3 - 1, 22.6, -1.5), (2, 3, 3), 0.0, (0, 0, rz), (cx, 27, 0))
        gold(sk, None, 46 + k)
        with paint(sk.right if sx < 0 else sk.left) as p:
            skull_art(p, SKULL6, 0, 0, mix(BONE_C, WGOLD, 0.2))
        # thorns along the crest, curving up and out
        for j, z in enumerate((-1.6, 0.0, 1.6)):
            base = (cx + sx * (1.8 + 0.4 * (j == 1)), 26.8 + 0.2 * (j == 1), z)
            horn(bone, base, [(1, 3 + (j == 1), 1, (-z * 8, 0, sx * 35)), (1, 2, 1, (-z * 10, 0, sx * 10))], OBS, WGOLD, True)
        # chains from the pauldron's front edge
        chain(bone, (cx + sx * 2.0, 20.0, -3.0), 3)
        chain(bone, (cx + sx * 0.4, 19.6, -3.0), 2, False)


# ------------------------------------------------------------------------------------------ the legs
def build_legs(rig):
    for k, (limb, sx) in enumerate(zip(rig.leg_l, (-1, 1))):
        bone = limb.bone
        bone.cubes.remove(rig.legs_c[k])  # rebuilt as a digitigrade leg
        cx = limb.x0 + limb.w / 2
        # haunch and thigh, slanting forward to a high knee
        _thigh, knee = downseg(bone, (cx, 14.6, 0.2), 4, 8, 5, (-24, 0, 0), lambda c: hide(c, 50 + k, 1.2), 0.15)
        # an iron tasset over the thigh's front
        tas = bone.cube((cx - 2.5, 14.6 - 5, 0.2 - 3.1), (5, 5, 1), 0.0, (-24, 0, sx * -6), (cx, 14.6, 0.2))
        iron(tas, WGOLD, 52 + k)
        with paint(tas.front) as p:
            g = Grid(p)
            for y in range(2, g.H - 1):
                g.set(g.W // 2, y, EMBER if y % 3 else EMBER_L).set(g.W // 2 - 1, y, EMBER_D)
        # the shin, slanting back to a raised heel, an iron greave over it
        shin, ankle = downseg(bone, tuple(knee + np.array([0, 0.4, 0])), 3, 7, 3, (36, 0, 0), lambda c: hide(c, 54 + k, 0.8))
        greave = bone.cube(tuple(np.array(shin.origin) + np.array([0, 1, -0.2])), (3, 5, 3), 0.35, (36, 0, 0), shin.pivot)
        iron(greave, WGOLD, 56 + k, True)
        hollow(greave)
        # the knee: a gold cop and a spike
        kc = bone.cube((knee[0] - 1.5, knee[1] - 1.2, knee[2] - 2.2), (3, 3, 2), 0.15)
        gold(kc, WGOLD_D, 58 + k)
        with paint(kc.front) as p:
            Grid(p).art(["..rr..", ".rEEr.", ".rYEr.", "..rr.."], {"r": EMBER_D, "E": EMBER, "Y": EMBER_L}, 0, 1)
        thorn(bone, tuple(knee + np.array([0, 0.4, -2.0])), 2, (55, 0, 0), color=WGOLD_D, tip=EMBER)
        # the raised foot: a short upright bone down to the toes
        _meta, foot = downseg(bone, tuple(ankle + np.array([0, 0.7, 0])), 2, 3, 2, (-22, 0, 0), lambda c: hide(c, 60 + k, 0.4), 0.1)
        pad = bone.cube((cx - 1.5, 0, foot[2] - 1.8), (3, 1, 3), 0.0)
        hide(pad, 62 + k, 0.0)
        for j, dx in enumerate((-1.1, 0.0, 1.1)):  # three toes, splayed, black talons
            ln = 3 if j == 1 else 2
            toe = bone.cube((cx + dx - 0.5, 0, foot[2] - 1.8 - ln), (1, 1, ln), 0.05, (0, dx * -14, 0), (cx + dx, 0.5, foot[2] - 1.8))
            hide(toe, 64 + j, 0.0)
            tal = bone.cube((cx + dx - 0.5, 0, foot[2] - 2.6 - ln), (1, 1, 1), -0.1, (0, dx * -14, 0), (cx + dx, 0.5, foot[2] - 1.8))
            for f in tal.faces:
                with paint(f) as p:
                    p.fill(CLAW)
                    Grid(p).set(0, 0, "#5a4e62")
        spur = bone.cube((cx - 0.5, 0.2, foot[2] + 0.8), (1, 1, 2), -0.05, (25, 0, 0), (cx, 0.7, foot[2] + 0.8))
        horn_paint(OBS, WGOLD, 0, 1)(spur)


# ------------------------------------------------------------------------------------------ the wings
def build_wings(rig):
    z = rig.back + 0.5
    for sx in (-1, 1):
        bone = rig.rwing if sx < 0 else rig.lwing
        root = np.array([sx * 2.0, rig.top - 3, z])
        arm_rot = (0, sx * -25, sx * 64)
        _arm, wrist = upseg(bone, root, 2, 11, 2, arm_rot, horn_paint("#3a2e3a", OBS, 0, 1))
        # the wrist: a knuckle of gold, a hooked claw, a burning stud
        kn = bone.cube((wrist[0] - 1, wrist[1] - 1, wrist[2] - 1), (2, 2, 2), 0.15)
        gold(kn, None, 70)
        for f in sides(kn):
            with paint(f) as p:
                Grid(p).art(["....", ".EY.", ".EE.", "...."], {"E": EMBER, "Y": EMBER_L})
        horn(bone, wrist + np.array([0, 0.6, 0]), [(1, 2, 1, (0, 0, sx * -20)), (1, 2, 1, (0, 0, sx * 40))], OBS, WGOLD, True)
        fingers = [(sx * 96, 17), (sx * 122, 16), (sx * 148, 14), (sx * 172, 11)]
        rnd = random.Random(sx + 5)
        for j, (rz, length) in enumerate(fingers):
            rot = (0, sx * -20, rz)
            fing = bone.cube((wrist[0] - 0.5, wrist[1], wrist[2] - 0.5), (1, length, 1), 0.05, rot, tuple(wrist))
            horn_paint("#3a2e3a", OBS, 0, 1)(fing)
            tip = wrist + _rot(*rot) @ np.array([0, length - 0.3, 0])
            t = bone.cube((tip[0] - 0.5, tip[1], tip[2] - 0.5), (1, 2, 1), -0.15, rot, tuple(tip))
            horn_paint(WGOLD, EMBER, 0, 1, rings=False)(t)
            # the membrane between this finger and the next (or the flank)
            nxt = fingers[j + 1][0] if j + 1 < len(fingers) else sx * 198
            nlen = fingers[j + 1][1] if j + 1 < len(fingers) else 9
            mlen = int(min(length, nlen + 2))
            width = 8 if j < 3 else 6
            sheet = bone.cube((wrist[0] - width / 2, wrist[1], wrist[2] - 0.5 + j * 0.06), (width, mlen, 1), -0.38,
                              (0, sx * -20, (rz + nxt) / 2), tuple(wrist))
            membrane(sheet, rnd, j)


def membrane(sheet, rnd, j):
    """Dark, tattered wing membrane: veins of ember light, a scalloped torn trailing edge, holes burnt through it
    and rimmed with fire. The front and back are painted as mirror images, so the holes go right through."""
    W, H = sheet.size[0] * 2, sheet.size[1] * 2  # in half-unit cells
    holes = [(rnd.randrange(3, W - 4), rnd.randrange(H // 3, H - 5), rnd.choice((1, 2))) for _ in range(1 + (j < 2))]
    cuts = [int((3 + j % 2) * 2 * math.sin(math.pi * (x + 0.5) / W)) + (rnd.randint(0, 2) if 0 < x < W - 1 else 0)
            for x in range(W)]
    veins = [rnd.randrange(1, W - 1) for _ in range(2)]
    for f in sheet.faces:
        with paint(f) as p:
            if f not in (sheet.front, sheet.back):  # a sheet: only its two broad faces are drawn
                p.clear()
                continue
            pixel_shade(p, "#3e1a22", tip="#160c12", grad=(0.0, 1.0), span=1.2, edge=0.3)
        if f not in (sheet.front, sheet.back):
            continue
        mirror = f is sheet.back
        with paint(f) as p:
            g = Grid(p)
            for vx in veins:  # thin ember veins out from the wrist
                x = W - 1 - vx if mirror else vx
                for y in range(H // 3, H):
                    g.tint(x, y, EMBER, 0.25 + 0.45 * (y / H))
            for hx, hy, r in holes:
                x = W - 1 - hx if mirror else hx
                for dy in range(-r - 1, r + 2):
                    for dx in range(-r - 1, r + 2):
                        d2 = dx * dx + dy * dy
                        if d2 <= r * r:
                            g.set(x + dx, hy + dy, CLEAR)
                        elif d2 <= (r + 1) * (r + 1) and g.solid(x + dx, hy + dy):
                            g.set(x + dx, hy + dy, EMBER if dy > 0 else EMBER_D)
            for x in range(W):  # the scalloped, torn trailing edge (the far end), rimmed with embers
                xx = W - 1 - x if mirror else x
                for kk in range(cuts[x]):
                    g.set(xx, kk, CLEAR)
                if cuts[x] < H:
                    g.set(xx, cuts[x], EMBER if x % 2 else EMBER_D)


# ------------------------------------------------------------------------------------------ the greatsword
def build_sword(rig):
    """A jagged flamberge of black iron, its wavy edges molten, a skull at the guard (after monsters.flamberge)."""
    w = rig.weapon
    x0 = rig.hx - 0.5  # -6.5: the blade's flat is one unit thick, centred on the hand
    gy = rig.hy - 1.5  # the grip's centre height (12.0)
    gz = rig.hz + 0.5  # -1.0
    grip_ = w.cube((x0, gy - 0.5, gz - 4.5), (1, 1, 7), 0.1)
    for f in grip_.faces:
        with paint(f) as p:
            p.fill("#1a1014")
            g = Grid(p)
            for x in range(g.W):
                for y in range(g.H):
                    if (x + y) % 3 == 0:
                        g.set(x, y, CRIMSON)
    pommel = w.cube((x0 - 0.5, gy - 1, gz + 2.5), (2, 2, 2), 0.0)
    gold(pommel, None, 80)
    with paint(pommel.back) as p:
        Grid(p).art(["....", ".EY.", ".EE.", "...."], {"E": EMBER, "Y": EMBER_L})
    # the guard: a block of iron, a gold skull on each side, thorned quillons curving towards the blade
    gb = w.cube((x0 - 0.5, gy - 1.5, gz - 6.0), (2, 3, 1), 0.2)
    iron(gb, WGOLD, 81)
    for f in (gb.right, gb.left):
        with paint(f) as p:
            skull_art(p, [".XX.", "XXXX", "EXXE", ".XX.", ".KK."], 0, 0, mix(BONE_C, WGOLD, 0.3))
    for sy in (-1, 1):
        _q, end = upseg(w, (x0 + 0.5, gy + sy * 1.2, gz - 5.5), 1, 4, 1, (90 - sy * 90 + sy * 30, 0, 0), lambda c: gold(c, WGOLD_D, 82))
        upseg(w, end, 1, 2, 1, (90 - sy * 90 + sy * 75, 0, 0), horn_paint(WGOLD, EMBER, 0, 1, True, False))
    # the blade: wavy segments, broadest near the guard, molten along both edges
    z = gz - 6.4
    for k, h in enumerate((5, 5, 4, 5, 4, 5, 4, 4, 3, 4, 3, 3, 2)):
        seg = w.cube((x0, gy - h / 2 + (0.5 if k % 2 else 0.0), z - 2), (1, h, 2), 0.0)
        blade_seg(seg, k)
        z -= 2
    tip = w.cube((x0, gy - 1, z - 2), (1, 2, 2), -0.05, (45, 0, 0), (x0 + 0.5, gy, z - 1))
    blade_seg(tip, 99)
    # jagged teeth along the spine near the guard
    for k in range(3):
        upseg(w, (x0 + 0.5, gy + 2.6, gz - 8.2 - k * 2.4), 1, 2, 1, (-35, 0, 0), horn_paint(IRON, EMBER, 0, 1, True, False), -0.1)


def blade_seg(c, k):
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, "#3a3442", span=1.4, base=1.0, metal=True)
            g = Grid(p)
            W, H = g.W, g.H
            if f in (c.right, c.left):  # the flats: a fuller of molten light down the middle
                mid = H // 2
                for x in range(W):
                    g.set(x, mid, EMBER if (x + k) % 3 else EMBER_L)
                    g.tint(x, mid - 1, EMBER_D, 0.6)
            if f in sides(c):  # the molten edges, top and bottom
                for x in range(W):
                    g.set(x, 0, EMBER_L).set(x, H - 1, EMBER)
                    if H > 4:
                        g.tint(x, 1, EMBER_D, 0.7)
                        g.tint(x, H - 2, EMBER_D, 0.7)
            if f in (c.top, c.bottom):
                for x in range(W):
                    for y in range(H):
                        g.set(x, y, EMBER_L if (x + y) % 2 else EMBER)


# ------------------------------------------------------------------------------------------ build
def build():
    rig = Rig(KEY, head=(7, 7, 7), torso=(9, 13, 5), arm=(3, 14, 3), leg=(4, 14, 4), gap=0.6, bones=("wings",),
              arm_drop=2, bounds=(5.0, 5.0, 2.0))
    build_head(rig)
    build_body(rig)
    build_arms(rig)
    build_legs(rig)
    build_wings(rig)
    build_sword(rig)
    return rig.m
