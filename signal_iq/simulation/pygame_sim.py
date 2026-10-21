"""
signal_iq/simulation/pygame_sim.py
------------------------------------
2D bird's-eye intersection simulation using Pygame.

Layout
------
A four-arm intersection is drawn at the centre of the window.  Four
roads (North, East, South, West) enter the intersection.  Within each
road arm there is one lane.  Cars spawn at the outer edge of each arm
and drive toward the intersection stop line, stopping when their signal
is RED/YELLOW and proceeding when GREEN.

The simulation is fed signal state externally via
:meth:`IntersectionSim.set_signal_state` so it can be driven by either
the rule-based or RL controller.

Usage example::

    from signal_iq.simulation.pygame_sim import IntersectionSim

    sim = IntersectionSim(num_lanes=4)
    sim.run()          # blocks in its own event loop
"""

from __future__ import annotations

import logging
import math
import random
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional

import pygame
import pygame.font

from signal_iq.config import (
    SIM_CAR_HEIGHT,
    SIM_CAR_SPEED,
    SIM_CAR_WIDTH,
    SIM_COLOR_BG,
    SIM_COLOR_CAR,
    SIM_COLOR_CAR_EMERGENCY,
    SIM_COLOR_GREEN,
    SIM_COLOR_LINE,
    SIM_COLOR_RED,
    SIM_COLOR_ROAD,
    SIM_COLOR_YELLOW,
    SIM_FPS,
    SIM_ROAD_WIDTH,
    SIM_SPAWN_INTERVAL_FRAMES,
    SIM_WINDOW_HEIGHT,
    SIM_WINDOW_WIDTH,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class Direction(Enum):
    """Cardinal direction of a road arm."""
    NORTH = auto()
    EAST = auto()
    SOUTH = auto()
    WEST = auto()


@dataclass
class Car:
    """Represents a single car entity inside the simulation."""

    lane_idx: int
    direction: Direction
    x: float
    y: float
    color: tuple = field(default_factory=lambda: SIM_COLOR_CAR)
    is_emergency: bool = False
    stopped: bool = False

    def __post_init__(self) -> None:
        if self.is_emergency:
            self.color = SIM_COLOR_CAR_EMERGENCY


# ---------------------------------------------------------------------------
# Main simulation class
# ---------------------------------------------------------------------------

class IntersectionSim:
    """
    Pygame-based 2D bird's-eye intersection simulation.

    Parameters
    ----------
    num_lanes : int
        Number of road arms / lanes to simulate (1 per direction arm;
        currently always 4 for a standard 4-way intersection).
    window_width : int
        Width of the Pygame window in pixels.
    window_height : int
        Height of the Pygame window in pixels.
    fps : int
        Target frames per second.
    road_width : int
        Pixel width of each road arm.
    """

    def __init__(
        self,
        num_lanes: int = 4,
        window_width: int = SIM_WINDOW_WIDTH,
        window_height: int = SIM_WINDOW_HEIGHT,
        fps: int = SIM_FPS,
        road_width: int = SIM_ROAD_WIDTH,
    ) -> None:
        self.num_lanes = num_lanes
        self.window_width = window_width
        self.window_height = window_height
        self.fps = fps
        self.road_width = road_width

        self._cx = window_width // 2
        self._cy = window_height // 2

        # Signal state per lane: {"signal": "GREEN"/"RED"/"YELLOW", "remaining": float}
        self._signal_state: dict[str, dict] = {
            f"lane_{i}": {"signal": "RED", "remaining": 0.0}
            for i in range(num_lanes)
        }
        # External vehicle counts (from detector) — displayed as overlay
        self._vehicle_counts: dict[str, int] = {f"lane_{i}": 0 for i in range(num_lanes)}

        self._cars: list[Car] = []
        self._spawn_counters: dict[Direction, int] = {d: 0 for d in Direction}
        self._frame_count: int = 0
        self._running: bool = False

        # Pygame objects — initialised in run()
        self._screen: Optional[pygame.Surface] = None
        self._clock: Optional[pygame.time.Clock] = None
        self._font_small: Optional[pygame.font.Font] = None
        self._font_medium: Optional[pygame.font.Font] = None

        # Direction → lane_idx mapping (fixed for 4-arm intersection)
        self._dir_to_lane: dict[Direction, int] = {
            Direction.NORTH: 0,
            Direction.EAST:  1,
            Direction.SOUTH: 2,
            Direction.WEST:  3,
        }

        logger.info("IntersectionSim created — %dx%d @ %d FPS", window_width, window_height, fps)

    # ------------------------------------------------------------------
    # Public API — called externally to feed data into the simulation
    # ------------------------------------------------------------------

    def set_signal_state(self, state: dict[str, dict]) -> None:
        """
        Update the signal state used to colour the barriers and control car movement.

        Parameters
        ----------
        state : dict[str, dict]
            As returned by
            :meth:`~signal_iq.controller.signal_phase.SignalPhaseManager.get_current_state`.
            Example::

                {
                    "lane_0": {"signal": "GREEN", "remaining": 28.0},
                    "lane_1": {"signal": "RED",   "remaining": 0.0},
                }
        """
        self._signal_state.update(state)

    def set_vehicle_counts(self, counts: dict[str, int]) -> None:
        """
        Set the per-lane vehicle counts overlay (from the real detector).

        Parameters
        ----------
        counts : dict[str, int]
            Mapping ``{"lane_0": 3, "lane_1": 0, ...}``.
        """
        self._vehicle_counts.update(counts)

    # ------------------------------------------------------------------
    # Geometry helpers
    # ------------------------------------------------------------------

    def _stop_line_position(self, direction: Direction) -> tuple[float, float]:
        """Return the (x, y) stop-line position for a given road arm."""
        half_road = self.road_width // 2
        cx, cy = self._cx, self._cy
        gap = 8  # small safety gap from intersection box
        if direction == Direction.NORTH:
            return cx, cy - half_road - gap
        if direction == Direction.SOUTH:
            return cx, cy + half_road + gap
        if direction == Direction.WEST:
            return cx - half_road - gap, cy
        # EAST
        return cx + half_road + gap, cy

    def _spawn_position(self, direction: Direction) -> tuple[float, float]:
        """Return the initial (x, y) spawn position for a car approaching from *direction*."""
        margin = SIM_CAR_HEIGHT + 4
        cx, cy = self._cx, self._cy
        half_road = self.road_width // 2
        lane_offset = self.road_width // 4  # offset from road centre for lane discipline

        if direction == Direction.NORTH:
            return cx - lane_offset, 0 - margin
        if direction == Direction.SOUTH:
            return cx + lane_offset, self.window_height + margin
        if direction == Direction.WEST:
            return 0 - margin, cy - lane_offset
        # EAST
        return self.window_width + margin, cy + lane_offset

    def _move_vector(self, direction: Direction) -> tuple[float, float]:
        """Return the per-frame (dx, dy) movement direction for a car."""
        speed = SIM_CAR_SPEED
        if direction == Direction.NORTH:
            return 0.0, speed
        if direction == Direction.SOUTH:
            return 0.0, -speed
        if direction == Direction.WEST:
            return speed, 0.0
        # EAST
        return -speed, 0.0

    def _is_past_intersection(self, car: Car) -> bool:
        """Return True once a car has driven through the intersection centre."""
        cx, cy = self._cx, self._cy
        half = self.road_width // 2 + SIM_CAR_HEIGHT
        if car.direction == Direction.NORTH:
            return car.y > cy + half
        if car.direction == Direction.SOUTH:
            return car.y < cy - half
        if car.direction == Direction.WEST:
            return car.x > cx + half
        return car.x < cx - half  # EAST

    def _at_stop_line(self, car: Car) -> bool:
        """Return True if the car has reached (or passed) its stop line."""
        sx, sy = self._stop_line_position(car.direction)
        gap = SIM_CAR_HEIGHT // 2
        if car.direction == Direction.NORTH:
            return car.y >= sy - gap
        if car.direction == Direction.SOUTH:
            return car.y <= sy + gap
        if car.direction == Direction.WEST:
            return car.x >= sx - gap
        return car.x <= sx + gap  # EAST

    # ------------------------------------------------------------------
    # Drawing helpers
    # ------------------------------------------------------------------

    def _draw_road(self) -> None:
        """Draw the road arms and intersection box."""
        assert self._screen is not None
        cx, cy = self._cx, self._cy
        w = self.road_width

        # Horizontal road
        pygame.draw.rect(
            self._screen,
            SIM_COLOR_ROAD,
            pygame.Rect(0, cy - w // 2, self.window_width, w),
        )
        # Vertical road
        pygame.draw.rect(
            self._screen,
            SIM_COLOR_ROAD,
            pygame.Rect(cx - w // 2, 0, w, self.window_height),
        )
        # Centre intersection box (slightly lighter)
        pygame.draw.rect(
            self._screen,
            (75, 75, 75),
            pygame.Rect(cx - w // 2, cy - w // 2, w, w),
        )
        # Lane centre dashes
        dash_len, gap_len = 18, 10
        dash_color = (120, 120, 120)
        # Vertical dashes
        y = 0
        while y < self.window_height:
            pygame.draw.line(self._screen, dash_color, (cx, y), (cx, y + dash_len), 1)
            y += dash_len + gap_len
        # Horizontal dashes
        x = 0
        while x < self.window_width:
            pygame.draw.line(self._screen, dash_color, (x, cy), (x + dash_len, cy), 1)
            x += dash_len + gap_len

    def _signal_color(self, lane_key: str) -> tuple[int, int, int]:
        """Return the RGB colour corresponding to the current signal for *lane_key*."""
        sig = self._signal_state.get(lane_key, {}).get("signal", "RED")
        if sig == "GREEN":
            return SIM_COLOR_GREEN
        if sig == "YELLOW":
            return SIM_COLOR_YELLOW
        return SIM_COLOR_RED

    def _draw_signals(self) -> None:
        """Draw the signal barrier rectangles and countdown text at each stop line."""
        assert self._screen is not None
        assert self._font_small is not None

        directions = [Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST]
        for direction in directions:
            lane_idx = self._dir_to_lane[direction]
            lane_key = f"lane_{lane_idx}"
            color = self._signal_color(lane_key)
            remaining = self._signal_state.get(lane_key, {}).get("remaining", 0.0)
            sx, sy = self._stop_line_position(direction)

            # Draw barrier rectangle perpendicular to approach direction
            if direction in (Direction.NORTH, Direction.SOUTH):
                bar_rect = pygame.Rect(sx - self.road_width // 2, int(sy) - 3, self.road_width, 6)
            else:
                bar_rect = pygame.Rect(int(sx) - 3, sy - self.road_width // 2, 6, self.road_width)

            pygame.draw.rect(self._screen, color, bar_rect)

            # Countdown
            if remaining > 0:
                txt = self._font_small.render(f"{remaining:.0f}s", True, color)
                offset = 20 if direction in (Direction.SOUTH, Direction.EAST) else -20
                if direction in (Direction.NORTH, Direction.SOUTH):
                    self._screen.blit(txt, (int(sx) + 6, int(sy) + offset - 8))
                else:
                    self._screen.blit(txt, (int(sx) + offset - 12, int(sy) + 6))

    def _draw_lane_labels(self) -> None:
        """Draw lane identifiers and vehicle count in each road arm."""
        assert self._screen is not None
        assert self._font_medium is not None

        cx, cy = self._cx, self._cy
        half = self.road_width // 2
        margin = 30

        labels = [
            ("Lane 0\n(North)", cx, margin, Direction.NORTH),
            ("Lane 1\n(East)", self.window_width - margin, cy, Direction.EAST),
            ("Lane 2\n(South)", cx, self.window_height - margin, Direction.SOUTH),
            ("Lane 3\n(West)", margin, cy, Direction.WEST),
        ]
        for line1, lx, ly, direction in labels:
            lane_key = f"lane_{self._dir_to_lane[direction]}"
            count = self._vehicle_counts.get(lane_key, 0)
            sig = self._signal_state.get(lane_key, {}).get("signal", "RED")
            hue = SIM_COLOR_GREEN if sig == "GREEN" else (SIM_COLOR_YELLOW if sig == "YELLOW" else (200, 80, 80))
            name_parts = line1.split("\n")
            for j, part in enumerate(name_parts):
                surf = self._font_medium.render(part, True, SIM_COLOR_LINE)
                rect = surf.get_rect(center=(lx, ly + j * 16 - 8))
                self._screen.blit(surf, rect)
            count_surf = self._font_small.render(f"Cars: {count}", True, hue)
            rect2 = count_surf.get_rect(center=(lx, ly + 28))
            self._screen.blit(count_surf, rect2)

    def _draw_cars(self) -> None:
        """Draw all active cars on the screen."""
        assert self._screen is not None
        for car in self._cars:
            if car.direction in (Direction.NORTH, Direction.SOUTH):
                w, h = SIM_CAR_WIDTH, SIM_CAR_HEIGHT
            else:
                w, h = SIM_CAR_HEIGHT, SIM_CAR_WIDTH  # rotated for horizontal roads

            rect = pygame.Rect(
                int(car.x) - w // 2,
                int(car.y) - h // 2,
                w,
                h,
            )
            pygame.draw.rect(self._screen, car.color, rect, border_radius=3)
            # Highlight border for emergency cars
            if car.is_emergency:
                pygame.draw.rect(self._screen, (255, 255, 255), rect, 2, border_radius=3)

    def _draw_hud(self) -> None:
        """Draw heads-up display information (FPS, frame count, title)."""
        assert self._screen is not None
        assert self._font_small is not None
        fps_val = self._clock.get_fps() if self._clock else self.fps
        fps_surf = self._font_small.render(f"Frame {self._frame_count:06d}  |  FPS {fps_val:.1f}", True, (150, 150, 150))
        self._screen.blit(fps_surf, (8, 8))
        title_surf = self._font_medium.render("Signal-IQ  ·  Intersection Simulation", True, (200, 200, 200))
        self._screen.blit(title_surf, (8, 22))

    # ------------------------------------------------------------------
    # Car management
    # ------------------------------------------------------------------

    def _spawn_car(self, direction: Direction) -> None:
        """Spawn a new car approaching from *direction*."""
        lane_idx = self._dir_to_lane[direction]
        x, y = self._spawn_position(direction)
        is_emergency = random.random() < 0.02  # 2% chance of emergency vehicle
        car = Car(
            lane_idx=lane_idx,
            direction=direction,
            x=float(x),
            y=float(y),
            is_emergency=is_emergency,
        )
        self._cars.append(car)
        logger.debug("Spawned %s car on lane_%d.", "EMERGENCY" if is_emergency else "normal", lane_idx)

    def _update_car(self, car: Car) -> None:
        """Apply one movement tick to *car*, respecting signal state."""
        lane_key = f"lane_{car.direction.value - 1}"
        signal = self._signal_state.get(lane_key, {}).get("signal", "RED")

        # Emergency vehicles ignore red lights
        if car.is_emergency:
            pass  # always moves
        elif signal not in ("GREEN",):
            if self._at_stop_line(car):
                car.stopped = True
                return

        car.stopped = False
        dx, dy = self._move_vector(car.direction)
        car.x += dx
        car.y += dy

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------

    def _init_pygame(self) -> None:
        """Initialise Pygame display and font objects."""
        pygame.init()
        pygame.font.init()
        self._screen = pygame.display.set_mode((self.window_width, self.window_height))
        pygame.display.set_caption("Signal-IQ — Intersection Simulation")
        self._clock = pygame.time.Clock()
        try:
            self._font_small = pygame.font.SysFont("segoeui", 13)
            self._font_medium = pygame.font.SysFont("segoeui", 15, bold=True)
        except Exception:
            self._font_small = pygame.font.Font(None, 18)
            self._font_medium = pygame.font.Font(None, 20)

    def _handle_events(self) -> bool:
        """Process Pygame events. Return ``False`` to quit."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return False
        return True

    def step(self, dt: float = 1 / SIM_FPS) -> bool:
        """
        Execute a single simulation step without entering the event loop.

        Useful for integrating the simulation into an external loop.

        Parameters
        ----------
        dt : float
            Time delta in seconds (default: 1/FPS).

        Returns
        -------
        bool
            ``False`` if the window has been closed or ESC pressed.
        """
        if not self._running:
            self._init_pygame()
            self._running = True

        if not self._handle_events():
            return False

        self._frame_count += 1

        # Spawn cars
        for direction in Direction:
            self._spawn_counters[direction] += 1
            if self._spawn_counters[direction] >= SIM_SPAWN_INTERVAL_FRAMES:
                self._spawn_counters[direction] = 0
                self._spawn_car(direction)

        # Update cars
        for car in self._cars:
            self._update_car(car)

        # Remove cars that have passed through the intersection
        self._cars = [c for c in self._cars if not self._is_past_intersection(c)]

        # Render
        assert self._screen is not None
        self._screen.fill(SIM_COLOR_BG)
        self._draw_road()
        self._draw_signals()
        self._draw_cars()
        self._draw_lane_labels()
        self._draw_hud()
        pygame.display.flip()

        assert self._clock is not None
        self._clock.tick(self.fps)
        return True

    def run(
        self,
        phase_manager=None,  # type: ignore[assignment]
        controller=None,      # type: ignore[assignment]
    ) -> None:
        """
        Enter the blocking simulation loop.

        Parameters
        ----------
        phase_manager : SignalPhaseManager or None
            If provided, the simulation will call ``tick`` and feed signal
            state back each frame.
        controller : RuleBasedController / RLController or None
            If provided alongside a dummy state, the controller will be
            called every 30 frames to refresh green-time allocations.
        """
        self._init_pygame()
        self._running = True
        dt = 1.0 / self.fps

        logger.info("Entering simulation loop. Press ESC or close window to quit.")

        # Dummy state for standalone demo
        demo_state = {
            f"lane_{i}": {"count": 0, "density": 0.0, "queue_length": 0}
            for i in range(self.num_lanes)
        }

        while self._running:
            if not self._handle_events():
                break

            self._frame_count += 1

            # Update controller every second (~fps frames)
            if phase_manager is not None and controller is not None and self._frame_count % self.fps == 0:
                decision = controller.decide(demo_state)
                phase_manager.set_green_times(decision)

            # Advance phase machine
            if phase_manager is not None:
                phase_manager.tick(dt)
                self.set_signal_state(phase_manager.get_current_state())

            # Spawn
            for direction in Direction:
                self._spawn_counters[direction] += 1
                if self._spawn_counters[direction] >= SIM_SPAWN_INTERVAL_FRAMES:
                    self._spawn_counters[direction] = 0
                    self._spawn_car(direction)

            # Move
            for car in self._cars:
                self._update_car(car)
            self._cars = [c for c in self._cars if not self._is_past_intersection(c)]

            # Draw
            assert self._screen is not None
            self._screen.fill(SIM_COLOR_BG)
            self._draw_road()
            self._draw_signals()
            self._draw_cars()
            self._draw_lane_labels()
            self._draw_hud()
            pygame.display.flip()

            assert self._clock is not None
            self._clock.tick(self.fps)

        pygame.quit()
        logger.info("Simulation loop exited after %d frames.", self._frame_count)

    def __repr__(self) -> str:  # noqa: D401
        """String representation of the simulation."""
        return (
            f"IntersectionSim(lanes={self.num_lanes}, "
            f"{self.window_width}x{self.window_height} @ {self.fps}fps)"
        )
