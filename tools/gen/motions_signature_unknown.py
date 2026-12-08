"""v11.5: signature motions of the four unknown-tier weapons, the add-on's mightiest (motions.py).

Each overrides its kind's art, awakening and finisher with motions of its own, longer and grander than any kind's:
slow, heavy anticipation, a held moment of gathered power, one tremendous blow and a long follow-through.

    ragnarok_blade    End of Days: raised high in both hands, a gathering, then one cleave through the world
    world_tree_staff  Roots of All Worlds: the staff whirled overhead, driven into the earth, the caster rising
    genesis_hammer    Genesis: a leap with the hammer overhead and a world-shaking slam, crouched on landing
    gungnir           Never-Missing Throw: a long wind-up, a whole-body hurl, the follow-through, the catch
"""
from motions import Motion

MOTIONS = []


def motion(*a, **k):
    m = Motion(*a, **k)
    MOTIONS.append(m)
    return m


# ============================================================================ Ragnarok Blade (greatsword)
# art, End of Days: the blade dropped low and back as the wielder gathers, swept up and raised high in both hands
# over the head, a held breath of power with the blade quivering, then one tremendous cleave that tears down
# through the world and ends low before the feet, the body following through, held, then rising.
(motion("sig_ragnarok_end_of_days", 2.1, impact=1.06, fp=0.32,
        note="End of Days: raised high, a gathering, one tremendous cleave ending low")
 # gathering: sinks, the blade drawn down and back past the right hip
 .key(0.30, root_pos=(0, -2.0, 1.5), rightArm=(46, 26, 8), rightItem=(140, 0, -10), leftArm=(30, 40, 0),
      body=(14, 36, 0), head=(4, -24, 0), rightLeg=(14, 0, 0), leftLeg=(-18, 0, 0))
 # swept up through the right and raised high in both hands, the body rising and arching
 .key(0.62, root_pos=(0, 0.6, 1.0), rightArm=(-168, -12, 4), rightItem=(80, 0, 0), leftArm=(-178, 24, 6),
      body=(-12, 10, 0), head=(-20, -4, 0), rightLeg=(8, 0, 0), leftLeg=(-14, 0, 0))
 # the gathering: drawn still further back, the blade quivering behind the head
 .key(0.74, root_pos=(0, 0.9, 1.2), rightArm=(-182, -10, 4), rightItem=(66, 0, 0), leftArm=(-190, 22, 6),
      body=(-18, 6, 0), head=(-24, 0, 0), rightLeg=(10, 0, 0), leftLeg=(-16, 0, 0))
 .key(0.82, root_pos=(0, 1.0, 1.3), rightArm=(-186, -10, 3), rightItem=(60, 0, 0), leftArm=(-194, 22, 5),
      body=(-20, 6, 0), head=(-25, 0, 0), rightLeg=(10, 0, 0), leftLeg=(-16, 0, 0))
 .key(0.90, root_pos=(0, 1.1, 1.4), rightArm=(-189, -10, 4), rightItem=(56, 0, 0), leftArm=(-197, 22, 6),
      body=(-22, 6, 0), head=(-26, 0, 0), rightLeg=(11, 0, 0), leftLeg=(-17, 0, 0))
 # the cleave: the whole body hurled down after the blade
 .key(0.98, root_pos=(0, -0.8, -2.0), rightArm=(-124, -14, 0), rightItem=(70, 0, 0), leftArm=(-132, 30, 0),
      body=(14, -4, 0), head=(-6, 0, 0), rightLeg=(-28, 0, 0), leftLeg=(22, 0, 0))
 .key(1.06, root_pos=(0, -3.2, -4.5), rightArm=(-48, -18, 0), rightItem=(76, 0, 0), leftArm=(-54, 38, 0),
      body=(40, -10, 0), head=(-26, 4, 0), rightLeg=(-46, 0, 0), leftLeg=(34, 0, 0))
 # follow-through: the blade carried on down past the knees, held low
 .key(1.18, root_pos=(0, -3.6, -5.0), rightArm=(-20, -22, 0), rightItem=(76, 0, 0), leftArm=(-26, 42, 0),
      body=(46, -14, 0), head=(-30, 6, 0), rightLeg=(-48, 0, 0), leftLeg=(36, 0, 0))
 .key(1.46, root_pos=(0, -3.4, -4.8), rightArm=(-18, -24, 0), rightItem=(76, 0, 0), leftArm=(-24, 42, 0),
      body=(44, -16, 0), head=(-28, 8, 0), rightLeg=(-46, 0, 0), leftLeg=(34, 0, 0))
 # rising slowly into a low guard
 .key(1.80, root_pos=(0, -1.0, -1.6), rightArm=(-40, -12, 0), rightItem=(80, 0, 0), leftArm=(-44, 30, 0),
      body=(12, -4, 0), head=(-6, 2, 0), rightLeg=(-14, 0, 0), leftLeg=(10, 0, 0)))

