"""v11.12 older boss, rebuilt: the Brain Eater - a psychic aberration in dark robes (all art is original).

Built on the same frame as `monsters.robed_dead(..., tentacles=True)` (the same `Rig` call: the same bones, parents and
pivots, with the robe bone), so his animations (look_at_target, idle, robe_walk, attack, cast) and the boss moves drive it.

A gaunt robed horror with a huge swept-back violet cranium, its brain folds veined with pale light and a vertical third
eye in the brow; a sunken face with two glowing pale eyes under heavy ridges, finned ears and a ring-lipped pit of a
mouth from which a mass of long suckered tentacles hangs to his chest, two thick and four slender, with two short barbels
curling out at the cheeks. Dark layered robes with violet trim, a tall flared collar standing out at either side of the
head, chitinous shoulder plates with spines, an overcoat open over a sash with a pale-eyed brooch, tattered hem strips,
and tentacles lashing at the floor beneath the hem. Psychic runes glow all down the robe, on the sleeves and hem and in a
sigil on the chest; glowing rune tablets drift in a ring about his head. His clawed violet hands hang from bell sleeves,
a pale orb of mind-force turning in the left.
"""
from __future__ import annotations

import math
import random

import numpy as np

import companions
from modelkit import shade, mix
from companions import paint, toon, toon_metal, pixel_shade, hollow, sides, _rot
from monsters import Rig, RUNE_GLYPHS

KEY = "brain_eater"

ROBE = "#2a1a3a"       # the old robe colour
ROBE_D = "#180e24"
ROBE_L = "#3c2652"
TRIM = "#6a3a8a"       # the old trim colour
TRIM_L = "#9a66c0"
SKIN = "#9a6aa8"       # the old violet skin
SKIN_D = "#6e4a82"
SKIN_L = "#c096d0"
BRAIN = "#c88ad8"      # the old brain colour
BRAIN_D = "#8a56a2"
RUNE = "#e6b8ff"       # glowing psychic runes
RUNE_C = "#ffffff"
EYE = "#f6f6b4"        # pale glowing eyes
EYE_D = "#c8c868"
CHITIN = "#3a2250"
BONE = "#cfc2b0"
DARK = "#0e0816"
CLEAR = (0, 0, 0, 0)


def _r():
    return companions.R


# ------------------------------------------------------------------------------------------ geometry helpers
def ang(v):
    x, y, z = v
    return (math.degrees(math.atan2(-z, math.hypot(x, y))), 0, math.degrees(math.atan2(x, y)))


def beam(bone, start, v, length, w=1, d=1, inflate=0.0):
    """A box growing from `start` along the direction `v`; returns it and its far end."""
    v = np.array(v, float)
    v = v / np.linalg.norm(v)
    x, y, z = start
    rot = ang(v)
    c = bone.cube((x - w / 2, y, z - d / 2), (w, length, d), inflate, rot, (x, y, z))
    return c, np.array(start, float) + v * (length - 0.25)


# ------------------------------------------------------------------------------------------ materials
def glyphs(p, x, y, n, color, seed=0, cell=0.5, gap=0.5):
    """A row of psychic rune glyphs, a texel each cell at the smallest resolution."""
    for k in range(n):
        g = RUNE_GLYPHS[(seed + k) % len(RUNE_GLYPHS)]
        gx = x + k * (3 * cell + gap)
        for j, row in enumerate(g):
            for i, ch in enumerate(row):
                if ch == "X":
                    p.rect(gx + i * cell, y + j * cell, gx + (i + 1) * cell, y + (j + 1) * cell, color)


def column(p, x, y0, y1, color, seed=0, cell=0.5):
    """A column of glyphs running down a face, between y0 and y1."""
    y = y0
    k = 0
    while y + 5 * cell <= y1:
        glyphs(p, x, y, 1, color, seed + k, cell)
        y += 5 * cell + 0.6
        k += 1


