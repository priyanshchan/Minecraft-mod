"""v11.4 world boss: Garmr, the Three-Headed Hound of the Abyss (all art is original).

A colossal hellhound risen from the abyss: three heads on three thick necks, each with burning ember eyes under a
heavy brow, swept-back horns of soot and bone, and open fanged jaws with fire in the throat; a heavy, muscular body
of soot-black hide split by smouldering cracks that glow orange; a mane of flame-shaped dark-red fur running up the
necks and along the shoulders; bony ridges down the spine; spiked iron collars round each neck with broken chain
links hanging from them; great clawed paws; and a long tail sweeping up to a burning tip.

Built on the frame of `hellhound` (monsters.quadruped, kind "dog"): the same bones, parents, pivots and the tail's
rest rotation (root, body, head, leg0-leg3, tail), so the hellhound's animations drive it. The middle head rides the
template's head bone; two added bones, `headRight` and `headLeft`, children of `head`, carry the outer heads, turned
outward. Glow is painted, as in monsters.py: ember and ember-gold texels (eyes, mouths, cracks, tail fire).
Scaled about 3.0x in game. Painting is done in model units so it holds at any of the art styles' resolutions.
"""
from __future__ import annotations

import math
import random

import numpy as np

import companions
from modelkit import Model, shade, mix, rgba, round_off
from companions import paint, toon, toon_metal, pixel_shade, hollow, sides, _rot
from monsters import flame

KEY = "garmr"

# ------------------------------------------------------------------------------------------ palette
HIDE = "#16100e"       # soot-black hide
HIDE_L = "#2e2420"     # its lit mottling, so the muscles read
EMBER = "#ff6a1a"
EMBER_L = "#ffc46a"
EMBER_D = "#7a2410"
CRACK_RIM = "#3a120a"
FUR_D = "#5a1410"
FUR = "#a32a14"
IRON = "#2c2a30"
IRON_L = "#55525c"
RIVET = "#9a96a2"
BONE = "#d8cfb4"
BONE_D = shade(BONE, 0.62)
MOUTH = "#1a0606"
CLEAR = (0, 0, 0, 0)


def _r():
    return companions.R


# ------------------------------------------------------------------------------------------ segments
def upseg(bone, base, w, length, d, rot, inflate=0.0):
    """A box standing on `base` (its bottom centre), turned about that point; returns it and its far end."""
    b = np.array(base, float)
    c = bone.cube((b[0] - w / 2, b[1], b[2] - d / 2), (w, length, d), inflate, rot, tuple(b))
    return c, b + _rot(*rot) @ np.array([0, length - 0.3, 0])


def downseg(bone, top, w, length, d, rot, inflate=0.0):
    """A box hanging from `top` (its top centre), turned about that point; returns it and its far end."""
    t = np.array(top, float)
    c = bone.cube((t[0] - w / 2, t[1] - length, t[2] - d / 2), (w, length, d), inflate, rot, tuple(t))
    return c, t + _rot(*rot) @ np.array([0, -length + 0.3, 0])


# ------------------------------------------------------------------------------------------ materials
def cracks(p, rnd, n, length=(3, 7)):
    """Smouldering cracks: short wandering lines with a dark rim, ember at heart and a gold-hot core here and there."""
    s = 0.5
    for _ in range(n):
        x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
        dx = rnd.choice((-1, 1))
        for k in range(rnd.randint(*length)):
            p.rect(x + s, y, x + 2 * s, y + s, CRACK_RIM)
            p.rect(x, y, x + s, y + s, EMBER_L if k % 4 == 2 else EMBER)
            if rnd.random() < 0.25:  # a fork
                p.rect(x - dx * s, y + s, x - dx * s + s, y + 2 * s, EMBER_D)
            x += dx * s * rnd.choice((0, 1, 1))
            y += s
            if rnd.random() < 0.2:
                dx = -dx


