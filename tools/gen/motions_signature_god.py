"""v11.5: signature motions of the god-tier weapons (motions.py) - each weapon's art, shown as the art plays out
in arms.js, and a signature awakening for a few. MOVES is keyed by weapon key and lists only the phases a weapon
overrides; everything else comes from its kind's moveset.
"""
from motions import Motion

MOTIONS = []


def motion(*a, **k):
    m = Motion(*a, **k)
    MOTIONS.append(m)
    return m


# ------------------------------------------------------------------------------------------------- arts
# Thanatos Scythe - Harvest of Souls: the scythe swung far back over the right shoulder, then one wide reaping
# sweep that turns the whole body round through everything about it, the blade trailing low
(motion("sig_thanatos_harvest", 1.2, impact=0.52, fp=0.45, note="Harvest of Souls: a wide reaping spin")
 .key(0.22, root_pos=(0, -1.2, 0), root=(0, 50, 0), rightArm=(-110, 70, 30), rightItem=(40, 0, -30),
      leftArm=(-70, 40, 0), body=(6, 30, 0), head=(0, -20, 0), rightLeg=(-10, 0, 0), leftLeg=(14, 0, 0))
 .hold(0.30, 0.34, root_pos=(0, -1.6, 0), root=(0, 58, 0), rightArm=(-116, 74, 32), rightItem=(36, 0, -30),
       leftArm=(-74, 44, 0), body=(8, 34, 0), head=(0, -22, 0), rightLeg=(-12, 0, 0), leftLeg=(16, 0, 0))
 .key(0.52, root_pos=(0, -2.4, -1), root=(0, -70, 0), rightArm=(-80, -30, 10), rightItem=(100, 0, 20),
      leftArm=(-70, 20, 0), body=(14, -30, 0), head=(0, 18, 0), rightLeg=(-22, 0, 0), leftLeg=(18, 0, 0))
 .key(0.68, root_pos=(0, -2.2, -1), root=(0, -150, 0), rightArm=(-70, -60, 0), rightItem=(104, 0, 30),
      leftArm=(-60, 10, 0), body=(16, -40, 0), head=(0, 22, 0), rightLeg=(-20, 0, 0), leftLeg=(18, 0, 0))
 .key(0.84, root_pos=(0, -1.6, -1), root=(0, -160, 0), rightArm=(-60, -64, 0), rightItem=(100, 0, 30),
      leftArm=(-50, 10, 0), body=(12, -40, 0), head=(0, 22, 0), rightLeg=(-14, 0, 0), leftLeg=(12, 0, 0)))

# Dragon Emperor Gauntlets - Dragon Emperor's Roar: both fists drawn back to the hips, then driven forward
# together while the head is thrown back in the roar, held shaking as the dragonfire pours out ahead
(motion("sig_dragon_roar", 1.3, impact=0.36, fp=0.45, note="Dragon Emperor's Roar: both fists driven forward, a roar")
 .key(0.18, root_pos=(0, -1.8, 1), rightArm=(30, 10, 12), leftArm=(30, -10, -12), body=(18, 0, 0),
      head=(16, 0, 0), rightLeg=(-16, 0, 0), leftLeg=(14, 0, 0))
 .hold(0.24, 0.28, root_pos=(0, -2.2, 1.2), rightArm=(36, 12, 14), leftArm=(36, -12, -14), body=(22, 0, 0),
       head=(20, 0, 0), rightLeg=(-18, 0, 0), leftLeg=(16, 0, 0))
 .key(0.36, root_pos=(0, -1.2, -2.5), rightArm=(-86, -8, 0), leftArm=(-86, 8, 0), body=(-4, 0, 0),
      head=(-40, 0, 0), rightLeg=(-24, 0, 0), leftLeg=(20, 0, 0))
 .key(0.55, root_pos=(0, -1.2, -2), rightArm=(-82, -10, 2), leftArm=(-84, 10, -2), body=(-8, 0, 0),
      head=(-46, 3, 0), rightLeg=(-24, 0, 0), leftLeg=(20, 0, 0))
 .key(0.75, root_pos=(0, -1.2, -2), rightArm=(-86, -6, 0), leftArm=(-80, 6, 0), body=(-8, 0, 0),
      head=(-44, -3, 0), rightLeg=(-24, 0, 0), leftLeg=(20, 0, 0))
 .key(0.95, root_pos=(0, -1, -1.6), rightArm=(-82, -8, 0), leftArm=(-82, 8, 0), body=(-6, 0, 0),
      head=(-38, 0, 0), rightLeg=(-20, 0, 0), leftLeg=(16, 0, 0)))

