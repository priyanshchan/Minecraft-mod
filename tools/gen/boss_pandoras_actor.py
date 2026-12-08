"""v11.11: Pandora's Actor, Guardian of the Treasury - rebuilt far more detailed.

The same rig as npcs.PEOPLE["pandoras_actor"] (npcs.build_person with the same look and bones); only the dress is
richer: a flamboyant khaki-yellow officer's uniform with a long, open greatcoat and theatrical coat-tails, a high
collar, gold epaulettes with fringe, aiguillettes, a crimson sash, rows of medals and a great star, a bandolier, white
gloves with flared cuffs, tall black boots and a peaked officer's cap with a gold badge, over the smooth egg face with
its three dark holes. All art is original.
"""
from __future__ import annotations

import numpy as np

from modelkit import shade, mix, round_off
import npcs
from companions import (
    Figure, GOLD, GOLD_L, GOLD_D, SILVER, SILVER_L, LEATHER, LEATHER_D, LEATHER_L,
    paint, toon, toon_metal, toon_leather, hollow, sides, clothe, hair_style, pixel_shade, _rot,
)

KEY = "pandoras_actor"
H = Figure.HEAD

KHAKI, KHAKI_D, KHAKI_L = "#c9b04a", "#9a8434", "#e0c866"
BLACK, BLACK_L = "#1a1418", "#3a3238"
TROUSER = "#2a2a33"
CRIMSON, CRIMSON_D = "#b3141c", "#7a0c12"
WHITE = "#f4f3f5"
EGG = "#f2d8c6"
HOLE = "#120c10"


# ------------------------------------------------------------------------------------------ helpers
def keep(c):
    """Exempts a box from the rounding pass (a zero turn), so a small part costs one box, not fifteen."""
    if not c.rotation:
        c.rotation, c.pivot = (0, 0, 0), c.pivot or (0, 0, 0)
    return c


def soft(bone, c, r=0.5, ends=False):
    """Rounds a box now, on its upright edges only (six boxes), and keeps the rounding pass off it."""
    for n in round_off(bone, c, r, ends):
        keep(n)


def piping(p, top=False, bottom=False, left=False, right=False, w=0.25, color=GOLD):
    if top:
        p.rect(0, 0, p.w, w, color)
    if bottom:
        p.rect(0, p.h - w, p.w, p.h, color)
    if left:
        p.rect(0, 0, w, p.h, color)
    if right:
        p.rect(p.w - w, 0, p.w, p.h, color)


def button(p, x, y, r=0.32):
    p.ellipse(x - r, y - r, x + r, y + r, GOLD_D).ellipse(x - r + 0.08, y - r + 0.08, x + r - 0.08, y + r - 0.08, GOLD_L)


def oak(p, x, y, s=1.0, color=GOLD):
    """A small gold oak-leaf sprig (collar and cuff embroidery)."""
    for dx, dy in ((-0.45, 0.0), (0.0, -0.35), (0.45, 0.0)):
        p.rect(x + dx * s - 0.3 * s, y + dy * s - 0.25, x + dx * s + 0.3 * s, y + dy * s + 0.25, color)
    p.line([(x, y + 0.5 * s), (x, y - 0.3 * s)], shade(color, 0.7))


# ------------------------------------------------------------------------------------------ the uniform
def tunic_and_trousers(f):
    """Sleeves with gold-chevroned cuffs and shoulder seams; trousers with a double gold stripe; white gloves."""
    for c in f.arms_c:
        for face in sides(c):
            with paint(face) as p:
                for y in (3.0, 6.5):
                    p.line([(0.2, y), (p.w - 0.2, y + 0.5)], shade(KHAKI, 0.84))
                p.rect(0, p.h - 1.5, p.w, p.h, WHITE)  # gloved hands
                p.rect(0, p.h - 1.5, p.w, p.h - 1.35, shade(WHITE, 0.78))
                p.line([(0.6, p.h - 1.1), (0.6, p.h - 0.2)], shade(WHITE, 0.82))
        with paint(c.bottom) as p:
            p.fill(shade(WHITE, 0.85))
    for k, leg in enumerate(f.legs_c):
        for face in (leg.right, leg.left):
            with paint(face) as p:
                cx = p.w / 2
                p.rect(cx - 0.45, 0, cx - 0.25, p.h, GOLD).rect(cx + 0.25, 0, cx + 0.45, p.h, GOLD)
        for face in (leg.front,):
            with paint(face) as p:
                p.rect(p.w / 2 - 0.08, 0, p.w / 2 + 0.08, p.h, shade(TROUSER, 0.7))  # the crease


