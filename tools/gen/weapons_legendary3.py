"""The legendary tier, part three: two more finely painted 3D weapons (4 texels a unit) and their inventory icons.
They stand one step below the super-tier and god-tier arms: finer than the old rare weapons, lighter than the grand
legend ones.

  * Dawnhammer, Maul of the Sun Temple (heavy, holy): a block head of white temple stone and gold, a golden sunburst
    on each striking face with a glowing gold-white heart, a short spike on the back, small stone wings below the
    head, a white-and-gold haft with gold bands and a gold sun-disc pommel.
  * Ebon Crescent, the Gravewarden's Scythe (polearm, dark): a long black-iron shaft wound with chain, a great
    crescent blade of black steel whose inner edge glows violet and whose flats are engraved with faintly glowing
    soul runes, a small skull with glowing violet eyes at the joint, and a bone charm hanging below the head.

Built in weapons3d's weapon frame (the middle of the grip at the origin, up +Y, the flat of a blade facing +-X).
Single painted texels can glow here, not only whole boxes: the sunburst hearts, the blade's edge and runes, the
skull's eyes.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image

from modelkit import shade, mix, rgba
from weapons3d import Weapon, GLOW_ALPHA
from icons import Sprite


class FineWeapon(Weapon):
    """A Weapon painted at 4 texels a unit whose single painted texels may glow."""

    def __init__(self, key, kind):
        super().__init__(key, kind, res=4)
        self.glow_texels = []  # (cube, face, x, y)

    def glow_px(self, cube, face, x, y, color):
        if 0 <= x < face.w and 0 <= y < face.h:
            face.px(x, y, color)
            self.glow_texels.append((cube, face, x, y))

    def texture(self):
        img = super().texture()
        a = np.asarray(img).copy()
        k = self.model.res
        for c, f, x, y in self.glow_texels:
            if c.uv is None:
                continue
            X, Y = c.uv[0] * k + f.x + x, c.uv[1] * k + f.y + y
            if a[Y, X, 3]:
                a[Y, X, 3] = GLOW_ALPHA
        return Image.fromarray(a, "RGBA")


# ------------------------------------------------------------------ helpers
CLEAR = (0, 0, 0, 0)


def _dir_rot(d):
    """The rotation (rx, ry, 0) that turns +Y onto the unit vector d (Bedrock's order: X, then Y)."""
    dx, dy, dz = d
    ax = math.acos(max(-1.0, min(1.0, dy)))
    if ax < 1e-4:
        return None
    ay = math.atan2(dx, dz)
    return (round(-math.degrees(ax), 3), round(math.degrees(ay), 3), 0)


def seg(w, p, q, t, color, glow=False, inflate=0.0, extra=0.2, noise=3):
    """A t x n x t box laid from p to q (centred on the middle, long enough to close the joints)."""
    p, q = np.array(p, float), np.array(q, float)
    d = q - p
    length = float(np.linalg.norm(d))
    n = max(1, math.ceil(length + extra - 2 * inflate - 1e-6))
    mid = (p + q) / 2
    rot = _dir_rot(d / length) if length > 1e-6 else None
    return w.box(mid[0] - t / 2, mid[1] - n / 2, mid[2] - t / 2, t, n, t, color, glow=glow, inflate=inflate,
                 noise=noise, rotation=rot, pivot=tuple(mid) if rot else None)


def paint(face, fn):
    """Colours every texel of a face with fn(tx, ty) -> colour (None leaves it clear)."""
    for ty in range(face.h):
        for tx in range(face.w):
            c = fn(tx, ty)
            if c is not None:
                face.px(tx, ty, c)


def noisy(rnd, c, amount=8):
    c = rgba(c)
    d = rnd.randint(-amount, amount)
    return tuple(max(0, min(255, v + d)) for v in c[:3]) + (255,)


def ramp(stops, t):
    """Colour from a list of (t, colour) stops."""
    t = max(stops[0][0], min(stops[-1][0], t))
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t0 <= t <= t1:
            return mix(c0, c1, (t - t0) / max(1e-9, t1 - t0))
    return rgba(stops[-1][1])


# ================================================================== Dawnhammer
STONE, STONE_L, STONE_D, STONE_DD = "#e9e3d3", "#fbf7ea", "#bcb49e", "#8a826c"
GOLD, GOLD_L, GOLD_D, GOLD_DD = "#e0b030", "#fbe27a", "#a97a1a", "#6a4a0e"
SUN_W, SUN_Y, SUN_O = "#fffdf0", "#ffe9a0", "#ffc94a"
IVORY, IVORY_D = "#f4ecd8", "#c9bd9e"
RED_GEM = "#ffb347"


def gold_paint(c, rnd, rivets=False, faces=None):
    for f in (faces or c.faces):
        for ty in range(f.h):
            t = ty / max(1, f.h - 1)
            for tx in range(f.w):
                col = GOLD_L if ty == 0 else GOLD_DD if ty >= f.h - 1 and f.h > 2 else mix(GOLD, GOLD_D, max(0, t - 0.4))
                if f.w > 2 and tx == 0:
                    col = mix(col, GOLD_L, 0.35)
                f.px(tx, ty, noisy(rnd, col, 5))
        if rivets and f.w >= 6 and f.h >= 4:
            for x in (1, f.w - 2):
                f.px(x, f.h // 2, GOLD_L)
                f.px(x, f.h // 2 + 1, GOLD_DD)


def stone_paint(c, rnd, faces=None, seams=True, vein=True):
    """White temple stone: pale marble, soft shading, hairline veins and a few chips."""
    for f in (faces or c.faces):
        for ty in range(f.h):
            for tx in range(f.w):
                t = ty / max(1, f.h - 1)
                col = mix(STONE_L, STONE_D, t * 0.55)
                f.px(tx, ty, noisy(rnd, col, 5))
        if vein and f.w * f.h > 40:
            for _ in range(max(1, f.w * f.h // 140)):
                x, y = rnd.randrange(f.w), rnd.randrange(f.h)
                for _ in range(rnd.randint(3, 7)):
                    f.px(x, y, mix(STONE_D, STONE_DD, 0.35))
                    x += rnd.choice((-1, 0, 1, 1))
                    y += rnd.choice((0, 1, 1))
        if seams and f.w >= 8 and f.h >= 8:
            f.hline(f.h // 2, STONE_D)


def sunburst(face, w):
    """A sun on a square face: a gold ring, twelve rays (long and short alternating) fanning out from the middle, on a
    darker gold ground with a bright frame. The ring and the inner rays glow; the heart is a boss added on top."""
    W, H = face.w, face.h
    cx, cy = (W - 1) / 2, (H - 1) / 2
    rmax = min(W, H) / 2
    rnd = random.Random(W * 7 + H)
    for ty in range(H):
        for tx in range(W):
            dx, dy = tx - cx, ty - cy
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            e = min(tx, ty, W - 1 - tx, H - 1 - ty)
            col = mix("#c48a1c", "#8a5e10", min(1.0, r / rmax) ** 1.4)
            glow = False
            if e == 0:
                col = GOLD_L
            elif e == 1:
                col = GOLD
            elif e == 2:
                col = GOLD_D
            elif e == 3:
                col = "#6e4a0c"
            else:
                k = a / (math.pi / 6)
                idx = int(round(k))
                delta = (k - idx) * (math.pi / 6)
                long_ray = idx % 2 == 0
                rlen = rmax * (0.9 if long_ray else 0.66)
                perp = abs(r * math.sin(delta)) if abs(delta) < math.pi / 2 else 99
                half = (2.3 if long_ray else 1.7) * max(0.0, 1.0 - r / rlen) + 0.45
                if 4.2 < r < rlen and perp < half:
                    t = r / rlen
                    col = mix(SUN_W if t < 0.35 else SUN_Y, GOLD_L, t) if perp < half * 0.55 else mix(GOLD_L, GOLD, t)
                    glow = r < 8.5
                elif 4.2 < r < rlen and perp < half + 0.8:
                    col = "#7a520c"  # the shadow beside a ray
                if 4.0 <= r <= 5.3:  # the ring round the heart
                    col = GOLD_L if r < 4.7 else GOLD
                    glow = r < 4.7
                elif r < 4.0:
                    col = SUN_Y
                    glow = True
            if glow:
                w.glow_px(face_owner[0], face, tx, ty, col)
            else:
                face.px(tx, ty, noisy(rnd, col, 4))


face_owner = [None]


def dawnhammer():
    w = FineWeapon("dawnhammer", "heavy")
    rnd = random.Random(2024)

    # ---- the pommel: a gold sun disc with a glowing jewel and little rays
    ring = w.box(-1, -9.6, -1, 2, 1, 2, GOLD, inflate=0.5)
    gold_paint(ring, rnd)
    disc = w.box(-2, -10.6, -2, 4, 1, 4, GOLD, inflate=-0.05)
    gold_paint(disc, rnd)
    for ox, oz in ((-1, 0), (1, 0), (0, -1), (0, 1)):  # four rays, then four more on the diagonals
        r = w.box(ox * 2.2 - 0.5, -10.6, oz * 2.2 - 0.5, 1, 1, 1, GOLD_L, inflate=-0.12)
        gold_paint(r, rnd)
    for ox, oz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        r = w.box(ox * 1.8 - 0.5, -10.6, oz * 1.8 - 0.5, 1, 1, 1, GOLD_L, inflate=-0.2, rotation=(0, 45, 0),
                  pivot=(ox * 1.8, -10.1, oz * 1.8))
        gold_paint(r, rnd)
    jewel = w.box(-1, -12.0, -1, 2, 1, 2, SUN_Y, glow=True, inflate=-0.05)
    for f in jewel.faces:
        f.fill(SUN_Y)
        f.hline(0, SUN_W)
    jewel.bottom.fill(SUN_W)
    cap = w.box(-1, -11.1, -1, 2, 1, 2, GOLD, inflate=-0.2)
    gold_paint(cap, rnd)

    # ---- the haft: white lacquered wood, a gold thread winding up it, bands of gold
    shaft = w.box(-1, -9.0, -1, 2, 20.5, 2, IVORY, inflate=-0.3)
    for i, f in enumerate(shaft.sides):
        for ty in range(f.h):
            for tx in range(f.w):
                base = mix("#f7f1e0", IVORY_D, 0.1 + 0.25 * ((tx + (i % 2)) % 4 == 3))
                f.px(tx, ty, noisy(rnd, base, 4))
                # the gold thread: a diagonal that wraps round the four sides
                if (ty + tx * 1 + i * 2) % 12 in (0, 1):
                    f.px(tx, ty, GOLD if (ty + tx + i * 2) % 12 == 0 else GOLD_D)
    shaft.top.fill(IVORY_D)
    shaft.bottom.fill(IVORY_D)
    grip = w.box(-1, -5, -1, 2, 9, 2, IVORY, inflate=-0.1)  # the grip: bound in white leather, gold stitched
    for i, f in enumerate(grip.sides):
        for ty in range(f.h):
            for tx in range(f.w):
                d = (tx + ty + i * 2) % 4
                col = "#efe6d0" if d < 2 else "#d8cdb0"
                if d == 0:
                    col = "#fbf5e4"
                f.px(tx, ty, noisy(rnd, col, 4))
        for ty in range(2, f.h, 8):
            f.hline(ty, GOLD_D)
    grip.top.fill(IVORY_D)
    grip.bottom.fill(IVORY_D)
    for y, h in ((-8.4, 1), (-5.3, 1), (4.3, 1), (7.4, 2), (10.4, 1)):
        b = w.box(-1, y, -1, 2, h, 2, GOLD, inflate=0.2)
        gold_paint(b, rnd, rivets=True)
    # a gold sun-ring midway up the haft, four small rays standing off it
    sr = w.box(-1, 5.4, -1, 2, 1, 2, GOLD, inflate=0.55)
    gold_paint(sr, rnd)
    for ox, oz in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        r = w.box(ox * 1.3 - 0.5, 5.4, oz * 1.3 - 0.5, 1, 1, 1, GOLD_L, inflate=-0.05)
        gold_paint(r, rnd)

    # ---- the wings below the head: a fan of four stone feathers to each side, a gold root at the haft
    root = w.box(-1.5, 10.6, -1.5, 3, 2, 3, STONE, inflate=0.05)
    stone_paint(root, rnd, seams=False)
    for f in root.sides:
        f.hline(0, GOLD)
        f.hline(f.h - 1, GOLD_D)
    for s in (-1, 1):
        feathers = [(24, 4, 2.2), (8, 5, 2.2), (-10, 5, 1.9), (-28, 4, 1.7)]  # droop, length, height
        for i, (droop, ln, hh) in enumerate(feathers):
            h = 2 if hh > 1.6 else 1
            y0 = 11.2 - i * 0.55
            if s > 0:  # +Z side: the box runs out from the root to +Z
                fe = w.box(-0.5 + 0.02 * (i % 2), y0 - h / 2, 1.1, 1, h, ln, STONE, inflate=0.0,
                           rotation=(droop, 0, 0), pivot=(0, y0, 1.1))
            else:
                fe = w.box(-0.5 + 0.02 * (i % 2), y0 - h / 2, -1.1 - ln, 1, h, ln, STONE, inflate=0.0,
                           rotation=(-droop, 0, 0), pivot=(0, y0, -1.1))
            for f in fe.faces:
                for ty in range(f.h):
                    for tx in range(f.w):
                        t = tx / max(1, f.w - 1)
                        col = mix(STONE_L, STONE_D, 0.25 + 0.3 * ty / max(1, f.h - 1))
                        f.px(tx, ty, noisy(rnd, col, 4))
            for f in (fe.left, fe.right):  # carved barbs: lines running out along the feather, a gold edge
                for ty in range(1, f.h - 1, 3):
                    f.hline(ty, STONE_D, 2)
                f.hline(0, GOLD)
                f.vline(f.w - 1 if f is fe.left else 0, GOLD_L) if s > 0 else f.vline(0 if f is fe.left else f.w - 1, GOLD_L)
            fe.top.fill(GOLD)
        for i, (droop, ln) in enumerate(((20, 3), (2, 3), (-18, 2))):  # short coverts over the long feathers
            y0 = 12.0 - i * 0.5
            zc = 1.2 + 0.6 * i
            if s > 0:
                cv = w.box(-0.5 + 0.04, y0 - 0.5, zc, 1, 1, ln, STONE_L, inflate=0.0, rotation=(droop, 0, 0), pivot=(0, y0, zc))
            else:
                cv = w.box(-0.5 + 0.04, y0 - 0.5, -zc - ln, 1, 1, ln, STONE_L, inflate=0.0, rotation=(-droop, 0, 0), pivot=(0, y0, -zc))
            for f in cv.faces:
                f.fill(STONE_L)
                f.noise(4, 3)
                f.hline(0, GOLD_L)

    # ---- the socket under the head: stone with gold lips
    sock = w.box(-2, 11.9, -2, 4, 1, 4, STONE, inflate=0.1)
    stone_paint(sock, rnd, seams=False)
    for f in sock.sides:
        f.hline(0, GOLD)
        f.hline(f.h - 1, GOLD_D)
    # ---- the head: a block of white stone, 6 wide, 6 high, 8 long
    HY = 12.9
    body = w.box(-3, HY, -4, 6, 6, 8, STONE, inflate=0.0)
    stone_paint(body, rnd, faces=[body.top, body.bottom], seams=False, vein=True)
    # the flanks: masonry with a gold sun inlaid in a roundel
    for f in (body.left, body.right):
        for ty in range(f.h):
            for tx in range(f.w):
                col = mix(STONE_L, STONE_D, 0.12 + 0.4 * ty / f.h)
                f.px(tx, ty, noisy(rnd, col, 5))
        f.hline(f.h // 2, STONE_D)
        f.vline(f.w // 3, STONE_D, 0, f.h // 2)
        f.vline(2 * f.w // 3, STONE_D, f.h // 2, f.h)
        # chipped corners
        f.px(0, 0, STONE_DD)
        f.px(f.w - 1, f.h - 1, STONE_DD)
    body.front.fill(STONE_D)
    body.back.fill(STONE_D)
    # a raised sun medallion on each flank: two square discs, one turned half a step, a glowing heart
    for sx in (-1, 1):
        for k, rot in enumerate((None, (45, 0, 0))):
            md = w.box(3.0 if sx > 0 else -4.0, HY + 1.5, -1.5, 1, 3, 3, GOLD, inflate=0.0 if k == 0 else -0.12 - 0.02 * k,
                       rotation=rot, pivot=(sx * 3.5, HY + 3.0, 0) if rot else None)
            gold_paint(md, rnd)
            f = md.left if sx > 0 else md.right
            for ty in range(f.h):
                for tx in range(f.w):
                    r = math.hypot(tx - 5.5, ty - 5.5)
                    if k == 0:
                        col = GOLD_L if r < 2.2 else GOLD if r < 4.0 else "#8a5e10" if r < 4.6 else GOLD_D if r < 5.6 else GOLD_L
                        if r < 2.2:
                            w.glow_px(md, f, tx, ty, SUN_W if r < 1.3 else SUN_Y)
                            continue
                    else:
                        col = GOLD_L if r < 2.2 else GOLD
                    f.px(tx, ty, noisy(rnd, col, 4))
    # gold bars along the four long edges, and the gold end plates carrying the suns
    for ez in (-1, 1):
        plate = w.box(-3, HY, ez * 4 + (0 if ez > 0 else -1), 6, 6, 1, GOLD, inflate=0.2)
        gold_paint(plate, rnd)
        face = plate.front if ez < 0 else plate.back
        face_owner[0] = plate
        sunburst(face, w)
        # the plate's other faces: a gold rim
        for f in (plate.left, plate.right, plate.top, plate.bottom):
            f.fill(GOLD)
            f.noise(4, 2)
            f.hline(0, GOLD_L)
        if ez < 0:
            plate.back.fill(GOLD_D)
        else:
            plate.front.fill(GOLD_D)
        # the heart of the sun: a small glowing block standing proud of the plate
        boss = w.box(-1, HY + 2, 5.0 if ez > 0 else -6.0, 2, 2, 1, SUN_Y, glow=True, inflate=-0.1)
        for f in boss.faces:
            f.fill(SUN_Y)
        bf = boss.front if ez < 0 else boss.back
        paint(bf, lambda tx, ty: SUN_W if math.hypot(tx - 3.5, ty - 3.5) < 2.6 else SUN_Y if math.hypot(tx - 3.5, ty - 3.5) < 4.4 else GOLD_L)
        for f in (boss.left, boss.right, boss.top, boss.bottom):
            f.fill(GOLD_L)
    # a stone crest along the top, with three amber stones; and a short golden spike swept back from the rear
    cornice = w.box(-3.5, HY + 5.5, -4, 7, 1, 8, STONE, inflate=0.0)
    stone_paint(cornice, rnd, seams=False, vein=False)
    for f in cornice.sides:
        f.hline(0, STONE_L)
        f.hline(1, STONE)
        f.hline(f.h - 1, GOLD)
        f.hline(f.h - 2, GOLD_D)
    for f in (cornice.top,):
        f.border(GOLD_D)
    crest = w.box(-1, HY + 6.5, -3, 2, 1, 6, STONE, inflate=0.05)
    stone_paint(crest, rnd, seams=False)
    for f in (crest.left, crest.right):
        f.hline(0, GOLD)
    for z in (-2.0, 0.0, 2.0):
        g = w.box(-0.5, HY + 6.9, z - 0.5, 1, 1, 1, RED_GEM, glow=True, inflate=-0.12)
        g.fill(SUN_Y)
        g.top.fill(SUN_W)
    sp0 = w.box(-1, HY + 5.5, 3.3, 2, 2, 2, GOLD, inflate=0.0)
    gold_paint(sp0, rnd)
    sp1 = w.box(-0.5, HY + 6.5, 3.6, 1, 3, 1, GOLD_L, inflate=0.2, rotation=(-32, 0, 0), pivot=(0, HY + 6.5, 4.1))
    gold_paint(sp1, rnd)
    sp2 = w.box(-0.5, HY + 9.0, 5.4, 1, 2, 1, GOLD_L, inflate=-0.05, rotation=(-32, 0, 0), pivot=(0, HY + 9.0, 5.9))
    for f in sp2.faces:
        f.fill(GOLD_L)
        f.noise(4, 5)
    # motes of sunlight drifting above the head
    for (x, y, z, col) in ((0.2, HY + 8.2, -2.4, SUN_Y), (-0.9, HY + 9.6, -0.6, SUN_W), (0.8, HY + 10.8, -3.1, SUN_Y),
                           (-0.3, HY + 11.9, -1.4, SUN_W), (1.0, HY + 7.6, 0.8, SUN_O)):
        m = w.box(x - 0.5, y - 0.5, z - 0.5, 1, 1, 1, col, glow=True, inflate=-0.3, rotation=(30, 45, 0), pivot=(x, y, z))
        m.fill(col)
    w.tip = (0.0, HY + 3.0, -5.0)
    return w


# ================================================================== Ebon Crescent
IRON, IRON_L, IRON_D, IRON_DD = "#25252f", "#42424f", "#15151c", "#0c0c11"
STEEL, STEEL_L, STEEL_D = "#1d1c28", "#34324a", "#121119"
VIO, VIO_L, VIO_D, VIO_W = "#a45cff", "#d7b4ff", "#5a2aa0", "#f2e4ff"
CHAIN, CHAIN_L, CHAIN_D = "#65627a", "#968fb0", "#35334a"
BONE, BONE_L, BONE_D, BONE_DD = "#e2d8bc", "#f5eed8", "#a8997a", "#6a5e46"

# the crescent, in (z, y): inside the outer circle O, outside the inner circle I
OZ, OY, OR = -8.5, 19.0, 10.0
IZ, IY, IR = -14.0, 22.0, 10.0

RUNES = [  # 3 x 5 glyphs of the Gravewarden's script
    ["X.X", "XXX", ".X.", "XXX", "X.X"],
    [".X.", "X.X", "XXX", "X.X", ".X."],
    ["XX.", ".XX", "XX.", ".XX", "XX."],
    ["X..", "XXX", "X.X", "XXX", "..X"],
    ["XXX", ".X.", "XXX", ".X.", "XXX"],
    [".XX", "X..", ".X.", "..X", "XX."],
]


def ray_inner(theta):
    """Distance along the ray from the outer circle's centre to where it leaves the inner circle."""
    ux, uy = math.cos(theta), math.sin(theta)
    ox, oy = OZ - IZ, OY - IY
    b = ox * ux + oy * uy
    c = ox * ox + oy * oy - IR * IR
    return -b + math.sqrt(max(0.0, b * b - c))


def blade_texel(z, y, rnd, rune_ok=True):
    """The crescent's flat at the world point (z, y): None outside it, else (colour, glows)."""
    r_o = math.hypot(z - OZ, y - OY)
    r_i = math.hypot(z - IZ, y - IY)
    d_out, d_in = OR - r_o, r_i - IR
    if d_out < 0 or d_in < 0:
        return None
    theta = math.atan2(y - OY, z - OZ)
    width = OR - ray_inner(theta)
    # the spine: a raised ridge of dull iron along the back
    if d_out < 0.25:
        return IRON_L, False
    if d_out < 0.5:
        return "#37364a", False
    # the glowing edge and the bevel that leads to it
    if d_in < 0.25:
        return VIO_W, True
    if d_in < 0.5:
        return VIO_L, True
    if d_in < 0.75:
        return VIO, True
    if d_in < 0.95:
        return VIO_D, True
    if d_in < 1.25:
        return mix(STEEL_L, "#4a4766", 0.6), False
    # a thin groove, then the black flat with a long brushed grain
    arc = theta * OR
    if 0.95 < d_out < 1.2 and width > 2.4:
        return "#0a0a10", False
    # engraved soul runes down the middle of the broad part of the blade
    if rune_ok and width > 3.0:
        pitch = 2.2
        s = arc / pitch
        cell = math.floor(s)
        gx = int(math.floor((s - cell) * pitch / 0.25)) - 1
        rc = OR - ray_inner(theta) * 0.0 - (width / 2) - 0.1  # radial centre of the blade's band
        rad = r_o
        gy = int(math.floor((rc + 0.75 - rad) / 0.25))
        glyph = RUNES[cell % len(RUNES)]
        if 0 <= gx < 3 and 0 <= gy < 5 and glyph[gy][gx] == "X" and abs(rad - rc) < 0.8 and cell % 7 != 3:
            return ("#b98cff" if (cell + gx) % 3 else "#8f5fe0"), True
        if -1 <= gx < 4 and -1 <= gy < 6 and abs(rad - rc) < 1.0 and cell % 7 != 3:
            return "#0f0e16", False  # the engraved pocket round a rune
    base = mix(STEEL, STEEL_L, min(1.0, (d_in - 1.2) / max(1.0, width - 1.6)) * 0.45)
    streak = 0.06 * math.sin(r_o * 9.0 + math.sin(theta * 6) * 1.2)
    col = shade(base, 1.0 + streak + rnd.uniform(-0.04, 0.04))
    if rnd.random() < 0.012:
        col = shade(STEEL_L, 1.2)
    # a wisp of violet in the steel near the edge
    if d_in < 2.0 and rnd.random() < 0.2:
        return mix(col, VIO_D, 0.45), True
    return col, False


def crescent_pieces():
    """The arc pieces: (theta, width) round the outer circle, each 2 long along the arc."""
    step = 2.0 * math.atan(1.0 / OR)  # a 2-unit chord on the outer circle
    pieces = []
    th = math.radians(-125)
    while th < math.radians(96):
        # does the outer rim here lie outside the inner circle?
        ex, ey = OZ + OR * math.cos(th), OY + OR * math.sin(th)
        if math.hypot(ex - IZ, ey - IY) - IR > -0.1:
            widths = [OR - ray_inner(th + d * step) for d in (-0.5, 0, 0.5)]
            wd = math.ceil(max(widths) - 0.05)
            if wd >= 1:
                pieces.append((th, min(wd, 6)))
        th += step
    return pieces


def paint_piece(w, c, P, theta, W, Ly, rnd):
    """Paints one arc piece: the two flats from blade_texel, the rim and the ends."""
    ct, st = math.cos(theta), math.sin(theta)

    def world(lz, ly):
        return P[0] + lz * ct - ly * st, P[1] + lz * st + ly * ct

    for side, f in ((1, c.left), (-1, c.right)):
        for ty in range(f.h):
            for tx in range(f.w):
                lz = (-W / 2 + (tx + 0.5) / 4) if side > 0 else (W / 2 - (tx + 0.5) / 4)
                ly = Ly / 2 - (ty + 0.5) / 4
                z, y = world(lz, ly)
                r = blade_texel(z, y, rnd)
                if r is None:
                    f.px(tx, ty, CLEAR)
                else:
                    col, glow = r
                    if glow:
                        w.glow_px(c, f, tx, ty, col)
                    else:
                        f.px(tx, ty, col)
    # the outer rim (the back face, local +Z): ridge of iron, lit along its left
    for ty in range(c.back.h):
        for tx in range(c.back.w):
            c.back.px(tx, ty, IRON_L if tx in (1, 2) else IRON)
    # the inner face (local -Z): glows where it lies on the true edge, else clear
    for ty in range(c.front.h):
        ly = Ly / 2 - (ty + 0.5) / 4
        z, y = world(-W / 2, ly)
        d_in = math.hypot(z - IZ, y - IY) - IR
        d_out = OR - math.hypot(z - OZ, y - OY)
        for tx in range(c.front.w):
            if -0.35 < d_in < 0.55 and d_out > 0.1:
                w.glow_px(c, c.front, tx, ty, VIO_L if tx in (1, 2) else VIO)
            else:
                c.front.px(tx, ty, CLEAR)
    if W <= 2:  # a tip piece: closed at its end; the others are hidden by their neighbours
        c.top.fill(IRON)
        c.bottom.fill(IRON)
    else:
        c.top.fill(CLEAR)
        c.bottom.fill(CLEAR)


def skull_face(w, c, f, rnd):
    art = [
        "MBBBBBBBBBBM",
        "BBBBBBBBBBBB",
        "BBBBBBBBBBBB",
        "BddddBBddddB",
        "BdEEdBBdEEdB",
        "BdEEdBBdEEdB",
        "BBddBnnBddBB",
        "BBBBBnnBBBBB",
        "BMBBBBBBBBMB",
        "BBMBBBBBBMBB",
        "BBTTbTTbTTBB",
        "BBTdTTdTTdBB",
    ]
    pal = {"B": BONE, "M": BONE_D, "d": "#1a1220", "n": "#2a2030", "T": BONE_L, "b": BONE_D}
    for j, line in enumerate(art):
        for i, ch in enumerate(line):
            if ch == "E":
                w.glow_px(c, f, i, j, VIO_L if j == 4 else VIO)
            else:
                col = rgba(pal[ch])
                f.px(i, j, noisy(rnd, col, 5))
    f.hline(0, BONE_L, 1, 11)


def iron_paint(c, rnd, hl=True, faces=None):
    for f in (faces or c.faces):
        for ty in range(f.h):
            t = ty / max(1, f.h - 1)
            for tx in range(f.w):
                col = mix(IRON_L, IRON_D, min(1.0, t * 1.1))
                if f.w > 2 and tx == 0:
                    col = mix(col, IRON_L, 0.5)
                f.px(tx, ty, noisy(rnd, col, 4))
        if hl:
            f.hline(0, "#5a5a6a")


def ebon_crescent():
    w = FineWeapon("ebon_crescent", "polearm")
    rnd = random.Random(1313)

    # ---- the butt: an iron cap, a ring and a spike
    for y, h, inf in ((-14.6, 1, 0.45), (-15.5, 1, 0.1)):
        b = w.box(-1, y, -1, 2, h, 2, IRON, inflate=inf)
        iron_paint(b, rnd)
    for i, (y, inf) in enumerate(((-16.4, -0.2), (-17.4, -0.45), (-18.2, -0.62))):
        b = w.box(-1, y, -1, 2, 1, 2, IRON_L, inflate=inf)
        iron_paint(b, rnd, hl=False)

    # ---- the shaft: black iron, hammered, with a bright edge on one side and a few dull violet pits
    shaft = w.box(-1, -14.0, -1, 2, 25, 2, IRON, inflate=-0.3)
    for i, f in enumerate(shaft.sides):
        for ty in range(f.h):
            for tx in range(f.w):
                col = mix(IRON, IRON_D, 0.25 + 0.5 * (tx % 4 == 3))
                if (ty + tx * 3 + i * 5) % 13 == 0:
                    col = mix(col, IRON_L, 0.55)
                f.px(tx, ty, noisy(rnd, col, 5))
        f.vline(1, "#4a4a5c")
    for _ in range(7):
        f = rnd.choice(shaft.sides)
        w.glow_px(shaft, f, rnd.randrange(f.w), rnd.randrange(6, f.h - 4), VIO_D)
    shaft.top.fill(IRON_D)
    shaft.bottom.fill(IRON_D)
    # the grip: dark cloth wound on in a spiral, stitched in violet
    grip = w.box(-1, -6.5, -1, 2, 8.5, 2, IRON, inflate=-0.08)
    for i, f in enumerate(grip.sides):
        for ty in range(f.h):
            for tx in range(f.w):
                d = (tx + ty + i * 2) % 5
                col = "#2b2438" if d < 3 else "#1c1726"
                if d == 0:
                    col = "#3d3350"
                if d == 3 and ty % 4 == 0:
                    col = "#5a3a98"
                f.px(tx, ty, noisy(rnd, col, 3))
    grip.top.fill(IRON_D)
    grip.bottom.fill(IRON_D)
    for y in (-7.0, 2.0, -13.1, 10.1):
        b = w.box(-1, y, -1, 2, 1, 2, IRON, inflate=0.18)
        iron_paint(b, rnd)

    # ---- the chain wound up the top of the shaft: square rings of links, every other one turned a half-step,
    # and a loose end hanging free
    def chain_paint(c):
        for f in c.sides:
            for ty in range(f.h):
                for tx in range(f.w):
                    wide = f.w >= 8
                    u = tx % 4 if wide else tx
                    col = CHAIN_L if u in (1, 2) else CHAIN_D
                    if ty == 0:
                        col = CHAIN_L
                    elif ty == f.h - 1:
                        col = CHAIN_D
                    if wide and u in (0, 3) and ty in (1, 2):
                        col = "#0c0c11"
                    f.px(tx, ty, col)
        c.top.fill(CHAIN)
        c.bottom.fill(CHAIN_D)

    for k, y in enumerate((3.4, 4.6, 5.8, 7.0, 8.2)):
        rot = (0, 45 if k % 2 else 0, 0)
        pv = (0, y + 0.5, 0)
        for sgn in (-1, 1):
            bx = w.box(-1.5, y, sgn * 1.05 - 0.5, 3, 1, 1, CHAIN, inflate=-0.02, rotation=rot, pivot=pv)
            chain_paint(bx)
            sd = w.box(sgn * 1.05 - 0.5, y, -0.5, 1, 1, 1, CHAIN, inflate=-0.02, rotation=rot, pivot=pv)
            chain_paint(sd)
    for j in range(4):  # the loose end, hanging free of the lowest ring
        link = w.box(1.6 - 0.5, 2.9 - j * 0.85, 0.9 - 0.5, 1, 1, 1, CHAIN, inflate=-0.12,
                     rotation=(0, 45 * (j % 2), 0), pivot=(1.6, 3.4 - j * 0.85, 0.9))
        chain_paint(link)
    # a rivet-plate that clamps the chain's start
    cl = w.box(-1, 2.3, -1, 2, 1, 2, IRON, inflate=0.34)
    iron_paint(cl, rnd)
    # faint violet runes engraved low on the shaft
    for gi, (y_hi) in enumerate((-8.2, -10.2, -12.2)):
        for si, f in enumerate(shaft.sides):
            glyph = RUNES[(gi * 2 + si) % len(RUNES)]
            ty0 = int((11.0 - y_hi) * 4)
            for j, line in enumerate(glyph):
                for i2, ch in enumerate(line):
                    if ch == "X":
                        w.glow_px(shaft, f, 3 + i2, ty0 + j, "#8f58e8" if (i2 + j) % 2 else "#6a3cc0")

    # ---- the skull at the joint, with a jaw, a collar and violet eyes
    col = w.box(-1, 9.2, -1, 2, 1, 2, IRON, inflate=0.3)
    iron_paint(col, rnd)
    jaw = w.box(-1, 9.9, -1, 2, 1, 2, BONE, inflate=0.0)
    for f in jaw.faces:
        f.fill(BONE_D)
        f.noise(5, 3)
        f.hline(0, BONE)
    skull = w.box(-1.5, 10.6, -1.5, 3, 3, 3, BONE, inflate=0.05)
    for f in (skull.back, skull.top):
        for ty in range(f.h):
            for tx in range(f.w):
                f.px(tx, ty, noisy(rnd, mix(BONE_L, BONE, 0.4 + 0.2 * ty / f.h), 6))
    skull.bottom.fill(BONE_D)
    for f in (skull.left, skull.right, skull.front):
        skull_face(w, skull, f, rnd)
    # horns of old bone curling back from its brow
    for s in (-1, 1):
        hb = w.box(s * 1.45 - 0.5, 12.4, -0.4, 1, 2, 1, BONE, inflate=-0.12, rotation=(0, 0, -s * 22),
                   pivot=(s * 1.45, 12.4, 0))
        bone_box(hb, rnd)

    # ---- the clamp that grips the blade's root: two straps either side, riveted, and a short back-spike
    for s in (-1, 1):
        st = w.box(0.5 if s > 0 else -1.5, 13.0, -1.5, 1, 5, 3, IRON, inflate=-0.08)
        iron_paint(st, rnd)
        for f in (st.left, st.right):
            for yy in (3, 16):
                f.px(f.w // 2, yy, "#6a6a7a")
                f.px(f.w // 2 + 1, yy, IRON_DD)
            f.hline(f.h // 2, IRON_DD)
    bs = w.box(-1, 15.0, 0.9, 2, 2, 2, IRON, inflate=0.0)
    iron_paint(bs, rnd)
    for i, (z, y, inf) in enumerate(((3.3, 15.9, -0.05), (4.8, 16.35, -0.22), (6.0, 16.8, -0.38))):
        sp = w.box(-1, y - 0.5, z - 0.5, 2, 1, 1, IRON_L, inflate=inf, rotation=(-14, 0, 0), pivot=(0, y, z))
        iron_paint(sp, rnd, hl=False)

    # ---- the great crescent
    for theta, W in crescent_pieces():
        Ly = 2
        mid_r = OR - W / 2
        P = (OZ + mid_r * math.cos(theta), OY + mid_r * math.sin(theta))
        i = int(round(theta / (2 * math.atan(1 / OR))))
        c = w.box(-0.5 - (0.0 if i % 2 else 0.03), P[1] - Ly / 2, P[0] - W / 2, 1, Ly, W, STEEL, inflate=0.0,
                  rotation=(round(math.degrees(theta), 3), 0, 0), pivot=(0, P[1], P[0]))
        paint_piece(w, c, P, theta, W, Ly, rnd)
    w.tip = (0.0, 9.0, -13.0)

    # ---- the bone charm hanging below the blade: a cord, a violet bead, a knucklebone crosspiece and an ivory fang
    cz, cy = -8.0, 10.9
    sw = 5  # a slight swing
    def hang(x, y, z, sx, sy, sz, color, inflate, glow=False):
        return w.box(x, y, z, sx, sy, sz, color, glow=glow, inflate=inflate, rotation=(sw, 0, 0), pivot=(0, cy, cz))
    cord = hang(-0.5, cy - 2.0, cz - 0.5, 1, 2, 1, "#4a4660", -0.3)
    cord.fill("#4a4660")
    bead = hang(-0.5, cy - 3.0, cz - 0.5, 1, 1, 1, VIO, -0.05, glow=True)
    for f in bead.faces:
        f.fill(VIO)
        f.px(1, 1, VIO_W)
        f.hline(0, VIO_L)
    cross = hang(-0.5, cy - 4.0, cz - 1.0, 1, 1, 2, BONE, -0.1)
    bone_box(cross, rnd)
    fang = hang(-0.5, cy - 6.0, cz - 0.5, 1, 2, 1, BONE, -0.05)
    bone_box(fang, rnd)
    tip = hang(-0.5, cy - 7.0, cz - 0.5, 1, 1, 1, BONE_L, -0.3)
    for f in tip.faces:
        f.fill(BONE_L)
    return w


def bone_box(c, rnd):
    for f in c.faces:
        for ty in range(f.h):
            for tx in range(f.w):
                f.px(tx, ty, noisy(rnd, mix(BONE_L, BONE_D, 0.5 * ty / max(1, f.h)), 5))
        f.vline(0, BONE_L)
    c.bottom.fill(BONE_D)


WEAPONS = {"dawnhammer": dawnhammer, "ebon_crescent": ebon_crescent}


# ------------------------------------------------------------------ icons
def dawnhammer_icon():
    """A white-and-gold haft rising to a block head whose striking face shows a gold sunburst with a glowing heart,
    little stone wings under it, a short spike at the back."""
    s = Sprite()
    s.shaft(0, 15, 9, "#f6efdc", "#c9bd9e")
    for i in (1, 4):  # gold bands
        s.px(0 + i, 15 - i, GOLD_L).px(1 + i, 15 - i, GOLD_D)
    s.px(0, 15, GOLD_L).px(1, 15, GOLD_D).px(0, 14, GOLD)  # the pommel
    s.stamp([  # the head: a gold plate, the sun on it
        ".GGGGGG.",
        "GwwYYwwg",
        "GwsYYswg",
        "GYYWWYYg",
        "GYYWWYYg",
        "GwsYYswg",
        "GwwYYwwg",
        ".GggggG.",
    ], {"G": GOLD, "g": GOLD_D, "w": GOLD_L, "Y": "#ffe27a", "s": "#c48a1c", "W": SUN_W}, 7, 0)
    s.stamp([  # the wings under the head, either side of the haft
        "SS.",
        ".wS",
    ], {"S": "#fffdf4", "w": "#cfc4a8"}, 5, 8)
    s.stamp([
        ".SS",
        "Sw.",
    ], {"S": "#fffdf4", "w": "#cfc4a8"}, 10, 8)
    s.px(15, 0, "#ffe27a").px(15, 1, "#ffffff")  # the spike
    return s.outline(0.32).img


def ebon_crescent_icon():
    """A black-iron shaft wound with chain, a great crescent of black steel with a glowing violet inner edge and
    faint runes, a small skull at the joint and a bone charm hanging below."""
    s = Sprite()
    s.shaft(0, 15, 9, "#3a3a4a", "#17171f")
    for i in (3, 5):  # the chain wound on, in light links
        s.px(0 + i, 15 - i, "#a6a2c0").px(1 + i, 15 - i, "#5a5770")
    s.px(0, 15, "#6b6a82").px(1, 15, "#2a2a36")
    # the crescent, standing upright and opening to the left, its long horn sweeping low: inside the outer circle,
    # outside the inner one
    for y in range(16):
        for x in range(16):
            do = math.hypot(x + 0.5 - 10.0, y + 0.5 - 6.6)
            di = math.hypot(x + 0.5 - 5.6, y + 0.5 - 5.2)
            if do <= 5.6 and di > 4.9:
                d_in = di - 4.9
                d_out = 5.6 - do
                if d_out < 0.8:
                    col = "#5a5778"
                elif d_in < 0.8:
                    col = "#f2e4ff"
                elif d_in < 1.7:
                    col = "#a45cff"
                elif d_in < 2.4:
                    col = "#5a2aa0"
                else:
                    col = "#2c2a3e" if (x + y) % 3 else "#201f2e"
                s.px(x, y, col)
    for x, y in ((12, 4), (13, 6), (12, 8)):  # runes
        s.px(x, y, "#9b6bff")
    # the skull at the joint, glowing violet eyes
    s.stamp([
        "BBB",
        "eBe",
        ".b.",
    ], {"B": "#ece3c8", "b": "#a8997a", "e": "#b36bff"}, 4, 11)
    s.px(8, 13, "#ece3c8").px(8, 14, "#a45cff")  # the charm below the blade
    return s.outline(0.34).img


ICONS = {"dawnhammer": dawnhammer_icon, "ebon_crescent": ebon_crescent_icon}
