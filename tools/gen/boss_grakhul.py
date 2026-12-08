"""v11.4 side boss: Grakhul, the Bog Troll King - a swamp mini-boss (all art is original).

A huge hunched bog troll on the war troll's frame (`monsters.brute`) so the troll's animations drive it: the same
bones, parents and pivots. Mottled green-grey warty hide with a pale belly, a great hump of a back and shoulders grown
over with moss, hanging weed and small mushrooms, a long-jawed face with underbite tusks and small deep-set glowing
yellow-green eyes, a crude crown (a rusted iron band set with bones and teeth and a glowing swamp-green gem), a
tattered hide loincloth on a belt of rope and skulls, thick claws, and for a weapon a whole uprooted tree: a gnarled
trunk with its root ball for a head, iron-spiked and chain-wrapped, a green glowing fungus growing on it.
Scaled about 2.3x in game.
"""
from __future__ import annotations

import random

import companions
from modelkit import shade, mix
from companions import paint, toon, toon_metal, toon_leather, pixel_shade, hollow, sides, Hand, grip
from monsters import Rig, glow_eyes, chain_on

KEY = "grakhul"

HIDE = "#4f6a3a"
HIDE_L = "#6f8a4a"
HIDE_D = shade(HIDE, 0.62)
WART = "#8aa860"
BELLY = "#b3b88a"
MOSS = "#3d6a2a"
MOSS_L = "#78a040"
WEED = "#2c4a24"
IRON = "#4a3a30"
IRON_L = "#7a6658"
RUST = "#8a4a22"
RUST_D = "#4e2a16"
BONE = "#d8cfb4"
BONE_D = shade(BONE, 0.7)
ROPE = "#9a8458"
WOOD = "#4e3a28"
WOOD_L = "#7a5e40"
CLOTH = "#5a4630"
GEM = "#9cff6a"
GEM_D = "#3a8a24"
GLOW = "#c8f850"
FUNG = "#8dff6a"
FUNG_D = "#2f8a3a"
CAP_R = "#9a4a38"
CAP_P = "#c8b88a"
DARK = "#14100c"
CLEAR = (0, 0, 0, 0)


def _r():
    return companions.R


# ------------------------------------------------------------------------------------------ materials
def hide(c, seed=0, warts=1.0, top=True):
    """Swamp-troll hide: mottled green-grey with paler and darker blotches, and warts, each with its shadow."""
    toon(c, HIDE)
    rnd = random.Random(seed * 53 + int(c.origin[0] * 7 + c.origin[1] * 3 + c.origin[2]))
    for f in sides(c) + ([c.top] if top else []):
        with paint(f) as p:
            for _ in range(max(1, int(p.w * p.h / 2.5))):
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                p.rect(x, y, x + 0.5, y + 0.5, HIDE_L if rnd.random() < 0.5 else shade(HIDE, 0.78))
            for _ in range(int(p.w * p.h / 7 * warts + rnd.random())):
                x, y = rnd.uniform(0, max(0.1, p.w - 0.5)), rnd.uniform(0, max(0.1, p.h - 0.5))
                p.rect(x, y + 0.25, x + 0.5, y + 0.75, shade(HIDE, 0.55))
                p.rect(x, y, x + 0.5, y + 0.5, WART)
                p.rect(x, y, x + 0.25, y + 0.25, mix(WART, "#ffffff", 0.35))
    return c


def moss(c, seed=0, hang=0.0):
    """Moss and slime weed: a deep green mat flecked lighter and darker, with ragged hanging ends."""
    toon(c, MOSS)
    rnd = random.Random(seed * 71 + int(c.origin[0] * 5 + c.origin[1] * 9 + c.origin[2]))
    for f in sides(c) + [c.top]:
        with paint(f) as p:
            for _ in range(max(2, int(p.w * p.h / 1.6))):
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                p.rect(x, y, x + 0.5, y + 0.5, MOSS_L if rnd.random() < 0.45 else shade(MOSS, 0.65))
    if hang:
        ragged(c, hang, seed)
    return c


def weed(c, seed=0):
    """A hanging strand of dark river weed: long streaks, torn at the foot."""
    toon(c, WEED)
    rnd = random.Random(seed * 17 + 3)
    for f in sides(c):
        with paint(f) as p:
            k = 0.0
            while k < p.w:
                p.rect(k, 0, k + 0.5, p.h, shade(WEED, rnd.choice((0.7, 1.0, 1.35))))
                k += 0.5
    ragged(c, 2.0, seed)
    return c


def ragged(c, depth=1.5, seed=0):
    """Tears out the bottom of the side faces (cloth hems, weed)."""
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


def bone_(c, color=BONE):
    toon(c, color)
    for f in sides(c):
        with paint(f) as p:
            rnd = random.Random(p.face.x * 3 + p.face.y)
            for _ in range(max(1, int(p.w * p.h / 3))):
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                p.rect(x, y, x + 0.25, y + 0.25, shade(color, 0.72))
    return c


