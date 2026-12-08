"""v11.5: the light movesets (motions.py) - the dagger, the fist and the whip.

dagger  knives, stilettos, fangs: an assassin's style, low and close - quick stabs and backhands from a crouch,
        the off hand held forward to guard, and a flurry of four cuts to finish.
fist    gauntlets and knuckles: a martial artist - both fists strike (the left as much as the right), the hips and
        the stance drive every blow, and the finisher is a rising uppercut that throws the foe into the air.
whip    whips and lashes: wide arm arcs and a snapping wrist - the arm stops and the lash cracks a beat after it,
        and the finisher whirls the lash round the body.
"""
from motions import Motion

MOTIONS = []


def motion(*a, **k):
    m = Motion(*a, **k)
    MOTIONS.append(m)
    return m


# ============================================================================================ dagger
# An assassin's crouch: knees bent, the body leaning in, the off hand forward.
CROUCH = dict(root_pos=(0, -1.4, 0), rightLeg=(-18, 0, 0), leftLeg=(14, 0, 0))

# 1st blow: a quick stab - the knife drawn back by the ribs, then driven straight out with a short lunge
(motion("dg_stab", 0.36, impact=0.13, fp=0.55, note="a quick crouched stab")
 .key(0.07, root_pos=(0, -1.4, 0.6), rightArm=(16, 8, 8), rightItem=(90, 0, 0), leftArm=(-56, 24, -6),
      body=(10, 16, 0), head=(4, -10, 0), rightLeg=(-14, 0, 0), leftLeg=(12, 0, 0))
 .key(0.13, root_pos=(0, -1.8, -2.4), rightArm=(-92, -6, 0), rightItem=(100, 0, 0), leftArm=(-24, 10, -14),
      body=(14, -18, 0), head=(-4, 12, 0), rightLeg=(-26, 0, 0), leftLeg=(18, 0, 0))
 .key(0.20, root_pos=(0, -1.7, -2.4), rightArm=(-88, -8, 0), rightItem=(104, 0, 0), leftArm=(-22, 10, -14),
      body=(14, -20, 0), head=(-4, 12, 0), rightLeg=(-24, 0, 0), leftLeg=(16, 0, 0)))

# 2nd blow: the backhand - the knife snaps back across from the left hip and out past the right, edge first
(motion("dg_backhand", 0.38, impact=0.14, fp=0.55, note="a backhand slash from the left hip")
 .key(0.07, root_pos=(0, -1.5, -1), rightArm=(-50, -62, -10), rightItem=(88, 0, 34), leftArm=(-40, 0, -20),
      body=(12, -30, 0), head=(0, 14, 0), rightLeg=(-20, 0, 0), leftLeg=(14, 0, 0))
 .key(0.14, root_pos=(0, -1.5, -1.6), rightArm=(-96, 56, 22), rightItem=(100, 0, -30), leftArm=(-30, 0, -24),
      body=(10, 26, 0), head=(0, -12, 0), rightLeg=(-22, 0, 0), leftLeg=(16, 0, 0))
 .key(0.21, root_pos=(0, -1.4, -1.6), rightArm=(-90, 66, 26), rightItem=(104, 0, -34), leftArm=(-28, 0, -24),
      body=(10, 30, 0), head=(0, -14, 0), rightLeg=(-20, 0, 0), leftLeg=(14, 0, 0)))