def hide(c, seed=0, n=1, mottle=True):
    """Soot-black hide: lit mottling over the muscles and smouldering cracks glowing orange."""
    toon(c, HIDE)
    rnd = random.Random(seed * 131 + int(c.origin[0] * 7 + c.origin[1] * 3 + c.origin[2] * 11))
    for f in sides(c) + [c.top]:
        with paint(f) as p:
            if mottle:
                for _ in range(max(1, int(p.w * p.h / 2.5))):
                    x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                    p.rect(x, y, x + 0.5, y + rnd.choice((0.5, 1.0)), HIDE_L if rnd.random() < 0.55 else shade(HIDE, 0.6))
            if n and p.w * p.h >= 6 and f is not c.top:
                cracks(p, rnd, n)
    return c


def iron(c, trim=False, rivets=True):
    toon_metal(c, IRON, IRON_L if trim else None)
    for f in sides(c):
        with paint(f) as p:
            if rivets and p.w >= 2 and p.h >= 1.5:
                k = 0.6
                while k < p.w - 0.3:
                    p.rect(k - 0.25, p.h / 2 - 0.25, k + 0.25, p.h / 2 + 0.25, RIVET)
                    k += 1.6
            p.rect(0, p.h - 0.5, p.w, p.h, shade(IRON, 0.6))
    return c


def bone_(c, base=None, tip=BONE, grad=(0.0, 1.0)):
    """Bone, from `base` (soot) at the root to pale bone at the tip, with a few dark pits."""
    rnd = random.Random(int(c.origin[0] * 13 + c.origin[2] * 7))
    for f in c.faces:
        with paint(f) as p:
            if base:
                pixel_shade(p, tip, tip=base, grad=grad, span=1.6)
            else:
                pixel_shade(p, tip, span=1.6)
            for _ in range(max(1, int(p.w * p.h / 4))):
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                p.rect(x, y, x + 0.5, y + 0.5, shade(tip, 0.7))
    return c


