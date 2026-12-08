"""v11.12 boss: Buser, King of the Bafolk - the goat-men's brutish warlord (all art is original).

Built on the same frame as the Bafolk and beast-folk (`monsters.reptile`, fur kind, with its tail bone), so the
same animations drive it: identical bones, parents and pivots. A goat-headed brute with great ridged ram horns, a
shaggy black mane running down his back, a crude jagged crown of iron and bone with a blood-red gem, riveted iron
plate lashed with a cage of bone ribs, skull trophies on chains, spiked bone pauldrons under a ragged fur mantle,
shaggy leggings with iron greaves and cloven hooves, and a colossal double-bladed war axe: a long haft bound in
iron and sinew, a skull pommel, two crescent blades chipped in a hundred wars and a blood-red rune glowing in each.
"""
from __future__ import annotations

import math
import random

import numpy as np

import companions
from modelkit import Bone, shade, mix
from companions import _rot, paint, toon, toon_metal, toon_leather, pixel_shade, hollow, sides, Hand, grip
from monsters import Rig, fur, chain_on

KEY = "buser"

FUR = "#5a4a3a"
FUR_L = "#a89880"
MANE = "#2a1a1a"
HORN = "#d8d0b8"
IRON = "#3a3a44"
IRON_L = "#5c5c68"
RIVET = "#a8a4b0"
RUST = "#6a3a22"
BONE = "#e0d8c0"
DARK = "#120c0c"
LEATHER = "#4a2c1c"
GLOW = "#e0202c"
GLOW_L = "#ff8a70"
GLOW_D = "#6a0c14"
CLEAR = (0, 0, 0, 0)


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


def horn_seg(c, g0, g1):
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, HORN, tip=shade(HORN, 0.62), grad=(g0, g1), span=1.4)
            if f in sides(c):
                y = 0.5
                while y < p.h:  # the growth rings
                    p.rect(0, y, p.w, y + 0.3, shade(HORN, 0.6))
                    y += 1.3
    with paint(c.bottom) as p:
        p.fill(shade(HORN, 0.55))
    return c


def ram_horn(bone, sx, start, scale=1.0):
    """A great ram's horn: sweeping up and out, back past the ear, round and down, its tip curling forward."""
    dirs = [(0.45, 0.9, 0.1), (0.8, 0.45, 0.3), (0.75, -0.1, 0.55), (0.4, -0.7, 0.35), (0.0, -0.85, -0.2), (-0.35, -0.5, -0.7)]
    lens = [3.4, 3.6, 3.6, 3.4, 3.0, 2.8]
    wid = [3.0, 3.0, 2.5, 2.0, 1.5, 1.0]
    pt = np.array(start, float)
    total = sum(lens)
    done = 0.0
    for i, (d, ln, w) in enumerate(zip(dirs, lens, wid)):
        ln *= scale
        dv = np.array([d[0] * sx, d[1], d[2]])
        rot = aim(dv)
        c = bone.cube((pt[0] - w / 2, pt[1] - ln, pt[2] - w / 2), (w, ln, w), 0.18 if i < 5 else 0.0, rot, tuple(pt))
        horn_seg(c, done / total, (done + ln) / total)
        done += ln
        pt = pt + _rot(*rot) @ np.array([0, -ln + 0.4, 0])


def goat_eyes(sk):
    """Slit-pupilled goat eyes burning red under a heavy brow."""
    with paint(sk.front) as p:
        cx = p.w / 2
        for sx in (-1, 1):
            x = cx + sx * 2.0
            p.rect(x - 0.9, 2.3, x + 0.9, 4.1, DARK)
            p.rect(x - 0.7, 2.5, x + 0.7, 3.9, GLOW_D)
            p.rect(x - 0.6, 2.6, x + 0.6, 3.7, GLOW)
            p.rect(x - 0.55, 3.0, x + 0.55, 3.35, DARK)  # the horizontal slit
            p.rect(x - 0.55, 2.6, x - 0.2, 2.85, GLOW_L)