# finisher, Cleaving Arc: the blade carried round to the right, then a whirling turn of the whole body with the
# blade level and the arms flung out, sweeping all the way round through every foe; braced low, then turned back
# to face the front. (The turn unwinds within the motion: a motion that ended turned would blend back the long way.)
(motion("sig_ragnarok_finisher", 0.9, impact=0.42, fp=0.35, note="Cleaving Arc: a whirling turn, blade level all round")
 .key(0.14, root_pos=(0, -1.6, 0), root=(0, 50, 0), rightArm=(-80, 76, 30), rightItem=(112, 0, -20),
      leftArm=(-60, 50, 0), body=(10, 40, 0), head=(0, -30, 0), rightLeg=(-14, 0, 0), leftLeg=(14, 0, 0))
 .key(0.28, root_pos=(0, -1.4, 0), root=(0, -70, 0), rightArm=(-90, 56, 20), rightItem=(122, 0, 0),
      leftArm=(-40, 20, -30), body=(8, -6, 0), head=(0, 0, 0), rightLeg=(-16, 0, 0), leftLeg=(16, 0, 0))
 .key(0.42, root_pos=(0, -1.8, -1), root=(0, -170, 0), rightArm=(-90, 10, 8), rightItem=(122, 0, 0),
      leftArm=(-30, 10, -40), body=(8, -20, 0), head=(0, 6, 0), rightLeg=(-18, 0, 0), leftLeg=(18, 0, 0))
 .key(0.54, root_pos=(0, -2.2, -1), root=(0, -215, 0), rightArm=(-84, -48, 0), rightItem=(120, 0, 10),
      leftArm=(-24, 0, -40), body=(10, -32, 0), head=(0, 14, 0), rightLeg=(-22, 0, 0), leftLeg=(20, 0, 0))
 .key(0.62, root_pos=(0, -2.0, -1), root=(0, -225, 0), rightArm=(-78, -58, -4), rightItem=(118, 0, 12),
      leftArm=(-20, 0, -36), body=(10, -36, 0), head=(0, 16, 0), rightLeg=(-20, 0, 0), leftLeg=(18, 0, 0))
 .key(0.78, root_pos=(0, -0.8, 0), root=(0, -60, 0), rightArm=(-40, -20, 0), rightItem=(80, 0, 0),
      leftArm=(-36, 24, 0), body=(6, -8, 0), head=(0, 4, 0)))

# awakening: the blade planted point-down before the wielder, both hands on the pommel and the head bowed; then
# wrenched up out of the ground and thrust to the sky in both hands, rising onto the toes
(motion("sig_ragnarok_awaken", 1.3, impact=0.72, fp=0.4, note="awakening: planted and bowed, then raised to the sky")
 .key(0.18, root_pos=(0, -1.6, 0), rightArm=(-44, -16, 0), rightItem=(146, 0, 0), leftArm=(-48, 34, 0),
      body=(12, 0, 0), head=(26, 0, 0), rightLeg=(-10, 0, 0), leftLeg=(8, 0, 0))
 .hold(0.30, 0.50, root_pos=(0, -2.2, 0), rightArm=(-40, -18, 0), rightItem=(150, 0, 0), leftArm=(-44, 36, 0),
       body=(16, 0, 0), head=(34, 0, 0), rightLeg=(-12, 0, 0), leftLeg=(10, 0, 0))
 .key(0.72, root_pos=(0, 1.0, 0), rightArm=(-176, -10, 4), rightItem=(124, 0, 0), leftArm=(-184, 22, 4),
      body=(-12, 0, 0), head=(-34, 0, 0))
 .key(1.02, root_pos=(0, 1.0, 0), rightArm=(-178, -10, 4), rightItem=(126, 0, 0), leftArm=(-186, 22, 4),
      body=(-14, 0, 0), head=(-36, 0, 0)))

