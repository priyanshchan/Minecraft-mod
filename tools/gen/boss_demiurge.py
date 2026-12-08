"""v11.11 Floor Guardian: Demiurge, Guardian of the Seventh Floor - the archdevil in his orange suit (all art is original).

Built on the same frame as his person in npcs.py (`npcs.build_person` with the same look and bones, the tail
among them), so his animations (look_at_target, idle, walk, attack, tail) and the boss moves drive it.

The gentleman: a sharp orange three-piece suit with fine pinstripes - peaked lapels, a darker waistcoat with gold
buttons and a watch chain, a white shirt and dark tie, a pocket square, gold cufflinks, the jacket's skirts cut
away at the front and vented at the back - round gold-rimmed glasses and slicked-back black hair. The demon
showing through: a long segmented tail of silver metal plates ending in a blade, a pair of black demon wings
with red membranes folded at his back (added bones `rightWing` and `leftWing` under the body), small orbs of
hellfire floating at his hands, and hellfire painted licking up from the hems of his jacket, sleeves and trousers.
"""
from __future__ import annotations

import math

import numpy as np

import companions
import npcs
from modelkit import shade, mix, rgba
from companions import paint, toon, toon_metal, pixel_shade, hollow, sides, hair_cap, lock, boots, _rot, Figure

KEY = "demiurge"

SUIT = "#c8642a"      # the orange suit (as before)
SUIT_D = shade(SUIT, 0.72)
STRIPE = "#f0a468"    # the pinstripes
VEST = "#7a3a1a"      # the waistcoat (as before)
SHIRT = "#f4f3f5"
TIE = "#2a2028"
SHOE = "#2a1a14"
GOLD = "#d9a92b"
GOLD_L = "#f6d968"
SILVER = "#c9ced6"
SILVER_L = "#f1f4f8"
SILVER_D = "#6d737e"
WING = "#16121a"      # the wings' bones and leading edge
MEMBRANE = "#8a1420"  # their red membranes
VEIN = "#c8303a"
FIRE_D = "#b3141c"
FIRE = "#ff6a1a"
FIRE_L = "#ffd23d"
FIRE_W = "#fff6c8"
CLEAR = (0, 0, 0, 0)
H = Figure.HEAD


def _r():
    return companions.R


# ------------------------------------------------------------------------------------------ painting
def pinstripes(p, base=SUIT, every=1.0, x0=0.0):
    """Fine light pinstripes down a face, one texel wide."""
    W, Hh = p.img.width, p.img.height
    step = max(2, int(round(every * _r())))
    for x in range(int(x0 * _r()) % step, W, step):
        for y in range(Hh):
            c = p.img.getpixel((x, y))
            if c[3] and abs(c[0] - rgba(base)[0]) < 70 and c[2] < 120:  # only on the suit's own orange
                p.img.putpixel((x, y), mix(c, STRIPE, 0.3))
    return p


