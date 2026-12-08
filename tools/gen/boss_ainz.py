"""v11.11 boss: Ainz Ooal Gown, the Sorcerer King - the overlord of the Great Tomb of Nazarick, reworked.

Built on the same rig as the anime-style person in npcs.py (`npcs.build_person("ainz", ...)` with the same look and
bones), so every animation and boss pose that drives him keeps working. On it: a lich's bare skull with pinpoints of
red light deep in its sockets; a magnificent dark academic robe of purple-black, layered gold trims and embroidered
runes, open at the chest on a ribcage that holds a glowing red orb; a towering spiked gold collar; great gold and
purple shoulder pieces bristling with spikes; bony hands with a gem ring on every finger; a rich layered cape lined
in red; the Staff of Ainz Ooal Gown, rebuilt grand - a golden staff wound by seven serpents, each holding a gem of
its own colour in its jaws, a dark aura gem at its crown; and behind his back a faint halo of dark power, a ring of
glowing runes (the added "dark_halo" bone, a child of body). All art is original.
"""
from __future__ import annotations

import math

import numpy as np

from modelkit import shade, mix
import companions as _cmp
from companions import GOLD, GOLD_L, GOLD_D, BONE, BONE_D, paint, toon, toon_metal, pixel_shade, hollow, sides, _rot
import npcs

KEY = "ainz"

ROBE, ROBE_D, ROBE_DD, ROBE_L = "#2b1a3d", "#1c1029", "#120a1a", "#4a2c66"
RED, RED_D, RED_L = "#b3141c", "#6a0a10", "#ff3a2e"
EYE = "#ff3a2e"
VIOLET, VIOLET_L, VIOLET_D = "#9a3cff", "#e2b8ff", "#3a1458"
CAVITY = "#0c0610"
CLEAR = (0, 0, 0, 0)
# the ten rings, one on every finger, each a gem of its own colour
RINGS = ["#ff2a3a", "#2a7aff", "#2ad06a", "#c05bff", "#ffd23a", "#f4f8ff", "#40e0e0", "#ff7a1a", "#ff5ab4", "#1a1a2a"]
# the seven serpents' gems
SERPENT_GEMS = ["#ff2a3a", "#ff8a1a", "#ffe23a", "#2ad06a", "#3ab0ff", "#4a5aff", "#c05bff"]

# small runes, 3 x 4 texels ('#' drawn)
GLYPHS = [
    ["#.#", ".#.", "#.#", "#.."],
    ["###", "#..", "##.", "#.."],
    [".#.", "###", ".#.", "#.#"],
    ["#..", "##.", "#.#", "#.#"],
    ["###", ".#.", ".#.", "###"],
    ["#.#", "###", "#.#", ".#."],
    [".##", "#..", ".#.", "##."],
    ["#.#", "#.#", ".#.", ".#."],
]


# ------------------------------------------------------------------------------------------ painting helpers
def R():
    return _cmp.R


def runes(p, y, color, x0=0.0, x1=None, seed=0, step=5, dim=None):
    """A row of embroidered runes whose top is at unit height y (texel art, 3 x 4 each, `step` texels apart)."""
    x1 = p.w if x1 is None else x1
    oy = int(round(y * R()))
    a, b = int(round(x0 * R())), int(round(x1 * R()))
    k = seed
    for ox in range(a + 1, b - 3, step):
        p.art(GLYPHS[k % len(GLYPHS)], {"#": color}, ox, oy)
        if dim:  # a shadow stitch under each rune
            p.art(GLYPHS[k % len(GLYPHS)], {"#": dim}, ox + 1, oy + 1)
            p.art(GLYPHS[k % len(GLYPHS)], {"#": color}, ox, oy)
        k += 3


def gold_band(p, y0, y1, red=True):
    """A layered hem: gold, a red line and a thin gold line, from unit height y0 to y1."""
    h = y1 - y0
    p.rect(0, y0, p.w, y1, GOLD)
    p.rect(0, y0, p.w, y0 + h * 0.18, GOLD_L)
    p.rect(0, y1 - h * 0.15, p.w, y1, GOLD_D)
    if red and h > 0.9:
        p.rect(0, y0 + h * 0.38, p.w, y0 + h * 0.58, RED)
        p.rect(0, y0 + h * 0.58, p.w, y0 + h * 0.66, GOLD_D)


def glow_dot(p, cx, cy, color, core="#ffffff", r=1):
    """A point of light at texel (cx, cy): a dim halo, a bright pixel block and a white-hot core."""
    for dx in range(-r - 1, r + 2):
        for dy in range(-r - 1, r + 2):
            d = max(abs(dx), abs(dy))
            if d == r + 1:
                p.blend(cx + dx, cy + dy, color, 0.45)
            elif d <= r:
                p.px(cx + dx, cy + dy, color)
    p.px(cx, cy, core)


