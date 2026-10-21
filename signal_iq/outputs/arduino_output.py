"""
signal_iq/outputs/arduino_output.py
-------------------------------------
Drives the Arduino Uno traffic controller over USB serial.

Protocol (ASCII lines, 115200 baud) - see ``firmware/signal_controller``:

    PC -> Arduino   ``L,GRRR``      desired light per approach N,E,S,W (sent every second;
                                     also acts as the heartbeat)
    Arduino -> PC   ``S,GRRR,N``    lights actually shown + flag:
                                     N normal, F watchdog fallback, X conflict fault

The firmware, not this class, is the final safety authority: it refuses
conflicting greens, inserts yellow/all-red itself, and runs a fixed timer if
the PC goes silent.
"""

from __future__ import annotations

import logging
import time
from typing import Optional

from signal_iq.config import ARDUINO_BAUD
from signal_iq.outputs.signal_output import SignalOutput

logger = logging.getLogger(__name__)

RECONNECT_EVERY_S = 3.0
ARDUINO_HINTS = ("arduino", "ch340", "usb serial", "usb-serial", "wch")


def find_arduino_port() -> Optional[str]:
    from serial.tools import list_ports

    for p in list_ports.comports():
        text = f"{p.description} {p.manufacturer or ''}".lower()
        if any(h in text for h in ARDUINO_HINTS):
            return p.device
    return None


def parse_status(line: str) -> Optional[dict]:
    parts = line.strip().split(",")
    if len(parts) != 3 or parts[0] != "S" or len(parts[1]) != 4 or set(parts[1]) - set("GYR"):
        return None
    return {"lights": parts[1], "fallback": parts[2] == "F", "fault": parts[2] == "X"}


class ArduinoOutput(SignalOutput):
    name = "arduino"

    def __init__(self, port: str = "auto", baud: int = ARDUINO_BAUD, serial_factory=None) -> None:
        self.port = port
        self.baud = baud
        self._factory = serial_factory
        self._ser = None
        self._buf = b""
        self._status: Optional[dict] = None
        self._commanded = ""
        self._last_attempt = 0.0
        self._connect()

    def _connect(self) -> None:
        self._last_attempt = time.monotonic()
        port = find_arduino_port() if self.port == "auto" else self.port
        if port is None:
            logger.warning("No Arduino found on any serial port.")
            return
        try:
            if self._factory is not None:
                self._ser = self._factory(port, self.baud)
            else:
                import serial

                self._ser = serial.Serial(port, self.baud, timeout=0, write_timeout=0.5)
                time.sleep(2.0)   # opening the port resets the Uno; wait for the bootloader
            logger.info("Arduino connected on %s", port)
        except Exception as exc:
            logger.warning("Could not open %s: %s", port, exc)
            self._ser = None

    def _drop(self, exc: Exception) -> None:
        logger.warning("Arduino link lost: %s", exc)
        try:
            self._ser.close()
        except Exception:
            pass
        self._ser = None
        self._status = None

    def apply(self, lights: tuple[str, ...]) -> None:
        self._commanded = "".join(lights)
        if self._ser is None:
            if time.monotonic() - self._last_attempt >= RECONNECT_EVERY_S:
                self._connect()
            if self._ser is None:
                return
        try:
            self._ser.write(f"L,{self._commanded}\n".encode())
            self._read_available()
        except Exception as exc:
            self._drop(exc)

    def _read_available(self) -> None:
        waiting = self._ser.in_waiting
        if waiting:
            self._buf += self._ser.read(waiting)
        *lines, self._buf = self._buf.split(b"\n")
        for raw in lines:
            status = parse_status(raw.decode(errors="ignore"))
            if status is not None:
                self._status = status

    def read_back(self) -> Optional[dict]:
        if self._ser is None:
            return {"lights": None, "fallback": False, "fault": False, "connected": False, "mismatch": False}
        status = dict(self._status or {"lights": None, "fallback": False, "fault": False})
        status["connected"] = True
        status["mismatch"] = status["lights"] is not None and status["lights"] != self._commanded
        return status

    def close(self) -> None:
        if self._ser is not None:
            try:
                self._ser.close()
            except Exception:
                pass
            self._ser = None
