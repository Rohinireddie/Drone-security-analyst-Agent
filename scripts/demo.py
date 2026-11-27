"""Run the end-to-end simulated patrol demo."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config
from agent.analyst import LocalAnalyst
from database.db import Database
from indexing.index import FrameIndex
from indexing.pipeline import ProcessingPipeline
from telemetry.simulator import build_frames, write_sample_data


def main() -> None:
    frames = build_frames()
    write_sample_data(frames)
    with Database(config.DATABASE_PATH) as database:
        alerts = ProcessingPipeline(database).process(frames)
        print(f"{config.DATA_LABEL}: processed {len(frames)} frames")
        print(f"Indexed records: {database.counts()}")
        print("\nAlerts:")
        for alert in alerts:
            print(f"- [{alert['severity'].upper()}] {alert['message']}")
        analyst = LocalAnalyst(FrameIndex(database))
        print("\nAnalyst query: show truck events")
        print(analyst.answer("show truck events"))


if __name__ == "__main__":
    main()
