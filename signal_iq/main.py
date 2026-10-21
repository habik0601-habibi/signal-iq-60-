"""
signal_iq/main.py
------------------
Entry point for the Signal-IQ full pipeline demo.

Modes
-----
1. **webcam**   — Live webcam feed through the full detection + control pipeline.
2. **video**    — Process a video file; display annotated output.
3. **sim**      — Run the standalone Pygame 2D intersection simulation.
4. **api**      — Launch the FastAPI server with Uvicorn.

Usage examples::

    python signal_iq/main.py --mode webcam
    python signal_iq/main.py --mode video  --source path/to/traffic.mp4
    python signal_iq/main.py --mode sim
    python signal_iq/main.py --mode api

All pipeline parameters are read from ``signal_iq/config.py`` unless
overridden via CLI flags.
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from pathlib import Path

# ---------------------------------------------------------------------------
# Path bootstrap — ensures ``signal_iq`` is importable regardless of whether
# the script is invoked from inside the package directory or from the project
# root.  The parent of the directory containing this file is the project root.
# ---------------------------------------------------------------------------
_THIS_DIR = Path(__file__).resolve().parent          # …/signal_iq/
_PROJECT_ROOT = _THIS_DIR.parent                     # …/Signal-IQ FYP_Antigravity/
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from signal_iq.config import (  # noqa: E402
    API_HOST,
    API_PORT,
    DEFAULT_NUM_LANES,
    LOG_FORMAT,
    LOG_LEVEL,
    YOLO_MODEL_PATH,
)

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(level=getattr(logging, LOG_LEVEL), format=LOG_FORMAT)
logger = logging.getLogger("signal_iq.main")


# ---------------------------------------------------------------------------
# Pipeline modes
# ---------------------------------------------------------------------------

def run_video_pipeline(source: str | int, num_lanes: int, headless: bool) -> None:
    """
    Run the full detection → state extraction → signal control pipeline
    on a video source (webcam index or file path).

    Parameters
    ----------
    source : str or int
        Path to a video file, or webcam index (e.g. ``0``).
    num_lanes : int
        Number of lanes to partition each frame into.
    headless : bool
        If ``True``, suppress OpenCV ``imshow`` windows.
    """
    import cv2

    from signal_iq.controller.emergency_override import EmergencyOverride
    from signal_iq.controller.rule_based_controller import SignalController
    from signal_iq.controller.signal_phase import SignalPhaseManager
    from signal_iq.detection.detector import VehicleDetector
    from signal_iq.detection.lane_mapper import LaneMapper
    from signal_iq.detection.state_extractor import StateExtractor
    from signal_iq.utils.visualizer import Visualizer

    logger.info("Initialising pipeline components …")
    detector = VehicleDetector()
    controller = SignalController()
    phase_manager = SignalPhaseManager(num_lanes=num_lanes)
    emergency = EmergencyOverride(phase_manager=phase_manager)
    visualizer = Visualizer()

    cap = cv2.VideoCapture(int(source) if str(source).isdigit() else source)
    if not cap.isOpened():
        logger.error("Cannot open source: %s", source)
        sys.exit(1)

    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps_src = cap.get(cv2.CAP_PROP_FPS) or 30.0
    logger.info("Source opened: %s — %dx%d @ %.1f FPS", source, w, h, fps_src)

    mapper = LaneMapper(frame_width=w, frame_height=h, num_lanes=num_lanes)
    extractor = StateExtractor(frame_height=h)

    frame_count = 0
    prev_time = time.perf_counter()
    controller_refresh = int(fps_src)  # Refresh signal decision every ~1 second

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                logger.info("End of video source.")
                break

            frame_count += 1
            now = time.perf_counter()
            dt = now - prev_time
            prev_time = now

            # ── Detection pipeline ──────────────────────────────────────────
            detections = detector.detect(frame)
            lane_dets = mapper.assign(detections)
            state = extractor.extract(lane_dets)

            # ── Emergency check ─────────────────────────────────────────────
            emergency.update(lane_dets)

            # ── Signal controller (refresh every ~1 s) ──────────────────────
            if frame_count % controller_refresh == 0:
                green_times = controller.decide(state)
                phase_manager.set_green_times(green_times)

            # ── Advance phase clock ─────────────────────────────────────────
            phase_manager.tick(dt)
            signal_state = phase_manager.get_current_state()

            # ── Logging ─────────────────────────────────────────────────────
            if frame_count % controller_refresh == 0:
                logger.info("Frame %d | State: %s", frame_count, {
                    k: f"n={v['count']},ρ={v['density']:.2f},q={v['queue_length']}"
                    for k, v in state.items()
                })
                logger.info("Signal: %s", {
                    k: v["signal"] for k, v in signal_state.items()
                })

            # ── Visualisation ────────────────────────────────────────────────
            if not headless:
                annotated = visualizer.annotate_frame(
                    frame, detections, mapper.polygons, state, signal_state
                )
                # FPS counter
                fps_display = 1.0 / dt if dt > 0 else 0.0
                import cv2 as _cv2
                _cv2.putText(
                    annotated,
                    f"Signal-IQ  |  Frame {frame_count}  |  {fps_display:.1f} FPS",
                    (8, annotated.shape[0] - 8),
                    _cv2.FONT_HERSHEY_SIMPLEX,
                    0.5, (200, 200, 200), 1, _cv2.LINE_AA,
                )
                cv2.imshow("Signal-IQ — Live Detection", annotated)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    logger.info("User pressed Q — exiting.")
                    break

    except KeyboardInterrupt:
        logger.info("Interrupted by user.")
    finally:
        cap.release()
        if not headless:
            import cv2 as _cv2
            _cv2.destroyAllWindows()
        logger.info("Pipeline completed — %d frames processed.", frame_count)


def run_simulation(num_lanes: int) -> None:
    """
    Run the standalone Pygame 2D intersection simulation.

    Parameters
    ----------
    num_lanes : int
        Number of lanes to simulate.
    """
    from signal_iq.controller.rule_based_controller import SignalController
    from signal_iq.controller.signal_phase import SignalPhaseManager
    from signal_iq.simulation.pygame_sim import IntersectionSim

    logger.info("Starting Pygame intersection simulation …")
    phase_manager = SignalPhaseManager(num_lanes=num_lanes)
    controller = SignalController()
    sim = IntersectionSim(num_lanes=num_lanes)
    sim.run(phase_manager=phase_manager, controller=controller)


def run_api() -> None:
    """Launch the FastAPI application using Uvicorn."""
    try:
        import uvicorn  # type: ignore
    except ImportError:
        logger.error("uvicorn is required. Install: pip install uvicorn[standard]")
        sys.exit(1)

    logger.info("Starting Signal-IQ API on %s:%d …", API_HOST, API_PORT)
    uvicorn.run(
        "signal_iq.api.main:app",
        host=API_HOST,
        port=API_PORT,
        reload=True,
        log_level=LOG_LEVEL.lower(),
    )


# ---------------------------------------------------------------------------
# CLI argument parser
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    """Build and return the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="signal_iq",
        description="Signal-IQ — AI-driven adaptive traffic signal control system.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python signal_iq/main.py --mode webcam
  python signal_iq/main.py --mode video --source traffic.mp4
  python signal_iq/main.py --mode sim
  python signal_iq/main.py --mode api
