"""The Rune Golem of the Dwarven Royal Forge (all art is original).

Built on the golem's frame exactly (`monsters.golem` with legs 13: the same bones, parents and pivots, so the golem's
animations and the boss moves drive it). A dwarf-crafted war machine of bronze and steel: overlapping riveted plates
with panel borders, engraved and verdigris-streaked, blue lightning runes burning in every plate; a furnace in the
chest with an iron door whose grate glows white-hot orange; a helm with a gilded brow, a gem, a furnace-grille mouth,
cheek plates, winged side fins and a forged steel beard; layered pauldrons crowned with tesla rods and blue orbs;
exhaust stacks, pipes and a great cog on its back; a belt with tassets; pistoned greaves over steel sabatons; an
anvil for a left fist and, in the right, a giant rune hammer. Eyes, furnace, runes, orbs and vents glow.
Painting is done in model units wherever it can be, so it holds at any of the art styles' resolutions.
"""
from __future__ import annotations

import math
import random

import companions
from modelkit import shade, mix
from companions import paint, toon, toon_metal, toon_leather, pixel_shade, hollow, sides, Hand, grip
from monsters import Rig, fur, glow_eyes, chain_on

KEY = "rune_golem"

BRONZE = "#8a6a40"
BRONZE_D = shade(BRONZE, 0.62)
BRONZE_L = "#c0955a"
STEEL = "#6e7686"
STEEL_D = shade(STEEL, 0.6)
IRON = "#34363e"
IRON_L = "#5c6070"
PATINA = "#4a8a78"
RUNE = "#4ac8ff"
RUNE_D = shade(RUNE, 0.42)
RUNE_W = "#e0f8ff"
FIRE = "#ff7a1a"
FIRE_D = "#8a2c0a"
FIRE_L = "#ffe08a"
RIVET = "#d8c8a0"
RUST = "#6a3a22"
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
def bolt(p, x, y, w, h, seed=0, color=None):
    """A lightning rune: a jagged bolt with a dark halo and a white-hot heart."""
    color = color or RUNE
    rnd = random.Random(seed)
    n = max(3, int(h / 0.8))
    cx = x + w / 2
    pts = [(cx + ((w / 2) if k % 2 else -(w / 2)) * rnd.uniform(0.5, 1.0), y + h * k / n) for k in range(n + 1)]
    core = max(1, _r() // 2)
    p.line(pts, RUNE_D, core + 2)
    p.line(pts, color, core)
    p.line([(px, py + 0.1) for px, py in pts[1:-1]], RUNE_W, 1)


def armour(c, metal=None, seed=0, bolts=0, emboss=True, patina=True, rivets=True):
    """Riveted plate: a ramp of the metal, verdigris streaks, a sunk border with a gilt line, corner rivets,
    lightning runes burning blue in it."""
    metal = metal or BRONZE
    rnd = random.Random(seed * 17 + int(c.origin[0] * 5 + c.origin[1] * 3 + c.origin[2]))
    plate(c, metal, rivets=False, streak=PATINA if (patina and metal == BRONZE) else None, seed=seed)
    for f in sides(c):
        with paint(f) as p:
            if emboss and p.w >= 3.5 and p.h >= 3:
                edge = BRONZE_D if metal == BRONZE else STEEL_D
                p.rect(0.5, 0.5, p.w - 0.5, 0.75, edge).rect(0.5, p.h - 0.75, p.w - 0.5, p.h - 0.5, edge)
                p.rect(0.5, 0.5, 0.75, p.h - 0.5, edge).rect(p.w - 0.75, 0.5, p.w - 0.5, p.h - 0.5, edge)
                p.rect(0.75, 0.75, p.w - 0.75, 1.0, BRONZE_L if metal != BRONZE else shade(BRONZE_L, 1.1))
                if rivets:
                    for x, y in ((0.9, 1.3), (p.w - 1.2, 1.3), (0.9, p.h - 1.5), (p.w - 1.2, p.h - 1.5)):
                        p.rect(x, y, x + 0.3, y + 0.3, RIVET)
            elif rivets and p.w >= 2.5 and p.h >= 2:
                for x in (0.5, p.w - 0.8):
                    p.rect(x, p.h / 2 - 0.15, x + 0.3, p.h / 2 + 0.15, RIVET)
            if bolts and f in (c.front, c.back) and p.w >= 3 and p.h >= 3:
                for k in range(bolts):
                    bw = min(1.6, p.w * 0.3)
                    bx = p.w / 2 - bw / 2 + (k - (bolts - 1) / 2) * (bw + 1.4)
                    bolt(p, bx, 1.1, bw, p.h - 2.2, seed * 7 + k + int(rnd.random() * 3))
    return c


def cog(c, base=None, core=True):
    """A gear on the front and back of a thin box: a toothed ring round a blue-lit hub."""
    base = base or BRONZE
    toon_metal(c, base)
    for f in (c.front, c.back):
        with paint(f) as p:
            p.clear()
            W, H = p.w, p.h
            cx, cy = W / 2, H / 2
            rr = min(W, H) / 2
            for k in range(8):  # teeth
                a = math.radians(k * 45)
                tx, ty = cx + math.cos(a) * (rr - 0.5), cy + math.sin(a) * (rr - 0.5)
                p.rect(tx - 0.75, ty - 0.75, tx + 0.75, ty + 0.75, shade(base, 0.7))
                p.rect(tx - 0.5, ty - 0.5, tx + 0.5, ty + 0.5, shade(base, 1.2))
            p.ellipse(cx - rr + 0.8, cy - rr + 0.8, cx + rr - 0.8, cy + rr - 0.8, shade(base, 0.6))
            p.ellipse(cx - rr + 1.2, cy - rr + 1.2, cx + rr - 1.2, cy + rr - 1.2, base)
            p.ellipse(cx - rr * 0.55, cy - rr * 0.55, cx + rr * 0.55, cy + rr * 0.55, shade(base, 0.55))
            for k in range(4):  # spokes
                a = math.radians(k * 90 + 45)
                p.line([(cx, cy), (cx + math.cos(a) * (rr - 1.2), cy + math.sin(a) * (rr - 1.2))], shade(base, 0.62), 2)
            if core:
                p.ellipse(cx - rr * 0.4, cy - rr * 0.4, cx + rr * 0.4, cy + rr * 0.4, RUNE_D)
                p.ellipse(cx - rr * 0.28, cy - rr * 0.28, cx + rr * 0.28, cy + rr * 0.28, RUNE)
                p.ellipse(cx - rr * 0.14, cy - rr * 0.14, cx + rr * 0.14, cy + rr * 0.14, RUNE_W)
    return c


def glow_top(c, color=FIRE, hot=FIRE_L):
    with paint(c.top) as p:
        p.fill(FIRE_D)
        p.rect(0.4, 0.4, p.w - 0.4, p.h - 0.4, color)
        p.rect(0.9, 0.9, p.w - 0.9, p.h - 0.9, hot)


def orb(c, color=RUNE, hot=RUNE_W):
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, hot, tip=color, grad=(0.0, 1.0), span=1.0, base=0.2, edge=0.3)


