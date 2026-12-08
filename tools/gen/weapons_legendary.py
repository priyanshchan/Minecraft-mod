"""The legendary tier: finely painted 3D weapons (4 texels a unit) and their inventory icons. They stand one step
below the super-tier and god-tier arms: finer than the old rare weapons, lighter than the grand legend ones.

  * Wyrmsbane, the Dragon Hunter's Greatsword (greatsword, lightning): a broad blade of storm-blue steel with a
    jagged lightning fuller glowing pale yellow-white, a crossguard made from a dragon's jawbone lined with
    fangs, a dragon's claw clutching the base of the blade, a grip wound in dark scaled hide and a pommel that
    cages a crackling storm gem.
  * Staff of Seven Flames (staff, fire): a battle-mage's staff of blackened wood bound in brass, crowned by a
    brass ring that carries seven small flame-shaped crystals round a central ember orb, with little embers
    rising from it and a brass foot.

Built in weapons3d's weapon frame (the middle of the grip at the origin, up +Y, the flat of a blade facing
+-X). Single painted texels can glow here, not only whole boxes: the bolt in the blade and the cracks in the
staff's wood are lit in the dark.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image

from modelkit import shade, mix, rgba
from weapons3d import Weapon, GLOW_ALPHA
from icons import Sprite


class FineWeapon(Weapon):
    """A Weapon painted at 4 texels a unit whose single painted texels may glow."""

    def __init__(self, key, kind):
        super().__init__(key, kind, res=4)
        self.glow_texels = []  # (cube, face, x, y)

    def glow_px(self, cube, face, x, y, color):
        if 0 <= x < face.w and 0 <= y < face.h:
            face.px(x, y, color)
            self.glow_texels.append((cube, face, x, y))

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


# ------------------------------------------------------------------ helpers
def _dir_rot(d):
    """The rotation (rx, ry, 0) that turns +Y onto the unit vector d (Bedrock's order: X, then Y)."""
    dx, dy, dz = d
    ax = math.acos(max(-1.0, min(1.0, dy)))
    if ax < 1e-4:
        return None
    ay = math.atan2(dx, dz)
    return (round(-math.degrees(ax), 3), round(math.degrees(ay), 3), 0)


def seg(w, p, q, t, color, glow=False, inflate=0.0, extra=0.2, noise=3):
    """A t x n x t box laid from p to q (centred on the middle, long enough to close the joints)."""
    p, q = np.array(p, float), np.array(q, float)
    d = q - p
    length = float(np.linalg.norm(d))
    n = max(1, math.ceil(length + extra - 2 * inflate - 1e-6))
    mid = (p + q) / 2
    rot = _dir_rot(d / length) if length > 1e-6 else None
    return w.box(mid[0] - t / 2, mid[1] - n / 2, mid[2] - t / 2, t, n, t, color, glow=glow, inflate=inflate,
                 noise=noise, rotation=rot, pivot=tuple(mid) if rot else None)


def paint(face, fn):
    """Colours every texel of a face with fn(tx, ty) -> colour (None leaves it clear)."""
    for ty in range(face.h):
        for tx in range(face.w):
            c = fn(tx, ty)
            if c is not None:
                face.px(tx, ty, c)


def dist_to_path(pt, path):
    """Distance from pt = (z, y) to a polyline of (z, y) points."""
    best = 1e9
    px, py = pt
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(px - (ax + t * dx), py - (ay + t * dy)))
    return best


def noisy(rnd, c, amount=8):
    d = rnd.randint(-amount, amount)
    return tuple(max(0, min(255, v + d)) for v in c[:3]) + (255,)


