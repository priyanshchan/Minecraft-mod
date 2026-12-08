"""v11.12 boss: Evil Lord Envy, the Demon of Spite (all art is original).

A gaunt, hunched green-black demon, built on the frame of `evil_lord_envy` (monsters.demon): the same Rig call, so the
same bones, parents and pivots (root, body, head, rightArm, leftArm, rightLeg, leftLeg, weapon, offhand, rightWing,
leftWing), and the template's animations drive this model. No bones are added. The rig's boxy torso, arms, legs and
skull are swapped for thin, bony ones on the same bones.

Starved limbs and a caged ribcage over a sunken belly, a long skull with a stitched grin and a cluster of eyes, eyes
opening all over the body (painted into the hide and bulging out of it), antler horns swept back, a bony yoke over
narrow shoulders sprouting green venom crystals (more down the spine, at the elbows and knees), long hooked fingers
dripping bile, ragged rags and a belt of venom vials, long stilt legs with splayed toes, a thin barbed tail,
huge tattered wings hanging like a ruined cloak, and a long gnarled staff whose crook holds a bile-dripping lantern
of green fire. Glow is painted, as in monsters.py: green and pale-green texels.
"""
from __future__ import annotations

import math
import random

import numpy as np

import companions
from modelkit import shade, mix, rgba
from companions import paint, toon, toon_metal, toon_leather, pixel_shade, hollow, sides, _rot
from monsters import Rig

KEY = "evil_lord_envy"

SKIN = "#22463a"
SKIN_D = "#10281f"
GLOW = "#63ff6b"
GLOW_L = "#d8ffb0"
GLOW_D = "#1c6a30"
BILE = "#b8ff3a"
CRACK = (GLOW, GLOW_L, GLOW_D)
HORN = "#16241c"
BONE = "#cdd8b6"
BONE_D = "#7c8a6c"
IRON = "#2c4034"
IRON_L = "#48624e"
RAG = "#1a2c24"
CRYS = ("#0e5a2c", "#2fcf55", "#8cff9a", "#e8ffd8")
SCLERA = "#e6f5b4"
FW = 1  # which way +x-rotation leans: forward (toward -z) when 1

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



def hide(c, seed, density=1.0, eyes=0):
    skin(c, SKIN, CRACK, seed, density, "#8affc0", 0.12)
    if eyes:
        rnd = random.Random(seed * 31 + 3)
        for f in sides(c):
            with paint(f) as p:
                g = Grid(p)
                if g.W >= 5 and g.H >= 6:
                    for _ in range(eyes):
                        mini_eye(g, rnd.randrange(1, g.W - 3), rnd.randrange(1, g.H - 3))
    return c


def mini_eye(g, x, y):
    g.art([".WW.", "WIKW", ".WW."], {"W": SCLERA, "I": GLOW, "K": "#04120a"}, x, y)
    g.set(x, y - 1, SKIN_D).set(x + 1, y - 1, SKIN_D).set(x + 2, y - 1, SKIN_D)


def eyeball(bone, pos, s=2.0, face="front", d=1.2, seed=0):
    """An eye bulging out of the hide: lids dark, a pale ball, a green iris with a slit pupil."""
    x, y, z = pos
    c = bone.cube((x - s / 2, y - s / 2, z - d / 2), (s, s, d), 0.0)
    toon(c, SKIN_D)
    f = c.front if face == "front" else c.back
    with paint(f) as p:
        g = Grid(p)
        W, H = g.W, g.H
        for yy in range(H):
            for xx in range(W):
                edge = xx in (0, W - 1) or yy in (0, H - 1)
                g.set(xx, yy, SKIN_D if edge else SCLERA)
        for xx in range(1, W - 1):
            g.set(xx, 1, shade(SCLERA, 0.75)) if H > 3 else None
        cx, cy = W // 2, H // 2
        for xx in range(max(1, cx - 1), min(W - 1, cx + 1)):
            for yy in range(max(1, cy - 1), min(H - 1, cy + 1)):
                g.set(xx, yy, GLOW)
        g.set(max(1, cx - 1) + (seed % 2), cy, "#04120a")
        if H > 3:
            g.set(max(1, cx - 1) + (seed % 2), cy - 1, "#04120a")
    return c