def rod(c, color=IRON_L):
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, color, span=1.2, metal=True)
            if f in sides(c):
                for y in (0.5, p.h - 0.9):
                    p.rect(0, y, p.w, y + 0.4, BRONZE)


# ------------------------------------------------------------------------------------------ the head
def head(rig):
    hd, sk = rig.head, rig.skull
    top = rig.top
    T = top + 4.5  # the skull's top
    armour(sk, STEEL, 3, 0, emboss=False, patina=False, rivets=False)
    with paint(sk.front) as p:
        cx = p.w / 2
        for sx in (-1, 1):  # eye slits, white-blue
            x = cx + sx * 1.5
            p.rect(x - 1.0, 2.7, x + 1.0, 3.4, DARK)
            p.rect(x - 0.75, 2.75, x + 0.75, 3.35, RUNE_D)
            p.rect(x - 0.55, 2.85, x + 0.55, 3.25, RUNE)
            p.rect(x - 0.3, 2.95, x + 0.3, 3.1, RUNE_W)
        p.rect(0, 3.6, p.w, p.h, shade(STEEL, 0.8))
    dome = hd.cube((-3.5, T - 1.6, -4.5), (7, 2, 7), 0.25)
    armour(dome, BRONZE, 1)
    brow = hd.cube((-3.5, T - 2.0, -5.0), (7, 1, 2), 0.2)
    toon_metal(brow, BRONZE_L, trim=BRONZE_D)
    with paint(brow.front) as p:
        for k in range(1, 7):
            p.rect(k - 0.1, 0.2, k + 0.1, p.h - 0.2, BRONZE_D)
    gem = hd.cube((-0.5, T - 1.4, -5.2), (1, 1, 1), 0.1)
    orb(gem)
    grille = hd.cube((-2.0, T - 5.4, -5.0), (4, 2, 1), 0.1)  # a furnace's grille for a mouth, its fire behind
    toon_metal(grille, IRON)
    with paint(grille.front) as p:
        p.rect(0.2, 0.2, p.w - 0.2, p.h - 0.2, FIRE_D)
        for k in range(1, 4):
            p.rect(k - 0.3, 0.2, k - 0.05, p.h - 0.2, FIRE)
        for k in range(5):
            p.rect(k * 0.9 + 0.2, 0.2, k * 0.9 + 0.55, p.h - 0.2, IRON)
        p.rect(0.2, p.h / 2 - 0.15, p.w - 0.2, p.h / 2 + 0.15, IRON)
    for sx in (-1, 1):  # cheek plates and winged side fins
        ch = hd.cube((sx * 3.0 - 0.5 + (0.5 if sx > 0 else -0.5) + 0.0, T - 5.2, -3.5), (1, 4, 3), 0.15)
        armour(ch, BRONZE, 5 + sx, 0)
        fin = hd.cube((sx * 3.8 - 0.5, T - 2.0, -2.0), (1, 4, 4), 0.05, (0, 0, sx * -28), (sx * 3.8, T - 1.0, 0))
        armour(fin, STEEL, 7 + sx, 0, patina=False)
        with paint(fin.left if sx > 0 else fin.right) as p:
            p.rect(0.4, 0.4, p.w - 0.4, 0.7, RUNE)
            bolt(p, p.w / 2 - 0.7, 1.2, 1.4, p.h - 1.8, 11)
    crest = hd.cube((-0.5, T + 0.2, -3.5), (1, 2, 7), 0.1)
    armour(crest, BRONZE_L, 9, 0, emboss=False, patina=False, rivets=False)
    for k in range(3):
        sp = hd.cube((-0.5, T + 2.1, -3.0 + k * 2.4), (1, 1, 1), 0.0)
        toon_metal(sp, BRONZE_L)
    # a long forged beard: braided steel rods hung with bronze rings and blue rune beads
    for k, (bx, ln, rz) in enumerate(((-2.5, 4, 6), (-1.0, 6, 2), (0.5, 6, -2), (2.0, 5, -6), (-0.0, 3, 0))):
        rd = hd.cube((bx - 0.5, T - 5.4 - ln, -5.6 - (0.3 if k == 4 else 0)), (1, ln, 1), 0.0, (-4, 0, rz), (bx, T - 5.4, -5.1))
        for f in rd.faces:
            with paint(f) as p:
                pixel_shade(p, STEEL, span=1.2, metal=True)
                y = 0.6
                while y < p.h:
                    p.rect(0, y, p.w, y + 0.3, BRONZE)
                    y += 1.6
                p.rect(p.w / 2 - 0.25, p.h - 0.6, p.w / 2 + 0.25, p.h, RUNE)


