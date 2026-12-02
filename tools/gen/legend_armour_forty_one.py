"""Regalia of the Forty-One: the add-on's highest armour set (the unknown tier, beside the World's End set).

The regalia of a guild of forty-one supreme beings, as worn by their undead overlord sorcerer-king: polished
obsidian plate and black velvet over a ribcage of gold, deep crimson cloth, heavy antique gold, and a crimson
light burning in the eye sockets and in the orb at the heart. Forty-one small crimson gems are set across the
four pieces, one for each of the guild's members. Four worn pieces (armour3d.Piece, painted at 4 texels per
model unit) and their 16x16 inventory icons.

    SET_KEY            the set's key ("forty_one")
    build()            {"helmet" | "chestplate" | "leggings" | "boots": Piece}  (not packed)
    ICONS              {"forty_one_<piece>": fn() -> 16x16 RGBA image}
    PALETTE            the main colours, for the flat armour layer drawn on mobs

The crimson light is painted in a handful of reserved colours; the pieces' texture() marks every texel of
those colours as glowing (as armour3d marks whole glowing boxes), so the eyes, the gems set in the gold and
the light seeping from inside the ribcage burn at night.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image

from armour3d import Piece, rot_matrix
from modelkit import TRANSPARENT, mix, rgba, round_off, shade
from weapons3d import GLOW_ALPHA

SET_KEY = "forty_one"
RES = 4

# ------------------------------------------------------------------ colours
OBS = (20, 14, 21)  # polished obsidian plate
OBS_L = (50, 38, 52)
OBS_HI = (104, 92, 114)  # the glassy sheen on it
OBS_D = (6, 4, 7)
VEIN = (70, 9, 22)  # crimson veins deep in the glass
CLOTH = (24, 16, 22)  # black velvet
CLOTH_L = (48, 34, 44)
CR = (124, 14, 28)  # crimson cloth
CR_L = (178, 32, 46)
CR_D = (78, 8, 18)
CR_DD = (40, 4, 10)
G_HI = (255, 236, 162)  # heavy antique gold
G_W = (238, 196, 98)
G_M = (204, 150, 52)
G_D = (134, 88, 26)
G_X = (70, 42, 12)
SHADOW = (8, 4, 8)  # the dark inside the hood
BONE = (58, 48, 47)  # a skull, barely seen in that dark
BONE_L = (84, 70, 66)
ONYX = (17, 12, 19)  # black jewels
ONYX_L = (60, 48, 66)
ONYX_HI = (178, 166, 190)

# reserved colours: texels painted in these glow (see FortyOnePiece.texture)
GL_W = (255, 238, 228)  # white-hot core
GL_P = (255, 156, 146)
GL_R = (255, 58, 70)
GL_D = (216, 22, 42)
GL_E = (150, 10, 30)  # the edge of a glow
GLOWSET = {GL_W, GL_P, GL_R, GL_D, GL_E}
RAMP = [GL_E, GL_D, GL_R, GL_P, GL_W]  # dark crimson to white

PALETTE = dict(plate="#140e15", light="#3a2a3e", dark="#060407", glow="#ff3a46")

GEMS: list = []  # every small crimson gem set in the regalia: (piece, part); the set holds forty-one


class FortyOnePiece(Piece):
    """A Piece whose crimson light glows: texels painted in a reserved glow colour get the glow alpha."""

    def texture(self):
        img = super().texture()
        a = np.asarray(img).copy()
        rgb = a[..., :3].astype(np.int32)
        key = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
        keys = np.array([(r << 16) | (g << 8) | b for r, g, b in GLOWSET])
        lit = np.isin(key, keys) & (a[..., 3] > 0)
        a[..., 3][lit] = GLOW_ALPHA
        return Image.fromarray(a, "RGBA")


# ------------------------------------------------------------------ geometry helpers
def Rx(d):
    a = math.radians(d)
    return np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])


def Ry(d):
    a = math.radians(d)
    return np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])


def Rz(d):
    a = math.radians(d)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


def euler(m):
    """The Bedrock rotation (as armour3d.rot_matrix reads it) that turns a box by the matrix m."""
    ay = math.asin(max(-1.0, min(1.0, -m[2, 0])))
    if abs(math.cos(ay)) > 1e-6:
        ax = math.atan2(m[2, 1], m[2, 2])
        az = math.atan2(m[1, 0], m[0, 0])
    else:
        ax, az = math.atan2(-m[1, 2], m[1, 1]), 0.0
    rot = (round(-math.degrees(ax), 3), round(math.degrees(ay), 3), round(-math.degrees(az), 3))
    assert np.allclose(rot_matrix(*rot), m, atol=1e-3), (rot, m)
    return rot


def obox(p, part, center, size, m, color, **kw):
    """A box of `size` centred on `center` and turned by the matrix m (about its centre)."""
    c = np.asarray(center, float)
    origin = tuple(round(float(v), 4) for v in c - np.asarray(size, float) / 2)
    if m is None or np.allclose(m, np.eye(3)):
        return p.box(part, origin, size, color, **kw)
    return p.box(part, origin, size, color, rotation=euler(m), pivot=tuple(round(float(v), 4) for v in c), **kw)


def axes(x, y):
    """A rotation matrix whose columns are the box's x and y axes (y made square to x) and their cross."""
    x = np.asarray(x, float)
    x = x / np.linalg.norm(x)
    y = np.asarray(y, float)
    y = y - x * (x @ y)
    y = y / np.linalg.norm(y)
    return np.column_stack([x, y, np.cross(x, y)])


def along(d):
    """A rotation whose y axis points along d (for rods, spikes and claws)."""
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    perp = np.cross(d, (0.0, 0.0, 1.0))
    if np.linalg.norm(perp) < 1e-3:
        perp = np.cross(d, (1.0, 0.0, 0.0))
    return axes(perp, d)


def mirror_m(m):
    """The matrix that turns a box mirrored in X as m turns the original."""
    s = np.diag([-1.0, 1.0, 1.0])
    return s @ m @ s


def side(sgn):
    """(X, M): a point and a matrix mirrored to the wearer's left when sgn is -1."""
    X = lambda v: np.array([v[0] * sgn, v[1], v[2]], float)
    M = (lambda m: m) if sgn == 1 else mirror_m
    return X, M


# ------------------------------------------------------------------ painting helpers
def _arr(face):
    return np.asarray(face.img.crop((face.x, face.y, face.x + face.w, face.y + face.h))).astype(np.float32)