# finisher, Thousand Cuts: a crouched flurry - four cuts on the target, each from a new side, the last a stab
(motion("dg_thousand_cuts", 0.82, impact=0.14, fp=0.55, note="Thousand Cuts: a flurry of four cuts")
 .key(0.07, root_pos=(0, -1.8, 0), rightArm=(-150, 30, 18), rightItem=(-10, 0, 0), leftArm=(-50, 20, -10),
      body=(8, 18, 0), head=(0, -8, 0), rightLeg=(-20, 0, 0), leftLeg=(16, 0, 0))
 # cut 1: down to the left
 .key(0.14, root_pos=(0, -2.0, -1.5), rightArm=(-60, -40, -4), rightItem=(100, 0, 20), leftArm=(-40, 10, -16),
      body=(14, -20, 0), head=(0, 8, 0), rightLeg=(-24, 0, 0), leftLeg=(18, 0, 0))
 .key(0.20, root_pos=(0, -2.0, -1.5), rightArm=(-90, -56, -6), rightItem=(96, 0, 36), leftArm=(-40, 10, -16),
      body=(12, -26, 0), head=(0, 10, 0), rightLeg=(-24, 0, 0), leftLeg=(18, 0, 0))
 # cut 2: back across, level, to the right
 .key(0.26, root_pos=(0, -2.0, -1.8), rightArm=(-90, 58, 22), rightItem=(100, 0, -30), leftArm=(-36, 0, -22),
      body=(12, 26, 0), head=(0, -10, 0), rightLeg=(-24, 0, 0), leftLeg=(18, 0, 0))
 .key(0.32, root_pos=(0, -2.0, -1.8), rightArm=(-150, 36, 20), rightItem=(-6, 0, -10), leftArm=(-36, 0, -22),
      body=(10, 20, 0), head=(-4, -8, 0), rightLeg=(-24, 0, 0), leftLeg=(18, 0, 0))
 # cut 3: down from the right shoulder again, harder
 .key(0.38, root_pos=(0, -2.2, -2), rightArm=(-50, -44, -6), rightItem=(104, 0, 24), leftArm=(-30, 14, -20),
      body=(16, -24, 0), head=(0, 10, 0), rightLeg=(-26, 0, 0), leftLeg=(20, 0, 0))
 .key(0.44, root_pos=(0, -2.2, -1.4), rightArm=(4, -10, 8), rightItem=(90, 0, 0), leftArm=(-56, 24, -8),
      body=(12, 14, 0), head=(4, -8, 0), rightLeg=(-24, 0, 0), leftLeg=(18, 0, 0))
 # cut 4: the stab home, deep, with a lunge
 .key(0.51, root_pos=(0, -2.0, -3.4), rightArm=(-94, -6, 0), rightItem=(100, 0, 0), leftArm=(-16, 10, -20),
      body=(18, -20, 0), head=(-6, 12, 0), rightLeg=(-32, 0, 0), leftLeg=(22, 0, 0))
 .key(0.62, root_pos=(0, -1.9, -3.2), rightArm=(-90, -8, 0), rightItem=(104, 0, 0), leftArm=(-14, 10, -20),
      body=(18, -22, 0), head=(-6, 12, 0), rightLeg=(-30, 0, 0), leftLeg=(20, 0, 0)))

# art: the shadow pounce - sunk low and coiled, the knife reversed at the chest, then a leaping stab
(motion("dg_shadow_pounce", 0.9, impact=0.46, fp=0.45, note="art: a coiled crouch, then a leaping stab")
 .key(0.16, root_pos=(0, -3.0, 1.0), rightArm=(-34, -30, -6), rightItem=(-70, 0, 20), leftArm=(-40, 30, -6),
      body=(24, -10, 0), head=(-18, 6, 0), rightLeg=(-30, 0, 0), leftLeg=(26, 0, 0))
 .hold(0.26, 0.34, root_pos=(0, -3.2, 1.2), rightArm=(-36, -32, -6), rightItem=(-72, 0, 20),
       leftArm=(-42, 32, -6), body=(26, -12, 0), head=(-20, 6, 0), rightLeg=(-32, 0, 0), leftLeg=(28, 0, 0))
 .key(0.46, root_pos=(0, 0.6, -5.0), rightArm=(-100, -4, 0), rightItem=(100, 0, 0), leftArm=(30, 0, -30),
      body=(20, -16, 0), head=(-10, 10, 0), rightLeg=(-40, 0, 0), leftLeg=(30, 0, 0))
 .key(0.60, root_pos=(0, -2.0, -5.0), rightArm=(-76, -10, 0), rightItem=(108, 0, 0), leftArm=(-30, 10, -20),
      body=(22, -18, 0), head=(-8, 12, 0), rightLeg=(-30, 0, 0), leftLeg=(24, 0, 0))
 .key(0.72, root_pos=(0, -1.4, -3.0), rightArm=(-40, -6, 4), rightItem=(60, 0, 0), leftArm=(-36, 16, -10),
      body=(12, -8, 0), head=(-2, 6, 0), rightLeg=(-16, 0, 0), leftLeg=(12, 0, 0)))