# ================================================================== Wyrmsbane
STORM, STORM_L, STORM_D, STORM_DD = "#3d64a0", "#6f9fd8", "#27426e", "#16294a"
EDGE, EDGE_H = "#cfe6ff", "#f2f9ff"
BOLT_W, BOLT_Y, BOLT_D = "#fffdea", "#f9e98a", "#d9b84a"
BONE, BONE_L, BONE_D, BONE_DD = "#e7dcc0", "#f9f3df", "#ac9c7a", "#6f624a"
IRON, IRON_L, IRON_D = "#363a48", "#5d6478", "#1c1e28"
HORN, HORN_L, HORN_D = "#574840", "#a39280", "#2a2220"
SCALE, SCALE_L, SCALE_D = "#2c3430", "#56644f", "#141a18"
GEM_W, GEM_B, GEM_D = "#f8fdff", "#8fd0ff", "#3a8be0"

# the lightning fuller, as (z, y) points down the blade
BOLT = [(0.2, 6.2), (-0.95, 8.9), (0.9, 11.0), (-1.1, 13.8), (0.95, 16.4), (-0.7, 18.9), (0.55, 21.0), (0.0, 24.0)]
FORKS = [[(-1.1, 13.8), (-2.2, 15.3)], [(0.95, 16.4), (2.0, 18.4)], [(0.9, 11.0), (1.9, 12.2)]]


def paint_blade_face(w, c, side, y_top, width, z_lo, rnd, glow=True):
    """One flat of a blade segment: bevels, brushed storm-blue steel, and the glowing bolt of the fuller."""
    f = c.left if side > 0 else c.right  # +X is the 'left' face, -X the 'right' one
    W, H = f.w, f.h

    def zy(tx, ty):
        z = z_lo + (tx + 0.5) / 4 if side > 0 else z_lo + width - (tx + 0.5) / 4
        return z, y_top - (ty + 0.5) / 4

    for ty in range(H):
        for tx in range(W):
            z, y = zy(tx, ty)
            e = min(tx, W - 1 - tx)
            hw = width / 2
            # a shallow ridge down the middle: one half lit, the other in shade
            base = mix(STORM_D, STORM, min(1.0, 0.45 + (y - 5) / 38))
            base = shade(base, 1.0 + 0.12 * (1 if z < -0.2 else -1 if z > 0.2 else 0))
            if e == 0:
                col = EDGE_H
            elif e == 1:
                col = EDGE
            elif e == 2:
                col = STORM_L
            elif e == 3:
                col = mix(STORM_L, base, 0.5)
            else:
                col = shade(base, 1.0 + 0.05 * math.sin(tx * 2.1 + y * 0.9) + rnd.uniform(-0.04, 0.04))
            # scratches and tempering streaks
            if e > 3 and rnd.random() < 0.012:
                col = shade(STORM_L, 1.05)
            f.px(tx, ty, col)
    # the fuller: a dark groove round a glowing bolt
    for ty in range(H):
        for tx in range(W):
            z, y = zy(tx, ty)
            if y > 24.3 or y < 6.0 or abs(z) > 2.6:
                continue
            d = min(dist_to_path((z, y), BOLT), min(dist_to_path((z, y), p) + 0.1 for p in FORKS))
            if d < 0.13:
                w.glow_px(c, f, tx, ty, BOLT_W)
            elif d < 0.3:
                w.glow_px(c, f, tx, ty, BOLT_Y)
            elif d < 0.42:
                w.glow_px(c, f, tx, ty, BOLT_D)
            elif d < 0.62:
                f.px(tx, ty, STORM_DD)
            elif d < 0.8 and rnd.random() < 0.3:
                w.glow_px(c, f, tx, ty, "#9fc8ff")  # crackle round the bolt
    # edges of the box seen end on
    for g in (c.front, c.back):
        g.fill(EDGE)
        g.vline(0, EDGE_H)
    c.top.fill(EDGE)
    c.bottom.fill(STORM_DD)