def greatcoat(f):
    """The coat's body: double-breasted, two rows of gold buttons, gold piping, lapels turned back in khaki-gold."""
    cubes = npcs.wrap(f, 12, 24, KHAKI, "cloth", 0.32)
    for c in cubes:
        y0, y1 = c.origin[1], c.origin[1] + c.size[1]
        with paint(c.front) as p:
            cx = p.w / 2
            p.rect(cx + 0.9, 0, cx + 1.05, p.h, KHAKI_D)  # the overlap of the double breast
            p.rect(cx + 1.05, 0, cx + 1.25, p.h, GOLD)
            if y1 >= 24:
                for sx in (-1, 1):  # lapels
                    p.poly([(cx, 0), (cx + sx * 2.6, 0), (cx + sx * 1.6, 2.6), (cx + sx * 0.4, 1.8)], KHAKI_L)
                    p.line([(cx + sx * 2.6, 0), (cx + sx * 1.6, 2.6), (cx + sx * 0.4, 1.8)], GOLD)
                p.poly([(cx - 0.4, 0), (cx + 0.4, 0), (cx, 1.4)], WHITE)  # the shirt and black tie at the throat
                p.rect(cx - 0.2, 0.3, cx + 0.2, 1.4, BLACK)
                for y in (3.0, 4.6):
                    button(p, cx - 1.9, y)
                    button(p, cx + 1.9, y)
            elif y0 >= 14.9:
                button(p, cx - 1.7, 0.9)
                button(p, cx + 1.7, 0.9)
            for k in range(1, 3):  # vertical seams
                p.rect(k * p.w / 3 - 0.06, 0, k * p.w / 3 + 0.06, p.h, shade(KHAKI, 0.88))
        with paint(c.back) as p:
            cx = p.w / 2
            p.rect(cx - 0.08, 0, cx + 0.08, p.h, KHAKI_D)  # the back seam
            if y1 >= 24:
                for sx in (-1, 1):
                    p.line([(cx + sx * 3.0, 0.4), (cx + sx * 1.2, 5.5)], KHAKI_D)
        for face in (c.right, c.left):
            with paint(face) as p:
                p.rect(p.w / 2 - 0.08, 0, p.w / 2 + 0.08, p.h, KHAKI_D)
    return cubes


