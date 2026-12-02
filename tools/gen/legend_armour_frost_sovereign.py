"""Frost Sovereign's Plate: a god-tier armour set worn as 3D models, painted at 4 texels per unit.

The armour of a sovereign of eternal winter: an insect-knight's carapace grown from a glacier. Pale glacial-blue
plate and white crystal, trimmed in silver filigree that spreads like frost on a window, with an icy cyan light
burning in the visor, the heart and the seams. The four pieces are built on the player's skeleton the way
tools/gen/armour3d.py builds the older sets (parts hang from bones named after the player's, the wearer faces -Z).

    helmet      Crown of the Frost Sovereign        a sleek visored helm of ice-plate, a cyan visor, mandibles at
                                                    the jaw, a crown of jagged crystals rising like a frozen
                                                    fountain, two swept-back crystal horns
    chestplate  Breastplate of the Frost Sovereign  layered crystal plates round a glowing frost-heart in a
                                                    snowflake of silver, huge asymmetric crystal pauldrons, a
                                                    segmented abdomen, vambraces with crystal spikes, a short
                                                    cape of frozen mist fringed with icicles
    leggings    Greaves of the Frost Sovereign      a silver girdle, faulds of silver and ice hung with icicles,
                                                    plated thighs, crystal knee spikes
    boots       Sabatons of the Frost Sovereign     crystal toe spikes, ice-shard heels, crystal fins at the
                                                    ankles, glowing frost seams

Exports SET_KEY, build(), ICONS and PALETTE (see the bottom of the file).

The cyan light is painted in a handful of reserved colours; the pieces' texture() marks every texel of those
colours as glowing (as armour3d marks whole glowing boxes), so a visor slit or a frost seam painted on an ordinary
plate shines at night.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

from modelkit import TRANSPARENT, mix, rgba, round_off, shade  # noqa: E402
from armour3d import Piece, rot_matrix  # noqa: E402
from weapons3d import GLOW_ALPHA  # noqa: E402
import icons  # noqa: E402

SET_KEY = "frost_sovereign"
RES = 4

# ------------------------------------------------------------------ colours
ICE_HI = (234, 247, 255)  # the ice-plate: glacial blue
ICE_L = (168, 212, 245)
ICE = (104, 164, 222)
ICE_M = (74, 128, 196)
ICE_D = (46, 86, 160)
ICE_DD = (26, 48, 104)
ABYSS = (11, 19, 48)  # the deep joints between the carapace plates
CRY_HI = (247, 253, 255)  # crystal: whiter and clearer than the plate
CRY_L = (206, 238, 255)
CRY = (152, 214, 247)
CRY_D = (98, 164, 228)
CRY_DD = (58, 108, 192)
SIL_HI = (250, 252, 255)  # silver filigree
SIL_L = (214, 223, 236)
SIL = (172, 185, 205)
SIL_D = (120, 133, 158)
SIL_DD = (70, 80, 106)
MIST_L = (226, 242, 252)  # the cape of frozen mist
MIST = (168, 208, 241)
MIST_D = (120, 168, 222)
MIST_DD = (74, 118, 190)

# reserved colours: texels painted in these glow (see FrostPiece.texture)
GL_W = (236, 255, 255)
GL_L = (158, 248, 255)
GL_C = (72, 228, 255)
GL_D = (30, 180, 238)
GL_E = (22, 126, 206)
GLOWSET = {GL_W, GL_L, GL_C, GL_D, GL_E}
GRAMP = [GL_E, GL_D, GL_C, GL_L, GL_W]  # deep cyan to white

PALETTE = dict(plate="#80bae6", light="#d2ecfb", dark="#2a4c8c", glow="#48e4ff")


class FrostPiece(Piece):
    """A Piece whose cyan light glows: texels painted in a reserved glow colour are written with the glow alpha."""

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


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def along(d, twist=45.0):
    """A frame whose y axis runs along d (its x axis level), turned about d by `twist` degrees."""
    d = unit(d)
    x = np.cross(d, (0.0, 1.0, 0.0))
    if np.linalg.norm(x) < 1e-6:
        x = np.array([1.0, 0.0, 0.0])
    return axes(x, d) @ Ry(twist)


def point_to(a, b):
    """The rotation turning the direction a onto the direction b (about the axis square to both)."""
    a, b = unit(a), unit(b)
    v = np.cross(a, b)
    c = float(a @ b)
    if np.linalg.norm(v) < 1e-9:
        return np.eye(3)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k * (1 / (1 + c))


def tp(point, rotation, pivot):
    """Where a point lands when turned as a cube with that rotation and pivot is turned."""
    pv = np.array(pivot, float)
    return rot_matrix(*rotation) @ (np.array(point, float) - pv) + pv


def side_dir(v, s):
    """A direction written for the wearer's right side (outward is -X), mirrored to the left when s is -1."""
    return np.array([v[0] * s, v[1], v[2]], float)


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


def _safe(arr):
    """Nudges any texel that happens to land on a reserved glow colour, so only painted light glows."""
    keys = {(r, g, b) for r, g, b in GLOWSET}
    q = np.clip(arr[..., :3], 0, 255).astype(np.uint8)
    for (r, g, b) in keys:
        hit = (q[..., 0] == r) & (q[..., 1] == g) & (q[..., 2] == b)
        arr[..., 0][hit] = np.clip(arr[..., 0][hit] - 1, 0, 255)
    return arr


def line(face, x0, y0, x1, y1, c):
    """A pixel line (Bresenham)."""
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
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


def enamel(face, seed, base=ICE, region=None, light=1.16, dark=0.8, sheen=True, cracks=2, cloud=0.6):
    """Glossy ice-plate: lit from above, clouded with frost deep in the ice, a diagonal sheen like an insect's
    shell, and a few fine fractures caught in it."""
    x0, y0, x1, y1 = region or (0, 0, face.w, face.h)
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return face
    full = _arr(face)
    old_a = full[y0:y1, x0:x1, 3].copy()
    ramp = np.linspace(light, dark, h, dtype=np.float32)[:, None, None]
    col = np.ones((h, w, 3), np.float32) * np.array(base, np.float32) * ramp
    n = _smooth(w, h, 7, seed)
    col *= (0.93 + 0.14 * n)[..., None]
    col += (np.clip(n - 0.62, 0, 1) * 1.6 * cloud)[..., None] * (np.array(ICE_L, np.float32) - col)
    if sheen and w >= 4 and h >= 4:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        u = (xx + 0.55 * yy) / (w + 0.55 * h)
        band1 = np.clip(1 - np.abs(u - 0.3) / 0.06, 0, 1)
        band2 = np.clip(1 - np.abs(u - 0.4) / 0.025, 0, 1) * 0.6
        col += ((band1 * 0.42 + band2 * 0.35) * np.linspace(1.0, 0.35, h)[:, None])[..., None] * (np.array(ICE_HI, np.float32) - col)
    col += np.random.default_rng(seed + 3).uniform(-3, 3, (h, w, 1)).astype(np.float32)
    full[y0:y1, x0:x1, :3] = col
    full[y0:y1, x0:x1, 3] = np.where(old_a > 0, old_a, 255)
    _put(face, _safe(full))
    rng = random.Random(seed)
    for _ in range(cracks if w >= 8 and h >= 8 else 0):
        ax, ay = x0 + rng.randrange(w), y0 + rng.randrange(h)
        for k in range(rng.randint(2, 4)):
            bx = max(x0, min(x1 - 1, ax + rng.randint(-4, 4)))
            by = max(y0, min(y1 - 1, ay + rng.randint(1, 4)))
            line(face, ax, ay, bx, by, mix(base, ICE_HI, 0.45))
            face.px(bx + 1, by, shade(base, 0.78))
            ax, ay = bx, by
    return face


