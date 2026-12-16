# Ambient Light Stats brick

Sample brick for Arduino App Lab, used to test the App Bricks registry: a brick with a support container. The brick code runs in the app container of the framework; `brick_compose.yaml` adds a second container, a small HTTP service that computes statistics over the readings.

```
src/ambient_labs/ambient_light_stats/    the brick module: __init__.py, brick_config.yaml, README.md (the brick documentation),
                            brick_compose.yaml (the stats service)
examples/basic/             an App Lab app printing the statistics and trying a slow and a failing request
docs/API.md                 the API the brick provides
LICENSE                     MPL-2.0
.github/workflows/release.yml   the registry release workflow, copied from templates/release.yml
```

The support container uses the official `python:3.13-alpine` image pinned by digest and the script written in `brick_compose.yaml`: there is no image to build or publish.

Publish a release whose tag equals `version` in `src/ambient_labs/ambient_light_stats/brick_config.yaml`: the [release workflow](.github/workflows/release.yml) builds and checks the zip, attaches it to the release and adds the submission link to the release notes.
