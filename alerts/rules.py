"""Deterministic alert rules over indexed detections."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Dict, Iterable, List

import config


def evaluate_alerts(frames: Iterable[Dict], detections: Iterable[Dict]) -> List[Dict[str, str]]:
    frame_by_id = {frame["frame_id"]: frame for frame in frames}
    grouped = defaultdict(list)
    for detection in detections:
        frame = frame_by_id.get(detection["frame_id"])
        if frame:
            group_value = (
                detection["label"].lower()
                if detection["object_type"] == "vehicle" and detection["subtype"] == "truck"
                else frame["drone_location"].lower()
            )
            grouped[(detection["object_type"], detection["subtype"], group_value)].append(
                (frame, detection)
            )

    alerts: Dict[str, Dict[str, str]] = {}
    for (object_type, subtype, group_value), observations in grouped.items():
        observations.sort(key=lambda pair: pair[0]["timestamp"])
        first_frame = observations[0][0]
        latest_frame = observations[-1][0]
        zone = first_frame["drone_location"]
        if object_type == "person" and group_value == "main gate":
            loitering = [
                (frame, detection) for frame, detection in observations
                if detection["activity"] == "loitering"
            ]
            clusters = []
            for item in loitering:
                moment = datetime.fromisoformat(item[0]["timestamp"])
                if not clusters or (moment - datetime.fromisoformat(
                    clusters[-1][-1][0]["timestamp"]
                )).total_seconds() > config.LOITER_MAX_GAP_MINUTES * 60:
                    clusters.append([item])
                else:
                    clusters[-1].append(item)
            for cluster in clusters:
                first, latest = cluster[0][0], cluster[-1][0]
                duration = (
                    datetime.fromisoformat(latest["timestamp"])
                    - datetime.fromisoformat(first["timestamp"])
                ).total_seconds()
                if (
                    len(cluster) >= config.LOITER_MIN_OBSERVATIONS
                    and duration >= config.LOITER_MINUTES * 60
                ):
                    key = f"loitering:{zone}:{first['timestamp'][:10]}:{first['frame_id']}"
                    alerts[key] = _make_alert(
                        key, "high", "Loitering",
                        f"Person loitering near {zone} across {len(cluster)} observations.",
                        first, latest,
                    )
        if object_type == "vehicle" and subtype == "truck":
            if len(observations) >= config.REPEAT_VEHICLE_MIN_OBSERVATIONS:
                zones = sorted({item[0]["drone_location"] for item in observations})
                location = zones[0] if len(zones) == 1 else "multiple locations"
                key = f"repeat-vehicle:{subtype}:{first_frame['timestamp'][:10]}"
                alerts[key] = _make_alert(
                    key, "medium", "Repeat vehicle",
                    f"Truck observed {len(observations)} times at {location}.",
                    first_frame, latest_frame,
                )
        night_by_zone = defaultdict(list)
        for frame, detection in observations:
            zone = frame["drone_location"]
            if not config.ZONES.get(zone, {}).get("restricted"):
                continue
            hour = datetime.fromisoformat(frame["timestamp"]).hour
            if hour >= config.RESTRICTED_START_HOUR or hour < config.RESTRICTED_END_HOUR:
                night_by_zone[zone].append((frame, detection))
        for zone, night_observations in night_by_zone.items():
            night_observations.sort(key=lambda pair: pair[0]["timestamp"])
            clusters = []
            for item in night_observations:
                moment = datetime.fromisoformat(item[0]["timestamp"])
                if not clusters or (moment - datetime.fromisoformat(
                    clusters[-1][-1][0]["timestamp"]
                )).total_seconds() > config.ALERT_INCIDENT_GAP_MINUTES * 60:
                    clusters.append([item])
                else:
                    clusters[-1].append(item)
            for cluster in clusters:
                first, latest = cluster[0][0], cluster[-1][0]
                span_minutes = int(
                    (datetime.fromisoformat(latest["timestamp"])
                     - datetime.fromisoformat(first["timestamp"])).total_seconds() // 60
                )
                key = f"restricted:{object_type}:{zone}:{first['timestamp'][:10]}:{first['frame_id']}"
                alerts[key] = _make_alert(
                    key, "high", "After-hours restricted zone",
                    f"{object_type.title()} detected in restricted zone {zone} across "
                    f"{len(cluster)} frame(s) over {span_minutes} minute(s).",
                    first, latest,
                )
    return list(alerts.values())


def _make_alert(key: str, severity: str, category: str, message: str,
                first: Dict, latest: Dict) -> Dict[str, str]:
    return {
        "alert_key": key,
        "severity": severity,
        "category": category,
        "message": message,
        "first_seen": first["timestamp"],
        "last_seen": latest["timestamp"],
        "location": latest["drone_location"],
        "frame_id": latest["frame_id"],
    }