def skull_face(c, color=BONE, glow=None):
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


def iron(c, seed=0, rivets=True):
    """Rusted iron: a dark brown metal ramp, rust streaks and blooms, a few rivets."""
    toon_metal(c, IRON)
    rnd = random.Random(seed * 31 + int(c.origin[0] * 5 + c.origin[1] * 11 + c.origin[2] * 3))
    for f in sides(c):
        with paint(f) as p:
            for _ in range(max(1, int(p.w * p.h / 3))):
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                p.rect(x, y, x + 0.25, y + rnd.uniform(0.5, 1.4), RUST)
                p.rect(x, y, x + 0.5, y + 0.25, shade(RUST, 1.3))
            if rivets and p.w >= 2.5 and p.h >= 1.5:
                for k in range(max(2, int(p.w / 2.5))):
                    x = 0.6 + k * (p.w - 1.2) / max(1, int(p.w / 2.5) - 1)
                    p.rect(x - 0.25, p.h / 2 - 0.25, x + 0.25, p.h / 2 + 0.25, IRON_L).rect(x, p.h / 2, x + 0.25, p.h / 2 + 0.25, DARK)
    return c


def rope_(c, color=ROPE):
    """Twisted rope: diagonal strands."""
    toon(c, color)
    for f in sides(c):
        with paint(f) as p:
            k = -p.h
            while k < p.w:
                p.line([(k, 0), (k + p.h, p.h)], shade(color, 0.62))
                k += 1.0
    return c


def bark(c, seed=0, mossy=True):
    """Gnarled wood: dark grain running along the trunk, knots, ridges, a little moss in the cracks."""
    toon(c, WOOD)
    rnd = random.Random(seed * 41 + int(c.origin[0] * 3 + c.origin[1] * 5 + c.origin[2]))
    for f in sides(c) + [c.top, c.bottom]:
        with paint(f) as p:
            for _ in range(max(2, int(p.w * p.h / 2.2))):
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                ln = rnd.uniform(0.8, 3.0)
                p.rect(x, y, x + 0.25, y + ln, shade(WOOD, 0.55))
                p.rect(x + 0.25, y, x + 0.5, y + ln * 0.6, WOOD_L)
            if p.w >= 2 and p.h >= 2:
                x, y = rnd.uniform(0.3, p.w - 1.3), rnd.uniform(0.3, p.h - 1.3)
                p.ellipse(x, y, x + 1.0, y + 1.0, shade(WOOD, 0.5))
                p.rect(x + 0.25, y + 0.25, x + 0.75, y + 0.75, shade(WOOD, 0.35))
            if mossy:
                for _ in range(max(1, int(p.w * p.h / 6))):
                    x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                    p.rect(x, y, x + 0.5, y + 0.5, MOSS if rnd.random() < 0.6 else MOSS_L)
    return c


def spike(bone, base, length, rot, w=1, color=IRON, tip=IRON_L):
    """An iron spike rising from `base` along +y, turned by `rot` about its foot, rust at the root, a bright tip."""
    x, y, z = base
    c = bone.cube((x - w / 2, y, z - w / 2), (w, length, w), 0.0, rot, (x, y, z))
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, RUST_D, tip=tip, grad=(0.0, 1.0), span=1.4, metal=True)
            if f in sides(c):
                p.clear(0, 0, p.w * 0.25, p.h * 0.4).clear(p.w * 0.75, 0, p.w, p.h * 0.4)
    with paint(c.top) as p:
        p.clear().rect(p.w * 0.25, p.h * 0.25, p.w * 0.75, p.h * 0.75, mix(tip, "#ffffff", 0.3))
    return c


def tooth(bone, x, y, z, length, rot, size=1, inflate=0.05, color=BONE):
    t = bone.cube((x - size / 2, y, z - size / 2), (size, length, size), inflate, rot, (x, y, z))
    for f in t.faces:
        with paint(f) as p:
            pixel_shade(p, color, tip=shade(color, 0.72), grad=(1.0, 0.0), span=1.4)
            if f in sides(t):
                p.clear(0, 0, p.w * 0.3, p.h * 0.3)
    with paint(t.top) as p:
        p.fill("#f4efe0")
    return t


