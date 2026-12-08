"""Gargantua, the siege-castle golem of Nazarick's Fourth Floor (all art is original).

Built on the golem's frame exactly (`monsters.golem`: the same bones, parents and pivots, so the golem's animations
and the boss moves drive it). A colossal figure of fitted masonry: ashlar courses with mortar joints, chipped and
cracked, moss growing in the joints and vines hanging from the ledges, ancient runes burning cyan along the limbs and
in the cracks. A fortress is built into it: a crenellated octagonal tower on each shoulder (one with a spire and
pennant, one with a beacon), arrow-slit windows lit from within, a gatehouse on the chest with a portcullis of iron
bars over a blazing core, a keep and a curtain wall with battlements on its back, a great helm crowned with
merlons, a foundation course round the waist hung with a tattered banner, buttressed legs on foundation blocks, and
huge boulder fists with knuckle blocks and iron bracers. Eyes, core, runes and windows glow.
Painting is done in model units wherever it can be, so it holds at any of the art styles' resolutions.
"""
from __future__ import annotations

import math
import random

import companions
from modelkit import shade, mix
from companions import paint, toon, toon_metal, toon_leather, pixel_shade, hollow, sides
from monsters import Rig, fur, glow_eyes, chain_on

KEY = "gargantua"

STONE = "#8a8478"
STONE_L = shade(STONE, 1.18)
STONE_D = shade(STONE, 0.6)
MORTAR = shade(STONE, 0.5)
ARM = mix(STONE, "#7080a0", 0.28)
LEG = shade(STONE, 0.86)
MOSS = "#5f8a3a"
MOSS_D = shade(MOSS, 0.6)
RUNE = "#59d0ff"
RUNE_D = shade(RUNE, 0.45)
RUNE_W = "#e6fbff"
WINDOW = "#ffb347"
WINDOW_D = "#a8541a"
IRON = "#34343e"
IRON_L = "#6a6a78"
RIVET = "#b4b4c4"
RUST = "#6a3a22"
CLOTH = "#34508a"
CLOTH_D = shade(CLOTH, 0.6)
GOLD = "#d9a92b"
BONE = "#d8cfb4"
BONE_D = shade(BONE, 0.7)
DARK = "#10121a"
CLEAR = (0, 0, 0, 0)


def _r():
    return companions.R


def aim(d):
    """Euler rotation (x, 0, z) that turns a +y pointing box so that it points along the vector d."""
    dx, dy, dz = d
    n = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
    dx, dy, dz = dx / n, dy / n, dz / n
    ax = math.asin(max(-1.0, min(1.0, dz)))
    az = math.atan2(-dx, dy)
    return (-math.degrees(ax), 0, -math.degrees(az))


def plate(c, metal, rivets=True, streak=None, seed=0, trim=None, scratches=True):
    """Riveted plate: a metal ramp, rivets round its edge, streaks (rust, verdigris) bleeding down from them."""
    toon_metal(c, metal, trim)
    rnd = random.Random(seed * 31 + int(c.origin[0] * 5 + c.origin[1] * 11 + c.origin[2] * 3))
    for f in sides(c):
        with paint(f) as p:
            if rivets and p.w >= 2.5 and p.h >= 2.5:
                n = max(2, int(p.w / 2.2))
                for k in range(n):
                    x = 0.5 + k * (p.w - 1.0) / (n - 1)
                    for y in (0.5, p.h - 0.6):
                        p.rect(x - 0.25, y - 0.25, x + 0.25, y + 0.25, RIVET).rect(x, y, x + 0.25, y + 0.25, DARK)
            if streak:
                for _ in range(max(1, int(p.w * p.h / 6))):
                    x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                    p.rect(x, y, x + 0.25, y + rnd.uniform(0.5, 1.6), streak)
                    p.rect(x, y, x + 0.25, y + 0.25, shade(streak, 1.3))
            if scratches and p.w >= 3:
                for _ in range(max(1, int(p.w * p.h / 14))):
                    x, y = rnd.uniform(0, p.w - 1), rnd.uniform(0, p.h - 0.5)
                    p.rect(x, y, x + rnd.uniform(0.5, 1.5), y + 0.25, shade(metal, 0.55))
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
    """A trophy skull: deep sockets (a glint in them if `glow`), a nose hole and a grin of teeth."""
    color = color or BONE
    bone_(c, color)
    for f in (c.top, c.back, c.right, c.left):  # cranium sutures and shadow, so it reads from every side
        with paint(f) as p:
            p.line([(p.w * 0.5, 0), (p.w * 0.5, p.h)], shade(color, 0.6))
            p.rect(0, p.h * 0.7, p.w, p.h, shade(color, 0.78))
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