# awakening: the blade raised to the lips in a vow, then the body sinks into the killing crouch, arms spread low
(motion("dg_awaken", 1.0, impact=0.6, fp=0.45, note="awakening: blade to the lips, then the killing crouch")
 .hold(0.22, 0.40, rightArm=(-118, -34, 0), rightItem=(-40, 0, 0), leftArm=(-20, 0, -8), head=(6, 0, 0),
       body=(2, -6, 0))
 .key(0.60, root_pos=(0, -2.8, 0), rightArm=(-30, 30, 40), rightItem=(100, 0, -20), leftArm=(-30, -30, -40),
      body=(22, 0, 0), head=(-20, 0, 0), rightLeg=(-24, 0, 0), leftLeg=(20, 0, 0))
 .key(0.84, root_pos=(0, -2.6, 0), rightArm=(-28, 32, 42), rightItem=(100, 0, -20), leftArm=(-28, -32, -42),
      body=(20, 0, 0), head=(-18, 0, 0), rightLeg=(-22, 0, 0), leftLeg=(18, 0, 0)))

# parry: a slip aside with the knife flicked up against the blow, then a short counter-stab
(motion("dg_parry", 0.42, impact=0.06, fp=0.55, note="a slip aside and a flick, then a counter-stab")
 .hold(0.06, 0.14, root_pos=(-1.6, -1.2, 0.6), rightArm=(-120, -20, 0), rightItem=(-30, 0, 40),
       leftArm=(-30, 10, -20), body=(4, -14, 10), head=(0, 8, 0), rightLeg=(-10, 0, 0), leftLeg=(10, 0, 0))
 .key(0.24, root_pos=(-0.6, -1.4, -2), rightArm=(-90, -4, 0), rightItem=(100, 0, 0), leftArm=(-24, 10, -16),
      body=(12, -16, 0), head=(-4, 10, 0), rightLeg=(-22, 0, 0), leftLeg=(16, 0, 0)))

# draw: slipped from the small of the back, flipped into the reverse grip and held low
(motion("dg_draw", 0.55, impact=0.26, fp=0.5, note="drawn from behind the back, flipped into the reverse grip")
 .key(0.12, rightArm=(36, 20, 22), rightItem=(40, 0, 0), body=(4, 14, 0), head=(0, -6, 0))
 .key(0.26, rightArm=(-70, 0, 6), rightItem=(-150, 0, 0), body=(6, 0, 0))
 .key(0.40, root_pos=(0, -1.0, 0), rightArm=(-46, -14, 0), rightItem=(-170, 0, 0), leftArm=(-40, 20, -6),
      body=(10, -6, 0), rightLeg=(-10, 0, 0), leftLeg=(8, 0, 0)))


# ============================================================================================ fist
# The guard: both fists up before the chin, left leg forward, knees soft.
GUARD = dict(rightArm=(-62, -22, 0), leftArm=(-70, 24, 0), rightLeg=(8, 0, 0), leftLeg=(-12, 0, 0))

# 1st blow: the left jab - straight out from the guard, the left shoulder turning into it, the right fist at the chin
(motion("fs_jab", 0.36, impact=0.13, fp=0.6, note="a left jab from the guard")
 .key(0.07, root_pos=(0, -0.8, 0.4), rightArm=(-62, -22, 0), leftArm=(-58, 26, 0), body=(4, -10, 0),
      head=(4, 6, 0), rightLeg=(10, 0, 0), leftLeg=(-14, 0, 0))
 .key(0.13, root_pos=(0, -0.9, -1.6), rightArm=(-64, -24, 0), leftArm=(-94, 6, 0), body=(8, 22, 0),
      head=(2, -16, 0), rightLeg=(14, 0, 0), leftLeg=(-20, 0, 0))
 .key(0.20, root_pos=(0, -0.9, -1.6), rightArm=(-64, -24, 0), leftArm=(-92, 6, 0), body=(8, 24, 0),
      head=(2, -18, 0), rightLeg=(14, 0, 0), leftLeg=(-20, 0, 0)))

