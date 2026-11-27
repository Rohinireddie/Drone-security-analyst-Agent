"""Frame-by-frame adapters for timestamped video-frame manifests."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator

from vision.base import Captioner
from vision.analyzer import analyze_description


@dataclass(frozen=True)
class VideoFrame:
    frame_id: str
    timestamp: str
    image_path: str


def analyze_video_frames(
    frames: Iterable[VideoFrame],
    captioner: Captioner,
) -> Iterator[tuple[VideoFrame, str, list[dict[str, str]]]]:
    """Caption and analyze each frame in order; no video file is uploaded or streamed."""
    for frame in frames:
        caption = captioner.caption(frame.image_path)
        yield frame, caption, analyze_description(caption)


def load_manifest(path: str | Path) -> list[VideoFrame]:
    """Load a small JSON manifest with frame_id, timestamp, and image_path fields."""
    import json

    manifest_path = Path(path)
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Frame manifest not found: {manifest_path}")
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("frame manifest must be a JSON array")
    frames = []
    for row in payload:
        try:
            frames.append(VideoFrame(
                frame_id=str(row["frame_id"]),
                timestamp=str(row["timestamp"]),
                image_path=str(row["image_path"]),
            ))
        except (KeyError, TypeError) as exc:
            raise ValueError("each manifest row needs frame_id, timestamp, image_path") from exc
    return frames
