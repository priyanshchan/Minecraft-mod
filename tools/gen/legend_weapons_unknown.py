"""The two arms of the unknown tier, above the god-tier ones: finely painted 3D models (4 texels a unit) and
their inventory icons.

  * Ragnarok, Blade of the Last Day (greatsword, arcane): a blade of black void-steel split down its length
    by a seam of white-violet light, star specks burning in the dark steel, a broken golden halo of
    world-tree branches for a guard with an eclipse-black void gem at its heart, and a star-gem pommel.
  * Yggdrasil, Staff of the World Tree (staff, holy): three strands of white, gold-grained living wood
    twisting into one, splitting at the top into boughs that cradle a glowing world-seed, the nine worlds
    hung as small lights among jade leaves, and roots spreading at its foot.

Built in weapons3d's weapon frame (the middle of the grip at the origin, up +Y, the flat of a blade facing
+-X). Single texels can glow here, not only whole boxes: the stars and cracks painted into the blade are
lit in the dark like the glowing boxes.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image

from modelkit import shade, mix, round_off
from weapons3d import Weapon, GLOW_ALPHA, GOLD, GOLD_D
from icons import Sprite

GOLD_L, GOLD_DD = "#f6d968", "#6a4c10"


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
    c = w.box(mid[0] - t / 2, mid[1] - n / 2, mid[2] - t / 2, t, n, t, color, glow=glow, inflate=inflate,
              noise=noise, rotation=rot, pivot=tuple(mid) if rot else None)
    return c


def clear(c, faces=None):
    for f in (faces or c.faces):
        f.fill(None)


def nebula(x, y, s):
    return 0.5 + 0.28 * math.sin(x * 0.45 + y * 0.11 + s) + 0.22 * math.sin(y * 0.23 - x * 0.31 + 2.3 * s)


def line(points):
    """Texels of a straight line (Bresenham)."""
    (x0, y0), (x1, y1) = points
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    out = []
    while True:
        out.append((x0, y0))
        if x0 == x1 and y0 == y1:
            return out
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


# ------------------------------------------------------------------ Ragnarok
VOID, VOID_M, NEB = "#0c0914", "#17112a", "#2e1d52"
BEV = ["#efeaff", "#9d90d0", "#463a72", "#221a38"]  # the bevel, from the cutting edge in
SEAM_W, SEAM_P, SEAM_V, SEAM_D = "#ffffff", "#eadcff", "#b689ff", "#7a3ac0"
STAR_W, STAR_V = "#fbf6ff", "#c9a8ff"
RIDGE, RIDGE_L, RIDGE_D = "#2b2342", "#7d6cb0", "#151022"
WRAP, WRAP_D = "#2a1840", "#140b22"


def paint_void(w, c, face, seed, half=None, seam=True):
    """The dark steel of a blade face: a nebula of violet in black, a bevel along the edge, faint
    constellations, star specks and hairline cracks of light running from the seam (those glow).
    `half(ty)` gives the half width (texels) of a pointed piece at row ty; texels outside are cut away."""
    W, H = face.w, face.h
    cx = (W - 1) / 2
    rnd = random.Random(seed)

    def edge_dist(tx, ty):
        hw = W / 2 if half is None else half(ty)
        return hw - abs(tx + 0.5 - W / 2)

    for ty in range(H):
        for tx in range(W):
            e = edge_dist(tx, ty)
            if e <= 0:
                face.px(tx, ty, None)
                continue
            if e < 1:
                col = BEV[0]
            elif e < 2:
                col = BEV[1]
            elif e < 3:
                col = BEV[2]
            elif e < 3.6:
                col = BEV[3]
            else:
                n = nebula(tx, ty + seed * 7, seed)
                centre = max(0.0, 1 - abs(tx - cx) / (W / 2))
                col = mix(VOID, NEB, max(0.0, min(1.0, n * 0.55 + centre * 0.35)))
                col = shade(col, 1.0 + rnd.uniform(-0.06, 0.06))
            face.px(tx, ty, col)
    # the field where stars may sit: off the bevel and clear of the raised ridges by the seam
    field = [(tx, ty) for ty in range(2, H - 2) for tx in range(W)
             if edge_dist(tx, ty) >= 4.5 and abs(tx - cx) >= 6]
    if not field:
        return
    stars = rnd.sample(field, min(len(field) // 26, 60))
    # faint constellations between neighbouring stars (not lit)
    for i in range(0, len(stars) - 1, 3):
        a, b = stars[i], stars[i + 1]
        if abs(a[0] - b[0]) + abs(a[1] - b[1]) < 16 and (a[0] < cx) == (b[0] < cx):
            for x, y in line((a, b))[1:-1]:
                if edge_dist(x, y) >= 4.5:
                    face.px(x, y, mix(face.get(x, y), "#5a46a0", 0.45))
    for i, (x, y) in enumerate(stars):
        if i % 7 == 0:  # a bright four-pointed star
            w.glow_px(c, face, x, y, STAR_W)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if edge_dist(x + dx, y + dy) >= 4:
                    w.glow_px(c, face, x + dx, y + dy, STAR_V)
        else:
            w.glow_px(c, face, x, y, STAR_W if i % 2 else STAR_V)
    if not seam:
        return
    # hairline cracks of light branching out from the seam towards the edges
    for k in range(H // 12):
        y = rnd.randint(4, H - 6)
        side = 1 if k % 2 else -1
        x = int(round(cx + side * 5.5))
        length = rnd.randint(3, 7)
        for j in range(length):
            if edge_dist(x, y) < 4.5:
                break
            w.glow_px(c, face, x, y, SEAM_P if j < 2 else SEAM_V)
            x += side
            y += rnd.choice((-1, 0, 0, 1))
            if j == 2 and rnd.random() < 0.5:  # a short branch
                bx, by = x, y
                for _ in range(2):
                    by -= 1
                    bx += side
                    if edge_dist(bx, by) >= 4.5:
                        w.glow_px(c, face, bx, by, SEAM_D)


def paint_seam(face, seed):
    """The crack of light: a white core wandering inside a violet glow."""
    rnd = random.Random(seed)
    W, H = face.w, face.h
    core = W // 2
    for ty in range(H):
        if rnd.random() < 0.35:
            core = max(1, min(W - 2, core + rnd.choice((-1, 1))))
        for tx in range(W):
            d = abs(tx - core)
            face.px(tx, ty, SEAM_W if d == 0 else SEAM_P if d == 1 else SEAM_V)
        if rnd.random() < 0.08:  # a flare
            face.px(max(0, core - 1), ty, SEAM_W)
            face.px(min(W - 1, core + 1), ty, SEAM_W)


def paint_ridge(c, inner_is_low_x):
    """A raised ridge beside the seam: dark steel, its lip towards the seam catching the light."""
    for f in (c.right, c.left):
        f.fill(RIDGE)
        f.noise(4, 3)
        lit_col = 0 if (f is c.right) == inner_is_low_x else f.w - 1
        dark_col = f.w - 1 - lit_col
        f.vline(lit_col, RIDGE_L)
        f.vline(dark_col, RIDGE_D)
    for f in (c.front, c.back):
        f.fill(shade(RIDGE, 1.3))
    c.top.fill(RIDGE_L)


def gold_paint(c, seed=0, grain=True):
    """Gold with a lit rim and engraved grain."""
    rnd = random.Random(seed)
    for f in c.faces:
        f.fill(GOLD)
        f.noise(6, seed)
        if grain and f.h >= 4:
            for _ in range(max(1, f.w * f.h // 40)):
                x, y = rnd.randrange(f.w), rnd.randrange(f.h)
                f.px(x, y, GOLD_D)
                f.px(x, y + 1, GOLD_D)
        if f in c.sides and f.w >= 3:  # light rolling round it: lit on the left, dark on the right
            for x in range(f.w):
                k = 1.18 - 0.42 * x / (f.w - 1)
                for y in range(f.h):
                    f.px(x, y, shade(f.get(x, y), k))
        f.hline(0, GOLD_L)
        if f.h > 2:
            f.hline(f.h - 1, GOLD_D)
    c.top.fill(GOLD_L)
    c.top.noise(5, seed + 1)
    c.bottom.fill(GOLD_D)


def leaf_plane(w, centre, size, color, vein, rot, glow=False):
    """A thin leaf: a box 1 deep whose two broad faces carry a cut-out leaf shape (pointing +Y)."""
    sy, sz = size
    c = w.box(centre[0] - 0.5, centre[1] - sy / 2, centre[2] - sz / 2, 1, sy, sz, color, glow=glow,
              inflate=-0.4, rotation=rot, pivot=centre)
    clear(c, [c.front, c.back, c.top, c.bottom])
    for f in (c.right, c.left):
        W, H = f.w, f.h
        for ty in range(H):
            t = ty / max(1, H - 1)  # 0 at the tip
            hw = (W / 2) * math.sin(math.pi * min(1.0, t * 1.05)) ** 0.8
            for tx in range(W):
                d = abs(tx + 0.5 - W / 2)
                if d > hw:
                    f.px(tx, ty, None)
                elif d < 0.6 and ty > 0:
                    f.px(tx, ty, vein)
                elif d > hw - 1:
                    f.px(tx, ty, shade(color, 0.78))
                else:
                    f.px(tx, ty, shade(color, 1.0 + 0.12 * (1 - t)))
    return c


def ragnarok_blade():
    w = FineWeapon("ragnarok_blade", "greatsword")
    HW = 4  # half width of the blade
    Y0, MAIN, TIPH = 6, 18, 8  # the blade starts at Y0, runs straight for MAIN, then narrows over TIPH

    # ---- the blade: one plate of void-steel and its pointed end
    plate = w.box(-0.5, Y0, -HW, 1, MAIN, 2 * HW, VOID, inflate=-0.2)
    for i, f in enumerate((plate.right, plate.left)):
        paint_void(w, plate, f, 11 + i * 5)
    for f in (plate.front, plate.back):
        f.fill(BEV[1])
    plate.top.fill(VOID)
    plate.bottom.fill(VOID)
    ty0 = Y0 + MAIN - 0.4
    point = w.box(-0.5, ty0, -HW, 1, TIPH, 2 * HW, VOID, inflate=-0.2)
    clear(point, [point.front, point.back, point.top, point.bottom])
    H = point.right.h
    for i, f in enumerate((point.right, point.left)):
        paint_void(w, point, f, 31 + i * 5, half=lambda ty, H=H, W=f.w: (ty + 1.0) / H * (W / 2))
    top_y = ty0 + 0.2 + (TIPH - 0.4)  # where the point ends
    w.tip = (0.0, top_y, 0.0)

    # the cutting edges: a sharpened rim along the straight blade, and two strips down the point
    for z in (-HW + 0.2, HW - 0.2):
        e = w.box(-0.5, Y0, z - 0.5, 1, MAIN, 1, BEV[1], inflate=-0.3, rotation=(0, 45, 0), pivot=(0, Y0, z))
        for f in e.sides:
            for x, col in enumerate((BEV[2], BEV[1], BEV[0], BEV[1])):
                f.vline(x, col)
        e.top.fill(BEV[0])
    for s in (-1, 1):
        e = seg(w, (0, Y0 + MAIN - 0.2, s * (HW - 0.25)), (0, top_y - 0.15, 0), 1, BEV[1], inflate=-0.32, extra=0.3)
        for f in e.sides:
            for x, col in enumerate((BEV[2], BEV[1], BEV[0], BEV[1])):
                f.vline(x, col)

    # the seam of light down the middle, between two raised ridges of the spine
    sm = w.box(-0.5, Y0 + 1, -0.5, 1, MAIN, 1, SEAM_P, glow=True, inflate=-0.12)
    for i, f in enumerate(sm.faces):
        paint_seam(f, 70 + i)
    sm2 = seg(w, (0, Y0 + MAIN + 0.5, 0), (0, top_y - 2.2, 0), 1, SEAM_P, glow=True, inflate=-0.2)
    for i, f in enumerate(sm2.faces):
        paint_seam(f, 80 + i)
    for s in (-1, 1):
        r = w.box(-0.5, Y0 + 1.5, s * 0.75 - 0.5, 1, MAIN - 1, 1, RIDGE, inflate=-0.05)
        paint_ridge(r, inner_is_low_x=(s > 0))
        r2 = seg(w, (0, Y0 + MAIN + 0.4, s * 0.75), (0, top_y - 1.6, s * 0.12), 1, RIDGE, inflate=-0.1)
        paint_ridge(r2, inner_is_low_x=(s > 0))

    # ---- the langet: a gold arch where the blade leaves the guard, a star engraved in it
    lg = w.box(-0.5, Y0 - 0.2, -1.5, 1, 3, 3, GOLD, inflate=0.06)
    gold_paint(lg, 3, grain=False)
    for f in (lg.right, lg.left):
        W, Hh = f.w, f.h
        for ty in range(Hh):
            for tx in range(W):
                d = abs(tx + 0.5 - W / 2)
                if ty < 5 and d > (ty + 1) * 1.3:  # a pointed arch
                    f.px(tx, ty, None)
                elif ty < 6 and d > ty * 1.3 - 1.0:
                    f.px(tx, ty, GOLD_L)
        for x, y in ((5, 6), (6, 6), (5, 7), (6, 7)):
            w.glow_px(lg, f, x, y, STAR_W)
        for x, y in ((5, 5), (6, 5), (4, 6), (7, 6), (4, 7), (7, 7), (5, 8), (6, 8)):
            w.glow_px(lg, f, x, y, SEAM_V)
        for x, y in ((5, 4), (6, 4), (3, 6), (8, 7), (5, 9), (6, 9)):
            f.px(x, y, GOLD_D)
    clear(lg, [lg.top])

    # ---- the guard: a broken golden halo of two world-tree branches braided round the blade's root
    CY, R = 7.5, 5.6
    def ring_pt(phi, strand=0):
        a = math.radians(phi)
        if strand == 0:  # the bough itself
            return (0.0, CY - R * math.cos(a), R * math.sin(a))
        wob = math.radians(phi * 4)  # a slim vine winding round it
        rr = R + 0.42 * math.cos(wob)
        return (0.42 * math.sin(wob), CY - rr * math.cos(a), rr * math.sin(a))
    for side in (-1, 1):
        stop = 144 if side > 0 else 132
        phis = list(range(0, stop + 1, 12))
        for a0, a1 in zip(phis, phis[1:]):
            taper = -0.08 - 0.12 * a0 / stop
            b = seg(w, ring_pt(side * a0), ring_pt(side * a1), 1, GOLD, inflate=taper, extra=0.3)
            gold_paint(b, a0)
            for f in b.sides:  # bark grain along the branch
                f.vline(1, mix(GOLD, GOLD_D, 0.55), 1, f.h - 1)
        phis = list(range(6, stop - 10, 8))
        for a0, a1 in zip(phis, phis[1:]):
            v = seg(w, ring_pt(side * a0, 1), ring_pt(side * a1, 1), 1, GOLD_L, inflate=-0.34, extra=0.25)
            gold_paint(v, a0 + 500, grain=False)
        # the broken ends, bleeding void light
        p = ring_pt(side * (stop + 4))
        w.box(p[0] - 0.5, p[1] - 0.5, p[2] - 0.5, 1, 1, 1, SEAM_V, glow=True, inflate=-0.15,
              rotation=(30, 20, 45), pivot=p)
        # shards of the halo drifting free above the break
        for k, (phi, out, tilt) in enumerate(((stop + 14, 0.45, 28), (stop + 27, 0.8, -24))):
            if side < 0 and k == 1:
                continue
            a, b2 = ring_pt(side * phi), ring_pt(side * (phi + 9))
            a = (a[0], a[1] + out * 0.6, a[2] + side * out)
            b2 = (b2[0] + 0.2, b2[1] + out * 0.6 + 0.4, b2[2] + side * out)
            sh = seg(w, a, b2, 1, GOLD, inflate=-0.2, extra=0.1)
            gold_paint(sh, 40 + k)
            for f in sh.sides:
                f.hline(f.h - 1, SEAM_V)
            w.box(b2[0] - 0.5, b2[1] - 0.5, b2[2] - 0.5, 1, 1, 1, STAR_V, glow=True, inflate=-0.3,
                      rotation=(45, 45, tilt), pivot=b2)
        # gold leaves sprouting from the branches
        for phi, ln in ((40, 3), (84, 3), (120, 2)):
            a = math.radians(phi)
            base = (0.0, CY - (R + 0.4) * math.cos(a), side * (R + 0.4) * math.sin(a))
            outward = (0.0, -math.cos(a), side * math.sin(a))
            tang = (0.0, math.sin(a), side * math.cos(a))
            d = np.array(outward) * 0.75 + np.array(tang) * 0.65
            d /= np.linalg.norm(d)
            centre = (0.0, base[1] + d[1] * 0.9, base[2] + d[2] * 0.9)
            leaf_plane(w, centre, (ln, 2), GOLD_L, GOLD_D, _dir_rot(tuple(d)))
    # the gold cradle under the blade, and the heart: an eclipse-black void gem
    hb = w.box(-1, 2, -2, 2, 4, 4, GOLD_D)
    gold_paint(hb, 9)
    for f in (hb.right, hb.left):
        f.border(GOLD_L)
        f.fill(GOLD_DD, 2, 2, f.w - 2, f.h - 2)
    round_off(w.bone, hb, 0.5)
    for s in (-1, 1):  # side horns of the cradle, sweeping up into the halo
        h = seg(w, (0, 4.2, s * 1.6), (0, 3.2, s * 3.6), 1, GOLD, inflate=-0.05)
        gold_paint(h, 12 + s)
        h2 = seg(w, (0, 3.2, s * 3.6), (0, 2.6, s * 4.8), 1, GOLD, inflate=-0.15)
        gold_paint(h2, 14 + s)
    gem = w.box(-1.25, 2.75, -1.25, 3, 2, 2, "#000000", glow=True, inflate=0.05, rotation=(45, 0, 0), pivot=(0.25, 3.75, -0.25))
    for f in gem.faces:
        W, Hh = f.w, f.h
        for ty in range(Hh):
            for tx in range(W):
                d = math.hypot(tx + 0.5 - W / 2, ty + 0.5 - Hh / 2)
                col = "#020104" if d < 2.2 else SEAM_W if d < 3.0 else SEAM_V if d < 3.7 else SEAM_D
                f.px(tx, ty, col)
    gem.front.fill(SEAM_D)
    gem.back.fill(SEAM_D)

    # ---- the grip: violet leather wound crosswise with gold thread, a gold ferrule at each end
    gr = w.box(-1, -6, -1, 2, 8, 2, WRAP, inflate=-0.12)
    for f in gr.sides:
        f.fill(WRAP)
        f.noise(5, 2)
        for ty in range(f.h):
            for tx in range(f.w):
                u = (tx + ty) % 8
                v = (ty - tx) % 8
                if u == 0 or v == 0:
                    f.px(tx, ty, GOLD if (u == 0) else GOLD_D)
                elif u == 1 or v == 7:
                    f.px(tx, ty, WRAP_D)
    round_off(w.bone, gr, 0.5)
    for y, inf in ((1.3, -0.2), (-2.5, -0.38), (-6.7, -0.2)):
        fr = w.box(-1.5, y, -1.5, 3, 1, 3, GOLD, inflate=inf)
        gold_paint(fr, int(y * 10) + 50, grain=False)
        for f in fr.sides:
            f.hline(1, GOLD_D)
            f.hline(2, GOLD_L)
        round_off(w.bone, fr, 0.5)

    # ---- the pommel: a void-black orb in a gold star, a star gem burning on each side
    pc = w.box(-1, -9.6, -1, 2, 3, 2, VOID_M, inflate=0.1)
    for f in pc.sides:
        f.fill(VOID_M)
        f.noise(4, 5)
        f.border(GOLD)
        f.hline(1, GOLD_D, 1, f.w - 1)
    pc.top.fill(GOLD)
    pc.bottom.fill(GOLD_D)
    round_off(w.bone, pc, 0.5)
    for s in (-1, 1):  # star points to the sides
        sp = seg(w, (0, -8.1, s * 1.0), (0, -8.1, s * 2.6), 1, GOLD, inflate=-0.12)
        gold_paint(sp, 60 + s)
        sp2 = seg(w, (0, -8.1, s * 2.4), (0, -8.1, s * 3.3), 1, GOLD_L, inflate=-0.3)
        gold_paint(sp2, 62 + s)
    sp = seg(w, (0, -9.4, 0), (0, -11.0, 0), 1, GOLD, inflate=-0.1)
    gold_paint(sp, 64)
    sp = w.box(-0.5, -11.8, -0.5, 1, 1, 1, GOLD_L, inflate=-0.28, rotation=(0, 45, 0), pivot=(0, -11.3, 0))
    gold_paint(sp, 65)
    star = w.box(-1.5, -9.6, -1.5, 3, 3, 3, STAR_W, glow=True, inflate=-0.3)
    clear(star, [star.front, star.back, star.top, star.bottom])
    for f in (star.right, star.left):
        W = f.w
        for ty in range(f.h):
            for tx in range(W):
                dx, dy = abs(tx + 0.5 - W / 2), abs(ty + 0.5 - W / 2)
                r = dx + dy
                inside = (dx < 0.9 and dy < W / 2) or (dy < 0.9 and dx < W / 2) or r < 3.2
                if not inside:
                    f.px(tx, ty, None)
                else:
                    f.px(tx, ty, STAR_W if r < 1.8 else STAR_V if r < 3.6 else SEAM_V)
    return w


# ------------------------------------------------------------------ Yggdrasil
BARK, BARK_L, BARK_M, BARK_D = "#ebe4d2", "#fbf8ef", "#d8cfb8", "#b9ad92"
GRAIN, GRAIN_L = "#d9a92b", "#f0c850"
JADE, JADE_L, JADE_D = "#3fbf8a", "#8ff0c0", "#1f7a56"
SEED_C, SEED_M, SEED_E = "#fffbe0", "#ffd84a", "#6fd85a"
WORLDS = ["#ffd75a", "#7cf08a", "#fff6e0", "#5ab0ff", "#bfefff", "#b07cff", "#9fe8e0", "#ff7a3a", "#8a7aa8"]


def paint_bark(c, seed, y_world=0.0):
    """White bark with gold grain: lit and shaded columns, cracks and a wandering gold vein."""
    rnd = random.Random(seed)
    for i, f in enumerate(c.sides):
        W, H = f.w, f.h
        for ty in range(H):
            for tx in range(W):
                t = tx / max(1, W - 1)
                col = mix(BARK_L, BARK_D, 0.15 + 0.55 * t)
                f.px(tx, ty, shade(col, 1.0 + rnd.uniform(-0.04, 0.04)))
        x = rnd.randrange(W)
        for ty in range(H if i % 2 == 0 else 0):  # the gold grain wandering down every other face
            if (ty + int(y_world * 4) + i * 3) % 5 == 0:
                x = max(0, min(W - 1, x + rnd.choice((-1, 1))))
            f.px(x, ty, GRAIN if (ty + i) % 4 else GRAIN_L)
        for _ in range(H // 6):  # bark cracks
            cx, cy = rnd.randrange(W), rnd.randrange(H)
            f.px(cx, cy, BARK_D)
            f.px(cx, min(H - 1, cy + 1), shade(BARK_D, 0.9))
    c.top.fill(BARK_M)
    c.bottom.fill(BARK_D)


def world_orb(w, centre, col, size=1, inflate=0.08):
    """A small glowing sphere: a cube and the same cube turned an eighth, painted with a round highlight."""
    for n, (rot, inf) in enumerate(((None, inflate), ((0, 45, 0), inflate - 0.12))):
        o = w.box(centre[0] - size / 2, centre[1] - size / 2, centre[2] - size / 2, size, size, size, col,
                  glow=True, inflate=inf, rotation=rot, pivot=centre if rot else None)
        for f in o.sides:  # lit from above, darker below, like a sphere
            for ty in range(f.h):
                f.hline(ty, shade(mix("#ffffff", col, 0.55 + 0.45 * ty / max(1, f.h - 1)), 1.0 - 0.2 * ty / f.h))
            if n == 0:
                f.px(1, 1, "#ffffff")
        o.top.fill(mix("#ffffff", col, 0.45))
        o.bottom.fill(shade(col, 0.72))


def world_tree_staff():
    w = FineWeapon("world_tree_staff", "staff")
    BOT, TOP = -10.5, 12.5  # where the three strands run as one trunk

    # ---- the trunk: three strands of living wood twisting round one another
    def strand_pt(y, k):
        r = 0.4 if y < 5 else 0.4 + (y - 5) * 0.03
        a = math.radians(y * 26 + k * 120)
        return (r * math.cos(a), y, r * math.sin(a))
    ys = list(np.arange(BOT, TOP + 0.01, 1.75))
    for k in range(3):
        for y0, y1 in zip(ys, ys[1:]):
            b = seg(w, strand_pt(y0, k), strand_pt(y1, k), 1, BARK, inflate=0.04, extra=0.25)
            paint_bark(b, int(y0 * 10) + k * 1000, y0)
    # gold bindings where the hand holds it
    for y in (-3.4, 2.4):
        band = w.box(-1.5, y, -1.5, 3, 1, 3, GOLD, inflate=-0.4)
        gold_paint(band, int(y * 10) + 300, grain=False)
        for f in band.sides:
            f.hline(1, GOLD_D)
        round_off(w.bone, band, 0.5)
    # the collar where the boughs part, holy runes burning round it
    col = w.box(-1.5, TOP - 0.4, -1.5, 3, 2, 3, GOLD, inflate=-0.22)
    gold_paint(col, 310, grain=False)
    for f in col.sides:
        f.hline(1, GOLD_D)
        f.hline(f.h - 2, GOLD_D)
        for x in range(1, f.w - 1, 3):
            w.glow_px(col, f, x, 3, "#fff2b0")
            w.glow_px(col, f, x, 4, "#ffe27a")
    round_off(w.bone, col, 0.5)

    # ---- the roots, spreading at the foot
    roots = [(0, 3.0, -0.9), (72, 2.6, -1.3), (144, 3.1, -1.0), (216, 2.5, -1.4), (288, 2.9, -1.1)]
    for i, (az, reach, drop) in enumerate(roots):
        a = math.radians(az + 15)
        dx, dz = math.cos(a), math.sin(a)
        p0 = (dx * 0.35, BOT + 1.4, dz * 0.35)
        p1 = (dx * reach * 0.5, BOT + drop * 0.2, dz * reach * 0.5)
        p2 = (dx * reach, BOT + drop, dz * reach)
        b = seg(w, p0, p1, 1, BARK, inflate=0.0)
        paint_bark(b, 500 + i)
        b = seg(w, p1, p2, 1, BARK_M, inflate=-0.18)
        paint_bark(b, 520 + i)
        w.box(p2[0] - 0.5, p2[1] - 0.5, p2[2] - 0.5, 1, 1, 1, GRAIN_L, glow=True, inflate=-0.3)
    foot = w.box(-1, BOT - 0.4, -1, 2, 2, 2, BARK, inflate=0.0)
    paint_bark(foot, 540)
    round_off(w.bone, foot, 0.5)

    # ---- the crown: five boughs rising out of the collar and curling in round the world-seed
    OY = 17.2  # the world-seed's centre
    boughs = []
    for i in range(5):
        az = math.radians(i * 72 + 10)
        tw = math.radians(10)  # each bough twists a little round the crown as it climbs
        pts = []
        for j, (r, y) in enumerate(((0.9, TOP + 1.2), (2.2, TOP + 2.6), (2.75, OY - 0.4), (2.6, OY + 1.5),
                                    (1.7, OY + 3.0), (0.9, OY + 3.5))):
            a = az + tw * j
            pts.append((math.cos(a) * r, y, math.sin(a) * r))
        boughs.append(pts)
        for j, (p, q) in enumerate(zip(pts, pts[1:])):
            inf = (0.02, -0.02, -0.08, -0.16, -0.27)[j]
            b = seg(w, p, q, 1, BARK if j < 3 else BARK_M, inflate=inf, extra=0.3)
            paint_bark(b, 700 + i * 10 + j, p[1])
    # the world-seed: a sphere of gold-green light, cradled in the boughs
    for rot, inf in (((0, 0, 0), 0.1), ((0, 45, 0), -0.18), ((45, 0, 0), -0.18), ((0, 0, 45), -0.18)):
        o = w.box(-1.5, OY - 1.5, -1.5, 3, 3, 3, SEED_M, glow=True, inflate=inf,
                  rotation=rot if any(rot) else None, pivot=(0, OY, 0) if any(rot) else None)
        for f in o.faces:
            W, H = f.w, f.h
            for ty in range(H):
                for tx in range(W):
                    d = math.hypot(tx + 0.5 - W / 2, ty + 0.5 - H / 2) / (W / 2)
                    c = mix(SEED_C, SEED_M, min(1, d * 1.4)) if d < 0.7 else mix(SEED_M, SEED_E, min(1, (d - 0.7) * 2.2))
                    f.px(tx, ty, c)
    w.tip = (0.0, OY, 0.0)

    # ---- the nine worlds, hung on gold threads from twigs among the boughs, each under a jade leaf
    for i in range(9):
        b = boughs[i % 5]
        j = (2, 3, 1, 3, 2, 1, 3, 2, 3)[i]
        p = b[j]
        az = math.atan2(p[2], p[0]) + math.radians(34 if i < 5 else -34)
        r_out = math.hypot(p[0], p[2]) + 1.15
        q = (math.cos(az) * r_out, p[1] + 0.55, math.sin(az) * r_out)
        twig = seg(w, p, q, 1, BARK_M, inflate=-0.3, extra=0.2)
        paint_bark(twig, 900 + i)
        drop = (1.1, 1.6, 0.9, 1.3, 1.7, 1.0, 1.4, 1.2, 1.5)[i]
        thread = w.box(q[0] - 0.5, q[1] - drop, q[2] - 0.5, 1, 1, 1, GOLD_L, inflate=-0.4)
        thread.top.fill(GOLD_L)
        world_orb(w, (q[0], q[1] - drop - 0.35, q[2]), WORLDS[i])
        d = np.array(q) - np.array(p)
        d = d / np.linalg.norm(d)
        up = np.array((d[0] * 0.7, 0.7, d[2] * 0.7))
        up /= np.linalg.norm(up)
        lc = tuple(np.array(q) + up * 0.9)
        leaf_plane(w, lc, (3, 2), JADE_L if i % 2 else JADE, JADE_D, _dir_rot(tuple(up)))
    # jade leaves at the bough tips and where the boughs leave the collar
    for i, pts in enumerate(boughs):
        tip = np.array(pts[-1])
        d = tip - np.array(pts[-2])
        d = (d / np.linalg.norm(d)) * 0.5 + np.array((0, 0.8, 0))
        d /= np.linalg.norm(d)
        leaf_plane(w, tuple(tip + d * 1.1), (3, 2), JADE_L if i % 2 else JADE, JADE_D, _dir_rot(tuple(d)))
        mid = np.array(pts[1])
        out = np.array((mid[0], 0, mid[2]))
        out = out / np.linalg.norm(out) * 0.85 + np.array((0, -0.35, 0))
        out /= np.linalg.norm(out)
        leaf_plane(w, tuple(mid + out * 1.0), (3, 2), JADE, JADE_D, _dir_rot(tuple(out)))
    return w


# ------------------------------------------------------------------ icons
def ragnarok_icon():
    """A black greatsword split by a white seam, stars in its steel, held in a broken golden halo."""
    s = Sprite()
    edge, edge_d, body, body_d = "#d6ccff", "#4a3c7c", "#1c1430", "#0e0a18"
    stars = {(8, 6), (11, 5), (12, 2), (6, 10)}
    for y in range(16):
        for x in range(16):
            t, d = x - y, x + y - 15  # along the blade / across it
            if -5 <= t <= 15:
                hw = 2 if t <= 9 else 1 if t <= 13 else 0
                if abs(d) > hw:
                    continue
                if d == 0:
                    col = "#ffffff" if t > -5 else "#c9a8ff"
                elif d == -hw:
                    col = edge
                elif d < 0:
                    col = body
                else:
                    col = body_d if d == hw else body
                if (x, y) in stars and col in (body, body_d):
                    col = "#e4d4ff"
                s.px(x, y, col)
    # the guard: a gold bar across the blade's root, its ends curling up into a broken halo
    for x, y in ((2, 9), (3, 10), (5, 12), (6, 13)):
        s.px(x, y, GOLD)
    s.px(3, 9, GOLD_L).px(5, 11, GOLD_L).px(4, 10, GOLD_L).px(6, 12, GOLD)
    s.px(4, 11, "#000000").px(4, 12, "#b689ff").px(3, 11, "#7a3ac0")  # the void gem
    for x, y in ((1, 8), (1, 7), (2, 6), (7, 13), (8, 13), (9, 12)):  # the halo's arms
        s.px(x, y, GOLD)
    s.px(1, 8, GOLD_L).px(8, 13, GOLD_D)
    s.px(3, 5, "#c9a8ff").px(10, 12, "#c9a8ff")  # where it broke, light bleeding out
    # the grip, wound in violet and gold, and the star pommel
    for i, (x, y) in enumerate(((3, 12), (2, 13), (1, 14))):
        s.px(x, y, GOLD if i % 2 == 0 else "#3a2458")
        s.px(x + 1, y, "#1e1230" if i % 2 == 0 else GOLD_D)
    s.px(0, 15, "#ffffff").px(1, 15, "#c9a8ff").px(0, 14, "#c9a8ff")
    return s.outline(0.3).img


def world_tree_icon():
    """A white staff rising into a cup of boughs round a glowing world-seed, small worlds hung about it."""
    s = Sprite()
    s.shaft(1, 14, 8, BARK_L, BARK_D)
    for i in (2, 5):
        s.px(1 + i, 14 - i, GRAIN).px(2 + i, 14 - i, GOLD_D)
    s.px(0, 15, BARK_M).px(1, 15, BARK_D).px(0, 14, BARK_D)  # roots
    s.stamp([
        "...jJj....",
        ".jJbWbJj..",
        ".jbsSSsbj.",
        "jbsSCCSsbJ",
        "JbSCCCCSbj",
        ".bsSCCSsb.",
        ".jbsSSsbj.",
        "..bbsbbj..",
    ], {"b": BARK, "W": BARK_L, "j": JADE, "J": JADE_L, "s": SEED_E, "S": SEED_M, "C": SEED_C}, 6, 0)
    for (x, y), c in zip(((5, 2), (16 - 1, 6), (12, 9), (6, 7), (10, 0)), (WORLDS[3], WORLDS[7], WORLDS[5], WORLDS[0], WORLDS[2])):
        s.px(x, y, c)
    return s.outline(0.35).img


WEAPONS = {"ragnarok_blade": ragnarok_blade, "world_tree_staff": world_tree_staff}
ICONS = {"ragnarok_blade": ragnarok_icon, "world_tree_staff": world_tree_icon}
