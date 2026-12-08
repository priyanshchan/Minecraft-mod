"""v11.4 side boss: Ixtapha, the Dune Scorpion Queen (all art is original).

A giant desert scorpion queen: a glossy armoured carapace of sand-gold and amber, split by dark seams, under darker bronze
dorsal plates with ridges and spines; a segmented tail arching high over her back, its last joint a swollen venom sac and a
great curved stinger that glows venom-green at the tip; two huge serrated pincers carried forward on jointed arms; a cluster
of small glowing amber eyes on the head and a crown-like crest of gold spines that marks her as queen; eight jointed legs
with knee spines.

Built on the frame of `eight_edge_assassin` (monsters.quadruped, kind "insect"): the same bones, parents, pivots and the
tail's rest rotation (root, body, head, leg0-leg3, tail), so its animations drive her. Four bones are added, `leg4` to
`leg7`, children of `body` set like the template's legs, for the other four legs; the pincers ride the `head` bone and the
tail's segments, sting and spines ride the `tail` bone. Glow is painted, as in monsters.py: amber eyes and crown gem, venom
green on the sac and stinger. Scaled about 2.4x in game.
"""
from __future__ import annotations

import math
import random

import numpy as np

import companions
from modelkit import Model, shade, mix
from companions import paint, toon_metal, pixel_shade, sides, _rot

KEY = "ixtapha"

# ------------------------------------------------------------------------------------------ palette
GOLD = "#c89a4a"
GOLD_L = "#e0b866"
SEAM = "#5a3a1a"
BRONZE = "#8a5a26"
BRONZE_L = "#b88038"
DARK = "#2a1a0c"
AMBER = "#ffb02e"
AMBER_L = "#ffe69a"
AMBER_D = "#7a3a10"
VENOM = "#9cff3a"
VENOM_L = "#e8ffb8"
VENOM_D = "#3f7a14"
IVORY = "#efe0b8"


# ------------------------------------------------------------------------------------------ segments
def upseg(bone, base, w, length, d, rot, inflate=0.0):
    """A box standing on `base` (its bottom centre), turned about that point; returns it and its far end."""
    b = np.array(base, float)
    c = bone.cube((b[0] - w / 2, b[1], b[2] - d / 2), (w, length, d), inflate, rot, tuple(b))
    return c, b + _rot(*rot) @ np.array([0, length - 0.3, 0])


def dirv(rot):
    return _rot(*rot) @ np.array([0.0, 1.0, 0.0])


# ------------------------------------------------------------------------------------------ materials
def shell(c, col=GOLD, hi=GOLD_L, seed=0, ring=False, pits=True):
    """Glossy chitin: a lit ramp with a glint, dark seams at the edges, a few pits."""
    toon_metal(c, col)
    rnd = random.Random(seed * 977 + int(c.origin[0] * 7 + c.origin[1] * 13 + c.origin[2] * 29))
    for f in sides(c) + [c.top]:
        with paint(f) as p:
            if p.w >= 2 and p.h >= 1.5:
                p.rect(0, 0.0, p.w, 0.5, mix(col, hi, 0.7) if f is not c.top else mix(col, hi, 0.4))
            if pits:
                for _ in range(max(0, int(p.w * p.h / 5))):
                    x, y = rnd.uniform(0.3, p.w - 0.6), rnd.uniform(0.6, p.h - 0.3)
                    p.rect(x, y, x + 0.5, y + 0.5, shade(col, 0.72))
            if f is c.top:
                p.rect(0, 0, p.w, 0.5, SEAM).rect(0, p.h - 0.5, p.w, p.h, SEAM)
                if p.w >= 3:
                    p.rect(0, 0, 0.5, p.h, SEAM).rect(p.w - 0.5, 0, p.w, p.h, SEAM)
            elif p.h >= 1.5:
                p.rect(0, p.h - 0.5, p.w, p.h, SEAM)
                if ring:
                    p.rect(0, 0, p.w, 0.5, SEAM)
    return c