# ============================================================================ World Tree Staff (staff)
# art, Roots of All Worlds: the staff whirled level over the head, caught in both hands and raised high, driven
# down into the earth with the caster crouched over it as the roots burst, then the caster rising tall, arched
# back with the free arm flung open to the sky.
_ROOTS = motion("sig_worldtree_roots", 2.2, impact=1.02, fp=0.35,
                note="Roots of All Worlds: whirled, driven into the ground, the caster rising tall")
# the whirl: the arm raised, the staff laid level and spun round the arm twice
for i, (t, twist) in enumerate(((0.16, 0), (0.28, 180), (0.40, 360), (0.52, 540), (0.62, 720))):
    _ROOTS.key(t, rightArm=(-166, 4, 10), rightItem=(40, twist, 0), leftArm=(-30, 0, -36 - 4 * i),
               body=(-6, 10 - 8 * i, 0), head=(-18, 0, 0), root_pos=(0, 0.3 * i, 0))
(_ROOTS
 # caught in both hands, raised high and upright, point down, the caster on tiptoe
 .key(0.74, root_pos=(0, 1.6, 0.5), rightArm=(-172, -14, 0), rightItem=(144, 720, 0), leftArm=(-176, 26, 0),
      body=(-14, 0, 0), head=(-24, 0, 0), rightLeg=(4, 0, 0), leftLeg=(-4, 0, 0))
 .key(0.86, root_pos=(0, 1.8, 0.6), rightArm=(-178, -14, 0), rightItem=(152, 720, 0), leftArm=(-182, 26, 0),
      body=(-16, 0, 0), head=(-26, 0, 0), rightLeg=(4, 0, 0), leftLeg=(-4, 0, 0))
 # driven down into the earth before the feet
 .key(0.96, root_pos=(0, -1.6, -1.0), rightArm=(-80, -18, 0), rightItem=(18, 720, 0), leftArm=(-86, 30, 0),
      body=(20, 0, 0), head=(-8, 0, 0), rightLeg=(-24, 0, 0), leftLeg=(18, 0, 0))
 .key(1.02, root_pos=(0, -3.8, -1.6), rightArm=(-50, -18, 0), rightItem=(-30, 720, 0), leftArm=(-56, 32, 0),
      body=(36, 0, 0), head=(-14, 0, 0), rightLeg=(-40, 0, 0), leftLeg=(30, 0, 0))
 .key(1.30, root_pos=(0, -4.0, -1.6), rightArm=(-46, -18, 0), rightItem=(-34, 720, 0), leftArm=(-52, 32, 0),
      body=(38, 0, 0), head=(-12, 0, 0), rightLeg=(-42, 0, 0), leftLeg=(32, 0, 0))
 # the caster rises tall as the roots burst out, the staff lifted high, the other arm opened to the sky
 .key(1.56, root_pos=(0, 1.2, 0), rightArm=(-150, -6, 20), rightItem=(124, 720, 0), leftArm=(-30, 0, -125),
      body=(-16, 0, 0), head=(-30, 0, 0), rightLeg=(4, 0, 0), leftLeg=(-4, 0, 0))
 .key(1.86, root_pos=(0, 1.6, 0), rightArm=(-160, -6, 24), rightItem=(138, 720, 0), leftArm=(-34, 0, -135),
      body=(-20, 0, 0), head=(-34, 0, 0), rightLeg=(4, 0, 0), leftLeg=(-4, 0, 0))
 .key(2.2, rightItem=(0, 720, 0)))

# finisher, Arcane Burst: the staff whirled once round the arm at the shoulder, then thrust out with both hands
_BURST = motion("sig_worldtree_finisher", 0.8, impact=0.42, fp=0.4,
                note="Arcane Burst: a whirl at the shoulder, then a two-handed thrust")
