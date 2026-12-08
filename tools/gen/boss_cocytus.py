"""v11.11 Floor Guardian: Cocytus, Guardian of the Fifth Floor - the insectoid warrior of living ice (all art is original).

Built on the same frame as `monsters.cocytus` (the same `Rig` call: the same bones, parents and pivots, with the tail
and the second pair of arms), so his animations (idle, walk, attack, tail, lower_arms) and the boss moves drive it.

A four-armed warrior of pale-blue crystalline exoskeleton: a broad thorax over a narrow segmented waist, layered
carapace plates with frost-white edges, rows of ice spikes along the shoulders and back, great hooked mandibles,
glowing pale compound eyes and a tall swept crest; legs plated like an insect's with spurred knees and clawed feet,
and a long segmented tail with a dorsal spike on every segment and an ice spike at its tip. Frost vapour rises from
his shoulders as small crystals. In his upper right hand the Frost God's Halberd, rebuilt grander: a long icy-blue
shaft bound with frost-white rings and a huge crescent blade glowing at its heart; in his lower hands a katana and
a short ice blade.
"""
from __future__ import annotations

import math
import random

import numpy as np

import companions
from modelkit import shade, mix
from companions import paint, toon, toon_metal, pixel_shade, hollow, sides, _rot
from monsters import Rig

KEY = "cocytus"

ICE = "#a8d8f0"      # the carapace (the old model's colour)
ICE_D = "#5a8ab0"    # the deeper plates and joints (the old model's second colour)
DEEP = "#2f5f8c"     # the under-shell, the gaps between plates
FROST = "#e8f8ff"    # the frost-white edges (the old model's highlight)
GLOW = "#bff4ff"     # glowing ice
GLOW_C = "#7fe0ff"   # the glow's halo
WHITE = "#ffffff"
STEEL = "#dfe9f2"    # the katana's steel
HILT = "#1a2a40"
CLEAR = (0, 0, 0, 0)


def _r():
    return companions.R


# ------------------------------------------------------------------------------------------ materials
def shell(c, color=ICE, edge=FROST, seed=0, lines=True, rim=True):
    """Carapace: polished, lit from above, frost-white along its top and side edges, with a few dark seams and glints."""
    toon_metal(c, color)
    rnd = random.Random(seed * 13 + int(c.origin[0] * 7 + c.origin[1] * 5 + c.origin[2] * 3))
    k = _r()
    for f in sides(c):
        with paint(f) as p:
            W, H = p.img.width, p.img.height
            if rim:
                for x in range(W):
                    p.img.putpixel((x, 0), companions.rgba(edge))
                    if H > 3:
                        p.img.putpixel((x, H - 1), companions.rgba(shade(color, 0.55)))
                for y in range(H):
                    p.img.putpixel((0, y), companions.rgba(mix(edge, color, 0.35)))
            if lines and p.w >= 2 and p.h >= 2:
                for _ in range(max(1, int(p.w * p.h / 8))):
                    x, y = rnd.uniform(0.3, p.w - 0.8), rnd.uniform(0.6, p.h - 0.6)
                    p.line([(x, y), (x + rnd.uniform(0.4, 1.2), y + rnd.uniform(-0.3, 0.6))], shade(color, 0.62))
                    p.rect(x, y - 0.25, x + 0.25, y, edge)
    return c


def under(c, color=DEEP, seed=0):
    """The under-shell between plates: dark blue, segmented by fine light rings."""
    toon(c, color)
    for f in sides(c):
        with paint(f) as p:
            y = 1.0
            while y < p.h:
                p.rect(0, y, p.w, y + 0.25, mix(color, FROST, 0.35))
                y += 1.5
    return c


