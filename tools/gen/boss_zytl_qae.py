"""v11.12 boss: Zy'tl Q'ae, the Destroyer Tree - a colossal evil treant (all art is original).

Built on the treant's frame (`monsters.treant`) so its animations drive it: identical bones, parents and pivots.
A hulking trunk of black and dark-green bark, plated and knotted and split with glowing green cracks, a gaping
fanged maw in its chest where glowing seeds churn in green light; a snarling bark face with slit green eyes and a
beard of hanging moss and root; a crown of dead black branches hung with dark leaves and seed-pods; two huge
tentacle-like root arms ending in writhing, sucker-studded tendrils; more roots coiled round the legs and trailing
from the hips, and clawing root-toes gripping the ground.
"""
from __future__ import annotations

import math
import random

import numpy as np

import companions
from modelkit import Bone, shade, mix
from companions import _rot, paint, toon, toon_metal, toon_leather, pixel_shade, hollow, sides
from monsters import Rig, fur, chain_on

KEY = "zytl_qae"

BARK = "#2a231c"
BARK_L = "#40372c"
BARK_G = "#1d3622"
MOSS = "#2a5a30"
MOSS_D = "#0c2412"
GLOW = "#6dff7c"
GLOW_M = "#2fd04c"
GLOW_D = "#127a2a"
WOODPALE = "#9aa088"
DARK = "#060d08"
CLEAR = (0, 0, 0, 0)
IRON = IRON_L = RIVET = RUST = BONE = BARK


# ------------------------------------------------------------------------------------------ shared painting helpers
def _r():
    return companions.R


def iron(c, rivets=True, rust=True, seed=0, trim=None, color=None):
    """Plate: a dark metal ramp, rivets round its edge, rust streaks bleeding down from them."""
    toon_metal(c, color or IRON, trim)
    rnd = random.Random(seed * 31 + int(c.origin[0] * 5 + c.origin[1] * 11 + c.origin[2] * 3))
    for f in sides(c):
        with paint(f) as p:
            if rivets and p.w >= 2.5 and p.h >= 2.5:
                n = max(2, int(p.w / 2.2))
                for k in range(n):
                    x = 0.5 + k * (p.w - 1.0) / (n - 1)
                    for y in (0.5, p.h - 0.6):
                        p.rect(x - 0.25, y - 0.25, x + 0.25, y + 0.25, RIVET).rect(x, y, x + 0.25, y + 0.25, DARK)
            if rust:
                for _ in range(max(1, int(p.w * p.h / 6))):
                    x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                    p.rect(x, y, x + 0.25, y + rnd.uniform(0.5, 1.4), RUST)
                    p.rect(x, y, x + 0.25, y + 0.25, shade(RUST, 1.3))
    return c


def bone_(c, color=None):
    color = color or BONE
    toon(c, color)
    for f in sides(c):
        with paint(f) as p:
            rnd = random.Random(p.face.x * 3 + p.face.y)
            for _ in range(max(1, int(p.w * p.h / 3))):
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                p.rect(x, y, x + 0.25, y + 0.25, shade(color, 0.72))
    return c


def skull_face(c, glow=None, color=None):
    """A trophy skull: deep sockets (a light in them if `glow`), a nose hole and a grin of teeth."""
    color = color or BONE
    bone_(c, color)
    with paint(c.front) as p:
        w, h = p.w, p.h
        ew, eh = w * 0.3, h * 0.28
        for ex in (w * 0.12, w * 0.58):
            p.rect(ex, h * 0.28, ex + ew, h * 0.28 + eh, DARK)
            if glow:
                p.rect(ex + ew * 0.3, h * 0.28 + eh * 0.3, ex + ew * 0.75, h * 0.28 + eh * 0.8, glow)
        p.rect(w * 0.44, h * 0.6, w * 0.56, h * 0.72, DARK)
        p.rect(w * 0.15, h * 0.8, w * 0.85, h * 0.92, DARK)
        k = w * 0.15
        while k < w * 0.8:
            p.rect(k + 0.05, h * 0.8, k + w * 0.09, h * 0.9, shade(color, 0.95))
            k += w * 0.14
    return c