(_BURST
 .key(0.10, rightArm=(-120, 30, 20), rightItem=(40, 0, 0), leftArm=(-30, 0, -30), body=(-4, 24, 0),
      head=(0, -12, 0))
 .key(0.22, rightArm=(-130, 30, 20), rightItem=(40, 200, 0), leftArm=(-40, 0, -30), body=(-6, 30, 0),
      head=(0, -16, 0), root_pos=(0, -1, 1))
 .key(0.32, rightArm=(-110, 20, 14), rightItem=(60, 360, 0), leftArm=(-70, 20, -10), body=(-4, 22, 0),
      head=(0, -10, 0), root_pos=(0, -1.4, 1.2))
 .key(0.42, root_pos=(0, -2.0, -4), rightArm=(-92, -16, 0), rightItem=(118, 360, 0), leftArm=(-94, 32, 0),
      body=(16, -6, 0), head=(-12, 2, 0), rightLeg=(-34, 0, 0), leftLeg=(26, 0, 0))
 .key(0.58, root_pos=(0, -1.8, -4), rightArm=(-90, -16, 0), rightItem=(118, 360, 0), leftArm=(-92, 32, 0),
      body=(16, -6, 0), head=(-12, 2, 0), rightLeg=(-32, 0, 0), leftLeg=(24, 0, 0))
 .key(0.8, rightItem=(0, 360, 0)))

# awakening: the staff held upright before the face in both hands, head bowed in prayer; then lifted high in the
# right hand as the caster rises, the left arm opened wide, face to the sky
(motion("sig_worldtree_awaken", 1.3, impact=0.72, fp=0.32, note="awakening: a prayer, then lifted high, arms open")
 .key(0.20, root_pos=(0, -1.4, 0), rightArm=(-70, -18, 0), rightItem=(-24, 0, 0), leftArm=(-74, 34, 0),
      body=(10, 0, 0), head=(24, 0, 0))
 .hold(0.30, 0.50, root_pos=(0, -1.8, 0), rightArm=(-72, -20, 0), rightItem=(-26, 0, 0), leftArm=(-76, 36, 0),
       body=(12, 0, 0), head=(30, 0, 0))
 .key(0.72, root_pos=(0, 1.6, 0), rightArm=(-174, 0, 8), rightItem=(140, 0, 0), leftArm=(-140, 0, -60),
      body=(-14, 0, 0), head=(-34, 0, 0))
 .key(1.04, root_pos=(0, 1.8, 0), rightArm=(-176, 0, 8), rightItem=(142, 0, 0), leftArm=(-146, 0, -64),
      body=(-16, 0, 0), head=(-36, 0, 0)))

# ============================================================================ Genesis Hammer (heavy)
# art, Genesis: a deep crouch with the hammer dragged low behind, a leap with the hammer swung up overhead, a held
# moment at the top, then the fall and a world-shaking slam into the ground before the feet - landing crouched
# over the haft as the ground breaks open and shudders, then slowly rising with the hammer onto the shoulder.
_GEN = motion("sig_genesis", 2.1, impact=1.04, fp=0.32,
              note="Genesis: a leap, the hammer overhead, a world-shaking slam, crouched on landing")
