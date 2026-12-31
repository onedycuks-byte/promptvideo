"""Data-driven 2D character rig definitions and pose interpolation.

This module is an animation blueprint only; it deliberately performs no rendering.
Angles are degrees in local joint space. Coordinates are normalized to a 1000x1000
character canvas so the rig can be rendered at any output resolution.
"""
from dataclasses import dataclass
import math
from typing import Dict, Mapping, Tuple


@dataclass(frozen=True)
class PartDefinition:
    name: str
    parent: str | None
    pivot: Tuple[float, float]
    length: float = 0.0
    angle_limits: Tuple[float, float] = (-180.0, 180.0)


@dataclass(frozen=True)
class Keyframe:
    time: float
    joints: Mapping[str, float]


@dataclass(frozen=True)
class PoseClip:
    name: str
    duration: float
    keyframes: Tuple[Keyframe, ...]


@dataclass(frozen=True)
class CharacterRig:
    name: str
    palette: Mapping[str, str]
    parts: Tuple[PartDefinition, ...]


# Each limb is split at a joint so later renderers can rotate segments independently.
COMMON_PARTS = (
    PartDefinition("torso", None, (500, 510), 180),
    PartDefinition("head", "torso", (500, 330), 150),
    PartDefinition("left_upper_arm", "torso", (425, 440), 105, (-150, 150)),
    PartDefinition("left_forearm", "left_upper_arm", (350, 505), 95, (-155, 155)),
    PartDefinition("right_upper_arm", "torso", (575, 440), 105, (-150, 150)),
    PartDefinition("right_forearm", "right_upper_arm", (650, 505), 95, (-155, 155)),
    PartDefinition("left_thigh", "torso", (460, 660), 95, (-100, 100)),
    PartDefinition("left_shin", "left_thigh", (450, 755), 90, (-110, 110)),
    PartDefinition("right_thigh", "torso", (540, 660), 95, (-100, 100)),
    PartDefinition("right_shin", "right_thigh", (550, 755), 90, (-110, 110)),
    PartDefinition("left_brow", "head", (450, 300), 42, (-45, 45)),
    PartDefinition("right_brow", "head", (550, 300), 42, (-45, 45)),
    PartDefinition("mouth", "head", (500, 390), 35, (-30, 30)),
)


BIMO_RIG = CharacterRig(
    "BIMO",
    {"skin": "#E0A477", "shirt": "#497759", "shorts": "#5C4D3D", "hair": "#392B22"},
    COMMON_PARTS,
)
JAKA_RIG = CharacterRig(
    "JAKA",
    {"skin": "#E0A477", "shirt": "#BE8B41", "shorts": "#534C44", "hair": "#392B22"},
    COMMON_PARTS,
)