def plate(c, seed=0):
    """A darker bronze dorsal plate with a lit rim and engraved lines."""
    toon_metal(c, BRONZE, BRONZE_L)
    for f in sides(c) + [c.top]:
        with paint(f) as p:
            p.rect(0, p.h - 0.5, p.w, p.h, DARK)
            if f is c.top:
                p.rect(0, 0, p.w, 0.5, DARK).rect(0, p.h - 0.5, p.w, p.h, DARK)
                p.rect(p.w / 2 - 0.25, 0.5, p.w / 2 + 0.25, p.h - 0.5, shade(BRONZE, 0.7))
                for k in range(1, int(p.w)):
                    p.rect(k - 0.25, 0.5, k, 1.0, BRONZE_L)
            elif p.h >= 1:
                p.rect(0, 0, p.w, 0.5, shade(BRONZE_L, 1.1))
    return c


def horn(c, base=BRONZE, tip=IVORY, grad=(0.0, 1.0)):
    """A spine: bronze at the root fading to a pale tip, narrowing to a point."""
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, tip, tip=base, grad=(1 - grad[1], 1 - grad[0]), span=1.4, metal=True)
            if f in sides(c) and p.w >= 1:
                p.clear(0, 0, p.w * 0.25, p.h * 0.45).clear(p.w * 0.75, 0, p.w, p.h * 0.45)
    with paint(c.top) as p:
        p.clear().rect(p.w * 0.25, p.h * 0.25, p.w * 0.75, p.h * 0.75, tip)
    return c


def spike(bone, base, length, rot, w=1, base_c=BRONZE, tip_c=IVORY, inflate=-0.1):
    c, end = upseg(bone, base, w, length, w, rot, inflate)
    horn(c, base_c, tip_c)
    return c, end


def venom(c, strong=True):
    """Glowing venom: pale green core fading to deep green."""
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, VENOM_L if strong else VENOM, tip=VENOM, grad=(0.0, 1.0), span=1.0, base=0.2, edge=0.3)
    return c


# ------------------------------------------------------------------------------------------ the body
def body_on(body, m):
    core = body.cube((-3, 9, -7), (6, 5, 14))  # the template's body box
    shell(core, GOLD, GOLD_L, 1)
    with paint(core.front) as p:  # where the carapace meets the head: a dark collar seam
        p.rect(0, 0, p.w, 0.5, SEAM)
        p.rect(0.5, 1.5, p.w - 0.5, 2.0, SEAM)
    for f in (core.right, core.left):
        with paint(f) as p:  # slits of the book-lungs along the flank
            for k in range(5):
                p.rect(1.4 + k * 2.3, 2.2, 2.4 + k * 2.3, 2.6, DARK)
                p.rect(1.4 + k * 2.3, 2.6, 2.4 + k * 2.3, 3.0, SEAM)
    belly = body.cube((-2.5, 8.6, -6.5), (5, 1, 13), 0.0)
    toon_metal(belly, BRONZE)
    for f in sides(belly):
        with paint(f) as p:
            for k in range(0, int(p.w), 2):
                p.rect(k, 0, k + 0.5, p.h, DARK)
    # the tergites: five overlapping dorsal plates from the shoulders to the rump, gold over bronze
    widths = (8, 8, 7, 7, 6)
    for i, z0 in enumerate((-7, -4, -1, 2, 5)):
        w = widths[i]
        pl = body.cube((-w / 2, 13, z0), (w, 2, 3), 0.0)
        shell(pl, GOLD, GOLD_L, 5 + i, ring=True, pits=False)
        with paint(pl.front) as p:
            p.rect(0, 0, p.w, 0.5, mix(GOLD, GOLD_L, 0.9))
        br = body.cube((-w / 2 + 1.5, 15, z0 + 0.5), (w - 3, 1, 2), 0.0)
        plate(br, i)
        rd = body.cube((-0.5, 16, z0 + 0.5), (1, 1, 2), 0.0)  # the dorsal ridge, a keel down the back
        shell(rd, GOLD_L, "#fff0b0", 20 + i, pits=False)
        spike(body, (0, 16.4, z0 + 1.5), 3 - (i > 2), (-12, 0, 0), 1, BRONZE, IVORY, -0.25)
        for sx in (-1, 1):  # the plate's flaring side spines
            spike(body, (sx * (w / 2 - 0.3), 14.0, z0 + 1.5), 2.6, (0, 0, sx * 78), 1, BRONZE, IVORY, -0.2)
            if i % 2 == 0:
                spike(body, (sx * (w / 2 - 2.2), 16.0, z0 + 1.5), 2.0, (-8, 0, sx * 34), 1, BRONZE_L, IVORY, -0.25)
    # the carapace shield over the shoulders, its brow ridge swept forward
    sh = body.cube((-3.5, 13.6, -8.4), (7, 1, 2), 0.1)
    shell(sh, GOLD_L, "#fff0b0", 31, pits=False)
    # the telson socket where the tail rises
    sock = body.cube((-2, 11, 6), (4, 4, 3), 0.1)
    shell(sock, GOLD, GOLD_L, 33)
    for sx in (-1, 1):  # the genital opercula plates under the body, pale
        op = body.cube((sx * 1.5 - 0.75, 8.4, -4), (1, 1, 3), 0.0)
        shell(op, BRONZE_L, GOLD_L, 34, pits=False)