(_GEN
 # the crouch, the hammer dragged low behind
 .key(0.30, root_pos=(0, -3.4, 1.0), rightArm=(36, 10, 6), rightItem=(118, 0, 0), leftArm=(30, 36, 0),
      body=(30, 10, 0), head=(-24, 0, 0), rightLeg=(-30, 0, 0), leftLeg=(-30, 0, 0))
 # the leap, the hammer swung up over the head
 .key(0.56, root_pos=(0, 7.0, -1.0), rightArm=(-150, -10, 4), rightItem=(40, 0, 0), leftArm=(-156, 26, 4),
      body=(-14, 0, 0), head=(-22, 0, 0), rightLeg=(-40, 0, 0), leftLeg=(20, 0, 0))
 # the top: arched back, the hammer behind the head
 .key(0.72, root_pos=(0, 9.0, -1.6), rightArm=(-190, -10, 4), rightItem=(30, 0, 0), leftArm=(-196, 24, 4),
      body=(-24, 0, 0), head=(-26, 0, 0), rightLeg=(-56, 0, 0), leftLeg=(-10, 0, 0))
 .key(0.84, root_pos=(0, 8.6, -2.0), rightArm=(-194, -10, 4), rightItem=(26, 0, 0), leftArm=(-200, 24, 4),
      body=(-26, 0, 0), head=(-26, 0, 0), rightLeg=(-58, 0, 0), leftLeg=(-12, 0, 0))
 # the fall and the slam
 .key(0.96, root_pos=(0, 3.0, -3.0), rightArm=(-120, -14, 0), rightItem=(60, 0, 0), leftArm=(-126, 30, 0),
      body=(10, 0, 0), head=(-10, 0, 0), rightLeg=(-50, 0, 0), leftLeg=(10, 0, 0))
 .key(1.04, root_pos=(0, -4.6, -3.4), rightArm=(-44, -16, 0), rightItem=(96, 0, 0), leftArm=(-50, 34, 0),
      body=(44, 0, 0), head=(-30, 0, 0), rightLeg=(-60, 0, 0), leftLeg=(40, 0, 0)))
# crouched over the haft as the ground shudders
for i, t in enumerate((1.10, 1.16, 1.22, 1.28, 1.36, 1.46)):
    j = (0.7, -0.6, 0.5, -0.4, 0.2, 0.0)[i]
    _GEN.key(t, root_pos=(j, -4.8 + 0.1 * i, -3.4), rightArm=(-40, -16, 0), rightItem=(98, 0, 0),
             leftArm=(-46, 34, 0), body=(46, 0, j * 4), head=(-32, 0, 0), rightLeg=(-60, 0, 0), leftLeg=(40, 0, 0))
# rising, the hammer heaved up onto the right shoulder
_GEN.key(1.76, root_pos=(0, -1.0, -1.2), rightArm=(-130, 10, 6), rightItem=(0, 0, 0), leftArm=(-70, 30, 0),
         body=(4, 0, 0), head=(-4, 0, 0), rightLeg=(-14, 0, 0), leftLeg=(10, 0, 0))

# finisher, Earthbreaker: the hammer swung up behind and over in a full arc, both hands, brought down in a smash
# that drops the wielder to one knee
(motion("sig_genesis_finisher", 0.86, impact=0.42, fp=0.38, note="Earthbreaker: a full overhead arc, smash to the knee")
 .key(0.14, root_pos=(0, -1.0, 1.0), rightArm=(30, 14, 6), rightItem=(40, 0, 0), leftArm=(24, 36, 0),
      body=(10, 16, 0), head=(-8, -6, 0), rightLeg=(10, 0, 0), leftLeg=(-14, 0, 0))
 .key(0.30, root_pos=(0, 1.2, 0), rightArm=(-186, -10, 4), rightItem=(30, 0, 0), leftArm=(-192, 24, 4),
      body=(-20, 0, 0), head=(-20, 0, 0), rightLeg=(8, 0, 0), leftLeg=(-10, 0, 0))
 .key(0.42, root_pos=(0, -4.0, -2.4), rightArm=(-44, -16, 0), rightItem=(96, 0, 0), leftArm=(-50, 34, 0),
      body=(40, 0, 0), head=(-26, 0, 0), rightLeg=(-50, 0, 0), leftLeg=(46, 0, 0))
 .key(0.62, root_pos=(0, -4.2, -2.4), rightArm=(-40, -16, 0), rightItem=(98, 0, 0), leftArm=(-46, 34, 0),
      body=(42, 0, 0), head=(-28, 0, 0), rightLeg=(-50, 0, 0), leftLeg=(46, 0, 0)))