POSE_LIBRARY: Dict[str, PoseClip] = {
    "idle": PoseClip("idle", 2.0, (
        Keyframe(0.0, {"head": 0, "left_upper_arm": 8, "right_upper_arm": -8,
                       "left_forearm": -5, "right_forearm": 5, "left_thigh": 0,
                       "right_thigh": 0}),
        Keyframe(1.0, {"head": 1.5, "left_upper_arm": 8, "right_upper_arm": -8,
                       "left_forearm": -5, "right_forearm": 5, "left_thigh": 0,
                       "right_thigh": 0}),
        Keyframe(2.0, {"head": 0, "left_upper_arm": 8, "right_upper_arm": -8,
                       "left_forearm": -5, "right_forearm": 5, "left_thigh": 0,
                       "right_thigh": 0}),
    )),
    "questioning": PoseClip("questioning", 1.6, (
        Keyframe(0.0, {"head": -4, "left_upper_arm": 12, "right_upper_arm": -35,
                       "right_forearm": -55, "left_forearm": 5}),
        Keyframe(0.8, {"head": 3, "left_upper_arm": 18, "right_upper_arm": -48,
                       "right_forearm": -72, "left_forearm": 0}),
        Keyframe(1.6, {"head": -4, "left_upper_arm": 12, "right_upper_arm": -35,
                       "right_forearm": -55, "left_forearm": 5}),
    )),
    "explaining": PoseClip("explaining", 1.8, (
        Keyframe(0.0, {"head": 0, "left_upper_arm": 35, "left_forearm": -25,
                       "right_upper_arm": -25, "right_forearm": 30}),
        Keyframe(0.9, {"head": 2, "left_upper_arm": 48, "left_forearm": -42,
                       "right_upper_arm": -42, "right_forearm": 45}),
        Keyframe(1.8, {"head": 0, "left_upper_arm": 35, "left_forearm": -25,
                       "right_upper_arm": -25, "right_forearm": 30}),
    )),
    "listening": PoseClip("listening", 2.4, (
        Keyframe(0.0, {"head": 8, "left_upper_arm": 5, "right_upper_arm": -5,
                       "left_forearm": 12, "right_forearm": -12}),
        Keyframe(1.2, {"head": 11, "left_upper_arm": 7, "right_upper_arm": -7,
                       "left_forearm": 14, "right_forearm": -14}),
        Keyframe(2.4, {"head": 8, "left_upper_arm": 5, "right_upper_arm": -5,
                       "left_forearm": 12, "right_forearm": -12}),
    )),
    "encouraging": PoseClip("encouraging", 1.5, (
        Keyframe(0.0, {"head": -2, "left_upper_arm": 48, "left_forearm": -28,
                       "right_upper_arm": -48, "right_forearm": 28}),
        Keyframe(0.75, {"head": 2, "left_upper_arm": 62, "left_forearm": -38,
                        "right_upper_arm": -62, "right_forearm": 38}),
        Keyframe(1.5, {"head": -2, "left_upper_arm": 48, "left_forearm": -28,
                       "right_upper_arm": -48, "right_forearm": 28}),
    )),
    "thinking": PoseClip("thinking", 2.0, (
        Keyframe(0.0, {"head": 12, "left_upper_arm": 12, "left_forearm": -18,
                       "right_upper_arm": -38, "right_forearm": -62}),
        Keyframe(1.0, {"head": 18, "left_upper_arm": 14, "left_forearm": -22,
                       "right_upper_arm": -42, "right_forearm": -68}),
        Keyframe(2.0, {"head": 12, "left_upper_arm": 12, "left_forearm": -18,
                       "right_upper_arm": -38, "right_forearm": -62}),
    )),
    "laughing": PoseClip("laughing", 0.8, (
        Keyframe(0.0, {"head": -4, "left_upper_arm": 18, "right_upper_arm": -18,
                       "left_forearm": -12, "right_forearm": 12}),
        Keyframe(0.4, {"head": 5, "left_upper_arm": 25, "right_upper_arm": -25,
                       "left_forearm": -20, "right_forearm": 20}),
        Keyframe(0.8, {"head": -4, "left_upper_arm": 18, "right_upper_arm": -18,
                       "left_forearm": -12, "right_forearm": 12}),
    )),
    "walking": PoseClip("walking", 1.0, (
        Keyframe(0.0, {"head": 0, "left_thigh": 28, "right_thigh": -28,
                       "left_shin": -18, "right_shin": 18, "left_upper_arm": -22,
                       "right_upper_arm": 22}),
        Keyframe(0.5, {"head": 0, "left_thigh": -28, "right_thigh": 28,
                       "left_shin": 18, "right_shin": -18, "left_upper_arm": 22,
                       "right_upper_arm": -22}),
        Keyframe(1.0, {"head": 0, "left_thigh": 28, "right_thigh": -28,
                       "left_shin": -18, "right_shin": 18, "left_upper_arm": -22,
                       "right_upper_arm": 22}),
    )),
}


EXPRESSIONS = {
    "neutral": {"left_brow": 0, "right_brow": 0, "mouth": 0, "eye_scale": 1.0},
    "curious": {"left_brow": -18, "right_brow": 12, "mouth": 5, "eye_scale": 1.0},
    "concerned": {"left_brow": 18, "right_brow": -18, "mouth": -12, "eye_scale": 0.95},
    "surprised": {"left_brow": -28, "right_brow": 28, "mouth": 0, "eye_scale": 1.35},
    "encouraging": {"left_brow": -8, "right_brow": 8, "mouth": 18, "eye_scale": 1.0},
    "sad": {"left_brow": 22, "right_brow": -22, "mouth": -20, "eye_scale": 0.9},
    "happy": {"left_brow": -5, "right_brow": 5, "mouth": 24, "eye_scale": 1.05},
}


