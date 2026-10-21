"""
signal_iq/controller/emergency_override.py
-------------------------------------------
Detects emergency vehicles and triggers an immediate green override on
the lane where the emergency vehicle is present.

Detection is confirmed only when the same lane registers an emergency vehicle
with confidence ≥ ``EMERGENCY_CONFIDENCE_THRESHOLD`` for at least
``EMERGENCY_CONSECUTIVE_FRAMES`` consecutive frames to reduce false positives.
"""

from __future__ import annotations

import logging
from collections import defaultdict

from signal_iq.config import (
    EMERGENCY_CLASS,
    EMERGENCY_CONFIDENCE_THRESHOLD,
    EMERGENCY_CONSECUTIVE_FRAMES,
    EMERGENCY_GREEN_DURATION,
)

logger = logging.getLogger(__name__)


class EmergencyOverride:
    """
    Monitors lane state for emergency vehicles and issues green overrides.

    The override fires when ``EMERGENCY_CONSECUTIVE_FRAMES`` consecutive
    frames all carry an emergency detection (class name ``"emergency"`` or
    the ``"emergency"`` flag) on the same lane with confidence ≥ threshold.

    Parameters
    ----------
    confidence_threshold : float
        Minimum YOLO confidence required to count an emergency detection.
    consecutive_frames : int
        Number of consecutive confirming frames before triggering.
    green_duration : int
        Green time (seconds) granted to the emergency lane on override.
    emergency_class : str
        YOLO class name treated as an emergency vehicle.
    phase_manager : SignalPhaseManager or None
        If provided, :meth:`trigger` will call ``force_green`` directly.
        Otherwise callers must react to the return value of :meth:`update`.
    """

    def __init__(
        self,
        confidence_threshold: float = EMERGENCY_CONFIDENCE_THRESHOLD,
        consecutive_frames: int = EMERGENCY_CONSECUTIVE_FRAMES,
        green_duration: int = EMERGENCY_GREEN_DURATION,
        emergency_class: str = EMERGENCY_CLASS,
        phase_manager=None,  # type: ignore[assignment]
    ) -> None:
        self.confidence_threshold = confidence_threshold
        self.consecutive_frames = consecutive_frames
        self.green_duration = green_duration
        self.emergency_class = emergency_class.lower()
        self._phase_manager = phase_manager
        # Per-lane rolling confirmation counter
        self._frame_counters: dict[str, int] = defaultdict(int)
        logger.info(
            "EmergencyOverride initialised — threshold=%.2f, frames=%d, duration=%ds",
            confidence_threshold,
            consecutive_frames,
            green_duration,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _detect_emergency_in_lane(
        self, lane_key: str, detections: list[dict]
    ) -> bool:
        """
        Return ``True`` if any detection in *detections* qualifies as an
        emergency with sufficient confidence.

        Also handles the case where the state dict carries an explicit
        boolean ``"emergency"`` flag for programmatic overrides.
        """
        for det in detections:
            class_name: str = det.get("class_name", "").lower()
            confidence: float = det.get("confidence", 0.0)
            is_emergency_flag: bool = bool(det.get("emergency", False))
            if (class_name == self.emergency_class or is_emergency_flag) and (
                confidence >= self.confidence_threshold or is_emergency_flag
            ):
                logger.debug(
                    "Emergency candidate on %s — class='%s', conf=%.3f",
                    lane_key,
                    class_name,
                    confidence,
                )
                return True
        return False

    def _trigger(self, lane_key: str) -> None:
        """Execute the emergency override — force green on *lane_key*."""
        lane_idx = int(lane_key.split("_")[1])
        logger.warning(
            "🚨 EMERGENCY OVERRIDE triggered on %s for %ds!",
            lane_key,
            self.green_duration,
        )
        if self._phase_manager is not None:
            self._phase_manager.force_green(lane_idx, self.green_duration)
        # Reset all counters after trigger
        self._frame_counters = defaultdict(int)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def update(self, lane_detections: dict[str, list[dict]]) -> str | None:
        """
        Process one frame of lane-level detections.

        Parameters
        ----------
        lane_detections : dict[str, list[dict]]
            Mapping of lane key → list of detection dicts, as returned by
            :class:`~signal_iq.detection.lane_mapper.LaneMapper`.

        Returns
        -------
        str or None
            The lane key (e.g. ``"lane_2"``) if an override was triggered
            this frame, otherwise ``None``.
        """
        triggered_lane: str | None = None

        for lane_key, detections in lane_detections.items():
            if self._detect_emergency_in_lane(lane_key, detections):
                self._frame_counters[lane_key] += 1
                logger.debug(
                    "%s emergency counter: %d/%d",
                    lane_key,
                    self._frame_counters[lane_key],
                    self.consecutive_frames,
                )
                if self._frame_counters[lane_key] >= self.consecutive_frames:
                    triggered_lane = lane_key
                    self._trigger(lane_key)
                    break  # Only one override at a time
            else:
                # Reset counter if no emergency this frame for this lane
                if self._frame_counters[lane_key] > 0:
                    logger.debug("%s emergency counter reset.", lane_key)
                self._frame_counters[lane_key] = 0

        return triggered_lane

    def update_from_state(self, state: dict, lane_detections: dict[str, list[dict]]) -> str | None:
        """
        Alternative update method that also checks the ``"emergency"`` boolean
        in the structured state dict (for programmatic/API-driven overrides).

        Parameters
        ----------
        state : dict
            Structured per-lane state dict, possibly containing an
            ``"emergency"`` boolean key.
        lane_detections : dict[str, list[dict]]
            Raw detection lists per lane.

        Returns
        -------
        str or None
            Triggered lane key or ``None``.
        """
        # Inject state-level emergency flags into detections
        annotated: dict[str, list[dict]] = {}
        for lane_key, dets in lane_detections.items():
            lane_state = state.get(lane_key, {})
            if lane_state.get("emergency", False):
                # Inject a synthetic detection with flag set
                annotated[lane_key] = dets + [
                    {"class_name": self.emergency_class, "confidence": 1.0, "emergency": True}
                ]
            else:
                annotated[lane_key] = dets
        return self.update(annotated)

    def reset(self) -> None:
        """Reset all frame counters (e.g. after a scene change)."""
        self._frame_counters = defaultdict(int)
        logger.info("EmergencyOverride counters reset.")

    @property
    def frame_counters(self) -> dict[str, int]:
        """Current per-lane confirmation frame counts (read-only copy)."""
        return dict(self._frame_counters)

    def __repr__(self) -> str:  # noqa: D401
        """String representation of the emergency override module."""
        return (
            f"EmergencyOverride(threshold={self.confidence_threshold}, "
            f"frames={self.consecutive_frames}, duration={self.green_duration}s)"
        )