# Tsukuyomi Blade - Void Moon: drawn from the left hip and swept up over the head and down to the right in one
# long arc - a crescent traced in the air - the body leaning after it as the moonlight flies ahead
(motion("sig_tsukuyomi_void_moon", 1.0, impact=0.5, fp=0.4, note="Void Moon: a crescent draw-cut over the head")
 .key(0.16, root_pos=(0, -1.8, 0), rightArm=(-26, -66, -10), rightItem=(76, 0, 30), leftArm=(-30, -30, -8),
      body=(10, -30, 0), head=(0, 20, 0), rightLeg=(-20, 0, 0), leftLeg=(18, 0, 0))
 .key(0.24, root_pos=(0, -1.9, 0), rightArm=(-28, -68, -10), rightItem=(76, 0, 30), leftArm=(-32, -30, -8),
      body=(11, -32, 0), head=(0, 22, 0), rightLeg=(-21, 0, 0), leftLeg=(19, 0, 0))
 .key(0.32, root_pos=(0, -1, 0), rightArm=(-140, -30, 0), rightItem=(10, 0, 20), leftArm=(-10, 0, -20),
      body=(-4, -10, 0), head=(-14, 8, 0))
 .key(0.38, root_pos=(0, -0.4, -1), rightArm=(-176, 10, 10), rightItem=(-10, 0, 0), leftArm=(0, 0, -30),
      body=(-8, 6, 0), head=(-20, 0, 0))
 .key(0.44, root_pos=(0, -1.2, -2), rightArm=(-132, 40, 22), rightItem=(50, 0, -14), leftArm=(10, 0, -34),
      body=(2, 20, 0), head=(-6, -8, 0), rightLeg=(-20, 0, 0), leftLeg=(16, 0, 0))
 .key(0.52, root_pos=(0, -2, -3), rightArm=(-70, 30, 14), rightItem=(100, 0, -10), leftArm=(16, 0, -30),
      body=(14, 20, 0), head=(4, -10, 0), rightLeg=(-26, 0, 0), leftLeg=(22, 0, 0))
 .hold(0.60, 0.74, root_pos=(0, -2.1, -3), rightArm=(-54, 34, 16), rightItem=(104, 0, -10), leftArm=(16, 0, -28),
       body=(15, 22, 0), head=(4, -12, 0), rightLeg=(-26, 0, 0), leftLeg=(22, 0, 0)))

# Echidna Lash - Brood of Echidna: the whip whirled in circles over the head, then lashed out and swept across
# the front in a fan as the nine serpents split from it
(motion("sig_echidna_brood", 1.4, impact=0.9, fp=0.4, note="Brood of Echidna: whirled overhead, then a lashing fan")
 .key(0.14, rightArm=(-160, 30, 20), rightItem=(-20, 0, -30), leftArm=(-10, 0, -16), body=(-4, 10, 0),
      head=(-12, 0, 0))
 .key(0.26, rightArm=(-168, -20, 0), rightItem=(-30, 0, 30), leftArm=(-10, 0, -16), body=(-4, -10, 0),
      head=(-12, 0, 0))
 .key(0.38, rightArm=(-150, -30, -10), rightItem=(-20, 0, 30), leftArm=(-10, 0, -16), body=(-4, 0, 0),
      head=(-12, 0, 0))
 .key(0.50, rightArm=(-160, 30, 20), rightItem=(-30, 0, -30), leftArm=(-10, 0, -16), body=(-4, 10, 0),
      head=(-12, 0, 0))
 .key(0.62, rightArm=(-168, -20, 0), rightItem=(-20, 0, 30), leftArm=(-10, 0, -16), body=(-4, -10, 0),
      head=(-12, 0, 0))
 .key(0.74, rightArm=(-170, 50, 30), rightItem=(-50, 0, -20), leftArm=(-20, 0, -20), body=(-6, 24, 0),
      head=(-10, -10, 0))
 .key(0.84, root_pos=(0, -0.8, -2), rightArm=(-96, 56, 14), rightItem=(70, 0, -10), leftArm=(10, 0, -24),
      body=(8, 26, 0), head=(0, -12, 0), rightLeg=(-16, 0, 0), leftLeg=(14, 0, 0))
 .key(0.94, root_pos=(0, -1, -2), rightArm=(-90, 0, 4), rightItem=(80, 0, 0), leftArm=(14, 0, -24),
      body=(8, 0, 0), head=(0, 0, 0), rightLeg=(-16, 0, 0), leftLeg=(14, 0, 0))
 .key(1.06, root_pos=(0, -1, -2), rightArm=(-84, -60, -4), rightItem=(80, 0, 20), leftArm=(14, 0, -24),
      body=(8, -30, 0), head=(0, 14, 0), rightLeg=(-16, 0, 0), leftLeg=(14, 0, 0))
 .key(1.16, root_pos=(0, -0.8, -1.6), rightArm=(-78, -64, -4), rightItem=(70, 0, 20), leftArm=(12, 0, -22),
      body=(6, -32, 0), head=(0, 14, 0)))