def facets(face, seed, base=CRY, region=None, cell=7.0, light=1.12, dark=0.86, ridges=True):
    """Cut crystal: a few straight cuts across the face split it into broad facets, each catching the light at
    its own angle, the ridges between them lit on one side and shadowed on the other. `cell` sets how many
    cuts (one for every `cell` texels across)."""
    x0, y0, x1, y1 = region or (0, 0, face.w, face.h)
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return face
    rng = np.random.default_rng(seed)
    n = int(max(2, min(6, round((w + h) / (2.2 * cell)))))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) + 0.5
    sid = np.zeros((h, w), np.int32)
    near = np.full((h, w), 99.0, np.float32)
    nsign = np.zeros((h, w), bool)

    def edge_point(k):
        t = rng.uniform(0.1, 0.9)
        return [(t * w, 0), (w, t * h), (t * w, h), (0, t * h)][k]
    for i in range(n):
        k1 = int(rng.integers(0, 4))
        k2 = (k1 + int(rng.integers(1, 4))) % 4
        (ax, ay), (bx, by) = edge_point(k1), edge_point(k2)
        nx, ny = -(by - ay), (bx - ax)
        ln = math.hypot(nx, ny) or 1.0
        dist = ((xx - ax) * nx + (yy - ay) * ny) / ln
        sid += (dist > 0).astype(np.int32) << i
        closer = np.abs(dist) < near
        near = np.where(closer, np.abs(dist), near)
        nsign = np.where(closer, dist > 0, nsign)
    lit = rng.uniform(0.86, 1.16, 1 << n).astype(np.float32)
    ramp = np.linspace(light, dark, h, dtype=np.float32)[:, None]
    f = lit[sid] * ramp * (1 + 0.04 * (1 - (xx + yy) / (w + h)))
    col = np.array(base, np.float32)[None, None, :] * f[..., None]
    if ridges:
        ridge = near < 0.75
        col = np.where((ridge & nsign)[..., None], col + (np.array(CRY_HI, np.float32) - col) * 0.42, col)
        col = np.where((ridge & ~nsign)[..., None], col * 0.84, col)
    col += np.random.default_rng(seed + 5).uniform(-2, 2, (h, w, 1)).astype(np.float32)
    full = _arr(face)
    old_a = full[y0:y1, x0:x1, 3].copy()
    full[y0:y1, x0:x1, :3] = col
    full[y0:y1, x0:x1, 3] = np.where(old_a > 0, old_a, 255)
    _put(face, _safe(full))
    return face


def fern(face, x, y, ang, length, col=SIL_L, depth=2, spread=55, step=3, dark=SIL_D):
    """A frost fern: a line with side shoots every few texels, each a smaller fern, as frost grows on glass.
    `ang` in degrees on the face (0 to the right, 90 down)."""
    if length < 1.5:
        return
    a = math.radians(ang)
    dx, dy = math.cos(a), math.sin(a)
    n = int(round(length))
    for i in range(n + 1):
        px, py = x + dx * i, y + dy * i
        face.px(int(round(px)), int(round(py)), col if i < n - 1 or depth == 0 else mix(col, SIL_HI, 0.5))
        if dark is not None and depth >= 2:
            face.px(int(round(px)) + 1, int(round(py)) + 1, dark)
    if depth <= 0:
        return
    for i in range(step - 1, n, step):
        t = i / max(1, n)
        sub = length * 0.32 * (1 - t) + 0.6
        for sgn in (1, -1):
            fern(face, x + dx * i, y + dy * i, ang + sgn * spread, sub, col, depth - 1, spread, max(2, step - 1), None)


def snowflake(face, cx, cy, r, col=SIL_L, tip=SIL_HI, core=None):
    """A six-armed snowflake with a pair of barbs on every arm."""
    for k in range(6):
        a = math.radians(60 * k + 90)
        ex, ey = cx + math.cos(a) * r, cy + math.sin(a) * r
        line(face, cx, cy, ex, ey, col)
        face.px(int(round(ex)), int(round(ey)), tip)
        if r >= 4:
            bx, by = cx + math.cos(a) * r * 0.55, cy + math.sin(a) * r * 0.55
            for sgn in (1, -1):
                b = a + sgn * math.radians(50)
                line(face, bx, by, bx + math.cos(b) * r * 0.35, by + math.sin(b) * r * 0.35, col)
    if core:
        face.px(int(round(cx)), int(round(cy)), core)


def silver_band(face, y0, h, motif="frost", x0=0, x1=None):
    """A band of silver: lit top edge, shadowed bottom edge, and a motif engraved along it."""
    x1 = face.w if x1 is None else x1
    face.fill(SIL, x0, y0, x1, y0 + h)
    face.fill(SIL_HI, x0, y0, x1, y0 + 1)
    if h >= 3:
        face.fill(SIL_L, x0, y0 + 1, x1, y0 + 2)
    face.fill(SIL_DD, x0, y0 + h - 1, x1, y0 + h)
    if h >= 4:
        mid = y0 + h // 2
        if motif == "frost":  # little crystals of frost: diamonds with a bright heart
            for x in range(x0 + 2, x1 - 1, 5):
                face.px(x, mid, SIL_HI)
                for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    face.px(x + ddx, mid + ddy, SIL_D)
        elif motif == "zig":
            for x in range(x0, x1):
                face.px(x, mid - 1 + (x // 2) % 2, SIL_D)
        elif motif == "glow":  # a groove of cyan light along it
            face.fill(GL_D, x0, mid, x1, mid + 1)
            face.fill(GL_C, x0 + 1, mid, x1 - 1, mid + 1)
    return face


def silver_frame(face, w=1, sides="tblr"):
    W, H = face.w, face.h
    for i in range(w):
        if "t" in sides:
            face.fill(SIL_HI if i == 0 else SIL_L, 0, i, W, i + 1)
        if "l" in sides:
            face.fill(SIL_L if i == 0 else SIL, i, 0, i + 1, H)
        if "b" in sides:
            face.fill(SIL_DD if i == 0 else SIL_D, 0, H - 1 - i, W, H - i)
        if "r" in sides:
            face.fill(SIL_D if i == 0 else SIL, W - 1 - i, 0, W - i, H)
    return face


def silver_box(c):
    """A silver part: lit along the top and left, shadowed below."""
    for f in c.faces:
        f.fill(SIL)
        if f.h >= 2:
            f.vshade(1.12, 0.82)
        f.hline(0, SIL_HI)
        if f.w >= 3:
            f.vline(0, SIL_L)
            f.vline(f.w - 1, SIL_D)
        if f.h >= 3:
            f.hline(f.h - 1, SIL_DD)
    c.top.fill(SIL_L)
    c.top.border(SIL_HI)
    c.bottom.fill(SIL_D)
    return c


def glow_fill(face, mode="c", lo=0):
    """A face of light: a ramp from deep cyan at its edge to white along its middle."""
    w, h = face.w, face.h
    for yy in range(h):
        for xx in range(w):
            if mode == "v":
                t = 1 - abs((yy + 0.5) / h * 2 - 1)
            elif mode == "h":
                t = 1 - abs((xx + 0.5) / w * 2 - 1)
            else:
                t = 1 - max(abs((xx + 0.5) / w * 2 - 1), abs((yy + 0.5) / h * 2 - 1))
            i = max(lo, min(len(GRAMP) - 1, int(t * len(GRAMP) * 1.1)))
            face.px(xx, yy, GRAMP[i])
    return face


def glow_box(c, mode="c", lo=0):
    for f in c.faces:
        glow_fill(f, mode, lo)
    return c


def glow_crack(face, x0, y0, x1, y1, seed, halo=True):
    """A jagged seam of frost-light: a bright core with deep cyan beside it."""
    rng = random.Random(seed)
    pts = [(x0, y0)]
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 3))
    for i in range(1, n):
        t = i / n
        pts.append((int(round(x0 + (x1 - x0) * t + rng.randint(-1, 1))), int(round(y0 + (y1 - y0) * t + rng.randint(-1, 1)))))
    pts.append((x1, y1))
    if halo:
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            line(face, ax + 1, ay, bx + 1, by, GL_E)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        line(face, ax, ay, bx, by, GL_C)
    face.px(x0, y0, GL_L)
    face.px(x1, y1, GL_L)