# ------------------------------------------------------------------------------------------ the body
def torso(rig):
    body, top, lt = rig.body, rig.top, rig.leg_top
    armour(rig.torso, BRONZE, 1, 0, emboss=False)
    with paint(rig.torso.front) as p:  # panel seams down the belly and chest
        for x in (3.0, 6.0, 8.0, 11.0):
            p.rect(x, 0, x + 0.25, p.h, shade(BRONZE, 0.55))
    # the furnace: an iron housing with a riveted door, its grate burning
    house = body.cube((-4.0, lt + 2.0, -6.0), (8, 7, 2), 0.1)
    armour(house, IRON, 2, 0, emboss=False, patina=False)
    with paint(house.front) as p:
        for x, y in ((0.5, 0.5), (p.w - 0.8, 0.5), (0.5, p.h - 0.8), (p.w - 0.8, p.h - 0.8)):
            p.rect(x, y, x + 0.3, y + 0.3, RIVET)
    door = body.cube((-3.0, lt + 3.0, -6.4), (6, 5, 1), 0.0)
    toon_metal(door, IRON)
    with paint(door.front) as p:
        p.rect(0.3, 0.3, p.w - 0.3, p.h - 0.3, FIRE_D)
        p.rect(0.6, 0.6, p.w - 0.6, p.h - 0.6, FIRE)
        p.rect(1.2, 1.0, p.w - 1.2, p.h - 1.0, FIRE_L)
        p.rect(1.8, 1.5, p.w - 1.8, p.h - 1.5, "#fffbe0")
        for k in range(1, 4):  # the grate across it
            p.rect(k * p.w / 4 - 0.2, 0.3, k * p.w / 4 + 0.2, p.h - 0.3, IRON)
        p.rect(0.3, p.h / 2 - 0.2, p.w - 0.3, p.h / 2 + 0.2, IRON)
    arch = body.cube((-3.5, lt + 8.5, -6.2), (7, 1, 1), 0.1)  # a blue rune lintel over the door
    toon_metal(arch, IRON)
    with paint(arch.front) as p:
        for k in range(3):
            bolt(p, 0.6 + k * 2.3, 0.1, 0.9, p.h - 0.2, 20 + k)
    for sx in (-1, 1):  # glowing vents flanking it
        vt = body.cube((sx * 5.5 - 0.5, lt + 3.0, -5.0), (1, 4, 1), 0.0)
        toon_metal(vt, IRON)
        with paint(vt.front) as p:
            for k in range(3):
                p.rect(0.1, 0.4 + k * 1.2, p.w - 0.1, 0.9 + k * 1.2, FIRE)
    # the breastplates: steel plates over the chest, a blue bolt on each, a bronze collar
    for sx in (-1, 1):
        pec = body.cube((sx * 3.5 - 3.0, top - 5.0, -5.0), (6, 5, 1), 0.0)
        armour(pec, STEEL, 3 + sx, 1, patina=False)
        low = body.cube((sx * 5.0 - 2.0, lt - 0.5, -4.8), (4, 3, 1), 0.0)  # lames over the hips
        armour(low, BRONZE, 5 + sx, 0)
    yoke = body.cube((-5.0, top - 1.8, -3.5), (10, 2, 7), 0.5)
    armour(yoke, BRONZE, 7, 0)
    hollow(yoke)
    for k, x in enumerate((-4.0, -2.0, 0.0, 2.0, 4.0)):  # a row of studs round the collar
        st = body.cube((x - 0.5, top - 0.2, -4.3), (1, 1, 1), 0.0)
        toon_metal(st, BRONZE_L)
    belt = body.cube((-7, lt, -4), (14, 2, 8), 0.6)
    armour(belt, IRON, 8, 0, emboss=False, patina=False)
    hollow(belt)
    with paint(belt.front) as p:
        for x in (0.5, 3.0, 5.5, 8.0, 10.5):
            p.rect(x, 0.3, x + 1.2, p.h - 0.3, BRONZE).rect(x + 0.4, 0.8, x + 0.8, 1.2, RIVET)
    buckle = body.cube((-2.0, lt - 0.8, -5.2), (4, 4, 1), 0.0)
    cog(buckle, BRONZE_L)
    for k, x in enumerate((-6.0, -3.5, 3.5)):  # tassets of overlapping plates
        ts = body.cube((x - 0.0, lt - 5.5, -4.8), (3, 5, 1), 0.0, (-5, 0, 0), (x + 1.5, lt, -4.3))
        armour(ts, STEEL if k % 2 else BRONZE, 10 + k, 0, patina=False)
    for sx in (-1, 1):
        sd = body.cube((sx * 7.5 - 0.5, lt - 5.0, -2.5), (1, 5, 5), 0.0, (0, 0, sx * 8), (sx * 7.5, lt, 0))
        armour(sd, STEEL, 14 + sx, 0, patina=False)
    # the back: a plate, a great cog, pipes and two exhaust stacks breathing fire
    bp = body.cube((-6.0, lt + 1.0, 4.0), (12, 10, 1), 0.0)
    armour(bp, BRONZE, 20, 0)
    cg = body.cube((-4.0, lt + 2.5, 5.0), (8, 8, 1), 0.0)
    cog(cg, BRONZE_L)
    cg2 = body.cube((3.0, lt + 8.5, 5.0), (4, 4, 1), 0.0)
    cog(cg2, STEEL, core=False)
    for sx in (-1, 1):
        st = body.cube((sx * 4.0 - 1.5, top - 1.0, 4.0), (3, 6, 3), 0.0)
        armour(st, IRON, 21 + sx, 0, patina=False, emboss=False)
        rim = body.cube((sx * 4.0 - 2.0, top + 4.8, 3.5), (4, 1, 4), 0.1)
        toon_metal(rim, BRONZE)
        glow_top(rim)
        pp = body.cube((sx * 4.0 - 0.5, lt + 3.0, 5.6), (1, 9, 1), 0.1)
        rod(pp, BRONZE)
        for y in (lt + 6.0, lt + 10.0):
            jt = body.cube((sx * 4.0 - 1.0, y, 5.4), (2, 1, 2), 0.1)
            toon_metal(jt, BRONZE_L)
    gauge = body.cube((-6.5, lt + 4.0, -4.8), (3, 3, 1), 0.0)  # a pressure gauge on the flank
    toon_metal(gauge, BRONZE_L)
    with paint(gauge.front) as p:
        p.clear()
        p.ellipse(0, 0, p.w, p.h, BRONZE_D)
        p.ellipse(0.3, 0.3, p.w - 0.3, p.h - 0.3, "#e8e4d0")
        p.line([(p.w / 2, p.h / 2), (p.w / 2 + 0.7, p.h / 2 - 0.9)], "#b02020")


