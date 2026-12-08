"""v11.12 boss: the Quagoa Warlord, lord of the burrowing mole-men (all art is original).

Built on the quagoa's frame (`monsters.quagoa`) so its animations drive it: identical bones, parents and pivots.
A burly mole-man with thick fur that gleams rainbow-metallic (quagoa eat ore, and their fur takes its colour: copper,
gold, teal, violet and steel flecks catch the light), a long pink snout ringed by a star of feelers, buck teeth and
tiny red eyes; a flanged iron war helm with a gem-set crest and a glowing crystal headlamp; layered blue-steel plate
inlaid with ruby, emerald, sapphire, amethyst and topaz, crystal-studded pauldrons and a crystal cluster growing from
his back; huge ivory digging claws; a belt hung with ore pouches; and a great double-headed mining pick.
"""
from __future__ import annotations

import math
import random

import numpy as np

import companions
from modelkit import Bone, shade, mix
from companions import _rot, paint, toon, toon_metal, toon_leather, pixel_shade, hollow, sides, Hand, grip
from monsters import Rig, fur, chain_on

KEY = "quagoa_warlord"

FUR = "#4a3a2a"
FUR_L = "#6a523a"
SNOUT = "#e89aa8"
IRON = "#586878"
IRON_L = "#9ab4c8"
GOLD = "#d8b050"
RIVET = "#c0d0e0"
RUST = "#5a4030"
DARK = "#0e1014"
BONE = "#efe8d4"
LEATHER = "#4a2e1c"
EYE = "#e0202c"
CLEAR = (0, 0, 0, 0)
GEMS = {"ruby": "#e0283a", "emerald": "#2ee08a", "sapphire": "#3a7aff", "amethyst": "#b040ff", "topaz": "#ffc02a"}
SHEEN = ["#c8703a", "#e0b84a", "#3ab8b0", "#9a60d8", "#5a8ad0", "#58c878"]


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


def _hue(t):
    """A smooth walk round the metallic palette (copper, gold, teal, violet, steel, green)."""
    t = (t % 1.0) * len(SHEEN)
    k = int(t)
    return mix(SHEEN[k % len(SHEEN)], SHEEN[(k + 1) % len(SHEEN)], t - k)


def sheen(c, base=None, seed=0, density=0.22):
    """Ore-eater's fur: thick brown pelt in rows of pointed tufts, each tuft tinted by a slow rainbow of copper, gold,
    teal and violet and caught with a bright metallic glint, so the whole coat shimmers like a beetle's."""
    base = base or FUR
    fur(c, base)
    rnd = random.Random(seed * 17 + int(c.origin[0] * 7 + c.origin[1] * 5 + c.origin[2] * 3))
    for fi, f in enumerate(sides(c) + [c.top]):
        with paint(f) as p:
            y = 0.4
            while y < p.h:
                x = -rnd.uniform(0.0, 0.8)
                while x < p.w:
                    w, l = rnd.uniform(0.7, 1.3), rnd.uniform(0.8, 1.6)
                    t = x * 0.09 + y * 0.07 + seed * 0.31 + fi * 0.05
                    col = mix(shade(base, rnd.uniform(0.72, 1.08)), _hue(t), 0.05 + density * 0.3)
                    xx = x
                    p.poly([(xx, y), (xx + w, y), (xx + w * rnd.uniform(0.3, 0.7), y + l)], col)
                    if rnd.random() < 0.65:
                        p.line([(xx + w * 0.35, y - 0.2), (xx + w * 0.5, y + l * 0.9)], mix(_hue(t + 0.15), "#ffffff", 0.1))
                    x += w * rnd.uniform(0.8, 1.15)
                y += rnd.uniform(1.0, 1.5)
    return c