def _shortest_angle(a: float, b: float) -> float:
    return (b - a + 180.0) % 360.0 - 180.0


def pose_at(clip: PoseClip, time_seconds: float) -> Dict[str, float]:
    """Interpolate a looping pose clip at the requested time."""
    if clip.duration <= 0:
        raise ValueError("pose duration must be positive")
    if not clip.keyframes:
        return {}
    frames = sorted(clip.keyframes, key=lambda frame: frame.time)
    if any(frame.time < 0 or frame.time > clip.duration for frame in frames):
        raise ValueError("keyframe time must be within clip duration")
    if any(b.time <= a.time for a, b in zip(frames, frames[1:])):
        raise ValueError("keyframe times must be strictly increasing")
    t = time_seconds % clip.duration
    if t <= frames[0].time:
        return dict(frames[0].joints)
    for left, right in zip(frames, frames[1:]):
        if left.time <= t <= right.time:
            ratio = (t - left.time) / (right.time - left.time)
            # Smoothstep removes abrupt velocity changes at keyframe boundaries.
            ratio = ratio * ratio * (3.0 - 2.0 * ratio)
            joints = set(left.joints) | set(right.joints)
            return {
                joint: left.joints.get(joint, 0.0)
                + _shortest_angle(left.joints.get(joint, 0.0), right.joints.get(joint, 0.0)) * ratio
                for joint in joints
            }
    return dict(frames[-1].joints)



def blink_at(time_seconds: float, period: float = 3.8, duration: float = 0.18,
             phase_offset: float = 0.0) -> float:
    """Return deterministic eye openness (0 closed, 1 open) for a natural blink.

    A smooth close/open cycle repeats at a fixed interval; phase_offset lets
    characters blink at different moments without introducing random jitter.
    """
    values = (time_seconds, period, duration, phase_offset)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("blink timing values must be finite")
    if time_seconds < 0 or period <= 0 or duration <= 0 or duration >= period:
        raise ValueError("blink time must be non-negative and 0 < duration < period")
    elapsed = (time_seconds + phase_offset) % period
    if elapsed >= duration:
        return 1.0
    half = duration / 2.0
    progress = elapsed / half if elapsed <= half else (duration - elapsed) / half
    progress = max(0.0, min(1.0, progress))
    eased = progress * progress * (3.0 - 2.0 * progress)
    return 1.0 - eased


def validate_rig(rig: CharacterRig) -> Tuple[str, ...]:
    """Return structural errors; an empty tuple means the rig is valid."""
    errors = []
    names = [part.name for part in rig.parts]
    if len(names) != len(set(names)):
        errors.append("duplicate part names")
    known = set(names)
    for part in rig.parts:
        if part.parent is not None and part.parent not in known:
            errors.append(f"{part.name}: unknown parent {part.parent}")
        if part.length < 0:
            errors.append(f"{part.name}: negative length")
        if part.angle_limits[0] > part.angle_limits[1]:
            errors.append(f"{part.name}: invalid angle limits")
    return tuple(errors)



SECONDARY_MOTION = {
    "idle": {"head": 0.9, "left_upper_arm": 0.45, "right_upper_arm": 0.45},
    "questioning": {"head": 1.4, "right_upper_arm": 1.5, "right_forearm": 1.8},
    "explaining": {"head": 0.8, "left_upper_arm": 1.8, "left_forearm": 2.6,
                   "right_upper_arm": 1.4, "right_forearm": 2.2},
    "listening": {"head": 0.8, "left_forearm": 0.55, "right_forearm": 0.55},
    "encouraging": {"head": 1.0, "left_upper_arm": 2.0, "right_upper_arm": 2.0,
                    "left_forearm": 1.5, "right_forearm": 1.5},
    "thinking": {"head": 1.2, "right_upper_arm": 0.8, "right_forearm": 1.1},
    "laughing": {"head": 2.2, "left_upper_arm": 1.8, "right_upper_arm": 1.8,
                 "left_forearm": 1.2, "right_forearm": 1.2},
    "walking": {"left_thigh": 3.0, "right_thigh": 3.0, "left_shin": 1.8,
                "right_shin": 1.8, "left_upper_arm": 2.2, "right_upper_arm": 2.2},
}