# awakening: crouched with the hammer gripped low in both hands, gathering; then thrust straight up to the sky in
# the right hand as the storm answers, the wielder rising onto the toes, the left fist flung out
(motion("sig_genesis_awaken", 1.3, impact=0.70, fp=0.4, note="awakening: gathering low, then raised to the storm")
 .key(0.20, root_pos=(0, -2.4, 0), rightArm=(-30, -16, 0), rightItem=(60, 0, 0), leftArm=(-34, 34, 0),
      body=(20, 0, 0), head=(14, 0, 0), rightLeg=(-16, 0, 0), leftLeg=(14, 0, 0))
 .hold(0.32, 0.48, root_pos=(0, -2.8, 0), rightArm=(-26, -16, 0), rightItem=(64, 0, 0), leftArm=(-30, 34, 0),
       body=(24, 0, 0), head=(18, 0, 0), rightLeg=(-18, 0, 0), leftLeg=(16, 0, 0))
 .key(0.70, root_pos=(0, 1.6, 0), rightArm=(-178, 0, 6), rightItem=(124, 0, 0), leftArm=(-20, 0, -64),
      body=(-16, 0, 0), head=(-36, 0, 0))
 .key(1.02, root_pos=(0, 1.8, 0), rightArm=(-180, 0, 6), rightItem=(126, 0, 0), leftArm=(-22, 0, -68),
      body=(-18, 0, 0), head=(-38, 0, 0)))

# ============================================================================ Gungnir (polearm)
# art, Never-Missing Throw: a long wind-up - stepping back, side-on, the spear cocked high behind the shoulder and
# the left hand sighting the foe - a held aim, then the spear hurled with the whole body, the follow-through held
# low and far forward; the wielder straightens, then raises the hand high to catch it as it returns.
(motion("sig_gungnir_throw", 2.2, impact=0.94, fp=0.32,
        note="Never-Missing Throw: wind-up, a whole-body hurl, follow-through, the catch")
 # the wind-up: back and side-on, the spear drawn up behind the shoulder, the left arm sighting the foe
 .key(0.34, root_pos=(0, -0.6, 2.0), rightArm=(-176, -10, 10), rightItem=(200, 0, 0), leftArm=(-80, -30, 0),
      body=(-8, 40, 0), head=(0, -36, 0), rightLeg=(14, 0, 0), leftLeg=(-22, 0, 0))
 .key(0.62, root_pos=(0, -1.0, 3.0), rightArm=(-196, -26, 14), rightItem=(236, 0, 0), leftArm=(-92, -44, 0),
      body=(-14, 54, 0), head=(0, -48, 0), rightLeg=(20, 0, 0), leftLeg=(-30, 0, 0))
 # the aim, held, drawn a hair further back
 .key(0.76, root_pos=(0, -1.2, 3.2), rightArm=(-200, -28, 14), rightItem=(240, 0, 0), leftArm=(-94, -46, 0),
      body=(-16, 56, 0), head=(0, -50, 0), rightLeg=(22, 0, 0), leftLeg=(-32, 0, 0))
 # the hurl: hips and shoulders whipping round, the arm coming over the top
 .key(0.86, root_pos=(0, -0.8, 0.5), rightArm=(-160, -16, 8), rightItem=(200, 0, 0), leftArm=(-40, -20, -20),
      body=(4, 20, 0), head=(-4, -18, 0), rightLeg=(0, 0, 0), leftLeg=(-24, 0, 0))
 .key(0.94, root_pos=(0, -1.6, -3.0), rightArm=(-104, 2, 0), rightItem=(130, 0, 0), leftArm=(20, 0, -30),
      body=(26, -20, 0), head=(-20, 10, 0), rightLeg=(24, 0, 0), leftLeg=(-36, 0, 0))
 # the follow-through, held low and far forward
 .key(1.06, root_pos=(0, -2.4, -4.4), rightArm=(-80, -34, 0), rightItem=(112, 0, 0), leftArm=(36, 0, -34),
      body=(40, -32, 0), head=(-32, 18, 0), rightLeg=(34, 0, 0), leftLeg=(-40, 0, 0))
 .key(1.30, root_pos=(0, -2.2, -4.2), rightArm=(-76, -36, 0), rightItem=(110, 0, 0), leftArm=(34, 0, -32),
      body=(38, -32, 0), head=(-30, 18, 0), rightLeg=(32, 0, 0), leftLeg=(-38, 0, 0))
 # straightening, watching it fly
 .key(1.54, root_pos=(0, -0.4, -1.4), rightArm=(-60, 0, 10), rightItem=(60, 0, 0), leftArm=(0, 0, -10),
      body=(4, -6, 0), head=(-14, 0, 0), rightLeg=(-6, 0, 0), leftLeg=(4, 0, 0))
 # the hand raised high to catch it as it returns, the catch, the spear brought down to guard
 .key(1.74, root_pos=(0, 0.4, -0.6), rightArm=(-172, 10, 10), rightItem=(128, 0, 0), leftArm=(-10, 0, -16),
      body=(-8, 0, 0), head=(-30, 0, 0))
 .key(1.82, root_pos=(0, -0.6, -0.6), rightArm=(-150, 10, 12), rightItem=(124, 0, 0), leftArm=(-10, 0, -16),
      body=(-2, 0, 0), head=(-22, 0, 0))
 .key(1.96, root_pos=(0, -0.4, -0.2), rightArm=(-90, -10, 4), rightItem=(100, 0, 0), leftArm=(-50, 30, 0),
      body=(2, 0, 0), head=(-6, 0, 0)))

