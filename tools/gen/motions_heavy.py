"""v11.5: the two-handed heavy movesets - the greatsword and the heavy kind (maces, hammers, mauls, clubs).

Greatsword: weighty, both hands on the grip, the hips driving every blow - big wind-ups, an overhead chop and a
horizontal sweep back, a full spin to finish (Cleaving Arc).
Heavy: slow and crushing - heaving blows that end in a crouch on impact, a rising backhand and an overhead slam,
and a leaping ground slam to finish (Earthbreaker).
"""
from motions import Motion

MOTIONS = []


def motion(*a, **k):
    m = Motion(*a, **k)
    MOTIONS.append(m)
    return m


# =============================================================================================== greatsword
# 1st blow: both hands raise the blade high over the head, then the whole body chops it straight down
(motion("gs_overhead_chop", 0.56, impact=0.23, fp=0.4, note="two-handed overhead chop")
 .key(0.12, root_pos=(0, 0.4, 1), rightArm=(-168, 8, 6), leftArm=(-166, 30, 0), rightItem=(-50, 0, 0),
      body=(-12, 8, 0), head=(-14, 0, 0), rightLeg=(4, 0, 0), leftLeg=(-4, 0, 0))
 .key(0.23, root_pos=(0, -1.8, -2), rightArm=(-62, 4, 0), leftArm=(-64, 30, 0), rightItem=(112, 0, 0),
      body=(24, 0, 0), head=(4, 0, 0), rightLeg=(-22, 0, 0), leftLeg=(16, 0, 0))
 .key(0.33, root_pos=(0, -2.0, -2), rightArm=(-50, 4, 0), leftArm=(-52, 30, 0), rightItem=(120, 0, 0),
      body=(26, 0, 0), head=(6, 0, 0), rightLeg=(-22, 0, 0), leftLeg=(16, 0, 0)))

# 2nd blow: the hips wind round to the left, then the blade is dragged back in a level sweep out to the right
(motion("gs_sweep_back", 0.56, impact=0.24, fp=0.4, note="level two-handed sweep back to the right")
 .key(0.12, root_pos=(0, -1.0, 0), rightArm=(-78, -62, -6), leftArm=(-70, -22, 0), rightItem=(125, 0, 20),
      body=(8, -44, 0), head=(0, 28, 0), rightLeg=(-10, 0, 0), leftLeg=(10, 0, 0))
 .key(0.24, root_pos=(0, -1.4, -1.5), rightArm=(-88, 52, 0), leftArm=(-82, 64, 0), rightItem=(125, 0, -30),
      body=(8, 40, 0), head=(0, -24, 0), rightLeg=(10, 0, 0), leftLeg=(-14, 0, 0))
 .key(0.34, root_pos=(0, -1.2, -1.5), rightArm=(-84, 62, 2), leftArm=(-78, 72, 0), rightItem=(125, 0, -32),
      body=(8, 46, 0), head=(0, -28, 0), rightLeg=(10, 0, 0), leftLeg=(-14, 0, 0)))

# finisher, Cleaving Arc: coiled to the right, then a full turn on the spot with the blade held out level, the
# whole figure spinning round; the fighter then pivots back to face the front
(motion("gs_cleaving_arc", 0.86, impact=0.42, fp=0.3, note="Cleaving Arc: a full spin, the blade level")
 .key(0.16, root_pos=(0, -1.8, 0), root=(0, 30, 0), rightArm=(-84, 70, 0), leftArm=(-70, 84, 0),
      rightItem=(125, 0, -32), body=(10, 50, 0), head=(0, -30, 0), rightLeg=(-14, 0, 0), leftLeg=(14, 0, 0))
 .key(0.30, root_pos=(0, -1.4, 0), root=(0, -60, 0), rightArm=(-88, 0, 0), leftArm=(-82, 26, 0),
      rightItem=(128, 0, 0), body=(6, 0, 0), head=(0, 0, 0), rightLeg=(-10, 0, 0), leftLeg=(10, 0, 0))
 .key(0.42, root_pos=(0, -1.6, 0), root=(0, -150, 0), rightArm=(-88, -40, 0), leftArm=(-80, -10, 0),
      rightItem=(126, 0, 14), body=(6, -30, 0), head=(0, 10, 0), rightLeg=(-10, 0, 0), leftLeg=(10, 0, 0))
 .key(0.54, root_pos=(0, -1.6, 0), root=(0, -200, 0), rightArm=(-80, -70, -6), leftArm=(-66, -36, 0),
      rightItem=(125, 0, 20), body=(8, -50, 0), head=(0, 24, 0), rightLeg=(-12, 0, 0), leftLeg=(12, 0, 0))
 .key(0.68, root_pos=(0, -0.8, 0), root=(0, -110, 0), rightArm=(-40, -30, 6), leftArm=(-36, 0, 0),
      rightItem=(50, 0, 8), body=(6, -20, 0), head=(0, 10, 0)))