def cloth(c, color=ROBE, trim=None, folds=True, seed=0):
    """Robe cloth: lit from above, long dark folds down it, an optional trim along the foot."""
    toon(c, color)
    rnd = random.Random(seed * 31 + int(c.origin[0] * 7 + c.origin[2] * 3))
    for f in sides(c):
        with paint(f) as p:
            if folds and p.w >= 2:
                x = 0.5
                while x < p.w - 0.3:
                    p.line([(x, 0.4), (x + rnd.uniform(-0.3, 0.3), p.h)], shade(color, 0.7))
                    x += rnd.uniform(1.0, 1.8)
            if trim:
                p.rect(0, p.h - 0.7, p.w, p.h, trim)
                p.rect(0, p.h - 0.7, p.w, p.h - 0.45, shade(trim, 1.3))
    return c


def flesh(c, color=SKIN, seed=0, veins=True):
    toon(c, color)
    rnd = random.Random(seed * 17 + int(c.origin[0] * 5 + c.origin[1] * 3 + c.origin[2]))
    if veins:
        for f in sides(c):
            with paint(f) as p:
                for _ in range(max(1, int(p.w * p.h / 6))):
                    x, y = rnd.uniform(0, p.w - 0.5), rnd.uniform(0, p.h - 0.5)
                    p.line([(x, y), (x + rnd.uniform(-0.6, 0.6), y + 0.8)], SKIN_D)
    return c


def brain(c, seed=0, glow=True):
    """Exposed brain: pink-violet folds in winding dark grooves, pale veins of psychic light between them."""
    toon(c, BRAIN)
    rnd = random.Random(seed * 13 + int(c.origin[0] * 3 + c.origin[2] * 5))
    for f in c.faces:
        with paint(f) as p:
            for _ in range(max(3, int(p.w * p.h / 1.3))):
                x, y = rnd.uniform(0, p.w), rnd.uniform(0, p.h)
                pts = [(x, y)]
                for _k in range(4):
                    x += rnd.uniform(-0.9, 0.9)
                    y += rnd.uniform(-0.7, 0.7)
                    pts.append((x, y))
                p.line(pts, BRAIN_D)
            if glow:
                for _ in range(max(1, int(p.w * p.h / 14))):
                    x, y = rnd.uniform(0.3, max(0.4, p.w - 0.8)), rnd.uniform(0.3, max(0.4, p.h - 0.8))
                    p.line([(x, y), (x + rnd.uniform(0.3, 1.0), y + rnd.uniform(-0.4, 0.4))], RUNE)
    return c


def chitin(c, color=CHITIN, seed=0, edge=TRIM_L):
    toon_metal(c, color)
    for f in sides(c):
        with paint(f) as p:
            p.rect(0, 0, p.w, 0.25, edge)
            p.line([(0.4, p.h - 0.4), (p.w - 0.4, p.h - 0.4)], shade(color, 0.55))
    return c


def glow(c, core=EYE, halo=EYE_D):
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, core, light=1.0, span=0.8, base=0.5, edge=1.0, dither=False)
            W, H = p.img.width, p.img.height
            for x in range(W):
                for y in (0, H - 1):
                    p.img.putpixel((x, y), companions.rgba(halo))
            for y in range(H):
                for x in (0, W - 1):
                    p.img.putpixel((x, y), companions.rgba(halo))
            if W >= 3 and H >= 3:
                p.img.putpixel((1, 1), companions.rgba(RUNE_C))
    return c