# Seraphim Judgement - Judgement of the Seraphim: the mace lifted in both hands straight up to the sky, the face
# raised with it, held as the heavens answer - then brought down with the whole body into the ground
(motion("sig_seraphim_judgement", 1.5, impact=0.98, fp=0.35, note="Judgement of the Seraphim: raised to the sky, brought down")
 .key(0.28, rightArm=(-156, 0, 8), rightItem=(86, 0, 0), leftArm=(-156, 20, -2), body=(-4, 0, 0),
      head=(-34, 0, 0), rightLeg=(-6, 0, 0), leftLeg=(6, 0, 0))
 .hold(0.40, 0.70, rightArm=(-160, 0, 6), rightItem=(96, 0, 0), leftArm=(-160, 18, 0), body=(-6, 0, 0),
       head=(-40, 0, 0), rightLeg=(-6, 0, 0), leftLeg=(6, 0, 0))
 .key(0.82, root_pos=(0, 0.6, 0), rightArm=(-176, 0, 4), rightItem=(60, 0, 0), leftArm=(-176, 18, 0),
      body=(-12, 0, 0), head=(-30, 0, 0))
 .key(0.98, root_pos=(0, -3, -2), rightArm=(-50, -10, 0), rightItem=(90, 0, 0), leftArm=(-50, 30, 0),
      body=(34, 0, 0), head=(10, 0, 0), rightLeg=(-30, 0, 0), leftLeg=(24, 0, 0))
 .hold(1.06, 1.18, root_pos=(0, -3.2, -2), rightArm=(-40, -10, 0), rightItem=(92, 0, 0), leftArm=(-40, 30, 0),
       body=(36, 0, 0), head=(12, 0, 0), rightLeg=(-30, 0, 0), leftLeg=(24, 0, 0)))

# Polaris Staff - Seven Stars Fall: the staff raised to point at the sky, the eyes following it, then swept down
# and across the field from right to left as the stars fall one after another
(motion("sig_polaris_seven_stars", 1.5, impact=0.86, fp=0.4, note="Seven Stars Fall: pointed at the sky, swept down across")
 .key(0.26, rightArm=(-150, 10, 10), rightItem=(90, 0, 0), leftArm=(-40, 20, -20), body=(-4, 0, 0),
      head=(-36, 0, 0))
 .hold(0.40, 0.66, rightArm=(-158, 6, 8), rightItem=(100, 0, 0), leftArm=(-30, 20, -30), body=(-4, 0, 0),
       head=(-44, 0, 0))
 .key(0.86, root_pos=(0, -1, -1), rightArm=(-96, 60, 20), rightItem=(100, 0, 0), leftArm=(-20, 0, -30),
      body=(6, 26, 0), head=(0, -14, 0), rightLeg=(-14, 0, 0), leftLeg=(12, 0, 0))
 .key(1.04, root_pos=(0, -1.2, -1), rightArm=(-88, 0, 6), rightItem=(100, 0, 0), leftArm=(-14, 0, -30),
      body=(8, 0, 0), head=(0, 0, 0), rightLeg=(-14, 0, 0), leftLeg=(12, 0, 0))
 .key(1.22, root_pos=(0, -1, -1), rightArm=(-84, -56, -4), rightItem=(100, 0, 0), leftArm=(-10, 0, -30),
      body=(8, -28, 0), head=(0, 14, 0), rightLeg=(-12, 0, 0), leftLeg=(10, 0, 0)))