# 2nd blow: the right cross - the hips turn hard, the right fist drives through, the left snaps back to the chin
(motion("fs_cross", 0.42, impact=0.16, fp=0.55, note="a right cross driven by the hips")
 .key(0.08, root_pos=(0, -1.0, 0.4), rightArm=(-40, -10, 6), leftArm=(-72, 26, 0), body=(6, 22, 0),
      head=(4, -14, 0), rightLeg=(12, 0, 0), leftLeg=(-14, 0, 0))
 .key(0.16, root_pos=(0, -1.0, -2.4), rightArm=(-96, -8, 0), leftArm=(-66, 28, 0), body=(12, -32, 0),
      head=(0, 24, 0), rightLeg=(18, 0, 0), leftLeg=(-24, 0, 0))
 .key(0.24, root_pos=(0, -1.0, -2.4), rightArm=(-94, -10, 0), leftArm=(-64, 28, 0), body=(12, -34, 0),
      head=(0, 26, 0), rightLeg=(18, 0, 0), leftLeg=(-24, 0, 0)))

# finisher, Rising Dragon: sunk deep with the right fist at the hip, then an uppercut that rises to full height
(motion("fs_rising_dragon", 0.78, impact=0.3, fp=0.4, note="Rising Dragon: a deep crouch, then a rising uppercut")
 .key(0.14, root_pos=(0, -3.4, 0.4), rightArm=(24, 10, 10), leftArm=(-70, 30, 0), body=(22, 24, 0),
      head=(-18, -14, 0), rightLeg=(-30, 0, 0), leftLeg=(24, 0, 0))
 .key(0.22, root_pos=(0, -2.6, -1.0), rightArm=(-60, -8, 4), leftArm=(-40, 20, -8), body=(18, 6, 0),
      head=(-14, -4, 0), rightLeg=(-26, 0, 0), leftLeg=(20, 0, 0))
 .key(0.30, root_pos=(0, 1.6, -2.0), rightArm=(-166, -16, 0), leftArm=(22, 0, -18), body=(-14, -20, 0),
      head=(-30, 14, 0), rightLeg=(-6, 0, 0), leftLeg=(10, 0, 0))
 .key(0.46, root_pos=(0, 1.4, -2.0), rightArm=(-170, -12, 0), leftArm=(24, 0, -20), body=(-16, -22, 0),
      head=(-32, 16, 0), rightLeg=(-4, 0, 0), leftLeg=(8, 0, 0)))

# art: the dragon palm - a wide horse stance, both fists chambered at the right hip, then both thrust out together
(motion("fs_twin_palm", 1.0, impact=0.52, fp=0.45, note="art: both fists chambered, then a twin thrust")
 .key(0.18, root_pos=(0, -2.6, 0.6), rightArm=(30, 16, 14), leftArm=(-20, 70, 0), body=(10, 34, 0),
      head=(0, -30, 0), rightLeg=(-6, 0, 18), leftLeg=(-6, 0, -18))
 .hold(0.30, 0.40, root_pos=(0, -2.8, 0.8), rightArm=(32, 18, 14), leftArm=(-18, 72, 0), body=(10, 36, 0),
       head=(0, -32, 0), rightLeg=(-6, 0, 20), leftLeg=(-6, 0, -20))
 .key(0.52, root_pos=(0, -2.4, -2.6), rightArm=(-92, -14, 0), leftArm=(-92, 14, 0), body=(14, 0, 0),
      head=(-6, 0, 0), rightLeg=(14, 0, 16), leftLeg=(-24, 0, -16))
 .key(0.72, root_pos=(0, -2.2, -2.6), rightArm=(-90, -14, 0), leftArm=(-90, 14, 0), body=(14, 0, 0),
      head=(-6, 0, 0), rightLeg=(12, 0, 14), leftLeg=(-22, 0, -14)))

# awakening: fists crossed before the face, then flung down and out with a shout, the stance sinking
(motion("fs_awaken", 1.0, impact=0.56, fp=0.45, note="awakening: fists crossed, then flung out with a shout")
 .hold(0.22, 0.40, rightArm=(-96, -34, 0), leftArm=(-96, 34, 0), head=(10, 0, 0), body=(6, 0, 0))
 .key(0.56, root_pos=(0, -2.4, 0), rightArm=(-10, 10, 62), leftArm=(-10, -10, -62), body=(-8, 0, 0),
      head=(-24, 0, 0), rightLeg=(0, 0, 16), leftLeg=(0, 0, -16))
 .key(0.84, root_pos=(0, -2.2, 0), rightArm=(-8, 10, 60), leftArm=(-8, -10, -60), body=(-6, 0, 0),
      head=(-20, 0, 0), rightLeg=(0, 0, 14), leftLeg=(0, 0, -14)))