# ------------------------------------------------------------------------------------------ head
def head_gear(rig):
    hd, top = rig.head, rig.top
    sk = rig.skull
    fur(sk, FUR)
    goat_eyes(sk)
    with paint(sk.front) as p:  # a face of lighter fur and a scar across the cheek
        p.line([(0.6, 3.8), (2.2, 5.6)], shade(FUR_L, 1.05), 1)
    # the long goat muzzle: bridge, nose pad, flared nostrils, a lower jaw and a split upper lip
    bridge = hd.cube((-1, top + 3.0, -7.6), (2, 2, 4), 0.05)
    fur(bridge, shade(FUR, 1.1))
    muz = hd.cube((-1.5, top + 0.4, -8.6), (3, 3, 5), 0.0)
    fur(muz, shade(FUR, 1.08))
    with paint(muz.front) as p:
        p.rect(0.3, 0.2, p.w - 0.3, 1.5, "#2a1a1a")  # the nose pad
        p.rect(0.7, 0.5, 1.5, 1.2, DARK).rect(p.w - 1.5, 0.5, p.w - 0.7, 1.2, DARK)  # nostrils
        p.rect(p.w / 2 - 0.15, 1.2, p.w / 2 + 0.15, 2.6, "#2a1a1a")  # the philtrum
        p.rect(0.2, 2.5, p.w - 0.2, 2.85, DARK)
        for x in (0.8, 3.0):  # fangs showing over the lip
            p.poly([(x, 2.7), (x + 0.5, 2.7), (x + 0.25, 3.0)], BONE)
    jaw = hd.cube((-1.5, top - 0.6, -8.0), (3, 1, 4), 0.0)
    fur(jaw, shade(FUR, 0.9))
    with paint(jaw.front) as p:
        x = 0.4
        while x < p.w - 0.4:
            p.poly([(x, 0), (x + 0.45, 0), (x + 0.22, 0.6)], BONE)
            x += 0.9
    with paint(muz.bottom) as p:
        p.rect(0.5, 0.3, p.w - 0.5, p.h - 0.5, "#4a1a1a")
    # heavy brow ridge and cheek tufts
    brow = hd.cube((-3.2, top + 4.6, -4.2), (6, 1, 2), 0.1)
    fur(brow, shade(FUR, 0.78))
    for sx in (-1, 1):
        ch = hd.cube((sx * 3.1 - 0.7, top + 0.8, -3.6), (1.4, 2.6, 2.0), 0.1, (0, sx * 12, 0), (sx * 3.1, top + 2, -2.6))
        tufts(ch, shade(MANE, 1.1), 7 + sx)
    # a goat's beard: a great black plait hanging from the chin
    pt_y = top - 0.4
    for i, (w, ln) in enumerate(((2.4, 2.8), (2.0, 2.6), (1.5, 2.4), (1.0, 2.0))):
        b = hd.cube((-w / 2, pt_y - ln, -7.4 + i * 0.3), (w, ln, w * 0.8), 0.0, (-4 - i * 3, 0, 0), (0, pt_y, -7.2))
        tufts(b, MANE if i % 2 == 0 else shade(MANE, 1.4), 20 + i)
        pt_y -= ln - 0.5
    # long goat ears, flat and ragged, ringed
    for sx in (-1, 1):
        ear = hd.cube((sx * 3.0 - (0 if sx > 0 else 3.4), top + 4.0, -1.0), (3.4, 0.9, 2.2), 0.0, (0, 0, sx * -18), (sx * 3.0, top + 4.4, 0))
        fur(ear, shade(FUR, 0.9))
        with paint(ear.top) as p:
            p.rect(0.4, 0.3, p.w - 0.4, p.h - 0.3, "#8a5a50")
        ring = hd.cube((sx * 5.9 - 0.5, top + 3.2, -0.5), (1, 1, 1), 0.1)
        toon_metal(ring, IRON_L)
    # the great ram horns
    for sx in (-1, 1):
        ram_horn(hd, sx, (sx * 2.3, top + 5.4, -0.4))
    # the mane: shaggy black hair thrown back from the brow, over the nape and down the back
    for k, (y0, z0, w, h, d, inf) in enumerate(((top + 2.4, 0.4, 7.4, 4.6, 3.6, 0.35), (top - 1.2, 1.6, 8.0, 4.0, 3.2, 0.3), (top + 4.6, -1.2, 6.8, 1.4, 3.2, 0.3))):
        m = hd.cube((-w / 2, y0, z0), (w, h, d), inf)
        tufts(m, MANE, 30 + k)
        ragged(m, 1.0, 30 + k)
        with paint(m.front) as p:
            if k == 2:
                p.clear(0, 0, p.w, p.h)
    for sx in (-1, 1):
        sl = hd.cube((sx * 3.5 - 0.9, top - 2.0, -1.8), (1.8, 5, 2.4), 0.1, (0, 0, sx * -6), (sx * 3.5, top + 3, -0.6))
        tufts(sl, MANE, 40 + sx)
        ragged(sl, 1.2, 40 + sx)
    # the crown: a crude band of riveted iron with jagged spikes of iron and bone, a blood-red gem
    band = hd.cube((-3, top + 4.7, -3.6), (6, 1.4, 7.2), 0.5)
    iron(band, seed=3)
    with paint(band.front) as p:
        p.rect(0, 0, p.w, 0.3, IRON_L).rect(0, p.h - 0.3, p.w, p.h, RUST)
    gem = hd.cube((-0.8, top + 4.9, -4.4), (1.6, 1.6, 0.8), 0.15)
    toon(gem, GLOW, light=1.4)
    with paint(gem.front) as p:
        p.rect(0.2, 0.2, p.w - 0.2, p.h - 0.2, GLOW_L).rect(0.5, 0.5, p.w - 0.5, p.h - 0.5, GLOW)
    sp = [(-2.4, -3.0, 2, "i", 8), (-1.0, -3.4, 3, "b", -5), (0.0, -3.5, 2, "i", 0), (1.0, -3.4, 3, "b", 5), (2.4, -3.0, 2, "i", -8),
          (-2.6, 0, 3, "b", 12), (2.6, 0, 3, "b", -12), (-2.0, 3.2, 2, "i", 10), (0, 3.4, 3, "b", 0), (2.0, 3.2, 2, "i", -10)]
    for x, z, ln, kind, tilt in sp:
        if kind == "i":
            spike(hd, (x, top + 6.0, z), ln, (z * 4, 0, -tilt), 1, IRON, RUST)
        else:
            spike(hd, (x, top + 6.0, z), ln, (z * 4, 0, -tilt), 1, BONE, shade(BONE, 0.7))