def clear(face):
    face.fill(TRANSPARENT)
    return face


def ramp3(a, b, c, t):
    t = max(0.0, min(1.0, t))
    return mix(a, b, t * 2) if t < 0.5 else mix(b, c, (t - 0.5) * 2)


def paint_crystal(c, t0=0.0, t1=1.0, root=CRY_DD, mid=CRY, tip=CRY_HI, core=False, seed=0):
    """A crystal box whose length runs along its y axis: deep at the root, clear white at the point. Each side
    takes its own light so the facets read, the lit faces carry a white edge, and with `core` a vein of cyan
    light runs up its heart."""
    for f, L in zip(c.sides, (0.8, 1.08, 0.95, 0.72)):
        W, H = f.w, f.h
        for y in range(H):
            t = t1 - (t1 - t0) * (y + 0.5) / H
            base = ramp3(root, mid, tip, t)
            for x in range(W):
                u = (x + 0.5) / W
                col = shade(base, L * (1.08 - 0.16 * u))
                if W >= 3 and x == 0 and L > 0.9:
                    col = mix(col, CRY_HI, 0.5)
                f.px(x, y, col)
        if core and W >= 3 and f in (c.front, c.back):
            for y in range(H):
                t = t1 - (t1 - t0) * (y + 0.5) / H
                if t < 0.8:
                    f.px(W // 2, y, GL_C if t > 0.3 else GL_D)
    c.top.fill(shade(ramp3(root, mid, tip, t1), 0.97))
    c.bottom.fill(shade(ramp3(root, mid, tip, t0), 0.8))
    return c


# ------------------------------------------------------------------ crystals
def paint_point(c, t0, root=CRY_DD, mid=CRY, tip=CRY_HI):
    """The point of a crystal: each side face cut to a triangle rising to the middle of its top edge."""
    for f, L in zip(c.sides, (0.84, 1.08, 0.96, 0.76)):
        W, H = f.w, f.h
        for y in range(H):
            t = t0 + (1 - t0) * (1 - (y + 0.5) / H)
            half = (W / 2) * ((y + 1) / H) + 0.15
            col = ramp3(root, mid, tip, t)
            for x in range(W):
                dx = x + 0.5 - W / 2
                if abs(dx) > half:
                    f.px(x, y, TRANSPARENT)
                else:
                    cc = shade(col, L * (1.06 if dx < 0 else 0.9))
                    if abs(dx) > half - 1 and dx < 0:
                        cc = mix(cc, CRY_HI, 0.55)
                    f.px(x, y, cc)
    clear(c.top)
    c.bottom.fill(shade(ramp3(root, mid, tip, t0), 0.8))
    return c


def crystal(p, part, base, d, length, width=1, twist=45.0, core=None, root=CRY_DD, mid=CRY, tip=CRY_HI, seed=0, sink=0.3):
    """A crystal growing from `base` along d: a prism turned 45 degrees about d so it shows a facet edge, and a
    point whose faces are cut to triangles. Returns the point where it ends."""
    d = unit(d)
    m = along(d, twist)
    pos = np.asarray(base, float) - d * sink
    total = length + sink
    lt = 1 if width == 1 else 2
    ls = max(1, int(round(total - lt)))
    si = -0.06 if width > 1 else -0.08
    if core is None:
        core = width >= 2
    e = ls + 2 * si
    c = obox(p, part, pos + d * (e / 2), (width, ls, width), m, CRY, inflate=si)
    paint_crystal(c, 0.0, e / (e + lt), root, mid, tip, core, seed)
    pos = pos + d * (e - 0.05)
    ti = -0.1 if width > 1 else -0.08
    et = lt + 2 * ti
    c = obox(p, part, pos + d * (et / 2), (width, lt, width), m, CRY, inflate=ti)
    paint_point(c, e / (e + lt), root, mid, tip)
    return pos + d * et


def chain(p, part, start, segs, root=CRY_DD, mid=CRY, tip=CRY_HI, core=False, seed=0, point=True, twist=45.0):
    """A horn or blade of boxes laid end to end. segs = [(length, direction, thick, inflate)]; coloured from root
    to tip along the whole chain, ending in a slender point."""
    pos = np.asarray(start, float)
    eff = [L + 2 * infl for L, _d, _t, infl in segs]
    total = sum(eff) + (1.7 if point else 0)
    done = 0.0
    last = None
    for i, ((length, d, thick, infl), e) in enumerate(zip(segs, eff)):
        d = unit(d)
        c = obox(p, part, pos + d * (e / 2), (thick, length, thick), along(d, twist), CRY, inflate=infl)
        paint_crystal(c, done / total, (done + e) / total, root, mid, tip, core and thick + 2 * infl > 1.2, seed + i)
        done += e
        pos = pos + d * (e - 0.35 * min(1.0, thick + 2 * infl))
        last = d
    if point:
        c = obox(p, part, pos + last * 0.85, (1, 2, 1), along(last, twist), CRY, inflate=-0.12)
        paint_point(c, done / total, root, mid, tip)
        pos = pos + last * 1.7
    return pos


def icicle(p, part, top, length, m=None, width=1, inflate=-0.12):
    """An icicle hanging from `top`: its sides painted as a downward point, white at the root fading to blue."""
    c = obox(p, part, np.asarray(top, float) - (m if m is not None else np.eye(3)) @ np.array([0, length / 2, 0]),
             (width, length, width), m, ICE_L, inflate=inflate)
    for f, L in zip(c.sides, (0.88, 1.06, 0.96, 0.8)):
        W, H = f.w, f.h
        for y in range(H):
            t = (y + 0.5) / H
            half = (W / 2) * (1 - t) ** 0.8 + 0.35
            col = shade(mix(CRY_HI, CRY_D, t * 0.9), L)
            for x in range(W):
                if abs(x + 0.5 - W / 2) <= half:
                    f.px(x, y, mix(col, CRY_HI, 0.5) if x == 0 else col)
                else:
                    f.px(x, y, TRANSPARENT)
    c.top.fill(CRY_L)
    clear(c.bottom)
    return c


def jagged_top(face, period=5, depth=4, seed=0, edge=CRY_HI):
    """Cuts the top rows of a face into jagged points of ice."""
    rng = random.Random(seed)
    W = face.w
    x = 0
    while x < W:
        per = period + rng.randint(-1, 2)
        dep = depth + rng.randint(-1, 1)
        for k in range(per):
            if x + k >= W:
                break
            t = abs((k + 0.5) / per * 2 - 1)
            cut = int(round(dep * t))
            for yy in range(cut):
                face.px(x + k, yy, TRANSPARENT)
            face.px(x + k, cut, edge)
        x += per


def icicle_hem(face, seed, depth=8, rim=CRY_HI, body=None):
    """Cuts the bottom of a face into a fringe of icicles of differing lengths, white at their roots."""
    rng = random.Random(seed)
    W, H = face.w, face.h
    x = 0
    while x < W:
        per = rng.randint(3, 5)
        dep = rng.randint(depth // 3, depth)
        for k in range(per):
            if x + k >= W:
                break
            t = abs((k + 0.5) / per * 2 - 1)  # 0 at the icicle's middle
            keep = int(round(dep * (1 - t)))  # how far below the hem line this column reaches
            line_y = H - depth
            for yy in range(line_y, H):
                if yy - line_y >= keep:
                    face.px(x + k, yy, TRANSPARENT)
                else:
                    tt = (yy - line_y) / max(1, dep)
                    face.px(x + k, yy, mix(CRY_HI, CRY_D, tt * 0.8) if t < 0.5 else mix(CRY_L, CRY_DD, tt * 0.8))
            if keep > 0:
                face.px(x + k, line_y, rim)
        x += per


def segments(face, rows, col=ABYSS, lit=ICE_L):
    """Carapace joints: a dark groove across the face with a lit lip under it."""
    for y in rows:
        face.hline(y, col)
        face.hline(y + 1, mix(lit, face.get(0, min(face.h - 1, y + 2))[:3] + (255,), 0.3))


# ================================================================== helmet
def helmet():
    p = FrostPiece(SET_KEY, "helmet", res=RES)
    H = "head"
    head = p.part(H)

    shell = p.box(H, (-4, 24, -4), (8, 8, 8), ICE, inflate=1.0)
    for i, f in enumerate(shell.faces):
        enamel(f, 10 + i)
    # the sides and back: carapace plates, a silver rim at the jaw, frost growing back from the visor
    for f, s in ((shell.right, 1), (shell.left, -1)):
        segments(f, (9,))
        silver_band(f, 28, 4, motif="frost")
        vx = 31 if s > 0 else 0  # the edge at the front
        fern(f, vx - 3 * s, 16, 172 if s > 0 else 8, 22, ICE_L, depth=2, dark=None)
        for x in range(32):
            if (x < 26 if s > 0 else x > 5):
                continue
            f.px(x, 14, GL_D)  # the visor wraps a little round the side
        f.fill(ABYSS, 4 if s > 0 else 25, 21, 7 if s > 0 else 28, 26)  # a vent over the ear
        for yy in range(21, 26, 2):
            f.hline(yy, ICE_D, 4 if s > 0 else 25, 7 if s > 0 else 28)
    b = shell.back
    segments(b, (9, 18))
    silver_band(b, 28, 4, motif="frost")
    b.fill(SIL, 15, 0, 17, 28)
    b.vline(15, SIL_HI, 0, 28)
    b.vline(16, SIL_D, 0, 28)
    for y0 in (2, 20):
        fern(b, 14, y0, 150, 12, ICE_L, depth=2, dark=None)
        fern(b, 17, y0, 30, 12, ICE_L, depth=2, dark=None)
    t = shell.top
    enamel(t, 17, light=1.2, dark=1.0)
    t.fill(SIL, 15, 0, 17, 32)
    t.vline(15, SIL_HI)
    t.vline(16, SIL_D)
    shell.bottom.fill(ABYSS)
    # the face
    f = shell.front
    for x in range(32):
        f.px(x, 9, SIL_D)
        f.px(x, 8, SIL_L)
    f.fill(ABYSS, 2, 11, 30, 18)  # the visor's recess
    for x in range(2, 30):
        d = abs(x - 15.5)
        if d < 2.5:
            continue
        yc = 14 - int((d - 2.5) * 0.22)  # rising outward: a stern, insect-like glare
        f.px(x, yc - 1, GL_E)
        f.px(x, yc, GL_W if d < 11 else GL_L)
        f.px(x, yc + 1, GL_C if d < 11 else GL_D)
        f.px(x, yc + 2, GL_E)
    f.fill(ICE_D, 2, 17, 30, 18)
    # the nasal: a silver blade from the brow to the mouthguard
    f.fill(SIL, 14, 6, 18, 24)
    f.vline(14, SIL_HI, 6, 24)
    f.vline(17, SIL_D, 6, 24)
    f.fill(SIL_HI, 15, 7, 17, 8)
    for yy in range(20, 24):
        f.px(15, yy, SIL_DD)
        f.px(16, yy, SIL_DD) if yy > 21 else None
    # the mouthguard: an insect's mouthparts, grilles to the sides and a shield in the middle
    enamel(f, 31, base=ICE_M, region=(2, 18, 30, 29), sheen=False, cracks=0)
    for x in (4, 7, 10, 21, 24, 27):
        f.fill(ABYSS, x, 20, x + 1, 27)
        f.px(x + 1, 20, ICE_L)
    for x in range(12, 20):
        dd = abs(x - 15.5)
        f.fill(SIL, x, 24, x + 1, 29 - int(dd * 0.6))
        f.px(x, 29 - int(dd * 0.6) - 1, SIL_DD)
    f.hline(24, SIL_HI, 12, 20)
    silver_band(f, 29, 3, motif="zig")
    fern(f, 1, 3, 0, 9, SIL_L, depth=1)
    fern(f, 30, 3, 180, 9, SIL_L, depth=1)
    round_off(head, shell, 1, ends="top")

    # the visor's hood: a brow of ice over the glare, coming to a point over the nasal
    for s in (1, -1):
        m = Rz(-9 * s) @ Rx(12)
        brow = obox(p, H, (-2.4 * s, 29.6, -5.45), (5, 1, 1), m, ICE, inflate=0.02)
        for fc in brow.faces:
            enamel(fc, 40 + s, light=1.2, dark=0.9, sheen=False, cracks=0)
        brow.front.hline(0, SIL_HI)
        brow.front.hline(brow.front.h - 1, SIL_D)
        brow.top.fill(SIL_L)
        brow.bottom.fill(ICE_DD)
    # the brow gem: a diamond of frost-light in a silver star
    star = obox(p, H, (0, 30.7, -5.9), (2, 2, 1), Rz(45), SIL, inflate=-0.12)
    silver_box(star)
    gem = obox(p, H, (0, 30.7, -6.25), (1, 1, 1), Rz(45), GL_C, glow=True, inflate=0.02)
    glow_box(gem)
    for ang in (0, 180):
        ray = obox(p, H, np.array([0, 30.7, -5.95]) + Rz(ang) @ np.array([0, 1.6, 0]), (1, 2, 1), Rz(ang), SIL, inflate=-0.3)
        silver_box(ray)

    # cheek guards: segmented plates sweeping forward past the jaw
    for s in (1, -1):
        m = Ry(14 * s)
        cg = obox(p, H, (-5.4 * s, 25.9, -2.4), (1, 5, 5), m, ICE_M, inflate=-0.18)
        for fc in cg.faces:
            enamel(fc, 50 + s, base=ICE_M, sheen=False, cracks=0)
        for fc in (cg.right, cg.left):
            segments(fc, (6, 13))
            fc.vline(fc.w - 1 if fc is cg.right else 0, SIL_L)
            fc.hline(fc.h - 1, SIL_D)
            glow_crack(fc, 4 if fc is cg.right else 15, 17, 15 if fc is cg.right else 4, 15, 52 + s, halo=False)
        cg.front.fill(SIL_D)
        cg.front.vline(0, SIL_L)
        cg.top.fill(ICE_L)
        # a mandible: a fang of crystal curving in from the foot of the cheek guard
        crystal(p, H, (-4.9 * s, 23.6, -4.5), side_dir((0.45, -0.35, -0.82), s), 2, 1, seed=60 + s, sink=0.2)

    # the swept-back crystal horns, from the temples, with a shard growing from each
    for s in (1, -1):
        st = np.array([-4.7 * s, 29.6, -1.4])
        crystal(p, H, st, side_dir((-0.42, 0.36, 0.83), s), 9, 2, twist=0, core=True, root=ICE_D, seed=70 + s)
        crystal(p, H, st + side_dir((0.1, 1.3, 0.4), s), side_dir((-0.3, 0.6, 0.74), s), 5, 1, twist=0, root=ICE_D, seed=74 + s)

    # the crown: crystals of ice rising from the crown of the head like a frozen fountain
    mound = p.box(H, (-3, 32.75, -3), (6, 1, 6), ICE_L, inflate=-0.2)
    for fc in mound.faces:
        facets(fc, 80, base=CRY, cell=6)
    mound.top.border(SIL_L)
    top = np.array([0.0, 32.8, 0.4])
    crystal(p, H, top, (0, 1, 0.06), 8, 2, twist=45, core=True, seed=81)  # the spout
    for k in range(4):  # the first ring: tall, leaning out a little
        a = math.radians(90 * k + 45)
        out = np.array([math.sin(a), 0, -math.cos(a)])
        lean = 22 if math.cos(a) < 0 else 30
        d = np.array([0, math.cos(math.radians(lean)), 0]) + out * math.sin(math.radians(lean))
        crystal(p, H, top + out * 1.6, d, 5 if math.cos(a) < 0 else 4, 2, twist=30 + 25 * k, core=True, seed=82 + k)
    for k in range(6):  # the outer ring: spraying out as water falls from a fountain
        a = math.radians(60 * k + 30)
        out = np.array([math.sin(a), 0, -math.cos(a)])
        front = math.cos(a) > 0.5  # the crystals over the brow stay low
        lean = 62 if front else 54
        d = np.array([0, math.cos(math.radians(lean)), 0]) + out * math.sin(math.radians(lean))
        crystal(p, H, top + out * 2.8 + np.array([0, -0.3, 0]), d, 3 if front else 4, 2, twist=15 * k, core=False, seed=90 + k)
    for k in range(6):  # and slivers between them
        a = math.radians(60 * k)
        if math.cos(a) > 0.9:
            continue
        out = np.array([math.sin(a), 0, -math.cos(a)])
        d = np.array([0, 0.55, 0]) + out * 0.85
        crystal(p, H, top + out * 3.3 + np.array([0, -0.4, 0]), d, 2, 1, twist=20 * k, seed=96 + k)

    # the neck guard: segmented carapace lames flaring out behind
    for i, (y, w, ang) in enumerate(((23.6, 9, 18), (22.0, 8, 30))):
        ng = p.box(H, (-w / 2, y - 2, 4.2 + 0.4 * i), (w, 2, 1), ICE, inflate=0.06,
                   rotation=(ang, 0, 0), pivot=(0, y, 4.7 + 0.4 * i))
        for fc in ng.faces:
            enamel(fc, 100 + i, sheen=False, cracks=0)
        ng.back.hline(0, SIL_HI)
        ng.back.hline(1, SIL)
        ng.back.hline(ng.back.h - 1, ABYSS)
        ng.back.vline(ng.back.w // 2, SIL_D)
        ng.top.fill(SIL_L)
    return p


# ============================================================== chestplate
def chestplate():
    p = FrostPiece(SET_KEY, "chestplate", res=RES)
    B = "body"
    body = p.part(B)

    torso = p.box(B, (-4, 12, -2), (8, 12, 4), ICE, inflate=1.0)
    for i, f in enumerate(torso.faces):
        enamel(f, 200 + i)
    for f in (torso.right, torso.left):
        segments(f, (14, 26, 36))
        f.vline(0, SIL_D)
        f.vline(f.w - 1, SIL_D)
    bk = torso.back
    segments(bk, (12, 24, 36))
    bk.fill(SIL, 14, 0, 18, 48)
    bk.vline(14, SIL_HI)
    bk.vline(17, SIL_DD)
    for y in (6, 18, 30, 42):
        snowflake(bk, 15.5, y, 2, SIL_HI)
    for y0, ang in ((4, 200), (16, 200), (28, 200)):
        fern(bk, 13, y0, ang - 30, 9, SIL_L, depth=1)
        fern(bk, 18, y0, -ang + 210, 9, SIL_L, depth=1)
    torso.front.fill(ICE_D)
    enamel(torso.front, 207, base=ICE_M, sheen=False)
    torso.top.fill(ICE_DD)
    round_off(body, torso, 1)

    # the gorget: a standing collar of ice, its upper edge broken into jagged points
    gf = p.box(B, (-4.5, 23.3, -3.7), (9, 2, 1), ICE, inflate=0.05, rotation=(18, 0, 0), pivot=(0, 23.3, -3.2))
    for fc in gf.faces:
        facets(fc, 210, base=CRY, cell=6)
    jagged_top(gf.front, 5, 3, 211)
    jagged_top(gf.back, 5, 3, 212)
    gf.front.hline(gf.front.h - 1, SIL_D)
    gf.front.hline(gf.front.h - 2, SIL)
    for s in (1, -1):
        c = p.box(B, (-5.6 if s > 0 else 4.6, 23.3, -3.2), (1, 2, 6), ICE, inflate=0.05, rotation=(0, 0, -16 * s), pivot=(-5.1 * s, 23.3, 0))
        for fc in c.faces:
            facets(fc, 213 + s, base=CRY, cell=6)
        for fc in (c.right, c.left):
            jagged_top(fc, 5, 3, 214 + s)
            fc.hline(fc.h - 1, SIL_D)
    gb = p.box(B, (-4.5, 23.3, 2.7), (9, 3, 1), ICE, inflate=0.05, rotation=(-18, 0, 0), pivot=(0, 23.3, 3.2))
    for fc in gb.faces:
        facets(fc, 216, base=CRY, cell=6)
    jagged_top(gb.back, 4, 5, 217)
    jagged_top(gb.front, 4, 5, 218)
    gb.back.hline(gb.back.h - 1, SIL_D)

    # the breastplate: two layered plates of crystal meeting at the sternum, silver frost spreading over them
    for s in (1, -1):
        m = Ry(12 * s)
        pc = obox(p, B, (-2.05 * s, 21.0, -3.25), (4, 6, 1), m, ICE, inflate=0.2)
        for fc in pc.faces:
            enamel(fc, 220 + s, base=ICE)
        fc = pc.front  # 16 x 24
        facets(fc, 222 + s, base=ICE, region=(0, 0, 16, 18), cell=8, light=1.15, dark=0.95)
        silver_frame(fc, 1)
        fc.vline(15 if s > 0 else 0, SIL_HI)  # the edge on the sternum
        fc.fill(SIL, 0, 18, 16, 21)
        fc.hline(18, SIL_HI)
        fc.hline(20, SIL_DD)
        fc.fill(ICE_D, 0, 21, 16, 24)
        fc.hline(23, ABYSS)
        fern(fc, 2 if s > 0 else 13, 2, 35 if s > 0 else 145, 15, SIL_L, depth=2)
        for f2 in (pc.right, pc.left, pc.top, pc.bottom):
            f2.fill(SIL)
            f2.hline(0, SIL_HI)
        # a second, smaller plate laid over the upper chest: the layering of the crystal
        up = obox(p, B, (-2.5 * s, 23.0, -3.85), (3, 2, 1), m @ Rx(-8), ICE, inflate=0.05)
        for f2 in up.faces:
            facets(f2, 224 + s, base=CRY, cell=6, light=1.15)
        silver_frame(up.front, 1, "tb")
        up.front.vline(up.front.w - 1 if s > 0 else 0, SIL_HI)

    # the frost-heart: a crystal of cyan light in a snowflake of silver
    hc = np.array([0.0, 18.4, -4.05])
    for ang in (0, 60, 120):
        arm = obox(p, B, hc, (7, 1, 1), Rz(ang), SIL, inflate=-0.22)
        silver_box(arm)
        for fc in (arm.front, arm.back):
            for x in range(3, fc.w - 3, 4):
                fc.px(x, 1, SIL_D)
                fc.px(x, 2, SIL_D)
    for ang in (30, 90, 150):  # shorter rays between them: a star of twelve points
        ray = obox(p, B, hc + (0, 0, 0.05), (4, 1, 1), Rz(ang), SIL, inflate=-0.28)
        silver_box(ray)
    setting = obox(p, B, hc + (0, 0, -0.1), (3, 3, 1), Rz(45), SIL, inflate=-0.25)
    silver_box(setting)
    heart = obox(p, B, hc + (0, 0, -0.55), (2, 2, 1), Rz(45), GL_C, glow=True, inflate=-0.05)
    glow_box(heart)
    heart.front.fill(GL_W, 3, 3, 5, 5)
    shard = obox(p, B, hc + (0, 0, -0.95), (1, 1, 1), Rz(45), GL_L, glow=True, inflate=-0.1)
    glow_box(shard, lo=2)

    # the abdomen: an insect's segments, each lame kicked out at its lower edge, frost-light between them
    for i, y in enumerate((15.9, 14.05, 12.2)):
        w = 8 if i < 2 else 7
        lame = p.box(B, (-w / 2, y - 0.1, -3.6), (w, 2, 1), ICE, inflate=0.1 - 0.02 * i,
                     rotation=(-10, 0, 0), pivot=(0, y + 1.9, -3.1))
        fr = lame.front
        facets(fr, 230 + i, base=ICE, cell=8, light=1.15, dark=0.9)
        fr.hline(0, SIL_HI)
        fr.hline(1, SIL)
        fr.hline(fr.h - 1, ICE_DD)
        for x in range(fr.w):  # a chevron of silver down the middle
            dx = abs(x - (fr.w - 1) / 2)
            if dx < 3:
                fr.px(x, 2 + int(dx), SIL_L)
        for f2 in (lame.right, lame.left, lame.top, lame.bottom):
            f2.fill(SIL)
            f2.hline(0, SIL_HI)
        sv = p.box(B, (-w / 2 + 0.3, y - 0.55, -3.55), (w - 1, 1, 1), GL_C, glow=True, inflate=-0.3)
        glow_box(sv, "v")

    # the cape of frozen mist: short, pale and clouded, fringed with icicles, clasped with silver snowflakes
    rot = (9, 0, 0)
    pv = (0, 23.6, 3.55)
    cape = p.box(B, (-4.5, 10.6, 3.3), (9, 13, 1), MIST, inflate=-0.18, rotation=rot, pivot=pv)
    for fc, seed in ((cape.back, 240), (cape.front, 241)):
        _mist(fc, seed, dim=fc is cape.front)
        icicle_hem(fc, 242, depth=9)
    for fc in (cape.right, cape.left):
        _mist(fc, 243)
        icicle_hem(fc, 244, depth=9)
        fc.vline(0, SIL_L)
    silver_band(cape.back, 0, 3, motif="frost")
    cape.top.fill(SIL)
    clear(cape.bottom)
    for x in (-3.6, -1.4, 0.9, 3.1):  # icicles hanging below the hem
        topp = tp((x, 11.9, 3.85), rot, pv)
        icicle(p, B, topp, 3 if x not in (-1.4, 3.1) else 4, rot_matrix(*rot), inflate=-0.16)
    for s in (1, -1):
        cl = obox(p, B, (-3.5 * s, 22.5, 3.75), (2, 2, 1), Rz(45), SIL, inflate=-0.1)
        silver_box(cl)
        cg = obox(p, B, (-3.5 * s, 22.5, 4.15), (1, 1, 1), Rz(45), GL_C, glow=True, inflate=-0.1)
        glow_box(cg)

    _arms(p)
    return p


def _mist(face, seed, dim=False):
    """Frozen mist: pale blue, clearer at the shoulders and deepening towards the hem, wisps of white drifting
    across it, frost growing in from the edges and a few glinting motes caught in the ice."""
    w, h = face.w, face.h
    n1 = _smooth(w, h, 5, seed)
    n2 = _smooth(w, h, 11, seed + 7)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
    col = np.broadcast_to(np.array(MIST, np.float32), (h, w, 3)).copy()
    deep = np.clip(yy * 1.1 + (n2 - 0.5) * 0.5, 0, 1)
    col += (deep * 0.9)[..., None] * (np.array(MIST_D, np.float32) - col)
    col += (np.clip(deep - 0.5, 0, 1) * 1.3)[..., None] * (np.array(MIST_DD, np.float32) - col)
    wisp = np.clip(np.sin((yy * 9 + n1 * 2.6 + xx * 1.5) * math.pi) * 0.5 + 0.5, 0, 1) ** 3
    col += (wisp * 0.5 * (1 - yy * 0.5))[..., None] * (np.array(MIST_L, np.float32) - col)
    edge = np.minimum(xx, 1 - xx)  # clearer, paler towards the side edges
    col += (np.clip(0.12 - edge, 0, 1) * 4)[..., None] * (np.array(MIST_L, np.float32) - col) * 0.6
    col += np.random.default_rng(seed).uniform(-2.5, 2.5, (h, w, 1)).astype(np.float32)
    if dim:
        col *= 0.8
    out = np.concatenate([col, np.full((h, w, 1), 255, np.float32)], axis=2)
    _put(face, _safe(out))
    if w >= 12 and not dim:
        rng = random.Random(seed)
        # frost growing in from the corners and down from the shoulders
        fern(face, 1, 4, 62, 16, ICE_HI, depth=2, dark=None)
        fern(face, w - 2, 4, 118, 16, ICE_HI, depth=2, dark=None)
        fern(face, w // 2, 4, 90, 10, ICE_HI, depth=1, dark=None)
        for k in range(3):  # and up from the hem
            fern(face, 5 + k * (w - 10) // 2, h - 11, rng.choice((-70, -90, -110)), rng.randint(7, 11), MIST_L, depth=1, dark=None)
        for _ in range(7):  # motes of light caught in the ice
            x, y = rng.randrange(2, w - 2), rng.randrange(6, h - 12)
            face.px(x, y, GL_L)
            for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                face.px(x + ddx, y + ddy, mix(face.get(x + ddx, y + ddy), ICE_HI, 0.5))


def _arms(p):
    """Segmented sleeves, vambraces spiked with crystal, and crystal pauldrons: huge on the right, smaller and
    layered on the left."""
    for s, part, x in ((1, "rightArm", -8), (-1, "leftArm", 4)):
        out = x if s > 0 else x + 4  # the outer side of the arm
        bone = p.part(part)
        sleeve = p.box(part, (x, 16, -2), (4, 8, 4), ICE, inflate=0.6)
        for i, f in enumerate(sleeve.sides):
            enamel(f, 300 + i, sheen=False, cracks=1)
            segments(f, (8, 18))
        # the vambrace: a silver cuff at the wrist, a crystal plate above, a ring of frost-light between
        cuff = p.box(part, (x, 12, -2), (4, 1, 4), SIL, inflate=0.95)
        for f in cuff.sides:
            silver_band(f, 0, f.h, motif="frost")
        cuff.bottom.fill(SIL_D)
        vb = p.box(part, (x, 13.6, -2), (4, 3, 4), ICE, inflate=0.9)
        for i, f in enumerate(vb.sides):
            facets(f, 310 + i, base=ICE, cell=8, light=1.15)
            f.hline(0, SIL_HI)
            f.hline(1, SIL)
            f.hline(f.h - 1, SIL_D)
        vb.top.fill(ICE_D)
        fern(vb.front, 2, 9, -20, 10, SIL_L, depth=1)
        seam = p.box(part, (x, 12.9, -2), (4, 1, 4), GL_C, glow=True, inflate=0.72)
        glow_box(seam, "v")
        # crystal spikes along the outer side of the forearm, raking back
        for k, (y, z, L) in enumerate(((13.4, -0.4, 2), (15.6, 0.6, 3))):
            crystal(p, part, (out - 0.95 * s, y, z), side_dir((-0.78, 0.4, 0.48), s), L, 1, seed=320 + k)

        # the pauldron: a dome of faceted crystal belted in silver, lames below it
        dome = obox(p, part, side_dir((-6.5, 23.2, 0.0), s), (6, 4, 6), None, ICE, inflate=0.28)
        for i, f in enumerate(dome.faces):
            facets(f, 330 + i + (10 if s < 0 else 0), base=ICE, cell=8, light=1.15)
        for f in dome.sides:
            silver_band(f, f.h - 4, 4, motif="frost")
        fern(dome.top, 12, 12, 0, 10, SIL_L, depth=1)
        fern(dome.top, 12, 12, 180, 10, SIL_L, depth=1)
        round_off(bone, dome, 1, ends="top")
        for i, (y, w, d) in enumerate(((20.3, 5, 6), (18.7, 5, 5))):
            lm = obox(p, part, side_dir((-7.0 + i * 0.2, y, 0), s), (w, 2, d), Rz(-9 * s - 4 * i * s), ICE, inflate=0.1)
            for f in lm.faces:
                enamel(f, 340 + i, sheen=False, cracks=0)
            for f in lm.sides:
                f.hline(0, SIL_HI)
                f.hline(1, SIL)
                f.hline(f.h - 1, ABYSS)
                f.hline(f.h - 2, GL_D)
        if s > 0:
            # the right shoulder: a great cluster of crystal bursting out of the dome
            cl = [((-7.6, 24.8, 0.2), (-0.5, 0.86, 0.06), 9, 3),
                  ((-6.6, 25.1, -1.9), (-0.3, 0.85, -0.43), 7, 2),
                  ((-6.7, 25.1, 2.1), (-0.32, 0.8, 0.5), 6, 2),
                  ((-9.0, 24.0, -1.3), (-0.88, 0.4, -0.26), 4, 1),
                  ((-9.0, 23.6, 1.6), (-0.86, 0.36, 0.38), 3, 1),
                  ((-9.6, 20.5, 0.2), (-0.98, 0.05, 0.1), 2, 1)]
        else:
            # the left shoulder: a smaller cluster, and a layered plate of ice raised over it
            cl = [((-7.2, 25.1, -0.5), (-0.45, 0.85, -0.2), 5, 2),
                  ((-7.8, 24.9, 1.5), (-0.6, 0.7, 0.38), 3, 1),
                  ((-9.0, 23.6, -1.0), (-0.9, 0.4, -0.2), 2, 1)]
            rp = obox(p, part, side_dir((-7.4, 24.9, 0.2), s), (4, 1, 5), Rz(22 * s), ICE, inflate=0.05)
            for f in rp.faces:
                facets(f, 350, base=CRY, cell=6, light=1.18)
            rp.top.border(SIL_L)
            for f in rp.sides:
                f.hline(f.h - 1, SIL_D)
        for k, (b0, d0, L, wd) in enumerate(cl):
            crystal(p, part, side_dir(b0, s), side_dir(d0, s), L, wd, twist=45 + 17 * k, seed=360 + k + (20 if s < 0 else 0))


# ================================================================ leggings
def leggings():
    p = FrostPiece(SET_KEY, "leggings", res=RES)
    B = "body"
    belt = p.box(B, (-4, 11, -2), (8, 2, 4), SIL, inflate=1.15)
    for f in belt.sides:
        silver_band(f, 0, f.h, motif="glow")
    belt.top.fill(SIL_D)
    # the buckle: a snowflake of silver round a frost-light
    bk = p.box(B, (-1.5, 10.5, -3.85), (3, 3, 1), SIL, inflate=-0.05)
    silver_box(bk)
    bk.front.fill(SIL_D, 1, 1, 11, 11)
    snowflake(bk.front, 5.5, 5.5, 5, SIL_HI, SIL_HI)
    gem = obox(p, B, (0, 12.0, -4.15), (1, 1, 1), Rz(45), GL_C, glow=True, inflate=0.0)
    glow_box(gem)

    # the fauld: a narrow plate of silver and ice over the loins, hung with icicles
    ap = p.box(B, (-2, 7.4, -3.5), (4, 3, 1), ICE, inflate=0.0, rotation=(-7, 0, 0), pivot=(0, 10.4, -3.0))
    facets(ap.front, 400, base=ICE, cell=6, light=1.15)
    ap.front.fill(SIL, 0, 0, 16, 3)
    ap.front.hline(0, SIL_HI)
    ap.front.hline(2, SIL_D)
    silver_frame(ap.front, 1, "lrb")
    for f in (ap.right, ap.left, ap.bottom, ap.back):
        f.fill(SIL)
    for x, L in ((-1.2, 2), (0.0, 3), (1.2, 2)):
        icicle(p, B, tp((x, 7.9, -3.0), (-7, 0, 0), (0, 10.4, -3.0)), L, rot_matrix(-7, 0, 0), inflate=-0.24)
    # behind: two lames over the seat, icicles below
    for i, (y, w) in enumerate(((9.2, 8), (7.7, 7))):
        rl = p.box(B, (-w / 2, y, 2.6 + 0.25 * i), (w, 2, 1), ICE, inflate=0.05, rotation=(10 + 6 * i, 0, 0), pivot=(0, y + 2, 2.9))
        for f in rl.faces:
            enamel(f, 410 + i, sheen=False, cracks=0)
        rl.back.hline(0, SIL_HI)
        rl.back.hline(1, SIL)
        rl.back.hline(rl.back.h - 1, ABYSS)
        rl.back.vline(rl.back.w // 2, SIL_D)
    for x, L in ((-2.6, 2), (-0.9, 3), (0.9, 2), (2.6, 3)):
        icicle(p, B, tp((x, 7.85, 3.6), (16, 0, 0), (0, 9.7, 2.9)), L, rot_matrix(16, 0, 0), inflate=-0.2)

    for s, part, x in ((1, "rightLeg", -3.9), (-1, "leftLeg", -0.1)):
        out = x if s > 0 else x + 4
        th = p.box(part, (x, 5, -2), (4, 7, 4), ICE, inflate=0.7)
        for i, f in enumerate(th.sides):
            enamel(f, 420 + i + (5 if s < 0 else 0), cracks=1)
            segments(f, (10, 19))
        sh = p.box(part, (x, 0, -2), (4, 5, 4), ICE_M, inflate=0.5)
        for i, f in enumerate(sh.sides):
            enamel(f, 430 + i, base=ICE_M, sheen=False, cracks=0)
            f.vline(f.w // 2, SIL_D)
            f.vline(f.w // 2 - 1, SIL_L)
        # the tasset over the front of the thigh: silver and ice, icicles along its lower edge
        rot = (-9, 0, 0)
        pvt = (x + 2, 11.2, -2.9)
        t = p.box(part, (x - 0.15, 8.2, -3.4), (4, 3, 1), ICE, inflate=0.12, rotation=rot, pivot=pvt)
        facets(t.front, 440 + (5 if s < 0 else 0), base=ICE, cell=8, light=1.18)
        silver_band(t.front, 0, 3, motif="frost")
        silver_frame(t.front, 1, "lrb")
        fern(t.front, 8 - 6 * s, 4, 90 - 30 * s, 7, SIL_L, depth=1)
        for f in (t.right, t.left, t.bottom, t.back):
            f.fill(SIL)
            f.hline(0, SIL_HI)
        for k, (dx, L) in enumerate(((0.7, 2), (2.1, 3), (3.4, 1))):
            icicle(p, part, tp((x - 0.15 + dx, 8.5, -3.0), rot, pvt), L, rot_matrix(*rot), inflate=-0.24)
        # a tasset on the outer side of the thigh
        ox = out - 0.85 * s
        side = obox(p, part, (ox, 9.0, 0), (1, 4, 4), Rz(10 * s), ICE, inflate=-0.02)
        for f in side.faces:
            facets(f, 450, base=ICE, cell=6, light=1.15)
        for f in (side.right, side.left):
            silver_band(f, 0, 3, motif="frost")
            f.hline(f.h - 1, SIL_D)
        icicle(p, part, (ox - 0.35 * s, 6.9, -0.8), 2, inflate=-0.2)
        icicle(p, part, (ox - 0.35 * s, 6.9, 0.9), 2, inflate=-0.2)
        # the knee: a cop of faceted crystal in silver, a crystal spike forward and one out to the side
        kn = p.box(part, (x + 0.5, 4.2, -3.4), (3, 3, 1), ICE, inflate=0.2)
        facets(kn.front, 460, base=CRY, cell=6, light=1.18)
        silver_frame(kn.front, 1)
        kn.front.fill(GL_C, 5, 9, 7, 11)
        kn.front.px(5, 9, GL_W)
        for f in (kn.right, kn.left, kn.top, kn.bottom):
            f.fill(SIL)
            f.hline(0, SIL_HI)
        crystal(p, part, (x + 2, 6.2, -4.0), (0, 0.55, -0.84), 3, 1, seed=470 + s, twist=0)
        crystal(p, part, (out - 0.6 * s, 5.4, -2.4), side_dir((-0.75, 0.5, -0.4), s), 2, 1, seed=472 + s)
        kg = p.box(part, (x + 0.4, 3.85, -3.0), (3, 1, 1), GL_C, glow=True, inflate=-0.34)
        glow_box(kg, "v")
    return p


# =================================================================== boots
def boots():
    p = FrostPiece(SET_KEY, "boots", res=RES)
    for s, part, x in ((1, "rightLeg", -3.9), (-1, "leftLeg", -0.1)):
        out = x if s > 0 else x + 4
        cx = x + 2
        foot = p.box(part, (x, 0.3, -2), (4, 4, 4), ICE, inflate=0.9)
        for i, f in enumerate(foot.sides):
            enamel(f, 500 + i + (10 if s < 0 else 0), cracks=0)
            f.fill(SIL_D, 0, f.h - 2, f.w, f.h)
            f.hline(f.h - 3, SIL)
            f.hline(0, SIL_L)
        # the frost seams, glowing, climbing the boot
        glow_crack(foot.front, 8, 13, 6, 2, 505 + s)
        glow_crack(foot.right, 12, 13, 5, 3, 506 + s)
        glow_crack(foot.left, 3, 13, 10, 3, 507 + s)
        glow_crack(foot.back, 8, 13, 9, 2, 508 + s)
        foot.bottom.fill(ABYSS)
        foot.top.fill(ICE_D)
        # the ankle: a silver cuff, its upper edge broken into points of ice
        cuff = p.box(part, (x, 4.3, -2), (4, 1, 4), SIL, inflate=1.04)
        for f in cuff.sides:
            f.fill(SIL)
            f.hline(f.h - 1, SIL_DD)
            f.hline(f.h - 2, SIL_D)
            f.hline(1, SIL_L)
            for xx in range(1, f.w, 5):
                f.px(xx, 2, SIL_HI)
            jagged_top(f, 5, 1, 510, edge=SIL_HI)
        clear(cuff.top)
        cuff.bottom.fill(SIL_D)
        ag = obox(p, part, (cx, 4.4, -3.25), (1, 1, 1), Rz(45), GL_C, glow=True, inflate=0.0)
        glow_box(ag)
        # the sabaton: a faceted toe cap and an instep plate, a seam of light between them
        toe = p.box(part, (x, 0.0, -4.3), (4, 2, 3), ICE, inflate=0.12)
        facets(toe.top, 520, base=CRY, cell=6, light=1.18)
        silver_frame(toe.top, 1, "lrb")
        for f in toe.sides:
            enamel(f, 521, sheen=False, cracks=0)
            f.hline(0, SIL_L)
            f.hline(f.h - 1, SIL_D)
        toe.bottom.fill(ABYSS)
        ins = p.box(part, (x + 0.5, 1.7, -3.9), (3, 2, 2), ICE, inflate=0.05, rotation=(28, 0, 0), pivot=(cx, 1.7, -1.9))
        facets(ins.top, 522, base=CRY, cell=6, light=1.18)
        silver_frame(ins.top, 1)
        for f in ins.sides:
            f.fill(SIL)
            f.hline(0, SIL_HI)
        sm = p.box(part, (x + 0.3, 1.95, -3.0), (3, 1, 1), GL_C, glow=True, inflate=-0.33, rotation=(28, 0, 0), pivot=(cx, 1.7, -1.9))
        glow_box(sm, "v")
        # the crystal toe spike, and a smaller one either side of it
        crystal(p, part, (cx, 0.9, -4.5), (0, 0.18, -1), 3, 1, seed=530 + s)
        crystal(p, part, (cx - 1.4, 0.7, -4.4), (-0.45, 0.12, -0.88), 2, 1, seed=532 + s, twist=20)
        crystal(p, part, (cx + 1.4, 0.7, -4.4), (0.45, 0.12, -0.88), 2, 1, seed=534 + s, twist=70)
        # the heel: a shard of ice raking back
        crystal(p, part, (cx, 1.0, 2.6), (0, -0.25, 0.97), 3, 1, seed=536 + s)
        crystal(p, part, (cx, 2.2, 2.6), (0, 0.3, 0.95), 2, 1, seed=537 + s, twist=0)
        # a fin of crystal at the outer ankle, sweeping back and up
        crystal(p, part, (out - 0.9 * s, 3.4, 0.4), side_dir((-0.45, 0.6, 0.66), s), 3, 1, seed=540 + s)
    return p


def build():
    return {"helmet": helmet(), "chestplate": chestplate(), "leggings": leggings(), "boots": boots()}


# ==================================================================== icons
ICON_PAL = {
    "K": "#0b1632",  # outline
    "d": "#22407a",
    "m": "#3c6cb0",
    "i": "#80bae6",
    "l": "#bfe2f8",
    "w": "#f2fbff",
    "s": "#b4c2d6",
    "S": "#e6edf6",
    "g": "#6e7c98",
    "c": "#48e4ff",
    "C": "#d8ffff",
    "b": "#1eb4ee",
}


def _sym(half_rows):
    """A 16x16 design from its left half, mirrored."""
    return [r + r[::-1] for r in half_rows]


def icon_helmet():
    """The helm from the front: a fountain of crystals above, swept horns, the cyan glare, silver mandibles."""
    return icons.sprite16(_sym([
        ".......w",
        "...w...w",
        "w..l..wl",
        "lw.il.li",
        ".li.KlKi",
        "..lKiiil",
        "..KlliiS",
        "..KsssSS",
        "..KdbccS",
        "..KdbcCS",
        "..KiiiiS",
        "..KmmdmS",
        "..KsmdmS",
        "...ss.Kg",
        "....SKK.",
        "........",
    ]), ICON_PAL, outline=False)


def icon_chestplate():
    """The breastplate: a crystal bursting from the right shoulder, the frost-heart in silver, the segmented belly."""
    rows = [
        "w...............",
        ".lw.............",
        "..li.w..........",
        "..Kil.l.....l...",
        ".KlilK.KK.KKl...",
        "KlliiSKllKSilK..",
        "KiilSsSllSsSilK.",
        "KmiiKlSCCSlKimK.",
        "KmmiKllccllKmmK.",
        "Kmm.KSiSSiSK.mK.",
        ".KK.KbbbbbbK.KK.",
        "....KiSiiSiK....",
        "....KbbbbbbK....",
        "....KmiSSimK....",
        ".....KKKKKK.....",
        "................",
    ]
    return icons.sprite16(rows, ICON_PAL, outline=False)


def icon_leggings():
    """The greaves: the silver girdle and its frost-light, icicles hanging from the faulds, crystal knee spikes."""
    return icons.sprite16(_sym([
        "........",
        "..KKKKKK",
        "..KSSSSc",
        "..KsbsSs",
        "..KiilKl",
        "..wlwlKw",
        "..KiiKlw",
        ".wKiiK..",
        "..wSlK..",
        "..KiiK..",
        "..KmiK..",
        "..KmiK..",
        "..KmiK..",
        "..KsSK..",
        "..KKKK..",
        "........",
    ]), ICON_PAL, outline=False)


def icon_boots():
    """The sabatons: silver cuffs broken into points, frost seams, a crystal fin at the ankle and a toe spike."""
    return icons.sprite16(_sym([
        "........",
        "........",
        "........",
        "........",
        "w.S.S...",
        "lwKSSK..",
        ".lKilK..",
        "..KibK..",
        "..KbiK..",
        ".KKilK..",
        "KiicmK..",
        "KlibmK..",
        "KsssgK..",
        "wKKKKK..",
        "........",
        "........",
    ]), ICON_PAL, outline=False)


ICONS = {
    "frost_sovereign_helmet": icon_helmet,
    "frost_sovereign_chestplate": icon_chestplate,
    "frost_sovereign_leggings": icon_leggings,
    "frost_sovereign_boots": icon_boots,
}