# parry: the left forearm swept up to bat the blow aside, then the right fist straight in under it
(motion("fs_parry", 0.45, impact=0.06, fp=0.55, note="a rising left block, then a right counter")
 .hold(0.06, 0.14, root_pos=(0, -0.8, 0), rightArm=(-60, -22, 0), leftArm=(-140, 30, -10), body=(2, 18, 0),
       head=(4, -10, 0), rightLeg=(10, 0, 0), leftLeg=(-12, 0, 0))
 .key(0.24, root_pos=(0, -1.0, -2), rightArm=(-94, -8, 0), leftArm=(-100, 26, -6), body=(10, -28, 0),
      head=(0, 20, 0), rightLeg=(16, 0, 0), leftLeg=(-22, 0, 0)))

# draw: the fists struck together before the chest, then raised into the guard
(motion("fs_draw", 0.6, impact=0.24, fp=0.5, note="fists struck together, then up into the guard")
 .key(0.12, rightArm=(-50, 10, 16), leftArm=(-50, -10, -16), body=(-2, 0, 0))
 .key(0.24, rightArm=(-80, -34, 0), leftArm=(-80, 34, 0), body=(6, 0, 0), head=(6, 0, 0))
 .key(0.42, root_pos=(0, -0.8, 0), rightArm=(-62, -22, 0), leftArm=(-70, 24, 0), body=(4, 10, 0),
      head=(2, -6, 0), rightLeg=(8, 0, 0), leftLeg=(-12, 0, 0)))


# ============================================================================================ whip
# 1st blow: the overhead crack - the arm comes over from high behind, stops forward, and the lash cracks after it
(motion("wh_overhead_crack", 0.5, impact=0.22, fp=0.45, note="an overhead crack: the arm stops, then the lash")
 .key(0.08, rightArm=(-176, 16, 10), rightItem=(-60, 0, 0), leftArm=(-20, 0, -20), body=(-8, 14, 0),
      head=(-6, -6, 0), rightLeg=(4, 0, 0), leftLeg=(-6, 0, 0))
 .key(0.15, rightArm=(-86, -4, 0), rightItem=(-50, 0, 0), leftArm=(10, 0, -22), body=(10, -8, 0),
      head=(2, 4, 0), rightLeg=(-12, 0, 0), leftLeg=(10, 0, 0))
 .key(0.22, root_pos=(0, -0.4, -1), rightArm=(-76, -4, 0), rightItem=(110, 0, 0), leftArm=(14, 0, -22),
      body=(12, -10, 0), head=(2, 4, 0), rightLeg=(-14, 0, 0), leftLeg=(12, 0, 0))
 .key(0.30, root_pos=(0, -0.4, -1), rightArm=(-72, -4, 0), rightItem=(96, 0, 0), leftArm=(12, 0, -22),
      body=(12, -10, 0), head=(2, 4, 0), rightLeg=(-14, 0, 0), leftLeg=(12, 0, 0)))

# 2nd blow: the side lash - the arm sweeps wide and level from the right, stops across the body, and the lash follows
(motion("wh_side_lash", 0.5, impact=0.22, fp=0.45, note="a wide side lash, the wrist snapping after the arm")
 .key(0.08, rightArm=(-80, 86, 40), rightItem=(30, 0, -60), leftArm=(-30, 0, -20), body=(4, 36, 0),
      head=(0, -14, 0), rightLeg=(-6, 0, 0), leftLeg=(6, 0, 0))
 .key(0.15, rightArm=(-90, -30, 0), rightItem=(60, 0, -50), leftArm=(-10, 0, -30), body=(8, -24, 0),
      head=(0, 10, 0), rightLeg=(-12, 0, 0), leftLeg=(10, 0, 0))
 .key(0.22, rightArm=(-88, -40, 0), rightItem=(100, 0, 60), leftArm=(-6, 0, -32), body=(8, -30, 0),
      head=(0, 12, 0), rightLeg=(-14, 0, 0), leftLeg=(12, 0, 0))
 .key(0.30, rightArm=(-84, -42, 0), rightItem=(96, 0, 50), leftArm=(-6, 0, -32), body=(8, -30, 0),
      head=(0, 12, 0), rightLeg=(-14, 0, 0), leftLeg=(12, 0, 0)))

