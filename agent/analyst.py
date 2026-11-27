"""Simple, local query routing for indexed simulated events."""
from __future__ import annotations

import re
from typing import List

import config
from indexing.index import FrameIndex


class LocalAnalyst:
    def __init__(self, index: FrameIndex):
        self.index = index

    def answer(self, question: str) -> str:
        text = question.strip()
        if not text:
            raise ValueError("question must not be empty")
        lowered = text.lower()
        if any(term in lowered for term in ("alert", "alerts", "loiter", "restricted")):
            return self._format(self.index.database.get_alerts(), "alerts")

        location = next(
            (name for name in ("main gate", "garage", "east perimeter", "courtyard")
             if name in lowered), None
        )
        object_name = "person" if re.search(r"\b(who|people)\b", lowered) else next(
            (name for name in ("truck", "van", "car", "sedan", "person", "vehicle")
             if re.search(rf"\b{name}s?\b", lowered)), None
        )
        rows = self.index.search(object_name=object_name, location=location)
        time_bounds = _time_bounds(lowered)
        if time_bounds:
            rows = [
                row for row in rows
                if time_bounds[0] <= row["timestamp"] <= time_bounds[1]
            ]
        return self._format(rows, "frames")

    @staticmethod
    def _format(rows: List[dict], kind: str) -> str:
        if not rows:
            return f"No matching {kind} found in the simulated index."
        if kind == "alerts":
            return "\n".join(
                f"[{row['severity'].upper()}] {row['category']}: {row['message']} "
                f"(first seen {row['first_seen']})"
                for row in rows
            )
        return "\n".join(
            f"{row['timestamp']}: {row['description']} at {row['drone_location']} "
            f"(frame {row['frame_id']})"
            for row in rows
        )


def _time_bounds(question: str) -> tuple[str, str] | None:
    """Resolve a same-day HH:MM range against the prototype's simulated date."""
    time_values = re.findall(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", question)
    if not time_values:
        return None
    date_match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", question)
    date_text = date_match.group(1) if date_match else config.SIMULATION_DATE
    if len(time_values) == 1:
        start_text = end_text = f"{time_values[0][0].zfill(2)}:{time_values[0][1]}"
    else:
        start_text = f"{time_values[0][0].zfill(2)}:{time_values[0][1]}"
        end_text = f"{time_values[1][0].zfill(2)}:{time_values[1][1]}"
    start = f"{date_text}T{start_text}:00"
    end = f"{date_text}T{end_text}:59"
    return (start, end) if start <= end else None
