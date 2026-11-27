"""Validated records used by the simulator and processing pipeline."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any, Dict


@dataclass(frozen=True)
class FrameRecord:
    frame_id: str
    timestamp: str
    drone_location: str
    lat: float
    lon: float
    altitude_m: float
    speed_mps: float
    description: str
    simulated: bool = True

    def validate(self) -> "FrameRecord":
        if not self.frame_id.strip():
            raise ValueError("frame_id must not be empty")
        if not self.drone_location.strip():
            raise ValueError("drone_location must not be empty")
        if not self.description.strip():
            raise ValueError("description must not be empty")
        try:
            datetime.fromisoformat(self.timestamp)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"timestamp must be ISO-8601: {self.timestamp!r}") from exc
        if not (-90 <= self.lat <= 90 and -180 <= self.lon <= 180):
            raise ValueError("latitude/longitude are out of range")
        if self.altitude_m < 0 or self.speed_mps < 0:
            raise ValueError("altitude and speed must be non-negative")
        if not self.simulated:
            raise ValueError("this prototype accepts simulated records only")
        return self

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FrameRecord":
        return cls(**data).validate()