# ------------------------------------------------------------------------------------------ the head
def head(rig):
    hd, sk = rig.head, rig.skull
    top = rig.top  # 26
    z0 = sk.origin[2]  # -3.5
    # the face: smooth, gaunt, violet, sunken sockets, two slits for a nose, the mouth a dark pit
    flesh(sk, SKIN, 1, False)
    with paint(sk.front) as p:
        w, h = p.w, p.h
        for sx in (-1, 1):
            cx = w / 2 + sx * 1.9
            p.rect(cx - 1.4, 2.4, cx + 1.4, 4.4, SKIN_D)  # the sunken socket
            p.rect(cx - 1.2, 2.6, cx + 1.2, 4.2, DARK)
            p.poly([(cx - sx * 1.6, 1.8), (cx + sx * 1.5, 2.5), (cx + sx * 1.5, 2.1), (cx - sx * 1.6, 1.4)], SKIN_D)  # the brow shadow
            p.line([(cx - 1.0, 4.9), (cx + 1.0, 4.9)], SKIN_D)  # the hollow below
        p.rect(w / 2 - 0.5, 4.7, w / 2 - 0.2, 5.4, DARK)  # the nose slits
        p.rect(w / 2 + 0.2, 4.7, w / 2 + 0.5, 5.4, DARK)
        p.rect(w / 2 - 2.2, 5.7, w / 2 + 2.2, 7, DARK)  # the mouth pit
    for f in (sk.left, sk.right):
        with paint(f) as p:
            p.rect(p.w * 0.3, 1.8, p.w * 0.45, 2.6, SKIN_D)
    # the cranium: swollen, swept back, in two layers of brain; the folds veined with pale light
    cr = hd.cube((-4, top + 3, z0 + 0.5), (8, 5, 8), 0.15)
    brain(cr, 1)
    cr2 = hd.cube((-3, top + 7.0, z0 + 1.5), (6, 3, 6), 0.1)
    brain(cr2, 2)
    for k, x in enumerate((-2.2, 0.0, 2.2)):  # three raised folds running front to back over the top
        fold = hd.cube((x - 0.5, top + 9.7, z0 + 1.2), (1, 1, 6), 0.15)
        brain(fold, 3 + k, False)
    for sx in (-1, 1):  # two heavy lobes at the sides
        lobe = hd.cube((sx * 4.2 - 0.5, top + 4.5, z0 + 2), (1, 3, 5), 0.2)
        brain(lobe, 7 + sx)
    # the third eye: a vertical slit of pale light in the brow, ringed by a dark lid
    lid = hd.cube((-1.0, top + 3.5, z0 - 0.1), (2, 3, 1), 0.1)
    flesh(lid, SKIN_D, 5, False)
    eye3 = hd.cube((-0.5, top + 3.9, z0 - 0.5), (1, 2, 1), 0.0)
    glow(eye3)
    # the sunken eyes: pale glowing orbs in dark sockets, under a hard brow ridge
    for sx in (-1, 1):
        ex = sx * 1.9
        sock = hd.cube((ex - 1.5, top + 2.5, z0 - 0.4), (3, 2, 1), 0.0)
        flesh(sock, DARK, 6 + sx, False)
        with paint(sock.front) as p:
            p.rect(0.2, 0.1, p.w - 0.2, p.h - 0.1, DARK)
        eye = hd.cube((ex - 1.0, top + 2.8, z0 - 0.5), (2, 1, 1), 0.05)
        glow(eye)
        with paint(eye.front) as p:
            p.rect(p.w / 2 - 0.2, 0.0, p.w / 2 + 0.2, p.h, "#5a5a20")  # a slit pupil
        brow = hd.cube((ex - 1.6, top + 4.2, z0 - 0.6), (3, 1, 1), 0.15, (0, 0, sx * -16), (ex, top + 4.5, z0))
        flesh(brow, SKIN_D, 8 + sx, False)
        cheek = hd.cube((ex - 1.0, top + 1.4, z0 - 0.5), (2, 1, 1), 0.1, (0, 0, sx * 8), (ex, top + 1.7, z0))
        flesh(cheek, SKIN, 9 + sx, False)
    # fin-like ears sweeping out and back, ribbed with violet
    for sx in (-1, 1):
        for k, (dy, ln) in enumerate(((0.0, 4), (1.8, 3))):
            e, _ = beam(hd, (sx * 3.4, top + 3.6 + dy, 0.0), (sx * 1.0, 0.45 + 0.2 * k, 0.45), ln, 1, 2, 0.0)
            flesh(e, SKIN if k == 0 else SKIN_L, 10 + k, False)
            with paint(e.left if sx > 0 else e.right) as p:
                for i in range(1, int(p.w), 1):
                    p.line([(i, 0.2), (i, p.h)], SKIN_D)
    # the mouth: a ringed pit of lips the tentacles grow from
    lip = hd.cube((-2.0, top + 0.3, z0 - 0.8), (4, 2, 1), 0.2)
    flesh(lip, SKIN_D, 12, False)
    with paint(lip.front) as p:
        p.rect(0.4, 0.3, p.w - 0.4, p.h - 0.3, DARK)
        for k in range(5):  # ringed with tiny teeth
            p.rect(0.6 + k * 0.7, 0.3, 0.9 + k * 0.7, 0.8, BONE)
    # the face tentacles: two thick, four slender, long, suckered, curling
    def tent_paint(c, i, n, thick):
        t0, t1 = i / n, (i + 1) / n
        for f in c.faces:
            with paint(f) as p:
                pixel_shade(p, shade(SKIN_D, 0.85), tip=SKIN, grad=(t0, t1), span=1.4, base=1.2)
                if f in sides(c) and p.h >= 1.5:
                    y = 0.7
                    while y < p.h - 0.3:
                        if p.w >= 1.5:
                            for sx_ in (0.3, p.w - 0.55):
                                p.rect(sx_, y, sx_ + 0.25, y + 0.25, RUNE if i == n - 1 else BONE)
                        else:
                            p.rect(p.w / 2 - 0.125, y, p.w / 2 + 0.125, y + 0.25, BONE)
                        y += 0.9
        if i == n - 1:  # the tip glows faintly
            for f in c.faces:
                with paint(f) as p:
                    p.rect(0, p.h * 0.55, p.w, p.h, RUNE)
    specs = [(-1.0, 2, 4, 3.2, 0.9), (1.0, 2, 4, 3.2, -0.9), (-2.1, 1, 4, 2.8, 1.4), (2.1, 1, 4, 2.8, -1.4), (0.0, 1, 5, 3.2, 0.6)]
    for i, (x, w, n, ln, sway) in enumerate(specs):
        pt = np.array([x, top + 1.6, z0 - 0.9])
        v = np.array([x * 0.15, -1.0, -0.35])
        for s_ in range(n):
            ww = max(1, w - (1 if s_ > 1 else 0))
            c, pt = beam(hd, tuple(pt), v, ln - s_ * 0.25, ww, ww, -0.05)
            tent_paint(c, s_, n, w)
            v = v + np.array([sway * (0.55 if s_ % 2 == 0 else -0.8), 0.0, -0.15 + 0.15 * s_])
            v = v / np.linalg.norm(v)
    for sx in (-1, 1):  # two short barbels curling out at the cheeks
        pt = np.array([sx * 2.6, top + 2.4, z0 - 0.3])
        v = np.array([sx * 0.9, -0.5, -0.3])
        for s in range(2):
            c, pt = beam(hd, tuple(pt), v, 2.2, 1, 1, 0.0)
            tent_paint(c, s, 2, 1)
            v = v + np.array([-sx * 0.5, -0.5, -0.2])
            v = v / np.linalg.norm(v)
    # the halo of drifting rune tablets behind the head, an arc of them facing forward (floating on purpose)
    for k in range(7):
        a = math.radians(-78 + k * 26)
        r = 8.6
        cx, y = math.sin(a) * r, top + 3.4 + math.cos(a) * r * 0.68 - 1.0
        cz = 6.0
        t = hd.cube((cx - 1.5, y - 1.5, cz - 0.5), (3, 3, 1), -0.25, (0, 0, -math.degrees(a) * 0.8), (cx, y, cz))
        toon(t, ROBE_D)
        for f in (t.front, t.back):
            with paint(f) as p:
                p.rect(0, 0, p.w, 0.25, RUNE)
                p.rect(0, p.h - 0.25, p.w, p.h, RUNE)
                p.rect(0, 0, 0.25, p.h, RUNE)
                p.rect(p.w - 0.25, 0, p.w, p.h, RUNE)
                glyphs(p, p.w / 2 - 0.75, p.h / 2 - 1.25, 1, RUNE, k * 2, 0.5)
        for f in sides(t) + [t.top, t.bottom]:
            if f in (t.front, t.back):
                continue
            with paint(f) as p:
                p.fill(RUNE)


