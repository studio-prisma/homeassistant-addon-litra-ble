# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/). Versions up to 0.3.2 are from the
original project, [Alevale/litra-ble-mqtt](https://github.com/Alevale/litra-ble-mqtt).

## [Unreleased]

## [0.6.0] - 2026-12-26

### Security

- `scripts/install.sh` no longer falls back to root for the service. It takes the account from
  `sudo` or `LITRA_RUN_USER` and stops if there is none or if it is root.
- The installed systemd unit is hardened with `ProtectSystem=strict`, `ProtectHome=read-only` and
  `PrivateTmp`. Before, only the reference unit in `systemd/` had these; the installer now fills in
  that file instead of writing its own copy. The service gets the `plugdev` group (created if
  missing) and, where it exists, `bluetooth`, so the light and BlueZ stay reachable without root.
- The add-on's base images are pinned by digest for all three architectures. They moved from
  `build.yaml`, which the Supervisor has deprecated and which does not accept a digest, into the
  `Dockerfile`. The images themselves are unchanged. Dependabot watches them, and the weekly CI run
  fails when a tag has moved on and warns when a pinned image is older than 180 days.

### Changed

- Upgrade note for the systemd install: if the service ran as root, delete `.venv` in the repository
  once and run `sudo ./scripts/install.sh` from a normal account. A repository below `/tmp` or
  `/var/tmp` has to be moved first, the service can no longer see those directories.
- CI: all GitHub actions pinned to commit SHAs instead of tags; actionlint runs from the shared
  action in `github-config-security-workflow` with checksum check (security workflow v1.2.1).
- Dependabot also watches the Python dependencies in `pyproject.toml`.
- Two Semgrep false positives are marked in place (fixed Supervisor URL, add-on runs as root by
  design).

## [0.5.0] - 2026-11-24

### Security

- The add-on no longer pairs and trusts devices it did not get an address for.
  `auto_discover` is off by default and, when on, only logs the addresses of
  the Litras it sees. Before, it paired and trusted every device in radio range
  that advertised a name starting with "Litra"; a trusted Bluetooth HID device
  can type on the host's console.
- New option `pair_discovered` (off) restores the old behaviour on purpose. Even
  then, a device that announces itself as a keyboard or mouse is not paired.
- Light addresses are validated as MAC addresses when the options are loaded
  (schema and bridge), not only right before pairing.

### Changed

- Upgrade note: if you relied on auto-discovery to pair new lights, add their
  addresses to `lights` (turn on `auto_discover` once to see them in the log),
  or turn on `pair_discovered`. Lights that are already paired keep working
  without any change.
- Without configured lights the bridge no longer exits; it still exposes every
  Litra that is already bonded.

## [0.4.2] - 2026-11-01

### Changed

- Protection mode can stay on. `full_access` is replaced by a per-device grant
  for `/dev/hidraw0`–`/dev/hidraw3`. The Supervisor skips the ones that don't
  exist and grants a node that appears later through its hot-plug listener.

## [0.4.1] - 2026-11-01

### Fixed

- Colour temperature had no effect: the light ignores values that are not a
  multiple of 100 K, and Home Assistant's mired conversion produces them
  (2702 K, 6494 K). Values are now rounded to the nearest 100 K.

## [0.4.0] - 2026-11-01

First release of the studio-prisma fork, based on 0.3.2.

### Added

- A plain Litra Beam over Bluetooth is recognised by its kernel HID name and
  driven with the Beam profile.
- Unit tests for address validation, model detection and temperature rounding.

### Changed

- The add-on image is built from the code in this repository. It no longer runs
  `pip install git+…@main` at build time, so a rebuild cannot pull in
  unreviewed upstream changes. `paho-mqtt` is pinned to 2.1.0.
- Auto-discovery only accepts devices whose advertised name starts with `Litra`.
- Add-on renamed to "Litra Bluetooth Bridge" (slug `litra_ble_bridge`). The
  Python package moved into the add-on folder so the local build has it.

### Fixed

- Bluetooth addresses are validated as MAC addresses before they reach the
  interactive `bluetoothctl` session. Before, a value with a newline could
  inject further `bluetoothctl` commands.
- A plain Beam over Bluetooth was either not found at all or driven with the
  Beam LX feature index, so commands had no effect.

[Unreleased]: https://github.com/studio-prisma/homeassistant-addon-litra-ble/compare/v0.6.0...HEAD
[0.6.0]: https://github.com/studio-prisma/homeassistant-addon-litra-ble/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/studio-prisma/homeassistant-addon-litra-ble/compare/v0.4.2...v0.5.0
[0.4.2]: https://github.com/studio-prisma/homeassistant-addon-litra-ble/releases/tag/v0.4.2
[0.4.1]: https://github.com/studio-prisma/homeassistant-addon-litra-ble/commit/447028a
[0.4.0]: https://github.com/studio-prisma/homeassistant-addon-litra-ble/compare/8f5f9a0...c20fc12