def arms(rig):
    for i, limb in enumerate(rig.arm_l):
        sx = -1 if i == 0 else 1
        b = limb.bone
        cx = limb.x0 + limb.w / 2
        armour(rig.arms_c[i], BRONZE, 30 + i, 2, patina=True)
        # layered pauldrons: three riveted lames, a tesla rod rising from them with a blue orb
        for k, (dy, w_) in enumerate(((-4.5, 8), (-3.0, 8), (-1.5, 7))):
            pd = b.cube((cx - w_ / 2, limb.y1 + dy, limb.z0 - (w_ - 6) / 2), (w_, 2, w_), 0.2)
            armour(pd, STEEL if k % 2 == 0 else BRONZE, 32 + i * 3 + k, 1 if k == 1 else 0, patina=False)
        rd = b.cube((cx - 0.5, limb.y1 + 0.5, -0.5), (1, 3, 1), 0.0)
        rod(rd)
        ob = b.cube((cx - 1.0, limb.y1 + 3.0, -1.0), (2, 2, 2), 0.1)
        orb(ob)
        for z in (-2.5, 2.5):
            cl = b.cube((cx - 1.5, limb.y1 + 0.0, z - 0.5), (3, 1, 1), 0.0)
            toon_metal(cl, BRONZE_L)
        # plated forearm: a riveted bracer with a blue band, a rune ring above the elbow
        br = b.cube((cx - 3.5, limb.y0 + 0.5, limb.z0 - 0.5), (7, 4, 7), 0.0)
        armour(br, STEEL, 40 + i, 1, patina=False)
        hollow(br)
        for y in (limb.y0 + 6.5, limb.y0 + 9.5):
            rg = b.cube((cx - 3.5, y, limb.z0 - 0.5), (7, 1, 7), 0.15)
            toon_metal(rg, IRON)
            hollow(rg)
            for f in sides(rg):
                with paint(f) as p:
                    p.rect(0, p.h / 2 - 0.15, p.w, p.h / 2 + 0.15, RUNE_D)
                    p.rect(0.3, p.h / 2 - 0.1, p.w - 0.3, p.h / 2 + 0.1, RUNE)
        # a piston down the outer arm
        ps = b.cube((cx + sx * 3.4 - 0.5, limb.y0 + 5.0, -0.5), (1, 9, 1), 0.2)
        rod(ps)
    # the right fist: a steel gauntlet on the hammer's haft
    r = rig.arm_l[0]
    fist = r.bone.cube((r.x0 - 0.0, r.y0 - 1.5, r.z0 - 0.0), (6, 3, 6), 0.5)
    armour(fist, STEEL, 44, 0, patina=False)
    for k in range(3):
        kn = r.bone.cube((r.x0 + 0.5 + k * 2.0, r.y0 - 0.5, r.z0 - 1.4), (1, 2, 1), 0.05)
        toon_metal(kn, BRONZE_L)
        spike(r.bone, (r.x0 + 1.0 + k * 2.0, r.y0 + 0.5, r.z0 - 1.5), 2, (-90, 0, 0), 1, "#e8d0a0", BRONZE_D)
    # the left fist: an anvil for a hammer - waist, table with its horn, a blue rune on its face
    l = rig.arm_l[1]
    lb = l.bone
    cxl = l.x0 + l.w / 2 + 0.5
    waist = lb.cube((cxl - 2.0, l.y0 - 2.0, -2.0), (4, 3, 4), 0.1)
    armour(waist, IRON, 45, 0, patina=False, emboss=False)
    table = lb.cube((cxl - 4.0, l.y0 - 5.0, -4.5), (8, 3, 9), 0.1)
    armour(table, STEEL, 46, 1, patina=False)
    with paint(table.top) as p:
        p.rect(0.4, 0.4, p.w - 0.4, p.h - 0.4, shade(STEEL, 1.25))
    horn = lb.cube((cxl - 1.5, l.y0 - 4.5, -8.0), (3, 2, 4), 0.0)
    toon_metal(horn, STEEL)
    tip = lb.cube((cxl - 0.5, l.y0 - 4.0, -9.5), (1, 1, 2), 0.0)
    toon_metal(tip, BRONZE_L)
    foot = lb.cube((cxl - 3.0, l.y0 - 7.0, -3.5), (6, 2, 7), 0.1)
    armour(foot, BRONZE, 47, 0)
    with paint(foot.front) as p:
        p.rect(0.5, p.h / 2 - 0.15, p.w - 0.5, p.h / 2 + 0.15, RUNE)
    with paint(table.front) as p:
        bolt(p, p.w / 2 - 0.8, 0.5, 1.6, 2.0, 48)


