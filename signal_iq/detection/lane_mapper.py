"""
signal_iq/detection/lane_mapper.py
------------------------------------
Maps vehicle detections to individual lane regions.

Lane regions are defined as arbitrary polygons so that real-world
camera perspectives (trapezoids, angled views) can be accommodated.
By default the frame is divided into equal vertical strips.
"""

from __future__ import annotations

import logging
from typing import Optional

import numpy as np

from signal_iq.config import DEFAULT_NUM_LANES

logger = logging.getLogger(__name__)


def _bbox_centre(bbox: list[int]) -> tuple[int, int]:
    """Return the (cx, cy) centre-point of a bounding box ``[x1,y1,x2,y2]``."""
    x1, y1, x2, y2 = bbox
    return (x1 + x2) // 2, (y1 + y2) // 2


def _point_in_polygon(point: tuple[int, int], polygon: np.ndarray) -> bool:
    """
    Ray-casting algorithm to test whether *point* lies inside *polygon*.

    Parameters
    ----------
    point : tuple[int, int]
        (x, y) pixel coordinate to test.
    polygon : np.ndarray
        Shape ``(N, 2)`` array of ``(x, y)`` vertices.

    Returns
    -------
    bool
        ``True`` if the point is inside the polygon.
    """
    px, py = point
    n = len(polygon)
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / (yj - yi + 1e-9) + xi):
            inside = not inside
        j = i
    return inside


class LaneMapper:
    """
    Partitions a frame into lane regions and assigns detections to lanes.

    Parameters
    ----------
    frame_width : int
        Width of the video frame in pixels.
    frame_height : int
        Height of the video frame in pixels.
    num_lanes : int
        Number of lanes to create (used only when *polygons* is ``None``).
    polygons : list[list[tuple[int,int]]] or None
        Optional list of custom lane polygons. Each element is a list of
        ``(x, y)`` vertices defining one lane region.  If ``None``, the frame
        is divided into ``num_lanes`` equal vertical strips.
    """

    def __init__(
        self,
        frame_width: int,
        frame_height: int,
        num_lanes: int = DEFAULT_NUM_LANES,
        polygons: Optional[list[list[tuple[int, int]]]] = None,
    ) -> None:
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.num_lanes = num_lanes if polygons is None else len(polygons)
        self._polygons: list[np.ndarray] = self._build_polygons(polygons)
        logger.info(
            "LaneMapper initialised with %d lane(s) on frame %dx%d.",
            self.num_lanes,
            frame_width,
            frame_height,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_polygons(self, custom: Optional[list[list[tuple[int, int]]]]) -> list[np.ndarray]:
        """Build numpy polygon arrays from either custom input or defaults."""
        if custom is not None:
            return [np.array(poly, dtype=np.int32) for poly in custom]

        # Default: vertical strips spanning the full frame height
        strip_w = self.frame_width // self.num_lanes
        polys: list[np.ndarray] = []
        for i in range(self.num_lanes):
            x_start = i * strip_w
            x_end = x_start + strip_w if i < self.num_lanes - 1 else self.frame_width
            poly = np.array(
                [
                    [x_start, 0],
                    [x_end, 0],
                    [x_end, self.frame_height],
                    [x_start, self.frame_height],
                ],
                dtype=np.int32,
            )
            polys.append(poly)
        return polys

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def polygons(self) -> list[np.ndarray]:
        """Read-only access to the list of lane polygon arrays."""
        return self._polygons

    def get_polygon(self, lane_idx: int) -> np.ndarray:
        """
        Return the polygon for lane *lane_idx*.

        Parameters
        ----------
        lane_idx : int
            Zero-based lane index.

        Returns
        -------
        np.ndarray
            Shape ``(N, 2)`` polygon vertex array.
        """
        return self._polygons[lane_idx]

    def assign(self, detections: list[dict]) -> dict[str, list[dict]]:
        """
        Assign each detection to the lane whose polygon contains its centre.

        Detections that fall outside all lane polygons are discarded.

        Parameters
        ----------
        detections : list[dict]
            Raw detections from :class:`~signal_iq.detection.detector.VehicleDetector`.

        Returns
        -------
        dict[str, list[dict]]
            Mapping ``{"lane_0": [...], "lane_1": [...], ...}`` where each
            value is the subset of detections assigned to that lane.
        """
        result: dict[str, list[dict]] = {f"lane_{i}": [] for i in range(self.num_lanes)}

        for det in detections:
            centre = _bbox_centre(det["bbox"])
            assigned = False
            for i, poly in enumerate(self._polygons):
                if _point_in_polygon(centre, poly):
                    result[f"lane_{i}"].append(det)
                    assigned = True
                    break
            if not assigned:
                logger.debug("Detection centre %s outside all lane polygons — skipped.", centre)

        logger.debug("Lane assignment: %s", {k: len(v) for k, v in result.items()})
        return result

    def __repr__(self) -> str:  # noqa: D401
        """String representation of the lane mapper."""
        return (
            f"LaneMapper(frame={self.frame_width}x{self.frame_height}, "
            f"num_lanes={self.num_lanes})"
        )
