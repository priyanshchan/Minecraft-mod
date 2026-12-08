"""Go Gin, the Martial Lord: an ogre gladiator king of the arena (all art is original).

Built on the ogre's frame exactly (`monsters.brute`: the same bones, parents and pivots, so the ogre's animations and
the boss moves drive it). A towering scarred green hide covered in old stitched wounds and tally marks of the kills
he has made; a bronze gladiator helm with cheek guards, a rim of spikes, a nose bar and a tall crimson horsehair
crest with the ogre's bone horns breaking out through it; a segmented bronze manica on the sword arm, a tall
galerus shoulder-guard on the other with a tusk armlet; a leather and bronze harness with medals, a chain
bandolier, a studded belt with a horned-skull buckle and a leather war-skirt of pteruges strips; riveted greaves
over laced sandals; chains, trophy skulls, a necklace of fangs and a victor's trophy rack with a round shield on
his back; and a giant spiked club of knotted wood, banded with iron and bristling with spikes. Eyes glow red.
Painting is done in model units wherever it can be, so it holds at any of the art styles' resolutions.
"""
from __future__ import annotations

import math
import random

import companions
from modelkit import shade, mix
from companions import paint, toon, toon_metal, toon_leather, pixel_shade, hollow, sides, Hand, grip
from monsters import Rig, fur, glow_eyes, chain_on, horns_on

KEY = "go_gin"