# ------------------------------------------------------------------------------------------ the body
def body(rig):
    b = rig.body
    top, lt = rig.top, rig.leg_top  # 26, 14
    # the torso: the old robe colour, with the chest open in a V on pale violet skin and a glowing sigil on it
    cloth(rig.torso, ROBE, None, True, 1)
    with paint(rig.torso.front) as p:
        w, h = p.w, p.h
        p.poly([(w / 2 - 2.3, 0), (w / 2 + 2.3, 0), (w / 2, 6.5)], SKIN_D)
        p.poly([(w / 2 - 1.6, 0), (w / 2 + 1.6, 0), (w / 2, 5.0)], SKIN)
        for k in range(3):  # ribs showing through the skin
            y = 1.4 + k * 1.1
            p.line([(w / 2 - 1.2 + k * 0.3, y), (w / 2 + 1.2 - k * 0.3, y)], SKIN_D)
        p.ellipse(w / 2 - 1.5, 7.2, w / 2 + 1.5, 10.2, None, RUNE)  # the sigil: a ring of light round a glyph
        glyphs(p, w / 2 - 0.75, 7.75, 1, RUNE, 2, 0.5)
        p.rect(w / 2 - 0.2, 10.4, w / 2 + 0.2, h, RUNE)
    for f in (rig.torso.left, rig.torso.right):
        with paint(f) as p:
            column(p, p.w / 2 - 0.75, 1.0, p.h - 1.0, RUNE, 1)
    # the overcoat: two long flaps open at the front, trimmed in violet, glowing runes down the edge
    for sx in (-1, 1):
        fl = b.cube((0.3 if sx > 0 else -3.9, 14.0, -2.7), (3, 11, 1), 0.2, (0, sx * -4, 0), (sx * 2.0, 25, -2.2))
        cloth(fl, ROBE_L, None, True, 3 + sx)
        with paint(fl.front) as p:
            ex = 0 if sx > 0 else p.w - 0.5
            p.rect(ex, 0, ex + 0.5, p.h, TRIM)
            p.rect(ex + (0.5 if sx > 0 else -0.25), 0, ex + (0.75 if sx > 0 else 0), p.h, RUNE)
            p.rect(0, p.h - 0.6, p.w, p.h, TRIM)
            glyphs(p, p.w / 2 - 0.5 + (0.3 * sx), 3.0, 1, RUNE, 3 + (sx > 0), 0.5)
            glyphs(p, p.w / 2 - 0.5 + (0.3 * sx), 6.5, 1, RUNE, 1 + (sx > 0), 0.5)
    # the back of the coat, long and plain but for a great sigil of runes
    bk = b.cube((-3.5, 14.0, 2.0), (7, 12, 1), 0.25)
    cloth(bk, ROBE_L, None, True, 5)
    with paint(bk.back) as p:
        p.ellipse(p.w / 2 - 2.2, 2.6, p.w / 2 + 2.2, 7.0, None, RUNE)
        p.ellipse(p.w / 2 - 1.4, 3.4, p.w / 2 + 1.4, 6.2, None, TRIM_L)
        glyphs(p, p.w / 2 - 0.75, 3.75, 1, RUNE, 4, 0.5)
        p.line([(p.w / 2, 0.5), (p.w / 2, 2.6)], RUNE)
        p.line([(p.w / 2, 7.0), (p.w / 2, p.h - 0.5)], RUNE)
    # the sash, a pale-eyed brooch, and two paper charms with runes
    sash = b.cube((-3.5, 14.0, -2.0), (7, 2, 4), 0.5)
    cloth(sash, TRIM, TRIM_L, False, 6)
    hollow(sash)
    ring = b.cube((-1.5, 13.8, -3.4), (3, 3, 1), 0.1)
    toon_metal(ring, CHITIN, TRIM_L)
    with paint(ring.front) as p:
        p.ellipse(0.4, 0.4, p.w - 0.4, p.h - 0.4, DARK)
        p.ellipse(0.9, 0.9, p.w - 0.9, p.h - 0.9, EYE)
        p.rect(p.w / 2 - 0.15, 0.9, p.w / 2 + 0.15, p.h - 0.9, "#5a5a20")
    for k, x in enumerate((-2.2, 2.0)):
        tag = b.cube((x - 0.5, 8.5, -3.3), (1, 4, 1), 0.05, (-6 + k * 10, 0, (k * 2 - 1) * 4), (x, 13.8, -3.0))
        toon(tag, "#d9cfe8")
        with paint(tag.front) as p:
            glyphs(p, p.w / 2 - 0.75, 0.7, 1, "#8a2aa8", k, 0.5)
            p.rect(0, p.h - 0.4, p.w, p.h, TRIM)
    # the mantle: chitin shoulder plates with spines, a gorget of dark cloth, and a tall flared collar at each side
    gor = b.cube((-4.0, 24.4, -2.6), (8, 2, 5), 0.3)
    cloth(gor, ROBE_L, TRIM, False, 7)
    hollow(gor)
    for sx in (-1, 1):
        cx = sx * 4.5
        for i in range(2):
            pl = b.cube((cx - 2.5 + sx * i * 0.4, 25.0 - i * 1.8, -2.7), (5 - i, 2, 5), 0.15, (0, 0, sx * (14 + i * 12)), (cx, 27.5, 0))
            chitin(pl, CHITIN if i == 0 else shade(CHITIN, 1.2), 7 + i)
            with paint(pl.front) as p:
                p.rect(0.3, 0.8, p.w - 0.3, 1.1, RUNE)
        for k, (dz, ln) in enumerate(((-1.6, 3), (0.0, 4), (1.6, 3))):
            sp, _ = beam(b, (cx + sx * 0.7, 26.6, dz), (sx * 0.6, 1.0, dz * 0.1), ln, 1, 1, 0.0)
            chitin(sp, shade(CHITIN, 1.3), 9 + k, BONE)
        # the collar: a tall panel flaring out beside the head, violet edged, runes glowing up its face
        for k, (dz, hgt, lean) in enumerate(((0.8, 9, 0.5), (3.0, 7, 0.4))):
            col, _ = beam(b, (sx * 3.2, 24.2, dz), (sx * lean, 1.0, -0.05), hgt, 1, 3, 0.0)
            cloth(col, ROBE_L if k == 0 else ROBE, None, True, 11 + k)
            for f in (col.right, col.left):
                with paint(f) as p:
                    p.rect(p.w - 0.4, 0, p.w, p.h, TRIM) if f is col.right else p.rect(0, 0, 0.4, p.h, TRIM)
                    p.rect(0, 0, p.w, 0.4, TRIM_L)
                    column(p, p.w / 2 - 0.75, 1.2, p.h - 0.4, RUNE, k * 2, 0.5)
    # a hanging tail of cloth behind each shoulder from the mantle
    for sx in (-1, 1):
        cp = b.cube((sx * 2.0 - 1.0, 12.0, 2.9), (2, 11, 1), 0.1, (4, 0, sx * -3), (sx * 2.0, 23, 3.0))
        cloth(cp, ROBE, TRIM, True, 13 + sx)