def chain_link(c, i=0, color=None):
    color = color or IRON_L
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, color, span=1.6, metal=True)
            if f in sides(c):
                if (i + (f in (c.front, c.back))) % 2:
                    p.rect(p.w * 0.35, 0.3, p.w * 0.65, p.h - 0.3, DARK)
                else:
                    p.rect(0, p.h * 0.45, p.w, p.h * 0.55, DARK)
    return c


def chain_band(c, color=None):
    """A wrap of chain round a limb: oval links and cross links in turn."""
    color = color or IRON_L
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, color, span=1.0, metal=True)
            k = 0.0
            while k < p.w:
                p.rect(k, 0, k + 1.0, p.h, DARK)
                p.rect(k + 0.1, 0.15, k + 0.9, p.h - 0.15, shade(color, 1.25))
                p.rect(k + 0.35, 0.4, k + 0.65, p.h - 0.4, DARK)
                p.rect(k + 0.15, 0.15, k + 0.5, 0.3, "#d8d4e0")
                p.rect(k + 0.9, p.h * 0.42, k + 1.1, p.h * 0.58, shade(color, 1.1))
                k += 1.0
    hollow(c)
    return c


def hang_chain(bone, x, y, z, n, rot_y=0, color=None, step=1.7, sway=4):
    """A run of chain links hanging from (x, y, z); returns the y where it ends."""
    for k in range(n):
        ln = bone.cube((x - 0.5, y - 2, z - 0.5), (1, 2, 1), 0.0, (0, rot_y, (k % 2) * sway * 2 - sway), (x, y, z))
        chain_link(ln, k, color)
        y -= step
    return y


