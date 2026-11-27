"""Simulated and optional local-only image captioners."""
from __future__ import annotations

from pathlib import Path


class SimulatedCaptioner:
    """Caption adapter for assignment frames that already have text descriptions."""

    def caption(self, image_path: str) -> str:
        raise ValueError(
            "SimulatedCaptioner accepts descriptions, not image paths; "
            "use caption_text(description) instead."
        )

    @staticmethod
    def caption_text(description: str) -> str:
        text = description.strip()
        if not text:
            raise ValueError("simulated description must not be empty")
        return text


class LocalBlipCaptioner:
    """Optional Hugging Face BLIP captioner restricted to a local model directory.

    Install the optional vision dependencies and download/approve a model separately.
    No model is downloaded by this class.
    """

    def __init__(self, model_directory: str | Path):
        model_path = Path(model_directory).expanduser().resolve()
        if not model_path.is_dir():
            raise FileNotFoundError(f"Local model directory does not exist: {model_path}")
        try:
            from PIL import Image
            from transformers import AutoProcessor, BlipForConditionalGeneration
            import torch
        except ImportError as exc:
            raise RuntimeError(
                "Local BLIP captioning requires optional dependencies: "
                "pip install -r requirements-vision.txt"
            ) from exc
        self._image_type = Image
        self._torch = torch
        self._processor = AutoProcessor.from_pretrained(
            str(model_path), local_files_only=True
        )
        self._model = BlipForConditionalGeneration.from_pretrained(
            str(model_path), local_files_only=True
        )
        self._model.eval()

    def caption(self, image_path: str) -> str:
        path = Path(image_path).expanduser()
        if not path.is_file():
            raise FileNotFoundError(f"Image frame not found: {path}")
        with self._image_type.open(path) as image:
            inputs = self._processor(images=image.convert("RGB"), return_tensors="pt")
        with self._torch.inference_mode():
            generated = self._model.generate(**inputs)
        captions = self._processor.batch_decode(generated, skip_special_tokens=True)
        if not captions or not captions[0].strip():
            raise RuntimeError(f"Caption model returned no caption for frame: {path}")
        return captions[0].strip()