def tongue(c, seed=0, c0=FUR_D, c1=FUR, hot=True):
    """A flame-shaped tuft of fur: dark red at the root, brighter to a pointed, wavering tip (an ember fleck)."""
    rnd = random.Random(seed)
    lean = rnd.uniform(-0.25, 0.25)
    for f in c.faces:
        with paint(f) as p:
            if f is c.top:
                p.clear()
                continue
            if f is c.bottom:
                pixel_shade(p, c0, light=-1.5, span=0.6)
                continue
            pixel_shade(p, c1, tip=c0, grad=(0.0, 1.0), span=1.6, edge=0.6)
            W, H = p.img.width, p.img.height
            r = _r()
            for x in range(W):
                u = (x + 0.5) / W
                # the tongue's profile: pointed, a little to one side, with a notch for a second, smaller tongue
                d = abs(u - 0.5 - lean * 0.5) * 2
                keep = 1.0 - min(1.0, d) ** 0.9 * 0.62
                if 0.68 < u < 0.92:
                    keep = min(keep, 0.62 + 0.1 * math.sin(u * 20))
                cut = int(round((1 - keep) * H))
                for y in range(min(H, cut)):
                    p.img.putpixel((x, y), CLEAR)
                if hot and cut < H:
                    for y in range(cut, min(H, cut + max(1, r // 2))):
                        p.img.putpixel((x, y), shade(EMBER, 0.9) if (x + seed) % 3 else rgba(EMBER_L))
            for _ in range(max(1, int(p.w * p.h))):  # strands
                x, y = rnd.uniform(0, p.w), rnd.uniform(p.h * 0.3, p.h)
                p.rect(x, y, x + 0.5, y + 0.5, shade(c0, 0.75))
    return c


def spike(bone, base, length, rot, w=1, inflate=-0.1):
    """An iron spike rising from `base` along +y, turned by `rot`, its point picked out bright."""
    c, end = upseg(bone, base, w, length, w, rot, inflate)
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, IRON_L, tip=IRON, grad=(1.0, 0.0), span=1.4, metal=True)
            if f in sides(c):
                p.clear(0, 0, p.w * 0.25, p.h * 0.5).clear(p.w * 0.75, 0, p.w, p.h * 0.5)
                p.rect(p.w * 0.25, 0, p.w * 0.75, 0.5, "#b8b4c0")
    with paint(c.top) as p:
        p.clear().rect(p.w * 0.25, p.h * 0.25, p.w * 0.75, p.h * 0.75, "#b8b4c0")
    return c


def link(c, i=0, broken=False):
    """One chain link: an iron ring seen side-on or face-on in turn; a broken one has a bright fresh gap."""
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, IRON_L, span=1.4, metal=True)
            if f in sides(c):
                if (i + (f in (c.front, c.back))) % 2:
                    p.rect(p.w * 0.3, 0.4, p.w * 0.7, p.h - 0.4, "#0c0a0e")
                else:
                    p.rect(0, p.h * 0.42, p.w, p.h * 0.58, shade(IRON, 0.7))
                if broken:
                    p.clear(0, p.h - 0.6, p.w * 0.5, p.h)
                    p.rect(p.w * 0.5, p.h - 0.6, p.w, p.h - 0.1, "#8a8692")
    return c


# ------------------------------------------------------------------------------------------ a head
def head(bone, P, seed=0):
    """One hound's head on `bone`, built round the neck point P (the bone's pivot), looking down -z."""
    px, py, pz = P
    rnd = random.Random(seed)
    # the neck, rising from the chest to the back of the skull
    neck = bone.cube((px - 2.5, py - 2.5, pz - 2.0), (5, 6, 5), 0.1, (-18, 0, 0), (px, py, pz))
    hide(neck, seed + 1, 1)
    # the skull: broad and heavy
    sk = bone.cube((px - 3, py, pz - 6), (6, 5, 6), 0.0)
    hide(sk, seed + 2, 1)
    with paint(sk.front) as p:
        cx = p.w / 2
        p.rect(0, 2.8, p.w, p.h, shade(HIDE, 0.7))  # the shadowed face behind the snout
        for sx in (-1, 1):  # slanted, burning eyes in dark sockets
            ex = cx + sx * 1.75
            p.poly([(ex - 1.2, 1.2), (ex + 1.2, 1.2), (ex + 1.2, 2.9), (ex - 1.2, 2.9)], "#0a0606")
            p.poly([(cx + sx * 0.7, 1.9), (cx + sx * 2.6, 1.3), (cx + sx * 2.6, 2.3), (cx + sx * 0.9, 2.6)], EMBER)
            p.rect(min(cx + sx * 1.4, cx + sx * 2.1), 1.6, max(cx + sx * 1.4, cx + sx * 2.1), 2.2, EMBER_L)
            p.rect(cx + sx * 1.75 - 0.25, 1.7, cx + sx * 1.75 + 0.25, 2.1, "#fff4d8")
        p.poly([(cx - 0.6, 0.0), (cx + 0.6, 0.0), (cx, 1.6)], HIDE_L)  # a furrow down the brow
    brow = bone.cube((px - 3, py + 3.6, pz - 6.4), (6, 1, 2), 0.15)
    hide(brow, seed + 3, 0)
    with paint(brow.front) as p:  # the brow knotted down over the eyes
        p.poly([(0, 0), (p.w / 2 - 0.5, p.h), (p.w / 2 + 0.5, p.h), (p.w, 0), (p.w, p.h), (0, p.h)], shade(HIDE, 0.6))
        p.rect(0.5, p.h - 0.5, p.w / 2 - 0.5, p.h, CRACK_RIM).rect(p.w / 2 + 0.5, p.h - 0.5, p.w - 0.5, p.h, CRACK_RIM)
    cheek = bone.cube((px - 3.25, py - 1.0, pz - 5.5), (6, 2, 5), 0.1)  # heavy jowls under the skull
    hide(cheek, seed + 4, 0)
    # the upper jaw: a long, broad muzzle snarling back from its fangs
    sn = bone.cube((px - 2, py, pz - 10.2), (4, 2, 5), 0.05)
    hide(sn, seed + 5, 0)
    with paint(sn.front) as p:
        p.rect(0.6, 0, p.w - 0.6, 0.9, "#0a0606")  # the nose
        p.rect(1.0, 0.2, 1.5, 0.5, HIDE_L).rect(p.w - 1.5, 0.2, p.w - 1.0, 0.5, HIDE_L)
        p.rect(0, 1.2, p.w, p.h, MOUTH)
        x = 0.2
        while x < p.w - 0.2:  # the upper teeth
            p.poly([(x, 1.2), (x + 0.6, 1.2), (x + 0.3, p.h)], BONE)
            x += 0.9
    for f in (sn.right, sn.left):  # the lips drawn back along the sides, teeth bared
        with paint(f) as p:
            p.poly([(0, 1.1), (p.w, 1.6), (p.w, p.h), (0, p.h)], MOUTH)
            x = 0.3
            while x < p.w * 0.75:
                p.poly([(x, 1.3), (x + 0.6, 1.3), (x + 0.3, p.h)], BONE)
                x += 1.0
            for k in range(3):  # snarl wrinkles
                p.rect(1.0 + k * 1.1, 0.2, 1.5 + k * 1.1, 0.7, shade(HIDE, 0.55))
    with paint(sn.top) as p:
        for k in range(3):
            p.rect(0.5, 1.5 + k * 0.9, p.w - 0.5, 1.9 + k * 0.9, shade(HIDE, 0.5))
    with paint(sn.bottom) as p:  # the roof of the mouth, lit by the fire in the throat
        p.fill(EMBER_D).rect(0.5, 0, p.w - 0.5, p.h - 0.5, MOUTH).rect(1, 1, p.w - 1, p.h - 1, shade(EMBER, 0.5))
    bridge = bone.cube((px - 1, py + 1.8, pz - 9.6), (2, 1, 4), 0.05)  # the muzzle's ridge
    hide(bridge, seed + 6, 0)
    # the fire in the mouth: a glowing tongue of flame between the jaws
    fire = bone.cube((px - 1.5, py - 1.6, pz - 9.6), (3, 2, 5), -0.15)
    flame(fire, EMBER, EMBER_L)
    with paint(fire.front) as p:  # the throat: dark at the edges, white-hot deep inside
        p.fill(EMBER_D).rect(0.5, 0, p.w - 0.5, p.h - 0.5, EMBER).rect(1.0, 0.5, p.w - 1.0, p.h - 1.0, EMBER_L)
    # the lower jaw, hung open
    jrot, jpiv = (24, 0, 0), (px, py - 0.4, pz - 5.2)
    jaw = bone.cube((px - 1.9, py - 1.4, pz - 9.8), (4, 1, 5), 0.0, jrot, jpiv)
    hide(jaw, seed + 7, 0)
    with paint(jaw.top) as p:  # the tongue-bed: dark and burning
        p.fill(MOUTH).rect(0.6, 0.6, p.w - 0.6, p.h - 0.4, EMBER_D).rect(1.2, 0.8, p.w - 1.2, p.h - 1.4, EMBER)
    with paint(jaw.front) as p:
        p.rect(0, 0, p.w, 0.4, MOUTH)
    # the fangs: great upper canines and lower ones jutting up from the open jaw
    for sx in (-1, 1):
        fg = bone.cube((px + sx * 1.45 - 0.5, py - 1.6, pz - 10.0), (1, 2, 1), -0.22)
        bone_(fg)
        with paint(fg.bottom) as p:
            p.fill("#f4efe0")
        lf = bone.cube((px + sx * 1.35 - 0.5, py - 0.9, pz - 9.4), (1, 2, 1), -0.25, jrot, jpiv)
        bone_(lf)
        for k in range(2):  # the side teeth on the lower jaw
            st = bone.cube((px + sx * 1.6 - 0.5, py - 0.9, pz - 8.2 + k * 1.2), (1, 1, 1), -0.3, jrot, jpiv)
            bone_(st)
    # the ears: torn and laid back
    for sx in (-1, 1):
        ear = bone.cube((px + sx * 2.2 - 0.5, py + 4.2, pz - 3.0), (1, 3, 2), 0.0, (-50, 0, sx * 18), (px + sx * 2.2, py + 4.2, pz - 2.0))
        hide(ear, seed + 8 + sx, 0, mottle=False)
        with paint(ear.right if sx < 0 else ear.left) as p:
            p.rect(0.4, 0.6, p.w - 0.4, p.h, FUR_D)
            p.clear(p.w - 0.5, 0, p.w, 0.8)
    # the horns: swept back from over the brow, soot at the root to pale bone at the tip, then curling up
    total = 8.0
    for sx in (-1, 1):
        base = (px + sx * 2.2, py + 4.3, pz - 4.4)
        parts = [(2, 2, 2, (-28, 0, sx * 38)), (1, 2, 1, (-52, 0, sx * 32)), (1, 2, 1, (-78, 0, sx * 20)), (1, 2, 1, (-100, 0, sx * 6))]
        point, done = base, 0.0
        for i, (w, l, d, rot) in enumerate(parts):
            c, point = upseg(bone, point, w, l, d, rot, 0.12 if i == 0 else 0.2 if i < 3 else 0.05)
            g0, g1 = done / total, (done + l) / total
            for f in c.faces:
                with paint(f) as p:
                    pixel_shade(p, BONE, tip="#2a1e1a", grad=(1 - g1, 1 - g0), span=1.4)
                    if f in sides(c) and i < 3:
                        for k in range(int(p.h * 2)):  # ridged rings
                            if k % 2:
                                p.rect(0, k * 0.5, p.w, k * 0.5 + 0.25, shade(mix(BONE, "#2a1e1a", 1 - g1), 0.7))
            done += l
        # a second, smaller horn below it, swept straight back
        c, _ = upseg(bone, (px + sx * 2.9, py + 3.0, pz - 3.4), 1, 2, 1, (-70, 0, sx * 60), 0.05)
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, BONE, tip="#2a1e1a", grad=(0.0, 1.0), span=1.4)
    # the mane: flame-shaped tufts of dark-red fur up the back of the neck
    for k in range(4):
        z = pz - 3.0 + k * 1.6
        y = py + 4.0 - k * 0.7
        for sx in ((-1, 1) if k else (0,)):
            x = px + sx * 1.3
            c, _ = upseg(bone, (x, y, z), 2, 4 + (k % 2), 1, (-42 - k * 6, 0, sx * 16), 0.0)
            tongue(c, seed * 17 + k * 3 + sx)
    # the collar: a band of black iron round the neck, spiked, with a broken chain hung from it
    col = bone.cube((px - 3, py - 2.3, pz - 0.2), (6, 6, 1), 0.4, (-18, 0, 0), (px, py, pz))
    iron(col, trim=True, rivets=False)
    for f in (col.front, col.back):
        with paint(f) as p:  # the neck fills the ring: paint its inside dark
            p.rect(0.6, 0.6, p.w - 0.6, p.h - 0.6, shade(IRON, 0.5))
    for f in (col.right, col.left, col.top, col.bottom):
        with paint(f) as p:
            k = 0.5
            while k < p.w - 0.2:
                p.rect(k, p.h / 2 - 0.25, k + 0.5, p.h / 2 + 0.25, RIVET)
                k += 1.5
    # the spikes, radiating out from the collar's rim (turned with the collar)
    for ang in (-90, -45, 0, 45, 90):
        a = math.radians(ang)
        cr = np.array([math.sin(a) * 3.2, math.cos(a) * 3.2 + 0.7, 0.3])
        rc = _rot(-18, 0, 0) @ cr
        spike(bone, (px + rc[0], py + rc[1], pz + rc[2]), 2 if ang % 90 else 3, (-18 - 12, 0, -ang))
    # the broken chain hanging under the collar
    t = _rot(-18, 0, 0) @ np.array([0.9, -2.6, 0.3])
    point = np.array((px + t[0], py + t[1], pz + t[2]))
    for i in range(4):
        c, point = downseg(bone, point, 1, 2, 1, (8 if i % 2 else -8, 90 * (i % 2), 4), -0.05)
        link(c, i, broken=(i == 3))
    return sk


