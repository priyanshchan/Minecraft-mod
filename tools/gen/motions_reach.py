"""v11.5: the reach weapons' movesets - the polearm (spears, lances, glaives, halberds, scythes) and the staff (mage
staves), for the motion system (motions.py).

The polearm fights from a low, wide stance with both hands on the shaft: long straight thrusts driven from the
legs, low sweeps at the knees, a figure-eight twirl, and a deep lunging thrust to finish (Piercing Thrust runs
through everything in a 6-block line).

The staff is a battle-mage's: upright and measured, the staff striking in short jabs and twirls while the off hand
traces the casting gestures, and the staff raised high and planted to finish (Arcane Burst bursts round the target).
"""
from motions import Motion

MOTIONS = []


def motion(*a, **k):
    m = Motion(*a, **k)
    MOTIONS.append(m)
    return m


# ============================================================================================== polearm
# 1st blow: the shaft drawn back along the hip, then driven straight out in a stepping thrust
(motion("pl_thrust", 0.48, impact=0.19, note="a stepping thrust from the hip")
 .key(0.09, root_pos=(0, -0.8, 1), rightArm=(-34, 26, 8), rightItem=(96, 0, -6), leftArm=(-62, 30, 0),
      body=(4, 26, 0), head=(0, -20, 0), rightLeg=(8, 0, 0), leftLeg=(-14, 0, 0))
 .key(0.19, root_pos=(0, -1.2, -3), rightArm=(-92, -4, 0), rightItem=(110, 0, 0), leftArm=(-88, 28, 0),
      body=(10, -8, 0), head=(-4, 8, 0), rightLeg=(14, 0, 0), leftLeg=(-26, 0, 0))
 .key(0.29, root_pos=(0, -1.1, -3), rightArm=(-90, -6, 0), rightItem=(110, 0, 0), leftArm=(-86, 30, 0),
      body=(10, -10, 0), head=(-4, 8, 0), rightLeg=(14, 0, 0), leftLeg=(-24, 0, 0)))

# 2nd blow: the point drawn up and round to the right, then swept low across the knees to the left
(motion("pl_low_sweep", 0.52, impact=0.22, note="a low sweeping cut across the knees")
 .key(0.10, root_pos=(0, -0.6, 0), rightArm=(-110, 60, 24), rightItem=(60, 0, -30), leftArm=(-70, 50, 0),
      body=(0, 34, 0), head=(0, -22, 0), rightLeg=(-6, 0, 0), leftLeg=(6, 0, 0))
 .key(0.22, root_pos=(0, -2.2, -1), rightArm=(-58, -56, 0), rightItem=(116, 0, 24), leftArm=(-56, 6, -10),
      body=(18, -36, 0), head=(-4, 22, 0), rightLeg=(-24, 0, 0), leftLeg=(20, 0, 0))
 .key(0.33, root_pos=(0, -2.0, -1), rightArm=(-52, -66, 0), rightItem=(118, 0, 28), leftArm=(-50, 0, -14),
      body=(18, -42, 0), head=(-4, 24, 0), rightLeg=(-22, 0, 0), leftLeg=(18, 0, 0)))

# finisher, Piercing Thrust: wound far back and low, a beat, then a long lunge that drives the point straight through
(motion("pl_piercing_thrust", 0.78, impact=0.38, fp=0.4, note="Piercing Thrust: a deep lunging thrust")
 .key(0.14, root_pos=(0, -1.8, 2), rightArm=(-22, 40, 10), rightItem=(92, 0, -10), leftArm=(-52, 40, 0),
      body=(2, 40, 0), head=(0, -30, 0), rightLeg=(12, 0, 0), leftLeg=(-18, 0, 0))
 .hold(0.22, 0.27, root_pos=(0, -2.0, 2.4), rightArm=(-20, 44, 10), rightItem=(92, 0, -10), leftArm=(-50, 42, 0),
       body=(0, 44, 0), head=(0, -32, 0), rightLeg=(14, 0, 0), leftLeg=(-20, 0, 0))
 .key(0.38, root_pos=(0, -3.0, -6), rightArm=(-94, -6, 0), rightItem=(112, 0, 0), leftArm=(-92, 24, 0),
      body=(20, -12, 0), head=(-14, 10, 0), rightLeg=(30, 0, 0), leftLeg=(-44, 0, 0))
 .key(0.54, root_pos=(0, -2.8, -6), rightArm=(-92, -8, 0), rightItem=(112, 0, 0), leftArm=(-90, 26, 0),
      body=(20, -14, 0), head=(-14, 12, 0), rightLeg=(28, 0, 0), leftLeg=(-42, 0, 0)))

