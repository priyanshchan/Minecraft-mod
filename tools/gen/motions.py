"""v11.5: the universal weapon animation system.

A *motion* is a keyframed animation of the player's bones (body, head, arms, legs, and the root for crouches and
lunges), smoothed with Catmull-Rom curves. Every motion is played on the player with Entity.playAnimation on one
controller, so each new motion takes over from the one before it (behavior_pack/scripts/motions.js). Anything else
built on the player's bone names (the party's retainers, for instance) can play the same motions.

What plays when is a *moveset*: for each moment of a fight (a *phase*) the motion to play.

    combo     the 1st and 2nd blows of a chain - a list, one motion per step
    finisher  the 3rd blow: the kind's finisher (arms.js)
    art       the weapon's art (use)
    awaken    awakening the weapon (sneak + use with a full gauge)
    parry     a perfect parry
    draw      taking the weapon in hand

Every weapon kind has a full moveset; any weapon may override any phase with signature motions of its own. The
motions are written in modules of their own (motions_*.py, listed in MODULES), each exporting
`MOTIONS` (a list of Motion) and `MOVES` ({kind or weapon key: {phase: motion name or [names]}}).

Conventions (as in content.py's player poses): rotations in degrees on the vanilla player bones, applied on top
of the game's own animation. On the right arm a negative x swings it forward and up, a negative y brings it across
the body to the left and a positive y takes it out to the right, and a positive z lifts it out to the side (the
left arm mirrors z). On the body and head a positive y turns to the right and a negative y to the left (every bone
turns rightward with a positive y); a positive x bends the body forward and tips the head down. The right hand's item bone (`rightItem`) is the wrist: a positive x tips the weapon's
point forward and down along the arm, a negative x tips it back and up, a positive z swings it across to the left
of the body and y twists it about the arm - so a cut can lead with its edge and a thrust can point at the foe.
Positions are in pixels (1/16 block); the root moves the whole figure (y < 0 crouches, z < 0 lunges forward).
Every motion starts and ends at rest, so motions blend into one another.

In first person only the arm and the weapon are seen, and the camera does not follow the body: each motion is
played there at `fp` of its strength (variable.is_first_person), so a swing reads without flinging the weapon off
the screen - and the root (whole-body turns, crouches, lunges) not at all.
"""
from __future__ import annotations

import importlib

NS = "overlord"
PREFIX = f"animation.{NS}.motion."
BONES = ("root", "body", "head", "rightArm", "leftArm", "rightLeg", "leftLeg", "rightItem")
PHASES = ("combo", "finisher", "art", "awaken", "parry", "draw")
KINDS = ("blade", "greatsword", "heavy", "dagger", "polearm", "fist", "staff", "whip")
MODULES = ("motions_blade", "motions_heavy", "motions_light", "motions_reach", "motions_signature_unknown",
           "motions_signature_god")
ZERO = (0.0, 0.0, 0.0)


