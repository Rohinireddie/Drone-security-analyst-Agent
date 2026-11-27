"""Seeded generator for illustrative frame descriptions and drone telemetry."""
from __future__ import annotations

import csv
import json
import random
from pathlib import Path
from typing import List, Optional

import config
from telemetry.models import FrameRecord

_SCENARIO = (
    ("00:01", "main gate", "Person standing by the entrance, looking around."),
    ("00:08", "main gate", "Person pacing near the main gate."),
    ("00:16", "main gate", "Same person still pacing near the main gate."),
    ("11:25", "courtyard", "Delivery van stopped briefly in the courtyard."),
    ("12:00", "garage", "Blue Ford F150 parked beside the garage."),
    ("12:30", "main gate", "Blue Ford F150 entering through the main gate."),
    ("14:10", "east perimeter", "Person walking along the east perimeter."),
    ("14:18", "east perimeter", "Person continuing along the east perimeter."),
    ("21:48", "garage", "White sedan parked at the garage."),
    ("23:41", "main gate", "Vehicle seen near the restricted main gate after hours."),
    ("23:48", "main gate", "Person entering the restricted main gate after hours."),
    ("23:55", "main gate", "Person remains near the restricted main gate."),
)


def build_frames(seed: int = 42, date: str = config.SIMULATION_DATE) -> List[FrameRecord]:
    rng = random.Random(seed)
    records = []
    for number, (time_text, zone, description) in enumerate(_SCENARIO, start=1):
        lat = 37.4215 + rng.uniform(-0.0003, 0.0003)
        lon = -122.0840 + rng.uniform(-0.0003, 0.0003)
        hour, minute = (int(value) for value in time_text.split(":"))
        records.append(FrameRecord(
            frame_id=f"F{number:04d}",
            timestamp=f"{date}T{hour:02d}:{minute:02d}:00",
            drone_location=zone,
            lat=round(lat, 6),
            lon=round(lon, 6),
            altitude_m=round(rng.uniform(24.0, 42.0), 1),
            speed_mps=round(rng.uniform(0.0, 6.5), 2),
            description=description,
        ).validate())
    return records


def write_sample_data(
    frames: Optional[List[FrameRecord]] = None,
    json_path: Path = config.SAMPLE_JSON_PATH,
    csv_path: Path = config.SAMPLE_CSV_PATH,
) -> List[FrameRecord]:
    records = frames if frames is not None else build_frames()
    json_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "_label": config.DATA_LABEL,
        "property": config.SIMULATED_PROPERTY,
        "frames": [frame.to_dict() for frame in records],
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    columns = list(records[0].to_dict()) if records else list(FrameRecord.__dataclass_fields__)
    with csv_path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=columns)
        writer.writeheader()
        writer.writerows(frame.to_dict() for frame in records)
    return records