# ------------------------------------------------------------------------------------------ the robe
def robe(rig):
    r = rig.robe
    lt = rig.leg_top
    # the old four panels, as before (so the robe walk drives them), now in layers of cloth, trim and runes
    spec = ((-3.8, -2.6, 8, 1, -8, 0), (-3.8, 1.6, 8, 1, 8, 0), (-4.4, -2.2, 1, 4, 0, 8), (3.4, -2.2, 1, 4, 0, -8))
    for side, (ox, oz, w, d, rx, rz) in enumerate(spec):
        c = r.cube((ox, 0, oz), (w, lt, d), 0.0, (rx, 0, rz), (ox + w / 2, lt, oz + d / 2))
        cloth(c, ROBE, TRIM, True, 20 + side)
        rnd = random.Random(side * 31)
        for f in sides(c):
            with paint(f) as p:
                for x in range(p.img.width):  # ragged hem
                    for k in range(rnd.randint(0, 5)):
                        p.px(x, p.img.height - 1 - k, CLEAR)
                p.rect(0, 0.4, p.w, 0.9, TRIM)
                if p.w >= 4:
                    p.rect(0, p.h - 3.6, p.w, p.h - 3.4, TRIM_L)
                    n = int((p.w - 0.6) // 1.5)
                    glyphs(p, 0.6, p.h - 3.0, max(1, n), RUNE, side * 3, 0.5, 0.25)
    # long sash-panels over the front and back, edged with glowing runes
    for z, face_name in ((-3.0, "front"), (2.5, "back")):
        panel = r.cube((-2.5, 0.5, z), (5, 13, 1), 0.2, (-6 if z < 0 else 6, 0, 0), (0, lt, z))
        cloth(panel, ROBE_L, TRIM, True, 30 + int(z))
        with paint(getattr(panel, face_name)) as p:
            p.rect(0, 0, 0.4, p.h, TRIM)
            p.rect(p.w - 0.4, 0, p.w, p.h, TRIM)
            column(p, p.w / 2 - 0.75, 1.5, p.h - 2.0, RUNE, 2)
            p.rect(p.w / 2 - 0.2, 0, p.w / 2 + 0.2, 1.2, RUNE)
        rnd = random.Random(int(z * 10))
        for f in sides(panel):
            with paint(f) as p:
                for x in range(p.img.width):
                    for k in range(rnd.randint(0, 6)):
                        p.px(x, p.img.height - 1 - k, CLEAR)
    # tattered strips round the hem, each ragged at its foot, with a glowing rune
    ring = [(-5.0, -1.5, 0, 6), (-4.2, -3.4, 25, 8), (-1.2, -4.4, 8, 6), (2.0, -4.2, -8, 7), (4.2, -3.2, -22, 8), (5.0, -0.5, 0, 6),
            (4.6, 2.6, -15, 7), (2.0, 4.0, 5, 6), (-1.5, 4.2, 8, 7), (-4.4, 2.8, 22, 8)]
    for i, (x, z, ry, ln) in enumerate(ring):
        rz = (x / 5.0) * 8
        rx = (z / 4.5) * -8
        st = r.cube((x - 1.0, 0.2, z - 0.5), (2, ln, 1), 0.0, (rx, ry, rz), (x, ln, z))
        cloth(st, ROBE_D if i % 2 else ROBE, TRIM, True, 40 + i)
        rnd = random.Random(i * 7)
        for f in sides(st):
            with paint(f) as p:
                for xx in range(p.img.width):
                    for k in range(rnd.randint(1, 5)):
                        p.px(xx, p.img.height - 1 - k, CLEAR)
                if p.w >= 1.5 and f in (st.front, st.back):
                    glyphs(p, p.w / 2 - 0.75, 1.0, 1, RUNE, i, 0.5)
    # tentacles lashing out under the hem along the floor
    for i, (x, z, vx, vz) in enumerate(((-4.0, -3.5, -1.0, -0.8), (4.0, -3.5, 1.0, -0.8), (-3.5, 3.5, -0.8, 1.0), (3.8, 3.5, 0.9, 0.9), (0.0, -4.5, 0.2, -1.0))):
        pt = np.array([x, 2.0, z])
        v = np.array([vx, -0.35, vz])
        n = 3
        for s in range(n):
            c, pt = beam(r, tuple(pt), v, 2.6 - s * 0.4, 1 if s else 2, 1 if s else 2, 0.0)
            for f in c.faces:
                with paint(f) as p:
                    pixel_shade(p, SKIN_D, tip=SKIN, grad=(s / n, (s + 1) / n), span=1.2)
                    if f in sides(c) and p.h >= 1.5:
                        for yy in (0.6, 1.8):
                            p.rect(p.w / 2 - 0.2, yy, p.w / 2 + 0.2, yy + 0.4, BONE)
            v = v + np.array([0.3 * (1 if i % 2 else -1), 0.28, 0.0])
            v = v / np.linalg.norm(v)
        # keep these from sinking below the floor: the last piece lifts


# ------------------------------------------------------------------------------------------ the arms
def arms(rig):
    for limb, c, sx in zip(rig.arm_l, rig.arms_c, (-1, 1)):
        bone, x0, w, z0, d, y0, y1 = limb.bone, limb.x0, limb.w, limb.z0, limb.d, limb.y0, limb.y1
        cx = x0 + w / 2
        flesh(c, SKIN, 20 + sx, True)
        # the sleeve: a long dark sleeve, a bell cuff flaring to the wrist with a glowing rune band, a trim edge
        sl = limb.cube(y0 + 5, y1, 0.7)
        cloth(sl, ROBE, None, True, 50 + sx)
        hollow(sl)
        bell = bone.cube((x0, y0 - 0.2, z0), (w, 5, d), 1.2)
        cloth(bell, ROBE_L, TRIM, True, 52 + sx)
        hollow(bell)
        for f in sides(bell):
            with paint(f) as p:
                p.rect(0, p.h - 1.7, p.w, p.h - 1.4, RUNE)
                if p.w >= 3:
                    glyphs(p, p.w / 2 - 0.75, p.h - 4.6, 1, RUNE, 2 + sx, 0.5)
        bind = bone.cube((x0, y1 - 5.6, z0), (w, 1, d), 0.85)
        cloth(bind, TRIM, TRIM_L, False, 54)
        hollow(bind)
        with paint(bind.front) as p:
            glyphs(p, p.w / 2 - 0.5, 0.15, 1, RUNE, 0, 0.25)
        # the hand: a bony violet palm reaching forward out of the sleeve, four long jointed claws and a hooked thumb
        palm, pe = beam(bone, (cx, y0 + 1.6, 0.0), (0, -1.0, -0.9), 3, 2, 2, -0.1)
        flesh(palm, SKIN_L, 56 + sx, False)
        for k in range(4):
            fx = pe[0] + (k - 1.5) * 0.5
            pt = np.array([fx, pe[1] + 0.2, pe[2] - 0.2])
            v = np.array([(k - 1.5) * 0.12, -0.55, -1.0])
            for j, ln in enumerate((2.4, 2.0)):
                cf, pt = beam(bone, tuple(pt), v, ln, 1, 1, -0.2)
                for f in cf.faces:
                    with paint(f) as p:
                        pixel_shade(p, SKIN_L if j == 0 else BONE, tip=DARK, grad=(0.0, 1.0), span=1.2)
                v = v + np.array([0.0, -0.9, 0.1])
                v = v / np.linalg.norm(v)
        th, _ = beam(bone, (pe[0] - sx * 0.7, pe[1] + 0.9, pe[2] + 0.4), (-sx * 0.6, -0.5, -1.0), 2.4, 1, 1, -0.1)
        for f in th.faces:
            with paint(f) as p:
                pixel_shade(p, BONE, tip=DARK, grad=(0.0, 1.0), span=1.0)
        # a bone ring and a glowing stud at the wrist
        stud = bone.cube((cx - 0.5, y0 + 0.6, z0 - 1.2), (1, 1, 1), 0.0)
        glow(stud, RUNE, TRIM_L)


def orb(rig):
    """A pale orb of mind-force held in the left claws: a glassy shell, a hot core and three tiny orbiting runes."""
    bone = rig.offhand
    x = rig.ox
    z = rig.arm_l[1].z0 - 0.5
    y = 9.2
    z -= 3.8
    shell = bone.cube((x - 1.5, y - 1.5, z - 1.5), (3, 3, 3), 0.25)
    for f in shell.faces:
        with paint(f) as p:
            pixel_shade(p, "#a878d8", light=0.5, span=0.7, base=0.7, edge=1.2, dither=False)
            p.outline(RUNE)
    core = bone.cube((x - 0.5, y - 0.5, z - 0.5), (1, 1, 1), 0.2, (45, 0, 45), (x, y, z))
    glow(core, RUNE_C, RUNE)
    for k in range(3):
        a = k * 2.1
        sh = bone.cube((x + math.cos(a) * 2.8 - 0.5, y + math.sin(a * 1.3) * 1.5 - 0.5, z + math.sin(a) * 2.8 - 0.5), (1, 1, 1), -0.2, (30 * k, 45, 0),
                       (x + math.cos(a) * 2.8, y, z + math.sin(a) * 2.8))
        glow(sh, RUNE, TRIM_L)


def build():
    rig = Rig("brain_eater", head=(7, 7, 7), torso=(7, 12, 4), arm=(2, 12, 2), leg=(3, 14, 3), gap=0.5, bones=("robe",), arm_drop=1.5)
    for c in rig.legs_c:
        for f in c.faces:
            with paint(f) as p:
                p.clear()  # under the robe there is nothing but darkness
    head(rig)
    body(rig)
    robe(rig)
    arms(rig)
    orb(rig)
    return rig.m
