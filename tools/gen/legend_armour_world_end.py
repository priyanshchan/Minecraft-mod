"""Vestments of the World's End: the add-on's highest armour set (the unknown tier, beyond god-tier).

The armour of one who outlived the world-tree Yggdrasil: black-violet void plate that holds a starfield, white-gold
filigree, and the white and violet light of a dying star. Four worn pieces (armour3d.Piece, painted at 4 texels per
model unit) and their 16x16 inventory icons.

    SET_KEY            the set's key ("world_end")
    build()            {"helmet" | "chestplate" | "leggings" | "boots": Piece}  (not packed)
    ICONS              {"world_end_<piece>": fn() -> 16x16 RGBA image}
    PALETTE            the main colours, for the flat armour layer drawn on mobs

Stars are painted in a handful of reserved colours; the pieces' texture() marks every texel of those colours as
glowing (as armour3d marks whole glowing boxes), so the starfield in the dark plate shines at night.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image

from armour3d import Piece, rot_matrix
from modelkit import TRANSPARENT, mix, rgba, round_off, shade
from weapons3d import GLOW_ALPHA

SET_KEY = "world_end"
RES = 4

# ------------------------------------------------------------------ colours
VOID = (20, 13, 36)  # the plate: black-violet
VOID_L = (46, 33, 78)
VOID_D = (7, 4, 14)
NEB_V = (88, 40, 150)  # nebulae in the metal
NEB_B = (34, 46, 120)
NEB_R = (120, 40, 110)
GOLD_HI = (255, 246, 214)  # white-gold filigree
GOLD_W = (240, 216, 150)
GOLD_M = (206, 166, 88)
GOLD_D = (128, 94, 40)
GOLD_X = (70, 48, 22)
SKY = (12, 10, 34)  # the cape's night
SKY_L = (30, 22, 74)

# reserved colours: texels painted in these glow (see WorldEndPiece.texture)
STAR_W = (253, 251, 255)
STAR_P = (236, 222, 255)
STAR_V = (205, 168, 255)
STAR_B = (171, 197, 255)
STAR_G = (255, 233, 161)
STAR_D = (151, 99, 247)  # deep violet light
STAR_E = (111, 58, 214)  # the edge of a glow
GLOWSET = {STAR_W, STAR_P, STAR_V, STAR_B, STAR_G, STAR_D, STAR_E}
RAMP = [STAR_E, STAR_D, STAR_V, STAR_P, STAR_W]  # violet to white

PALETTE = dict(plate="#140d24", light="#2e214e", dark="#07040e", glow="#cfa8ff")


class WorldEndPiece(Piece):
    """A Piece whose starfield glows: texels painted in a reserved star colour are written with the glow alpha."""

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
    x /= np.linalg.norm(x)
    y = np.asarray(y, float)
    y = y - x * (x @ y)
    y /= np.linalg.norm(y)
    return np.column_stack([x, y, np.cross(x, y)])


def mirror_m(m):
    """The matrix that turns a box mirrored in X as m turns the original."""
    s = np.diag([-1.0, 1.0, 1.0])
    return s @ m @ s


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


def C(c):
    return tuple(rgba(c)[:3])


def void(face, seed, base=VOID, light=1.25, dark=0.7, neb=1.0, stars=1.0, sparkle=True, glint=True, nebula=NEB_V):
    """Black-violet plate holding a starfield: a ramp of light, drifting nebulae, dust and glowing stars."""
    w, h = face.w, face.h
    if w == 0 or h == 0:
        return face
    rng = random.Random(seed)
    yy = np.linspace(light, dark, h, dtype=np.float32)[:, None, None]
    col = np.ones((h, w, 3), np.float32) * np.array(base, np.float32) * yy
    n1 = _smooth(w, h, 7, seed)
    n2 = _smooth(w, h, 11, seed + 99)
    col += (np.clip(n1 - 0.45, 0, 1) * 1.6 * neb)[..., None] * (np.array(nebula, np.float32) - col) * 0.7
    col += (np.clip(n2 - 0.55, 0, 1) * 1.6 * neb)[..., None] * (np.array(NEB_B, np.float32) - col) * 0.6
    col += np.random.default_rng(seed).uniform(-3, 3, (h, w, 1)).astype(np.float32)
    out = np.concatenate([col, np.full((h, w, 1), 255, np.float32)], axis=2)
    old = _arr(face)
    out[..., 3] = old[..., 3]
    # dust: faint stars that do not glow
    for _ in range(int(w * h * 0.03 * stars)):
        x, y = rng.randrange(w), rng.randrange(h)
        out[y, x, :3] = np.clip(out[y, x, :3] + rng.choice((40, 55, 70)), 0, 255)
    # bright stars that glow, now and then a four-pointed sparkle
    for _ in range(int(w * h * 0.012 * stars) + (1 if stars > 0 else 0)):
        x, y = rng.randrange(w), rng.randrange(h)
        out[y, x, :3] = rng.choice((STAR_W, STAR_P, STAR_V, STAR_B, STAR_W))
    if sparkle and w >= 7 and h >= 7:
        for _ in range(max(1, int(w * h / 700 * stars))):
            x, y = rng.randrange(2, w - 2), rng.randrange(2, h - 2)
            out[y, x, :3] = STAR_W
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                out[y + dy, x + dx, :3] = STAR_V
            if rng.random() < 0.5:
                for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                    out[y + dy, x + dx, :3] = np.clip(out[y + dy, x + dx, :3] * 0.5 + np.array(STAR_E) * 0.5, 0, 255)
    if glint and h >= 4:  # a cold rim of light along the top edge
        out[0, :, :3] = np.clip(out[0, :, :3] * 0.5 + np.array(VOID_L) * 0.9, 0, 255)
    _put(face, out)
    return face


def gold_px(face, x, y, c=GOLD_M):
    face.px(x, y, c)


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


def band(face, y0, h, seed=0, motif="wave", gem=None):
    """A horizontal band of white-gold filigree: lit top edge, engraved scrollwork, shadowed bottom edge."""
    w = face.w
    face.fill(GOLD_M, 0, y0, w, y0 + h)
    face.hline(y0, GOLD_HI)
    face.hline(y0 + h - 1, GOLD_D)
    if h >= 3:
        face.fill(GOLD_W, 0, y0 + 1, w, y0 + 2)
    if h >= 5:
        mid = y0 + h // 2
        if motif == "wave":
            per = 8
            for x in range(w):
                t = (x % per) / per
                yy = mid + int(round(math.sin(t * 2 * math.pi) * (h - 4) / 2))
                face.px(x, yy, GOLD_D)
                if x % per == per // 4:
                    face.px(x, yy + (1 if h > 5 else 0), GOLD_X)
                if x % per == 3 * per // 4:
                    face.px(x, mid - 1 if h > 5 else mid, GOLD_HI)
        elif motif == "diamond":
            per = 6
            for x in range(w):
                t = x % per
                if t in (0, per // 2):
                    face.px(x, mid, GOLD_D)
                if t == per // 2:
                    face.px(x, mid - 1, GOLD_D)
                    face.px(x, mid + 1, GOLD_D)
                    face.px(x + 1, mid, GOLD_D)
                    face.px(x - 1, mid, GOLD_D)
                    face.px(x, mid, gem or GOLD_HI)
        elif motif == "dots":
            for x in range(1, w, 3):
                face.px(x, mid, GOLD_D)
    return face


def vband(face, x0, wd, motif="wave"):
    """A vertical band of filigree."""
    h = face.h
    face.fill(GOLD_M, x0, 0, x0 + wd, h)
    face.vline(x0, GOLD_HI)
    face.vline(x0 + wd - 1, GOLD_D)
    if wd >= 3:
        face.fill(GOLD_W, x0 + 1, 0, x0 + 2, h)
    if wd >= 5:
        mid = x0 + wd // 2
        per = 8
        for y in range(h):
            t = (y % per) / per
            xx = mid + int(round(math.sin(t * 2 * math.pi) * (wd - 4) / 2))
            face.px(xx, y, GOLD_D)
            if y % per == per // 4:
                face.px(mid - 1, y, GOLD_HI)
    return face


def frame(face, inset=1, c=GOLD_W, corners=True):
    """A thin gold line inset from the edge, with a curl and a diamond at each corner."""
    w, h = face.w, face.h
    x0, y0, x1, y1 = inset, inset, w - 1 - inset, h - 1 - inset
    if x1 - x0 < 3 or y1 - y0 < 3:
        return face
    face.hline(y0, c, x0, x1 + 1)
    face.hline(y1, shade(c, 0.7), x0, x1 + 1)
    face.vline(x0, c, y0, y1 + 1)
    face.vline(x1, shade(c, 0.8), y0, y1 + 1)
    if corners and x1 - x0 >= 8 and y1 - y0 >= 8:
        for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            # a curl turning in from the corner
            for i, (dx, dy) in enumerate(((2, 2), (3, 2), (3, 3), (2, 3), (2, 4), (4, 2))):
                face.px(cx + sx * dx, cy + sy * dy, GOLD_HI if i == 0 else GOLD_M)
    return face


def curl(face, x, y, s=1, c=GOLD_W, flip=False):
    """A small gold scroll: a spiral of seven texels."""
    pts = [(0, 0), (1, 0), (2, 1), (2, 2), (1, 3), (0, 2), (1, 1)] if s else []
    for dx, dy in pts:
        face.px(x + (-dx if flip else dx), y + dy, c)


def crack(face, x0, y0, x1, y1, seed, halo=True):
    """A jagged crack of light: a white core with a violet glow beside it."""
    rng = random.Random(seed)
    pts = [(x0, y0)]
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 3))
    for i in range(1, n):
        t = i / n
        pts.append((int(round(x0 + (x1 - x0) * t + rng.randint(-1, 1))), int(round(y0 + (y1 - y0) * t + rng.randint(-1, 1)))))
    pts.append((x1, y1))
    if halo:
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            line(face, ax + 1, ay, bx + 1, by, STAR_E)
            line(face, ax, ay + 1, bx, by + 1, STAR_D)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        line(face, ax, ay, bx, by, STAR_P)
    face.px(x0, y0, STAR_W)
    face.px(x1, y1, STAR_W)


def star(face, x, y, big=False):
    face.px(x, y, STAR_W)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        face.px(x + dx, y + dy, STAR_V)
    if big:
        for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
            face.px(x + dx, y + dy, STAR_E)


def glow_fill(face, core=STAR_W, edge=STAR_D, mode="v"):
    """A face of light: a ramp from its edge colour to a white core along its middle."""
    w, h = face.w, face.h
    for yy in range(h):
        for xx in range(w):
            if mode == "v":
                t = 1 - abs((yy + 0.5) / h * 2 - 1)
            elif mode == "h":
                t = 1 - abs((xx + 0.5) / w * 2 - 1)
            else:
                t = 1 - max(abs((xx + 0.5) / w * 2 - 1), abs((yy + 0.5) / h * 2 - 1))
            i = min(len(RAMP) - 1, int(t * len(RAMP) * 1.05))
            face.px(xx, yy, RAMP[max(RAMP.index(edge) if edge in RAMP else 0, i)] if core == STAR_W else (core if t > 0.5 else edge))
    return face


def gold_bar(c, top=True):
    """Paints a gold box: lit along its top and left, shadowed below, an engraved line down its middle."""
    for f in c.sides:
        f.fill(GOLD_M)
        f.vshade(1.15, 0.75)
        f.hline(0, GOLD_HI)
        if f.w >= 3:
            f.vline(0, GOLD_W)
            f.vline(f.w - 1, GOLD_D)
        if f.h >= 3:
            f.hline(f.h - 1, GOLD_D)
    if top:
        c.top.fill(GOLD_W)
        c.top.border(GOLD_HI)
    c.bottom.fill(GOLD_D)
    return c


def gold_long(c):
    """A long gold rod (horn, ray or blade, length along z): a bright ridge along its length."""
    for f in c.faces:
        f.fill(GOLD_M)
    for f in (c.right, c.left, c.top, c.bottom):
        if f is c.top:
            f.vline(f.w // 2, GOLD_HI)
        if f.w >= 2:
            f.hline(0, GOLD_W)
            f.hline(f.h - 1, GOLD_D)
    for f in (c.right, c.left):
        f.hline(0, GOLD_HI)
        f.hline(f.h - 1, GOLD_D)
    c.bottom.fill(GOLD_D)
    return c


def gold_rod(c):
    """A gold rod standing up (length along y)."""
    for f in c.sides:
        f.fill(GOLD_M)
        if f.w >= 2:
            f.vline(0, GOLD_HI)
            f.vline(f.w - 1, GOLD_D)
        for yy in range(f.h):
            t = yy / max(1, f.h - 1)
            for xx in range(1, max(1, f.w - 1)):
                f.px(xx, yy, mix(GOLD_W, GOLD_M, t))
    c.top.fill(GOLD_HI)
    c.bottom.fill(GOLD_D)
    return c


def glow_box(c, edge=STAR_D):
    """A box of light: every face a ramp to a white core."""
    for f in c.faces:
        glow_fill(f, STAR_W, edge, "c")
    return c


def void_box(c, seed, **kw):
    for i, f in enumerate(c.faces):
        void(f, seed * 17 + i, **kw)
    c.bottom.fill(VOID_D)
    return c


def cut_point(face, depth, side="both"):
    """Cuts the bottom rows of a face into a point (a hem of points)."""
    w, h = face.w, face.h
    for yy in range(depth):
        row = h - 1 - yy
        keep = (depth - yy) / depth * (w / 2)  # half-width of what is cut away at this row
        for xx in range(w):
            d = abs(xx + 0.5 - w / 2)
            if d > w / 2 - (w / 2 - keep) * 0 and d > (w / 2) * (1 - (depth - yy) / depth) + 0.01:
                face.px(xx, row, None)


# ------------------------------------------------------------------ helmet
def helmet():
    """Crown of the World's End: a closed void helm with a visor of light, a crown of gold rays, a broken halo."""
    p = WorldEndPiece(SET_KEY, "helmet", res=RES)
    head = p.part("head")
    shell = p.box("head", (-4, 24, -4), (8, 8, 8), VOID, inflate=1.0)
    void_box(shell, 11, stars=0.8)
    f = shell.front  # 32 x 32 texels over 10 x 10 units
    # the brow: gold band where the crown sits, a widow's peak of gold down to the visor
    for x in range(32):
        d = abs(x - 15.5)
        f.px(x, 9, GOLD_D)
        if d < 4:
            f.px(x, 10, GOLD_M)
    # visor: two long slits of light, narrowing outward, over a dark recess
    f.fill(VOID_D, 3, 12, 29, 17)
    for x in range(4, 28):
        d = abs(x - 15.5)
        if d < 2:
            continue
        half = 2 if d < 9 else 1
        for yy in range(14 - (half - 1), 15 + 1):
            core = d < 10 and yy == 14
            f.px(x, yy, STAR_W if core else (STAR_V if d < 11 else STAR_D))
        f.px(x, 13 if half == 1 else 12, STAR_E if d < 11 else VOID_D)
    # the nasal: a white-gold bar from the brow down past the slits
    f.fill(GOLD_M, 14, 10, 18, 22)
    f.vline(14, GOLD_HI, 10, 22)
    f.vline(17, GOLD_D, 10, 22)
    f.px(15, 21, GOLD_D)
    f.px(16, 21, GOLD_D)
    f.fill(GOLD_HI, 15, 11, 17, 12)
    # below the visor: a chevron of gold down to a star at the chin, breathing slits either side
    for i in range(9):
        f.px(6 + i, 19 + i, GOLD_M)
        f.px(6 + i, 20 + i, GOLD_D)
        f.px(25 - i, 19 + i, GOLD_M)
        f.px(25 - i, 20 + i, GOLD_D)
    f.fill(GOLD_M, 14, 27, 18, 29)
    star(f, 15, 25)
    star(f, 16, 25)
    for side in (0, 1):
        for k in range(3):
            x = 9 + k * 2 if not side else 22 - k * 2
            f.vline(x, VOID_D, 21 + k, 24 + k)
            f.px(x, 24 + k, STAR_E)
    # cheek filigree sweeping down from the visor
    for side in (0, 1):
        pts = [(3, 18), (4, 22), (3, 25), (2, 28)]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            if side:
                ax, bx = 31 - ax, 31 - bx
            line(f, ax, ay, bx, by, GOLD_M)
    f.hline(31, GOLD_D)
    f.hline(30, GOLD_M)
    # the sides: a gold swirl over the ear, a rim along the jaw
    for s, face in enumerate((shell.right, shell.left)):
        band(face, 28, 4, motif="dots")
        for x in range(4, 28):
            face.px(x, 9, GOLD_D)
        # the ear guard: a ring of gold with a star at its heart
        cx, cy = 16, 17
        for a in range(0, 360, 12):
            face.px(int(round(cx + 5 * math.cos(math.radians(a)))), int(round(cy + 5 * math.sin(math.radians(a)))), GOLD_M)
        for a in range(0, 360, 20):
            face.px(int(round(cx + 3 * math.cos(math.radians(a)))), int(round(cy + 3 * math.sin(math.radians(a)))), GOLD_D)
        star(face, cx, cy, big=True)
        # the visor's slit wraps a little round the side
        x0, x1 = (24, 32) if s == 0 else (0, 8)
        for x in range(x0, x1):
            face.px(x, 14, STAR_D)
    b = shell.back
    vband(b, 14, 4)
    band(b, 28, 4, motif="dots")
    shell.top.fill(VOID)
    void(shell.top, 5, light=1.3, dark=1.0, stars=1.2)
    for yy in range(32):
        shell.top.px(15, yy, GOLD_M)
        shell.top.px(16, yy, GOLD_D)
    round_off(head, shell, 1, ends="top")

    # the brow ridge over the visor
    brow = p.box("head", (-4.5, 29.25, -5.75), (9, 1, 1), VOID, inflate=-0.12)
    for fc in brow.sides + [brow.top]:
        fc.fill(GOLD_M)
        fc.hline(0, GOLD_HI)
        fc.hline(fc.h - 1, GOLD_D)
    for x in range(0, 36, 6):
        brow.front.px(x + 2, 2, GOLD_D)
        brow.front.px(x + 3, 1, GOLD_D)
    brow.front.fill(STAR_W, 17, 1, 19, 3)  # a star set over the nasal
    # cheek guards flaring forward from the helm, and a neck guard flaring out behind
    for side in (1, -1):
        m = Ry(12) if side == 1 else mirror_m(Ry(12))
        cg = obox(p, "head", (-5.45 * side, 25.6, -2.6), (1, 5, 5), m, VOID, inflate=-0.12)
        void_box(cg, 40 + side, stars=0.6)
        for fc in (cg.right, cg.left):
            band(fc, fc.h - 3, 3, motif="dots")
            fc.vline(0, GOLD_M)
            fc.vline(1, GOLD_D)
            curl(fc, 8, 6, flip=fc is cg.left)
        cg.front.fill(GOLD_M)
        cg.front.vline(0, GOLD_HI)
    ng = p.box("head", (-4.5, 22.3, 4.35), (9, 3, 1), VOID, inflate=-0.1, rotation=(22, 0, 0), pivot=(0, 25.3, 4.85))
    void_box(ng, 44, stars=0.8)
    band(ng.back, 9, 3, motif="dots")
    for fc in (ng.right, ng.left):
        fc.fill(GOLD_M)

    # the crown: a circlet of white-gold round the brow, set with stars
    for (o, s) in (((-5.4, 30.6, -5.5), (11, 2, 1)), ((-5.4, 30.6, 4.5), (11, 2, 1)),
                   ((-5.5, 30.6, -5.4), (1, 2, 11)), ((4.5, 30.6, -5.4), (1, 2, 11))):
        cb = p.box("head", o, s, GOLD_M, inflate=-0.1)
        gold_bar(cb)
        for fc in cb.sides:
            if fc.w >= 8:
                band(fc, 0, fc.h, motif="diamond", gem=STAR_V)
    # its points: blades of gold rising from the circlet, leaning out a little, the tallest at the brow
    points = [(0, 6), (-24, 4), (24, 4), (-50, 3), (50, 3), (-78, 2), (78, 2), (180, 2)]
    for ang, hgt in points:
        a = math.radians(ang)
        out = np.array([-math.sin(a), 0.0, -math.cos(a)])  # 0 faces front (-Z), positive turns to the wearer's right
        base = np.array([0.0, 32.4, 0.0]) + out * (5.5 if abs(ang) < 90 else 5.0)
        if abs(ang) > 0 and abs(ang) < 90:
            base = base + np.array([0, 0, 0.6 * abs(math.sin(a))])
        up = Rz(0) @ np.array([0, 1.0, 0])
        tilt = 10 + abs(ang) / 6
        up = np.array([0, math.cos(math.radians(tilt)), 0]) + out * math.sin(math.radians(tilt))
        m = axes(np.cross(up, out), up)
        stem = obox(p, "head", base + up * (hgt / 2), (1, hgt, 1), m, GOLD_M, inflate=0.0 if hgt >= 4 else -0.1)
        gold_rod(stem)
        for fc in stem.sides:
            fc.vline(1, GOLD_HI)
            if hgt >= 4:
                fc.fill(STAR_V, 1, 3, 3, 5)  # a violet gem set in the blade
                fc.px(1, 3, STAR_W)
        tip = obox(p, "head", base + up * (hgt + 0.05), (1, 1, 1), m @ Rz(45), GOLD_W, inflate=-0.05 if hgt >= 4 else -0.15)
        gold_bar(tip)
        if hgt >= 4:  # a star burns above the tallest
            st = obox(p, "head", base + up * (hgt + 1.5 + (hgt >= 6) * 0.5), (1, 1, 1), m @ Ry(45) @ Rx(35), STAR_W, glow=True, inflate=-0.2)
            glow_box(st, STAR_V)

    # the broken halo: a ring of light behind the head, cracked through, its shards drifting free
    centre = np.array([0.0, 32.0, 7.0])
    tilt = Rx(12)  # leaning back with the head
    R, N = 6.2, 16
    for k in range(N):
        phi = 360 / N * k
        if k in (2, 3):  # the gap, up on the wearer's left
            continue
        a = math.radians(phi)
        pos = centre + tilt @ np.array([R * math.cos(a), R * math.sin(a), 0])
        m = tilt @ Rz(phi + 90)
        seg = obox(p, "head", pos, (3, 1, 1), m, STAR_W, glow=True, inflate=-0.18 if k not in (1, 4) else -0.26)
        for fc in seg.faces:
            glow_fill(fc, STAR_W, STAR_D, "v")
        if k in (1, 4):  # the broken ends burn violet
            for fc in (seg.front, seg.back, seg.top, seg.bottom):
                if k == 1:
                    fc.fill(STAR_D, fc.w - 3, 0, fc.w, fc.h)
                else:
                    fc.fill(STAR_D, 0, 0, 3, fc.h)
    for phi, dr, spin, dz in ((49, 1.0, 35, -0.6), (66, 1.7, -50, 0.5)):
        a = math.radians(phi)
        pos = centre + tilt @ np.array([(R + dr) * math.cos(a), (R + dr) * math.sin(a), dz])
        m = tilt @ Rz(phi + 90 + spin)
        seg = obox(p, "head", pos, (2, 1, 1), m, STAR_W, glow=True, inflate=-0.24)
        for fc in seg.faces:
            glow_fill(fc, STAR_W, STAR_D, "v")
    # rays of gold flaring out from the ring: a sunburst
    for k in range(16):
        phi = 360 / 16 * k + 11.25
        if 1.5 <= k <= 3.5:
            continue  # none where the ring is broken
        a = math.radians(phi)
        L = 3 if k % 2 == 0 else 2
        r0 = R - 0.2
        pos = centre + tilt @ np.array([(r0 + L / 2) * math.cos(a), (r0 + L / 2) * math.sin(a), 0.15])
        m = tilt @ Rz(phi)
        r = obox(p, "head", pos, (L, 1, 1), m, GOLD_M, inflate=-0.25 if L == 3 else -0.3)
        for fc in r.faces:
            fc.fill(GOLD_M)
            fc.hline(0, GOLD_HI)
            fc.hline(fc.h - 1, GOLD_D)
            if fc.w > 6:
                fc.fill(GOLD_W, fc.w - 4, 0, fc.w - 1, fc.h)
                fc.fill(GOLD_HI, fc.w - 1, 0, fc.w, fc.h)
    # star shards drifting round the crown
    for (x, y, z) in ((-7.0, 34.0, -2.0), (6.6, 35.2, -0.5), (-3.0, 40.0, 1.5)):
        c = obox(p, "head", (x, y, z), (1, 1, 1), Rx(45) @ Rz(45), STAR_W, glow=True, inflate=-0.22)
        glow_box(c, STAR_V)
    return p