class Motion:
    """A keyframed motion. Build it with `key(t, bone=(x, y, z), bone_pos=(x, y, z), ...)`."""

    def __init__(self, name, length, impact=None, fp=0.5, note=""):
        assert name.replace("_", "").isalnum() and name == name.lower(), name
        self.name, self.length, self.fp, self.note = name, float(length), float(fp), note
        self.wrist = 0.0  # third person: degrees the wrist turns to bring the weapon from its kind's carry to COMBAT_X
        self.impact = float(impact if impact is not None else length * 0.4)  # when the blow lands
        self.rot: dict[str, dict[float, tuple]] = {}
        self.pos: dict[str, dict[float, tuple]] = {}

    def key(self, t, **bones):
        """Sets the pose of some bones at time t (seconds). `bone_pos` sets a bone's position offset."""
        assert 0 <= t <= self.length + 1e-9, (self.name, t)
        for name, value in bones.items():
            track = self.pos if name.endswith("_pos") else self.rot
            bone = name[:-4] if name.endswith("_pos") else name
            assert bone in BONES, (self.name, bone)
            track.setdefault(bone, {})[round(float(t), 3)] = tuple(float(v) for v in value)
        return self

    def hold(self, t0, t1, **bones):
        """The same pose at t0 and t1 (a held moment)."""
        return self.key(t0, **bones).key(t1, **bones)

    # ------------------------------------------------------------------ evaluation
    def tracks(self, view="tp"):
        """{(kind, bone): [(t, value)]}, each closed at rest at 0 and at the end. In third person ("tp") the wrist
        also turns the weapon from its kind's carry (weapons3d.HOLDS) to the angle the motions were made for, at
        every moment of the motion between its rest at the start and its rest at the end."""
        out = {}
        for kind, table in (("rotation", self.rot), ("position", self.pos)):
            for bone, frames in table.items():
                f = dict(frames)
                f.setdefault(0.0, ZERO)
                f.setdefault(round(self.length, 3), ZERO)
                out[(kind, bone)] = sorted(f.items())
        if view == "tp" and self.wrist:
            end = round(self.length, 3)
            track = out.get(("rotation", "rightItem"))
            if track is None:  # the motion never turns the wrist: it turns now only to bring the weapon to bear
                inner = sorted({t for frames in out.values() for t, _v in frames if 0 < t < end})
                track = [(0.0, ZERO)] + [(t, ZERO) for t in inner] + [(end, ZERO)]
            out[("rotation", "rightItem")] = [(t, (v[0] + self.wrist, v[1], v[2]) if 0 < t < end else v) for t, v in track]
        return out

    def sample(self, t, view="tp"):
        """{bone: (rotation, position)} at time t, interpolated as the game does (Catmull-Rom)."""
        out = {}
        for (kind, bone), frames in self.tracks(view).items():
            value = _catmull(frames, t)
            rot, pos = out.get(bone, (ZERO, ZERO))
            out[bone] = (value, pos) if kind == "rotation" else (rot, value)
        return out

    # ------------------------------------------------------------------ output
    def json(self):
        bones = {}
        tp_tracks, fp_tracks = self.tracks("tp"), self.tracks("fp")
        for (kind, bone), frames in tp_tracks.items():
            keys = {}
            fp = 0.0 if bone == "root" else self.fp  # whole-body turns, crouches and lunges: third person only
            fp_frames = dict(fp_tracks.get((kind, bone), []))
            fp_frames = [(t, fp_frames.get(t, ZERO)) for t, _v in frames]
            if kind == "rotation":
                snapped, fp_snapped = _snap(frames), _snap(fp_frames)
            else:
                snapped = [(t, None, v, (False,) * 3) for t, v in frames]
                fp_snapped = [(t, None, v, (False,) * 3) for t, v in fp_frames]
            whole = [any(f[3][a] for f in snapped + fp_snapped) for a in range(3)]  # axes that make whole turns
            factors = [1.0 if whole[a] and fp > 0 else fp for a in range(3)]  # a whole turn stays whole
            for (t, pre, post, _a), (_t, fpre, fpost, _b) in zip(snapped, fp_snapped):
                key = {"post": [_view(c, f, k) for c, f, k in zip(post, fpost, factors)], "lerp_mode": "catmullrom"}
                if pre is not None or fpre is not None:
                    key["pre"] = [_view(c, f, k) for c, f, k in zip(pre or post, fpre or fpost, factors)]
                keys[f"{t:.3f}".rstrip("0").rstrip(".") or "0"] = key
            bones.setdefault(bone, {})[kind] = keys
        return {"animation_length": self.length, "bones": bones}