# ------------------------------------------------------------------------------------------ the head
def head_on(head):
    sk = head.cube((-2.5, 9, -12.5), (5, 5, 5), 0.0)  # the cephalothorax
    shell(sk, GOLD, GOLD_L, 40)
    with paint(sk.front) as p:
        W = p.w
        cx = W / 2
        p.rect(0, 0, W, 0.8, shade(SEAM, 1.1))  # brow shadow under the crown
        p.rect(0, 3.3, W, p.h, shade(GOLD, 0.62))  # the face plate over the mouth
        p.rect(0.5, 3.0, W - 0.5, 3.3, SEAM)
        # the eyes: a large pair, a smaller pair either side and a tiny pair above; amber, glowing
        for ex, ey, s in ((1.0, 1.3, 1.0), (-1.0, 1.3, 1.0), (1.9, 2.2, 0.5), (-1.9, 2.2, 0.5), (0.3, 0.9, 0.5), (-0.3, 0.9, 0.5)):
            x = cx + ex
            p.rect(x - s / 2 - 0.25, ey - 0.25, x + s / 2 + 0.25, ey + s + 0.25, AMBER_D)
            p.rect(x - s / 2, ey, x + s / 2, ey + s, AMBER)
            p.rect(x - s / 4, ey, x + s / 4 + 0.25, ey + s / 2, AMBER_L)
        for k in range(5):  # the mouth's pale plates
            p.rect(0.4 + k * 0.84, 3.7, 0.9 + k * 0.84, 4.8, shade(IVORY, 0.8))
    with paint(sk.top) as p:
        cx = p.w / 2
        for sx in (-1, 1):  # the median eyes on top of the skull
            x = cx + sx * 1.1
            p.rect(x - 0.75, 1.4, x + 0.75, 3.1, AMBER_D)
            p.rect(x - 0.5, 1.65, x + 0.5, 2.85, AMBER)
            p.rect(x - 0.25, 1.65, x + 0.25, 2.2, AMBER_L)
    for f in (sk.right, sk.left):
        with paint(f) as p:
            for k in range(3):  # the lateral eyes in a slanting row
                x, y = 1.3 + k * 0.9, 1.0 + k * 0.5
                p.rect(x - 0.25, y - 0.25, x + 0.75, y + 0.75, AMBER_D)
                p.rect(x, y, x + 0.5, y + 0.5, AMBER)
    # chelicerae: two heavy jaws under the face
    for sx in (-1, 1):
        ch = head.cube((sx * 1.2 - 0.9, 9.2, -13.5), (2, 2, 2), 0.0)
        toon_metal(ch, BRONZE, BRONZE_L)
        with paint(ch.front) as p:
            p.rect(0, p.h - 0.7, p.w, p.h, IVORY).rect(p.w / 2 - 0.25, 0.5, p.w / 2 + 0.25, p.h, DARK)
        spike(head, (sx * 1.0, 9.4, -13.2), 2.0, (140, 0, sx * -10), 1, IVORY, IVORY)
    # the crown: a gold band across the brow, five spikes rising in an arc and a glowing amber gem
    band = head.cube((-3, 14.0, -12.5), (6, 1, 5), 0.0)
    toon_metal(band, GOLD_L, "#fff0b0")
    for f in sides(band):
        with paint(f) as p:
            p.rect(0, p.h - 0.4, p.w, p.h, SEAM)
            for k in range(1, int(p.w)):
                p.rect(k - 0.2, 0.2, k + 0.2, 0.6, AMBER_D)
    for i, (x, l, rz, rx) in enumerate(((-2.4, 2.2, -40, -8), (-1.2, 3.0, -20, -6), (0, 4.0, 0, -4), (1.2, 3.0, 20, -6), (2.4, 2.2, 40, -8))):
        spike(head, (x, 14.8, -10.5), l, (rx, 0, rz), 1, GOLD, "#fff2c0", -0.2)
    for sx in (-1, 1):  # two more spikes swept back from behind the band
        spike(head, (sx * 1.6, 14.8, -8.8), 2.4, (-35, 0, sx * 14), 1, BRONZE_L, IVORY, -0.2)
    gem = head.cube((-0.75, 14.1, -13.1), (1, 1, 1), 0.05)
    for f in gem.faces:
        with paint(f) as p:
            pixel_shade(p, AMBER_L, tip=AMBER, grad=(0.0, 1.0), span=1.0, base=0.2, edge=0.3)
    # a ridge of spines running back along the carapace between the eyes


