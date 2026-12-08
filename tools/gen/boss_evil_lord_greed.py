"""v11.12 older boss, rebuilt: Evil Lord Greed - the bloated golden demon lord (all art is original).

Built on the same frame as `monsters.demon` (the same `Rig` call: the same bones, parents and pivots, with the bat-wing
bones), so his animations (look_at_target, idle, walk, attack, cast, wings) and the boss moves drive it.

A swollen golden demon heavy with plunder: a huge paunch banded with a coin-studded belt and a great coin buckle,
a breastplate and pauldrons of overlapping gold coins set with jewels, gold greaves and clawed boots, a tall crown of
stacked gold coins between his horns, tusks and a gold-fanged grin, and gold-ribbed bat wings with jewelled wrists. Black iron
chains with gold padlocks cross his chest and bind his arms, more of them hang from his belt. Molten gold (glowing)
drips from the crown, mouth, shoulders and belly. In his right hand a great jewelled sceptre (a cage of prongs round a
huge ruby), in his left a fat sack of treasure spilling coins; a spade-tipped tail curls behind him.
"""
from __future__ import annotations

import math
import random

import numpy as np

import companions
from modelkit import shade, mix
from companions import paint, toon, toon_metal, pixel_shade, hollow, sides, _rot, GOLD, GOLD_L, GOLD_D
from monsters import Rig, wings_on, horns_on

KEY = "evil_lord_greed"

SKIN = "#5a4a1a"       # the old model's colour: dark tarnished gold hide
GOLDC = "#d9a92b"      # polished gold
GOLDL = "#f6d968"
GOLDD = "#96701a"      # the old armour colour
DEEP = "#3a2a10"       # the old horn / wing colour
MOLTEN = "#ffb81c"     # glowing molten gold
MOLTEN_L = "#fff3a8"
GLOW = "#ffd23d"       # the old glow colour
IRON = "#2a2830"
IRON_L = "#6e6a78"
RUBY = "#d8202c"
EMERALD = "#27c45a"
SAPPHIRE = "#2f6ae0"
AMETHYST = "#a04ae8"
DIAMOND = "#bff4ff"
CLEAR = (0, 0, 0, 0)


def _r():
    return companions.R


# ------------------------------------------------------------------------------------------ geometry helpers
def ang(v):
    """The rotation (rx, 0, rz) that turns a box growing along +y to point along `v`."""
    x, y, z = v
    return (math.degrees(math.atan2(-z, math.hypot(x, y))), 0, math.degrees(math.atan2(x, y)))


def beam(bone, start, v, length, w=1, d=1, inflate=0.0):
    """A box growing from `start` along the direction `v`; returns it and its far end."""
    v = np.array(v, float)
    v = v / np.linalg.norm(v)
    x, y, z = start
    rot = ang(v)
    c = bone.cube((x - w / 2, y, z - d / 2), (w, length, d), inflate, rot, (x, y, z))
    return c, np.array(start, float) + v * (length - 0.2)


def between(bone, a, b, w=1, d=1, inflate=0.0):
    a, b = np.array(a, float), np.array(b, float)
    v = b - a
    return beam(bone, tuple(a), v, float(np.linalg.norm(v)) + 0.2, w, d, inflate)[0]


# ------------------------------------------------------------------------------------------ materials
def gold(c, color=GOLDC, seed=0, coins=True, rim=True):
    """Polished gold; with `coins` the sides are scaled with overlapping coins (round outlines, a glint on each)."""
    toon_metal(c, color)
    if coins:
        for f in sides(c):
            with paint(f) as p:
                if p.w < 2.5 or p.h < 2.5:
                    continue
                dark, light = shade(color, 0.6), mix(color, "#ffffff", 0.7)
                row = 0
                y = 0.2
                while y < p.h - 0.5:
                    x = 0.2 + (0.75 if row % 2 else 0)
                    while x < p.w - 0.9:
                        p.ellipse(x, y, x + 1.5, y + 1.5, None, dark)
                        p.px(p.p(x) + 1, p.p(y) + 1, light)
                        x += 1.5
                    y += 1.0
                    row += 1
    if rim:
        for f in sides(c):
            with paint(f) as p:
                p.rect(0, 0, p.w, 0.25, mix(color, "#ffffff", 0.55))
    return c


def plain_gold(c, color=GOLDC, trim=None):
    toon_metal(c, color, trim)
    return c


def hide(c, color=SKIN):
    """The demon's own hide: tarnished gold-olive with faint scale lines."""
    toon(c, color)
    rnd = random.Random(int(c.origin[0] * 7 + c.origin[1] * 5 + c.origin[2] * 3))
    for f in sides(c):
        with paint(f) as p:
            for _ in range(max(1, int(p.w * p.h / 6))):
                x, y = rnd.uniform(0, p.w - 0.5), rnd.uniform(0, p.h - 0.5)
                p.line([(x, y), (x + 0.5, y + 0.5)], shade(color, 0.7))
    return c