# art (generic): the blade heaved up over the right shoulder, a held breath, then a vast diagonal cleave down to
# the left as the fighter steps in - a great cut through everything in front
(motion("gs_great_cleave", 1.1, impact=0.6, fp=0.35, note="art: a held wind-up, then a vast stepping cleave")
 .key(0.22, root_pos=(0, -0.6, 1.5), rightArm=(-160, 34, 10), leftArm=(-150, 54, 0), rightItem=(40, 0, -10),
      body=(-10, 40, 0), head=(-10, -20, 0), rightLeg=(10, 0, 0), leftLeg=(-8, 0, 0))
 .hold(0.36, 0.48, root_pos=(0, -0.9, 1.6), rightArm=(-166, 30, 10), leftArm=(-156, 50, 0),
       rightItem=(84, 0, -10), body=(-12, 46, 0), head=(-12, -24, 0), rightLeg=(12, 0, 0), leftLeg=(-10, 0, 0))
 .key(0.6, root_pos=(0, -2.6, -4), rightArm=(-50, -50, -6), leftArm=(-44, -14, 0), rightItem=(112, 0, 20),
      body=(26, -40, 0), head=(6, 20, 0), rightLeg=(-34, 0, 0), leftLeg=(26, 0, 0))
 .key(0.8, root_pos=(0, -2.6, -4), rightArm=(-36, -58, -6), leftArm=(-32, -20, 0), rightItem=(118, 0, 22),
      body=(28, -44, 0), head=(6, 22, 0), rightLeg=(-34, 0, 0), leftLeg=(26, 0, 0)))

# awakening: the blade planted point-down before the fighter, both hands on the pommel and head bowed, then
# heaved upright over the head in both hands
(motion("gs_awaken", 1.05, impact=0.62, fp=0.4, note="awakening: blade planted, then raised high in both hands")
 .hold(0.24, 0.42, root_pos=(0, -0.6, 0), rightArm=(-40, 14, 0), leftArm=(-40, 36, 0), rightItem=(160, 0, 0),
       body=(8, 0, 0), head=(26, 0, 0))
 .hold(0.62, 0.86, root_pos=(0, 0.4, 0), rightArm=(-174, 8, 0), leftArm=(-172, 28, 0), rightItem=(132, 0, 0),
       body=(-8, 0, 0), head=(-24, 0, 0)))

# parry: the blade swung upright before the body, the off hand braced against the flat, then shoved out
(motion("gs_parry", 0.46, impact=0.07, fp=0.45, note="parry: blade upright before the body, then a shove")
 .hold(0.07, 0.18, root_pos=(0, -1.2, 0.6), rightArm=(-70, -14, 0), leftArm=(-80, 30, 0), rightItem=(-10, 0, 30),
       body=(-4, -8, 0), head=(4, 0, 0), rightLeg=(-8, 0, 0), leftLeg=(8, 0, 0))
 .key(0.28, root_pos=(0, -0.8, -1.5), rightArm=(-84, 6, 0), leftArm=(-88, 34, 0), rightItem=(40, 0, 10),
      body=(12, 6, 0), rightLeg=(-16, 0, 0), leftLeg=(12, 0, 0)))

# draw: hauled up over the right shoulder from the back, swung over and brought down into a two-handed guard
(motion("gs_draw", 0.76, impact=0.4, fp=0.4, note="hauled off the back, over the shoulder, down to guard")
 .key(0.16, rightArm=(-170, 30, 14), rightItem=(-80, 0, 0), body=(-4, 16, 0), head=(0, -10, 0))
 .key(0.30, rightArm=(-150, 10, 4), leftArm=(-120, 30, 0), rightItem=(-20, 0, 0), body=(-6, 6, 0))
 .key(0.42, root_pos=(0, -0.8, 0), rightArm=(-56, 10, 0), leftArm=(-56, 32, 0), rightItem=(46, 0, 0),
      body=(6, 0, 0), rightLeg=(-10, 0, 0), leftLeg=(8, 0, 0))
 .key(0.58, root_pos=(0, -0.6, 0), rightArm=(-50, 10, 0), leftArm=(-50, 32, 0), rightItem=(40, 0, 0),
      body=(4, 0, 0)))


