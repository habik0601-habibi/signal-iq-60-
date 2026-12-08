"""
signal_iq/api/models.py
------------------------
Pydantic request/response schemas for the Signal-IQ FastAPI backend.

All external API contracts are defined here to keep ``main.py`` clean.
"""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------


class AnalyzeRequest(BaseModel):
    """
    Request body for ``POST /analyze``.

    Attributes
    ----------
    image_b64 : str
        Base64-encoded image frame (JPEG or PNG).  The leading data-URI
        prefix (e.g. ``data:image/jpeg;base64,``) is stripped automatically.
    num_lanes : int
        Number of lanes to partition the frame into.
    """

    image_b64: str = Field(..., description="Base64-encoded image (JPEG/PNG).")
    num_lanes: int = Field(default=4, ge=1, le=8, description="Number of lanes.")

    @field_validator("image_b64")
    @classmethod
    def strip_data_uri(cls, v: str) -> str:
        """Remove optional ``data:<mime>;base64,`` prefix."""
        if "," in v and v.split(",", 1)[0].startswith("data:"):
            return v.split(",", 1)[1]
        return v


class OverrideRequest(BaseModel):
    """
    Request body for ``POST /override``.

    Attributes
    ----------
    lane_id : str
        Lane identifier to force green, e.g. ``"lane_2"``.
    duration : int
        Duration in seconds for the forced green phase.
    """

    lane_id: str = Field(..., pattern=r"^lane_\d+$", description="Lane ID, e.g. 'lane_2'.")
    duration: int = Field(default=30, ge=10, le=120, description="Forced green duration (seconds).")


class EmergencyRequest(BaseModel):
    """Request body for ``POST /emergency``: priority green for an approaching emergency vehicle."""

    lane_id: str = Field(..., pattern=r"^lane_\d+$", description="Approach the emergency vehicle is on.")
    duration: int = Field(default=30, ge=10, le=120, description="Maximum emergency green (seconds).")


class LaneRegionsRequest(BaseModel):
    """Request body for ``PUT /lanes``: lane polygons per approach, points normalised to 0-1."""

    regions: dict[str, list[list[list[float]]]] = Field(
        default_factory=dict, description='{"lane_0": [[[x, y], ...], ...], ...}; an empty dict clears all lanes.')


class UserRequest(BaseModel):
    """Request body for ``POST /auth/users`` (admin)."""

    username: str = Field(..., min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(..., min_length=6, max_length=256)
    role: str = Field(..., pattern="^(viewer|operator|admin)$")


class LoginRequest(BaseModel):
    """Request body for ``POST /auth/login``."""

    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=256)


# ---------------------------------------------------------------------------
# Nested sub-schemas
# ---------------------------------------------------------------------------


class LaneDetectionInfo(BaseModel):
    """Per-lane detection metrics returned by ``POST /analyze``."""

    count: int = Field(..., description="Total vehicle count in lane.")
    density: float = Field(..., ge=0.0, le=1.0, description="Normalised lane density [0,1].")
    queue_length: int = Field(..., description="Vehicles queuing at the stop line.")
    density_level: str = Field(default="Low", description="Low, Medium or High.")


class LaneSignalInfo(BaseModel):
    """Per-lane signal state returned by ``GET /signal``."""

    signal: str = Field(..., description="Current signal: GREEN, YELLOW, RED, or ALL_RED.")
    remaining: float = Field(..., description="Seconds remaining in current phase.")


class LaneMetricsInfo(BaseModel):
    """Per-lane performance metrics returned by ``GET /metrics``."""

    avg_wait_time: float = Field(..., description="Average vehicle waiting time (seconds).")
    throughput: int = Field(..., description="Vehicles passed in the last measurement window.")
    queue_length: float = Field(..., description="Current queue length.")
    count: float = Field(default=0, description="Vehicles currently in the detection zone.")
    density_level: str = Field(default="Low", description="Low, Medium or High (from the zone count).")
    trend: Optional[str] = Field(default=None, description="'up', 'down' or 'steady': last 30 s vs the 90 s before.")
    count_change: Optional[float] = Field(default=None, description="Change in mean vehicles behind the trend.")
    lanes: Optional[list[dict]] = Field(default=None,
                                        description="Per-lane {count, stopped} when lane regions are drawn on this camera.")


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------


class AnalyzeResponse(BaseModel):
    """Response schema for ``POST /analyze``."""

    lanes: dict[str, LaneDetectionInfo] = Field(
        ..., description="Per-lane detection state keyed by 'lane_0', 'lane_1', etc."
    )
    total_vehicles: int = Field(..., description="Total vehicles detected across all lanes.")
    frame_width: int = Field(..., description="Width of the analysed frame (pixels).")
    frame_height: int = Field(..., description="Height of the analysed frame (pixels).")


class SignalStateResponse(BaseModel):
    """Response schema for ``GET /signal``."""

    lanes: dict[str, LaneSignalInfo] = Field(
        ..., description="Per-lane signal state."
    )
    current_green_lane: Optional[str] = Field(
        None, description="Lane currently in GREEN phase."
    )
    cycle_count: int = Field(..., description="Number of completed signal cycles.")


class OverrideResponse(BaseModel):
    """Response schema for ``POST /override``."""

    success: bool = Field(..., description="Whether the override was applied.")
    lane_id: str = Field(..., description="Lane that was granted green.")
    duration: int = Field(..., description="Duration (seconds) of the forced green.")
    message: str = Field(..., description="Human-readable confirmation message.")


class MetricsResponse(BaseModel):
    """Response schema for ``GET /metrics``."""

    lanes: dict[str, LaneMetricsInfo] = Field(..., description="Per-lane metrics.")
    global_avg_wait: float = Field(..., description="Global average waiting time (seconds).")
    global_throughput: int = Field(..., description="Total throughput across all lanes.")
    uptime_seconds: float = Field(..., description="API server uptime in seconds.")


class LiveUpdateMessage(BaseModel):
    """WebSocket message broadcast each second on ``/ws/live``."""

    timestamp: float = Field(..., description="Unix timestamp of the update.")
    signal_state: dict[str, LaneSignalInfo] = Field(..., description="Current signal state per lane.")
    lane_metrics: dict[str, LaneMetricsInfo] = Field(..., description="Latest lane metrics.")
    edge: dict[str, Any] = Field(default_factory=dict, description="Edge controller status (online, mode, policy, decision, ...).")
    alerts: list[dict[str, Any]] = Field(default_factory=list, description="Active alerts, most severe first.")


class EdgeReport(BaseModel):
    """Status the edge computer posts every second to ``POST /edge/report``."""

    model_config = ConfigDict(extra="allow")

    intersection_id: str
    ts: float
    signal_state: dict[str, LaneSignalInfo]
    lanes: dict[str, dict[str, Any]]
    frames: dict[str, str] = Field(default_factory=dict, description="Base64 JPEG per lane (optional).")