# ------------------------------------------------------------------------------------------ torso
def torso_gear(rig):
    body, top, lt = rig.body, rig.top, rig.leg_top
    fur(rig.torso, FUR)
    with paint(rig.torso.front) as p:
        p.rect(1.6, 2.0, p.w - 1.6, p.h - 1.0, shade(FUR_L, 0.95))
        for k in range(10):
            x = 1.8 + k * 0.45
            p.rect(x, 2.0 + (k % 3) * 0.7, x + 0.25, 2.8 + (k % 3) * 0.7, shade(FUR_L, 0.8))
    # an iron cuirass, riveted, with a cage of bone ribs lashed across it and a skull at its heart
    cu = body.cube((-4, top - 8, -2.5), (8, 8, 5), 0.45)
    iron(cu, seed=2)
    with paint(cu.front) as p:
        p.rect(0, 0, p.w, 0.7, IRON_L)
        p.rect(p.w / 2 - 0.2, 1.0, p.w / 2 + 0.2, p.h, DARK)
    for k in range(4):
        y = top - 7.4 + k * 1.9
        rb = body.cube((-3.6, y, -3.4), (7.2, 0.9, 1.0), 0.05, (0, 0, 0))
        bone_(rb)
        with paint(rb.front) as p:
            p.rect(0, 0, p.w, 0.25, mix(BONE, "#ffffff", 0.4))
            p.rect(p.w / 2 - 0.4, 0, p.w / 2 + 0.4, p.h, shade(BONE, 0.82))
    ster = body.cube((-0.5, top - 8, -3.9), (1, 8, 0.8), 0.05)
    bone_(ster)
    sk = body.cube((-1.5, top - 6.6, -4.6), (3, 3, 1.4), 0.1)
    skull_face(sk, GLOW)
    for sx in (-1, 1):
        spike(body, (sx * 1.2, top - 4.4, -4.4), 2, (-20, 0, sx * -60), 1, BONE, shade(BONE, 0.7))
    # leather harness straps over the shoulders
    for sx in (-1, 1):
        st = body.cube((sx * 2.2 - 0.6, top - 8.2, -3.0), (1.2, 8.4, 0.9), 0.1, (0, 0, sx * 14), (sx * 2.2, top - 0.4, -2.6))
        toon_leather(st, LEATHER)
    # the belt, an iron-plated skull buckle, and a studded codpiece apron
    belt = body.cube((-4, lt, -2.5), (8, 2, 5), 0.6)
    toon_leather(belt, LEATHER)
    hollow(belt)
    with paint(belt.front) as p:
        for x in (0.4, 1.8, 4.6, 6.0):
            p.rect(x, 0.3, x + 1.0, p.h - 0.3, IRON).rect(x + 0.4, 0.8, x + 0.65, 1.1, RIVET)
    bk = body.cube((-1.6, lt - 0.7, -3.4), (3.2, 3.2, 1.2), 0.1)
    skull_face(bk, GLOW)
    ap = body.cube((-2, lt - 6, -3.0), (4, 6, 0.8), 0.0, (-4, 0, 0), (0, lt, -2.6))
    toon_leather(ap, shade(LEATHER, 0.85))
    with paint(ap.front) as p:
        p.rect(0, 0, p.w, 0.5, IRON)
        for k in range(3):
            p.rect(0.5 + k * 1.2, 1.2, 1.1 + k * 1.2, 5.2, shade(LEATHER, 1.3))
        p.rect(p.w / 2 - 0.4, 3.0, p.w / 2 + 0.4, 3.8, GLOW)
    ragged(ap, 0.8, 1)
    # tassets: hanging iron plates and fur strips over the hips
    for sx in (-1, 1):
        ts = body.cube((sx * 3.5 - 1.5, lt - 5, -2.8), (3, 5, 0.9), 0.0, (-6, 0, sx * 8), (sx * 3.5, lt, -2.4))
        iron(ts, seed=5 + sx)
        fr = body.cube((sx * 4.9 - 0.6, lt - 6.5, -2.6), (1.2, 6.5, 5.2), 0.2, (0, 0, sx * 4), (sx * 4.9, lt, 0))
        tufts(fr, FUR, 50 + sx)
        ragged(fr, 1.5, 50 + sx)
    # skull trophies on chains from the belt
    for sx, n in ((-1, 3), (1, 2)):
        x0 = sx * 3.8
        y = lt
        for k in range(n):
            ln = body.cube((x0 - 0.5, y - 1.8, -3.2), (1, 1.8, 1), 0.0, (0, 0, (k % 2) * 8 - 4), (x0, y, -2.7))
            chain_link(ln, k)
            y -= 1.5
        sk = body.cube((x0 - 1.3, y - 2.6, -4.0), (2.6, 2.6, 2.6), 0.0, (0, sx * 12, sx * 4), (x0, y, -2.7))
        skull_face(sk, GLOW if sx < 0 else None)
    # the fur mantle over both shoulders and down the back: three layers of ragged pelt
    mant = body.cube((-6.5, top - 3.2, -3.4), (13, 3.2, 6.8), 0.3)
    tufts(mant, shade(FUR, 0.82), 3)
    m2 = body.cube((-6.8, top - 0.8, -3.0), (13.6, 1.6, 6.0), 0.3)
    tufts(m2, shade(FUR, 1.2), 4)
    back = body.cube((-5, lt - 3, 2.6), (10, 16, 1.0), 0.2, (5, 0, 0), (0, top - 1, 2.6))
    tufts(back, MANE, 6)
    ragged(back, 2.5, 6)
    for k, x in enumerate((-4.8, 0.0, 4.8)):
        pelt = body.cube((x - 1.6, lt - 1, 3.4), (3.2, 9, 0.9), 0.1, (7, 0, (x / 4.8) * -4), (x, top - 1, 3.4))
        tufts(pelt, shade(FUR, 1.1 + 0.1 * (k % 2)), 60 + k)
        ragged(pelt, 2.0, 60 + k)
    # a necklace of fangs and a ridge of bone spines down the mane
    for k in range(7):
        a = (k - 3) / 3.0
        t = body.cube((a * 3.4 - 0.5, top - 1.6 - 0.9 * (1 - a * a) - 0.8 * abs(a) * 0, -3.7 + 0.5 * a * a), (1, 2, 1), 0.0, (0, 0, a * -15), (a * 3.4, top - 0.4, -3.2))
        bone_(t)
    for k in range(5):
        spike(body, (0, top - 3.0 - k * 2.6, 3.9 + 0.2 * k), 3 - (k > 2), (30, 0, 0), 1, BONE, shade(BONE, 0.7))
    for sx in (-1, 1):  # bone clasps pinning the mantle
        cl = body.cube((sx * 4.8 - 1, top - 4.6, -3.8), (2, 2, 0.9), 0.1)
        skull_face(cl)