# =============================================================================================== heavy
# 1st blow: heaved up from low on the left in a rising backhand that ends high over the right shoulder
(motion("hv_rising_heave", 0.58, impact=0.25, fp=0.4, note="rising two-handed backhand from the left hip")
 .key(0.14, root_pos=(0, -2.0, 0), rightArm=(-24, -50, -10), leftArm=(-22, -10, 0), rightItem=(50, 0, 30),
      body=(18, -40, 0), head=(0, 24, 0), rightLeg=(-12, 0, 0), leftLeg=(12, 0, 0))
 .key(0.25, root_pos=(0, -0.4, -1), rightArm=(-100, 40, 10), leftArm=(-94, 64, 0), rightItem=(110, 0, -20),
      body=(-10, 34, 0), head=(-10, -16, 0), rightLeg=(8, 0, 0), leftLeg=(-12, 0, 0))
 .key(0.36, root_pos=(0, -0.4, -1), rightArm=(-136, 46, 14), leftArm=(-128, 70, 0), rightItem=(80, 0, -20),
      body=(-12, 38, 0), head=(-12, -18, 0), rightLeg=(8, 0, 0), leftLeg=(-12, 0, 0)))

# 2nd blow: hauled back over the head, then brought down in a crushing slam, the knees buckling on impact
(motion("hv_overhead_slam", 0.62, impact=0.28, fp=0.4, note="overhead slam, a crouch on impact")
 .key(0.15, root_pos=(0, 0.6, 1), rightArm=(-176, 10, 4), leftArm=(-174, 30, 0), rightItem=(-70, 0, 0),
      body=(-16, 0, 0), head=(-14, 0, 0))
 .key(0.28, root_pos=(0, -3.2, -1.5), rightArm=(-38, 8, 0), leftArm=(-40, 30, 0), rightItem=(110, 0, 0),
      body=(34, 0, 0), head=(10, 0, 0), rightLeg=(-26, 0, 0), leftLeg=(20, 0, 0))
 .key(0.42, root_pos=(0, -3.4, -1.5), rightArm=(-34, 8, 0), leftArm=(-36, 30, 0), rightItem=(114, 0, 0),
      body=(36, 0, 0), head=(12, 0, 0), rightLeg=(-26, 0, 0), leftLeg=(20, 0, 0)))

# finisher, Earthbreaker: a deep crouch, a leap with the weapon heaved over the head, then down with it into the
# ground in a shockwave slam
(motion("hv_earthbreaker", 0.88, impact=0.52, fp=0.3, note="Earthbreaker: a leap into a ground slam")
 .key(0.16, root_pos=(0, -3.6, 0), rightArm=(-10, 10, 10), leftArm=(-8, 30, 0), rightItem=(40, 0, 0),
      body=(28, 0, 0), head=(-8, 0, 0), rightLeg=(-30, 0, 0), leftLeg=(-30, 0, 0))
 .key(0.34, root_pos=(0, 5.0, -1), rightArm=(-178, 6, 4), leftArm=(-176, 26, 0), rightItem=(-80, 0, 0),
      body=(-18, 0, 0), head=(-16, 0, 0), rightLeg=(-20, 0, 0), leftLeg=(14, 0, 0))
 .key(0.52, root_pos=(0, -4.0, -2.5), rightArm=(-30, 8, 0), leftArm=(-32, 30, 0), rightItem=(114, 0, 0),
      body=(40, 0, 0), head=(14, 0, 0), rightLeg=(-34, 0, 0), leftLeg=(26, 0, 0))
 .key(0.7, root_pos=(0, -4.0, -2.5), rightArm=(-26, 8, 0), leftArm=(-28, 30, 0), rightItem=(118, 0, 0),
      body=(40, 0, 0), head=(14, 0, 0), rightLeg=(-34, 0, 0), leftLeg=(26, 0, 0)))