def scales(face, rnd, base, hi, dark, shift=0):
    """Overlapping scales, a few texels each: light along the top of each, dark below."""
    for ty in range(face.h):
        for tx in range(face.w):
            row = ty // 3
            u = (tx + shift + (2 if row % 2 else 0)) % 4
            v = ty % 3
            if v == 0:
                col = hi if u in (1, 2) else base
            elif v == 2:
                col = dark
            else:
                col = shade(base, 1.0 + (0.08 if u in (1, 2) else -0.1))
            face.px(tx, ty, noisy(rnd, col if isinstance(col, tuple) else rgba(col), 5))


def bone_paint(c, rnd, grain=True, seed=0):
    for i, f in enumerate(c.faces):
        for ty in range(f.h):
            for tx in range(f.w):
                col = mix(BONE, BONE_L if ty < f.h * 0.35 else BONE_D, 0.5 if ty < f.h * 0.35 else 0.35 * ty / max(1, f.h))
                f.px(tx, ty, noisy(rnd, col, 6))
        if grain and f.h > 3:
            for _ in range(max(1, f.w * f.h // 40)):
                x, y = rnd.randrange(f.w), rnd.randrange(f.h)
                f.px(x, y, BONE_D)
                if rnd.random() < 0.5:
                    f.px(x, y + 1, BONE_D)
    c.bottom.fill(BONE_D)


def horn_paint(c, rnd, tip=False):
    for f in c.faces:
        for ty in range(f.h):
            t = ty / max(1, f.h - 1)
            for tx in range(f.w):
                col = mix(HORN_L, HORN, min(1.0, t * 1.6)) if tip else mix(HORN, HORN_D, t * 0.8)
                if tip and t < 0.25:
                    col = mix(BONE_L, HORN_L, t * 4)
                f.px(tx, ty, noisy(rnd, col, 6))
    c.bottom.fill(HORN_D)


def wyrmsbane():
    w = FineWeapon("wyrmsbane", "greatsword")
    rnd = random.Random(1306)

    # ---- the pommel: an iron cage round a crackling storm gem
    cap = w.box(-1, -10, -1, 2, 1, 2, IRON, inflate=0.45)
    for f in cap.faces:
        f.fill(IRON)
        f.noise(5, 3)
        f.hline(0, IRON_L)
    gem = w.box(-1, -9, -1, 2, 2, 2, GEM_B, glow=True, inflate=0.0)
    for f in gem.sides:
        paint(f, lambda tx, ty, f=f: GEM_W if math.hypot(tx - 3.5, ty - 3.5) < 1.6 else
              "#c6ecff" if math.hypot(tx - 3.5, ty - 3.5) < 3.0 else GEM_B if math.hypot(tx - 3.5, ty - 3.5) < 4.6 else GEM_D)
    gem.top.fill(GEM_B)
    gem.bottom.fill(GEM_D)
    for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):  # the cage's claw-posts
        post = w.box(sx * 1.35 - 0.5, -9.4, sz * 1.35 - 0.5, 1, 3, 1, IRON, inflate=-0.12)
        for f in post.faces:
            f.fill(IRON_L)
            f.vline(0, IRON)
            f.hline(0, IRON_L)
    ring = w.box(-1, -6.9, -1, 2, 1, 2, IRON, inflate=0.5)
    for f in ring.faces:
        f.fill(IRON)
        f.noise(4, 5)
        f.hline(0, IRON_L)
    # the lightning that crackles from it: small glowing arcs about the cage
    arcs = [((1.7, -9.7, 0.3), (1.0, 1.0, 0.5), (-1, 1)), ((-1.7, -8.3, -0.4), (-1.0, 1.0, -0.4), (1, -1)),
            ((0.4, -8.3, 1.8), (0.3, 1.0, 1.0), (1, 1)), ((-0.3, -9.8, -1.8), (-0.4, 1.0, -1.0), (-1, -1))]
    for (x, y, z), (dx, dy, dz), _ in arcs:  # each a short zigzag of two lit pieces
        p0 = np.array((x, y, z))
        p1 = p0 + np.array((dx, dy * 0.9, dz)) * 0.9
        p2 = p1 + np.array((-dx * 0.7, dy * 0.8, -dz * 0.7))
        for a_, b_, inf in ((p0, p1, -0.34), (p1, p2, -0.4)):
            a = seg(w, a_, b_, 1, BOLT_Y, glow=True, inflate=inf, extra=0.1)
            for f in a.faces:
                f.fill(BOLT_W)

    # ---- the grip: dark scaled hide, with iron collars
    g = w.box(-1, -6, -1, 2, 8, 2, SCALE, inflate=-0.1)
    for i, f in enumerate(g.sides):
        scales(f, rnd, SCALE, SCALE_L, SCALE_D, shift=i * 2)
    g.top.fill(SCALE_D)
    g.bottom.fill(SCALE_D)
    for y in (-6, 1):
        b = w.box(-1, y, -1, 2, 1, 2, IRON, inflate=0.3)
        for f in b.faces:
            f.fill(IRON)
            f.noise(4, y)
            f.hline(0, IRON_L)
            f.hline(f.h - 1, IRON_D)

    # ---- the crossguard: a dragon's jawbone. A chin-block over the blade root, two rami sweeping out and up,
    # a row of teeth along each, and a great fang at each end.
    chin = w.box(-1, 2, -2, 2, 3, 4, BONE, inflate=0.3)
    bone_paint(chin, rnd)
    for f in (chin.right, chin.left):
        f.hline(5, BONE_DD, 1, f.w - 1)
        f.hline(f.h - 6, BONE_DD, 1, f.w - 1)
        for x in (4, 9, 14):
            f.vline(x, BONE_D, 4, f.h - 4)
    cgem = w.box(0.8, 3.0, -0.5, 1, 1, 1, GEM_B, glow=True, inflate=0.0)  # a storm stone set in the chin
    cgem.left.fill(GEM_W)
    cgem2 = w.box(-1.8, 3.0, -0.5, 1, 1, 1, GEM_B, glow=True, inflate=0.0)
    cgem2.right.fill(GEM_W)
    for s in (-1, 1):
        pts = [(1.4, 3.4), (3.0, 3.1), (4.6, 3.5), (6.0, 4.4), (7.0, 5.7)]  # (z, y)
        for i, ((za, ya), (zb, yb)) in enumerate(zip(pts, pts[1:])):
            infl = -0.1 - 0.12 * i
            b = seg(w, (0, ya, s * za), (0, yb, s * zb), 2, BONE, inflate=infl, extra=0.3)
            bone_paint(b, rnd)
            for f in b.sides:
                f.vline(f.w // 2, BONE_D, 2, f.h - 2)
        # the teeth: two rows along the upper edge, pointing up toward the blade's tip and tilting out
        for i, (z, y, ln) in enumerate(((2.9, 4.1, 3), (4.3, 4.4, 3), (5.6, 5.1, 2))):
            for x in (-0.55, 0.55):
                t = w.box(x - 0.5, y - 0.2, s * z - 0.5, 1, ln, 1, BONE_L, inflate=-0.22,
                          rotation=(-s * 12, 0, 0), pivot=(x, y, s * z))
                for f in t.sides:
                    f.fill(BONE_L)
                    f.vline(0, BONE)
                    f.hline(0, "#ffffff")
                t.bottom.fill(BONE_D)
        # the great fang at the end, curving up and out
        base = (0, 6.4, s * 7.0)
        f1 = seg(w, (0, 5.6, s * 6.9), (0, 8.4, s * 7.6), 2, BONE_L, inflate=-0.4, extra=0.2)
        bone_paint(f1, rnd, grain=False)
        f2 = seg(w, (0, 8.2, s * 7.6), (0, 10.4, s * 7.2), 1, BONE_L, inflate=-0.1, extra=0.2)
        for f in f2.faces:
            f.fill(BONE_L)
            f.noise(4, 2)
            f.hline(0, "#ffffff")
        # the jaw's hinge-knob under the end of the ramus
        k = w.box(-1, 2.9, s * 6.6 - 1, 2, 2, 2, BONE_D, inflate=-0.25)
        bone_paint(k, rnd, grain=False)
        # a fang pointing down at the end of the ramus
        d = seg(w, (0, 3.4, s * 6.8), (0, 1.0, s * 7.3), 1, BONE, inflate=-0.1, extra=0.1)
        for f in d.faces:
            f.fill(BONE)
            f.noise(4, 4)
            f.hline(d.size[1] * 4 - 1, BONE_D)

    # ---- the blade: stacked pieces, narrowing to the point, edges bevelled, the bolt of the fuller glowing
    # (y0, height, width)
    rows = [(5, 3, 6), (8, 4, 6), (12, 4, 6), (16, 4, 6), (20, 2, 5), (22, 2, 4), (24, 1, 3), (25, 1, 2), (26, 1, 1)]
    for y0, h, width in rows:
        b = w.box(-0.5, y0, -width / 2, 1, h, width, STORM, inflate=0.12)
        for side in (1, -1):
            paint_blade_face(w, b, side, y0 + h, width, -width / 2, rnd)
    # two jagged barbs standing off the trailing edge, like a bolt's forks
    for (y, z, rot) in ((11.5, 2.0, -24), (16.5, 1.9, -24)):
        bb = w.box(-0.5, y, z, 1, 3, 1, STORM, inflate=0.1, rotation=(rot, 0, 0), pivot=(0, y, z))
        for f in bb.faces:
            f.fill(STORM_L)
            f.noise(5, 3)
        bb.left.vline(0, EDGE)
        bb.right.vline(0, EDGE)
        bb.left.vline(1, STORM)
        bb.right.vline(1, STORM)
    w.tip = (0.0, 27.0, 0.0)

    # ---- the dragon's claw clutching the blade root: a scaled wrist, and talons curling in from both flats
    wrist = w.box(-1, 4.5, -2, 2, 3, 4, HORN, inflate=0.4)
    for i, f in enumerate(wrist.faces):
        scales(f, rnd, HORN, HORN_L, HORN_D, shift=i * 3)
    wrist.bottom.fill(HORN_D)
    for sx in (1, -1):
        for z, long_ in ((-1.75, 2), (0, 3), (1.75, 2)):
            tx_ = sx * 1.15
            toe = w.box(tx_ - 0.5, 7.4, z - 0.5, 1, long_, 1, HORN, inflate=0.05)
            horn_paint(toe, rnd)
            for f in toe.sides:  # a knuckle ridge
                f.hline(f.h // 2, HORN_L)
            # the talon: curling inward over the steel, ending in a pale point
            top = 7.4 + long_
            tl = seg(w, (tx_, top - 0.2, z), (tx_ - sx * 0.5, top + 1.8, z), 1, HORN_L, inflate=-0.05, extra=0.1)
            horn_paint(tl, rnd, tip=True)
            tp = seg(w, (tx_ - sx * 0.45, top + 1.6, z), (tx_ - sx * 0.8, top + 2.7, z), 1, BONE_L, inflate=-0.3, extra=0.0)
            for f in tp.faces:
                f.fill(BONE_L)
    return w


# ================================================================== Staff of Seven Flames
WOOD, WOOD_L, WOOD_D = "#2a2220", "#443832", "#15100f"
BRASS, BRASS_L, BRASS_D, BRASS_DD = "#c79a3a", "#f0cf72", "#8a6420", "#523a12"
EMBER, EMBER_L, EMBER_D = "#ff7a1a", "#ffc24a", "#d8300c"


def brass_paint(c, rnd, rivets=True):
    for f in c.faces:
        for ty in range(f.h):
            for tx in range(f.w):
                t = ty / max(1, f.h - 1)
                col = BRASS_L if ty == 0 else BRASS_D if ty >= f.h - 1 else mix(BRASS, BRASS_D, t * 0.5) if t > 0.4 else mix(BRASS_L, BRASS, t * 2)
                f.px(tx, ty, noisy(rnd, col if isinstance(col, tuple) else rgba(col), 5))
        if rivets and f.w >= 6 and f.h >= 4:
            for x in (1, f.w - 2):
                f.px(x, f.h // 2, BRASS_L)
                f.px(x, f.h // 2 + 1, BRASS_DD)


def flame_paint(c, top="#ffe58a"):
    """A flame crystal: deep red at the base, orange, amber, then pale yellow at the point."""
    stops = [(0.0, top), (0.3, "#ffb030"), (0.6, "#ff6414"), (1.0, "#b8200a")]
    for f in c.faces:
        for ty in range(f.h):
            t = ty / max(1, f.h - 1)
            for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
                if t0 <= t <= t1:
                    col = mix(c0, c1, (t - t0) / (t1 - t0))
            for tx in range(f.w):
                f.px(tx, ty, col)
        f.vline(0, shade(f.get(0, f.h // 2), 0.8))
    c.top.fill(top)


def seven_flames_staff():
    w = FineWeapon("seven_flames_staff", "staff")
    rnd = random.Random(777)

    # ---- the blackened shaft: charred wood with grain, and glowing cracks of ember along it
    def charred(c, y_lo, y_hi):
        for i, f in enumerate(c.sides):
            for ty in range(f.h):
                for tx in range(f.w):
                    col = mix(WOOD_D, WOOD_L, 0.5 + 0.5 * math.sin(tx * 1.3 + i + ty * 0.07))
                    f.px(tx, ty, noisy(rnd, col, 5))
            for _ in range(3):  # cracks
                x, y = rnd.randrange(f.w), rnd.randrange(2, f.h - 6)
                for k in range(rnd.randint(3, 6)):
                    w.glow_px(c, f, x + (k % 2) * rnd.choice((0, 1)) if f.w > 2 else x, y + k, EMBER if k % 3 else EMBER_D)
        c.top.fill(WOOD_D)
        c.bottom.fill(WOOD_D)

    low = w.box(-1, -12, -1, 2, 14, 2, WOOD, inflate=-0.2)
    charred(low, -12, 2)
    mid = w.box(-1, 2, -1, 2, 14, 2, WOOD, inflate=-0.2)
    charred(mid, 2, 16)
    # a spiral binding of brass wire round the grip
    for i, f in enumerate(low.sides):
        for ty in range(f.h):
            if 40 <= ty < 100:
                for tx in range(f.w):
                    if (ty + tx * 1 + i * 2) % 6 < 2:
                        f.px(tx, ty, BRASS if (ty + tx + i * 2) % 6 == 0 else BRASS_D)
    # brass bands along the shaft, with rivets
    for y, h in ((-7.5, 1), (-0.5, 1), (4, 1), (9, 2), (14.5, 1)):
        b = w.box(-1, y, -1, 2, h, 2, BRASS, inflate=0.2)
        brass_paint(b, rnd)
    # the brass foot: a ferrule, a cone and a point
    ft = w.box(-1, -14, -1, 2, 2, 2, BRASS, inflate=0.3)
    brass_paint(ft, rnd)
    cone = w.box(-1, -15, -1, 2, 1, 2, BRASS_D, inflate=-0.15)
    brass_paint(cone, rnd, rivets=False)
    pt = w.box(-0.5, -16.2, -0.5, 1, 1, 1, BRASS_L, inflate=-0.1)
    pt.fill(BRASS_L)
    wrap = w.box(-1, -12.5, -1, 2, 1, 2, BRASS, inflate=0.1)
    brass_paint(wrap, rnd)

    # ---- the head: a brass cup holding the ember orb, and a ring of seven flame crystals round it
    cup = [(16.0, 1, 2, 0.55), (17.0, 1, 3, 0.1)]  # y, h, size, inflate
    for y, h, sz, infl in cup:
        b = w.box(-sz / 2, y, -sz / 2, sz, h, sz, BRASS, inflate=infl)
        brass_paint(b, rnd)
    # four brass claws rising from the cup to cradle the orb
    for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        p = (sx * 1.2, 17.5, sz * 1.2)
        q = (sx * 1.9, 20.9, sz * 1.9)
        c = seg(w, p, q, 1, BRASS, inflate=-0.12, extra=0.2)
        brass_paint(c, rnd, rivets=False)
    OY = 21.0  # the ring's height; the orb sits a little above it
    # the orb: a rounded ember, built of three crossed blocks, each painted hot at the middle
    def hot(tx, ty, W=12, H=12):
        d = math.hypot(tx + 0.5 - W / 2, ty + 0.5 - H / 2)
        return "#fff4b0" if d < 2.4 else "#ffc23a" if d < 3.9 else EMBER if d < 5.2 else "#e8481a" if d < 6.4 else EMBER_D
    for rot, infl in ((None, 0.25), ((0, 45, 0), 0.1), ((45, 0, 0), 0.0), ((0, 0, 45), -0.05)):
        o = w.box(-1.5, OY - 0.5, -1.5, 3, 3, 3, EMBER, glow=True, inflate=infl + 0.2, rotation=rot,
                  pivot=(0, OY + 1.0, 0) if rot else None)
        for f in o.faces:
            paint(f, lambda tx, ty, f=f: hot(tx, ty, f.w, f.h))
    # the ring: a heptagon of brass, a flame crystal on every corner, spokes in to the orb
    R = 4.9
    ang = [math.radians(90 + k * 360 / 7) for k in range(7)]
    corners = [(R * math.cos(a), R * math.sin(a)) for a in ang]
    for i in range(7):
        (x0, z0), (x1, z1) = corners[i], corners[(i + 1) % 7]
        r = seg(w, (x0, OY, z0), (x1, OY, z1), 2, BRASS, inflate=-0.45, extra=0.5)
        brass_paint(r, rnd, rivets=False)
    for i in range(7):
        x, z = corners[i]
        a = ang[i]
        sp = seg(w, (x * 0.4, OY, z * 0.4), (x * 0.93, OY, z * 0.93), 1, BRASS, inflate=-0.3, extra=0.1)
        brass_paint(sp, rnd, rivets=False)
        # the flame itself: three pieces, leaning out then back like a flicker
        rx, rz = math.cos(a), math.sin(a)
        pts = [(x, OY + 0.6, z), (x + rx * 0.3, OY + 2.3, z + rz * 0.3), (x - rx * 0.05, OY + 4.0, z - rz * 0.05),
               (x + rx * 0.4, OY + 5.4, z + rz * 0.4)]
        for j, ((ax, ay, az), (bx, by, bz)) in enumerate(zip(pts, pts[1:])):
            fl = seg(w, (ax, ay, az), (bx, by, bz), 1, EMBER, glow=True, inflate=(0.05, -0.15, -0.35)[j], extra=0.2)
            flame_paint(fl)
        # a little brass setting at the foot of each flame
        sc = w.box(x - 1, OY + 0.2, z - 1, 2, 1, 2, BRASS, inflate=-0.45)
        brass_paint(sc, rnd, rivets=False)

    # ---- embers rising from the orb
    for (x, y, z, col) in ((0.4, 27.2, 0.3, "#ffd25a"), (-1.1, 29.0, 0.9, EMBER), (1.4, 30.3, -0.7, "#ffe08a"),
                           (-0.6, 31.6, -1.0, EMBER), (0.9, 33.0, 1.0, "#ffd25a"), (-1.7, 26.6, -1.3, EMBER_D),
                           (1.8, 28.2, 1.3, "#ffe08a"), (0.0, 34.4, 0.2, EMBER)):
        e = w.box(x - 0.5, y - 0.5, z - 0.5, 1, 1, 1, col, glow=True, inflate=-0.36 if y < 30 else -0.4,
                  rotation=(30, 45, 0), pivot=(x, y, z))
        e.fill(col)
    w.tip = (0.0, OY + 1.0, 0.0)
    return w


WEAPONS = {"wyrmsbane": wyrmsbane, "seven_flames_staff": seven_flames_staff}


# ------------------------------------------------------------------ icons
def wyrmsbane_icon():
    """A storm-blue greatsword with a glowing bolt down its middle, a dragon-jaw guard bristling with fangs, a claw
    at the root of the blade and a storm gem at the pommel."""
    s = Sprite()
    steel, steel_l, steel_d, edge = "#3d64a0", "#6f9fd8", "#27426e", "#d8ecff"
    bone, bone_l, bone_d = "#e7dcc0", "#fbf6e4", "#9c8c6a"
    horn, horn_l = "#574840", "#a39280"
    for y in range(16):
        for x in range(16):
            t, d = x - y, x + y - 15  # along the blade / across it
            col = None
            if -5 <= t <= 14:  # the blade
                hw = 2 if t <= 9 else 1 if t <= 12 else 0
                if abs(d) <= hw:
                    col = edge if d == -hw else steel_d if d == hw else steel_l if d < 0 else steel
                    if t >= -2 and d == (-1, 0, 1, 0)[(t + 2) % 4] and t <= 11 - (t > 9):
                        col = "#fffbd0" if t % 2 == 0 else "#f9e98a"
            if -7 <= t <= -6 and abs(d) <= 4:  # the jawbone across the root
                col = bone_l if d < 0 else bone if d < 3 else bone_d
            if -5 <= t <= -4 and abs(d) == 4:  # its fangs, pointing at the tip
                col = bone_l if t == -5 else "#ffffff"
            if -5 <= t <= -4 and abs(d) == 2:  # the claw gripping the blade
                col = horn_l if t == -4 else horn
            if -13 <= t <= -8 and abs(d) <= 1:  # the grip, wound in scaled hide
                col = "#4a5a46" if (t + d) % 4 == 1 else "#26302c"
            if col:
                s.px(x, y, col)
    s.px(5, 9, "#8fd0ff")  # a storm stone in the jaw
    s.px(0, 15, "#f8fdff").px(1, 15, "#8fd0ff").px(0, 14, "#8fd0ff").px(1, 14, "#3a8be0")
    return s.outline(0.3).img


def seven_flames_icon():
    """A blackened, brass-bound staff topped by a brass ring of seven flames round a glowing ember."""
    s = Sprite()
    s.shaft(1, 14, 9, "#3a2e2a", "#1c1514")
    for i in (1, 4, 7):  # brass bands
        s.px(1 + i, 14 - i, "#f0cf72").px(2 + i, 14 - i, "#8a6420")
    s.px(0, 15, "#c79a3a").px(1, 15, "#8a6420")
    s.stamp([
        "y..Y.y..y",
        "oy.oOoy.o",
        ".oOoOoOo.",
        "GGRRRRRGG",
        ".GrRWRrG.",
        "..GGGGG..",
        "...GBG...",
    ], {"y": "#ffe27a", "Y": "#fff3b0", "o": "#ff8a2a", "O": "#ffb43a", "G": "#c79a3a", "r": "#d8300c", "R": "#ff7a1a",
        "W": "#ffffff", "B": "#8a6420"}, 7, 0)
    s.px(6, 1, "#ffd25a").px(15, 0, "#ff8a2a").px(5, 3, "#ffb43a")  # embers
    return s.outline(0.32).img


ICONS = {"wyrmsbane": wyrmsbane_icon, "seven_flames_staff": seven_flames_icon}