def coat_skirts(f):
    """The greatcoat's long skirts below the belt, open in front over the trousers: a back panel, two side panels and
    two front panels turned out; and the theatrical coat-tails behind, split, reaching almost to the floor."""
    x0, w, z0, d, y0, y1, inf = f.segs[2]
    top = y1 - 0.5
    hw, hd = w / 2 + 0.45, d / 2 + 0.45
    L = 11
    parts = [
        ((-hw, top - L, hd - 0.5), (int(w), L, 1), (10, 0, 0), (0, top, hd), "back"),
        ((-hw - 0.5, top - L, -hd + 0.2), (1, L, int(d)), (0, 0, 9), (-hw, top, 0), "side"),
        ((hw - 0.5, top - L, -hd + 0.2), (1, L, int(d)), (0, 0, -9), (hw, top, 0), "side"),
        ((-hw, top - L, -hd - 0.5), (2, L, 1), (-7, -18, 5), (-hw, top, -hd), "front"),
        ((hw - 2, top - L, -hd - 0.5), (2, L, 1), (-7, 18, -5), (hw, top, -hd), "front"),
    ]
    for origin, size, rot, pivot, kind in parts:
        c = f.body.cube(origin, size, rotation=rot, pivot=pivot)
        toon(c, KHAKI, top=0.08, bottom=0.2)
        for face in sides(c):
            with paint(face) as p:
                piping(p, bottom=True, w=0.35)
                p.rect(0, p.h - 0.55, p.w, p.h - 0.35, GOLD_D)
                for k in range(1, int(p.w)):
                    p.line([(k, 0.4), (k, p.h - 0.6)], shade(KHAKI, 0.84))
        if kind == "front":
            with paint(c.front) as p:
                piping(p, left=True, right=True, w=0.25)
            with paint(c.back) as p:  # the turned-back facing, in gold-khaki
                p.fill(KHAKI_L)
                piping(p, left=True, right=True, bottom=True, w=0.25)
        if kind == "back":
            with paint(c.back) as p:
                p.rect(p.w / 2 - 0.1, 0, p.w / 2 + 0.1, p.h, KHAKI_D)  # the vent
                for sx in (-1, 1):
                    button(p, p.w / 2 + sx * 1.2, 0.8)
    # the coat-tails, on the cape so they sway
    for sx in (-1, 1):
        t = f.cape.cube((sx * 1.6 - 1.5, 2, f.back + 0.6), (3, 12, 1), rotation=(9, 0, sx * 5), pivot=(sx * 1.6, 14, f.back + 0.6))
        toon(t, KHAKI, top=0.08, bottom=0.2)
        for face in sides(t):
            with paint(face) as p:
                piping(p, bottom=True, left=True, right=True, w=0.3)
                p.rect(p.w / 2 - 0.08, 0.5, p.w / 2 + 0.08, p.h - 0.5, KHAKI_D)
        with paint(t.back) as p:
            for y in (1.0, 2.6):
                button(p, p.w / 2 + sx * 0.7, y)
            p.poly([(0, p.h), (p.w / 2, p.h - 1.2), (p.w, p.h)], (0, 0, 0, 0))  # swallow-cut ends
            p.line([(0, p.h - 0.3), (p.w / 2, p.h - 1.45), (p.w, p.h - 0.3)], GOLD)
        with paint(t.front) as p:
            p.fill(CRIMSON_D)  # a crimson lining
            p.poly([(0, p.h), (p.w / 2, p.h - 1.2), (p.w, p.h)], (0, 0, 0, 0))


def collar_(f):
    """A high standing collar in khaki, edged in gold, oak leaves embroidered on crimson tabs."""
    x0, w, z0, d, y0, y1, inf = f.segs[0]
    c = f.body.cube((x0 - 0.5, 23, z0 - 0.5), (int(w + 1), 2, int(d + 1)), inflate=0.3)
    toon(c, KHAKI)
    hollow(c)
    for face in sides(c):
        with paint(face) as p:
            piping(p, top=True, w=0.3)
            piping(p, bottom=True, w=0.15, color=GOLD_D)
    with paint(c.front) as p:
        cx = p.w / 2
        p.clear(cx - 0.9, 0, cx + 0.9, p.h)
        for sx in (-1, 1):
            tx = cx + sx * 2.3
            p.rect(tx - 1.1, 0.35, tx + 1.1, p.h - 0.2, CRIMSON)
            oak(p, tx, 1.1, 0.9)
    f.neck_open = False
    soft(f.body, c)