# art: the figure-eight twirl - the shaft wheeled through a full turn on the right, then on the left, and levelled
(motion("pl_twirl", 1.2, impact=0.86, fp=0.4, note="art: a figure-eight twirl, then levelled at the foe")
 .key(0.12, rightArm=(-80, 30, 10), rightItem=(0, 0, 0), leftArm=(-30, 0, -20), body=(0, 20, 0), head=(0, -14, 0))
 .key(0.24, rightArm=(-84, 34, 12), rightItem=(120, 0, 0), leftArm=(-30, 0, -20), body=(0, 22, 0))
 .key(0.36, rightArm=(-84, 24, 12), rightItem=(240, 0, 0), leftArm=(-30, 0, -20), body=(0, 14, 0))
 .key(0.48, rightArm=(-80, -20, 0), rightItem=(360, 0, 0), leftArm=(-30, 0, -20), body=(0, -8, 0), head=(0, 6, 0))
 .key(0.60, rightArm=(-84, -40, 0), rightItem=(240, 0, 0), leftArm=(-30, 0, -20), body=(0, -22, 0), head=(0, 14, 0))
 .key(0.72, rightArm=(-84, -34, 0), rightItem=(120, 0, 0), leftArm=(-40, 10, -10), body=(0, -16, 0))
 .key(0.86, root_pos=(0, -1.4, -2), rightArm=(-92, -4, 0), rightItem=(100, 0, 0), leftArm=(-88, 28, 0),
      body=(10, -8, 0), head=(-4, 6, 0), rightLeg=(12, 0, 0), leftLeg=(-24, 0, 0))
 .key(1.0, root_pos=(0, -1.2, -2), rightArm=(-90, -6, 0), rightItem=(102, 0, 0), leftArm=(-86, 30, 0),
      body=(10, -10, 0), head=(-4, 6, 0), rightLeg=(12, 0, 0), leftLeg=(-22, 0, 0)))

# awakening: the shaft planted upright at the side, the head bowed, then raised high overhead in both hands
(motion("pl_awaken", 1.0, impact=0.6, fp=0.3, note="awakening: the shaft planted, then raised to the sky")
 .hold(0.2, 0.38, rightArm=(-40, 10, 0), rightItem=(-30, 0, 0), leftArm=(-44, 34, 0), head=(18, 0, 0),
       body=(6, 0, 0))
 .hold(0.6, 0.84, rightArm=(-172, 8, 8), rightItem=(44, 0, 0), leftArm=(-160, 14, -4), head=(-24, 0, 0),
       body=(-6, 0, 0)))

# parry: the shaft snapped up crosswise in both hands to take the blow, then a short counter-thrust
(motion("pl_parry", 0.45, impact=0.06, note="the shaft held crosswise to block, then a counter-thrust")
 .hold(0.06, 0.16, rightArm=(-100, -10, 0), rightItem=(90, 0, 80), leftArm=(-96, 30, 0), body=(0, -10, 0),
       root_pos=(0, -0.8, 0))
 .key(0.27, rightArm=(-90, -4, 0), rightItem=(100, 0, 0), leftArm=(-88, 26, 0), body=(6, -6, 0),
      root_pos=(0, -0.8, -2), leftLeg=(-14, 0, 0)))

# draw: swung down off the shoulder, spun once at the side and dropped to a low, level guard
(motion("pl_draw", 0.7, impact=0.5, fp=0.45, note="off the shoulder, a spin at the side, down to guard")
 .key(0, rightItem=(-360, 0, 0))  # a full turn back from rest (the same pose), so the spin ends at rest
 .key(0.14, rightArm=(-140, 20, 16), rightItem=(-400, 0, 0), head=(-6, 0, 0))
 .key(0.28, rightArm=(-80, 30, 14), rightItem=(-220, 0, 0))
 .key(0.40, rightArm=(-70, 20, 10), rightItem=(-100, 0, 0), leftArm=(-40, 20, 0))
 .key(0.50, root_pos=(0, -1.0, 0), rightArm=(-60, 4, 0), rightItem=(96, 0, 0), leftArm=(-66, 30, 0),
      body=(6, 0, 0), rightLeg=(8, 0, 0), leftLeg=(-12, 0, 0)))

