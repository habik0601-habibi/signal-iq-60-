"""
signal_iq/utils/visualizer.py
-------------------------------
OpenCV-based frame visualisation utilities.

Draws bounding boxes, lane overlays, signal state badges, and density bars
directly onto a BGR numpy frame for debugging and demo purposes.
"""

from __future__ import annotations

import logging
from typing import Optional

import cv2
import numpy as np

logger = logging.getLogger(__name__)

# Colour palette (BGR)
_COLOURS_BGR: dict[str, tuple[int, int, int]] = {
    "car":        (100, 210, 80),
    "truck":      (60, 180, 240),
    "bus":        (50, 120, 255),
    "motorcycle": (200, 130, 50),
    "bicycle":    (230, 200, 50),
    "emergency":  (50, 50, 255),
    "default":    (180, 180, 180),
}

_SIGNAL_COLOURS_BGR: dict[str, tuple[int, int, int]] = {
    "GREEN":   (50, 220, 50),
    "YELLOW":  (50, 200, 220),
    "RED":     (50, 50, 220),
    "ALL_RED": (30, 30, 180),
}


class Visualizer:
    """
    Draws Signal-IQ diagnostics onto video frames.

    Parameters
    ----------
    font_scale : float
        OpenCV font scale for all text overlays.
    thickness : int
        Line / text thickness in pixels.
    alpha : float
        Transparency alpha for filled overlays (0.0 = fully transparent,
        1.0 = fully opaque).
    """

    def __init__(
        self,
        font_scale: float = 0.55,
        thickness: int = 1,
        alpha: float = 0.45,
    ) -> None:
        self.font_scale = font_scale
        self.thickness = thickness
        self.alpha = alpha
        self._font = cv2.FONT_HERSHEY_SIMPLEX

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def draw_detections(self, frame: np.ndarray, detections: list[dict]) -> np.ndarray:
        """
        Draw bounding boxes and class labels for a list of detections.

        Parameters
        ----------
        frame : np.ndarray
            BGR image to draw on (modified in-place).
        detections : list[dict]
            Detection dicts from
            :class:`~signal_iq.detection.detector.VehicleDetector`.

        Returns
        -------
        np.ndarray
            Annotated frame (same object as *frame*).
        """
        for det in detections:
            x1, y1, x2, y2 = det["bbox"]
            cls = det.get("class_name", "default").lower()
            conf = det.get("confidence", 0.0)
            color = _COLOURS_BGR.get(cls, _COLOURS_BGR["default"])

            # Bounding box
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, self.thickness + 1)

            # Label background
            label = f"{cls} {conf:.2f}"
            (tw, th), _ = cv2.getTextSize(label, self._font, self.font_scale, self.thickness)
            cv2.rectangle(frame, (x1, y1 - th - 6), (x1 + tw + 4, y1), color, -1)
            cv2.putText(
                frame, label,
                (x1 + 2, y1 - 4),
                self._font, self.font_scale,
                (0, 0, 0), self.thickness, cv2.LINE_AA,
            )
        return frame

    def draw_lane_overlays(
        self,
        frame: np.ndarray,
        polygons: list[np.ndarray],
        state: Optional[dict] = None,
    ) -> np.ndarray:
        """
        Draw semi-transparent lane polygons with density / queue overlays.

        Parameters
        ----------
        frame : np.ndarray
            BGR image to annotate (modified in-place).
        polygons : list[np.ndarray]
            Lane polygons, e.g. from
            :attr:`~signal_iq.detection.lane_mapper.LaneMapper.polygons`.
        state : dict or None
            Per-lane state dict from StateExtractor.  If provided, density
            and queue information are rendered inside each polygon.

        Returns
        -------
        np.ndarray
            Annotated frame.
        """
        overlay = frame.copy()

        for i, poly in enumerate(polygons):
            lane_key = f"lane_{i}"
            lane_state = state.get(lane_key, {}) if state else {}
            density = lane_state.get("density", 0.0)

            # Colour intensity based on density (green → red)
            g = int(220 * (1.0 - density))
            r = int(220 * density)
            color = (0, g, r)  # BGR

            cv2.fillPoly(overlay, [poly], color)
            cv2.polylines(frame, [poly], True, color, 2)

            # Centroid label
            M = cv2.moments(poly)
            if M["m00"] != 0:
                cx = int(M["m10"] / M["m00"])
                cy = int(M["m01"] / M["m00"])
                count = lane_state.get("count", 0)
                queue = lane_state.get("queue_length", 0)
                lines = [
                    f"Lane {i}",
                    f"N={count}",
                    f"ρ={density:.2f}",
                    f"Q={queue}",
                ]
                for j, txt in enumerate(lines):
                    cv2.putText(
                        frame, txt,
                        (cx - 28, cy - 24 + j * 18),
                        self._font, self.font_scale,
                        (255, 255, 255), self.thickness, cv2.LINE_AA,
                    )

        cv2.addWeighted(overlay, self.alpha, frame, 1 - self.alpha, 0, frame)
        return frame

    def draw_signal_state(
        self,
        frame: np.ndarray,
        signal_state: dict,
    ) -> np.ndarray:
        """
        Draw a signal-state badge panel in the top-right corner of the frame.

        Parameters
        ----------
        frame : np.ndarray
            BGR image to annotate (modified in-place).
        signal_state : dict
            Output of
            :meth:`~signal_iq.controller.signal_phase.SignalPhaseManager.get_current_state`.

        Returns
        -------
        np.ndarray
            Annotated frame.
        """
        h, w = frame.shape[:2]
        panel_w = 160
        panel_x = w - panel_w - 8
        pad = 6
        row_h = 22
        panel_h = len(signal_state) * row_h + pad * 2
        panel_y = 8

        # Background
        overlay = frame.copy()
        cv2.rectangle(
            overlay,
            (panel_x - pad, panel_y - pad),
            (w - 8, panel_y + panel_h),
            (20, 20, 20),
            -1,
        )
        cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)

        for idx, (lane_key, info) in enumerate(sorted(signal_state.items())):
            sig = info.get("signal", "RED")
            rem = info.get("remaining", 0.0)
            color = _SIGNAL_COLOURS_BGR.get(sig, (180, 180, 180))
            y = panel_y + idx * row_h + row_h // 2
            # Signal dot
            cv2.circle(frame, (panel_x, y), 6, color, -1)
            label = f"{lane_key}: {sig:<7} {rem:>4.0f}s"
            cv2.putText(
                frame, label,
                (panel_x + 12, y + 5),
                self._font, 0.45,
                (230, 230, 230), 1, cv2.LINE_AA,
            )
        return frame

    def draw_density_bars(
        self,
        frame: np.ndarray,
        state: dict,
    ) -> np.ndarray:
        """
        Draw horizontal density progress bars in the bottom-left corner.

        Parameters
        ----------
        frame : np.ndarray
            BGR image to annotate (modified in-place).
        state : dict
            Per-lane state dict from StateExtractor.

        Returns
        -------
        np.ndarray
            Annotated frame.
        """
        h, w = frame.shape[:2]
        bar_w = 180
        bar_h = 12
        pad = 6
        start_x = 8
        start_y = h - (len(state) * (bar_h + pad)) - 20

        for i, (lane_key, info) in enumerate(sorted(state.items())):
            density = info.get("density", 0.0)
            count = info.get("count", 0)
            y = start_y + i * (bar_h + pad)
            fill = int(bar_w * density)

            # Background bar
            cv2.rectangle(frame, (start_x, y), (start_x + bar_w, y + bar_h), (50, 50, 50), -1)
            # Fill bar (green → red)
            g = int(200 * (1.0 - density))
            r = int(200 * density)
            if fill > 0:
                cv2.rectangle(frame, (start_x, y), (start_x + fill, y + bar_h), (0, g, r), -1)
            cv2.rectangle(frame, (start_x, y), (start_x + bar_w, y + bar_h), (100, 100, 100), 1)

            # Label
            label = f"{lane_key}  n={count}  ρ={density:.2f}"
            cv2.putText(
                frame, label,
                (start_x + bar_w + 6, y + bar_h - 2),
                self._font, 0.42,
                (200, 200, 200), 1, cv2.LINE_AA,
            )
        return frame

    def annotate_frame(
        self,
        frame: np.ndarray,
        detections: list[dict],
        polygons: list[np.ndarray],
        state: dict,
        signal_state: dict,
    ) -> np.ndarray:
        """
        Apply all annotations in a single convenience call.

        Order: lane overlays → detections → signal badges → density bars.

        Parameters
        ----------
        frame : np.ndarray
            Raw BGR frame.
        detections : list[dict]
            Vehicle detections.
        polygons : list[np.ndarray]
            Lane region polygons.
        state : dict
            Per-lane traffic state.
        signal_state : dict
            Per-lane signal phase state.

        Returns
        -------
        np.ndarray
            Fully annotated frame.
        """
        self.draw_lane_overlays(frame, polygons, state)
        self.draw_detections(frame, detections)
        self.draw_signal_state(frame, signal_state)
        self.draw_density_bars(frame, state)
        return frame

    def __repr__(self) -> str:  # noqa: D401
        """String representation of the visualizer."""
        return (
            f"Visualizer(font_scale={self.font_scale}, "
            f"thickness={self.thickness}, alpha={self.alpha})"
        )