HIDE = "#4a6a5a"
HIDE_D = shade(HIDE, 0.62)
SCAR = mix(HIDE, "#e0d0b8", 0.5)
BLOOD = "#7a1414"
BRONZE = "#74532c"
BRONZE_D = shade(BRONZE, 0.62)
GOLD = "#d9a92b"
IRON = "#3a3a44"
IRON_L = "#5e5e6a"
RIVET = "#cdbf9c"
RUST = "#6a3a22"
LEATHER = "#6a4426"
LEATHER_D = "#3a2414"
CRIMSON = "#8a1c1c"
CRIMSON_D = "#5a1a1a"
WOOD = "#6a4a2a"
BONE = "#e9e3cf"
BONE_D = shade(BONE, 0.7)
EYE = "#e0202c"
DARK = "#140e10"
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
def hide(c, seed=0, scars=1, tally=0, wounds=True):
    """Green ogre hide: mottled, crossed with pale old scars with their stitches, bruises, the kills tallied in marks."""
    toon(c, HIDE)
    r = _r()
    rnd = random.Random(seed * 97 + int(c.origin[0] * 7 + c.origin[1] * 3 + c.origin[2]))
    for f in sides(c):
        with paint(f) as p:
            for _ in range(max(1, int(p.w * p.h / 3))):  # mottling
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                p.rect(x, y, x + 0.5, y + 0.5, shade(HIDE, 0.86 if rnd.random() < 0.7 else 1.1))
            if p.w >= 3 and p.h >= 3:
                if rnd.random() < 0.5:  # a bruise
                    x, y = rnd.uniform(0, p.w - 1.5), rnd.uniform(0, p.h - 1.5)
                    p.rect(x, y, x + 1.5, y + 1.0, mix(HIDE, "#4a3a6a", 0.35))
                for _ in range(scars):  # pale scars with the stitches across
                    x, y = rnd.uniform(0.3, p.w - 2.5), rnd.uniform(0.3, p.h - 2.5)
                    dx, dy = rnd.choice(((2.2, 1.4), (1.6, -1.2), (0.6, 2.4), (2.4, 0.4)))
                    if dy < 0:
                        y -= dy
                    p.line([(x, y), (x + dx, y + dy)], SCAR, max(1, r // 2))
                    for k in (0.3, 0.6, 0.9):
                        mx, my = x + dx * k, y + dy * k
                        p.line([(mx - 0.35, my - 0.35), (mx + 0.35, my + 0.35)], HIDE_D)
                if wounds and rnd.random() < 0.4:  # a fresher gash, dark with blood
                    x, y = rnd.uniform(0.3, p.w - 1.8), rnd.uniform(0.3, p.h - 1.0)
                    p.line([(x, y), (x + 1.5, y + 0.7)], BLOOD, max(1, r // 2))
            if tally and f in (c.front, c.back):  # tally marks: bundles of four strikes and a slash through them
                for g in range(tally):
                    gx, gy = 0.8 + (g % 2) * 2.4, 1.0 + (g // 2) * 2.2
                    if gx + 2.0 > p.w or gy + 1.6 > p.h:
                        continue
                    for k in range(4):
                        p.rect(gx + k * 0.45, gy, gx + k * 0.45 + 0.2, gy + 1.4, SCAR)
                    p.line([(gx - 0.2, gy + 1.2), (gx + 1.7, gy + 0.1)], SCAR)
    return c


def leather(c, color=LEATHER, seed=0, studs=False, stitch=True):
    toon_leather(c, color, stitch=stitch)
    rnd = random.Random(seed * 13 + int(c.origin[0] * 3 + c.origin[1] * 5))
    for f in sides(c):
        with paint(f) as p:
            for _ in range(max(1, int(p.w * p.h / 4))):  # scuffs
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                p.rect(x, y, x + 0.5, y + 0.25, shade(color, 0.72))
            if studs and p.w >= 1.5 and p.h >= 2:
                for x in ((p.w / 2,) if p.w < 3 else (0.7, p.w - 0.9)):
                    p.rect(x - 0.25, p.h * 0.5 - 0.25, x + 0.25, p.h * 0.5 + 0.25, "#e8c070").rect(x, p.h * 0.5, x + 0.25, p.h * 0.5 + 0.25, BRONZE_D)
    return c


def bronze(c, seed=0, rivets=True, streak=None, emboss=True):
    """Bronze plate with a sunk panel border, a gilt line inside it and a rivet at each corner."""
    plate(c, BRONZE, rivets=False, streak=streak, seed=seed)
    if emboss:
        for f in sides(c):
            with paint(f) as p:
                if p.w >= 4 and p.h >= 3:
                    p.rect(0.5, 0.5, p.w - 0.5, 0.75, BRONZE_D).rect(0.5, p.h - 0.75, p.w - 0.5, p.h - 0.5, BRONZE_D)
                    p.rect(0.5, 0.5, 0.75, p.h - 0.5, BRONZE_D).rect(p.w - 0.75, 0.5, p.w - 0.5, p.h - 0.5, BRONZE_D)
                    p.rect(0.75, 0.75, p.w - 0.75, 1.0, GOLD).rect(0.75, 0.75, 1.0, p.h - 0.75, shade(GOLD, 0.8))
                    for x, y in ((0.9, 1.3), (p.w - 1.2, 1.3), (0.9, p.h - 1.5), (p.w - 1.2, p.h - 1.5)):
                        p.rect(x, y, x + 0.3, y + 0.3, RIVET)
                elif rivets and p.w >= 2.5 and p.h >= 2:
                    for x in (0.5, p.w - 0.8):
                        p.rect(x, p.h / 2 - 0.15, x + 0.3, p.h / 2 + 0.15, RIVET)
    return c


def disc(c, face_color=BRONZE, emblem=True):
    """A round medal: bronze with a raised rim and a horned-skull emblem."""
    toon_metal(c, face_color)
    for f in (c.front, c.back):
        with paint(f) as p:
            p.clear()
            p.ellipse(0, 0, p.w, p.h, shade(face_color, 0.55))
            p.ellipse(0.25, 0.25, p.w - 0.25, p.h - 0.25, mix(face_color, "#ffffff", 0.35))
            p.ellipse(0.5, 0.5, p.w - 0.5, p.h - 0.5, face_color)
            if emblem:
                cx, cy = p.w / 2, p.h / 2
                p.rect(cx - 0.5, cy - 0.3, cx + 0.5, cy + 0.6, shade(face_color, 0.5))
                p.rect(cx - 0.9, cy - 0.5, cx - 0.5, cy - 0.1, shade(face_color, 0.5)).rect(cx + 0.5, cy - 0.5, cx + 0.9, cy - 0.1, shade(face_color, 0.5))
    return c


# ------------------------------------------------------------------------------------------ the head
def head(rig):
    top, hd, sk = rig.top, rig.head, rig.skull
    # a broad brutal head, a little bigger than the ogre's so that the helm leaves a face to see
    sk.__init__((-3.5, top - 1.0, -5.5), (7, 7, 7), 0.0, None, None, sk.res)
    sk.bone = "head"
    T, z0 = top + 6.0, -5.5
    hide(sk, 3, scars=0, wounds=False)
    with paint(sk.front) as p:
        cx = p.w / 2
        p.rect(0.4, 2.7, p.w - 0.4, 3.5, HIDE_D)  # a heavy brow
        p.rect(cx - 0.9, 4.1, cx + 0.9, 5.3, shade(HIDE, 0.8))  # a flat, twice broken nose
        p.rect(cx - 0.7, 4.9, cx - 0.2, 5.3, DARK).rect(cx + 0.2, 4.9, cx + 0.7, 5.3, DARK)
        p.rect(cx + 0.3, 4.1, cx + 1.0, 4.4, SCAR)
        p.line([(cx + 1.0, 3.2), (cx + 2.8, 5.8)], SCAR, max(1, _r() // 2))  # a scar through one eye
        p.line([(cx + 1.2, 3.8), (cx + 2.3, 5.0)], BLOOD)
        p.rect(0.8, 3.0, 1.3, 3.5, SCAR)
    glow_eyes(sk, EYE, 3.7, 0.8, 1.7, 1.1)
    with paint(sk.front) as p:  # the eyes burn: a hot core in each
        for sx in (-1, 1):
            p.rect(p.w / 2 + sx * 1.7 - 0.25, 3.9, p.w / 2 + sx * 1.7 + 0.25, 4.3, "#ffd0c8")
    jaw = hd.cube((-3.0, top - 1.0, z0 - 1.6), (6, 2, 2), 0.1)  # an underbite thrust out below the lip
    hide(jaw, 5, scars=0, wounds=False)
    with paint(jaw.front) as p:
        p.rect(0, 0, p.w, 0.3, "#1a0c0a")
        p.rect(0, p.h - 0.4, p.w, p.h, HIDE_D)
        for k in range(1, 6):
            p.rect(k - 0.1, 0.5, k + 0.1, 1.3, shade(HIDE, 0.7))
    with paint(jaw.top) as p:
        p.rect(0.3, 0, p.w - 0.3, 1.2, "#2a1010")
        for x in (0.5, 1.5, 2.5, 3.5, 4.5):
            p.rect(x, 0.2, x + 0.4, 0.9, BONE)
    for sx in (-1, 1):  # great tusks rising from the jaw's corners, one of them broken short
        tusk(hd, sx * 2.8, top + 0.9, z0 - 1.2, 2 if sx < 0 else 3, (-10, 0, sx * -14), size=1, inflate=0.05, color=BONE)
    # the gladiator's helm: a bronze dome with a gilt brow band, cheek guards and a rim of spikes
    dome = hd.cube((-4.0, T - 1.8, z0 - 0.5), (8, 3, 8), 0.25)
    bronze(dome, 1)
    with paint(dome.front) as p:
        p.rect(p.w / 2 - 0.25, 0.3, p.w / 2 + 0.25, p.h, BRONZE_D)
    band = hd.cube((-4.0, T - 2.8, z0 - 0.9), (8, 1, 2), 0.3)
    toon_metal(band, GOLD, trim=BRONZE_D)
    with paint(band.front) as p:
        for k in range(1, 8):
            p.rect(k - 0.15, 0.2, k + 0.15, p.h - 0.2, BRONZE_D)
    for sx in (-1, 1):  # cheek guards, hinged and riveted
        ch = hd.cube((sx * 3.7 - 0.5, T - 6.4, z0 + 1.5), (1, 4, 4), 0.15)
        bronze(ch, 3 + sx)
        with paint(ch.left if sx > 0 else ch.right) as p:
            p.rect(0.4, 0.3, p.w - 0.4, 0.8, GOLD)
            p.rect(0.4, p.h - 0.8, p.w - 0.4, p.h - 0.4, GOLD)
    neck = hd.cube((-4.0, T - 5.5, z0 + 7.5), (8, 3, 1), 0.1, (14, 0, 0), (0, T - 2.0, z0 + 7.5))
    bronze(neck, 6)
    for k in range(6):  # a rim of spikes round the dome
        a = math.radians(k * 60 + 30)
        px, pz = math.cos(a) * 3.4, math.sin(a) * 3.4
        spike_dir(hd, (px, T + 1.1, z0 + 3.5 + pz), (px * 0.5, 1.0, pz * 0.5), 2, 1, "#e0c488", BRONZE_D)
    # the crest: a crimson horsehair fan running front to back, tumbling down behind
    ridge = hd.cube((-0.5, T + 1.4, z0 - 0.2), (1, 1, 8), 0.15)
    toon_metal(ridge, GOLD)
    heights = [1, 2, 3, 3, 2, 2]
    for k, h_ in enumerate(heights):
        zz = z0 + 0.0 + k * 1.3
        rot = (-4 + k * 7, 0, 0) if k < 5 else (30, 0, 0)
        hc = hd.cube((-1.0, T + 1.9, zz), (2, h_, 1), 0.05, rot, (0, T + 1.9, zz + 0.5))
        tufts(hc, CRIMSON, 50 + k)
        for f in sides(hc):
            with paint(f) as p:
                p.rect(0, 0, p.w, 0.5, shade(CRIMSON, 1.25))
    tail = hd.cube((-1.0, T - 3.2, z0 + 8.2), (2, 5, 1), 0.05, (-8, 0, 0), (0, T + 1.8, z0 + 8.2))
    tufts(tail, CRIMSON_D, 60)
    ragged(tail, 1.5, 61)
    # bone horns curving out through the helm's sides
    for sx in (-1, 1):
        parts = [(1, 3, 1, (170, 0, sx * 78)), (1, 3, 1, (158, 0, sx * 50)), (1, 3, 1, (148, 0, sx * 22))]
        done = [0]

        def horn(c, i, parts=parts, done=done):
            c.inflate = 0.1 if i == 0 else 0.0
            for f in c.faces:
                with paint(f) as p:
                    pixel_shade(p, "#d6c79a", tip="#fffaf0", grad=(done[0] / 9, (done[0] + parts[i][1]) / 9), span=1.2, edge=0.4)
            done[0] += parts[i][1]
        chain_on(hd, (sx * 4.2, T - 0.3, z0 + 3.5), parts, horn)


# ------------------------------------------------------------------------------------------ the body
def torso(rig):
    body, top, lt = rig.body, rig.top, rig.leg_top
    hide(rig.torso, 1, scars=3, tally=0)
    with paint(rig.torso.front) as p:  # the great slabs of chest and belly
        cx = p.w / 2
        p.rect(cx - 0.15, 4.0, cx + 0.15, 11.5, HIDE_D)
        for y in (6.0, 8.0):
            p.rect(2.5, y, cx - 0.5, y + 0.25, HIDE_D).rect(cx + 0.5, y, p.w - 2.5, y + 0.25, HIDE_D)
        p.line([(1.5, 4.0), (cx - 0.5, 2.0)], HIDE_D, 2)  # the pectorals' lower edge
        p.line([(p.w - 1.5, 4.0), (cx + 0.5, 2.0)], HIDE_D, 2)
        # an arena brand over the heart: the mark of the champion
        p.rect(cx + 1.5, 2.3, cx + 3.3, 3.9, mix(HIDE, "#6a3030", 0.55))
        p.rect(cx + 1.9, 2.6, cx + 2.9, 3.6, SCAR)
        p.rect(cx + 2.2, 2.9, cx + 2.6, 3.3, mix(HIDE, "#6a3030", 0.55))
        for s in (0, 1):  # a long claw scar raked across the belly
            p.line([(1.0 + s * 0.6, 7.0), (4.0 + s * 0.6, 10.0)], SCAR)
    hump = body.cube((-5, top - 4, -1), (10, 4, 6), 0.2)
    hide(hump, 2, scars=1)
    # the harness: a leather baldric from the right shoulder to the left hip, hung with bronze medals
    bal = body.cube((-1.0, lt - 2, -4.4), (2, 17, 1), 0.0, (0, 0, 38), (0, top - 6.5, -3.9))
    leather(bal, LEATHER, 1, studs=True)
    with paint(bal.front) as p:
        p.rect(0, 0, 0.3, p.h, LEATHER_D).rect(p.w - 0.3, 0, p.w, p.h, LEATHER_D)
    for k, (xx, yy) in enumerate(((-3.0, top - 5.0), (-1.2, top - 8.2), (0.6, top - 11.2))):
        md = body.cube((xx - 1.5, yy - 1.5, -5.4), (3, 3, 1), 0.0)
        disc(md, BRONZE if k != 1 else GOLD)
    bandolier = body.cube((-1.0, lt - 2, -4.1), (2, 17, 1), 0.0, (0, 0, -38), (0, top - 6.5, -3.6))
    chain_band(bandolier)
    # a bronze torc round the neck and a necklace of fangs
    torc = body.cube((-4.5, top - 2.2, -3.2), (9, 1, 7), 0.4)
    toon_metal(torc, GOLD)
    hollow(torc)
    for k, x in enumerate((-3.0, -1.5, 0.0, 1.5, 3.0)):
        ln = 2 if k % 2 == 0 else 3
        fg = body.cube((x - 0.5, top - 2.4 - ln, -4.1), (1, ln, 1), 0.0, (-6, 0, (x / 3.0) * -8), (x, top - 2.4, -3.8))
        pixel_shade_fang(fg)
    # the belt: broad studded leather with bronze plates, a horned skull for a buckle
    belt = body.cube((-6, lt, -3.5), (12, 3, 7), 0.65)
    leather(belt, LEATHER_D, 2, studs=False)
    hollow(belt)
    with paint(belt.front) as p:
        for x in (0.4, 2.4, p.w - 3.4, p.w - 1.4):
            p.rect(x, 0.3, x + 1.0, p.h - 0.3, BRONZE).rect(x + 0.35, 1.2, x + 0.65, 1.8, RIVET)
        p.rect(0, 0, p.w, 0.3, shade(LEATHER_D, 1.4)).rect(0, p.h - 0.3, p.w, p.h, shade(LEATHER_D, 0.6))
    buckle = body.cube((-2.0, lt - 0.2, -4.9), (4, 3, 1), 0.15)
    toon_metal(buckle, GOLD, trim=BRONZE_D)
    with paint(buckle.front) as p:
        p.rect(0.8, 0.9, 1.4, 1.5, DARK).rect(p.w - 1.4, 0.9, p.w - 0.8, 1.5, DARK)  # a horned skull: sockets
        p.rect(p.w / 2 - 0.25, 1.4, p.w / 2 + 0.25, 1.9, DARK).rect(1.0, 2.2, p.w - 1.0, 2.5, DARK)
        p.rect(0.2, 0.3, 0.8, 0.7, BONE).rect(p.w - 0.8, 0.3, p.w - 0.2, 0.7, BONE)
    for sx in (-1, 1):  # bronze studded plates riding the belt's sides
        sp = body.cube((sx * 4.4 - 1.0, lt + 0.3, -4.5), (2, 2, 1), 0.1)
        bronze(sp, 8 + sx, rivets=False)
    # the war-skirt: pteruges, strips of leather hung from the belt with bronze tips and studs
    xs = (-5, -3, -1, 1, 3)
    for k, x in enumerate(xs):
        st = body.cube((x, lt - 7, -4.6), (2, 7, 1), 0.0, (-9 + (k % 2) * 4, 0, 0), (x + 1, lt, -4.1))
        strip(st, 20 + k)
    for k, x in enumerate((-4, -2, 0, 2)):  # a shorter second layer in front
        st = body.cube((x, lt - 5, -5.3), (2, 5, 1), 0.0, (-16 + (k % 2) * 4, 0, 0), (x + 1, lt, -4.8))
        strip(st, 30 + k, crimson=True)
    for k, x in enumerate(xs):
        st = body.cube((x, lt - 7, 3.6), (2, 7, 1), 0.0, (9 - (k % 2) * 4, 0, 0), (x + 1, lt, 4.1))
        strip(st, 40 + k)
    for sx in (-1, 1):
        for k, z in enumerate((-2.5, 0.5)):
            st = body.cube((sx * 6.4 - (0.5 if sx < 0 else 0.5), lt - 6, z), (1, 6, 3), 0.0, (0, 0, sx * -9), (sx * 6.4, lt, z + 1.5))
            strip(st, 50 + k + sx, side=True)
    # chains swinging from the belt, a skull trophy on each, and a fang-bag on the hip
    y = hang_chain(body, -5.5, lt - 0.5, -4.5, 3, 0, IRON_L)
    sk = body.cube((-7.0, y - 3, -5.4), (3, 3, 3), 0.0, (0, 15, 6), (-5.5, y, -3.9))
    skull_face(sk, EYE)
    y = hang_chain(body, 5.5, lt - 0.5, -4.5, 2, 0, IRON_L)
    sk = body.cube((4.0, y - 3, -5.4), (3, 3, 3), 0.0, (0, -15, -6), (5.5, y, -3.9))
    skull_face(sk)
    helmet = body.cube((6.2, lt - 6.2, 0.8), (2, 2, 2), 0.1, (0, 0, 14), (7, lt - 0.5, 1.8))  # a conquered helm
    bronze(helmet, 12)


def pixel_shade_fang(c):
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, BONE, tip=BONE_D, grad=(0.0, 1.0), span=1.4)
            if f in sides(c):
                p.clear(0, p.h * 0.7, p.w * 0.3, p.h).clear(p.w * 0.7, p.h * 0.7, p.w, p.h)
    return c


def strip(c, seed, crimson=False, side=False):
    """One strip of the leather war-skirt: dyed leather with a stitched edge, a stud, a bronze tip."""
    leather(c, CRIMSON_D if crimson else LEATHER, seed, studs=False)
    for f in sides(c):
        with paint(f) as p:
            if p.w >= 1.5:
                cx = p.w / 2
                p.rect(cx - 0.25, 1.0, cx + 0.25, 1.5, "#e8c070").rect(cx, 1.25, cx + 0.25, 1.5, BRONZE_D)
                p.rect(0, p.h - 1.4, p.w, p.h - 0.9, BRONZE).rect(0, p.h - 1.4, p.w, p.h - 1.25, "#e8c070")
                p.rect(0, p.h - 0.9, p.w, p.h, shade(BRONZE, 0.7))
            if crimson:
                p.rect(0, 2.6, p.w, 2.9, GOLD)
    ragged(c, 0.6, seed)
    return c


def arms(rig):
    for i, limb in enumerate(rig.arm_l):
        sx = -1 if i == 0 else 1
        b = limb.bone
        hide(rig.arms_c[i], 10 + i, scars=2, tally=4 if sx > 0 else 2)
        cx = limb.x0 + limb.w / 2
        if sx < 0:
            # the manica: a sleeve of overlapping bronze rings from wrist to shoulder, strapped down its front
            for k in range(4):
                ring = b.cube((limb.x0 - 0.5, limb.y0 + 3.2 + k * 2.1, limb.z0 - 0.5), (6, 2, 6), 0.15)
                bronze(ring, 70 + k, rivets=False)
                with paint(ring.front) as p:
                    p.rect(0.6, 0.6, 0.9, 1.0, RIVET).rect(p.w - 0.9, 0.6, p.w - 0.6, 1.0, RIVET)
                    p.rect(0, p.h - 0.4, p.w, p.h, shade(BRONZE, 0.55))
            sp = b.cube((cx - 0.5, limb.y0 + 3.2, limb.z0 - 1.0), (1, 9, 1), 0.0)
            leather(sp, LEATHER_D, 6, studs=True)
            # the spaulder: bronze over the shoulder, ridged, with a crown of spikes
            pd = b.cube((limb.x0 - 1.0, limb.y1 - 4, limb.z0 - 1.0), (7, 4, 7), 0.2)
            bronze(pd, 20 + i)
            with paint(pd.top) as p:
                p.rect(0.5, p.h / 2 - 0.25, p.w - 0.5, p.h / 2 + 0.25, BRONZE_D)
            cap = b.cube((limb.x0 - 0.5, limb.y1, limb.z0 - 0.5), (6, 1, 6), 0.2)
            toon_metal(cap, GOLD, trim=BRONZE_D)
            for k, (px, pz) in enumerate(((-1.5, -2.2), (1.5, -2.2), (-1.5, 2.2), (1.5, 2.2), (0, 0))):
                spike_dir(b, (cx + px, limb.y1 + 1.0, pz), (px * 0.4, 1.0, pz * 0.4), 3 if k == 4 else 2, 1, "#f2dca0", BRONZE_D)
            spike_dir(b, (limb.x0 - 1.4, limb.y1 - 2, 0), (-1, 0.3, 0), 3, 1, "#f2dca0", BRONZE_D)
        else:
            # the galerus: a tall bronze shoulder-guard flaring up beside the neck, a tusk armlet below
            pd = b.cube((limb.x0 - 1.0, limb.y1 - 4, limb.z0 - 1.0), (7, 4, 7), 0.2)
            bronze(pd, 22)
            gal = b.cube((limb.x0 - 0.5, limb.y1 + 0.5, limb.z0 - 0.5), (1, 5, 6), 0.1, (0, 0, 12), (limb.x0, limb.y1 + 0.5, 0))
            bronze(gal, 23)
            with paint(gal.right) as p:
                p.rect(0.3, 0.4, p.w - 0.3, 0.9, GOLD)
            with paint(gal.left) as p:
                p.rect(0.3, 0.4, p.w - 0.3, 0.9, GOLD)
                p.ellipse(p.w / 2 - 1.2, 2.2, p.w / 2 + 1.2, 4.2, DARK)
                p.ellipse(p.w / 2 - 0.8, 2.6, p.w / 2 + 0.8, 3.8, EYE)
            for z in (-2.4, 0.0, 2.4):
                spike_dir(b, (limb.x0 + 1.0, limb.y1 + 6.2, z), (0.4, 1.0, z * 0.12), 2, 1, "#f2dca0", BRONZE_D)
            band = b.cube((limb.x0 - 0.5, limb.y1 - 8.5, limb.z0 - 0.5), (6, 2, 6), 0.2)
            toon_metal(band, GOLD, trim=BRONZE_D)
            hollow(band)
            for k, z in enumerate((-2.0, 0.0, 2.0)):  # tusks threaded on it
                spike_dir(b, (limb.x0 + limb.w + 0.4, limb.y1 - 7.5, z), (1.0, 0.45, z * 0.15), 3, 1, "#f6f0dc", BONE_D)
            gem = b.cube((limb.x0 + 1.5, limb.y1 - 8.3, limb.z0 - 0.9), (2, 1, 1), 0.05)
            toon_metal(gem, EYE)
        # chains wound about the forearm and a leather wrist wrap
        for y, rz in ((limb.y0 + 6.5, sx * 12), (limb.y0 + 8.0, -sx * 12)) if sx > 0 else ():
            cb = b.cube((limb.x0, y, limb.z0), (5, 1, 5), 0.5, (0, 0, rz), (cx, y + 0.5, 0))
            chain_band(cb)
        # bracer, fist and knuckle iron
        br = b.cube((limb.x0, limb.y0 + 0.5, limb.z0), (5, 3, 5), 0.5)
        if sx < 0:
            bronze(br, 24)
        else:
            leather(br, LEATHER_D, 25, studs=True)
        hollow(br)
        fist = b.cube((limb.x0, limb.y0 - 1.5, limb.z0), (5, 3, 5), 0.7)
        hide(fist, 12 + i, scars=0, wounds=False)
        with paint(fist.front) as p:
            for k in range(1, 4):
                p.rect(k * p.w / 4 - 0.1, 0, k * p.w / 4 + 0.1, p.h * 0.6, HIDE_D)
        kn = b.cube((limb.x0, limb.y0 - 0.6, limb.z0 - 1.4), (5, 2, 1), 0.15)
        bronze(kn, 26, rivets=False)
        for k in range(3):
            spike_dir(b, (limb.x0 + 1.0 + k * 1.5, limb.y0 + 0.4, limb.z0 - 1.9), (0, 0.1, -1), 1, 1, "#f2dca0", BRONZE_D)
    # a length of chain from the off-hand's wrist with a skull on its end
    limb = rig.arm_l[1]
    y = hang_chain(limb.bone, limb.x0 + limb.w + 0.2, limb.y0 + 1, 0, 3, 0, IRON_L)
    sk = limb.bone.cube((limb.x0 + limb.w - 0.8, y - 2.8, -1.5), (3, 3, 3), -0.2, (0, 70, 0), (limb.x0 + limb.w + 0.7, y, 0))
    skull_face(sk, EYE)


def legs(rig):
    for i, limb in enumerate(rig.leg_l):
        sx = -1 if i == 0 else 1
        hide(rig.legs_c[i], 30 + i, scars=2)
        b = limb.bone
        cx = limb.x0 + limb.w / 2
        thigh = b.cube((limb.x0, 8.5, limb.z0), (5, 4, 5), 0.35)  # the thigh wrapped in a studded leather strap
        leather(thigh, LEATHER_D, 31 + i, studs=True)
        hollow(thigh)
        shin = b.cube((limb.x0 + 0.5, 2.5, limb.z0 - 0.9), (4, 6, 1), 0.1)  # embossed bronze greave
        bronze(shin, 32 + i)
        with paint(shin.front) as p:
            p.rect(p.w / 2 - 0.2, 0.8, p.w / 2 + 0.2, p.h - 0.8, BRONZE_D)
            p.rect(0.5, p.h * 0.5, p.w - 0.5, p.h * 0.5 + 0.25, BRONZE_D)
        knee = b.cube((limb.x0 + 0.5, 8.0, limb.z0 - 1.0), (4, 3, 1), 0.25)
        toon_metal(knee, GOLD, trim=BRONZE_D)
        spike_dir(b, (cx, 9.5, limb.z0 - 1.6), (0, 0.2, -1), 2, 1, "#f2dca0", BRONZE_D)
        for y in (3.5, 5.5):  # laces and straps of the caligae winding up the calf
            st = b.cube((limb.x0, y, limb.z0), (5, 1, 5), 0.3)
            leather(st, LEATHER, 33 + i + int(y), stitch=False)
            hollow(st)
        sole = b.cube((limb.x0, 0, limb.z0 - 1.5), (5, 1, 8), 0.3)
        leather(sole, LEATHER_D, 34 + i, stitch=False)
        toe = b.cube((limb.x0 + 0.5, 1, limb.z0 - 2.0), (4, 2, 2), 0.2)  # bare ogre toes with thick nails
        hide(toe, 36 + i, scars=0, wounds=False)
        with paint(toe.front) as p:
            for k in range(1, 4):
                p.rect(k - 0.1, 0, k + 0.1, p.h, HIDE_D)
            p.rect(0, 0, p.w, 0.4, BONE_D)


def rack(rig):
    """A victor's trophy rack on his back: two crossed poles over a round shield, trophies hung off them."""
    body, top, lt = rig.body, rig.top, rig.leg_top
    sh = body.cube((-4.5, lt + 2.5, 3.6), (9, 9, 1), 0.1)
    toon_metal(sh, BRONZE, trim=BRONZE_D)
    for f in (sh.front, sh.back):
        with paint(f) as p:
            p.clear()
            p.ellipse(0, 0, p.w, p.h, shade(BRONZE, 0.5))
            p.ellipse(0.3, 0.3, p.w - 0.3, p.h - 0.3, shade(BRONZE, 1.25))
            p.ellipse(0.6, 0.6, p.w - 0.6, p.h - 0.6, BRONZE)
            p.ellipse(2.4, 2.4, p.w - 2.4, p.h - 2.4, shade(BRONZE, 0.7))
            p.ellipse(3.2, 3.2, p.w - 3.2, p.h - 3.2, GOLD)
            for k in range(8):  # rivets round the face
                a = math.radians(k * 45)
                p.rect(p.w / 2 + math.cos(a) * 3.3 - 0.25, p.h / 2 + math.sin(a) * 3.3 - 0.25,
                       p.w / 2 + math.cos(a) * 3.3 + 0.25, p.h / 2 + math.sin(a) * 3.3 + 0.25, RIVET)
            p.rect(p.w / 2 - 0.25, 0.7, p.w / 2 + 0.25, 2.3, CRIMSON)  # a crimson cross-stripe
            p.rect(p.w / 2 - 0.25, p.h - 2.3, p.w / 2 + 0.25, p.h - 0.7, CRIMSON)
    for sx in (-1, 1):
        pole = body.cube((-1, lt + 0, 4.8), (2, 17, 1), 0.0, (0, 0, sx * 22), (0, lt + 6.0, 5.3))
        for f in pole.faces:
            with paint(f) as p:
                pixel_shade(p, WOOD, span=1.6)
                y = 0.0
                while y < p.h:
                    p.rect(0, y, p.w, y + 0.4, IRON_L)
                    y += 4.5
        tx = sx * -4.9
        sk = body.cube((tx - 1.5, lt + 17.0, 4.4), (3, 3, 3), 0.0, (0, 0, sx * 22), (tx, lt + 15, 5.3))
        skull_face(sk, EYE if sx < 0 else None)
        spike_dir(body, (tx - sx * 0.2, lt + 19.8, 5.3), (sx * -0.4, 1.0, 0), 3, 1, "#f2dca0", BRONZE_D)
        hang_chain(body, sx * 5.2, lt + 1.0, 5.3, 2, 0, IRON_L)
    pennant = body.cube((-2.5, lt + 3, 5.7), (5, 9, 1))
    toon(pennant, CRIMSON)
    with paint(pennant.back) as p:
        p.rect(0, 0, p.w, 0.5, GOLD)
        p.ellipse(p.w / 2 - 1.2, 2.0, p.w / 2 + 1.2, 4.4, DARK)
        p.ellipse(p.w / 2 - 0.8, 2.4, p.w / 2 + 0.8, 4.0, GOLD)
        p.rect(p.w / 2 - 0.25, 4.6, p.w / 2 + 0.25, 7.0, GOLD)
    ragged(pennant, 2.2, 14)


def club(rig):
    """A giant spiked club of knotted wood: leather grip, iron bands, spikes in rows, an iron-capped end."""
    pv = (rig.hx, rig.hy + 0.5, rig.hz + 2.5)
    cb = rig.m.bone("club", pv, parent="weapon", rotation=(-32, 16, 0))
    h = Hand(rig, cb, rig.hx - 0.5)
    x = h.x
    cx = x + 0.5
    cy = 13.0
    dy, dz = h.dy, h.dz

    def A(px, py, pz):  # the hand frame to the model's
        return (px, py + dy, pz + dz)

    def part(size, z0, length, color=WOOD, seed=0, inflate=0.0):
        c = h.cube((cx - size / 2, cy - size / 2, z0), (size, size, length), inflate=inflate)
        wood(c, color, seed)
        return c

    pom = h.cube((cx - 1.5, cy - 1.5, 0), (3, 3, 2), inflate=0.1)
    toon_metal(pom, BRONZE, trim=BRONZE_D)
    gp = h.cube((cx - 1, cy - 1, -9), (2, 2, 9))
    grip(gp, LEATHER_D, LEATHER)
    for z in (-3.0, -6.0, -8.5):
        w_ = h.cube((cx - 1, cy - 1, z), (2, 2, 1), inflate=0.25)
        leather(w_, LEATHER, int(z), stitch=False)
    part(3, -13, 4, WOOD, 1, 0.1)
    part(5, -18, 5, WOOD, 2, 0.1)
    part(6, -27, 9, WOOD, 3, 0.1)
    part(4, -29, 2, IRON, 4)
    for z, s_ in ((-13.5, 5), (-18.5, 7), (-22.5, 8), (-27.5, 8)):  # iron bands, with a rim round each
        bd = h.cube((cx - s_ / 2, cy - s_ / 2, z), (s_, s_, 1), inflate=0.1)
        plate(bd, IRON, rivets=False, streak=RUST, seed=int(z))
    # spikes: rings of four, then of the diagonals, set into the thick end, a smaller ring on the middle
    for z in (-20.5, -25.0):
        for d in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            spike_dir(cb, A(cx + d[0] * 3.0, cy + d[1] * 3.0, z), (d[0], d[1], 0), 4, 2, "#c8c4d0", IRON)
    for z in (-22.8,):
        for d in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            spike_dir(cb, A(cx + d[0] * 2.4, cy + d[1] * 2.4, z), (d[0], d[1], 0), 3, 2, "#c8c4d0", IRON)
    for d in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        spike_dir(cb, A(cx + d[0] * 2.0, cy + d[1] * 2.0, -16.0), (d[0], d[1], 0), 3, 1, "#c8c4d0", IRON)
    spike_dir(cb, A(cx, cy, -30.5), (0, 0, -1), 4, 2, "#e0ddea", IRON)
    # a chain looped off the pommel with a skull on its end
    y = hang_chain(cb, cx, cy - 1.0 + dy, 1.0 + dz, 3, 90, IRON_L, 1.6, 0)
    sk = cb.cube((cx - 1.5, y - 3, 1.0 + dz - 1.5), (3, 3, 3), 0.0, (0, 0, 0), None)
    skull_face(sk, EYE)


def wood(c, color=WOOD, seed=0):
    """Knotted, gnarled wood: grain along the club, knots, notches and dark dried blood."""
    toon(c, color)
    rnd = random.Random(seed * 41 + int(c.origin[2] * 3))
    for f in c.faces:
        with paint(f) as p:
            for _ in range(max(1, int(p.w * p.h / 3))):
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                p.rect(x, y, x + 0.25, y + rnd.uniform(0.5, 1.5), shade(color, rnd.choice((0.7, 0.82, 1.15))))
            if p.w >= 3 and p.h >= 3:
                x, y = rnd.uniform(0.5, p.w - 1.5), rnd.uniform(0.5, p.h - 1.5)
                p.ellipse(x, y, x + 1.0, y + 1.0, shade(color, 0.55))  # a knot
                p.rect(x + 0.25, y + 0.25, x + 0.75, y + 0.75, shade(color, 0.4))
                for _ in range(3):  # dried blood
                    bx, by = rnd.uniform(0, p.w - 0.5), rnd.uniform(0, p.h - 0.5)
                    p.rect(bx, by, bx + 0.5, by + rnd.uniform(0.5, 1.5), BLOOD)
    return c


# ------------------------------------------------------------------------------------------ the king
def build():
    # The ogre's frame exactly (monsters.brute): the same proportions, bones, parents and pivots.
    rig = Rig(KEY, head=(6, 6, 6), torso=(12, 13, 7), arm=(5, 17, 5), leg=(5, 13, 5), gap=1, arm_drop=2.5,
              head_fwd=1.5, head_lift=-0.5)
    head(rig)
    torso(rig)
    arms(rig)
    legs(rig)
    rack(rig)
    club(rig)
    return rig.m