def glow(c, core=GLOW, halo=GLOW_C, facets=False):
    """Glowing ice: a bright core fading to its halo colour at the edges (eyes, the blade's heart, frost vapour)."""
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, core, light=1.0, span=0.8, base=0.6, edge=1.2, dither=False)
            W, H = p.img.width, p.img.height
            for x in range(W):
                for y in (0, H - 1):
                    p.img.putpixel((x, y), companions.rgba(halo))
            for y in range(H):
                for x in (0, W - 1):
                    p.img.putpixel((x, y), companions.rgba(halo))
            if facets and W >= 3 and H >= 3:
                for y in range(1, H - 1, 2):
                    for x in range(1 + (y // 2) % 2, W - 1, 2):
                        p.img.putpixel((x, y), companions.rgba(WHITE))
            elif W >= 2 and H >= 2:
                p.img.putpixel((1 if W > 2 else 0, 1 if H > 2 else 0), companions.rgba(WHITE))
    return c


def crystal(bone, base, length, rot, w=1, d=None, root=ICE_D, tip=FROST, glint=True):
    """An ice spike growing from `base` along +y, turned by `rot` about its foot: deep blue at the root, white at
    the point, its upper corners cut away so it reads as a point."""
    d = d or w
    x, y, z = base
    c = bone.cube((x - w / 2, y, z - d / 2), (w, length, d), 0.0, rot, (x, y, z))
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, root, tip=tip, grad=(1.0, 0.0), span=1.0, base=1.1, edge=0.6, metal=True)
            if f in sides(c):
                if p.w >= 1.5:
                    cut = p.h * 0.35
                    p.clear(0, 0, p.w * 0.3, cut).clear(p.w * 0.7, 0, p.w, cut)
                elif p.img.width >= 2:
                    p.clear(0, 0, p.w / 2, p.h * 0.25)
                if glint:
                    p.rect(p.w * 0.45, p.h * 0.35, p.w * 0.6, p.h * 0.85, WHITE)
    with paint(c.top) as p:
        p.clear().rect(p.w * 0.3, p.h * 0.3, p.w * 0.7, p.h * 0.7, WHITE)
    return c


def chain(bone, start, parts, paint_fn, up=False):
    """Segments end to end from `start`, hanging (or, with `up`, growing): (w, length, d, rot, inflate) each,
    every rotation about the segment's own end. Returns the cubes and the far end."""
    pt = np.array(start, float)
    out = []
    for i, (w, length, d, rot, inf) in enumerate(parts):
        if up:
            c = bone.cube((pt[0] - w / 2, pt[1], pt[2] - d / 2), (w, length, d), inf, rot, tuple(pt))
            step = np.array([0, length - 0.3, 0])
        else:
            c = bone.cube((pt[0] - w / 2, pt[1] - length, pt[2] - d / 2), (w, length, d), inf, rot, tuple(pt))
            step = np.array([0, -length + 0.3, 0])
        paint_fn(c, i)
        out.append(c)
        pt = pt + _rot(*rot) @ step
    return out, pt


def ang(v):
    """The rotation (rx, 0, rz) that turns a box growing along +y to point along `v`."""
    x, y, z = v
    return (math.degrees(math.atan2(-z, math.hypot(x, y))), 0, math.degrees(math.atan2(x, y)))


def beam(bone, start, v, length, w=1, d=1, inflate=0.0):
    """A box growing from `start` along the direction `v`; returns it and its far end."""
    x, y, z = start
    rot = ang(v)
    c = bone.cube((x - w / 2, y, z - d / 2), (w, length, d), inflate, rot, (x, y, z))
    return c, np.array(start, float) + _rot(*rot) @ np.array([0, length - 0.2, 0])


# ------------------------------------------------------------------------------------------ the head
def head(rig):
    hd, sk = rig.head, rig.skull
    top = rig.top  # 27: the head sits on the thorax
    # the skull: an insect's, longer than it is broad, carapace over it and the face plate below
    shell(sk, ICE, seed=1, lines=False)
    with paint(sk.front) as p:
        w, h = p.w, p.h
        p.rect(0, 0, w, 0.5, FROST)
        p.poly([(w / 2 - 0.6, 0), (w / 2 + 0.6, 0), (w / 2 + 0.3, h * 0.7), (w / 2 - 0.3, h * 0.7)], ICE_D)  # the ridge
        p.rect(w / 2 - 0.15, 0.2, w / 2 + 0.15, h * 0.65, FROST)
        p.rect(1.2, h - 2.2, w - 1.2, h, DEEP)  # the mouth behind the mandibles
        p.rect(w / 2 - 1.6, h - 1.2, w / 2 + 1.6, h - 0.9, ICE_D)
        for k in (-1, 1):  # the small inner jaws
            p.poly([(w / 2 + k * 1.5, h - 2.0), (w / 2 + k * 0.4, h - 2.0), (w / 2 + k * 0.5, h - 0.8)], FROST)
        p.poly([(0.6, 1.6), (2.6, 2.2), (2.6, 2.6), (0.6, 2.4)], DEEP).poly([(w - 0.6, 1.6), (w - 2.6, 2.2), (w - 2.6, 2.6), (w - 0.6, 2.4)], DEEP)
    for f in (sk.left, sk.right):
        with paint(f) as p:
            p.line([(0.5, 2.5), (p.w - 1, 1.5)], DEEP).line([(0.5, 4.5), (p.w - 2, 3.5)], ICE_D)
    with paint(sk.top) as p:
        p.rect(p.w / 2 - 0.4, 0, p.w / 2 + 0.4, p.h, ICE_D)
    with paint(sk.back) as p:  # the back of the head: overlapping plates down to the neck
        for k in range(3):
            y = 1.2 + k * 2.0
            p.poly([(0.4, y), (p.w - 0.4, y), (p.w - 1.2, y + 1.4), (1.2, y + 1.4)], shade(ICE, 0.85))
            p.line([(0.4, y), (p.w - 0.4, y)], FROST)
        p.rect(p.w / 2 - 0.2, 0, p.w / 2 + 0.2, p.h, ICE_D)
    # the brow: a frost-edged plate jutting over the eyes
    brow = hd.cube((-3.5, top + 4.8, -4.6), (7, 1, 3), 0.15, (-8, 0, 0), (0, top + 5.3, -3))
    shell(brow, ICE_D, seed=2)
    # the compound eyes: two great glowing domes at the corners of the face
    for sx in (-1, 1):
        e = hd.cube((sx * 2.6 - 1, top + 2.8, -4.5), (2, 2, 2), 0.15)
        glow(e, GLOW, GLOW_C)
        for f in (e.front, e.left if sx > 0 else e.right):
            with paint(f) as p:
                p.rect(p.w * 0.25, p.h * 0.25, p.w * 0.5, p.h * 0.5, WHITE)
                p.rect(p.w * 0.6, p.h * 0.6, p.w * 0.85, p.h * 0.85, mix(GLOW, WHITE, 0.6))
    # the cheek plates over the hinge of the jaws
    for sx in (-1, 1):
        ch = hd.cube((sx * 3.3 - 0.5, top + 0.3, -4.2), (1, 3, 4), 0.2, (0, 0, sx * 8), (sx * 3.3, top + 3, -2))
        shell(ch, ICE_D, seed=3 + sx)
    # the mandibles: great curved pincers - a thick base sweeping down, out and forward from the corners of the
    # mouth, a hooked blade turning in, toothed along its inner edge and white at the point
    for sx in (-1, 1):
        base, mid = beam(hd, (sx * 2.4, top + 1.3, -3.8), (sx * 0.5, -0.3, -0.85), 3, 2, 1, 0.1)
        for f in base.faces:
            with paint(f) as p:
                pixel_shade(p, ICE_D, tip=ICE, grad=(0.0, 1.0), span=1.4, base=1.0, metal=True)
                if f in sides(base):
                    p.rect(0, 0, p.w, 0.3, FROST)
        hook, end = beam(hd, tuple(mid), (-sx * 0.8, -0.15, -0.55), 3, 1, 1, 0.08)
        for f in hook.faces:
            with paint(f) as p:
                pixel_shade(p, ICE, tip=WHITE, grad=(0.1, 1.0), span=1.2, base=1.0, metal=True)
                if f in sides(hook):
                    p.clear(0, p.h * 0.75, p.w * 0.4, p.h)
        for k in range(2):  # teeth on the inner edge
            t, _ = beam(hd, tuple(mid + (end - mid) * (0.3 + 0.35 * k)), (-sx * 0.3, 0.2, 0.9), 1, 1, 1, -0.25)
            toon_metal(t, WHITE)
    # palps hanging under the jaws
    for sx in (-1, 1):
        pl = hd.cube((sx * 1.2 - 0.5, top - 1.6, -4.3), (1, 2, 1), -0.1, (12, 0, sx * -8), (sx * 1.2, top + 0.4, -3.8))
        shell(pl, ICE_D, seed=7, rim=False)
    # the crest: a tall blade of ice swept back over the head, frost-white along its edge, and two horns beside it
    def crest_paint(c, i):
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, ICE, tip=FROST, grad=(i / 3, (i + 1) / 3), span=1.6, base=1.0, metal=True)
                if f in sides(c):
                    p.rect(0, 0, p.w, 0.35, FROST)
        with paint(c.right) as p:
            p.line([(0.4, p.h - 0.4), (p.w - 0.6, 0.6)], ICE_D)
        with paint(c.left) as p:
            p.line([(0.6, 0.6), (p.w - 0.4, p.h - 0.4)], ICE_D)
    chain(hd, (0, top + 6.6, -1.6), [(1, 3, 5, (-28, 0, 0), 0.1), (1, 3, 4, (-48, 0, 0), 0.05), (1, 3, 3, (-72, 0, 0), 0.0)],
          crest_paint, up=True)
    for k, z in enumerate((-2.6, 0.6, 3.0)):  # the crest's glowing teeth along its front edge
        g = hd.cube((-0.5, top + 6.4 + (2 - k) * 0.4, z - 0.5), (1, 1, 1), -0.1, (45, 0, 0), (0, top + 6.9, z))
        glow(g)
    for sx in (-1, 1):
        crystal(hd, (sx * 2.9, top + 6.2, -1.0), 5, (-32, 0, sx * 28), 1, 2, ICE_D, FROST)
        crystal(hd, (sx * 3.4, top + 4.6, 1.8), 3, (-55, 0, sx * 50), 1, 1, ICE_D, FROST)