def gem_face(p, color):
    """A faceted gem: dark rim, bright centre, a white glint."""
    p.fill(shade(color, 0.55))
    W, H = p.img.width, p.img.height
    for x in range(1, W - 1):
        for y in range(1, H - 1):
            p.px(x, y, color)
    if W >= 4 and H >= 4:
        for x in range(1, W - 1):
            p.px(x, 1, mix(color, "#ffffff", 0.45))
        p.px(1, 1, "#ffffff")
        p.px(W // 2, H // 2, mix(color, "#ffffff", 0.3))
    return p


def gem(cube, color):
    for f in cube.faces:
        with paint(f) as p:
            gem_face(p, color)
    return cube


def gold(cube, dark=False):
    toon_metal(cube, GOLD_D if dark else GOLD)
    return cube


def bony(p, color=BONE):
    pixel_shade(p, color, light=0.3, span=1.4, edge=0.45, dither=False)


# ------------------------------------------------------------------------------------------ the parts
def skull(f):
    """The lich's skull: bare bone, deep sockets with pinpoints of red light, a nasal cavity and bared teeth."""
    sk = f.skull
    with paint(sk.front) as p:
        p.vgrad(mix(BONE, "#ffffff", 0.25), shade(BONE, 0.9))
        # brow and temples: shadow over the sockets, the forehead domed and lit
        p.rect(0, 0, 8, 0.75, mix(BONE, "#ffffff", 0.35))
        p.darken(0.4, 2.3, 7.6, 2.8, 0.86)
        p.darken(0, 2.5, 0.6, 6.5, 0.84).darken(7.4, 2.5, 8, 6.5, 0.84)
        # the sockets: angular, deep and dark, red light pooling inside
        for x0 in (0.8, 4.4):
            p.poly([(x0, 3.0), (x0 + 0.6, 2.6), (x0 + 2.4, 2.7), (x0 + 2.8, 3.3), (x0 + 2.6, 5.1), (x0 + 1.6, 5.6),
                    (x0 + 0.6, 5.3), (x0, 4.4)], CAVITY)
            p.poly([(x0 + 0.6, 3.5), (x0 + 2.2, 3.5), (x0 + 2.1, 4.9), (x0 + 0.8, 4.9)], "#1e0608")
            p.line([(x0 + 0.2, 2.75), (x0 + 2.6, 2.75)], shade(BONE, 0.6))
        R_ = R()
        for cx in (2.15, 5.85):
            glow_dot(p, int(cx * R_), int(4.15 * R_), EYE, "#ffe0b0", 1)
        # cheekbones under the sockets
        p.line([(0.6, 5.6), (1.6, 6.0), (2.6, 5.8)], shade(BONE, 0.72)).line([(5.4, 5.8), (6.4, 6.0), (7.4, 5.6)], shade(BONE, 0.72))
        # the nasal cavity
        p.poly([(3.55, 5.5), (4.45, 5.5), (4.65, 6.25), (4.0, 6.55), (3.35, 6.25)], "#1a1014")
        p.line([(4.0, 5.55), (4.0, 6.5)], shade(BONE, 0.55))
        # the upper teeth, bared
        p.rect(2.0, 6.75, 6.0, 7.55, mix(BONE, "#ffffff", 0.3))
        for x in np.arange(2.0, 6.01, 0.5):
            p.line([(x, 6.75), (x, 7.55)], "#3a2f2a")
        p.line([(1.8, 6.7), (6.2, 6.7)], shade(BONE, 0.62))
        p.rect(0, 7.6, 8, 8, shade(BONE, 0.8))
        # hairline cracks of great age
        p.line([(5.6, 0.6), (5.9, 1.3), (5.6, 1.9)], shade(BONE, 0.7)).line([(1.6, 0.9), (1.9, 1.6)], shade(BONE, 0.74))
    for face in (sk.right, sk.left):
        with paint(face) as p:
            pixel_shade(p, BONE, light=0.6, span=1.3, edge=0.5, dither=False)
            p.darken(2.8, 3.2, 5.4, 5.6, 0.8)  # the temple's hollow
            p.line([(1.0, 6.2), (3.0, 7.0), (5.6, 6.6)], shade(BONE, 0.62))  # the jaw's hinge
            p.line([(5.2, 1.0), (6.4, 2.6)], shade(BONE, 0.7))  # a suture
    with paint(sk.back) as p:
        pixel_shade(p, BONE, light=0.6, span=1.3, edge=0.5, dither=False)
        p.line([(4.0, 0.0), (3.6, 1.4), (4.3, 2.6), (3.8, 3.8)], shade(BONE, 0.7))
        p.line([(1.2, 4.6), (2.6, 4.2), (4.0, 4.6), (5.4, 4.2), (6.8, 4.6)], shade(BONE, 0.72))
    with paint(sk.top) as p:
        pixel_shade(p, BONE, light=1.2, span=0.6, edge=0.5, dither=False)
        p.line([(4.0, 0.5), (3.7, 3.0), (4.2, 5.5), (4.0, 7.5)], shade(BONE, 0.74))
        p.line([(1.0, 2.6), (4.0, 2.2), (7.0, 2.6)], shade(BONE, 0.78))
    # the lower jaw, its teeth set against the upper row
    jaw = f.head.cube((-2.5, 23.2, -4.05), (5, 1, 3), inflate=-0.02)
    for face in jaw.faces:
        with paint(face) as p:
            bony(p, shade(BONE, 0.95))
    with paint(jaw.front) as p:
        p.rect(0.5, 0, 4.5, 0.45, mix(BONE, "#ffffff", 0.3))
        for x in np.arange(0.5, 4.51, 0.5):
            p.line([(x, 0), (x, 0.45)], "#3a2f2a")
        p.rect(0, 0.5, 5, 1, shade(BONE, 0.78))


def chest(f):
    """The robe open at the chest on the ribcage, and the red orb glowing in it."""
    ch = f.torso[0]
    with paint(ch.front) as p:
        W, cx = p.w, p.w / 2
        # the opening: a deep V down to the breastbone
        pts = [(cx - 2.3, 0), (cx + 2.3, 0), (cx + 0.6, 4.6), (cx, 5.2), (cx - 0.6, 4.6)]
        p.poly(pts, "#100810")
        # the ribs: bone arcs either side of the breastbone, lit red by the orb
        for i, y in enumerate((0.9, 1.75, 2.6, 3.4)):
            half = 2.1 - i * 0.42
            col = mix(BONE, RED_L, 0.18 + 0.08 * (2 - abs(i - 1.5)))
            p.line([(cx - 0.2, y), (cx - half * 0.6, y - 0.2), (cx - half, y + 0.25)], col)
            p.line([(cx + 0.2, y), (cx + half * 0.6, y - 0.2), (cx + half, y + 0.25)], col)
        p.rect(cx - 0.2, 0.3, cx + 0.2, 4.5, shade(BONE, 0.85))  # the breastbone
        # a red glow pooled about the orb
        R_ = R()
        for x in range(int((cx - 1.8) * R_), int((cx + 1.8) * R_)):
            for y in range(int(1.0 * R_), int(4.2 * R_)):
                d = math.hypot(x / R_ - cx, y / R_ - 2.6)
                if d < 1.8:
                    p.blend(x, y, RED_L, 0.35 * (1 - d / 1.8))
        # layered gold edges along the opening
        p.line([(cx - 2.3, 0), (cx - 0.6, 4.6), (cx, 5.2)], GOLD_L, 1)
        p.line([(cx - 2.7, 0), (cx - 0.9, 4.8), (cx, 5.6)], GOLD, 2)
        p.line([(cx + 2.3, 0), (cx + 0.6, 4.6), (cx, 5.2)], GOLD_L, 1)
        p.line([(cx + 2.7, 0), (cx + 0.9, 4.8), (cx, 5.6)], GOLD, 2)
        p.line([(cx - 3.1, 0), (cx - 1.2, 5.0), (cx, 5.95)], RED, 1)
        p.line([(cx + 3.1, 0), (cx + 1.2, 5.0), (cx, 5.95)], RED, 1)
        # embroidered runes either side, down the robe's front
        for x0 in (0.15, W - 0.95):
            for k, y in enumerate((1.4, 2.8, 4.2)):
                p.art(GLYPHS[(k + int(x0)) % 8], {"#": GOLD}, int(x0 * R_), int(y * R_))
    for face in (ch.right, ch.left, ch.back):
        with paint(face) as p:
            p.rect(0, 0, p.w, 0.35, GOLD)
            runes(p, 1.2, shade(GOLD, 0.85), seed=2, step=6)
            p.rect(0, p.h - 0.3, p.w, p.h, GOLD_D)
    # the waist: a column of gold work down the middle and runes either side
    for c in f.torso[1:]:
        with paint(c.front) as p:
            cx = p.w / 2
            p.rect(cx - 0.55, 0, cx - 0.35, p.h, GOLD).rect(cx + 0.35, 0, cx + 0.55, p.h, GOLD)
            p.rect(cx - 0.2, 0, cx + 0.2, p.h, RED_D)
    # the orb, in the ribcage, glowing
    orb = f.body.cube((-1, 20.0, f.front - 0.55), (2, 2, 1), inflate=0.12)
    for face in orb.faces:
        with paint(face) as p:
            W, H = p.img.width, p.img.height
            for x in range(W):
                for y in range(H):
                    d = math.hypot((x + 0.5) / W - 0.42, (y + 0.5) / H - 0.4)
                    col = mix("#ffb0a0", RED_L, min(1, d * 3.2)) if d < 0.28 else mix(RED_L, RED_D, min(1, (d - 0.28) * 2.6))
                    p.px(x, y, col)
            p.px(int(W * 0.3), int(H * 0.28), "#ffffff")
            # two ribs passing in front of it
            for y in (int(H * 0.25), int(H * 0.7)):
                for x in range(W):
                    if face is orb.front and (x < W * 0.3 or x > W * 0.7):
                        p.px(x, y, mix(BONE, RED_L, 0.3))
    return orb


def sleeves_and_hands(f):
    """Wide sleeves in layered gold, the bony hands, and a ring on every finger."""
    out = []
    for i, limb in enumerate(f.arm_l):
        upper = limb.bone.cube((limb.x0, limb.y1 - 8, limb.z0), (limb.w, 8, limb.d), inflate=0.42, rotation=(0, 0, 0), pivot=(0, 0, 0))
        bell = limb.bone.cube((limb.x0, limb.y0 + 1.5, limb.z0), (limb.w, 4, limb.d), inflate=0.95, rotation=(0, 0, 0), pivot=(0, 0, 0))
        for c in (upper, bell):
            toon(c, ROBE)
            hollow(c)
        for face in sides(upper):
            with paint(face) as p:
                p.rect(0, p.h - 0.5, p.w, p.h, GOLD)
                p.rect(0, 0.3, p.w, 0.55, GOLD_D)
                runes(p, 3.2, shade(GOLD, 0.8), seed=i * 3 + 1, step=6)
        for face in sides(bell):
            with paint(face) as p:
                runes(p, 0.6, GOLD, seed=i * 5, step=5)
                gold_band(p, p.h - 1.6, p.h, red=True)
                p.rect(0, p.h - 2.0, p.w, p.h - 1.75, GOLD_D)
        with paint(bell.bottom) as p:  # the red lining, seen from below
            p.fill(RED_D)
            p.clear(1, 1, p.w - 1, p.h - 1)
        out += [upper, bell]
        # the hand: bare bone below the cuff, knuckles and long metacarpals
        arm = f.arms_c[i]
        for face in sides(arm):
            with paint(face) as p:
                p.rect(0, p.h - 1.5, p.w, p.h, BONE)
                p.rect(0, p.h - 1.5, p.w, p.h - 1.3, shade(BONE, 0.7))
                for x in np.arange(0.5, p.w, 0.75):
                    p.line([(x, p.h - 1.25), (x, p.h - 0.15)], shade(BONE, 0.72))
    # the right hand closes round the staff: four fingers and a thumb, all ringed
    ra = f.arm_l[0]
    k = 0
    for j, y in enumerate((13.15, 12.65, 12.15, 11.65)):
        fin = ra.bone.cube((ra.x0 + 0.5, y, -3.6), (2, 1, 2), inflate=-0.27, rotation=(0, 0, 0), pivot=(0, 0, 0))
        for face in fin.faces:
            with paint(face) as p:
                bony(p)
        with paint(fin.front) as p:
            W, H = p.img.width, p.img.height
            p.px(1, 0, shade(BONE, 0.7)).px(W - 2, 0, shade(BONE, 0.7))
            for y_ in range(H):
                p.px(W // 2 - 1, y_, GOLD).px(W // 2 + 1, y_, GOLD_D)
                p.px(W // 2, y_, RINGS[k])
        with paint(fin.right) as p:
            for y_ in range(p.img.height):
                p.px(p.img.width // 2, y_, GOLD)
        k += 1
    thumb = ra.bone.cube((ra.x0 + 2.2, 12.9, -3.4), (1, 1, 2), inflate=-0.25)
    for face in thumb.faces:
        with paint(face) as p:
            bony(p)
            if face in sides(thumb):
                W = p.img.width
                for y_ in range(p.img.height):
                    p.px(W // 2, y_, RINGS[k] if face is thumb.left else GOLD)
    k += 1
    # the left hand hangs open, long bony fingers, a ring on each
    la = f.arm_l[1]
    cx = la.x0 + la.w / 2
    for j, z in enumerate((-0.95, -0.32, 0.32, 0.95)):
        length = (1.6, 1.9, 1.8, 1.4)[j]
        fin = la.bone.cube((cx - 0.5, la.y0 + 0.25 - 2, z - 0.5), (1, 2, 1), inflate=-0.27,
                           rotation=(-6 + j * 4, 0, 0), pivot=(cx, la.y0 + 0.25, z))
        for face in fin.faces:
            with paint(face) as p:
                bony(p)
                if face in sides(fin):
                    H = p.img.height
                    p.rect(0, 0.45, p.w, 0.7, GOLD)
                    p.rect(0, 0.7, p.w, 0.95, GOLD_D)
                    p.px(p.img.width // 2, int(0.55 * _cmp.R) + 1, RINGS[k])
                    p.px(p.img.width // 2 - 1, int(0.55 * _cmp.R) + 1, RINGS[k])
                    p.rect(0, p.h - 0.35, p.w, p.h, shade(BONE, 0.7))
        k += 1
    thumb = la.bone.cube((la.x0 + 0.1, la.y0 - 1.2, -1.55), (1, 2, 1), inflate=-0.25, rotation=(-18, 0, -14), pivot=(la.x0 + 0.6, la.y0 + 0.6, -1.05))
    for face in thumb.faces:
        with paint(face) as p:
            bony(p)
            if face in sides(thumb):
                p.rect(0, 0.5, p.w, 0.85, GOLD)
                p.px(p.img.width // 2, int(0.6 * _cmp.R) + 1, RINGS[k])
    return out


def shoulders(f):
    """The great shoulder pieces: three layered lames of purple and gold, a red gem, a crest of gold spikes."""
    for limb in f.arm_l:
        sx = -1 if limb.x0 < 0 else 1
        cx = limb.x0 + limb.w / 2
        for i in range(3):
            y = 23.4 - i * 1.25
            w = 5 if i < 2 else 4
            c = limb.bone.cube((cx - w / 2 + sx * 0.3 * i, y, -2.5), (w, 2, 5), inflate=0.12 - 0.04 * i,
                               rotation=(0, 0, sx * (16 + 12 * i)), pivot=(cx - sx * 1.6, y + 2, 0))
            if i == 1:
                toon_metal(c, GOLD)
                for face in sides(c):
                    with paint(face) as p:
                        p.dashes(1.0, GOLD_D, on=1, off=2)
            else:
                toon(c, ROBE if i == 0 else ROBE_D)
                for face in sides(c) + [c.top]:
                    with paint(face) as p:
                        p.rect(0, 0, p.w, 0.45, GOLD_L).rect(0, p.h - 0.45, p.w, p.h, GOLD)
                        p.rect(0, 0, 0.35, p.h, GOLD).rect(p.w - 0.35, 0, p.w, p.h, GOLD)
                        if face is not c.top:
                            runes(p, 0.6, GOLD, 0.5, p.w - 0.5, seed=i + 2, step=6)
            if i == 0:
                with paint(c.front) as p:  # a red gem set in the front of each
                    glow_dot(p, p.img.width // 2, p.img.height // 2, RED_L, "#ffd0c0", 1)
                with paint(c.top) as p:
                    p.rect(1, 1, p.w - 1, p.h - 1, ROBE).rect(p.w / 2 - 0.3, 0.5, p.w / 2 + 0.3, p.h - 0.5, GOLD)
        # the crest: spikes raking outwards and up, the middle one tallest
        top = np.array([cx + sx * 0.4, 25.2, 0.0])
        for z, h, tilt in ((-1.6, 3, 30), (0.0, 4, 24), (1.6, 3, 30)):
            base = top + np.array([0, 0, z])
            rot = (z * -6, 0, -sx * tilt)
            c = limb.bone.cube((base[0] - 0.5, base[1] - 0.6, base[2] - 0.5), (1, h, 1), inflate=-0.08, rotation=rot, pivot=tuple(base))
            spike(c)
            if h == 4:
                end = base + _rot(*rot) @ np.array([0, h - 0.6, 0])
                t = limb.bone.cube((end[0] - 0.5, end[1] - 0.3, end[2] - 0.5), (1, 2, 1), inflate=-0.26, rotation=rot, pivot=tuple(end))
                spike(t, tip=True)


def spike(c, tip=False):
    """A gold spike, bright at its point."""
    for face in c.faces:
        with paint(face) as p:
            if face is c.top:
                p.fill(GOLD_L)
                continue
            if face is c.bottom:
                p.fill(GOLD_D)
                continue
            p.vgrad(mix(GOLD_L, "#ffffff", 0.35 if tip else 0.1), GOLD_D)
            p.rect(0, 0, 0.25, p.h, shade(GOLD, 1.15))
            p.rect(p.w - 0.25, 0, p.w, p.h, shade(GOLD_D, 0.8))
    return c


def collar(f):
    """The towering collar: a back and two flaring side wings, purple framed in gold, lined in red, spiked."""
    back = f.back
    pieces = []
    plate = f.body.cube((-4.5, 23, back - 0.3), (9, 9, 1), rotation=(-16, 0, 0), pivot=(0, 23, back + 0.2))
    pieces.append(("back", plate, (0, 23, back + 0.2), (-16, 0, 0)))
    for sx in (-1, 1):
        sp = f.body.cube((sx * 4.65 - 0.5, 23, -2.3), (1, 7, 4), rotation=(0, sx * -10, sx * 14), pivot=(sx * 4.15, 23, 0))
        pieces.append(("side", sp, (sx * 4.15, 23, 0), (0, sx * -10, sx * 14)))
    for kind, c, _, _ in pieces:
        for face in c.faces:
            with paint(face) as p:
                outer = (face is c.back) if kind == "back" else (face is (c.left if c.origin[0] > 0 else c.right))
                inner = (face is c.front) if kind == "back" else (face is (c.right if c.origin[0] > 0 else c.left))
                if outer:
                    pixel_shade(p, ROBE, span=1.4)
                    p.rect(0, 0, p.w, 0.7, GOLD).rect(0, 0, 0.6, p.h, GOLD).rect(p.w - 0.6, 0, p.w, p.h, GOLD)
                    p.rect(0, 0.7, p.w, 0.9, GOLD_D)
                    p.rect(0.6, 0, 0.8, p.h, GOLD_D).rect(p.w - 0.8, 0, p.w - 0.6, p.h, GOLD_D)
                    runes(p, 1.6, GOLD, 0.9, p.w - 0.9, seed=4, step=5)
                    runes(p, 3.4, shade(GOLD, 0.8), 0.9, p.w - 0.9, seed=1, step=5)
                    if kind == "back":
                        # an ornament of gold filigree low on the back
                        cx = p.w / 2
                        p.poly([(cx, 5.2), (cx + 1.6, 6.6), (cx, 8.0), (cx - 1.6, 6.6)], GOLD)
                        p.poly([(cx, 5.8), (cx + 0.9, 6.6), (cx, 7.4), (cx - 0.9, 6.6)], VIOLET_D)
                        p.rect(cx - 0.25, 6.35, cx + 0.25, 6.85, VIOLET)
                elif inner:
                    pixel_shade(p, RED_D, span=1.0)
                    p.rect(0, 0, p.w, 0.5, GOLD).rect(0, 0, 0.4, p.h, GOLD).rect(p.w - 0.4, 0, p.w, p.h, GOLD)
                    runes(p, 1.2, shade(RED, 1.2), 0.6, p.w - 0.6, seed=6, step=5)
                else:
                    toon_metal_face(p)
    # the spikes along the top edges
    for kind, c, pivot, rot in pieces:
        pv = np.array(pivot, float)
        M = _rot(*rot)
        if kind == "back":
            spots = [(-3.6, 3, -14), (-1.8, 4, -7), (0.0, 5, 0), (1.8, 4, 7), (3.6, 3, 14)]
            for x, h, fan in spots:
                local = np.array([x, 9 - 0.4, 0.0])
                base = pv + M @ local
                srot = (rot[0] - 8, 0, fan)
                s = f.body.cube((base[0] - 0.5, base[1], base[2] - 0.5), (1, h - 1, 1), inflate=-0.06, rotation=srot, pivot=tuple(base))
                spike(s)
                end = base + _rot(*srot) @ np.array([0, h - 1.3, 0])
                t = f.body.cube((end[0] - 0.5, end[1], end[2] - 0.5), (1, 2, 1), inflate=-0.28, rotation=srot, pivot=tuple(end))
                spike(t, tip=True)
        else:
            sx = 1 if c.origin[0] > 0 else -1
            for z, h in ((-1.5, 3), (1.3, 4)):
                local = np.array([sx * 0.5, 7 - 0.4, z])
                base = pv + M @ local
                srot = (z * -8, rot[1], rot[2] + sx * 10)
                s = f.body.cube((base[0] - 0.5, base[1], base[2] - 0.5), (1, h, 1), inflate=-0.1, rotation=srot, pivot=tuple(base))
                spike(s)


def toon_metal_face(p):
    p.vgrad(GOLD_L, GOLD_D)


def robe_skirt(f):
    """The long robe: layered hems of gold and red, embroidered runes, a front panel and an open over-robe."""
    panels = _cmp.robe(f, ROBE, None, 11, 8)
    for i, c in enumerate(panels):
        for face in sides(c):
            with paint(face) as p:
                pixel_shade(p, ROBE, span=1.6, gy=None)
                for k in range(1, int(p.w)):
                    p.line([(k, 0.5), (k, p.h - 3.0)], shade(ROBE, 0.8))
                runes(p, p.h - 3.4, GOLD, seed=i + 1, step=5)
                gold_band(p, p.h - 1.8, p.h, red=True)
                p.rect(0, p.h - 2.3, p.w, p.h - 2.05, GOLD_D)
                p.rect(0, 0, p.w, 0.3, GOLD_D)
    # the front panel, falling from the sash: gold borders, a column of runes, a red gem
    top = f.segs[2][5]
    x0, w, z0, d, y0, y1, inf = f.segs[2]
    hd = d / 2 + inf + 0.1
    length = 12
    tab = f.robe.cube((-1.5, top - length, -hd - 1.05), (3, length, 1), rotation=(-8, 0, 0), pivot=(0, top, -hd - 0.55))
    toon(tab, ROBE_D)
    with paint(tab.front) as p:
        pixel_shade(p, ROBE_D, span=1.2)
        p.rect(0, 0, 0.4, p.h, GOLD).rect(p.w - 0.4, 0, p.w, p.h, GOLD)
        p.rect(0.4, 0, 0.55, p.h, RED).rect(p.w - 0.55, 0, p.w - 0.4, p.h, RED)
        for k, y in enumerate(np.arange(2.2, p.h - 2.4, 1.4)):
            p.art(GLYPHS[k % 8], {"#": GOLD_L if k % 2 else GOLD}, int(p.w * R() / 2) - 1, int(y * R()))
        p.poly([(1.5, 0.3), (2.3, 1.1), (1.5, 1.9), (0.7, 1.1)], GOLD)
        glow_dot(p, int(1.5 * R()), int(1.1 * R()), RED_L, "#ffd0c0", 0)
        gold_band(p, p.h - 1.4, p.h)
    # the over-robe, open down the front: two panels flaring wider, lined in red
    for sx in (-1, 1):
        c = f.robe.cube((sx * 2.75 - 1.5, top - 11, -hd - 1.15), (3, 11, 1), rotation=(-13, sx * 10, -sx * 8), pivot=(sx * 2.75, top, -hd - 0.6))
        for face in c.faces:
            with paint(face) as p:
                if face is c.front:
                    pixel_shade(p, ROBE_L, span=1.8)
                    edge = (p.w - 0.6, p.w) if sx < 0 else (0, 0.6)
                    p.rect(edge[0], 0, edge[1], p.h, GOLD)
                    p.rect(*(((p.w - 0.8, 0, p.w - 0.6, p.h)) if sx < 0 else (0.6, 0, 0.8, p.h)), RED)
                    runes(p, 1.0, GOLD, 0.3, p.w - 0.7, seed=sx + 3, step=6)
                    runes(p, 4.5, shade(GOLD, 0.8), 0.3, p.w - 0.7, seed=sx + 5, step=6)
                    gold_band(p, p.h - 1.6, p.h)
                elif face is c.back:
                    pixel_shade(p, RED_D, span=1.0)
                else:
                    p.vgrad(GOLD, GOLD_D)
    # the sash at the waist, a gold clasp with a red gem
    sash = f.body.cube((-3.5, 14.2, -2), (7, 2, 4), inflate=0.4, rotation=(0, 0, 0), pivot=(0, 0, 0))
    toon(sash, ROBE_DD)
    for face in sides(sash):
        with paint(face) as p:
            p.rect(0, 0, p.w, 0.35, GOLD).rect(0, p.h - 0.35, p.w, p.h, GOLD_D)
            p.rect(0, 0.9, p.w, 1.1, RED)
    clasp = f.body.cube((-1, 14.2, -2.65), (2, 2, 1), inflate=0.12, rotation=(0, 0, 45), pivot=(0, 15.2, -2.15))
    toon_metal(clasp, GOLD)
    with paint(clasp.front) as p:
        p.rect(0.55, 0.55, 1.45, 1.45, RED_D).rect(0.7, 0.7, 1.3, 1.3, RED_L).px(p.img.width // 2 - 1, p.img.height // 2 - 1, "#ffffff")


def cape(f):
    """A rich layered cape: a long inner layer lined in red, the outer cape with the guild's sigil and a gold
    hem, two side panels spreading it wide and a short mantle over the shoulders."""
    back = f.back
    bone = f.cape
    inner = bone.cube((-4.5, 24 - 21, back + 0.15), (9, 21, 1), rotation=(8, 0, 0), pivot=(0, 24, back))
    outer = bone.cube((-5, 24 - 19, back + 0.6), (10, 19, 1), rotation=(10, 0, 0), pivot=(0, 24, back))
    wings = []
    for sx in (-1, 1):
        wings.append(bone.cube((sx * 4.5 - (4 if sx < 0 else 0), 24 - 17, back + 0.3), (4, 17, 1),
                               rotation=(10, sx * 24, 0), pivot=(sx * 4.5, 24, back + 0.6)))
    mantle = bone.cube((-5.5, 24 - 5.5, back + 0.9), (11, 5, 1), rotation=(16, 0, 0), pivot=(0, 24, back + 0.4))
    # inner: dark, a broad gold hem, red lining
    for face in inner.faces:
        with paint(face) as p:
            if face is inner.back:
                pixel_shade(p, ROBE_DD, span=1.2)
                gold_band(p, p.h - 1.6, p.h)
                runes(p, p.h - 2.8, GOLD_D, seed=7, step=5)
            elif face is inner.front:
                pixel_shade(p, RED_D, span=0.8)
            else:
                p.vgrad(GOLD, GOLD_D)
    # outer: purple, gold borders, pleats, the sigil, a scalloped hem
    for face in outer.faces:
        with paint(face) as p:
            if face is outer.back:
                pixel_shade(p, ROBE, span=1.6)
                for k in range(1, int(p.w)):
                    if k % 2 == 0:
                        p.line([(k, 6.5), (k, p.h - 2.5)], shade(ROBE, 0.78))
                p.rect(0, 0, 0.55, p.h, GOLD).rect(p.w - 0.55, 0, p.w, p.h, GOLD)
                p.rect(0.55, 0, 0.75, p.h, RED).rect(p.w - 0.75, 0, p.w - 0.55, p.h, RED)
                sigil(p, p.w / 2, 9.0)
                runes(p, 13.2, shade(GOLD, 0.8), 0.8, p.w - 0.8, seed=8, step=5)
                runes(p, 6.0, shade(GOLD, 0.8), 0.8, p.w - 0.8, seed=2, step=5)
                runes(p, p.h - 3.6, GOLD, 0.8, p.w - 0.8, seed=3, step=5)
                gold_band(p, p.h - 2.2, p.h - 0.6)
                # the scalloped hem
                W, H = p.img.width, p.img.height
                for x in range(W):
                    dip = int(abs(((x / R()) % 2.0) - 1.0) * 0.6 * R())
                    for yy in range(H - int(0.6 * R()), H):
                        p.px(x, yy, GOLD_D if yy < H - dip else CLEAR)
            elif face is outer.front:
                pixel_shade(p, RED, span=1.0)
                p.rect(0, 0, 0.4, p.h, GOLD).rect(p.w - 0.4, 0, p.w, p.h, GOLD)
            else:
                p.vgrad(GOLD, GOLD_D)
    for sx, c in zip((-1, 1), wings):
        for face in c.faces:
            with paint(face) as p:
                if face is c.back:
                    pixel_shade(p, ROBE_D, span=1.6)
                    edge = (0, 0.5) if sx < 0 else (p.w - 0.5, p.w)
                    p.rect(edge[0], 0, edge[1], p.h, GOLD)
                    runes(p, 2.0, shade(GOLD, 0.85), 0.6, p.w - 0.6, seed=sx + 9, step=6)
                    gold_band(p, p.h - 1.5, p.h)
                elif face is c.front:
                    pixel_shade(p, RED_D, span=0.8)
                else:
                    p.vgrad(GOLD, GOLD_D)
    for face in mantle.faces:
        with paint(face) as p:
            if face is mantle.back:
                pixel_shade(p, ROBE, span=1.0)
                p.rect(0, 0, p.w, 0.4, GOLD)
                runes(p, 1.0, GOLD, 0.5, p.w - 0.5, seed=5, step=5)
                gold_band(p, p.h - 1.4, p.h - 0.2)
                W, H = p.img.width, p.img.height
                for x in range(W):  # a gold fringe
                    if x % 2 == 0:
                        p.px(x, H - 1, GOLD_L)
                    else:
                        p.px(x, H - 1, CLEAR)
            elif face is mantle.front:
                pixel_shade(p, RED_D, span=0.8)
            else:
                p.vgrad(GOLD, GOLD_D)


def sigil(p, cx, cy):
    """The guild's sign, drawn in gold: a ring of spines about a crowned staff head (an original design)."""
    for k in range(8):
        a = k * math.pi / 4
        p.line([(cx + math.cos(a) * 2.0, cy + math.sin(a) * 2.0), (cx + math.cos(a) * 3.3, cy + math.sin(a) * 3.3)], GOLD, 2)
        p.rect(cx + math.cos(a) * 3.3 - 0.25, cy + math.sin(a) * 3.3 - 0.25, cx + math.cos(a) * 3.3 + 0.25, cy + math.sin(a) * 3.3 + 0.25, RED_L if k % 2 else VIOLET)
    p.ellipse(cx - 2.1, cy - 2.1, cx + 2.1, cy + 2.1, None, GOLD)
    p.ellipse(cx - 1.4, cy - 1.4, cx + 1.4, cy + 1.4, VIOLET_D, GOLD_L)
    p.rect(cx - 0.2, cy - 1.1, cx + 0.2, cy + 1.1, GOLD_L)
    p.rect(cx - 0.8, cy - 0.2, cx + 0.8, cy + 0.2, GOLD_L)
    p.rect(cx - 0.3, cy - 0.3, cx + 0.3, cy + 0.3, RED_L)


def staff(f):
    """The Staff of Ainz Ooal Gown: a golden staff wound by seven serpents, each with a gem of its own colour in
    its jaws, the serpents rising round a dark aura gem at its crown."""
    bone = f.weapon
    X, Z = f.hx, f.hz - 1.0  # the shaft's axis, just in front of the closed hand
    bottom, top = -3.4, 28.6
    shaft = bone.cube((X - 0.5, bottom, Z - 0.5), (1, int(top - bottom), 1), inflate=0.18)
    for face in shaft.faces:
        with paint(face) as p:
            p.hgrad(GOLD_L, GOLD)
    # the serpents' bodies, coiling up the shaft: dark-gold bands winding round it, a coloured scale on each
    for i, face in enumerate(sides(shaft)):
        with paint(face) as p:
            W, H = p.img.width, p.img.height
            for y in range(int(H * 0.04), H):
                x = (y + i * W) % (2 * W)
                if x < W:
                    p.px(x, y, GOLD_D)
                    if x + 1 < W:
                        p.px(x + 1, y, shade(GOLD_D, 0.8))
                    if y % 9 == 0:
                        p.px(x, y, SERPENT_GEMS[(y // 9) % 7])
    # collars of gold and purple up the shaft, a pointed foot
    for y, kind in ((bottom - 0.6, "foot"), (11.0, "ring"), (19.5, "band"), (top - 1.0, "band")):
        if kind == "foot":
            c = bone.cube((X - 1, y, Z - 1), (2, 2, 2), inflate=-0.25, rotation=(0, 45, 0), pivot=(X, y, Z))
            gold(c, dark=True)
        elif kind == "ring":
            c = bone.cube((X - 1, y, Z - 1), (2, 1, 2), inflate=-0.2)
            gold(c)
        else:
            c = bone.cube((X - 1, y, Z - 1), (2, 1, 2), inflate=-0.1)
            toon(c, ROBE)
            for face in sides(c):
                with paint(face) as p:
                    p.rect(0, 0, p.w, 0.25, GOLD).rect(0, p.h - 0.25, p.w, p.h, GOLD)
                    glow_dot(p, p.img.width // 2, p.img.height // 2, VIOLET, VIOLET_L, 0)
    # the crown: a gold cup from which the serpents rise
    cup = bone.cube((X - 1.5, top, Z - 1.5), (3, 2, 3), inflate=-0.1)
    toon_metal(cup, GOLD, trim=GOLD_D)
    with paint(cup.top) as p:
        p.fill(GOLD_D)
    stem = bone.cube((X - 0.5, top + 1.5, Z - 0.5), (1, 3, 1), inflate=0.05)
    gold(stem)
    # the dark aura gem, a diamond at the heart of the crown
    core = bone.cube((X - 1, top + 4.2, Z - 1), (2, 3, 2), inflate=0.05, rotation=(0, 45, 0), pivot=(X, top + 5.7, Z))
    for face in core.faces:
        with paint(face) as p:
            W, H = p.img.width, p.img.height
            for x in range(W):
                for y in range(H):
                    d = abs((x + 0.5) / W - 0.5) * 2 + abs((y + 0.5) / H - 0.5) * 1.2
                    p.px(x, y, mix(VIOLET_L, "#14041e", min(1.0, d * 0.9)) if d < 0.7 else mix("#14041e", VIOLET, min(1.0, (d - 0.7) * 1.6)))
            p.px(W // 2 - 1, H // 2 - 2, "#ffffff")
    tip = bone.cube((X - 0.5, top + 7.0, Z - 0.5), (1, 1, 1), inflate=-0.08, rotation=(45, 45, 0), pivot=(X, top + 7.5, Z))
    gem(tip, VIOLET)
    # the serpents: each rises from the cup's rim, arcs outward and turns its head down, a gem in its jaws
    for s in range(7):
        a = s * 360 / 7 + 10
        out = np.array([math.sin(math.radians(a)), 0.0, math.cos(math.radians(a))])
        point = np.array([X, top + 1.0, Z]) + out * 0.95
        segs = [(1, 3, 6, 0.06), (1, 2, 30, 0.02), (1, 2, 68, 0.0), (1, 1, 118, 0.18)]
        for j, (w, length, tilt, inf) in enumerate(segs):
            rot = (-tilt, a, 0)
            c = bone.cube((point[0] - w / 2, point[1], point[2] - w / 2), (w, length, w), inflate=inf, rotation=rot, pivot=tuple(point))
            serpent(c, s, head=j == len(segs) - 1)
            point = point + _rot(*rot) @ np.array([0, length - 0.3, 0])
        g = bone.cube((point[0] - 0.5, point[1] - 0.6, point[2] - 0.5), (1, 1, 1), inflate=-0.12)
        gem(g, SERPENT_GEMS[s])


def serpent(c, s, head=False):
    tint = mix(GOLD_L, SERPENT_GEMS[s], 0.08)
    for face in c.faces:
        with paint(face) as p:
            p.vgrad(mix(tint, "#ffffff", 0.2), GOLD)
            W, H = p.img.width, p.img.height
            if face in sides(c):
                for y in range(1, H, 2):  # rows of scales, belly lit by the gem
                    p.px((y // 2) % max(1, W - 1), y, shade(tint, 0.72))
                p.px(0, 0, mix(tint, "#ffffff", 0.6))
            if head and face in sides(c):
                p.px(1, 1, SERPENT_GEMS[s]).px(W - 2, 1, SERPENT_GEMS[s])  # eyes lit by the gem
                p.px(W // 2, H - 1, "#ffffff")  # a fang


def dark_halo(f):
    """A faint halo of dark power behind his back: a ring of small, glowing dark-violet runes."""
    cy, cz, r = 27.0, f.back + 5.2, 7.6
    halo = f.m.bone("dark_halo", (0, cy, cz), parent="body")
    n = 12
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = math.sin(a) * r, cy + math.cos(a) * r
        c = halo.cube((x - 1, y - 1, cz - 0.5), (2, 2, 1), inflate=-0.08, rotation=(0, 0, -math.degrees(a)), pivot=(x, y, cz))
        for face in c.faces:
            with paint(face) as p:
                W, H = p.img.width, p.img.height
                if face in (c.front, c.back):
                    for xx in range(W):
                        for yy in range(H):
                            d = math.hypot((xx + 0.5) / W - 0.5, (yy + 0.5) / H - 0.5)
                            p.px(xx, yy, VIOLET_D if d < 0.36 else VIOLET if d < 0.5 else CLEAR)
                    g = GLYPHS[k % 8]
                    sc = max(1, W // 5)
                    ox, oy = (W - 3 * sc) // 2, (H - 4 * sc) // 2
                    for j, row in enumerate(g):
                        for i, ch in enumerate(row[::-1] if face is c.back else row):
                            if ch == "#":
                                for u in range(sc):
                                    for v in range(sc):
                                        p.px(ox + i * sc + u, oy + j * sc + v, VIOLET_L if (i + j) % 2 == 0 else "#c890ff")
                else:
                    p.fill(VIOLET)
        # a faint mote of power between each pair of runes
        a2 = a + math.pi / n
        x2, y2 = math.sin(a2) * r, cy + math.cos(a2) * r
        m = halo.cube((x2 - 0.5, y2 - 0.5, cz - 0.5), (1, 1, 1), inflate=-0.22, rotation=(0, 0, 45), pivot=(x2, y2, cz))
        for face in m.faces:
            with paint(face) as p:
                p.fill(mix(VIOLET_D, VIOLET, 0.5))
                p.px(p.img.width // 2, p.img.height // 2, VIOLET_L)
    return halo


# ------------------------------------------------------------------------------------------ the build
def _dress(f, L_):
    _cmp.clothe(f, ROBE, ROBE, ROBE_D, neckline="high", trim=GOLD)
    for c in f.legs_c[0::2]:  # the thighs, hidden under the robe: left square (no bevel boxes spent on them)
        c.rotation, c.pivot = (0, 0, 0), (0, 0, 0)
    skull(f)
    chest(f)
    robe_skirt(f)
    sleeves_and_hands(f)
    shoulders(f)
    collar(f)
    cape(f)
    staff(f)
    dark_halo(f)


def build():
    look, _dress0, bones = npcs.PEOPLE[KEY]
    return npcs.build_person(KEY, look, _dress, bones)()
