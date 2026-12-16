# SPDX-FileCopyrightText: Copyright (C) Arduino s.r.l. and/or its affiliated companies
#
# SPDX-License-Identifier: MPL-2.0

"""Ambient Light Stats brick: illuminance readings analysed by a support container.

Test third-party brick with a container. The brick runs in the app container
and takes simulated readings; every `window` readings it sends them over HTTP
to the stats service declared in brick_compose.yaml, which answers with
min, max, mean and trend. The service can be asked to be slow or to fail, to
test how an app behaves when the container of a brick misbehaves.
"""

from __future__ import annotations

import json
import os
import random
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import TypedDict

from arduino.app_utils import Logger, brick

logger = Logger("AmbientLightStats")


class Stats(TypedDict):
    count: int
    min: float
    max: float
    mean: float
    trend: str
    elapsed_ms: int
    served: int


class StatsServiceError(Exception):
    """The stats service is unreachable, timed out or answered with an error."""


@brick
class AmbientLightStats:
    """Reads ambient light periodically and has windows of readings analysed by the stats service.

    Args:
        read: Optional function returning the illuminance in lux. When omitted,
            a slowly drifting simulated value is used.
        on_stats: Optional callback invoked with the `Stats` of every window.
        on_error: Optional callback invoked with the `StatsServiceError` of a failed window.
        window: Readings per window. Defaults to the `STATS_WINDOW` variable.
        delay_ms: Artificial processing time asked to the service. Defaults to `STATS_DELAY_MS`.
        period_sec: Seconds between readings.
        timeout_sec: Seconds to wait for an answer of the service, on top of `delay_ms`.
    """

    def __init__(
        self,
        read: Callable[[], float] | None = None,
        on_stats: Callable[[Stats], None] | None = None,
        on_error: Callable[[StatsServiceError], None] | None = None,
        window: int | None = None,
        delay_ms: float | None = None,
        period_sec: float = 1.0,
        timeout_sec: float = 5.0,
    ) -> None:
        self.window = int(window if window is not None else os.getenv("STATS_WINDOW", "5"))
        self.delay_ms = float(delay_ms if delay_ms is not None else os.getenv("STATS_DELAY_MS", "0"))
        if self.window < 1:
            raise ValueError("window must be at least 1")
        if self.delay_ms < 0:
            raise ValueError("delay_ms must not be negative")
        if period_sec <= 0:
            raise ValueError("period_sec must be positive")
        self.period_sec = float(period_sec)
        self.timeout_sec = float(timeout_sec)
        self._read = read or self._simulated_read
        self._on_stats = on_stats
        self._on_error = on_error
        host = os.getenv("STATS_HOST", "ambient-light-stats")
        port = os.getenv("STATS_PORT", "8080")
        self.service_url = f"http://{host}:{port}"
        self._lock = threading.Lock()
        self._values: list[float] = []
        self._last: Stats | None = None
        self._simulated = 250.0

    def start(self) -> None:
        logger.info(f"Starting AmbientLightStats (window={self.window}, delay={self.delay_ms}ms, service={self.service_url})")
        logger.info(f"Stats service healthy: {self.is_service_healthy()}")

    def stop(self) -> None:
        logger.info("Stopping AmbientLightStats")

    def loop(self) -> None:
        """Takes one reading; when the window is full, has it analysed. Called repeatedly by the framework."""
        self._values.append(round(max(0.0, float(self._read())), 1))
        if len(self._values) >= self.window:
            values, self._values = self._values, []
            try:
                stats = self.analyze(values)
            except StatsServiceError as e:
                logger.warning(f"Window of {len(values)} readings not analysed: {e}")
                if self._on_error is not None:
                    self._on_error(e)
            else:
                if self._on_stats is not None:
                    self._on_stats(stats)
        time.sleep(self.period_sec)

    def analyze(self, values: list[float], delay_ms: float | None = None, fail: bool = False) -> Stats:
        """Sends `values` to the stats service and returns its answer.

        Args:
            values: The readings to analyse, at least one.
            delay_ms: Artificial processing time; defaults to the one of the brick.
            fail: Ask the service to fail, to test error handling.

        Raises:
            StatsServiceError: The service is unreachable, timed out or answered with an error.
        """
        delay_ms = self.delay_ms if delay_ms is None else delay_ms
        body = json.dumps({"values": values, "delay_ms": delay_ms, "fail": fail}).encode()
        request = urllib.request.Request(f"{self.service_url}/stats", data=body, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_sec + delay_ms / 1000) as response:
                stats: Stats = json.loads(response.read())
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")
            raise StatsServiceError(f"stats service answered {e.code}: {detail}") from e
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise StatsServiceError(f"stats service at {self.service_url} unreachable: {e}") from e
        with self._lock:
            self._last = stats
        logger.info(f"{stats['count']} readings: mean {stats['mean']} lux, {stats['trend']} ({stats['elapsed_ms']} ms)")
        return stats

    def last_stats(self) -> Stats | None:
        """Returns the most recent stats, or None before the first analysed window."""
        with self._lock:
            return self._last

    def is_service_healthy(self) -> bool:
        """Returns True when the stats service answers its health check."""
        try:
            with urllib.request.urlopen(f"{self.service_url}/health", timeout=2) as response:
                return response.status == 200
        except (urllib.error.URLError, TimeoutError, OSError):
            return False

    def _simulated_read(self) -> float:
        self._simulated += random.uniform(-40.0, 40.0)
        self._simulated = max(0.0, min(2000.0, self._simulated))
        return self._simulated