""",
    )
    parser.add_argument(
        "--mode",
        choices=["webcam", "video", "sim", "api"],
        default="sim",
        help="Operating mode (default: sim).",
    )
    parser.add_argument(
        "--source",
        default="0",
        help="Video file path (for --mode video) or webcam index (for --mode webcam).",
    )
    parser.add_argument(
        "--lanes",
        type=int,
        default=DEFAULT_NUM_LANES,
        help=f"Number of lanes (default: {DEFAULT_NUM_LANES}).",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Suppress OpenCV display windows (useful for servers).",
    )
    return parser


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    """Parse CLI arguments and dispatch to the appropriate pipeline mode."""
    parser = _build_parser()
    args = parser.parse_args()

    logger.info("Signal-IQ starting — mode='%s', lanes=%d", args.mode, args.lanes)

    if args.mode == "webcam":
        run_video_pipeline(source=0, num_lanes=args.lanes, headless=args.headless)

    elif args.mode == "video":
        source_path = Path(args.source)
        if not source_path.exists():
            logger.error("Video file not found: %s", args.source)
            sys.exit(1)
        run_video_pipeline(source=str(source_path), num_lanes=args.lanes, headless=args.headless)

    elif args.mode == "sim":
        run_simulation(num_lanes=args.lanes)

    elif args.mode == "api":
        run_api()

    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
