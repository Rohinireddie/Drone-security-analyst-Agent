"""Small repeatable ingestion timing check; results are informational, not a benchmark claim."""
from __future__ import annotations

import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database.db import Database
from indexing.pipeline import ProcessingPipeline
from telemetry.models import FrameRecord


def main(count: int = 1000) -> None:
    start = datetime(2026, 1, 1)
    frames = [
        FrameRecord(
            frame_id=f"LOAD-{number:06d}",
            timestamp=(start + timedelta(seconds=number)).isoformat(),
            drone_location="courtyard",
            lat=37.4215,
            lon=-122.084,
            altitude_m=30.0,
            speed_mps=2.0,
            description="Routine simulated patrol frame; no person or vehicle visible.",
        )
        for number in range(count)
    ]
    with Database(":memory:") as database:
        began = time.perf_counter()
        ProcessingPipeline(database).process(frames)
        elapsed = time.perf_counter() - began
        rate = count / elapsed if elapsed else float("inf")
        print(f"Processed {count} simulated frames in {elapsed:.3f}s ({rate:.0f} frames/s)")
        print(f"Stored counts: {database.counts()}")


if __name__ == "__main__":
    main()