# Raiju Fang - Thunder Beast's Pounce: dropped into a low beast's crouch, the dagger held back, a quiver - then
# the whole body flung forward in one explosive lunge, the point ahead
(motion("sig_raiju_pounce", 0.9, impact=0.38, fp=0.5, note="Thunder Beast's Pounce: a low crouch, an explosive lunge")
 .key(0.14, root_pos=(0, -3.4, 1.5), rightArm=(36, 20, 14), rightItem=(60, 0, 0), leftArm=(-40, 0, -14),
      body=(34, 0, 0), head=(-26, 0, 0), rightLeg=(-40, 0, 0), leftLeg=(30, 0, 0))
 .hold(0.20, 0.27, root_pos=(0, -3.8, 2), rightArm=(42, 22, 16), rightItem=(60, 0, 0), leftArm=(-44, 0, -16),
       body=(38, 0, 0), head=(-30, 0, 0), rightLeg=(-44, 0, 0), leftLeg=(32, 0, 0))
 .key(0.38, root_pos=(0, -1, -10), rightArm=(-96, 0, 0), rightItem=(104, 0, 0), leftArm=(50, 0, -20),
      body=(30, 0, 0), head=(-26, 0, 0), rightLeg=(-50, 0, 0), leftLeg=(46, 0, 0))
 .hold(0.46, 0.56, root_pos=(0, -1.6, -11), rightArm=(-92, 0, 0), rightItem=(104, 0, 0), leftArm=(44, 0, -20),
       body=(24, 0, 0), head=(-20, 0, 0), rightLeg=(-36, 0, 0), leftLeg=(30, 0, 0)))

# Longinus Reforged - Erasure: drawn back and sighted along the shaft, then one precise thrust straight at the
# foe you look at, held perfectly still while it is erased
(motion("sig_longinus_erasure", 1.2, impact=0.42, fp=0.55, note="Erasure: one precise thrust, held still")
 .key(0.22, root_pos=(0, -0.6, 1.5), rightArm=(-60, 20, 6), rightItem=(110, 0, 0), leftArm=(-80, 34, 0),
      body=(0, 22, 0), head=(0, -18, 0), rightLeg=(-10, 0, 0), leftLeg=(10, 0, 0))
 .hold(0.28, 0.33, root_pos=(0, -0.8, 1.8), rightArm=(-62, 22, 6), rightItem=(112, 0, 0), leftArm=(-82, 36, 0),
       body=(0, 24, 0), head=(0, -20, 0), rightLeg=(-10, 0, 0), leftLeg=(10, 0, 0))
 .key(0.42, root_pos=(0, -0.8, -3), rightArm=(-90, 0, 0), rightItem=(124, 0, 0), leftArm=(-90, 24, 0),
      body=(4, -4, 0), head=(0, 4, 0), rightLeg=(-22, 0, 0), leftLeg=(18, 0, 0))
 .hold(0.50, 0.88, root_pos=(0, -0.8, -3.2), rightArm=(-90, 0, 0), rightItem=(124, 0, 0), leftArm=(-90, 24, 0),
       body=(4, -4, 0), head=(0, 4, 0), rightLeg=(-22, 0, 0), leftLeg=(18, 0, 0)))

# World Breaker - World Severance: crouched with the blade low by the left knee in both hands, then one great
# rising diagonal cut up past the right shoulder that splits the world
(motion("sig_world_breaker_severance", 1.2, impact=0.5, fp=0.35, note="World Severance: a rising diagonal two-handed cut")
 .key(0.22, root_pos=(0, -2.6, 0), rightArm=(-30, -50, -10), rightItem=(90, 0, 30), leftArm=(-40, -10, 0),
      body=(18, -40, 0), head=(0, 24, 0), rightLeg=(-24, 0, 0), leftLeg=(20, 0, 0))
 .hold(0.30, 0.38, root_pos=(0, -2.9, 0.4), rightArm=(-26, -54, -10), rightItem=(92, 0, 30), leftArm=(-36, -14, 0),
       body=(20, -44, 0), head=(0, 26, 0), rightLeg=(-26, 0, 0), leftLeg=(22, 0, 0))
 .key(0.50, root_pos=(0, 0, -3), rightArm=(-150, 40, 20), rightItem=(50, 0, -20), leftArm=(-140, 50, 0),
      body=(-10, 30, 0), head=(-14, -14, 0), rightLeg=(-20, 0, 0), leftLeg=(18, 0, 0))
 .hold(0.58, 0.76, root_pos=(0, 0, -3), rightArm=(-160, 46, 22), rightItem=(40, 0, -20), leftArm=(-150, 56, 0),
       body=(-12, 34, 0), head=(-16, -16, 0), rightLeg=(-20, 0, 0), leftLeg=(18, 0, 0)))