# finisher, Piercing Thrust: drawn far back, then a long two-handed lunge that drives the spear through the line
(motion("sig_gungnir_finisher", 0.76, impact=0.34, fp=0.42, note="Piercing Thrust: drawn back, a long two-handed lunge")
 .key(0.16, root_pos=(0, -1.6, 2.4), rightArm=(-50, 30, 0), rightItem=(70, 0, 0), leftArm=(-70, 10, 0),
      body=(-6, 30, 0), head=(0, -24, 0), rightLeg=(16, 0, 0), leftLeg=(-20, 0, 0))
 .key(0.34, root_pos=(0, -2.6, -6.0), rightArm=(-94, -14, 0), rightItem=(124, 0, 0), leftArm=(-100, 26, 0),
      body=(22, -10, 0), head=(-20, 6, 0), rightLeg=(40, 0, 0), leftLeg=(-50, 0, 0))
 .key(0.50, root_pos=(0, -2.4, -6.0), rightArm=(-92, -14, 0), rightItem=(124, 0, 0), leftArm=(-98, 26, 0),
      body=(22, -10, 0), head=(-20, 6, 0), rightLeg=(38, 0, 0), leftLeg=(-48, 0, 0)))

# awakening: the spear stood upright at the side like a standard, the free fist to the chest; then thrust up at
# the sky at full stretch, the wielder rising, the free arm flung out
(motion("sig_gungnir_awaken", 1.3, impact=0.72, fp=0.4, note="awakening: stood like a standard, then aimed at the sky")
 .hold(0.20, 0.48, rightArm=(-30, 10, 10), rightItem=(-30, 0, 0), leftArm=(-66, 36, 0), body=(-4, 0, 0),
       head=(-10, 0, 0))
 .key(0.72, root_pos=(0, 1.4, 0), rightArm=(-178, 6, 8), rightItem=(150, 0, 0), leftArm=(16, 0, -56),
      body=(-16, 10, 0), head=(-36, 0, 0), rightLeg=(6, 0, 0), leftLeg=(-8, 0, 0))
 .key(1.04, root_pos=(0, 1.6, 0), rightArm=(-180, 6, 8), rightItem=(152, 0, 0), leftArm=(18, 0, -60),
      body=(-18, 10, 0), head=(-38, 0, 0), rightLeg=(6, 0, 0), leftLeg=(-8, 0, 0)))

MOVES = {
    "ragnarok_blade": {"art": "sig_ragnarok_end_of_days", "awaken": "sig_ragnarok_awaken",
                       "finisher": "sig_ragnarok_finisher"},
    "world_tree_staff": {"art": "sig_worldtree_roots", "awaken": "sig_worldtree_awaken",
                         "finisher": "sig_worldtree_finisher"},
    "genesis_hammer": {"art": "sig_genesis", "awaken": "sig_genesis_awaken", "finisher": "sig_genesis_finisher"},
    "gungnir": {"art": "sig_gungnir_throw", "awaken": "sig_gungnir_awaken", "finisher": "sig_gungnir_finisher"},
}
