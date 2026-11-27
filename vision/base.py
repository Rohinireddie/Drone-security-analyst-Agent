"""Interfaces for caption sources used by frame analysis."""
from typing import Protocol


class Captioner(Protocol):
    def caption(self, image_path: str) -> str:
        """Return a short description for one image frame."""