def mushroom(bone, x, y, z, h=2, cap=3, kind="red", rot=None):
    """A small toadstool standing on `(x, y, z)`: a pale stalk and a flat cap, spotted (or glowing)."""
    stalk = bone.cube((x - 0.5, y, z - 0.5), (1, h, 1), 0.0, rot, (x, y, z))
    toon(stalk, CAP_P)
    col = {"red": CAP_R, "pale": CAP_P, "glow": FUNG_D}[kind]
    c = bone.cube((x - cap / 2, y + h, z - cap / 2), (cap, 1, cap), 0.0, rot, (x, y, z))
    toon(c, col)
    rnd = random.Random(int(x * 13 + y * 7 + z * 3 + h))
    with paint(c.top) as p:
        spot = FUNG if kind == "glow" else "#f0e8d0"
        for _ in range(3):
            sx, sy = rnd.uniform(0.2, max(0.3, p.w - 0.7)), rnd.uniform(0.2, max(0.3, p.h - 0.7))
            p.rect(sx, sy, sx + 0.5, sy + 0.5, spot)
        if kind == "glow":
            p.rect(p.w / 2 - 0.4, p.h / 2 - 0.4, p.w / 2 + 0.4, p.h / 2 + 0.4, GLOW)
    if kind == "glow":
        with paint(c.front) as p:
            p.rect(0, 0, p.w, p.h, FUNG)
    return c


def shelf(bone, x, y, z, w, d, rot=None, seed=0):
    """A bracket fungus: a glowing green shelf, ringed pale at the edge."""
    c = bone.cube((x - w / 2, y, z - d / 2), (w, 1, d), 0.0, rot, (x, y, z))
    for f in c.faces:
        with paint(f) as p:
            p.fill(FUNG_D)
            if f is c.top:
                p.rect(0.3, 0.3, p.w - 0.3, p.h - 0.3, FUNG).rect(0.8, 0.8, p.w - 0.8, p.h - 0.8, GLOW)
            else:
                p.rect(0, 0, p.w, p.h * 0.6, FUNG)
    return c


# ------------------------------------------------------------------------------------------ head and crown
def head(rig):
    top, hd = rig.top + 1.5, rig.head
    sk = rig.skull
    # a heavy, long-faced head thrust well forward of the shoulders
    sk.__init__((-3.5, top - 1.0, -6.5), (7, 7, 7), 0.0, None, None, sk.res)
    sk.bone = "head"
    hide(sk, 1, warts=1.3)
    glow_eyes(sk, GLOW, 2.5, 0.5, 1.9, 0.9)
    with paint(sk.front) as p:
        cx = p.w / 2
        for sx in (-1, 1):  # eyes sunk in dark sockets under the brow, a bright core in each
            x = cx + sx * 1.9
            p.rect(x - 0.9, 2.3, x + 0.9, 3.4, DARK)
            p.rect(x - 0.45, 2.6, x + 0.45, 3.1, GLOW)
            p.rect(x - 0.15, 2.7, x + 0.15, 2.9, "#f4ffc0")
            p.rect(x - 1.1, 1.9, x + 1.1, 2.3, HIDE_D)
        p.rect(cx - 0.9, 3.4, cx + 0.9, 4.7, shade(HIDE, 0.82))  # a broad bulbous nose, warts on it
        p.rect(cx - 0.7, 4.3, cx - 0.2, 4.7, DARK).rect(cx + 0.2, 4.3, cx + 0.7, 4.7, DARK)
        p.rect(cx - 0.6, 3.5, cx - 0.1, 3.9, WART).rect(cx + 0.3, 3.7, cx + 0.8, 4.1, WART)
        p.rect(0.8, 5.4, p.w - 0.8, 5.9, "#1c1410")  # the lips' line
        p.rect(0, 6.1, p.w, p.h, shade(HIDE, 0.8))
    brow = hd.cube((-3.5, top + 3.9, -7.0), (7, 1, 2), 0.2)  # a beetling brow shading the eyes
    hide(brow, 2, warts=0.5, top=False)
    with paint(brow.front) as p:
        p.rect(0, p.h - 0.3, p.w, p.h, HIDE_D)
    jaw = hd.cube((-3.0, top - 1.5, -8.0), (6, 2, 4), 0.1)  # the underbite: a heavy lower jaw jutting past the lip
    hide(jaw, 3, warts=0.8)
    with paint(jaw.front) as p:
        for x in (0.7, 1.9, 3.1, 4.3):
            p.poly([(x - 0.3, 0.8), (x + 0.3, 0.8), (x, 0)], BONE_D)
        p.rect(0, p.h - 0.4, p.w, p.h, HIDE_D)
    with paint(jaw.top) as p:
        p.rect(0.3, 0, p.w - 0.3, 1.0, "#2a140e")
    for sx, x in ((-1, -2.5), (1, 2.5)):  # great tusks rising from the jaw's corners, curving past the cheeks
        tooth(hd, x, top - 0.4, -7.6, 3, (-10, 0, sx * -10), 1, 0.15)
        tooth(hd, x + sx * 0.3, top + 2.3, -7.7, 1, (-25, 0, sx * -12), 1, 0.0)
    for sx in (-1, 1):  # smaller tusks and warts on the jaw line
        w = hd.cube((sx * 3.0 - 0.5, top - 0.3, -6.3), (1, 1, 1), 0.0)
        hide(w, 5 + sx, warts=2)
    for sx in (-1, 1):  # long drooping pointed ears
        ear = hd.cube((sx * 4.0 - 0.5, top + 2.0, -3.0), (1, 2, 3), 0.0, (0, sx * -20, sx * -35), (sx * 3.5, top + 2.5, -2.0))
        hide(ear, 6, warts=1)
        ring = hd.cube((sx * 5.4 - 0.5, top + 1.6, -3.0), (1, 1, 1), 0.1, (0, 0, sx * -35), (sx * 3.5, top + 2.5, -2.0))
        toon_metal(ring, IRON_L)
    for k, (x, z) in enumerate(((-2.0, -4.5), (1.5, -3.5), (-0.5, -1.0))):  # warts on the scalp
        w = hd.cube((x - 0.5, top + 7.2, z - 0.5), (1, 1, 1), 0.1)
        hide(w, 10 + k, warts=1.5)
    # a few strands of weed combed back off the skull
    for k, x in enumerate((-2.5, 0, 2.5)):
        wd = hd.cube((x - 0.75, top - 1.0, 1.0), (1.5, 5, 0.5), 0.0, (-12, 0, (x / 2.5) * 8), (x, top + 4.0, 0.5))
        weed(wd, 20 + k)