def iron(c, seed=0):
    """Black iron chain: alternating links down the box, a glint on each."""
    for f in c.faces:
        with paint(f) as p:
            W, H = p.img.width, p.img.height
            p.fill(IRON)
            for y in range(H):
                tone = (IRON_L, IRON, shade(IRON, 0.6), IRON)[(y + seed) % 4]
                for x in range(W):
                    p.img.putpixel((x, y), companions.rgba(tone))
            if W >= 2:
                for y in range(0, H, 4):
                    p.img.putpixel((0, y), companions.rgba(mix(IRON_L, "#ffffff", 0.4)))
    return c


def molten(c, core=MOLTEN, light=MOLTEN_L):
    """Glowing molten gold: bright core fading to orange at the edges, a white-hot glint."""
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, core, light=1.0, span=0.8, base=0.5, edge=1.0, dither=False)
            W, H = p.img.width, p.img.height
            for x in range(W):
                for y in (0, H - 1):
                    p.img.putpixel((x, y), companions.rgba(shade(core, 0.8)))
            if W >= 2 and H >= 2:
                p.img.putpixel((1 if W > 2 else 0, 1 if H > 2 else 0), companions.rgba(light))
    return c


def gem(c, color, facets=True):
    """A cut jewel: bright from the top-left, dark at the edges, a white glint."""
    for f in c.faces:
        with paint(f) as p:
            p.vgrad(mix(color, "#ffffff", 0.5), shade(color, 0.7))
            W, H = p.img.width, p.img.height
            if facets and W >= 3 and H >= 3:
                p.poly([(p.w / 2, 0), (p.w, p.h / 2), (p.w / 2, p.h), (0, p.h / 2)], color)
                p.poly([(p.w / 2, p.h * 0.2), (p.w * 0.8, p.h / 2), (p.w / 2, p.h * 0.8), (p.w * 0.2, p.h / 2)], mix(color, "#ffffff", 0.45))
            p.outline(shade(color, 0.5))
            if W >= 3 and H >= 3:
                p.img.putpixel((1, 1), companions.rgba("#ffffff"))
    return c


def jewel(bone, at, size, color, rot=(0, 0, 45), setting=True):
    """A jewel on a small gold setting, turned a quarter so it reads as a cut stone."""
    x, y, z = at
    if setting:
        s = bone.cube((x - size / 2 - 0.2, y - size / 2 - 0.2, z - 0.3), (size + 1, size + 1, 1), -0.2, rot, (x, y, z))
        toon_metal(s, GOLDL)
    g = bone.cube((x - size / 2, y - size / 2, z - 0.8), (size, size, size), 0.0, rot, (x, y, z))
    gem(g, color)
    return g


def coin(bone, at, rot=(0, 0, 0), big=2):
    """A single gold coin: a thin round-looking disc (a flat box), rimmed, with a stamped face."""
    x, y, z = at
    c = bone.cube((x - big / 2, y, z - big / 2), (big, 1, big), -0.35, rot, (x, y + 0.5, z))
    toon_metal(c, GOLDC)
    with paint(c.top) as p:
        p.fill(GOLDD)
        p.rect(0.3, 0.3, p.w - 0.3, p.h - 0.3, GOLDL)
        p.rect(p.w / 2 - 0.25, 0.6, p.w / 2 + 0.25, p.h - 0.6, GOLDD)
    return c


def drip(bone, at, length=3, w=1, bulb=True):
    """Molten gold dripping: a thread running down to a swollen drop (glowing)."""
    x, y, z = at
    t = bone.cube((x - w / 2, y - length, z - w / 2), (w, length, w), -0.1)
    molten(t)
    if bulb:
        b = bone.cube((x - w / 2 - 0.4, y - length - 1.2, z - w / 2 - 0.4), (w + 1, 2, w + 1), -0.15)
        molten(b)
    return t


