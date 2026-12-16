# SPDX-FileCopyrightText: Copyright (C) Arduino s.r.l. and/or its affiliated companies
#
# SPDX-License-Identifier: MPL-2.0

import threading
import time

from arduino.app_utils import App
from ambient_labs.ambient_light_stats import AmbientLightStats, StatsServiceError


def on_stats(stats):
    print(f"[window] {stats['count']} readings: min {stats['min']} max {stats['max']} mean {stats['mean']} lux, {stats['trend']} ({stats['elapsed_ms']} ms)")


def on_error(error):
    print(f"[window] failed: {error}")


light = AmbientLightStats(on_stats=on_stats, on_error=on_error)


def direct_requests():
    time.sleep(8)
    print(f"[direct] service healthy: {light.is_service_healthy()}")
    print(f"[direct] fixed values: {light.analyze([100, 120, 300, 340], delay_ms=0)}")
    print(f"[direct] slow request: {light.analyze([10, 20], delay_ms=1500)['elapsed_ms']} ms")
    try:
        light.analyze([1, 2, 3], fail=True)
    except StatsServiceError as e:
        print(f"[direct] failing request raised as expected: {e}")


threading.Thread(target=direct_requests, daemon=True).start()

App.run()