def ragged(c, depth=1.5, seed=0):
    """Tears out the bottom of the side faces (hems of cloth and leather)."""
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
    """Hair or fur laid in rows of pointed tufts, darker where each row overlaps the next."""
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
    """A spike rising from `base` (its foot) along +y, turned by `rot` about its foot: `tip` at the foot fading to
    `color` at its point. A thick one (w 2 or more) is a stepped cone: a stout base and a slim point on it."""
    color = color or IRON
    tip = tip or RUST
    x, y, z = base
    parts = [(w, length, 0.0, tip, color)]
    if w >= 2:
        l1 = max(1, int(round(length * 0.55)))
        parts = [(w, l1, 0.0, tip, mix(tip, color, 0.5)), (max(1, w // 2), length - l1 + 1, l1 - 1, mix(tip, color, 0.4), color)]
    out = None
    for ww, ll, off, c0, c1 in parts:
        c = bone.cube((x - ww / 2, y + off, z - ww / 2), (ww, ll, ww), 0.0, rot, (x, y, z))
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, c0, tip=c1, grad=(1.0, 0.0), span=1.4, metal=True)
        with paint(c.top) as p:
            p.fill(mix(c1, "#ffffff", 0.25))
        out = c
    return out


def spike_dir(bone, base, d, length, w=1, color=None, tip=None):
    """A spike whose foot is at `base`, pointing along the vector d."""
    return spike(bone, base, length, aim(d), w, color, tip)


def tusk(bone, x, y, z, length, rot, size=1, inflate=0.1, color=None):
    color = color or BONE
    t = bone.cube((x - size / 2, y, z - size / 2), (size, length, size), inflate, rot, (x, y, z))
    for f in t.faces:
        with paint(f) as p:
            pixel_shade(p, color, tip=shade(color, 0.75), grad=(1.0, 0.0), span=1.4)
            if f in sides(t):
                p.clear(0, 0, p.w * 0.3, p.h * 0.3)
    with paint(t.top) as p:
        p.fill(mix(color, "#ffffff", 0.5))
    return t


# ------------------------------------------------------------------------------------------ materials
GLYPHS = [["X.X", "XXX", "X.X", "X.X", "X.X"], ["XX.", "X.X", "XX.", "X.X", "XX."], ["X..", "XX.", "X.X", "X..", "X.."],
          [".X.", "X.X", ".X.", "X.X", ".X."], ["X.X", ".X.", ".X.", ".X.", "X.X"], ["XXX", "X.X", "XXX", ".X.", "XXX"]]


def _tint(p, x0, y0, x1, y1, color, alpha):
    r = _r()
    for yy in range(int(y0 * r), int(y1 * r)):
        for xx in range(int(x0 * r), int(x1 * r)):
            p.blend(xx, yy, color, alpha)


def masonry(c, seed=0, course=2.0, moss=0.4, cracks=1, runes=0, color=STONE, glow=0, bright=False):
    """Fitted ashlar: courses of blocks laid in bond with dark mortar joints and a lit lip under each course, every
    block a little different, chipped and cracked, moss creeping in the joints, runes burning cyan in the stone."""
    toon(c, color)
    r = _r()
    rnd = random.Random(seed * 53 + int(c.origin[0] * 7 + c.origin[1] * 3 + c.origin[2] * 5))
    for f in c.faces:
        with paint(f) as p:
            W, H = p.w, p.h
            if f in (c.top, c.bottom):
                if f is c.top and moss:  # moss and grass settled on the ledges
                    for _ in range(int(W * H * moss * 0.8) + 1):
                        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
                        p.rect(x, y, x + 0.5, y + 0.5, MOSS if rnd.random() < 0.6 else MOSS_D)
                continue
            if W >= 3 and H >= 3:
                y, row = 0.0, 0
                while y < H:
                    ch = course * rnd.uniform(0.85, 1.15)
                    if y > 0:
                        p.rect(0, y, W, y + 0.25, MORTAR)
                        p.rect(0, y + 0.25, W, y + 0.5, shade(color, 1.16))
                    x = (row % 2) * 1.5 + rnd.uniform(0, 1.2)
                    prev = 0.0
                    while x < W + 3:
                        if 0.3 < x < W - 0.1:
                            p.rect(x, y, x + 0.25, min(H, y + ch), MORTAR)
                        _tint(p, max(0, prev), y + 0.5, min(W, x), min(H, y + ch), "#000000" if rnd.random() < 0.5 else "#ffffff", rnd.uniform(0.03, 0.12))
                        prev = x
                        x += rnd.uniform(2.4, 4.2)
                    y += ch
                    row += 1
                for _ in range(rnd.randint(0, 2)):  # chips knocked from the blocks
                    x, y = rnd.uniform(0.5, W - 1.5), rnd.uniform(0.5, H - 1.5)
                    p.rect(x, y, x + rnd.uniform(0.5, 1.2), y + 0.5, shade(color, 0.55))
                    p.rect(x, y + 0.5, x + 0.5, y + 1.0, shade(color, 0.42))
                if moss:  # moss in the joints, thickest low down and at the sides
                    for _ in range(int(W * H * moss * 0.35) + 1):
                        x, y = rnd.uniform(0, W), (rnd.uniform(0, 1) ** 0.6) * H
                        w_ = rnd.uniform(0.5, 1.5)
                        p.rect(x, y, x + w_, y + 0.5, MOSS if rnd.random() < 0.65 else MOSS_D)
                        if rnd.random() < 0.4:
                            p.rect(x, y + 0.5, x + 0.5, y + 1.0, MOSS_D)
                for _ in range(cracks):  # cracks, dark edged, some of them with the runes' light in them
                    x, y = rnd.uniform(1, W - 1), rnd.uniform(0.5, H * 0.6)
                    lit = rnd.random() < 0.35 + glow * 0.6
                    for k in range(rnd.randint(3, 7)):
                        p.rect(x - 0.25, y, x + 0.5, y + 0.5, shade(color, 0.4))
                        if lit:
                            p.rect(x, y, x + 0.25, y + 0.5, RUNE_W if k % 3 == 1 else RUNE)
                        x += rnd.choice((-0.5, 0, 0.5))
                        y += 0.5
                if runes and f in (c.front, c.back) and W >= 3 and H >= 3.5:  # a column or row of glowing glyphs
                    cell = 0.5
                    n = max(1, int(min(H - 1, runes * 3.5) // 3.2)) if W < 5 else max(1, int((W - 1) // 2.2))
                    for k in range(n):
                        glyph = GLYPHS[(k + seed) % len(GLYPHS)]
                        if W < 5:
                            gx, gy = W / 2 - 0.75, 1.0 + k * 3.2
                        else:
                            gx, gy = 0.8 + k * 2.2, H / 2 - 1.25
                        for j, rw in enumerate(glyph):
                            for i, ch_ in enumerate(rw):
                                if ch_ == "X":
                                    p.rect(gx + i * cell - 0.25, gy + j * cell - 0.25, gx + (i + 1) * cell + 0.25, gy + (j + 1) * cell + 0.25, RUNE_D)
                        for j, rw in enumerate(glyph):
                            for i, ch_ in enumerate(rw):
                                if ch_ == "X":
                                    p.rect(gx + i * cell, gy + j * cell, gx + (i + 1) * cell, gy + (j + 1) * cell, RUNE_W if bright and j == 2 else RUNE)
    return c


def iron(c, seed=0, rivets=True):
    return plate(c, IRON, rivets=rivets, streak=RUST, seed=seed, trim=None)


def vine(bone, x, y, z, length, seed=0):
    """A vine hanging from a ledge, with leaves on it."""
    rnd = random.Random(seed)
    v = bone.cube((x - 0.5, y - length, z - 0.5), (1, length, 1), 0.0, (rnd.uniform(-4, 4), 0, rnd.uniform(-4, 4)), (x, y, z))
    for f in v.faces:
        with paint(f) as p:
            pixel_shade(p, MOSS_D, span=1.4)
            for k in range(int(p.h * 1.5)):
                p.rect(0, rnd.uniform(0, p.h), p.w, rnd.uniform(0, p.h) + 0.4, MOSS)
    for k in range(2):
        lf = bone.cube((x - 1.0 + (k % 2) * 0.5, y - length * (0.3 + 0.4 * k) - 0.5, z - 1.0), (2, 1, 2), 0.0, (0, rnd.uniform(0, 45), rnd.uniform(-20, 20)), (x, y - length * 0.5, z))
        toon(lf, MOSS)
    return v


def window(p, x, y, w, h):
    """An arrow-slit window lit from within."""
    p.rect(x - 0.25, y - 0.25, x + w + 0.25, y + h + 0.25, DARK)
    p.rect(x, y, x + w, y + h, WINDOW_D)
    p.rect(x, y + h * 0.25, x + w, y + h * 0.9, WINDOW)
    p.rect(x, y + h * 0.4, x + w * 0.5, y + h * 0.7, "#fff0c0")


def merlon(bone, x, y, z, w=2, h=2, d=2, seed=0):
    m = bone.cube((x, y, z), (w, h, d), 0.05)
    masonry(m, seed, 1.5, 0.5, 0, color=STONE_L)
    return m


# ------------------------------------------------------------------------------------------ the head
def head(rig):
    hd, sk = rig.head, rig.skull
    top = rig.top
    # a great helm of masonry: the skull recast, a slit visor lit from within, a crown of merlons
    sk.__init__((-3.0, top - 0.5, -4.0), (6, 5, 6), 0.0, None, None, sk.res)
    sk.bone = "head"
    masonry(sk, 3, 1.6, 0.25, 1, color=STONE)
    with paint(sk.front) as p:
        cx = p.w / 2
        for sx in (-1, 1):  # slit eyes, burning
            x = cx + sx * 1.5
            p.rect(x - 0.9, 1.8, x + 0.9, 2.9, DARK)
            p.rect(x - 0.65, 2.0, x + 0.65, 2.7, RUNE_D)
            p.rect(x - 0.5, 2.1, x + 0.5, 2.5, RUNE)
            p.rect(x - 0.25, 2.1, x + 0.25, 2.3, RUNE_W)
        p.rect(cx - 0.4, 3.0, cx + 0.4, 3.9, STONE_D)  # a stub of a nose
    brow = hd.cube((-3.0, top + 3.0, -5.0), (6, 1, 2), 0.2)
    masonry(brow, 4, 1.0, 0.3, 0, color=STONE_L)
    with paint(brow.front) as p:
        p.rect(p.w / 2 - 0.25, 0.1, p.w / 2 + 0.25, p.h - 0.1, RUNE)
        p.rect(0.4, 0.1, 1.4, 0.4, RUNE_D).rect(p.w - 1.4, 0.1, p.w - 0.4, 0.4, RUNE_D)
    chin = hd.cube((-2.5, top - 0.5, -5.0), (5, 2, 2), 0.15)
    masonry(chin, 5, 1.0, 0.2, 0, color=STONE)
    with paint(chin.front) as p:  # a portcullis for a mouth: iron teeth over a dark gap
        p.rect(0.4, 0.3, p.w - 0.4, p.h - 0.3, DARK)
        for x in (0.7, 1.5, 2.3, 3.1, 3.9):
            p.rect(x, 0.3, x + 0.35, p.h - 0.3, IRON_L)
        p.rect(0.4, 0.9, p.w - 0.4, 1.15, IRON_L)
    for sx in (-1, 1):  # cheek buttresses
        bt = hd.cube((sx * 3.0 - 0.5 + (0.5 if sx > 0 else 0.0) - (0.5 if sx < 0 else 0.0), top, -3.5), (1, 3, 3), 0.1)
        masonry(bt, 6 + sx, 1.2, 0.3, 0, color=STONE_D)
    crown = hd.cube((-3.5, top + 4.3, -4.5), (7, 1, 7), 0.2)  # the crown's ring, a machicolated ledge
    masonry(crown, 7, 1.0, 0.5, 0, color=STONE_L)
    for k, (mx, mz) in enumerate(((-3.5, -4.5), (1.5, -4.5), (-3.5, 0.5), (1.5, 0.5))):  # corner merlons
        merlon(hd, mx, top + 5.3, mz, 2, 2, 2, 10 + k)
    for k, (mx, mz, w_, d_) in enumerate(((-1, -4.5, 2, 2), (-1, 0.5, 2, 2), (-3.5, -2, 2, 2), (1.5, -2, 2, 2))):
        merlon(hd, mx, top + 5.3, mz, w_, 1, d_, 14 + k)
    with paint(crown.front) as p:  # the rune of the Fourth Floor
        p.rect(p.w / 2 - 0.25, 0.1, p.w / 2 + 0.25, p.h - 0.1, RUNE)
    # moss and vines draped about the head
    vine(hd, 3.0, top + 1.5, 1.5, 4, 2)


# ------------------------------------------------------------------------------------------ the body
def torso(rig):
    body, top, lt = rig.body, rig.top, rig.leg_top
    masonry(rig.torso, 1, 2.4, 0.5, 4, runes=0, glow=0.2)
    # the gatehouse on the chest: a stone frame, a portcullis of iron bars over the blazing core
    back = body.cube((-3.0, top - 10.0, -4.5), (6, 7, 1), 0.0)
    toon(back, DARK)
    core = body.cube((-2.0, top - 8.0, -4.9), (4, 4, 1), 0.0)
    for f in core.faces:
        with paint(f) as p:
            p.fill(RUNE_D)
            if f in (core.front,):
                p.ellipse(0, 0, p.w, p.h, RUNE_D)
                p.ellipse(0.4, 0.4, p.w - 0.4, p.h - 0.4, RUNE)
                p.ellipse(0.9, 0.9, p.w - 0.9, p.h - 0.9, RUNE_W)
                p.rect(p.w / 2 - 0.25, 0.1, p.w / 2 + 0.25, p.h - 0.1, RUNE_W)
                p.rect(0.1, p.h / 2 - 0.25, p.w - 0.1, p.h / 2 + 0.25, RUNE_W)
            else:
                p.fill(RUNE)
    for sx in (-1, 1):
        pil = body.cube((sx * 3.0 - (1.0 if sx < 0 else 1.0) + (-0.0), top - 11.0, -5.6), (2, 9, 2), 0.1)
        masonry(pil, 20 + sx, 1.6, 0.4, 0, runes=3, glow=0.3, color=STONE_L)
        cap = body.cube((sx * 3.0 - 1.5, top - 2.2, -5.9), (3, 1, 3), 0.1)
        masonry(cap, 22 + sx, 1.0, 0.3, 0, color=STONE_L)
        base = body.cube((sx * 3.0 - 1.5, top - 11.4, -5.9), (3, 1, 3), 0.1)
        masonry(base, 24 + sx, 1.0, 0.4, 0, color=STONE_L)
    lintel = body.cube((-4.0, top - 3.0, -5.6), (8, 2, 2), 0.1)
    masonry(lintel, 26, 1.0, 0.3, 0, color=STONE_L)
    with paint(lintel.front) as p:  # an arch of voussoirs with a glowing keystone
        for k in range(1, 8):
            p.rect(k - 0.1, 0.2, k + 0.1, p.h, MORTAR)
        p.rect(p.w / 2 - 0.5, 0.0, p.w / 2 + 0.5, p.h, RUNE_D).rect(p.w / 2 - 0.25, 0.3, p.w / 2 + 0.25, p.h - 0.3, RUNE)
    for k in range(3):  # the portcullis: iron bars and a cross-bar, studded
        bar = body.cube((-2.5 + k * 2.0, top - 10.0, -5.3), (1, 6, 1), 0.0)
        for f in bar.faces:
            with paint(f) as p:
                pixel_shade(p, IRON_L, span=1.2, metal=True)
    for y in (top - 5.6,):
        xb = body.cube((-3.0, y, -5.5), (6, 1, 1), 0.0)
        toon_metal(xb, IRON_L)
    # string courses and the cornice round the torso, shoulder ledge above
    for y, w_, ex in ((lt + 3.5, 16, 0.4), (top - 0.9, 16, 0.6)):
        ct = body.cube((-w_ / 2, y, -5), (w_, 1, 10), 0.0 + ex)
        masonry(ct, int(y), 1.0, 0.6, 0, color=STONE_L)
        hollow(ct)
    # the foundation course round the waist, and the banner hung from it
    waist = body.cube((-8, lt - 1.5, -5), (16, 3, 10), 0.3)
    masonry(waist, 30, 1.5, 0.7, 2, color=STONE_D)
    for k in range(6):  # corbels under it, like the machicolations of a keep
        cb = body.cube((-7.5 + k * 2.6, lt - 3.0, -5.3), (1, 2, 1), 0.2)
        masonry(cb, 31 + k, 1.0, 0.2, 0, color=STONE_D)
    with paint(waist.front) as p:
        for k in range(5):
            gx = 1.2 + k * 2.9
            for j, rw in enumerate(GLYPHS[k % len(GLYPHS)]):
                for i, ch in enumerate(rw):
                    if ch == "X":
                        p.rect(gx + i * 0.5, 0.5 + j * 0.4, gx + i * 0.5 + 0.5, 0.5 + j * 0.4 + 0.4, RUNE)
    cloth = body.cube((-3.5, lt - 11.0, -5.9), (7, 10, 1), 0.0, (-4, 0, 0), (0, lt - 1.5, -5.4))
    toon(cloth, CLOTH)
    with paint(cloth.front) as p:
        cx = p.w / 2
        p.rect(0, 0, p.w, 0.5, GOLD).rect(0, 1.0, p.w, 1.25, GOLD)
        p.rect(0.4, 0, 0.8, p.h, CLOTH_D).rect(p.w - 0.8, 0, p.w - 0.4, p.h, CLOTH_D)
        # the sigil of the Fourth Floor: a tower with glowing windows
        p.rect(cx - 1.5, 3.0, cx + 1.5, 7.5, STONE_D)
        p.rect(cx - 1.0, 3.5, cx + 1.0, 7.0, STONE)
        for k in range(3):
            p.rect(cx - 1.8 + k * 1.3, 2.4, cx - 1.2 + k * 1.3, 3.0, STONE)
        p.rect(cx - 0.25, 4.2, cx + 0.25, 5.4, RUNE).rect(cx - 0.25, 6.0, cx + 0.25, 7.5, DARK)
        p.rect(0, 8.6, p.w, 9.0, GOLD)
    ragged(cloth, 2.0, 5)
    # the keep on his back, the curtain wall with its battlements, a pennant above
    wall = body.cube((-6.5, lt + 1.5, 4.2), (13, 8, 2), 0.0)
    masonry(wall, 40, 2.2, 0.6, 2, color=STONE)
    for k in range(5):
        merlon(body, -6.5 + k * 2.75 + 0.2, lt + 9.5, 4.2, 2, 2, 2, 41 + k)
    keep = body.cube((-3.0, top - 6.0, 6.0), (6, 8, 5), 0.0)
    masonry(keep, 46, 2.0, 0.7, 2, color=STONE_L)
    for f in (keep.back, keep.left, keep.right):
        with paint(f) as p:
            window(p, p.w / 2 - 0.4, 2.2, 0.8, 2.0)
            window(p, p.w / 2 - 0.4, 5.0, 0.8, 2.0)
    kc = body.cube((-3.5, top + 1.8, 5.5), (7, 1, 6), 0.1)
    masonry(kc, 47, 1.0, 0.5, 0, color=STONE_D)
    for k, (mx, mz) in enumerate(((-3.5, 5.5), (1.5, 5.5), (-3.5, 9.5), (1.5, 9.5))):
        merlon(body, mx, top + 2.8, mz, 2, 2, 2, 48 + k)
    pole = body.cube((-0.5, top + 2.8, 7.5), (1, 4, 1), 0.0)
    for f in pole.faces:
        with paint(f) as p:
            pixel_shade(p, "#4a3a2a", span=1.4)
    flag = body.cube((0.5, top + 4.2, 7.7), (5, 3, 1), 0.0)
    toon(flag, CLOTH)
    with paint(flag.front) as p:
        p.rect(0, 0, p.w, 0.4, GOLD)
        p.rect(1.8, 0.9, 2.8, 2.0, RUNE)
    with paint(flag.back) as p:
        p.rect(0, 0, p.w, 0.4, GOLD)
        p.rect(1.8, 0.9, 2.8, 2.0, RUNE)
    ragged(flag, 1.2, 6)
    # buttress ribs and ledges down the back, vines hanging from the wall
    for sx in (-1, 1):
        rb = body.cube((sx * 5.5 - 1.0, lt + 0.5, 4.0), (2, 11, 1), 0.2)
        masonry(rb, 55 + sx, 2.0, 0.5, 0, runes=3, glow=0.3, color=STONE_D)
    for k, x in enumerate((-5, 4)):
        vine(body, x, lt + 3, 6.4, 5 + k % 2, 60 + k)


def arms(rig):
    for i, limb in enumerate(rig.arm_l):
        sx = -1 if i == 0 else 1
        b = limb.bone
        cx = limb.x0 + limb.w / 2
        masonry(rig.arms_c[i], 10 + i, 2.4, 0.5, 3, runes=3, glow=0.4, color=ARM)
        # a stone pauldron over the shoulder with a gargoyle on its front, and a tower rising from it
        pd = b.cube((cx - 4.0, limb.y1 - 3.5, limb.z0 - 1.0), (8, 4, 8), 0.2)
        masonry(pd, 12 + i, 1.8, 0.7, 1, color=STONE_D)
        garg = b.cube((cx - 1.5, limb.y1 - 3.0, limb.z0 - 2.4), (3, 3, 2), 0.05)
        masonry(garg, 14 + i, 1.0, 0.2, 0, color=STONE_L)
        with paint(garg.front) as p:
            p.rect(0.4, 0.6, 1.1, 1.1, DARK).rect(p.w - 1.1, 0.6, p.w - 0.4, 1.1, DARK)
            p.rect(0.6, 0.75, 0.95, 1.0, RUNE).rect(p.w - 0.95, 0.75, p.w - 0.6, 1.0, RUNE)
            p.rect(0.5, 1.9, p.w - 0.5, 2.5, DARK)
            for x in (0.8, 1.5, 2.2):
                p.rect(x, 1.9, x + 0.3, 2.3, BONE)
        tower(b, cx, limb.y1 - 2.5, 0.0, i)
        # an iron-banded stone bracer, and a boulder fist with knuckle blocks
        br = b.cube((cx - 3.5, limb.y0 + 0.5, limb.z0 - 0.5), (7, 3, 7), 0.0)
        masonry(br, 16 + i, 1.5, 0.4, 1, color=STONE_L)
        for y in (limb.y0 + 3.0, limb.y0 + 0.6):
            bd = b.cube((cx - 3.5, y, limb.z0 - 0.5), (7, 1, 7), 0.15)
            iron(bd, 17 + i)
            hollow(bd)
        fx = cx - 4.0 + (-0.5 if sx < 0 else 0.5)
        fist = b.cube((fx, limb.y0 - 5.0, limb.z0 - 1.0), (8, 7, 8), 0.0)
        masonry(fist, 18 + i, 2.2, 0.6, 3, runes=0, glow=0.5, color=STONE)
        with paint(fist.front) as p:
            for k in range(1, 4):
                p.rect(k * p.w / 4 - 0.15, 0.2, k * p.w / 4 + 0.15, p.h * 0.55, STONE_D)
            for gx, gy in ((1.0, 4.4), (4.5, 4.4)):
                for j, rw in enumerate(GLYPHS[(i + int(gx)) % len(GLYPHS)]):
                    for ii, ch in enumerate(rw):
                        if ch == "X":
                            p.rect(gx + ii * 0.5, gy + j * 0.4, gx + ii * 0.5 + 0.5, gy + j * 0.4 + 0.4, RUNE)
        for k in range(4):  # the knuckles
            kn = b.cube((fx + 0.5 + k * 1.9, limb.y0 - 4.0, limb.z0 - 2.3), (2, 3, 2), 0.05)
            masonry(kn, 20 + k + i, 1.0, 0.2, 0, color=STONE_L)
        th = b.cube((fx + (6.5 if sx < 0 else -0.5), limb.y0 - 3.0, limb.z0 - 0.2), (2, 3, 4), 0.05)  # thumb
        masonry(th, 24 + i, 1.2, 0.3, 0, color=STONE_L)
        vine(b, cx + (-3.2 if sx < 0 else 3.2), limb.y1 - 5.0, 1.0, 7, 80 + i)
        rub = b.cube((fx + 1, limb.y0 - 5.4, limb.z0 + 1.5), (3, 1, 3), 0.0, (0, 20, 0), (fx + 2.5, limb.y0 - 5.0, 0))
        masonry(rub, 26 + i, 1.0, 0.8, 0, color=STONE_D)


def tower(b, cx, y0, cz, i):
    """A crenellated octagonal tower: arrow-slit windows, a corbelled parapet with merlons, a beacon or a spire."""
    body = b.cube((cx - 2.5, y0, cz - 2.5), (5, 5, 5), 0.0)
    masonry(body, 30 + i, 1.8, 0.5, 1, color=STONE_L)
    for f in sides(body):
        with paint(f) as p:
            window(p, p.w / 2 - 0.4, 1.4, 0.8, 2.2)
    oct_ = b.cube((cx - 2.0, y0 + 0.3, cz - 2.0), (4, 4, 4), 0.0, (0, 45, 0), (cx, y0, cz))
    masonry(oct_, 32 + i, 1.8, 0.5, 0, color=STONE_L)
    for f in sides(oct_):
        with paint(f) as p:
            window(p, p.w / 2 - 0.4, 1.8, 0.8, 1.8)
    par2 = b.cube((cx - 3.0, y0 + 4.0, cz - 3.0), (6, 1, 6), 0.0)  # the corbels under the parapet
    masonry(par2, 35 + i, 1.0, 0.4, 0, color=STONE_D)
    par = b.cube((cx - 3.5, y0 + 5.0, cz - 3.5), (7, 1, 7), 0.0)  # the corbelled parapet
    masonry(par, 34 + i, 1.0, 0.6, 0, color=STONE_D)
    k = 0
    for ix in range(4):  # merlons all round the rim
        for iz in range(4):
            if 0 < ix < 3 and 0 < iz < 3:
                continue
            merlon(b, cx - 3.5 + ix * 1.75 + 0.1, y0 + 6.0, cz - 3.5 + iz * 1.75 + 0.1, 2, 2, 2, 40 + k + i * 20)
            k += 1
    flo = b.cube((cx - 1.5, y0 + 6.0, cz - 1.5), (3, 1, 3), 0.0)
    masonry(flo, 36 + i, 1.0, 0.8, 0, color=STONE_D)
    if i == 0:  # a spire and a pennant
        pole = b.cube((cx - 0.5, y0 + 7.0, cz - 0.5), (1, 2, 1), 0.0)
        for f in pole.faces:
            with paint(f) as p:
                pixel_shade(p, "#4a3a2a", span=1.4)
        fl = b.cube((cx - 0.5, y0 + 7.2, cz + 0.5), (1, 2, 4), 0.0)
        toon(fl, CLOTH)
        with paint(fl.right) as p:
            p.rect(0, 0, p.w, 0.4, GOLD).rect(1.2, 0.7, 2.0, 1.3, RUNE)
        with paint(fl.left) as p:
            p.rect(0, 0, p.w, 0.4, GOLD).rect(1.2, 0.7, 2.0, 1.3, RUNE)
        ragged(fl, 1.0, 9)
    else:  # a beacon: a brazier of runefire
        br = b.cube((cx - 1.5, y0 + 7.0, cz - 1.5), (3, 1, 3), 0.1)
        iron(br, 3, rivets=False)
        fire = b.cube((cx - 1.0, y0 + 8.0, cz - 1.0), (2, 2, 2), 0.1)
        for f in fire.faces:
            with paint(f) as p:
                pixel_shade(p, RUNE_W, tip=RUNE, grad=(0.0, 1.0), span=1.0, base=0.2, edge=0.3)
    vine(b, cx + (-2.8 if i == 0 else 2.8), y0 + 0.6, cz + 1.0, 4, 90 + i)


def legs(rig):
    for i, limb in enumerate(rig.leg_l):
        sx = -1 if i == 0 else 1
        b = limb.bone
        cx = limb.x0 + limb.w / 2
        masonry(rig.legs_c[i], 30 + i, 2.4, 0.7, 3, runes=3, glow=0.4, color=LEG)
        # a foundation block under each, a toe block, buttress and knee guard with a rune
        foot = b.cube((cx - 4.0 + (0.5 if sx < 0 else -0.5), 0, limb.z0 - 1.5), (7, 3, 9), 0.1)
        masonry(foot, 32 + i, 2.0, 0.9, 2, color=STONE_D)
        toe = b.cube((cx - 3.0, 0, limb.z0 - 2.5), (6, 2, 2), 0.1)
        masonry(toe, 34 + i, 1.4, 0.6, 0, color=STONE)
        kn = b.cube((cx - 2.0, 5.5, limb.z0 - 1.5), (4, 3, 2), 0.1)
        masonry(kn, 36 + i, 1.5, 0.4, 0, color=STONE_L)
        with paint(kn.front) as p:
            p.rect(p.w / 2 - 0.25, 0.5, p.w / 2 + 0.25, p.h - 0.5, RUNE)
            p.rect(0.5, p.h / 2 - 0.25, p.w - 0.5, p.h / 2 + 0.25, RUNE)
        for y in (3.0, 8.0):  # iron bands round the pillar
            bd = b.cube((limb.x0, y, limb.z0), (6, 1, 6), 0.25)
            iron(bd, 38 + i + int(y))
            hollow(bd)
        cap = b.cube((limb.x0, 9.5, limb.z0), (6, 1, 6), 0.45)
        masonry(cap, 40 + i, 1.0, 0.7, 0, color=STONE_L)
        hollow(cap)
        for k, (rx, rz) in enumerate(((-3.8, 2.0), (3.5, -0.5))):  # rubble about the base
            rb = b.cube((cx + rx - 1, 0, rz - 1), (2, 1, 2), 0.0, (0, 25 * (k + 1), 0), (cx + rx, 0, rz))
            masonry(rb, 42 + k + i * 2, 1.0, 0.9, 0, color=STONE_D)
        vine(b, cx + sx * 3.2, 10.5, 1.0, 5, 100 + i)


# ------------------------------------------------------------------------------------------ the golem
def build():
    # The golem's frame exactly (monsters.golem): the same proportions, bones, parents and pivots.
    rig = Rig(KEY, head=(6, 5, 6), torso=(14, 13, 8), arm=(6, 17, 6), leg=(6, 11, 6), gap=1, arm_drop=3,
              head_lift=-0.5, head_fwd=1)
    head(rig)
    torso(rig)
    arms(rig)
    legs(rig)
    return rig.m