# ------------------------------------------------------------------------------------------ the head
def head(rig):
    hd, sk = rig.head, rig.skull
    top = rig.top  # 27
    z0 = sk.origin[2]  # -3.5
    hide(sk, SKIN)
    with paint(sk.front) as p:
        w, h = p.w, p.h
        # heavy brow ridge, slanting
        p.poly([(0.4, 1.4), (w / 2 - 0.2, 2.2), (w / 2 - 0.2, 2.9), (0.4, 2.2)], DEEP)
        p.poly([(w - 0.4, 1.4), (w / 2 + 0.2, 2.2), (w / 2 + 0.2, 2.9), (w - 0.4, 2.2)], DEEP)
        for sx in (-1, 1):  # eyes: molten slits with a gold coin glint
            cx = w / 2 + sx * 1.65
            p.rect(cx - 0.95, 2.35, cx + 0.95, 3.5, DEEP)
            p.rect(cx - 0.75, 2.55, cx + 0.75, 3.3, GLOW)
            p.rect(cx - 0.2, 2.5, cx + 0.2, 3.35, "#7a3a00")
            p.px(p.p(cx - 0.7), p.p(2.6), "#ffffff")
        p.rect(w / 2 - 0.3, 3.7, w / 2 + 0.3, 4.9, shade(SKIN, 0.6))  # nose slit
        # the mouth: a wide dark grin full of gold teeth and a glow within
        p.rect(0.9, 5.0, w - 0.9, 6.4, "#1a0a04")
        p.rect(1.3, 5.5, w - 1.3, 6.0, "#ff8a1a")
        for k in range(6):
            x = 1.2 + k * ((w - 2.6) / 5.0)
            p.poly([(x - 0.3, 5.0), (x + 0.3, 5.0), (x, 5.9)], GOLDL)
            p.poly([(x - 0.3, 6.4), (x + 0.3, 6.4), (x, 5.6)], GOLD_L)
    with paint(sk.top) as p:
        for k in range(1, 4):
            p.line([(0.5, k * p.h / 4), (p.w - 0.5, k * p.h / 4)], shade(SKIN, 0.7))
    # tusks curling up from the lower jaw, gold-capped
    for sx in (-1, 1):
        tk, e = beam(hd, (sx * 2.2, top + 1.3, z0 - 0.2), (sx * 0.2, 1.0, -0.35), 3, 1, 1, 0.0)
        for f in tk.faces:
            with paint(f) as p:
                pixel_shade(p, "#f1ead0", tip=GOLDL, grad=(0.0, 1.0), span=1.2, base=1.0, metal=True)
        cap, _ = beam(hd, tuple(e - np.array([0, 0.2, 0.05])), (sx * 0.1, 1.0, -0.2), 1, 1, 1, 0.12)
        plain_gold(cap, GOLDC)
    # brow plates, ears, cheek jewels
    for sx in (-1, 1):
        br = hd.cube((sx * 1.7 - 1.5, top + 4.1, z0 - 0.5), (3, 1, 1), 0.2, (0, 0, sx * -14), (sx * 1.7, top + 4.5, z0))
        plain_gold(br, GOLDD)
        ear, _ = beam(hd, (sx * 3.4, top + 3.8, -0.2), (sx * 1.0, 0.5, 0.15), 3, 1, 2, 0.0)
        hide(ear, shade(SKIN, 1.1))
        jewel(hd, (sx * 3.7, top + 1.8, -1.4 + 0.0), 1, (RUBY, EMERALD)[(sx + 1) // 2], (0, 0, 45), False)
        # lip rings of gold
        ring = hd.cube((sx * 2.3 - 0.5, top + 1.0, z0 - 0.6), (1, 1, 1), 0.0)
        plain_gold(ring, GOLDL)
    # the crown: a gold band, then tall stacks of coins all round it, set with jewels
    band = hd.cube((-3.5, top + 6.2, z0), (7, 1, 7), 0.55)
    gold(band, GOLDC, 5, True)
    hollow(band)
    brim = hd.cube((-3.5, top + 5.6, z0), (7, 1, 7), 0.3)
    plain_gold(brim, GOLDD, GOLDL)
    hollow(brim)
    stacks = [(-3.5, -3.6, 3), (0.0, -4.0, 4), (3.5, -3.6, 3), (-4.1, 0.0, 3), (4.1, 0.0, 3), (-3.5, 3.6, 3), (0.0, 4.0, 4), (3.5, 3.6, 3)]
    for i, (sx_, sz_, ht) in enumerate(stacks):
        for k in range(ht):
            tilt = ((k * 7 + i * 3) % 5 - 2) * 3
            cn = hd.cube((sx_ - 1.1, top + 6.6 + k, sz_ - 1.1), (2, 1, 2), 0.05, (0, tilt, 0), (sx_, top + 7, sz_))
            gold(cn, GOLDC if k % 2 else GOLDL, 6 + k, False, False)
            with paint(cn.top) as p:
                p.fill(GOLDL)
                p.rect(0.4, 0.4, p.w - 0.4, p.h - 0.4, GOLDC)
        if ht >= 4:
            jewel(hd, (sx_, top + 6.6 + ht + 0.9, sz_), 2, (RUBY, SAPPHIRE)[i % 2], (0, 0, 45), False)
    # molten drips down from the crown over the brow
    for dx, dz, ln in ((-2.6, -3.9, 3), (1.4, -4.0, 2), (3.9, -1.6, 3)):
        drip(hd, (dx, top + 6.4, dz), ln, 1, True)
    # horns: the old ones (dark gold to bright tips) with gold bands
    horns_on(rig, DEEP, GLOW, 1.2, 1.0, 3.2)
    for sx in (-1, 1):  # molten drips from the mouth corners and chin
        drip(hd, (sx * 2.1, top + 1.2, z0 - 0.4), 3, 1, True)
    drip(hd, (0.0, top + 0.6, z0 - 0.2), 4, 1, True)


# ------------------------------------------------------------------------------------------ the body
def body(rig):
    b = rig.body
    top, lt = rig.top, rig.leg_top  # 27, 14
    z0 = -2.5
    hide(rig.torso, SKIN)
    # the great paunch: a swollen belly pushing out before him, a sagging lower swell, and the chest above it
    paunch = b.cube((-5.5, 14.0, -7.0), (11, 9, 5), 0.25)
    gold(paunch, GOLDD, 1, True)
    sag = b.cube((-4.5, 11.5, -6.2), (9, 3, 4), 0.25)
    gold(sag, GOLDD, 2, True)
    # hide showing through between the plates at the navel: a gem-studded naval ring
    jewel(b, (0, 18.3, -7.6), 2, EMERALD, (0, 0, 45), True)
    for k, (gx, gy, col) in enumerate(((-3.2, 20.5, RUBY), (3.2, 20.5, SAPPHIRE), (-2.4, 15.5, AMETHYST), (2.6, 15.8, EMERALD))):
        jewel(b, (gx, gy, -7.4), 1, col, (0, 0, 45), False)
    # the chest: a coin-scale breastplate with a raised gold ridge and a big jewel in the middle
    chest = b.cube((-4.5, 23.0, z0), (9, 4, 5), 0.65)
    gold(chest, GOLDC, 3, True)
    keel = b.cube((-1, 23.0, z0 - 1.2), (2, 4, 1), 0.2)
    plain_gold(keel, GOLDL)
    back = b.cube((-4.5, 14.0, 1.0), (9, 13, 2), 0.55)
    gold(back, GOLDD, 4, True)
    # a gorget of gold coins about the neck and a fur-less gold ruff
    gor = b.cube((-4.0, 26.4, -3.0), (8, 1, 6), 0.5)
    gold(gor, GOLDL, 6, True)
    hollow(gor)
    # the belt: a broad gold band round the paunch, a huge coin buckle in front, pouches of coin
    belt = b.cube((-5.5, 16.2, -7.0), (11, 2, 5), 0.55)
    plain_gold(belt, GOLDD, GOLDL)
    hollow(belt)
    with paint(belt.front) as p:
        for k in range(8):
            x = 0.7 + k * (p.w - 1.4) / 7
            p.ellipse(x - 0.5, 0.35, x + 0.5, 1.35, GOLDL, GOLDD)
    buckle = b.cube((-2.5, 15.0, -8.4), (5, 4, 1), 0.2)
    gold(buckle, GOLDL, 7, False)
    with paint(buckle.front) as p:
        p.ellipse(0.4, 0.3, p.w - 0.4, p.h - 0.3, GOLDC, GOLDD)
        p.ellipse(1.1, 0.9, p.w - 1.1, p.h - 0.9, GOLDL, GOLDD)
        p.rect(p.w / 2 - 0.3, 1.0, p.w / 2 + 0.3, p.h - 1.0, GOLDD)  # a stamped bar
        p.rect(p.w / 2 - 0.9, 1.7, p.w / 2 + 0.9, 2.2, GOLDD)
    for sx in (-1, 1):  # coin pouches hanging from the belt sides
        pc = b.cube((sx * 5.3 - 1.0, 12.0, -3.6), (2, 4, 3), 0.1, (0, 0, sx * -6), (sx * 5.3, 16, -2))
        toon(pc, "#6b4a2a")
        with paint(pc.front) as p:
            p.rect(0, 0, p.w, 0.8, GOLDD)
        tie = b.cube((sx * 5.3 - 0.5, 15.6, -3.2), (1, 1, 2), 0.2)
        plain_gold(tie, GOLDL)
        coin(b, (sx * 5.3, 15.9, -2.3), (20, 0, 0), 1)
    # a faulds of gold plates hanging before the thighs
    for sx in (-1, 1):
        fd = b.cube((sx * 2.4 - 1.5, 8.5, -6.0), (3, 4, 1), 0.15, (-8, 0, 0), (sx * 2.4, 12.5, -5.2))
        gold(fd, GOLDC, 8 + sx, True)
        jewel(b, (sx * 2.4, 10.2, -6.6), 1, (EMERALD, RUBY)[(sx + 1) // 2], (0, 0, 45), False)
    # the chains: two black iron chains crossing the chest and paunch like bandoliers, meeting at a gold padlock
    cx, cy, cz = 0.0, 20.0, -8.4
    for sx in (-1, 1):
        a = np.array([sx * 4.6, 27.0, -3.8])
        m = np.array([cx, cy, cz])
        e = np.array([-sx * 5.0, 15.5, -7.7])
        iron(between(b, a, m, 1, 1), 0)
        iron(between(b, m, e, 1, 1), 1)
        ring = b.cube((a[0] - 1, a[1] - 1.0, a[2] - 0.8), (2, 2, 2), 0.1)  # the anchor ring at the shoulder
        plain_gold(ring, GOLDD)
        ring2 = b.cube((e[0] - 1, e[1] - 1.0, e[2] - 0.5), (2, 2, 2), 0.1)
        plain_gold(ring2, GOLDD)
    padlock(b, (cx, cy - 0.2, cz - 0.4), 1.0)
    # more chains from the belt, swinging free, ending in iron hooks and a small padlock
    for k, (hx, ln) in enumerate(((-4.5, 6), (4.0, 7), (0.0, 5))):
        start = np.array([hx, 15.2, -7.7 if k == 2 else -6.8])
        end = start + np.array([hx * 0.08, -ln, -0.9])
        iron(between(b, start, end, 1, 1), k)
        hook, he = beam(b, tuple(end), (0, -1, -1.2), 2, 1, 1, 0.0)
        iron(hook, k + 1)
        if k == 1:
            padlock(b, tuple(end + np.array([0, -1.2, -0.3])), 0.9)
    # the back: a spined ridge of gold coin-plates, and a molten drip or two from the belly
    for k, (y, wd) in enumerate(((24.6, 5), (21.8, 6), (19.0, 5))):
        pl = b.cube((-wd / 2, y, 3.3), (wd, 2, 1), 0.15, (-8, 0, 0), (0, y + 2, 3.3))
        gold(pl, GOLDC, 9 + k, True)
        sp, _ = beam(b, (0, y + 0.5, 4.2), (0, 0.45, 1.0), 2, 1, 1, 0.1)
        plain_gold(sp, GOLDL)
    for dx, dy, ln in ((-3.3, 14.0, 3), (2.0, 11.2, 2), (0.0, 10.8, 3), (4.0, 14.0, 2)):
        drip(b, (dx, dy, -6.9 if abs(dx) < 4 else -5.4), ln, 1, True)


def padlock(bone, at, s=1.0):
    """A gold padlock: a fat body with a glowing keyhole and a thick shackle over it, hanging from `at`."""
    x, y, z = at
    w = max(2, int(round(3 * s)))
    body_ = bone.cube((x - w / 2, y - w, z - 0.8), (w, w, 2), 0.1)
    plain_gold(body_, GOLDC, GOLDL)
    with paint(body_.front) as p:
        p.ellipse(p.w / 2 - 0.4, p.h / 2 - 0.6, p.w / 2 + 0.4, p.h / 2 + 0.2, "#1a0a04")
        p.rect(p.w / 2 - 0.15, p.h / 2, p.w / 2 + 0.15, p.h / 2 + 0.9, "#1a0a04")
        p.rect(p.w / 2 - 0.15, p.h / 2 - 0.4, p.w / 2 + 0.15, p.h / 2 + 0.3, GLOW)
    sh = bone.cube((x - w / 2 + 0.5, y, z - 0.5), (w - 1, 2, 1), 0.0)
    toon_metal(sh, IRON_L)
    with paint(sh.front) as p:
        p.rect(0.5, 0.6, p.w - 0.5, p.h, CLEAR) if p.w > 1.5 else None
    return body_


# ------------------------------------------------------------------------------------------ the arms
def arms(rig):
    for limb, sx in zip(rig.arm_l, (-1, 1)):
        bone, x0, w, z0, d, y0, y1 = limb.bone, limb.x0, limb.w, limb.z0, limb.d, limb.y0, limb.y1
        cx = x0 + w / 2
        out = x0 + (w if sx > 0 else 0)
        hide(rig.arms_c[(sx + 1) // 2], SKIN)
        # layered gold: a vambrace at the forearm, a rerebrace on the upper arm, an elbow cop with a spike
        fa = bone.cube((x0, y0 + 0.5, z0), (w, 6, d), 0.45)
        gold(fa, GOLDC, 20 + sx, True)
        cuff = bone.cube((x0, y0 + 6.2, z0), (w, 1, d), 0.65)
        plain_gold(cuff, GOLDL)
        hollow(cuff)
        up = bone.cube((x0, y0 + 8.5, z0), (w, 4, d), 0.4)
        gold(up, GOLDD, 22 + sx, True)
        elbow = bone.cube((x0 - 0.2, y0 + 7.2, z0 - 0.2), (w + 0.4, 1.4, d + 0.4), 0.45)
        plain_gold(elbow, GOLDL) if False else None
        spike, _ = beam(bone, (cx, y0 + 8.0, z0 + d), (0, 0.15, 1.0), 3, 1, 1, 0.1)
        plain_gold(spike, GOLDL)
        # the pauldron: three coin-scaled plates stepping out from the shoulder, jewelled and spiked
        for i in range(3):
            y = y1 - 0.7 + i * -0.0
            wd = (6, 5, 4)[i]
            plate = bone.cube((cx - wd / 2 + sx * (0.6 + i * 0.3), y1 - 1.4 + (i * 0.7) - 0.6 + (2 - i) * 0.0 + (1.2 if i == 0 else (0.0 if i == 1 else -1.2)), z0 - 1.0 - (0.0 if i else 0.3)),
                              (wd, 2, d + 2.0 + (0.6 if i == 0 else 0)), 0.2 + 0.1 * (2 - i), (0, 0, sx * (10 + i * 12)), (cx, y1 + 1, 0))
            gold(plate, (GOLDC, GOLDD, GOLDC)[i], 24 + i, True)
        jewel(bone, (cx + sx * 1.8, y1 + 2.0, z0 - 1.6), 2, (SAPPHIRE, RUBY)[(sx + 1) // 2], (0, 0, 45), True)
        for k, (dz, ln) in enumerate(((-0.8, 3), (1.0, 4))):
            sp2, _ = beam(bone, (cx + sx * 0.9, y1 + 2.3, dz), (sx * 0.5, 1.0, dz * 0.1), ln, 1, 1, 0.05)
            plain_gold(sp2, GOLDL)
        # molten gold dripping from the pauldron's lower edge
        drip(bone, (out + sx * 1.4, y1 - 2.5, 0.8), 3, 1, True)
        # a heavy chain coiled round the forearm and the upper arm, a padlock hanging from the wrist
        for k, yy in enumerate((y0 + 4.0, y0 + 2.6, y0 + 1.3)):
            r = bone.cube((x0, yy, z0), (w, 1, d), 0.7)
            iron(r, k)
            hollow(r)
            with paint(r.front) as p:
                pass
        for k in range(2):
            r = bone.cube((x0, y0 + 9.5 + k * 1.6, z0), (w, 1, d), 0.7)
            iron(r, k + 2)
            hollow(r)
        end = np.array([out + sx * 0.3, y0 + 0.8, z0 + d / 2])
        iron(between(bone, end, end + np.array([sx * 0.8, -3.2, 0.0]), 1, 1), 1)
        padlock(bone, tuple(end + np.array([sx * 0.8, -3.0, 0.0])), 1.0)
        # the hand: a gold gauntlet, four hooked claws and a jewelled ring on the knuckle
        gaunt = bone.cube((x0, y0 - 1.0, z0 - 0.2), (w, 2, d + 0.4), 0.3)
        plain_gold(gaunt, GOLDC, GOLDL)
        for k in range(3):
            x = x0 + (k + 0.5) * w / 3 - 0.5
            c = bone.cube((x, y0 - 2.8, z0 - 0.6), (1, 2, 1), -0.1, (-22, 0, 0), (x + 0.5, y0 - 0.8, z0))
            for f in c.faces:
                with paint(f) as p:
                    pixel_shade(p, "#2a2218", tip=GOLDL, grad=(0.0, 1.0), span=1.2, metal=True)
        jewel(bone, (cx, y0 - 0.4, z0 - 0.9), 1, (EMERALD, AMETHYST)[(sx + 1) // 2], (0, 0, 45), False)


# ------------------------------------------------------------------------------------------ the legs
def legs(rig):
    for limb, sx in zip(rig.leg_l, (-1, 1)):
        bone, x0, w, z0, d = limb.bone, limb.x0, limb.w, limb.z0, limb.d
        cx = x0 + w / 2
        hide(rig.legs_c[(sx + 1) // 2], SKIN)
        thigh = bone.cube((x0, 8.0, z0), (w, 6, d), 0.4)
        gold(thigh, GOLDD, 30 + sx, True)
        knee = bone.cube((x0 + 0.5, 6.0, z0 - 0.9), (3, 3, 1), 0.3, (-6, 0, 0), (cx, 7.5, z0))
        gold(knee, GOLDC, 32, False)
        jewel(bone, (cx, 7.5, z0 - 1.5), 2, (RUBY, SAPPHIRE)[(sx + 1) // 2], (0, 0, 45), False)
        kspike, _ = beam(bone, (cx, 8.4, z0 - 1.2), (0, 0.5, -1.0), 2, 1, 1, 0.0)
        plain_gold(kspike, GOLDL)
        greave = bone.cube((x0, 2.6, z0), (w, 4, d), 0.45)
        gold(greave, GOLDC, 33 + sx, True)
        for yy in (1.4, 6.4):
            band_ = bone.cube((x0, yy, z0), (w, 1, d), 0.6)
            plain_gold(band_, GOLDL)
            hollow(band_)
        boot = bone.cube((x0, 0.0, z0 - 0.8), (w, 2, d + 1.6), 0.4)
        gold(boot, GOLDD, 34 + sx, False)
        for k in range(3):  # three hooked gold toes
            x = x0 + 0.4 + k * 1.3
            toe = bone.cube((x - 0.5, 0.0, z0 - 3.4), (1, 1, 3), -0.05, (0, (k - 1) * -10, 0), (x, 0.5, z0 - 0.8))
            for f in toe.faces:
                with paint(f) as p:
                    pixel_shade(p, GOLDL, tip=GOLDD, grad=(0.0, 1.0), span=1.0, metal=True)
        heel = bone.cube((cx - 1.0, 0.0, z0 + d - 0.2), (2, 2, 2), 0.1)
        plain_gold(heel, GOLDL)
        coin(bone, (cx, 4.6, z0 - 0.7), (80, 0, 0), 2)  # a coin pinned to the shin


# ------------------------------------------------------------------------------------------ wings and tail
def wings(rig):
    wings_on(rig, "bat", "#4a3512", GOLDC, GLOW, 1.1, lift=22)
    z = rig.back + 0.5
    span = 1.1
    for sx in (-1, 1):
        bone = rig.rwing if sx < 0 else rig.lwing
        root = np.array([sx * 2.0, rig.top - 3, z])
        arm_rot = (0, sx * -25, sx * (90 - 22))
        wrist = root + _rot(*arm_rot) @ np.array([0, 8 * span - 0.5, 0])
        # a great jewelled knuckle and a gold claw at each wrist, studs of gold along the arm bone
        knuckle = bone.cube((wrist[0] - 1.2, wrist[1] - 1.2, wrist[2] - 1.2), (2, 2, 2), 0.3)
        gold(knuckle, GOLDC, 40, False)
        jewel(bone, (wrist[0], wrist[1] + 0.2, wrist[2] - 1.6), 1, (RUBY, SAPPHIRE)[(sx + 1) // 2], (0, 0, 45), False)
        claw, _ = beam(bone, tuple(wrist + np.array([0, 0.5, 0])), (sx * 0.2, 1.0, 0.3), 4, 1, 1, 0.1)
        plain_gold(claw, GOLDL)
        for k in (0.3, 0.65):
            at = root + (wrist - root) * k
            st = bone.cube((at[0] - 0.8, at[1] - 0.8, at[2] - 0.8), (2, 2, 2), -0.1)
            gold(st, GOLDL, 41, False, False)
        shoulder = bone.cube((root[0] - 1.2, root[1] - 1.2, root[2] - 1.0), (2, 2, 2), 0.2)
        gold(shoulder, GOLDD, 42, False)


def tail(rig):
    """The spade-tipped tail: scaled gold plates, curling back and up, a jewelled spade at the end."""
    b = rig.body
    start = (0.0, rig.leg_top + 0.8, rig.back + 0.0)
    pt = np.array(start)
    dirs = [((0, -0.3, 1.0), 4, 3, 3), ((0, -0.05, 1.0), 4, 3, 2), ((0, 0.45, 1.0), 4, 2, 2), ((0, 0.9, 0.8), 3, 2, 1)]
    for i, (v, ln, w, d) in enumerate(dirs):
        c, pt = beam(b, tuple(pt), v, ln, w, d, 0.0)
        gold(c, (GOLDD, GOLDC)[i % 2], 50 + i, i < 2)
        ring = b.cube((pt[0] - w / 2, pt[1] - 0.5, pt[2] - d / 2), (w, 1, d), 0.2)
    # the spade
    spade = b.cube((pt[0] - 1.5, pt[1] - 0.2, pt[2] - 1.0), (3, 3, 1), -0.1, (-30, 0, 45), (pt[0], pt[1], pt[2]))
    gold(spade, GOLDC, 54, False)
    with paint(spade.front) as p:
        p.rect(p.w / 2 - 0.3, 0.6, p.w / 2 + 0.3, p.h - 0.6, GOLDD)
    jewel(b, (pt[0], pt[1] + 0.9, pt[2] - 0.6), 1, RUBY, (0, 0, 45), False)


# ------------------------------------------------------------------------------------------ the sceptre
def sceptre(rig):
    """A tall jewelled sceptre: a gold shaft ringed with jewels, a cage of gold prongs round a huge ruby, a gold spike
    below; the ruby, and a drop of molten gold, glow."""
    x = rig.hx
    z = rig.hz - 1.2
    wb = rig.m.bone("sceptre", (x, rig.hy, z), parent="weapon", rotation=(8, 0, 0))
    shaft = wb.cube((x - 0.5, 1.0, z - 0.5), (1, 30, 1), 0.28)
    for f in shaft.faces:
        with paint(f) as p:
            pixel_shade(p, GOLDC, span=1.0, base=1.2, metal=True)
            if f in sides(shaft):
                for k in range(0, int(p.h), 2):  # twisted rope of gold
                    p.line([(0, k), (p.w, k + 1)], GOLDD)
    for y, h, inf, col in ((1.0, 1, 0.55, GOLDL), (7.0, 1, 0.55, GOLDL), (13.0, 3, 0.5, GOLDD), (24.0, 1, 0.6, GOLDL), (29.0, 2, 0.65, GOLDC), (31.4, 1, 0.55, GOLDL)):
        r = wb.cube((x - 0.5, y, z - 0.5), (1, h, 1), inf)
        gold(r, col, int(y), False)
    for k, y in enumerate((9.5, 20.0, 26.5)):  # jewels set in the shaft
        jewel(wb, (x, y, z - 1.0), 1, (EMERALD, SAPPHIRE, AMETHYST)[k], (0, 0, 45), False)
    sp, _ = beam(wb, (x, 1.0, z), (0, -1, 0), 3, 1, 1, 0.1)
    plain_gold(sp, GOLDL)
    # the cage: four gold prongs curving up round a great ruby, a crown of spikes on top
    cy = 36.0
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        dx, dz = math.cos(a), math.sin(a)
        p0 = np.array([x + dx * 0.6, 33.0, z + dz * 0.6])
        c1, e1 = beam(wb, tuple(p0), (dx * 0.8, 1.0, dz * 0.8), 3, 1, 1, 0.05)
        plain_gold(c1, GOLDC, GOLDL)
        c2, e2 = beam(wb, tuple(e1), (dx * 0.25, 1.0, dz * 0.25), 3, 1, 1, 0.0)
        plain_gold(c2, GOLDL)
        c3, e3 = beam(wb, tuple(e2), (-dx * 0.6, 1.0, -dz * 0.6), 2, 1, 1, 0.0)
        plain_gold(c3, GOLDC)
    ruby = wb.cube((x - 1.5, cy - 1.0, z - 1.5), (3, 3, 3), 0.1, (0, 45, 0), (x, cy, z))
    gem(ruby, RUBY)
    core = wb.cube((x - 1.0, cy - 0.5, z - 1.0), (2, 2, 2), 0.0, (45, 0, 45), (x, cy, z))
    molten(core, "#ff6a5a", "#ffd0c0")
    crown_top = wb.cube((x - 1.0, 39.0, z - 1.0), (2, 2, 2), 0.0, (0, 0, 45), (x, 40, z))
    gem(crown_top, DIAMOND)
    for k in range(4):
        a = k * math.pi / 2
        c, _ = beam(wb, (x + math.cos(a) * 0.8, 39.4, z + math.sin(a) * 0.8), (math.cos(a) * 0.5, 1.0, math.sin(a) * 0.5), 2, 1, 1, 0.0)
        plain_gold(c, GOLDL)
    drip(wb, (x, 31.0, z - 0.6), 2, 1, True)


# ------------------------------------------------------------------------------------------ the sack of treasure
def sack(rig):
    """A fat leather sack of treasure in his left hand, tied at the neck and spilling coins and jewels."""
    bone = rig.offhand
    x = rig.ox
    z = rig.arm_l[1].z0 - 0.5
    LEA, LEA_D = "#6b4a2a", "#45301f"

    def leath(c, col=LEA):
        toon(c, col)
        for f in sides(c):
            with paint(f) as p:
                for k in range(1, int(p.h), 2):
                    p.line([(0.3, k + 0.5), (p.w - 0.3, k)], shade(col, 0.75))
        return c
    belly = bone.cube((x - 3.0, 3.5, z - 3.0), (6, 4, 6), 0.3)
    leath(belly)
    for f in (belly.front, belly.right, belly.left):
        with paint(f) as p:
            p.ellipse(p.w / 2 - 1.5, p.h / 2 - 1.0, p.w / 2 + 1.5, p.h / 2 + 1.0, None, GOLDL)  # a patch with a $-like stamp
    mid = bone.cube((x - 2.5, 7.0, z - 2.5), (5, 3, 5), 0.2)
    leath(mid, shade(LEA, 1.08))
    neck = bone.cube((x - 1.5, 9.8, z - 1.5), (3, 2, 3), 0.2)
    leath(neck, LEA_D)
    cord = bone.cube((x - 1.5, 9.6, z - 1.5), (3, 1, 3), 0.45)
    plain_gold(cord, GOLDD)
    hollow(cord)
    for i, (dx, dz) in enumerate(((-0.8, -0.5), (0.7, 0.4), (0.0, -0.8))):  # coins and gems spilling from the mouth
        coin(bone, (x + dx, 11.4 + i * 0.6, z + dz), (0, i * 30, (i - 1) * 25), 2)
    jewel(bone, (x + 1.0, 12.2, z - 0.8), 1, EMERALD, (0, 0, 45), False)
    jewel(bone, (x - 1.2, 12.0, z + 0.6), 1, RUBY, (0, 0, 45), False)
    for i, (dx, dy, dz) in enumerate(((2.8, 5.6, -2.8), (-2.9, 6.5, 2.0), (2.2, 4.0, 3.0))):  # coins spilled at the seams
        coin(bone, (x + dx, dy, z + dz), (80 * (1 if i else -1), 0, 25), 1)
    drip(bone, (x - 1.0, 3.6, z - 2.8), 2, 1, True)


def build():
    rig = Rig("evil_lord_greed", head=(7, 7, 7), torso=(9, 13, 5), arm=(3, 14, 3), leg=(4, 14, 4), gap=0.6, bones=("wings",), arm_drop=2)
    head(rig)
    body(rig)
    arms(rig)
    legs(rig)
    wings(rig)
    tail(rig)
    sceptre(rig)
    sack(rig)
    return rig.m