def gem(c, name, light=1.3):
    """A cut gemstone: a dark setting, the gem's facets in light and shade, a glint."""
    col = GEMS[name]
    toon(c, col, light=light)
    for f in c.faces:
        with paint(f) as p:
            W, H = p.w, p.h
            if W >= 1 and H >= 1:
                p.rect(0, 0, W, H, shade(col, 0.55))
                p.poly([(W / 2, 0.1), (W - 0.1, H / 2), (W / 2, H - 0.1), (0.1, H / 2)], col)
                p.poly([(W / 2, 0.1), (W - 0.1, H / 2), (W / 2, H / 2)], mix(col, "#ffffff", 0.45))
                p.rect(W * 0.3, H * 0.3, W * 0.3 + 0.5, H * 0.3 + 0.5, "#ffffff")
    return c


def iron(c, rivets=True, seed=0, trim=None, color=None):
    """Blue steel plate: a metal ramp, a bright edge, rivets round it, and a few dark scratches."""
    toon_metal(c, color or IRON, trim or GOLD)
    rnd = random.Random(seed * 31 + int(c.origin[0] * 5 + c.origin[1] * 11 + c.origin[2] * 3))
    for f in sides(c):
        with paint(f) as p:
            if rivets and p.w >= 2.5 and p.h >= 2.5:
                n = max(2, int(p.w / 2.2))
                for k in range(n):
                    x = 0.5 + k * (p.w - 1.0) / (n - 1)
                    for y in (0.5, p.h - 0.6):
                        p.rect(x - 0.25, y - 0.25, x + 0.25, y + 0.25, RIVET).rect(x, y, x + 0.25, y + 0.25, DARK)
            for _ in range(max(1, int(p.w * p.h / 8))):
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                p.line([(x, y), (x + rnd.uniform(0.5, 1.2), y + rnd.uniform(-0.4, 0.4))], shade(color or IRON, 0.62))
    return c


def claw(bone, x, y, z, length, rot=(-30, 0, 0), w=1):
    """A great digging claw: two curved ivory segments with a dark rim."""
    parts = [(w, length * 0.55, w, rot), (w, length * 0.45, w, (rot[0] - 35, rot[1], rot[2]))]

    def paint_claw(c, i):
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, BONE, tip=shade(BONE, 0.6), grad=(i * 0.5, i * 0.5 + 0.5), span=1.4)
                if f in sides(c):
                    p.rect(0, 0, p.w * 0.2, p.h, shade(BONE, 0.7))
    chain_on(bone, (x, y, z), parts, paint_claw)


def aim(d):
    d = np.array(d, float)
    d /= np.linalg.norm(d)
    best, br = 9, (0, 0, 0)
    for rx in range(-180, 181, 6):
        for rz in range(-180, 181, 6):
            e = float(np.linalg.norm(_rot(rx, 0, rz) @ np.array([0, -1.0, 0]) - d))
            if e < best:
                best, br = e, (rx, 0, rz)
    return br


