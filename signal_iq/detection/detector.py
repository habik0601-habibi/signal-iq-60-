"""
signal_iq/detection/detector.py
--------------------------------
YOLOv8-based vehicle detector.

Loads a pretrained YOLOv8 model and provides a single ``detect`` method
that accepts a raw BGR numpy frame and returns a list of detection dicts
filtered to vehicle classes only.
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np

from signal_iq.config import (
    EMERGENCY_CLASSES,
    VEHICLE_CLASSES,
    YOLO_CONFIDENCE_THRESHOLD,
    YOLO_DEVICE,
    YOLO_IOU_THRESHOLD,
    YOLO_MODEL_PATH,
)

logger = logging.getLogger(__name__)


def resolve_device(device: str) -> str:
    """``"auto"`` -> ``"cuda:0"`` when PyTorch sees a GPU, else ``"cpu"``; anything else is returned unchanged."""
    if device != "auto":
        return device
    try:
        import torch

        return "cuda:0" if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"


class VehicleDetector:
    """
    Wraps a YOLOv8 model to detect vehicles in a single image frame.

    Parameters
    ----------
    model_path : str
        Path to the YOLO ``.pt`` weights file (default: yolov8n.pt).
    confidence : float
        Minimum confidence score to keep a detection.
    iou : float
        IoU threshold for non-maximum suppression.
    device : str
        Torch device string, e.g. ``"cpu"``, ``"cuda"``, ``"mps"``.
    """

    def __init__(
        self,
        model_path: str = YOLO_MODEL_PATH,
        confidence: float = YOLO_CONFIDENCE_THRESHOLD,
        iou: float = YOLO_IOU_THRESHOLD,
        device: str = YOLO_DEVICE,
    ) -> None:
        self.model_path = model_path
        self.confidence = confidence
        self.iou = iou
        self.device = resolve_device(device)
        self._model: Any = None
        self._load_model()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _load_model(self) -> None:
        """Load YOLOv8 weights from *model_path*. Downloads if not cached."""
        try:
            from ultralytics import YOLO  # type: ignore

            logger.info("Loading YOLO model from '%s' on device '%s'", self.model_path, self.device)
            self._model = YOLO(self.model_path)
            logger.info("YOLO model loaded successfully.")
        except ImportError as exc:
            raise ImportError(
                "ultralytics is required for VehicleDetector. "
                "Install it with: pip install ultralytics"
            ) from exc

    def _is_vehicle(self, class_name: str) -> bool:
        """Return ``True`` if *class_name* is a recognised vehicle class (emergency classes included)."""
        name = class_name.lower()
        return name in VEHICLE_CLASSES or name in EMERGENCY_CLASSES

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def detect(self, frame: np.ndarray) -> list[dict]:
        """
        Run vehicle detection on a single BGR image frame.

        Parameters
        ----------
        frame : np.ndarray
            A BGR image as returned by ``cv2.imread`` or ``cv2.VideoCapture``.

        Returns
        -------
        list[dict]
            Each dict has keys:
            - ``"bbox"``       : ``[x1, y1, x2, y2]`` in pixel coords
            - ``"confidence"`` : float in ``[0, 1]``
            - ``"class_name"`` : lowercase COCO class label
        """
        if self._model is None:
            raise RuntimeError("YOLO model is not loaded.")

        results = self._model.predict(
            source=frame,
            conf=self.confidence,
            iou=self.iou,
            device=self.device,
            verbose=False,
        )

        detections: list[dict] = []
        for result in results:
            if result.boxes is None:
                continue
            boxes = result.boxes
            for box in boxes:
                class_id = int(box.cls[0].item())
                class_name = self._model.names[class_id].lower()
                if not self._is_vehicle(class_name):
                    continue
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                conf = float(box.conf[0].item())
                detections.append(
                    {
                        "bbox": [int(x1), int(y1), int(x2), int(y2)],
                        "confidence": round(conf, 4),
                        "class_name": class_name,
                    }
                )

        logger.debug("Detected %d vehicle(s) in frame.", len(detections))
        return detections

    def __repr__(self) -> str:  # noqa: D401
        """String representation of the detector."""
        return (
            f"VehicleDetector(model='{self.model_path}', "
            f"conf={self.confidence}, iou={self.iou}, device='{self.device}')"
        )
