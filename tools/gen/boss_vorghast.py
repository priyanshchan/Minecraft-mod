"""v11.4 boss: Vor'ghast, the Demon God of the Withered Crown (all art is original).

Sealed away by heroes two centuries ago, now risen: a towering demon king of cracked obsidian hide split by
molten veins, a crown of withered, blackened gold grown into a ring of curving horns, burning eyes in a gaunt,
regal face over a fanged jaw, great tattered wings lit through their holes by embers, layered armour of
corroded gold and black iron (skulls and thorns), a ragged crimson mantle and loincloth, clawed hands,
digitigrade legs, chains hung with embers, and a jagged black-iron flamberge with a molten edge.

Built on the frame of `evil_lord_wrath` (monsters.demon): the same bones, parents and pivots (root, body, head,
rightArm, leftArm, rightLeg, leftLeg, weapon, offhand, rightWing, leftWing), so its animations drive this model.
"""
from __future__ import annotations

import math
import random

import numpy as np

from modelkit import shade, mix
from companions import R, paint, toon, toon_metal, pixel_shade, hollow, sides, _rot
from monsters import Rig, flame

KEY = "vorghast"

# ------------------------------------------------------------------------------------------ palette
OBS = "#14101a"        # obsidian (the darkest tone)
HIDE = "#261e2c"       # obsidian hide as painted (lit a little so the shapes still read)
FACET = "#4a3e58"      # glassy light on the cracked facets
EMBER = "#ff6a1a"
EMBER_L = "#ffd27a"
EMBER_D = "#8a2408"
WGOLD = "#8a6a2a"      # withered gold
WGOLD_D = "#4e3a16"
IRON = "#2c2832"       # black iron
CRIMSON = "#5a1418"
BONE_C = "#d9ceb2"
CLAW = "#1a1418"

TRANSPARENT = (0, 0, 0, 0)


# ------------------------------------------------------------------------------------------ materials
def _facets(p, rnd, n):
    """Short glassy streaks: the light on cracked obsidian."""
    W, H = p.img.width, p.img.height
    for _ in range(n):
        x, y = rnd.randrange(W), rnd.randrange(H)
        dx = rnd.choice((-1, 1))
        for k in range(rnd.randint(1, 3)):
            if 0 <= x + k * dx < W and 0 <= y + k < H and p.img.getpixel((x + k * dx, y + k))[3]:
                p.img.putpixel((x + k * dx, y + k), mix(p.img.getpixel((x + k * dx, y + k)), FACET, 0.55))