# ------------------------------------------------------------------------------------------ the body
def body(rig):
    b = rig.body
    top, lt = rig.top, rig.leg_top  # 27, 14
    # the thorax: the rig's torso made the broad chest of an insect, over a narrow waist
    th = rig.torso
    th.__init__((-4.5, 19.0, -3.0), (9, 8, 6), 0.0, None, None, th.res)
    th.bone = "body"
    under(th, DEEP)
    waist = b.cube((-3, 15, -2), (6, 4, 4))
    under(waist, DEEP, 1)
    for y in (15.5, 17.3):  # the waist's rings of shell
        r = b.cube((-3, y, -2), (6, 1, 4), 0.35)
        shell(r, ICE_D, seed=int(y), lines=False)
        hollow(r)
    pelvis = b.cube((-4, 13, -2.5), (8, 3, 5), 0.15)
    shell(pelvis, ICE, seed=4)
    with paint(pelvis.front) as p:
        p.poly([(p.w / 2 - 1.2, 0), (p.w / 2 + 1.2, 0), (p.w / 2, p.h)], ICE_D).rect(p.w / 2 - 0.15, 0, p.w / 2 + 0.15, p.h * 0.8, FROST)
    # the breastplates: two pectoral plates, a keel down the middle and the lower ribs
    for sx in (-1, 1):
        pc = b.cube((0.25 if sx > 0 else -4.25, 20.6, -3.7), (4, 6, 1), 0.15, (0, sx * -10, 0), (sx * 0.25, 23, -3.2))
        shell(pc, ICE, seed=10 + sx)
        with paint(pc.front) as p:
            for k in range(3):
                y = 1.5 + k * 1.5
                p.line([(0.3, y), (p.w - 0.4, y - 0.6)] if sx > 0 else [(0.4, y - 0.6), (p.w - 0.3, y)], ICE_D)
    keel = b.cube((-0.5, 19.6, -4.1), (1, 6, 1), 0.1)
    shell(keel, FROST, seed=12)
    with paint(keel.front) as p:
        p.rect(p.w / 2 - 0.2, 1.0, p.w / 2 + 0.2, p.h - 1.0, GLOW_C)
    for k, y in enumerate((19.0, 17.6)):  # the lower ribs, over the top of the waist
        rib = b.cube((-3.5 + k * 0.5, y, -3.4 + k * 0.6), (7 - k, 1, 1), 0.1)
        shell(rib, ICE_D, seed=13 + k, lines=False)
    # the gorget: a collar of plates round the neck
    gor = b.cube((-3.5, 25.6, -2.6), (7, 2, 5), 0.35)
    shell(gor, ICE_D, seed=14)
    hollow(gor)
    neck = b.cube((-1.5, 26, -1.5), (3, 2, 3))
    under(neck, DEEP, 2)
    # the back: a domed carapace in two layers, and the ice spikes along it
    for k, (w, h, z, inf) in enumerate(((9, 7, 2.6, 0.2), (7, 5, 3.4, 0.1))):
        bk = b.cube((-w / 2, 19.6 + k * 1.2, z), (w, h, 1), inf, (-6, 0, 0), (0, 26, z))
        shell(bk, ICE if k == 0 else ICE_D, seed=15 + k)
        with paint(bk.back) as p:
            p.rect(p.w / 2 - 0.2, 0.3, p.w / 2 + 0.2, p.h - 0.3, FROST if k else ICE_D)
    for sx in (-1, 1):
        for k, (y, ln) in enumerate(((25.4, 4), (23.4, 5), (21.4, 3))):
            crystal(b, (sx * 2.2, y, 3.9), ln, (-62 + k * 6, 0, sx * 18), 1, 1, ICE_D, FROST)
    for y, ln in ((24.2, 3), (21.8, 4)):
        crystal(b, (0, y, 4.4), ln, (-70, 0, 0), 1, 1, ICE_D, FROST)
    # the faulds: shell plates hanging from the pelvis before and at the sides, flaring a little
    for sx in (-1, 1):
        fd = b.cube((sx * 2.1 - 1.5, 10.4, -3.2), (3, 3, 1), 0.1, (-10, 0, 0), (sx * 2.1, 13.4, -2.7))
        shell(fd, ICE, seed=20 + sx)
        sd = b.cube((sx * 4.2 - 0.5, 10.6, -2), (1, 3, 4), 0.1, (0, 0, -sx * 10), (sx * 4.2, 13.6, 0))
        shell(sd, ICE_D, seed=22 + sx)
    # a frost-white rope at the waist, a warrior's sash, with two paper streamers
    rope = b.cube((-3, 18.3, -2), (6, 1, 4), 0.55)
    toon(rope, FROST)
    for f in sides(rope):
        with paint(f) as p:
            for x in range(0, p.img.width, 2):
                p.line([(x / _r(), p.h), (x / _r() + 0.5, 0)], shade(FROST, 0.8))
    hollow(rope)
    for k, x in enumerate((-1.4, 0.6)):
        st = b.cube((x, 15.3, -2.7), (1, 3, 1), -0.2, (0, 0, (-6, 8)[k]), (x + 0.5, 18.3, -2.7))
        toon(st, WHITE)
        with paint(st.front) as p:
            p.rect(0, 1, p.w * 0.6, 1.25, ICE_D).rect(p.w * 0.4, 2, p.w, 2.25, ICE_D)
    # frost vapour: small crystals rising from the shoulders, drifting apart as they rise (floating on purpose)
    for sx in (-1, 1):
        for k, (dx, y, z, s) in enumerate(((0.4, 31.6, -0.6, 2), (1.6, 33.4, 0.8, 1), (-0.4, 35.2, 0.0, 1), (1.0, 37.0, -1.0, 1))):
            v = b.cube((sx * (6 + dx) - 0.5, y, z - 0.5), (1, s, 1), -0.05 * k, (0, 45, sx * 20), (sx * (6 + dx), y + s / 2, z))
            glow(v, GLOW if k < 2 else FROST, GLOW_C)