# ------------------------------------------------------------------------------------------ the body
def torso(m, body):
    """A heavy, deep-chested body tapering to a powerful haunch, mane over the shoulders, bone along the spine."""
    chest = body.cube((-5, 7, -9), (10, 10, 9), 0.0)
    hide(chest, 11, 5)
    with paint(chest.front) as p:  # the breast: heavy muscle, a darker cleft, a bright old wound
        p.rect(p.w / 2 - 0.25, 1, p.w / 2 + 0.25, p.h - 1, shade(HIDE, 0.55))
        p.ellipse(0.8, 1.5, p.w / 2 - 0.3, 5.5, None, HIDE_L).ellipse(p.w / 2 + 0.3, 1.5, p.w - 0.8, 5.5, None, HIDE_L)
    for f in (chest.right, chest.left):
        with paint(f) as p:  # ribs under the hide
            for k in range(4):
                p.line([(1.5 + k * 1.6, 5.0), (2.3 + k * 1.6, p.h - 1.2)], HIDE_L, max(1, _r() // 2))
    round_off(body, chest, 1.0)
    waist = body.cube((-4, 9.5, -1.5), (8, 7, 6), 0.0)
    hide(waist, 12, 3)
    round_off(body, waist, 1.0)
    haunch = body.cube((-4.5, 8, 3), (9, 8, 6), 0.0)
    hide(haunch, 13, 4)
    round_off(body, haunch, 1.0)
    belly = body.cube((-3, 6.5, -7), (6, 2, 7), 0.0)  # the deep keel of the chest running back under the belly
    hide(belly, 14, 0)
    # the shoulders: humped muscle over the front legs
    for sx in (-1, 1):
        sh = body.cube((sx * 4.0 - 2.0, 11, -8.0), (4, 6, 6), 0.2)
        hide(sh, 15 + sx, 1)
    # the mane: flame-shaped tufts of dark-red fur over the shoulders and down the back, leaning back
    rnd = random.Random(7)
    for row, (z, y) in enumerate(((-8.6, 16.8), (-6.8, 17.0), (-5.0, 16.9), (-3.2, 16.6), (-1.4, 16.2), (0.4, 15.8))):
        xs = (-3.0, -1.0, 1.0, 3.0) if row < 4 else (-2.0, 2.0)
        for x in xs:
            l = 4 + (row < 3) + (abs(x) < 2)
            c, _ = upseg(body, (x, y - 0.8, z), 2, l, 1, (-38 - row * 4 + rnd.uniform(-5, 5), 0, x * 6), 0.0)
            tongue(c, row * 11 + int(x * 3) + 40)
    # a ruff of flame-fur round the chest where the necks meet it, swept back along the flanks
    for sx in (-1, 1):
        for k, (y, z) in enumerate(((15.6, -2.4), (13.3, -2.6), (11.0, -2.2), (14.6, 0.2), (12.2, 0.4))):
            c, _ = upseg(body, (sx * 5.2, y, z), 1, 4 - (k > 2), 2, (-62 + k * 4, 0, sx * 50), 0.1)
            tongue(c, 90 + k * 7 + sx)
    # the bony ridges down the spine, rising from the back behind the mane
    for k, z in enumerate((1.8, 3.6, 5.4, 7.2, 8.8)):
        c, _ = upseg(body, (0, 15.6 - k * 0.1, z), 1, 3 - (k > 2), 2, (-32, 0, 0), 0.0)
        bone_(c, base="#2a1e1a", grad=(0.0, 1.0))
        with paint(c.top) as p:
            p.fill("#efe8d4")
        for sx in (-1, 1):  # paired knobs either side
            kn = body.cube((sx * 1.3 - 0.5, 15.4 - k * 0.1, z - 0.5), (1, 1, 1), 0.0)
            bone_(kn)
    # embers rising off the back (small glowing flecks, part of the mane's fire)
    for x, y, z in ((-2.5, 21.2, -5.2), (1.8, 21.6, -7.0), (0.4, 22.4, -3.4)):
        e = body.cube((x, y, z), (1, 1, 1), -0.3)
        flame(e, EMBER, EMBER_L)


def leg(bone, x, z, front, seed):
    """A massive leg: shoulder or thigh muscle, a thick forearm, a broad paw with bone claws."""
    if front:
        up = bone.cube((x - 0.75, 4.5, z - 0.75), (4, 6, 4), 0.25)
        hide(up, seed, 1)
        lo = bone.cube((x, 1.5, z), (3, 4, 3), 0.25)
        hide(lo, seed + 1, 1)
        # an iron shackle round the wrist, its chain snapped
        sh = bone.cube((x, 2.0, z), (3, 1, 3), 0.55)
        iron(sh, rivets=False)
        hollow(sh)
        ln = bone.cube((x + 2.2, 0.8, z + 0.6), (1, 2, 1), -0.1, (0, 0, 20), (x + 2.7, 2.0, z + 1.1))
        link(ln, 1, broken=True)
        # a flame-tongue of fur at the back of the elbow
        c, _ = upseg(bone, (x + 1.5, 6.5, z + 3.0), 2, 3, 1, (-120, 0, 0), 0.0)
        tongue(c, seed + 3, hot=False)
    else:
        up = bone.cube((x - 1.0, 3.5, z - 1.5), (5, 7, 6), 0.1)
        hide(up, seed, 2)
        lo = bone.cube((x, 1.5, z + 0.25), (3, 4, 3), 0.2, (12, 0, 0), (x + 1.5, 5.5, z + 1.75))
        hide(lo, seed + 1, 1)
        c, _ = upseg(bone, (x + 1.5, 3.0, z + 2.8), 2, 3, 1, (-125, 0, 0), 0.0)
        tongue(c, seed + 3, hot=False)
    paw = bone.cube((x - 0.5, 0, z - 1.5), (4, 2, 5), 0.05)
    hide(paw, seed + 2, 0)
    with paint(paw.front) as p:  # the toes
        for k in range(1, 4):
            p.rect(k * 1.0 - 0.15, 0.3, k * 1.0 + 0.15, p.h, shade(HIDE, 0.5))
    with paint(paw.top) as p:
        for k in range(1, 4):
            p.rect(k * 1.0 - 0.15, 0, k * 1.0 + 0.15, 2.0, shade(HIDE, 0.5))
    pad = bone.cube((x - 0.25, 0, z - 0.75), (3, 1, 3), 0.1)  # the dewclaw's knuckle
    hide(pad, seed + 4, 0)
    for k in range(4):  # the claws: hooked, pale bone
        cx = x - 0.5 + 0.5 + k * 1.0
        cl = bone.cube((cx - 0.5, 0.0, z - 2.9), (1, 1, 2), -0.15, (-12, 0, 0), (cx, 1.0, z - 1.5))
        for f in cl.faces:
            with paint(f) as p:
                pixel_shade(p, BONE, tip=BONE_D, grad=(0.0, 1.0), span=1.2)
                if f in (cl.right, cl.left):
                    p.rect(0, 0, 0.6 if f is cl.right else p.w, p.h, mix(BONE, "#ffffff", 0.3))
        with paint(cl.front) as p:
            p.fill("#f4efe0")


def tail_on(bone):
    """The long tail, sweeping out and up to a burning tip."""
    point = np.array((0.0, 13.0, 8.0))
    parts = [(3, 4, 3, (-82, 0, 0)), (3, 4, 2, (-72, 0, 0)), (2, 4, 2, (-58, 0, 0)), (2, 3, 2, (-42, 0, 0)), (1, 3, 1, (-30, 0, 0))]
    for i, (w, l, d, rot) in enumerate(parts):
        c, point = upseg(bone, point, w, l, d, rot, 0.25 if i < 3 else 0.15)
        hide(c, 30 + i, 1 if i < 3 else 0)
        if i in (1, 3):  # ridges along the top of the tail
            r_, _ = upseg(bone, tuple(point - _rot(*rot) @ np.array([0, l * 0.5, 0])), 1, 2, 1, (rot[0] + 50, 0, 0), 0.0)
            bone_(r_, base="#2a1e1a", grad=(0.0, 1.0))
        if i in (0, 2):  # flame-fur tufts along it
            c2, _ = upseg(bone, tuple(point - _rot(*rot) @ np.array([0, l * 0.4, 0])), 2, 3, 1, (rot[0] + 70, 0, 0), 0.0)
            tongue(c2, 60 + i)
    # the burning tip: a blaze of flame tongues
    tip = tuple(point)
    for k, (w, l, d, rot) in enumerate(((2, 5, 2, (-20, 0, 0)), (2, 4, 1, (-40, 0, 30)), (2, 4, 1, (-40, 0, -30)), (1, 3, 1, (-70, 0, 8)), (1, 3, 1, (8, 0, -10)), (1, 3, 1, (-25, 25, 45)), (1, 3, 1, (-25, -25, -45)))):
        c, _ = upseg(bone, tip, w, l, d, rot, -0.05 if k else 0.1)
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, EMBER_L, tip=EMBER, grad=(1.0, 0.0), span=1.0, base=0.2, edge=0.3)
                if f in sides(c):
                    W, H = p.img.width, p.img.height
                    for x in range(W):  # pointed flame tongues
                        u = (x + 0.5) / W
                        cut = int(round(abs(u - 0.5) * 2 * H * 0.5))
                        for y in range(min(H, cut)):
                            p.img.putpixel((x, y), CLEAR)
                    p.rect(p.w * 0.35, p.h * 0.45, p.w * 0.65, p.h, "#fff2c8")
                elif f is c.top:
                    p.clear()
    core = bone.cube((tip[0] - 0.5, tip[1] - 0.5, tip[2] - 0.5), (1, 1, 1), 0.35)
    flame(core, EMBER, "#fff2c8")


# ------------------------------------------------------------------------------------------ the hound
def build():
    # The hellhound's frame exactly (monsters.quadruped, kind "dog"): the same bones, parents, pivots and tail rotation.
    m = Model(KEY, bounds=(4.5, 3.5, 1.1), res=companions.R)
    m.bone("root", (0, 0, 0))
    body = m.bone("body", (0, 12, 0), parent="root")
    hb = m.bone("head", (0, 13, -8), parent="body")
    legs = []
    for nm, x, z in (("leg0", -4, -7), ("leg1", 1, -7), ("leg2", -4, 4), ("leg3", 1, 4)):
        legs.append((m.bone(nm, (x + 1.5, 8, z + 1.5), parent="body"), x, z))
    torso(m, body)
    for i, (bone, x, z) in enumerate(legs):
        leg(bone, x, z, i < 2, 50 + i * 10)
    tail = m.bone("tail", (0, 13, 8), parent="body", rotation=(-25, 0, 0))
    tail_on(tail)
    # the three heads: the middle on the template's head bone, the outer two on added bones turned outward
    head(hb, (0, 13, -8), 1)
    for nm, sx in (("headRight", -1), ("headLeft", 1)):
        P = (sx * 5.2, 12.2, -6.4)
        b = m.bone(nm, P, parent="head", rotation=(4, sx * -28, sx * -10))
        head(b, P, 2 if sx < 0 else 3)
    return m