def flames(p, height=1.6, seed=0, bottom=None):
    """Hellfire licking up from the bottom edge of a face: tongues of dark red, orange and yellow, white at the root."""
    W, Hh = p.img.width, p.img.height
    r = _r()
    base = Hh if bottom is None else int(round(bottom * r))
    rnd = np.random.default_rng(abs(int(seed)))
    for x in range(W):
        u = x / r
        h = height * (0.55 + 0.45 * abs(math.sin(u * 1.9 + seed))) + (0.35 if (x // r + seed) % 3 == 0 else 0)
        h += rnd.uniform(-0.15, 0.15)
        n = int(h * r)
        for k in range(n):
            t = k / max(1, n)
            col = FIRE_W if t < 0.12 else FIRE_L if t < 0.35 else FIRE if t < 0.7 else FIRE_D
            y = base - 1 - k
            if 0 <= y < Hh:
                p.img.putpixel((x, y), rgba(col))
    return p


def glow(c, core=FIRE_L, halo=FIRE, white=FIRE_W):
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, core, light=1.0, span=0.8, base=0.6, edge=1.4, dither=False)
            W, Hh = p.img.width, p.img.height
            for x in range(W):
                for y in (0, Hh - 1):
                    p.img.putpixel((x, y), rgba(halo))
            for y in range(Hh):
                for x in (0, W - 1):
                    p.img.putpixel((x, y), rgba(halo))
            if W >= 4 and Hh >= 4:
                p.rect(p.w * 0.3, p.h * 0.3, p.w * 0.6, p.h * 0.6, white)
    return c


def ang(v):
    """The rotation (rx, 0, rz) that turns a box growing along +y to point along `v`."""
    x, y, z = v
    return (math.degrees(math.atan2(-z, math.hypot(x, y))), 0, math.degrees(math.atan2(x, y)))


def beam(bone, start, v, length, w=1, d=1, inflate=0.0, roll=None):
    """A box growing from `start` along `v`; returns it and its far end."""
    x, y, z = start
    rot = ang(v)
    c = bone.cube((x - w / 2, y, z - d / 2), (w, length, d), inflate, rot, (x, y, z))
    return c, np.array(start, float) + _rot(*rot) @ np.array([0, length - 0.2, 0])


# ------------------------------------------------------------------------------------------ the suit
def suit(f):
    """The three-piece suit painted on the figure itself (so it keeps the rounded style's bevels), with lapels,
    the jacket's skirts and the small things - tie knot, collar points, pocket square, cufflinks - as parts."""
    companions.clothe(f, SUIT, SUIT, SUIT, sleeve=SUIT, neckline="high")
    chest = f.torso[0]
    x0, w, z0, d, y0, y1, inf = f.segs[0]
    # the front of the chest: the jacket open in a V over the waistcoat, the shirt and tie in the V of the waistcoat
    with paint(chest.front) as p:
        cx, ph = p.w / 2, p.h
        p.poly([(cx - 2.3, 0), (cx + 2.3, 0), (cx + 0.9, ph), (cx - 0.9, ph)], VEST)  # the waistcoat
        p.poly([(cx - 1.3, 0), (cx + 1.3, 0), (cx, 3.2)], SHIRT)  # the shirt
        p.line([(cx - 1.3, 0), (cx, 3.2), (cx + 1.3, 0)], shade(VEST, 0.6))
        p.poly([(cx - 0.35, 0.5), (cx + 0.35, 0.5), (cx + 0.45, 2.6), (cx, 3.2), (cx - 0.45, 2.6)], TIE)  # the tie
        p.line([(cx - 0.2, 0.9), (cx + 0.2, 1.3)], shade(TIE, 1.8)).line([(cx - 0.25, 1.9), (cx + 0.25, 2.3)], shade(TIE, 1.8))
        for y in (3.7, 4.9):  # the waistcoat's buttons
            p.rect(cx - 0.25, y, cx + 0.25, y + 0.5, GOLD).px(int(cx * _r()) - 1, int(y * _r()), GOLD_L)
        p.line([(cx + 0.3, 4.3), (cx + 1.4, 5.1), (cx + 2.4, 4.6)], GOLD)  # the watch chain
        p.line([(cx - 2.3, 0), (cx - 0.9, ph)], SUIT_D).line([(cx + 2.3, 0), (cx + 0.9, ph)], SUIT_D)  # the jacket's edges
        p.rect(cx + 1.4, 2.0, cx + 2.8, 2.25, SUIT_D)  # the breast pocket's welt (the square sits in it)
    for c in f.torso[1:]:  # the waist and hips: the jacket buttoned over the waistcoat's point
        with paint(c.front) as p:
            cx = p.w / 2
            if c.origin[1] >= 15:
                p.poly([(cx - 0.9, 0), (cx + 0.9, 0), (cx, min(p.h, 1.4))], VEST)
                p.line([(cx, 1.2), (cx, p.h)], SUIT_D)
                if c.size[1] >= 3:
                    p.rect(cx - 0.3, 1.5, cx + 0.3, 2.1, "#3a1a10").px(int(cx * _r()), int(1.6 * _r()), GOLD_L)
            else:
                p.poly([(cx - 0.1, 0), (cx + 0.1, 0), (cx + 1.2, p.h), (cx - 1.2, p.h)], SUIT_D)  # cut away below the button
    for c in f.torso:
        for face in sides(c):
            with paint(face) as p:
                pinstripes(p)
        with paint(c.back) as p:
            p.rect(p.w / 2 - 0.12, 0, p.w / 2 + 0.12, p.h, SUIT_D)  # the back seam
    # the sleeves: pinstriped, a white shirt cuff at the wrist, hellfire at the hem; the hands bare
    for limb, cube in zip(f.arm_l, f.arms_c):
        for face in sides(cube):
            with paint(face) as p:
                cut = limb.y1 - limb.y0 - 1.5
                p.rect(0, cut - 0.5, p.w, cut, SHIRT)
                p.rect(0, cut - 1.3, p.w, cut - 0.5, SUIT)
                flames(p, 0.9, seed=int(limb.x0) + 3, bottom=cut - 0.5)
                p.rect(0, 0, p.w, 0.3, shade(SUIT, 1.1))
        with paint(cube.top) as p:
            p.fill(shade(SUIT, 1.08))
    # the trousers: pinstriped, a crease down the front, hellfire at the hems
    for cube in f.legs_c:
        for face in sides(cube):
            with paint(face) as p:
                pinstripes(p, x0=0.4)
                if face is cube.front:
                    p.rect(p.w / 2 - 0.1, 0, p.w / 2 + 0.1, p.h, SUIT_D)
                if cube.origin[1] < 1:  # the shin: fire at the hem
                    flames(p, 1.4, seed=int(cube.origin[0] * 3) + 7)
    boots(f, SHOE, 2)
    # the lapels: peaked, darker, stitched, laid over the chest in a V
    zf = f.front - inf - 0.12
    for sx in (-1, 1):
        lp = f.body.cube((sx * 1.9 - 1, 18.6, zf - 0.5), (2, 5, 1), -0.32, (0, 0, sx * 16), (sx * 1.9, 23.6, zf))
        toon(lp, SUIT)
        for face in lp.faces:
            with paint(face) as p:
                pinstripes(p)
                if face is lp.front:
                    p.rect(0, 0, p.w, p.h, shade(SUIT, 0.92))
                    p.rect(0.1, 0.2, 0.25, p.h - 0.3, STRIPE)  # the pick-stitch
                    p.rect(0, p.h - 0.4, p.w, p.h, SUIT_D)
        peak = f.body.cube((sx * 2.9 - 0.5, 22.3, zf - 0.5), (1, 1, 1), -0.3, (0, 0, sx * -35), (sx * 2.9, 22.8, zf))
        toon(peak, shade(SUIT, 0.95))
        # the shirt's collar points
        cp = f.body.cube((sx * 0.6 - 0.5, 23.0, f.front - inf - 0.45), (1, 1, 1), -0.2, (0, 0, sx * 30), (sx * 0.6, 23.5, f.front))
        toon(cp, SHIRT)
    knot = f.body.cube((-0.5, 22.9, f.front - inf - 0.55), (1, 1, 1), -0.18)
    toon(knot, TIE)
    # the pocket square: white silk with a red edge, in three points out of the left breast pocket
    for k, (dx, rz) in enumerate(((-0.3, 18), (0.35, -12))):
        sq = f.body.cube((2.2 + dx - 0.5, 21.6, f.front - inf - 0.45), (1, 1, 1), -0.22, (0, 0, rz), (2.2 + dx, 21.6, f.front))
        toon(sq, SHIRT if k == 0 else "#e8d8d8")
        with paint(sq.front) as p:
            p.rect(0, 0, p.w, 0.25, FIRE_D)
    # the cufflinks: gold, a small ruby set in each
    for limb, sx in zip(f.arm_l, (-1, 1)):
        out = limb.x0 + (limb.w if sx > 0 else 0)
        cl = limb.bone.cube((out - 0.5, limb.y0 + 1.6, -0.5), (1, 1, 1), -0.25)
        toon_metal(cl, GOLD)
        with paint(cl.left if sx > 0 else cl.right) as p:
            p.rect(p.w * 0.3, p.h * 0.3, p.w * 0.7, p.h * 0.7, FIRE_D)
    # the jacket's skirts: cut away at the front, vented at the back, hellfire licking up from the hem
    hips = f.segs[2]
    hy = hips[4]  # 14: where the legs begin
    panels = [((-3.6, hy - 3.2, f.front - 0.55), (3, 4, 1), (-8, 0, -4), (-2.1, hy + 0.8, f.front - 0.3)),
              ((0.6, hy - 3.2, f.front - 0.55), (3, 4, 1), (-8, 0, 4), (2.1, hy + 0.8, f.front - 0.3)),
              ((-3.8, hy - 3.6, f.back - 0.45), (4, 4, 1), (7, 0, -3), (-1.8, hy + 0.4, f.back)),
              ((-0.2, hy - 3.6, f.back - 0.45), (4, 4, 1), (7, 0, 3), (1.8, hy + 0.4, f.back)),
              ((-4.1, hy - 3.4, -1.9), (1, 4, 4), (0, 0, -6), (-3.6, hy + 0.6, 0)),
              ((3.1, hy - 3.4, -1.9), (1, 4, 4), (0, 0, 6), (3.6, hy + 0.6, 0))]
    for i, (o, s, rot, pv) in enumerate(panels):
        c = f.body.cube(o, s, 0.05, rot, pv)
        toon(c, SUIT)
        for face in sides(c):
            with paint(face) as p:
                pinstripes(p)
                flames(p, 1.5, seed=i * 5 + 1)
                p.rect(0, 0, p.w, 0.25, SUIT_D)
        with paint(c.front if i < 2 else c.back) as p:
            if i == 0:
                p.rect(p.w - 0.25, 0, p.w, p.h, SUIT_D)
            elif i == 1:
                p.rect(0, 0, 0.25, p.h, SUIT_D)
                p.rect(0.6, 0.9, 2.4, 1.1, SUIT_D)  # a pocket flap
    return hips


# ------------------------------------------------------------------------------------------ the head
def head(f):
    hair = f.look["hair"]
    top = 24 + H
    # slicked back: a close cap of hair, the forehead bare, combed lines swept back over the crown
    cap = hair_cap(f, "ear", "short", 0.3, bangs_base=0.9)
    for face in (cap.top, cap.left, cap.right, cap.back):
        with paint(face) as p:
            W, Hh = p.img.width, p.img.height
            for k in range(1, W, 4):  # combed lines, only where there is hair
                for y in range(Hh):
                    x = k + y // 6
                    if x < W and p.img.getpixel((x, y))[3]:
                        p.img.putpixel((x, y), rgba(shade(hair, 1.35)))
    with paint(cap.front) as p:  # the hairline, a widow's peak
        p.poly([(p.w / 2 - 1.2, 0.9), (p.w / 2 + 1.2, 0.9), (p.w / 2, 1.5)], hair)
    for x, w, ln, rz in ((-2.2, 3, 5, -5), (0.0, 3, 6, 0), (2.2, 3, 5, 5)):  # swept-back locks over the crown
        lock(f, (x, top + 0.85, -3.4), w, ln, 1, (93, 0, rz), "point", grad=(0.0, 0.3))
    for i, x in enumerate((-2.2, 0.0, 2.2)):  # the ends, flicking out at the nape
        lock(f, (x, top - 4.6, H / 2 + 0.5), 2, 2, 1, (30, 0, x * 6), "point", grad=(0.2, 0.5))
    for sx in (-1, 1):  # neat sides above the ears
        lock(f, (sx * (H / 2 + 0.45), top - 0.6, 0.4), 1, 4, 3, (8, 0, sx * 4), "blunt", grad=(0.0, 0.3))
    lock(f, (0.9, top + 0.3, -H / 2 - 0.5), 1, 3, 1, (-20, 0, -20), "point", grad=(0.0, 0.2))  # one loose strand
    # round gold-rimmed glasses: rimmed lenses, a bridge and temples back to the ears
    z = -H / 2 - 0.55
    for x0 in (-3.3, 0.5):
        g = f.head.cube((x0, 26.2, z), (3, 3, 1), -0.4)
        for face in g.faces:
            with paint(face) as p:
                p.clear()
                if face is g.front or face is g.back:
                    W, Hh = p.img.width, p.img.height
                    cxp, cyp, rx, ry = (W - 1) / 2, (Hh - 1) / 2, (W - 1) / 2, (Hh - 1) / 2
                    for yy in range(Hh):
                        for xx in range(W):
                            e = ((xx - cxp) / max(rx, 0.5)) ** 2 + ((yy - cyp) / max(ry, 0.5)) ** 2
                            if 0.55 <= e <= 1.15:
                                p.img.putpixel((xx, yy), rgba(GOLD if yy > 1 else GOLD_L))
    br = f.head.cube((-0.5, 27.6, z), (1, 1, 1), -0.42)
    toon_metal(br, GOLD)
    for sx in (-1, 1):
        t = f.head.cube((sx * (H / 2 + 0.05) - 0.5, 27.4, -H / 2 - 0.4), (1, 1, 5), -0.42)
        toon_metal(t, GOLD)


# ------------------------------------------------------------------------------------------ the demon
def tail(f):
    """A long tail of overlapping silver plates, hanging back and down and curling up at its end into a blade."""
    bone = f.tail
    pt = np.array([0.0, f.segs[2][4] + 1.0, f.back + 0.3])
    rots = [30, 42, 54, 66, 78, 90, 104, 118, 132]
    out = []
    for i, rx in enumerate(rots):
        w = 2 if i < 5 else 1
        ln = 3 if i < 6 else 2
        c = bone.cube((pt[0] - w / 2, pt[1] - ln, pt[2] - w / 2), (w, ln, w), 0.2 - i * 0.02 if w == 2 else 0.25 - (i - 5) * 0.04, (rx, 0, 0), tuple(pt))
        toon_metal(c, SILVER if i % 2 == 0 else shade(SILVER, 0.9))
        for face in sides(c):
            with paint(face) as p:
                p.rect(0, 0, p.w, 0.3, SILVER_L).rect(0, p.h - 0.4, p.w, p.h, SILVER_D)  # each plate overlapping the next
        if i % 2 == 0 and i < 8:  # a small fin on every other plate
            fin = bone.cube((pt[0] - 0.5, pt[1] - ln + 0.4, pt[2] + w / 2 - 0.2), (1, 1, 1), -0.15, (rx + 45, 0, 0), tuple(pt))
            toon_metal(fin, SILVER_L)
        out.append(c)
        pt = pt + _rot(rx, 0, 0) @ np.array([0, -ln + 0.35, 0])
    # the blade: a long leaf of polished steel, a guard where it meets the tail, a red gem
    rx = rots[-1] + 8
    guard = bone.cube((pt[0] - 1.5, pt[1] - 0.6, pt[2] - 0.5), (3, 1, 1), 0.05, (rx, 0, 0), tuple(pt))
    toon_metal(guard, SILVER_D, SILVER_L)
    gem = bone.cube((pt[0] - 0.5, pt[1] - 0.9, pt[2] - 0.5), (1, 1, 1), 0.12, (rx, 0, 0), tuple(pt))
    glow(gem, VEIN, FIRE_D, FIRE_L)
    bl = bone.cube((pt[0] - 1.0, pt[1] - 6.4, pt[2] - 0.5), (2, 6, 1), -0.1, (rx, 0, 0), tuple(pt))
    for face in bl.faces:
        with paint(face) as p:
            p.vgrad(SILVER_L, SILVER)
            if face in (bl.front, bl.back):
                W, Hh = p.img.width, p.img.height
                for y in range(Hh):  # a leaf: widest a third of the way down, a point at the end
                    t = y / Hh
                    half = (W / 2) * (min(1.0, t * 3.2 + 0.35) if t < 0.33 else max(0.0, 1 - (t - 0.33) / 0.67))
                    for x in range(W):
                        if abs(x + 0.5 - W / 2) > half + 0.01:
                            p.img.putpixel((x, y), CLEAR)
                        elif abs(x + 0.5 - W / 2) > half - 1.2:
                            p.img.putpixel((x, y), rgba("#ffffff"))
                p.rect(p.w / 2 - 0.12, 0, p.w / 2 + 0.12, p.h * 0.7, SILVER_D)  # the fuller
            else:
                p.clear(0, p.h * 0.8, p.w, p.h)
    return out


def wings(f):
    """A pair of black demon wings with red membranes, folded at his back: the arm rising over the shoulder to a
    clawed wrist, the fingers and the membrane between them folded down behind him."""
    for sx, name in ((-1, "rightWing"), (1, "leftWing")):
        bone = f.m.bone(name, (sx * 1.5, 21, f.back + 0.5), parent="body")
        root = (sx * 1.4, 20.0, f.back + 0.5)
        arm, elbow = beam(bone, root, (sx * 0.7, 0.65, 0.3), 5, 1, 1, 0.22)
        fore, wrist = beam(bone, tuple(elbow), (sx * 0.22, 0.95, 0.1), 7, 1, 1, 0.15)
        for c in (arm, fore):
            toon(c, WING)
            with paint(c.front) as p:
                p.rect(p.w * 0.4, 0, p.w * 0.6, p.h, shade(WING, 1.8))
        claw, _ = beam(bone, tuple(wrist), (sx * 0.2, 0.6, -0.6), 2, 1, 1, -0.15)  # the thumb's claw
        for face in claw.faces:
            with paint(face) as p:
                pixel_shade(p, WING, tip="#e8e0d8", grad=(0.0, 1.0), span=1.0, base=1.0)
        knob = bone.cube((wrist[0] - 0.5, wrist[1] - 0.5, wrist[2] - 0.5), (1, 1, 1), 0.25)
        toon(knob, WING)
        # the fingers folded down behind him, fanned a little, with the membrane hanging between them
        fingers = [(sx * 0.12, -1, 0.2, 17), (-sx * 0.08, -1, 0.14, 18), (-sx * 0.28, -1, 0.1, 15)]
        ends = []
        for k, (vx, vy, vz, ln) in enumerate(fingers):
            fc, end = beam(bone, tuple(wrist), (vx, vy, vz), ln, 1, 1, -0.1 - 0.05 * k)
            toon(fc, WING)
            with paint(fc.front) as p:
                p.rect(p.w * 0.4, 0, p.w * 0.6, p.h, shade(WING, 1.6))
            ends.append(end)
        # the membranes: from the wrist down between the fingers, scalloped along their lower edge
        for k, (va, vb) in enumerate(((fingers[0], fingers[1]), (fingers[1], fingers[2]))):
            v = np.array(va[:3]) / np.linalg.norm(va[:3]) + np.array(vb[:3]) / np.linalg.norm(vb[:3])
            ln = int(min(va[3], vb[3]) - 1)
            wd = 4 if k == 0 else 3
            mem, _ = beam(bone, tuple(np.array(wrist) + np.array([0.0, -1.0, 0.25 + k * 0.1])), v, ln, wd, 1, -0.35)
            for face in mem.faces:
                with paint(face) as p:
                    pixel_shade(p, MEMBRANE, tip=shade(MEMBRANE, 0.55), grad=(0.0, 1.0), span=1.6, base=1.2, edge=0.5)
                    if face in (mem.front, mem.back, mem.left, mem.right):
                        W, Hh = p.img.width, p.img.height
                        for x in range(W):  # the veins
                            if x % max(2, W // 2) == 1:
                                for y in range(0, Hh, 1):
                                    if (y // 3) % 4 != 3:
                                        p.img.putpixel((x, y), rgba(VEIN))
                        for x in range(W):  # the scalloped hem
                            cut = int(round(2 * abs(math.sin((x + 0.5) * math.pi / max(2, W / 1.5)))))
                            for kk in range(cut):
                                p.img.putpixel((x, Hh - 1 - kk), CLEAR)
                        if face is mem.back:
                            p.rect(0, 0, p.w, 0.5, shade(WING, 1.4))  # the dark outer side shows at the top fold


def hellfire(f):
    """Small orbs of hellfire floating at his hands: a white-gold heart in a ball of flame, tongues rising off it
    and an ember drifting above."""
    for bone, sx in ((f.weapon, -1), (f.offhand, 1)):
        limb = f.arm_l[0 if sx < 0 else 1]
        out = limb.x0 + (limb.w if sx > 0 else 0)
        cx, cy, cz = out + sx * 1.9, limb.y0 - 0.4, -2.2
        for k, (rot, inf) in enumerate((((45, 45, 0), 0.25), ((0, 45, 45), -0.05), ((0, 0, 0), -0.2))):
            orb = bone.cube((cx - 1, cy - 1, cz - 1), (2, 2, 2), inf, rot, (cx, cy, cz))
            for face in orb.faces:  # a ball of flame: white-gold at the heart, through orange to red at the rim
                with paint(face) as p:
                    W, Hh = p.img.width, p.img.height
                    for y in range(Hh):
                        for x in range(W):
                            e = max(abs(x + 0.5 - W / 2), abs(y + 0.5 - Hh / 2)) / (W / 2)
                            col = (FIRE_W if e < 0.35 else FIRE_L if e < 0.6 else FIRE if e < 0.85 else FIRE_D) if k < 2 else FIRE_W
                            p.img.putpixel((x, y), rgba(col))
        for k, (dx, dz, ln, lean) in enumerate(((0.3, 0.2, 3, 8), (-0.5, -0.3, 2, -14), (0.6, -0.5, 2, 20))):
            t = bone.cube((cx + dx - 0.5, cy + 0.6, cz + dz - 0.5), (1, ln, 1), -0.1 - k * 0.05, (lean * 0.5, 0, sx * lean), (cx + dx, cy + 0.6, cz + dz))
            for face in t.faces:
                with paint(face) as p:
                    pixel_shade(p, FIRE_L, tip=FIRE_D, grad=(0.0, 1.0), span=0.8, base=0.6, edge=0.8, dither=False)
                    if face in sides(t):
                        p.clear(0, 0, p.w * 0.3, p.h * 0.4).clear(p.w * 0.7, 0, p.w, p.h * 0.4)
        ember = bone.cube((cx - sx * 0.6 - 0.5, cy + 4.0, cz - 0.3 - 0.5), (1, 1, 1), -0.3, (45, 45, 0), (cx - sx * 0.6, cy + 4.5, cz - 0.3))
        glow(ember, FIRE_L, FIRE, FIRE_W)


# ------------------------------------------------------------------------------------------ the dress
def dress(f, L_):
    suit(f)
    head(f)
    tail(f)
    wings(f)
    hellfire(f)


def build():
    look, _old, bones = npcs.PEOPLE[KEY]
    return npcs.build_person(KEY, look, dress, bones)()