# ------------------------------------------------------------------ chestplate
def sky(w, h, seed):
    """The night of the cape as an RGBA array: a deep sky, a river of stars across it, nebulae, bright stars."""
    rng = np.random.default_rng(seed)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    base = np.array(SKY, np.float32) * (1 - yy[..., None] * 0.3) + np.array(SKY_L, np.float32) * (yy[..., None] * 0.35)
    col = np.broadcast_to(base, (h, w, 3)).copy()
    # the river of stars: a band running down the cape on a slant
    dist = np.abs((xx - 0.2) - (yy * 0.75)) * 3.2
    river = np.clip(1 - dist, 0, 1) ** 1.5
    n1 = _smooth(w, h, 6, seed)
    n2 = _smooth(w, h, 13, seed + 5)
    glowv = river * (0.5 + 0.6 * n1)
    col += glowv[..., None] * (np.array((96, 62, 168), np.float32) - col) * 0.85
    col += (np.clip(n2 - 0.55, 0, 1) * 1.8)[..., None] * (np.array(NEB_R, np.float32) - col) * 0.5
    col += (river * np.clip(n1 - 0.6, 0, 1) * 2.0)[..., None] * (np.array((190, 160, 240), np.float32) - col) * 0.6
    col += rng.uniform(-3, 3, (h, w, 1)).astype(np.float32)
    out = np.concatenate([col, np.full((h, w, 1), 255, np.float32)], axis=2)
    r = random.Random(seed)
    for _ in range(int(w * h * 0.035)):
        x, y = r.randrange(w), r.randrange(h)
        out[y, x, :3] = np.clip(out[y, x, :3] + 50, 0, 255)
    for _ in range(int(w * h * 0.03)):
        x, y = r.randrange(w), r.randrange(h)
        if r.random() < 0.3 + 0.7 * river[y, x]:
            out[y, x, :3] = r.choice((STAR_W, STAR_P, STAR_V, STAR_B))
    for _ in range(int(w * h / 260)):
        x, y = r.randrange(2, w - 2), r.randrange(2, h - 2)
        out[y, x, :3] = STAR_W
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            out[y + dy, x + dx, :3] = STAR_V
        if r.random() < 0.4:
            for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                out[y + dy, x + dx, :3] = STAR_E
    return out