# ============================================================================================== staff
# 1st blow: a short two-handed jab with the staff's head, the off hand pushing the shaft
(motion("st_jab", 0.4, impact=0.15, fp=0.6, note="a short two-handed jab with the staff's head")
 .key(0.07, rightArm=(-50, 14, 4), rightItem=(80, 0, 0), leftArm=(-40, 30, 0), body=(0, 14, 0), head=(0, -10, 0))
 .key(0.15, root_pos=(0, 0, -1.5), rightArm=(-86, -6, 0), rightItem=(96, 0, 0), leftArm=(-80, 24, 0),
      body=(6, -8, 0), head=(0, 6, 0), leftLeg=(-14, 0, 0), rightLeg=(8, 0, 0))
 .key(0.24, root_pos=(0, 0, -1.5), rightArm=(-84, -8, 0), rightItem=(98, 0, 0), leftArm=(-78, 26, 0),
      body=(6, -8, 0), head=(0, 6, 0), leftLeg=(-12, 0, 0), rightLeg=(6, 0, 0)))

# 2nd blow: the staff twirled once at the right side and brought round in a strike across, the off hand flung out
(motion("st_twirl_strike", 0.56, impact=0.3, note="a twirl at the side into a strike across, off hand flung out")
 .key(0, rightItem=(-360, 0, 0))  # a full turn back from rest (the same pose), so the twirl ends at rest
 .key(0.08, rightArm=(-70, 40, 16), rightItem=(-300, 0, 0), leftArm=(-20, 0, -20), body=(0, 22, 0), head=(0, -14, 0))
 .key(0.18, rightArm=(-90, 50, 20), rightItem=(-140, 0, 0), leftArm=(-24, 0, -30), body=(0, 30, 0),
      head=(0, -18, 0))
 .key(0.30, rightArm=(-96, -56, 0), rightItem=(90, 0, 20), leftArm=(-70, 0, -60), body=(4, -34, 0),
      head=(0, 18, 0), leftLeg=(-12, 0, 0), rightLeg=(8, 0, 0))
 .key(0.40, rightArm=(-92, -62, 0), rightItem=(96, 0, 22), leftArm=(-66, 0, -58), body=(4, -36, 0),
      head=(0, 20, 0), leftLeg=(-10, 0, 0), rightLeg=(6, 0, 0)))

# finisher, Arcane Burst: the staff raised high in both hands, then brought down and planted, the body bowed over it
(motion("st_arcane_burst", 0.74, impact=0.38, fp=0.45, note="Arcane Burst: raised high, then brought down and planted")
 .key(0.16, root_pos=(0, 0.4, 0), rightArm=(-176, 6, 6), rightItem=(-10, 0, 0), leftArm=(-170, -14, -8),
      body=(-8, 0, 0), head=(-24, 0, 0))
 .key(0.24, root_pos=(0, 0.4, 0), rightArm=(-180, 6, 6), rightItem=(-14, 0, 0), leftArm=(-172, -14, -8),
      body=(-10, 0, 0), head=(-26, 0, 0))
 .key(0.38, root_pos=(0, -2.4, -1), rightArm=(-60, 4, 0), rightItem=(-40, 0, 0), leftArm=(-58, 30, 0),
      body=(24, 0, 0), head=(10, 0, 0), rightLeg=(-10, 0, 0), leftLeg=(14, 0, 0))
 .key(0.54, root_pos=(0, -2.2, -1), rightArm=(-58, 4, 0), rightItem=(-40, 0, 0), leftArm=(-56, 30, 0),
      body=(22, 0, 0), head=(8, 0, 0), rightLeg=(-10, 0, 0), leftLeg=(14, 0, 0)))

