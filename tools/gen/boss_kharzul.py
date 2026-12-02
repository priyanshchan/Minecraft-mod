"""v11.4 mini-boss: Kharzul, the Ruin Herald - one of the two heralds of a sealed demon god (all art is original).

A hulking two-headed ogre warlord touched by demonic power, built on the ogre's frame (`monsters.brute`) so the
ogre's animations drive it: the same bones, parents and pivots, with two heads on great shoulders (the second a
smaller, snarling head on a child bone of the head), grey-green hide scarred and cracked with ember veins, crude
riveted black iron plate and spiked pauldrons, chains round the arms and hanging from the belt with skull trophies,
a ragged fur mantle, a war-banner topped with a horned skull on its back, iron knuckles, and a huge black iron
cleaver-axe with a chipped edge and a glowing rune. Scaled about 1.6x in game.
"""
from __future__ import annotations

import random

from modelkit import shade, mix
from companions import R, paint, toon, toon_metal, toon_leather, pixel_shade, hollow, sides, Hand, grip
from monsters import Rig, fur, glow_eyes

KEY = "kharzul"

HIDE = "#5f6e58"
HIDE_D = shade(HIDE, 0.62)
IRON = "#2c2a30"
IRON_L = "#4a4650"
RUST = "#6a3a22"
EMBER = "#ff7a2a"
EMBER_L = "#ffd27a"
BONE = "#d8cfb4"
FUR = "#4a3b2e"
CLOTH = "#5a2418"


# ------------------------------------------------------------------------------------------ materials
def _veins(p, rnd, n, dark):
    """Cracks in the hide with ember light seeping through them: short wandering lines, dark edged."""
    W, H = p.img.width, p.img.height
    for _ in range(n):
        x, y = rnd.randrange(W), rnd.randrange(H)
        for k in range(rnd.randint(4, 9)):
            if 0 <= x < W and 0 <= y < H and p.img.getpixel((x, y))[3]:
                p.px(x + 1, y, dark)
                p.px(x, y, EMBER_L if k % 4 == 1 else EMBER)
            x += rnd.choice((-1, 0, 1))
            y += rnd.choice((1, 1, 0, -1))


