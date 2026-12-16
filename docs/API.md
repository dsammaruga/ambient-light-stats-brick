# Ambient Light Stats API

`from ambient_labs.ambient_light_stats import AmbientLightStats, StatsServiceError`

## `Stats`

A `TypedDict` with the answer of the stats service for one window:

| Key | Type | Description |
|-----|------|-------------|
| `count` | `int` | Number of values analysed |
| `min`, `max` | `float` | Smallest and largest value |
| `mean` | `float` | Mean, rounded to one decimal |
| `trend` | `str` | `"rising"`, `"falling"` or `"steady"`: second half of the window against the first, tolerance 10 |
| `elapsed_ms` | `int` | Processing time measured by the service, artificial delay included |
| `served` | `int` | Windows analysed by the service since it started |

## `StatsServiceError`

Raised when the stats service is unreachable, does not answer in time or answers with an error.

## `AmbientLightStats`

A brick (`@brick`): the App Lab framework calls `start()`, then `loop()` repeatedly, then `stop()` when the app exits.

### `AmbientLightStats(read=None, on_stats=None, on_error=None, window=None, delay_ms=None, period_sec=1.0, timeout_sec=5.0)`

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `read` | `Callable[[], float] \| None` | `None` | Function returning the illuminance in lux. When omitted, a slowly drifting simulated value between 0 and 2000 lux is used |
| `on_stats` | `Callable[[Stats], None] \| None` | `None` | Called with the statistics of every window analysed by the loop |
| `on_error` | `Callable[[StatsServiceError], None] \| None` | `None` | Called when the loop could not have a window analysed |
| `window` | `int \| None` | `STATS_WINDOW` variable, `5` | Readings per window |
| `delay_ms` | `float \| None` | `STATS_DELAY_MS` variable, `0` | Artificial processing time asked to the service |
| `period_sec` | `float` | `1.0` | Seconds between two readings of the loop |
| `timeout_sec` | `float` | `5.0` | Seconds to wait for an answer of the service, on top of the delay |

Raises `ValueError` if `window` is smaller than 1, `delay_ms` is negative or `period_sec` is not positive.

### Attributes

- `window: int`, `delay_ms: float`, `period_sec: float`, `timeout_sec: float`: the values in use.
- `service_url: str`: the address of the stats service, `http://ambient-light-stats:8080` by default.

### Methods

- `analyze(values, delay_ms=None, fail=False) -> Stats`: sends `values` to the service and returns its answer. `delay_ms` overrides the delay of the brick for this call; `fail=True` asks the service to answer `500`. Raises `StatsServiceError`.
- `last_stats() -> Stats | None`: the most recent statistics, or `None` before the first analysed window. Thread-safe.
- `is_service_healthy() -> bool`: `True` when the service answers `GET /health`.
- `start() -> None`, `stop() -> None`: lifecycle hooks called by the framework; `start()` logs whether the service is healthy.
- `loop() -> None`: takes one reading; when `window` readings are collected, calls `analyze()` and passes the result to `on_stats`, or the error to `on_error`. Then sleeps `period_sec` seconds.