# Nidhogg Fang - World-Eater's Bite: a low crouched spin with the dagger out, cutting about, then the dagger
# drawn back to the chest as the devoured life flows into you
(motion("sig_nidhogg_world_eater", 1.2, impact=0.46, fp=0.45, note="World-Eater's Bite: a crouched spin, the dagger drawn to the chest")
 .key(0.18, root_pos=(0, -2.6, 0), root=(0, 40, 0), rightArm=(-70, 60, 20), rightItem=(100, 0, -10),
      leftArm=(-20, 0, -30), body=(18, 20, 0), head=(0, -10, 0), rightLeg=(-30, 0, 0), leftLeg=(24, 0, 0))
 .key(0.34, root_pos=(0, -3.2, 0), root=(0, -80, 0), rightArm=(-86, 40, 30), rightItem=(100, 0, -10),
      leftArm=(-20, 0, -40), body=(20, -10, 0), head=(0, 0, 0), rightLeg=(-30, 0, 0), leftLeg=(24, 0, 0))
 .key(0.46, root_pos=(0, -3.2, 0), root=(0, -170, 0), rightArm=(-86, 30, 30), rightItem=(100, 0, -10),
      leftArm=(-20, 0, -40), body=(20, -20, 0), head=(0, 6, 0), rightLeg=(-30, 0, 0), leftLeg=(24, 0, 0))
 .key(0.62, root_pos=(0, -2.4, 0), root=(0, -100, 0), rightArm=(-60, -40, 0), rightItem=(20, 0, 30),
      leftArm=(-50, 30, 0), body=(14, 0, 0), head=(14, 0, 0), rightLeg=(-20, 0, 0), leftLeg=(16, 0, 0))
 .hold(0.74, 0.96, root_pos=(0, -1.8, 0), root=(0, -30, 0), rightArm=(-56, -50, 0), rightItem=(-10, 0, 40),
       leftArm=(-56, 40, 0), body=(16, 0, 0), head=(20, 0, 0), rightLeg=(-14, 0, 0), leftLeg=(12, 0, 0)))


# ------------------------------------------------------------------------------------------------- awakenings
# Thanatos Scythe: the scythe lifted high over the head in both hands, the head bowed, as Death takes its due
(motion("sig_thanatos_awaken", 1.0, impact=0.55, fp=0.4, note="awakening: the scythe lifted high, the head bowed")
 .key(0.25, rightArm=(-110, 10, 10), rightItem=(30, 0, 0), leftArm=(-100, 30, 0), head=(14, 0, 0), body=(6, 0, 0))
 .hold(0.55, 0.82, rightArm=(-166, 10, 14), rightItem=(60, 0, 20), leftArm=(-160, 34, 0), head=(26, 0, 0),
       body=(-4, 0, 0)))

# Dragon Emperor Gauntlets: the fists crossed before the chest, then flung out wide with the head thrown back
(motion("sig_dragon_awaken", 1.0, impact=0.5, fp=0.45, note="awakening: fists crossed, then flung wide in a roar")
 .hold(0.22, 0.36, root_pos=(0, -1.2, 0), rightArm=(-80, -40, 0), leftArm=(-80, 40, 0), body=(14, 0, 0),
       head=(16, 0, 0))
 .key(0.50, root_pos=(0, 0, 0), rightArm=(-30, 10, 76), leftArm=(-30, -10, -76), body=(-12, 0, 0), head=(-36, 0, 0))
 .hold(0.58, 0.82, rightArm=(-26, 12, 80), leftArm=(-26, -12, -80), body=(-14, 0, 0), head=(-40, 0, 0)))

# Tsukuyomi Blade: the blade raised slowly to the moon, point up, the face lifted to it
(motion("sig_tsukuyomi_awaken", 1.0, impact=0.55, fp=0.45, note="awakening: the blade raised to the moon")
 .hold(0.22, 0.34, rightArm=(-90, 0, 0), rightItem=(-10, 0, 0), leftArm=(-70, -34, 0), head=(4, 0, 0))
 .hold(0.55, 0.84, rightArm=(-164, 14, 12), rightItem=(96, 0, 0), leftArm=(-20, 0, -30), head=(-40, 0, 0),
       body=(-8, 0, 0)))


MOVES = {
    "thanatos_scythe": {"art": "sig_thanatos_harvest", "awaken": "sig_thanatos_awaken"},
    "dragon_emperor_gauntlets": {"art": "sig_dragon_roar", "awaken": "sig_dragon_awaken"},
    "tsukuyomi_blade": {"art": "sig_tsukuyomi_void_moon", "awaken": "sig_tsukuyomi_awaken"},
    "echidna_lash": {"art": "sig_echidna_brood"},
    "seraphim_judgement": {"art": "sig_seraphim_judgement"},
    "polaris_staff": {"art": "sig_polaris_seven_stars"},
    "raiju_fang": {"art": "sig_raiju_pounce"},
    "longinus_reforged": {"art": "sig_longinus_erasure"},
    "world_breaker": {"art": "sig_world_breaker_severance"},
    "nidhogg_fang": {"art": "sig_nidhogg_world_eater"},
}