def chain_link(c, i=0):
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, IRON_L, span=1.6, metal=True)
            if f in sides(c):
                if (i + (f in (c.front, c.back))) % 2:
                    p.rect(p.w * 0.35, 0.3, p.w * 0.65, p.h - 0.3, DARK)
                else:
                    p.rect(0, p.h * 0.45, p.w, p.h * 0.55, DARK)
    return c


def ragged(c, depth=1.5, seed=0):
    """Tears out the bottom of the side faces (fur and cloth hems)."""
    rnd = random.Random(seed)
    s = max(1, _r() // 2)
    for f in sides(c):
        with paint(f) as p:
            W, H = p.img.width, p.img.height
            for x0 in range(0, W, s):
                d = int(rnd.uniform(0, depth) * _r())
                for x in range(x0, min(W, x0 + s)):
                    for k in range(d):
                        p.px(x, H - 1 - k, CLEAR)
    return c


def tufts(c, color, seed=0):
    """Fur laid in rows of pointed tufts, darker where each row overlaps the next."""
    fur(c, color, shade(color, 0.7))
    rnd = random.Random(seed)
    for f in sides(c):
        with paint(f) as p:
            y = 0.6
            while y < p.h:
                x = -rnd.uniform(0.0, 0.8)
                while x < p.w:
                    w, l = rnd.uniform(0.7, 1.4), rnd.uniform(0.7, 1.5)
                    xx, yy = x, y + rnd.uniform(-0.3, 0.3)
                    p.poly([(xx, yy), (xx + w, yy), (xx + w * rnd.uniform(0.3, 0.7), yy + l)], shade(color, rnd.uniform(0.66, 0.8)))
                    if rnd.random() < 0.6:
                        p.line([(xx + w * 0.3, yy - 0.5), (xx + w * 0.5, yy + l * 0.4)], shade(color, rnd.uniform(1.12, 1.3)))
                    x += w * rnd.uniform(0.8, 1.1)
                y += rnd.uniform(1.0, 1.6)
    return c


def spike(bone, base, length, rot, w=1, color=None, tip=None):
    """A spike rising from `base` (its foot) along +y, turned by `rot` about its foot, darkening to its tip colour."""
    color, tip = color or IRON, tip or RUST
    x, y, z = base
    c = bone.cube((x - w / 2, y, z - w / 2), (w, length, w), 0.0, rot, (x, y, z))
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, tip, tip=color, grad=(1.0, 0.0), span=1.4, metal=True)
            if f in sides(c):
                p.clear(0, 0, p.w * 0.25, p.h * 0.4).clear(p.w * 0.75, 0, p.w, p.h * 0.4)
    with paint(c.top) as p:
        p.clear().rect(p.w * 0.25, p.h * 0.25, p.w * 0.75, p.h * 0.75, mix(tip, "#ffffff", 0.2))
    return c


def _fit(fn):
    """Cube sizes are whole units; a fractional size is rounded (at least 1) and the cube kept centred."""
    def cube(self, origin, size, inflate=0.0, rotation=None, pivot=None):
        o, s = list(origin), list(size)
        for i in range(3):
            n = max(1, int(round(s[i])))
            o[i] += (s[i] - n) / 2
            s[i] = n
        return fn(self, tuple(o), tuple(s), inflate, rotation, pivot)
    return cube


def aim(d):
    """The rotation (rx, 0, rz) that turns a hanging cube to point along `d`."""
    d = np.array(d, float)
    d /= np.linalg.norm(d)
    best, br = 9, (0, 0, 0)
    for rx in range(-180, 181, 6):
        for rz in range(-180, 181, 6):
            e = float(np.linalg.norm(_rot(rx, 0, rz) @ np.array([0, -1.0, 0]) - d))
            if e < best:
                best, br = e, (rx, 0, rz)
    return br


