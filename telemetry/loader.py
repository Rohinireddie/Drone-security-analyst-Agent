"""Load project-owned simulated JSON/CSV data without accepting live-source records."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import List

import config
from telemetry.models import FrameRecord


def load_simulated_json(path: str | Path) -> List[FrameRecord]:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"Simulation JSON not found: {source}")
    payload = json.loads(source.read_text(encoding="utf-8"))
    if payload.get("_label") != config.DATA_LABEL:
        raise ValueError("JSON file is not marked as this project's simulated data")
    rows = payload.get("frames")
    if not isinstance(rows, list):
        raise ValueError("simulation JSON must contain a frames array")
    return [_parse_record(row) for row in rows]


def load_simulated_csv(path: str | Path) -> List[FrameRecord]:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"Simulation CSV not found: {source}")
    required = {
        "frame_id", "timestamp", "drone_location", "lat", "lon",
        "altitude_m", "speed_mps", "description",
    }
    with source.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("simulation CSV is missing required columns")
        return [_parse_record(row) for row in reader]


def _parse_record(row: dict) -> FrameRecord:
    try:
        simulated = row.get("simulated", True)
        if isinstance(simulated, str):
            simulated = simulated.strip().lower() in {"true", "1", "yes"}
        frame = FrameRecord(
            frame_id=str(row["frame_id"]),
            timestamp=str(row["timestamp"]),
            drone_location=str(row["drone_location"]),
            lat=float(row["lat"]),
            lon=float(row["lon"]),
            altitude_m=float(row["altitude_m"]),
            speed_mps=float(row["speed_mps"]),
            description=str(row["description"]),
            simulated=bool(simulated),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("simulation record contains missing or invalid fields") from exc
    return frame.validate()