def ragged(c, depth=1.5, seed=0):
    rnd = random.Random(seed)
    s = max(1, companions.R // 2)
    for f in sides(c):
        with paint(f) as p:
            W, H = p.img.width, p.img.height
            for x0 in range(0, W, s):
                d = int(rnd.uniform(0, depth) * companions.R)
                for x in range(x0, min(W, x0 + s)):
                    for k in range(d):
                        p.px(x, H - 1 - k, CLEAR)
    return c


# ------------------------------------------------------------------------------------------ head
def head_gear(rig):
    hd, top = rig.head, rig.top
    sk = rig.skull
    sheen(sk, FUR, 1)
    oz = sk.origin[2]
    # the long pink mole snout, its star of feelers, nostrils, buck teeth
    snout = hd.cube((-1.5, top + 0.4, oz - 3.0), (3, 3, 3))
    toon(snout, SNOUT)
    with paint(snout.front) as p:
        p.rect(0.3, 0.3, p.w - 0.3, 1.2, shade(SNOUT, 0.8))
        p.rect(0.6, 0.55, 1.1, 1.05, DARK).rect(p.w - 1.1, 0.55, p.w - 0.6, 1.05, DARK)
        p.rect(0, 2.0, p.w, p.h, shade(SNOUT, 0.7))
    for k in range(8):  # the star-nose: fleshy feelers round the tip
        a = k * math.pi / 4
        c = hd.cube((math.cos(a) * 1.4 - 0.5, top + 1.9 + math.sin(a) * 1.4, oz - 3.7), (1, 1, 1), -0.1)
        toon(c, shade(SNOUT, 1.1 if k % 2 else 0.9), light=1.2)
    nose = hd.cube((-0.5, top + 1.4, oz - 3.7), (1, 1, 1), 0.0)
    toon(nose, shade(SNOUT, 0.75))
    for sx in (-1, 1):
        tooth = hd.cube((sx * 0.5 - 0.5, top - 0.9, oz - 2.6), (1, 2, 1), -0.05)
        toon(tooth, "#f4efe0")
        with paint(tooth.front) as p:
            p.rect(0, p.h - 0.5, p.w, p.h, shade("#f4efe0", 0.8))
    jaw = hd.cube((-1.5, top - 0.2, oz - 2.0), (3, 1, 3))
    sheen(jaw, shade(FUR, 0.85), 2, 0.1)
    # small red eyes deep under a heavy brow, and tiny round ears
    with paint(sk.front) as p:
        cx = p.w / 2
        for sx in (-1, 1):
            x = cx + sx * 2.1
            p.rect(x - 0.6, 2.3, x + 0.6, 3.3, DARK)
            p.rect(x - 0.4, 2.45, x + 0.4, 3.15, "#7a0c14")
            p.rect(x - 0.3, 2.55, x + 0.3, 3.0, EYE)
            p.rect(x - 0.3, 2.55, x, 2.75, "#ff9a90")
        p.rect(0, 1.4, p.w, 2.2, shade(FUR, 0.65))
    for sx in (-1, 1):
        ear = hd.cube((sx * 3.8 - 0.5, top + 2.5, oz + 2.0), (1, 2, 1), 0.2)
        sheen(ear, shade(FUR, 0.85), 3 + sx, 0.1)
    # a great ruff of fur under the head
    ruff = hd.cube((-4, top - 1.6, oz + 0.5), (8, 2, 6), 0.35)
    sheen(ruff, FUR_L, 4, 0.3)
    ragged(ruff, 0.8, 4)
    # the war helm: an iron dome with a brow band, cheek plates, a nasal bar, a crest and a crystal headlamp
    dome = hd.cube((-3.5, top + 5.2, oz), (7, 2, 7), 0.55)
    iron(dome, seed=1)
    cap = hd.cube((-2.5, top + 7.4, oz + 1.0), (5, 1, 5), 0.3)
    iron(cap, rivets=False, seed=2)
    band = hd.cube((-3.5, top + 4.6, oz - 0.2), (7, 1, 7), 0.65)
    iron(band, seed=3)
    with paint(band.front) as p:
        p.rect(0, 0, p.w, 0.3, IRON_L).rect(0, p.h - 0.3, p.w, p.h, shade(IRON, 0.6))
    nasal = hd.cube((-0.5, top + 2.9, oz - 0.9), (1, 2, 1), 0.1)
    iron(nasal, rivets=False, seed=4)
    for sx in (-1, 1):
        ck = hd.cube((sx * 3.5 - (1 if sx < 0 else 0), top + 1.2, oz + 0.4), (1, 3, 5), 0.3)
        iron(ck, seed=5 + sx)
        fl = hd.cube((sx * 4.4 - 0.5, top + 5.6, oz + 0.8), (1, 2, 3), 0.1, (0, 0, sx * -18), (sx * 4.0, top + 5.6, oz + 2))
        iron(fl, rivets=False, seed=8 + sx)
        gm = hd.cube((sx * 4.1 - 0.5, top + 3.4, oz + 2.0), (1, 1, 1), 0.1)
        gem(gm, "sapphire" if sx < 0 else "emerald")
    rail = hd.cube((-0.5, top + 7.6, oz - 0.2), (1, 1, 6), 0.3)
    iron(rail, rivets=False, seed=10)
    for k, nm in enumerate(("ruby", "topaz", "emerald", "sapphire", "amethyst")):  # the crest of gems along the rail
        spike(hd, (0, top + 8.6, oz + 0.8 + k * 1.1), 2 + (k % 2) * 2, (0, 0, 0), 1, shade(GEMS[nm], 0.6), GEMS[nm])
    lamp = hd.cube((-1.5, top + 5.4, oz - 1.2), (3, 3, 1), 0.1)
    iron(lamp, rivets=False, seed=11)
    lg = hd.cube((-1, top + 5.8, oz - 1.9), (2, 2, 1), -0.05)
    gem(lg, "topaz", 1.6)


# ------------------------------------------------------------------------------------------ torso
def torso_gear(rig):
    body, top, lt = rig.body, rig.top, rig.leg_top
    sheen(rig.torso, FUR, 5)
    with paint(rig.torso.front) as p:
        p.rect(2, 1.5, p.w - 2, p.h - 2, shade(FUR_L, 1.1))
    # a hunched shoulder-ruff of fur, shining
    ruff = body.cube((-6, top - 2.4, -3.8), (12, 3, 7.6), 0.3)
    sheen(ruff, FUR_L, 6, 0.5)
    ragged(ruff, 0.7, 6)
    # a layered breastplate: cuirass, riveted lames below it, a great gem at the heart
    cu = body.cube((-4.5, top - 8, -3.0), (9, 8, 6), 0.4)
    iron(cu, seed=12)
    with paint(cu.front) as p:
        p.rect(p.w / 2 - 0.2, 0.5, p.w / 2 + 0.2, p.h, shade(IRON, 0.6))
        p.rect(0, 0, p.w, 0.5, IRON_L)
    for sx in (-1, 1):  # plates over the chest, gem-set
        pl = body.cube((sx * 2.3 - 1.5, top - 7, -3.9), (3, 4, 1), 0.1, (0, 0, 0))
        iron(pl, rivets=False, seed=20 + sx, trim=IRON_L)
        g = body.cube((sx * 2.3 - 0.5, top - 5.6, -4.5), (1, 1, 1), 0.2)
        gem(g, "sapphire" if sx < 0 else "emerald")
    heart = body.cube((-1.5, top - 7.8, -4.4), (3, 3, 1), 0.2)
    gem(heart, "ruby", 1.6)
    for sx in (-1, 1):
        spike(body, (sx * 1.8, top - 6.0, -4.2), 2, (-70, 0, sx * -30), 1, shade(GEMS["amethyst"], 0.6), GEMS["amethyst"])
    gor = body.cube((-3.5, top - 0.8, -2.2), (7, 2, 5), 0.5)
    iron(gor, seed=30)
    # the belt, a big gem buckle, and a ragged hide loincloth hung with ore pouches
    belt = body.cube((-4.5, lt, -3.0), (9, 2, 6), 0.6)
    toon_leather(belt, LEATHER)
    hollow(belt)
    with paint(belt.front) as p:
        for x in (0.4, 2.0, p.w - 3.0, p.w - 1.4):
            p.rect(x, 0.3, x + 1.0, p.h - 0.3, IRON).rect(x + 0.4, 0.8, x + 0.65, 1.1, RIVET)
    bk = body.cube((-1.5, lt - 0.6, -3.9), (3, 3, 1), 0.15)
    iron(bk, rivets=False, seed=31)
    bg = body.cube((-0.5, lt + 0.1, -4.5), (1, 1, 1), 0.3)
    gem(bg, "topaz", 1.5)
    lc = body.cube((-2.5, lt - 8, -3.2), (5, 8, 1), 0.0, (-5, 0, 0), (0, lt, -2.7))
    toon_leather(lc, shade(LEATHER, 0.9))
    with paint(lc.front) as p:
        p.rect(0, 0, p.w, 0.6, IRON)
        for k in range(3):
            p.rect(1 + k * 1.3, 1.5, 1.4 + k * 1.3, 6.5, shade(LEATHER, 1.35))
        p.rect(p.w / 2 - 0.5, 6.0, p.w / 2 + 0.5, 7.0, mix(IRON_L, "#ffffff", 0.2))
    ragged(lc, 1.0, 8)
    for sx, nm in ((-1, "emerald"), (1, "ruby")):  # ore pouches on the hips
        x0 = sx * 5.2
        pc = body.cube((x0 - 1.5, lt - 4, -1.5), (3, 4, 3), 0.1, (0, 0, sx * 6), (x0, lt, 0))
        toon_leather(pc, LEATHER)
        with paint(pc.front) as p:
            p.rect(0, 0, p.w, 1, shade(LEATHER, 0.7))
            p.rect(p.w / 2 - 0.3, 0.5, p.w / 2 + 0.3, 1.5, mix(IRON_L, "#ffffff", 0.2))
        spike(body, (x0, lt - 1.0, 0), 2, (0, 0, sx * -10), 1, shade(GEMS[nm], 0.6), GEMS[nm])
    # tassets of plate over the hips
    for sx in (-1, 1):
        ts = body.cube((sx * 4.4 - 1.5, lt - 5, -2.4), (3, 5, 1), 0.0, (-6, 0, sx * 10), (sx * 4.4, lt, -2))
        iron(ts, seed=40 + sx)
    # the back: a rack of ore-crystals growing from a plate, the quagoa's hoard worn like a mountain
    bp = body.cube((-3.5, top - 11, 2.6), (7, 9, 1), 0.2)
    iron(bp, seed=50)
    pelt = body.cube((-4.5, lt - 3, 3.4), (9, 14, 1), 0.0, (6, 0, 0), (0, top - 1, 3.4))
    sheen(pelt, FUR_L, 7, 0.4)
    ragged(pelt, 2.0, 7)
    cl = [(-2.8, top - 6, 4.6, 7, 10, "ruby", 2), (0, top - 4, 4.8, 9, 0, "amethyst", 3), (2.8, top - 6.5, 4.6, 7, -10, "emerald", 2),
          (-1.4, top - 9, 4.6, 6, 28, "sapphire", 2), (1.5, top - 9.4, 4.6, 6, -28, "topaz", 2), (-4.0, top - 8, 4.2, 5, 50, "topaz", 1), (4.0, top - 8.4, 4.2, 5, -50, "ruby", 1)]
    for x, y, z, ln, tilt, nm, w in cl:
        spike(body, (x, y, z), ln, (-35, 0, -tilt), w, shade(GEMS[nm], 0.55), GEMS[nm])


# ------------------------------------------------------------------------------------------ limbs
def arm_gear(rig):
    for i, limb in enumerate(rig.arm_l):
        sx = -1 if i == 0 else 1
        b = limb.bone
        sheen(rig.arms_c[i], FUR, 10 + i)
        cx = limb.x0 + limb.w / 2
        # layered pauldron, crystal-studded
        pd = b.cube((cx - 3.0, limb.y1 - 3.2, -3.0), (6, 4, 6), 0.1)
        iron(pd, seed=60 + i)
        with paint(pd.top) as p:
            p.rect(0.5, p.h / 2 - 0.25, p.w - 0.5, p.h / 2 + 0.25, IRON_L)
        for k, (z, nm) in enumerate(((-1.6, "ruby" if i == 0 else "sapphire"), (0.2, "amethyst"), (1.8, "emerald"))):
            spike(b, (cx + sx * 1.0, limb.y1 + 0.8, z), 3 if k == 1 else 2, (z * 8, 0, sx * -24), 1, shade(GEMS[nm], 0.55), GEMS[nm])
        gp = b.cube((cx + sx * 3.0 - 0.5, limb.y1 - 2.7, -0.5), (1, 1, 1), 0.2)
        gem(gp, "topaz")
        # a fur cuff, a gem-set vambrace, the big digging hand
        wr = b.cube((limb.x0, limb.y1 - 9, limb.z0), (4, 3, 4), 0.35)
        sheen(wr, FUR_L, 12 + i, 0.5)
        ragged(wr, 0.6, 12 + i)
        hollow(wr)
        vb = b.cube((limb.x0, limb.y0 + 1.0, limb.z0), (4, 3, 4), 0.4)
        iron(vb, seed=64 + i)
        hollow(vb)
        g2 = b.cube((limb.x0 + 1.5, limb.y0 + 2.2, limb.z0 - 0.9), (1, 1, 1), 0.2)
        gem(g2, "emerald" if i == 0 else "ruby")
        for k in range(3):
            spike(b, (limb.x0 + 0.5 + k * 1.5, limb.y0 + 4.5, limb.z0 - 0.5), 1, (-90, 0, 0), 1, IRON, IRON_L)
        hand = b.cube((limb.x0 - 0.5, limb.y0 - 2.0, limb.z0 - 0.5), (5, 3, 5), 0.2)
        sheen(hand, shade(FUR, 0.9), 14 + i, 0.3)
        # three great claws
        for k in range(3):
            claw(b, limb.x0 + 0.5 + k * 1.5, limb.y0 - 1.5, limb.z0 - 0.8, 5)


def leg_gear(rig):
    for i, limb in enumerate(rig.leg_l):
        b = limb.bone
        sheen(rig.legs_c[i], FUR, 20 + i)
        th = b.cube((limb.x0, 8.4, limb.z0), (4, 5, 4), 0.5)
        sheen(th, FUR_L, 22 + i, 0.4)
        ragged(th, 0.7, 22 + i)
        hollow(th)
        gr = b.cube((limb.x0 + 0.3, 2.2, limb.z0 - 0.7), (3, 6, 1), 0.1)
        iron(gr, seed=70 + i)
        kn = b.cube((limb.x0 + 0.5, 7.6, limb.z0 - 1.3), (3, 3, 1), 0.2)
        iron(kn, rivets=False, seed=72 + i)
        kg = b.cube((limb.x0 + 1.5, 8.6, limb.z0 - 2.0), (1, 1, 1), 0.2)
        gem(kg, "ruby" if i == 0 else "sapphire")
        spike(b, (limb.x0 + 2, 6.6, limb.z0 - 1.6), 2, (-80, 0, 0), 1, IRON, IRON_L)
        cuff = b.cube((limb.x0, 2.0, limb.z0), (4, 2, 4), 0.55)
        sheen(cuff, FUR_L, 24 + i, 0.4)
        hollow(cuff)
        ragged(cuff, 0.5, 24 + i)
        foot = b.cube((limb.x0 - 0.5, 0, limb.z0 - 1.5), (5, 2, 6), 0.1)
        sheen(foot, shade(FUR, 0.85), 26 + i, 0.2)
        for k in range(3):  # digging claws on the feet
            claw(b, limb.x0 + 0.2 + k * 1.7, 1.2, limb.z0 - 1.9, 3, (-70, 0, 0))


def pick_arm(bone, start, sgn, tipc):
    """One arm of the pick's head: a steel bar curving out and forward to a point, a seam of gem-light down it."""
    dirs = [(0, sgn * 1.0, -0.1), (0, sgn * 0.85, -0.5), (0, sgn * 0.5, -0.85), (0, sgn * 0.15, -1.0)]
    lens = [3, 3, 3, 3]
    wid = [3, 3, 2, 1]
    pt = np.array(start, float)
    total = sum(lens)
    done = 0
    for i, (d, ln, w) in enumerate(zip(dirs, lens, wid)):
        rot = aim(d)
        c = bone.cube((pt[0] - w / 2, pt[1] - ln, pt[2] - w / 2), (w, ln, w), 0.12 if i < 3 else 0.0, rot, tuple(pt))
        g0, g1 = done / total, (done + ln) / total
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, IRON, tip=mix(IRON_L, "#ffffff", 0.3), grad=(g0, g1), span=1.4, metal=True)
                if f in sides(c) and i < 3:
                    p.rect(p.w / 2 - 0.25, 0.2, p.w / 2 + 0.25, p.h - 0.2, tipc)
                    p.rect(p.w / 2 - 0.1, 0.2, p.w / 2 + 0.1, p.h - 0.2, mix(tipc, "#ffffff", 0.6))
        done += ln
        pt = pt + _rot(*rot) @ np.array([0, -ln + 0.3, 0])