# ------------------------------------------------------------------------------------------ materials
def cracks(p, rnd, n, length=(5, 10)):
    """Glowing fissures: a wandering line with a dark rim, green light seeping out of it, a white-hot heart."""
    s = max(1, companions.R // 2)
    W, H = p.img.width, p.img.height
    for _ in range(n):
        x, y = rnd.randrange(W), rnd.randrange(H)
        dx = rnd.choice((-1, 0, 0, 1))
        for k in range(rnd.randint(*length)):
            for a in range(s):
                for b in range(s):
                    p.px(x + a + s, y + b, shade(BARK, 0.5))
                    p.px(x + a - s, y + b, shade(BARK, 0.6))
                    p.px(x + a, y + b, GLOW if (k % 3 == 1 and a == 0) else (GLOW_M if a == 0 else GLOW_D))
            x += (dx if rnd.random() < 0.7 else rnd.choice((-1, 0, 1))) * s
            y += s


def bark(c, seed=0, cr=1, moss=0.25, grain=0.7):
    """Black bark in long vertical ridges, dark green moss blotched across it, knots, glowing cracks."""
    toon(c, BARK)
    r = companions.R
    rnd = random.Random(seed * 97 + int(c.origin[0] * 7 + c.origin[1] * 3 + c.origin[2]))
    for f in sides(c) + [c.top]:
        with paint(f) as p:
            W, H = p.img.width, p.img.height
            for x in range(0, W, 2):  # the grain: long ridges, lit on one side
                for y in range(H):
                    if rnd.random() < grain:
                        p.px(x, y, shade(BARK, 0.62))
                        if x + 1 < W and rnd.random() < 0.5:
                            p.px(x + 1, y, shade(BARK_L, 1.15))
            for _ in range(int(p.w * p.h * moss / 9)):  # moss blotches
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                w, h = rnd.uniform(0.6, 1.6), rnd.uniform(0.5, 1.2)
                p.rect(x, y, x + w, y + h, shade(MOSS, 0.8) if rnd.random() < 0.6 else BARK_G)
                p.rect(x, y, x + w * 0.5, y + 0.25, MOSS)
            if p.w >= 3 and p.h >= 3 and rnd.random() < 0.4:  # a knot-hole
                x, y = rnd.uniform(0.5, p.w - 2.0), rnd.uniform(0.5, p.h - 2.0)
                p.ellipse(x, y, x + 1.6, y + 1.8, shade(BARK, 0.4)).ellipse(x + 0.3, y + 0.4, x + 1.3, y + 1.4, DARK)
            if p.w * p.h >= 12 and cr:
                cracks(p, rnd, 1 if cr < 3 else 2, (8, 16))
    return c


def leaf(c, seed=0, glow=0.0):
    """A dead dark leaf: green-black, veined, torn at its edges, a few veins faintly lit."""
    toon(c, MOSS_D)
    rnd = random.Random(seed)
    for f in c.faces:
        with paint(f) as p:
            W, H = p.img.width, p.img.height
            for x in range(W):
                if x % 3 == 1:
                    for y in range(H):
                        p.px(x, y, shade(MOSS, 0.85))
            for _ in range(max(1, int(W * H / 5))):
                p.px(rnd.randrange(W), rnd.randrange(H), CLEAR)
            if glow and f in (c.top, c.bottom):
                for _ in range(2):
                    x = rnd.randrange(W)
                    for y in range(H):
                        p.px(x, y, GLOW_D)
    return c


def seed_orb(c, big=False):
    """A glowing seed: a round green light, white-hot in its heart, in a dark husk."""
    toon(c, GLOW_M, light=1.5)
    for f in c.faces:
        with paint(f) as p:
            W, H = p.w, p.h
            p.rect(0, 0, W, H, DARK)
            p.ellipse(0.1, 0.1, W - 0.1, H - 0.1, GLOW_D)
            p.ellipse(W * 0.2, H * 0.2, W * 0.85, H * 0.85, GLOW_M)
            p.ellipse(W * 0.3, H * 0.3, W * 0.65, H * 0.65, GLOW)
            p.rect(W * 0.38, H * 0.35, W * 0.55, H * 0.5, "#e8ffe8")
    return c


def thorn(bone, base, length, rot, w=1, color=None, tip=None):
    color, tip = color or BARK, tip or WOODPALE
    x, y, z = base
    c = bone.cube((x - w / 2, y, z - w / 2), (w, length, w), 0.0, rot, (x, y, z))
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, tip, tip=color, grad=(1.0, 0.0), span=1.3)
            if f in sides(c):
                p.clear(0, 0, p.w * 0.25, p.h * 0.4).clear(p.w * 0.75, 0, p.w, p.h * 0.4)
    with paint(c.top) as p:
        p.clear().rect(p.w * 0.25, p.h * 0.25, p.w * 0.75, p.h * 0.75, tip)
    return c