# ------------------------------------------------------------------------------------------ the arms
def arms(rig):
    for limb, sx in zip(rig.arm_l, (-1, 1)):
        bone, x0, w, z0, d, y0, y1 = limb.bone, limb.x0, limb.w, limb.z0, limb.d, limb.y0, limb.y1
        cx = x0 + w / 2
        out = x0 + (w if sx > 0 else 0)  # the outer side
        under(rig.arms_c[(sx + 1) // 2], DEEP, 3)
        up = bone.cube((x0, 20, z0), (w, 5, d), 0.3)  # the upper arm's shell
        shell(up, ICE, seed=30 + sx)
        fa = bone.cube((x0, 14.6, z0), (w, 4, d), 0.4)  # the forearm's guard, flaring at the wrist
        shell(fa, ICE, seed=32 + sx)
        with paint(fa.front) as p:
            p.poly([(0.4, p.h - 0.3), (p.w - 0.4, p.h - 0.3), (p.w / 2, 0.8)], ICE_D)
        cuff = bone.cube((x0, 14.2, z0), (w, 1, d), 0.6)
        shell(cuff, FROST, seed=34, lines=False)
        hollow(cuff)
        elbow = bone.cube((x0, 18.6, z0), (w, 1, d), 0.45)
        shell(elbow, ICE_D, seed=35, lines=False)
        crystal(bone, (cx, 19.2, z0 + d), 3, (-105, 0, 0), 1, 1)  # the elbow spike, pointing back
        crystal(bone, (out, 16.4, 0.0), 3, (-30, 0, sx * 65), 1, 1)  # a fin of ice on the forearm
        # the pauldrons: three plates stepping down the shoulder, the top one crowned with ice spikes
        for i in range(3):
            y = 25.4 - i * 1.5
            pd = bone.cube((x0 - 1 + (0.4 if i else 0) * (1 if sx < 0 else 0), y, z0 - 1), (5 - (1 if i else 0), 2, d + 2), 0.2 + 0.08 * (2 - i),
                           (0, 0, sx * (14 + i * 10)), (cx, y + 2, 0))
            shell(pd, ICE if i != 1 else ICE_D, seed=36 + i)
        for k, (dz, ln, lean) in enumerate(((-1.0, 3, 25), (0.3, 5, 35), (1.6, 3, 45))):
            crystal(bone, (cx + sx * 0.6, 27.6, dz), ln, (-12 + k * 12, 0, sx * lean), 1, 1, ICE_D, FROST)
        # the hand: three claws
        for k in range(3):
            x = x0 + (k + 0.5) * w / 3 - 0.5
            c = bone.cube((x, y0 - 1.6, z0 - 0.4), (1, 2, 1), -0.1, (-20, 0, 0), (x + 0.5, y0, z0))
            for f in c.faces:
                with paint(f) as p:
                    pixel_shade(p, ICE_D, tip=FROST, grad=(0.0, 1.0), span=1.2, metal=True)


def lower_arms(rig):
    """The second pair of arms, below the first: from under the breastplates, down and forward, the forearms held
    out before him; a katana in the right hand, a short ice blade in the left."""
    for bone, sx in ((rig.rarm2, -1), (rig.larm2, 1)):
        start = (sx * 3.3, 20.6, -3.0)
        ball = bone.cube((start[0] - 1, start[1] - 1, start[2] - 1), (2, 2, 2), 0.2)
        shell(ball, ICE_D, seed=40, lines=False)

        def seg_paint(c, i):
            under(c, DEEP, 41 + i)
        segs, hand = chain(bone, start, [(2, 5, 2, (-22, 0, -sx * 16), 0.0), (2, 4, 2, (-92, 0, -sx * 8), 0.0)], seg_paint)
        for i, c in enumerate(segs):  # a shell plate over each segment
            g = bone.cube(c.origin, c.size, 0.3, c.rotation, c.pivot)
            shell(g, ICE, seed=43 + i)
        elbow = np.array(segs[1].pivot)
        crystal(bone, tuple(elbow + np.array([0, 0.4, 0.6])), 2, (-150, 0, sx * 10), 1, 1)
        # the claws, closed round the hilt
        for k, dx in enumerate((-0.6, 0.6)):
            cl = bone.cube((hand[0] + dx - 0.5, hand[1] - 1.2, hand[2] - 0.8), (1, 2, 1), -0.1, (-30, 0, 0), (hand[0] + dx, hand[1], hand[2]))
            toon_metal(cl, FROST)
        hx, hy, hz = hand
        lean = (12, 0, sx * 38)  # the blade held up and out, away from the body
        if sx < 0:
            katana_(bone, (hx, hy, hz - 0.6), lean, 13)
        else:
            ice_blade(bone, (hx, hy, hz - 0.6), lean, 7)


def katana_(bone, at, rot, length):
    """A katana: a dark corded grip, a round guard, a long white-steel blade with a frost-blue edge, pointing along
    `rot` from the hand."""
    x, y, z = at
    g = bone.cube((x - 0.5, y - 2.5, z - 0.5), (1, 4, 1), 0.1, rot, (x, y, z))
    for f in g.faces:
        with paint(f) as p:
            p.fill(HILT)
            for k in range(0, p.img.height, 3):
                p.rect(0, k / _r(), p.w, k / _r() + 0.25, FROST)
    pm = bone.cube((x - 0.5, y - 3.2, z - 0.5), (1, 1, 1), 0.25, rot, (x, y, z))
    toon_metal(pm, ICE_D)
    gd = bone.cube((x - 1.5, y + 1.5, z - 1.5), (3, 1, 3), -0.1, rot, (x, y, z))  # the tsuba
    toon_metal(gd, ICE_D, FROST)
    hb = bone.cube((x - 0.5, y + 2.3, z - 0.5), (1, 1, 1), 0.05, rot, (x, y, z))
    toon_metal(hb, FROST)
    bl = bone.cube((x - 0.5, y + 2.6, z - 1.0), (1, length, 2), -0.2, rot, (x, y, z))
    for f in bl.faces:
        with paint(f) as p:
            p.vgrad(mix(STEEL, WHITE, 0.4), shade(STEEL, 0.85))
            if f is bl.right or f is bl.left:
                p.rect(0, 0, p.w * 0.35, p.h, GLOW_C)  # the edge
                p.rect(p.w * 0.35, 0, p.w * 0.45, p.h, WHITE)
                p.rect(p.w * 0.65, 0, p.w * 0.8, p.h, shade(STEEL, 0.7))  # the hamon
    tip = bone.cube((x - 0.5, y + 2.6 + length - 0.2, z - 0.7), (1, 2, 1), -0.2, (rot[0] - 12, rot[1], rot[2]), (x, y, z))
    for f in tip.faces:
        with paint(f) as p:
            p.vgrad(WHITE, STEEL)
            if f in sides(tip):
                p.clear(0, 0, p.w * 0.5, p.h * 0.5)


def ice_blade(bone, at, rot, length):
    """A short blade of clear glowing ice with a frost-bound grip."""
    x, y, z = at
    g = bone.cube((x - 0.5, y - 2.0, z - 0.5), (1, 3, 1), 0.1, rot, (x, y, z))
    toon(g, DEEP)
    gd = bone.cube((x - 1.0, y + 1.0, z - 1.0), (2, 1, 2), 0.0, rot, (x, y, z))
    toon_metal(gd, FROST)
    bl = bone.cube((x - 0.5, y + 2.0, z - 1.0), (1, length, 2), -0.15, rot, (x, y, z))
    glow(bl, GLOW, GLOW_C)
    with paint(bl.right) as p:
        p.rect(p.w * 0.45, 0, p.w * 0.55, p.h, WHITE)
    with paint(bl.left) as p:
        p.rect(p.w * 0.45, 0, p.w * 0.55, p.h, WHITE)
    crystal(bone, (x, y + 1.6 + length, z), 2, rot, 1, 1, GLOW_C, WHITE, glint=False)


# ------------------------------------------------------------------------------------------ the legs
def legs(rig):
    for limb, sx in zip(rig.leg_l, (-1, 1)):
        bone, x0, w, z0, d = limb.bone, limb.x0, limb.w, limb.z0, limb.d
        cx = x0 + w / 2
        under(rig.legs_c[(sx + 1) // 2], DEEP, 50)
        thigh = bone.cube((x0, 8, z0), (w, 5, d), 0.3)
        shell(thigh, ICE, seed=51 + sx)
        knee = bone.cube((x0 + 0.5, 6.0, z0 - 0.8), (3, 3, 1), 0.25, (-8, 0, 0), (cx, 7.5, z0))
        shell(knee, ICE_D, seed=53)
        crystal(bone, (cx, 7.8, z0 - 1.1), 3, (62, 0, 0), 1, 1)  # the knee spike, forward and up
        shin = bone.cube((x0, 1.4, z0), (w, 5, d), 0.35)
        shell(shin, ICE, seed=54 + sx)
        with paint(shin.front) as p:
            p.poly([(0.3, 0.2), (p.w - 0.3, 0.2), (p.w / 2, p.h - 0.4)], ICE_D).rect(p.w / 2 - 0.15, 0.4, p.w / 2 + 0.15, p.h - 1, FROST)
        crystal(bone, (cx, 4.2, z0 + d), 3, (-118, 0, 0), 1, 1)  # the spur at the back of the shin
        foot = bone.cube((x0, 0, z0 - 0.6), (w, 1, d), 0.2)
        shell(foot, ICE_D, seed=56, lines=False)
        for k in range(3):  # three claws forward, white at the point
            x = x0 + 0.5 + k * 1.25
            c = bone.cube((x - 0.5, 0, z0 - 3.2), (1, 1, 3), -0.05, (0, (k - 1) * -12, 0), (x, 0.5, z0 - 0.4))
            for f in c.faces:
                with paint(f) as p:
                    pixel_shade(p, ICE_D, span=1.0, metal=True)
                    if f in (c.right, c.left, c.top):
                        if f is c.top:
                            p.rect(0, 0, p.w, 1.0, FROST)
                        else:
                            p.rect(0, 0, 1.0, p.h, FROST) if f is c.right else p.rect(p.w - 1.0, 0, p.w, p.h, FROST)
        heel = bone.cube((cx - 0.5, 0, z0 + d - 0.4), (1, 1, 2), -0.05)
        toon_metal(heel, FROST)


# ------------------------------------------------------------------------------------------ the tail
def tail(rig):
    """A long tail of shell rings, sweeping back and down and lifting at its end, a spike on every ring and a
    glowing ice spike at its tip."""
    bone = rig.tail
    start = (0, rig.leg_top + 1.4, rig.back + 0.4)
    rots = [48, 58, 70, 84, 96, 106, 114]
    sizes = [(4, 4, 4), (4, 4, 3), (3, 4, 3), (3, 4, 3), (3, 3, 2), (2, 3, 2), (2, 3, 2)]
    parts = [(w, l, d, (rx, 0, 0), 0.0) for (w, l, d), rx in zip(sizes, rots)]

    def seg(c, i):
        shell(c, ICE if i % 2 == 0 else ICE_D, seed=60 + i, lines=i % 2 == 0)
        with paint(c.back) as p:  # the top of the tail (its back face, turned up)
            p.rect(p.w / 2 - 0.2, 0, p.w / 2 + 0.2, p.h, FROST)
    segs, end = chain(bone, start, parts, seg)
    for i, c in enumerate(segs):
        if i < 6:  # a spike on each ring, rising from its top
            rx = c.rotation[0]
            d = c.size[2]
            mid = np.array(c.pivot) + _rot(rx, 0, 0) @ np.array([0, -c.size[1] * 0.45, d / 2])
            crystal(bone, tuple(mid), 3 if i < 4 else 2, (rx - 120, 0, 0), 1, 1)
    # the tip: a long glowing spike of ice and two barbs
    crystal(bone, tuple(end), 5, (rots[-1] + 180, 0, 0), 2, 1, GLOW_C, WHITE)
    for sx in (-1, 1):
        crystal(bone, tuple(end), 3, (rots[-1] + 180, 0, sx * 40), 1, 1, ICE_D, FROST)


# ------------------------------------------------------------------------------------------ the halberd
def halberd(rig):
    """The Frost God's Halberd: a long shaft of deep ice bound with frost-white rings, a huge crescent blade glowing
    at its heart, a spear point, a hooked back spike and a frost tassel."""
    x = rig.hx  # -6: the shaft runs up before the fist
    z = -2.5
    # its own bone under the weapon bone, held leaning forward from the fist so the blade stands out before him
    wb = rig.m.bone("halberd", (x, rig.hy, z), parent="weapon", rotation=(16, 0, 0))
    y0, y1 = 1.0, 34.0
    shaft = wb.cube((x - 0.5, y0, z - 0.5), (1, int(y1 - y0), 1), 0.12)
    for f in shaft.faces:
        with paint(f) as p:
            pixel_shade(p, ICE_D, span=1.0, base=1.2, metal=True)
            if f in sides(shaft):
                for k in range(2, int(p.h), 3):  # a spiral of frost and a glowing rune line
                    p.line([(0, p.h - k), (p.w, p.h - k - 1.2)], FROST)
                p.rect(p.w / 2 - 0.12, 0, p.w / 2 + 0.12, p.h, DEEP)
    for y, h, inf, col in ((1.0, 1, 0.4, FROST), (12.0, 1, 0.3, FROST), (16.8, 1, 0.3, FROST), (25.0, 1, 0.35, FROST), (26.4, 2, 0.45, ICE), (28.8, 1, 0.5, FROST)):
        r = wb.cube((x - 0.5, y, z - 0.5), (1, h, 1), inf)
        shell(r, col, seed=int(y), lines=False)
    grip = wb.cube((x - 0.5, 13.0, z - 0.5), (1, 4, 1), 0.22)
    for f in grip.faces:
        with paint(f) as p:
            p.fill(HILT)
            for k in range(0, p.img.width + p.img.height, 3):
                p.line([(k / _r(), 0), (k / _r() - p.h, p.h)], ICE_D)
    crystal(wb, (x, y0 + 0.2, z), 2, (180, 0, 0), 1, 1, ICE_D, FROST)
    # the crescent: a ring of blade segments, thick at the middle and thin at the horns, its outer edge glowing
    cy, r = 31.0, 7.5
    angles = [-72, -48, -24, 0, 24, 48, 72]
    widths = [2, 3, 4, 4, 4, 3, 2]
    for th, rw in zip(angles, widths):
        c = wb.cube((x - 0.5, cy - 2, z - r), (1, 4, rw), 0.02, (-th, 0, 0), (x, cy, z))
        for f in c.faces:
            with paint(f) as p:
                if f is c.right or f is c.left:
                    # across the blade: the glowing edge at the front, ice to deep blue towards the shaft
                    p.hgrad(GLOW, ICE) if f is c.left else p.hgrad(ICE, GLOW)
                    W = p.w
                    edge_x = (0, 0.5) if f is c.right else (W - 0.5, W)
                    p.rect(edge_x[0], 0, edge_x[1], p.h, WHITE)
                    inner = (W - 0.5, W) if f is c.right else (0, 0.5)
                    p.rect(inner[0], 0, inner[1], p.h, ICE_D)
                    p.rect(0, p.h / 2 - 0.12, W, p.h / 2 + 0.12, mix(GLOW, ICE, 0.3))
                else:
                    pixel_shade(p, ICE, span=1.0, base=1.0, metal=True)
    for sx in (-1, 1):  # the horns of the crescent, curling back
        th = sx * 80
        hp = np.array([x, cy, z]) + np.array([0, math.sin(math.radians(th)), -math.cos(math.radians(th))]) * (r - 0.5)
        crystal(wb, tuple(hp), 3, (-90 + sx * 18, 0, 0), 1, 1, ICE, WHITE)
    # the web joining the crescent to the shaft: a plate of clear ice with a glowing snowflake
    web = wb.cube((x - 0.5, 28.5, z - 4.0), (1, 5, 4), -0.05)
    for f in web.faces:
        with paint(f) as p:
            pixel_shade(p, ICE, light=0.3, span=1.0, base=1.0, metal=True)
            if f is web.right or f is web.left:
                cx_, cy_ = p.w / 2, p.h / 2
                for a in range(0, 180, 60):
                    dx, dy = math.cos(math.radians(a)) * 1.4, math.sin(math.radians(a)) * 1.4
                    p.line([(cx_ - dx, cy_ - dy), (cx_ + dx, cy_ + dy)], GLOW)
                p.rect(cx_ - 0.25, cy_ - 0.25, cx_ + 0.25, cy_ + 0.25, WHITE)
                p.outline(ICE_D)
    # the spear point and the hooked back spike
    sp = wb.cube((x - 0.5, y1, z - 1.0), (1, 4, 2), 0.0)
    for f in sp.faces:
        with paint(f) as p:
            pixel_shade(p, GLOW, tip=WHITE, grad=(1.0, 0.0), span=1.0, base=0.8, metal=True)
            if f in sides(sp):
                p.clear(0, 0, p.w * 0.3, p.h * 0.45).clear(p.w * 0.7, 0, p.w, p.h * 0.45)
                p.rect(p.w * 0.45, 0.6, p.w * 0.55, p.h, WHITE)
    crystal(wb, (x, y1 + 3.4, z), 2, (0, 0, 0), 1, 1, GLOW_C, WHITE, glint=False)
    _, hook_end = chain(wb, (x, 31.0, z + 0.3), [(1, 3, 1, (-90, 0, 0), 0.05)], lambda c, i: shell(c, ICE_D, lines=False), up=True)
    crystal(wb, tuple(hook_end), 2, (-150, 0, 0), 1, 1, ICE_D, FROST)
    # a frost tassel hanging from the collar, white strands ending in small ice drops
    for k, dz in enumerate((-0.3, 0.5)):
        t = wb.cube((x - 0.5 + (0.4 if k else -0.4), 22.0, z + dz - 0.5), (1, 4, 1), -0.25, (k * 10 - 5, 0, (k * 2 - 1) * 8), (x, 26.0, z))
        for f in t.faces:
            with paint(f) as p:
                p.vgrad(WHITE, GLOW_C)


def build():
    rig = Rig("cocytus", head=(7, 7, 8), torso=(9, 13, 6), arm=(3, 13, 3), leg=(4, 14, 4), gap=0.6, bones=("tail", "arms2"), arm_drop=2)
    head(rig)
    body(rig)
    arms(rig)
    lower_arms(rig)
    legs(rig)
    tail(rig)
    halberd(rig)
    return rig.m