GESTURE_OFFSETS = {
    # Joint angles are local to the shoulder/elbow; positive and negative
    # directions are mirrored so both characters can use the same gestures.
    "open_palm": {"left_upper_arm": 34, "left_forearm": -22,
                  "right_upper_arm": -34, "right_forearm": 22},
    "hand_sweep": {"left_upper_arm": 46, "left_forearm": -34,
                   "right_upper_arm": -24, "right_forearm": 28},
    "question_palm": {"right_upper_arm": -38, "right_forearm": -68,
                      "left_upper_arm": 8, "left_forearm": -4},
    "chin_touch": {"right_upper_arm": -46, "right_forearm": -78,
                   "left_upper_arm": 6, "left_forearm": 8},
    "hands_close": {"left_upper_arm": 22, "left_forearm": -18,
                    "right_upper_arm": -22, "right_forearm": 18},
    "lean_back": {"head": -8, "left_upper_arm": 12,
                  "right_upper_arm": -12},
    "shoulder_bounce": {"left_upper_arm": 20, "right_upper_arm": -20},
    "walking": {"left_thigh": 28, "right_thigh": -28, "left_shin": -18,
                "right_shin": 18, "left_upper_arm": -22, "right_upper_arm": 22},
    "subtle_nod": {"head": 5},
}


def apply_gesture(
    pose: Mapping[str, float],
    gesture: str,
    time_seconds: float,
    intensity: float = 1.0,
) -> Dict[str, float]:
    """Apply a named, smoothly pulsing gesture to articulated body joints."""
    if not math.isfinite(time_seconds) or time_seconds < 0:
        raise ValueError("time_seconds must be a finite non-negative number")
    if not math.isfinite(intensity):
        raise ValueError("intensity must be finite")
    if gesture not in GESTURE_OFFSETS:
        if gesture in ("idle", "none"):
            return dict(pose)
        raise KeyError(f"unknown gesture: {gesture}")
    strength = max(0.0, min(1.0, intensity))
    if strength == 0.0:
        return dict(pose)
    # A soft two-beat pulse gives hands a small follow-through rather than a
    # static held pose. The head nod has a slower rhythm than arm gestures.
    frequency = 2.0 if gesture == "subtle_nod" else 1.35
    pulse = 0.78 + 0.22 * math.sin(2.0 * math.pi * frequency * time_seconds)
    result = dict(pose)
    for joint, offset in GESTURE_OFFSETS[gesture].items():
        result[joint] = result.get(joint, 0.0) + offset * pulse * strength
    # A small alternating weight shift keeps the lower body alive during speech.
    if gesture != "lean_back":
        step = math.sin(2.0 * math.pi * 1.1 * time_seconds) * 2.2 * strength
        result["left_thigh"] = result.get("left_thigh", 0.0) + step
        result["right_thigh"] = result.get("right_thigh", 0.0) - step
        result["left_shin"] = result.get("left_shin", 0.0) - abs(step) * 0.35
        result["right_shin"] = result.get("right_shin", 0.0) - abs(step) * 0.35
    return result


def refine_pose(
    pose: Mapping[str, float],
    time_seconds: float,
    pose_name: str = "idle",
    intensity: float = 1.0,
) -> Dict[str, float]:
    """Add small deterministic secondary motion to a primary pose.

    The result remains joint-angle metadata. Intensity is clamped to [0, 1],
    so dialogue acting can fade naturally into a still pose.
    """
    if not math.isfinite(time_seconds) or time_seconds < 0:
        raise ValueError("time_seconds must be a finite non-negative number")
    if not math.isfinite(intensity):
        raise ValueError("intensity must be finite")
    strength = max(0.0, min(1.0, intensity))
    amplitudes = SECONDARY_MOTION.get(pose_name)
    if amplitudes is None:
        raise KeyError(f"unknown motion profile: {pose_name}")
    result = dict(pose)
    if strength == 0.0:
        return result
    cycle = 1.0 if pose_name == "walking" else 2.4
    for index, (joint, amplitude) in enumerate(amplitudes.items()):
        phase = index * 0.72
        offset = math.sin((2.0 * math.pi * time_seconds / cycle) + phase)
        result[joint] = result.get(joint, 0.0) + offset * amplitude * strength
    return result