def root_chain(bone, start, dirs, lens, wid, seed=0, suckers=False, inflate=0.12, paint_tip=None):
    """Segments end to end along a path of directions: a tentacle, root or branch, tapering, bark-painted."""
    pt = np.array(start, float)
    out = []
    for i, (d, ln, w) in enumerate(zip(dirs, lens, wid)):
        rot = aim(d)
        c = bone.cube((pt[0] - w / 2, pt[1] - ln, pt[2] - w / 2), (w, ln, w), inflate if i < len(dirs) - 1 else 0.0, rot, tuple(pt))
        bark(c, seed + i, cr=1 if w >= 2 else 0, moss=0.15, grain=0.5)
        if suckers and w >= 2:
            with paint(c.front) as p:
                for yy in (0.8, 2.4):
                    if yy < p.h - 0.4:
                        p.rect(p.w / 2 - 0.5, yy, p.w / 2 + 0.5, yy + 0.8, GLOW_D)
                        p.rect(p.w / 2 - 0.25, yy + 0.2, p.w / 2 + 0.25, yy + 0.6, GLOW)
        if i == len(dirs) - 1:
            with paint(c.bottom) as p:
                p.fill(shade(BARK, 0.6)).rect(p.w * 0.25, p.h * 0.25, p.w * 0.75, p.h * 0.75, GLOW_D)
        out.append(c)
        pt = pt + _rot(*rot) @ np.array([0, -ln + 0.4, 0])
    return out