def _put(face, arr):
    face.img.paste(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA"), (face.x, face.y))


def _smooth(w, h, cell, seed):
    rng = np.random.default_rng(seed)
    gw, gh = max(2, w // cell + 2), max(2, h // cell + 2)
    g = Image.fromarray((rng.random((gh, gw)) * 255).astype(np.uint8), "L")
    g = g.resize((gw * cell, gh * cell), Image.BICUBIC)
    ox, oy = rng.integers(0, cell), rng.integers(0, cell)
    return np.asarray(g, np.float32)[oy:oy + h, ox:ox + w] / 255.0


def line(face, x0, y0, x1, y1, c):
    """A pixel line (Bresenham)."""
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        face.px(x0, y0, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def obsidian(face, seed, base=OBS, light=1.3, dark=0.72, gloss=1.0, veins=1.0, glint=True):
    """Polished obsidian: near-black glass with a violet-red depth, glassy streaks of sheen and fine crimson
    veins far down in it."""
    w, h = face.w, face.h
    if w == 0 or h == 0:
        return face
    rng = random.Random(seed)
    ramp = np.linspace(light, dark, h, dtype=np.float32)[:, None, None]
    col = np.ones((h, w, 3), np.float32) * np.array(base, np.float32) * ramp
    n1 = _smooth(w, h, 6, seed)
    n2 = _smooth(w, h, 13, seed + 3)
    col += ((n1 - 0.5) * 16)[..., None] * np.array([0.9, 0.35, 0.85], np.float32)
    col += (np.clip(n2 - 0.58, 0, 1) * 2.2)[..., None] * (np.array(CR_DD, np.float32) - col) * 0.8
    if gloss:
        X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        per = rng.choice((20, 24, 28))
        s = (X * 0.75 + Y + rng.random() * per) % per
        streak = np.clip(1 - np.abs(s - per * 0.5) / 1.7, 0, 1)
        thin = np.clip(1 - np.abs(s - per * 0.5 - 3.2) / 0.7, 0, 1) * 0.6
        g = np.maximum(streak * 0.5, thin * 0.45) * (0.55 + 0.9 * n1) * gloss
        col += g[..., None] * (np.array(OBS_HI, np.float32) - col)
    col += np.random.default_rng(seed).uniform(-2.5, 2.5, (h, w, 1)).astype(np.float32)
    out = np.concatenate([col, np.full((h, w, 1), 255, np.float32)], axis=2)
    out[..., 3] = _arr(face)[..., 3]
    for _ in range(int(w * h / 170 * veins)):
        x, y = rng.randrange(w), rng.randrange(h)
        c = VEIN if rng.random() < 0.7 else CR_D
        for _k in range(rng.randint(3, 7)):
            if 0 <= x < w and 0 <= y < h:
                out[y, x, :3] = np.array(c) * 0.6 + out[y, x, :3] * 0.4
            x += rng.choice((-1, 0, 1))
            y += rng.choice((0, 1, 1))
    if glint and h >= 4:
        out[0, :, :3] = np.clip(out[0, :, :3] * 0.4 + np.array(OBS_L) * 1.0, 0, 255)
    _put(face, out)
    return face


def velvet(face, seed, base=CR, sheen=CR_L, fold=7, light=1.12, dark=0.74, folds=True):
    """Heavy velvet: soft vertical folds catching the light, deepening towards the hem."""
    w, h = face.w, face.h
    if w == 0 or h == 0:
        return face
    rng = random.Random(seed)
    ph = rng.random() * fold
    X = np.arange(w, dtype=np.float32)[None, :]
    wave = np.sin((X + ph) / fold * 2 * math.pi) if folds else np.zeros_like(X)
    ramp = np.linspace(light, dark, h, dtype=np.float32)[:, None]
    n1 = _smooth(w, h, 5, seed)
    f = ramp * (1 + 0.16 * wave) * (0.94 + 0.12 * n1)
    col = np.array(base, np.float32)[None, None, :] * f[..., None]
    hi = np.clip(wave - 0.75, 0, 1) * 2.4 * ramp
    col += hi[..., None] * (np.array(sheen, np.float32) - col) * 0.6
    col += np.random.default_rng(seed).uniform(-2, 2, (h, w, 1)).astype(np.float32)
    out = np.concatenate([col, np.full((h, w, 1), 255, np.float32)], axis=2)
    out[..., 3] = _arr(face)[..., 3]
    _put(face, out)
    return face


def black_cloth(face, seed, **kw):
    return velvet(face, seed, base=CLOTH, sheen=CLOTH_L, **kw)


def glow_fill(face, lo=0, hi=4, mode="c"):
    """A face of light: a ramp from RAMP[lo] at its edge to RAMP[hi] at its middle."""
    w, h = face.w, face.h
    for yy in range(h):
        for xx in range(w):
            if mode == "v":
                t = 1 - abs((yy + 0.5) / h * 2 - 1)
            elif mode == "h":
                t = 1 - abs((xx + 0.5) / w * 2 - 1)
            else:
                t = 1 - max(abs((xx + 0.5) / w * 2 - 1), abs((yy + 0.5) / h * 2 - 1))
            face.px(xx, yy, RAMP[min(hi, lo + int(t * (hi - lo + 1) * 1.02))])
    return face


def glow_box(c, lo=1, hi=4):
    for f in c.faces:
        glow_fill(f, lo, hi, "c")
    return c


def gold_bar(c, top=True):
    """Paints a gold box: lit along its top and left, shadowed below."""
    for f in c.sides:
        f.fill(G_M)
        f.vshade(1.15, 0.78)
        f.hline(0, G_HI)
        if f.w >= 3:
            f.vline(0, G_W)
            f.vline(f.w - 1, G_D)
        if f.h >= 3:
            f.hline(f.h - 1, G_D)
    if top:
        c.top.fill(G_W)
        c.top.border(G_HI)
    c.bottom.fill(G_D)
    return c


def gold_rod(c):
    """A gold rod (length along its y): lit down one edge, a bright ridge, shadowed down the other."""
    for f in c.sides:
        f.fill(G_M)
        for yy in range(f.h):
            t = yy / max(1, f.h - 1)
            for xx in range(f.w):
                f.px(xx, yy, mix(G_W, G_D, t * 0.55 + xx / max(1, f.w - 1) * 0.45))
        if f.w >= 2:
            f.vline(0, G_HI)
            f.vline(f.w - 1, G_X if f.w >= 4 else G_D)
    c.top.fill(G_HI)
    c.bottom.fill(G_D)
    return c


def band(face, y0, h, motif="teeth", gems=0, seed=0):
    """A horizontal band of heavy gold: a lit top edge, an engraved motif, a shadowed bottom edge; `gems`
    crimson gems spaced along it."""
    w = face.w
    face.fill(G_M, 0, y0, w, y0 + h)
    face.hline(y0, G_HI)
    face.hline(y0 + h - 1, G_D)
    if h >= 3:
        face.fill(G_W, 0, y0 + 1, w, y0 + 2)
    if h >= 4:
        mid = y0 + h // 2
        if motif == "teeth":  # a row of points like a crown's, engraved
            per = 4
            for x in range(w):
                t = x % per
                face.px(x, mid + (1 if t in (0, per - 1) else 0) - (1 if t == per // 2 else 0), G_D)
        elif motif == "ribs":  # short upright bars, like the bones of a hand
            for x in range(1, w, 3):
                face.vline(x, G_D, y0 + 1, y0 + h - 1)
                face.px(x - 1, y0 + 1, G_HI)
        elif motif == "chain":
            for x in range(0, w, 4):
                face.px(x, mid, G_D)
                face.px(x + 1, mid - 1, G_D)
                face.px(x + 1, mid + 1, G_D)
                face.px(x + 2, mid, G_D)
                face.px(x + 1, mid, G_X)
    if gems:
        step = w / gems
        for k in range(gems):
            pgem(face, int(step * (k + 0.5)), y0 + h // 2, setting=False)
    return face


def vband(face, x0, wd):
    """An upright band of gold with a chain of diamonds engraved down it."""
    h = face.h
    face.fill(G_M, x0, 0, x0 + wd, h)
    face.vline(x0, G_HI)
    face.vline(x0 + wd - 1, G_D)
    if wd >= 3:
        face.fill(G_W, x0 + 1, 0, x0 + 2, h)
    if wd >= 5:
        mid = x0 + wd // 2
        for y in range(h):
            t = y % 6
            off = (0, 1, 2, 1, 0, 0)[t] if wd >= 6 else (0, 1, 1, 1, 0, 0)[t]
            face.px(mid - off, y, G_D)
            face.px(mid + off, y, G_D)
    return face


def gold_frame(face, inset=0, wd=2):
    """A gold border round a face, `wd` texels wide."""
    w, h = face.w, face.h
    for k in range(wd):
        c = G_HI if k == 0 else (G_M if k < wd - 1 else G_D)
        x0, y0, x1, y1 = inset + k, inset + k, w - 1 - inset - k, h - 1 - inset - k
        face.hline(y0, c, x0, x1 + 1)
        face.hline(y1, shade(c, 0.78), x0, x1 + 1)
        face.vline(x0, c, y0, y1 + 1)
        face.vline(x1, shade(c, 0.85), y0, y1 + 1)
    return face


def pgem(face, x, y, big=False, setting=True):
    """A small crimson gem painted on a face (it glows), set in gold."""
    if big:
        for dx in range(-3, 4):
            for dy in range(-3, 4):
                d = abs(dx) + abs(dy)
                if d == 3 and setting:
                    face.px(x + dx, y + dy, G_M if dy < 0 or dx < 0 else G_D)
                elif d == 2:
                    face.px(x + dx, y + dy, GL_E if dy > 0 else GL_D)
                elif d == 1:
                    face.px(x + dx, y + dy, GL_R)
        face.px(x, y, GL_P)
        face.px(x - 1, y - 1, GL_W)
        return face
    if setting:
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            face.px(x + dx, y + dy, G_D)
    face.px(x, y, GL_R)
    face.px(x - 1, y, GL_D)
    face.px(x + 1, y, GL_E)
    face.px(x, y - 1, GL_P)
    face.px(x, y + 1, GL_E)
    return face


def pjewel(face, x, y, r=2, setting=True):
    """A black jewel painted on a face: a facetted diamond of onyx with a glassy highlight and an ember of
    crimson deep inside it."""
    for dx in range(-r - 1, r + 2):
        for dy in range(-r - 1, r + 2):
            d = abs(dx) + abs(dy)
            if d == r + 1 and setting:
                face.px(x + dx, y + dy, G_W if dy < 0 or (dy == 0 and dx < 0) else G_D)
            elif d <= r:
                c = ONYX_L if (dx < 0 and dy < 0) else (ONYX if dx + dy < r else OBS_D)
                face.px(x + dx, y + dy, c)
    face.px(x - max(1, r // 2), y - max(1, r // 2) + (r == 1), ONYX_HI)
    if r >= 2:
        face.px(x + 1, y + 1, GL_E)
    return face


def curl(face, x, y, c=G_W, flip=False):
    """A small gold scroll."""
    for dx, dy in ((0, 0), (1, 0), (2, 1), (2, 2), (1, 3), (0, 2), (1, 1)):
        face.px(x + (-dx if flip else dx), y + dy, c)


def sigil(face, cx, cy, r, glow=True):
    """The guild's sign, original to this add-on: a ring of gold round a burning orb, five spires rising from
    the orb through the ring like a crown, two claws below cradling it, studs round the ring."""
    for a in range(0, 360, 4):
        x = int(round(cx + r * math.cos(math.radians(a))))
        y = int(round(cy - r * math.sin(math.radians(a))))
        face.px(x, y, G_M)
        xi = int(round(cx + (r - 1) * math.cos(math.radians(a))))
        yi = int(round(cy - (r - 1) * math.sin(math.radians(a))))
        if face.get(xi, yi)[:3] != G_M[:3] if 0 <= xi < face.w and 0 <= yi < face.h else False:
            face.px(xi, yi, G_D)
    for k in range(8):  # studs round the ring
        a = math.radians(22.5 + 45 * k)
        face.px(int(round(cx + (r + 2) * math.cos(a))), int(round(cy - (r + 2) * math.sin(a))), G_HI)
    orb = max(1, int(round(r * 0.3)))
    # the spires
    for ang, ln in ((90, r + 3), (62, r), (118, r), (36, r - 2), (144, r - 2)):
        a = math.radians(ang)
        x1 = int(round(cx + ln * math.cos(a)))
        y1 = int(round(cy - ln * math.sin(a)))
        x0 = int(round(cx + (orb + 1) * math.cos(a)))
        y0 = int(round(cy - (orb + 1) * math.sin(a)))
        line(face, x0, y0, x1, y1, G_W if ang == 90 else G_M)
        face.px(x1, y1, G_HI)
    face.px(cx, cy - r - 4, G_HI)
    # the claws cradling the orb
    for a in list(range(200, 260, 8)) + list(range(284, 344, 8)):
        x = int(round(cx + (orb + 2) * math.cos(math.radians(a))))
        y = int(round(cy - (orb + 2) * math.sin(math.radians(a))))
        face.px(x, y, G_M)
    for sx in (-1, 1):
        face.px(cx + sx * (orb + 3), cy + 1, G_HI)
        face.px(cx + sx * (orb + 3), cy, G_W)
    # the orb
    for dx in range(-orb, orb + 1):
        for dy in range(-orb, orb + 1):
            d = math.hypot(dx, dy) / (orb + 0.5)
            if d <= 1.0:
                c = (GL_P if d < 0.35 else (GL_R if d < 0.7 else GL_D)) if glow else (CR_L if d < 0.5 else CR)
                face.px(cx + dx, cy + dy, c)
    if glow:
        face.px(cx - max(0, orb // 2), cy - max(0, orb // 2), GL_W)


def hem_cut(face, shape, depth, rim=G_M):
    """Cuts the bottom of a cloth face into a shape ('point', 'swallow', 'slant' or 'slant_r') and gilds the
    cut edge."""
    w, h = face.w, face.h
    for x in range(w):
        t = (x + 0.5) / w
        if shape == "point":
            cut = depth * abs(t - 0.5) * 2
        elif shape == "swallow":
            cut = depth * (1 - abs(abs(t - 0.5) * 2 - 0.5) * 2)
        elif shape == "slant":
            cut = depth * t
        else:
            cut = depth * (1 - t)
        for k in range(int(round(cut))):
            face.px(x, h - 1 - k, None)
    for x in range(w):
        for y in range(h - 1, -1, -1):
            if face.get(x, y)[3]:
                face.px(x, y, rim)
                if y > 0:
                    face.px(x, y - 1, G_D)
                if y > 1:
                    face.px(x, y - 2, G_HI if rim == G_M else rim)
                break


def gem3d(p, part, center, m=None, inflate=-0.22, size=1):
    """A small crimson gem standing out of the gold: a glowing box, its faces a ramp of crimson light.
    Every one is counted: the regalia holds forty-one."""
    m = Rz(45) if m is None else m
    c = obox(p, part, center, (size, size, size), m, GL_R, glow=True, inflate=inflate)
    glow_box(c, 1, 3)
    for f in c.faces:
        f.px(f.w // 2 - 1, f.h // 2 - 1, GL_W)
    GEMS.append((p.piece, part))
    return c


def jewel3d(p, part, center, m, size=(1, 1, 1), inflate=-0.1):
    """A black jewel: an onyx box, lit along its upper edges, a crimson ember deep in it."""
    c = obox(p, part, center, size, m, ONYX, inflate=inflate)
    for f in c.faces:
        w, h = f.w, f.h
        for yy in range(h):
            for xx in range(w):
                t = (xx + yy) / max(1, w + h - 2)
                f.px(xx, yy, mix(ONYX_L, OBS_D, t))
        f.hline(0, ONYX_HI, 0, max(1, w // 2))
        f.vline(0, ONYX_L)
        if w >= 4 and h >= 4:
            f.px(w // 2, h // 2, GL_E)
            f.px(w // 2 + 1, h // 2, GL_D)
            f.px(w // 2, h // 2 + 1, CR_D)
    return c


def spike(p, part, base, segs, thick=1, infl0=0.0, infl1=-0.32, paint=None, twist=True):
    """A spike of boxes laid end to end from `base`; segs is [(length, direction)] or [(length, direction,
    thickness)]. It tapers from inflate infl0 to infl1; every box is turned 45 degrees about its length, so the
    spike has a diamond's edges and reads sharp. Joints overlap, so a bent spike stays whole. Returns the boxes
    and the point."""
    pos = np.asarray(base, float)
    out = []
    n = len(segs)
    for i, seg in enumerate(segs):
        L, d = seg[0], seg[1]
        th = seg[2] if len(seg) > 2 else thick
        infl = seg[3] if len(seg) > 3 else infl0 + (infl1 - infl0) * (i / max(1, n - 1))
        d = np.asarray(d, float)
        d = d / np.linalg.norm(d)
        m = along(d)
        if twist:
            m = m @ Ry(45)
        c = obox(p, part, pos + d * (L / 2), (th, L + 1, th), m, G_M, inflate=infl)
        (paint or gold_rod)(c)
        out.append(c)
        pos = pos + d * L
    return out, pos


def cut_points(face, points, depth, mirror=False, gild=True, fill_gold=()):
    """Cuts the top `depth` rows of a face into points (a crown's silhouette): points is [(centre as a
    fraction of the width, half-width as a fraction, height in rows)]. The cut edge is gilded; points whose
    index is in fill_gold are gold through."""
    w, h = face.w, face.h
    owner = [-1] * w
    allowed = [0.0] * w
    for x in range(w):
        xf = (w - 1 - x if mirror else x) + 0.5
        for k, (c, hw, ht) in enumerate(points):
            a = ht * (1 - abs(xf / w - c) / hw)
            if a > allowed[x]:
                allowed[x], owner[x] = a, k
    for x in range(w):
        keep_from = depth - int(round(allowed[x]))
        for y in range(0, max(0, keep_from)):
            face.px(x, y, None)
        if owner[x] in fill_gold:
            for y in range(max(0, keep_from), depth):
                t = (y - keep_from) / max(1, depth - keep_from)
                face.px(x, y, mix(G_W, G_D, t * 0.7 + (0.25 if (x / w - points[owner[x]][0]) > 0 else 0)))
    if gild:
        a = _arr(face)[:depth, :, 3] > 0
        pad = np.pad(a, 1, constant_values=False)
        pad[0, :] = False
        edge1 = a & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
        inner = a & ~edge1
        pad2 = np.pad(inner, 1, constant_values=False)
        edge2 = inner & ~(pad2[:-2, 1:-1] & pad2[2:, 1:-1] & pad2[1:-1, :-2] & pad2[1:-1, 2:])
        for y in range(depth):
            for x in range(w):
                if edge1[y, x]:
                    lit = not pad[y + 1, x] or (x > 0 and not a[y, x - 1]) if not mirror else not pad[y + 1, x] or (x < w - 1 and not a[y, x + 1])
                    face.px(x, y, G_HI if lit else G_M)
                elif edge2[y, x] and owner[x] not in fill_gold:
                    face.px(x, y, G_D)
    return face


# ------------------------------------------------------------------ helmet
def helmet():
    """Crown of the Forty-One: a hood of black velvet over a face of shadow where crimson eyes burn, a jeweled
    circlet across the brow and above it a tall dark crown: a band of obsidian set with black jewels, gold
    spikes and shards of black jewel at its corners."""
    p = FortyOnePiece(SET_KEY, "helmet", res=RES)
    head = p.part("head")

    # the face within: shadow, a skull just to be made out, two crimson eyes
    mask = p.box("head", (-4, 23, -4), (8, 9, 1), SHADOW, inflate=0.3, noise=0)
    for f in mask.faces:
        f.fill(SHADOW)
    f = mask.front  # 32 x 36 texels over 8.6 x 9.6 units
    for yy in range(36):
        t = yy / 35
        f.hline(yy, mix((4, 2, 4), (20, 12, 16), t ** 1.4))
    ex = (10, 21)
    ey = 15
    # the skull: brow ridge, sockets, the nasal hollow, cheekbones and a row of teeth, all in the dark
    for x in range(5, 27):
        if 14 <= x <= 17:
            continue
        f.px(x, 11, BONE)
    for cx in ex:
        for dx in range(-3, 4):
            for dy in range(-2, 3):
                if (dx / 3.4) ** 2 + (dy / 2.6) ** 2 <= 1:
                    f.px(cx + dx, ey + dy, (2, 1, 2))
        for dx in (-3, -2, 2, 3):
            f.px(cx + dx, ey + 3, BONE)
    for x0, x1, y in ((5, 9, 19), (22, 26, 19)):
        line(f, x0, y, x1, y + 2, BONE)
    for y in range(19, 23):
        f.px(15, y, (2, 1, 2))
        f.px(16, y, (2, 1, 2))
    f.px(14, 22, (2, 1, 2))
    f.px(17, 22, (2, 1, 2))
    f.px(15, 18, BONE)
    f.px(16, 18, BONE)
    f.hline(25, BONE, 10, 22)
    for x in range(10, 22):
        f.px(x, 26, BONE_L if x % 2 == 0 else (3, 2, 3))
        f.px(x, 27, BONE if x % 2 == 0 else (3, 2, 3))
    f.hline(28, (3, 2, 3), 10, 22)
    for x in range(11, 21):
        f.px(x, 29, BONE if x % 2 == 1 else (3, 2, 3))
    f.hline(31, BONE, 12, 20)
    # the light of the eyes spills across the bone round them (not glowing: lit)
    a = _arr(f)
    for yy in range(36):
        for xx in range(32):
            d = min(math.hypot(xx - cx, (yy - ey) * 1.25) for cx in ex)
            k = math.exp(-d / 3.0) * 0.75
            a[yy, xx, :3] = a[yy, xx, :3] * (1 - k) + np.array((120, 12, 26)) * k
    _put(f, a)
    for cx in ex:  # the eyes: points of white-hot crimson light
        f.px(cx, ey, GL_W)
        f.px(cx + 1, ey, GL_P)
        for dx, dy in ((-1, 0), (2, 0), (0, -1), (1, -1), (0, 1), (1, 1)):
            f.px(cx + dx, ey + dy, GL_R)
        for dx, dy in ((-2, 0), (3, 0), (-1, -1), (2, -1), (-1, 1), (2, 1)):
            f.px(cx + dx, ey + dy, GL_D)
        for dx, dy in ((-3, 0), (4, 0), (0, 2), (1, 2)):
            f.px(cx + dx, ey + dy, GL_E)

    # the hood
    shell = p.box("head", (-4, 24, -4), (8, 8, 8), CLOTH, inflate=1.15)
    for i, fc in enumerate(shell.faces):
        black_cloth(fc, 11 + i, fold=9, light=1.25, dark=0.85)
    fr = shell.front  # 32 x 32 over 10.3 x 10.3 units
    opening = np.zeros((32, 32), bool)
    for x in range(6, 26):
        top = 6 + int(round(abs(x - 15.5) * 0.5))
        opening[top:, x] = True
    ring = [opening]
    for k in range(3):
        prev = ring[-1]
        grown = prev.copy()
        grown[1:, :] |= prev[:-1, :]
        grown[:-1, :] |= prev[1:, :]
        grown[:, 1:] |= prev[:, :-1]
        grown[:, :-1] |= prev[:, 1:]
        ring.append(grown)
    for yy in range(32):
        for xx in range(32):
            if ring[0][yy, xx]:
                fr.px(xx, yy, None)
            elif ring[1][yy, xx]:
                fr.px(xx, yy, CR_L if yy < 12 or xx < 16 else CR)  # the crimson lining
            elif ring[2][yy, xx]:
                fr.px(xx, yy, G_W if xx < 16 else G_M)
            elif ring[3][yy, xx]:
                fr.px(xx, yy, G_D)
    for yy in range(10, 32, 4):  # gold embroidery down the hood's front edges
        for xx in (2, 29):
            fr.px(xx, yy, G_M)
            fr.px(xx, yy + 1, G_D)
            fr.px(xx - 1 if xx < 16 else xx + 1, yy + 2, G_D)
    for s, fc in enumerate((shell.right, shell.left)):
        front_x = (lambda k: 31 - k) if s == 0 else (lambda k: k)
        for k, c in enumerate((G_D, G_M, G_W, G_M, G_D)):
            fc.vline(front_x(k), c, 9, 32)  # the hood's gold edge, round from the face
        for yy in range(11, 32, 3):
            fc.px(front_x(2), yy, G_HI)
        # a medallion over the ear: a ring of gold round a black jewel, rays out from it
        cx, cy = (19, 17) if s == 0 else (12, 17)
        for a in range(0, 360, 10):
            fc.px(int(round(cx + 4 * math.cos(math.radians(a)))), int(round(cy + 4 * math.sin(math.radians(a)))), G_M)
            fc.px(int(round(cx + 3 * math.cos(math.radians(a)))), int(round(cy + 3 * math.sin(math.radians(a)))), G_D)
        for k in range(8):
            a = math.radians(22.5 + 45 * k)
            line(fc, int(round(cx + 5 * math.cos(a))), int(round(cy + 5 * math.sin(a))),
                 int(round(cx + 7 * math.cos(a))), int(round(cy + 7 * math.sin(a))), G_D if k % 2 else G_M)
        pjewel(fc, cx, cy, 2, setting=False)
        band(fc, 29, 3, seed=s)
    b = shell.back
    vband(b, 13, 6)
    sigil(b, 16, 20, 5, glow=False)
    band(b, 29, 3)
    t = shell.top
    t.vline(15, G_M)
    t.vline(16, G_D)
    t.hline(15, G_M)
    t.hline(16, G_D)
    round_off(head, shell, 1, ends="top")

    # the jeweled circlet across the brow, a gem hanging from it over the face
    for o, s in (((0, 31.0, -5.5), (12, 1, 1)), ((0, 31.0, 5.5), (12, 1, 1)),
                 ((-5.5, 31.0, 0), (1, 1, 12)), ((5.5, 31.0, 0), (1, 1, 12))):
        cb = obox(p, "head", o, s, None, G_M, inflate=-0.2)
        gold_bar(cb)
        for fc in cb.sides:
            if fc.w >= 16:
                band(fc, 0, fc.h, motif="chain")
    pend = obox(p, "head", (0, 30.2, -5.95), (2, 2, 1), Rz(45), G_M, inflate=-0.3)
    gold_bar(pend)
    pend.front.fill(G_D, 2, 2, 6, 6)
    gem3d(p, "head", (0, 30.2, -6.3), Rz(45), inflate=-0.18)
    for x in (-2.6, 2.6):
        gem3d(p, "head", (x, 31.0, -5.95), Rz(45), inflate=-0.28)
    for x in (-5.95, 5.95):
        gem3d(p, "head", (x, 31.0, -2.6), Ry(90) @ Rz(45), inflate=-0.28)

    # the crown: a band of obsidian round the head, leaning out, rising into points rimmed in gold; the
    # tallest points are gold through, black jewels and crimson gems are set along the band
    pts = {0: [(0.1, 0.12, 13), (0.3, 0.12, 17), (0.5, 0.15, 23), (0.7, 0.12, 17), (0.9, 0.12, 13)],
           180: [(0.1, 0.12, 11), (0.3, 0.12, 15), (0.5, 0.14, 19), (0.7, 0.12, 15), (0.9, 0.12, 11)]}
    pts[90] = pts[270] = pts[180]
    for ang in (0, 90, 180, 270):  # 0 faces front (-Z); positive turns to the wearer's left (+X)
        a = math.radians(ang)
        out = np.array([math.sin(a), 0.0, -math.cos(a)])
        tang = np.array([math.cos(a), 0.0, math.sin(a)])
        lean = math.radians(12)
        up = np.array([0, math.cos(lean), 0]) + out * math.sin(lean)
        m = axes(tang, up)
        H = 8 if ang == 0 else 7
        centre = np.array([0, 31.4, 0]) + out * 5.85 + up * (H / 2)
        cp = obox(p, "head", centre, (12, H, 1), m, OBS, inflate=-0.15)
        for i, fc in enumerate(cp.faces):
            obsidian(fc, 60 + ang + i, light=1.5, dark=0.9, veins=0.5)
        outer = cp.back if np.dot(m[:, 2], out) > 0 else cp.front
        inner = cp.front if outer is cp.back else cp.back
        D = H * 4 - 9  # rows of the face given to the points
        for fc in (outer, inner):
            fc.hline(fc.h - 1, G_D)
            fc.hline(fc.h - 2, G_M)
            fc.hline(fc.h - 3, G_HI)
            fc.hline(D, G_D)
            fc.hline(D + 1, G_M)
            fc.hline(D - 1, G_HI)
        for k in range(5):  # along the band: black jewels under the points, gems between them
            pjewel(outer, int(outer.w * (0.1 + 0.2 * k)), D + 3 if D + 3 < outer.h - 3 else outer.h - 4, 1)
        for k in range(4):
            pgem(outer, int(outer.w * (0.2 + 0.2 * k)), D + 3, setting=False)
        # the face leaning outward is the outer one; its x runs the other way on the inner face
        mir = outer is cp.back
        cut_points(outer, pts[ang], D, mirror=False, fill_gold=(1, 3))
        cut_points(inner, pts[ang], D, mirror=True, fill_gold=(1, 3))
        for k in (0, 2, 4):  # black jewels in the obsidian points
            c, hw, ht = pts[ang][k]
            pjewel(outer, int(outer.w * c), D - int(ht * 0.4), 1 if ht < 12 else 2)
        cp.top.fill(TRANSPARENT)
        for fc in (cp.right, cp.left):
            fc.fill(TRANSPARENT, 0, 0, fc.w, D)
            fc.fill(G_M, 0, D, fc.w, fc.h)
            fc.hline(D, G_HI)
        if ang != 0:
            gem3d(p, "head", centre - up * (H / 2 - 1.15) + out * 0.42, m @ Rz(45), inflate=-0.3)
        if ang == 0:  # a great black jewel at the foot of the tallest point, a gem burning in front of it
            jc = centre - up * (H / 2 - 1.3)
            jewel3d(p, "head", jc + out * 0.45, m @ Rz(45), (2, 2, 1), inflate=-0.15)
            gem3d(p, "head", jc + out * 0.9, m @ Rz(45), inflate=-0.3)
    # posts of gold at the corners, each crowned with a black jewel
    for sx in (-1, 1):
        for sz in (-1, 1):
            out = np.array([sx, 0.0, sz]) / math.sqrt(2)
            lean = math.radians(12)
            upv = np.array([0, math.cos(lean), 0]) + out * math.sin(lean)
            c0 = np.array([sx * 5.85, 31.3, sz * 5.85])
            post = obox(p, "head", c0 + upv * 2.0, (1, 5, 1), along(upv) @ Ry(45), G_M, inflate=0.22)
            gold_rod(post)
            for fc in post.sides:
                fc.hline(5, G_D)
                fc.hline(6, G_HI)
            spike(p, "head", c0 + upv * 4.4, [(1, upv, 1), (1, upv)], infl0=-0.05, infl1=-0.3)
            face_out = Ry(math.degrees(math.atan2(-sx, -sz)))
            jewel3d(p, "head", c0 + upv * 2.4 + out * 0.75, face_out @ Rz(45), (2, 2, 1), inflate=-0.2)
    return p


# ------------------------------------------------------------------ chestplate
def torso_xy(x, y):
    """Where a point of the body's front lies on the torso's front face (32 x 48 texels over 10 x 14 units)."""
    return int(round((x + 5) * 3.2)), int(round((25 - y) * 48 / 14))


RIB_Y = (22.7, 21.15, 19.6, 18.05)
ORB = np.array([0.0, 19.6, -3.95])


def ribcage(p):
    """A ribcage of gold over the breastplate: a sternum and four pairs of ribs sweeping out and round the
    sides; vertebrae of gold below it."""
    st = obox(p, "body", (0, 20.7, -3.28), (2, 7, 1), None, G_M, inflate=-0.22)
    gold_bar(st)
    for fc in (st.front,):
        for yy in range(2, fc.h - 1, 5):
            fc.hline(yy, G_D, 1, fc.w - 1)
            fc.hline(yy + 1, G_HI, 1, fc.w - 1)
        fc.vline(3, G_W)
        fc.vline(4, G_D)
    for i, yr in enumerate(RIB_Y):
        drop = 0.9 + 0.18 * i
        for sgn in (1, -1):
            pts = [np.array([0.8 * sgn, yr, -3.28]), np.array([4.2 * sgn, yr - drop, -3.28]),
                   np.array([5.28 * sgn, yr - drop - 0.5, -2.2]), np.array([5.28 * sgn, yr - drop - 1.4, 0.4 - 0.3 * i])]
            for k, (a, b) in enumerate(zip(pts, pts[1:])):
                d = b - a
                L = float(np.linalg.norm(d))
                up = np.array([0, 1.0, 0]) if k < 2 else np.array([0, 1.0, 0])
                m = axes(d, up)
                rb = obox(p, "body", (a + b) / 2, (int(round(L + 0.55)), 1, 1), m, G_M, inflate=-0.27)
                for fc in rb.faces:
                    fc.fill(G_M)
                for fc in (rb.front, rb.back, rb.top, rb.bottom):
                    if fc is rb.top:
                        fc.fill(G_W)
                        fc.hline(0, G_HI)
                    elif fc is rb.bottom:
                        fc.fill(G_D)
                    else:
                        fc.hline(0, G_HI)
                        fc.hline(1, G_W)
                        fc.hline(fc.h - 1, G_D)
    gem3d(p, "body", (0, 22.3, -3.62), Rz(45), inflate=-0.3)
    for k, y in enumerate((16.35, 15.0, 13.65)):  # the vertebrae of the spine, seen through the belly
        v = obox(p, "body", (0, y, -3.2), (3 - (k == 2), 1, 1), None, G_M, inflate=-0.18)
        gold_bar(v)
        v.front.vline(v.front.w // 2, G_D)


def heart(p):
    """The orb at the heart: a sphere of crimson light held by four claws of gold in a setting of gold."""
    setting = obox(p, "body", ORB + (0, 0, 0.55), (3, 3, 1), Rz(45), G_M, inflate=-0.2)
    gold_bar(setting)
    setting.front.fill(G_D, 2, 2, 10, 10)
    setting.front.fill(G_X, 4, 4, 8, 8)
    a = obox(p, "body", ORB, (2, 2, 2), None, GL_R, glow=True, inflate=-0.2)
    b = obox(p, "body", ORB, (2, 2, 2), Ry(45) @ Rx(35.26) @ Rz(45), GL_R, glow=True, inflate=-0.32)
    for c in (a, b):
        for fc in c.faces:
            glow_fill(fc, 1, 4, "c")
    for k in range(4):
        ang = 45 + 90 * k
        r = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang)), 0])
        base = ORB + r * 1.35 + (0, 0, 0.35)
        spike(p, "body", base, [(1, r * 0.3 + (0, 0, -1)), (1, -r * 0.8 + (0, 0, -0.6))], infl0=-0.3, infl1=-0.36)


def collar(p):
    """The high collar: five panels of obsidian round the back of the neck, flaring out, lined in crimson and
    rimmed in gold, their tops rising into points like a second crown behind the first."""
    for ang, w, h, npt in ((0, 6, 10, 3), (52, 6, 9, 3), (-52, 6, 9, 3), (104, 5, 6, 2), (-104, 5, 6, 2)):
        a = math.radians(ang)
        out = np.array([math.sin(a), 0.0, math.cos(a)])  # from the back (+Z) round to the sides
        tang = np.array([math.cos(a), 0.0, -math.sin(a)])
        tilt = math.radians(22)
        up = np.array([0, math.cos(tilt), 0]) + out * math.sin(tilt)
        m = axes(tang, up)
        R = 7.05 if ang else 6.85
        centre = out * R + np.array([0, 24.4, 0]) + up * (h / 2)
        cp = obox(p, "body", centre, (w, h, 1), m, OBS, inflate=-0.2)
        outer = cp.back if np.dot(m[:, 2], out) > 0 else cp.front
        inner = cp.front if outer is cp.back else cp.back
        obsidian(outer, 120 + ang, light=1.45, dark=0.8)
        velvet(inner, 130 + ang, fold=5)
        for fc in (cp.right, cp.left, cp.bottom):
            fc.fill(G_M)
            fc.hline(0, G_HI)
        W, H = outer.w, outer.h
        D = 12 if ang == 0 else (10 if abs(ang) == 52 else 8)
        gold_frame(outer, 0, 2)
        for fc in (outer, inner):
            fc.hline(D, G_D)
            fc.hline(D + 1, G_M)
            fc.hline(D + 2, G_HI)
        # gold ribs fanning up the panel, like the bones of a wing
        for k in range(1, 4):
            x = int(W * k / 4)
            line(outer, W // 2 + (x - W // 2) // 3, H - 3, x, D + 3, G_D)
            line(outer, W // 2 + (x - W // 2) // 3 - 1, H - 3, x - 1, D + 3, G_M)
        pts = [((k + 0.5) / npt, 0.5 / npt + 0.02, D - (0 if k == npt // 2 and npt % 2 else 2)) for k in range(npt)]
        cut_points(outer, pts, D, fill_gold=(1,) if npt == 3 else ())
        cut_points(inner, pts, D, mirror=True, fill_gold=(1,) if npt == 3 else ())
        for k, (c, hw, ht) in enumerate(pts):
            if npt != 3 or k != 1:
                pjewel(outer, int(W * c), D - ht // 3, 1)
        cp.top.fill(TRANSPARENT)
        for fc in (cp.right, cp.left):
            fc.fill(TRANSPARENT, 0, 0, fc.w, D)
        if ang == 0:
            pjewel(outer, W // 2, D + 10, 3)
            gem3d(p, "body", centre - up * 1.4 + out * 0.5, m @ Rz(45), inflate=-0.24)
        elif abs(ang) == 52:
            gem3d(p, "body", centre - up * 1.6 + out * 0.5, m @ Rz(45), inflate=-0.28)


def pauldron(p, part, sgn, seed):
    """A massive layered pauldron: a dome of obsidian banded in gold and set with crimson gems, three lames
    flaring beneath it, and three spikes of gold sweeping up from its outer edge."""
    X, M = side(sgn)
    bone = p.part(part)
    dome = obox(p, part, X((-7.0, 24.4, 0)), (6, 4, 7), None, OBS, inflate=0.25)
    for i, fc in enumerate(dome.faces):
        obsidian(fc, seed + i, light=1.45, dark=0.85)
    for fc in dome.sides:
        band(fc, fc.h - 5, 5, motif="teeth")
        fc.hline(0, OBS_L)
    outer_side = dome.right if sgn == 1 else dome.left
    for fc in (dome.front, dome.back, outer_side):
        n = 3 if fc is outer_side else 2
        for k in range(n):
            pgem(fc, int(fc.w * (k + 0.5) / n), fc.h - 3, setting=False)
    t = dome.top  # 24 x 28: gold ribs radiating from the inner edge, like the bones of a hand
    for k in range(5):
        z = 3 + k * 5.5
        x0 = 23 if sgn == 1 else 0
        x1 = 2 if sgn == 1 else 21
        line(t, x0, int(13.5 + (z - 13.5) * 0.35), x1, int(z), G_D)
        line(t, x0, int(13.5 + (z - 13.5) * 0.35) - 1, x1, int(z) - 1, G_M)
    t.border(G_M)
    round_off(bone, dome, 1, ends="top")
    gem3d(p, part, X((-7.0, 23.15, -3.95)), Rz(45), inflate=-0.26)
    for i, (y, w, d, tilt, dx) in enumerate(((22.0, 6, 7, 10, -7.5), (20.4, 6, 7, 16, -7.9), (18.8, 5, 6, 22, -8.2))):
        lm = obox(p, part, X((dx, y, 0)), (w, 2, d), M(Rz(-tilt)), OBS, inflate=0.1 - 0.03 * i)
        for j, fc in enumerate(lm.faces):
            obsidian(fc, seed + 20 + i * 7 + j, light=1.35, dark=0.8, veins=0.6)
        for fc in lm.sides:
            fc.hline(0, G_HI)
            fc.hline(1, G_M)
            fc.hline(2, G_D)
            fc.hline(fc.h - 1, CR_D)
        lm.top.border(G_M)
    # spikes sweeping up and out from the outer edge, a gem at the root of each
    for z, big, lean in ((-0.9, True, -0.05), (2.1, False, 0.35)):
        base = X((-8.9, 25.8, z))
        d = X((-0.75, 1.0, lean))
        if big:
            segs = [(1, d, 2, -0.12), (1, d, 2, -0.3), (1, d, 2, -0.48), (1, d, 1, -0.06), (1, d, 1, -0.2), (1, d, 1, -0.36)]
        else:
            segs = [(1, d, 2, -0.36), (1, d, 1, -0.08), (1, d, 1, -0.22), (1, d, 1, -0.37)]
        spike(p, part, base, segs)
        gem3d(p, part, base + X((-1.15, -0.6, 0)), M(Ry(90) @ Rz(45)), inflate=-0.24)


def arms(p):
    """Sleeves of black velvet under the pauldrons; vambraces of obsidian and gold; gauntlet plates of gold
    over the backs of the hands ending in claws."""
    for part, x, sgn in (("rightArm", -8, 1), ("leftArm", 4, -1)):
        X, M = side(sgn)
        outer = x if sgn == 1 else x + 4
        sl = p.box(part, (x, 16, -2), (4, 7, 4), CLOTH, inflate=0.58)
        for i, fc in enumerate(sl.sides):
            black_cloth(fc, 200 + i + 10 * (sgn > 0), fold=5)
            fc.hline(fc.h - 1, CR)
            fc.hline(fc.h - 2, CR_D)
        vb = p.box(part, (x, 12, -2), (4, 5, 4), OBS, inflate=0.86)
        for i, fc in enumerate(vb.sides):
            obsidian(fc, 220 + i + 10 * (sgn > 0), light=1.4, dark=0.85)
            band(fc, 0, 3, motif="chain")
            band(fc, fc.h - 3, 3)
            # a lozenge of gold down the vambrace: like the bone of the forearm
            cx = fc.w // 2
            for yy in range(4, fc.h - 4):
                wv = 1 + int(2.2 * math.sin(math.pi * (yy - 4) / (fc.h - 9)))
                fc.px(cx - wv - 1, yy, G_M)
                fc.px(cx + wv, yy, G_D)
            if fc in (vb.front, vb.back):
                pgem(fc, cx, fc.h // 2, big=False)
        vb.top.fill(G_M)
        vb.bottom.fill(OBS_D)
        round_off(p.part(part), vb, 1)
        fl = p.box(part, (x - 1, 16.7, -3), (6, 1, 6), G_M, inflate=-0.22)  # the flared cuff
        gold_bar(fl)
        for fc in fl.sides:
            for xx in range(1, fc.w, 4):
                fc.px(xx, 1, G_D)
        # the gauntlet's plate over the back of the hand, a gem in it, and claws of gold
        gp = obox(p, part, (outer - 0.8 * sgn, 12.6, 0), (1, 3, 4), M(Rz(8)), G_M, inflate=-0.12)
        gold_bar(gp)
        face = gp.right if sgn == 1 else gp.left
        face.fill(G_D, 2, 2, face.w - 2, face.h - 2)
        face.fill(G_M, 3, 3, face.w - 3, face.h - 3)
        gem3d(p, part, (outer - 1.25 * sgn, 13.1, 0), M(Ry(90) @ Rz(45)), inflate=-0.24)
        for z in (-1.3, 0.0, 1.3):
            base = np.array([outer - 0.35 * sgn, 11.6, z])
            spike(p, part, base, [(1, (-0.25 * sgn, -1, 0)), (1, (0.9 * sgn, -1, 0))], infl0=-0.22, infl1=-0.36)
        # a spike at the elbow
        spike(p, part, X((-8.5, 17.8, 1.6)), [(2, X((-0.5, 0.15, 1.0)))], infl0=-0.15, infl1=-0.3)
        gem3d(p, part, X((-8.75, 17.6, 0.6)), M(Ry(90) @ Rz(45)), inflate=-0.28)


def cape(p):
    """The mantle: a capelet of crimson over the shoulders, and a long cape in three panels, black edged
    in gold beside a crimson middle that bears the guild's sigil; a heavy gold hem with tassels."""
    cl = obox(p, "body", (0, 22.6, 3.85), (12, 4, 1), Rx(-14), CR, inflate=-0.2)
    for i, fc in enumerate(cl.faces):
        velvet(fc, 300 + i, fold=6)
    bk = cl.back
    gold_frame(bk, 0, 2)
    hem_cut(bk, "swallow", 0)
    for x in range(0, bk.w, 6):
        pgem(bk, x + 3, bk.h - 5, setting=True)
    for x in (-5.0, 5.0):  # its clasps
        gem3d(p, "body", (x, 23.7, 4.25), Rx(-14) @ Rz(45), inflate=-0.24)
    for fc in (cl.top, cl.right, cl.left):
        fc.fill(G_M)
        fc.hline(0, G_HI)
    panels = ((-4.5, 3, 20, -6, "slant_r"), (0.0, 6, 22, 0, "swallow"), (4.5, 3, 20, 6, "slant"))
    for i, (xc, w, L, flare, cut) in enumerate(panels):
        m = Rz(flare) @ Rx(-9)
        top = np.array([xc, 24.2, 3.55 if i == 1 else 3.35])
        panel = obox(p, "body", top + m @ np.array([0, -L / 2, 0]), (w, L, 1), m, CLOTH, inflate=-0.25)
        back = panel.back
        if i == 1:
            velvet(back, 310, fold=8, light=1.1, dark=0.7)
            gold_frame(back, 0, 2)
            sigil(back, back.w // 2, 26, 8)
            for y in range(46, back.h - 12, 7):  # a chain of small diamonds down the field
                for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
                    back.px(back.w // 2 + dx, y + dy, G_M)
                back.px(back.w // 2, y, G_D)
        else:
            black_cloth(back, 320 + i, fold=6, light=1.2, dark=0.8)
            edge = back.w - 3 if i == 0 else 0
            back.fill(G_M, edge, 0, edge + 3, back.h)
            back.vline(edge if i == 2 else edge + 2, G_HI)
            back.vline(edge + 1, G_W)
            inner = 0 if i == 0 else back.w - 1
            back.vline(inner, CR)
            for y in range(8, back.h - 8, 9):
                curl(back, 3 if i == 0 else back.w - 4, y, G_M, flip=i == 2)
        fr = panel.front
        velvet(fr, 330 + i, base=CR_D, sheen=CR, fold=5, light=0.95, dark=0.6)
        for fc in (panel.right, panel.left):
            fc.fill(CLOTH if i != 1 else CR_D)
        panel.top.fill(G_M)
        band(back, back.h - 14, 5, motif="teeth")
        hem_cut(back, cut, 6)
        hem_cut(fr, {"slant": "slant_r", "slant_r": "slant"}.get(cut, cut), 6, rim=G_D)
        for fc in (panel.right, panel.left):
            fc.fill(TRANSPARENT, 0, fc.h - 6, fc.w, fc.h)
        # gold tassels hang from the points of the hem
        hem = top + m @ np.array([0, -L, 0])
        tips = {"swallow": (-1.5, 1.5)}.get(cut, ())
        for t in tips:
            tp = hem + m @ np.array([t, 0.2, 0.45])
            ts = obox(p, "body", tp + m @ np.array([0, -0.6, 0]), (1, 2, 1), m, G_M, inflate=-0.3)
            gold_rod(ts)
            ts.bottom.fill(G_HI)


def chestplate():
    """Regalia of the Forty-One: an obsidian breastplate shaped as a ribcage of gold with a crimson orb at its
    heart, a high spiked collar, massive pauldrons, clawed gauntlets, and a long black and crimson mantle."""
    p = FortyOnePiece(SET_KEY, "chestplate", res=RES)
    body = p.part("body")
    torso = p.box("body", (-4, 12, -2), (8, 12, 4), OBS, inflate=1.0)
    for i, fc in enumerate(torso.faces):
        obsidian(fc, 100 + i, light=1.3, dark=0.8)
    f = torso.front  # 32 x 48
    # crimson light seeping from inside the ribcage, round the orb
    a = _arr(f)
    ox, oy = torso_xy(ORB[0], ORB[1])
    for yy in range(48):
        for xx in range(32):
            d = math.hypot(xx - ox + 0.5, (yy - oy) * 0.8)
            k = math.exp(-d / 6.5) * 0.7
            a[yy, xx, :3] = a[yy, xx, :3] * (1 - k) + np.array((110, 8, 24)) * k
    _put(f, a)
    # the shadows of the ribs, and embers of light between them near the heart
    for i, yr in enumerate(RIB_Y):
        drop = 0.9 + 0.18 * i
        for sgn in (1, -1):
            x0, y0 = torso_xy(0.8 * sgn, yr - 0.45)
            x1, y1 = torso_xy(4.2 * sgn, yr - drop - 0.45)
            line(f, x0, y0, x1, y1, OBS_D)
            if i in (1, 2):
                ex, ey = torso_xy(1.6 * sgn, yr - 0.8 - 0.12 * i)
                f.px(ex, ey, GL_E)
                f.px(ex + (1 if sgn > 0 else -1), ey, GL_D if i == 2 else GL_E)
    # below the ribs: the belly plates, gilded lames
    for yy in (34, 40):  # the belly: lames of obsidian, their edges catching the light
        f.hline(yy, OBS_L, 3, 29)
        f.hline(yy + 1, OBS_D, 3, 29)
    f.hline(47, G_D)
    f.hline(46, G_M)
    f.hline(45, G_HI)
    bk = torso.back
    for k, y in enumerate(range(3, 46, 5)):  # the spine
        bk.fill(G_M, 13, y, 19, y + 3)
        bk.hline(y, G_HI, 13, 19)
        bk.hline(y + 2, G_D, 13, 19)
        bk.px(12, y + 1, G_D)
        bk.px(19, y + 1, G_D)
    for fc in (torso.right, torso.left):
        fc.vline(0, G_M)
        fc.vline(fc.w - 1, G_M)
        fc.hline(fc.h - 1, G_D)
    round_off(body, torso, 1)

    ribcage(p)
    heart(p)
    collar(p)
    gorget = p.box("body", (-4, 23, -2), (8, 1, 4), G_M, inflate=1.2)
    gold_bar(gorget)
    for fc in gorget.sides:
        band(fc, 0, fc.h, motif="ribs")
    pauldron(p, "rightArm", 1, 400)
    pauldron(p, "leftArm", -1, 500)
    arms(p)
    cape(p)
    return p


# ------------------------------------------------------------------ leggings
def leggings():
    """Greaves of the Forty-One: a belt of gold and black leather set with gems, a long tabard of crimson
    trimmed in gold bearing the sigil, plated black thighs under layered tassets, crimson robe panels at the
    hips, knee cops of gold."""
    p = FortyOnePiece(SET_KEY, "leggings", res=RES)
    belt = p.box("body", (-4, 11, -2), (8, 2, 4), CLOTH, inflate=1.1)
    for i, fc in enumerate(belt.sides):  # black leather between two bands of gold, black jewels set along it
        black_cloth(fc, 600 + i, folds=False, light=1.3, dark=0.9)
        band(fc, 0, 2)
        band(fc, fc.h - 2, 2)
        fc.hline(2, OBS_D)
        for x in range(4, fc.w, 8):
            pjewel(fc, x, 4, 1)
    belt.top.fill(G_M)
    # the buckle: a black jewel in a diamond of gold, a crimson gem at its heart
    bc = np.array([0.0, 12.0, -3.35])
    st = obox(p, "body", bc, (3, 3, 1), Rz(45), G_M, inflate=-0.15)
    gold_bar(st)
    st.front.fill(G_D, 2, 2, 10, 10)
    jewel3d(p, "body", bc + (0, 0, -0.35), Rz(45), (2, 2, 1), inflate=-0.22)
    gem3d(p, "body", bc + (0, 0, -0.75), Rz(45), inflate=-0.3)
    for x in (-2.7, 2.7):
        gem3d(p, "body", (x, 12.0, -3.25), Rz(45), inflate=-0.3)
    # the tabard of crimson, from the belt nearly to the ankles; a shorter one of black behind
    t = p.box("body", (-2, 2.2, -4.55), (4, 9, 1), CR, inflate=-0.28, rotation=(-3, 0, 0), pivot=(0, 11.2, -4.05))
    for i, fc in enumerate(t.faces):
        velvet(fc, 620 + i, fold=6)
    fr = t.front  # 16 x 36
    gold_frame(fr, 0, 2)
    fr.fill(G_M, 0, 0, fr.w, 3)
    fr.hline(0, G_HI)
    fr.hline(2, G_D)
    sigil(fr, 8, 12, 5)
    for y in (22, 26):
        for x in range(3, 13, 3):
            fr.px(x, y, G_M)
            fr.px(x + 1, y + 1, G_D)
    hem_cut(fr, "point", 5)
    hem_cut(t.back, "point", 5, rim=G_D)
    for fc in (t.right, t.left):
        fc.fill(G_D)
        fc.fill(TRANSPARENT, 0, fc.h - 5, fc.w, fc.h)
    tas = obox(p, "body", (0, 1.95, -4.55) + np.array([0, 0, -0.1]), (1, 2, 1), Rx(-3), G_M, inflate=-0.3)
    gold_rod(tas)
    tb = p.box("body", (-2.5, 4.0, 2.85), (5, 7, 1), CLOTH, inflate=-0.28, rotation=(4, 0, 0), pivot=(0, 11.0, 3.35))
    for i, fc in enumerate(tb.faces):
        black_cloth(fc, 640 + i, fold=5)
    gold_frame(tb.back, 0, 2)
    tb.back.fill(CR, 4, 3, 16, 24)
    sigil(tb.back, 10, 12, 4, glow=False)
    gem3d(p, "body", (0, 8.0, 3.62), Rx(4) @ Rz(45), inflate=-0.3)
    hem_cut(tb.back, "point", 5)
    hem_cut(tb.front, "point", 5, rim=G_D)
    for fc in (tb.right, tb.left):
        fc.fill(G_D)
        fc.fill(TRANSPARENT, 0, fc.h - 5, fc.w, fc.h)

    for part, x, sgn in (("rightLeg", -3.9, 1), ("leftLeg", -0.1, -1)):
        X, M = side(sgn)
        outer = x if sgn == 1 else x + 4
        base = p.box(part, (x, 0, -2), (4, 12, 4), CLOTH, inflate=0.5)
        for i, fc in enumerate(base.sides):
            black_cloth(fc, 700 + i + 10 * (sgn > 0), fold=5)
        thigh = p.box(part, (x, 7, -2), (4, 5, 4), OBS, inflate=0.8)
        for i, fc in enumerate(thigh.faces):
            obsidian(fc, 720 + i + 10 * (sgn > 0), light=1.4, dark=0.85)
        for fc in thigh.sides:
            fc.hline(fc.h - 1, G_D)
            fc.hline(fc.h - 2, G_M)
            fc.hline(fc.h - 3, G_HI)
            fc.vline(0, G_M)
            fc.vline(fc.w - 1, G_D)
        thigh.front.fill(G_M, 7, 2, 9, 16)  # a ridge of gold down the thigh, like the bone within
        thigh.front.vline(7, G_HI, 2, 16)
        for yy in range(4, 16, 4):
            thigh.front.hline(yy, G_D, 6, 10)
        round_off(p.part(part), thigh, 1)
        # layered tassets over the outer front of the thigh
        for i, y in enumerate((11.3, 9.9, 8.5)):
            ts = obox(p, part, (x + (0.9 if sgn == 1 else 3.1), y, -3.3 + 0.12 * i), (3, 2, 1),
                      M(Ry(24) @ Rx(10) @ Rz(-6)), OBS, inflate=0.1 - 0.03 * i)
            for j, fc in enumerate(ts.faces):
                obsidian(fc, 740 + i * 7 + j + 10 * (sgn > 0), light=1.5, dark=0.9, veins=0.4)
            fc = ts.front
            fc.hline(0, G_HI)
            fc.hline(1, G_M)
            fc.hline(2, G_D)
            fc.hline(fc.h - 1, CR_D)
            fc.hline(fc.h - 2, OBS_D)
            if i == 2:
                pjewel(fc, fc.w // 2, 4, 1)
            for f2 in (ts.top, ts.right, ts.left):
                f2.hline(0, G_M)
            if i == 0:
                gem3d(p, part, (x + (0.9 if sgn == 1 else 3.1) - 0.25 * sgn, y, -3.85), M(Ry(24) @ Rz(45)), inflate=-0.28)
        # a robe panel of crimson at the hip, falling over the outer side of the leg
        rp = obox(p, part, (outer - 0.75 * sgn, 6.6, 0.3), (1, 9, 4), M(Rz(-5)), CR, inflate=-0.2)
        for i, fc in enumerate(rp.faces):
            velvet(fc, 760 + i + 10 * (sgn > 0), fold=5)
        for fc in (rp.right, rp.left):
            gold_frame(fc, 0, 1)
            fc.vline(2, G_D, 2, fc.h - 2)
            fc.vline(fc.w - 3, G_D, 2, fc.h - 2)
            for yy in range(6, fc.h - 4, 8):
                pjewel(fc, fc.w // 2, yy, 1, setting=True)
            hem_cut(fc, "point", 3)
        rp.top.fill(G_M)
        gem3d(p, part, (outer - 1.12 * sgn, 9.2, 0.3), M(Ry(90) @ Rz(45)), inflate=-0.28)
        # the knee: a cop of gold, a crimson gem set in it, and a spike
        kc = np.array([x + (1.7 if sgn == 1 else 2.3), 5.6, -3.2])
        kn = obox(p, part, kc, (2, 2, 1), Rz(45), G_M, inflate=-0.12)
        gold_bar(kn)
        kn.front.fill(G_D, 2, 2, 6, 6)
        gem3d(p, part, kc + (0, 0, -0.55), Rz(45), inflate=-0.24)
    return p


# ------------------------------------------------------------------ boots
def boots():
    """Sabatons of the Forty-One: pointed sabatons of obsidian with a cuff of gold, claws of gold at the toe
    and the heel, crimson gems at the instep and the ankle."""
    p = FortyOnePiece(SET_KEY, "boots", res=RES)
    for part, x, sgn in (("rightLeg", -3.9, 1), ("leftLeg", -0.1, -1)):
        X, M = side(sgn)
        outer = x if sgn == 1 else x + 4
        cx = x + 2
        shell = p.box(part, (x, 0, -2), (4, 6, 4), OBS, inflate=0.92)
        for i, fc in enumerate(shell.faces):
            obsidian(fc, 800 + i + 10 * (sgn > 0), light=1.4, dark=0.8)
        for fc in shell.sides:
            band(fc, 0, 4, motif="teeth")
            fc.hline(fc.h - 1, G_D)
            fc.hline(fc.h - 2, G_M)
            fc.hline(fc.h - 3, G_HI)
        shell.front.fill(G_M, 7, 4, 9, 18)  # a ridge of gold down the shin
        shell.front.vline(7, G_HI, 4, 18)
        shell.back.fill(G_M, 7, 4, 9, 21)
        for fc in (shell.right, shell.left):  # gold ribs down the sides, like the bones of a foot
            for xx in (3, 13):
                fc.vline(xx, G_D, 5, 20)
                fc.vline(xx - 1, G_M, 5, 20)
        out_face = shell.right if sgn == 1 else shell.left
        pjewel(out_face, 8, 12, 2)
        shell.top.fill(OBS_D)
        shell.bottom.fill(OBS_D)
        round_off(p.part(part), shell, 1)
        # the cuff: a flange of gold flaring at the top, a point rising over the shin
        cf = p.box(part, (x - 0.5, 5.9, -2.5), (5, 1, 5), G_M, inflate=-0.12)
        gold_bar(cf)
        for fc in cf.sides:
            for xx in range(1, fc.w, 4):
                fc.px(xx, 2, G_D)
        cp = obox(p, part, (cx, 6.7, -3.1), (2, 2, 1), Rz(45), G_M, inflate=-0.28)
        gold_bar(cp)
        cp.front.fill(G_D, 2, 2, 6, 6)
        cp.front.fill(G_W, 3, 3, 5, 5)
        # the sabaton: lames stepping down over the foot to a long point
        for i, (y, z, w, tilt) in enumerate(((1.5, -3.3, 4, -14), (0.6, -4.3, 3, -10))):
            lm = obox(p, part, (cx, y, z), (w, 1, 2), Rx(tilt), OBS, inflate=0.16 - i * 0.04)
            for j, fc in enumerate(lm.faces):
                obsidian(fc, 840 + i * 7 + j + 10 * (sgn > 0), light=1.5, dark=1.0, veins=0.5)
            for fc in lm.sides:
                fc.hline(0, G_M)
                fc.hline(fc.h - 1, CR_D)
            lm.top.hline(lm.top.h - 1, G_M)
            lm.top.vline(lm.top.w // 2, G_M, 1, lm.top.h - 1)
            lm.top.vline(lm.top.w // 2 - 1, G_HI, 1, lm.top.h - 1)
        toe = obox(p, part, (cx, 0.25, -5.25), (2, 1, 2), Ry(45), OBS, inflate=0.0)
        for j, fc in enumerate(toe.faces):
            obsidian(fc, 860 + j, light=1.5, dark=1.0, veins=0.3)
            fc.border(G_M)
        toe.top.fill(G_D, 3, 3, 5, 5)
        gem3d(p, part, (cx, 0.9, -5.25), Ry(45) @ Rx(45), inflate=-0.3)
        # claws of gold over the point of the foot
        for dx in (-1.1, 0.0, 1.1):
            base = np.array([cx + dx, 1.0, -4.9 - (0.35 if dx == 0 else 0)])
            spike(p, part, base, [(1, (0, -0.35, -1)), (1, (0, -1, -0.55))], infl0=-0.2, infl1=-0.36)
        # gems at the instep and at the outer ankle, in settings of gold
        st = obox(p, part, (cx, 3.5, -3.0), (2, 2, 1), Rz(45), G_M, inflate=-0.2)
        gold_bar(st)
        st.front.fill(G_D, 2, 2, 6, 6)
        gem3d(p, part, (cx, 3.5, -3.35), Rz(45), inflate=-0.22)
        gem3d(p, part, (outer - 1.05 * sgn, 2.0, 0.6), M(Ry(90) @ Rz(45)), inflate=-0.26)
        # a spur like a claw at the heel
        spike(p, part, (cx, 1.2, 2.7), [(1, (0, 0.1, 1)), (1, (0, -0.8, 0.7))], infl0=-0.18, infl1=-0.34)
    return p


# ------------------------------------------------------------------ icons
ICON_PAL = {"K": "#07050a", "k": "#1e1522", "l": "#3c2d44", "c": "#221820", "C": "#3e2e3a",
            "G": "#e2b456", "g": "#9a661e", "h": "#ffeaa8", "R": "#e8263a", "r": "#7e0a18",
            "W": "#ffb4a8", "s": "#060306", "b": "#4a3e3e", "j": "#2c2236", "J": "#9a8cb0"}


def _icon(rows):
    from icons import sprite16
    return sprite16(rows, ICON_PAL, outline=False)


def _sym(half_rows):
    """Rows drawn as their left half and mirrored."""
    assert all(len(r) == 8 for r in half_rows), half_rows
    return [r + r[::-1] for r in half_rows]


def icon_helmet():
    """The crown over the hood, two crimson eyes in the dark of it."""
    return _icon(_sym([
        ".......h",
        "...h...G",
        "...G..hG",
        ".h.Gh.Gj",
        ".GhGGhGJ",
        "KgRgjgRg",
        "KhGGGGGG",
        "KcCrssss",
        "KcCrsWss",
        "KccrsRss",
        "Kccrssss",
        "KcCrsbsb",
        "Kccrssss",
        "KccGGGGG",
        ".KKKKKKK",
        "........",
    ]))


def icon_chestplate():
    """A ribcage of gold over black plate, the crimson orb at its heart, spiked pauldrons, a high collar."""
    return _icon(_sym([
        "........",
        ".h....h.",
        ".Gh..KGr",
        "KGGK.KGr",
        "KllkKkkG",
        "KlRlKhGG",
        "KgggKkkG",
        ".KkKgGkR",
        ".KkKkkGR",
        ".KlKgGkG",
        ".KkKkkkG",
        ".hGKgGkg",
        ".g.KkkkG",
        "...KGGGR",
        "...KKKKK",
        "........",
    ]))


def icon_leggings():
    """A belt of gold, the tabard of crimson between black legs, knees of gold."""
    return _icon(_sym([
        "........",
        "..KKKKKK",
        "..KhGjGh",
        "..KgggGR",
        "..KkkKGr",
        "..KlkKGR",
        "..KkkKGr",
        "..KGgKGr",
        "..KRgKGr",
        "..KkkKGr",
        "..KlkKgG",
        "..KkkKKh",
        "..KlkK..",
        "..KkkK..",
        "..KKKK..",
        "........",
    ]))


def icon_boots():
    """A pair of pointed sabatons, gold at the cuff, crimson gems, claws of gold at the toes."""
    return _icon(_sym([
        "........",
        "........",
        "...KhGK.",
        "...KkRK.",
        "...KlkK.",
        "...KkgK.",
        "...KlkK.",
        "..KkkkK.",
        ".KlkRkK.",
        "KhGkkkK.",
        "KgGGGGK.",
        "hKgKKKK.",
        "g.g.....",
        "........",
        "........",
        "........",
    ]))


ICONS = {
    "forty_one_helmet": icon_helmet,
    "forty_one_chestplate": icon_chestplate,
    "forty_one_leggings": icon_leggings,
    "forty_one_boots": icon_boots,
}


# ------------------------------------------------------------------ build
def build():
    GEMS.clear()
    return {"helmet": helmet(), "chestplate": chestplate(), "leggings": leggings(), "boots": boots()}