# ------------------------------------------------------------------------------------------ limbs
def arm_gear(rig):
    for i, limb in enumerate(rig.arm_l):
        sx = -1 if i == 0 else 1
        b = limb.bone
        fur(rig.arms_c[i], FUR)
        cx = limb.x0 + limb.w / 2
        # a spiked pauldron of iron and bone, rimmed in fur
        pd = b.cube((cx - 2.6, limb.y1 - 3.8, -2.6), (5.2, 4.2, 5.2), 0.1)
        iron(pd, seed=10 + i)
        with paint(pd.top) as p:
            p.rect(0.5, p.h / 2 - 0.25, p.w - 0.5, p.h / 2 + 0.25, RUST)
        rim = b.cube((cx - 2.9, limb.y1 - 4.4, -2.9), (5.8, 1.0, 5.8), 0.05)
        tufts(rim, shade(FUR, 0.8), 70 + i)
        ragged(rim, 0.6, 70 + i)
        for z in (-1.6, 0.0, 1.6):
            spike(b, (cx + sx * 1.0, limb.y1 + 0.4, z), 3 if z == 0 else 2, (z * 12, 0, sx * -26), 1, BONE, shade(BONE, 0.7))
        spike(b, (cx + sx * 2.8, limb.y1 - 2.0, 0), 3, (0, 0, sx * -80), 1, BONE, shade(BONE, 0.7))
        # shaggy fur wrapped round the upper arm and an iron bracer
        wr = b.cube((limb.x0, limb.y1 - 6.4, limb.z0), (3, 2, 3), 0.55)
        tufts(wr, shade(FUR, 1.15), 80 + i)
        ragged(wr, 0.8, 80 + i)
        br = b.cube((limb.x0, limb.y0 + 0.5, limb.z0), (3, 4, 3), 0.45)
        iron(br, seed=12 + i)
        hollow(br)
        with paint(br.front) as p:
            p.rect(0, 0, p.w, 0.4, IRON_L)
            p.rect(p.w / 2 - 0.25, 0.8, p.w / 2 + 0.25, 1.4, GLOW)
        for k in range(3):
            spike(b, (limb.x0 + 0.5 + k * 1.0, limb.y0 + 2.5, limb.z0 - 0.9), 1, (-85, 0, 0), 1, IRON_L, RUST)
        # the great clawed fist
        fist = b.cube((limb.x0, limb.y0 - 1.5, limb.z0), (3, 3, 3), 0.7)
        fur(fist, shade(FUR, 0.9))
        with paint(fist.front) as p:
            for k in range(1, 3):
                p.rect(k * p.w / 3 - 0.1, 0, k * p.w / 3 + 0.1, p.h * 0.6, shade(FUR, 0.6))
        for k in range(3):
            x = limb.x0 + 0.4 + k * 1.1
            spike(b, (x, limb.y0 - 1.6, limb.z0 - 0.4), 2, (-35, 0, 0), 1, BONE, shade(BONE, 0.7))