# finisher, Chain Lash: the lash whirled once round overhead, then swept all the way round the body, cracking out
(motion("wh_chain_lash", 0.9, impact=0.46, fp=0.35, note="Chain Lash: a whirl overhead, then a lash round the body")
 .key(0.10, rightArm=(-150, 40, 20), rightItem=(-40, 0, -40), leftArm=(-20, 0, -30), body=(-4, 20, 0),
      head=(-10, -8, 0))
 .key(0.20, rightArm=(-160, -40, -10), rightItem=(-40, 0, 40), leftArm=(-20, 0, -34), body=(-4, -10, 0),
      head=(-12, 4, 0))
 .key(0.30, root_pos=(0, -1.0, 0), rightArm=(-90, 96, 44), rightItem=(40, 0, -70), leftArm=(-30, 0, -30),
      body=(6, 60, 0), head=(0, -30, 0), rightLeg=(-10, 0, 0), leftLeg=(8, 0, 0))
 .key(0.39, root_pos=(0, -1.4, -1), rightArm=(-90, 0, 0), rightItem=(60, 0, -50), leftArm=(-20, 0, -44),
      body=(8, 0, 0), head=(0, 0, 0), rightLeg=(-14, 0, 0), leftLeg=(12, 0, 0))
 .key(0.46, root_pos=(0, -1.4, -1), rightArm=(-88, -70, -10), rightItem=(100, 0, 70), leftArm=(-10, 0, -50),
      body=(8, -60, 0), head=(0, 26, 0), rightLeg=(-16, 0, 0), leftLeg=(14, 0, 0))
 .key(0.58, root_pos=(0, -1.2, -1), rightArm=(-80, -80, -14), rightItem=(90, 0, 60), leftArm=(-8, 0, -48),
      body=(8, -64, 0), head=(0, 28, 0), rightLeg=(-14, 0, 0), leftLeg=(12, 0, 0)))

# art: the lash twirled overhead twice to gather force, then flung long and straight with a step, and yanked back
(motion("wh_long_lash", 1.2, impact=0.66, fp=0.4, note="art: the lash twirled overhead, then flung long, then yanked")
 .key(0.10, rightArm=(-160, 30, 14), rightItem=(-30, 0, -40), leftArm=(-16, 0, -24), body=(-4, 10, 0),
      head=(-14, 0, 0))
 .key(0.20, rightArm=(-164, -30, -6), rightItem=(-30, 0, 40), leftArm=(-16, 0, -24), body=(-4, -6, 0),
      head=(-14, 0, 0))
 .key(0.30, rightArm=(-160, 30, 14), rightItem=(-30, 0, -40), leftArm=(-16, 0, -24), body=(-4, 10, 0),
      head=(-14, 0, 0))
 .key(0.40, rightArm=(-164, -30, -6), rightItem=(-30, 0, 40), leftArm=(-16, 0, -24), body=(-4, -6, 0),
      head=(-14, 0, 0))
 .key(0.50, rightArm=(-176, 10, 10), rightItem=(-70, 0, 0), leftArm=(-30, 0, -20), body=(-10, 16, 0),
      head=(-8, -6, 0), rightLeg=(6, 0, 0), leftLeg=(-6, 0, 0))
 .key(0.59, root_pos=(0, -1.0, -2.4), rightArm=(-84, -4, 0), rightItem=(-40, 0, 0), leftArm=(20, 0, -24),
      body=(14, -10, 0), head=(0, 4, 0), rightLeg=(-24, 0, 0), leftLeg=(18, 0, 0))
 .key(0.66, root_pos=(0, -1.2, -3.0), rightArm=(-80, -4, 0), rightItem=(104, 0, 0), leftArm=(22, 0, -24),
      body=(16, -10, 0), head=(0, 4, 0), rightLeg=(-26, 0, 0), leftLeg=(20, 0, 0))
 .key(0.78, root_pos=(0, -1.2, -3.0), rightArm=(-78, -4, 0), rightItem=(96, 0, 0), leftArm=(22, 0, -24),
      body=(16, -10, 0), head=(0, 4, 0), rightLeg=(-26, 0, 0), leftLeg=(20, 0, 0))
 .key(0.92, root_pos=(0, -0.6, -1.0), rightArm=(0, 10, 10), rightItem=(-30, 0, 0), leftArm=(-20, 0, -20),
      body=(-4, 10, 0), head=(-4, -4, 0), rightLeg=(-6, 0, 0), leftLeg=(4, 0, 0)))

