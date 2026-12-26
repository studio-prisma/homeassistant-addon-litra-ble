# Home Assistant's Python base images (Alpine, s6-overlay, bashio), one stage per
# architecture, pinned by digest. They are listed here and not in a build.yaml:
# the Supervisor rejects a digest there and falls back to a floating image without
# Python, and Dependabot does not read that file.
# Keep the tag identical in all stages; tests/test_packaging.py checks it.
ARG BUILD_ARCH=amd64
FROM ghcr.io/home-assistant/aarch64-base-python:3.12-alpine3.20@sha256:390ad6891c038f1a5cd998752ceac8c720f95825629194e99c3aa25b514efb33 AS base-aarch64
FROM ghcr.io/home-assistant/amd64-base-python:3.12-alpine3.20@sha256:3018a2da8710f293bb6e60ab0288e92110c5b9ccf84c1888a43cd1fb0de7c53b AS base-amd64
FROM ghcr.io/home-assistant/armv7-base-python:3.12-alpine3.20@sha256:cf7cee6f7e56866a2ff91bf45a575f96ddcc72951b2a97af49a802db4ab56233 AS base-armv7

# The Supervisor passes BUILD_ARCH; only the matching stage is pulled.
FROM base-${BUILD_ARCH}

LABEL org.opencontainers.image.source="https://github.com/studio-prisma/homeassistant-addon-litra-ble"

# bluez provides `bluetoothctl`, which pairs/trusts the lights against the
# host's BlueZ (reached over the host D-Bus socket).
RUN apk add --no-cache bluez

# The bridge is copied from this add-on folder, never fetched at build time:
# a rebuild must produce exactly the reviewed code, not whatever a remote
# branch points at. The only download is the pinned MQTT client.
RUN pip install --no-cache-dir "paho-mqtt==2.1.0"
COPY litra_ble /app/litra_ble
ENV PYTHONPATH=/app

COPY run.sh /
RUN chmod a+x /run.sh

# nosemgrep: dockerfile.security.missing-user.missing-user -- Home Assistant add-on: runs as root inside the container, access is limited by config.yaml (host_dbus, four hidraw devices)
CMD [ "/run.sh" ]