# ------------------------------------------------------------------------------------------ the pincers
def finger(bone, base, sx, rx, ry0, bend, lens, w, seed, mov=False):
    """One claw finger: a curved chain of three boxes bending inward, with a serrated inner edge."""
    pt = np.array(base, float)
    ry = ry0
    for i, L in enumerate(lens):
        c, nxt = upseg(bone, tuple(pt), w * (1 - 0.22 * i), L, w * (1 - 0.1 * i) + 0.4, (rx, ry, 0), 0.0)
        toon_metal(c, GOLD if not mov else BRONZE_L, GOLD_L)
        for f in sides(c):
            with paint(f) as p:
                p.rect(0, p.h - 0.5, p.w, p.h, SEAM)
                if f in (c.right, c.left) and i < len(lens) - 1:  # serrated teeth along the gripping edge
                    x = 0.2
                    while x < p.w - 0.3:
                        p.poly([(x, p.h - 0.5), (x + 0.6, p.h - 0.5), (x + 0.3, p.h - 1.4)], IVORY)
                        x += 1.0
        if i == len(lens) - 1:
            horn(c, BRONZE, IVORY)
        else:
            tooth_dir = -sx * 1 if True else 1
        pt = nxt
        ry += bend
    return pt


def pincer(head, sx):
    sh = np.array((sx * 3.8, 11.0, -9.5))
    # the shoulder joint, a dark bronze knuckle
    j = head.cube((sh[0] - 1.2, sh[1] - 1.2, sh[2] - 1.2), (2, 2, 2), 0.35)
    toon_metal(j, BRONZE, BRONZE_L)
    # the upper arm swung forward and out
    r1 = (70, -sx * 58, 0)
    c1, e1 = upseg(head, tuple(sh), 2.6, 5.5, 2.6, r1, 0.1)
    shell(c1, GOLD, GOLD_L, 50 + sx)
    spike(head, tuple(sh + dirv(r1) * 3.0 + np.array([0, 1.3, 0])), 2.2, (-30, 0, sx * 10), 1, BRONZE, IVORY)
    # the elbow
    j2 = head.cube((e1[0] - 1.3, e1[1] - 1.3, e1[2] - 1.3), (2, 2, 2), 0.5)
    toon_metal(j2, BRONZE, BRONZE_L)
    # the forearm swings back in across the front
    r2 = (84, -sx * 18, 0)
    c2, e2 = upseg(head, tuple(e1), 3.0, 5.5, 3.0, r2, 0.1)
    shell(c2, GOLD, GOLD_L, 52 + sx)
    mid = e1 + dirv(r2) * 3.0
    spike(head, tuple(mid + np.array([0, 1.6, 0])), 2.4, (-30, 0, 0), 1, BRONZE, IVORY)
    spike(head, tuple(mid + np.array([sx * 1.6, 0.2, 0])), 2.2, (0, 0, sx * 80), 1, BRONZE, IVORY)
    # the palm: a broad armoured hand
    r3 = (88, sx * 8, 0)
    palm, e3 = upseg(head, tuple(e2), 5.0, 4, 3.8, r3, 0.15)
    shell(palm, GOLD, GOLD_L, 54 + sx, ring=True)
    p0 = np.array(e2)
    plate_c = head.cube((p0[0] - 1.6, p0[1] + 1.6, p0[2] - 4.0), (3, 1, 3), 0.05, r3, tuple(p0))
    plate(plate_c)
    # the fingers: two crescents closing on each other, the outer one curved in and the inner one straight
    finger(head, tuple(e3 + np.array([sx * 1.5, 0, 0])), sx, 88, sx * 8, sx * 14, (4.2, 3.6, 3.0), 2.8, 60 + sx)
    finger(head, tuple(e3 + np.array([-sx * 1.5, 0, 0])), sx, 88, 0, -sx * 2, (4.2, 3.6, 3.0), 2.4, 70 + sx, mov=True)