def crown(rig):
    """A crude crown: a rusted iron band hammered round the brow, bones and teeth lashed on as its points, and a
    swamp-green gem glowing at the front."""
    top, hd = rig.top + 1.5, rig.head
    band = hd.cube((-3.5, top + 5.0, -6.5), (7, 2, 7), 0.45)
    iron(band, seed=7)
    hollow(band)
    with paint(band.front) as p:
        p.rect(0, 0, p.w, 0.3, shade(IRON_L, 1.1)).rect(0, p.h - 0.3, p.w, p.h, RUST_D)
        for x in (0.8, p.w - 1.4):
            p.rect(x, p.h / 2 - 0.3, x + 0.6, p.h / 2 + 0.3, IRON_L)
    # points: alternate long bones and fangs standing on the band
    pts = [(-3.0, -6.4, 3, (-6, 0, 12)), (-1.2, -6.6, 2, (-8, 0, 4)), (1.2, -6.6, 2, (-8, 0, -4)), (3.0, -6.4, 3, (-6, 0, -12)),
           (-3.7, -3.5, 3, (0, 0, 14)), (3.7, -3.5, 3, (0, 0, -14)), (-3.0, -0.5, 3, (8, 0, 12)), (0, -0.2, 4, (10, 0, 0)),
           (3.0, -0.5, 3, (8, 0, -12))]
    for k, (x, z, ln, rot) in enumerate(pts):
        tooth(hd, x, top + 6.9, z, ln, rot, 1, 0.08, BONE if k % 2 == 0 else shade(BONE, 0.85))
    # lashings of rope round the bases of the points
    lash = hd.cube((-3.5, top + 6.7, -6.5), (7, 1, 7), 0.5)
    rope_(lash)
    hollow(lash)
    # the gem: set in an iron bezel, glowing swamp-green
    bez = hd.cube((-1.5, top + 4.5, -7.4), (3, 3, 1), 0.1)
    iron(bez, seed=8, rivets=False)
    gem = hd.cube((-1.0, top + 5.0, -7.8), (2, 2, 1), 0.0)
    for f in gem.faces:
        with paint(f) as p:
            p.fill(GEM_D)
            p.rect(0.2, 0.2, p.w - 0.2, p.h - 0.2, GEM)
    with paint(gem.front) as p:
        p.fill(GEM_D).rect(0.25, 0.25, p.w - 0.25, p.h - 0.25, GEM)
        p.rect(p.w * 0.3, p.h * 0.2, p.w * 0.6, p.h * 0.5, "#e8ffd0")
    # small skulls hung as ornaments at the sides of the band
    for sx in (-1, 1):
        sk = hd.cube((sx * 4.5 - 0.75, top + 4.8, -4.5), (1.5, 1.5, 1.5), 0.0)
        skull_face(sk)