def _veins(p, rnd, n, color=EMBER, core=EMBER_L, halo=EMBER_D, y0=0):
    """Molten veins: crooked lines running down the face, a dark-red halo, hot cores here and there."""
    W, H = p.img.width, p.img.height
    lit = set()
    for _ in range(n):
        x, y = rnd.randrange(W), rnd.randrange(max(1, min(H - 1, y0)), H) if y0 else rnd.randrange(H)
        dx = rnd.choice((-1, 1))
        path = []
        for k in range(rnd.randint(3, max(4, H // 2 + 2))):
            if not (0 <= x < W and 0 <= y < H):
                break
            path.append((x, y))
            y += 1
            if rnd.random() < 0.5:
                x += dx
            if rnd.random() < 0.18:
                dx = -dx
        for x, y in path:
            for hx, hy in ((x - 1, y), (x + 1, y), (x, y - 1)):
                if 0 <= hx < W and 0 <= hy < H and (hx, hy) not in lit and p.img.getpixel((hx, hy))[3]:
                    p.img.putpixel((hx, hy), mix(p.img.getpixel((hx, hy)), halo, 0.55))
        for i, (x, y) in enumerate(path):
            if p.img.getpixel((x, y))[3]:
                p.px(x, y, mix(core, "#ffffff", 0.2) if i % 4 == 1 else (core if i % 4 == 2 else color))
                lit.add((x, y))


def hide(c, seed=0, density=1.0, color=HIDE):
    """Cracked obsidian hide split by glowing molten veins."""
    toon(c, color)
    rnd = random.Random(seed * 977 + 13)
    for f in sides(c):
        with paint(f) as p:
            area = p.img.width * p.img.height
            _facets(p, rnd, max(1, area // 22))
            n = int(area / 55 * density)
            if n == 0 and density > 0 and area >= 12 and rnd.random() < 0.6 * density:
                n = 1
            _veins(p, rnd, n)
    return c


def _corrode(p, rnd, base, n):
    W, H = p.img.width, p.img.height
    for _ in range(n):
        x, y = rnd.randrange(W), rnd.randrange(H)
        for dx, dy in ((0, 0), (1, 0), (0, 1)):
            if rnd.random() < 0.8 and 0 <= x + dx < W and 0 <= y + dy < H and p.img.getpixel((x + dx, y + dy))[3]:
                p.img.putpixel((x + dx, y + dy), mix(p.img.getpixel((x + dx, y + dy)), base, 0.6))


def iron(c, trim=WGOLD, seed=0, slits=False):
    """Black iron, pitted, with a withered-gold trim; `slits` lets molten light show through."""
    toon_metal(c, IRON, trim)
    rnd = random.Random(seed * 31 + 7)
    for f in sides(c) + [c.top]:
        with paint(f) as p:
            _corrode(p, rnd, "#14121a", max(1, p.img.width * p.img.height // 30))
            if slits and f in sides(c) and p.img.height >= 6 and p.img.width >= 4:
                y = p.img.height // 2
                for x in range(1, p.img.width - 1):
                    if x % 3:
                        p.px(x, y, EMBER if x % 3 == 1 else EMBER_L)
                        p.px(x, y + 1, EMBER_D)
    return c


def gold(c, trim=None, seed=0):
    """Withered, blackened gold."""
    toon_metal(c, WGOLD, trim)
    rnd = random.Random(seed * 53 + 3)
    for f in c.faces:
        with paint(f) as p:
            _corrode(p, rnd, "#1e160c", max(1, p.img.width * p.img.height // 14))
    return c


def cloth(c, color=CRIMSON, trim=WGOLD, seed=0, tatter=3, top_trim=True, sigil=False, holes=2):
    """A ragged, heavy cloth: folds, a gold border, a torn hem with a few holes burnt through."""
    toon(c, color)
    rnd = random.Random(seed * 17 + 5)
    for f in sides(c):
        with paint(f) as p:
            W, H = p.img.width, p.img.height
            for x in range(W):  # folds
                k = (x + seed) % 4
                if k in (0, 3):
                    for y in range(H):
                        col = p.img.getpixel((x, y))
                        if col[3]:
                            p.img.putpixel((x, y), shade(col, 0.78 if k == 0 else 1.12))
            if top_trim and H >= 6:
                for x in range(W):
                    p.px(x, 1, mix(trim, "#ffffff", 0.15))
                    p.px(x, 2, shade(trim, 0.7))
                    if x % 3 == 1 and H >= 10:
                        p.px(x, 4, shade(trim, 0.85))
            if sigil and W >= 8 and H >= 12:  # the withered crown, stitched in gold
                cx, cy = W // 2, 7
                for dx in range(-3, 4):
                    p.px(cx + dx, cy + 2, trim)
                for dx in (-3, -1, 1, 3):
                    p.px(cx + dx, cy + 1, trim).px(cx + dx, cy, shade(trim, 1.2))
                for dx in (-3, 0, 3):
                    p.px(cx + dx, cy - 1, trim)
                p.px(cx, cy + 1, EMBER).px(cx, cy + 4, trim).px(cx, cy + 5, shade(trim, 0.8))
            if f in (c.front, c.back) and holes:
                for _ in range(holes):
                    hx, hy = rnd.randrange(1, max(2, W - 2)), rnd.randrange(H // 2, max(H // 2 + 1, H - 3))
                    p.px(hx, hy, TRANSPARENT).px(hx + 1, hy, TRANSPARENT)
                    for ex, ey in ((hx - 1, hy), (hx + 2, hy), (hx, hy - 1), (hx + 1, hy + 1)):
                        if 0 <= ex < W and 0 <= ey < H and p.img.getpixel((ex, ey))[3]:
                            p.px(ex, ey, EMBER if rnd.random() < 0.5 else EMBER_D)
            for x in range(W):  # the torn hem, singed
                cut = rnd.randint(0, tatter * 2) if rnd.random() < 0.75 else 0
                for k in range(cut):
                    p.px(x, H - 1 - k, TRANSPARENT)
                y = H - 1 - cut
                if 0 <= y < H and p.img.getpixel((x, y))[3]:
                    p.px(x, y, shade(color, 0.55) if rnd.random() < 0.6 else EMBER_D)
    return c


def glowing(c, color=EMBER, core=EMBER_L):
    return flame(c, color, core)


SKULL6 = [".XXXX.", "XXXXXX", "XEXXEX", "XEXXEX", ".XXXX.", ".XKXK."]
SKULL8 = ["..XXXX..", ".XXXXXX.", "XXXXXXXX", "XEEXXEEX", "XEYXXYEX", "XXXKKXXX", ".XXXXXX.", ".XKXXKX."]


def skull_art(p, rows, ox, oy, color=BONE_C):
    pal = {"X": color, "E": EMBER, "Y": EMBER_L, "K": "#0c0a10"}
    p.art(rows, pal, ox, oy)
    for j, row in enumerate(rows):  # shade the lower half
        for i, ch in enumerate(row):
            if ch == "X" and j >= len(rows) // 2:
                p.px(ox + i, oy + j, shade(color, 0.8))
    return p


# ------------------------------------------------------------------------------------------ parts
def upseg(bone, base, w, length, d, rot, paint_fn=None, inflate=0.0):
    """A box standing on `base` (its bottom centre), turned about that point; returns it and its far end."""
    b = np.array(base, float)
    c = bone.cube((b[0] - w / 2, b[1], b[2] - d / 2), (w, length, d), inflate, rot, tuple(b))
    if paint_fn:
        paint_fn(c)
    return c, b + _rot(*rot) @ np.array([0, length - 0.35, 0])


def downseg(bone, top, w, length, d, rot, paint_fn=None, inflate=0.0):
    """A box hanging from `top` (its top centre), turned about that point; returns it and its far end."""
    t = np.array(top, float)
    c = bone.cube((t[0] - w / 2, t[1] - length, t[2] - d / 2), (w, length, d), inflate, rot, tuple(t))
    if paint_fn:
        paint_fn(c)
    return c, t + _rot(*rot) @ np.array([0, -length + 0.35, 0])


def horn_paint(base, tip, g0, g1, glow_tip=False):
    def fn(c):
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, base, tip=tip, grad=(g0, g1), span=1.6)
                if f in sides(c) and p.img.height >= 4:  # growth rings
                    for y in range(1, p.img.height, 3):
                        for x in range(p.img.width):
                            col = p.img.getpixel((x, y))
                            if col[3]:
                                p.img.putpixel((x, y), shade(col, 0.72))
                if glow_tip and f is not c.bottom:
                    W = p.img.width
                    for x in range(W):
                        p.px(x, 0, EMBER_L if f is c.top else EMBER)
                        p.px(x, 1, EMBER if f is c.top else mix(EMBER, base, 0.4))
    return fn


def horn(bone, base, parts, color=OBS, tip=WGOLD, glow=True):
    """A horn as boxes standing end to end; parts = (w, length, d, rotation)."""
    total = sum(q[1] for q in parts)
    done, point = 0, np.array(base, float)
    out = []
    for i, (w, length, d, rot) in enumerate(parts):
        g0, g1 = done / total, (done + length) / total
        c, point = upseg(bone, point, w, length, d, rot, horn_paint(color, tip, g0, g1, glow and i == len(parts) - 1))
        out.append(c)
        done += length
    return out


def thorn(bone, base, length, rot, w=1, color=WGOLD, tip=EMBER):
    def fn(c):
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, tip, tip=color, grad=(0.0, 1.0), span=1.4, metal=True)
    return upseg(bone, base, w, length, w, rot, fn, inflate=-0.15)[0]


def chain(bone, top, links, ember=True):
    """Black iron links hanging from `top`, an ember caught in the last."""
    x, y, z = top
    for i in range(links):
        link = bone.cube((x - 0.5, y - 2, z - 0.5), (1, 2, 1), -0.22 if i % 2 else -0.12)
        for f in link.faces:
            with paint(f) as p:
                p.fill(shade(IRON, 1.5 if i % 2 else 1.25))
                if f in sides(link):
                    p.px(0, 0, mix(IRON, "#ffffff", 0.5))
                    p.px(1, 2, "#08060a").px(0, 2, "#08060a")
        y -= 1.55
    if ember:
        coal = bone.cube((x - 0.5, y - 1.3, z - 0.5), (1, 1, 1), 0.05)
        glowing(coal)


def claw(bone, base, length, rot):
    def fn(c):
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, "#3a3040", tip=CLAW, grad=(0.0, 1.0), span=1.2)
    return downseg(bone, base, 1, length, 1, rot, fn, inflate=-0.12)[0]


# ------------------------------------------------------------------------------------------ the head
FACE = [
    "..............",
    "..............",
    "..............",
    "dhhhhhlvlhhhhd",
    "kkkkhhllhhkkkk",
    "hkkkkkllkkkkkh",
    "drYYEkllkEYYrd",
    "drrEkhllhkErrd",
    "dkhhhhllhhhhkd",
    "dkdhhkkkkhhdkd",
    "dkdhhhhhhhhdkd",
    "dkkwkkkkkkwkkd",
    "kkkkkkkkkkkkkk",
    "kkkkkkkkkkkkkk",
]
JAW = [
    "dwkkkkkkwd",
    "kwEYYYYEwk",
    "dkwkwwkwkd",
    "ddhhddhhdd",
]


def build_head(rig):
    head, sk = rig.head, rig.skull
    top = rig.top
    hide(sk, 1, 0.6)
    pal = {"d": shade(HIDE, 0.7), "h": HIDE, "l": mix(HIDE, FACET, 0.5), "v": EMBER, "k": "#0a070c",
           "r": EMBER_D, "E": EMBER, "Y": EMBER_L, "w": BONE_C}
    with paint(sk.front) as p:
        assert all(len(r) == 14 for r in FACE)
        p.art(FACE, pal, 0, 0)
    # the brows: two heavy ridges sloping down to the nose, a scowl
    for sx in (-1, 1):
        b = head.cube((sx * 1.9 - 2, top + 4.0, sk.origin[2] - 0.8), (4, 1, 2), 0.05, (0, 0, sx * 12), (sx * 0.2, top + 4.5, sk.origin[2]))
        toon(b, shade(HIDE, 0.85))
        with paint(b.front) as p:
            p.rect(0, 0.5, p.w, p.h, "#0a070c")
    # cheekbones: gaunt, sharp
    for sx in (-1, 1):
        cb = head.cube((sx * 2.9 - 0.5, top + 1.5, sk.origin[2] - 0.6), (1, 2, 3), 0.0, (0, 0, sx * -10), (sx * 2.9, top + 2.5, sk.origin[2]))
        hide(cb, 4 + sx, 0.0)
    # the fanged jaw, its throat molten
    jaw = head.cube((-2.5, top - 1.2, sk.origin[2] - 0.6), (5, 2, 4), 0.1)
    hide(jaw, 2, 0.3)
    with paint(jaw.front) as p:
        p.art(JAW, pal, 0, 0)
    chin = head.cube((-1, top - 2.6, sk.origin[2] - 0.2), (2, 2, 2), -0.1, (-20, 0, 0), (0, top - 1.2, sk.origin[2] + 0.5))
    hide(chin, 3, 0.0)
    for sx in (-1, 1):  # long upper fangs over the jaw
        fang = head.cube((sx * 1.6 - 0.5, top - 1.4, sk.origin[2] - 0.9), (1, 2, 1), -0.18)
        for f in fang.faces:
            with paint(f) as p:
                pixel_shade(p, "#f4eedc", tip=BONE_C, grad=(0.0, 1.0), span=1.0)
    # swept-back pointed ears
    for sx in (-1, 1):
        ear, _ = upseg(head, (sx * 3.6, top + 3.0, 0.5), 1, 4, 2, (-60, 0, sx * 55), lambda c: hide(c, 9, 0.5))
    # the crown: a band of withered gold, ember gems, broken points, grown into a ring of horns
    band = head.cube((-4, top + 5, -4), (8, 2, 8), 0.15)
    gold(band, WGOLD_D, 11)
    hollow(band)
    with paint(band.front) as p:
        p.rect(3.5, 0.5, 4.5, 1.5, EMBER).px(7, 1, EMBER_L).px(8, 1, EMBER_L)
        p.rect(1, 0.6, 1.5, 1.4, EMBER_D).rect(6.5, 0.6, 7, 1.4, EMBER_D)
    for f in (band.left, band.right, band.back):
        with paint(f) as p:
            p.rect(3.5, 0.6, 4.5, 1.4, EMBER)
    # the crown's front plate: a peak of gold over the brow, a gem burning in it
    peak = head.cube((-1.5, top + 5.5, -4.6), (3, 3, 1), 0.0)
    gold(peak, None, 12)
    with paint(peak.front) as p:
        p.poly([(0, 0), (0.6, 0), (1.5, 1.2), (2.4, 0), (3, 0), (3, 0.2), (1.5, 0.2)], (0, 0, 0, 0))
        p.clear(0, 0, 0.5, 1.2).clear(2.5, 0, 3, 1.2)
        p.rect(1, 1.2, 2, 2.4, EMBER_D).rect(1.25, 1.5, 1.75, 2.1, EMBER_L)
    # points round the band, some broken
    pts = [(-3.5, -4.1, 2, 0), (-1.8, -4.1, 1, 0), (1.8, -4.1, 1, 0), (3.5, -4.1, 2, 0),
           (-4.1, -1.5, 2, 1), (4.1, -1.5, 1, 1), (-4.1, 1.8, 1, 1), (4.1, 1.8, 2, 1), (-2, 4.1, 2, 0), (2, 4.1, 1, 0)]
    for x, z, length, _ in pts:
        tilt = 14
        rot = (-(z / 4.1) * tilt if abs(z) > 3 else 0, 0, (x / 4.1) * tilt if abs(x) > 3 else 0)
        upseg(head, (x, top + 6.8, z), 1, length, 1, rot, lambda c: gold(c, None, 13), -0.1)
    # the great horns: out from the temples, sweeping back and up, the tips hot
    for sx in (-1, 1):
        horn(head, (sx * 3.6, top + 5.6, -0.5), [(3, 4, 3, (-10, 0, sx * 70)), (2, 4, 2, (-25, 0, sx * 35)),
                                                (2, 4, 2, (-35, 0, sx * 5)), (1, 4, 1, (-20, 0, sx * -20))],
             OBS, WGOLD, True)
        # the ring's lesser horns, over the brow and behind
        horn(head, (sx * 2.6, top + 6.8, -3.4), [(1, 3, 1, (12, 0, sx * 18)), (1, 3, 1, (-12, 0, sx * 8))], OBS, WGOLD, True)
        horn(head, (sx * 2.4, top + 6.8, 3.2), [(1, 3, 1, (-30, 0, sx * 12)), (1, 2, 1, (-60, 0, sx * 6))], OBS, WGOLD, True)
    horn(head, (0, top + 6.8, 3.6), [(1, 3, 1, (-40, 0, 0)), (1, 2, 1, (-70, 0, 0))], OBS, WGOLD, True)
    # a mane of black spines down the back of the skull
    for k, (y, rx) in enumerate(((top + 5, -70), (top + 3, -80), (top + 1, -95))):
        upseg(head, (0, y, sk.origin[2] + sk.size[2] - 0.3), 1, 3 - k // 2, 1, (rx, 0, 0), horn_paint(OBS, EMBER_D, 0, 1))


# ------------------------------------------------------------------------------------------ the body
def build_body(rig):
    body = rig.body
    hide(rig.torso, 2, 1.4)
    with paint(rig.torso.front) as p:  # the belly's plates of rock, ridged
        for y in (8.2, 9.6, 11.0):
            p.rect(2.0, y, p.w - 2.0, y + 0.5, "#0c0a10")
        p.rect(p.w / 2 - 0.25, 7.0, p.w / 2 + 0.25, 12.0, "#0c0a10")
    # the cuirass of black iron, gold-trimmed, molten light in its seams
    cu = body.cube((-5, 19, -3), (10, 8, 6), 0.0)
    iron(cu, WGOLD, 1)
    hollow(cu)
    with paint(cu.front) as p:
        p.rect(0, 3.8, p.w, 4.2, EMBER_D)
        for x in range(1, p.img.width - 1, 3):
            p.px(x, int(4 * R), EMBER)
    with paint(cu.back) as p:  # the back: a ridge of plates
        for k in range(3):
            p.rect(3 + k * 0.5, 1.5 + k * 2.2, p.w - 3 - k * 0.5, 2.2 + k * 2.2, shade(IRON, 0.6))
    # pectoral plates of withered gold, layered over the iron
    for sx in (-1, 1):
        pec = body.cube((sx * 2.6 - 2, 22.2, -3.5), (4, 4, 1), 0.0, (0, sx * -8, sx * 4), (sx * 2.6, 24, -3))
        gold(pec, WGOLD_D, 2 + sx)
        with paint(pec.front) as p:
            for k in range(3):  # thorn tracery
                p.line([(0.4 + k * 1.2, 0.6), (1.0 + k * 1.2, 1.6), (0.6 + k * 1.2, 3.2)], WGOLD_D)
                p.px(int((1.0 + k * 1.2) * R), int(1.6 * R), EMBER_D)
    # the keel: a gold spine with a skull, its eyes burning
    keel = body.cube((-1.5, 19.6, -3.9), (3, 7, 1), 0.0)
    gold(keel, None, 3)
    with paint(keel.front) as p:
        skull_art(p, SKULL6, 0, 1, mix(BONE_C, WGOLD, 0.35))
        p.rect(1.25, 4.5, 1.75, 6.6, EMBER).rect(1.4, 6.6, 1.6, 7, EMBER_L)
    # gorget: a collar of gold round the neck, thorns standing from it
    gor = body.cube((-4, 25.5, -3.2), (8, 2, 6), 0.25)
    gold(gor, WGOLD_D, 4)
    hollow(gor)
    for x, z, rot in ((-3.6, -3.0, (20, 0, -20)), (3.6, -3.0, (20, 0, 20)), (-4.2, 0, (0, 0, -35)), (4.2, 0, (0, 0, 35)),
                      (-3.6, 2.6, (-25, 0, -20)), (3.6, 2.6, (-25, 0, 20))):
        thorn(body, (x, 27.3, z), 2, rot)
    # the belt and its skull buckle, chains slung from it, embers in their ends
    belt = body.cube((-5, 14, -3), (10, 2, 6), 0.0)
    iron(belt, WGOLD, 5)
    hollow(belt)
    buckle = body.cube((-1.5, 13.4, -3.8), (3, 3, 1), 0.0)
    gold(buckle, None, 6)
    with paint(buckle.front) as p:
        skull_art(p, SKULL6, 0, 0, mix(BONE_C, WGOLD, 0.25))
    for sx in (-1, 1):
        chain(body, (sx * 4.4, 14.2, -3.3), 3)
        chain(body, (sx * 5.2, 14.4, 0.0), 4)
    # loincloth: a ragged crimson panel in front, a longer one behind, both singed
    front = body.cube((-2.5, 3, -3.6), (5, 11, 1), 0.0, (-4, 0, 0), (0, 14, -3.1))
    cloth(front, CRIMSON, WGOLD, 1, 2, True, True)
    rear = body.cube((-3, 2, 3.1), (6, 12, 1), 0.0, (8, 0, 0), (0, 14, 3.1))
    cloth(rear, shade(CRIMSON, 0.9), WGOLD, 2, 3, True, False)
    # the mantle: a high ragged collar and two long tails of crimson down the back, between the wings
    col = body.cube((-4.5, 24.5, 3.4), (9, 5, 1), 0.0, (-22, 0, 0), (0, 24.5, 3.9))
    cloth(col, shade(CRIMSON, 0.85), WGOLD, 3, 2, False, False, 0)
    with paint(col.front) as p:
        p.rect(0, p.h - 0.5, p.w, p.h, WGOLD)
    for sx in (-1, 1):
        x0 = 1.2 if sx > 0 else -5.2
        m = body.cube((x0, 6, 3.0), (4, 19, 1), 0.0, (9, 0, sx * -4), (x0 + 2, 25, 3.0))
        cloth(m, CRIMSON, WGOLD, 4 + sx, 4, True, False, 3)
    # a long tail, ridged with bone spines, a barbed tip
    point = np.array([0, 15.5, 2.8])
    parts = [(2, 4, 2, (-60, 0, 0)), (2, 4, 2, (-75, 0, 6)), (1, 4, 1, (-85, 0, -4)), (1, 3, 1, (-75, 0, -10))]
    for i, (w, length, d, rot) in enumerate(parts):
        c, nxt = downseg(body, point, w, length, d, rot, lambda c, i=i: hide(c, 20 + i, 1.0))
        if i < 3:
            thorn(body, tuple(point + np.array([0, 0.4, 0])), 2, (rot[0] + 110, 0, 0), color=OBS, tip=WGOLD)
        point = nxt
    barb = body.cube((point[0] - 1.5, point[1] - 0.5, point[2] - 0.5), (3, 1, 2), 0.0, (parts[-1][3][0], 0, 0), tuple(point))
    gold(barb, None, 8)
    upseg(body, point, 1, 2, 1, (parts[-1][3][0] - 160, 0, 0), horn_paint(OBS, EMBER, 0, 1, True))


# ------------------------------------------------------------------------------------------ the arms
def build_arms(rig):
    for k, (limb, sx) in enumerate(zip(rig.arm_l, (-1, 1))):
        bone = limb.bone
        hide(rig.arms_c[k], 30 + k, 1.0)
        cx = limb.x0 + limb.w / 2  # +-6
        out = limb.x0 if sx < 0 else limb.x0 + limb.w  # the outer face's x
        # a heavy, corded upper arm
        ua = bone.cube((cx - 2 + sx * 0.4, 19, -2), (4, 6, 4), 0.0)
        hide(ua, 32 + k, 1.3)
        # the vambrace, gold cuff, thorns down its outer edge
        vb = bone.cube((cx - 2, 14, -2), (4, 5, 4), 0.25)
        iron(vb, WGOLD, 34 + k, True)
        cuff = bone.cube((cx - 2, 18.2, -2), (4, 1, 4), 0.5)
        gold(cuff, None, 36 + k)
        hollow(cuff)
        for j in range(3):
            thorn(bone, (out + sx * 0.1, 14.6 + j * 1.5, 0), 2, (0, 0, sx * 70), color=WGOLD, tip=EMBER)
        # the clawed hand
        fist = bone.cube((cx - 2, 10.5, -2), (4, 3, 4), 0.0)
        hide(fist, 38 + k, 0.5)
        with paint(fist.front) as p:
            for j in range(4):
                p.rect(j + 0.2, 0.4, j + 0.8, 1.0, mix(HIDE, FACET, 0.6))  # knuckles
        for j in range(4):
            x = cx - 1.5 + j
            if sx < 0:  # the sword hand: talons curled over the grip
                claw(bone, (x, 11.0, -2.0), 2, (-55, 0, 0))
            else:  # the open hand: long hooked talons
                claw(bone, (x, 10.8, -1.4), 3, (-25 + j * 3, 0, (j - 1.5) * -6))
        if sx < 0:
            claw(bone, (cx + 1.8, 12.4, -1.5), 2, (-40, 0, 40))  # the thumb
        else:
            claw(bone, (cx - 1.8, 12.0, -1.5), 2, (-30, 0, -30))
        # the pauldron: a dome of iron, gold lames below it, a skull on its face, thorns on its crest
        rz = -sx * 14
        dome = bone.cube((cx - 3, 23.2, -3), (6, 4, 6), 0.2, (0, 0, rz), (cx, 27, 0))
        iron(dome, WGOLD, 40 + k)
        with paint(dome.top) as p:
            p.rect(p.w / 2 - 0.5, 0, p.w / 2 + 0.5, p.h, WGOLD)
        for j, (y, h, rzz, mat) in enumerate(((21.4, 3, -sx * 22, "gold"), (19.6, 3, -sx * 30, "iron"))):
            lame = bone.cube((cx - 2.6 + sx * 0.6, y, -2.8), (5, h, 6), 0.1, (0, 0, rzz), (cx, 24.5, 0))
            if mat == "gold":
                gold(lame, WGOLD_D, 42 + k)
            else:
                iron(lame, WGOLD, 44 + k, True)
            hollow(lame)
        # the skull boss on the pauldron's outer face
        sk = bone.cube((out + sx * 1.3 - 1, 22.6, -1.5), (2, 3, 3), 0.0, (0, 0, rz), (cx, 27, 0))
        gold(sk, None, 46 + k)
        with paint(sk.right if sx < 0 else sk.left) as p:
            skull_art(p, SKULL6, 0, 0, mix(BONE_C, WGOLD, 0.2))
        # thorns along the crest, curving up and out
        for j, z in enumerate((-2.0, 0.0, 2.0)):
            base = (cx + sx * (1.2 + 0.5 * (j == 1)), 27.0 + 0.2 * (j == 1), z)
            horn(bone, base, [(1, 3 + (j == 1), 1, (-z * 8, 0, sx * 35)), (1, 2, 1, (-z * 10, 0, sx * 10))], OBS, WGOLD, True)
        # chains from the pauldron's front edge
        chain(bone, (cx + sx * 2.0, 20.0, -3.0), 3)
        chain(bone, (cx + sx * 0.4, 19.6, -3.0), 2, False)


# ------------------------------------------------------------------------------------------ the legs
def build_legs(rig):
    for k, (limb, sx) in enumerate(zip(rig.leg_l, (-1, 1))):
        bone = limb.bone
        bone.cubes.remove(rig.legs_c[k])  # rebuilt as a digitigrade leg
        cx = limb.x0 + limb.w / 2
        # haunch and thigh, slanting forward to a high knee
        thigh, knee = downseg(bone, (cx, 14.6, 0.2), 4, 8, 5, (-24, 0, 0), lambda c: hide(c, 50 + k, 1.2), 0.15)
        # an iron tasset over the thigh's front and outer side
        tas = bone.cube((cx - 2.5, 14.6 - 5, 0.2 - 3.1), (5, 5, 1), 0.0, (-24, 0, sx * -6), (cx, 14.6, 0.2))
        iron(tas, WGOLD, 52 + k)
        with paint(tas.front) as p:
            p.rect(p.w / 2 - 0.25, 1, p.w / 2 + 0.25, p.h - 0.5, EMBER_D).rect(p.w / 2 - 0.25, 2, p.w / 2 + 0.25, 3, EMBER)
        # the shin, slanting back to a raised heel
        shin, ankle = downseg(bone, tuple(knee + np.array([0, 0.4, 0])), 3, 7, 3, (36, 0, 0), lambda c: hide(c, 54 + k, 0.8))
        greave = bone.cube(tuple(np.array(shin.origin) + np.array([0, 1, -0.2])), (3, 5, 3), 0.35, (36, 0, 0), shin.pivot)
        iron(greave, WGOLD, 56 + k, True)
        hollow(greave)
        # the knee: a gold cop and a spike
        kc = bone.cube((knee[0] - 1.5, knee[1] - 1.2, knee[2] - 2.2), (3, 3, 2), 0.15)
        gold(kc, WGOLD_D, 58 + k)
        with paint(kc.front) as p:
            p.rect(1, 1, 2, 2, EMBER_D).rect(1.25, 1.25, 1.75, 1.75, EMBER)
        thorn(bone, tuple(knee + np.array([0, 0.2, -2.2])), 3, (70, 0, 0), color=WGOLD, tip=EMBER_L)
        # the raised foot: a short upright bone to the toes
        meta, foot = downseg(bone, tuple(ankle + np.array([0, 0.3, 0])), 2, 3, 2, (-22, 0, 0), lambda c: hide(c, 60 + k, 0.4), 0.1)
        pad = bone.cube((cx - 1.5, 0, foot[2] - 1.8), (3, 1, 3), 0.0)
        hide(pad, 62 + k, 0.0)
        for j, dx in enumerate((-1.1, 0.0, 1.1)):  # three toes, splayed, black talons
            ln = 3 if j == 1 else 2
            toe = bone.cube((cx + dx - 0.5, 0, foot[2] - 1.8 - ln), (1, 1, ln), 0.05, (0, dx * -14, 0), (cx + dx, 0.5, foot[2] - 1.8))
            hide(toe, 64 + j, 0.0)
            tal = bone.cube((cx + dx - 0.5, 0, foot[2] - 2.6 - ln), (1, 1, 1), -0.1, (0, dx * -14, 0), (cx + dx, 0.5, foot[2] - 1.8))
            for f in tal.faces:
                with paint(f) as p:
                    p.fill(CLAW).px(0, 0, "#4a4050")
        spur = bone.cube((cx - 0.5, 0.2, foot[2] + 1.0), (1, 1, 2), -0.05, (-20, 0, 0), (cx, 0.7, foot[2] + 1.0))
        horn_paint(OBS, WGOLD, 0, 1)(spur)


# ------------------------------------------------------------------------------------------ the wings
def build_wings(rig):
    span = 1.0
    z = rig.back + 0.5
    for sx in (-1, 1):
        bone = rig.rwing if sx < 0 else rig.lwing
        root = np.array([sx * 2.0, rig.top - 3, z])
        frame = lambda c: horn_paint("#2e2430", OBS, 0, 1)(c)
        arm_rot = (0, sx * -25, sx * 64)
        arm, wrist = upseg(bone, root, 2, 11, 2, arm_rot, frame)
        # the wrist: a knuckle of gold, a hooked claw, a burning stud
        kn = bone.cube((wrist[0] - 1, wrist[1] - 1, wrist[2] - 1), (2, 2, 2), 0.15)
        gold(kn, None, 70)
        with paint(kn.front) as p:
            p.rect(0.5, 0.5, 1.5, 1.5, EMBER)
        horn(bone, wrist + np.array([0, 0.6, 0]), [(1, 2, 1, (0, 0, sx * -20)), (1, 2, 1, (0, 0, sx * 40))], OBS, WGOLD, True)
        fingers = [(sx * 96, 17), (sx * 122, 16), (sx * 148, 14), (sx * 172, 11)]
        rnd = random.Random(sx + 5)
        for j, (rz, length) in enumerate(fingers):
            rot = (0, sx * -20, rz)
            downl = bone.cube((wrist[0] - 0.5, wrist[1], wrist[2] - 0.5), (1, length, 1), 0.05, rot, tuple(wrist))
            horn_paint("#3a2e3a", OBS, 0, 1)(downl)
            tip = wrist + _rot(*rot) @ np.array([0, length - 0.3, 0])
            t = bone.cube((tip[0] - 0.5, tip[1], tip[2] - 0.5), (1, 2, 1), -0.15, rot, tuple(tip))
            horn_paint(WGOLD, EMBER, 0, 1)(t)
            # the membrane between this finger and the next (or the flank)
            nxt = fingers[j + 1][0] if j + 1 < len(fingers) else sx * 198
            nlen = fingers[j + 1][1] if j + 1 < len(fingers) else 9
            mlen = int(min(length, nlen + 2) * span)
            width = 8 if j < 3 else 6
            sheet = bone.cube((wrist[0] - width / 2, wrist[1], wrist[2] - 0.5 + j * 0.06), (width, mlen, 1), -0.38,
                              (0, sx * -20, (rz + nxt) / 2), tuple(wrist))
            membrane(sheet, rnd, j)


def membrane(sheet, rnd, j):
    """Dark, tattered wing membrane: veins of ember light, scalloped trailing edge, burnt holes rimmed in fire."""
    W, H = sheet.front.w, sheet.front.h
    holes = []
    for _ in range(2 + (j < 3)):
        holes.append((rnd.randrange(2, W - 3), rnd.randrange(H // 4, H - 4), rnd.choice((1, 2))))
    cuts = []
    for x in range(W):
        base = int((3 + j % 2) * R * math.sin(math.pi * (x + 0.5) / W))
        cuts.append(base + (rnd.randint(0, 2) if 0 < x < W - 1 else 0))
    veins = [rnd.randrange(1, W - 1) for _ in range(2)]
    for f in sheet.faces:
        with paint(f) as p:
            pixel_shade(p, "#3a1a20", tip="#140c12", grad=(0.0, 1.0), span=1.2, edge=0.3)
        if f not in (sheet.front, sheet.back):
            continue
        mirror = f is sheet.back
        with paint(f) as p:
            for vx in veins:  # thin ember veins from the wrist outward
                x = W - 1 - vx if mirror else vx
                for y in range(H // 3, H):
                    p.px(x, y, mix("#3a1a20", EMBER, 0.35 + 0.4 * (y / H)))
            for hx, hy, r in holes:
                x = W - 1 - hx if mirror else hx
                for dy in range(-r - 1, r + 2):
                    for dx in range(-r - 1, r + 2):
                        d2 = dx * dx + dy * dy
                        if d2 <= r * r:
                            p.px(x + dx, hy + dy, TRANSPARENT)
                        elif d2 <= (r + 1) * (r + 1):
                            p.px(x + dx, hy + dy, EMBER if (dx + dy) % 2 else EMBER_L)
            for x in range(W):  # the scalloped, torn trailing edge (the far end), rimmed with embers
                xx = W - 1 - x if mirror else x
                cut = cuts[x]
                for kk in range(cut):
                    p.px(xx, kk, TRANSPARENT)
                if cut < H:
                    p.px(xx, cut, EMBER if x % 2 else EMBER_D)


# ------------------------------------------------------------------------------------------ the greatsword
def build_sword(rig):
    """A jagged flamberge of black iron, its wavy edges molten, a skull at the guard."""
    w = rig.weapon
    x0 = rig.hx - 0.5  # -6.5: the blade's flat is one unit thick, centred on the hand
    gy = rig.hy - 1.0 + 0.5  # the grip's centre height (12.0)
    gz = rig.hz + 0.5  # -1.0
    grip_ = w.cube((x0, gy - 0.5, gz - 4.5), (1, 1, 7), 0.1)
    for f in grip_.faces:
        with paint(f) as p:
            p.fill("#1a1014")
            for k in range(0, p.img.width + p.img.height, 3):
                p.line([(k / R, 0), (k / R - p.h, p.h)], CRIMSON)
    pommel = w.cube((x0 - 0.5, gy - 1, gz + 2.5), (2, 2, 2), 0.0)
    gold(pommel, None, 80)
    with paint(pommel.back) as p:
        p.rect(0.5, 0.5, 1.5, 1.5, EMBER).px(1, 1, EMBER_L)
    # the guard: a block of iron, a gold skull, thorned quillons curving towards the blade
    gb = w.cube((x0 - 0.5, gy - 1.5, gz - 6.0), (2, 3, 1), 0.2)
    iron(gb, WGOLD, 81)
    for f in (gb.right, gb.left):
        with paint(f) as p:
            skull_art(p, [".XX.", "XXXX", "EXXE", ".XX.", ".KK."], 0, 0, mix(BONE_C, WGOLD, 0.3))
    for sy in (-1, 1):
        q, end = upseg(w, (x0 + 0.5, gy + sy * 1.2, gz - 5.5), 1, 4, 1, (90 - sy * 90 + sy * 30, 0, 0), lambda c: gold(c, WGOLD_D, 82))
        upseg(w, end, 1, 2, 1, (90 - sy * 90 + sy * 75, 0, 0), horn_paint(WGOLD, EMBER, 0, 1, True))
    # the blade: wavy segments, broadest near the guard, molten along both edges
    z = gz - 6.4
    segs = [5, 5, 4, 5, 4, 5, 4, 4, 3, 4, 3, 3, 2]
    for k, h in enumerate(segs):
        wave = 0.5 if k % 2 else -0.0
        seg = w.cube((x0, gy - h / 2 + wave, z - 2), (1, h, 2), 0.0)
        blade_seg(seg, k)
        z -= 2
    tip = w.cube((x0, gy - 1, z - 2), (1, 2, 2), -0.05, (45, 0, 0), (x0 + 0.5, gy, z - 1))
    blade_seg(tip, 99)
    # jagged teeth along the spine near the guard
    for k in range(3):
        upseg(w, (x0 + 0.5, gy + 2.6, gz - 8.2 - k * 2.4), 1, 2, 1, (-35, 0, 0), horn_paint(IRON, EMBER, 0, 1, True), -0.1)


def blade_seg(c, k):
    for f in c.faces:
        with paint(f) as p:
            W, H = p.img.width, p.img.height
            pixel_shade(p, "#3a3442", span=1.4, base=1.0, metal=True)
            if f in (c.right, c.left):  # the flats: a fuller of molten light down the middle
                mid = H // 2
                for x in range(W):
                    p.px(x, mid, EMBER if (x + k) % 3 else EMBER_L)
                    p.px(x, mid - 1, mix("#3a3442", EMBER_D, 0.6))
            if f in (c.right, c.left, c.front, c.back):  # the molten edges, top and bottom
                for x in range(W):
                    p.px(x, 0, EMBER_L)
                    p.px(x, H - 1, EMBER)
                    if H > 4:
                        p.px(x, 1, EMBER_D)
                        p.px(x, H - 2, EMBER_D)
            if f in (c.top, c.bottom):
                p.fill(EMBER)
                for x in range(W):
                    for y in range(H):
                        if (x + y) % 2:
                            p.px(x, y, EMBER_L)


# ------------------------------------------------------------------------------------------ build
def build():
    rig = Rig(KEY, head=(7, 7, 7), torso=(9, 13, 5), arm=(3, 14, 3), leg=(4, 14, 4), gap=0.6, bones=("wings",),
              arm_drop=2, bounds=(5.0, 5.0, 2.0))
    build_head(rig)
    build_body(rig)
    build_arms(rig)
    build_legs(rig)
    build_wings(rig)
    build_sword(rig)
    return rig.m
