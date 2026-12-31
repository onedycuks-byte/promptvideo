"""Deterministic cartoon-style secondary effects for the SVG renderer.

The helpers are pure functions so effect timing is repeatable across renders.
"""
import math


def _clamp(value, low, high):
    return max(low, min(high, value))


def squash_stretch_at(time_seconds, pose, intensity=1.0):
    """Return subtle (x, y) scale factors while preserving a character's feet."""
    if time_seconds < 0:
        raise ValueError("time_seconds must be non-negative")
    intensity = _clamp(float(intensity), 0.0, 1.0)
    if pose == "walking":
        stride = math.sin(2.0 * math.pi * time_seconds)
        compression = max(0.0, stride)
        lift = max(0.0, -stride)
        x_scale = 1.0 + 0.075 * compression * intensity
        y_scale = 1.0 - 0.085 * compression * intensity + 0.035 * lift * intensity
    else:
        breath = math.sin(2.0 * math.pi * 0.8 * time_seconds)
        x_scale = 1.0 - 0.012 * breath * intensity
        y_scale = 1.0 + 0.014 * breath * intensity
    return round(x_scale, 4), round(y_scale, 4)


def cartoon_effect_state(pose, expression, time_seconds, intensity=1.0):
    """Describe timed cartoon accents without coupling them to the drawing layer."""
    if time_seconds < 0:
        raise ValueError("time_seconds must be non-negative")
    intensity = _clamp(float(intensity), 0.0, 1.0)
    phase = (time_seconds % 1.0)
    walking_pulse = max(0.0, math.sin(2.0 * math.pi * time_seconds))
    dust_window = phase < 0.24 or 0.5 <= phase < 0.74
    surprised_pulse = max(0.0, math.sin(math.pi * min(1.0, phase / 0.22))) if phase < 0.22 else 0.0
    return {
        "sparkles": expression in ("happy", "encouraging") and intensity > 0.12,
        "thought_bubble": pose == "thinking" or expression == "curious",
        "sweat_drop": expression in ("concerned", "sad") and intensity > 0.35,
        "emphasis_lines": pose in ("explaining", "encouraging", "questioning") and intensity > 0.45,
        "speed_lines": pose == "walking" and intensity > 0.05,
        "speed_strength": round(0.22 + 0.48 * walking_pulse * intensity, 3),
        "dust_puff": pose == "walking" and dust_window and intensity > 0.05,
        "dust_strength": round(0.25 + 0.55 * intensity * (1.0 - phase), 3),
        "impact_burst": expression == "surprised" and surprised_pulse > 0.0 and intensity > 0.05,
        "impact_strength": round(surprised_pulse * intensity, 3),
    }


def camera_shake_at(time_seconds, expression="neutral", intensity=0.0):
    """Return a restrained, one-shot impact shake that decays after surprise.

    time_seconds is elapsed time since the reaction began. Do not wrap the
    envelope in a repeating modulo: doing so restarts the shake every 0.42s.
    """
    if time_seconds < 0:
        raise ValueError("time_seconds must be non-negative")
    strength = _clamp(float(intensity), 0.0, 1.0)
    if str(expression).casefold() != "surprised" or strength <= 0.0:
        return 0.0, 0.0
    elapsed = float(time_seconds)
    phase = elapsed * 2.0 * math.pi * 8.0
    envelope = math.exp(-elapsed / 0.18)
    amplitude = 2.2 * strength * envelope
    return (round(math.sin(phase) * amplitude, 3),
            round(math.cos(phase * 0.83) * amplitude * 0.65, 3))