# ------------------------------------------------------------------------------------------ body
def body_gear(rig):
    body, top, lt = rig.body, rig.top, rig.leg_top
    hide(rig.torso, 11, warts=1.2)
    with paint(rig.torso.front) as p:  # the pale belly: a broad soft pad, creased in rolls
        x0, x1 = 2.2, p.w - 2.2
        p.rect(x0, 4.5, x1, p.h, BELLY)
        p.rect(x0 + 0.5, 4.2, x1 - 0.5, 4.5, BELLY)
        for y in (6.5, 8.5, 10.5):
            p.rect(x0, y, x1, y + 0.3, shade(BELLY, 0.7))
        p.rect(p.w / 2 - 0.3, 3.2, p.w / 2 + 0.3, 4.2, shade(HIDE, 0.7))
        p.rect(p.w / 2 - 0.25, 11.0, p.w / 2 + 0.25, 11.5, shade(BELLY, 0.6))  # the navel
        for x, y in ((3.0, 6.0), (7.5, 8.2), (5.0, 9.8)):  # warts across it
            p.rect(x, y, x + 0.5, y + 0.5, WART)
    # the great hunched hump of the back and shoulders: a stack of rotated slabs rising behind the neck
    hump = body.cube((-6.5, top - 6, -1.5), (13, 7, 6), 0.3, (-14, 0, 0), (0, top - 3, 1.5))
    hide(hump, 12, warts=1.5)
    hump2 = body.cube((-5.0, top - 1.5, 0.2), (10, 5, 5), 0.2, (-24, 0, 0), (0, top - 1, 2.5))
    hide(hump2, 13, warts=1.5)
    for sx in (-1, 1):  # trapezius slabs sloping from the neck to the shoulders
        tr = body.cube((sx * 4.5 - 2.5, top - 2.0, -2.0), (5, 4, 5), 0.2, (0, 0, sx * -22), (sx * 3.0, top + 0.5, 0.5))
        hide(tr, 14 + sx, warts=1.2)
    # a ridge of spiny bony knobs down the spine
    for k in range(4):
        kn = body.cube((-0.5, top + 1.5 - k * 2.6, 4.2 + (k % 2) * 0.2), (1, 1, 1.5), 0.1, (-20, 0, 0), (0, top + 1.5 - k * 2.6, 4.2))
        hide(kn, 16 + k, warts=2)
    # the moss cloak: thick mats grown over the hump and shoulders, weed hanging down the back
    mm = body.cube((-6.5, top - 2.2, 0.6), (13, 3, 6), 0.55, (-16, 0, 0), (0, top - 1, 2.5))
    moss(mm, 1)
    for sx in (-1, 1):
        sm = body.cube((sx * 6.5 - 2.0, top - 1.0, -2.5), (4, 2, 5), 0.5)
        moss(sm, 2 + sx)
    for k, x in enumerate((-5.5, -3.0, -0.5, 2.0, 4.5)):
        wd = body.cube((x - 1, top - 12 - (k % 2) * 2, 5.0 + (k % 2) * 0.3), (2, 11 + (k % 2) * 2, 1), 0.0, (6, 0, (x / 5) * 5), (x, top - 1.5, 5.0))
        weed(wd, 30 + k)
    # mushrooms and bracket fungus growing on the back and shoulders
    mushroom(body, -4.5, top + 1.2, 2.6, 2, 3, "red")
    mushroom(body, -2.2, top + 1.8, 3.0, 3, 3, "pale")
    mushroom(body, 3.5, top + 1.3, 2.8, 2, 3, "red")
    mushroom(body, 5.5, top - 1.0, 0.5, 1, 2, "glow")
    mushroom(body, -6.0, top - 1.3, 0.5, 2, 2, "red", (0, 0, 20))
    mushroom(body, 0.5, top - 5.0, 5.2, 1, 2, "glow", (60, 0, 0))
    shelf(body, 2.0, top - 7.0, 5.0, 4, 3, (50, 0, 0), 1)
    shelf(body, -3.5, top - 9.0, 5.0, 3, 2, (50, 0, 8), 2)
    # a rope bandolier of skulls and teeth slung across the chest
    sash = body.cube((-0.5, top - 14, -4.0), (1, 18, 1.2), 0.5, (0, 0, 38), (0, top - 5, -3.5))
    rope_(sash)
    for k, (x, y) in enumerate(((-3.5, top - 9.2), (-1.5, top - 7.2), (0.7, top - 5.0), (2.8, top - 2.9))):
        t = body.cube((x - 0.5, y - 0.8, -4.9), (1, 1.5, 1), 0.0, (0, 0, 38), (x, y, -4.4))
        tooth(body, x, y - 0.8, -4.9, 2, (180, 0, 38), 1, 0.0) if k % 2 else bone_(t)
    sk = body.cube((-5.4, top - 12.5, -4.4), (2, 2, 2), 0.0, (0, 12, 0), (-4.4, top - 11.5, -3.4))
    skull_face(sk)
    # the belt: a thick rope with skulls hung on it, a big skull for a buckle
    belt = body.cube((-6, lt, -3.5), (12, 2, 7), 0.65)
    rope_(belt)
    hollow(belt)
    buckle = body.cube((-1.6, lt - 0.7, -4.8), (3.2, 3, 1.2), 0.15)
    skull_face(buckle, BONE, GEM)
    for sx in (-1, 1):
        for k, (x, y) in enumerate(((3.4, lt - 0.3), (5.3, lt - 0.1))):
            sk = body.cube((sx * x - 1.0, y - 1.0, -4.8 + k * 1.4), (2, 2, 2), 0.0, (0, sx * (20 + k * 25), 0), (sx * x, y, -3.5))
            skull_face(sk)
        hip = body.cube((sx * 6.7 - 1.0, lt - 2.0, -0.5), (2, 2, 2), 0.0, (0, sx * -80, 0), (sx * 6.7, lt - 1, 0.5))
        skull_face(hip)
    # a tattered hide loincloth: front and back flaps cut into strips, a rag hanging off each hip
    for z, rx, sx_off in ((-4.0, -5, 0), (3.6, 6, 0)):
        for k, x in enumerate((-4.5, -1.5, 1.5)):
            fl = body.cube((x - 1.5 + 0.2, lt - 8 - (k % 2) * 1.5, z), (3, 9 + (k % 2) * 1.5, 1), 0.0, (rx, 0, (k - 1) * 3), (x, lt, z + 0.5))
            toon_leather(fl, CLOTH)
            with paint(fl.front) as p:
                p.rect(0, 0, p.w, 0.8, shade(CLOTH, 0.7))
                p.rect(0.3, 3.0, 0.8, 3.6, BONE_D) if k == 1 else None
                p.rect(p.w - 1.0, 5.0, p.w - 0.5, 6.4, shade(CLOTH, 0.7))
            ragged(fl, 2.5, 40 + k + int(z))
    for sx in (-1, 1):
        rg = body.cube((sx * 6.2 - 0.5, lt - 6, -2.0), (1, 6, 4), 0.0, (0, 0, sx * 10), (sx * 6.2, lt, 0))
        toon_leather(rg, shade(CLOTH, 0.9))
        ragged(rg, 2.0, 50 + sx)


