"""The Dragon Emperor's Plate: a god-tier armour set worn as 3D models, painted at 4 texels per unit.

Crimson dragon-scale plate edged in gold, with molten ember light glowing between the plates. The four
pieces are built on the player's skeleton the way tools/gen/armour3d.py builds the older sets (parts hang
from bones named after the player's, the wearer faces -Z), so they follow every move the wearer makes.

    helmet      Helm of the Dragon Emperor          a dragon's head: snout and teeth over the brow, amber eyes,
                                                    great swept-back horns, a crown of gold spines, scaled jaws
    chestplate  Breastplate of the Dragon Emperor   overlapping scale plates, an ember heart in gold talons, a
                                                    gorget, pauldrons folded like wings, vambraces, wings behind
    leggings    Greaves of the Dragon Emperor       a scaled fauld and tassets, a tail behind, plated thighs,
                                                    spiked knees
    boots       Sabatons of the Dragon Emperor      dragon talons at the toes, scaled ankles, ember seams

Exports SET_KEY, build(), ICONS and PALETTE (see the bottom of the file).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))

from modelkit import shade, mix, rgba, TRANSPARENT  # noqa: E402
from armour3d import Piece, rot_matrix  # noqa: E402
import icons  # noqa: E402

SET_KEY = "dragon_emperor"
RES = 4

# ------------------------------------------------------------------ colours
CRIMSON = "#a3141f"
CRIMSON_L = "#d63a3c"
CRIMSON_D = "#5e0b13"
CRIMSON_DD = "#2c0509"
MAIL = "#6e0e17"  # the finer scale mail under the plates
GOLD = "#e2b23d"
GOLD_L = "#ffe58a"
GOLD_D = "#9a6514"
GOLD_DD = "#5a3608"
EMBER = "#ff8a1c"
EMBER_L = "#ffd667"
EMBER_D = "#e0520e"
AMBER = "#ffc21f"
HORN = "#3a1418"
HORN_M = "#7a2a22"
IVORY = "#f3e7c6"
IVORY_D = "#c2ab78"

PALETTE = dict(plate=CRIMSON, light=CRIMSON_L, dark=CRIMSON_D, glow=EMBER)


# ------------------------------------------------------------------ painting
def _put(face, x, y, color):
    face.px(x, y, color)


def scales(face, base, cw=8, ch=5, rim=None, flip=False, region=None, phase=0.0, keel=True, light=1.32):
    """Overlapping dragon scales: rows of round-bottomed scales, each row half a scale across from the last,
    the upper row lying over the lower. `flip` turns them to point up (rows 0 at the bottom)."""
    x0, y0, x1, y1 = region or (0, 0, face.w, face.h)
    lt, dk, ddk = shade(base, light), shade(base, 0.72), shade(base, 0.5)
    rim = rim or shade(base, 0.55)
    hh = y1 - y0
    for y in range(y0, y1):
        for x in range(x0, x1):
            py = (y - y0) + 0.5
            if flip:
                py = hh - py
            px_ = x - x0 + 0.5 + phase
            col = ddk
            jtop = int(py // ch)
            for j in range(jtop - 1, jtop + 1):
                off = (j % 2) * cw / 2
                i = round((px_ - off - cw / 2) / cw)
                cx = i * cw + off + cw / 2
                dx = (px_ - cx) / (cw / 2 + 0.35)
                dy = (py - j * ch) / (ch * 1.55)
                if dy < 0 or dy >= 1:
                    continue
                r = math.hypot(dx, dy)
                if r < 1:
                    tint = 0.95 + 0.1 * (((i * 73856093) ^ (j * 19349663)) % 7) / 6
                    if r > 0.8 and dy > 0.4:
                        col = rim
                    elif r > 0.8:
                        col = dk
                    else:
                        col = mix(lt, base, min(1.0, dy * 1.2))
                        if -0.65 < dx < -0.05 and 0.25 < dy < 0.5:
                            col = shade(col, 1.12)  # the glint
                        if dx > 0.45:
                            col = shade(col, 0.88)
                        if keel and abs(dx) < 0.12 and dy > 0.2:
                            col = shade(col, 1.08)
                        col = shade(col, tint)
                    break
            face.px(x, y, col)
    return face


def grain(face, amount=4, seed=0):
    face.noise(amount, seed)
    return face


def plate(face, base, region=None, top=1.12, bottom=0.78):
    """A smooth plate: lit at the top, shaded towards the bottom, a bright upper rim and a dark lower one."""
    x0, y0, x1, y1 = region or (0, 0, face.w, face.h)
    n = max(1, y1 - y0 - 1)
    for y in range(y0, y1):
        f = top + (bottom - top) * (y - y0) / n
        for x in range(x0, x1):
            face.px(x, y, shade(base, f))
    face.fill(shade(base, 1.35), x0, y0, x1, y0 + 1)
    face.fill(shade(base, 0.55), x0, y1 - 1, x1, y1)
    return face


def gold_band(face, y0, y1, engraved=True, x0=0, x1=None):
    """A band of gold: a bright upper edge, a dark lower one and, where it is wide enough, an engraved scroll."""
    x1 = face.w if x1 is None else x1
    face.fill(GOLD, x0, y0, x1, y1)
    face.fill(GOLD_L, x0, y0, x1, y0 + 1)
    face.fill(GOLD_D, x0, y1 - 1, x1, y1)
    if engraved and y1 - y0 >= 4:
        for x in range(x0, x1):
            k = (x - x0) % 6
            ym = y0 + 1 + (1 if k in (1, 2) else 2 if k in (4, 5) else (1 if k == 0 else 2))
            if k in (0, 3):
                face.px(x, y0 + 1, GOLD_D)
                face.px(x, y0 + 2, GOLD_D)
            else:
                face.px(x, ym, GOLD_D)
    return face


def gold_frame(face, w=1, sides="tblr"):
    """A gold edge round a face: lit on the top and left, darker on the bottom and right."""
    W, H = face.w, face.h
    for i in range(w):
        lit = GOLD_L if i == 0 else GOLD
        if "t" in sides:
            face.fill(lit, 0, i, W, i + 1)
        if "l" in sides:
            face.fill(GOLD if i else GOLD_L, i, 0, i + 1, H)
        if "b" in sides:
            face.fill(GOLD_D if i == 0 else GOLD, 0, H - 1 - i, W, H - i)
        if "r" in sides:
            face.fill(GOLD_D if i == 0 else GOLD, W - 1 - i, 0, W - i, H)
    return face


def rivets(face, pts):
    for x, y in pts:
        face.px(x, y, GOLD_L)
        face.px(x + 1, y, GOLD)
        face.px(x, y + 1, GOLD)
        face.px(x + 1, y + 1, GOLD_D)


def ember(cube, hot=EMBER_L, mid=EMBER, edge=EMBER_D):
    """A glowing part: hot in the middle, deeper orange at the edges."""
    for f in cube.faces:
        W, H = f.w, f.h
        for y in range(H):
            for x in range(W):
                ex = min(x, W - 1 - x) / max(1, W / 2)
                ey = min(y, H - 1 - y) / max(1, H / 2)
                t = min(ex, ey) if min(W, H) > 2 else max(ex, ey)
                f.px(x, y, mix(edge, hot, min(1.0, t * 1.6)) if min(W, H) > 2 else mix(mid, hot, t))
    return cube


def clear(face):
    face.fill(TRANSPARENT)
    return face


def teeth_down(face, period=4, color=IVORY, shadow=IVORY_D):
    """A row of teeth pointing down: triangles with the space between them cut away."""
    W, H = face.w, face.h
    for x in range(W):
        k = (x % period) + 0.5
        half = period / 2
        depth = H * (1 - abs(k - half) / half)
        for y in range(H):
            if y < max(1, depth):
                face.px(x, y, color if k < half else shadow)
            else:
                face.px(x, y, TRANSPARENT)


def teeth_up(face, period=4, color=IVORY, shadow=IVORY_D):
    W, H = face.w, face.h
    for x in range(W):
        k = (x % period) + 0.5
        half = period / 2
        depth = H * (1 - abs(k - half) / half)
        for y in range(H):
            if H - 1 - y < max(1, depth):
                face.px(x, y, color if k < half else shadow)
            else:
                face.px(x, y, TRANSPARENT)


def scalloped_bottom(face, period=6, depth=2):
    """Round-bottomed scale edges cut into the lower rows (the gaps go transparent)."""
    W, H = face.w, face.h
    for x in range(W):
        k = (x % period + 0.5) / period * 2 - 1
        cut = int(round(depth * (abs(k) ** 2)))
        for y in range(H - cut, H):
            face.px(x, y, TRANSPARENT)
        if H - cut - 1 >= 0:
            face.px(x, H - cut - 1, GOLD_D)


def horn(p, part, start, segs, base=HORN, tip=GOLD, rings=3, mid=None):
    """A horn, claw or spike: boxes end to end, each turned from facing forward (-Z) by a pitch (negative is
    up) and a yaw (positive turns to the wearer's right, -X). segs = [(length, pitch, yaw, thick, inflate)].
    Coloured from `base` at the root to `tip`, with ridged rings."""
    pos = np.array(start, float)
    n = len(segs)
    total = sum(s[0] for s in segs)
    done = 0.0
    out = []
    for i, (length, pitch, yaw, thick, infl) in enumerate(segs):
        origin = (pos[0] - thick / 2, pos[1] - thick / 2, pos[2] - length)
        c = p.box(part, origin, (thick, thick, length), base, inflate=infl, noise=2, rotation=(pitch, yaw, 0), pivot=tuple(pos))
        L = length * RES

        def col(t_along):  # t_along 0 at the root end of this box, 1 at its tip end
            t = (done + t_along * length) / total
            m = mid or (HORN_M if base == HORN else mix(base, tip, 0.5))
            cc = mix(base, m, min(1, t * 1.6)) if t < 0.62 else mix(m, tip, (t - 0.62) / 0.38)
            ring = int(t_along * L) % rings == 0 and t < 0.85
            return shade(cc, 0.72) if ring else cc
        for f, along_x, reverse in ((c.right, True, False), (c.left, True, True), (c.top, False, False), (c.bottom, False, True)):
            for y in range(f.h):
                for x in range(f.w):
                    a = (x if along_x else y) + 0.5
                    t_al = a / L
                    if reverse:
                        t_al = 1 - t_al
                    cc = col(t_al)
                    if f is c.top or (along_x and y == 0):
                        cc = shade(cc, 1.18)
                    if f is c.bottom:
                        cc = shade(cc, 0.8)
                    f.px(x, y, cc)
        c.front.fill(col(1.0))
        c.back.fill(col(0.0))
        out.append(c)
        done += length
        pos = pos + rot_matrix(pitch, yaw, 0) @ np.array([0, 0, -(length + 2 * min(infl, 0))], float)
    return out


def mirror_segs(segs):
    return [(l, pt, -yw, t, i) for (l, pt, yw, t, i) in segs]


def mx(v):
    return (-v[0], v[1], v[2])


def tp(point, rotation, pivot):
    """Where a point lands when turned as a cube with that rotation and pivot is turned."""
    pv = np.array(pivot, float)
    return tuple(rot_matrix(*rotation) @ (np.array(point, float) - pv) + pv)


def both(fn):
    """Calls fn(side) for the right side (+1: as written, -X) and the mirrored left side (-1)."""
    fn(1)
    fn(-1)


# ================================================================== helmet
def helmet():
    p = Piece(SET_KEY, "helmet", res=RES)
    H = "head"

    # the helm itself: scales flowing back over the crown, a dragon's face in front
    shell = p.box(H, (-4, 24, -4), (8, 8, 8), CRIMSON, inflate=1.0)
    for f in (shell.right, shell.left, shell.back):
        scales(f, CRIMSON, cw=8, ch=5)
        grain(f, 3, 1)
        gold_band(f, f.h - 3, f.h, engraved=False)
    shell.back.fill(GOLD_D, 15, 0, 17, 29)
    shell.back.fill(GOLD, 15, 0, 16, 29)
    scales(shell.top, CRIMSON, cw=8, ch=5, flip=True)
    grain(shell.top, 3, 2)
    shell.bottom.fill(CRIMSON_DD)
    fr = shell.front
    scales(fr, CRIMSON, cw=8, ch=5, region=(0, 0, 32, 14))
    plate(fr, CRIMSON_D, region=(0, 14, 32, 32), top=1.05, bottom=0.7)
    # the muzzle: a keel of scales down the middle, nostril-like vents to the sides, the mouth line
    scales(fr, CRIMSON, cw=4, ch=3, region=(11, 14, 21, 27), light=1.25)
    for x in (4, 7, 24, 27):
        fr.fill(CRIMSON_DD, x, 20, x + 2, 25)
        fr.fill(shade(CRIMSON_D, 1.3), x, 19, x + 2, 20)
    fr.fill(CRIMSON_DD, 2, 27, 30, 29)
    fr.fill(GOLD_D, 0, 30, 32, 31)
    fr.fill(GOLD, 0, 31, 32, 32)
    grain(fr, 3, 3)

    # eye sockets and the glowing slanted eyes
    def eye(s):
        sock = p.box(H, (s * -4.1 if s > 0 else 1.1, 27.4, -5.45), (3, 2, 1), CRIMSON_DD, inflate=-0.12,
                     rotation=(0, 0, -14 * s), pivot=(s * -2.6, 28.4, -5.0))
        sock.front.fill(CRIMSON_DD)
        sock.front.hline(0, GOLD_D)
        e = p.box(H, (s * -3.9 if s > 0 else 0.9, 27.9, -5.78), (3, 1, 1), AMBER, glow=True, inflate=-0.3,
                  rotation=(0, 0, -14 * s), pivot=(s * -2.4, 28.4, -5.1))
        ember(e, hot="#fff4b0", mid=AMBER, edge="#ff9a10")
        for f in (e.front,):
            f.fill("#fff6c8", 1 if s > 0 else 8, 1, 3 if s > 0 else 11, 3)
        # the brow ridge above, angry
        b = p.box(H, (s * -4.8 if s > 0 else 0.8, 29.3, -6.0), (4, 1, 2), CRIMSON, inflate=0.05,
                  rotation=(0, 0, -16 * s), pivot=(s * -2.6, 29.8, -5.0))
        for f in b.sides:
            plate(f, CRIMSON)
        b.front.fill(GOLD, 0, 0, 16, 1)
        b.front.fill(GOLD_D, 0, 3, 16, 4)
        scales(b.top, CRIMSON, cw=4, ch=3, flip=True)
    both(eye)

    # the upper jaw and snout over the brow
    SN = (8, 0, 0)
    SP = (0, 31.5, -5)
    snout = p.box(H, (-2.5, 30.2, -9.0), (5, 2, 4), CRIMSON, inflate=0.08, rotation=SN, pivot=SP)
    scales(snout.top, CRIMSON, cw=5, ch=3, flip=True)
    for f in (snout.right, snout.left):
        scales(f, CRIMSON, cw=4, ch=3)
        f.hline(f.h - 1, GOLD_D)
    plate(snout.front, CRIMSON)
    snout.front.fill(CRIMSON_DD, 3, 3, 6, 5)
    snout.front.fill(CRIMSON_DD, 14, 3, 17, 5)
    snout.front.hline(7, GOLD)
    snout.bottom.fill(CRIMSON_DD)
    ridge = p.box(H, (-1.5, 32.0, -8.6), (3, 1, 4), CRIMSON_L, inflate=0.0, rotation=SN, pivot=SP)
    scales(ridge.top, CRIMSON_L, cw=4, ch=3, flip=True, light=1.2)
    ridge.top.vline(5, GOLD)
    ridge.top.vline(6, GOLD_L)
    for f in (ridge.right, ridge.left, ridge.front):
        plate(f, CRIMSON)
        f.hline(0, GOLD)
    # nostrils breathing embers
    for x in (-2.1, 1.1):
        n = p.box(H, (x, 31.1, -9.35), (1, 1, 1), EMBER, glow=True, inflate=-0.3, rotation=SN, pivot=SP)
        ember(n)
    # upper teeth along the front and sides of the jaw, fangs at the corners
    t = p.box(H, (-2.5, 29.4, -9.0), (5, 1, 1), IVORY, inflate=-0.02, rotation=SN, pivot=SP)
    teeth_down(t.front)
    teeth_down(t.back)
    for f in (t.right, t.left):
        teeth_down(f)
    t.top.fill(IVORY_D)
    clear(t.bottom)

    def side_teeth(s):
        x0 = -2.45 if s > 0 else 1.45
        st = p.box(H, (x0, 29.4, -8.0), (1, 1, 3), IVORY, inflate=-0.04, rotation=SN, pivot=SP)
        for f in st.faces:
            teeth_down(f, period=3) if f in st.sides else f.fill(IVORY_D)
        clear(st.bottom)
        fang = p.box(H, (s * -2.55 if s > 0 else 1.55, 28.4, -9.05), (1, 2, 1), IVORY, inflate=-0.22, rotation=SN, pivot=SP)
        for f in fang.sides:
            for y in range(8):
                w = 4 - y // 2
                for x in range(4):
                    f.px(x, y, (IVORY if x < 2 else IVORY_D) if x < w else TRANSPARENT)
    both(side_teeth)

    # the brow gem: the dragon's third eye, in gold
    setting = p.box(H, (-1, 31.6, -6.4), (2, 1, 2), GOLD, inflate=0.0, rotation=(8, 0, 45), pivot=(0, 32.1, -5.4))
    gold_frame(setting.top)
    gem = p.box(H, (-0.5, 32.15, -5.9), (1, 1, 1), EMBER, glow=True, inflate=-0.05, rotation=(8, 0, 45), pivot=(0, 32.1, -5.4))
    ember(gem)

    # the gold crown: a band round the brow, with spines rising from it
    for (o, sz) in (((-5, 31.2, -5.2), (10, 1, 1)), ((-5, 31.2, 4.2), (10, 1, 1)), ((-5.2, 31.2, -5), (1, 1, 10)), ((4.2, 31.2, -5), (1, 1, 10))):
        band = p.box(H, o, sz, GOLD, inflate=0.15)
        for f in band.faces:
            f.fill(GOLD)
            if f in band.sides:
                f.hline(0, GOLD_L)
                f.hline(f.h - 1, GOLD_D)
                for x in range(3, f.w - 2, 6):
                    f.px(x, 1, GOLD_D)
                    f.px(x, 2, GOLD_D)
                    f.px(x + 1, 2, GOLD_L)
    for x, z in ((-5.75, -2.5), (-5.75, 2.0), (4.75, -2.5), (4.75, 2.0), (-3.0, 4.75), (2.0, 4.75)):
        g = p.box(H, (x, 31.35, z), (1, 1, 1), EMBER, glow=True, inflate=-0.3)
        ember(g)
    # the crest: a row of gold spines down the middle of the crown, tallest at the brow, leaning back
    for z, n, lean in ((-4.2, 3, -62), (-2.3, 3, -58), (-0.4, 3, -52), (1.5, 2, -46), (3.4, 2, -40)):
        segs = [(1, lean, 180, 1, 0.12), (1, lean + 8, 180, 1, -0.02)] + ([(1, lean + 16, 180, 1, -0.16)] if n == 3 else [])
        segs.append((1, lean + 24, 180, 1, -0.3))
        horn(p, H, (0, 32.9, z), segs, base=GOLD_D, tip="#fff3c0", rings=6)
    # a membrane of crimson between the spines
    fin = p.box(H, (-0.5, 33.0, -4.5), (1, 2, 8), CRIMSON, inflate=-0.32)
    for f in (fin.right, fin.left):
        for x in range(f.w):
            t = x / (f.w - 1) if f is fin.right else 1 - x / (f.w - 1)  # 1 at the brow
            hgt = int(round(2 + 5 * t))
            for y in range(f.h):
                f.px(x, y, mix(CRIMSON_L, CRIMSON_D, y / f.h) if f.h - 1 - y < hgt else TRANSPARENT)
    clear(fin.top)

    def crown_spines(s):
        for z, lean in ((-3.4, -60), (-0.8, -50), (1.8, -40)):
            horn(p, H, (s * -5.05, 32.7, z), [(1, lean, 160 * s, 1, 0.1), (1, lean + 15, 165 * s, 1, -0.1), (1, lean + 25, 170 * s, 1, -0.3)],
                 base=GOLD_D, tip="#fff3c0", rings=6)
    both(crown_spines)

    # the great horns, swept back from the temples, and smaller horns behind them
    great = [(3, -38, 152, 2, 0.12), (3, -14, 160, 2, -0.02), (3, 4, 166, 2, -0.18), (2, -10, 172, 1, 0.12), (2, -32, 176, 1, -0.12)]
    horn(p, H, (-4.6, 31.2, -1.2), great)
    horn(p, H, (4.6, 31.2, -1.2), mirror_segs(great))
    small = [(2, -20, 150, 1, 0.15), (2, -5, 160, 1, 0.0), (1, -25, 170, 1, -0.15)]
    horn(p, H, (-4.9, 28.6, 1.0), small)
    horn(p, H, (4.9, 28.6, 1.0), mirror_segs(small))
    tiny = [(1, -5, 160, 1, 0.05), (1, -20, 170, 1, -0.2)]
    horn(p, H, (-4.9, 26.2, 2.8), tiny)
    horn(p, H, (4.9, 26.2, 2.8), mirror_segs(tiny))

    # the cheek guards: scaled jaws, with teeth along the lower jaw and a chin of gold
    def jaw(s):
        x = -5.75 if s > 0 else 4.75
        ck = p.box(H, (x, 23.4, -5.2), (1, 5, 7), CRIMSON, inflate=0.1)
        for f in (ck.right, ck.left):
            scales(f, CRIMSON, cw=5, ch=4)
            grain(f, 3, 5)
            f.fill(GOLD, 0, f.h - 2, f.w, f.h)
            f.hline(f.h - 1, GOLD_D)
        plate(ck.front, CRIMSON)
        gold_frame(ck.front)
        ck.top.fill(GOLD)
        mand = p.box(H, (s * -5.5 if s > 0 else 2.5, 22.7, -6.6), (3, 2, 5), CRIMSON, inflate=0.0,
                     rotation=(0, -12 * s, 0), pivot=(s * -4.5, 23.5, -1.6))
        for f in (mand.right, mand.left):
            scales(f, CRIMSON, cw=5, ch=4)
            f.hline(f.h - 1, GOLD_D)
            f.hline(f.h - 2, GOLD)
        plate(mand.front, CRIMSON_D)
        mand.top.fill(CRIMSON_D)
        lt = p.box(H, (s * -4.9 if s > 0 else 2.9, 24.4, -6.5), (2, 1, 4), IVORY, inflate=-0.05,
                   rotation=(0, -12 * s, 0), pivot=(s * -4.5, 23.5, -1.6))
        for f in lt.sides:
            teeth_up(f, period=3)
        clear(lt.top)
        # a spike at the back of the jaw
        horn(p, H, (s * -5.6, 25.2, 1.6), [(2, 10, 165 * s, 1, 0.0), (1, 0, 172 * s, 1, -0.25)], base=CRIMSON_D, tip=GOLD)
    both(jaw)
    chin = p.box(H, (-3, 22.6, -6.9), (6, 1, 2), GOLD, inflate=0.05)
    gold_frame(chin.front)
    chin.front.fill(GOLD_D, 10, 1, 14, 3)
    chin.top.fill(GOLD)
    ct = p.box(H, (-2.5, 23.6, -6.6), (5, 1, 1), IVORY, inflate=-0.05)
    for f in ct.sides:
        teeth_up(f, period=4)
    clear(ct.top)

    # the neck guard: two plates of scales flaring out behind
    for i, (y, w, ang) in enumerate(((22.0, 8, 12),)):
        ng = p.box(H, (-w / 2, y, 4.0), (w, 2, 1), CRIMSON, inflate=0.1,
                   rotation=(ang, 0, 0), pivot=(0, y + 2, 4.5))
        scales(ng.back, CRIMSON, cw=8, ch=5)
        scalloped_bottom(ng.back, period=6, depth=2)
        gold_band(ng.back, 0, 2, engraved=False)
        plate(ng.front, CRIMSON_D)
        for f in (ng.right, ng.left):
            plate(f, CRIMSON)
    return p


# ============================================================== chestplate
def chestplate():
    p = Piece(SET_KEY, "chestplate", res=RES)
    B = "body"

    core = p.box(B, (-4, 12, -2), (8, 12, 4), MAIL, inflate=1.0)
    for f in core.sides:
        scales(f, MAIL, cw=4, ch=3)
        grain(f, 3, 11)
    core.top.fill(CRIMSON_D)
    # the back: plates of scales with a gold spine down the middle
    bk = core.back
    scales(bk, CRIMSON, cw=8, ch=5)
    bk.fill(GOLD_D, 15, 0, 17, bk.h)
    bk.fill(GOLD, 15, 0, 16, bk.h)
    gold_band(bk, bk.h - 4, bk.h)
    gold_band(core.front, core.front.h - 4, core.front.h)
    for f in (core.right, core.left):
        gold_band(f, f.h - 4, f.h, engraved=False)

    # the pectoral plates: great scales rimmed with gold
    def pec(s):
        x = -4.6 if s > 0 else 0.6
        c = p.box(B, (x, 18.6, -3.5), (4, 5, 1), CRIMSON, inflate=0.1, rotation=(0, 12 * s, 0), pivot=(s * -0.6, 21, -3))
        scales(c.front, CRIMSON, cw=8, ch=5, rim=GOLD_D)
        grain(c.front, 3, 13)
        gold_frame(c.front, 1)
        # an engraved claw-mark arc of gold across the top
        for x in range(16):
            y = 2 + int(round(((x - 7.5) / 7.5) ** 2 * 2))
            c.front.px(x, y, GOLD)
        for f in (c.right, c.left, c.top, c.bottom):
            plate(f, GOLD)
    both(pec)

    # the heart: an ember gem in a diamond of gold, held by gold talons
    hs = p.box(B, (-1.5, 18.5, -4.0), (3, 3, 1), GOLD, inflate=0.0, rotation=(0, 0, 45), pivot=(0, 20, -3.5))
    gold_frame(hs.front, 2)
    hs.front.fill(GOLD_DD, 2, 2, 10, 10)
    for f in (hs.right, hs.left, hs.top, hs.bottom):
        f.fill(GOLD)
    heart = p.box(B, (-1, 19, -4.45), (2, 2, 1), EMBER, glow=True, inflate=-0.08, rotation=(0, 0, 45), pivot=(0, 20, -3.95))
    ember(heart, hot="#fff2a8")
    heart.front.fill("#fff8d8", 2, 2, 4, 4)
    for (ox, oy, rz) in ((0, 1.6, 0), (-1.6, 0, 90), (1.6, 0, -90), (0, -1.6, 180)):
        tal = p.box(B, (ox - 0.5, 20 + oy - 0.5, -4.75), (1, 1, 1), GOLD_L, inflate=-0.2, rotation=(0, 0, rz), pivot=(ox, 20 + oy, -4.25))
        plate(tal.front, GOLD)
    # embers flowing from the heart: glowing veins under the pectorals and between the plates of the belly
    for y in (18.15,):
        v = p.box(B, (-4, y, -3.35), (8, 1, 1), EMBER, glow=True, inflate=-0.36)
        ember(v)

    # the belly: three lames, each lower edge kicked out, ember light glowing between them
    for i, y in enumerate((16.05, 13.85, 11.65)):
        w = 9 if i == 0 else 8
        lame = p.box(B, (-w / 2, y, -3.55), (w, 2, 1), CRIMSON, inflate=0.05 + 0.04 * i,
                     rotation=(-9, 0, 0), pivot=(0, y + 2, -3.0))
        scales(lame.front, CRIMSON, cw=8, ch=5, phase=i * 3)
        grain(lame.front, 3, 20 + i)
        lame.front.fill(GOLD, 0, 0, lame.front.w, 1)
        lame.front.fill(GOLD_D, 0, lame.front.h - 1, lame.front.w, lame.front.h)
        lame.front.fill(GOLD_L, lame.front.w // 2 - 1, 0, lame.front.w // 2 + 1, lame.front.h)
        for f in (lame.right, lame.left, lame.bottom, lame.top):
            plate(f, GOLD)
        if i < 2:
            sv = p.box(B, (-4, y - 0.62, -3.3), (8, 1, 1), EMBER, glow=True, inflate=-0.36)
            ember(sv)

    # the gorget: a standing collar of gold-edged scale
    gf = p.box(B, (-4.5, 23.4, -3.7), (9, 2, 1), CRIMSON, inflate=0.05, rotation=(16, 0, 0), pivot=(0, 23.4, -3.2))
    scales(gf.front, CRIMSON, cw=5, ch=3, flip=True)
    gold_band(gf.front, 0, 2, engraved=False)
    gf.front.fill(GOLD_D, 0, 7, 36, 8)
    gf.top.fill(GOLD)

    def collar(s):
        c = p.box(B, (-5.55 if s > 0 else 4.55, 23.4, -3.1), (1, 2, 6), CRIMSON, inflate=0.05,
                  rotation=(0, 0, -14 * s), pivot=(s * -5.0, 23.4, 0))
        for f in (c.right, c.left):
            scales(f, CRIMSON, cw=5, ch=3, flip=True)
            gold_band(f, 0, 2, engraved=False)
        c.top.fill(GOLD)
    both(collar)
    gb = p.box(B, (-4.5, 23.4, 2.7), (9, 3, 1), CRIMSON, inflate=0.05, rotation=(-14, 0, 0), pivot=(0, 23.4, 3.2))
    scales(gb.back, CRIMSON, cw=5, ch=3, flip=True)
    gold_band(gb.back, 0, 2, engraved=False)
    gb.top.fill(GOLD)

    # spine ridge between the wings
    for y in (14.0, 16.4, 18.8):
        sp = p.box(B, (-0.5, y, 2.75), (1, 1, 1), GOLD, inflate=0.0, rotation=(45, 0, 0), pivot=(0, y + 0.5, 3.25))
        for f in sp.faces:
            plate(f, GOLD, top=1.3, bottom=0.75)

    _arms(p)
    _wings(p)
    return p


def _arms(p):
    """Scale-mail sleeves, pauldrons folded like dragon wings with gold claws, scaled vambraces."""
    for s, part, x in ((1, "rightArm", -8), (-1, "leftArm", 4)):
        out = x if s > 0 else x + 4  # the outer side of the arm
        sleeve = p.box(part, (x, 16, -2), (4, 8, 4), MAIL, inflate=0.62)
        for f in sleeve.sides:
            scales(f, MAIL, cw=4, ch=3)
            grain(f, 3, 30)
        # the vambrace: a cuff and a plate with a groove of ember light between them
        for k, (y, h) in enumerate(((12, 1), (15.2, 2))):
            vb = p.box(part, (x, y, -2), (4, h, 4), CRIMSON, inflate=0.92)
            for f in vb.sides:
                scales(f, CRIMSON, cw=5, ch=4, flip=True, phase=1 + k)
                grain(f, 3, 31 + k)
                if k == 0:
                    gold_band(f, f.h - 3, f.h, engraved=False)
                    gold_band(f, 0, 2, engraved=False)
                else:
                    gold_band(f, f.h - 4, f.h)
                    f.fill(GOLD_D, 0, 0, f.w, 1)
            vb.top.fill(GOLD)
            vb.bottom.fill(GOLD_D)
        seam = p.box(part, (x, 13.6, -2), (4, 1, 4), EMBER, glow=True, inflate=0.72)
        ember(seam)
        # a fin of gold scales along the outer side of the forearm
        for k, (y, l) in enumerate(((16.6, 2), (15.0, 2))):
            ox = out - s * 1.02
            fin = p.box(part, (ox - 0.5, y, -0.6), (1, 1, l), GOLD, inflate=-0.18,
                        rotation=(-32, 0, 0), pivot=(ox, y + 0.5, 0))
            for f in fin.faces:
                plate(f, GOLD, top=1.3, bottom=0.8)

        # the pauldron: a domed cap of scales, and below it three folds hanging like a folded wing
        pv = (s * -5.0, 24.0, 0)
        cap_rot = (0, 0, -16 * s)
        cap = p.box(part, (x - 1.0 if s > 0 else x - 1.0, 22.2, -3.2), (6, 2, 7), CRIMSON, inflate=0.1, rotation=cap_rot, pivot=pv)
        scales(cap.top, CRIMSON, cw=8, ch=5, flip=s < 0, light=1.4)
        grain(cap.top, 3, 40)
        cap.top.border(GOLD)
        for f in cap.sides:
            plate(f, CRIMSON_D)
            f.fill(GOLD, 0, f.h - 3, f.w, f.h - 1)
            f.hline(f.h - 1, GOLD_D)
        cap2 = p.box(part, (x - 0.2 if s > 0 else x - 0.8, 23.6, -2.4), (5, 1, 5), CRIMSON, inflate=0.05, rotation=cap_rot, pivot=pv)
        scales(cap2.top, CRIMSON_L, cw=5, ch=4, flip=s < 0, light=1.25)
        cap2.top.border(GOLD_D)
        for f in cap2.sides:
            plate(f, GOLD)
        for i, (dy, dz, depth, height, flare) in enumerate(((0.0, -3.0, 7, 5, 12), (-1.3, -2.7, 6, 5, 24), (-2.6, -2.3, 5, 4, 36))):
            ox = out - s * (1.3 + 0.35 * i)
            top = 22.6 + dy
            rot = (0, 0, -flare * s)
            fpv = (ox, top, 0)
            fold = p.box(part, (ox - 0.5, top - height, dz), (1, height, depth), CRIMSON, inflate=0.02, rotation=rot, pivot=fpv)
            for f in (fold.right, fold.left):
                # the membrane of the fold: ribs fanning from the front top, a scalloped hem rimmed with gold
                front_at_right = f is fold.right
                W, Hh = f.w, f.h
                for yy in range(Hh):
                    for xx in range(W):
                        u = (W - 1 - xx) / (W - 1) if front_at_right else xx / (W - 1)  # 0 at the front
                        v = yy / (Hh - 1)
                        col = mix(CRIMSON_L, CRIMSON_D, min(1, 0.25 + 0.5 * v + 0.35 * u))
                        f.px(xx, yy, col)
                for r in range(1, 4):
                    for yy in range(Hh):
                        u = r / 4 * (yy / (Hh - 1)) * 0.95 + 0.02
                        xx = int(round((1 - u) * (W - 1))) if front_at_right else int(round(u * (W - 1)))
                        f.px(xx, yy, CRIMSON_DD)
                f.hline(0, GOLD_L)
                f.hline(1, GOLD_D)
                scalloped_bottom(f, period=max(5, W // 4), depth=3)
            plate(fold.front, CRIMSON_D)
            fold.front.hline(0, GOLD_L)
            plate(fold.back, CRIMSON_D)
            fold.top.fill(GOLD)
            clear(fold.bottom)
            # a gold claw at the tip of the fold: forward and down
            tip = tp((ox, top - height + 0.4, dz + 0.3), rot, fpv)
            horn(p, part, tip, [(1, 30, 12 * s, 1, -0.1), (1, 75, 12 * s, 1, -0.28)], base=GOLD, tip=GOLD_L, rings=8)
        # the wing's leading bone along the top of the shoulder, ending in front in a great gold claw
        root = tp((x + 2.0, 24.55, 2.8), cap_rot, pv)
        horn(p, part, root, [(3, -6, 0, 1, 0.12), (2, -14, 0, 1, 0.02), (1, -45, 0, 1, -0.08), (1, -95, 0, 1, -0.24)],
             base=CRIMSON_D, tip=GOLD_L, rings=4)
        back = tp((x + 2.0, 24.4, 3.0), cap_rot, pv)
        horn(p, part, back, [(2, -30, 172 * s, 1, 0.05), (1, -50, 176 * s, 1, -0.22)], base=CRIMSON_D, tip=GOLD)


def _wing_canvas(w, h, outer_left):
    """A folded dragon wing painted on a w x h canvas: the arm bone along the top from the root (inner side)
    to the wrist at the outer top corner, finger bones fanning down, a scalloped trailing edge."""
    S = 1
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def P(u, v):  # u: 0 inner .. 1 outer, v: 0 top .. 1 bottom
        x = (1 - u) * (w - 1) if outer_left else u * (w - 1)
        return (x * S, v * (h - 1) * S)
    wrist = (0.92, 0.02)
    tips = [(1.0, 0.72), (0.74, 0.98), (0.44, 0.9), (0.14, 0.78)]
    root_top, root_bot = (0.0, 0.3), (0.0, 0.62)
    poly = [P(*root_top), P(*wrist)]
    edge = [tips[0]] + tips[1:] + [root_bot]
    poly.append(P(*tips[0]))
    for a, b in zip(edge, edge[1:]):
        for k in range(1, 7):
            t = k / 7
            u = a[0] + (b[0] - a[0]) * t
            v = a[1] + (b[1] - a[1]) * t - math.sin(math.pi * t) * 0.07
            poly.append(P(u, v))
        poly.append(P(*b))
    d.polygon(poly, fill=rgba(CRIMSON))
    a = np.asarray(img).copy()
    inside = a[..., 3] > 0
    # the membrane: darker towards the root and the bottom, a warm translucence near the bones
    yy, xx = np.mgrid[0:h, 0:w]
    u = (1 - xx / (w - 1)) if outer_left else xx / (w - 1)
    v = yy / (h - 1)
    base = np.array(rgba(CRIMSON)[:3], float)
    dark = np.array(rgba(CRIMSON_DD)[:3], float)
    warm = np.array(rgba("#c8301e")[:3], float)
    lite = np.array(rgba(CRIMSON_L)[:3], float)
    t = np.clip(0.1 + 0.75 * v - 0.3 * u, 0, 1)[..., None]
    col = np.where(t < 0.4, lite * (1 - t / 0.4) + base * (t / 0.4), base * (1 - (t - 0.4) / 0.6) + dark * ((t - 0.4) / 0.6) * 0.8 + base * 0.2 * ((t - 0.4) / 0.6))
    col = col * 0.85 + warm * 0.15
    a[..., :3] = np.where(inside[..., None], col, 0).astype(np.uint8)
    img = Image.fromarray(a, "RGBA")
    d = ImageDraw.Draw(img)
    # the finger bones, then the arm bone over them
    for tip in tips:
        d.line([P(*wrist), P(*tip)], fill=rgba(CRIMSON_DD), width=2)
        d.line([P(*wrist), P(*tip)], fill=rgba(GOLD_D), width=1)
    d.line([P(*root_top), P(*wrist)], fill=rgba(GOLD_D), width=4)
    d.line([P(*root_top), P(*wrist)], fill=rgba(GOLD), width=2)
    # the trailing edge rimmed in gold
    a = np.asarray(img).copy()
    inside = a[..., 3] > 0
    below = np.zeros_like(inside)
    below[:-1] = inside[1:]
    rim = inside & ~below
    a[rim] = rgba(GOLD_D)
    return Image.fromarray(a, "RGBA")


def _wings(p):
    """Small folded dragon wings on the back."""
    for s in (1, -1):
        rot = (6, 22 * s, 0)
        pv = (s * -1.0, 20.0, 3.9)
        x0 = -7.0 if s > 0 else 1.0
        mem = p.box("body", (x0, 12.0, 3.5), (6, 15, 1), CRIMSON, inflate=-0.38, rotation=rot, pivot=pv)
        # the back face (+Z, seen from behind): its left column is the wearer's left (+X)
        mem.back.img.paste(_wing_canvas(mem.back.w, mem.back.h, outer_left=s < 0), (mem.back.x, mem.back.y))
        mem.front.img.paste(_wing_canvas(mem.front.w, mem.front.h, outer_left=s > 0), (mem.front.x, mem.front.y))
        for f in (mem.right, mem.left, mem.top, mem.bottom):
            clear(f)
        # the arm bone, in 3D, along the top edge: root to wrist, then the claw at the wrist
        root = tp((s * -1.38, 22.35, 4.0), rot, pv)
        wrist_l = (s * -6.2, 26.34, 4.0)
        wrist = tp(wrist_l, rot, pv)
        dv = np.array(wrist) - np.array(root)
        length = float(np.linalg.norm(dv))
        yaw = math.degrees(math.atan2(-dv[0], -dv[2]))
        pitch = -math.degrees(math.atan2(dv[1], math.hypot(dv[0], dv[2])))
        horn(p, "body", root, [(int(round(length)), pitch, yaw, 1, 0.0)], base=GOLD_D, tip=GOLD, rings=5)
        horn(p, "body", wrist, [(1, -50, yaw, 1, 0.0), (1, -20, yaw, 1, -0.15), (1, 30, yaw, 1, -0.3)],
             base=GOLD_D, tip=GOLD_L, rings=8)


# ================================================================ leggings
def leggings():
    p = Piece(SET_KEY, "leggings", res=RES)
    B = "body"
    belt = p.box(B, (-4, 11, -2), (8, 2, 4), GOLD, inflate=1.15)
    for f in belt.sides:
        gold_band(f, 0, f.h)
        f.fill(CRIMSON_D, 0, 3, f.w, 5)
        for x in range(1, f.w, 4):
            f.px(x, 3, GOLD_D)
    # the buckle: a gold dragon's face with an ember in its brow
    bk = p.box(B, (-1.5, 10.5, -3.75), (3, 3, 1), GOLD, inflate=0.0)
    bf = bk.front
    bf.rows([
        "dGGGGGGGGGGd",
        "GLGGddddGGLG",
        "GGLdGGGGdLGG",
        "GGdGLGGLGdGG",
        "GdGL....LGdG",
        "GdGGd..dGGdG",
        "GdGGGddGGGdG",
        "GGdGGGGGGdGG",
        "dGGdLGGLdGGd",
        ".dGGdGGdGGd.",
        "..ddGGGGdd..",
        "....dddd....",
    ], {"G": GOLD, "L": GOLD_L, "d": GOLD_D})
    bf.fill(EMBER_D, 5, 4, 7, 6)
    for f in (bk.right, bk.left, bk.top, bk.bottom):
        plate(f, GOLD)
    gem = p.box(B, (-0.5, 11.75, -4.05), (1, 1, 1), EMBER, glow=True, inflate=-0.18)
    ember(gem)

    # the fauld in front: a short apron of scales between the thighs
    ap = p.box(B, (-2, 6.6, -3.45), (4, 4, 1), CRIMSON, inflate=0.0, rotation=(-6, 0, 0), pivot=(0, 10.6, -3.0))
    scales(ap.front, CRIMSON, cw=5, ch=4)
    scalloped_bottom(ap.front, period=5, depth=2)
    ap.front.fill(GOLD, 0, 0, 16, 2)
    ap.front.hline(0, GOLD_L)
    ap.front.vline(0, GOLD_D)
    ap.front.vline(15, GOLD_D)
    for f in (ap.right, ap.left, ap.back, ap.bottom):
        plate(f, CRIMSON_D)

    # the tail: four plates hanging behind, each turned further back, ending in a gold blade
    pos = np.array([0.0, 11.2, 3.0])
    ang = 12
    for i, (w, h) in enumerate(((5, 3), (4, 2), (3, 2))):
        rot = (ang, 0, 0)
        c = p.box(B, (pos[0] - w / 2, pos[1] - h, pos[2]), (w, h, 1), CRIMSON, inflate=0.06 - 0.03 * i, rotation=rot, pivot=tuple(pos))
        scales(c.back, CRIMSON, cw=4, ch=3, phase=i)
        grain(c.back, 3, 50 + i)
        c.back.vline(c.back.w // 2, GOLD)
        c.back.vline(c.back.w // 2 - 1, GOLD_D)
        c.back.hline(0, GOLD)
        c.back.hline(c.back.h - 1, GOLD_D)
        for f in (c.right, c.left):
            plate(f, CRIMSON)
            f.vline(0, GOLD_D)
        plate(c.front, CRIMSON_D)
        # a dorsal spine
        sp = p.box(B, (pos[0] - 0.5, pos[1] - 1.5, pos[2] + 0.6), (1, 1, 1), GOLD, inflate=-0.12,
                   rotation=(ang + 45, 0, 0), pivot=(pos[0], pos[1] - 1.0, pos[2] + 1.1))
        for f in sp.faces:
            plate(f, GOLD, top=1.3, bottom=0.8)
        if i < 2:
            seam = p.box(B, (pos[0] - w / 2 + 0.5, pos[1] - h - 0.6, pos[2] + 0.05), (w - 1, 1, 1), EMBER, glow=True,
                         inflate=-0.34, rotation=rot, pivot=tuple(pos))
            ember(seam)
        pos = pos + rot_matrix(*rot) @ np.array([0, -h, 0], float)
        ang += 7
    tipb = p.box(B, (pos[0] - 1, pos[1] - 2, pos[2]), (2, 2, 1), GOLD, inflate=-0.1, rotation=(ang, 0, 45), pivot=(pos[0], pos[1] - 0.5, pos[2] + 0.5))
    for f in tipb.faces:
        plate(f, GOLD, top=1.25, bottom=0.8)

    for s, part, x in ((1, "rightLeg", -3.9), (-1, "leftLeg", -0.1)):
        # the thigh, plated and scaled
        th = p.box(part, (x, 5, -2), (4, 7, 4), CRIMSON, inflate=0.7)
        for f in th.sides:
            scales(f, CRIMSON, cw=5, ch=4, phase=2)
            grain(f, 3, 60)
        sh = p.box(part, (x, 0, -2), (4, 5, 4), MAIL, inflate=0.5)
        for f in sh.sides:
            scales(f, MAIL, cw=4, ch=3)
        # tassets: two lames over the front of the thigh, ember between them
        for k, (y, ang_t) in enumerate(((8.6, -7), (6.9, -12))):
            t = p.box(part, (x - 0.1, y, -3.25 - 0.1 * k), (4, 2, 1), CRIMSON, inflate=0.1,
                      rotation=(ang_t, 0, 0), pivot=(x + 2, y + 2, -2.8))
            scales(t.front, CRIMSON, cw=8, ch=5, phase=k * 3, light=1.4)
            grain(t.front, 3, 70 + k)
            gold_band(t.front, 0, 2, engraved=False)
            scalloped_bottom(t.front, period=4, depth=2)
            for f in (t.right, t.left, t.bottom):
                plate(f, GOLD)
        g = p.box(part, (x + 0.2, 8.15, -3.15), (4, 1, 1), EMBER, glow=True, inflate=-0.36)
        ember(g)
        # a tasset on the outer side of the thigh
        ox = x - 1.2 if s > 0 else x + 4.2
        side = p.box(part, (ox, 6.6, -2.2), (1, 5, 4), CRIMSON, inflate=-0.02, rotation=(0, 0, 9 * s), pivot=(ox + 0.5, 11.6, 0))
        for f in (side.right, side.left):
            scales(f, CRIMSON, cw=8, ch=5, light=1.4)
            grain(f, 3, 80)
            gold_band(f, 0, 2, engraved=False)
            scalloped_bottom(f, period=4, depth=2)
        for f in (side.front, side.back, side.bottom):
            plate(f, GOLD)
        # the knee guard and its spike
        kn = p.box(part, (x + 0.5, 4.4, -3.35), (3, 3, 1), CRIMSON, inflate=0.18)
        kf = kn.front
        scales(kf, CRIMSON, cw=4, ch=3, light=1.4)
        gold_frame(kf, 1)
        kf.fill(GOLD_D, 5, 4, 7, 9)
        for f in (kn.right, kn.left, kn.top, kn.bottom):
            plate(f, GOLD)
        horn(p, part, (x + 2.0, 6.2, -4.2), [(1, -5, 0, 1, 0.12), (1, -25, 0, 1, -0.05), (1, -45, 0, 1, -0.25)], base=GOLD_D, tip=GOLD_L, rings=8)
        kg = p.box(part, (x + 0.6, 3.85, -3.0), (3, 1, 1), EMBER, glow=True, inflate=-0.36)
        ember(kg)
        # small fins on the outer side of the knee
        horn(p, part, (x + (-0.6 if s > 0 else 4.6), 5.6, -1.8), [(1, -20, 160 * s, 1, 0.0), (1, -35, 165 * s, 1, -0.25)], base=CRIMSON_D, tip=GOLD)
    return p


# =================================================================== boots
def boots():
    p = Piece(SET_KEY, "boots", res=RES)
    for s, part, x in ((1, "rightLeg", -3.9), (-1, "leftLeg", -0.1)):
        foot = p.box(part, (x, 0.3, -2), (4, 4, 4), CRIMSON, inflate=0.9)
        for f in foot.sides:
            scales(f, CRIMSON, cw=5, ch=4, flip=False)
            grain(f, 3, 90)
            f.fill(GOLD_D, 0, f.h - 2, f.w, f.h)
            f.hline(f.h - 3, GOLD)
        foot.bottom.fill(CRIMSON_DD)
        # the ankle: a flared gold cuff with points, an ember gem in front
        for o, sz in (((x - 1, 4.7, -3.2), (6, 1, 1)), ((x - 1, 4.7, 2.2), (6, 1, 1)),
                      ((x - 1.2, 4.7, -3.0), (1, 1, 6)), ((x + 4.2, 4.7, -3.0), (1, 1, 6))):
            cuff = p.box(part, o, sz, GOLD, inflate=0.2)
            for f in cuff.sides:
                f.fill(GOLD)
                f.hline(f.h - 1, GOLD_D)
                f.hline(f.h - 2, GOLD_D)
                for xx in range(f.w):
                    k = (xx % 6 + 0.5) / 6 * 2 - 1
                    h = int(round(2.4 * (1 - abs(k))))
                    for yy in range(0, 2 - min(h, 2)):
                        f.px(xx, yy, TRANSPARENT)
                    f.px(xx, max(0, 2 - h), GOLD_L)
            clear(cuff.top)
            cuff.bottom.fill(GOLD_D)
        ag = p.box(part, (x + 1.5, 4.8, -3.75), (1, 1, 1), EMBER, glow=True, inflate=-0.15)
        ember(ag)
        # the toe: overlapping plates flowing forward, ember seams between them
        toe = p.box(part, (x, 0.0, -4.2), (4, 2, 3), CRIMSON, inflate=0.12)
        scales(toe.top, CRIMSON, cw=5, ch=4, flip=False, light=1.4)
        grain(toe.top, 3, 95)
        for f in (toe.right, toe.left):
            plate(f, CRIMSON)
            f.hline(f.h - 1, GOLD_D)
        plate(toe.front, CRIMSON_D)
        toe.front.hline(0, GOLD)
        instep = p.box(part, (x + 0.5, 1.7, -3.9), (3, 2, 2), CRIMSON, inflate=0.05, rotation=(28, 0, 0), pivot=(x + 2, 1.7, -1.9))
        scales(instep.top, CRIMSON, cw=4, ch=3, light=1.4)
        gold_frame(instep.top, 1)
        for f in instep.sides:
            plate(f, GOLD)
        seam = p.box(part, (x + 0.3, 1.9, -3.0), (3, 1, 1), EMBER, glow=True, inflate=-0.33, rotation=(28, 0, 0), pivot=(x + 2, 1.7, -1.9))
        ember(seam)
        # ember seams up the outer and inner sides of the boot
        for sx in (x - 1.0, x + 4.0):
            v = p.box(part, (sx - 0.5, 1.4, -0.5), (1, 3, 1), EMBER, glow=True, inflate=-0.32)
            ember(v)
        # the talons: three gold claws curving down from the toes, a spur behind
        for dx, yaw in ((0.6, 14), (2.0, 0), (3.4, -14)):
            horn(p, part, (x + dx, 0.95, -4.15), [(1, 5, yaw, 1, 0.08), (1, 35, yaw, 1, -0.06), (1, 70, yaw, 1, -0.25)],
                 base=GOLD_D, tip=IVORY, rings=8)
        horn(p, part, (x + 2.0, 1.4, 2.9), [(1, 15, 180, 1, 0.05), (1, 45, 180, 1, -0.22)], base=GOLD_D, tip=IVORY, rings=8)
        # scale plates over the ankle bone on the outer side
        ox = x - 1.3 if s > 0 else x + 4.3
        ank = p.box(part, (ox - 0.5, 2.2, -1.5), (1, 3, 3), CRIMSON, inflate=-0.05)
        for f in (ank.right, ank.left):
            scales(f, CRIMSON, cw=4, ch=3, light=1.4)
            gold_frame(f, 1)
        for f in (ank.front, ank.back, ank.top, ank.bottom):
            plate(f, GOLD)
    return p


def build():
    return {"helmet": helmet(), "chestplate": chestplate(), "leggings": leggings(), "boots": boots()}


# ==================================================================== icons
ICON_PAL = {
    "K": "#1e0408",  # outline
    "k": CRIMSON_D,
    "c": CRIMSON,
    "l": CRIMSON_L,
    "G": GOLD,
    "L": GOLD_L,
    "g": GOLD_D,
    "E": EMBER,
    "e": EMBER_L,
    "A": AMBER,
    "h": HORN,
    "H": HORN_M,
    "w": IVORY,
}


def icon_helmet():
    return icons.sprite16([
        "L..............L",
        "gH............Hg",
        ".hH..L.GG.L..Hh.",
        ".hhH.GLGGLG.Hhh.",
        "..hKKGGGGGGKKh..",
        "..KlcccLLccclK..",
        ".KlcGGGGGGGGccK.",
        ".KlkkcclLccckcK.",
        ".KcAAkcllckAAcK.",
        ".KckeAkkkkAekcK.",
        ".KcckwKwwKwkccK.",
        ".KGckkKkkKkkcGK.",
        ".KgGcwkwwkwcGgK.",
        "..KgGGgggGGGgK..",
        "...KKKK..KKKK...",
        "................",
    ], ICON_PAL, outline=False)


def icon_chestplate():
    return icons.sprite16([
        ".KKK........KKK.",
        "KlcGK.KKKK.KGclK",
        "KccGGKgGGgKGGccK",
        "KcGgclkkkklcgGcK",
        "KkcclcGGGGclcckK",
        ".KkKlcGEEGclKkK.",
        ".KKKcckGGkccKKK.",
        "...KEEEEEEEEK...",
        "...KlcLLLLclK...",
        "...KEEEEEEEEK...",
        "...KclLLLLlcK...",
        "...KGGGGGGGGK...",
        "...KkcgEEgckK...",
        "....KKKKKKKK....",
        "................",
        "................",
    ], ICON_PAL, outline=False)


def icon_leggings():
    return icons.sprite16([
        "................",
        "..KKKKKKKKKKKK..",
        "..KGGLGEEGLGGK..",
        "..KgggGGGGgggK..",
        "..KlccKccKcclK..",
        "..KEEEKccKEEEK..",
        "..KlccKKKKcclK..",
        "..KkccK..KcckK..",
        "..KlccK..KcclK..",
        "..KGLGK..KGLGK..",
        ".KLKccK..KccKLK.",
        "..KcckK..KkccK..",
        "..KkccK..KcckK..",
        "..KlckK..KkclK..",
        "..KKKKK..KKKKK..",
        "................",
    ], ICON_PAL, outline=False)


def icon_boots():
    return icons.sprite16([
        "................",
        "................",
        "................",
        "..GLGG....GGLG..",
        "..KGGK....KGGK..",
        "..KlcK....KclK..",
        "..KcEK....KEcK..",
        "..KlcK....KclK..",
        "..KckK....KkcK..",
        ".KKlcK....KclKK.",
        "KcclcK....KclccK",
        "KlcEcK....KcEclK",
        "KGGGGK....KGGGGK",
        "wKwKwK....KwKwKw",
        "................",
        "................",
    ], ICON_PAL, outline=False)


ICONS = {
    "dragon_emperor_helmet": icon_helmet,
    "dragon_emperor_chestplate": icon_chestplate,
    "dragon_emperor_leggings": icon_leggings,
    "dragon_emperor_boots": icon_boots,
}