# art (generic): the weapon swung back and round in a great circle over the right shoulder, a held beat at the
# top, then a stamping, crushing slam into the ground - the quake
(motion("hv_quake", 1.2, impact=0.68, fp=0.3, note="art: a circling heave over the shoulder into a quake slam")
 .key(0.2, root_pos=(0, -1.6, 1), rightArm=(10, 30, 16), leftArm=(-10, 40, 0), rightItem=(60, 0, -10),
      body=(14, 36, 0), head=(0, -20, 0), rightLeg=(-6, 0, 0), leftLeg=(6, 0, 0))
 .key(0.4, root_pos=(0, 0.4, 1), rightArm=(-160, 40, 16), leftArm=(-150, 60, 0), rightItem=(-60, 0, -10),
      body=(-14, 30, 0), head=(-14, -16, 0), rightLeg=(14, 0, 0), leftLeg=(-24, 0, 0))
 .hold(0.48, 0.56, root_pos=(0, 0.8, 1), rightArm=(-178, 20, 8), leftArm=(-174, 40, 0), rightItem=(-80, 0, 0),
       body=(-18, 14, 0), head=(-18, -8, 0), rightLeg=(16, 0, 0), leftLeg=(-36, 0, 0))
 .key(0.68, root_pos=(0, -4.2, -2.5), rightArm=(-28, 6, 0), leftArm=(-30, 28, 0), rightItem=(114, 0, 0),
      body=(42, 0, 0), head=(14, 0, 0), rightLeg=(28, 0, 0), leftLeg=(-40, 0, 0))
 .key(0.94, root_pos=(0, -4.2, -2.5), rightArm=(-24, 6, 0), leftArm=(-26, 28, 0), rightItem=(118, 0, 0),
      body=(42, 0, 0), head=(12, 0, 0), rightLeg=(28, 0, 0), leftLeg=(-40, 0, 0)))

# awakening: the head of the weapon rested on the ground, both hands on the haft and head bowed, then heaved up
# high over the head as the fighter straightens
(motion("hv_awaken", 1.05, impact=0.64, fp=0.3, note="awakening: weapon grounded, then heaved high")
 .hold(0.24, 0.44, root_pos=(0, -1.0, 0), rightArm=(-30, 10, 0), leftArm=(-34, 32, 0), rightItem=(70, 0, 0),
       body=(14, 0, 0), head=(26, 0, 0), rightLeg=(-8, 0, 0), leftLeg=(8, 0, 0))
 .hold(0.64, 0.88, root_pos=(0, 0.6, 0), rightArm=(-176, 8, 0), leftArm=(-174, 28, 0), rightItem=(130, 0, 0),
       body=(-10, 0, 0), head=(-24, 0, 0)))

# parry: the haft taken crosswise in both hands to catch the blow, then a short heave forward to throw it off
(motion("hv_parry", 0.46, impact=0.07, fp=0.45, note="parry: haft crosswise, then a heave")
 .hold(0.07, 0.18, root_pos=(0, -1.6, 0.8), rightArm=(-90, -20, 0), leftArm=(-90, 30, 0), rightItem=(90, 0, 80),
       body=(-4, 0, 0), head=(6, 0, 0), rightLeg=(-10, 0, 0), leftLeg=(10, 0, 0))
 .key(0.28, root_pos=(0, -1.0, -1.5), rightArm=(-104, -10, 0), leftArm=(-104, 34, 0), rightItem=(90, 0, 60),
      body=(14, 0, 0), rightLeg=(-16, 0, 0), leftLeg=(12, 0, 0)))

# draw: hefted up from low behind onto the right shoulder, then lowered into a two-handed guard
(motion("hv_draw", 0.74, impact=0.38, fp=0.3, note="hefted onto the shoulder, then to a two-handed guard")
 .key(0.18, root_pos=(0, -0.8, 0), rightArm=(30, 20, 14), rightItem=(30, 0, 0), body=(10, 20, 0), head=(0, -10, 0))
 .hold(0.32, 0.42, rightArm=(-130, 20, 0), rightItem=(10, 0, 0), body=(-4, 10, 0), head=(0, -6, 0))
 .key(0.58, root_pos=(0, -0.8, 0), rightArm=(-40, 10, 0), leftArm=(-42, 32, 0), rightItem=(40, 0, 0),
      body=(6, 0, 0)))


MOVES = {
    "greatsword": {"combo": ["gs_overhead_chop", "gs_sweep_back"], "finisher": "gs_cleaving_arc",
                   "art": "gs_great_cleave", "awaken": "gs_awaken", "parry": "gs_parry", "draw": "gs_draw"},
    "heavy": {"combo": ["hv_rising_heave", "hv_overhead_slam"], "finisher": "hv_earthbreaker", "art": "hv_quake",
              "awaken": "hv_awaken", "parry": "hv_parry", "draw": "hv_draw"},
}