def _snap(frames):
    """[(t, pre, post, axes snapped)]: a spin that ends whole turns away (a staff twirled twice and left that way) is
    snapped back by those whole turns at the moment it settles, so the motion ends - and blends out - from rest
    instead of unwinding the long way round."""
    out, offset = [], [0.0, 0.0, 0.0]
    for i, (t, v) in enumerate(frames):
        p = [v[a] - offset[a] for a in range(3)]
        wrap = [0.0, 0.0, 0.0]
        for a in range(3):
            if abs(p[a]) >= 359.5 and all(abs((w[a] - offset[a]) - p[a]) < 180 for _t, w in frames[i + 1:]):
                wrap[a] = 360.0 * round(p[a] / 360.0)
        if any(wrap):
            post = tuple(p[a] - wrap[a] for a in range(3))
            out.append((t, tuple(p), post, tuple(bool(w) for w in wrap)))
            offset = [offset[a] + wrap[a] for a in range(3)]
        else:
            out.append((t, None, tuple(p), (False, False, False)))
    return out


def _view(tp, fp_value, fp):
    """A keyframe component: `tp` in third person, `fp_value` at `fp` of its strength in first person."""
    if abs(tp - fp_value) < 1e-9:
        return _fp(tp, fp)
    first = round(fp_value * fp, 2)
    return f"variable.is_first_person ? {first} : {round(tp, 2)}"


def _fp(value, fp):
    """A keyframe component, played at `fp` of its strength in first person."""
    if abs(value) < 1e-9:
        return 0.0
    if fp >= 1.0:
        return round(value, 2)
    if fp <= 0.0:
        return f"variable.is_first_person ? 0.0 : {round(value, 2)}"
    return f"{round(value, 2)} * (variable.is_first_person ? {fp} : 1.0)"


def _catmull(frames, t):
    """Uniform Catmull-Rom through the keyframes (the ends held), as Bedrock's catmullrom lerp mode."""
    if t <= frames[0][0]:
        return frames[0][1]
    if t >= frames[-1][0]:
        return frames[-1][1]
    for i in range(len(frames) - 1):
        t1, p1 = frames[i]
        t2, p2 = frames[i + 1]
        if t1 <= t <= t2:
            p0 = frames[i - 1][1] if i > 0 else p1
            p3 = frames[i + 2][1] if i + 2 < len(frames) else p2
            s = (t - t1) / (t2 - t1) if t2 > t1 else 0.0
            s2, s3 = s * s, s * s * s
            return tuple(0.5 * ((2 * b) + (-a + c) * s + (2 * a - 5 * b + 4 * c - d) * s2 + (-a + 3 * b - 3 * c + d) * s3)
                         for a, b, c, d in zip(p0, p1, p2, p3))
    return frames[-1][1]


# ---------------------------------------------------------------------------------------------- registry
def _load():
    motions, kind_moves, weapon_moves = {}, {}, {}
    for name in MODULES:
        try:
            module = importlib.import_module(name)
        except ModuleNotFoundError as error:
            if error.name == name:
                continue  # a set still being written
            raise
        for m in module.MOTIONS:
            assert m.name not in motions, f"motion {m.name} defined twice"
            motions[m.name] = m
        for owner, moves in module.MOVES.items():
            table = kind_moves if owner in KINDS else weapon_moves
            assert owner not in table, f"moves for {owner} given twice"
            table[owner] = moves
    return motions, kind_moves, weapon_moves


def check(motions, kind_moves, weapon_moves, weapons=None):
    """Every kind has a full moveset, every named motion exists, every weapon override names a real phase."""
    problems = []
    for kind in KINDS:
        moves = kind_moves.get(kind)
        if not moves:
            problems.append(f"no moveset for {kind}")
            continue
        for phase in PHASES:
            if phase not in moves:
                problems.append(f"{kind} has no {phase}")
    for owner, moves in {**kind_moves, **weapon_moves}.items():
        for phase, names in moves.items():
            if phase not in PHASES:
                problems.append(f"{owner}: unknown phase {phase}")
            for n in ([names] if isinstance(names, str) else names):
                if n not in motions:
                    problems.append(f"{owner}.{phase}: no motion {n}")
        if isinstance(moves.get("combo"), str):
            problems.append(f"{owner}: combo must be a list")
    if weapons is not None:
        for key in weapon_moves:
            if key not in weapons:
                problems.append(f"moves for unknown weapon {key}")
    return problems


