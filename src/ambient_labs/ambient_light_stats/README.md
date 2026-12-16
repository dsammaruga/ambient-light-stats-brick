# Ambient Light Stats Brick

This Brick reads an ambient light sensor periodically and has windows of readings analysed by a support container, which answers with minimum, maximum, mean and trend. It is a test third-party brick with a container: the readings are simulated and the service can be asked to be slow or to fail.

## Overview

The Ambient Light Stats Brick allows you to:

- Take illuminance readings at a fixed interval in the background.
- Receive the statistics of every window of readings through a callback.
- Send any list of values to the service with `analyze()`.
- Simulate slow and failing processing, to test how an app reacts.

## Prerequisites

- **Supported boards**: Arduino® UNO™ Q and Arduino VENTUNO™ Q.
- **Sensor**: optional. Any function returning lux can act as the sensor.

## Code example and usage

```python
from arduino.app_utils import App
from ambient_labs.ambient_light_stats import AmbientLightStats

def on_stats(stats):
    print(f"{stats['count']} readings: mean {stats['mean']} lux, {stats['trend']}")

light = AmbientLightStats(on_stats=on_stats)

App.run()
```

## Configuration

Set these variables in **Brick Configuration** in App Lab:

| Variable | Description | Default |
|----------|-------------|---------|
| `STATS_WINDOW` | Number of readings sent to the stats service at a time | `5` |
| `STATS_DELAY_MS` | Artificial processing time of the stats service for every window, in milliseconds | `0` |
| `STATS_HOST` | Host of the stats service (hidden) | `ambient-light-stats` |
| `STATS_PORT` | Port of the stats service (hidden) | `8080` |

The constructor arguments win over the variables: `AmbientLightStats(window=10, delay_ms=500)`.

## Stats service

The brick starts a container next to the app: `ambient-light-stats`, the official [Python](https://hub.docker.com/_/python) 3.13 Alpine image pinned by digest in `brick_compose.yaml`, running a small HTTP service written in the same file. The app container reaches it at `http://ambient-light-stats:8080` through the app network; the port is not published on the board.

| Request | Answer |
|---------|--------|
| `GET /health` | `{"status": "ok", "served": <windows analysed>}` |
| `POST /stats` with `{"values": [...], "delay_ms": 0, "fail": false}` | `{"count", "min", "max", "mean", "trend", "elapsed_ms", "served"}` |

`trend` is `rising`, `falling` or `steady`: the mean of the second half of the window against the first, with a tolerance of 10 lux. `delay_ms` makes the service wait before answering, up to 30 seconds; `fail` makes it answer `500`.

## Methods

- **`analyze(values, delay_ms=None, fail=False)`**: Sends the values to the service and returns the statistics.
- **`last_stats()`**: Returns the most recent statistics, or `None` before the first analysed window.
- **`is_service_healthy()`**: Returns `True` when the service answers its health check.

## Errors

- The constructor raises `ValueError` if the window is smaller than 1, the delay is negative or the period is not positive.
- `analyze()` raises `StatsServiceError` when the service is unreachable, does not answer in time or answers with an error.
- In the background loop a failed window is logged as a warning and passed to `on_error`; the brick keeps reading.

## License

MPL-2.0. See the `LICENSE` file at the repository root and the SPDX headers in the source files.