# ------------------------------------------------------------------------------------------ the legs
def leg(bone, sx, z, seed, reach=1.0):
    """A jointed leg: a thick femur out and up, a knee spike, a long tibia down to a pointed foot."""
    hip = np.array((sx * 2.6, 11.0, z))
    j = bone.cube((hip[0] - 1.1, hip[1] - 1.1, hip[2] - 1.1), (2, 2, 2), 0.4)
    toon_metal(j, BRONZE, BRONZE_L)
    rz1 = sx * 52
    c1, knee = upseg(bone, tuple(hip), 2.6, 6.0 * reach, 2.6, (0, 0, rz1), 0.1)
    shell(c1, GOLD, GOLD_L, seed, ring=True)
    kj = bone.cube((knee[0] - 1.0, knee[1] - 1.0, knee[2] - 1.0), (2, 2, 2), 0.35)
    toon_metal(kj, BRONZE, BRONZE_L)
    spike(bone, (knee[0], knee[1] + 0.5, knee[2]), 2.6, (0, 0, sx * 30), 1, BRONZE, IVORY)
    # the tibia: hangs from the knee, leaning outward, down to the ground
    rz2 = sx * 168
    L2 = max(5.0, knee[1] - 1.6)
    c2, foot = upseg(bone, tuple(knee), 2.0, L2, 2.0, (0, 0, rz2), 0.05)
    shell(c2, GOLD, GOLD_L, seed + 1, ring=True)
    for k in range(2):  # small spines down the tibia's front
        pos = knee + dirv((0, 0, rz2)) * (L2 * (0.35 + 0.3 * k))
        spike(bone, (pos[0], pos[1], pos[2] - 0.7), 1.6, (-110, 0, 0), 1, BRONZE, IVORY)
    # the tarsus: a dark pointed claw touching the ground
    t, _ = upseg(bone, tuple(foot - np.array([0, 0.0, 0])), 1.2, 2.0, 1.2, (0, 0, sx * 172), -0.05)
    horn(t, DARK, BRONZE_L, grad=(0.0, 1.0))


