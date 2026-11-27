"""Frame ingestion: validate, analyze, persist, and evaluate alerts."""
from __future__ import annotations

from typing import Iterable, List

from alerts.rules import evaluate_alerts
from database.db import Database
from telemetry.models import FrameRecord
from vision.analyzer import analyze_description


class ProcessingPipeline:
    def __init__(self, database: Database):
        self.database = database

    def process(self, frames: Iterable[FrameRecord]) -> List[dict]:
        records = [frame.validate().to_dict() for frame in frames]
        for frame in records:
            self.database.store_frame(frame)
            detections = analyze_description(frame["description"])
            self.database.store_detections(frame["frame_id"], detections)
        all_frames = self.database.query_frames()
        all_detections = self.database.get_detections()
        alerts = evaluate_alerts(all_frames, all_detections)
        self.database.store_alerts(alerts)
        return alerts
