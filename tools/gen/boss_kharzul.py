"""v11.4 mini-boss: Kharzul, the Ruin Herald - one of the two heralds of a sealed demon god (all art is original).

A hulking two-headed ogre warlord touched by demonic power, built on the ogre's frame (`monsters.brute`) so the
ogre's animations drive it: the same bones, parents and pivots, with two heads on great shoulders (the second a
smaller, snarling head on a child bone of the head), grey-green hide scarred and cracked with ember veins, crude
riveted black iron plate and spiked pauldrons, chains round the arms and hanging from the belt with skull trophies,
a ragged fur mantle, a war-banner topped with a horned skull on its back, iron knuckles, and a huge black iron
cleaver-axe with a chipped edge and a glowing rune. Scaled about 1.6x in game.

Painting is done in model units wherever it can be, so it holds at any of the art styles' resolutions.
"""
from __future__ import annotations

import random

import companions
from modelkit import shade, mix
from companions import paint, toon, toon_metal, toon_leather, pixel_shade, hollow, sides, Hand, grip
from monsters import Rig, fur, glow_eyes, chain_on

KEY = "kharzul"

HIDE = "#5f6e58"
HIDE_D = shade(HIDE, 0.62)
SCAR = mix(HIDE, "#d8c8b0", 0.45)
IRON = "#2c2a30"
IRON_L = "#4a4650"
RIVET = "#a09ca8"
RUST = "#6a3a22"
EMBER = "#ff7a2a"
EMBER_L = "#ffd27a"
EMBER_D = "#8a2c10"
BONE = "#d8cfb4"
BONE_D = shade(BONE, 0.7)
FUR = "#4a3b2e"
CLOTH = "#5a2418"
DARK = "#140e10"
CLEAR = (0, 0, 0, 0)


def _r():
    return companions.R