def arms_gear(rig):
    top = rig.top
    for i, limb in enumerate(rig.arm_l):
        sx = -1 if i == 0 else 1
        b = limb.bone
        hide(rig.arms_c[i], 20 + i, warts=1.4)
        cx = limb.x0 + limb.w / 2
        # a mossy shoulder pad: a rolling mat of moss with weed hanging off it and mushrooms and fungus on top
        mp = b.cube((limb.x0 - 0.5, limb.y1 - 1.5, limb.z0 - 0.8), (6, 3, int(limb.d) + 1), 0.4)
        moss(mp, 60 + i)
        for k in range(3):
            wd = b.cube((limb.x0 + 0.3 + k * 1.5 - 0.5, limb.y1 - 8 - (k % 2) * 2, limb.z0 - 1.3), (1.5, 6 + (k % 2) * 2, 0.5), 0.0, (-4, 0, 0), (limb.x0 + k * 1.5, limb.y1 - 1.5, limb.z0 - 1.0))
            weed(wd, 70 + i * 3 + k)
        mushroom(b, cx - sx * 0.8, limb.y1 + 1.4, 0.3, 2, 3, "red" if sx < 0 else "pale")
        mushroom(b, cx + sx * 1.2, limb.y1 + 1.0, 1.4, 1, 2, "glow")
        # warty knuckles of an elbow and a rope-bound bone bracer at the wrist
        el = b.cube((limb.x0 + 0.5, limb.y0 + 7.5, limb.z0 + limb.d - 0.4), (int(limb.w) - 1, 3, 1), 0.2)
        hide(el, 80 + i, warts=2)
        br = b.cube((limb.x0, limb.y0 + 2.0, limb.z0), (int(limb.w), 2, int(limb.d)), 0.45)
        rope_(br)
        hollow(br)
        for k in range(3):
            tooth(b, limb.x0 + 1.0 + k * 1.5, limb.y0 + 2.6, limb.z0 - 0.7, 2, (-90, 0, 0), 1, 0.0, shade(BONE, 0.9))
        # the fist: a great swollen hand with thick dark claws
        fist = b.cube((limb.x0 - 0.5, limb.y0 - 2.0, limb.z0 - 0.5), (int(limb.w) + 1, 3, int(limb.d) + 1), 0.3)
        hide(fist, 90 + i, warts=1.8)
        with paint(fist.front) as p:
            for k in range(1, 4):
                p.rect(k * p.w / 4 - 0.1, 0, k * p.w / 4 + 0.1, p.h * 0.7, HIDE_D)
        for k in range(4):
            x = limb.x0 - 0.2 + k * 1.4
            c = b.cube((x - 0.1, limb.y0 - 4.3, limb.z0 - 0.9), (1, 2, 1), -0.05, (-35, 0, 0), (x + 0.4, limb.y0 - 2.0, limb.z0 - 0.4))
            for f in c.faces:
                with paint(f) as p:
                    pixel_shade(p, BONE_D, tip="#2a2218", grad=(0.0, 1.0), span=1.4)
        thumb = b.cube((limb.x0 + (limb.w + 0.3 if sx > 0 else -1.3), limb.y0 - 1.5, limb.z0 + 1.0), (1, 2, 1), 0.0, (0, 0, sx * -25), (limb.x0 + (limb.w if sx > 0 else 0), limb.y0 + 0.5, limb.z0 + 1.5))
        toon(thumb, shade(BONE, 0.7))
    # a rope-bound bone trophy on the left arm
    la = rig.arm_l[1]
    tr = la.bone.cube((la.x0 + la.w + 0.2, la.y0 + 9, -1.0), (1, 2, 2), 0.1)
    skull_face(tr)