def leg_gear(rig):
    for i, limb in enumerate(rig.leg_l):
        b = limb.bone
        fur(rig.legs_c[i], FUR)
        # shaggy leggings of long fur, an iron greave and knee-guard with a spike, and a cloven hoof
        th = b.cube((limb.x0, 7.2, limb.z0), (4, 5.8, 4), 0.55)
        tufts(th, shade(FUR, 1.05), 90 + i)
        ragged(th, 1.0, 90 + i)
        hollow(th)
        gr = b.cube((limb.x0 + 0.4, 2.6, limb.z0 - 0.7), (3.2, 5, 1.0), 0.1)
        iron(gr, seed=20 + i)
        kn = b.cube((limb.x0 + 0.6, 7.4, limb.z0 - 1.2), (2.8, 2.8, 1.0), 0.2)
        iron(kn, rivets=False, seed=22 + i)
        spike(b, (limb.x0 + 2, 8.8, limb.z0 - 1.6), 2, (-80, 0, 0), 1, BONE, shade(BONE, 0.7))
        cuff = b.cube((limb.x0, 2.0, limb.z0), (4, 1.6, 4), 0.65)
        tufts(cuff, MANE, 100 + i)
        hollow(cuff)
        ragged(cuff, 0.6, 100 + i)
        hoof = b.cube((limb.x0, 0, limb.z0), (4, 2.2, 4), 0.35)
        for f in hoof.faces:
            with paint(f) as p:
                pixel_shade(p, "#2a2018", span=1.4)
        for k in range(2):  # the split hoof, each half a little forward
            toe = b.cube((limb.x0 + 0.1 + k * 2.0, 0, limb.z0 - 1.6), (1.8, 2.0, 1.8), 0.1)
            for f in toe.faces:
                with paint(f) as p:
                    pixel_shade(p, "#2a2018", span=1.4)
                    if f is toe.front:
                        p.rect(0, 0, p.w, 0.3, "#5a4a3a")