def hem_point(face, depth, rim=GOLD_M):
    """Cuts the bottom of a face into a point and gilds the cut edge."""
    w, h = face.w, face.h
    for k in range(depth):
        row = h - 1 - k
        half = (k + 1) / depth * (w / 2)
        for x in range(w):
            if abs(x + 0.5 - w / 2) > half:
                face.px(x, row, None)
    for x in range(w):
        for y in range(h - 1, -1, -1):
            if face.get(x, y)[3]:
                face.px(x, y, rim)
                if y > 0:
                    face.px(x, y - 1, GOLD_D)
                break


def pauldron(p, part, sgn, seed):
    """A shattered planet on the shoulder: a dome of void cracked with light, belted in gold, a crescent moon
    of white-gold round its outer side and the fragments it lost still orbiting. sgn is 1 on the right, -1 on
    the left (mirrored in X)."""
    M = (lambda m: m) if sgn == 1 else mirror_m
    X = lambda v: np.array([v[0] * sgn, v[1], v[2]], float)
    bone = p.part(part)
    dome = obox(p, part, X((-6.6, 23.0, 0)), (6, 5, 6), None, VOID, inflate=0.3)
    void_box(dome, seed, stars=1.0)
    t = dome.top  # 24 x 24
    crack(t, 2, 20, 12, 11, seed + 1)
    crack(t, 12, 11, 21, 3, seed + 2)
    crack(t, 12, 11, 19, 19, seed + 3)
    star(t, 12, 11, big=True)
    for fc in dome.sides:
        band(fc, fc.h - 5, 5, motif="diamond", gem=STAR_V)
        fc.hline(0, VOID_L)
    for i, fc in enumerate((dome.front, dome.back, dome.right if sgn == 1 else dome.left)):
        x0 = 9 + 3 * i
        crack(fc, x0, 0, x0 + 3, 7, seed + 4 + i)
        crack(fc, x0 + 3, 7, x0 + 1, 14, seed + 7 + i)
        crack(fc, x0 + 3, 7, x0 + 8, 10, seed + 9 + i, halo=False)
    round_off(bone, dome, 2, ends="top")
    # lames down the upper arm, flaring out
    for i, (y, w, d) in enumerate(((19.4, 5, 6), (17.9, 5, 5))):
        lm = obox(p, part, X((-7.1 + i * 0.25, y, 0)), (w, 2, d), M(Rz(-8 - 4 * i)), VOID, inflate=0.12)
        void_box(lm, seed + 10 + i, stars=0.6)
        for fc in lm.sides:
            fc.hline(0, GOLD_HI)
            fc.hline(1, GOLD_M)
            fc.hline(fc.h - 1, STAR_D)
            fc.hline(fc.h - 2, VOID_D)
    # the crescent moon: an upright arc of white-gold beside the shoulder, fat at its middle, horned at the ends
    centre = X((-6.4, 22.8, 0.3))
    plane = M(Ry(18))  # swept back a little at its outer edge
    n, R = 9, 4.4
    angles = [112 + 136 * k / (n - 1) for k in range(n)]
    for k, phi in enumerate(angles):
        a = math.radians(phi)
        mid = 1 - abs(k - (n - 1) / 2) / ((n - 1) / 2)  # 1 at the middle, 0 at the horns
        radial = 2 if mid > 0.45 else 1
        d = plane @ np.array([math.cos(a) * sgn, math.sin(a), 0])
        tang = plane @ np.array([-math.sin(a) * sgn, math.cos(a), 0])
        m = axes(tang, d)  # x along the arc, y outward, z through the plane
        infl = -0.3 + 0.3 * mid
        seg = obox(p, part, centre + d * (R + (radial - 1) * 0.5), (2, radial, 1), m, GOLD_M, inflate=infl)
        for fc in seg.faces:
            fc.fill(GOLD_M)
        for fc in (seg.front, seg.back):
            fc.hline(0, GOLD_D)  # the inner (concave) edge
            fc.hline(fc.h - 1, GOLD_HI)  # the outer edge catches the light
            if fc.h >= 8:
                fc.hline(fc.h - 2, GOLD_W)
                for x in range(1, fc.w, 4):
                    fc.px(x, fc.h // 2 - 1, GOLD_D)
                    fc.px(x + 1, fc.h // 2 - 1, GOLD_HI)
                if k == (n - 1) // 2:
                    star(fc, fc.w // 2, fc.h // 2 - 1)
        seg.top.fill(GOLD_HI)
        seg.bottom.fill(GOLD_D)
    for k in (0, n - 1):  # stars caught on the horns
        a = math.radians(angles[k] + (-10 if k == 0 else 10))
        d = plane @ np.array([math.cos(a) * sgn, math.sin(a), 0])
        st = obox(p, part, centre + d * (R + 0.2), (1, 1, 1), Rx(45) @ Rz(45), STAR_W, glow=True, inflate=-0.22)
        glow_box(st, STAR_V)
    # what the planet lost: shards of light and a broken rock of void, still in orbit
    for pos, rot, kind in (((-9.8, 27.6, -1.6), Rx(45) @ Rz(45), "glow"), ((-12.6, 20.4, 1.6), Rx(30) @ Ry(25) @ Rz(40), "rock"),
                           ((-8.0, 27.2, 2.6), Rx(45) @ Rz(45), "glow")):
        c = obox(p, part, X(pos), (1, 1, 1), M(rot), STAR_W if kind == "glow" else VOID, glow=kind == "glow",
                 inflate=-0.22 if kind == "glow" else 0.05)
        if kind == "glow":
            glow_box(c, STAR_V)
        else:
            void_box(c, seed + 30, stars=1.5)
            for fc in c.faces:
                fc.border(GOLD_M)
                crack(fc, 0, 3, 3, 0, seed + 31, halo=False)


def chestplate():
    """Vestments of the World's End: a layered breastplate round a dying star, shattered-planet pauldrons,
    a gorget of white-gold, vambraces, and a long cape of night sky."""
    p = WorldEndPiece(SET_KEY, "chestplate", res=RES)
    body = p.part("body")
    torso = p.box("body", (-4, 12, -2), (8, 12, 4), VOID, inflate=1.0)
    void_box(torso, 21, stars=0.9)
    f = torso.front  # 32 x 48
    for x0 in (0, 29):
        f.fill(GOLD_M, x0, 0, x0 + 3, 48)
        f.vline(x0, GOLD_HI)
        f.vline(x0 + 2, GOLD_D)
    b = torso.back
    vband(b, 13, 6)
    for y in range(4, 44, 8):
        star(b, 15, y + 2)
    for fc in (torso.right, torso.left):
        fc.vline(0, GOLD_M)
        fc.vline(fc.w - 1, GOLD_M)
        for y in range(6, 44, 10):
            curl(fc, 6, y)
    round_off(body, torso, 1)

    # the breastplate: two plates meeting in a ridge down the sternum
    for half, sgn in ((0, 1), (1, -1)):
        m = Ry(10) if sgn == 1 else mirror_m(Ry(10))
        cx = -2.0 * sgn
        bp = obox(p, "body", (cx, 20.6, -3.1), (4, 7, 1), m, VOID, inflate=0.25)
        void_box(bp, 30 + half, stars=1.1, light=1.4, dark=0.8)
        fc = bp.front  # 16 x 28
        inner = 15 if sgn == 1 else 0  # the edge on the ridge
        outer = 0 if sgn == 1 else 15
        fc.hline(0, GOLD_HI)
        fc.hline(1, GOLD_M)
        fc.hline(2, GOLD_D)
        fc.vline(inner, GOLD_HI if sgn == 1 else GOLD_M)
        fc.vline(outer, GOLD_M)
        fc.hline(27, GOLD_D)
        fc.hline(26, GOLD_M)
        # filigree: a sweep from the shoulder towards the heart, curling at its end
        pts = [(2, 4), (6, 7), (9, 11), (10, 15), (9, 19), (6, 22)]
        for (ax, ay), (bx2, by) in zip(pts, pts[1:]):
            if sgn == -1:
                ax, bx2 = 15 - ax, 15 - bx2
            line(fc, ax, ay, bx2, by, GOLD_M)
        curl(fc, 6 if sgn == 1 else 9, 21, flip=sgn == -1)
        curl(fc, 2 if sgn == 1 else 13, 4, flip=sgn == 1)
        for fc2 in (bp.top, bp.right, bp.left, bp.bottom):
            fc2.fill(GOLD_M)
            fc2.hline(0, GOLD_HI)
    # lames over the belly, light leaking between them
    for i in range(3):
        y = 16.0 - i * 1.35
        lm = p.box("body", (-4 + i * 0.25, y, -3.3), (8 if i < 2 else 7, 1, 1), VOID, inflate=0.28 - i * 0.03)
        void_box(lm, 50 + i, stars=0.7)
        for fc in lm.sides:
            fc.hline(0, GOLD_HI)
            fc.hline(fc.h - 1, STAR_D)
        lm.front.hline(1, GOLD_D)
        for x in range(2, lm.front.w, 6):
            lm.front.px(x, 2, GOLD_M)
    # the dying star over the heart: a white core in a violet corona, set in a diamond of gold, rays of gold
    gc = np.array([0.0, 20.5, 0.0])
    setting = obox(p, "body", gc + (0, 0, -3.98), (4, 4, 1), Rz(45), GOLD_M, inflate=-0.35)
    gold_bar(setting)
    frame(setting.front, 1, GOLD_HI, corners=False)
    for fc in (setting.front,):
        fc.fill(GOLD_D, 3, 3, 13, 13)
    corona = obox(p, "body", gc + (0, 0, -4.18), (3, 3, 1), Rz(45), STAR_V, glow=True, inflate=-0.3)
    glow_box(corona, STAR_E)
    core = obox(p, "body", gc + (0, 0, -4.38), (2, 2, 1), None, STAR_W, glow=True, inflate=-0.38)
    glow_box(core, STAR_V)
    for k in range(4):
        a = 45 + 90 * k
        d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a)), 0])
        ray = obox(p, "body", gc + d * 3.0 + (0, 0, -3.85), (1, 3, 1), Rz(a - 90), GOLD_M, inflate=-0.32)
        gold_rod(ray)
        for fc in ray.sides:
            fc.fill(GOLD_HI, 0, 0, fc.w, 2)

    # the gorget
    g = p.box("body", (-4, 23.6, -2), (8, 1, 4), GOLD_M, inflate=1.25)
    gold_bar(g)
    for fc in g.sides:
        band(fc, 0, fc.h, motif="diamond", gem=STAR_V)
    g.front.fill(STAR_W, 15, 1, 17, 3)

    # the arms: dark sleeves under the pauldrons, vambraces of void and gold, a diamond at the elbow
    for part, x, sgn in (("rightArm", -8, 1), ("leftArm", 4, -1)):
        sl = p.box(part, (x, 12, -2), (4, 9, 4), VOID_D, inflate=0.6)
        for i, fc in enumerate(sl.sides):
            void(fc, 70 + i + (sgn > 0) * 9, base=(14, 9, 26), stars=0.5, sparkle=False)
            for xx in range(0, fc.w, 4):
                fc.vline(xx, (10, 6, 20))
        vb = p.box(part, (x, 12, -2), (4, 5, 4), VOID, inflate=0.85)
        for i, fc in enumerate(vb.sides):
            void(fc, 80 + i + (sgn > 0) * 9, stars=0.9)
            band(fc, 0, 3)
            band(fc, fc.h - 4, 4, motif="dots")
            # a lozenge of gold filigree with a star at its heart, seams of light either side
            cxx, cyy = fc.w // 2, 10
            for k in range(6):
                for px_, py_ in ((cxx - k, cyy - 6 + k), (cxx + k - 1, cyy - 6 + k), (cxx - k, cyy + 5 - k), (cxx + k - 1, cyy + 5 - k)):
                    fc.px(px_, py_, GOLD_M if k < 5 else GOLD_D)
            fc.px(cxx - 1, cyy - 6, GOLD_HI)
            fc.px(cxx, cyy - 6, GOLD_HI)
            star(fc, cxx, cyy)
            fc.vline(1, STAR_D, 4, fc.h - 4)
            fc.vline(fc.w - 2, STAR_D, 4, fc.h - 4)
        vb.top.fill(GOLD_M)
        vb.bottom.fill(VOID_D)
        el = obox(p, part, (x + 2 - 2.4 * sgn, 18.6, 0.2), (1, 2, 2), Rx(45), VOID, inflate=-0.05)
        void_box(el, 90 + sgn, stars=0.8)
        for fc in el.faces:
            fc.border(GOLD_M)
        star(el.right if sgn == 1 else el.left, 3, 3)

    pauldron(p, "rightArm", 1, 100)
    pauldron(p, "leftArm", -1, 200)

    # the cape: five pleated panels of night sky, pointed at the hem, edged in gold
    W, Hs = 44, 88  # the whole night, seen from behind: 11 units across, 22 down
    night = sky(W, Hs, 7)
    lining = sky(W, Hs, 8)
    lining[..., :3] *= 0.55
    for i, xc in enumerate((-4.0, -2.0, 0.0, 2.0, 4.0)):
        L = (19, 20, 21, 20, 19)[i]
        zc = 3.5 if i % 2 == 0 else 3.9
        flare = (-5, -2, 0, 2, 5)[i]
        m = Rz(flare) @ Rx(-9)
        top = np.array([xc, 24.4, zc])
        panel = obox(p, "body", top + m @ np.array([0, -L / 2, 0]), (3, L, 1), m, SKY, inflate=-0.3)
        u0 = int(round((5.5 - (xc + 1.5)) * 4))
        bk = panel.back
        _put(bk, night[:bk.h, u0:u0 + bk.w])
        fr = panel.front
        u1 = int(round((xc - 1.5 + 5.5) * 4))
        _put(fr, lining[:fr.h, max(0, min(W - fr.w, 44 - u1 - fr.w)):][:, :fr.w])
        for fc in (panel.right, panel.left):
            fc.fill(SKY)
            fc.vline(0 if fc is panel.right else fc.w - 1, GOLD_D)  # the gold edge of the back face, seen from the side
        panel.top.fill(GOLD_M)
        if i == 0:  # the outer edges of the cape are gilded
            bk.fill(GOLD_M, bk.w - 2, 0, bk.w, bk.h)
            bk.vline(bk.w - 1, GOLD_HI)
        if i == 4:
            bk.fill(GOLD_M, 0, 0, 2, bk.h)
            bk.vline(0, GOLD_HI)
        for fc in (bk, fr):
            hem_point(fc, 6)
        for fc in (panel.right, panel.left):
            fc.fill(TRANSPARENT, 0, fc.h - 6, fc.w, fc.h)
    # the mantle across the shoulders, with two star brooches
    mt = p.box("body", (-5, 22.9, 2.55), (10, 2, 1), GOLD_M, inflate=0.25)
    gold_bar(mt)
    band(mt.back, 0, 8, motif="wave")
    band(mt.front, 0, 8, motif="dots")
    for x in (-3.6, 3.6):
        br = obox(p, "body", (x, 23.9, 4.1), (1, 1, 1), Rz(45), STAR_W, glow=True, inflate=0.05)
        glow_box(br, STAR_V)
    return p