def mining_pick(rig):
    """The great mining pick: a long iron-bound haft, a hammered iron head with two curved points and gem inlays."""
    h = Hand(rig, rig.weapon, rig.hx - 0.5)
    x = h.x
    yc = 13 + h.dy  # the haft's centre line, in model units
    haft = h.cube((x - 0.5, 12, -27), (2, 2, 31))
    for f in haft.faces:
        with paint(f) as p:
            pixel_shade(p, "#5a3a22", span=1.6)
            k = 0.5
            while k < p.w:
                p.rect(k, 0, k + 0.25, p.h, "#3a2412")
                k += 2.0
    for z0, z1 in ((-10, -3), (-23, -18)):
        g = h.cube((x - 0.5, 12, z0), (2, 2, z1 - z0), inflate=0.2)
        grip(g, "#2a1a10", "#8a5a32")
    for z in (-11, -17, -24.5):
        rg = h.cube((x - 0.5, 12, z), (2, 2, 1), inflate=0.35)
        iron(rg, rivets=False, seed=int(z))
    cap = h.cube((x - 1, 11.5, 3), (3, 3, 2), inflate=0.1)
    iron(cap, seed=3)
    spike(h.bone, (x + 0.5, yc, 5.0 + h.dz), 4, (90, 0, 0), 1, shade(GEMS["amethyst"], 0.6), GEMS["amethyst"])
    blk = h.cube((x - 1.5, 10.6, -29), (4, 5, 5), inflate=0.15)
    iron(blk, seed=1)
    with paint(blk.front) as p:
        p.rect(0, 0, p.w, 0.4, IRON_L)
    for sx, nm in ((-1, "ruby"), (1, "emerald")):
        g = h.cube((x + 0.5 + sx * 2.0 - 0.5, 12.2, -27.5), (1, 2, 2), inflate=0.1)
        gem(g, nm, 1.5)
    top_c = (x + 0.5, yc + 2.0, -28.2 + h.dz)
    bot_c = (x + 0.5, yc - 2.0, -28.2 + h.dz)
    pick_arm(h.bone, top_c, 1, GEMS["topaz"])
    pick_arm(h.bone, bot_c, -1, GEMS["topaz"])
    # nuggets of ore wedged in the head, and a hanging ore-charm on a chain
    for k, nm in enumerate(("sapphire", "amethyst")):
        n = h.cube((x - 0.5, 12.4 + (k * 2 - 1) * 0.1, -30.4 + k * 0.0), (2, 1, 1), inflate=0.1)
        gem(n, nm, 1.4)
    ch = h.cube((x, 9.6, -13.6), (1, 2, 1))
    toon_metal(ch, IRON_L)
    nug = h.cube((x - 0.5, 7.4, -14.1), (2, 2, 2), rotation=(0, 20, 0), pivot=(x + 0.5, 8.4, -13.1))
    gem(nug, "ruby", 1.4)


def build():
    old = Bone.cube
    Bone.cube = _fit(old)
    try:
        return _build()
    finally:
        Bone.cube = old


def _build():
    # The quagoa's frame exactly (monsters.quagoa): same proportions, bones, parents and pivots.
    rig = Rig(KEY, head=(7, 6, 7), torso=(9, 13, 6), arm=(4, 13, 4), leg=(4, 14, 4), gap=0.5, arm_drop=2, head_fwd=0.5)
    head_gear(rig)
    torso_gear(rig)
    arm_gear(rig)
    leg_gear(rig)
    mining_pick(rig)
    return rig.m