def tail_gear(rig):
    pt = (0, rig.leg_top + 1.5, rig.back + 0.2)
    parts = [(2.6, 3, 2.6, (-40, 0, 0)), (2.2, 2.6, 2.2, (-60, 0, 0)), (3.0, 2.6, 3.0, (-85, 0, 0))]
    chain_on(rig.tail, pt, parts, lambda c, i: tufts(c, MANE if i < 2 else shade(MANE, 1.5), 110 + i))


GLYPH = ["X...X", ".X.X.", "..X..", ".XXX.", "X.X.X", "..X.."]
STEEL = "#8a8c98"


def blade_face(f, flip, seed):
    """One side of a crescent blade: a fan of steel, a bright honed rim, the edge chipped, a rune glowing in red.
    `flip`: the cutting rim is at the bottom of the face (the lower blade) rather than the top."""
    rnd = random.Random(seed)
    with paint(f) as p:
        W, H = p.w, p.h
        fy = (lambda y: y) if flip else (lambda y: H - y)  # fy(0) is the haft end, fy(H) the cutting rim
        pixel_shade(p, STEEL, span=2.4, metal=True)
        for _ in range(9):  # grime, pits and old blood
            x, y = rnd.uniform(0, W), rnd.uniform(0, H)
            p.rect(x, y, x + 0.5, y + 0.5, shade(STEEL, 0.62)).rect(x, y + 0.5, x + 0.25, y + 1.1, mix(GLOW_D, STEEL, 0.4))
        for sd in (0, 1):  # the corners nearest the haft are cut away: the blade fans out from its root
            xs, dx = (0, 1) if sd == 0 else (W, -1)
            p.poly([(xs, fy(0)), (xs + dx * 3.2, fy(0)), (xs, fy(H * 0.5))], CLEAR)
        cx = W / 2
        ey0, ey1 = (-3.2, 2.6) if not flip else (H - 2.6, H + 3.2)  # the concave bite, a bright rim along it
        p.ellipse(cx - W * 0.34 - 0.5, ey0 - 0.5, cx + W * 0.34 + 0.5, ey1 + 0.5, "#eef0fa")
        p.ellipse(cx - W * 0.34, ey0, cx + W * 0.34, ey1, CLEAR)
        for d in (1.3, W - 1.5):  # the horns of the crescent, chipped
            y = fy(H)
            sg = 1 if flip else -1
            p.poly([(d - 0.4, y), (d + 0.4, y), (d, y + sg * 0.9)], CLEAR)
        ry = fy(H * 0.5)  # the rune in a dark etched ring
        p.ellipse(cx - 2.3, ry - 2.3, cx + 2.3, ry + 2.3, GLOW_D)
        p.ellipse(cx - 1.9, ry - 1.9, cx + 1.9, ry + 1.9, DARK)
        cell = 0.5
        for j, row in enumerate(GLYPH):
            for i, ch in enumerate(row):
                if ch == "X":
                    gx, gy = cx - 1.25 + i * cell, ry - 1.5 + j * cell
                    p.rect(gx, gy, gx + cell, gy + cell, GLOW_L if (i + j) % 3 == 0 else GLOW)
        for k in range(3):  # rivets across the root of the blade
            xx = cx - 2.4 + k * 2.4
            p.rect(xx - 0.25, fy(0.8) - 0.25, xx + 0.25, fy(0.8) + 0.25, RIVET)