# ------------------------------------------------------------------ leggings
def sigil(face, cx, cy, r):
    """The sign of the set on cloth: the world-tree's trunk rising through a broken ring of light."""
    for a in range(0, 360, 6):
        if 30 <= a <= 70:
            continue  # the ring is broken
        x = int(round(cx + r * math.cos(math.radians(a))))
        y = int(round(cy - r * math.sin(math.radians(a))))
        face.px(x, y, STAR_P)
    face.vline(cx, STAR_G, cy - r - 2, cy + r + 3)
    for k, (dy, l) in enumerate(((-r + 1, 2), (-1, 3), (2, 2))):
        for i in range(1, l + 1):
            face.px(cx - i, cy + dy - i // 2, STAR_G)
            face.px(cx + i, cy + dy - (i + 1) // 2, STAR_G)
    for i in range(1, 3):  # roots
        face.px(cx - i, cy + r + 2 + i // 2, STAR_G)
        face.px(cx + i, cy + r + 2 + i // 2, STAR_G)
    face.px(cx, cy - r - 3, STAR_W)


def leggings():
    """Greaves of the World's End: a belt of white-gold round a star, a tabard of night, plated thighs and knees."""
    p = WorldEndPiece(SET_KEY, "leggings", res=RES)
    belt = p.box("body", (-4, 11, -2), (8, 2, 4), GOLD_M, inflate=1.1)
    gold_bar(belt)
    for fc in belt.sides:
        band(fc, 0, fc.h, motif="diamond", gem=STAR_V)
        fc.hline(0, GOLD_HI)
    # the buckle: a star in a diamond of gold
    bc = np.array([0.0, 12.0, -3.35])
    st = obox(p, "body", bc, (3, 3, 1), Rz(45), GOLD_M, inflate=-0.2)
    gold_bar(st)
    st.front.fill(GOLD_D, 2, 2, 10, 10)
    core = obox(p, "body", bc + (0, 0, -0.3), (2, 2, 1), Rz(45), STAR_W, glow=True, inflate=-0.35)
    glow_box(core, STAR_V)
    # the tabard of night, hanging from the belt to the knees, and a shorter one behind
    night = sky(20, 40, 21)
    t = p.box("body", (-2, 3.6, -4.55), (4, 7, 1), SKY, inflate=-0.28, rotation=(-3, 0, 0), pivot=(0, 10.6, -4.05))
    _put(t.front, night[:t.front.h, :t.front.w])
    _put(t.back, night[:t.back.h, :t.back.w] * np.array([0.6, 0.6, 0.6, 1]))
    fr = t.front  # 16 x 28
    for x in (0, 1, fr.w - 2, fr.w - 1):
        fr.vline(x, GOLD_M if x in (1, fr.w - 2) else GOLD_HI)
    fr.fill(GOLD_M, 0, 0, fr.w, 3)
    fr.hline(0, GOLD_HI)
    fr.hline(2, GOLD_D)
    sigil(fr, 8, 12, 5)
    for fc in (t.right, t.left):
        fc.fill(GOLD_D)
    hem_point(fr, 6)
    hem_point(t.back, 6)
    for fc in (t.right, t.left):
        fc.fill(TRANSPARENT, 0, fc.h - 6, fc.w, fc.h)
    tb = p.box("body", (-2.5, 4.4, 2.85), (5, 6, 1), SKY, inflate=-0.28, rotation=(4, 0, 0), pivot=(0, 10.4, 3.35))
    _put(tb.back, sky(20, 24, 22))
    _put(tb.front, sky(20, 24, 23) * np.array([0.6, 0.6, 0.6, 1]))
    tb.back.fill(GOLD_M, 0, 0, 20, 2)
    tb.back.vline(0, GOLD_HI)
    tb.back.vline(19, GOLD_M)
    star(tb.back, 10, 9, big=True)
    for fc in (tb.right, tb.left):
        fc.fill(GOLD_D)
    hem_point(tb.back, 5)
    hem_point(tb.front, 5)
    for fc in (tb.right, tb.left):
        fc.fill(TRANSPARENT, 0, fc.h - 5, fc.w, fc.h)

    for part, x, sgn in (("rightLeg", -3.9, 1), ("leftLeg", -0.1, -1)):
        M = (lambda m: m) if sgn == 1 else mirror_m
        outer = x if sgn == 1 else x + 4  # the outer side of the leg
        base = p.box(part, (x, 0, -2), (4, 12, 4), VOID_D, inflate=0.5)
        for i, fc in enumerate(base.sides):
            void(fc, 300 + i + 10 * (sgn > 0), base=(14, 9, 26), stars=0.5, sparkle=False)
            for yy in range(0, fc.h, 4):
                fc.hline(yy, (10, 6, 20))
        thigh = p.box(part, (x, 7, -2), (4, 5, 4), VOID, inflate=0.8)
        for i, fc in enumerate(thigh.sides):
            void(fc, 320 + i + 10 * (sgn > 0), stars=1.0)
            fc.hline(fc.h - 1, GOLD_D)
            fc.hline(fc.h - 2, GOLD_M)
            fc.hline(fc.h - 3, GOLD_HI)
            fc.vline(0, GOLD_M)
            fc.vline(fc.w - 1, GOLD_D)
        thigh.front.vline(7, STAR_D, 0, 17)
        thigh.front.vline(8, STAR_V, 0, 17)
        # tassets: two lames of void and gold over the front of the thigh, light between them
        for i, (y, d) in enumerate(((11.2, 0), (8.9, 0.25))):
            ts = obox(p, part, (x + 2, y, -3.05 - d), (4, 3, 1), Rx(8), VOID, inflate=0.12 - i * 0.04)
            void_box(ts, 340 + i + 10 * (sgn > 0), stars=1.0)
            fc = ts.front
            fc.hline(0, GOLD_HI)
            fc.hline(1, GOLD_M)
            fc.hline(fc.h - 1, STAR_D)
            fc.vline(0, GOLD_M)
            fc.vline(fc.w - 1, GOLD_M)
            if i == 0:
                star(fc, 8, 6)
            else:
                curl(fc, 2, 4)
                curl(fc, 13, 4, flip=True)
            for f2 in (ts.top, ts.right, ts.left, ts.bottom):
                f2.fill(GOLD_M)
                f2.hline(0, GOLD_HI)
        # the side plate over the hip
        sp = obox(p, part, (outer - 0.75 * sgn, 9.8, 0), (1, 4, 4), M(Rz(-6)), VOID, inflate=0.05)
        void_box(sp, 360 + (sgn > 0), stars=1.0)
        for fc in (sp.right, sp.left):
            fc.border(GOLD_M)
            fc.hline(0, GOLD_HI)
            star(fc, 8, 8, big=True)
        # the knee: a diamond of void rimmed in gold, a star-point at its heart, a fan of gold beside it
        kc = np.array([x + 2, 5.7, -3.2])
        kn = obox(p, part, kc, (2, 2, 1), Rz(45), VOID, inflate=0.12)
        void_box(kn, 370 + (sgn > 0), stars=0.5)
        for fc in kn.faces:
            fc.border(GOLD_M)
        kn.front.border(GOLD_HI)
        sp2 = obox(p, part, kc + (0, 0, -0.55), (1, 1, 1), Rz(45), STAR_W, glow=True, inflate=-0.22)
        glow_box(sp2, STAR_V)
        fan = obox(p, part, (outer - 0.45 * sgn, 6.6, -1.6), (1, 3, 2), M(Rx(-20)), GOLD_M, inflate=-0.2)
        gold_bar(fan)
        # star-points studding the thigh
        for (dx, y) in ((0.8, 9.9), (3.2, 9.9)):
            pt = obox(p, part, (x + dx, y, -2.95), (1, 1, 1), Rz(45), STAR_W, glow=True, inflate=-0.34)
            glow_box(pt, STAR_V)
    return p


# ------------------------------------------------------------------ boots
def boots():
    """Sabatons of the World's End: pointed sabatons with white-gold toe caps, crescent wings at the ankles,
    seams of light."""
    p = WorldEndPiece(SET_KEY, "boots", res=RES)
    for part, x, sgn in (("rightLeg", -3.9, 1), ("leftLeg", -0.1, -1)):
        M = (lambda m: m) if sgn == 1 else mirror_m
        outer = x if sgn == 1 else x + 4
        cx = x + 2
        shell = p.box(part, (x, 0, -2), (4, 6, 4), VOID, inflate=0.92)
        for i, fc in enumerate(shell.sides):
            void(fc, 400 + i + 10 * (sgn > 0), stars=1.0)
            band(fc, 0, 4, motif="dots")  # the cuff
            fc.hline(4, STAR_D)  # a seam of light under the cuff
            fc.hline(fc.h - 1, GOLD_D)
            fc.hline(fc.h - 2, GOLD_M)
            fc.hline(fc.h - 3, GOLD_HI)
        shell.front.vline(7, STAR_V, 5, 21)  # the seam down the shin
        shell.front.vline(8, STAR_D, 5, 21)
        shell.back.vline(7, STAR_D, 5, 21)
        for fc in (shell.right, shell.left):
            fc.vline(8, STAR_D, 5, 21)
        shell.top.fill(VOID_D)
        shell.bottom.fill(VOID_D)
        round_off(p.part(part), shell, 1)
        # the sabaton: lames stepping down over the foot to a point capped in white-gold
        for i, (y, z, w, tilt) in enumerate(((1.45, -3.3, 4, -14), (0.55, -4.25, 3, -10))):
            lm = obox(p, part, (cx, y, z), (w, 1, 2), Rx(tilt), VOID, inflate=0.16 - i * 0.04)
            void_box(lm, 440 + i + 10 * (sgn > 0), stars=0.8)
            for fc in lm.sides:
                fc.hline(0, GOLD_HI)
                fc.hline(1, GOLD_M)
                fc.hline(fc.h - 1, STAR_D)
            void(lm.top, 450 + i, stars=1.5, glint=False)
            lm.top.border(GOLD_M)
            lm.top.vline(lm.top.w // 2, STAR_V, 1, lm.top.h - 1)
        toe = obox(p, part, (cx, 0.05, -5.0), (2, 1, 2), Ry(45), GOLD_M, inflate=0.05)
        gold_bar(toe)
        toe.top.fill(GOLD_W)
        toe.top.border(GOLD_HI)
        toe.top.fill(GOLD_HI, 1, 1, 3, 3)
        tip = obox(p, part, (cx, 0.75, -5.2), (1, 1, 1), Ry(45) @ Rx(35), STAR_W, glow=True, inflate=-0.3)
        glow_box(tip, STAR_V)
        # the sole
        so = p.box(part, (x, -0.85, -2.5), (4, 1, 5), VOID_D, inflate=-0.05)
        for fc in so.faces:
            fc.fill(VOID_D)
            fc.hline(0, GOLD_D)
        # wings at the ankle: three feathers of white-gold fanning back and up from a star
        wc = np.array([outer - 1.0 * sgn, 3.6, 0.4])
        for k, (pitch, L) in enumerate(((8, 4), (33, 5), (58, 4))):
            a = math.radians(pitch)
            dirv = np.array([0.0, math.sin(a), math.cos(a)])
            m = axes(dirv, np.array([0, math.cos(a), -math.sin(a)]))  # x along the feather, y across it, thin in X
            fe = obox(p, part, wc + dirv * (L / 2 + 0.2) + np.array([-0.1 * sgn * k, 0, 0]), (L, 2, 1), m, GOLD_M, inflate=-0.3)
            for fc in fe.faces:
                fc.fill(GOLD_M)
            for fc in (fe.front, fe.back):  # the flat sides of the feather
                w, h = fc.w, fc.h
                fc.hline(0, GOLD_HI)
                fc.hline(1, GOLD_W)
                fc.hline(h - 1, GOLD_D)
                fc.hline(h // 2, GOLD_D, 0, w - 2)  # the quill
                for xx in range(2, w - 2, 3):
                    fc.px(xx, h - 2, GOLD_X)
                # a tapering tip
                for yy in range(h):
                    cut = int(abs(yy - (h - 1) / 2) * 0.9)
                    for xx in range(w - cut, w):
                        fc.px(xx, yy, None)
                fc.fill(GOLD_HI, w - 3, h // 2 - 1, w - 1, h // 2 + 1)
            fe.top.fill(GOLD_HI)
            fe.bottom.fill(GOLD_D)
        hub = obox(p, part, wc + (-0.25 * sgn, 0, 0), (1, 1, 1), Rx(45), STAR_W, glow=True, inflate=0.0)
        glow_box(hub, STAR_V)
        # the crescent spur at the heel
        sc = np.array([cx, 1.6, 3.1])
        for k in range(5):
            phi = -70 + 35 * k
            a = math.radians(phi)
            d = np.array([0, math.sin(a), math.cos(a)])
            tang = np.array([0, math.cos(a), -math.sin(a)])
            m = axes(tang, d)
            mid = 1 - abs(k - 2) / 2
            seg = obox(p, part, sc + d * 1.3 + np.array([0, 0, 0.3]), (1, 1, 1), m, GOLD_M, inflate=-0.28 + 0.18 * mid)
            gold_bar(seg)
        sp = obox(p, part, sc + np.array([0, 0, 1.9]), (1, 1, 1), Rx(45) @ Rz(45), STAR_W, glow=True, inflate=-0.2)
        glow_box(sp, STAR_V)
    return p


# ------------------------------------------------------------------ icons
ICON_PAL = {"K": "#07040e", "k": "#1d1433", "l": "#3a2a66", "p": "#5a3d9a", "s": "#fbf9ff", "v": "#b98cff",
            "G": "#e8c878", "g": "#a8843a", "h": "#fff3cf"}


def _icon(rows):
    from icons import sprite16
    return sprite16(rows, ICON_PAL, outline=False)


def icon_helmet():
    return _icon([
        "..s..........v..",
        ".......hh.......",
        "...h...GG...h...",
        "...G..hGGh..G...",
        "..hG..GGGG..Gh..",
        ".KhGGgGGGGgGGgK.",
        ".KgvGgKsKgGvgKK.",
        ".KkllllGGllllkK.",
        ".KklvvvGGvvvkkK.",
        ".KkssssGGsssskK.",
        ".KkkpkkGGkkpkkK.",
        ".KgkkkkggkkkkgK.",
        ".KkgkkkvvkkkgkK.",
        "..KkggggggggkK..",
        "...KKKKKKKKKK...",
        "................",
    ])


def icon_chestplate():
    return _icon([
        "................",
        "..hG........Gh..",
        ".hKKKKK..KKKKKh.",
        ".GKllkKGGKkllKG.",
        ".GKlkkkGGkkkkKG.",
        ".gKkkkGvvGkkkKg.",
        "..KkkGvssvGkkK..",
        "...KkkGvvGkkK...",
        "...KkpkGGkkkK...",
        "...KhhhhhhhhK...",
        "...KvvvvvvvvK...",
        "...KhGGGGGGhK...",
        "...KksklkkskK...",
        "...KGGGGGGGGK...",
        "....KKKKKKKK....",
        "................",
    ])


def icon_leggings():
    return _icon([
        "................",
        "...KKKKKKKKKK...",
        "...KhGGvvGGhK...",
        "...KgGGvvGGgK...",
        "...KlkKssKklK...",
        "...KkkKvvKkkK...",
        "...KksKkkKskK...",
        "...KlkKKKKklK...",
        "...KGGK..KGGK...",
        "...KvsK..KsvK...",
        "...KGGK..KGGK...",
        "...KkkK..KkkK...",
        "...KlkK..KlkK...",
        "...KksK..KskK...",
        "...KKKK..KKKK...",
        "................",
    ])


def icon_boots():
    return _icon([
        "................",
        "................",
        "h..............h",
        "Gh.KKKK..KKKK.hG",
        ".GhKhGK..KGhKhG.",
        "..GKvvK..KvvKG..",
        "...KkkK..KkkK...",
        "...KlkK..KklK...",
        "...KksK..KskK...",
        "..KKkkK..KkkKK..",
        ".KvkkkK..KkkkvK.",
        "KGGkkkK..KkkkGGK",
        "KKKKKKK..KKKKKKK",
        "................",
        "................",
        "................",
    ])


ICONS = {
    "world_end_helmet": icon_helmet,
    "world_end_chestplate": icon_chestplate,
    "world_end_leggings": icon_leggings,
    "world_end_boots": icon_boots,
}


# ------------------------------------------------------------------ build
def build():
    return {"helmet": helmet(), "chestplate": chestplate(), "leggings": leggings(), "boots": boots()}
