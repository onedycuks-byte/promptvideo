"""Deterministic hybrid cartoon/cinematic visual effects for character shots."""
import math

def effects_at(pose, expression, time_seconds, intensity=1.0):
    pose = str(pose).casefold()
    expression = str(expression).casefold()
    strength = max(0.0, min(1.0, float(intensity)))
    effects = []
    if pose == "walking":
        effects.extend(("dust", "speed"))
    if expression == "surprised":
        effects.append("impact")
    if expression in ("happy", "encouraging") or pose == "laughing":
        effects.append("sparkle")
    if pose == "thinking" or expression == "curious":
        effects.append("thought")
    if expression in ("concerned", "sad") and strength > 0.35:
        effects.append("sweat")
    if pose in ("explaining", "encouraging", "questioning") and strength > 0.45:
        effects.append("emphasis")
    return tuple(effects)

def camera_shake_at(time_seconds, expression="neutral", intensity=0.0):
    if time_seconds < 0:
        raise ValueError("time_seconds must be non-negative")
    strength = max(0.0, min(1.0, float(intensity)))
    if str(expression).casefold() != "surprised" or strength <= 0.0:
        return (0.0, 0.0)
    phase = (float(time_seconds) * 2.0 * math.pi * 8.0) % (2.0 * math.pi)
    envelope = math.exp(-((float(time_seconds) % 0.42) / 0.18) * 2.0)
    amplitude = 2.2 * strength * envelope
    return (round(math.sin(phase) * amplitude, 3),
            round(math.cos(phase * 0.83) * amplitude * 0.65, 3))