def legs_gear(rig):
    for i, limb in enumerate(rig.leg_l):
        sx = -1 if i == 0 else 1
        b = limb.bone
        hide(rig.legs_c[i], 100 + i, warts=1.4)
        # thick calf wraps of rope and hide, a mossy knee, big splayed clawed feet
        wrap = b.cube((limb.x0, 2.5, limb.z0), (int(limb.w), 3, int(limb.d)), 0.5)
        toon_leather(wrap, CLOTH)
        hollow(wrap)
        ragged(wrap, 1.0, 110 + i)
        rope = b.cube((limb.x0, 5.5, limb.z0), (int(limb.w), 1, int(limb.d)), 0.55)
        rope_(rope)
        hollow(rope)
        knee = b.cube((limb.x0 + 0.5, 8.5, limb.z0 - 0.7), (int(limb.w) - 1, 3, 1), 0.2)
        hide(knee, 120 + i, warts=2)
        km = b.cube((limb.x0 - 0.3, 10.5, limb.z0 - 0.4), (int(limb.w) + 1, 2, int(limb.d) + 1), 0.3)
        moss(km, 130 + i, hang=1.0)
        foot = b.cube((limb.x0 - 0.5, 0, limb.z0 - 2.5), (int(limb.w) + 1, 2, 3), 0.3)
        hide(foot, 140 + i, warts=1.5)
        for k in range(3):
            x = limb.x0 - 0.2 + k * 1.7
            c = b.cube((x, 0, limb.z0 - 3.6), (1, 1, 2), 0.0, (0, (k - 1) * 10, 0), (x + 0.5, 0.5, limb.z0 - 2))
            for f in c.faces:
                with paint(f) as p:
                    pixel_shade(p, BONE_D, tip="#2a2218", grad=(0.0, 1.0), span=1.0)
    mushroom(rig.leg_l[0].bone, -5.5, 12.0, 0.5, 1, 2, "red", (0, 0, 20))
    mushroom(rig.leg_l[1].bone, 5.5, 12.0, 1.0, 2, 2, "glow", (0, 0, -20))