def hammer(rig):
    """A giant rune hammer: a long haft banded in bronze with a blue rune inlaid, a great steel head faced in bronze
    with a glowing rune on each striking face, tesla spikes on its back."""
    pv = (rig.hx, rig.hy + 0.5, rig.hz + 2.0)
    cb = rig.m.bone("hammer", pv, parent="weapon", rotation=(-32, 14, 0))
    h = Hand(rig, cb, rig.hx - 0.5)
    cx = h.x + 0.5
    cy = 13.0

    def box(sx, sy, sz, ox, oy, z0, infl=0.0):
        return h.cube((cx + ox - sx / 2, cy + oy - sy / 2, z0), (sx, sy, sz), inflate=infl)

    pom = box(4, 4, 2, 0, 0, 0)
    cog(pom, BRONZE_L)
    haft = box(3, 3, 22, 0, 0, -22)
    for f in haft.faces:
        with paint(f) as p:
            pixel_shade(p, STEEL, span=1.8, metal=True)
            if f in sides(haft):
                for y in range(0, int(p.h), 5):
                    p.rect(0, y, p.w, y + 0.6, BRONZE).rect(0, y + 0.6, p.w, y + 0.8, BRONZE_D)
    with paint(haft.right) as p:
        for y in range(1, int(p.h) - 2, 5):
            bolt(p, 0.6, y + 1.0, 0.9, 2.6, y)
    with paint(haft.left) as p:
        for y in range(1, int(p.h) - 2, 5):
            bolt(p, 0.6, y + 1.0, 0.9, 2.6, y + 3)
    grp = box(3, 3, 6, 0, 0, -8, 0.3)  # a leather-wrapped grip
    grip(grp, "#3a2414", "#6a4426")
    hollow(grp)
    core = box(10, 7, 8, 0, 0, -31)
    armour(core, STEEL, 50, 1, patina=False)
    for sxx in (-1, 1):  # the striking faces, flared and faced in bronze
        cap = box(3, 9, 10, sxx * 6.5, 0, -32, 0.0)
        armour(cap, BRONZE, 51 + sxx, 0)
        face = cap.left if sxx > 0 else cap.right
        with paint(face) as p:
            p.rect(0.4, 0.4, p.w - 0.4, p.h - 0.4, BRONZE_D)
            cx_, cy_ = p.w / 2, p.h / 2
            p.ellipse(cx_ - 3.0, cy_ - 3.0, cx_ + 3.0, cy_ + 3.0, RUNE_D)
            p.ellipse(cx_ - 2.5, cy_ - 2.5, cx_ + 2.5, cy_ + 2.5, DARK)
            bolt(p, cx_ - 1.0, cy_ - 2.0, 2.0, 4.0, 52, RUNE_W)
    for z in (-26.5, -32.5, -35.5):  # bronze hoops round the head
        hp = box(11, 8, 1, 0, 0, z, 0.0)
        armour(hp, BRONZE, int(z), 0, emboss=False)
    for k in range(3):  # tesla spikes along its back
        sp = box(1, 2, 1, 0, 4.0, -29.0 - k * 2.5)
        toon_metal(sp, BRONZE_L)
        ob = box(2, 1, 2, 0, 5.8, -29.5 - k * 2.5)
        orb(ob)
    hl = box(1, 2, 1, 0, -4.4, -34.0)
    toon_metal(hl, BRONZE_L)


