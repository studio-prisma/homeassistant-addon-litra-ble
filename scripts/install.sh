#!/usr/bin/env bash
# Install the Litra MQTT bridge: udev rule, Python venv, systemd service.
#
#   sudo ./scripts/install.sh
#
# Run with sudo from the account the service should run as. The venv and the
# service belong to that user (SUDO_USER), never to root. In a root shell without
# sudo, name the account: LITRA_RUN_USER=<user> ./scripts/install.sh
# Re-run any time to update; it's idempotent.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$REPO_DIR/.venv"
ENV_FILE="/etc/litra-mqtt.env"
UNIT="/etc/systemd/system/litra-mqtt.service"

# Print the account the service runs as. Refuses root: the udev rule already
# grants an ordinary user access to the light, so nothing here needs it.
pick_run_user() {
  local user="${LITRA_RUN_USER:-${SUDO_USER:-}}" uid
  if [[ -z "$user" ]]; then
    echo "No user for the service. Run with sudo from a normal account, or set LITRA_RUN_USER=<user>." >&2
    return 1
  fi
  if ! uid="$(id -u -- "$user" 2>/dev/null)"; then
    echo "User '$user' does not exist." >&2
    return 1
  fi
  if [[ "$uid" -eq 0 ]]; then
    echo "The service must not run as root. Run with sudo from a normal account, or set LITRA_RUN_USER=<user>." >&2
    return 1
  fi
  printf '%s\n' "$user"
}

# The unit hides the real /tmp and /var/tmp (PrivateTmp), so a venv in there
# would be missing when the service starts.
check_repo_dir() {
  case "$1/" in
    /tmp/*|/var/tmp/*)
      echo "$1 is in a temporary directory the service cannot see. Move the repository, e.g. to your home directory." >&2
      return 1 ;;
  esac
}

# render_unit <user> <venv> <groups>: fill in systemd/litra-mqtt.service.
render_unit() {
  local unit
  unit="$(<"$REPO_DIR/systemd/litra-mqtt.service")"
  unit=${unit//@USER@/"$1"}
  unit=${unit//@VENV@/"$2"}
  unit=${unit//@GROUPS@/"$3"}
  printf '%s\n' "$unit"
}

main() {
  if [[ $EUID -ne 0 ]]; then
    echo "Please run with sudo: sudo $0" >&2
    exit 1
  fi

  local run_user groups
  run_user="$(pick_run_user)"
  check_repo_dir "$REPO_DIR"

  echo ">> Repo:    $REPO_DIR"
  echo ">> User:    $run_user"

  # 1. udev rule -----------------------------------------------------------
  # The rule hands the hidraw node to `plugdev`. Not every distribution has that
  # group, and udev resolves the name when it loads the rules.
  echo ">> Installing udev rule"
  getent group plugdev >/dev/null || groupadd --system plugdev
  install -m 0644 "$REPO_DIR/udev/99-litra-ble.rules" /etc/udev/rules.d/99-litra-ble.rules
  udevadm control --reload-rules
  udevadm trigger --subsystem-match=hidraw || true

  # Some distributions only let members of `bluetooth` talk to BlueZ over D-Bus.
  groups="plugdev"
  if getent group bluetooth >/dev/null; then groups+=" bluetooth"; fi

  # 2. Python venv (as the service user) -----------------------------------
  echo ">> Creating/updating Python venv"
  if [[ ! -d "$VENV" ]]; then
    sudo -u "$run_user" python3 -m venv "$VENV"
  fi
  sudo -u "$run_user" "$VENV/bin/pip" install --quiet --upgrade pip
  sudo -u "$run_user" "$VENV/bin/pip" install --quiet "$REPO_DIR"

  # 3. Environment file ----------------------------------------------------
  if [[ ! -f "$ENV_FILE" ]]; then
    echo ">> Creating $ENV_FILE (EDIT IT: set LITRA_MQTT_HOST and credentials)"
    install -m 0640 "$REPO_DIR/litra-mqtt.env.example" "$ENV_FILE"
  else
    echo ">> $ENV_FILE already exists, leaving it untouched"
  fi

  # 4. systemd unit --------------------------------------------------------
  echo ">> Installing systemd unit"
  render_unit "$run_user" "$VENV" "$groups" > "$UNIT"

  systemctl daemon-reload
  systemctl enable litra-mqtt.service

  echo
  echo "Done. Next:"
  echo "  1. Edit $ENV_FILE  (set LITRA_MQTT_HOST + MQTT credentials)"
  echo "  2. sudo systemctl restart litra-mqtt.service"
  echo "  3. journalctl -u litra-mqtt.service -f"
  echo
  echo "The two lights should appear in Home Assistant under a 'Litra Beam LX' device."
}

# Sourcing the file (tests) only defines the functions.
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  main "$@"
fi
