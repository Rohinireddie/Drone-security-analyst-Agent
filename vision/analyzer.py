"""Transparent, rule-based extraction from simulated frame descriptions."""
from __future__ import annotations

import re
from typing import Dict, List

_VEHICLES = {
    "truck": ("truck", "pickup", "f150", "f-150"),
    "van": ("van",),
    "car": ("car", "sedan", "hatchback"),
    "vehicle": ("vehicle",),
}
_COLORS = ("blue", "black", "white", "red", "silver", "gray", "grey")


def analyze_description(description: str) -> List[Dict[str, str]]:
    """Return one detection for each recognized entity/activity in a caption."""
    text = description.strip()
    lowered = text.lower()
    detections: List[Dict[str, str]] = []

    vehicle_type = next(
        (kind for kind, terms in _VEHICLES.items()
         if any(_has_positive_mention(lowered, term) for term in terms)),
        None,
    )
    vehicle_model = None
    if "f150" in lowered or "f-150" in lowered:
        vehicle_model = "Ford F150"
    elif vehicle_type:
        vehicle_model = vehicle_type.title()
    if vehicle_type:
        color = next((shade for shade in _COLORS if re.search(rf"\b{shade}\b", lowered)), None)
        detections.append({
            "object_type": "vehicle",
            "subtype": vehicle_type,
            "label": " ".join(part for part in (color, vehicle_model) if part),
            "activity": _activity(lowered),
        })

    if any(_has_positive_mention(lowered, term) for term in ("person", "someone", "individual")):
        detections.append({
            "object_type": "person",
            "subtype": "person",
            "label": "person",
            "activity": _activity(lowered),
        })
    return detections


def _has_positive_mention(text: str, term: str) -> bool:
    pattern = re.compile(rf"\b{re.escape(term)}\b")
    for match in pattern.finditer(text):
        prefix = text[max(0, match.start() - 24):match.start()]
        if not re.search(r"\b(?:no|not|without)\s+(?:[\w-]+\s+){0,2}$", prefix):
            return True
    return False


def _activity(text: str) -> str:
    if any(word in text for word in ("pacing", "loiter", "remains", "standing")):
        return "loitering"
    if "enter" in text:
        return "entry"
    if any(word in text for word in ("walking", "continuing")):
        return "walking"
    if "parked" in text:
        return "parked"
    if "stopped" in text:
        return "stopped"
    return "observed"