# ------------------------------------------------------------------------------------------ materials
def _veins(p, rnd, n):
    """Cracks in the hide with ember light seeping through: short wandering lines, dark edged, bright at heart."""
    s = max(1, _r() // 2)
    W, H = p.img.width, p.img.height
    for _ in range(n):
        x, y = rnd.randrange(W), rnd.randrange(H)
        for k in range(rnd.randint(4, 8)):
            for dx in range(s):
                for dy in range(s):
                    p.px(x + dx + s, y + dy, shade(HIDE, 0.42))
                    p.px(x + dx, y + dy, EMBER_L if k % 3 == 1 and dx == 0 else EMBER)
            x += rnd.choice((-1, 0, 0, 1)) * s
            y += s


def hide(c, seed=0, veins=1, scars=1):
    """Grey-green ogre hide: mottled, scarred and cracked, faint ember veins glowing in the cracks."""
    toon(c, HIDE)
    r = _r()
    rnd = random.Random(seed * 97 + int(c.origin[0] * 7 + c.origin[1] * 3 + c.origin[2]))
    for f in sides(c):
        with paint(f) as p:
            for _ in range(max(1, int(p.w * p.h / 3))):  # mottling, in blotches a texel or two wide
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                p.rect(x, y, x + 0.5, y + 0.5, shade(HIDE, 0.86 if rnd.random() < 0.7 else 1.08))
            for _ in range(scars if p.w >= 3 and p.h >= 3 else 0):  # pale old scars with the stitches across
                x, y = rnd.uniform(0.3, p.w - 2.3), rnd.uniform(0.3, p.h - 2.3)
                p.line([(x, y), (x + 2, y + 1.2)], SCAR, max(1, r // 2))
                for k in (0.5, 1.0, 1.5):
                    p.line([(x + k, y + k * 0.6 - 0.35), (x + k, y + k * 0.6 + 0.35)], HIDE_D)
            if p.w * p.h >= 9:
                _veins(p, rnd, veins)
    return c


def iron(c, rivets=True, rust=True, seed=0, trim=None):
    """Crude black iron plate: a dark metal ramp, rivets round its edge, rust streaks bleeding down from them."""
    toon_metal(c, IRON, trim)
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
                for _ in range(max(1, int(p.w * p.h / 5))):
                    x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                    p.rect(x, y, x + 0.25, y + rnd.uniform(0.5, 1.6), RUST)
                    p.rect(x, y, x + 0.25, y + 0.25, shade(RUST, 1.3))
    return c


def bone_(c, color=BONE):
    toon(c, color)
    for f in sides(c):
        with paint(f) as p:
            rnd = random.Random(p.face.x * 3 + p.face.y)
            for _ in range(max(1, int(p.w * p.h / 3))):
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                p.rect(x, y, x + 0.25, y + 0.25, shade(color, 0.72))
    return c


def skull_face(c, glow=None, color=BONE):
    """A trophy skull: deep sockets (embers in them if `glow`), a nose hole and a grin of teeth."""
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


def chain_band(c):
    """A wrap of chain round a limb: oval links and cross links in turn."""
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, IRON_L, span=1.0, metal=True)
            k = 0.0
            while k < p.w:
                p.rect(k, 0, k + 1.0, p.h, DARK)
                p.rect(k + 0.1, 0.15, k + 0.9, p.h - 0.15, "#6a6672")
                p.rect(k + 0.35, 0.4, k + 0.65, p.h - 0.4, DARK)
                p.rect(k + 0.15, 0.15, k + 0.5, 0.3, "#c0bcc8")
                p.rect(k + 0.9, p.h * 0.42, k + 1.1, p.h * 0.58, "#8a8692")
                k += 1.0
    hollow(c)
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
            row = 0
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
                row += 1
    return c


def spike(bone, base, length, rot, w=1, color=IRON, tip=RUST):
    """A spike rising from `base` (its foot) along +y, turned by `rot` about its foot, darkening to its tip colour."""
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


def tusk(bone, x, y, z, length, rot, size=1, inflate=0.1):
    t = bone.cube((x - size / 2, y, z - size / 2), (size, length, size), inflate, rot, (x, y, z))
    for f in t.faces:
        with paint(f) as p:
            pixel_shade(p, BONE, tip=shade(BONE, 0.75), grad=(1.0, 0.0), span=1.4)
            if f in sides(t):
                p.clear(0, 0, p.w * 0.3, p.h * 0.3)
    with paint(t.top) as p:
        p.fill("#f4efe0")
    return t


# ------------------------------------------------------------------------------------------ the heads
def heads(rig):
    top, hd = rig.top, rig.head
    # the main head: broad, low and thrust forward, a horned iron half-helm, a crushing underbite and great tusks
    sk = rig.skull
    sk.__init__((-6.0, top - 1.0, -5.5), (7, 7, 7), 0.0, None, None, sk.res)
    sk.bone = "head"
    hide(sk, 3, veins=1, scars=0)
    glow_eyes(sk, EMBER, 3.0, 0.9, 1.7, 1.3)
    with paint(sk.front) as p:
        cx = p.w / 2
        for sx in (-1, 1):  # the eyes burn: a hot core in each
            p.rect(cx + sx * 1.7 - 0.25, 3.2, cx + sx * 1.7 + 0.25, 3.7, EMBER_L)
        p.rect(cx - 0.7, 4.2, cx + 0.7, 5.0, shade(HIDE, 0.8))  # a flat broad nose
        p.rect(cx - 0.6, 4.7, cx - 0.2, 5.0, DARK).rect(cx + 0.2, 4.7, cx + 0.6, 5.0, DARK)
        p.rect(0.8, 5.5, p.w - 0.8, 6.0, "#1a0c0a")  # the lips' line over the underbite
        p.rect(1.6, 5.6, p.w - 1.6, 5.9, EMBER_D)  # ember breath behind the teeth
        p.line([(cx + 0.8, 1.6), (cx + 2.6, 4.4)], SCAR, max(1, _r() // 2))  # a scar through an eye
        p.rect(0, 6.2, p.w, p.h, shade(HIDE, 0.8))
    brow = hd.cube((-6.0, top + 3.3, -6.0), (7, 1, 2), 0.2)
    hide(brow, 4, veins=0, scars=0)
    with paint(brow.front) as p:
        p.rect(0, p.h - 0.3, p.w, p.h, HIDE_D)
        p.poly([(p.w / 2 - 0.6, 0), (p.w / 2 + 0.6, 0), (p.w / 2, p.h)], HIDE_D)  # knotted in a scowl
    jaw = hd.cube((-5.5, top - 2.0, -6.7), (6, 2, 4), 0.1)
    hide(jaw, 5, veins=0, scars=0)
    with paint(jaw.front) as p:
        x = 0.5
        while x < p.w - 0.5:
            p.poly([(x, 0), (x + 0.7, 0), (x + 0.35, 0.8)], BONE)  # lower teeth jutting up over the lip
            x += 1.0
        p.rect(0, p.h - 0.4, p.w, p.h, HIDE_D)
    with paint(jaw.top) as p:
        p.rect(0.3, 0, p.w - 0.3, 1.0, "#2a1010")
    for sx, x in ((-1, -5.1), (1, -0.9)):  # the tusks, jutting up from the jaw's corners past the cheeks
        tusk(hd, x, top - 1.0, -6.3, 3, (-8, 0, sx * -10), inflate=-0.05)
    for sx, x in ((-1, -6.0), (1, 1.0)):  # torn pointed ears
        ear = hd.cube((x - 0.5 + sx * 0.5, top + 2.0, -3.0), (1, 2, 3), 0.0, (0, sx * -25, sx * -30), (x, top + 3.0, -2))
        hide(ear, 6, veins=0, scars=0)
    helm = hd.cube((-6.0, top + 4.0, -5.5), (7, 3, 7), 0.4)
    iron(helm, seed=1)
    with paint(helm.front) as p:
        p.rect(p.w / 2 - 0.5, 0.6, p.w / 2 + 0.5, p.h, IRON_L)
    nasal = hd.cube((-3.0, top + 3.2, -6.4), (1, 2, 1), 0.05)
    iron(nasal, rivets=False, rust=False)
    with paint(nasal.front) as p:
        p.rect(0, 0, p.w, 0.5, EMBER)
    # demon horns breaking out through the helm, black running to ember at their tips
    total = 8.0
    for sx in (-1, 1):
        parts = [(2, 3, 2, (170, 0, sx * 60)), (2, 3, 2, (160, 0, sx * 32)), (1, 3, 1, (150, 0, sx * 8))]
        done = [0]

        def horn(c, i, parts=parts, done=done):
            c.inflate = 0.2 if i < 2 else 0.05  # swollen a little so the segments' joints close up
            for f in c.faces:
                with paint(f) as p:
                    g = (done[0] / total, (done[0] + parts[i][1]) / total)
                    pixel_shade(p, "#1e1618", tip=EMBER, grad=(g[0] ** 2.2, g[1] ** 2.2), span=1.6)
            done[0] += parts[i][1]
        chain_on(hd, (-2.5 + sx * 3.2, top + 5.6, -2.5), parts, horn)
    # the second head: smaller, set on the left shoulder on a bone of its own, snarling with its jaw hung open
    h2b = rig.m.bone("head2", (3.5, top - 0.5, -1.5), parent="head", rotation=(0, -18, -12))
    s2 = h2b.cube((1.0, top - 0.5, -4.5), (5, 5, 5))
    hide(s2, 7, veins=1, scars=0)
    glow_eyes(s2, EMBER, 1.5, 0.7, 1.2, 0.8)
    with paint(s2.front) as p:
        cx = p.w / 2
        p.poly([(cx - 2.3, 0.9), (cx - 0.3, 1.5), (cx - 0.3, 1.9), (cx - 2.3, 1.5)], HIDE_D)  # a furious brow
        p.poly([(cx + 2.3, 0.9), (cx + 0.3, 1.5), (cx + 0.3, 1.9), (cx + 2.3, 1.5)], HIDE_D)
        p.rect(0.5, 3.0, p.w - 0.5, p.h, "#1a0808")  # the open maw, the fire in its throat
        p.rect(1.1, 3.6, p.w - 1.1, p.h - 0.2, EMBER_D)
        p.rect(1.7, 3.9, p.w - 1.7, p.h - 0.4, EMBER)
        p.rect(2.2, 4.2, p.w - 2.2, p.h - 0.5, EMBER_L)
        for x in (0.9, 1.9, 3.1, 4.1):  # upper fangs
            p.poly([(x - 0.35, 3.0), (x + 0.35, 3.0), (x, 3.9)], BONE)
        p.line([(0.5, 0.4), (1.6, 2.6)], SCAR, max(1, _r() // 2))
    lj = h2b.cube((1.5, top - 2.0, -5.0), (4, 1, 3), 0.1, (24, 0, 0), (3.5, top - 1.0, -2.0))
    hide(lj, 8, veins=0, scars=0)
    with paint(lj.top) as p:
        p.fill("#3a1008").rect(0.5, 0.4, p.w - 0.5, p.h - 0.5, EMBER_D)
        for x in (0.4, 1.4, 2.4, 3.4):
            p.poly([(x - 0.3, 0), (x + 0.3, 0), (x, 0.8)], BONE)
    for sx, x in ((-1, 1.8), (1, 5.2)):  # its tusks
        tusk(h2b, x, top - 1.4, -5.3, 2, (-30, 0, sx * -14))
    ridge = h2b.cube((2.5, top + 4.3, -4.0), (2, 1, 5), 0.1)  # a crest of iron spikes hammered into its skull
    iron(ridge, rivets=False)
    for k in range(3):
        spike(h2b, (3.5, top + 5.2, -3.3 + k * 1.7), 2 + (k == 1), (-20 + k * 20, 0, 0), 1, IRON, EMBER)
    ear2 = h2b.cube((5.8, top + 2.0, -3.0), (1, 2, 2), 0.0, (0, 20, 25), (6.0, top + 2.5, -2.0))
    hide(ear2, 9, veins=0, scars=0)
    ring = h2b.cube((6.2, top + 1.2, -2.6), (1, 1, 1), 0.05)  # an iron ring through its ear
    toon_metal(ring, IRON_L)


# ------------------------------------------------------------------------------------------ armour and trophies
def torso_gear(rig):
    body, top, lt = rig.body, rig.top, rig.leg_top
    hide(rig.torso, 1, veins=4, scars=2)
    hump = body.cube((-6, top - 5, -1), (12, 5, 6), 0.2)
    hide(hump, 2, veins=2, scars=1)
    with paint(rig.torso.front) as p:  # the great slabs of his chest and belly under the plate
        p.rect(p.w / 2 - 0.15, 6.0, p.w / 2 + 0.15, 11.0, HIDE_D)
        for y in (7.5, 9.5):
            p.rect(3.0, y, p.w - 3.0, y + 0.2, HIDE_D)
    # crude pectoral plates riveted onto straps, a boss over the heart with the herald's mark
    for sx in (-1, 1):
        pl = body.cube((sx * 3.0 - 2.5, top - 7, -4.4), (5, 6, 1), 0.0, (0, sx * 6, sx * 4), (sx * 0.5, top - 4, -3.9))
        iron(pl, seed=2 + sx)
        with paint(pl.front) as p:
            p.rect(0, p.h - 0.5, p.w, p.h, RUST)
    for sx in (-1, 1):  # straps crossed over the chest, holding the plates
        st = body.cube((-0.5, top - 15, -4.9), (1, 17, 1), 0.0, (0, 0, sx * 40), (0, top - 6.5, -4.4))
        toon_leather(st, shade(RUST, 0.85))
        with paint(st.front) as p:
            y = 1.0
            while y < p.h:
                p.rect(0.3, y, 0.7, y + 0.4, RIVET)
                y += 3.0
    boss = body.cube((-1.5, top - 6.5, -5.6), (3, 3, 1), 0.1)
    iron(boss, rivets=False, rust=False)
    with paint(boss.front) as p:
        p.ellipse(0.3, 0.3, p.w - 0.3, p.h - 0.3, EMBER_D)
        p.ellipse(0.7, 0.7, p.w - 0.7, p.h - 0.7, "#2a0c06")
        p.ellipse(1.1, 0.9, p.w - 1.1, p.h - 0.9, EMBER)
        p.rect(1.4, 1.2, 1.6, 1.8, EMBER_L)
    for sx in (-1, 1):
        spike(body, (sx * 1.3, top - 3.7, -5.6), 2, (-20, 0, sx * -55), 1, IRON, EMBER)
    # a spiked iron collar round the neck, behind the heads
    gor = body.cube((-5, top - 1, -1.5), (10, 2, 5), 0.5)
    iron(gor, seed=3)
    for x in (-4.5, -1.5, 1.5, 4.5):
        spike(body, (x, top + 1.2, 2.6), 3, (30, 0, (x / 4.5) * -20), 1)
    # the belt: thick rust leather with iron plates, a great skull for a buckle
    belt = body.cube((-6, lt, -3.5), (12, 2, 7), 0.7)
    toon_leather(belt, RUST)
    hollow(belt)
    with paint(belt.front) as p:
        for x in (0.6, 2.6, p.w - 3.6, p.w - 1.6):
            p.rect(x, 0.2, x + 1.0, p.h - 0.2, IRON).rect(x + 0.35, 0.5, x + 0.65, 0.8, RIVET)
    buckle = body.cube((-1.5, lt - 0.6, -4.7), (3, 3, 1), 0.15)
    skull_face(buckle, EMBER)
    for sx in (-1, 1):
        spike(body, (sx * 1.5, lt + 2.3, -4.3), 2, (-20, 0, sx * -50), 1, BONE_D, "#f4efe0")
    # tassets: iron plates hinged at the belt, a ragged war-cloth between them; more plates at the hips
    for sx in (-1, 1):
        ts = body.cube((sx * 3.3 - 2.0, lt - 6, -4.4), (4, 6, 1), 0.0, (-8, 0, sx * 6), (sx * 3.3, lt, -3.9))
        iron(ts, seed=4 + sx)
        sd = body.cube((sx * 6.6 - 0.5, lt - 5, -2.5), (1, 5, 5), 0.0, (0, 0, sx * 12), (sx * 6.6, lt, 0))
        iron(sd, seed=6 + sx)
    cloth = body.cube((-1.5, lt - 9, -4.2), (3, 9, 1), 0.0, (-5, 0, 0), (0, lt, -3.7))
    toon(cloth, CLOTH)
    with paint(cloth.front) as p:
        p.rect(0, 1.6, p.w, 2.0, BONE)
        p.poly([(0.5, 2.6), (1.5, 5.6), (2.5, 2.6), (2.0, 2.6), (1.5, 4.2), (1.0, 2.6)], EMBER)  # a horned mark
        p.rect(1.3, 6.2, 1.7, 6.6, EMBER_L)
    ragged(cloth, 1.5, 1)
    rear = body.cube((-5, lt - 7, 3.2), (10, 7, 1), 0.0, (8, 0, 0), (0, lt, 3.7))
    tufts(rear, FUR, 2)
    ragged(rear, 1.5, 2)
    # chains hanging from the belt, a trophy skull swinging at the end of each
    for sx, n in ((-1, 3), (1, 2)):
        x0 = sx * 5.2
        y = lt
        for k in range(n):
            ln = body.cube((x0 - 0.5, y - 2, -4.6), (1, 2, 1), 0.0, (0, 0, (k % 2) * 8 - 4), (x0, y, -4.1))
            chain_link(ln, k)
            y -= 1.7
        sk = body.cube((x0 - 1.5, y - 3, -5.4), (3, 3, 3), 0.0, (0, sx * 15, sx * 6), (x0, y, -3.9))
        skull_face(sk, EMBER if sx < 0 else None)
    for sx in (-1, 1):  # two more skulls lashed at the hips
        sk = body.cube((sx * 7.4 - 1, lt - 2.0, -1.0), (2, 2, 2), 0.0, (0, sx * -70, 0), (sx * 7.4, lt - 1, 0))
        skull_face(sk)
    # the ragged fur mantle over the hump and shoulders, falling down the back
    mantle = body.cube((-7, top - 3, -1.5), (14, 4, 7), 0.3)
    tufts(mantle, FUR, 3)
    for k, x in enumerate((-6.0, -3.5, 3.5, 6.0)):  # tufts standing up off the mantle round the heads
        t = body.cube((x - 1, top + 0.8, 3.0), (2, 3, 2), 0.0, (25, 0, (x / 6) * -25), (x, top + 0.8, 4.0))
        tufts(t, FUR, 10 + k)
        ragged(t, 1.0, 10 + k)
    drape = body.cube((-6.5, lt - 1, 5.2), (13, 12, 1), 0.0, (6, 0, 0), (0, top - 2, 5.2))
    tufts(drape, FUR, 4)
    ragged(drape, 2.0, 3)
    for k, x in enumerate((-6.5, 3.5)):  # a second, shorter pelt laid over the first
        pelt = body.cube((x, lt + 4, 5.9), (3, 9, 1), 0.0, (8, 0, 0), (x + 1.5, top - 1, 5.9))
        tufts(pelt, shade(FUR, 1.25), 20 + k)
        ragged(pelt, 1.5, 20 + k)
    for sx in (-1, 1):  # bone clasps where the mantle is pinned
        cl = body.cube((sx * 6.4 - 1, top - 2.5, -2.2), (2, 2, 1), 0.1)
        skull_face(cl)


def arms_gear(rig):
    for i, limb in enumerate(rig.arm_l):
        sx = -1 if i == 0 else 1
        hide(rig.arms_c[i], 10 + i, veins=3, scars=1)
        b = limb.bone
        # spiked pauldrons: a great plate set wide off the shoulder, a lame under it, a ridge of spikes
        px0 = limb.x0 - 1.5 + (0 if sx < 0 else 1.0)
        pd = b.cube((px0, limb.y1 - 4, limb.z0 - 1.5), (int(limb.w + 2.5), 5, int(limb.d + 3)), 0.2)
        iron(pd, seed=20 + i)
        with paint(pd.top) as p:
            p.rect(0.5, p.h / 2 - 0.25, p.w - 0.5, p.h / 2 + 0.25, RUST)
        cap = b.cube((limb.x0 - 0.5 + (0 if sx < 0 else 0.5), limb.y1 + 1, limb.z0 - 0.5), (int(limb.w + 1), 1, int(limb.d + 1)), 0.2)
        iron(cap, rivets=False, seed=26 + i)
        lame = b.cube((limb.x0 - 1.0 + (0 if sx < 0 else 0.5), limb.y1 - 5.5, limb.z0 - 1.0), (int(limb.w + 1.5), 2, int(limb.d + 2)), 0.2)
        iron(lame, rivets=False, seed=22 + i)
        hollow(lame)
        cx = limb.x0 + limb.w / 2 + sx * 1.5
        for k, z in enumerate((-2.2, 0.0, 2.2)):
            spike(b, (cx, limb.y1 + 2.0, z), 4 if k == 1 else 3, (z * 10, 0, sx * -30), 1)
        spike(b, (limb.x0 + (limb.w + 1.6 if sx > 0 else -1.6), limb.y1 - 1.5, 0), 3, (0, 0, sx * -85), 1)
        if sx < 0:  # a skull riveted to the sword-arm's pauldron
            sk = b.cube((px0 - 1.0, limb.y1 - 3.2, -1.5), (1, 3, 3), 0.0)
            bone_(sk)
            with paint(sk.right) as p:
                p.rect(0.3, 0.8, 1.2, 1.6, DARK).rect(1.8, 0.8, 2.7, 1.6, DARK)
                p.rect(0.6, 1.0, 0.9, 1.4, EMBER).rect(2.1, 1.0, 2.4, 1.4, EMBER)
                p.rect(1.3, 1.9, 1.7, 2.2, DARK).rect(0.5, 2.5, 2.5, 2.7, DARK)
        # chains wrapped round the arm
        for y, rz in ((limb.y1 - 9, sx * 10), (limb.y1 - 11, -sx * 10)):
            cb = b.cube((limb.x0, y, limb.z0), (int(limb.w), 1, int(limb.d)), 0.5, (0, 0, rz), (limb.x0 + limb.w / 2, y + 0.5, 0))
            chain_band(cb)
        # an iron bracer, the fist and its iron knuckles
        br = b.cube((limb.x0, limb.y0 + 0.5, limb.z0), (int(limb.w), 3, int(limb.d)), 0.45)
        iron(br, seed=24 + i)
        hollow(br)
        fist = b.cube((limb.x0, limb.y0 - 1.5, limb.z0), (int(limb.w), 3, int(limb.d)), 0.7)
        hide(fist, 12 + i, veins=0, scars=0)
        with paint(fist.front) as p:
            for k in range(1, 4):
                p.rect(k * p.w / 4 - 0.1, 0, k * p.w / 4 + 0.1, p.h * 0.6, HIDE_D)
        kn = b.cube((limb.x0, limb.y0 - 0.6, limb.z0 - 1.4), (int(limb.w), 2, 1), 0.15)
        iron(kn, rivets=False, rust=False)
        for k in range(3):
            x = limb.x0 + 1.0 + k * 1.5
            spike(b, (x, limb.y0 + 0.4, limb.z0 - 1.9), 1, (-90, 0, 0), 1, IRON_L, EMBER)
        # a length of chain hanging loose from the off-hand's wrist, a skull on its end
        if sx > 0:
            y = limb.y0 + 1
            for k in range(3):
                ln = b.cube((limb.x0 + limb.w + 0.2, y - 2, -0.5), (1, 2, 1), 0.0, (0, 0, 6 - k * 6), (limb.x0 + limb.w + 0.7, y, 0))
                chain_link(ln, k)
                y -= 1.7
            sk = b.cube((limb.x0 + limb.w - 0.8, y - 2.8, -1.5), (3, 3, 3), -0.2, (0, 70, 0), (limb.x0 + limb.w + 0.7, y, 0))
            skull_face(sk, EMBER)


def legs_gear(rig):
    for i, limb in enumerate(rig.leg_l):
        hide(rig.legs_c[i], 30 + i, veins=2, scars=1)
        b = limb.bone
        shin = b.cube((limb.x0 + 0.5, 3, limb.z0 - 0.8), (int(limb.w - 1), 5, 1), 0.1)
        iron(shin, seed=30 + i)
        knee = b.cube((limb.x0 + 1, 8, limb.z0 - 1.2), (3, 3, 1), 0.2)
        iron(knee, rivets=False, seed=32 + i)
        spike(b, (limb.x0 + 2.5, 9.5, limb.z0 - 1.6), 2, (-80, 0, 0), 1)
        for y in (4.5, 6.5):  # the straps holding the greave
            st = b.cube((limb.x0, y, limb.z0), (int(limb.w), 1, int(limb.d)), 0.3)
            toon_leather(st, shade(RUST, 0.8), stitch=False)
            hollow(st)
        boot = b.cube((limb.x0, 0, limb.z0), (int(limb.w), 3, int(limb.d)), 0.6)
        iron(boot, rivets=False, seed=34 + i)
        toe = b.cube((limb.x0, 0, limb.z0 - 1.8), (int(limb.w), 2, 2), 0.3)
        iron(toe, rivets=False, seed=36 + i)
        with paint(toe.front) as p:
            for k in range(1, int(p.w)):
                p.rect(k - 0.1, 0, k + 0.1, p.h, DARK)
        wrap = b.cube((limb.x0, 2.5, limb.z0), (int(limb.w), 2, int(limb.d)), 0.8)
        tufts(wrap, FUR, 40 + i)
        hollow(wrap)
        ragged(wrap, 0.8, 40 + i)


# ------------------------------------------------------------------------------------------ the banner and the cleaver
def banner(rig):
    """A war-banner on a pole strapped to his back: the sealed god's sigil, a horned skull on top."""
    bx, bz = -2.5, 6.6
    b = rig.m.bone("banner", (bx, rig.leg_top + 5, bz), parent="body")
    for y in (rig.leg_top + 3, rig.top - 4):  # iron brackets strapping the pole to his back
        br = b.cube((bx - 1.5, y, 5.0), (3, 1, 3), 0.1)
        iron(br, rivets=False, rust=False)
    pole = b.cube((bx - 1, rig.leg_top + 2, bz), (2, 33, 2))
    for f in pole.faces:
        with paint(f) as p:
            pixel_shade(p, "#3a2a1e", span=1.6)
            y = 0.0
            while y < p.h:
                p.rect(0, y, p.w, y + 0.4, IRON_L)
                y += 3.5
    ytop = rig.leg_top + 35
    bar = b.cube((bx - 5.5, ytop - 2, bz), (11, 1, 2), 0.1)
    iron(bar, rivets=False, rust=False)
    cl = b.cube((bx - 4.5, ytop - 16, bz + 1.8), (9, 14, 1))
    for f in cl.faces:
        with paint(f) as p:
            pixel_shade(p, CLOTH, span=1.8, edge=0.6)
            if f in (cl.front, cl.back):
                cx = p.w / 2
                p.rect(0, 0, p.w, 0.6, BONE).rect(0.4, 0, 0.8, p.h, shade(CLOTH, 0.7)).rect(p.w - 0.8, 0, p.w - 0.4, p.h, shade(CLOTH, 0.7))
                # the sigil of the sealed god: a horned eye split by a blade of fire
                p.ellipse(cx - 2.8, 3.0, cx + 2.8, 7.6, DARK)
                p.ellipse(cx - 2.2, 3.6, cx + 2.2, 7.0, EMBER_D)
                p.ellipse(cx - 1.5, 4.1, cx + 1.5, 6.5, EMBER)
                p.ellipse(cx - 0.7, 4.6, cx + 0.7, 6.0, DARK)
                p.rect(cx - 0.25, 1.6, cx + 0.25, 11.2, EMBER_L)
                for s in (-1, 1):
                    p.poly([(cx + s * 2.2, 3.6), (cx + s * 3.6, 1.0), (cx + s * 2.9, 3.9)], EMBER)
                for k in range(3):
                    x = cx - 2 + k * 2
                    p.rect(x - 0.3, 9.6, x + 0.3, 10.2, BONE)
                p.rect(1.0, 11.0, 1.5, 11.5, CLEAR).rect(p.w - 2.0, 8.0, p.w - 1.5, 8.6, CLEAR)  # torn holes
    ragged(cl, 2.5, 11)
    # the totem: a great horned skull on the pole's top, smaller skulls hung from the crossbar's ends
    tk = b.cube((bx - 1.5, ytop - 1, bz - 0.5), (3, 3, 3), 0.2)
    skull_face(tk, EMBER)
    for sx in (-1, 1):
        spike(b, (bx + sx * 1.4, ytop + 1.6, bz + 0.6), 3, (10, 0, sx * -55), 1, "#1a1418", EMBER)
        x = bx + sx * 5.0
        ln = b.cube((x - 0.5, ytop - 4, bz + 0.5), (1, 2, 1))
        chain_link(ln)
        sk = b.cube((x - 1, ytop - 6, bz), (2, 2, 2))
        skull_face(sk)
    spike(b, (bx, ytop + 2.2, bz + 1.0), 3, (0, 0, 0), 1, "#1a1418", EMBER)


GLYPH = ["..X..", "X.X.X", ".XXX.", "..X..", ".X.X.", "X...X"]


def cleaver(rig):
    """A huge cleaver-axe of black iron: a long haft, a broad chipped slab of a blade, a rune of embers in it."""
    h = Hand(rig, rig.weapon, rig.hx - 0.5)
    x = h.x
    grip(h.cube((x - 0.5, 12, -6), (2, 2, 5)), "#1a1214", RUST)
    pm = h.cube((x - 0.5, 12, -1), (2, 2, 1), inflate=0.3)
    iron(pm, rivets=False, rust=False)
    toon_metal(h.cube((x, 12.5, 0), (1, 1, 2)), IRON_L)
    haft = h.cube((x - 0.5, 12, -27), (2, 2, 21))
    for f in haft.faces:
        with paint(f) as p:
            pixel_shade(p, IRON, span=1.6, metal=True)
            k = 0.0
            while k < p.w:  # rough-forged bands
                p.rect(k, 0, k + 0.3, p.h, shade(RUST, 0.9))
                k += 3.0
    for z in (-7.5, -12.0):
        rg = h.cube((x - 0.5, 12, z), (2, 2, 1), inflate=0.35)
        iron(rg, rivets=False, rust=False)
    # the blade: a great slab hung under the haft, its spine riveted on, its edge notched from a hundred battles
    bl = h.cube((x, 3, -26), (1, 9, 13))
    for f in bl.faces:
        with paint(f) as p:
            pixel_shade(p, IRON, span=2.2, metal=True)
    rnd = random.Random(5)
    chips = [(1.8, 0.9), (5.0, 0.6), (8.6, 1.1), (11.2, 0.7)]  # (distance from the blade's front, depth)
    for f, front_at_left in ((bl.right, False), (bl.left, True)):
        with paint(f) as p:
            fx = (lambda d: d) if front_at_left else (lambda d: p.w - d)
            p.rect(0, p.h - 1.6, p.w, p.h, "#6e6a76").rect(0, p.h - 1.7, p.w, p.h - 1.45, DARK)  # the honed edge
            p.rect(0, p.h - 0.4, p.w, p.h, "#c8c4d0")
            for _ in range(10):  # rust blooms and pits
                xx, yy = rnd.uniform(0, p.w), rnd.uniform(0.5, p.h - 2)
                p.rect(xx, yy, xx + 0.5, yy + 0.5, RUST).rect(xx, yy + 0.5, xx + 0.25, yy + 1.0, shade(RUST, 0.8))
            for k in range(4):  # the forge's hammer marks
                xx = 1.5 + k * 3.0
                p.rect(xx, 0.8, xx + 0.25, 2.2, shade(IRON, 1.5))
            # the rune, burned into the iron: a dark etched ring, the glyph glowing ember inside it
            cx, cy = fx(6.5), p.h / 2 - 0.6
            p.ellipse(cx - 2.6, cy - 2.6, cx + 2.6, cy + 2.6, EMBER_D)
            p.ellipse(cx - 2.2, cy - 2.2, cx + 2.2, cy + 2.2, DARK)
            cell = 0.6
            for j, row in enumerate(GLYPH):
                for i, ch in enumerate(row):
                    if ch == "X":
                        gx, gy = cx - 1.5 + i * cell, cy - 1.8 + j * cell
                        p.rect(gx, gy, gx + cell, gy + cell, EMBER_L if (i + j) % 3 == 0 else EMBER)
            # the cleaver's front: its lower corner swept back, and the chips knocked out of its edge
            p.poly([(fx(0), p.h), (fx(0), p.h - 2.5), (fx(1.6), p.h)], CLEAR)
            for d, depth in chips:
                p.poly([(fx(d - depth), p.h), (fx(d), p.h - depth * 1.3), (fx(d + depth), p.h)], CLEAR)
    with paint(bl.front) as p:
        p.clear(0, p.h - 2.5, p.w, p.h)
    with paint(bl.bottom) as p:  # the bottom face runs from the front (y 0 here) back
        p.clear(0, 0, p.w, 1.6)
        for d, depth in chips:
            p.clear(0, d - depth * 0.6, p.w, d + depth * 0.6)
    spine = h.cube((x - 0.5, 11, -26), (2, 1, 13), inflate=0.1)
    iron(spine, rivets=False, rust=False)
    for f in (spine.right, spine.left):
        with paint(f) as p:
            k = 0.8
            while k < p.w:
                p.rect(k - 0.2, 0.3, k + 0.2, 0.7, RIVET)
                k += 2.0
    heel = h.cube((x, 3, -13.5), (1, 8, 1), inflate=0.15)  # the blade's heel bound to the haft
    iron(heel, rivets=False, rust=False)
    # a hooked back-spike over the haft and a spike off the head
    hk = h.cube((x, 14, -24), (1, 3, 2), rotation=(-25, 0, 0), pivot=(x + 0.5, 14, -23))
    toon_metal(hk, IRON)
    with paint(hk.top) as p:
        p.fill(EMBER_D)
    tip = h.cube((x, 12.5, -29), (1, 1, 2))
    toon_metal(tip, IRON_L)
    with paint(tip.front) as p:
        p.fill(EMBER)


# ------------------------------------------------------------------------------------------ the herald
def build():
    # The ogre's frame exactly (monsters.brute): the same proportions, bones, parents and pivots.
    rig = Rig(KEY, head=(6, 6, 6), torso=(12, 13, 7), arm=(5, 17, 5), leg=(5, 13, 5), gap=1, arm_drop=2.5,
              head_fwd=1.5, head_lift=-0.5, bounds=(5.0, 4.0, 1.6))
    heads(rig)
    torso_gear(rig)
    arms_gear(rig)
    legs_gear(rig)
    banner(rig)
    cleaver(rig)
    return rig.m