def legs(rig):
    for i, limb in enumerate(rig.leg_l):
        sx = -1 if i == 0 else 1
        b = limb.bone
        cx = limb.x0 + limb.w / 2
        armour(rig.legs_c[i], BRONZE, 60 + i, 1)
        cuisse = b.cube((limb.x0 - 0.5, 9.0, limb.z0 - 0.5), (7, 4, 7), 0.0)
        armour(cuisse, STEEL, 62 + i, 1, patina=False)
        hollow(cuisse)
        knee = b.cube((cx - 2.5, 7.0, limb.z0 - 1.5), (5, 3, 2), 0.05)
        armour(knee, BRONZE, 64 + i, 0)
        spike(b, (cx, 8.5, limb.z0 - 1.6), 2, (-90, 0, 0), 1, "#e8d0a0", BRONZE_D)
        shin = b.cube((cx - 3.0, 2.0, limb.z0 - 0.8), (6, 5, 1), 0.0)
        armour(shin, STEEL, 66 + i, 1, patina=False)
        for y, c_ in ((2.0, IRON), (6.8, BRONZE)):
            rg = b.cube((limb.x0 - 0.5, y, limb.z0 - 0.5), (7, 1, 7), 0.1)
            toon_metal(rg, c_)
            hollow(rg)
            for f in sides(rg):
                with paint(f) as p:
                    p.rect(0, p.h / 2 - 0.15, p.w, p.h / 2 + 0.15, RUNE_D)
                    p.rect(0.4, p.h / 2 - 0.1, p.w - 0.4, p.h / 2 + 0.1, RUNE)
        ps = b.cube((cx + sx * 3.4 - 0.5, 3.0, -0.5), (1, 8, 1), 0.2)  # a piston at the outer side
        rod(ps)
        boot = b.cube((cx - 4.0, 0, limb.z0 - 1.5), (8, 3, 9), 0.0)
        armour(boot, STEEL, 68 + i, 0, patina=False)
        toe = b.cube((cx - 3.0, 0.5, limb.z0 - 2.5), (6, 2, 2), 0.1)
        armour(toe, BRONZE, 70 + i, 0, emboss=False)
        vent = b.cube((cx + sx * 3.8 - 0.5, 1.0, -1.0), (1, 1, 2), 0.1)  # an ankle vent, glowing
        for f in vent.faces:
            with paint(f) as p:
                p.fill(FIRE)
        hs = b.cube((cx - 2.0, 3.0, limb.z0 + limb.d + 0.4), (4, 3, 1), 0.0)  # heel plate with a rune
        armour(hs, BRONZE, 72 + i, 1)


# ------------------------------------------------------------------------------------------ the golem
def build():
    # The golem's frame exactly (monsters.golem, legs 13): the same proportions, bones, parents and pivots.
    rig = Rig(KEY, head=(6, 5, 6), torso=(14, 13, 8), arm=(6, 17, 6), leg=(6, 13, 6), gap=1, arm_drop=3,
              head_lift=-0.5, head_fwd=1)
    head(rig)
    torso(rig)
    arms(rig)
    legs(rig)
    hammer(rig)
    return rig.m
