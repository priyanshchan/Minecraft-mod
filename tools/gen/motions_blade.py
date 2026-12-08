"""v11.5: the blade's moveset (swords, katanas, sabres) - the reference set for the motion system (motions.py).

A one-handed fencer's style: quick diagonal cuts that flow into each other, the wrist turning so the edge leads,
a wide crescent to finish, and a crouched draw-cut for the art.
"""
from motions import Motion

MOTIONS = []


def motion(*a, **k):
    m = Motion(*a, **k)
    MOTIONS.append(m)
    return m


# 1st blow: a diagonal cut down from over the right shoulder, the body turning into it, the edge leading
(motion("blade_cut_down", 0.42, impact=0.17, note="diagonal cut from over the right shoulder")
 .key(0.08, rightArm=(-160, 26, 18), rightItem=(-30, 0, 0), leftArm=(-12, 0, -10), body=(0, 20, 0),
      head=(0, -10, 0))
 .key(0.17, rightArm=(-76, -42, -4), rightItem=(100, 0, 10), leftArm=(16, 0, -16), body=(6, -26, 0), head=(0, 8, 0),
      rightLeg=(-12, 0, 0), leftLeg=(10, 0, 0))
 .key(0.26, rightArm=(-46, -52, 0), rightItem=(108, 0, 14), leftArm=(14, 0, -14), body=(8, -30, 0),
      head=(0, 10, 0), rightLeg=(-10, 0, 0), leftLeg=(8, 0, 0)))

# 2nd blow: the blade comes back rising, a backhand from the left hip up past the right shoulder
(motion("blade_cut_rising", 0.42, impact=0.17, note="rising backhand from the left hip")
 .key(0.08, rightArm=(-22, -64, -14), rightItem=(70, 0, 20), leftArm=(-20, 0, -14), body=(4, -30, 0),
      head=(0, 10, 0))
 .key(0.17, rightArm=(-124, 38, 24), rightItem=(-8, 0, -20), leftArm=(10, 0, -22), body=(-6, 22, 0),
      head=(-6, -8, 0), rightLeg=(8, 0, 0), leftLeg=(-10, 0, 0))
 .key(0.26, rightArm=(-148, 44, 28), rightItem=(-28, 0, -20), leftArm=(8, 0, -20), body=(-6, 26, 0),
      head=(-8, -10, 0)))

# finisher, Crescent Cut: low and wound back, then one wide level sweep through everything in front
(motion("blade_crescent", 0.62, impact=0.27, note="Crescent Cut: a wide level sweep")
 .key(0.14, root_pos=(0, -1.6, 0), rightArm=(-80, 72, 40), rightItem=(96, 0, -20), leftArm=(-34, 0, -30),
      body=(10, 46, 0), head=(0, -24, 0), rightLeg=(-18, 0, 0), leftLeg=(16, 0, 0))
 .key(0.27, root_pos=(0, -1.2, -2), rightArm=(-90, -70, 0), rightItem=(100, 0, 0), leftArm=(-20, 0, -48),
      body=(6, -50, 0), head=(0, 20, 0), rightLeg=(-22, 0, 0), leftLeg=(18, 0, 0))
 .key(0.40, root_pos=(0, -0.8, -2), rightArm=(-82, -80, -6), rightItem=(102, 0, 10), leftArm=(-16, 0, -44),
      body=(6, -54, 0), head=(0, 22, 0), rightLeg=(-18, 0, 0), leftLeg=(14, 0, 0)))

# art: the draw-cut - crouched, hand at the hip, a beat of stillness, then the blade flashes out across the body
(motion("blade_iai", 0.72, impact=0.31, note="art: a crouched draw-cut")
 .key(0.14, root_pos=(0, -2.2, 0), rightArm=(-22, -70, -10), rightItem=(80, 0, 30), leftArm=(-28, -28, -8),
      body=(12, -34, 0), head=(4, 24, 0), rightLeg=(-26, 0, 0), leftLeg=(22, 0, 0))
 .hold(0.20, 0.25, root_pos=(0, -2.3, 0), rightArm=(-24, -72, -10), rightItem=(80, 0, 30), leftArm=(-30, -30, -8),
       body=(13, -36, 0), head=(4, 26, 0), rightLeg=(-27, 0, 0), leftLeg=(23, 0, 0))
 .key(0.31, root_pos=(0, -1.6, -3), rightArm=(-96, 80, 10), rightItem=(100, 0, -10), leftArm=(20, 0, -24),
      body=(6, 40, 0), head=(0, -20, 0), rightLeg=(-30, 0, 0), leftLeg=(24, 0, 0))
 .key(0.48, root_pos=(0, -1.2, -3), rightArm=(-92, 84, 12), rightItem=(100, 0, -10), leftArm=(18, 0, -22),
      body=(6, 42, 0), head=(0, -22, 0), rightLeg=(-26, 0, 0), leftLeg=(20, 0, 0)))

# awakening: the blade raised upright before the face, the off hand laid along it, then lifted high
(motion("blade_awaken", 1.0, impact=0.55, note="awakening: blade before the face, then raised high")
 .hold(0.25, 0.40, rightArm=(-100, 10, 0), rightItem=(-20, 0, 0), leftArm=(-62, -32, 0), head=(6, 0, 0),
       body=(4, 0, 0))
 .hold(0.55, 0.82, rightArm=(-176, 0, 10), rightItem=(0, 0, 0), leftArm=(-20, 0, -40), head=(-26, 0, 0),
       body=(-6, 0, 0)))

# parry: the blade snapped level across the body to meet the blow, then thrown out in the riposte
(motion("blade_parry", 0.45, impact=0.06, note="parry and riposte")
 .hold(0.06, 0.16, rightArm=(-86, -40, 0), rightItem=(90, 0, 70), leftArm=(-20, 0, -16), body=(0, -20, 0))
 .key(0.26, rightArm=(-80, 40, 10), rightItem=(100, 0, 0), leftArm=(10, 0, -12), body=(0, 18, 0)))

# draw: taken from the left hip, swept up in an arc and flicked down to guard
(motion("blade_draw", 0.62, impact=0.3, fp=0.45, note="drawn from the hip, an arc, then to guard")
 .key(0.14, rightArm=(-50, -52, -10), rightItem=(70, 0, 30), body=(0, -20, 0), head=(0, 8, 0))
 .key(0.30, rightArm=(-128, 18, 22), rightItem=(-20, 0, 0), body=(0, 8, 0), head=(-6, -4, 0))
 .key(0.44, rightArm=(-40, 8, 8), rightItem=(24, 0, 0), body=(0, 4, 0)))

MOVES = {
    "blade": {"combo": ["blade_cut_down", "blade_cut_rising"], "finisher": "blade_crescent", "art": "blade_iai",
              "awaken": "blade_awaken", "parry": "blade_parry", "draw": "blade_draw"},
}