def moss_hang(c, seed=0):
    toon(c, MOSS_D)
    rnd = random.Random(seed)
    for f in sides(c):
        with paint(f) as p:
            for _ in range(int(p.w * p.h / 2)):
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                p.rect(x, y, x + 0.3, y + rnd.uniform(0.6, 1.6), rnd.choice((MOSS, shade(MOSS, 0.7), shade(MOSS, 1.3))))
        s = max(1, companions.R // 2)
        with paint(f) as p:
            W, H = p.img.width, p.img.height
            for x0 in range(0, W, s):
                d = int(rnd.uniform(0, 2.0) * companions.R)
                for x in range(x0, min(W, x0 + s)):
                    for k in range(d):
                        p.px(x, H - 1 - k, CLEAR)
    return c


# ------------------------------------------------------------------------------------------ head and crown
def head_gear(rig):
    hd, top = rig.head, rig.top
    sk = rig.skull
    sy = sk.origin[1]  # 24
    bark(sk, 1, cr=2, moss=0.2)
    with paint(sk.front) as p:
        cx = p.w / 2
        for sx in (-1, 1):  # slit eyes burning green in deep, scowling sockets
            x = cx + sx * 2.0
            p.poly([(x - sx * 1.8, 1.8), (x + sx * 1.2, 2.6), (x + sx * 1.2, 4.6), (x - sx * 1.4, 3.8)], DARK)
            p.poly([(x - sx * 1.3, 2.4), (x + sx * 0.9, 3.0), (x + sx * 0.9, 4.0), (x - sx * 1.0, 3.5)], GLOW_D)
            p.poly([(x - sx * 1.0, 2.7), (x + sx * 0.7, 3.2), (x + sx * 0.7, 3.8), (x - sx * 0.8, 3.4)], GLOW)
            p.rect(x - 0.3, 3.1, x + 0.3, 3.5, "#e8ffe8")
        p.poly([(cx - 0.8, 4.2), (cx + 0.8, 4.2), (cx, 6.0)], shade(BARK, 0.55))  # a gnarled nose-knot
        p.rect(1.4, 6.4, p.w - 1.4, 7.8, DARK)  # the snarling mouth, fangs top and bottom
        for k in range(5):
            x = 1.7 + k * 1.2
            p.poly([(x, 6.4), (x + 0.9, 6.4), (x + 0.45, 7.3)], WOODPALE)
            p.poly([(x + 0.3, 7.8), (x + 1.1, 7.8), (x + 0.7, 7.1)], WOODPALE)
        p.rect(2.4, 7.0, p.w - 2.4, 7.4, GLOW_D)
    for sx in (-1, 1):  # heavy brow ridges, thorns on the cheeks
        br = hd.cube((sx * 2.2 - 2.0, sy + 5.2, -4.4), (4, 1, 2), 0.2, (0, 0, sx * -14), (sx * 2.2, sy + 5.5, -3.4))
        bark(br, 2 + sx, cr=0, moss=0.1)
        thorn(hd, (sx * 4.2, sy + 1.5, -2.0), 3, (0, 0, sx * -80), 1)
        thorn(hd, (sx * 4.2, sy + 3.2, -0.5), 2, (0, 0, sx * -70), 1)
    ch = hd.cube((-2, sy - 0.6, -4.0), (4, 2, 3), 0.1)
    bark(ch, 6, cr=1, moss=0.1)
    # a beard of hanging moss and root
    for k, x in enumerate((-3, -1.5, 0, 1.5, 3)):
        b = hd.cube((x - 0.5, sy - 5 - (k % 2) * 2, -3.6 + (k % 3) * 0.3), (1, 6 + (k % 2) * 2, 1), 0.1)
        moss_hang(b, 10 + k)
    # the crown: dead black branches radiating up and out, forking, hung with dark leaves and seed-pods
    rnd = random.Random(7)
    plan = [(-3.0, -1.0, (-0.8, 1.0, 0.1), 4), (3.0, -1.0, (0.8, 1.0, 0.1), 4), (-2.0, 2.0, (-0.7, 1.0, 0.7), 3), (2.0, 2.0, (0.7, 1.0, 0.7), 3),
            (0, -2.5, (0.0, 1.0, -0.9), 3), (0, 2.5, (0.0, 1.0, 1.0), 3), (-3.5, 1.0, (-1.3, 0.5, 0.1), 3), (3.5, 1.0, (1.3, 0.5, 0.1), 3)]
    ends = []
    for k, (x, z, d0, n) in enumerate(plan):
        d0 = np.array(d0, float)
        dirs = [d0 / np.linalg.norm(d0) + np.array([0, 0.15 * i, 0]) for i in range(n)]
        dirs = [d * np.array([1.0 + 0.25 * i, 1.0, 1.0 + 0.2 * i]) if i else d for i, d in enumerate(dirs)]
        lens = [3, 3, 2, 2][:n]
        wid = [3, 2, 2, 1][:n]
        # dead branches grow up: the cube is built from its foot (hanging cubes pointing along the path)
        cs = root_chain(hd, (x, sy + 8, z), [tuple(d * np.array([1, -1, 1]) * -1) if False else tuple(d) for d in dirs], lens, wid, 20 + k * 4, inflate=0.1)
        # (root_chain points cubes along their direction vectors, so dirs are used as given)
        ends.append((x, z, k, d0, sum(lens) * 0.75))
    # leaves and pods hung along the branches' tips
    for x, z, k, d0, reach in ends:
        d0 = d0 / np.linalg.norm(d0)
        tipp = np.array([x, sy + 8, z]) + d0 * reach * 0.95 + np.array([0, reach * 0.05, 0])
        for j in range(2):
            lf = hd.cube((tipp[0] - 1.5 + j, tipp[1] - 2 + j * 1.2, tipp[2] - 1.5), (3, 1, 3), 0.0, (rnd.randint(-30, 30), rnd.randint(0, 90), rnd.randint(-30, 30)), tuple(tipp))
            leaf(lf, k * 3 + j, glow=0.5)
    for x, y, z in ((-4.8, sy + 11.6, 0.5), (4.8, sy + 11.0, -0.8), (-1.0, sy + 12.4, 3.4), (1.5, sy + 12.0, -2.8)):  # seed pods
        sp = hd.cube((x - 0.5, y, z - 0.5), (1, 1, 1), 0.15)
        seed_orb(sp)


# ------------------------------------------------------------------------------------------ trunk
def trunk_gear(rig):
    body, top, lt = rig.body, rig.top, rig.leg_top
    bark(rig.torso, 11, cr=3, moss=0.3)
    # overlapping slabs of bark plate the trunk, knots swell from it, moss hangs from the shoulders
    slabs = [(-5.2, 14.5, -3.4, 4, 10, 1, 4, -3), (1.2, 15.5, -3.4, 4, 9, 1, -4, 3), (-5.4, 13, -2.0, 1, 11, 5, 0, 4), (4.4, 13, -2.0, 1, 11, 5, 0, -4),
             (-4.2, 13, 2.4, 4, 11, 1, -3, 0), (0.2, 12.5, 2.4, 4, 12, 1, 3, 0)]
    for k, (x, y, z, w, h, d, rz, ry) in enumerate(slabs):
        pl = body.cube((x, y, z), (w, h, d), 0.2, (0, ry, rz), (x + w / 2, y + h / 2, z + d / 2))
        bark(pl, 20 + k, cr=1, moss=0.2)
    for k, (x, y, z, s) in enumerate(((-4.6, 20.5, -3.0, 3), (4.6, 17.5, -2.8, 3), (-4.8, 15, 1.5, 3), (4.8, 21, 1.5, 3), (0, 13.6, 3.0, 4))):
        kn = body.cube((x - s / 2, y - s / 2, z - s / 2), (s, s, s), 0.25, (0, 30, 0), (x, y, z))
        bark(kn, 30 + k, cr=1, moss=0.1)
        with paint(kn.front) as p:
            p.ellipse(p.w * 0.25, p.h * 0.25, p.w * 0.75, p.h * 0.75, shade(BARK, 0.4))
            p.ellipse(p.w * 0.38, p.h * 0.38, p.w * 0.62, p.h * 0.62, GLOW_D)
    # shoulders: great swollen burls spiked with thorns, hung with moss
    for sx in (-1, 1):
        bu = body.cube((sx * 6.5 - 3.5, top - 4, -3.5), (7, 5, 7), 0.0, (0, sx * 12, sx * -8), (sx * 6.5, top - 1.5, 0))
        bark(bu, 40 + sx, cr=2, moss=0.35)
        for z, ln in ((-2.2, 3), (0.2, 4), (2.4, 3)):
            thorn(body, (sx * 6.8, top + 1.0, z), ln, (z * 6, 0, sx * -22), 1 if ln < 4 else 2)
        thorn(body, (sx * 9.8, top - 2.0, 0), 3, (0, 0, sx * -80), 2)
    for k, x in enumerate((-7.5, -5.5, 5.5, 7.5)):
        mh = body.cube((x - 0.5, top - 12, -2.5 + (k % 2) * 4), (1, 9, 1), 0.1)
        moss_hang(mh, 50 + k)
    # the maw: a lipped, fanged mouth gaping in the trunk, green light and glowing seeds inside
    with paint(rig.torso.front) as p:
        W = p.w
        p.ellipse(1.6, 3.0, W - 1.6, 11.0, DARK)
        p.ellipse(2.0, 3.4, W - 2.0, 10.6, "#0a2410")
        p.ellipse(2.6, 4.2, W - 2.6, 10.0, GLOW_D)
        p.ellipse(3.2, 5.0, W - 3.2, 9.4, GLOW_M)
        p.ellipse(3.9, 5.8, W - 3.9, 8.8, GLOW)
    lips = [((-4.0, 22.2, -4.4), (8, 2, 2), 0, 0), ((-3.5, 13.6, -4.4), (7, 2, 2), 0, 0), ((-5.0, 15.2, -4.2), (2, 8, 2), -8, 0), ((3.0, 15.2, -4.2), (2, 8, 2), 8, 0)]
    for k, (o, s, rz, ry) in enumerate(lips):
        lp = body.cube(o, s, 0.2, (0, 0, rz), (o[0] + s[0] / 2, o[1] + s[1] / 2, o[2] + s[2] / 2))
        bark(lp, 60 + k, cr=1, moss=0.15)
    for k in range(6):  # fangs, top and bottom
        x = -3.0 + k * 1.2
        thorn(body, (x, 22.4, -4.2), 3 - (k in (0, 5)), (180, 0, 0), 1, BARK, WOODPALE)
    for k in range(5):
        x = -2.5 + k * 1.25
        thorn(body, (x, 15.4, -4.2), 3 - (k in (0, 4)), (0, 0, 0), 1, BARK, WOODPALE)
    for x, y, s in ((-2.0, 19.0, 2), (1.2, 19.4, 2), (-0.4, 17.4, 2), (2.0, 17.2, 1), (-2.6, 16.6, 1)):
        sd = body.cube((x - s / 2, y - s / 2, -3.9), (s, s, 1), 0.1)
        seed_orb(sd)
    # a belt of knotted roots and trailing roots from the hips, sprawling over the ground
    bt = body.cube((-5, lt, -3), (10, 2, 6), 0.55)
    bark(bt, 70, cr=2, moss=0.3)
    hollow(bt)
    rnd = random.Random(3)
    for k in range(6):
        a = math.radians(40 + k * 56)
        ox, oz = math.cos(a) * 5.0, math.sin(a) * 3.5
        out = np.array([math.cos(a), 0, math.sin(a)])
        d1 = out * 0.35 + np.array([0, -1, 0])
        d2 = out * 0.8 + np.array([0, -0.8, 0])
        d3 = out * 1.0 + np.array([0, -0.05, 0])
        root_chain(body, (ox, lt + 1.0, oz), [tuple(d1), tuple(d2), tuple(d3)], [4, 3, 4], [3, 2, 2], 80 + k * 3, inflate=0.1)


# ------------------------------------------------------------------------------------------ limbs
def limb_gear(rig):
    for i, limb in enumerate(rig.arm_l):
        sx = -1 if i == 0 else 1
        b = limb.bone
        bark(rig.arms_c[i], 100 + i, cr=3, moss=0.25)
        cx = limb.x0 + limb.w / 2
        # the arm is a root cable: knotted rings wind round it, thorns stud its length
        for k, y in enumerate((limb.y1 - 5, limb.y1 - 8.5, limb.y1 - 12, limb.y0 + 1.5)):
            rg = b.cube((cx - 3, y, -3), (6, 2, 6), 0.0, (0, 35 * (k % 2) + 10, 0), (cx, y, 0))
            bark(rg, 110 + k + i * 4, cr=1, moss=0.2)
            thorn(b, (cx + sx * 2.8, y + 1.0, 0), 2, (0, 0, sx * -75), 1)
        # two great tentacles grown from the shoulder, longer than the arm, drooping and curling forward
        for z0, s2 in ((-1.2, 0), (1.5, 1)):
            dirs = [(sx * 0.8, -0.7, z0 * 0.1), (sx * 0.5, -1, 0), (sx * 0.25, -1, -0.05), (sx * 0.15, -0.9, -0.35), (0, -0.6, -0.8), (0, -0.15, -1.0)]
            root_chain(b, (cx + sx * 3.2, limb.y1 - 1.0, z0), dirs, [4, 4, 4, 4, 3, 3], [4, 3, 3, 3, 2, 1], 300 + i * 17 + s2 * 7, suckers=True, inflate=0.1)
        # tendrils: five tentacles grown from the hand, curling forward, studded with glowing suckers
        for k in range(-2, 3):
            ox = cx + k * 0.7
            dirs = [(k * 0.18 + sx * 0.15, -1, -0.12), (k * 0.35 + sx * 0.3, -0.9, -0.35), (k * 0.5 + sx * 0.35, -0.55, -0.8), (k * 0.55 + sx * 0.2, -0.15, -1.0)]
            root_chain(b, (ox, limb.y0 + 1.0, 0.0 + (k % 2) * 0.6), dirs, [4, 4, 3, 3], [3, 2, 2, 1], 130 + k * 5 + i * 31, suckers=True, inflate=0.1)


def leg_gear(rig):
    for i, limb in enumerate(rig.leg_l):
        sx = -1 if i == 0 else 1
        b = limb.bone
        bark(rig.legs_c[i], 150 + i, cr=2, moss=0.3)
        cx = limb.x0 + limb.w / 2
        for k, y in enumerate((8.5, 4.5)):
            rg = b.cube((cx - 3.5, y, -3.5), (7, 2, 7), 0.0, (0, 40 * (k % 2) + 8, 0), (cx, y, 0))
            bark(rg, 160 + k + 3 * i, cr=1, moss=0.25)
        kn = b.cube((cx - 2.5, 6.5, -4.4), (5, 4, 2), 0.1)
        bark(kn, 170 + i, cr=1, moss=0.1)
        for z in (-2.0, 0.5):
            thorn(b, (cx + sx * 2.8, 9.0, z), 3, (0, 0, sx * -70), 1)
        # a spread of clawing root-toes gripping the ground
        for k, ang in enumerate((-48, -16, 16, 48)):
            ty = b.cube((cx - 1 + (k - 1.5) * 0.4, 0, limb.z0 - 4.5), (2, 2, 5), 0.0, (0, ang, 0), (cx, 1, limb.z0 + 1))
            bark(ty, 180 + k + 4 * i, cr=0, moss=0.15, grain=0.4)
            with paint(ty.front) as p:
                p.rect(0, 0, p.w, 0.5, WOODPALE)
        bk = b.cube((cx - 1, 0, limb.z0 + limb.d - 0.5), (2, 2, 4), 0.0, (0, sx * 20, 0), (cx, 1, limb.z0 + limb.d))
        bark(bk, 190 + i, cr=0, moss=0.15)


def build():
    old = Bone.cube
    Bone.cube = _fit(old)
    try:
        return _build()
    finally:
        Bone.cube = old


def _build():
    # The treant's frame exactly (monsters.treant): same proportions, bones, parents and pivots.
    rig = Rig(KEY, head=(8, 8, 7), torso=(10, 13, 6), arm=(4, 16, 4), leg=(5, 12, 5), gap=0.6, arm_drop=2, head_lift=-1)
    head_gear(rig)
    trunk_gear(rig)
    limb_gear(rig)
    leg_gear(rig)
    return rig.m