COMBAT_X = 60.0  # the weapon's angle in the hand that every motion was made for (weapons3d.COMBAT)


def wrist_for(kind):
    """How far the wrist turns (x, third person) to bring a weapon of a kind from its carry to COMBAT_X."""
    import weapons3d
    (rot, _pos), _first = weapons3d.HOLDS.get(kind, (((COMBAT_X, 0, 0), (0, 0, 0)), None))
    assert rot[1] == 0 and rot[2] == 0, f"the carry of {kind} must turn about x only"
    return COMBAT_X - rot[0]


def bind(motions, kind_moves, weapon_moves, kinds_of):
    """Gives every motion the wrist turn of the kind it is played with (kinds_of: weapon key -> kind)."""
    users = {}
    for owner, moves in list(kind_moves.items()) + list(weapon_moves.items()):
        kind = owner if owner in KINDS else kinds_of.get(owner)
        for names in moves.values():
            for n in ([names] if isinstance(names, str) else names):
                users.setdefault(n, set()).add(kind)
    for name, m in motions.items():
        kinds = {k for k in users.get(name, set()) if k}
        turns = {wrist_for(k) for k in kinds}
        assert len(turns) <= 1, f"{name} is played with kinds held differently: {kinds}"
        m.wrist = turns.pop() if turns else 0.0


def arms_kinds(root):
    """{weapon key: kind} as the script knows them (behavior_pack/scripts/arms.js WEAPONS)."""
    import re
    from pathlib import Path
    text = (Path(root) / "behavior_pack/scripts/arms.js").read_text()
    return dict(re.findall(r'^  ([a-z_]+): \{ kind: "([a-z]+)", element:', text, re.M))


def build(weapons=None, strict=True):
    """(motions, kind_moves, weapon_moves), checked (against the weapon keys too, when given). With strict=False a
    kind still without a moveset is let through - for building while sets are being written."""
    motions, kind_moves, weapon_moves = _load()
    problems = check(motions, kind_moves, weapon_moves, weapons)
    if not strict:
        problems = [p for p in problems if not p.startswith("no moveset for")]
    assert not problems, "\n".join(problems)
    if isinstance(weapons, dict):
        bind(motions, kind_moves, weapon_moves, weapons)
    return motions, kind_moves, weapon_moves


def animations_json(motions):
    return {"format_version": "1.10.0", "animations": {PREFIX + name: m.json() for name, m in sorted(motions.items())}}


def script_data(motions, kind_moves, weapon_moves):
    """behavior_pack/scripts/motiondata.js: what the script needs to know of the motions."""
    import json
    times = ",\n".join(f'  "{name}": [{round(m.length, 3)}, {round(m.impact, 3)}]' for name, m in sorted(motions.items()))
    lines = [
        "// Overlord: Tomb of Nazarick - the motions of the universal weapon animation system (v11.5).",
        "// Generated by tools/gen/motions.py from the motion modules (motions_*.py): do not edit by hand.",
        "",
        "/** Each motion's length and the moment its blow lands, in seconds. */",
        "/** @type {Record<string, [number, number]>} */",
        f"export const MOTION_TIMES = {{\n{times},\n}};",
        "",
        "/** The moveset of every weapon kind: phase -> motion (a list for the combo). */",
        "/** @type {Record<string, Record<string, string | string[]>>} */",
        f"export const KIND_MOVES = {json.dumps(kind_moves, indent=2, sort_keys=True)};",
        "",
        "/** Signature motions of single weapons, over their kind's. */",
        "/** @type {Record<string, Record<string, string | string[]>>} */",
        f"export const WEAPON_MOVES = {json.dumps(weapon_moves, indent=2, sort_keys=True)};",
        "",
    ]
    return "\n".join(lines)