def hide(c, seed=0, veins=1, scars=1):
    """Grey-green ogre hide: mottled, scarred and cracked, faint ember veins glowing in the cracks."""
    toon(c, HIDE)
    rnd = random.Random(seed * 97 + int(c.origin[0] * 7 + c.origin[1] * 3 + c.origin[2]))
    for f in sides(c):
        with paint(f) as p:
            W, H = p.img.width, p.img.height
            for _ in range(max(1, W * H // 22)):  # mottling
                p.px(rnd.randrange(W), rnd.randrange(H), shade(HIDE, 0.84 if rnd.random() < 0.7 else 1.1))
            for _ in range(scars if W >= 6 and H >= 6 else 0):  # pale old scars, stitched across
                x, y = rnd.randrange(1, W - 4), rnd.randrange(1, H - 4)
                for k in range(4):
                    p.px(x + k, y + k // 2, mix(HIDE, "#d8c8b0", 0.45))
                p.px(x + 1, y - 1, HIDE_D).px(x + 3, y + 2, HIDE_D)
            if W * H >= 40:
                _veins(p, rnd, veins, shade(HIDE, 0.45))
    return c


def iron(c, trim=RUST, rivets=True, rust=True, seed=0):
    """Crude black iron plate: dark ramp, rust-trimmed, a row of rivets top and bottom, rust streaks running down."""
    toon_metal(c, IRON, trim)
    rnd = random.Random(seed * 31 + int(c.origin[0] * 5 + c.origin[1] * 11 + c.origin[2] * 3))
    for f in sides(c):
        with paint(f) as p:
            W, H = p.img.width, p.img.height
            if rivets and W >= 6 and H >= 6:
                for x in range(2, W - 1, 4):
                    for y in (max(1, H // 6) + 1, H - max(1, H // 6) - 2):
                        p.px(x, y, "#9a96a2").px(x + 1, y + 1, "#121014")
            if rust:
                for _ in range(max(1, W // 4)):
                    x, y = rnd.randrange(W), rnd.randrange(H)
                    for k in range(rnd.randint(1, 4)):
                        p.px(x, y + k, RUST if k else shade(RUST, 1.25))
    return c


def bone_(c, color=BONE):
    toon(c, color)
    for f in sides(c):
        with paint(f) as p:
            rnd = random.Random(p.face.x * 3 + p.face.y)
            for _ in range(max(1, p.img.width * p.img.height // 30)):
                p.px(rnd.randrange(p.img.width), rnd.randrange(p.img.height), shade(color, 0.72))
    return c


def skull_face(c, glow=None, color=BONE):
    """A small trophy skull: sockets (lit with embers if `glow`), a nose hole and a row of teeth."""
    bone_(c, color)
    with paint(c.front) as p:
        W, H = p.img.width, p.img.height
        dk = "#1a1214"
        ey = max(1, H // 3)
        for ex in (max(0, W // 2 - 2), min(W - 2, W // 2 + 1) - (0 if W > 6 else 0)):
            p.px(ex, ey, dk).px(ex + (1 if W > 6 else 0), ey, dk).px(ex, ey + 1, glow or dk)
        p.px(W // 2 - (0 if W % 2 else 1), ey + 2, dk)
        for x in range(1, W - 1):
            p.px(x, H - 2, dk if x % 2 else shade(color, 0.85))
    return c


def chain_link(c, i=0):
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, IRON_L, span=1.6, metal=True)
            if f in sides(c) and p.img.width >= 2 and p.img.height >= 3:
                for y in range(1, p.img.height - 1):
                    p.px(p.img.width // 2 - (i + 1) % 2, y, "#121014")
    return c


def chain_band(c):
    """A wrap of chain round a limb: two rows of links on every side."""
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, IRON_L, span=1.2, metal=True)
            W, H = p.img.width, p.img.height
            for x in range(W):
                if x % 3 == 2:
                    for y in range(H):
                        p.px(x, y, "#121014")
                elif x % 3 == 0:
                    p.px(x, 0, "#8a8692")
    hollow(c)
    return c


def ragged(c, depth=3, seed=0):
    """Tears out the bottom of the side faces (fur and cloth hems)."""
    rnd = random.Random(seed)
    for f in sides(c):
        with paint(f) as p:
            W, H = p.img.width, p.img.height
            for x in range(W):
                for k in range(rnd.randint(0, depth)):
                    p.px(x, H - 1 - k, (0, 0, 0, 0))
    return c


def spike(bone, base, length, rot, w=1, color=IRON, tip=RUST):
    """A spike rising from `base` (its foot) along +y, turned by `rot` about its foot."""
    x, y, z = base
    c = bone.cube((x - w / 2, y, z - w / 2), (w, length, w), 0.0, rot, (x, y, z))
    for f in c.faces:
        with paint(f) as p:
            pixel_shade(p, tip, tip=color, grad=(1.0, 0.0), span=1.4, metal=True)
    with paint(c.top) as p:
        p.fill(mix(tip, "#ffffff", 0.2))
    return c


# ------------------------------------------------------------------------------------------ the heads
def heads(rig):
    top, hd = rig.top, rig.head
    # the main head: broad, low, thrust forward, a horned iron half-helm, a crushing underbite and great tusks
    sk = rig.skull
    sk.origin = (-6.0, top - 1.0, -5.5)
    sk.size = (7, 7, 7)
    sk.__init__(sk.origin, sk.size, 0.0, None, None, sk.res)
    sk.bone = "head"
    hide(sk, 3, veins=1, scars=0)
    glow_eyes(sk, EMBER, 3.1, 0.8, 1.6, 1.2)
    with paint(sk.front) as p:
        cx = p.w / 2
        p.rect(cx - 2.8, 2.6, cx + 2.8, 3.0, HIDE_D)  # the shadow under the brow
        p.rect(cx - 0.6, 3.9, cx + 0.6, 5.0, shade(HIDE, 0.78)).px(int((cx - 0.5) * R), int(4.6 * R), "#1a1214").px(int((cx + 0.2) * R), int(4.6 * R), "#1a1214")
        p.rect(1.0, 5.6, p.w - 1.0, 6.2, "#1a0c0a")  # the lips' line over the underbite
        p.rect(2.0, 5.7, p.w - 2.0, 6.0, shade(EMBER, 0.55))  # ember breath behind the teeth
        p.line([(cx + 1.0, 1.4), (cx + 2.6, 3.0), (cx + 2.2, 4.4)], mix(HIDE, "#d8c8b0", 0.5))  # a scar through an eye
    brow = hd.cube((-6.0, top + 2.6, -6.0), (7, 1, 2), 0.25)
    hide(brow, 4, veins=0, scars=0)
    with paint(brow.front) as p:
        p.rect(0, p.h - 0.5, p.w, p.h, HIDE_D)
    nose = hd.cube((-3.0, top + 0.6, -6.3), (1, 2, 1), 0.1)
    toon(nose, shade(HIDE, 0.92))
    jaw = hd.cube((-5.5, top - 1.6, -6.6), (6, 2, 4), 0.1)
    hide(jaw, 5, veins=0, scars=0)
    with paint(jaw.front) as p:
        for x in range(1, int(p.w)):
            p.rect(x - 0.25, 0, x + 0.25, 0.6, BONE)
        p.rect(0, p.h - 0.5, p.w, p.h, HIDE_D)
    for sx, x in ((-1, -5.1), (1, -0.9)):  # the tusks, jutting up past the cheeks
        t = hd.cube((x - 0.5, top - 0.2, -6.4), (1, 3, 1), 0.1, (-12, 0, sx * -14), (x, top - 0.2, -5.9))
        for f in t.faces:
            with paint(f) as p:
                pixel_shade(p, shade(BONE, 0.8), tip=BONE, grad=(0.0, 1.0), span=1.4)
        with paint(t.top) as p:
            p.fill("#f4efe0")
    for sx, x in ((-1, -6.0), (1, 1.0)):  # torn pointed ears
        ear = hd.cube((x - 0.5 + sx * 0.5, top + 1.5, -2.5), (1, 2, 3), 0.0, (0, sx * -25, sx * -20), (x, top + 2.5, -2))
        hide(ear, 6, veins=0, scars=0)
    helm = hd.cube((-6.0, top + 3.6, -5.5), (7, 3, 7), 0.4)
    iron(helm, RUST, seed=1)
    with paint(helm.front) as p:
        cx = p.w / 2
        p.rect(cx - 0.5, 0.5, cx + 0.5, p.h, IRON_L)  # a nasal ridge
        p.px(int(cx * R), int((p.h - 0.6) * R), EMBER)
    nasal = hd.cube((-3.0, top + 2.4, -6.2), (1, 2, 1), 0.05)
    iron(nasal, None, rivets=False, rust=False)
    for sx, x in ((-1, -6.0), (1, 1.0)):  # demon horns breaking through the helm, black running to ember
        for k, (l, rot) in enumerate(((3, (-10, 0, sx * -55)), (3, (-20, 0, sx * -20)), (2, (-35, 0, sx * 15)))):
            pass
        h1 = hd.cube((x - 1.0, top + 5.0, -3.5), (2, 3, 2), 0.0, (-10, 0, sx * -50), (x, top + 5.0, -2.5))
        h2 = hd.cube((x - 0.5 + sx * 2.2, top + 6.6, -3.0), (1, 3, 1), 0.0, (-20, 0, sx * -10), (x + sx * 2.2, top + 6.6, -2.5))
        for c, g in ((h1, (0.0, 0.5)), (h2, (0.5, 1.0))):
            for f in c.faces:
                with paint(f) as p:
                    pixel_shade(p, "#1a1418", tip=EMBER, grad=g, span=1.6)
    # the second head: smaller and set on the left shoulder on a bone of its own, snarling, jaw hung open
    h2b = rig.m.bone("head2", (3.5, top - 0.5, -1.5), parent="head", rotation=(0, -18, -12))
    s2 = h2b.cube((1.0, top - 0.5, -4.5), (5, 5, 5))
    hide(s2, 7, veins=1, scars=0)
    glow_eyes(s2, EMBER, 1.5, 0.7, 1.2, 0.8)
    with paint(s2.front) as p:
        cx = p.w / 2
        p.poly([(cx - 2.2, 1.1), (cx - 0.4, 1.5), (cx - 0.4, 1.9), (cx - 2.2, 1.6)], HIDE_D)  # a furious brow
        p.poly([(cx + 2.2, 1.1), (cx + 0.4, 1.5), (cx + 0.4, 1.9), (cx + 2.2, 1.6)], HIDE_D)
        p.rect(0.6, 3.2, p.w - 0.6, p.h, "#1a0808")  # the open maw
        p.rect(1.2, 3.8, p.w - 1.2, p.h - 0.3, shade(EMBER, 0.7))
        p.rect(1.8, 4.1, p.w - 1.8, p.h - 0.5, EMBER_L)
        for x in range(1, 5):  # upper fangs
            p.poly([(x - 0.3, 3.2), (x + 0.3, 3.2), (x, 4.0)], BONE)
        p.line([(0.6, 0.6), (1.8, 2.6)], mix(HIDE, "#d8c8b0", 0.5))
    lj = h2b.cube((1.5, top - 2.0, -5.0), (4, 1, 3), 0.1, (22, 0, 0), (3.5, top - 1.0, -2.0))
    hide(lj, 8, veins=0, scars=0)
    with paint(lj.top) as p:
        p.fill("#3a1008").rect(0.5, 0.3, p.w - 0.5, p.h - 0.4, shade(EMBER, 0.6))
        for x in range(0, 4):
            p.rect(x + 0.3, 0, x + 0.7, 0.5, BONE)
    for sx, x in ((-1, 1.7), (1, 5.3)):  # its tusks
        t = h2b.cube((x - 0.5, top - 1.6, -5.4), (1, 2, 1), 0.0, (-30, 0, sx * -12), (x, top - 1.6, -4.9))
        for f in t.faces:
            with paint(f) as p:
                pixel_shade(p, shade(BONE, 0.8), tip=BONE, grad=(0.0, 1.0), span=1.4)
    ridge = h2b.cube((2.5, top + 4.3, -4.0), (2, 1, 5), 0.1)  # a crest of iron studs driven into its skull
    iron(ridge, None, rivets=False)
    for k in range(3):
        spike(h2b, (3.5, top + 5.2, -3.3 + k * 1.7), 2, (-15 + k * 15, 0, 0), 1, IRON, EMBER)
    ring = h2b.cube((5.8, top + 1.5, -2.5), (1, 2, 1), 0.0)  # an iron ring through its ear
    toon_metal(ring, IRON_L)
    ear2 = h2b.cube((5.8, top + 2.0, -3.0), (1, 2, 2), 0.0, (0, 20, 25), (6.0, top + 2.5, -2.0))
    hide(ear2, 9, veins=0, scars=0)


# ------------------------------------------------------------------------------------------ armour and trophies
def torso_gear(rig):
    body, top, lt = rig.body, rig.top, rig.leg_top
    hide(rig.torso, 1, veins=3, scars=2)
    hump = body.cube((-6, top - 5, -1), (12, 5, 6), 0.2)
    hide(hump, 2, veins=2, scars=1)
    # the breastplate: two crude black plates riveted over the chest, a demon's mark scratched into them
    bp = body.cube((-6, top - 8, -3.5), (12, 8, 7), 0.45)
    iron(bp, RUST, seed=2)
    hollow(bp)
    with paint(bp.front) as p:
        cx = p.w / 2
        p.rect(cx - 0.25, 0, cx + 0.25, p.h, "#121014")  # the seam between the plates
        for y in (2.5, 5.0):
            for x in (1.0, cx - 1.0, cx + 1.0, p.w - 1.0):
                p.rivet(x, y, "#9a96a2")
        # the herald's mark: a horned ring, glowing faintly
        p.ellipse(cx - 1.6, 2.0, cx + 1.6, 5.2, None, shade(EMBER, 0.8))
        p.line([(cx - 1.6, 2.2), (cx - 2.4, 0.8)], shade(EMBER, 0.8)).line([(cx + 1.6, 2.2), (cx + 2.4, 0.8)], shade(EMBER, 0.8))
        p.px(int(cx * R), int(3.6 * R), EMBER_L).px(int(cx * R) - 1, int(3.6 * R), EMBER)
    for sx in (-1, 1):  # straps from the plate down the flanks
        st = body.cube((sx * 4.0 - 0.5, lt + 2, -3.5), (1, 5, 7), 0.5)
        toon_leather(st, shade(RUST, 0.8))
        hollow(st)
    # a spiked iron gorget round the neck, under the heads
    gor = body.cube((-5, top - 1, -3), (10, 2, 6), 0.5)
    iron(gor, RUST, seed=3)
    for k, x in enumerate((-4.5, -1.5, 1.5, 4.5)):
        spike(body, (x, top + 1.2, 2.6), 2, (25, 0, (x / 4.5) * -15), 1)
    # the belt: thick rust leather with iron plates, a great horned skull buckle
    belt = body.cube((-6, lt, -3.5), (12, 2, 7), 0.7)
    toon_leather(belt, RUST)
    hollow(belt)
    with paint(belt.front) as p:
        for x in (0.8, 2.6, p.w - 3.4, p.w - 1.6):
            p.rect(x, 0.2, x + 1.0, p.h - 0.2, IRON).px(int((x + 0.5) * R), int(0.6 * R), "#9a96a2")
    buckle = body.cube((-1.5, lt - 0.5, -4.6), (3, 3, 1), 0.1)
    skull_face(buckle, EMBER)
    for sx in (-1, 1):
        spike(body, (sx * 1.4, lt + 2.2, -4.1), 2, (-20, 0, sx * -45), 1, BONE_D_, "#f4efe0")
    # tassets: iron plates hinged at the belt, a ragged war-cloth between them
    for sx in (-1, 1):
        ts = body.cube((sx * 3.3 - 2.0, lt - 6, -4.4), (4, 6, 1), 0.0, (-8, 0, sx * 6), (sx * 3.3, lt, -3.9))
        iron(ts, RUST, seed=4 + sx)
        sd = body.cube((sx * 6.6 - 0.5, lt - 5, -2.5), (1, 5, 5), 0.0, (0, 0, sx * 12), (sx * 6.6, lt, 0))
        iron(sd, RUST, seed=6 + sx)
    cloth = body.cube((-1.5, lt - 8, -4.2), (3, 8, 1), 0.0, (-5, 0, 0), (0, lt, -3.7))
    toon(cloth, CLOTH)
    with paint(cloth.front) as p:
        p.rect(0.5, 1.5, p.w - 0.5, 2.0, BONE).rect(1.2, 2.5, 1.8, 5.0, shade(EMBER, 0.75))
    ragged(cloth, 3, 1)
    rear = body.cube((-5, lt - 7, 3.2), (10, 7, 1), 0.0, (8, 0, 0), (0, lt, 3.7))
    fur(rear, FUR, shade(FUR, 0.7))
    ragged(rear, 4, 2)
    # chains hanging from the belt, a trophy skull at the end of each
    for sx, n in ((-1, 3), (1, 2)):
        x0 = sx * 5.2
        y = lt
        for k in range(n):
            l = body.cube((x0 - 0.5, y - 2, -4.3), (1, 2, 1), 0.0, (0, 0, (k % 2) * 8 - 4), (x0, y, -3.8))
            chain_link(l, k)
            y -= 1.7
        sk = body.cube((x0 - 1.5, y - 3, -5.0), (3, 3, 3), 0.0, (0, sx * 15, sx * 6), (x0, y, -3.5))
        skull_face(sk, EMBER if sx < 0 else None)
    for sx in (-1, 1):  # two more skulls lashed at the hips
        sk = body.cube((sx * 7.2 - 1, lt - 2.0, -1.0), (2, 2, 2), 0.0, (0, sx * -70, 0), (sx * 7.2, lt - 1, 0))
        skull_face(sk)
    # the ragged fur mantle over the hump and shoulders, falling down the back
    mantle = body.cube((-7, top - 3, -1.5), (14, 4, 7), 0.3)
    fur(mantle, FUR, shade(FUR, 0.75))
    drape = body.cube((-6.5, lt - 1, 5.2), (13, 12, 1), 0.0, (6, 0, 0), (0, top - 2, 5.2))
    fur(drape, FUR, shade(FUR, 0.6))
    ragged(drape, 5, 3)
    clasp = body.cube((-7.4, top - 2.5, -2.2), (2, 2, 1), 0.1)
    bone_(clasp)
    clasp2 = body.cube((5.4, top - 2.5, -2.2), (2, 2, 1), 0.1)
    skull_face(clasp2)


BONE_D_ = shade(BONE, 0.7)


def arms_gear(rig):
    for i, limb in enumerate(rig.arm_l):
        sx = -1 if i == 0 else 1
        hide(rig.arms_c[i], 10 + i, veins=2, scars=1)
        b = limb.bone
        # spiked pauldrons: a great plate, a lame under it, three spikes on top and one off the shoulder
        px0 = limb.x0 - 1.5 + (0 if sx < 0 else 1.0)
        pd = b.cube((px0, limb.y1 - 5, limb.z0 - 1.5), (int(limb.w + 2.5), 5, int(limb.d + 3)), 0.2)
        iron(pd, RUST, seed=20 + i)
        with paint(pd.top) as p:
            p.rect(0.5, p.h / 2 - 0.25, p.w - 0.5, p.h / 2 + 0.25, RUST)
        lame = b.cube((limb.x0 - 1.0, limb.y1 - 7, limb.z0 - 1.0), (int(limb.w + 2), 2, int(limb.d + 2)), 0.2)
        iron(lame, RUST, seed=22 + i)
        hollow(lame)
        cx = limb.x0 + limb.w / 2 + sx * 1.0
        for k, z in enumerate((-2.0, 0.0, 2.0)):
            spike(b, (cx, limb.y1 + 0.2, z), 4 if k == 1 else 3, (z * 8, 0, sx * -25), 1)
        spike(b, (limb.x0 + (limb.w + 1.0 if sx > 0 else -1.0), limb.y1 - 2.5, 0), 3, (0, 0, sx * -80), 1)
        # chains wrapped round the upper and lower arm
        for y, rz in ((limb.y1 - 10, sx * 8), (limb.y1 - 12, -sx * 8)):
            cb = b.cube((limb.x0, y, limb.z0), (int(limb.w), 1, int(limb.d)), 0.55, (0, 0, rz), (limb.x0 + limb.w / 2, y + 0.5, 0))
            chain_band(cb)
        # an iron bracer, the fist and its iron knuckles
        br = b.cube((limb.x0, limb.y0 + 1, limb.z0), (int(limb.w), 4, int(limb.d)), 0.45)
        iron(br, RUST, seed=24 + i)
        hollow(br)
        fist = b.cube((limb.x0, limb.y0 - 1.5, limb.z0), (int(limb.w), 3, int(limb.d)), 0.7)
        hide(fist, 12 + i, veins=0, scars=0)
        with paint(fist.front) as p:
            for k in range(1, 4):
                p.rect(k * p.w / 4 - 0.1, 0, k * p.w / 4 + 0.1, p.h * 0.6, HIDE_D)
        kn = b.cube((limb.x0, limb.y0 - 0.6, limb.z0 - 1.4), (int(limb.w), 2, 1), 0.15)
        iron(kn, None, rivets=False, rust=False)
        for k in range(3):
            x = limb.x0 + 1.0 + k * 1.5
            st = b.cube((x - 0.5, limb.y0 - 0.1, limb.z0 - 2.3), (1, 1, 1), 0.0)
            toon_metal(st, IRON_L)
            with paint(st.front) as p:
                p.fill(mix(EMBER, IRON_L, 0.6))
        # a length of chain hanging loose from the left wrist, a skull on its end
        if sx > 0:
            y = limb.y0 + 1
            for k in range(3):
                l = b.cube((limb.x0 + limb.w + 0.2, y - 2, -0.5), (1, 2, 1), 0.0, (0, 0, 6 - k * 6), (limb.x0 + limb.w + 0.7, y, 0))
                chain_link(l, k)
                y -= 1.7
            sk = b.cube((limb.x0 + limb.w - 0.8, y - 2.5, -1.25), (3, 3, 3), -0.2, (0, 70, 0), (limb.x0 + limb.w + 0.7, y, 0))
            skull_face(sk, EMBER)


def legs_gear(rig):
    for i, limb in enumerate(rig.leg_l):
        sx = -1 if i == 0 else 1
        hide(rig.legs_c[i], 30 + i, veins=1, scars=1)
        b = limb.bone
        gv = b.cube((limb.x0, 3, limb.z0), (int(limb.w), 6, int(limb.d)), 0.4)
        iron(gv, RUST, seed=30 + i)
        hollow(gv)
        knee = b.cube((limb.x0 + 1, 8, limb.z0 - 1.2), (3, 3, 1), 0.2)
        iron(knee, RUST, rivets=False, seed=32 + i)
        spike(b, (limb.x0 + 2.5, 9.5, limb.z0 - 1.6), 2, (-80, 0, 0), 1)
        boot = b.cube((limb.x0, 0, limb.z0), (int(limb.w), 3, int(limb.d)), 0.6)
        iron(boot, RUST, rivets=False, seed=34 + i)
        toe = b.cube((limb.x0, 0, limb.z0 - 1.8), (int(limb.w), 2, 2), 0.3)
        iron(toe, None, rivets=False, seed=36 + i)
        wrap = b.cube((limb.x0, 9, limb.z0), (int(limb.w), 2, int(limb.d)), 0.55)
        fur(wrap, FUR, shade(FUR, 0.7))
        hollow(wrap)


# ------------------------------------------------------------------------------------------ the banner and the cleaver
def banner(rig):
    bx, bz = -2.5, 6.6
    b = rig.m.bone("banner", (bx, rig.leg_top + 5, bz), parent="body")
    for y in (rig.leg_top + 3, rig.top - 4):  # iron brackets strapping the pole to his back
        br = b.cube((bx - 1.5, y, 5.0), (3, 1, 3), 0.1)
        iron(br, None, rivets=False, rust=False)
    pole = b.cube((bx - 1, rig.leg_top + 2, bz), (2, 33, 2))
    for f in pole.faces:
        with paint(f) as p:
            pixel_shade(p, "#3a2a1e", span=1.6)
            for y in range(0, p.img.height, 7):
                p.rect(0, y / R, p.w, y / R + 0.5, IRON_L)
    ytop = rig.leg_top + 35
    bar = b.cube((bx - 5.5, ytop - 2, bz), (11, 1, 2), 0.1)
    iron(bar, None, rivets=False, rust=False)
    cl = b.cube((bx - 4.5, ytop - 15, bz + 1.8), (9, 13, 1))
    for f in cl.faces:
        with paint(f) as p:
            pixel_shade(p, CLOTH, span=1.8, edge=0.6)
            if f in (cl.front, cl.back):
                cx = p.w / 2
                p.rect(0, 0, p.w, 0.6, BONE).rect(0.4, 0, 0.9, p.h, shade(CLOTH, 0.7)).rect(p.w - 0.9, 0, p.w - 0.4, p.h, shade(CLOTH, 0.7))
                # the sigil of the sealed god: a horned eye split by a sword of fire
                p.ellipse(cx - 2.6, 3.0, cx + 2.6, 7.4, "#1a0c0a")
                p.ellipse(cx - 1.8, 3.8, cx + 1.8, 6.6, shade(EMBER, 0.75))
                p.ellipse(cx - 0.8, 4.4, cx + 0.8, 6.0, "#1a0c0a")
                p.rect(cx - 0.25, 1.6, cx + 0.25, 10.6, EMBER_L)
                p.line([(cx - 2.4, 3.4), (cx - 3.4, 1.4)], EMBER).line([(cx + 2.4, 3.4), (cx + 3.4, 1.4)], EMBER)
                for k in range(3):
                    p.px(int((cx - 2 + k * 2) * R), int(9.2 * R), BONE)
    ragged(cl, 5, 11)
    for f in (cl.front, cl.back):  # torn holes through the cloth
        with paint(f) as p:
            p.clear(1.0, 10.0, 1.5, 10.5).clear(p.w - 2.0, 8.0, p.w - 1.5, 8.5)
    # the totem: a great horned skull on the pole's top, smaller skulls hung from the crossbar's ends
    tk = b.cube((bx - 1.5, ytop - 1, bz - 0.5), (3, 3, 3), 0.2)
    skull_face(tk, EMBER)
    for sx in (-1, 1):
        spike(b, (bx + sx * 1.4, ytop + 1.4, bz + 1.0), 3, (10, 0, sx * -55), 1, "#1a1418", EMBER)
        x = bx + sx * 5.0
        l = b.cube((x - 0.5, ytop - 4, bz + 0.5), (1, 2, 1))
        chain_link(l)
        sk = b.cube((x - 1, ytop - 6, bz), (2, 2, 2))
        skull_face(sk)
    spike(b, (bx, ytop + 2.2, bz + 1.0), 3, (0, 0, 0), 1, "#1a1418", EMBER)


def cleaver(rig):
    """A huge cleaver-axe of black iron: a long haft, a broad chipped slab of a blade, a rune of embers in it."""
    h = Hand(rig, rig.weapon, rig.hx - 0.5)
    x = h.x
    grip(h.cube((x - 0.5, 12, -6), (2, 2, 5)), "#1a1214", RUST)
    pm = h.cube((x - 0.5, 12, -1), (2, 2, 1), inflate=0.3)
    iron(pm, None, rivets=False, rust=False)
    sp = h.cube((x, 12.5, 0), (1, 1, 2), rotation=(0, 0, 0))
    toon_metal(sp, IRON_L)
    haft = h.cube((x - 0.5, 12, -27), (2, 2, 21))
    for f in haft.faces:
        with paint(f) as p:
            pixel_shade(p, IRON, span=1.6, metal=True)
            for xx in range(0, p.img.width, 6):  # rough-forged bands
                p.rect(xx / R, 0, xx / R + 0.5, p.h, shade(RUST, 0.9))
    for z in (-7.5, -12.0):
        rg = h.cube((x - 0.5, 12, z), (2, 2, 1), inflate=0.35)
        iron(rg, RUST, rivets=False, rust=False)
    # the blade: a great slab hung under the haft, its spine riveted on, its edge notched from a hundred battles
    bl = h.cube((x, 3, -26), (1, 9, 13))
    for f in bl.faces:
        with paint(f) as p:
            pixel_shade(p, IRON, span=2.2, metal=True)
    rnd = random.Random(5)
    for f in (bl.right, bl.left):
        with paint(f) as p:
            W, H = p.img.width, p.img.height
            p.rect(0, p.h - 1.4, p.w, p.h, "#7a7682").rect(0, p.h - 1.5, p.w, p.h - 1.2, "#121014")  # the honed edge
            p.rect(0, p.h - 0.5, p.w, p.h, "#b8b4c0")
            for _ in range(6):  # rust blooms
                xx, yy = rnd.randrange(W), rnd.randrange(H - 4)
                p.px(xx, yy, RUST).px(xx, yy + 1, shade(RUST, 0.8))
            # the rune, burned into the iron: a dark etched ring, the glyph glowing ember inside it
            cx, cy = p.w / 2, p.h / 2 - 0.8
            p.ellipse(cx - 2.6, cy - 2.6, cx + 2.6, cy + 2.6, "#121014")
            p.ellipse(cx - 2.1, cy - 2.1, cx + 2.1, cy + 2.1, shade(EMBER, 0.35))
            glyph = ["..X..", "X.X.X", ".XXX.", "..X..", ".X.X.", "X...X"]
            for j, row in enumerate(glyph):
                for i, ch in enumerate(row):
                    if ch == "X":
                        gx, gy = int((cx - 1.25) * R) + i, int((cy - 1.5) * R) + j
                        p.px(gx, gy, EMBER_L if (i + j) % 3 == 0 else EMBER)
            # the chips knocked out of the edge
            for cz in (2.0, 5.5, 9.5, 11.5):
                d = rnd.randint(2, 3)
                c0 = int(cz * R)
                for k in range(d):
                    for xx in range(c0 - (d - k), c0 + (d - k)):
                        p.px(xx, H - 1 - k, (0, 0, 0, 0))
    with paint(bl.bottom) as p:
        for cz in (2.0, 5.5, 9.5, 11.5):
            p.clear(0, cz - 1.0, p.w, cz + 1.0)
    spine = h.cube((x - 0.5, 11, -26), (2, 1, 13), inflate=0.1)
    iron(spine, None, rivets=False, rust=False)
    with paint(spine.right) as p:
        for k in range(1, 13, 2):
            p.rivet(k, 0.4, "#9a96a2")
    with paint(spine.left) as p:
        for k in range(1, 13, 2):
            p.rivet(k, 0.4, "#9a96a2")
    heel = h.cube((x, 3, -13.5), (1, 8, 1), inflate=0.15)  # the blade's heel bound to the haft
    iron(heel, RUST, rivets=False, rust=False)
    # a hooked back-spike over the haft and a spike off the head
    hk = h.cube((x, 14, -24), (1, 3, 2), rotation=(-25, 0, 0), pivot=(x + 0.5, 14, -23))
    toon_metal(hk, IRON)
    tip = h.cube((x, 12.5, -29), (1, 1, 2))
    toon_metal(tip, IRON_L)
    with paint(tip.front) as p:
        p.fill(mix(EMBER, IRON_L, 0.5))


# ------------------------------------------------------------------------------------------ the herald
def build():
    # The ogre's frame exactly (monsters.brute): the same proportions, bones, parents and pivots.
    rig = Rig(KEY, head=(6, 6, 6), torso=(12, 13, 7), arm=(5, 17, 5), leg=(5, 13, 5), gap=1, arm_drop=2.5,
              head_fwd=1.5, head_lift=-0.5, bounds=(5.0, 4.0, 1.6))
    heads(rig)
    torso_gear(rig)
    arms_gear(rig)
    legs_gear(rig)
    banner(rig)
    cleaver(rig)
    return rig.m