# art: the battle-mage's cast - the staff held up before the body, the off hand drawing the sign, then thrust out
(motion("st_cast", 1.1, impact=0.66, note="art: a sign traced with the off hand, the staff thrust out to cast")
 .key(0.18, rightArm=(-110, 10, 8), rightItem=(-20, 0, 0), leftArm=(-100, 30, 0), body=(0, 10, 0), head=(-4, 0, 0))
 .key(0.32, rightArm=(-112, 10, 8), rightItem=(-20, 0, 0), leftArm=(-130, -10, -20), body=(0, 6, 0),
      head=(-8, 0, 0))
 .key(0.46, rightArm=(-110, 12, 8), rightItem=(-20, 0, 0), leftArm=(-80, 40, -10), body=(0, 14, 0),
      head=(-4, -6, 0))
 .key(0.56, root_pos=(0, -0.4, 1), rightArm=(-60, 30, 10), rightItem=(40, 0, 0), leftArm=(-40, 0, -20),
      body=(0, 22, 0), head=(0, -14, 0))
 .key(0.66, root_pos=(0, -0.8, -2), rightArm=(-100, -4, 0), rightItem=(90, 0, 0), leftArm=(-96, 0, -30),
      body=(8, -10, 0), head=(-4, 6, 0), leftLeg=(-16, 0, 0), rightLeg=(10, 0, 0))
 .key(0.86, root_pos=(0, -0.8, -2), rightArm=(-98, -6, 0), rightItem=(92, 0, 0), leftArm=(-94, 0, -30),
      body=(8, -10, 0), head=(-4, 6, 0), leftLeg=(-14, 0, 0), rightLeg=(8, 0, 0)))

# awakening: the staff raised upright overhead, the off hand open to the sky, then held while power gathers
(motion("st_awaken", 1.0, impact=0.55, note="awakening: the staff raised overhead, the off hand open to the sky")
 .hold(0.22, 0.38, rightArm=(-90, 0, 0), rightItem=(-90, 0, 0), leftArm=(-70, 30, 0), head=(6, 0, 0))
 .hold(0.55, 0.84, root_pos=(0, 0.3, 0), rightArm=(-170, 0, 10), rightItem=(-10, 0, 0), leftArm=(-140, 0, -40),
       head=(-26, 0, 0), body=(-6, 0, 0)))

# parry: the shaft brought up crosswise before the body in both hands, then a short shove
(motion("st_parry", 0.45, impact=0.06, note="the shaft brought crosswise to block, then a shove")
 .hold(0.06, 0.16, rightArm=(-90, -14, 0), rightItem=(90, 0, 80), leftArm=(-90, 30, 0), body=(-4, -8, 0))
 .key(0.26, rightArm=(-80, 0, 0), rightItem=(90, 0, 70), leftArm=(-80, 24, 0), body=(6, 0, 0),
      root_pos=(0, 0, -1.5)))

# draw: the staff twirled once before the body and planted upright at the side, the off hand raised
(motion("st_draw", 0.72, impact=0.48, fp=0.45, note="a twirl before the body into a planted stance")
 .key(0, rightItem=(-360, 0, 0))  # a full turn back from rest (the same pose), so the twirl ends at rest
 .key(0.14, rightArm=(-80, 10, 6), rightItem=(-300, 0, 0), leftArm=(-20, 0, -10))
 .key(0.28, rightArm=(-90, 4, 6), rightItem=(-160, 0, 0), leftArm=(-30, 0, -14))
 .key(0.40, rightArm=(-70, 10, 8), rightItem=(-30, 0, 0), leftArm=(-40, 0, -20))
 .key(0.48, root_pos=(0, -0.6, 0), rightArm=(-36, 10, 6), rightItem=(-30, 0, 0), leftArm=(-60, 0, -24),
      head=(4, 0, 0))
 .key(0.60, root_pos=(0, -0.3, 0), rightArm=(-34, 10, 6), rightItem=(-26, 0, 0), leftArm=(-50, 0, -22)))

MOVES = {
    "polearm": {"combo": ["pl_thrust", "pl_low_sweep"], "finisher": "pl_piercing_thrust", "art": "pl_twirl",
                "awaken": "pl_awaken", "parry": "pl_parry", "draw": "pl_draw"},
    "staff": {"combo": ["st_jab", "st_twirl_strike"], "finisher": "st_arcane_burst", "art": "st_cast",
              "awaken": "st_awaken", "parry": "st_parry", "draw": "st_draw"},
}