# ------------------------------------------------------------------------------------------ the tail
def tail_on(tail):
    """The tail, rising over the back in a long arc: six armoured joints, a venom sac and a curved stinger."""
    P = np.array((0.0, 13.0, 8.0))
    brot = -25.0  # the tail bone's rest rotation
    base_w = np.array((0.0, 12.4, 7.0))
    pt = P + _rot(-brot, 0, 0) @ (base_w - P)  # into the bone's own frame
    angles = (-48, -22, 6, 34, 62, 90)
    lens = (5.0, 5.0, 5.0, 4.5, 4.5, 4.0)
    ws = (4.0, 3.6, 3.3, 3.0, 2.7, 2.5)
    for i, (a, L, w) in enumerate(zip(angles, lens, ws)):
        rot = (a - brot, 0, 0)
        c, nxt = upseg(tail, tuple(pt), w, L, w, rot, 0.15)
        shell(c, GOLD, GOLD_L, 80 + i, ring=True)
        d = dirv(rot)
        out = _rot(*rot) @ np.array([0, 0, 1.0])  # the arc's outer side
        # a bronze keel plate and a spine along the outer side of every joint
        mid = pt + d * (L * 0.5)
        kp, _ = upseg(tail, tuple(pt + out * (w / 2 + 0.1) + d * 0.2), 1.6, L - 0.8, 1, rot, 0.05)
        plate(kp, i)
        spike(tail, tuple(mid + out * (w / 2 + 0.3)), 2.6 - 0.15 * i, (rot[0] - 70, 0, 0), 1, BRONZE, IVORY)
        for sx in (-1, 1):  # flanking side spines on the first joints
            if i < 5:
                spike(tail, tuple(pt + d * (L * 0.25) + np.array([sx * (w / 2 - 0.1), 0, 0])), 1.6, (rot[0], 0, sx * 78), 1, BRONZE_L, IVORY)
        # a bronze collar ring between joints
        ring = tail.cube((pt[0] - (w + 1) / 2, pt[1] - 0.5, pt[2] - (w + 1) / 2), (w + 1, 1, w + 1), 0.0, rot, tuple(pt))
        toon_metal(ring, BRONZE, BRONZE_L)
        pt = nxt
    # the venom sac: a swollen bulb at the arc's end, gold fading into glowing green
    rot = (118 - brot, 0, 0)
    sac, pt2 = upseg(tail, tuple(pt), 4, 4.0, 4, rot, 0.2)
    for f in sac.faces:
        with paint(f) as p:
            pixel_shade(p, GOLD_L, tip=VENOM, grad=(0.2, 1.0) if f is not sac.bottom else (1.0, 1.0), span=1.5, metal=True, base=0.6)
            if f in sides(sac):
                p.rect(0, 0, p.w, 0.5, SEAM)
                p.ellipse(p.w * 0.25, p.h * 0.5, p.w * 0.75, p.h * 0.95, VENOM_L, VENOM)
    with paint(sac.bottom) as p:
        p.fill(VENOM)
    # a curved stinger: three tapering barbs bending down and forward, glowing at the tip
    pt = pt2
    for k, (a, L, w) in enumerate(((130, 3.6, 3.0), (154, 3.4, 2.4), (178, 3.0, 1.6))):
        c, pt = upseg(tail, tuple(pt), w, L, w, (a - brot, 0, 0), 0.0 if k < 2 else -0.05)
        for f in c.faces:
            with paint(f) as p:
                if k == 0:
                    pixel_shade(p, VENOM, tip=GOLD, grad=(0.0, 1.0), span=1.0, base=0.4, edge=0.3)
                elif k == 1:
                    pixel_shade(p, VENOM, tip=VENOM_D, grad=(0.0, 1.0), span=1.0, base=0.3, edge=0.3)
                else:
                    pixel_shade(p, VENOM_L, tip=VENOM, grad=(0.0, 1.0), span=1.0, base=0.2, edge=0.3)
                if f is c.top and k == 2:
                    p.clear().rect(p.w * 0.25, p.h * 0.25, p.w * 0.75, p.h * 0.75, "#ffffff")
    tip = pt
    # a bead of venom on the point
    bead = tail.cube((tip[0] - 0.5, tip[1] - 0.5, tip[2] - 0.5), (1, 1, 1), -0.05)
    venom(bead)


# ------------------------------------------------------------------------------------------ the queen
def build():
    # The assassin's frame exactly (monsters.quadruped, kind "insect"): the same bones, parents, pivots, tail rotation.
    m = Model(KEY, bounds=(3.5, 3, 0.9), res=companions.R)
    m.bone("root", (0, 0, 0))
    body = m.bone("body", (0, 12, 0), parent="root")
    head = m.bone("head", (0, 13, -8), parent="body")
    legs = {}
    for nm, x, z in (("leg0", -4, -7), ("leg1", 1, -7), ("leg2", -4, 4), ("leg3", 1, 4)):
        legs[nm] = m.bone(nm, (x + 1.5, 8, z + 1.5), parent="body")
    tail = m.bone("tail", (0, 13, 8), parent="body", rotation=(-25, 0, 0))
    # the four added legs, set like the template's (children of the body, hip at y 8), between the template pairs
    for nm, x, z in (("leg4", -4, -3.5), ("leg5", 1, -3.5), ("leg6", -4, 0.5), ("leg7", 1, 0.5)):
        legs[nm] = m.bone(nm, (x + 1.5, 8, z + 1.5), parent="body")
    body_on(body, m)
    head_on(head)
    for sx in (-1, 1):
        pincer(head, sx)
    zs = {"leg0": -6.0, "leg1": -6.0, "leg4": -2.6, "leg5": -2.6, "leg6": 1.2, "leg7": 1.2, "leg2": 5.0, "leg3": 5.0}
    for i, (nm, b) in enumerate(legs.items()):
        sx = -1 if nm in ("leg0", "leg2", "leg4", "leg6") else 1
        leg(b, sx, zs[nm], 100 + i * 7, 1.0 if nm in ("leg4", "leg5", "leg6", "leg7") else 0.9)
    tail_on(tail)
    return m
