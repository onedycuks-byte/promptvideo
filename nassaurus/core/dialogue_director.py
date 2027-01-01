"""Timed dialogue, speaker-turn and lip-sync cue planning (renderer-neutral)."""
from __future__ import annotations
from typing import Any

VISemes = {"rest", "aa", "ee", "ih", "oh", "ou", "fv", "mbp", "th", "l", "wq", "etc"}
DELIVERIES = {"normal", "whisper", "shout", "sing", "cry", "laugh"}

class DialoguePlanError(ValueError):
    """Invalid dialogue or lip-sync plan."""

def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)

def compile_dialogue_plan(plan: dict[str, Any]) -> dict[str, Any]:
    """Validate utterances and optional viseme timings; preserve authored order on ties."""
    if not isinstance(plan, dict):
        raise DialoguePlanError("plan must be an object")
    actors = plan.get("actors")
    utterances = plan.get("utterances")
    if not isinstance(actors, list) or not actors or any(not isinstance(a, str) or not a.strip() for a in actors):
        raise DialoguePlanError("actors must be a non-empty list of actor ids")
    if len(set(actors)) != len(actors):
        raise DialoguePlanError("actor ids must be unique")
    if not isinstance(utterances, list):
        raise DialoguePlanError("utterances must be a list")
    normalized, ids = [], set()
    for i, raw in enumerate(utterances):
        if not isinstance(raw, dict):
            raise DialoguePlanError(f"utterances[{i}] must be an object")
        uid, speaker, text = raw.get("id"), raw.get("speaker_id"), raw.get("text")
        if not isinstance(uid, str) or not uid.strip() or uid in ids:
            raise DialoguePlanError(f"utterances[{i}].id must be non-empty and unique")
        ids.add(uid)
        if speaker not in actors:
            raise DialoguePlanError(f"{uid}: unknown speaker_id")
        if not isinstance(text, str) or not text.strip():
            raise DialoguePlanError(f"{uid}: text must be non-empty")
        start, end = raw.get("start"), raw.get("end")
        if not _number(start) or not _number(end) or start < 0 or end <= start:
            raise DialoguePlanError(f"{uid}: require 0 <= start < end")
        delivery = raw.get("delivery", "normal")
        if delivery not in DELIVERIES:
            raise DialoguePlanError(f"{uid}: unsupported delivery")
        language = raw.get("language", "id-ID")
        if not isinstance(language, str) or not language.strip():
            raise DialoguePlanError(f"{uid}: language must be a non-empty string")
        gap_after = raw.get("gap_after", 0.0)
        if not _number(gap_after) or gap_after < 0:
            raise DialoguePlanError(f"{uid}: gap_after must be >= 0")
        visemes, previous_end = [], float(start)
        raw_visemes = raw.get("visemes", [])
        if not isinstance(raw_visemes, list):
            raise DialoguePlanError(f"{uid}: visemes must be a list")
        for j, cue in enumerate(raw_visemes):
            if not isinstance(cue, dict):
                raise DialoguePlanError(f"{uid}.visemes[{j}] must be an object")
            shape, vs, ve = cue.get("shape"), cue.get("start"), cue.get("end")
            if shape not in VISemes:
                raise DialoguePlanError(f"{uid}: unsupported viseme {shape}")
            if not _number(vs) or not _number(ve) or vs < start or ve <= vs or ve > end:
                raise DialoguePlanError(f"{uid}: viseme timing must fit within utterance")
            if vs < previous_end:
                raise DialoguePlanError(f"{uid}: viseme cues must be ordered and non-overlapping")
            visemes.append({"shape": shape, "start": float(vs), "end": float(ve)})
            previous_end = float(ve)
        normalized.append({"id": uid, "speaker_id": speaker, "text": text.strip(),
            "start": float(start), "end": float(end), "duration": float(end-start),
            "delivery": delivery, "language": language, "gap_after": float(gap_after),
            "visemes": visemes})
    normalized.sort(key=lambda u: (u["start"], u["id"]))
    for i, left in enumerate(normalized):
        for right in normalized[i+1:]:
            if right["start"] >= left["end"]:
                break
            if left["speaker_id"] == right["speaker_id"]:
                raise DialoguePlanError(f"speaker overlap: {left['id']} and {right['id']}")
    duration = max((u["end"] + u["gap_after"] for u in normalized), default=0.0)
    return {"actors": list(actors), "utterances": normalized, "duration": duration}

def sample_dialogue(compiled: dict[str, Any], time_seconds: float) -> dict[str, Any]:
    """Return current speaker, utterance and elapsed progress; gaps are silence."""
    if not _number(time_seconds) or time_seconds < 0:
        raise DialoguePlanError("time_seconds must be >= 0")
    active = [u for u in compiled.get("utterances", []) if u["start"] <= time_seconds < u["end"]]
    active.sort(key=lambda u: (u["start"], u["id"]))
    if not active:
        return {"time_seconds": float(time_seconds), "speaking": False,
                "speaker_id": None, "utterance_id": None, "text": None, "progress": 0.0}
    u = active[0]
    return {"time_seconds": float(time_seconds), "speaking": True,
            "speaker_id": u["speaker_id"], "utterance_id": u["id"], "text": u["text"],
            "delivery": u["delivery"], "progress": (time_seconds-u["start"])/u["duration"]}

def to_lipsync_cues(compiled: dict[str, Any], *, fallback_viseme: str = "etc") -> list[dict[str, Any]]:
    """Export authored visemes; fallback is a coarse speech-open cue, not phoneme inference."""
    if fallback_viseme not in VISemes:
        raise DialoguePlanError(f"unsupported fallback_viseme: {fallback_viseme}")
    result = []
    for u in compiled.get("utterances", []):
        cues = u["visemes"] or [{"shape": fallback_viseme, "start": u["start"], "end": u["end"]}]
        for index, cue in enumerate(cues):
            result.append({"id": f'{u["id"]}:viseme:{index}', "actor_id": u["speaker_id"],
                "utterance_id": u["id"], "shape": cue["shape"], "start": cue["start"],
                "end": cue["end"], "delivery": u["delivery"], "mask": ["jaw", "face"],
                "source": "authored" if u["visemes"] else "coarse_fallback"})
    return result

def to_voice_cues(compiled: dict[str, Any]) -> list[dict[str, Any]]:
    """Export voice-generation metadata without generating audio."""
    return [{"id": u["id"], "actor_id": u["speaker_id"], "text": u["text"],
        "start": u["start"], "end": u["end"], "language": u["language"],
        "delivery": u["delivery"], "gap_after": u["gap_after"]}
        for u in compiled.get("utterances", [])]
