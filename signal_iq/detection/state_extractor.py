"""
signal_iq/detection/state_extractor.py
-----------------------------------------
Converts lane-mapped detections into a structured per-lane state vector.

The state is used downstream by both the rule-based and RL signal
controllers to make green-time decisions.
"""

from __future__ import annotations

import logging

from signal_iq.config import DENSITY_HIGH_AT, DENSITY_MEDIUM_AT, MAX_VEHICLES_PER_LANE, STOP_LINE_RATIO

logger = logging.getLogger(__name__)


def density_level(count: float, medium_at: float = DENSITY_MEDIUM_AT, high_at: float = DENSITY_HIGH_AT) -> str:
    """Low / Medium / High label for the vehicles in one approach's camera zone (FR-10)."""
    if count >= high_at:
        return "High"
    if count >= medium_at:
        return "Medium"
    return "Low"


def _bbox_bottom_y(bbox: list[int]) -> int:
    """Return the bottom y-coordinate of a bounding box ``[x1,y1,x2,y2]``."""
    return bbox[3]


class StateExtractor:
    """
    Computes per-lane traffic state metrics from lane-mapped detections.

    Parameters
    ----------
    frame_height : int
        Height of the video frame in pixels; used to determine the
        stop-line position for queue calculation.
    stop_line_ratio : float
        Fraction of *frame_height* at which the stop line is placed.
        Vehicles whose bounding-box bottom edge is at or beyond this
        y-coordinate are considered to be queuing.
    max_vehicles : int
        Expected maximum number of vehicles per lane; used as the
        denominator when computing *density*.
    """

    def __init__(
        self,
        frame_height: int,
        stop_line_ratio: float = STOP_LINE_RATIO,
        max_vehicles: int = MAX_VEHICLES_PER_LANE,
    ) -> None:
        self.frame_height = frame_height
        self.stop_line_y: int = int(frame_height * stop_line_ratio)
        self.max_vehicles = max_vehicles
        logger.info(
            "StateExtractor initialised — frame_height=%d, stop_line_y=%d, max_vehicles=%d.",
            frame_height,
            self.stop_line_y,
            max_vehicles,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _compute_queue_length(self, detections: list[dict]) -> int:
        """
        Count vehicles whose bottom edge is at or beyond the stop line.

        A vehicle is considered to be queuing when it has reached the end of
        the drivable lane and is waiting for a green signal.
        """
        return sum(
            1 for det in detections if _bbox_bottom_y(det["bbox"]) >= self.stop_line_y
        )

    def _compute_density(self, count: int) -> float:
        """
        Compute normalised lane density in the range ``[0.0, 1.0]``.

        Parameters
        ----------
        count : int
            Number of vehicles currently in the lane.

        Returns
        -------
        float
            ``min(count / max_vehicles, 1.0)``
        """
        return min(count / max(self.max_vehicles, 1), 1.0)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def extract(self, lane_detections: dict[str, list[dict]]) -> dict[str, dict]:
        """
        Compute the traffic state for every lane.

        Parameters
        ----------
        lane_detections : dict[str, list[dict]]
            Output of :meth:`~signal_iq.detection.lane_mapper.LaneMapper.assign`.
            Keys are ``"lane_0"``, ``"lane_1"``, etc.

        Returns
        -------
        dict[str, dict]
            Structured state::

                {
                    "lane_0": {
                        "count":        int,    # total vehicles in lane
                        "density":      float,  # normalised 0.0–1.0
                        "queue_length": int,    # vehicles at stop line
                    },
                    "lane_1": { ... },
                    ...
                }
        """
        state: dict[str, dict] = {}
        for lane_key, detections in lane_detections.items():
            count = len(detections)
            density = self._compute_density(count)
            queue_len = self._compute_queue_length(detections)
            state[lane_key] = {
                "count": count,
                "density": round(density, 4),
                "queue_length": queue_len,
            }
            logger.debug(
                "Lane %s — count=%d, density=%.3f, queue=%d",
                lane_key,
                count,
                density,
                queue_len,
            )
        return state

    def __repr__(self) -> str:  # noqa: D401
        """String representation of the state extractor."""
        return (
            f"StateExtractor(frame_height={self.frame_height}, "
            f"stop_line_y={self.stop_line_y}, max_vehicles={self.max_vehicles})"
        )
