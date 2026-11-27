"""CSV export for indexed frame records."""
import csv
from pathlib import Path

from database.db import Database


def export_frames(database: Database, destination: str | Path, **filters) -> int:
    rows = database.query_frames(**filters)
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = ("frame_id", "timestamp", "drone_location", "lat", "lon",
               "altitude_m", "speed_mps", "description")
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=columns)
        writer.writeheader()
        writer.writerows({key: row[key] for key in columns} for row in rows)
    return len(rows)