# ------------------------------------------------------------------------------------------ the club
def club(rig):
    """An uprooted bog-oak: a gnarled trunk, its root ball for the head, studded with iron spikes, chain-wrapped,
    a green glowing fungus growing on the head."""
    h0 = Hand(rig, rig.weapon, rig.hx - 0.5)
    x = h0.x

    class _H:
        dy, dz, bone = h0.dy, h0.dz, h0.bone

        @staticmethod
        def cube(o, sz, inflate=0.0, rot=None, pivot=None):
            return h0.cube(o, sz, rotation=rot, pivot=pivot, inflate=inflate)
    h = _H
    # the grip: rope-bound wood, a knob at the butt
    g = h.cube((x - 0.5, 12, -6), (2, 2, 5))
    rope_(g)
    knob = h.cube((x - 1.0, 11.5, -1.0), (3, 3, 2), 0.0)
    bark(knob, 1, mossy=False)
    # the trunk, bulging and crooked in segments
    t1 = h.cube((x - 1.0, 11.5, -14), (3, 3, 8), 0.15)
    bark(t1, 2)
    t2 = h.cube((x - 1.5, 11.0, -21), (4, 4, 7), 0.1, (0, 0, 3), (x + 0.5, 13, -17))
    bark(t2, 3)
    br = h.cube((x + 1.8, 13.5, -12), (3, 1, 1), 0.0, (0, 0, 25), (x + 1.5, 13.5, -11.5))
    bark(br, 5)
    br2 = h.cube((x - 3.8, 12.5, -18), (3, 1, 1), 0.0, (0, 0, -25), (x - 1.0, 13.0, -17.5))
    bark(br2, 6)
    # the root ball: a knotted mass of roots and earth, much bigger than any troll's head
    core = h.cube((x - 3.5, 9.0, -31), (8, 8, 9))
    bark(core, 7)
    for k, (dx, dy, dz, w, hh, d, rot) in enumerate((
            (-4.7, 10.0, -29, 3, 5, 5, (0, 0, 10)), (4.5, 10.5, -28, 3, 5, 5, (0, 0, -12)),
            (-2.5, 6.8, -30, 6, 3, 5, (14, 0, 0)), (-2.0, 15.2, -30, 6, 3, 5, (-14, 0, 0)),
            (-2.5, 10.0, -33, 6, 4, 3, (0, 12, 0)))):
        r = h.cube((x + dx, dy, dz), (w, hh, d), 0.0, rot, (x + dx + w / 2, dy + hh / 2, dz + d / 2))
        bark(r, 8 + k)
    # thick dangling roots and earth clods
    for k, (dx, dy, dz, ln, rot) in enumerate(((-3.5, 8.0, -28, 4, (0, 0, 25)), (4.0, 8.0, -27, 4, (0, 0, -25)),
                                               (0.5, 7.5, -32, 4, (35, 0, 0)), (1.5, 7.5, -25, 3, (-30, 0, 0)))):
        r = h.cube((x + dx - 0.5, dy - ln, dz), (1, ln, 1), 0.0, rot, (x + dx, dy, dz + 0.5))
        bark(r, 20 + k, mossy=False)
    for dx, dy, dz in ((-5.2, 12.0, -33), (5.4, 9.5, -33)):
        cl = h.cube((x + dx, dy, dz), (2, 2, 2))
        toon(cl, "#4a3a28")
    # iron spikes driven into the ball
    spk = [((x + 0.5, 17.0, -27), 4, (0, 0, 0)), ((x + 0.5, 17.0, -32), 3, (-30, 0, 0)), ((x + 4.5, 13.0, -27), 3, (0, 0, -90)),
           ((x - 3.5, 13.0, -27), 3, (0, 0, 90)), ((x + 0.5, 9.0, -27), 3, (180, 0, 0)), ((x + 4.5, 13.0, -32), 3, (-20, 0, -80)),
           ((x - 3.5, 13.0, -32), 3, (-20, 0, 80)), ((x + 0.5, 13.0, -34.5), 3, (-90, 0, 0)), ((x - 2.5, 17.0, -29), 3, (0, 0, 30)),
           ((x + 3.5, 17.0, -29), 3, (0, 0, -30))]
    for base, ln, rot in spk:
        spike(h.bone, (base[0], base[1] + h.dy, base[2] + h.dz), ln, rot, 1)
    # chain wrapped round the trunk and the neck of the ball
    for z, w in ((-10, 3), (-16, 3), (-22.6, 4)):
        cb = h.cube((x + 0.5 - w / 2, 13 - w / 2, z), (w, w, 1), 0.55)
        for f in cb.faces:
            with paint(f) as p:
                pixel_shade(p, IRON_L, span=1.0, metal=True)
                k = 0.0
                while k < p.w:
                    p.rect(k, 0, k + 1.0, p.h, DARK)
                    p.rect(k + 0.1, 0.15, k + 0.9, p.h - 0.15, "#8a7a6a")
                    p.rect(k + 0.35, 0.4, k + 0.65, p.h - 0.4, DARK)
                    k += 1.0
        hollow(cb)
    cx0 = x + 0.5
    for k in range(3):  # a loose chain hanging off the neck, a skull at its end
        ln = h.cube((cx0 + 3, 12.5 - k * 1.6, -24.5), (1, 2, 1), 0.0, (0, 0, (k % 2) * 8 - 4), (cx0 + 3.5, 14.5 - k * 1.6, -24))
        for f in ln.faces:
            with paint(f) as p:
                pixel_shade(p, IRON_L, span=1.6, metal=True)
                if f in sides(ln):
                    p.rect(p.w * 0.35, 0.3, p.w * 0.65, p.h - 0.3, DARK)
    sk = h.cube((cx0 + 2.0, 6.0, -26), (3, 3, 3), 0.0, (0, -15, 0), (cx0 + 3.5, 8.5, -24.5))
    skull_face(sk)
    # the glowing fungus: brackets and caps crowded on the head's crown and shoulder
    shelf(h.bone, x + 0.5, 17.2 + h.dy, -29.5 + h.dz, 5, 4, (0, 20, 0))
    shelf(h.bone, x - 3.0, 15.0 + h.dy, -31.5 + h.dz, 3, 3, (0, 0, 25))
    shelf(h.bone, x + 4.5, 15.0 + h.dy, -30.0 + h.dz, 3, 3, (0, 0, -25))
    shelf(h.bone, x + 0.5, 13.0 + h.dy, -34.5 + h.dz, 3, 3, (60, 0, 0))
    for dx, dy, dz, hh, cap in ((1.5, 17.2, -27.0, 2, 3), (-1.5, 17.2, -31.5, 3, 3), (3.0, 17.2, -32.0, 1, 2), (-3.5, 16.0, -27.0, 2, 2)):
        mushroom(h.bone, x + dx, dy + h.dy, dz + h.dz, hh, cap, "glow")
    # moss on the neck of the ball
    mm = h.cube((x - 2.0, 10.5, -24.5), (5, 5, 2), 0.3)
    moss(mm, 9)


# ------------------------------------------------------------------------------------------ the king
def build():
    # The war troll's frame exactly (monsters.brute): the same proportions, bones, parents and pivots.
    rig = Rig(KEY, head=(6, 6, 6), torso=(12, 13, 7), arm=(5, 17, 5), leg=(5, 13, 5), gap=1, arm_drop=2.5,
              head_fwd=1.5, head_lift=-0.5, bounds=(5.0, 4.0, 1.6))
    head(rig)
    crown(rig)
    body_gear(rig)
    arms_gear(rig)
    legs_gear(rig)
    club(rig)
    return rig.m