# awakening: the lash swung in a great circle overhead, then cracked down at the side, the head thrown back
(motion("wh_awaken", 1.0, impact=0.6, fp=0.4, note="awakening: a great circle overhead, then a crack at the side")
 .key(0.16, rightArm=(-160, 40, 20), rightItem=(-30, 0, -50), leftArm=(-20, 0, -30), head=(-16, 0, 0))
 .key(0.30, rightArm=(-166, -30, -8), rightItem=(-30, 0, 50), leftArm=(-20, 0, -30), head=(-18, 0, 0))
 .key(0.44, rightArm=(-170, 30, 30), rightItem=(-40, 0, -30), leftArm=(-30, 0, -40), head=(-20, 0, 0))
 .key(0.52, rightArm=(-60, 30, 40), rightItem=(-40, 0, 0), leftArm=(-30, 0, -50), head=(-22, 0, 0),
      body=(-4, 0, 0))
 .key(0.60, rightArm=(-50, 30, 40), rightItem=(110, 0, 0), leftArm=(-30, 0, -50), head=(-26, 0, 0),
      body=(-6, 0, 0))
 .key(0.84, rightArm=(-40, 30, 40), rightItem=(90, 0, 0), leftArm=(-24, 0, -46), head=(-24, 0, 0),
      body=(-6, 0, 0)))

# parry: the arm flung up and the wrist whirled so the lash bats the blow aside, then a short flick back at the foe
(motion("wh_parry", 0.45, impact=0.06, fp=0.5, note="the lash whirled up to bat the blow aside, then a flick")
 .key(0.06, rightArm=(-130, 30, 20), rightItem=(-40, 0, -60), leftArm=(-20, 0, -20), body=(-2, 14, 0))
 .key(0.14, rightArm=(-130, -10, 0), rightItem=(-40, 0, 60), leftArm=(-20, 0, -20), body=(-2, -6, 0))
 .key(0.22, rightArm=(-80, -4, 0), rightItem=(-30, 0, 0), leftArm=(-10, 0, -20), body=(8, -6, 0))
 .key(0.28, rightArm=(-76, -4, 0), rightItem=(100, 0, 0), leftArm=(-10, 0, -20), body=(8, -6, 0)))

# draw: the coil taken from the hip, the lash shaken out low to the side, then a light crack forward
(motion("wh_draw", 0.7, impact=0.44, fp=0.45, note="taken from the hip, shaken out, then a light crack")
 .key(0.12, rightArm=(-10, -30, -6), rightItem=(40, 0, 30), body=(0, -10, 0), head=(4, 6, 0))
 .key(0.26, rightArm=(-30, 30, 30), rightItem=(-20, 0, -40), body=(0, 10, 0), head=(6, -6, 0))
 .key(0.36, rightArm=(-110, 10, 8), rightItem=(-50, 0, 0), body=(-2, 4, 0))
 .key(0.44, rightArm=(-70, 0, 0), rightItem=(100, 0, 0), body=(6, 0, 0))
 .key(0.56, rightArm=(-50, 0, 0), rightItem=(70, 0, 0), body=(4, 0, 0)))


MOVES = {
    "dagger": {"combo": ["dg_stab", "dg_backhand"], "finisher": "dg_thousand_cuts", "art": "dg_shadow_pounce",
               "awaken": "dg_awaken", "parry": "dg_parry", "draw": "dg_draw"},
    "fist": {"combo": ["fs_jab", "fs_cross"], "finisher": "fs_rising_dragon", "art": "fs_twin_palm",
             "awaken": "fs_awaken", "parry": "fs_parry", "draw": "fs_draw"},
    "whip": {"combo": ["wh_overhead_crack", "wh_side_lash"], "finisher": "wh_chain_lash", "art": "wh_long_lash",
             "awaken": "wh_awaken", "parry": "wh_parry", "draw": "wh_draw"},
}