def bony(c, color=BONE, seed=0):
    toon(c, color)
    rnd = random.Random(seed * 5 + 1)
    for f in sides(c):
        with paint(f) as p:
            g = Grid(p)
            pits(g, rnd, "#1a2a1c", max(1, g.W * g.H // 12))
    return c


def drop(bone, pos, ln=1.6):
    x, y, z = pos
    c = bone.cube((x - 0.4, y - ln, z - 0.4), (0.8, ln, 0.8), 0.0)
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, BILE, tip=GLOW, grad=(0.0, 1.0), span=0.6, base=0.5, edge=0.1)
            g = Grid(p)
            g.set(0, 0, GLOW_L)
    return c


# ------------------------------------------------------------------------------------------ the head
def build_head(rig):
    head, top = rig.head, rig.top
    head.cubes.remove(rig.skull)
    sk = head.cube((-2.8, top, -4.8), (5.6, 7.6, 6.8), 0.0)
    hide(sk, 1, 0.8, eyes=2)
    z0 = -4.8
    with paint(sk.front) as p:
        g = Grid(p)
        W = g.W
        eye = [".WW.", "WIIW", "WIKW", ".WW."]
        pal = {"W": SCLERA, "I": GLOW, "K": "#04120a"}
        g.art(eye, pal, 1, 6)
        g.art(eye, pal, W - 5, 6)
        g.art([".WW.", "WIKW", ".WW."], pal, 3, 2)  # the third eye on the brow
        for x in (1, 2, 3, 4, 6, 7, 8, 9):
            g.set(x, 5, SKIN_D) if x not in (4, 6) else None
        g.art(["WI", "II"], pal, 0, 10)
        g.art(["IW", "II"], pal, W - 2, 10)
        g.set(4, 9, "#04120a").set(6, 9, "#04120a").set(5, 10, SKIN_D)  # a skull's nose slits
        for x in range(1, W - 1):  # a stitched, too wide grin
            g.set(x, 12, "#04120a")
            g.set(x, 13, BONE if x % 2 else "#04120a")
            if x % 2 == 0:
                g.set(x, 14, "#04120a")
        for x in (3, 7):
            g.set(x, 14, BILE)
    for sx in (-1, 1):
        cb = head.cube((sx * 2.8 - 0.5, top + 1.2, z0 + 1.2), (1, 2.4, 3), 0.0, (0, 0, sx * -6), (sx * 2.8, top + 2, z0 + 2))
        bony(cb, BONE_D, 3 + sx)
        upseg(head, (sx * 2.6, top + 4.2, -1.0), 1.2, 5.5, 1.6, (-4, 0, sx * 82 - sx * 10), lambda c: hide(c, 9, 0.3))  # long drooping ears
    brow = head.cube((-3.2, top + 5.0, z0 - 0.4), (6.4, 1.2, 1.6), 0.0)
    hide(brow, 7, 0.0)
    with paint(brow.front) as p:
        Grid(p).hline(0, SKIN_D).hline(1, SKIN_D)
    chin = head.cube((-0.7, top - 1.6, z0 - 0.2), (1.4, 2.4, 1.4), 0.0, (-14 * FW, 0, 0), (0, top + 0.4, z0 + 0.7))
    bony(chin, BONE, 8)
    for k, x in enumerate((-1.8, 0, 1.8)):
        drop(head, (x, top - 0.4, z0 - 0.3), 1.8 - (k == 1) * 0.4)
    # antler horns swept back and up, tines branching off, venom crystals in the burr
    for sx in (-1, 1):
        horn(head, (sx * 1.6, top + 7.0, -1.2), [(1.8, 4, 1.8, (-22 * FW, 0, sx * 20)), (1.4, 4, 1.4, (-48 * FW, 0, sx * 26)), (1.0, 4, 1.0, (-72 * FW, 0, sx * 30))], HORN, "#3a6a48", GLOW)
        horn(head, (sx * 2.0, top + 7.2, -1.8), [(1.2, 3, 1.2, (8 * FW, 0, sx * 40)), (0.9, 2.4, 0.9, (-12 * FW, 0, sx * 20))], HORN, "#3a6a48", GLOW)
        horn(head, (sx * 2.4, top + 6.6, 0.6), [(1.0, 2.6, 1.0, (-40 * FW, 0, sx * 50))], HORN, "#3a6a48", GLOW)
        crystal(head, (sx * 1.0, top + 7.2, 1.2), 1.2, 3.5, (-18 * FW, 0, sx * 12), CRYS)
    crystal(head, (0, top + 7.2, 0.4), 1.4, 4.2, (-10 * FW, 0, 0), CRYS)
    hz = np.array([0, 0, 0])


# ------------------------------------------------------------------------------------------ the body
def build_body(rig):
    body = rig.body
    top, lt = rig.top, rig.leg_top
    body.cubes.remove(rig.torso)
    # the narrow, hunched chest: a caged ribcage (bars of bone) over a sunken belly, a spine of knobs behind
    ch = body.cube((-3.4, 19.4, -2.5), (6.8, 7.4, 5), 0.0, (10 * FW, 0, 0), (0, 17, 0))
    hide(ch, 11, 1.2, eyes=1)
    ab = body.cube((-2.6, 13.8, -2.0), (5.2, 6, 4), 0.0, (6 * FW, 0, 0), (0, 15, 0))
    hide(ab, 12, 1.0)
    for k in range(5):  # the ribs: bars across the front and round each side, shorter towards the waist
        y = 25.4 - k * 1.8
        w = 7.0 - k * 0.45
        rb = body.cube((-w / 2, y, -3.0), (w, 0.8, 0.9), 0.0, (10 * FW + k * 0.8 * FW, 0, 0), (0, 17, 0))
        bony(rb, BONE, 20 + k)
        for sx in (-1, 1):
            sd = body.cube((sx * w / 2 - 0.4, y, -3.0), (0.8, 0.8, 4.6), 0.0, (10 * FW, 0, 0), (0, 17, 0))
            bony(sd, BONE_D, 30 + k + sx)
    brs = body.cube((-0.5, 19.6, -3.2), (1, 6.6, 0.9), 0.0, (10 * FW, 0, 0), (0, 17, 0))
    bony(brs, BONE, 40)
    for k in range(7):  # the spine
        sp = body.cube((-0.8, 14.5 + k * 1.8, 2.0 - k * 0.1), (1.6, 1.5, 1.4), 0.0, (10 * FW, 0, 0), (0, 17, 0))
        bony(sp, BONE_D, 41 + k)
    for k, (y, ln) in enumerate(((16.4, 3.0), (18.4, 3.6), (20.4, 4.6), (22.4, 5.6), (24.2, 5.0))):  # crystals up the spine
        crystal(body, (((k % 3) - 1) * 0.5, y, 3.2), 1.4, ln, ((-52 - k * 2) * FW, 0, ((k % 3) - 1) * 14), CRYS)
    # the bony yoke across the shoulders, spurs and venom crystals
    yk = body.cube((-6.8, 24.4, -1.7), (13.6, 1.6, 3.4), 0.1)
    bony(yk, BONE_D, 50)
    hide_top = body.cube((-1.4, 26.0, -1.3), (2.8, 2.2, 2.6), 0.0, (10 * FW, 0, 0), (0, 25, 0))
    hide(hide_top, 51, 0.6)  # the long neck
    for sx in (-1, 1):
        sp = body.cube((sx * 6.0 - 1.6, 25.6, -1.6), (3.2, 1.0, 3.2), 0.2)
        plate(sp, IRON, GLOW_D, CRACK, 52 + sx, 0.8)
        for k, (dx, ln, rz, rx) in enumerate(((0.2, 6.0, 14, 0), (-0.8, 4.4, 38, -10), (1.2, 4.6, -12, 14), (0.4, 3.4, 26, -30))):
            crystal(body, (sx * (6.0 + dx), 26.2, rx * 0.06), 1.5 - (k > 1) * 0.3, ln, (rx * FW, 0, sx * rz), CRYS)
    # a belt of venom vials and ragged rags falling from it
    belt = body.cube((-3.0, 13.2, -2.5), (6, 1.4, 5), 0.2)
    toon_leather(belt, "#2a1c18") if False else plate(belt, IRON, GLOW_D)
    hollow(belt)
    for k, x in enumerate((-2.4, -0.8, 0.8, 2.4)):
        v = body.cube((x - 0.5, 11.2, -3.2), (1, 2, 1), 0.0)
        for f in v.faces:
            with paint(f) as p:
                pixel_shade(p, GLOW if k % 2 else BILE, tip=GLOW_D, grad=(0.0, 1.0), span=0.8, base=0.4)
                g = Grid(p)
                g.set(0, 0, GLOW_L)
        cap = body.cube((x - 0.5, 13.0, -3.2), (1, 0.6, 1), 0.05)
        toon_metal(cap, IRON_L)
    fr = body.cube((-2.4, 3.2, -3.0), (4.8, 10, 1), 0.0, (-3, 0, 0), (0, 13.4, -2.6))
    cloth(fr, RAG, GLOW_D, GLOW, 1, 4, True, 3)
    for sx in (-1, 1):
        sd = body.cube((sx * 3.0 - 1.2, 5.0, -2.2), (2.4, 8.2, 1), 0.0, (0, 0, sx * 8), (sx * 3.0, 13.4, -1.7))
        cloth(sd, shade(RAG, 1.2), GLOW_D, GLOW, 2 + sx, 4, True, 2)
    bk = body.cube((-3.6, 2.0, 2.6), (7.2, 11.4, 1), 0.0, (5, 0, 0), (0, 13.4, 2.6))
    cloth(bk, RAG, GLOW_D, GLOW, 4, 5, True, 4)
    # eyes opening all over the torso
    for pos, s in (((-1.6, 24.0, -3.2), 2.0), ((1.4, 22.2, -3.3), 2.0), ((-2.0, 20.2, -3.0), 1.6), ((2.0, 19.0, -3.0), 1.6), ((0.0, 17.0, -2.4), 2.0), ((-0.4, 15.4, -2.1), 1.5)):
        eyeball(body, pos, s, "front", 1.0, int(pos[1]))
    for pos in ((-2.4, 23.0, 3.2), (2.2, 20.0, 3.1)):
        eyeball(body, pos, 2.0, "back", 1.0, int(pos[1]))
    # a thin barbed tail
    point = np.array([0, 14.6, 3.2])
    parts = [(1.8, 5, 1.8, (62, 0, 0)), (1.5, 5, 1.5, (78, 0, -8)), (1.2, 5, 1.2, (96, 0, 6)), (1, 4, 1, (118, 0, -4))]
    for i, (w, ln, d, rot) in enumerate(parts):
        _c, nxt = downseg(body, point, w, ln, d, rot, lambda c, i=i: hide(c, 60 + i, 0.5))
        point = nxt
    crystal(body, tuple(point + np.array([0, -0.4, 0])), 2.2, 5, (-30, 0, 0), CRYS)
    crystal(body, tuple(point + np.array([0, -0.2, 0.2])), 1.4, 3.4, (-60, 0, 20), CRYS)


# ------------------------------------------------------------------------------------------ the arms
def build_arms(rig):
    for k, (limb, sx) in enumerate(zip(rig.arm_l, (-1, 1))):
        bone = limb.bone
        bone.cubes.remove(rig.arms_c[k])
        cx = limb.x0 + limb.w / 2
        out = cx + sx * 1.0
        ua = bone.cube((cx - 1, 18.6, -1), (2, 7.6, 2), 0.0)
        hide(ua, 70 + k, 1.0)
        elb = bone.cube((cx - 1.3, 17.4, -1.3), (2.6, 2, 2.6), 0.0)
        bony(elb, BONE_D, 72 + k)
        fa = bone.cube((cx - 0.9, 10.2, -0.9), (1.8, 7.8, 1.8), 0.0)
        hide(fa, 74 + k, 1.0, eyes=1)
        thorn(bone, (out + sx * 0.2, 18.2, 0.0), 3.4, (0, 0, sx * 72), BONE_D, GLOW, 1.2)
        crystal(bone, (cx, 18.8, 1.4), 1.3, 4.0, (-60 * FW, 0, 0), CRYS)
        eyeball(bone, (cx, 23.0, -1.6), 1.6, "front", 1.0, k)
        eyeball(bone, (cx, 14.6, -1.2), 1.6, "front", 1.0, k + 1)
        for y in (16.4, 12.0):  # rusted bands of iron on the starved arm
            bd = bone.cube((cx - 1, y, -1), (2, 1.2, 2), 0.3)
            plate(bd, IRON, GLOW_D, CRACK, 76 + k, 0.5)
            hollow(bd)
        palm = bone.cube((cx - 1.3, 8.6, -1.3), (2.6, 2.4, 2.6), 0.0)
        hide(palm, 78 + k, 0.4)
        # the fingers: long and double jointed, a hooked black claw dripping bile
        for j in range(4):
            x = cx - 1.0 + j * 0.67
            z = -0.6 + ((j + k) % 2) * 0.4
            base = (x, 9.0, z)
            if sx < 0:  # the staff hand: fingers curled forward round the staff
                _s1, e1 = downseg(bone, base, 0.7, 2.6, 0.7, (-60 * FW * -1 * -1, 0, 0), lambda c: hide(c, 80 + j, 0.0), -0.05)
                claw_seg(bone, tuple(e1 + np.array([0, 0.3, 0])), 1.6, (-110 * FW * -1 * -1, 0, 0), BONE_D, "#1c2a22", 0.6, GLOW)
            else:  # the open hand: fingers reaching down
                _s1, e1 = downseg(bone, base, 0.7, 3.0, 0.7, (-10 * FW * -1 * -1 + j * 2, 0, (j - 1.5) * -4), lambda c: hide(c, 80 + j, 0.0), -0.05)
                claw_seg(bone, tuple(e1 + np.array([0, 0.3, 0])), 2.2, (-30 * FW * -1 * -1, 0, (j - 1.5) * -6), BONE_D, "#1c2a22", 0.6, GLOW)
                if j % 2 == 0:
                    drop(bone, (e1[0], e1[1] - 2.0, e1[2] - 0.6), 1.5)
        claw_seg(bone, (cx + sx * 0.8, 9.6, -0.6), 2.0, (-30, 0, sx * 36), BONE_D, "#1c2a22", 0.7, GLOW)


# ------------------------------------------------------------------------------------------ the legs
def build_legs(rig):
    for k, (limb, sx) in enumerate(zip(rig.leg_l, (-1, 1))):
        bone = limb.bone
        bone.cubes.remove(rig.legs_c[k])
        cx = limb.x0 + limb.w / 2
        th = bone.cube((cx - 1.3, 7.6, -1.3), (2.6, 6.4, 2.6), 0.0)
        hide(th, 90 + k, 1.0, eyes=1)
        kn = bone.cube((cx - 1.5, 6.4, -1.5), (3, 2, 3), 0.0)
        bony(kn, BONE_D, 92 + k)
        sh = bone.cube((cx - 0.9, 1.4, -0.9), (1.8, 5.4, 1.8), 0.0)
        hide(sh, 94 + k, 0.9)
        thorn(bone, (cx, 7.6, -1.5), 3.4, (72 * FW, 0, 0), BONE_D, GLOW, 1.2)
        crystal(bone, (cx + sx * 0.4, 7.8, 1.4), 1.3, 3.4, (-40 * FW, 0, sx * 14), CRYS)
        eyeball(bone, (cx, 11.0, -1.6), 1.6, "front", 1.0, k + 3)
        bd = bone.cube((cx - 1.2, 4.0, -1.2), (2.4, 1.0, 2.4), 0.0)
        plate(bd, IRON, GLOW_D, CRACK, 96 + k, 0.3)
        ft = bone.cube((cx - 1.4, 0, -1.8), (2.8, 1.6, 3.6), 0.0)  # the foot, a long bony paw
        hide(ft, 98 + k, 0.3)
        for j, dx in enumerate((-1.0, 0.0, 1.0)):
            ln = 4.0 if j == 1 else 3.2
            toe = bone.cube((cx + dx - 0.5, 0, -1.8 - ln), (1, 1.2, ln), 0.0, (0, dx * -14, 0), (cx + dx, 0.6, -1.8))
            bony(toe, BONE, 100 + j)
            claw = bone.cube((cx + dx - 0.4, 0, -2.6 - ln), (0.8, 0.9, 1.2), -0.05, (0, dx * -14, 0), (cx + dx, 0.6, -1.8))
            for f in claw.faces:
                with paint(f) as p:
                    p.fill("#1c2a22")
        spur = bone.cube((cx - 0.5, 0.2, 1.6), (1, 1, 2.4), -0.05, (-30 * FW, 0, 0), (cx, 0.7, 1.6))
        bony(spur, BONE_D, 104)


# ------------------------------------------------------------------------------------------ the wings
def build_wings(rig):
    z = rig.back + 0.5
    for sx in (-1, 1):
        bone = rig.rwing if sx < 0 else rig.lwing
        root = np.array([sx * 2.0, rig.top - 3, z])
        _arm, wrist = upseg(bone, root, 1.6, 12, 1.6, (0, sx * -20, sx * 56), horn_paint(BONE_D, "#3a4a3a", 0, 1))
        kn = bone.cube((wrist[0] - 1, wrist[1] - 1, wrist[2] - 1), (2, 2, 2), 0.1)
        bony(kn, BONE_D, 110)
        for f in sides(kn):
            with paint(f) as p:
                Grid(p).art(["....", ".WI.", ".IK.", "...."], {"W": SCLERA, "I": GLOW, "K": "#04120a"})
        horn(bone, wrist + np.array([0, 0.6, 0]), [(1.2, 2.5, 1.2, (0, 0, sx * -24)), (0.9, 2.5, 0.9, (0, 0, sx * 36))], HORN, "#3a6a48", GLOW)
        crystal(bone, tuple(wrist + np.array([sx * 0.4, 0.4, 0])), 1.6, 5.5, (0, 0, sx * 28), CRYS)
        # the fingers hang down like the ribs of a ruined cloak, the membrane in rags between them
        fingers = [(sx * 112, 21), (sx * 136, 22), (sx * 156, 19), (sx * 174, 15)]
        widths = (8, 9, 8, 6)
        rnd = random.Random(sx + 23)
        for j, (rz, length) in enumerate(fingers):
            rot = (0, sx * -14, rz)
            fing = bone.cube((wrist[0] - 0.5, wrist[1], wrist[2] - 0.5), (1, length, 1), 0.0, rot, tuple(wrist))
            horn_paint(BONE_D, "#3a4a3a", 0, 1, None, True)(fing)
            tip = wrist + _rot(*rot) @ np.array([0, length - 0.3, 0])
            t = bone.cube((tip[0] - 0.5, tip[1], tip[2] - 0.5), (1, 2.4, 1), -0.15, rot, tuple(tip))
            horn_paint("#3a4a3a", GLOW, 0, 1, rings=False)(t)
            nxt = fingers[j + 1][0] if j + 1 < len(fingers) else sx * 196
            nlen = fingers[j + 1][1] if j + 1 < len(fingers) else 10
            mlen = int(min(length, nlen + 4))
            sheet = bone.cube((wrist[0] - widths[j] / 2, wrist[1], wrist[2] - 0.5 + j * 0.06), (widths[j], mlen, 1), -0.38,
                              (0, sx * -14, (rz + nxt) / 2), tuple(wrist))
            membrane(sheet, rnd, j, "#2a5a40", "#0a1812", GLOW, GLOW, GLOW_D, 5, 5, False)
            shred = bone.cube((tip[0] - 0.8, tip[1] - 3.5, tip[2] - 0.2), (1.6, 3.5, 0.6), -0.05, rot, tuple(tip))
            cloth(shred, "#1c3a2c", GLOW_D, GLOW, 120 + j, 4, False, 0)


# ------------------------------------------------------------------------------------------ the staff and its lantern
def build_staff(rig):
    """A long gnarled staff of bone and black wood, glowing runes up it, an eye on its shaft; its crook holds a lantern of
    green fire on a chain, bile dripping from it."""
    w = rig.weapon
    x, z = rig.hx, rig.hz - 0.9
    segs = [(0.0, 8.5), (8.0, 8.5), (16.0, 9.0), (24.5, 8.0)]
    for k, (y0, ln) in enumerate(segs):
        c = w.cube((x - 0.6, y0, z - 0.6), (1.2, ln, 1.2), 0.0)
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, "#2a3a30", span=1.4, base=1.0)
                g = Grid(p)
                if f in sides(c):
                    for y in range(1, g.H, 4):
                        g.hline(y, GLOW if (y // 4 + k) % 2 else GLOW_D)
        knob = w.cube((x - 1.0, y0 + ln - 0.8, z - 1.0), (2, 1.2, 2), 0.0)
        bony(knob, BONE_D, 130 + k)
    foot = w.cube((x - 1.0, 0, z - 1.0), (2, 1.2, 2), 0.0)
    plate(foot, IRON, GLOW_D)
    for k in range(3):
        thorn(w, (x, 0.8, z), 2.2, (FW * -80, 0, 0) if False else (80 * FW, k * 120 - 120 if False else 0, (k - 1) * 40), BONE_D, GLOW, 1.0)
    eyeball(w, (x, 18.6, z - 0.9), 2.0, "front", 1.0, 5)
    # the crook, curling forward over the lantern
    top = np.array([x, 32.0, z])
    parts = [(1.2, 3.0, 1.2, (26 * FW, 0, 0)), (1.2, 3.0, 1.2, (66 * FW, 0, 0)), (1.2, 3.0, 1.2, (104 * FW, 0, 0)), (1.0, 2.4, 1.0, (140 * FW, 0, 0))]
    point = top
    for i, (wd, ln, d, rot) in enumerate(parts):
        c, point = upseg(w, point, wd, ln, d, rot, lambda c, i=i: bony(c, BONE_D if i else IRON_L, 140 + i))
    hook = np.array(point)
    crystal(w, tuple(top + np.array([0, 0.0, 0.0])), 1.6, 3.2, (-24 * FW, 0, 0), CRYS)  # a crystal on the back of the crook
    crystal(w, tuple(top + np.array([0, 1.0, 0.8])), 1.2, 2.6, (-50 * FW, 0, 14), CRYS)
    # the chain and the lantern
    cx, cy, cz = hook[0], hook[1] - 0.2, hook[2]
    y = cy
    for i in range(3):
        ln = w.cube((cx - 0.4, y - 1.6, cz - 0.4), (0.8, 1.6, 0.8), 0.0)
        for f in ln.faces:
            with paint(f) as p:
                p.fill(shade(IRON_L, 1.2 if i % 2 else 0.9))
        y -= 1.3
    lt = y
    cap = w.cube((cx - 2.0, lt - 1.0, cz - 2.0), (4, 1.0, 4), 0.0)
    plate(cap, IRON, GLOW_D, CRACK, 150, 0.3)
    ring = w.cube((cx - 0.8, lt, cz - 0.8), (1.6, 1.2, 1.6), 0.0)
    toon_metal(ring, IRON_L)
    flame = w.cube((cx - 1.4, lt - 5.0, cz - 1.4), (2.8, 4.0, 2.8), -0.1)
    for f in flame.faces:  # the green fire in the glass, brightest at the heart
        with paint(f) as p:
            pixel_shade(p, GLOW_L, tip=GLOW, grad=(0.0, 1.0), span=1.0, base=0.2, edge=0.3)
            g = Grid(p)
            for yy in range(g.H):
                for xx in range(g.W):
                    if yy < 2 and abs(xx + 0.5 - g.W / 2) > (yy + 1) * 0.9:
                        g.set(xx, yy, GLOW_D)
    for dx, dz in ((-1.9, -1.9), (1.9, -1.9), (-1.9, 1.9), (1.9, 1.9)):
        bar = w.cube((cx + dx - 0.3, lt - 5.2, cz + dz - 0.3), (0.6, 4.4, 0.6), 0.0)
        toon_metal(bar, IRON)
    base = w.cube((cx - 2.0, lt - 6.2, cz - 2.0), (4, 1.0, 4), 0.0)
    plate(base, IRON, GLOW_D, CRACK, 151, 0.3)
    for k, (dx, dz, ln) in enumerate(((-1.0, -0.8, 2.0), (0.8, 0.9, 3.0), (0.0, -1.2, 1.4), (1.2, -0.6, 1.4))):
        drop(w, (cx + dx, lt - 6.2, cz + dz), ln)
    for sx in (-1, 1):
        thorn(w, (cx + sx * 2.0, lt - 6.2, cz), 2.4, (0, 0, sx * 150), IRON_L, GLOW, 0.9)


def build():
    rig = Rig(KEY, head=(7, 7, 7), torso=(9, 13, 5), arm=(3, 14, 3), leg=(4, 14, 4), gap=0.6, bones=("wings",),
              arm_drop=2, bounds=(5.0, 5.0, 2.0))
    centred(rig.m)
    build_head(rig)
    build_body(rig)
    build_arms(rig)
    build_legs(rig)
    build_wings(rig)
    build_staff(rig)
    return rig.m