def epaulettes(f):
    """Gold epaulettes: a padded board on each shoulder with a crimson field and a gold star, a heavy gold fringe
    falling over the shoulder, and a gold button."""
    for limb in f.arm_l:
        sx = -1 if limb.x0 < 0 else 1
        cx = limb.x0 + limb.w / 2
        board = limb.bone.cube((limb.x0 - 0.6, limb.y1 - 0.1, limb.z0 - 0.6), (int(limb.w + 1), 1, int(limb.d + 1)), inflate=0.25,
                               rotation=(0, 0, sx * 8), pivot=(cx, limb.y1, 0))
        toon_metal(board, GOLD)
        with paint(board.top) as p:
            p.rect(0.4, 0.4, p.w - 0.4, p.h - 0.4, CRIMSON)
            p.rect(0.4, 0.4, p.w - 0.4, 0.6, GOLD_D)
            sc = p.w / 2
            p.poly([(sc, 0.9), (sc + 0.35, 1.7), (sc + 1.0, 1.8), (sc + 0.45, 2.3), (sc + 0.6, 3.0), (sc, 2.6),
                    (sc - 0.6, 3.0), (sc - 0.45, 2.3), (sc - 1.0, 1.8), (sc - 0.35, 1.7)], GOLD_L)
        fr = limb.bone.cube((limb.x0 - 0.6, limb.y1 - 2.2, limb.z0 - 0.6), (int(limb.w + 1), 2, int(limb.d + 1)), inflate=0.3,
                            rotation=(0, 0, sx * 8), pivot=(cx, limb.y1, 0))
        for face in fr.faces:
            with paint(face) as p:
                p.clear()
        for face in sides(fr):  # the bullion fringe: twisted gold cords with gaps between
            with paint(face) as p:
                W, Hh = p.img.width, p.img.height
                for x in range(0, W, 2):
                    col = (GOLD_L, GOLD, GOLD_D)[(x // 2) % 3]
                    for y in range(Hh - (x // 2) % 2):
                        p.px(x, y, col if y % 3 else shade(col, 0.8))
                for x in range(W):
                    p.px(x, 0, GOLD_D).px(x, 1, GOLD)
        bt = limb.bone.cube((cx - 0.5, limb.y1 + 0.3, limb.z0 + 0.2 - (0 if sx < 0 else 0)), (1, 1, 1), inflate=-0.15,
                            rotation=(0, 0, sx * 8), pivot=(cx, limb.y1, 0))
        toon_metal(bt, GOLD_L)


def aiguillettes(f):
    """Gold braided cords looping from the right shoulder across the chest, with pointed gold aglets."""
    z = f.front - 0.75
    loops = [((-3.6, 23.2), (-1.0, 19.6)), ((-3.6, 23.0), (-0.4, 18.4)), ((-3.8, 22.6), (-2.4, 17.4))]
    for k, ((ax, ay), (bx, by)) in enumerate(loops):
        dx, dy = bx - ax, by - ay
        ln = float(np.hypot(dx, dy))
        ang = np.degrees(np.arctan2(dx, -dy))
        c = f.body.cube((ax - 0.5, ay - ln, z - 0.5 - k * 0.12), (1, int(round(ln)), 1), inflate=-0.3, rotation=(0, 0, ang), pivot=(ax, ay, z))
        for face in c.faces:
            with paint(face) as p:
                p.fill(GOLD)
                for y in range(0, p.img.height, 2):
                    p.px(0, y, GOLD_L).px(min(p.img.width - 1, 1), y + 1, GOLD_D)
    # the aglets
    for (bx, by), ln in (((-2.4, 17.4), 2),):
        a = f.body.cube((bx - 0.5, by - ln, z - 0.6), (1, ln, 1), inflate=-0.22, rotation=(0, 0, 10), pivot=(bx, by, z))
        toon_metal(a, GOLD_L)


def sash_and_medals(f):
    """A crimson sash over the right shoulder to the left hip, a great gold star on it; rows of ribbon bars and
    medals over the left breast."""
    z = f.front - 0.5
    sash = f.body.cube((-1, 12.0, z - 0.55), (2, 14, 1), inflate=-0.05, rotation=(0, 0, -32), pivot=(0, 18.5, z))
    toon(sash, CRIMSON)
    for face in (sash.front, sash.back):
        with paint(face) as p:
            piping(p, left=True, right=True, w=0.25)
            for y in np.arange(0.5, p.h, 1.2):
                p.line([(0.3, y), (p.w - 0.3, y + 0.4)], CRIMSON_D)
    sb = f.body.cube((-1, 12.0, f.back + 0.25), (2, 14, 1), inflate=-0.05, rotation=(0, 0, 32), pivot=(0, 18.5, f.back + 0.75))
    toon(sb, CRIMSON)
    with paint(sb.back) as p:
        piping(p, left=True, right=True, w=0.25)
    # the great star of an order, on the sash at the waist
    for rz in (0, 45):
        st = f.body.cube((0.6, 15.2, z - 1.1), (2, 2, 1), inflate=-0.05, rotation=(0, 0, rz), pivot=(1.6, 16.2, z - 0.6))
        toon_metal(st, GOLD if rz else GOLD_L)
    cen = keep(f.body.cube((1.1, 15.7, z - 1.35), (1, 1, 1), inflate=0.0))
    for face in cen.faces:
        with paint(face) as p:
            p.fill(CRIMSON).ellipse(0.2, 0.2, 0.8, 0.8, "#ff4a4a").px(1, 1, "#ffffff")
    # ribbon bars on the left breast
    bars = keep(f.body.cube((0.8, 21.0, f.front - 0.75), (3, 1, 1), inflate=0.0))
    toon(bars, CRIMSON)
    with paint(bars.front) as p:
        cols = ("#3a6ad0", CRIMSON, "#f4f3f5", "#3aa04a", GOLD, "#7a1fa0")
        for i, col in enumerate(cols):
            x = (i % 3) * 1.0
            y = (i // 3) * 0.5
            p.rect(x, y, x + 1.0, y + 0.5, col).rect(x + 0.42, y, x + 0.58, y + 0.5, shade(col, 0.6))
    # three hanging medals below the bars: ribbon and a disc / cross / star
    for k, (x, kind) in enumerate(((1.1, "disc"), (2.1, "cross"), (3.1, "disc"))):
        rb = keep(f.body.cube((x - 0.5, 19.9, f.front - 0.8), (1, 1, 1), inflate=-0.2))
        toon(rb, ("#3a6ad0", CRIMSON, "#3aa04a")[k])
        m = f.body.cube((x - 0.5, 18.9, f.front - 0.85), (1, 1, 1), inflate=-0.12, rotation=(0, 0, 45 if kind == "cross" else 0),
                        pivot=(x, 19.4, f.front - 0.35))
        if kind == "cross":
            toon_metal(m, SILVER_L)
        else:
            toon_metal(m, GOLD_L)
            with paint(m.front) as p:
                p.ellipse(0.2, 0.2, 0.8, 0.8, GOLD_D).px(1, 1, "#ffffff")


def belt_and_bandolier(f):
    """A black leather belt with a gold buckle over the coat; a bandolier from the left shoulder to the right hip with
    gold-capped cartridges in loops and a pouch."""
    y = f.segs[2][4] + 0.2
    b = f.wrap(14, 15, 0.5)[0]
    toon_leather(b, BLACK, stitch=False)
    hollow(b)
    for face in sides(b):
        with paint(face) as p:
            p.rect(0, 0.15, p.w, 0.25, BLACK_L).rect(0, p.h - 0.25, p.w, p.h - 0.15, BLACK_L)
    soft(f.body, b)
    bk = keep(f.body.cube((-1, 13.75, f.front - 0.95), (2, 1, 1), inflate=0.2))
    toon_metal(bk, GOLD)
    with paint(bk.front) as p:
        p.rect(0.3, 0.2, p.w - 0.3, p.h - 0.2, GOLD_D).rect(0.45, 0.35, p.w - 0.45, p.h - 0.35, GOLD_L)
    # the bandolier, slung low and aslant over the hips: brass cartridges in loops, front and back
    z = f.front - 0.7
    ban = f.body.cube((-5, 12.2, z - 0.5), (10, 2, 1), inflate=-0.05, rotation=(0, 0, 14), pivot=(0, 13.2, z))
    toon_leather(ban, LEATHER_D, stitch=False)
    with paint(ban.front) as p:
        for x in np.arange(0.4, p.w - 0.4, 0.75):  # cartridges: brass cases with gold caps
            p.rect(x, 0.25, x + 0.45, p.h - 0.35, "#b08a3a").rect(x, 0.25, x + 0.45, 0.5, GOLD_L)
        piping(p, top=True, bottom=True, w=0.15, color=LEATHER_L)
    bb = f.body.cube((-5, 12.2, f.back + 0.2), (10, 2, 1), inflate=-0.05, rotation=(0, 0, 14), pivot=(0, 13.2, f.back + 0.7))
    toon_leather(bb, LEATHER_D, stitch=False)
    with paint(bb.back) as p:
        for x in np.arange(0.4, p.w - 0.4, 0.75):
            p.rect(x, 0.25, x + 0.45, p.h - 0.35, "#b08a3a").rect(x, 0.25, x + 0.45, 0.5, GOLD_L)
    pouch = f.body.cube((-4.6, 11.2, -1.2), (1, 2, 2), inflate=0.15, rotation=(0, 0, 4), pivot=(-4.1, 13, 0))
    toon_leather(pouch, BLACK)
    with paint(pouch.right) as p:
        p.rect(0, 0, p.w, 0.7, BLACK_L).rect(p.w / 2 - 0.3, 0.4, p.w / 2 + 0.3, 1.0, GOLD)


def cuffs_and_boots(f):
    """Flared white gauntlet cuffs edged in gold; tall black riding boots, polished, with a gold-trimmed top."""
    for limb in f.arm_l:
        c = limb.bone.cube((limb.x0, limb.y0 + 1.2, limb.z0), (limb.w, 3, limb.d), inflate=0.42)
        toon(c, WHITE)
        hollow(c)
        for face in sides(c):
            with paint(face) as p:
                piping(p, top=True, w=0.35)
                p.rect(0, 0.35, p.w, 0.5, GOLD_D)
                p.line([(p.w / 2, 1.0), (p.w / 2, p.h - 0.3)], shade(WHITE, 0.8))
                for y in (1.2, 2.1):
                    p.rect(p.w / 2 - 0.12, y, p.w / 2 + 0.12, y + 0.25, GOLD)
        soft(limb.bone, c)
    f.boot_top = max(f.boot_top, 8)
    for limb in f.leg_l:
        c = limb.bone.cube((limb.x0, 0, limb.z0), (limb.w, 8, limb.d), inflate=limb.inflate + 0.25)
        toon_metal(c, BLACK)
        for face in sides(c):
            with paint(face) as p:
                p.rect(0, 0, p.w, 0.6, BLACK_L).rect(0, 0.6, p.w, 0.8, GOLD)
                p.rect(0, p.h - 0.5, p.w, p.h, "#0c0a0c")  # sole
                p.rect(0, p.h - 1.6, p.w, p.h - 1.45, BLACK_L)
        soft(limb.bone, c)
        top = keep(limb.bone.cube((limb.x0, 7, limb.z0), (limb.w, 2, limb.d), inflate=limb.inflate + 0.42))
        for face in top.faces:  # the boot top, flaring over the knee in front
            with paint(face) as p:
                p.clear()
        with paint(top.front) as p:
            p.poly([(0, p.h), (0, 1.0), (p.w / 2, 0), (p.w, 1.0), (p.w, p.h)], BLACK)
            p.line([(0, 1.0), (p.w / 2, 0), (p.w, 1.0)], GOLD)
            p.rect(0, p.h - 0.4, p.w, p.h, BLACK_L)
        toe = keep(limb.bone.cube((limb.x0, 0, limb.z0 - 0.75), (limb.w, 1, 1), inflate=limb.inflate + 0.25))
        toon_metal(toe, BLACK)
        heel = keep(limb.bone.cube((limb.x0 + limb.w / 2 - 0.5, 0, limb.z0 + limb.d - 0.5), (1, 1, 1), inflate=limb.inflate + 0.3))
        toon_metal(heel, SILVER)  # a spur


def face_(f):
    """The doppelganger's egg face: smooth, softly lit, three deep dark holes for eyes and mouth."""
    with paint(f.skull.front) as p:
        pixel_shade(p, EGG, light=0.9, span=0.8, edge=0.35, dither=False)
        p.rect(0, 0, p.w, 0.5, shade(EGG, 1.04))
        for x0, y0, x1, y1 in ((1.4, 3.1, 3.3, 5.6), (4.7, 3.1, 6.6, 5.6), (3.15, 5.9, 4.85, 7.5)):
            p.ellipse(x0 - 0.15, y0 - 0.15, x1 + 0.15, y1 + 0.15, shade(EGG, 0.78))
            p.ellipse(x0, y0, x1, y1, HOLE)
            p.ellipse(x0 + 0.3, y0 + 0.35, x1 - 0.3, y1 - 0.2, "#000000")
    for face in (f.skull.right, f.skull.left, f.skull.back, f.skull.top):
        with paint(face) as p:
            pixel_shade(p, EGG, light=1.0, span=1.0, edge=0.4, dither=False)


def officer_cap(f):
    """A peaked officer's cap: a black band with gold cord and oak leaves, a wide khaki crown raised in front and
    piped in gold, a black lacquered peak, a gold chin cord and a great gold badge (an eagle-winged star)."""
    f.headwear = True
    top = 24 + H
    band = f.head.cube((-H / 2, top - 2.2, -H / 2), (H, 2, H), inflate=0.62)
    toon(band, BLACK)
    hollow(band)
    for face in sides(band):
        with paint(face) as p:
            p.rect(0, 0.35, p.w, 0.6, GOLD).rect(0, p.h - 0.6, p.w, p.h - 0.35, GOLD)
            for x in np.arange(0.8, p.w, 1.6):
                oak(p, x, 1.0, 0.55, GOLD_D)
    soft(f.head, band, 1.0)
    crown_ = f.head.cube((-H / 2 - 0.5, top - 0.6, -H / 2 - 0.8), (H + 1, 2, H + 1), inflate=0.35, rotation=(-12, 0, 0),
                         pivot=(0, top - 0.6, 0))
    toon(crown_, KHAKI)
    with paint(crown_.top) as p:
        p.rect(0.2, 0.2, p.w - 0.2, p.h - 0.2, KHAKI_L)
        p.ellipse(1.0, 1.0, p.w - 1.0, p.h - 1.0, shade(KHAKI_L, 1.05))
    with paint(crown_.bottom) as p:
        p.fill(shade(KHAKI, 0.6))
    for face in sides(crown_):
        with paint(face) as p:
            piping(p, top=True, w=0.3)
            p.rect(0, p.h - 0.5, p.w, p.h, KHAKI_D)
    rise = f.head.cube((-H / 2 + 0.5, top - 0.8, -H / 2 - 0.9), (H - 1, 2, 2), inflate=0.2, rotation=(-24, 0, 0), pivot=(0, top - 0.8, -H / 2 - 0.9))
    toon(rise, KHAKI)
    with paint(rise.top) as p:
        piping(p, top=True, w=0.3)
    peak = f.head.cube((-3, top - 2.4, -H / 2 - 2.6), (6, 1, 3), inflate=0.0, rotation=(18, 0, 0), pivot=(0, top - 1.9, -H / 2 - 0.4))
    toon_metal(peak, BLACK)
    with paint(peak.top) as p:
        p.rect(0, 0, p.w, 0.3, BLACK_L)
    # the chin cord: two gold cords across the front of the band, a button at each end
    cord = keep(f.head.cube((-3.5, top - 2.0, -H / 2 - 0.85), (7, 1, 1), inflate=-0.3))
    toon_metal(cord, GOLD)
    for sx in (-1, 1):
        bt = keep(f.head.cube((sx * 3.6 - 0.5, top - 2.0, -H / 2 - 0.95), (1, 1, 1), inflate=-0.15))
        toon_metal(bt, GOLD_L)
    # the badge on the crown's front: a winged star in gold with a crimson stone at its heart
    with paint(crown_.front) as p:
        cx, cy = p.w / 2, p.h / 2
        for sx in (-1, 1):  # spread wings, feathered
            for k in range(5):
                x0 = cx + sx * (0.7 + k * 0.4)
                p.rect(min(x0, x0 + sx * 0.45), cy - 0.7 + k * 0.12, max(x0, x0 + sx * 0.45), cy + 0.7 - k * 0.18,
                       (GOLD_L, GOLD, GOLD_D)[k % 3])
        p.poly([(cx, 0.0), (cx + 0.35, cy - 0.3), (cx + 0.9, cy), (cx + 0.35, cy + 0.3), (cx, p.h),
                (cx - 0.35, cy + 0.3), (cx - 0.9, cy), (cx - 0.35, cy - 0.3)], GOLD_L)
    gem_ = f.head.cube((-0.5, top - 0.1, -H / 2 - 1.85), (1, 1, 1), inflate=-0.1, rotation=(-12, 0, 0), pivot=(0, top - 0.6, 0))
    for face in gem_.faces:
        with paint(face) as p:
            p.fill(CRIMSON).rect(0.15, 0.15, 0.6, 0.55, "#ff6a6a").px(1, 1, "#ffffff")


def dress(f, L_):
    clothe(f, KHAKI, TROUSER, TROUSER, neckline="high")
    tunic_and_trousers(f)
    greatcoat(f)
    coat_skirts(f)
    belt_and_bandolier(f)
    sash_and_medals(f)
    aiguillettes(f)
    collar_(f)
    epaulettes(f)
    cuffs_and_boots(f)
    hair_style(f)
    face_(f)
    officer_cap(f)


def build():
    look, _, bones = npcs.PEOPLE[KEY]
    return npcs.build_person(KEY, look, dress, bones)()