def war_axe(rig):
    h = Hand(rig, rig.weapon, rig.hx - 0.5)
    x = h.x
    # the haft: black-iron bound wood, long, with a leather grip and a skull pommel at the butt
    haft = h.cube((x - 0.5, 12, -29), (2, 2, 32))
    for f in haft.faces:
        with paint(f) as p:
            pixel_shade(p, "#3a2a20", span=1.6)
            k = 0.5
            while k < p.w:
                p.rect(k, 0, k + 0.3, p.h, "#241810")
                k += 2.2
    for z0, z1 in ((-8, -2.5), (-19, -15)):
        g = h.cube((x - 0.5, 12, z0), (2, 2, z1 - z0), inflate=0.2)
        grip(g, "#2a1810", "#6a3a22")
    for z in (-9, -14, -20.6, -27):
        rg = h.cube((x - 0.5, 12, z), (2, 2, 1), inflate=0.35)
        iron(rg, rivets=False, rust=False, seed=int(z))
    pm = h.cube((x - 1, 11.4, 2.2), (3, 3, 3), rotation=(0, 180, 0), pivot=(x + 0.5, 12.9, 3.7))
    skull_face(pm, GLOW)
    for sx in (-1, 1):
        spike(h.bone, (x + 0.5 + sx * 1.2, 12.9 + h.dy, 3.7 + h.dz), 2, (-20, 0, sx * -70), 1, BONE, shade(BONE, 0.7))
    # the head: a block of riveted iron holding two crescent blades, up and down
    blk = h.cube((x - 1, 10.4, -28.6), (3, 5.2, 6), inflate=0.15)
    iron(blk, seed=1, trim=IRON_L)
    gem = h.cube((x + 1.6, 12, -26.6), (0.4, 2, 2))
    toon(gem, GLOW, light=1.4)
    gem2 = h.cube((x - 1.5, 12, -26.6), (0.4, 2, 2))
    toon(gem2, GLOW, light=1.4)
    for k, (y0, flip) in enumerate(((14.6, False), (3.4, True))):
        bl = h.cube((x, y0, -32.5), (1, 8, 14))
        for f in bl.faces:
            with paint(f) as p:
                pixel_shade(p, STEEL, span=2.2, metal=True)
        blade_face(bl.right, flip, 5 + k)
        blade_face(bl.left, flip, 7 + k)
        for f in (bl.front, bl.back, bl.top, bl.bottom):
            with paint(f) as p:
                p.fill(mix(STEEL, "#ffffff", 0.35))
        rib = h.cube((x - 0.5, y0 + 0.2 if not flip else y0 + 2.8, -26.1), (2, 5, 1.2))
        iron(rib, rivets=False, rust=False, seed=9 + k, color="#4a4a58")
    # bone-white hooked spikes crowning the head, and the spear-point at the front
    spike(h.bone, (x + 0.5, 22.6 + h.dy, -25.5 + h.dz), 4, (0, 0, 0), 1, STEEL, shade(STEEL, 0.6))
    spike(h.bone, (x + 0.5, 3.6 + h.dy, -25.5 + h.dz), 4, (180, 0, 0), 1, STEEL, shade(STEEL, 0.6))
    spike(h.bone, (x + 0.5, 12.9 + h.dy, -29.0 + h.dz), 5, (-90, 0, 0), 1, STEEL, shade(STEEL, 0.6))
    # trophies: a skull hung on a chain and a bunch of braided black hair knotted below the grip
    y = 12.0
    for k in range(2):
        ln = h.cube((x, y - 1.6, -12.6), (1, 1.6, 1))
        chain_link(ln, k)
        y -= 1.3
    sk = h.cube((x - 0.8, y - 2.4, -13.4), (2.6, 2.6, 2.6), rotation=(0, 20, 0), pivot=(x + 0.5, y, -12))
    skull_face(sk, GLOW)
    br = h.cube((x - 0.5, 8.0, -16.8), (2, 4, 1.6))
    tufts(br, MANE, 12)
    ragged(br, 1.0, 12)


def build():
    old = Bone.cube
    Bone.cube = _fit(old)
    try:
        return _build()
    finally:
        Bone.cube = old


def _build():
    # The goat-men's frame exactly (monsters.reptile, fur kind, tail bone): same proportions, bones and pivots.
    rig = Rig(KEY, head=(6, 6, 7), torso=(8, 12, 5), arm=(3, 12, 3), leg=(4, 13, 4), gap=0.6, bones=("tail",), arm_drop=1.5, head_lift=0.5)
    head_gear(rig)
    torso_gear(rig)
    arm_gear(rig)
    leg_gear(rig)
    tail_gear(rig)
    war_axe(rig)
    return rig.m
